"""
Recolector de referencias visuales de Instagram para análisis de estilo.

Usa Instaloader para descargar posts públicos con rate limiting.
Solo descarga imágenes para análisis interno — no redistribuir contenido.
"""

import json
import os
import sys
import time
import random
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")
app = typer.Typer(
    help="Recolecta referencias de Instagram para análisis de estilo de marca",
    add_completion=False,
)
console = Console(highlight=False)
OK = "[bold green]>[/bold green]"

# Rate limiting: pausa entre requests para evitar bloqueos
PAUSA_MIN_SEG = 8
PAUSA_MAX_SEG = 15


SESION_DIR = Path.home() / ".config" / "instaloader"


def _cargar_instaloader(ig_user: Optional[str] = None):
    """Crea instancia de Instaloader e intenta cargar sesión autenticada."""
    import instaloader

    L = instaloader.Instaloader(
        download_pictures=True,
        download_videos=False,
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        compress_json=False,
        quiet=True,
    )

    if ig_user:
        try:
            L.load_session_from_file(ig_user)
            console.print(f"[dim]Sesión cargada para @{ig_user}[/dim]")
        except FileNotFoundError:
            console.print(
                f"[yellow]No hay sesión guardada para @{ig_user}.[/yellow]\n"
                f"Ejecuta primero:\n  python scripts/scraper_referencias.py login --ig-user {ig_user}"
            )
    else:
        console.print(
            "[yellow]Sin sesión autenticada — Instagram puede bloquear el acceso.[/yellow]\n"
            "[dim]Tip: usa --ig-user TU_USUARIO para autenticar con sesión guardada.[/dim]"
        )

    return L


