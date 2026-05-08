"""CLI unificado para generar campañas visuales completas de Instagram."""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import fal_client
import typer
import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from scripts.utils.brand_loader import cargar_brand_kit, obtener_producto
from scripts.utils.campaign_generator import generar_campañas, hash_brand_kit
from scripts.utils.output_manager import generar_nombre_archivo, guardar_desde_url

load_dotenv(ROOT / ".env")
app = typer.Typer(help="Genera campañas de Instagram completas con IA", add_completion=False)
console = Console(highlight=False)

OK = "[bold green]>[/bold green]"

TAMAÑO_RATIO: dict[str, dict] = {
    "4:5": {"width": 1080, "height": 1350},
    "9:16": {"width": 1080, "height": 1920},
    "1:1": {"width": 1080, "height": 1080},
}

FORMATO_RATIO: dict[str, str] = {
    "carrusel": "4:5",
    "post_unico": "4:5",
    "reel": "9:16",
    "story": "9:16",
    "cuadrado": "1:1",
}

# num_inference_steps diferenciado por rol de slide
STEPS_POR_ROL: dict[str, int] = {
    "hook": 40,
    "hero": 40,
    "contexto": 32,
    "detalle": 32,
    "beneficio": 28,
    "cta": 25,
    "cierre": 25,
}

# flux-kontext-max para slides críticos de mayor adherencia al prompt
ENDPOINT_POR_ROL: dict[str, str] = {
    "hook": "flux-kontext-max",
    "hero": "flux-kontext-max",
}

# seedream para escenas con personas/manos/lifestyle — mejor anatomía
ENDPOINT_POR_ESCENA_TIPO: dict[str, str] = {
    "personas": "seedream",
    "lifestyle": "seedream",
    "familia": "seedream",
    "manos": "seedream",
    "accion": "seedream",
}


def _cargar_modelos() -> dict:
    ruta = ROOT / "config" / "modelos.yaml"
    with ruta.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _ejecutar_con_reintentos(fn, reintentos: int = 3, espera_base: float = 2.0):
    ultimo_error: Exception | None = None
    for intento in range(reintentos):
        try:
            return fn()
        except Exception as exc:
            ultimo_error = exc
            if intento < reintentos - 1:
                espera = espera_base * (2 ** intento)
                console.print(
                    f"[yellow]Error (intento {intento + 1}/{reintentos}): {exc}. "
                    f"Reintentando en {espera:.0f}s...[/yellow]"
                )
                time.sleep(espera)
    raise ultimo_error  # type: ignore[misc]


def _buscar_referencias(slug_marca: str) -> Optional[Path]:
    """Auto-detecta la primera imagen de producto en referencias/producto/."""
    ext_validas = {".jpg", ".jpeg", ".png", ".webp"}
    carpeta_producto = ROOT / "marcas" / slug_marca / "referencias" / "producto"
    if carpeta_producto.exists():
        for f in sorted(carpeta_producto.iterdir()):
            if f.is_file() and f.suffix.lower() in ext_validas:
                return f
    return None


def _obtener_campañas(
    slug_marca: str,
    brand_kit: dict,
    datos_producto: dict,
    formatos: list[str],
    refresh: bool,
) -> list[dict]:
    """Carga campañas del cache o las genera con Groq/YAML si no existen o --refresh."""
    ruta_cache = ROOT / "marcas" / slug_marca / "escenas-cache.json"
    id_producto = datos_producto.get("id", "")
    hash_actual = hash_brand_kit(brand_kit)

    if not refresh and ruta_cache.exists():
        with ruta_cache.open(encoding="utf-8") as f:
            cache = json.load(f)
        if (
            cache.get("brand_kit_hash") == hash_actual
            and id_producto in cache.get("campañas", {})
        ):
            console.print(f"{OK} Campañas cargadas desde cache local")
            return cache["campañas"][id_producto]["campañas"]

    console.print("[yellow]Generando campañas con IA...[/yellow]")
    nuevas = generar_campañas(brand_kit, datos_producto, formatos, verbose=True)

    cache_existente: dict = {}
    if ruta_cache.exists():
        with ruta_cache.open(encoding="utf-8") as f:
            cache_existente = json.load(f)

    if cache_existente.get("brand_kit_hash") != hash_actual:
        cache_existente = {"brand_kit_hash": hash_actual, "campañas": {}}

    cache_existente.setdefault("campañas", {})[id_producto] = {
        "generado_en": datetime.now().isoformat(),
        "campañas": nuevas,
    }

    with ruta_cache.open("w", encoding="utf-8") as f:
        json.dump(cache_existente, f, ensure_ascii=False, indent=2)

    console.print(f"{OK} {len(nuevas)} campañas generadas y guardadas en cache")
    return nuevas


