"""Genera campañas de Instagram usando Claude API (primario) o Groq (fallback) con fallback a YAML."""

import hashlib
import json
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent.parent

# Claude (primario)
MODELO_CLAUDE = "claude-sonnet-4-6"

# Groq (fallback)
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

# Vocabulario genérico que activa el look de IA en imágenes
PALABRAS_RECHAZO_VOCAB = [
    "beautiful", "stunning", "perfect lighting", "professional photo",
    "commercial photography", "studio quality", "vibrant colors",
    "warm and cozy", "bokeh effect",
]

# Instrucciones de vocabulario que se inyectan en el prompt enviado al LLM
VOCABULARIO_PROHIBIDO_KONTEXT = """
## VOCABULARIO PROHIBIDO EN INSTRUCCIONES KONTEXT
Las siguientes palabras activan el look de catálogo IA — NUNCA incluirlas en instrucciones kontext:
beautiful, stunning, perfect, professional photo, high quality, 4K, ultra realistic,
photorealistic, commercial photography, studio quality, warm and cozy, golden hour atmosphere,
bokeh effect, soft focus background, vibrant colors, masterpiece, cinematic lighting (sin especificar fuente),
dramatic lighting, moody lighting, lifestyle photography (sin contexto concreto)

REEMPLAZAR SIEMPRE CON:
- Fuente de luz exacta: "single kitchen window left, noon sun slanting 30 degrees across counter"
- Referencia de cámara real: "shot on Canon EOS R5, 85mm f/2.0, focus on bottle label"
- Publicación de referencia: "Saveur Magazine editorial", "Bon Appétit food photography", "Diana Kennedy documentary style"
- Imperfecciones nombradas: "oil droplet on counter surface", "worn grain marks on oak table"
- Estilo documental: "documentary-style", "candid kitchen moment", "unretouched authentic feel"
"""

