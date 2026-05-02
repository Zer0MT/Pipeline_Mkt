"""Genera campañas de Instagram usando Groq API con fallback a YAML y plantilla mínima."""

import hashlib
import json
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent.parent

MODELO_PRIMARIO = "qwen/qwen3-32b"
MODELO_FALLBACK = "llama-3.3-70b-versatile"

RATIO_FORMATOS: dict[str, str] = {
    "carrusel": "4:5",
    "post_unico": "4:5",
    "reel": "9:16",
    "story_set": "9:16",
    "story": "9:16",
    "cuadrado": "1:1",
}

# Términos que indican estética dark/studio — incompatibles con marcas de cocina mexicana
TERMINOS_PROHIBIDOS_KONTEXT = [
    "dark background", "black background", "clean background",
    "studio setup", "dramatic lighting", "plain surface",
    "simple background", "white background", "neutral background",
    "dark surface", "dark counter", "dark editorial", "dark moody",
    "dark kitchen counter", "dark slate",
]

# Pares de patrones que indican uso físicamente incorrecto del producto
# Formato: (patrón_a, patrón_b) — si patrón_a AND patrón_b están presentes, es inválido
# Si patrón_b es "", solo se verifica patrón_a
PATRONES_USO_INCORRECTO: list[tuple[str, str]] = [
    ("sizzling", "pour"),        # aceite vertido sobre comida ya friéndose
    ("sizzling", "pouring"),     # variante de lo anterior
    ("boiling oil", ""),         # el aceite no hierve, se sobrecalienta
    ("oil boiling", ""),         # variante
    ("hot pan", "pour"),         # verter sobre sartén caliente
    ("hot pan", "pouring"),      # variante
    ("hot oil", "pour"),         # verter sobre aceite ya caliente
    ("image 3]", ""),            # referencia a imagen que nunca se sube
    ("image 4]", ""),            # referencia a imagen que nunca se sube
]

# Palabras conectoras que al final de copy_overlay indican truncado
PALABRAS_CONECTOR_TRUNCADO = {
    "sin", "y", "de", "o", "que", "para", "con", "en", "a", "por",
    "una", "un", "el", "la", "los", "las", "es", "al", "del", "pero",
    "más", "ni", "su", "sus", "se", "te", "me", "tu",
}

ANGULOS_VALIDOS = [
    "overhead", "45°", "eye level", "low angle", "top view",
    "close-up", "macro", "wide shot", "three-quarter",
    "bird's eye", "dutch angle", "high angle", "table level",
    "above", "angle", "shot on",
]

# Estructura de posts virales en Instagram México — se inyecta en marcas de comida/cocina
VIRAL_FOOD_INSTAGRAM_MX = """
## ESTRUCTURA DE POSTS VIRALES EN INSTAGRAM FOOD (México 2025-2026)
Posts con mayor engagement en categoría de cocina/freído:
- SLIDE 1 (hook): Resultado visual que detiene el scroll — comida terminada, manos en acción, textura.
  Texto overlay: pregunta directa O dato cultural impactante (máx 5 palabras bold). NO el dato técnico como gancho.
- SLIDE 2: Close-up de resultado — textura crujiente, dorado perfecto, vapor.
  Texto: beneficio tangible y VISUAL ("queda dorado, no grasoso"). El dato técnico como validación, no como gancho.
- SLIDE 3-4: Contexto familiar/cultural — mesa con familia, manos cocinando juntas.
  Texto: emotivo pero con dato concreto como respaldo.
- SLIDE FINAL: CTA claro con producto visible — "Guardalo para el viernes", "Etiquetá a quien cocina en casa".
  Texto: dirección de acción + urgencia suave.
Tipografía en imagen: Anton/Impact bold uppercase para headline, mín 80px, máx 5 palabras.

## ARQUETIPOS DE ESCENA — rendimiento por nivel (México, categoría cocina/freído)
Ordenados de mayor a menor engagement esperado. Son guía creativa, no fórmulas literales:
1. PLATILLO TERMINADO (máximo viral): hero shot del resultado final en plato de barro u ollas tradicionales,
   vapor visible, salsa y acompañamientos reales al lado. Producto en SEGUNDO PLANO fuera de foco.
   Esta imagen DETIENE el scroll porque el hambre visual es el gancho, no el envase.
2. MANOS EN ACCIÓN, SIN ROSTRO: cocina activa — voltear comida, servir, escurrir, sazonar.
   Detalles de autenticidad: mandil floreado, anillo de matrimonio visible, manos trabajadoras reales.
   Sin cara → más universal, cualquier persona se identifica. Alta empatía cultural.
3. MESA FAMILIAR OVERHEAD: toma cenital de mesa festiva con varios platos, manos alcanzando comida,
   mantel bordado, refresco, tortillas, salsas. Producto como INVITADO de la escena, no protagonista.
   Transmite reunión real, domingo, emoción compartida.
4. PRODUCTO + INGREDIENTE CRUDO (bodegón mexicano): envase junto a ingredientes crudos o condimentos
   típicos — molcajete, ajo, tortillas crudas, chiles secos, hierbas frescas. Es la "foto de marca"
   más vendible porque conecta el producto con la cocina real sin mostrar uso incorrecto.
5. PRIMER MORDISCO / TEXTURA: close-up del resultado partiéndose — queso derritiéndose, crujiente
   visible en macro, vapor saliendo del interior. Pura comida fotográfica — máximo apetito visual.
6. BACKSTAGE DE COCINA REAL: sartén humeante en estufa de gas con comida YA FRIÉNDOSE (tortillas o
   carnitas ya dentro), vapor y pequeño splatter de aceite visible. Desorden controlado, cocina viva.
   IMPORTANTE: la comida ya está en el aceite, NO mostrar aceite cayendo sobre comida caliente.

REGLA DE PROTAGONISMO (crítico para engagement):
  Escenas 1, 2, 3, 5 → comida o manos son el HÉROE visual. Producto es testigo y validador en segundo plano.
  Escenas 4, 6 → producto puede aparecer más destacado, siempre con contexto cultural mexicano auténtico.

## TONO DE COPY — categoría comida/cocina, consumidor mexicano
Lo que conecta vs. lo que no:
- SÍ: orgullo culinario de quien ya SABE cocinar, no de quien aprende: "así fríen las que saben"
- SÍ: beneficio tangible y visual: "queda dorado, no grasoso" (no "punto de humo: 230°C" como gancho)
- SÍ: calidez familiar sin cursilería — evitar "tu familia merece lo mejor"
- SÍ: complicidad entre cocineras: "tú ya sabes", "las que saben, saben", "el secreto está en el aceite"
- NO: datos técnicos como argumento principal — funcionan como sello/validación de calidad, no como gancho
Los datos técnicos (temperatura, porcentajes, tiempo) van al cuerpo del texto o como badge visual,
nunca como primera línea del hook.
"""

