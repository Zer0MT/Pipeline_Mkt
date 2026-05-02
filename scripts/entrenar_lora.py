"""CLI para entrenar LoRAs de producto con fal.ai Flux LoRA Fast Training."""

import json
import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import fal_client
import typer
import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from scripts.utils.brand_loader import cargar_brand_kit, obtener_producto
from scripts.utils.output_manager import guardar_desde_url

load_dotenv(ROOT / ".env")

app = typer.Typer(
    help="Entrena LoRAs de producto usando fal.ai Flux LoRA Fast Training",
    add_completion=False,
)
console = Console()

EXTENSIONES_VALIDAS = {".jpg", ".jpeg", ".png", ".webp"}


def _cargar_modelos() -> dict:
    ruta = ROOT / "config" / "modelos.yaml"
    with ruta.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _validar_imagenes(carpeta: Path, min_imagenes: int) -> list[Path]:
    """Verifica que la carpeta exista y tenga suficientes imágenes válidas."""
    if not carpeta.exists():
        raise FileNotFoundError(f"Carpeta no encontrada: {carpeta}")
    imagenes = [
        f for f in sorted(carpeta.iterdir())
        if f.suffix.lower() in EXTENSIONES_VALIDAS
    ]
    if len(imagenes) < min_imagenes:
        raise ValueError(
            f"Se necesitan al menos {min_imagenes} imágenes para entrenar. "
            f"Encontradas: {len(imagenes)}. Recomendado: 20."
        )
    return imagenes