class InstagramReferenceCollector:
    """
    Recolecta posts de cuentas de referencia para análisis de estilo.
    Solo descarga posts públicos con pausas respetuosas entre requests.
    """

    def __init__(self, output_dir: Path, ig_user: Optional[str] = None):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.ig_user = ig_user

    def recolectar_cuenta(
        self,
        username: str,
        max_posts: int = 12,
        solo_recientes: bool = True,
    ) -> list[dict]:
        """
        Descarga últimos N posts de una cuenta pública.
        Incluye imagen + metadatos (caption, likes, fecha, hashtags).
        """
        try:
            import instaloader
        except ImportError:
            console.print(
                "[red]instaloader no instalado. Ejecuta: pip install instaloader[/red]"
            )
            return []

        L = _cargar_instaloader(self.ig_user)

        carpeta_cuenta = self.output_dir / username
        carpeta_cuenta.mkdir(parents=True, exist_ok=True)

        posts_recolectados: list[dict] = []
        metadatos_path = carpeta_cuenta / "metadatos.json"

        console.print(f"[yellow]Recolectando posts de @{username} (máx {max_posts})...[/yellow]")

        try:
            profile = instaloader.Profile.from_username(L.context, username)
        except Exception as e:
            console.print(f"[red]No se pudo acceder a @{username}: {e}[/red]")
            return []

        seguidores = profile.followers
        console.print(f"  Seguidores: {seguidores:,}")

        contador = 0
        for post in profile.get_posts():
            if contador >= max_posts:
                break

            try:
                # Extraer hashtags del caption
                caption = post.caption or ""
                hashtags = [w for w in caption.split() if w.startswith("#")]

                metadata = {
                    "shortcode": post.shortcode,
                    "fecha": post.date_utc.isoformat(),
                    "likes": post.likes,
                    "comentarios": post.comments,
                    "engagement_rate": round((post.likes + post.comments) / max(seguidores, 1) * 100, 3),
                    "caption": caption[:500],
                    "hashtags": hashtags,
                    "tipo": "video" if post.is_video else "imagen",
                    "url_imagen": post.url,
                    "seguidores_cuenta": seguidores,
                }

                # Descargar imagen
                if not post.is_video:
                    nombre_archivo = f"{post.date_utc.strftime('%Y%m%d')}_{post.shortcode}.jpg"
                    ruta_img = carpeta_cuenta / nombre_archivo

                    if not ruta_img.exists():
                        import urllib.request
                        urllib.request.urlretrieve(post.url, str(ruta_img))
                        metadata["ruta_local"] = nombre_archivo
                        console.print(f"  {OK} {nombre_archivo} ({post.likes} likes)")
                    else:
                        metadata["ruta_local"] = nombre_archivo
                        console.print(f"  [dim]Existe: {nombre_archivo}[/dim]")

                    posts_recolectados.append(metadata)
                    contador += 1

                    # Rate limiting respetuoso
                    pausa = random.uniform(PAUSA_MIN_SEG, PAUSA_MAX_SEG)
                    time.sleep(pausa)

            except Exception as e:
                console.print(f"  [yellow]Error en post {post.shortcode}: {e}[/yellow]")
                time.sleep(PAUSA_MIN_SEG)
                continue

        # Guardar metadatos
        metadatos_existentes = []
        if metadatos_path.exists():
            with metadatos_path.open(encoding="utf-8") as f:
                metadatos_existentes = json.load(f)

        # Merge sin duplicados por shortcode
        shortcodes_existentes = {m["shortcode"] for m in metadatos_existentes}
        nuevos = [p for p in posts_recolectados if p["shortcode"] not in shortcodes_existentes]
        todos = metadatos_existentes + nuevos

        with metadatos_path.open("w", encoding="utf-8") as f:
            json.dump(todos, f, ensure_ascii=False, indent=2)

        console.print(f"{OK} @{username}: {len(nuevos)} posts nuevos, {len(todos)} total")
        return posts_recolectados

    def extraer_hashtags_exitosos(
        self,
        posts: list[dict],
        top_n: int = 20,
        min_engagement: float = 0.5,
    ) -> list[str]:
        """
        Extrae hashtags de los posts con mayor engagement rate.
        Devuelve lista ordenada por frecuencia en posts de alto engagement.
        """
        posts_exitosos = [p for p in posts if p.get("engagement_rate", 0) >= min_engagement]
        if not posts_exitosos:
            posts_exitosos = sorted(posts, key=lambda x: x.get("engagement_rate", 0), reverse=True)[:5]

        conteo_hashtags: dict[str, int] = {}
        for post in posts_exitosos:
            for tag in post.get("hashtags", []):
                tag_limpio = tag.lower().strip("#").strip()
                if len(tag_limpio) > 2:
                    conteo_hashtags[tag_limpio] = conteo_hashtags.get(tag_limpio, 0) + 1

        ordenados = sorted(conteo_hashtags.items(), key=lambda x: x[1], reverse=True)
        return [f"#{tag}" for tag, _ in ordenados[:top_n]]

    def analizar_estilo_visual(
        self,
        username: str,
        usar_ia: bool = True,
    ) -> dict:
        """
        Analiza el estilo visual de los posts descargados.
        Si usar_ia=True y FAL_KEY disponible, usa Florence-2 para análisis profundo.
        Si no, devuelve análisis básico de metadatos.
        """
        carpeta_cuenta = self.output_dir / username
        metadatos_path = carpeta_cuenta / "metadatos.json"

        if not metadatos_path.exists():
            return {}

        with metadatos_path.open(encoding="utf-8") as f:
            posts = json.load(f)

        if usar_ia and os.getenv("FAL_KEY"):
            try:
                from scripts.utils.reference_analyzer import analizar_carpeta_instagram
                perfil = analizar_carpeta_instagram(carpeta_cuenta, verbose=True)
                return perfil
            except Exception as e:
                console.print(f"[yellow]Análisis IA falló: {e}. Usando análisis básico.[/yellow]")

        # Análisis básico de metadatos
        posts_ordenados = sorted(posts, key=lambda x: x.get("engagement_rate", 0), reverse=True)
        top_posts = posts_ordenados[:5]
        hashtags = self.extraer_hashtags_exitosos(posts)

        return {
            "tipo_escena_dominante": "no_analizado",
            "posts_mas_exitosos": [
                {
                    "fecha": p["fecha"],
                    "engagement_rate": p["engagement_rate"],
                    "likes": p["likes"],
                    "caption_preview": p["caption"][:100],
                }
                for p in top_posts
            ],
            "hashtags_efectivos": hashtags[:15],
        }