def _mostrar_menu(campañas: list[dict]) -> None:
    tabla = Table(title="Campañas disponibles", header_style="bold cyan", show_lines=True)
    tabla.add_column("#", style="bold", width=4)
    tabla.add_column("Tipo", style="cyan", width=12)
    tabla.add_column("Nombre", style="white")
    tabla.add_column("Slides", width=7)
    tabla.add_column("Ratio", width=6)
    tabla.add_column("Descripcion", style="dim")

    for i, c in enumerate(campañas, 1):
        tabla.add_row(
            str(i),
            c.get("tipo", ""),
            c.get("nombre", ""),
            str(len(c.get("slides", []))),
            c.get("formato", "4:5"),
            c.get("descripcion", ""),
        )
    console.print(tabla)


def _subir_imagen(ruta: Path, etiqueta: str) -> str:
    if not ruta.exists():
        raise FileNotFoundError(f"Imagen '{etiqueta}' no encontrada: {ruta}")
    console.print(f"[yellow]Subiendo {etiqueta} ({ruta.name})...[/yellow]")
    url: str = _ejecutar_con_reintentos(lambda: fal_client.upload_file(str(ruta)))
    console.print(f"{OK} {etiqueta} subida · [cyan]{ruta.name}[/cyan]")
    return url


def _guardar_canva_data(campaña: dict, rutas: list[Path], urls: list[str], slug_marca: str, variaciones: int) -> None:
    """Guarda canva-data.json con copy_overlay, sistema_visual, canva_design y rutas por slide para el pipeline de Canva."""
    slides = campaña.get("slides", [])
    slides_data = []
    for idx, slide in enumerate(slides):
        grupo_rutas = rutas[idx * variaciones:(idx + 1) * variaciones]
        grupo_urls = urls[idx * variaciones:(idx + 1) * variaciones]
        slides_data.append({
            "index": idx + 1,
            "rol": slide.get("rol", ""),
            "copy_overlay": slide.get("copy_overlay", ""),
            "tipo_generacion": slide.get("tipo_generacion", "kontext"),
            "imagenes": [r.name for r in grupo_rutas],
            "url_publica": grupo_urls[0] if grupo_urls else "",
        })

    data = {
        "generado_en": datetime.now().isoformat(),
        "campaña": campaña.get("nombre", ""),
        "tipo": campaña.get("tipo", ""),
        "formato": campaña.get("formato", "4:5"),
        "sistema_visual": campaña.get("sistema_visual", {}),
        "canva_design": campaña.get("canva_design", {}),
        "slides": slides_data,
        "copy": campaña.get("copy", {}),
    }

    nombre_archivo = f"canva-data-{campaña.get('nombre', 'campaña')}.json"
    ruta_out = ROOT / "marcas" / slug_marca / "outputs" / nombre_archivo
    ruta_out.parent.mkdir(parents=True, exist_ok=True)
    with ruta_out.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    console.print(f"{OK} Canva data: [cyan]{nombre_archivo}[/cyan]")


