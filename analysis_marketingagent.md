# MarketingAgent — Análisis Técnico, Mejoras y Scraping de Instagram

## 🔍 Estado Actual del Proyecto

El sistema está **bastante bien construido** para ser un proyecto personal. La arquitectura es coherente, escalable y tiene una separación de responsabilidades clara. Aquí el mapa real de lo que tienes:

```
brand-kit.json (identidad visual)
    + referencias/producto/*.png (foto real del producto)
    + referencias/logo/*.png
        ↓
campaign_generator.py  →  Groq (Qwen3 32B) genera 4 campañas con escenas + copy
        ↓
crear_post.py  →  flux-kontext en fal.ai genera las imágenes
        ↓
canva-data.json  →  Canva MCP arma el post final
```

---

## ✅ Lo que funciona bien

| Área | Qué está bien |
|---|---|
| **Arquitectura** | Separación limpia entre `brand_loader`, `prompt_composer`, `campaign_generator`, `output_manager` |
| **Fallback system** | 3 niveles: Groq → YAML → hardcoded. Muy robusto para producción |
| **Kontext mode** | `[IMAGE 1]` para mantener el producto exacto — decisión correcta y diferenciadora |
| **Caché inteligente** | `escenas-cache.json` invalidado por hash del brand-kit. Eficiente |
| **Costos** | $0.04–$0.06 por imagen es muy barato. Pipeline completo ~$0.20 |
| **Copy estructurado** | Hook 125 chars + cuerpo + CTA + hashtags. Formato correcto para IG |
| **Formatos** | 4:5 carrusel, 9:16 reel/story, 1:1 cuadrado. Cubre todos los formatos actuales |
| **LoRA support** | Entrenamiento para reproducir el producto exacto. Feature diferenciador |
| **Historial** | `historial.jsonl` para tracking de lo generado. Base para feedback loop |

---

## ⚠️ Problemas Actuales que Afectan la Calidad Final

### 1. El prompt del generador es muy largo y genérico
El prompt en `_construir_prompt()` tiene **~60 líneas** con reglas técnicas, pero las **instrucciones de estilo son abstractas**. El LLM genera escenas que suenan a "IA" porque no tiene referencias visuales concretas de cómo se ve un post exitoso del sector.

**Síntoma:** Las instrucciones kontext que genera Groq son descriptivamente correctas pero visualmente predecibles — siempre "dark slate surface", "tungsten light", "steam rising".

### 2. El `sistema_visual` por campaña no se usa en generación
El JSON de campañas incluye un campo `sistema_visual` por campaña:
```json
"sistema_visual": {"paleta_luz": "...", "superficie": "...", "elemento_continuidad": "..."}
```
Pero en `_generar_imagenes_campaña()` este campo **no se inyecta en el prompt de fal.ai**. Se guarda solo en `canva-data.json`. Los slides pierden la coherencia visual de la campaña.

### 3. No hay validación de calidad del output de Groq
Si Groq genera una `instruccion_kontext` pobre (sin lente, sin ángulo, con descripción genérica), el sistema la pasa directamente a fal.ai sin ningún filtro. Resultado: imágenes mediocres con costo real.

### 4. El copy es demasiado "de marca"
Los `ejemplos_propios` del brand-kit son el único ancla de tono real. Con 3-4 ejemplos, Groq tiende a imitar el formato pero no el espíritu. Los hashtags generados son a menudo genéricos.

### 5. Modo libre (flux-pro-ultra) sin consistencia de producto
En modo `tipo_generacion: libre`, el producto que aparece es la interpretación del modelo, no el producto real. Actualmente solo hay una campaña en modo libre (`frie-mejor-leon`). Para ganar naturalidad sin perder identidad, se necesita una estrategia mixta.

### 6. `temperatura=0.7` en el generador de campañas
Esto produce cierta variedad, pero también inconsistencia. Para campañas de marca, `0.65–0.70` es razonable, pero debería bajar a `0.5–0.6` para el copy (donde la voz de marca debe ser estable) y subir a `0.85` para escenas (donde se quiere creatividad).

---