# Pares de patrones que indican uso físicamente incorrecto del producto
PATRONES_USO_INCORRECTO: list[tuple[str, str]] = [
    ("sizzling", "pour"),
    ("sizzling", "pouring"),
    ("boiling oil", ""),
    ("oil boiling", ""),
    ("hot pan", "pour"),
    ("hot pan", "pouring"),
    ("hot oil", "pour"),
    ("image 3]", ""),
    ("image 4]", ""),
]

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
    Prioridad: Claude API → Groq → YAML base → plantilla mínima.
    Usa dos llamadas al LLM: escenas (temp=0.85) + refinado de copy (temp=0.55).
    """
    claude_key = os.getenv("ANTHROPIC_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")

    if claude_key or groq_key:
        prompt_completo = _construir_prompt(brand_kit, producto, formatos)
        prompt_compacto = _construir_prompt(brand_kit, producto, formatos, compacto=True)
        campañas: list[dict] = []

        # Intento 1: Claude primario
        if claude_key:
            for prompt in [prompt_completo, prompt_compacto]:
                try:
                    campañas = _llamar_claude_escenas(prompt)
                    if verbose:
                        print(f"[campaign_generator] Campañas generadas con Claude ({MODELO_CLAUDE})")
                    break
                except Exception as e:
                    es_413 = "too large" in str(e).lower() or "413" in str(e)
                    if verbose:
                        razon = " (prompt reducido)" if prompt is prompt_compacto else ""
                        print(f"[campaign_generator] Claude{razon} falló: {e}")
                    if not es_413:
                        break

        # Intento 2: Groq fallback si Claude no generó
        if not campañas and groq_key:
            for modelo in [MODELO_PRIMARIO, MODELO_FALLBACK]:
                for prompt in [prompt_completo, prompt_compacto]:
                    try:
                        campañas = _llamar_groq_escenas(prompt, modelo)
                        break
                    except Exception as e:
                        es_413 = "413" in str(e) or "too large" in str(e).lower()
                        if verbose:
                            razon = " (prompt reducido)" if prompt is prompt_compacto else ""
                            print(f"[campaign_generator] {modelo}{razon} falló: {e}")
                        if not es_413:
                            break
                if campañas:
                    break

        if campañas:
            campañas = _validar_y_corregir(campañas, brand_kit, producto, verbose)

            # Segunda llamada: refinar copy con temperatura baja
            prompt_copy = _construir_prompt_copy(brand_kit, producto, campañas)
            copy_refinado = False

            if claude_key:
                try:
                    campañas = _llamar_claude_copy(prompt_copy, campañas)
                    if verbose:
                        print(f"[campaign_generator] Copy refinado con Claude (temp=0.55)")
                    copy_refinado = True
                except Exception as e:
                    if verbose:
                        print(f"[campaign_generator] Claude (copy) falló: {e}")

            if not copy_refinado and groq_key:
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
        print("[campaign_generator] Sin ANTHROPIC_API_KEY ni GROQ_API_KEY — usando fallback YAML")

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
    y no contiene vocabulario genérico de IA ni patrones de uso físicamente incorrecto."""
    i = instruccion.lower()

    base_ok = all([
        "keep the product in [image 1]" in i,
        any(x in i for x in ["mm", "f/", "lens"]),
        any(x in i for x in ["light", "lighting", "backlit", "lit"]),
    ])

    tiene_prohibidos = any(t in i for t in TERMINOS_PROHIBIDOS_KONTEXT)

    # Rechazar vocabulario genérico si no hay anclaje técnico concreto
    if not tiene_prohibidos and any(p in i for p in PALABRAS_RECHAZO_VOCAB):
        tiene_camara_real = any(c in i for c in ["canon", "sony", "85mm", "50mm", "f/1", "f/2"])
        tiene_luz_geometrica = any(l in i for l in ["window", "ventana", "slanting", "lateral", "noon sun", "single light"])
        tiene_apertura = any(a in i for a in ["f/1", "f/2", "f/3", "shallow depth", "depth of field"])
        tiene_estilo_real = any(e in i for e in ["documentary", "editorial", "saveur", "bon app", "candid"])
        if not all([tiene_camara_real, tiene_luz_geometrica, tiene_apertura, tiene_estilo_real]):
            tiene_prohibidos = True

    errores_fisicos = _detectar_uso_incorrecto(instruccion)
    tiene_error_fisico = len(errores_fisicos) > 0
    tiene_angulo = any(x in i for x in ANGULOS_VALIDOS)

    if brand_kit:
        escenas_prohibidas = [e.lower() for e in brand_kit.get("escenas_prohibidas", [])]
        tiene_prohibidos = tiene_prohibidos or any(ep in i for ep in escenas_prohibidas)

    return base_ok and not tiene_prohibidos and not tiene_error_fisico and tiene_angulo


def _regenerar_instruccion(
    instruccion_mala: str,
    slide_rol: str,
    brand_kit: dict,
    producto: dict,
    modelo_groq: str,
) -> str:
    """Reescribe una instrucción kontext deficiente. Usa Claude primero, Groq como fallback."""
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

    claude_key = os.getenv("ANTHROPIC_API_KEY")
    if claude_key:
        try:
            return _llamar_claude_regenerar(prompt)
        except Exception:
            pass

    groq_key = os.getenv("GROQ_API_KEY")
    if groq_key:
        from groq import Groq
        client = Groq(api_key=groq_key)
        response = client.chat.completions.create(
            model=modelo_groq,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.85,
            max_tokens=800,
        )
        data = json.loads(response.choices[0].message.content)
        return data.get("instruccion_kontext", instruccion_mala)

    return instruccion_mala