def _generar_imagenes_campaña(
    campaña: dict,
    slug_marca: str,
    id_producto: str,
    img_producto: Path,
    variaciones: int,
    formato_cli: str = "carrusel",
) -> list[Path]:
    """Genera todas las imágenes de los slides de una campaña.

    Soporta dos modos por slide:
    - tipo_generacion: "kontext" (default) — flux-kontext con [IMAGE 1] del producto
    - tipo_generacion: "libre" — flux-pro-ultra sin imagen de referencia, usa prompt_generacion
    """
    slides = campaña.get("slides", [])
    if not slides:
        return []

    modelos = _cargar_modelos()

    # El ratio del CLI tiene prioridad sobre el de la campaña generada
    ratio_cli = FORMATO_RATIO.get(formato_cli, "4:5")
    ratio = ratio_cli if ratio_cli != "4:5" else campaña.get("formato", "4:5")
    tamaño = TAMAÑO_RATIO.get(ratio, {"width": 1080, "height": 1350})

    endpoint_kontext = modelos["imagen"]["flux-kontext"]["endpoint"]
    endpoint_kontext_max = modelos["imagen"].get("flux-kontext-max", {}).get(
        "endpoint", endpoint_kontext
    )
    endpoint_seedream = modelos["imagen"].get("seedream", {}).get("endpoint", endpoint_kontext)
    endpoint_libre = modelos["imagen"]["flux-pro-ultra"]["endpoint"]

    # Subir imagen de producto solo si algún slide usa kontext
    usa_kontext = any(s.get("tipo_generacion", "kontext") == "kontext" for s in slides)
    url_producto: str = ""
    if usa_kontext:
        url_producto = _subir_imagen(img_producto, "imagen-producto")

    rutas_generadas: list[Path] = []
    urls_generadas: list[str] = []

    for idx, slide in enumerate(slides, 1):
        tipo_gen = slide.get("tipo_generacion", "kontext")
        console.print(
            f"\n[bold]Slide {idx}/{len(slides)}[/bold] — [cyan]{slide.get('rol', '')}[/cyan]"
            f"  [dim magenta][{tipo_gen}][/dim magenta]"
        )

        if tipo_gen == "libre":
            prompt = slide.get("prompt_generacion", slide.get("instruccion_kontext", ""))
            preview = prompt[:110] + "..." if len(prompt) > 110 else prompt
            console.print(f"[dim]{preview}[/dim]")
            steps = STEPS_POR_ROL.get(slide.get("rol", ""), slide.get("num_inference_steps", 28))
            argumentos: dict = {
                "prompt": prompt,
                "num_inference_steps": steps,
                "guidance_scale": slide.get("guidance_scale", 3.5),
                "image_size": tamaño,
                "num_images": variaciones,
            }
            endpoint = endpoint_libre
        else:
            instruccion = slide.get("instruccion_kontext", "")
            # Mejora 1: inyectar sistema_visual como prefijo para coherencia entre slides
            sv = campaña.get("sistema_visual", {})
            if sv:
                sv_prefix = (
                    f"Visual system: {sv.get('paleta_luz', '')}. "
                    f"Surface: {sv.get('superficie', '')}. "
                    f"Continuity: {sv.get('elemento_continuidad', '')}. "
                )
                instruccion = sv_prefix + instruccion
            preview = instruccion[:110] + "..." if len(instruccion) > 110 else instruccion
            console.print(f"[dim]{preview}[/dim]")
            # Mejora 6: steps diferenciados por rol del slide
            steps = STEPS_POR_ROL.get(slide.get("rol", ""), 28)
            argumentos = {
                "prompt": instruccion,
                "image_url": url_producto,
                "num_inference_steps": steps,
                "guidance_scale": 3.5,
                "image_size": tamaño,
                "num_images": variaciones,
            }
            # Routing de endpoint por escena_tipo y rol del slide
            rol = slide.get("rol", "")
            escena_tipo = slide.get("escena_tipo", "")
            if escena_tipo in ENDPOINT_POR_ESCENA_TIPO:
                # seedream v4/edit: usa image_urls (lista) y no acepta num_inference_steps/guidance_scale
                endpoint = endpoint_seedream
                argumentos = {
                    "prompt": instruccion,
                    "image_urls": [url_producto],
                    "image_size": tamaño,
                    "num_images": variaciones,
                }
                console.print(f"[dim magenta][seedream — escena {escena_tipo}][/dim magenta]")
            elif rol in ENDPOINT_POR_ROL:
                endpoint = endpoint_kontext_max
                console.print(f"[dim magenta][kontext-max — slide {rol}][/dim magenta]")
            else:
                endpoint = endpoint_kontext

        inicio = time.time()
        args_snap, ep_snap = argumentos, endpoint
        resultado = _ejecutar_con_reintentos(
            lambda a=args_snap, e=ep_snap: fal_client.run(e, arguments=a)
        )
        elapsed = time.time() - inicio

        imagenes = resultado.get("images") or []
        if isinstance(imagenes, dict):
            imagenes = [imagenes]

        nombre_plantilla = f"{campaña['nombre']}-s{idx}"
        for img in imagenes:
            url: str = img["url"] if isinstance(img, dict) else img
            ext = "jpg" if url.lower().endswith(".jpg") else "png"
            ruta = generar_nombre_archivo(slug_marca, id_producto, nombre_plantilla, ext, ROOT)
            guardar_desde_url(url, ruta)
            rutas_generadas.append(ruta)
            urls_generadas.append(url)
            console.print(f"{OK} {ruta.name}  ({elapsed:.1f}s)")

    _guardar_canva_data(campaña, rutas_generadas, urls_generadas, slug_marca, variaciones)
    return rutas_generadas