## 🚀 Mejoras Recomendadas (Priorizadas)

### 🔴 CRÍTICAS — Impacto directo en calidad de imagen

#### Mejora 1: Inyectar `sistema_visual` en el prompt de fal.ai

**Archivo:** `scripts/crear_post.py` → función `_generar_imagenes_campaña()`

Actualmente el `sistema_visual` de la campaña se guarda pero no se usa. Hay que prepender cada `instruccion_kontext` con los valores del sistema visual para que todos los slides compartan paleta de luz y superficie:

```python
# En _generar_imagenes_campaña(), antes de construir `argumentos`:
sv = campaña.get("sistema_visual", {})
if sv:
    prefix = (
        f"Visual system: {sv.get('paleta_luz','')}. "
        f"Surface: {sv.get('superficie','')}. "
        f"Continuity element: {sv.get('elemento_continuidad','')}. "
    )
    instruccion = prefix + slide.get("instruccion_kontext", "")
```

#### Mejora 2: Validador de instrucciones kontext antes de enviar a fal.ai

Antes de gastar créditos, verificar que la instrucción tiene los elementos mínimos de calidad:
- Empieza con `"Keep the product in [IMAGE 1]"`
- Contiene al menos un lente/apertura (`mm`, `f/`)
- Contiene fuente de luz específica (no solo "dramatic lighting")
- Contiene ángulo de cámara

```python
def _validar_instruccion_kontext(instruccion: str) -> bool:
    checks = [
        "keep the product in [image 1]" in instruccion.lower(),
        any(x in instruccion.lower() for x in ["mm", "f/", "lens"]),
        any(x in instruccion.lower() for x in ["light", "lighting", "backlit"]),
    ]
    return all(checks)
```

Si falla, pedir a Groq que regenere solo esa instrucción antes de llamar a fal.ai.

#### Mejora 3: Temperatura diferenciada en el generador

```python
# Para escenas/instrucciones kontext: temperatura alta (creatividad)
# Para copy (hook/cuerpo/CTA): temperatura baja (consistencia de voz)
# Actualmente ambas van juntas en una sola llamada con temperature=0.7

# Solución: dos llamadas separadas o un prompt con instrucción explícita:
"For the copy section, maintain strict brand voice. For scene instructions, be creative and specific."
```

---

### 🟡 IMPORTANTES — Mejoran la no-genericidad del resultado

#### Mejora 4: Sistema de "antipatrones" por marca

En el brand-kit, añadir un campo `escenas_prohibidas` a nivel marca:
```json
"escenas_prohibidas": [
  "fondos blancos o neutros",
  "persona mirando a cámara sonriendo",
  "flat lay genérico",
  "fondo de madera sin textura",
  "studio setup"
]
```
Y en el prompt del generador:
```
PROHIBIDO en instrucciones kontext para esta marca: fondos blancos o neutros, persona mirando a cámara sonriendo...
```

#### Mejora 5: Referencias de estilo fotográfico por marca

En `identidad_visual`, añadir:
```json
"referencias_fotograficas": [
  "editorial Bon Appétit 2023 — fondos texturados, luz lateral",
  "Lucky Peach — imperfecciones, movimiento implícito, cotidianidad",
  "Fotografía de comida de Molly Baz — saturación contenida, primer plano íntimo"
]
```
Esto le da al LLM un marco de referencia específico y verificable para generar escenas con estética real, no genérica.

#### Mejora 6: `num_inference_steps` diferenciado por tipo de slide

Actualmente todos los slides usan 28 steps con guidance 3.5. Los slides "hero" o "hook" merecen más steps para mayor calidad:

```python
steps_por_rol = {"hook": 35, "hero": 35, "contexto": 28, "cta": 25, "cierre": 25}
steps = steps_por_rol.get(slide.get("rol", ""), 28)
```

---

### 🟢 NICE TO HAVE — Mejoran el flujo y escalabilidad

#### Mejora 7: Feedback loop desde historial

