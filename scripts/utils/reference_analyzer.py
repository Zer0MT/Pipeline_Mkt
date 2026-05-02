"""Análisis visual de imágenes de referencia de Instagram via fal.ai Florence-2."""

import json
import os
from pathlib import Path
from typing import Optional

import fal_client

ROOT = Path(__file__).parent.parent.parent

ENDPOINT_FLORENCE = "fal-ai/florence-2-large/image-to-text"
ENDPOINT_FLORENCE_FALLBACK = "fal-ai/florence-2-base/image-to-text"


def analizar_imagen(ruta_o_url: str | Path) -> dict:
    """
    Analiza una imagen con Florence-2 y extrae:
    - Descripción general
    - Tipo de escena (indoor/outdoor, kitchen/studio/etc.)
    - Elementos visuales dominantes
    - Iluminación aparente
    - Composición (ángulo, plano)

    Devuelve un dict estructurado listo para inyectar en campaign_generator.
    """
    if isinstance(ruta_o_url, Path):
        if not ruta_o_url.exists():
            raise FileNotFoundError(f"Imagen no encontrada: {ruta_o_url}")
        url = fal_client.upload_file(str(ruta_o_url))
    else:
        url = str(ruta_o_url)

    # Usamos la tarea DETAILED_CAPTION para máximo detalle
    try:
        resultado = fal_client.run(
            ENDPOINT_FLORENCE,
            arguments={"image_url": url, "task": "<DETAILED_CAPTION>"},
        )
    except Exception:
        resultado = fal_client.run(
            ENDPOINT_FLORENCE_FALLBACK,
            arguments={"image_url": url, "task": "<DETAILED_CAPTION>"},
        )

    # fal.ai Florence-2 devuelve el resultado bajo la clave del task o bajo "text"
    results = resultado.get("results", resultado)
    descripcion_raw = (
        results.get("<DETAILED_CAPTION>")
        or results.get("DETAILED_CAPTION")
        or results.get("text")
        or results.get("caption")
        or ""
    )

    return _estructurar_descripcion(descripcion_raw)


def _estructurar_descripcion(descripcion: str) -> dict:
    """Convierte la descripción en lenguaje natural de Florence-2 a estructura de referencia visual."""
    desc_lower = descripcion.lower()

    # Detectar tipo de escena
    tipo_escena = "estudio"
    if any(x in desc_lower for x in ["kitchen", "cocina", "cooking", "food", "pan", "stove"]):
        tipo_escena = "cocina"
    elif any(x in desc_lower for x in ["outdoor", "garden", "field", "nature", "forest"]):
        tipo_escena = "exterior"
    elif any(x in desc_lower for x in ["bathroom", "baño", "sink", "vanity"]):
        tipo_escena = "baño"
    elif any(x in desc_lower for x in ["table", "desk", "counter", "surface"]):
        tipo_escena = "mesa/encimera"

    # Detectar iluminación
    iluminacion = "artificial"
    if any(x in desc_lower for x in ["natural light", "sunlight", "window", "daylight", "sunlit"]):
        iluminacion = "luz natural"
    elif any(x in desc_lower for x in ["warm", "golden", "warm light", "candlelight"]):
        iluminacion = "cálida"
    elif any(x in desc_lower for x in ["dark", "moody", "dramatic"]):
        iluminacion = "dramática"

    # Detectar ángulo
    angulo = "nivel de mesa"
    if any(x in desc_lower for x in ["overhead", "top view", "bird's eye", "flat lay", "from above"]):
        angulo = "overhead / cenital"
    elif any(x in desc_lower for x in ["close", "macro", "closeup", "detail"]):
        angulo = "primer plano / macro"
    elif any(x in desc_lower for x in ["wide", "panoramic", "establishing"]):
        angulo = "plano abierto"
    elif any(x in desc_lower for x in ["45", "diagonal", "angled"]):
        angulo = "45° diagonal"

    return {
        "descripcion_florence": descripcion,
        "tipo_escena": tipo_escena,
        "iluminacion": iluminacion,
        "angulo": angulo,
        "resumen_escena": descripcion[:200] if descripcion else "",
    }