def _crear_zip(imagenes: list[Path]) -> Path:
    """Empaqueta las imágenes en un ZIP temporal."""
    ruta_zip = Path(tempfile.mktemp(suffix=".zip"))
    with zipfile.ZipFile(ruta_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for img in imagenes:
            zf.write(img, img.name)
    return ruta_zip


def _actualizar_brand_kit(
    slug_marca: str,
    producto_id: str,
    ruta_lora_local: Path,
    lora_url: str,
    trigger_word: str,
) -> None:
    """Escribe los datos del LoRA entrenado en brand-kit.json."""
    ruta_bk = ROOT / "marcas" / slug_marca / "brand-kit.json"
    with ruta_bk.open(encoding="utf-8") as f:
        bk = json.load(f)

    actualizado = False
    for prod in bk.get("productos", []):
        if prod.get("id") == producto_id:
            prod["lora_entrenado"] = str(
                ruta_lora_local.relative_to(ROOT)
            ).replace("\\", "/")
            prod["lora_url"] = lora_url
            prod["trigger_word_lora"] = trigger_word
            actualizado = True
            break

    if not actualizado:
        raise ValueError(f"Producto '{producto_id}' no encontrado en brand-kit.json")

    with ruta_bk.open("w", encoding="utf-8") as f:
        json.dump(bk, f, ensure_ascii=False, indent=2)


def _ejecutar_con_reintentos(fn, reintentos: int = 2, espera_base: float = 10.0):
    """Ejecuta fn con backoff exponencial — espera más larga para trabajos de entrenamiento."""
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


@app.command()
def entrenar(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca"),
    producto: str = typer.Option(..., "--producto", help="ID del producto en brand-kit.json"),
    carpeta_imagenes: str = typer.Option(
        ...,
        "--carpeta-imagenes",
        help="Ruta a la carpeta con las imágenes de entrenamiento (relativa o absoluta)",
    ),
    trigger_word: str = typer.Option(
        ...,
        "--trigger-word",
        help="Palabra trigger del LoRA, en mayúsculas (ej: AURORA_SERUM)",
    ),
    pasos: int = typer.Option(1000, "--pasos", help="Pasos de entrenamiento (default: 1000)"),
) -> None:
    """Entrena un LoRA de producto: empaqueta imágenes, sube a fal.ai, entrena y actualiza brand-kit.json."""
    fal_key = os.getenv("FAL_KEY")
    if not fal_key:
        console.print("[bold red]Error:[/bold red] FAL_KEY no encontrada en .env")
        raise typer.Exit(1)

    modelos = _cargar_modelos()
    cfg_lora = modelos.get("entrenamiento_lora", {}).get("flux-lora", {})
    endpoint: str = cfg_lora.get("endpoint", "fal-ai/flux-lora-fast-training")
    min_imagenes: int = cfg_lora.get("imagenes_min", 10)
    coste_est: float = cfg_lora.get("coste_aprox_usd", 3.0)

    brand_kit = cargar_brand_kit(marca, ROOT)
    obtener_producto(brand_kit, producto)  # valida que el producto existe

    ruta_carpeta = (
        Path(carpeta_imagenes)
        if Path(carpeta_imagenes).is_absolute()
        else ROOT / carpeta_imagenes
    )
    imagenes = _validar_imagenes(ruta_carpeta, min_imagenes)

    console.print(
        Panel(
            f"[bold]{marca}[/bold] / {producto}\nTrigger word: [cyan]{trigger_word}[/cyan]",
            title="[blue]Entrenamiento LoRA[/blue]",
            style="blue",
        )
    )
    console.print(f"[cyan]Imágenes encontradas:[/cyan]  {len(imagenes)}")
    console.print(f"[cyan]Pasos:[/cyan]                 {pasos}")
    console.print(f"[cyan]Endpoint:[/cyan]              {endpoint}")
    console.print(f"[cyan]Coste estimado:[/cyan]        ~${coste_est:.2f} USD")
    console.print(f"[cyan]Tiempo estimado:[/cyan]       5-20 minutos")
    console.print()

    # Paso 1: empaquetar imágenes
    console.print("[yellow]Empaquetando imágenes en ZIP...[/yellow]")
    ruta_zip = _crear_zip(imagenes)
    tam_kb = ruta_zip.stat().st_size / 1024
    console.print(f"[green]✓[/green] ZIP listo: {tam_kb:.0f} KB  ({len(imagenes)} imágenes)")

    # Paso 2: subir ZIP a fal.ai
    console.print("[yellow]Subiendo ZIP a fal.ai...[/yellow]")
    zip_url: str = _ejecutar_con_reintentos(
        lambda: fal_client.upload_file(str(ruta_zip))
    )
    ruta_zip.unlink()
    console.print(f"[green]✓[/green] ZIP subido")

    # Paso 3: lanzar entrenamiento
    console.print("[yellow]Lanzando entrenamiento (5-20 min, no cierres la terminal)...[/yellow]")
    inicio = time.time()

    resultado = _ejecutar_con_reintentos(
        lambda: fal_client.run(
            endpoint,
            arguments={
                "images_data_url": zip_url,
                "trigger_word": trigger_word,
                "steps": pasos,
                "is_style": False,
                "create_masks": True,
            },
        )
    )

    elapsed = time.time() - inicio
    console.print(f"[green]✓[/green] Entrenamiento completado en {elapsed / 60:.1f} min")

    # Paso 4: extraer URL del LoRA resultante
    lora_data = resultado.get("diffusers_lora_file") or {}
    lora_url: str = (
        lora_data.get("url", "") if isinstance(lora_data, dict) else str(lora_data)
    )
    lora_filename: str = (
        lora_data.get("file_name", f"{producto}-lora.safetensors")
        if isinstance(lora_data, dict)
        else "lora.safetensors"
    )

    if not lora_url:
        console.print("[bold red]Error:[/bold red] La respuesta no contiene URL del LoRA.")
        raise typer.Exit(1)

    # Paso 5: descargar el .safetensors
    carpeta_loras = ROOT / "marcas" / marca / "loras"
    carpeta_loras.mkdir(parents=True, exist_ok=True)
    ruta_lora_local = carpeta_loras / lora_filename
    console.print(f"[yellow]Descargando LoRA...[/yellow]")
    guardar_desde_url(lora_url, ruta_lora_local)
    tam_mb = ruta_lora_local.stat().st_size / (1024 * 1024)
    console.print(f"[green]✓[/green] LoRA guardado: {ruta_lora_local.name}  ({tam_mb:.1f} MB)")

    # Paso 6: actualizar brand-kit.json
    _actualizar_brand_kit(marca, producto, ruta_lora_local, lora_url, trigger_word)
    console.print(f"[green]✓[/green] brand-kit.json actualizado")

    console.print(
        f"\n[bold green]Listo.[/bold green] Genera imágenes con el LoRA activo usando --modelo flux-dev:\n"
        f"  python scripts/generar_imagen.py "
        f"--marca {marca} --producto {producto} --plantilla producto-bodegon --modelo flux-dev"
    )


if __name__ == "__main__":
    app()
