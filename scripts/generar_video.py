"""CLI para animar imágenes existentes como vídeos usando Kling vía fal.ai."""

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

from scripts.utils.brand_loader import cargar_brand_kit, obtener_producto
from scripts.utils.output_manager import generar_nombre_archivo, guardar_desde_url
from scripts.utils.prompt_composer import (
    cargar_plantilla,
    componer_prompt,
    extraer_parametros,
    extraer_seccion_prompt,
)

load_dotenv(ROOT / ".env")

app = typer.Typer(
    help="Anima imágenes existentes como vídeos usando Kling vía fal.ai",
    add_completion=False,
)
console = Console()


def _cargar_modelos() -> dict:
    ruta = ROOT / "config" / "modelos.yaml"
    with ruta.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _resolver_preset(modelos: dict, nombre_preset: str) -> str:
    """Devuelve el prompt_motion del preset de cámara indicado."""
    presets = modelos.get("presets_camara", {})
    if nombre_preset not in presets:
        disponibles = list(presets.keys())
        raise ValueError(
            f"Preset '{nombre_preset}' no encontrado. Disponibles: {disponibles}"
        )
    return presets[nombre_preset]["prompt_motion"]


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
                    f"[yellow]Reintento {intento + 1}/{reintentos - 1} "
                    f"en {espera:.0f}s: {exc}[/yellow]"
                )
                time.sleep(espera)
    raise ultimo_error  # type: ignore[misc]


@app.command()
def generar(
    imagen: str = typer.Option(
        ..., "--imagen", help="Ruta a la imagen base (relativa a la raíz del proyecto o absoluta)"
    ),
    marca: str = typer.Option(..., "--marca", help="Slug de la marca"),
    plantilla: str = typer.Option(
        ..., "--plantilla", help="Nombre de la plantilla de vídeo sin .md"
    ),
    producto: Optional[str] = typer.Option(
        None, "--producto", help="ID del producto en brand-kit (opcional, para placeholders)"
    ),
    preset: Optional[str] = typer.Option(
        None,
        "--preset",
        help="Preset de cámara en modelos.yaml (sobreescribe el prompt de la plantilla)",
    ),
    duracion: Optional[int] = typer.Option(
        None, "--duracion", help="Duración del vídeo en segundos: 5 o 10 (sobreescribe plantilla)"
    ),
) -> None:
    """Anima una imagen existente como vídeo usando Kling vía fal.ai."""
    fal_key = os.getenv("FAL_KEY")
    if not fal_key:
        console.print("[bold red]Error:[/bold red] FAL_KEY no encontrada en .env")
        raise typer.Exit(1)

    # Resolver ruta de la imagen fuente
    ruta_imagen = Path(imagen) if Path(imagen).is_absolute() else ROOT / imagen
    if not ruta_imagen.exists():
        console.print(f"[bold red]Error:[/bold red] Imagen no encontrada: {ruta_imagen}")
        raise typer.Exit(1)

    modelos = _cargar_modelos()
    brand_kit = cargar_brand_kit(marca, ROOT)

    # El producto es opcional — las plantillas de vídeo no requieren datos de producto
    datos_producto: dict = {}
    if producto:
        datos_producto = obtener_producto(brand_kit, producto)

    ruta_plantilla = ROOT / "marcas" / marca / "prompts-maestros" / f"{plantilla}.md"
    if not ruta_plantilla.exists():
        console.print(f"[bold red]Error:[/bold red] Plantilla no encontrada: {ruta_plantilla}")
        raise typer.Exit(1)

    fm, cuerpo = cargar_plantilla(ruta_plantilla)
    prompt_compuesto = componer_prompt(cuerpo, brand_kit, datos_producto)
    prompt_motion = extraer_seccion_prompt(prompt_compuesto)
    params = extraer_parametros(prompt_compuesto)

    # Override de prompt por preset de cámara
    if preset:
        prompt_motion = _resolver_preset(modelos, preset)

    # Parámetros finales de generación
    cfg_kling = modelos.get("video", {}).get("kling-pro", {})
    endpoint: str = cfg_kling.get("endpoint", "fal-ai/kling-video/v2.5/pro/image-to-video")
    coste: float = cfg_kling.get("coste_aprox_usd", 0.35)
    duracion_final: int = duracion or params.get("duracion", 5)
    aspect_ratio: str = params.get("aspect_ratio", "1:1")

    console.print(
        Panel(
            f"[bold]{marca}[/bold] / {plantilla}\nImagen: {ruta_imagen.name}",
            title="[blue]Generando vídeo[/blue]",
            style="blue",
        )
    )
    console.print(f"[cyan]Modelo:[/cyan]        {endpoint}")
    console.print(f"[cyan]Duración:[/cyan]      {duracion_final}s")
    console.print(f"[cyan]Aspect ratio:[/cyan]  {aspect_ratio}")
    console.print(f"[cyan]Coste est.:[/cyan]    ~${coste:.2f} USD")
    if preset:
        console.print(f"[cyan]Preset:[/cyan]        {preset}")
    console.print(f"\n[cyan]Prompt motion:[/cyan]\n{prompt_motion}\n")

    # Subir la imagen a fal.ai para obtener URL pública
    console.print("[yellow]Subiendo imagen a fal.ai...[/yellow]")
    imagen_url: str = _ejecutar_con_reintentos(
        lambda: fal_client.upload_file(str(ruta_imagen))
    )
    console.print(f"[green]✓[/green] Imagen subida")

    # Generar vídeo
    console.print("[yellow]Generando vídeo (puede tardar 2-5 minutos)...[/yellow]")
    inicio = time.time()

    argumentos = {
        "prompt": prompt_motion,
        "image_url": imagen_url,
        "duration": str(duracion_final),
        "aspect_ratio": aspect_ratio,
    }

    resultado = _ejecutar_con_reintentos(
        lambda: fal_client.run(endpoint, arguments=argumentos)
    )

    # Extraer URL del vídeo de la respuesta
    video_data = resultado.get("video") or {}
    url_video: str = (
        video_data.get("url") if isinstance(video_data, dict) else str(video_data)
    )
    if not url_video:
        console.print("[bold red]Error:[/bold red] No se recibió URL de vídeo en la respuesta.")
        raise typer.Exit(1)

    # Guardar vídeo con nomenclatura consistente
    producto_id = producto or "video"
    ruta_destino = generar_nombre_archivo(marca, producto_id, plantilla, "mp4", ROOT)
    guardar_desde_url(url_video, ruta_destino)

    elapsed = time.time() - inicio
    console.print(f"[green]✓[/green] {ruta_destino.name}  ({elapsed:.1f}s)")


@app.command()
def listar_presets() -> None:
    """Muestra todos los presets de movimiento de cámara disponibles."""
    modelos = _cargar_modelos()
    presets = modelos.get("presets_camara", {})
    if not presets:
        console.print("[yellow]No hay presets definidos en config/modelos.yaml[/yellow]")
        return
    from rich.table import Table
    tabla = Table(title="Presets de cámara", header_style="bold cyan")
    tabla.add_column("Nombre", style="cyan")
    tabla.add_column("Descripción")
    tabla.add_column("Prompt motion")
    for nombre, cfg in presets.items():
        tabla.add_row(nombre, cfg.get("descripcion", ""), cfg.get("prompt_motion", ""))
    console.print(tabla)


if __name__ == "__main__":
    app()