_TIPOS_COMIDA = {
    "aceite", "freido", "fritura", "alimento", "comida", "cocina",
    "salsa", "condimento", "vinagre", "sabor",
}


def generar_campañas(
    brand_kit: dict,
    producto: dict,
    formatos: list[str],
    verbose: bool = False,
) -> list[dict]:
    """
    Genera campañas completas para Instagram.
    Fallback: Groq primario → Groq fallback → YAML base → plantilla mínima.
    Usa dos llamadas a Groq: escenas (temp=0.85) + refinado de copy (temp=0.55).
    """
    groq_key = os.getenv("GROQ_API_KEY")

    if groq_key:
        prompt_completo = _construir_prompt(brand_kit, producto, formatos)
        prompt_compacto = _construir_prompt(brand_kit, producto, formatos, compacto=True)
        campañas: list[dict] = []

        for modelo in [MODELO_PRIMARIO, MODELO_FALLBACK]:
            for prompt in [prompt_completo, prompt_compacto]:
                try:
                    campañas = _llamar_groq_escenas(prompt, modelo)
                    break
                except Exception as e:
                    es_413 = "413" in str(e) or "too large" in str(e).lower()
                    if verbose:
                        razon = "(prompt reducido)" if prompt is prompt_compacto else ""
                        print(f"[campaign_generator] {modelo} {razon} falló: {e}")
                    if not es_413:
                        break  # error distinto a tamaño — no tiene caso reducir prompt
            if campañas:
                break

        if campañas:
            # Validar instrucciones kontext y regenerar las que no pasen el filtro
            campañas = _validar_y_corregir(campañas, brand_kit, producto, verbose)

            # Segunda llamada: refinar copy con temperatura baja para mayor consistencia de voz
            prompt_copy = _construir_prompt_copy(brand_kit, producto, campañas)
            for modelo in [MODELO_PRIMARIO, MODELO_FALLBACK]:
                try:
                    campañas = _llamar_groq_copy(prompt_copy, modelo, campañas)
                    if verbose:
                        print(f"[campaign_generator] Copy refinado con {modelo} (temp=0.55)")
                    break
                except Exception as e:
                    if verbose:
                        print(f"[campaign_generator] {modelo} (copy) falló: {e}")

            return campañas
    elif verbose:
        print("[campaign_generator] GROQ_API_KEY no encontrada — usando fallback YAML")

    try:
        return _fallback_yaml(brand_kit, producto, formatos)
    except Exception as e:
        if verbose:
            print(f"[campaign_generator] YAML fallback falló: {e}")

    return _fallback_minimo(producto, formatos)


# ---------------------------------------------------------------------------
# Validación y corrección de instrucciones kontext
# ---------------------------------------------------------------------------

def _detectar_uso_incorrecto(instruccion: str) -> list[str]:
    """Detecta patrones de uso físicamente incorrecto del producto en una instrucción kontext."""
    i = instruccion.lower()
    errores = []
    for pat_a, pat_b in PATRONES_USO_INCORRECTO:
        if pat_a in i and (not pat_b or pat_b in i):
            desc = f"'{pat_a}'" + (f" + '{pat_b}'" if pat_b else "")
            errores.append(f"Patrón prohibido: {desc}")
    return errores


def _validar_instruccion_kontext(instruccion: str, brand_kit: dict | None = None) -> bool:
    """Verifica que la instrucción tiene los elementos mínimos de calidad fotográfica
    y no contiene patrones de uso físicamente incorrecto."""
    i = instruccion.lower()

    base_ok = all([
        "keep the product in [image 1]" in i,
        any(x in i for x in ["mm", "f/", "lens"]),
        any(x in i for x in ["light", "lighting", "backlit", "lit"]),
    ])

    # Detectar términos genéricos dark/studio prohibidos
    tiene_prohibidos = any(t in i for t in TERMINOS_PROHIBIDOS_KONTEXT)

    # Detectar uso físicamente incorrecto (aceite sobre sartén caliente, etc.)
    errores_fisicos = _detectar_uso_incorrecto(instruccion)
    tiene_error_fisico = len(errores_fisicos) > 0

    # Ángulo de cámara explícito requerido
    tiene_angulo = any(x in i for x in ANGULOS_VALIDOS)

    # Escenas adicionales prohibidas del brand-kit
    if brand_kit:
        escenas_prohibidas = [e.lower() for e in brand_kit.get("escenas_prohibidas", [])]
        tiene_prohibidos = tiene_prohibidos or any(ep in i for ep in escenas_prohibidas)

    return base_ok and not tiene_prohibidos and not tiene_error_fisico and tiene_angulo


