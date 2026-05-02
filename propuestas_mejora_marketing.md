# Análisis y Propuestas de Mejora — MarketingAgent
**Rol:** Ingeniero en Software + Community Manager + Diseñador Gráfico  
**Fecha:** 2026-04-30

---

## Estado Actual — Lo que ya funciona bien

| Área | Estado |
|---|---|
| Arquitectura modular | ✅ Limpia, escalable, bien separada |
| Pipeline kampañas → imágenes → Canva | ✅ Flujo end-to-end implementado |
| Sistema de fallback (Groq → YAML → hardcoded) | ✅ Robusto |
| `sistema_visual` inyectado como prefijo en kontext | ✅ Implementado (Mejora 1) |
| Validador de instrucciones kontext | ✅ Implementado (Mejora 2) |
| Temperatura diferenciada escenas/copy | ✅ 0.85 escenas / 0.55 copy |
| Steps diferenciados por rol de slide | ✅ hook/hero=35, contexto=28, cta=25 |
| Preview de escenas antes de gastar créditos | ✅ --preview |
| Upscaling integrado al pipeline | ✅ --upscale |
| Scraping de Instagram con Florence-2 | ✅ scraper_referencias.py |
| Historial JSONL de todas las generaciones | ✅ historial.jsonl |

---

## 🔴 PROBLEMAS CRÍTICOS QUE AFECTAN CALIDAD

### 1. Las instrucciones kontext del YAML usan estética oscura/industrial — INCORRECTA para Oleín

**Problema:** Las plantillas del `config/campañas.yaml` describen fondos negros, iluminación dramática de estudio, superficies oscuras de pizarra — exactamente lo que el `brand-kit.json` prohíbe explícitamente:

```yaml
# campañas.yaml — INCORRECTO para Oleín
instruccion_kontext: "...dark background...dramatic lighting...dark editorial..."
```

```json
// brand-kit.json — Lo que la marca exige
"evitar": ["fondos negros o industriales oscuros", "iluminación dramática de estudio"]
```

Las campañas del YAML (fallback) generan imágenes que contradicen la identidad visual. El campo `escenas_prohibidas` del brand-kit **no se inyecta en el YAML fallback**, solo en el prompt de Groq.

**Impacto:** Cuando Groq falla o no hay API key, las imágenes de Oleín salen con estética nórdica fría y dark — lo opuesto a cocina mexicana familiar.

---

### 2. El validador kontext es demasiado permisivo

**Problema actual:** Solo verifica 3 criterios mínimos:
```python
def _validar_instruccion_kontext(instruccion: str) -> bool:
    return all([
        "keep the product in [image 1]" in i,
        any(x in i for x in ["mm", "f/", "lens"]),
        any(x in i for x in ["light", "lighting", "backlit", "lit"]),
    ])
```

No detecta cuando el modelo genera:
- Fondos prohibidos ("dark background", "clean background", "studio setup")
- Iluminación genérica ("dramatic lighting" sin fuente específica)
- Ausencia de ángulo de cámara explícito
- Instrucciones que no terminan con zonas seguras correctas

**Resultado:** Instrucciones que pasan el validador pero producen imágenes mediocres.

---

### 3. El campo `sistema_visual` del YAML no existe

Las campañas generadas por Groq tienen `sistema_visual` por campaña. Las campañas del YAML (fallback) **no tienen este campo**, entonces el código de inyección de sistema visual:
```python
sv = campaña.get("sistema_visual", {})
if sv:
    sv_prefix = ...
    instruccion = sv_prefix + instruccion
```
...no añade nada en el fallback. Las imágenes del fallback pierden coherencia entre slides.

---

### 4. Canva MCP: el prompt de `generate-design` no se adapta al estilo de Oleín

**Problema:** El skill `crear-post-canva.md` construye un prompt genérico desde `canva_design`. Pero la IA de Canva frecuentemente ignora los colores hex exactos, el layout de zonas y los efectos especiales (`brush_stroke`, `badge_circular`).

El skill ya documenta este problema con protocolos de fallback, pero **no hay un prompt optimizado para el estilo específico de cocina mexicana** que maximize la probabilidad de que Canva produzca algo adecuado en el primer intento.

**Resultado:** Se necesitan 2-3 regeneraciones para obtener un diseño aceptable, desperdiciando tiempo.

---

### 5. Florence-2 para análisis de referencias es demasiado simple