def _generar_imagen_logo(
    escena: dict,
    slug_marca: str,
    id_producto: str,
    img_logo: Path,
    variaciones: int,
    formato: str,
) -> list[Path]:
    """Genera 1 imagen usando el logo como [IMAGE 1] con la escena decidida por Groq."""
    modelos = _cargar_modelos()
    ratio = FORMATO_RATIO.get(formato, "4:5")
    tamaño = TAMAÑO_RATIO.get(ratio, {"width": 1080, "height": 1350})
    endpoint = modelos["imagen"]["flux-kontext"]["endpoint"]

    instruccion = escena.get("instruccion_kontext", "")
    descripcion = escena.get("descripcion", "")
    ubicacion = escena.get("ubicacion_logo", "")

    console.print(f"\n[bold]Escena:[/bold] {descripcion}")
    console.print(f"[bold]Logo:[/bold]   {ubicacion}")
    console.print(f"[dim]{instruccion[:120]}...[/dim]" if len(instruccion) > 120 else f"[dim]{instruccion}[/dim]")

    url_logo = _subir_imagen(img_logo, "logo")

    argumentos: dict = {
        "prompt": instruccion,
        "image_url": url_logo,
        "num_inference_steps": 28,
        "guidance_scale": 3.5,
        "image_size": tamaño,
        "num_images": variaciones,
    }

    inicio = time.time()
    resultado = _ejecutar_con_reintentos(
        lambda: fal_client.run(endpoint, arguments=argumentos)
    )
    elapsed = time.time() - inicio

    imagenes = resultado.get("images") or []
    if isinstance(imagenes, dict):
        imagenes = [imagenes]

    rutas: list[Path] = []
    for img in imagenes:
        url: str = img["url"] if isinstance(img, dict) else img
        ext = "jpg" if url.lower().endswith(".jpg") else "png"
        ruta = generar_nombre_archivo(slug_marca, id_producto, "logo-scene", ext, ROOT)
        guardar_desde_url(url, ruta)
        rutas.append(ruta)
        console.print(f"{OK} {ruta.name}  ({elapsed:.1f}s)")
    return rutas


def _generar_reel(
    imagen_hero: Path,
    slug_marca: str,
    id_producto: str,
    prompt_animacion: str,
) -> Optional[Path]:
    """Genera video de reel a partir de la imagen hero usando Kling."""
    modelos = _cargar_modelos()
    cfg_kling = modelos.get("video", {}).get("kling-pro", {})
    endpoint = cfg_kling.get("endpoint", "fal-ai/kling-video/v2.5/pro/image-to-video")
    coste = cfg_kling.get("coste_aprox_usd", 0.35)

    console.print(f"\n[yellow]Generando reel... (~${coste:.2f} USD, puede tardar 2-5 min)[/yellow]")

    url_imagen = _subir_imagen(imagen_hero, "imagen-hero")
    argumentos = {
        "prompt": prompt_animacion,
        "image_url": url_imagen,
        "duration": "5",
        "aspect_ratio": "9:16",
    }

    inicio = time.time()
    resultado = _ejecutar_con_reintentos(
        lambda: fal_client.run(endpoint, arguments=argumentos)
    )
    elapsed = time.time() - inicio

    video_data = resultado.get("video") or {}
    url_video: str = video_data.get("url", "") if isinstance(video_data, dict) else str(video_data)
    if not url_video:
        console.print("[red]No se recibio URL de video en la respuesta.[/red]")
        return None

    ruta = generar_nombre_archivo(slug_marca, id_producto, "reel", "mp4", ROOT)
    guardar_desde_url(url_video, ruta)
    console.print(f"{OK} Reel: {ruta.name}  ({elapsed:.1f}s)")
    return ruta


def _log_historial(
    slug_marca: str,
    campaña: dict,
    rutas_imagenes: list[Path],
    ruta_video: Optional[Path] = None,
) -> None:
    ruta = ROOT / "marcas" / slug_marca / "historial.jsonl"
    entrada = {
        "campaña": campaña.get("nombre"),
        "tipo": campaña.get("tipo"),
        "formato": campaña.get("formato"),
        "fecha": datetime.now().isoformat(),
        "imagenes": [r.name for r in rutas_imagenes],
        "video": ruta_video.name if ruta_video else None,
        "post_url_canva": None,
        "performance": None,
    }
    with ruta.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False) + "\n")