def _regenerar_instruccion(
    instruccion_mala: str,
    slide_rol: str,
    brand_kit: dict,
    producto: dict,
    modelo: str,
) -> str:
    """Llama a Groq para reescribir una instrucción kontext que no pasó la validación."""
    from groq import Groq

    sv = brand_kit.get("sistema_visual_default", {})
    sv_txt = (
        f"Sistema visual: luz={sv.get('paleta_luz','')}. superficie={sv.get('superficie','')}."
        if sv else ""
    )
    nombre_prod = producto.get("nombre", producto.get("id", ""))
    escenas_prohibidas = brand_kit.get("escenas_prohibidas", [])
    prohibidas_txt = ""
    if escenas_prohibidas:
        prohibidas_txt = "PROHIBIDO escenas: " + ", ".join(escenas_prohibidas)

    restricciones_fisicas = producto.get("restricciones_fisicas_uso", [])
    restricciones_txt = ""
    if restricciones_fisicas:
        restricciones_txt = (
            "\nRESTRICCIONES FÍSICAS CRÍTICAS:\n"
            + "\n".join(f"- {r}" for r in restricciones_fisicas)
        )

    prompt = f"""La instrucción kontext para el slide "{slide_rol}" del producto "{nombre_prod}" NO pasa el filtro de calidad.
Instrucción rechazada: "{instruccion_mala}"

Reescríbela cumpliendo TODOS estos criterios:
1. Comenzar EXACTAMENTE con: "Keep the product in [IMAGE 1] exactly as shown, without any modifications."
2. Incluir lente y apertura (ej: "85mm f/1.4", "50mm f/2.8")
3. Fuente de luz específica — luz natural de ventana o dirección concreta (NO "dramatic lighting")
4. Fondo texturado concreto (NO "clean background", NO "studio", NO "plain surface", NO "dark background")
5. Detalle atmosférico (vapor, gotas, chispas, reflexiones, movimiento implícito)
6. Solo referencia [IMAGE 1] — NO uses [IMAGE 2], [IMAGE 3] u otras
{sv_txt}
{prohibidas_txt}
{restricciones_txt}
7. Terminar con: "Vertical portrait 4:5, leave top 250px and bottom 250px clear."

Responde SOLO con JSON: {{"instruccion_kontext": "..."}}"""

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model=modelo,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.85,
        max_tokens=800,
    )
    data = json.loads(response.choices[0].message.content)
    return data.get("instruccion_kontext", instruccion_mala)


def _sintetizar_slide_post_unico(campaña: dict, brand_kit: dict, producto: dict) -> dict:
    """Genera un slide hero sintético para post_unico cuando Groq no lo incluyó."""
    sv = campaña.get("sistema_visual", {}) or brand_kit.get("sistema_visual_default", {})
    copy = campaña.get("copy", {})
    nombre_prod = producto.get("nombre", producto.get("id", ""))
    accion = producto.get("accion_tipica", "usar el producto")

    hook_words = copy.get("hook", "").split()
    copy_overlay = " ".join(hook_words[:5]) if hook_words else "Rendimiento garantizado"

    paleta = sv.get("paleta_luz", "warm natural window light")
    superficie = sv.get("superficie", "rustic wooden table")
    continuidad = sv.get("elemento_continuidad", "golden oil flowing")

    instruccion = (
        f"Keep the product in [IMAGE 1] exactly as shown, without any modifications. "
        f"A hand opens the dosing tap and {accion} into an empty cast iron pan before cooking starts, "
        f"fine amber oil droplets catching warm backlight as the oil coats the cold pan surface. "
        f"Shot on 85mm f/1.4, {paleta}, {superficie} with talavera tile detail behind. "
        f"Thin heat shimmer rising from dry pan, warm amber bokeh from kitchen window behind. "
        f"Vertical portrait 4:5, leave top 250px and bottom 250px clear."
    )

    return {
        "rol": "hero",
        "instruccion_kontext": instruccion,
        "copy_overlay": copy_overlay,
    }


