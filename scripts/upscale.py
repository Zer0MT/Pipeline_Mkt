"""CLI para upscaling de imágenes via fal.ai clarity-upscaler."""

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

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from scripts.utils.output_manager import guardar_desde_url

load_dotenv(ROOT / ".env")
app = typer.Typer(help="Upscaling de imágenes via fal.ai clarity-upscaler", add_completion=False)
console = Console(highlight=False)

ENDPOINT_DEFAULT = "fal-ai/clarity-upscaler"


def _cargar_endpoint() -> str:
    ruta = ROOT / "config" / "modelos.yaml"
    if ruta.exists():
        with ruta.open(encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        return cfg.get("imagen", {}).get("clarity-upscaler", {}).get("endpoint", ENDPOINT_DEFAULT)
    return ENDPOINT_DEFAULT


def upscale_imagen(
    ruta: Path,
    factor: int = 2,
    creativity: float = 0.35,
    resemblance: float = 0.85,
    sufijo: str = "_2x",
) -> Optional[Path]:
    """
    Upscala una imagen via fal.ai clarity-upscaler.
    Devuelve la ruta del archivo upscaleado, o None si falla.
    """
    if not ruta.exists():
        console.print(f"[red]Archivo no encontrado: {ruta}[/red]")
        return None

    endpoint = _cargar_endpoint()
    console.print(f"[yellow]Subiendo {ruta.name} para upscaling...[/yellow]")
    url_original: str = fal_client.upload_file(str(ruta))

    argumentos = {
        "image_url": url_original,
        "upscaling_factor": factor,
        "creativity": creativity,
        "resemblance": resemblance,
    }

    console.print(f"[yellow]Upscaling {factor}× con creativity={creativity}, resemblance={resemblance}...[/yellow]")
    inicio = time.time()
    resultado = fal_client.run(endpoint, arguments=argumentos)
    elapsed = time.time() - inicio

    img_data = resultado.get("image") or {}
    url_up: str = img_data.get("url", "") if isinstance(img_data, dict) else str(img_data)
    if not url_up:
        console.print("[red]clarity-upscaler no devolvió URL de imagen.[/red]")
        return None

    ruta_out = ruta.with_name(ruta.stem + sufijo + ruta.suffix)
    guardar_desde_url(url_up, ruta_out)
    console.print(f"[bold green]>[/bold green] {ruta_out.name}  ({elapsed:.1f}s)")
    return ruta_out


@app.command()
def main(
    imagen: str = typer.Argument(..., help="Ruta a la imagen a upscalar"),
    factor: int = typer.Option(2, "--factor", "-f", help="Factor de upscaling (2 o 4)"),
    creativity: float = typer.Option(0.35, "--creativity", help="Creatividad del upscaler (0.0-1.0, menor = más fiel al original)"),
    resemblance: float = typer.Option(0.85, "--resemblance", help="Parecido al original (0.0-1.0)"),
) -> None:
    """Upscala una imagen usando fal.ai clarity-upscaler."""
    if not os.getenv("FAL_KEY"):
        console.print("[bold red]Error:[/bold red] FAL_KEY no encontrada en .env")
        raise typer.Exit(1)

    ruta = Path(imagen)
    if not ruta.is_absolute():
        ruta = ROOT / ruta

    resultado = upscale_imagen(ruta, factor=factor, creativity=creativity, resemblance=resemblance)
    if not resultado:
        raise typer.Exit(1)

    console.print(f"\n[bold green]Listo:[/bold green] {resultado}")


if __name__ == "__main__":
    app()