def _actualizar_brand_kit(slug_marca: str, perfil_estilo: dict, hashtags: list[str]) -> None:
    """Actualiza el campo referencias_instagram del brand-kit con los datos recolectados."""
    ruta_bk = ROOT / "marcas" / slug_marca / "brand-kit.json"
    if not ruta_bk.exists():
        console.print(f"[red]Brand-kit no encontrado: {ruta_bk}[/red]")
        return

    with ruta_bk.open(encoding="utf-8") as f:
        brand_kit = json.load(f)

    refs_ig = brand_kit.get("referencias_instagram", {})
    refs_ig["escenas_exitosas"] = perfil_estilo.get("escenas_exitosas", [])
    refs_ig["hashtags_efectivos"] = hashtags
    refs_ig["ultima_actualizacion"] = datetime.now().isoformat()

    brand_kit["referencias_instagram"] = refs_ig

    with ruta_bk.open("w", encoding="utf-8") as f:
        json.dump(brand_kit, f, ensure_ascii=False, indent=2)

    console.print(f"{OK} Brand-kit actualizado con {len(hashtags)} hashtags y {len(refs_ig['escenas_exitosas'])} escenas de referencia")


@app.command("login")
def cmd_login(
    ig_user: str = typer.Option(..., "--ig-user", help="Tu username de Instagram (sin @)"),
    browser: str = typer.Option(
        "chrome",
        "--browser",
        help="Navegador del que importar cookies: chrome, firefox, edge",
    ),
) -> None:
    """
    Importa cookies de Instagram desde tu navegador y guarda la sesión.
    Método más confiable — no usa usuario/contraseña, usa tu sesión activa del browser.
    Solo necesitas hacerlo una vez.
    """
    try:
        import instaloader
    except ImportError:
        console.print("[red]instaloader no instalado. Ejecuta: pip install instaloader[/red]")
        raise typer.Exit(1)

    try:
        import browser_cookie3
    except ImportError:
        console.print("[red]browser-cookie3 no instalado. Ejecuta: pip install browser-cookie3[/red]")
        raise typer.Exit(1)

    console.print(
        f"[cyan]Importando cookies de Instagram desde {browser}...[/cyan]\n"
        "[dim]Asegúrate de tener Instagram abierto y con sesión activa en ese navegador.[/dim]"
    )

    try:
        if browser == "chrome":
            cookiejar = browser_cookie3.chrome(domain_name=".instagram.com")
        elif browser == "firefox":
            cookiejar = browser_cookie3.firefox(domain_name=".instagram.com")
        elif browser == "edge":
            cookiejar = browser_cookie3.edge(domain_name=".instagram.com")
        else:
            console.print(f"[red]Navegador no soportado: {browser}. Usa chrome, firefox o edge.[/red]")
            raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]No se pudieron leer las cookies de {browser}: {e}[/red]")
        console.print(
            "[yellow]Solución: cierra el navegador completamente, luego vuelve a ejecutar este comando.[/yellow]"
        )
        raise typer.Exit(1)

    L = instaloader.Instaloader(quiet=True)
    L.context._session.cookies.update(cookiejar)

    # Verificar que la sesión funciona intentando acceder al perfil propio
    try:
        profile = instaloader.Profile.from_username(L.context, ig_user)
        console.print(f"{OK} Sesión válida — @{ig_user} ({profile.followers:,} seguidores)")
    except Exception as e:
        console.print(
            f"[red]Las cookies no son válidas para @{ig_user}: {e}[/red]\n"
            "[yellow]Abre Instagram en el navegador, inicia sesión, y vuelve a intentarlo.[/yellow]"
        )
        raise typer.Exit(1)

    # Guardar sesión para uso futuro
    L.context.username = ig_user
    L.save_session_to_file()
    console.print(
        f"\n[bold green]>[/bold green] Sesión guardada para @{ig_user}\n"
        f"[dim]Ahora recolecta con:\n"
        f"  python scripts/scraper_referencias.py recolectar --marca aceite-olein --cuenta aceiteolein --ig-user {ig_user}[/dim]"
    )


