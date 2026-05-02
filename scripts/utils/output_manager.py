"""Genera nombres de archivos con nomenclatura consistente y descarga outputs."""

import re
import shutil
from datetime import date
from pathlib import Path

import requests


def _slug(texto: str) -> str:
    """Convierte texto a slug ASCII sin acentos ni caracteres especiales."""
    mapa = str.maketrans("áéíóúàèìòùäëïöüñÁÉÍÓÚÑ", "aeiouaeiouaeiounAEIOUN")
    texto = texto.lower().translate(mapa)
    return re.sub(r"[^a-z0-9]+", "-", texto).strip("-")


def generar_nombre_archivo(
    slug_marca: str,
    id_producto: str,
    nombre_plantilla: str,
    extension: str = "png",
    base_dir: Path | None = None,
) -> Path:
    """Genera una ruta única con formato YYYY-MM-DD_marca_producto_plantilla_v01.ext.

    Incrementa el número de versión automáticamente si el archivo ya existe.
    """
    if base_dir is None:
        base_dir = Path(__file__).parent.parent.parent

    carpeta = base_dir / "marcas" / slug_marca / "outputs"
    carpeta.mkdir(parents=True, exist_ok=True)

    hoy = date.today().isoformat()
    slug_p = _slug(id_producto)
    slug_t = _slug(nombre_plantilla)
    version = 1

    while True:
        nombre = f"{hoy}_{slug_marca}_{slug_p}_{slug_t}_v{version:02d}.{extension}"
        ruta = carpeta / nombre
        if not ruta.exists():
            return ruta
        version += 1


def guardar_desde_url(url: str, ruta_destino: Path, timeout: int = 60) -> Path:
    """Descarga un archivo desde una URL y lo guarda en ruta_destino."""
    respuesta = requests.get(url, timeout=timeout, stream=True)
    respuesta.raise_for_status()
    with ruta_destino.open("wb") as f:
        shutil.copyfileobj(respuesta.raw, f)
    return ruta_destino