def _mostrar_preview_escenas(campaña: dict) -> bool:
    """Mejora 8: muestra resumen de escenas y pide confirmación antes de gastar créditos."""
    slides = campaña.get("slides", [])
    sv = campaña.get("sistema_visual", {})

    console.print(
        Panel(
            f"[bold]Preview de escenas — {campaña.get('nombre')}[/bold]",
            style="yellow",
        )
    )
    if sv:
        console.print(
            f"[dim]Sistema visual: {sv.get('paleta_luz', '')} · {sv.get('superficie', '')}[/dim]\n"
        )

    tabla = Table(show_header=True, header_style="bold yellow", show_lines=True)
    tabla.add_column("#", width=3)
    tabla.add_column("Rol", width=12)
    tabla.add_column("Overlay", width=18)
    tabla.add_column("Steps", width=6)
    tabla.add_column("Instrucción (extracto)", style="dim")

    for i, slide in enumerate(slides, 1):
        instruccion = slide.get("instruccion_kontext", "")
        extracto = instruccion[60:170] + "..." if len(instruccion) > 170 else instruccion[60:]
        steps = STEPS_POR_ROL.get(slide.get("rol", ""), 28)
        tabla.add_row(str(i), slide.get("rol", ""), slide.get("copy_overlay", ""), str(steps), extracto)

    console.print(tabla)

    while True:
        respuesta = typer.prompt(
            "\n[s] confirmar  [N] cancelar  [1-N] editar escena",
            default="s",
        )
        if respuesta.lower() in ("s", "si", "sí", "y", "yes", ""):
            return True
        if respuesta.lower() in ("n", "no", "cancelar"):
            return False
        if respuesta.isdigit():
            idx = int(respuesta) - 1
            if 0 <= idx < len(slides):
                nueva = typer.prompt(f"Nueva instrucción para slide {int(respuesta)}")
                slides[idx]["instruccion_kontext"] = nueva
                console.print(f"{OK} Slide {int(respuesta)} actualizado.")
                return True
        console.print("[yellow]Respuesta no reconocida. Escribe 's', 'n' o el número de slide a editar.[/yellow]")


def _upscale_imagen(ruta: Path) -> Optional[Path]:
    """Mejora 9: upscaling 2× via fal.ai clarity-upscaler. Devuelve la ruta del archivo upscaleado."""
    modelos = _cargar_modelos()
    endpoint = modelos.get("imagen", {}).get("clarity-upscaler", {}).get(
        "endpoint", "fal-ai/clarity-upscaler"
    )
    url_original = _subir_imagen(ruta, "imagen-para-upscale")
    console.print("[yellow]Upscaling 2×...[/yellow]")
    argumentos = {
        "image_url": url_original,
        "upscaling_factor": 2,
        "creativity": 0.35,
        "resemblance": 0.85,
    }
    inicio = time.time()
    try:
        resultado = _ejecutar_con_reintentos(
            lambda: fal_client.run(endpoint, arguments=argumentos)
        )
    except Exception as e:
        console.print(f"[yellow]Upscaling falló ({e}), imagen original conservada.[/yellow]")
        return None
    elapsed = time.time() - inicio
    img_data = resultado.get("image") or {}
    url_up: str = img_data.get("url", "") if isinstance(img_data, dict) else str(img_data)
    if not url_up:
        console.print("[yellow]Upscaling no devolvió URL, imagen original conservada.[/yellow]")
        return None
    ruta_up = ruta.with_name(ruta.stem + "_2x" + ruta.suffix)
    guardar_desde_url(url_up, ruta_up)
    console.print(f"{OK} Upscaled: {ruta_up.name}  ({elapsed:.1f}s)")
    return ruta_up


def _mostrar_copy(campaña: dict) -> None:
    copy = campaña.get("copy", {})
    if not copy:
        return
    console.print("\n[bold cyan]-- Copy generado --[/bold cyan]")
    console.print(f"[bold]Hook:[/bold]     {copy.get('hook', '')}")
    cuerpo = copy.get("cuerpo", "").replace("\\n", "\n")
    console.print(f"[bold]Cuerpo:[/bold]   {cuerpo}")
    console.print(f"[bold]CTA:[/bold]      {copy.get('cta', '')}")
    console.print(f"[bold]Hashtags:[/bold] {' '.join(copy.get('hashtags', []))}")