@app.command("login-cookies")
def cmd_login_cookies(
    ig_user: str = typer.Option(..., "--ig-user", help="Tu username de Instagram (sin @)"),
    cookies_file: str = typer.Option(
        "instagram_cookies.json",
        "--cookies-file",
        help="Ruta al archivo de cookies exportado (JSON de Cookie-Editor o formato Netscape .txt)",
    ),
) -> None:
    """
    Carga sesión desde archivo de cookies exportado manualmente desde el navegador.

    Cómo exportar las cookies:
    1. Instala la extensión 'Cookie-Editor' en Chrome/Firefox/Edge
    2. Abre instagram.com con sesión activa
    3. Haz clic en Cookie-Editor → icono exportar → 'Export' (copia al portapapeles)
    4. Pega el contenido en un archivo llamado instagram_cookies.json en la raíz del proyecto
    5. Ejecuta este comando
    """
    import http.cookiejar

    try:
        import instaloader
    except ImportError:
        console.print("[red]instaloader no instalado. Ejecuta: pip install instaloader[/red]")
        raise typer.Exit(1)

    ruta = Path(cookies_file)
    if not ruta.is_absolute():
        ruta = ROOT / ruta

    if not ruta.exists():
        console.print(
            f"[red]Archivo no encontrado: {ruta}[/red]\n"
            "[yellow]Pasos para crearlo:\n"
            "  1. Instala 'Cookie-Editor' en Chrome (extensión gratuita)\n"
            "  2. Abre instagram.com con sesión activa\n"
            "  3. Haz clic en el ícono de Cookie-Editor → botón Export\n"
            "  4. Guarda el contenido como instagram_cookies.json en la raíz del proyecto[/yellow]"
        )
        raise typer.Exit(1)

    with ruta.open(encoding="utf-8") as f:
        raw = f.read().strip()

    L = instaloader.Instaloader(quiet=True)

    if raw.startswith("["):
        # Formato JSON de Cookie-Editor
        cookies_data = json.loads(raw)
        for c in cookies_data:
            if "instagram.com" in c.get("domain", ""):
                L.context._session.cookies.set(
                    name=c["name"],
                    value=c["value"],
                    domain=c.get("domain", ".instagram.com"),
                    path=c.get("path", "/"),
                )
        console.print(f"[dim]Cargadas {len(cookies_data)} cookies (formato Cookie-Editor JSON)[/dim]")
    elif raw.startswith("#"):
        # Formato Netscape HTTP Cookie File
        cj = http.cookiejar.MozillaCookieJar()
        try:
            cj.load(str(ruta), ignore_discard=True, ignore_expires=True)
        except Exception as e:
            console.print(f"[red]Error al leer Netscape cookies: {e}[/red]")
            raise typer.Exit(1)
        L.context._session.cookies.update(cj)
        console.print(f"[dim]Cargadas cookies (formato Netscape)[/dim]")
    else:
        console.print(
            "[red]Formato no reconocido.[/red]\n"
            "[yellow]Usa Cookie-Editor (exporta JSON) o un archivo Netscape HTTP Cookie File.[/yellow]"
        )
        raise typer.Exit(1)

    # Verificar que la sesión funciona
    try:
        profile = instaloader.Profile.from_username(L.context, ig_user)
        console.print(f"{OK} Sesión válida — @{ig_user} ({profile.followers:,} seguidores)")
    except Exception as e:
        console.print(
            f"[red]Las cookies no son válidas para @{ig_user}: {e}[/red]\n"
            "[yellow]Asegúrate de estar logueado en instagram.com antes de exportar.[/yellow]"
        )
        raise typer.Exit(1)

    L.context.username = ig_user
    L.save_session_to_file()
    console.print(
        f"\n[bold green]>[/bold green] Sesión guardada para @{ig_user}\n"
        f"[dim]Ahora recolecta con:\n"
        f"  python scripts/scraper_referencias.py recolectar --marca aceite-olein "
        f"--cuenta aceiteolein --ig-user {ig_user}[/dim]"
    )