def _validar_y_corregir(
    campañas: list[dict],
    brand_kit: dict,
    producto: dict,
    verbose: bool = False,
) -> list[dict]:
    """Valida instrucciones kontext y regenera las que no pasan el filtro de calidad.
    También sintetiza slides para post_unico cuando Groq los omite."""
    if not os.getenv("GROQ_API_KEY"):
        return campañas

    for campaña in campañas:
        # Sintetizar slide hero si post_unico llegó sin slides
        if campaña.get("tipo") == "post_unico" and not campaña.get("slides"):
            slide_sintetico = _sintetizar_slide_post_unico(campaña, brand_kit, producto)
            campaña["slides"] = [slide_sintetico]
            if verbose:
                print(f"[campaign_generator] Slide hero sintetizado para post_unico '{campaña['nombre']}'")

        for slide in campaña.get("slides", []):
            if slide.get("tipo_generacion", "kontext") != "kontext":
                continue
            instruccion = slide.get("instruccion_kontext", "")

            # Detectar errores físicos antes de validar para dar log informativo
            errores_fisicos = _detectar_uso_incorrecto(instruccion)
            if errores_fisicos and verbose:
                print(
                    f"[campaign_generator] ERROR FÍSICO '{campaña['nombre']}/{slide.get('rol')}': "
                    + ", ".join(errores_fisicos)
                )

            if not _validar_instruccion_kontext(instruccion, brand_kit):
                if verbose and not errores_fisicos:
                    print(
                        f"[campaign_generator] WARN Instruccion pobre: '{campaña['nombre']}/{slide.get('rol')}' -- regenerando..."
                    )
                try:
                    nueva = _regenerar_instruccion(
                        instruccion, slide.get("rol", ""), brand_kit, producto, MODELO_PRIMARIO
                    )
                    slide["instruccion_kontext"] = nueva
                    if verbose:
                        print(f"[campaign_generator] OK Instruccion corregida para '{slide.get('rol')}'")
                except Exception as e:
                    if verbose:
                        print(f"[campaign_generator] No se pudo regenerar: {e}")

            # Validar copy_overlay — detectar texto truncado
            overlay = slide.get("copy_overlay", "")
            palabras = overlay.strip().split()
            if not palabras or (len(palabras) <= 3 and palabras and palabras[-1].lower() in PALABRAS_CONECTOR_TRUNCADO):
                if verbose:
                    print(
                        f"[campaign_generator] WARN copy_overlay truncado '{overlay}' en "
                        f"'{campaña['nombre']}/{slide.get('rol')}' — se elimina"
                    )
                slide["copy_overlay"] = ""

    return campañas


# ---------------------------------------------------------------------------
# Llamadas a Groq
# ---------------------------------------------------------------------------

def _llamar_groq_escenas(prompt: str, modelo: str) -> list[dict]:
    """Primera llamada: genera campañas completas con temperatura alta (creatividad visual)."""
    from groq import Groq

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model=modelo,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.85,
        max_tokens=3500,
    )
    content = response.choices[0].message.content
    data = json.loads(content)
    campañas = data.get("campañas", [])
    if not campañas:
        raise ValueError("La respuesta del LLM no contiene la clave 'campañas'")
    return campañas


def _llamar_groq_copy(prompt: str, modelo: str, campañas_base: list[dict]) -> list[dict]:
    """Segunda llamada: refina el copy con temperatura baja para mayor consistencia de voz de marca."""
    from groq import Groq

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model=modelo,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.55,
        max_tokens=2048,
    )
    content = response.choices[0].message.content
    data = json.loads(content)
    copies = data.get("copies", [])
    if not copies:
        raise ValueError("La respuesta no contiene la clave 'copies'")

    # Merge por nombre de campaña
    copies_por_nombre = {c.get("nombre", ""): c for c in copies}
    for campaña in campañas_base:
        nombre = campaña.get("nombre", "")
        if nombre in copies_por_nombre:
            c = copies_por_nombre[nombre]
            if "copy" in c:
                campaña["copy"] = c["copy"]
            if "prompt_animacion" in c:
                campaña["prompt_animacion"] = c["prompt_animacion"]
            if "canva_design" in c:
                campaña["canva_design"] = c["canva_design"]

    return campañas_base


# ---------------------------------------------------------------------------
# Construcción de prompts
# ---------------------------------------------------------------------------

def _cargar_historial_alto_performance(brand_kit: dict, producto: dict) -> str:
    """Carga campañas con performance='alta' del historial para inyectarlas en el prompt de Groq."""
    slug_marca = brand_kit.get("marca", {}).get("slug", "")
    if not slug_marca:
        return ""
    ruta = ROOT / "marcas" / slug_marca / "historial.jsonl"
    if not ruta.exists():
        return ""
    try:
        entradas_alta = []
        with ruta.open(encoding="utf-8") as f:
            for linea in f:
                entrada = json.loads(linea.strip())
                if entrada.get("performance") == "alta" and entrada.get("campaña"):
                    entradas_alta.append(entrada)
        if not entradas_alta:
            return ""
        txt = "\n## CAMPAÑAS DE ALTO PERFORMANCE (referencia de lo que funciona)\n"
        for e in entradas_alta[-5:]:
            txt += f"- Campaña: {e['campaña']} | Tipo: {e.get('tipo', '')} | Fecha: {e.get('fecha', '')[:10]}\n"
        return txt
    except Exception:
        return ""


