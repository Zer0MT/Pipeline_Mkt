"""CLI para generar imágenes de producto usando fal.ai."""

import os
import sys
import time
from pathlib import Path
from typing import Optional

import fal_client
import typer
import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from scripts.utils.brand_loader import cargar_brand_kit, obtener_por_ruta, obtener_producto
from scripts.utils.output_manager import generar_nombre_archivo, guardar_desde_url
from scripts.utils.prompt_composer import (
    cargar_plantilla,
    componer_prompt,
    extraer_parametros,
    extraer_seccion_prompt,
    inyectar_base,
)

load_dotenv(ROOT / ".env")

app = typer.Typer(help="Genera imágenes de producto con fal.ai", add_completion=False)
console = Console()


def _cargar_modelos() -> dict:
    ruta = ROOT / "config" / "modelos.yaml"
    with ruta.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _resolver_endpoint(
    modelos: dict,
    brand_kit: dict,
    modelo_override: Optional[str],
    fm_plantilla: dict,
) -> tuple[str, float]:
    """Devuelve (endpoint, coste_aprox_usd) según prioridad: CLI > brand-kit > fallback."""
    # Prioridad 1: override explícito por CLI (clave en modelos.yaml)
    if modelo_override:
        cfg = modelos.get("imagen", {}).get(modelo_override)
        if not cfg:
            disponibles = list(modelos.get("imagen", {}).keys())
            raise ValueError(
                f"Modelo '{modelo_override}' no encontrado. Disponibles: {disponibles}"
            )
        return cfg["endpoint"], cfg.get("coste_aprox_usd", 0.0)

    # Prioridad 2: referencia al brand-kit desde el frontmatter de la plantilla
    ref = fm_plantilla.get("modelo_recomendado_ref")
    if ref:
        try:
            endpoint_objetivo = obtener_por_ruta(brand_kit, ref)
            for cfg in modelos.get("imagen", {}).values():
                if cfg.get("endpoint") == endpoint_objetivo:
                    return cfg["endpoint"], cfg.get("coste_aprox_usd", 0.0)
            # El endpoint del brand-kit no está en modelos.yaml; usarlo directamente
            return endpoint_objetivo, 0.0
        except (KeyError, TypeError):
            pass

    # Fallback: flux-pro-ultra
    cfg = modelos["imagen"]["flux-pro-ultra"]
    return cfg["endpoint"], cfg.get("coste_aprox_usd", 0.0)


def _ejecutar_con_reintentos(fn, reintentos: int = 3, espera_base: float = 2.0):
    """Ejecuta fn con backoff exponencial ante fallos de red o API."""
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


def _resolver_ruta_imagen(ruta_str: str) -> Path:
    """Resuelve una ruta de imagen como absoluta o relativa al ROOT."""
    p = Path(ruta_str)
    return p if p.is_absolute() else ROOT / ruta_str


def _subir_imagen(ruta: Path, etiqueta: str) -> str:
    """Sube una imagen a fal.ai y devuelve la URL. Valida existencia primero."""
    if not ruta.exists():
        raise FileNotFoundError(f"Imagen '{etiqueta}' no encontrada: {ruta}")
    console.print(f"[yellow]Subiendo {etiqueta} ({ruta.name})...[/yellow]")
    url: str = _ejecutar_con_reintentos(lambda: fal_client.upload_file(str(ruta)))
    console.print(f"[green]✓[/green] {etiqueta} subida · [cyan]{ruta.name}[/cyan]")
    return url