@app.command("login-sessionid")
def cmd_login_sessionid(
    ig_user: str = typer.Option(..., "--ig-user", help="Tu username de Instagram (sin @)"),
    sessionid: str = typer.Option(..., "--sessionid", help="Valor de la cookie 'sessionid' copiada desde DevTools"),
) -> None:
    """
    Autentica usando solo el valor de la cookie 'sessionid'.

    Cómo obtenerlo:
    1. Abre Chrome con instagram.com con sesión activa
    2. F12 → Application → Cookies → https://www.instagram.com
    3. Copia el valor de la cookie 'sessionid'
    4. Pégalo en --sessionid
    """
    try:
        import instaloader
    except ImportError:
        console.print("[red]instaloader no instalado. Ejecuta: pip install instaloader[/red]")
        raise typer.Exit(1)

    L = instaloader.Instaloader(quiet=True)
    L.context._session.cookies.set("sessionid", sessionid, domain=".instagram.com")

    try:
        profile = instaloader.Profile.from_username(L.context, ig_user)
        console.print(f"{OK} Sesión válida — @{ig_user} ({profile.followers:,} seguidores)")
    except Exception as e:
        console.print(
            f"[red]sessionid no válido para @{ig_user}: {e}[/red]\n"
            "[yellow]Asegúrate de copiar el valor completo de la cookie sessionid.[/yellow]"
        )
        raise typer.Exit(1)

    L.context.username = ig_user
    L.save_session_to_file()
    console.print(
        f"\n[bold green]>[/bold green] Sesión guardada para @{ig_user}\n"
        f"[dim]Ahora recolecta con:\n"
        f"  python scripts/scraper_referencias.py recolectar --marca aceite-olein "
        f"--cuenta aceiteolein --ig-user {ig_user}[/dim]"
    )


@app.command("recolectar")
def cmd_recolectar(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca (ej: aceite-olein)"),
    cuentas: list[str] = typer.Option(..., "--cuenta", help="Username de Instagram sin @ (se puede repetir)"),
    max_posts: int = typer.Option(12, "--max-posts", help="Máximo de posts a descargar por cuenta"),
    ig_user: Optional[str] = typer.Option(None, "--ig-user", help="Tu username de Instagram para usar sesión autenticada"),
    sin_ia: bool = typer.Option(False, "--sin-ia", help="Omite análisis con Florence-2, solo descarga"),
    actualizar_kit: bool = typer.Option(True, "--actualizar-kit/--no-actualizar-kit", help="Actualiza brand-kit.json con referencias"),
) -> None:
    """
    Recolecta posts de Instagram de cuentas de referencia para análisis de estilo.
    Solo descarga posts públicos. Respeta rate limits con pausas de 8-15s entre requests.
    """
    output_dir = ROOT / "marcas" / marca / "referencias" / "instagram"
    collector = InstagramReferenceCollector(output_dir, ig_user=ig_user)

    todos_los_posts: list[dict] = []
    todos_los_hashtags: list[str] = []
    perfil_combinado: dict = {"escenas_exitosas": []}

    for username in cuentas:
        username = username.lstrip("@")
        console.print(f"\n[bold cyan]── @{username} ──[/bold cyan]")
        posts = collector.recolectar_cuenta(username, max_posts=max_posts)
        todos_los_posts.extend(posts)

        hashtags = collector.extraer_hashtags_exitosos(posts, top_n=20)
        todos_los_hashtags.extend(hashtags)

        if not sin_ia and os.getenv("FAL_KEY"):
            perfil = collector.analizar_estilo_visual(username, usar_ia=True)
            perfil_combinado["escenas_exitosas"].extend(perfil.get("escenas_exitosas", []))
        else:
            console.print("[dim]Análisis IA omitido (--sin-ia o FAL_KEY no disponible)[/dim]")

    # Deduplicar hashtags por frecuencia
    from collections import Counter
    conteo = Counter(todos_los_hashtags)
    hashtags_finales = [tag for tag, _ in conteo.most_common(20)]

    # Mostrar resumen
    tabla = Table(title="Resumen de recolección", header_style="bold cyan")
    tabla.add_column("Métrica", style="bold")
    tabla.add_column("Valor")
    tabla.add_row("Posts recolectados", str(len(todos_los_posts)))
    tabla.add_row("Hashtags únicos", str(len(conteo)))
    tabla.add_row("Top hashtags", " ".join(hashtags_finales[:8]))
    tabla.add_row("Escenas analizadas", str(len(perfil_combinado.get("escenas_exitosas", []))))
    console.print(tabla)

    if actualizar_kit:
        _actualizar_brand_kit(marca, perfil_combinado, hashtags_finales)

    console.print("\n[bold green]Recolección completada.[/bold green]")
    console.print(
        f"[dim]Para regenerar campañas con estas referencias:[/dim]\n"
        f"  python scripts/crear_post.py --marca {marca} --producto <producto> --refresh"
    )


