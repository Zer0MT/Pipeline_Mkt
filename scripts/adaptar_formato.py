"""Adapta campañas entre formatos: carrusel (4:5) ↔ story (9:16)."""

import json
import os
import sys
import time
from pathlib import Path
from typing import Optional

import fal_client
import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from scripts.utils.brand_loader import cargar_brand_kit
from scripts.utils.output_manager import generar_nombre_archivo, guardar_desde_url

load_dotenv(ROOT / ".env")
app = typer.Typer(help="Adapta campañas entre formatos Instagram", add_completion=False)
console = Console(highlight=False)
OK = "[bold green]>[/bold green]"

TAMAÑO_POR_RATIO = {
    "4:5": {"width": 1080, "height": 1350},
    "9:16": {"width": 1080, "height": 1920},
    "1:1": {"width": 1080, "height": 1080},
}

COPY_POR_FORMATO = {
    "story": "Versión story: copy más corto, máx 3 palabras en overlay, CTA directo (desliza arriba / guarda).",
    "carrusel": "Versión carrusel: copy dividido en slides, primer slide es hook, último es CTA.",
    "reel": "Versión reel: instrucción de movimiento cinematográfico 4-5s añadida.",
}


def _ejecutar_con_reintentos(fn, reintentos: int = 3, espera_base: float = 2.0):
    ultimo_error: Exception | None = None
    for intento in range(reintentos):
        try:
            return fn()
        except Exception as exc:
            ultimo_error = exc
            if intento < reintentos - 1:
                espera = espera_base * (2 ** intento)
                console.print(f"[yellow]Reintentando en {espera:.0f}s...[/yellow]")
                time.sleep(espera)
    raise ultimo_error  # type: ignore[misc]


def _cargar_canva_data(slug_marca: str, nombre_campaña: str) -> Optional[dict]:
    """Busca y carga el canva-data de la campaña indicada."""
    outputs_dir = ROOT / "marcas" / slug_marca / "outputs"
    candidatos = list(outputs_dir.glob(f"canva-data-{nombre_campaña}.json"))
    if not candidatos:
        candidatos = list(outputs_dir.glob("canva-data-*.json"))
        if candidatos:
            console.print(f"[yellow]No se encontró '{nombre_campaña}'. Campañas disponibles:[/yellow]")
            for c in candidatos:
                console.print(f"  - {c.stem.replace('canva-data-', '')}")
        return None
    with candidatos[0].open(encoding="utf-8") as f:
        return json.load(f)


def _construir_instruccion_story(slide: dict, sistema_visual: dict, copy: dict) -> str:
    """Adapta la instrucción kontext de un slide 4:5 a formato story 9:16."""
    instruccion_original = slide.get("instruccion_kontext", "")
    # Reemplazar ratio al final de la instrucción
    instruccion = instruccion_original.replace(
        "Vertical portrait 4:5, leave top 250px and bottom 250px clear.",
        "Vertical 9:16 portrait, leave top 200px and bottom 200px clear for Instagram story UI."
    ).replace(
        "Vertical portrait 4:5,",
        "Vertical 9:16 portrait,"
    )
    # Si no había sufijo de ratio, agregarlo
    if "9:16" not in instruccion:
        instruccion = instruccion.rstrip(".") + ". Vertical 9:16 portrait, leave top 200px and bottom 200px clear."
    return instruccion


def _adaptar_copy_story(copy_original: dict) -> dict:
    """Adapta el copy al formato story: más corto, CTA directo."""
    hook = copy_original.get("hook", "")
    # Truncar hook a máx 60 chars para story
    hook_story = hook[:60] + ("..." if len(hook) > 60 else "")
    cta_original = copy_original.get("cta", "")
    # CTA de story más directo
    cta_story = cta_original.replace("Link en bio.", "Desliza arriba ↑").replace(
        "Link en bio", "Desliza ↑"
    )
    return {
        "hook": hook_story,
        "cuerpo": copy_original.get("cuerpo", ""),
        "cta": cta_story,
        "hashtags": copy_original.get("hashtags", []),
    }