Añadir un campo `performance` en `historial.jsonl` que el usuario pueda marcar:
```json
{"campaña": "por-que-rinde-mas", "performance": "alto", "likes": 847, "guardados": 124}
```
Y luego en el generador, si hay historial con `performance: alto`, inyectarlo como referencia:
```
Campañas anteriores con mejor performance para esta marca:
- "por-que-rinde-mas": escena de cocina industrial con mano vertiendo, luz tungsteno lateral
```

#### Mejora 8: Preview de escenas antes de generar imágenes

Antes de gastar créditos, mostrar un resumen de todas las instrucciones kontext generadas y pedir confirmación:
```
¿Las escenas se ven bien? [s/N] o editar escena [1-4]:
```
Esto evita gastar $0.20+ en una campaña con escenas mediocres.

#### Mejora 9: Upscaling automático post-generación

Ya tienes `upscale.py` pero no está integrado en el pipeline de `crear_post.py`. Las imágenes de fal.ai salen en 1080px, que es el mínimo de Instagram. Con upscaling a 2160px tienes margen para recortar y la calidad percibida mejora.

---

## 📱 Sobre el Scraping de Instagram como Referencia Visual

### ¿Es técnicamente posible?
**Sí, es posible.** Pero viene con importantes matices que debes conocer.

### Opciones técnicas disponibles

#### Opción A: Instaloader (Python, open source)
```bash
pip install instaloader
```
```python
import instaloader
L = instaloader.Instaloader()
L.download_profile("nikerunning", profile_pic_only=False)
```
- ✅ Descarga posts públicos, metadatos, captions, hashtags
- ✅ No requiere login para cuentas públicas
- ⚠️ Instagram bloquea IPs agresivas — necesitas rate limiting (1 post cada 5-10s)
- ⚠️ Los ToS de Instagram **prohíben scraping** explícitamente
- ⚠️ Instagram detecta y bloquea bots con frecuencia (User-Agent, fingerprinting)

#### Opción B: Apify Instagram Scraper (API paga, $5-20/mes)
- ✅ Confiable, no te bloquean
- ✅ JSON estructurado con imagen URL, caption, likes, fecha
- ✅ Legal dentro de sus términos (ellos son los que hacen el scraping)
- 💰 Costo extra pero elimina el mantenimiento del scraper

#### Opción C: Phantombuster (SaaS, sin código)
- ✅ Muy fácil de usar, GUI
- ✅ Extrae posts de cuentas específicas
- 💰 Plan de pago (~$59/mes)

#### Opción D: RapidAPI – Instagram Data APIs
Existen múltiples APIs en RapidAPI que sirven datos de Instagram:
- `instagram-scraper-api2` — posts públicos por username
- `instagram-bulk-profile-scrapper`
- Costo: ~$0-10/mes en planes básicos

### ¿Cómo se integraría en el proyecto?

El flujo que imagino sería este:

```
brand-kit.json (nuevo campo: "referencias_instagram")
  → "cuentas_referencia": ["@nikerunning", "@lacasadelatina", "@bondstbakery"]
  → "cuentas_competencia": ["@aceiteoriva", "@aceitebetis"]
        ↓
scripts/scraper_referencias.py
  → Descarga últimos 12-24 posts de cada cuenta
  → Extrae: URL imagen, caption, hashtags, likes, fecha, engagement
  → Guarda en marcas/<marca>/referencias/instagram/<cuenta>/
        ↓
scripts/utils/reference_analyzer.py (NUEVO — con visión IA)
  → Envía imágenes a GPT-4o Vision o fal.ai florence-2
  → Analiza: paleta de color, composición, tipo de escena, ángulo de cámara, iluminación
  → Output: JSON con "estilo_detectado", "escenas_exitosas", "hashtags_efectivos"
        ↓
campaign_generator.py (enriquecido)
  → Inyecta en el prompt de Groq: "Posts exitosos de referencia para esta categoría:"
  → "Escena tipo: producto en mano sobre mesada de madera clara, luz natural lateral"
  → "Hashtags con mayor engagement en categoría: #aceitedoliva #cocinamediterranea"
```

### ¿Lo recomiendo para este proyecto?

**Sí, con condiciones:**