@app.command("listar")
def cmd_listar(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca"),
) -> None:
    """Lista las referencias de Instagram recolectadas para una marca."""
    output_dir = ROOT / "marcas" / marca / "referencias" / "instagram"

    if not output_dir.exists():
        console.print(f"[yellow]No hay referencias recolectadas para {marca}[/yellow]")
        raise typer.Exit(0)

    tabla = Table(title=f"Referencias Instagram — {marca}", header_style="bold cyan")
    tabla.add_column("Cuenta", style="bold")
    tabla.add_column("Posts", width=7)
    tabla.add_column("Avg. Engagement", width=16)
    tabla.add_column("Top Hashtag")
    tabla.add_column("Última descarga")

    for carpeta in sorted(output_dir.iterdir()):
        if not carpeta.is_dir():
            continue
        meta_path = carpeta / "metadatos.json"
        if not meta_path.exists():
            continue
        with meta_path.open(encoding="utf-8") as f:
            posts = json.load(f)
        if not posts:
            continue
        avg_eng = sum(p.get("engagement_rate", 0) for p in posts) / len(posts)
        hashtags = []
        for p in posts:
            hashtags.extend(p.get("hashtags", []))
        top_tag = max(set(hashtags), key=hashtags.count) if hashtags else "—"
        ultima = max(p.get("fecha", "") for p in posts)[:10]
        tabla.add_row(f"@{carpeta.name}", str(len(posts)), f"{avg_eng:.2f}%", top_tag, ultima)

    console.print(tabla)


@app.command("analizar")
def cmd_analizar(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca"),
    cuenta: str = typer.Option(..., "--cuenta", help="Username de Instagram a analizar"),
    actualizar_kit: bool = typer.Option(True, "--actualizar-kit/--no-actualizar-kit"),
) -> None:
    """Re-analiza con IA las imágenes ya descargadas de una cuenta."""
    if not os.getenv("FAL_KEY"):
        console.print("[red]FAL_KEY requerida para análisis con IA[/red]")
        raise typer.Exit(1)

    output_dir = ROOT / "marcas" / marca / "referencias" / "instagram"
    collector = InstagramReferenceCollector(output_dir)
    perfil = collector.analizar_estilo_visual(cuenta.lstrip("@"), usar_ia=True)

    console.print(f"\n[bold]Perfil de estilo — @{cuenta}[/bold]")
    console.print(f"Escena dominante: {perfil.get('tipo_escena_dominante', '—')}")
    console.print(f"Iluminación: {perfil.get('iluminacion_dominante', '—')}")
    console.print(f"Ángulo: {perfil.get('angulo_dominante', '—')}")

    if perfil.get("escenas_exitosas"):
        console.print("\nEscenas detectadas:")
        for escena in perfil["escenas_exitosas"][:5]:
            console.print(f"  • {escena[:120]}")

    if actualizar_kit:
        bk_path = ROOT / "marcas" / marca / "brand-kit.json"
        if bk_path.exists():
            with bk_path.open(encoding="utf-8") as f:
                brand_kit = json.load(f)
            refs = brand_kit.get("referencias_instagram", {})
            refs["escenas_exitosas"] = perfil.get("escenas_exitosas", [])
            refs["ultima_actualizacion"] = datetime.now().isoformat()
            brand_kit["referencias_instagram"] = refs
            with bk_path.open("w", encoding="utf-8") as f:
                json.dump(brand_kit, f, ensure_ascii=False, indent=2)
            console.print(f"\n{OK} Brand-kit actualizado")