def _construir_prompt(brand_kit: dict, producto: dict, formatos: list[str], compacto: bool = False) -> str:
    """
    Prompt principal: genera campañas completas (escenas + copy inicial) con temp=0.85.
    compacto=True omite secciones opcionales para reducir tokens cuando hay error 413.
    """
    marca = brand_kit.get("marca", {})
    identidad = brand_kit.get("identidad_visual", {})
    iluminacion = brand_kit.get("iluminacion_preferida", {})
    ambientes = brand_kit.get("ambientes_marca", {})

    voz = brand_kit.get("voz_marca", brand_kit.get("tono_de_voz", {}))
    voz_tono = voz.get("tono", voz.get("personalidad", ""))
    voz_no_decir = voz.get("no_decir", voz.get("evitar", []))
    voz_ejemplos = voz.get("ejemplos_propios", voz.get("ejemplos_copy", []))

    tipo_producto = producto.get("tipo_producto", "")
    accion_tipica = producto.get("accion_tipica", "")
    usos_tipicos = producto.get("usos_tipicos", [])
    desc_visual = producto.get("descripcion_visual", "")
    nombre_prod = producto.get("nombre", producto.get("id", ""))

    ambientes_lista: list[str] = []
    for items in ambientes.values():
        if isinstance(items, list):
            # compacto: solo 1 ambiente por categoría; normal: 2
            ambientes_lista.extend(items[:1] if compacto else items[:2])

    palabras_estilo = ", ".join(identidad.get("palabras_clave_estilo", []))
    no_decir_str = (
        ", ".join(f'"{p}"' for p in voz_no_decir) if voz_no_decir else "ninguna"
    )
    # compacto: 2 ejemplos de copy; normal: 4
    ejemplos_str = "\n".join(f"  - {e}" for e in voz_ejemplos[:2 if compacto else 4])
    ambientes_str = " | ".join(ambientes_lista[:3 if compacto else 6])

    sv = brand_kit.get("sistema_visual_default", {})
    sistema_visual_txt = ""
    if sv:
        sistema_visual_txt = f"""
## SISTEMA VISUAL FIJO DE MARCA
- Luz: {sv.get('paleta_luz', '')}
- Superficie: {sv.get('superficie', '')}
- Elemento continuidad: {sv.get('elemento_continuidad', '')}
- PROHIBIDO: {', '.join(sv.get('prohibido', []))}
"""

    # Secciones opcionales — omitidas en modo compacto
    prohibidas_txt = ""
    refs_foto_txt = ""
    refs_ig_txt = ""

    if not compacto:
        escenas_prohibidas = brand_kit.get("escenas_prohibidas", [])
        if escenas_prohibidas:
            prohibidas_txt = "\n## ESCENAS PROHIBIDAS\n" + "\n".join(
                f"- {e}" for e in escenas_prohibidas
            )

        refs_foto = identidad.get("referencias_fotograficas", [])
        if refs_foto:
            refs_foto_txt = "\n## REFERENCIAS FOTOGRÁFICAS\n" + "\n".join(
                f"- {r}" for r in refs_foto
            )

        refs_ig = brand_kit.get("referencias_instagram", {})
        if refs_ig.get("escenas_exitosas"):
            refs_ig_txt = "\n## ESCENAS EXITOSAS (Instagram)\n" + "\n".join(
                f"- {e}" for e in refs_ig["escenas_exitosas"][:5]
            )

    # Inyectar estructura viral para marcas de comida/cocina
    viral_txt = ""
    tipo_lower = tipo_producto.lower()
    if any(t in tipo_lower for t in _TIPOS_COMIDA):
        viral_txt = VIRAL_FOOD_INSTAGRAM_MX

    # Inyectar historial de alto performance si existe
    historial_txt = "" if compacto else _cargar_historial_alto_performance(brand_kit, producto)

    # Restricciones físicas de uso del producto (crítico para evitar errores semánticos)
    restricciones_fisicas = producto.get("restricciones_fisicas_uso", [])
    restricciones_txt = ""
    if restricciones_fisicas and not compacto:
        restricciones_str = "\n".join(f"- {r}" for r in restricciones_fisicas)
        restricciones_txt = f"\n## RESTRICCIONES FÍSICAS DE USO (CRÍTICO — viola esto y la imagen es inutilizable)\n{restricciones_str}\n"

    # Temporalidad de escena para productos de aceite/freído
    temporalidad_txt = ""
    if any(t in tipo_lower for t in _TIPOS_COMIDA) and not compacto:
        temporalidad_txt = """
## TEMPORALIDAD DE LA ESCENA (CRÍTICO para aceites — evita imágenes físicamente incorrectas)
- ANTES del freído: mano con grifo dosificador vertiendo aceite en sartén VACÍA o con comida CRUDA sin aceite
- DURANTE el freído: producto en SEGUNDO PLANO, la comida friéndose en PRIMER PLANO
- DESPUÉS del freído: producto como testigo, comida crujiente recién sacada en plato o coladera
- NUNCA: aceite vertido sobre comida ya friéndose o sobre aceite ya caliente
- NUNCA: "sizzling" + "pouring" en la misma instrucción — describe el momento antes o el resultado
"""

    return f"""Genera exactamente 4 campañas de Instagram. Responde ÚNICAMENTE con JSON válido.

## Producto
Nombre: {nombre_prod} | Tipo: {tipo_producto}
Descripción visual: {desc_visual}
Acción típica: {accion_tipica}
Usos: {", ".join(usos_tipicos) if usos_tipicos else "uso general"}

## Marca: {marca.get("nombre", "")}
Estilo visual: {identidad.get("tono_visual", "")}
Palabras clave: {palabras_estilo}
Iluminación: {iluminacion.get("tipo_principal", "")}
Ambientes reales: {ambientes_str}
Voz — tono: {voz_tono}
Voz — NO usar: {no_decir_str}
Copy de referencia:
{ejemplos_str}
{sistema_visual_txt}{prohibidas_txt}{refs_foto_txt}{refs_ig_txt}{restricciones_txt}{temporalidad_txt}{viral_txt}{historial_txt}
## Reglas para instruccion_kontext (CRÍTICO)
- Escríbela SIEMPRE EN INGLÉS. El copy (hook, cuerpo, cta, hashtags) va en ESPAÑOL.
- Comienza EXACTAMENTE con: "Keep the product in [IMAGE 1] exactly as shown, without any modifications."
- Incluye siempre: lente+apertura · ángulo de cámara explícito · fuente de luz específica (no "dramatic lighting") · fondo texturado concreto · detalle atmosférico (vapor, gotas, chispas).
- PROHIBIDO en cualquier instrucción: "dark background", "black background", "clean background", "studio setup", "dramatic lighting", "plain surface", "simple background", "white background", "neutral background". Usan estos términos → la instrucción será rechazada y regenerada.
- PROHIBIDO: combinar "sizzling" + "pour/pouring" — genera escenas físicamente incorrectas de aceite sobre comida caliente.
- Solo referencia [IMAGE 1] — no uses [IMAGE 2], [IMAGE 3] u otras referencias de imagen.
- Termina con: "Vertical portrait 4:5, leave top 250px and bottom 250px clear." (o 9:16 para reel)
- Cada slide de un carrusel: escenario DIFERENTE en composición y ángulo. Paleta de luz y superficie base: iguales.
- El producto siempre visible en el tercio central, sin cortar.

Ejemplo de calidad: "Keep the product in [IMAGE 1] exactly as shown, without any modifications. The Bag-in-Box rests on a rustic wooden table, a hand opens the silver dosing tap and golden oil flows into an empty cast iron pan before cooking starts, fine amber oil droplets suspended in warm backlight, thin steam-like heat shimmer rising from the dry pan. Shot on 85mm f/1.4, soft north window light lateral-left, talavera tile wall in cobalt blue and terracotta behind, warm golden bokeh from familia kitchen. Vertical portrait 4:5, leave top 250px and bottom 250px clear."

## sistema_visual (obligatorio por campaña)
Define uno por campaña con: paleta_luz · superficie · elemento_continuidad · tono_general.
Todos los slides de esa campaña comparten estos valores.

## 4 campañas requeridas
1. Carrusel 4-5 slides (4:5) — beneficio técnico: rendimiento, temperatura, economía
2. Carrusel 4-5 slides (4:5) — lifestyle gastronómico: resultado en el plato, el momento del freído perfecto
3. Reel 1 slide (9:16) + campo "prompt_animacion" con movimiento cinematográfico 4-5s
4. Post único 1 slide (4:5) — acción narrativa de uso real del producto + campo "canva_design"

## JSON requerido
{{"campañas": [
  {{"nombre": "slug", "tipo": "carrusel|reel|post_unico", "formato": "4:5|9:16",
    "descripcion": "una línea",
    "sistema_visual": {{"paleta_luz":"...","superficie":"...","elemento_continuidad":"...","tono_general":"..."}},
    "slides": [{{"rol":"hook","instruccion_kontext":"Keep the product in [IMAGE 1]... Vertical portrait 4:5, leave top 250px and bottom 250px clear.","copy_overlay":"máx 5 palabras"}}],
    "copy": {{"hook":"máx 125 chars","cuerpo":"línea1\\nlínea2","cta":"acción concreta","hashtags":["#1","#2","#3","#4","#5","#6"]}}
  }}
]}}

Para reel añade "prompt_animacion":"descripción del movimiento 4-5s".
Para campaña 4 añade "canva_design":{{"estilo":"expressive-typography","instrucciones":"headline grande bold + sub pequeño + badges.","layout":[{{"zona":"superior","texto":"gancho"}},{{"zona":"centro","lineas":[{{"texto":"VERBO","tamaño":"display","peso":"black"}}]}},{{"zona":"badge_circular","texto":"dato técnico"}}],"tipografia":{{"headline":"Anton o Impact"}},"colores":{{"primario":"#hex","acento":"#hex","texto":"#FFFFFF"}}}}

Reglas de copy: dato concreto en cada frase · máx 6 palabras en imagen · CTAs de guardar/etiquetar/responder.
"""