def analizar_lote(
    rutas: list[Path],
    verbose: bool = False,
    max_imagenes: int = 20,
) -> list[dict]:
    """
    Analiza un lote de imágenes y devuelve una lista de análisis estructurados.
    Limita a max_imagenes para no exceder cuotas.
    """
    resultados = []
    rutas_a_analizar = rutas[:max_imagenes]

    for i, ruta in enumerate(rutas_a_analizar, 1):
        if verbose:
            print(f"[reference_analyzer] Analizando {i}/{len(rutas_a_analizar)}: {ruta.name}")
        try:
            analisis = analizar_imagen(ruta)
            analisis["archivo"] = ruta.name
            resultados.append(analisis)
        except Exception as e:
            if verbose:
                print(f"[reference_analyzer] Error en {ruta.name}: {e}")

    return resultados


def sintetizar_estilo(analisis_lista: list[dict]) -> dict:
    """
    Sintetiza múltiples análisis en un perfil de estilo visual para la marca.
    Devuelve un dict compatible con el campo referencias_instagram del brand-kit.
    """
    if not analisis_lista:
        return {"escenas_exitosas": [], "tipo_escena_dominante": "", "iluminacion_dominante": ""}

    # Contar frecuencias
    tipos: dict[str, int] = {}
    iluminaciones: dict[str, int] = {}
    angulos: dict[str, int] = {}

    for a in analisis_lista:
        t = a.get("tipo_escena", "")
        tipos[t] = tipos.get(t, 0) + 1
        il = a.get("iluminacion", "")
        iluminaciones[il] = iluminaciones.get(il, 0) + 1
        ang = a.get("angulo", "")
        angulos[ang] = angulos.get(ang, 0) + 1

    tipo_dominante = max(tipos, key=tipos.get) if tipos else ""  # type: ignore[arg-type]
    ilum_dominante = max(iluminaciones, key=iluminaciones.get) if iluminaciones else ""  # type: ignore[arg-type]
    angulo_dominante = max(angulos, key=angulos.get) if angulos else ""  # type: ignore[arg-type]

    # Generar frases de escenas exitosas a partir de los análisis
    escenas = [
        f"{a['tipo_escena']} — {a['angulo']} — {a['iluminacion']}: {a['resumen_escena'][:120]}"
        for a in analisis_lista[:8]
        if a.get("resumen_escena")
    ]

    return {
        "tipo_escena_dominante": tipo_dominante,
        "iluminacion_dominante": ilum_dominante,
        "angulo_dominante": angulo_dominante,
        "escenas_exitosas": escenas,
    }


def analizar_carpeta_instagram(
    carpeta: Path,
    verbose: bool = False,
) -> dict:
    """
    Analiza todas las imágenes en una carpeta de referencias de Instagram.
    Retorna el perfil de estilo sintetizado.
    """
    ext_validas = {".jpg", ".jpeg", ".png", ".webp"}
    imagenes = [f for f in sorted(carpeta.iterdir()) if f.is_file() and f.suffix.lower() in ext_validas]

    if not imagenes:
        return {}

    if verbose:
        print(f"[reference_analyzer] Analizando {len(imagenes)} imágenes en {carpeta}")

    analisis = analizar_lote(imagenes, verbose=verbose)
    perfil = sintetizar_estilo(analisis)

    # Guardar análisis detallado
    ruta_json = carpeta / "analisis-estilo.json"
    with ruta_json.open("w", encoding="utf-8") as f:
        json.dump({"perfil": perfil, "analisis_detallado": analisis}, f, ensure_ascii=False, indent=2)

    if verbose:
        print(f"[reference_analyzer] Análisis guardado en {ruta_json}")

    return perfil