@app.command("tendencias")
def cmd_tendencias(
    cuentas: list[str] = typer.Option(..., "--cuenta", help="Username(s) de Instagram sin @ (se puede repetir)"),
    ig_user: Optional[str] = typer.Option(None, "--ig-user", help="Tu username de Instagram autenticado"),
    top: int = typer.Option(20, "--top", help="Número de hashtags a mostrar"),
    min_engagement: float = typer.Option(0.3, "--min-engagement", help="Mínimo engagement rate para considerar post exitoso"),
) -> None:
    """Analiza tendencias de hashtags en cuentas de la competencia.

    Lee los metadatos ya descargados (sin hacer nuevas requests a Instagram)
    y devuelve los hashtags con mayor engagement en esas cuentas.
    Requiere haber ejecutado 'recolectar' previamente para cada cuenta.
    """
    from collections import Counter

    hashtag_engagement: dict[str, list[float]] = {}
    hashtag_likes: dict[str, list[int]] = {}
    cuentas_procesadas = 0

    for username in cuentas:
        username = username.lstrip("@")

        # Buscar metadatos en cualquier marca
        rutas_meta: list[Path] = []
        for marca_dir in (ROOT / "marcas").iterdir():
            if not marca_dir.is_dir():
                continue
            meta = marca_dir / "referencias" / "instagram" / username / "metadatos.json"
            if meta.exists():
                rutas_meta.append(meta)

        if not rutas_meta:
            console.print(f"[yellow]@{username}: no hay metadatos descargados. Ejecuta 'recolectar' primero.[/yellow]")
            continue

        with rutas_meta[0].open(encoding="utf-8") as f:
            posts = json.load(f)

        console.print(f"[dim]@{username}: {len(posts)} posts analizados[/dim]")
        cuentas_procesadas += 1

        for post in posts:
            eng = post.get("engagement_rate", 0)
            likes = post.get("likes", 0)
            for tag in post.get("hashtags", []):
                tag_limpio = tag.lower().strip("#").strip()
                if len(tag_limpio) < 3:
                    continue
                hashtag_engagement.setdefault(tag_limpio, []).append(eng)
                hashtag_likes.setdefault(tag_limpio, []).append(likes)

    if not hashtag_engagement:
        console.print("[red]No se encontraron datos de hashtags. Ejecuta 'recolectar' primero.[/red]")
        raise typer.Exit(1)

    # Calcular engagement promedio por hashtag (solo en posts exitosos)
    resultados = []
    for tag, engs in hashtag_engagement.items():
        n_posts = len(engs)
        avg_eng = sum(engs) / n_posts
        avg_likes = sum(hashtag_likes.get(tag, [0])) / n_posts
        n_exitosos = sum(1 for e in engs if e >= min_engagement)
        resultados.append({
            "hashtag": f"#{tag}",
            "n_posts": n_posts,
            "avg_engagement": round(avg_eng, 3),
            "avg_likes": round(avg_likes),
            "n_exitosos": n_exitosos,
        })

    # Ordenar por engagement promedio × frecuencia (score combinado)
    resultados.sort(key=lambda x: x["avg_engagement"] * x["n_posts"], reverse=True)
    top_resultados = resultados[:top]

    tabla = Table(
        title=f"Top {top} hashtags — {', '.join('@' + c.lstrip('@') for c in cuentas)}",
        header_style="bold cyan",
        show_lines=True,
    )
    tabla.add_column("#", width=3)
    tabla.add_column("Hashtag", style="bold cyan")
    tabla.add_column("Posts", width=7)
    tabla.add_column("Avg. Eng.", width=10)
    tabla.add_column("Avg. Likes", width=11)
    tabla.add_column("Posts exitosos", width=14)

    for i, r in enumerate(top_resultados, 1):
        tabla.add_row(
            str(i),
            r["hashtag"],
            str(r["n_posts"]),
            f"{r['avg_engagement']:.2f}%",
            f"{r['avg_likes']:,}",
            str(r["n_exitosos"]),
        )
    console.print(tabla)

    console.print(
        f"\n[dim]Analizadas {cuentas_procesadas} cuentas · "
        f"min_engagement={min_engagement}% · {len(hashtag_engagement)} hashtags únicos[/dim]"
    )

    top_tags_str = " ".join(r["hashtag"] for r in top_resultados[:10])
    console.print(f"\n[bold]Top 10 para copiar:[/bold]\n{top_tags_str}")


if __name__ == "__main__":
    app()