def _construir_prompt_copy(brand_kit: dict, producto: dict, campañas: list[dict]) -> str:
    """Prompt de refinado de copy con temperatura baja para mayor consistencia de voz de marca."""
    voz = brand_kit.get("voz_marca", brand_kit.get("tono_de_voz", {}))
    voz_tono = voz.get("tono", voz.get("personalidad", ""))
    voz_no_decir = voz.get("no_decir", voz.get("evitar", []))
    voz_ejemplos = voz.get("ejemplos_propios", voz.get("ejemplos_copy", []))

    no_decir_str = ", ".join(f'"{p}"' for p in voz_no_decir) if voz_no_decir else "ninguna"
    ejemplos_str = "\n".join(f"  - {e}" for e in voz_ejemplos[:6])

    nombre_marca = brand_kit.get("marca", {}).get("nombre", "")
    nombre_prod = producto.get("nombre", producto.get("id", ""))

    # Hashtags efectivos de Instagram si los hay
    refs_ig = brand_kit.get("referencias_instagram", {})
    hashtags_efectivos = refs_ig.get("hashtags_efectivos", [])
    hashtags_txt = ""
    if hashtags_efectivos:
        hashtags_txt = f"\nHashtags con mayor engagement en la categoría: {', '.join(hashtags_efectivos[:10])}"

    campañas_resumen = "\n".join(
        f"- nombre: \"{c['nombre']}\" | tipo: {c['tipo']} | slides: {[s.get('rol') for s in c.get('slides', [])]}"
        for c in campañas
    )

    return f"""Reescribe el copy de Instagram para {len(campañas)} campañas de "{nombre_marca}" (producto: {nombre_prod}).
Debes imitar la voz de marca EXACTAMENTE. Prioriza precisión y tono sobre creatividad.

## Voz de marca
Tono: {voz_tono}
NO usar JAMÁS: {no_decir_str}
Copy de referencia — imita ESTE tono:
{ejemplos_str}{hashtags_txt}

## Campañas
{campañas_resumen}

## Reglas
- Hook: máx 125 chars, dato concreto o pregunta directa, en ESPAÑOL
- Cuerpo: 2-3 líneas breves separadas por \\n, en ESPAÑOL
- CTA: acción concreta (guardar, etiquetar, probar, pedir), en ESPAÑOL
- Hashtags: exactamente 6, mezcla categoría + específicos + situacionales
- PROHIBIDO: hipérboles sin datos, promesas vacías, términos genéricos de la lista NO usar

Para reel incluye "prompt_animacion" (movimiento cinematográfico 4-5s).
Para post_unico incluye "canva_design" con layout tipográfico de marca.

## JSON requerido
{{"copies": [
  {{
    "nombre": "slug-campaña",
    "copy": {{"hook":"...","cuerpo":"línea1\\nlínea2","cta":"...","hashtags":["#1","#2","#3","#4","#5","#6"]}},
    "prompt_animacion": "(solo si es reel)",
    "canva_design": {{}}
  }}
]}}
"""