`reference_analyzer.py` usa solo `<DETAILED_CAPTION>` de Florence-2 y hace clasificación por keywords. No extrae:
- Ratio de saturación de colores
- Presencia de personas vs. solo producto
- Texto en imagen (hashtags, claims, tipografía)
- Nivel de engagement relativo entre posts

**Resultado:** El perfil de estilo inyectado en Groq es poco específico, lo que limita su utilidad real.

---

## 🟡 MEJORAS IMPORTANTES — Calidad de imagen

### M1. Agregar validación de términos prohibidos en instrucciones kontext

```python
# En campaign_generator.py — ampliar _validar_instruccion_kontext()
TERMINOS_PROHIBIDOS_KONTEXT = [
    "dark background", "black background", "clean background",
    "studio setup", "dramatic lighting", "plain surface",
    "minimal", "simple background", "white background",
    "neutral background",
]

def _validar_instruccion_kontext(instruccion: str, brand_kit: dict = None) -> bool:
    i = instruccion.lower()
    
    # Validaciones existentes
    base_ok = all([
        "keep the product in [image 1]" in i,
        any(x in i for x in ["mm", "f/", "lens"]),
        any(x in i for x in ["light", "lighting", "backlit", "lit"]),
    ])
    
    # Nuevo: detectar términos prohibidos
    tiene_prohibidos = any(t in i for t in TERMINOS_PROHIBIDOS_KONTEXT)
    
    # Nuevo: verificar ángulo explícito
    tiene_angulo = any(x in i for x in [
        "overhead", "45°", "eye level", "low angle", "top view",
        "close-up", "macro", "wide shot", "three-quarter"
    ])
    
    return base_ok and not tiene_prohibidos and tiene_angulo
```

---

### M2. Agregar `sistema_visual` a las campañas del YAML fallback

Cada campaña en `config/campañas.yaml` debe tener su propio `sistema_visual` alineado al brand-kit. Para Oleín:

```yaml
- nombre: por-que-rinde-mas
  tipo: carrusel
  sistema_visual:
    paleta_luz: "natural warm daylight from lateral kitchen window, golden noon warmth"
    superficie: "rustic weathered wood table with warm patina OR colorful talavera tile counter"
    elemento_continuidad: "Oleín golden oil pouring from dosificador"
    tono_general: "cálido, vibrante y auténtico — cocina de abuela mexicana un domingo"
  slides:
    ...
```

---

### M3. Reescribir las instrucciones kontext del YAML para Oleín

Las instrucciones actuales son dark/industrial. Deben reescribirse en el estilo correcto de cocina mexicana familiar:

```yaml
# ANTES (incorrecto):
instruccion_kontext: "...dark kitchen counter...dramatic warm directional lighting..."

# DESPUÉS (correcto para Oleín):
instruccion_kontext: >
  Keep the product in [IMAGE 1] exactly as shown, without any modifications.
  Place it upright on a rustic wood table with colorful talavera tile background
  in cobalt blue and terracotta, a cast iron pan with sizzling golden potatoes
  visible in the lower third. Natural noon window light from the left creating
  warm golden tones, soft bounce off cream-painted wall. Shot on 50mm f/2.8,
  45° angle at table height, family kitchen background blurred with warm bokeh,
  Saveur Magazine editorial style — authentic Mexican home cooking.
  Vertical portrait 4:5, leave top 250px and bottom 250px clear.
```

---

### M4. Prompts de Groq con referencias fotográficas concretas para posts virales

El prompt actual menciona referencias fotográficas del brand-kit, pero no especifica qué hace viral un post de comida en Instagram México. Agregar a `_construir_prompt()`:

```python
VIRAL_FOOD_INSTAGRAM_MX = """
## ESTRUCTURA DE POSTS VIRALES EN INSTAGRAM FOOD (México 2025-2026)
Posts con mayor engagement en categoría de cocina/freído:
- SLIDE 1 (hook): Acción en movimiento — mano vertiendo, comida cayendo, vapor saliendo.
  Texto overlay: pregunta directa O dato técnico impactante (máx 5 palabras bold).
- SLIDE 2: Close-up de resultado — textura crujiente, dorado perfecto, vapor.
  Texto: beneficio específico con número ("40% menos grasa", "230°C estable").
- SLIDE 3-4: Contexto familiar/cultural — mesa con familia, manos cocinando juntas.
  Texto: emotivo pero con dato concreto.
- SLIDE FINAL: CTA claro con logo visible — "Guardá este post", "Etiquetá a quien cocina en casa".
  Texto: dirección de acción + urgencia suave.
Tipografía en imagen: Anton/Impact bold uppercase para headline, mín 80px, máx 5 palabras.
"""
```

