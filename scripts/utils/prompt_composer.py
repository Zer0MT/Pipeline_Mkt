"""Compone prompts resolviendo placeholders desde plantillas .md y brand-kits."""

import random
import re
from pathlib import Path
from typing import Any

import frontmatter
import yaml

from scripts.utils.brand_loader import obtener_por_ruta


# Nombres de placeholders aleatorios → listas del brand-kit de donde pickear
MAPEO_ALEATORIOS: dict[str, list[str]] = {
    "ambiente_seleccionado": [
        "ambientes_marca.interior",
        "ambientes_marca.exterior",
    ],
    "ambiente_interior": ["ambientes_marca.interior"],
    "ambiente_exterior": ["ambientes_marca.exterior"],
    "elemento_recurrente_1": ["ambientes_marca.elementos_recurrentes"],
    "elemento_recurrente_2": ["ambientes_marca.elementos_recurrentes"],
    "elemento_recurrente_3": ["ambientes_marca.elementos_recurrentes"],
    "referencia_estetica": ["identidad_visual.referencias_esteticas"],
}

# Placeholders de paleta → (ruta_lista_en_brand_kit, índice)
MAPEO_PALETA: dict[str, tuple[str, int]] = {
    "paleta.primario_1": ("paleta_colores.primarios", 0),
    "paleta.primario_2": ("paleta_colores.primarios", 1),
    "paleta.primario_3": ("paleta_colores.primarios", 2),
    "paleta.secundario_1": ("paleta_colores.secundarios", 0),
    "paleta.acento_1": ("paleta_colores.acentos", 0),
}


def cargar_plantilla(ruta: Path) -> tuple[dict[str, Any], str]:
    """Parsea frontmatter YAML y cuerpo de texto de una plantilla .md."""
    post = frontmatter.load(str(ruta))
    return dict(post.metadata), post.content


def _aplicar_filtro(valor: Any, filtro: str) -> str:
    """Aplica un filtro de transformación al valor resuelto."""
    nombre = filtro.strip()
    if nombre.startswith("join("):
        sep = nombre[5:-1].strip("\"'")
        return sep.join(str(v) for v in valor) if isinstance(valor, list) else str(valor)
    if nombre == "upper":
        return str(valor).upper()
    if nombre == "lower":
        return str(valor).lower()
    raise ValueError(f"Filtro desconocido: '{filtro}'")


def _resolver_placeholder(
    nombre: str,
    brand_kit: dict[str, Any],
    producto: dict[str, Any],
    usados: dict[str, list[str]],
) -> str:
    """Resuelve un placeholder a su valor final como string."""
    nombre = nombre.strip()
    filtro: str | None = None

    if "|" in nombre:
        nombre, filtro_raw = nombre.split("|", 1)
        nombre = nombre.strip()
        filtro = filtro_raw.strip()

    # 1. Datos del producto: {{producto.descripcion_visual}}
    if nombre.startswith("producto."):
        valor = obtener_por_ruta(producto, nombre[len("producto."):])
        return _aplicar_filtro(valor, filtro) if filtro else str(valor)

    # 2. Paleta con resolución a hex: {{paleta.primario_1}}
    if nombre in MAPEO_PALETA:
        ruta_lista, idx = MAPEO_PALETA[nombre]
        color = obtener_por_ruta(brand_kit, ruta_lista)[idx]
        hex_val: str = color["hex"]
        return _aplicar_filtro(hex_val, filtro) if filtro else hex_val

    # 3. Aleatorios sin repetición entre placeholders del mismo nombre: {{ambiente_seleccionado}}
    if nombre in MAPEO_ALEATORIOS:
        candidatos: list[str] = []
        for ruta in MAPEO_ALEATORIOS[nombre]:
            candidatos.extend(obtener_por_ruta(brand_kit, ruta))
        ya_usados = usados.get(nombre, [])
        disponibles = [c for c in candidatos if c not in ya_usados] or candidatos
        elegido = random.choice(disponibles)
        usados.setdefault(nombre, []).append(elegido)
        return _aplicar_filtro(elegido, filtro) if filtro else elegido

    # 4. Brand-kit con prefijo "marca.": {{marca.identidad_visual.tono_visual}}
    #    El prefijo "marca." es convención de plantilla; la ruta real empieza en la raíz del JSON.
    if nombre.startswith("marca."):
        valor = obtener_por_ruta(brand_kit, nombre[len("marca."):])
        return _aplicar_filtro(valor, filtro) if filtro else str(valor)

    # 5. Navegación directa en brand_kit como fallback
    try:
        valor = obtener_por_ruta(brand_kit, nombre)
        return _aplicar_filtro(valor, filtro) if filtro else str(valor)
    except KeyError as exc:
        raise ValueError(
            f"Placeholder '{{{{{nombre}}}}}' no resuelto: {exc}"
        ) from exc


def componer_prompt(
    cuerpo: str,
    brand_kit: dict[str, Any],
    producto: dict[str, Any],
) -> str:
    """Resuelve todos los placeholders {{...}} en el cuerpo de la plantilla."""
    usados: dict[str, list[str]] = {}
    patron = re.compile(r"\{\{(.+?)\}\}")
    return patron.sub(
        lambda m: _resolver_placeholder(m.group(1), brand_kit, producto, usados),
        cuerpo,
    )


def extraer_seccion_prompt(cuerpo: str) -> str:
    """Extrae el texto bajo '# PROMPT', cortando antes de '# PARAMETROS' si existe."""
    partes = re.split(r"^#\s+PARAMETROS\b", cuerpo, flags=re.MULTILINE)
    seccion = partes[0]
    match = re.search(r"^#\s+PROMPT\s*\n(.*)", seccion, re.MULTILINE | re.DOTALL)
    return match.group(1).strip() if match else seccion.strip()


def extraer_parametros(cuerpo: str) -> dict[str, Any]:
    """Extrae el bloque YAML bajo '# PARAMETROS' como dict."""
    match = re.search(r"^#\s+PARAMETROS\s*\n(.*)", cuerpo, re.MULTILINE | re.DOTALL)
    if not match:
        return {}
    try:
        return yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        return {}


def inyectar_base(cuerpo_principal: str, cuerpo_base: str) -> str:
    """Añade el bloque PROMPT de plantilla-base.md al final del PROMPT principal.

    La inyección ocurre antes de # PARAMETROS para que los parámetros de la
    plantilla principal sigan siendo los que controlan la generación.
    """
    seccion_base = extraer_seccion_prompt(cuerpo_base)
    if not seccion_base:
        return cuerpo_principal

    match = re.search(r"^(#\s+PARAMETROS\b)", cuerpo_principal, re.MULTILINE)
    if match:
        pos = match.start()
        return cuerpo_principal[:pos].rstrip() + "\n" + seccion_base + "\n\n" + cuerpo_principal[pos:]

    return cuerpo_principal.rstrip() + "\n" + seccion_base