# ---------------------------------------------------------------------------
# Fallbacks YAML y mínimo
# ---------------------------------------------------------------------------

def _fallback_yaml(brand_kit: dict, producto: dict, formatos: list[str]) -> list[dict]:
    ruta_yaml = ROOT / "config" / "campañas.yaml"
    if not ruta_yaml.exists():
        raise FileNotFoundError("config/campañas.yaml no encontrado")

    with ruta_yaml.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)

    tipo = producto.get("tipo_producto", "")
    campañas_base = data.get("campañas_base", {})
    plantillas = campañas_base.get(tipo) or campañas_base.get("generico", [])

    if not plantillas:
        raise ValueError(f"No hay plantillas en campañas.yaml para tipo_producto='{tipo}'")

    return _personalizar_plantillas(plantillas, producto)


def _personalizar_plantillas(plantillas: list[dict], producto: dict) -> list[dict]:
    desc = producto.get("descripcion_visual", "the product")
    resultado = []
    for p in plantillas:
        c = json.loads(json.dumps(p))
        for slide in c.get("slides", []):
            instr = slide.get("instruccion_kontext", "")
            slide["instruccion_kontext"] = instr.replace("{{desc_visual}}", desc)
        resultado.append(c)
    return resultado


def _fallback_minimo(producto: dict, formatos: list[str]) -> list[dict]:
    nombre = producto.get("id", "producto")
    nombre_display = producto.get("nombre", nombre)
    return [
        {
            "nombre": f"{nombre}-presentacion",
            "tipo": "carrusel",
            "formato": "4:5",
            "descripcion": "Campaña básica de presentación de producto",
            "slides": [
                {
                    "rol": "hook",
                    "instruccion_kontext": (
                        "Keep the product in [IMAGE 1] exactly as shown, without any modifications. "
                        "Place it on a weathered wooden surface, shot on 85mm f/2.8, "
                        "soft north window light from the left casting gentle warm shadows, "
                        "subtle steam rising from a nearby warm surface in background, "
                        "shallow depth of field with warm bokeh. "
                        "Vertical portrait 4:5, leave top 250px and bottom 250px clear."
                    ),
                    "copy_overlay": "Conocé el producto",
                },
                {
                    "rol": "contexto",
                    "instruccion_kontext": (
                        "Keep the product in [IMAGE 1] exactly as shown, without any modifications. "
                        "Show it in active use on a rustic kitchen counter, 50mm f/2 lens, "
                        "warm afternoon light from a lateral window, hands interacting with it, "
                        "authentic lived-in kitchen environment with textured walls. "
                        "Vertical portrait 4:5, leave top 250px and bottom 250px clear."
                    ),
                    "copy_overlay": "En su elemento",
                },
                {
                    "rol": "cta",
                    "instruccion_kontext": (
                        "Keep the product in [IMAGE 1] exactly as shown, without any modifications. "
                        "Hero product elevated on a stone or wood pedestal, 85mm f/1.8, "
                        "golden hour backlight from upper-right, warm rim light on product edges, "
                        "textured blurred background with warm tones. "
                        "Vertical portrait 4:5, leave top 250px and bottom 250px clear."
                    ),
                    "copy_overlay": "Disponible ahora",
                },
            ],
            "copy": {
                "hook": f"Conocé {nombre_display}.",
                "cuerpo": "Calidad que se nota desde el primer uso.\nDiseñado para los que no se conforman.",
                "cta": "Disponible en tiendas seleccionadas. Link en bio.",
                "hashtags": ["#calidad", "#producto", "#lifestyle"],
            },
        }
    ]


def hash_brand_kit(brand_kit: dict) -> str:
    contenido = json.dumps(brand_kit, sort_keys=True, ensure_ascii=False)
    return hashlib.md5(contenido.encode()).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Generación de escena para logo como sujeto principal
# ---------------------------------------------------------------------------

def generar_escena_logo(
    brand_kit: dict,
    producto: dict,
    formato: str = "story",
    verbose: bool = False,
) -> dict:
    """
    Genera UNA instrucción kontext para posicionar el logo en una escena
    fotorrealista, llamativa y no genérica.
    """
    prompt = _construir_prompt_logo(brand_kit, producto, formato)
    groq_key = os.getenv("GROQ_API_KEY")

    if groq_key:
        try:
            return _llamar_groq_logo(prompt, MODELO_PRIMARIO)
        except Exception as e:
            if verbose:
                print(f"[campaign_generator] {MODELO_PRIMARIO} fallo: {e}")
        try:
            return _llamar_groq_logo(prompt, MODELO_FALLBACK)
        except Exception as e:
            if verbose:
                print(f"[campaign_generator] {MODELO_FALLBACK} fallo: {e}")
    elif verbose:
        print("[campaign_generator] GROQ_API_KEY no encontrada - usando fallback minimo")

    return _fallback_logo_minimo(producto, formato)