---

### M5. Añadir modelo FLUX.1 Kontext Max para slides hero

`flux-kontext` estándar tiene límites en seguir instrucciones complejas. Para slides `hero` y `hook` (los más importantes), agregar soporte para `flux-pro/kontext/max`:

```yaml
# config/modelos.yaml — agregar:
flux-kontext-max:
  endpoint: "fal-ai/flux-pro/kontext/max"
  soporta_imagen_referencia: true
  coste_aprox_usd: 0.08
  descripcion: "Mayor adherencia al prompt y preservación de producto — usar para slides hero"
```

```python
# crear_post.py — usar kontext-max para roles críticos:
ENDPOINT_POR_ROL = {
    "hook": "flux-kontext-max",
    "hero": "flux-kontext-max",
    "default": "flux-kontext",
}
endpoint = modelos["imagen"][ENDPOINT_POR_ROL.get(slide.get("rol", ""), "default")]["endpoint"]
```

---

### M6. Seedream como alternativa para escenas lifestyle con personas

Para campañas donde se quieren personas reales (abuela cocinando, familia en mesa), `flux-kontext` no es óptimo. `seedream` de ByteDance tiene mejor renderizado de personas y escenas familiares:

```python
# En campañas con rol "lifestyle" o "familia":
if slide.get("escena_tipo") == "personas":
    endpoint = modelos["imagen"]["seedream"]["endpoint"]
    argumentos["image_url"] = url_producto  # seedream soporta referencia
```

---

## 🟢 MEJORAS DE CANVA MCP

### C1. Prompt optimizado para Canva por categoría de marca

El skill `crear-post-canva.md` necesita prompts pre-optimizados que maximicen la adherencia al brief en el primer intento. Para Oleín (cocina mexicana):

```
Diseño Instagram post 4:5 para aceite de cocina mexicano.
ESTILO: fotografía editorial culinaria mexicana, cocina familiar auténtica, colores terracota y dorado.
FONDO: imagen de producto ya cargada como asset principal — NO cambiar ni reemplazar.
TIPOGRAFÍA: Anton bold uppercase para headline, blanco o dorado #E8B84B sobre fondo oscuro.
HEADLINE: máx 3 palabras, tamaño display (>80px), posicionado en tercio superior.
COLORES: terracota #C4663D dominante, dorado #E8B84B acento, crema #F5E6C8 fondo secundario.
LOGO: esquina inferior derecha, tamaño pequeño (8-10% del ancho).
ESTILO VISUAL: Bon Appétit + Saveur Magazine — auténtico, cálido, con imperfecciones naturales.
SIN: fondos blancos, tipografías script decorativas, composiciones simétricas perfectas.
```

---

### C2. Script de validación automática del thumbnail de Canva

Después del `get-design-thumbnail`, agregar una función que evalúe el thumbnail con criterios cuantificables antes de decidir si hacer commit:

```python
# Agregar a crear-post-canva.md como paso de QA automatizado:
CRITERIOS_QA_CANVA = {
    "jerarquia_visual": "¿Hay 1 elemento dominante claro en el diseño?",
    "identidad_marca": "¿Logo y colores de marca son visibles?",
    "legibilidad_copy": "¿El texto tiene contraste suficiente? ¿Se puede leer en móvil?",
    "sin_placeholders": "¿No hay texto genérico tipo 'Your Title Here'?",
    "impacto_scroll": "¿El diseño detendría el scroll en 0.3 segundos?",
    "proporciones": "¿Los elementos respetan el ratio 4:5 sin recortes?",
}
```

---

### C3. Modo "Canva Manual" con instrucciones específicas por elemento

Cuando `generate-design` falla repetidamente, el skill debe cambiar a modo manual y construir el diseño elemento por elemento usando la API de edición:

```
Modo fallback para Canva:
1. Crear diseño en blanco (background = color primario del brand-kit)
2. insert_fill: imagen de producto como elemento principal (60% del canvas)
3. insert_text: headline en zona superior (Anton 96px, color blanco)
4. insert_text: subheadline (Inter 32px, color dorado)
5. insert_fill: logo en esquina inferior (asset_id del logo)
6. Commit
```