@app.command()
def main(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca (ej: aceite-olein)"),
    producto: str = typer.Option(..., "--producto", help="ID del producto en brand-kit.json"),
    campaña: Optional[int] = typer.Option(
        None, "--campana", help="Numero de campana a generar (1-based, del menu)"
    ),
    todas: bool = typer.Option(False, "--todas", help="Genera todas las campañas disponibles"),
    formato: str = typer.Option(
        "carrusel",
        "--formato",
        help="Formato: carrusel (4:5), reel (9:16), story (9:16), post_unico (4:5), cuadrado (1:1)",
    ),
    variaciones: int = typer.Option(
        1,
        "--variaciones",
        help="Variaciones por slide (num_images en una sola request)",
    ),
    refresh: bool = typer.Option(
        False, "--refresh", help="Fuerza regeneracion del cache de campanas"
    ),
    sin_canva: bool = typer.Option(
        False, "--sin-canva", help="Solo genera imagenes, sin instrucciones de Canva"
    ),
    preview: bool = typer.Option(
        False, "--preview", help="Muestra preview de escenas y pide confirmacion antes de generar"
    ),
    upscale: bool = typer.Option(
        False, "--upscale", help="Aplica upscaling 2x a todas las imagenes generadas via clarity-upscaler"
    ),
) -> None:
    """Genera campañas completas de Instagram: imágenes kontext + copy + log."""
    if not os.getenv("FAL_KEY"):
        console.print("[bold red]Error:[/bold red] FAL_KEY no encontrada en .env")
        raise typer.Exit(1)

    brand_kit = cargar_brand_kit(marca, ROOT)
    datos_producto = obtener_producto(brand_kit, producto)

    img_producto = _buscar_referencias(marca)
    if not img_producto:
        console.print(
            f"[bold red]Error:[/bold red] No se encontro imagen en "
            f"marcas/{marca}/referencias/producto/"
        )
        raise typer.Exit(1)

    console.print(
        Panel(
            f"[bold]{marca}[/bold] / {producto}  |  formato: [cyan]{formato}[/cyan]",
            title="[blue]Pipeline de campana[/blue]",
            style="blue",
        )
    )
    console.print(f"[cyan]Imagen producto:[/cyan] {img_producto.name}")

    campañas = _obtener_campañas(marca, brand_kit, datos_producto, [formato], refresh)

    if todas:
        seleccionadas = campañas
    elif campaña is not None:
        idx = campaña - 1
        if idx < 0 or idx >= len(campañas):
            console.print(
                f"[red]Error: campana {campaña} invalida. Hay {len(campañas)} disponibles.[/red]"
            )
            raise typer.Exit(1)
        seleccionadas = [campañas[idx]]
    else:
        _mostrar_menu(campañas)
        seleccion = typer.prompt("\nElige campana", type=int, default=1)
        idx = seleccion - 1
        if idx < 0 or idx >= len(campañas):
            console.print("[red]Seleccion invalida.[/red]")
            raise typer.Exit(1)
        seleccionadas = [campañas[idx]]

    for c in seleccionadas:
        console.print(
            Panel(
                f"[bold]{c.get('nombre')}[/bold]  ({c.get('tipo', '')} · {c.get('formato', '4:5')})\n"
                f"[dim]{c.get('descripcion', '')}[/dim]",
                title="[blue]Generando[/blue]",
                style="blue",
            )
        )

        # Mejora 8: preview de escenas antes de gastar créditos
        if preview:
            confirmado = _mostrar_preview_escenas(c)
            if not confirmado:
                console.print("[yellow]Campaña cancelada por el usuario.[/yellow]")
                continue

        rutas = _generar_imagenes_campaña(
            c, marca, producto, img_producto, variaciones, formato
        )

        # Mejora 9: upscaling automático de imágenes generadas
        if upscale and rutas:
            console.print(f"\n[cyan]Upscaling {len(rutas)} imagen(es)...[/cyan]")
            rutas_up = [_upscale_imagen(r) for r in rutas]
            rutas_final = [u if u else r for u, r in zip(rutas_up, rutas)]
        else:
            rutas_final = rutas

        ruta_video: Optional[Path] = None
        if c.get("tipo") == "reel" and rutas_final and c.get("prompt_animacion"):
            ruta_video = _generar_reel(rutas_final[0], marca, producto, c["prompt_animacion"])

        _log_historial(marca, c, rutas_final, ruta_video)
        _mostrar_copy(c)

        if not sin_canva and rutas_final:
            console.print(
                "\n[bold green]Para armar el post en Canva:[/bold green]\n"
                f"  Di a Claude Code: 'crea el post de la campana {c.get('nombre')} en Canva'\n"
                "  O usa el skill: /post-completo"
            )

    console.print("\n[bold green]Listo![/bold green]")


if __name__ == "__main__":
    app()