def _llamar_groq_logo(prompt: str, modelo: str) -> dict:
    from groq import Groq

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model=modelo,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.8,
        max_tokens=1200,
    )
    data = json.loads(response.choices[0].message.content)
    if "instruccion_kontext" not in data:
        raise ValueError("Respuesta sin clave 'instruccion_kontext'")
    return data


def _construir_prompt_logo(brand_kit: dict, producto: dict, formato: str) -> str:
    marca = brand_kit.get("marca", {})
    identidad = brand_kit.get("identidad_visual", {})
    ambientes = brand_kit.get("ambientes_marca", {})
    voz = brand_kit.get("voz_marca", brand_kit.get("tono_de_voz", {}))

    nombre_marca = marca.get("nombre", "")
    sector = marca.get("sector", "")
    tono_visual = identidad.get("tono_visual", "")
    palabras_estilo = ", ".join(identidad.get("palabras_clave_estilo", []))
    evitar_visual = ", ".join(identidad.get("evitar", []))
    voz_tono = voz.get("tono", voz.get("personalidad", ""))
    voz_no = ", ".join(voz.get("no_decir", []))

    ambientes_todos: list[str] = []
    for items in ambientes.values():
        if isinstance(items, list):
            ambientes_todos.extend(items)
    ambientes_str = "\n".join(f"  - {a}" for a in ambientes_todos[:10])

    tipo_producto = producto.get("tipo_producto", "")
    accion_tipica = producto.get("accion_tipica", "")

    ratio = {"story": "9:16", "reel": "9:16", "carrusel": "4:5", "post_unico": "4:5"}.get(formato, "4:5")
    orientacion = "vertical 9:16 portrait" if ratio == "9:16" else "vertical 4:5 portrait"

    return f"""Eres un director de fotografía comercial especializado en branding para food service y gastronomía profesional.

Tu tarea: diseñar UNA instrucción para flux-kontext que tome el logo de la marca "{nombre_marca}" como imagen de entrada [IMAGE 1] y lo integre en una escena fotográfica REAL, ESPECÍFICA y LLAMATIVA.

## Marca
Nombre: {nombre_marca}
Sector: {sector}
Tipo de producto: {tipo_producto} — acción típica: {accion_tipica}
Tono visual: {tono_visual}
Estilo: {palabras_estilo}
EVITAR: {evitar_visual}
Voz: {voz_tono}
NO decir: {voz_no}

## Ambientes reales de la marca
{ambientes_str}

## Lo que DEBES hacer
- El logo [IMAGE 1] debe aparecer INTEGRADO en una escena del mundo real — no flotando, no sobre fondo neutro
- Elige una ubicación estratégica: un tercio de la composición, punto focal secundario, en superficie de contexto
- La escena debe contar algo sobre el producto sin que el logo lo explique
- Usa imperfecciones reales: profundidad de campo, vapor, reflexiones, movimiento implícito, luz no perfecta
- Nivel de calidad: editorial de revista gastronómica (Bon Appétit, Lucky Peach, Kinfolk)

## Lo que DEBES evitar — cualquiera de estos invalida la instrucción:
- Fondos neutros, blancos, negros puros o "clean background"
- Estudio fotográfico o "studio setup"
- El logo flotando o sobre superficie genérica
- Iluminación "professional lighting" sin especificar fuente
- "Clean", "minimal", "simple", "modern" sin contexto específico

IMPORTANTE: instruccion_kontext siempre en INGLÉS. Copy en ESPAÑOL.
Formato final: "{orientacion}, leave top 250px and bottom 250px clear for Instagram UI overlay."

## JSON requerido
{{
  "descripcion": "Una línea en español: concepto de la escena y por qué funciona para la marca",
  "ubicacion_logo": "Descripción concisa en español de dónde y cómo aparece el logo",
  "instruccion_kontext": "Keep the logo in [IMAGE 1] exactly as shown, without any modifications to its design or proportions. [descripción de integración en escena real — EN INGLÉS]. {orientacion}, leave top 250px and bottom 250px clear.",
  "copy": {{
    "hook": "Frase en ESPAÑOL máx 125 chars — tono de marca, no genérico",
    "cta": "Acción concreta en ESPAÑOL",
    "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"]
  }}
}}
"""


def _fallback_logo_minimo(producto: dict, formato: str) -> dict:
    ratio = "9:16" if formato in ("story", "reel") else "4:5"
    orientacion = "vertical 9:16 portrait" if ratio == "9:16" else "vertical 4:5 portrait"
    nombre = producto.get("nombre", producto.get("id", "producto"))
    return {
        "descripcion": "Logo en escena de cocina profesional",
        "ubicacion_logo": "Tercio inferior izquierdo sobre superficie de acero",
        "instruccion_kontext": (
            "Keep the logo in [IMAGE 1] exactly as shown, without any modifications to its design or proportions. "
            "The logo appears printed on the side of a stainless steel container sitting on a worn prep counter "
            "in a busy professional kitchen, shallow depth of field, warm tungsten light from the cooking line "
            "in the background, slight steam haze, the kitchen is mid-service with implied motion. "
            "Logo positioned at the lower-left third of the frame. "
            f"{orientacion}, leave top 250px and bottom 250px clear."
        ),
        "copy": {
            "hook": f"{nombre}. El estándar profesional.",
            "cta": "Pedilo en tiendas seleccionadas.",
            "hashtags": ["#cocinaprofesional", "#foodservice", "#gastronomia"],
        },
    }