---

## 🚀 NUEVAS FEATURES — Alto impacto

### F1. Analizador de Performance desde historial

El `historial.jsonl` ya tiene el campo `performance: null`. Crear un script que:
1. Muestre todas las campañas con `performance: null`
2. Permita marcar rápidamente: `alta / media / baja`
3. Inyecte las campañas `alta` como contexto en el próximo prompt de Groq

```powershell
# Nuevo comando:
python scripts/performance.py --marca aceite-olein --marcar
# → Muestra lista de campañas y pide rating 1-3
# → Guarda en historial.jsonl bajo "performance": "alta"

python scripts/performance.py --marca aceite-olein --exportar
# → Genera resumen de escenas exitosas para inyectar en Groq
```

---

### F2. Generador de Highlights/Stories desde carrusel existente

Dado un carrusel ya generado, crear automáticamente una versión story (9:16) adaptada:

```powershell
python scripts/adaptar_formato.py \
  --marca aceite-olein \
  --campaña por-que-rinde-mas \
  --de carrusel \
  --a story
```

Lógica: toma el slide hero, lo recorta con crop inteligente a 9:16, añade copy adaptado (más corto para story) y lo envía a Canva.

---

### F3. Batch de contenido semanal programado

Un comando que genere el contenido de toda una semana de Instagram en un solo paso:

```powershell
python scripts/calendario_semanal.py --marca aceite-olein --semana 2026-W19
# Genera:
# - 2 carruseles (lunes + jueves)
# - 1 reel (miércoles)
# - 3 stories (martes, viernes, domingo)
# → Exporta plan en calendario.json listo para programar
```

---

### F4. Detector automático de tendencias por hashtag

Ampliar `scraper_referencias.py` para analizar qué hashtags tienen mayor engagement en posts de la competencia y sugerirlos automáticamente:

```python
# Nuevo subcomando:
python scripts/scraper_referencias.py tendencias \
  --cuenta aceiteolein \
  --cuenta aceitebetis \
  --cuenta aceiteoriva \
  --top 20
# → Devuelve los 20 hashtags con más likes/comentarios promedio en esas cuentas
```

---

### F5. Template de Canva guardado como Design Template reutilizable

En vez de generar desde cero cada vez, guardar el primer diseño exitoso como template en Canva y reutilizarlo:

```
Workflow con template:
1. Primera vez: generate-design → editar → commit → GUARDAR como template
2. Siguientes veces: duplicate-design desde template → reemplazar imagen → actualizar copy → commit
→ Consistencia visual garantizada + 70% menos tokens en prompt
```

---

## 📊 ESTRUCTURA DE POSTS VIRALES — Análisis CM

### Carrusel Instagram México — Estructura que convierte

```
SLIDE 1 — HOOK (detiene el scroll)
├── Imagen: ACCIÓN en movimiento (mano, aceite cayendo, vapor, chispa)
├── Texto overlay: Pregunta directa O Dato impactante
│   Ejemplos: "¿230°C sin humear?" / "El aceite rinde 40% más."
├── Tamaño: Display bold, máx 5 palabras, Anton/Impact
└── Color: Contraste máximo (blanco sobre oscuro, negro sobre dorado)

SLIDE 2 — PRUEBA
├── Imagen: Close-up resultado (textura crujiente, dorado perfecto)
├── Texto: Dato técnico específico con número
└── Tono: Educativo-técnico

SLIDE 3-4 — CONEXIÓN
├── Imagen: Contexto familiar/cultural (manos, mesa, familia)
├── Texto: Beneficio emocional + dato concreto
└── Tono: Cálido, cercano

SLIDE FINAL — CTA
├── Imagen: Hero shot producto + logo visible
├── Texto: Acción clara ("Guardalo para el viernes")
└── CTA: "Link en bio" + urgencia suave
```

### Copy que convierte en México 2025-2026

**Hooks que funcionan:**
- Pregunta directa + dato: *"¿Por qué frieran mejor los restaurantes? 230°C."*
- Afirmación contraintuitiva: *"No es el chef. Es el aceite."*
- Dato de ahorro: *"Un litro de Oleín = 1.4 litros de aceite normal."*
- Urgencia cotidiana: *"Viernes de carnitas. Tu aceite, ¿aguanta?"*