def _sintetizar_slide_post_unico(campaña: dict, brand_kit: dict, producto: dict) -> dict:
    """Genera un slide hero sintético para post_unico cuando el LLM no lo incluyó."""
    sv = campaña.get("sistema_visual", {}) or brand_kit.get("sistema_visual_default", {})
    copy = campaña.get("copy", {})
    nombre_prod = producto.get("nombre", producto.get("id", ""))
    accion = producto.get("accion_tipica", "usar el producto")

    hook_words = copy.get("hook", "").split()
    copy_overlay = " ".join(hook_words[:5]) if hook_words else "Rendimiento garantizado"

    paleta = sv.get("paleta_luz", "warm natural window light")
    superficie = sv.get("superficie", "rustic wooden table")

    instruccion = (
        f"Keep the product in [IMAGE 1] exactly as shown, without any modifications. "
        f"A hand grips the bottle and {accion} into an empty cold cast iron pan before cooking starts, "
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
    """Valida instrucciones kontext y regenera las que no pasan el filtro."""
    claude_key = os.getenv("ANTHROPIC_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")
    if not claude_key and not groq_key:
        return campañas

    for campaña in campañas:
        if campaña.get("tipo") == "post_unico" and not campaña.get("slides"):
            slide_sintetico = _sintetizar_slide_post_unico(campaña, brand_kit, producto)
            campaña["slides"] = [slide_sintetico]
            if verbose:
                print(f"[campaign_generator] Slide hero sintetizado para post_unico '{campaña['nombre']}'")

        for slide in campaña.get("slides", []):
            if slide.get("tipo_generacion", "kontext") != "kontext":
                continue
            instruccion = slide.get("instruccion_kontext", "")

            errores_fisicos = _detectar_uso_incorrecto(instruccion)
            if errores_fisicos and verbose:
                print(
                    f"[campaign_generator] ERROR FÍSICO '{campaña['nombre']}/{slide.get('rol')}': "
                    + ", ".join(errores_fisicos)
                )

            if not _validar_instruccion_kontext(instruccion, brand_kit):
                if verbose and not errores_fisicos:
                    print(
                        f"[campaign_generator] WARN Instrucción pobre: '{campaña['nombre']}/{slide.get('rol')}' -- regenerando..."
                    )
                try:
                    nueva = _regenerar_instruccion(
                        instruccion, slide.get("rol", ""), brand_kit, producto, MODELO_PRIMARIO
                    )
                    slide["instruccion_kontext"] = nueva
                    if verbose:
                        print(f"[campaign_generator] OK Instrucción corregida para '{slide.get('rol')}'")
                except Exception as e:
                    if verbose:
                        print(f"[campaign_generator] No se pudo regenerar: {e}")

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
# Llamadas a Claude (primario)
# ---------------------------------------------------------------------------

def _parse_json_llm(content: str) -> dict:
    """Extrae JSON de la respuesta del LLM, tolerando bloques markdown."""
    content = content.strip()
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0].strip()
    elif "```" in content:
        content = content.split("```")[1].split("```")[0].strip()
    return json.loads(content)


def _llamar_claude_escenas(prompt: str) -> list[dict]:
    """Primera llamada Claude: genera campañas completas (temp=0.85)."""
    import anthropic

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    response = client.messages.create(
        model=MODELO_CLAUDE,
        max_tokens=8192,
        temperature=0.85,
        system=(
            "Eres un experto en marketing visual y campañas de Instagram para marcas latinoamericanas. "
            "Responde ÚNICAMENTE con JSON válido sin texto adicional, sin markdown, sin explicaciones."
        ),
        messages=[{"role": "user", "content": prompt}],
    )
    data = _parse_json_llm(response.content[0].text)
    campañas = data.get("campañas", [])
    if not campañas:
        raise ValueError("La respuesta de Claude no contiene la clave 'campañas'")
    return campañas


def _llamar_claude_copy(prompt: str, campañas_base: list[dict]) -> list[dict]:
    """Segunda llamada Claude: refina el copy (temp=0.55)."""
    import anthropic

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    response = client.messages.create(
        model=MODELO_CLAUDE,
        max_tokens=2048,
        temperature=0.55,
        system=(
            "Eres un experto en copywriting de marca para Instagram. "
            "Responde ÚNICAMENTE con JSON válido sin texto adicional."
        ),
        messages=[{"role": "user", "content": prompt}],
    )
    data = _parse_json_llm(response.content[0].text)
    copies = data.get("copies", [])
    if not copies:
        raise ValueError("La respuesta de Claude no contiene la clave 'copies'")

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


def _llamar_claude_logo(prompt: str) -> dict:
    """Genera instrucción kontext para logo con Claude."""
    import anthropic

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    response = client.messages.create(
        model=MODELO_CLAUDE,
        max_tokens=1200,
        temperature=0.8,
        system=(
            "Eres un director de fotografía comercial especializado en branding gastronómico. "
            "Responde ÚNICAMENTE con JSON válido sin texto adicional."
        ),
        messages=[{"role": "user", "content": prompt}],
    )
    data = _parse_json_llm(response.content[0].text)
    if "instruccion_kontext" not in data:
        raise ValueError("Respuesta de Claude sin clave 'instruccion_kontext'")
    return data