@app.command()
def generar(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca (ej: aurora-skincare)"),
    producto: str = typer.Option(..., "--producto", help="ID del producto en brand-kit.json"),
    plantilla: str = typer.Option(..., "--plantilla", help="Nombre de la plantilla sin .md"),
    variaciones: int = typer.Option(1, "--variaciones", help="Número de imágenes a generar"),
    modelo: Optional[str] = typer.Option(
        None, "--modelo", help="Clave de modelo en modelos.yaml (sobreescribe brand-kit)"
    ),
    imagen_producto: Optional[str] = typer.Option(
        None,
        "--imagen-producto",
        help="Ruta a imagen del producto (render/foto real). Se pasa como [IMAGE 1] a kontext.",
    ),
    imagen_logo: Optional[str] = typer.Option(
        None,
        "--imagen-logo",
        help="Ruta a imagen del logo. Se pasa como [IMAGE 2] a kontext. Activa flux-kontext-multi automáticamente.",
    ),
    imagen_referencia: Optional[str] = typer.Option(
        None,
        "--imagen-referencia",
        hidden=True,
        help="[Deprecated] Usa --imagen-producto. Alias para compatibilidad.",
    ),
) -> None:
    """Genera imágenes de producto para una marca usando una plantilla de prompt."""
    fal_key = os.getenv("FAL_KEY")
    if not fal_key:
        console.print("[bold red]Error:[/bold red] FAL_KEY no encontrada en .env")
        raise typer.Exit(1)

    # --imagen-referencia es alias deprecated de --imagen-producto
    if imagen_referencia and not imagen_producto:
        console.print(
            "[yellow]Aviso:[/yellow] --imagen-referencia está deprecado, usa --imagen-producto."
        )
        imagen_producto = imagen_referencia

    modelos = _cargar_modelos()
    brand_kit = cargar_brand_kit(marca, ROOT)
    datos_producto = obtener_producto(brand_kit, producto)

    ruta_plantilla = ROOT / "marcas" / marca / "prompts-maestros" / f"{plantilla}.md"
    if not ruta_plantilla.exists():
        console.print(f"[bold red]Error:[/bold red] Plantilla no encontrada: {ruta_plantilla}")
        raise typer.Exit(1)

    fm, cuerpo = cargar_plantilla(ruta_plantilla)

    ruta_base = ROOT / "marcas" / marca / "prompts-maestros" / "plantilla-base.md"
    if ruta_base.exists():
        _, cuerpo_base = cargar_plantilla(ruta_base)
        cuerpo = inyectar_base(cuerpo, cuerpo_base)

    prompt_compuesto = componer_prompt(cuerpo, brand_kit, datos_producto)
    prompt_final = extraer_seccion_prompt(prompt_compuesto)
    params = extraer_parametros(prompt_compuesto)

    # Si hay logo, forzar flux-kontext-multi a menos que el usuario especifique modelo
    if imagen_logo and not modelo:
        modelo = "flux-kontext-multi"

    endpoint, coste_unit = _resolver_endpoint(modelos, brand_kit, modelo, fm)

    console.print(
        Panel(
            f"[bold]{marca}[/bold] / {producto} / {plantilla}",
            title="[blue]Generando imagen[/blue]",
            style="blue",
        )
    )
    console.print(f"[cyan]Modelo:[/cyan]          {endpoint}")
    console.print(f"[cyan]Variaciones:[/cyan]     {variaciones}")
    console.print(f"[cyan]Coste estimado:[/cyan]  ~${coste_unit * variaciones:.3f} USD")
    console.print(f"\n[cyan]Prompt final:[/cyan]\n{prompt_final}\n")

    argumentos = {
        "prompt": prompt_final,
        "num_inference_steps": params.get("num_inference_steps", 30),
        "guidance_scale": params.get("guidance_scale", 3.5),
    }

    cfg_modelo_actual = next(
        (c for c in modelos.get("imagen", {}).values() if c.get("endpoint") == endpoint),
        {},
    )

    # LoRA: se activa automáticamente si el producto lo tiene y el modelo lo soporta
    if cfg_modelo_actual.get("soporta_lora") and datos_producto.get("lora_url"):
        lora_url_prod: str = datos_producto["lora_url"]
        peso_lora: float = datos_producto.get("peso_lora_recomendado", 0.85)
        trigger: str = datos_producto.get("trigger_word_lora") or ""
        argumentos["loras"] = [{"path": lora_url_prod, "scale": peso_lora}]
        if trigger and trigger not in argumentos["prompt"]:
            argumentos["prompt"] = f"{trigger} {argumentos['prompt']}"
        console.print(f"[cyan]LoRA:[/cyan]            activo (scale={peso_lora})")

    # Imágenes de referencia
    if not cfg_modelo_actual.get("soporta_imagen_referencia") and (imagen_producto or imagen_logo):
        console.print(
            "[bold red]Error:[/bold red] El modelo seleccionado no acepta imágenes de referencia.\n"
            "Usa [cyan]--modelo flux-kontext[/cyan], [cyan]--modelo flux-kontext-multi[/cyan] o [cyan]--modelo seedream[/cyan]."
        )
        raise typer.Exit(1)

    if imagen_logo and not imagen_producto:
        console.print(
            "[bold red]Error:[/bold red] --imagen-logo requiere también --imagen-producto."
        )
        raise typer.Exit(1)

    if imagen_logo:
        # Modo multi: producto en [IMAGE 1], logo en [IMAGE 2]
        url_producto = _subir_imagen(_resolver_ruta_imagen(imagen_producto), "imagen-producto")
        url_logo = _subir_imagen(_resolver_ruta_imagen(imagen_logo), "imagen-logo")
        argumentos["image_urls"] = [url_producto, url_logo]
        console.print(
            "[cyan]Referencias:[/cyan]    [IMAGE 1] producto · [IMAGE 2] logo"
        )
    elif imagen_producto:
        # Modo single: solo el producto
        url_producto = _subir_imagen(_resolver_ruta_imagen(imagen_producto), "imagen-producto")
        argumentos["image_url"] = url_producto

    for i in range(1, variaciones + 1):
        console.print(f"[yellow]Variación {i}/{variaciones}...[/yellow]")
        inicio = time.time()

        resultado = _ejecutar_con_reintentos(
            lambda: fal_client.run(endpoint, arguments=argumentos)
        )

        imagenes = resultado.get("images") or []
        if isinstance(imagenes, dict):
            imagenes = [imagenes]

        for imagen in imagenes:
            url: str = imagen["url"] if isinstance(imagen, dict) else imagen
            ext = "jpg" if url.lower().endswith(".jpg") else "png"
            ruta_destino = generar_nombre_archivo(marca, producto, plantilla, ext, ROOT)
            guardar_desde_url(url, ruta_destino)
            elapsed = time.time() - inicio
            console.print(f"[green]✓[/green] {ruta_destino.name}  ({elapsed:.1f}s)")


if __name__ == "__main__":
    app()
