"""Carga y valida el brand-kit.json de una marca."""

import json
from pathlib import Path
from typing import Any


CAMPOS_REQUERIDOS = [
    "version",
    "marca",
    "identidad_visual",
    "paleta_colores",
    "iluminacion_preferida",
    "ambientes_marca",
    "productos",
    "especificaciones_tecnicas",
    "formatos_salida",
    "modelos_recomendados",
]


def cargar_brand_kit(slug_marca: str, base_dir: Path | None = None) -> dict[str, Any]:
    """Carga y valida el brand-kit.json de la marca indicada."""
    if base_dir is None:
        base_dir = Path(__file__).parent.parent.parent

    ruta = base_dir / "marcas" / slug_marca / "brand-kit.json"
    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontró brand-kit.json para '{slug_marca}' en: {ruta}"
        )

    with ruta.open(encoding="utf-8") as f:
        datos: dict[str, Any] = json.load(f)

    _validar(datos, ruta)
    return datos


def _validar(datos: dict[str, Any], ruta: Path) -> None:
    faltantes = [c for c in CAMPOS_REQUERIDOS if c not in datos]
    if faltantes:
        raise ValueError(
            f"brand-kit.json incompleto ({ruta}). Faltan campos: {faltantes}"
        )


def obtener_producto(brand_kit: dict[str, Any], id_producto: str) -> dict[str, Any]:
    """Devuelve el dict del producto con ese id, o lanza ValueError si no existe."""
    for producto in brand_kit.get("productos", []):
        if producto.get("id") == id_producto:
            return producto
    disponibles = [p.get("id") for p in brand_kit.get("productos", [])]
    raise ValueError(
        f"Producto '{id_producto}' no encontrado. Disponibles: {disponibles}"
    )


def obtener_por_ruta(datos: dict[str, Any], ruta: str) -> Any:
    """Navega un dict anidado usando notación de puntos: 'iluminacion_preferida.tipo_principal'."""
    actual: Any = datos
    for clave in ruta.split("."):
        if not isinstance(actual, dict):
            raise KeyError(
                f"No se puede navegar '{ruta}': el valor en '{clave}' no es un dict"
            )
        if clave not in actual:
            raise KeyError(f"Clave '{clave}' no encontrada (ruta: '{ruta}')")
        actual = actual[clave]
    return actual