| Aspecto | Evaluación |
|---|---|
| **Viabilidad técnica** | ✅ Alta — Instaloader funciona bien con rate limiting correcto |
| **Riesgo legal** | ⚠️ Medio — usar solo cuentas públicas, no redistribuir contenido |
| **Impacto en calidad** | 🚀 Alto — referencias reales > descripciones abstractas |
| **Complejidad de implementación** | 🟡 Media — 2-3 días de trabajo |
| **Recomendación de approach** | Usar Apify o RapidAPI para evitar bloqueos |

**Lo que SÍ puedes usar:** imágenes de referencia solo para análisis de estilo por IA (nunca publicarlas, solo extraer patrones visuales).

**Lo que NO debes hacer:** redistribuir el contenido scrapeado, usarlo como asset en el post final, o scraping agresivo sin rate limiting.

### Plan de implementación del módulo de referencias Instagram

```python
# scripts/scraper_referencias.py
# Nueva funcionalidad propuesta

class InstagramReferenceCollector:
    """
    Recolecta posts de cuentas de referencia para análisis de estilo.
    Solo descarga posts públicos, respeta rate limits.
    """
    
    def __init__(self, marca_dir: Path):
        self.output_dir = marca_dir / "referencias" / "instagram"
    
    def recolectar_cuenta(self, username: str, max_posts: int = 12) -> list[dict]:
        """
        Descarga últimos N posts. Incluye imagen + metadatos.
        Usa instaloader con pausa de 8-12s entre requests.
        """
        ...
    
    def analizar_estilo_visual(self, posts: list[dict]) -> dict:
        """
        Envía imágenes a fal.ai Florence-2 para análisis de composición.
        Output: paleta, tipo de escena, ángulo, iluminación predominante.
        """
        ...
    
    def extraer_hashtags_exitosos(self, posts: list[dict]) -> list[str]:
        """
        Analiza hashtags de posts con mayor engagement (likes/seguidores).
        Devuelve lista ordenada por efectividad estimada.
        """
        ...
```

---

## 🎯 Resumen de Prioridades

### Para mejorar la calidad del producto final YA (sin scraping):

| Prioridad | Mejora | Impacto | Esfuerzo |
|---|---|---|---|
| 1 | Inyectar `sistema_visual` en cada slide | 🔴 Crítico | 30 min |
| 2 | Validador de instrucciones kontext | 🔴 Alto | 1h |
| 3 | Escenas prohibidas en brand-kit | 🟡 Alto | 45 min |
| 4 | Referencias fotográficas por marca | 🟡 Alto | 30 min (solo config) |
| 5 | `num_inference_steps` por rol de slide | 🟡 Medio | 20 min |
| 6 | Preview de escenas antes de generar | 🟢 Medio | 2h |
| 7 | Integrar upscaling en el pipeline | 🟢 Bajo | 1h |

### Para agregar scraping de Instagram:

| Fase | Descripción | Tiempo estimado |
|---|---|---|
| Fase A | `scraper_referencias.py` con Instaloader + rate limiting | 1 día |
| Fase B | Análisis visual con fal.ai Florence-2 o GPT-4o Vision | 1 día |
| Fase C | Inyección de referencias en el prompt del generador | 4h |
| Fase D | Extracción de hashtags efectivos por categoría | 4h |

---

## 💡 Mi Opinión como CM + Diseñador + Dev

El problema de que el resultado "se vea generado por IA" no es principalmente técnico — es de **especificidad**.

Las imágenes de IA se ven como IA porque los prompts son descriptivos pero no tienen **referencias visuales concretas**. Un fotógrafo de comida no dice "luz dramática lateral" — dice "ventana norte, 10am, overcast, reflector blanco a 45° izquierda". Esa especificidad es la que falta en el generador actual.

El scraping de Instagram resuelve exactamente eso: te da referencias reales de qué escenas están funcionando en tu categoría, con métricas de engagement reales. No para copiar, sino para **calibrar el estilo visual** del generador LLM con ejemplos concretos del mercado.

La arquitectura del proyecto ya está lista para recibir esta mejora. Solo falta el módulo de recolección de referencias y el analizador visual.