**Estructuras de cuerpo:**
- Línea técnica + beneficio emocional + prueba social
- Antes/después con datos concretos
- Paso a paso corto (3 pasos máximo)

**CTAs efectivos en Instagram México:**
- "Guardalo para el domingo 🍗"
- "Etiquetá a quien cocina en casa"
- "¿De qué lado estás? Comenta 🔥 o 💧"
- "Guarda este post antes del viernes"

---

## 🗺️ ROADMAP DE IMPLEMENTACIÓN

### SPRINT 1 — Calidad inmediata (1-2 días)
| Tarea | Archivo | Impacto |
|---|---|---|
| Reescribir instrucciones kontext del YAML con estética mexicana correcta | `config/campañas.yaml` | 🔴 Crítico |
| Agregar `sistema_visual` a cada campaña del YAML | `config/campañas.yaml` | 🔴 Alto |
| Ampliar validador kontext con términos prohibidos + verificación de ángulo | `scripts/utils/campaign_generator.py` | 🔴 Alto |
| Agregar prompt de estructura viral en `_construir_prompt()` | `scripts/utils/campaign_generator.py` | 🟡 Alto |

### SPRINT 2 — Canva MCP (2-3 días)
| Tarea | Archivo | Impacto |
|---|---|---|
| Prompt de Canva optimizado para Oleín | `.claude/skills/crear-post-canva.md` | 🟡 Alto |
| Criterios de QA cuantificables en thumbnail | `.claude/skills/crear-post-canva.md` | 🟡 Medio |
| Modo "construcción manual" cuando generate-design falla 2 veces | `.claude/skills/crear-post-canva.md` | 🟡 Medio |

### SPRINT 3 — Nuevos modelos (1 día)
| Tarea | Archivo | Impacto |
|---|---|---|
| Agregar `flux-kontext-max` para slides hero/hook | `config/modelos.yaml` + `scripts/crear_post.py` | 🟡 Alto |
| Routing de modelo por rol de slide | `scripts/crear_post.py` | 🟡 Medio |
| Agregar `seedream` para escenas con personas | `scripts/crear_post.py` | 🟢 Medio |

### SPRINT 4 — Features nuevas (3-5 días)
| Tarea | Archivo | Impacto |
|---|---|---|
| Script `performance.py` para marcar campañas | `scripts/performance.py` (nuevo) | 🟡 Alto |
| Injección de historial de alto performance en Groq | `scripts/utils/campaign_generator.py` | 🟡 Alto |
| Subcomando `tendencias` en scraper | `scripts/scraper_referencias.py` | 🟢 Medio |
| Script `adaptar_formato.py` carrusel → story | `scripts/adaptar_formato.py` (nuevo) | 🟢 Medio |

---

## 💡 OPINIÓN COMO CM + DEV + DISEÑADOR

**El problema #1 del sistema no es técnico — es de especificidad de estilo.**

El brand-kit de Oleín define perfectamente la identidad visual (cocina mexicana, terracota, talavera, luz natural de domingo) pero las instrucciones kontext del YAML fallback ignoran completamente esa identidad. El resultado es imágenes que parecen aceite europeo premium dark — lo opuesto a lo que Oleín necesita.

**El problema #2 es que Canva MCP requiere más intentos de los necesarios.** El prompt de `generate-design` no está optimizado para comida mexicana. Un prompt que mencione explícitamente "Bon Appétit México editorial", colores hex exactos y la restricción de NO usar tipografías script decorativas elevaría la tasa de éxito en el primer intento significativamente.

**Lo que más movería la aguja en calidad de imagen:**
1. Reescribir YAML con estética mexicana real (Sprint 1, 2-3 horas)
2. Validador kontext que rechace términos dark/studio (Sprint 1, 1 hora)
3. Usar `flux-kontext-max` para el slide hero (Sprint 3, 30 min)

**Lo que más movería la aguja en viralidad:**
1. Estructura de posts con acción en movimiento en Slide 1 (Sprint 1, incluido)
2. Copy con datos técnicos concretos — el brand-kit ya lo tiene bien definido
3. CTAs de guardar/etiquetar en vez de "link en bio" solo

El sistema está al 70% de su potencial. Las 3 mejoras del Sprint 1 lo llevarían al 90% sin código complejo nuevo.