@app.command()
def main(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca (ej: aceite-olein)"),
    campaña: str = typer.Option(..., "--campaña", help="Nombre de la campaña (slug)"),
    de_formato: str = typer.Option("carrusel", "--de", help="Formato origen: carrusel, post_unico"),
    a_formato: str = typer.Option("story", "--a", help="Formato destino: story, reel, carrusel"),
    slide_hero: int = typer.Option(1, "--slide", help="Número de slide a usar como base (1-based)"),
    variaciones: int = typer.Option(1, "--variaciones", help="Variaciones a generar"),
) -> None:
    """Adapta un carrusel existente a otro formato (story 9:16 por defecto).

    Lee el canva-data de la campaña, adapta las instrucciones kontext y el copy
    al nuevo formato, y genera las imágenes con fal.ai.
    """
    if not os.getenv("FAL_KEY"):
        console.print("[bold red]Error:[/bold red] FAL_KEY no encontrada en .env")
        raise typer.Exit(1)

    brand_kit = cargar_brand_kit(marca, ROOT)
    canva_data = _cargar_canva_data(marca, campaña)

    if not canva_data:
        console.print(f"[red]No se encontró canva-data para la campaña '{campaña}'[/red]")
        raise typer.Exit(1)

    console.print(
        Panel(
            f"[bold]{marca}[/bold] / {campaña}\n"
            f"Adaptando [cyan]{de_formato}[/cyan] → [bold cyan]{a_formato}[/bold cyan]",
            title="[blue]Adaptar formato[/blue]",
            style="blue",
        )
    )

    slides = canva_data.get("slides", [])
    sistema_visual = canva_data.get("sistema_visual", {})
    copy_original = canva_data.get("copy", {})

    if not slides:
        console.print("[red]No hay slides en el canva-data.[/red]")
        raise typer.Exit(1)

    # Seleccionar slide hero
    idx_hero = min(slide_hero - 1, len(slides) - 1)
    slide_base = slides[idx_hero]

    console.print(f"\n[bold]Slide base:[/bold] #{slide_hero} — {slide_base.get('rol', '')}")
    console.print(f"[bold]Overlay original:[/bold] {slide_base.get('copy_overlay', '')}")

    # Buscar imagen del slide hero en outputs
    imagenes_slide = slide_base.get("imagenes", [])
    if not imagenes_slide:
        console.print("[red]El slide base no tiene imágenes generadas.[/red]")
        console.print("[dim]Genera la campaña con crear_post.py antes de adaptar.[/dim]")
        raise typer.Exit(1)

    ruta_imagen = ROOT / "marcas" / marca / "outputs" / imagenes_slide[0]
    if not ruta_imagen.exists():
        console.print(f"[red]Imagen no encontrada: {ruta_imagen}[/red]")
        raise typer.Exit(1)

    # Determinar ratio destino
    ratio_destino = "9:16" if a_formato in ("story", "reel") else "4:5"
    tamaño = TAMAÑO_POR_RATIO[ratio_destino]

    if a_formato in ("story", "reel"):
        instruccion = _construir_instruccion_story(slide_base, sistema_visual, copy_original)
        copy_nuevo = _adaptar_copy_story(copy_original)
        copy_overlay_nuevo = slide_base.get("copy_overlay", "")
        # Truncar overlay a máx 3 palabras para story
        palabras = copy_overlay_nuevo.split()[:3]
        copy_overlay_nuevo = " ".join(palabras)
    else:
        instruccion = slide_base.get("instruccion_kontext", "")
        copy_nuevo = copy_original

    # Inyectar sistema_visual como prefijo
    if sistema_visual:
        sv_prefix = (
            f"Visual system: {sistema_visual.get('paleta_luz', '')}. "
            f"Surface: {sistema_visual.get('superficie', '')}. "
            f"Continuity: {sistema_visual.get('elemento_continuidad', '')}. "
        )
        instruccion = sv_prefix + instruccion

    console.print(f"\n[dim]{instruccion[:150]}...[/dim]")

    # Subir imagen hero existente
    console.print(f"\n[yellow]Subiendo imagen base ({ruta_imagen.name})...[/yellow]")
    url_imagen: str = _ejecutar_con_reintentos(lambda: fal_client.upload_file(str(ruta_imagen)))
    console.print(f"{OK} Imagen subida")

    # Cargar modelo
    import yaml
    with (ROOT / "config" / "modelos.yaml").open(encoding="utf-8") as f:
        modelos = yaml.safe_load(f)
    endpoint = modelos["imagen"]["flux-kontext"]["endpoint"]

    argumentos = {
        "prompt": instruccion,
        "image_url": url_imagen,
        "num_inference_steps": 30,
        "guidance_scale": 3.5,
        "image_size": tamaño,
        "num_images": variaciones,
    }

    console.print(f"[yellow]Generando versión {a_formato} ({ratio_destino})...[/yellow]")
    inicio = time.time()
    resultado = _ejecutar_con_reintentos(lambda: fal_client.run(endpoint, arguments=argumentos))
    elapsed = time.time() - inicio

    imagenes = resultado.get("images") or []
    if isinstance(imagenes, dict):
        imagenes = [imagenes]

    rutas_generadas: list[Path] = []
    for img in imagenes:
        url: str = img["url"] if isinstance(img, dict) else img
        ext = "jpg" if url.lower().endswith(".jpg") else "png"
        nombre_plantilla = f"{campaña}-{a_formato}-s{slide_hero}"
        ruta = generar_nombre_archivo(marca, campaña, nombre_plantilla, ext, ROOT)
        guardar_desde_url(url, ruta)
        rutas_generadas.append(ruta)
        console.print(f"{OK} {ruta.name}  ({elapsed:.1f}s)")

    # Mostrar copy adaptado
    console.print("\n[bold cyan]-- Copy adaptado --[/bold cyan]")
    console.print(f"[bold]Hook:[/bold]     {copy_nuevo.get('hook', '')}")
    console.print(f"[bold]CTA:[/bold]      {copy_nuevo.get('cta', '')}")
    console.print(f"[bold]Hashtags:[/bold] {' '.join(copy_nuevo.get('hashtags', []))}")
    if a_formato in ("story", "reel"):
        console.print(f"[bold]Overlay:[/bold]  {copy_overlay_nuevo}")

    console.print(f"\n[bold green]Listo![/bold green] {len(rutas_generadas)} imagen(es) generadas en formato {a_formato}.")


if __name__ == "__main__":
    app()