def _llamar_claude_regenerar(prompt: str) -> str:
    """Regenera una instrucción kontext deficiente con Claude."""
    import anthropic

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    response = client.messages.create(
        model=MODELO_CLAUDE,
        max_tokens=800,
        temperature=0.85,
        system=(
            "Eres un experto en fotografía culinaria editorial para Instagram. "
            "Responde ÚNICAMENTE con JSON válido: {\"instruccion_kontext\": \"...\"}"
        ),
        messages=[{"role": "user", "content": prompt}],
    )
    data = _parse_json_llm(response.content[0].text)
    result = data.get("instruccion_kontext", "")
    if not result:
        raise ValueError("Claude no devolvió 'instruccion_kontext'")
    return result


# ---------------------------------------------------------------------------
# Llamadas a Groq (fallback)
# ---------------------------------------------------------------------------

def _llamar_groq_escenas(prompt: str, modelo: str) -> list[dict]:
    """Primera llamada Groq: genera campañas completas (temp=0.85)."""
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
    """Segunda llamada Groq: refina el copy (temp=0.55)."""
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
    """Carga campañas con performance='alta' para inyectarlas en el prompt."""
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
    desc_visual_en = producto.get("descripcion_visual_en", "")
    nombre_prod = producto.get("nombre", producto.get("id", ""))

    ambientes_lista: list[str] = []
    for items in ambientes.values():
        if isinstance(items, list):
            ambientes_lista.extend(items[:1] if compacto else items[:2])

    palabras_estilo = ", ".join(identidad.get("palabras_clave_estilo", []))
    no_decir_str = (
        ", ".join(f'"{p}"' for p in voz_no_decir) if voz_no_decir else "ninguna"
    )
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

    viral_txt = ""
    tipo_lower = tipo_producto.lower()
    if any(t in tipo_lower for t in _TIPOS_COMIDA):
        viral_txt = VIRAL_FOOD_INSTAGRAM_MX

    historial_txt = "" if compacto else _cargar_historial_alto_performance(brand_kit, producto)

    restricciones_fisicas = producto.get("restricciones_fisicas_uso", [])
    restricciones_txt = ""
    if restricciones_fisicas and not compacto:
        restricciones_str = "\n".join(f"- {r}" for r in restricciones_fisicas)
        restricciones_txt = f"\n## RESTRICCIONES FÍSICAS DE USO (CRÍTICO — viola esto y la imagen es inutilizable)\n{restricciones_str}\n"

    temporalidad_txt = ""
    if any(t in tipo_lower for t in _TIPOS_COMIDA) and not compacto:
        temporalidad_txt = """
## TEMPORALIDAD DE LA ESCENA (CRÍTICO para aceites — evita imágenes físicamente incorrectas)
- ANTES del freído: mano con botella vertiendo aceite en sartén VACÍA o con comida CRUDA sin aceite
- DURANTE el freído: producto en SEGUNDO PLANO, la comida friéndose en PRIMER PLANO
- DESPUÉS del freído: producto como testigo, comida crujiente recién sacada en plato o coladera
- NUNCA: aceite vertido sobre comida ya friéndose o sobre aceite ya caliente
- NUNCA: "sizzling" + "pouring" en la misma instrucción — describe el momento antes o el resultado
"""

    # Descripción visual del producto en inglés para referencia en instrucciones kontext
    desc_en_txt = ""
    if desc_visual_en and not compacto:
        desc_en_txt = f"\n## DESCRIPCIÓN VISUAL DEL PRODUCTO (inglés — usar en instrucciones kontext)\n{desc_visual_en}\n"

    vocab_txt = "" if compacto else VOCABULARIO_PROHIBIDO_KONTEXT

    return f"""Genera exactamente 4 campañas de Instagram. Responde ÚNICAMENTE con JSON válido.
{vocab_txt}
## Producto
Nombre: {nombre_prod} | Tipo: {tipo_producto}
Descripción visual: {desc_visual}
Acción típica: {accion_tipica}
Usos: {", ".join(usos_tipicos) if usos_tipicos else "uso general"}
{desc_en_txt}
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
- PROHIBIDO en cualquier instrucción: "dark background", "black background", "clean background", "studio setup", "dramatic lighting", "plain surface", "simple background", "white background", "neutral background". Instrucciones con estos términos serán rechazadas y regeneradas.
- PROHIBIDO: vocabulario genérico de IA: "beautiful", "stunning", "professional photo", "commercial photography", "studio quality", "vibrant colors", "bokeh effect". Solo usar si la instrucción también contiene cámara real (Canon/Sony + mm), luz geométrica (window + ángulo), apertura (f/2 etc.) y referencia editorial.
- PROHIBIDO: combinar "sizzling" + "pour/pouring" — genera escenas físicamente incorrectas.
- Solo referencia [IMAGE 1] — no uses [IMAGE 2], [IMAGE 3] u otras referencias de imagen.
- Termina con: "Vertical portrait 4:5, leave top 250px and bottom 250px clear." (o 9:16 para reel)
- Cada slide de un carrusel: escenario DIFERENTE en composición y ángulo. Paleta de luz y superficie base: iguales.
- El producto siempre visible en el tercio central, sin cortar.
- Agrega campo "escena_tipo" a cada slide: personas | lifestyle | familia | manos | accion | hero | hook | producto | bodegon | closeup | detalle | cta | cierre

## ESTRUCTURA OBLIGATORIA DE CADA INSTRUCCIÓN KONTEXT
Keep [producto] in [IMAGE 1] exactly as shown — [2-3 características visuales clave]. Do not alter [elemento crítico].
[ACCIÓN O ESCENA — 2-4 oraciones específicas y físicas]
CAMERA: shot on [Canon EOS R5 o Sony A7 IV], [focal length] f/[apertura], [ángulo]. Focus on [sujeto].
LIGHT: [fuente exacta de luz con geometría] — [cómo cae en el producto].
BACKGROUND (out of focus): [2-3 objetos concretos del fondo].
IMPERFECTIONS: [1-2 imperfecciones físicas específicas de esta escena].
STYLE: documentary editorial food photography, [referencia de publicación real]. Not commercial. Not staged.
AVOID: [3-5 errores específicos para ESTA escena con ESTE producto].

Ejemplo de calidad: "Keep the product in [IMAGE 1] exactly as shown, without any modifications. The bottle rests on a rustic wooden table, a hand tilts it 45 degrees and golden oil pours into an empty cold cast iron pan before cooking starts, fine amber droplets suspended in warm backlight, thin shimmer rising from dry pan. CAMERA: shot on Canon EOS R5, 85mm f/1.4, low angle at table height. LIGHT: single kitchen window left, noon sun slanting 30 degrees across counter — oil stream catches it mid-fall with bright amber core. BACKGROUND (out of focus): blurred talavera tile wall cobalt blue and cream, wooden spoon handle. IMPERFECTIONS: slight oil residue near label lower edge, natural skin texture on hand. STYLE: documentary editorial food photography, Bon Appétit hands-in-action. Not commercial. Not staged. AVOID: deformed fingers, disconnected oil stream, oil stream not from bottle mouth, six fingers, floating bottle, symmetrical composition. Vertical portrait 4:5, leave top 250px and bottom 250px clear."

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
    "slides": [{{"rol":"hook","escena_tipo":"hero","instruccion_kontext":"Keep the product in [IMAGE 1]... Vertical portrait 4:5, leave top 250px and bottom 250px clear.","copy_overlay":"máx 5 palabras"}}],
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
                    "escena_tipo": "hero",
                    "instruccion_kontext": (
                        "Keep the product in [IMAGE 1] exactly as shown, without any modifications. "
                        "Place it on a weathered wooden surface, shot on Canon EOS R5, 85mm f/2.8, "
                        "soft north window light from the left casting gentle warm shadows, "
                        "subtle steam rising from a nearby warm surface in background, "
                        "shallow depth of field with warm bokeh. "
                        "STYLE: documentary editorial, Saveur Magazine. Not commercial. Not staged. "
                        "AVOID: studio background, symmetrical composition, plastic-looking surface. "
                        "Vertical portrait 4:5, leave top 250px and bottom 250px clear."
                    ),
                    "copy_overlay": "Conocé el producto",
                },
                {
                    "rol": "contexto",
                    "escena_tipo": "producto",
                    "instruccion_kontext": (
                        "Keep the product in [IMAGE 1] exactly as shown, without any modifications. "
                        "Show it in active use on a rustic kitchen counter, Canon EOS R5, 50mm f/2 lens, "
                        "warm afternoon light from a lateral window, hands interacting with it, "
                        "authentic lived-in kitchen environment with textured talavera tile walls. "
                        "STYLE: documentary editorial, Bon Appétit. Not commercial. Not staged. "
                        "AVOID: clean modern kitchen, studio setup, cold blue tones. "
                        "Vertical portrait 4:5, leave top 250px and bottom 250px clear."
                    ),
                    "copy_overlay": "En su elemento",
                },
                {
                    "rol": "cta",
                    "escena_tipo": "cta",
                    "instruccion_kontext": (
                        "Keep the product in [IMAGE 1] exactly as shown, without any modifications. "
                        "Hero product on a stone or wood pedestal, Canon EOS R5, 85mm f/1.8, "
                        "golden hour backlight from upper-right window, warm rim light on product edges, "
                        "textured blurred background with warm terracotta tones. "
                        "STYLE: documentary editorial food photography, Diana Kennedy. Not commercial. "
                        "AVOID: white background, studio lighting, floating product. "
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
    """Genera UNA instrucción kontext para posicionar el logo en una escena fotorrealista."""
    prompt = _construir_prompt_logo(brand_kit, producto, formato)
    claude_key = os.getenv("ANTHROPIC_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")

    if claude_key:
        try:
            return _llamar_claude_logo(prompt)
        except Exception as e:
            if verbose:
                print(f"[campaign_generator] Claude (logo) falló: {e}")

    if groq_key:
        try:
            return _llamar_groq_logo(prompt, MODELO_PRIMARIO)
        except Exception as e:
            if verbose:
                print(f"[campaign_generator] {MODELO_PRIMARIO} (logo) falló: {e}")
        try:
            return _llamar_groq_logo(prompt, MODELO_FALLBACK)
        except Exception as e:
            if verbose:
                print(f"[campaign_generator] {MODELO_FALLBACK} (logo) falló: {e}")
    elif verbose:
        print("[campaign_generator] Sin ANTHROPIC_API_KEY ni GROQ_API_KEY — usando fallback mínimo")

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
- CAMERA: especificar cámara real (Canon EOS R5 o Sony A7 IV), focal y apertura
- LIGHT: fuente de luz con geometría exacta (nunca "dramatic lighting" o "professional lighting" sin contexto)
- STYLE: documentary editorial, referencia de publicación real. Not commercial. Not staged.

## Lo que DEBES evitar — cualquiera de estos invalida la instrucción:
- Fondos neutros, blancos, negros puros o "clean background"
- Estudio fotográfico o "studio setup"
- El logo flotando o sobre superficie genérica
- Iluminación "professional lighting" sin especificar fuente geométrica
- "Clean", "minimal", "simple", "modern" sin contexto específico
- Vocabulario IA genérico: "beautiful", "stunning", "perfect", "vibrant colors"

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
            "in a busy professional kitchen. CAMERA: Canon EOS R5, 50mm f/2.8, eye level. "
            "LIGHT: warm tungsten light from the cooking line in the background, slight steam haze, mid-service. "
            "STYLE: documentary editorial, Bon Appétit kitchen. Not commercial. Not staged. "
            "AVOID: studio setup, white background, floating logo, clean unused kitchen. "
            "Logo positioned at the lower-left third of the frame. "
            f"{orientacion}, leave top 250px and bottom 250px clear."
        ),
        "copy": {
            "hook": f"{nombre}. El estándar profesional.",
            "cta": "Pedilo en tiendas seleccionadas.",
            "hashtags": ["#cocinaprofesional", "#foodservice", "#gastronomia"],
        },
    }
