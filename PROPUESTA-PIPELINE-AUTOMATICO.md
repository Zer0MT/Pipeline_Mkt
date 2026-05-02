# Propuesta: Pipeline Automático de Contenido Visual con IA

## Contexto y objetivo

El sistema actual genera imágenes de marca usando fal.ai y plantillas de prompts escritas a mano.
Funciona, pero no escala: agregar un nuevo producto implica escribir nuevas plantillas, ajustar prompts
manualmente y repetir el proceso cada vez que se quiere un tipo de escena diferente.

**Lo que se busca lograr:**

> Con solo agregar las imágenes de referencia de un nuevo producto y llenar su brand-kit,
> el sistema debe ser capaz de generar automáticamente **campañas completas de Instagram**
> (posts, carruseles, stories y reels) donde ese producto aparece siendo usado — y luego
> crear las piezas en Canva con texto, logo y composición de marca.
> Todo desde un solo comando, sin tocar prompts ni plantillas.

### Ejemplo concreto del flujo deseado

```
Usuario ejecuta:
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box

Sistema responde:
Campañas disponibles para este producto:
  [1] Carrusel: "Por qué este aceite rinde más" (5 slides)
  [2] Carrusel: "Tres formas de usarlo en tu cocina" (4 slides)
  [3] Reel: "El vertido perfecto" (imagen + 4s de movimiento)
  [4] Story set: "Detrás del producto" (3 stories 9:16)
  → generadas automáticamente por IA desde el brand-kit

Usuario elige [1] → el sistema genera las 5 imágenes coherentes,
arma el copy completo (hook + cuerpo + CTA + hashtags) y crea el
carrusel en Canva. Link editable devuelto en segundos.
```

---

## Por qué el sistema actual no escala

### Problema 1: Prompts escritos a mano

Las plantillas `.md` actuales describen el producto textualmente. Con `flux-kontext` (modelo de
edición de imágenes) esto no funciona bien: el modelo ignora la descripción y reinterpreta el
envase desde cero.

El prompt correcto para kontext no describe el producto — le da una **instrucción de edición**:

```
# MAL (descripción):
"Envase Bag-in-Box negro mate con placa dorada, grifo plateado..."

# BIEN (instrucción de edición):
"Keep the product in [IMAGE 1] exactly as shown. Place it in a scene where
a woman pours oil from this exact container into a hot pan..."
```

### Problema 2: Escenas no son portables entre productos

Una plantilla `mujer-vertiendo-aceite.md` solo funciona para aceites. Si se agrega una crema,
un polvo o una bebida, la escena no aplica y hay que escribir nuevas plantillas desde cero.

### Problema 3: Una imagen ≠ un post de Instagram

Generar una sola imagen aislada desperdicia el formato. Instagram premia **carruseles
narrativos** (5–10 slides) con mucho más alcance y tiempo de permanencia que posts únicos.
El sistema actual no piensa en términos de campaña, solo de imagen suelta.

### Problema 4: Falta el copy y el formato vertical

Una imagen sin caption optimizada (hook en los primeros 125 caracteres, cuerpo, CTA, hashtags)
no es un post — es solo un asset. Y los formatos `1:1` ya no son los principales: Instagram
hoy vive en `4:5` (feed) y `9:16` (Reels/Stories).

### Problema 5: Canva es un paso manual desconectado

Generar la imagen con fal.ai y crear el post en Canva son dos pasos separados que requieren
intervención manual. No hay pipeline que los encadene automáticamente.

---

## Arquitectura propuesta

### Flujo completo

```
brand-kit.json + referencias/producto/render.png + referencias/logo/logo.png
        │
        ▼
[campaign_generator.py] — Groq API (Qwen3 32B / Llama 3.3 70B, gratuitos)
  Lee: descripcion_visual, accion_tipica, tipo_producto, identidad_visual, voz_marca
  Genera: 4 CAMPAÑAS (no escenas sueltas), cada una con N piezas coherentes
  Output: JSON con campañas {tipo, slides[], copy_completo, formato}
        │
        ▼
[escenas-cache.json] — se guarda por marca para no regenerar en cada corrida
        │
        ▼
[crear_post.py] — Usuario elige campaña (o modo batch: genera todas)
        │
        ├─ Sube referencias a fal.ai
        │    [IMAGE 1] = render del producto
        │    [IMAGE 2] = logo
        │
        ├─ Llama flux-kontext-multi con num_images=N (1 sola request por slide)
        │    El modelo mantiene el producto exacto y crea cada slide
        │    Composición vertical: respeta zonas seguras top/bottom 250px
        │
        ├─ (Si formato=reel) Llama imagen-a-video en fal.ai
        │    Toma slide hero → 3-5s de movimiento sutil
        │
        ├─ Guarda assets en marcas/<marca>/outputs/
        │
        ├─ Llama Canva MCP (via Claude Code skill)
        │    Sube imágenes → arma carrusel/post/story con copy + logo + tipografía
        │    Devuelve link editable
        │
        └─ Loggea resultado en marcas/<marca>/historial.jsonl
             {campaña, formato, urls, fecha, post_url_canva}
```

### Qué ocurre al agregar un nuevo producto

```
marcas/nuevo-producto/
  ├── brand-kit.json          ← campos nuevos: tipo_producto, accion_tipica,
  │                             usos_tipicos, voz_marca
  └── referencias/
      ├── producto/render.png ← foto o render real del producto
      └── logo/logo.png

→ Ejecutar: python scripts/crear_post.py --marca nuevo-producto --producto id-producto
→ El sistema genera campañas automáticamente. No se toca ningún archivo de plantillas.
```

---

## Componentes a implementar

### 1. Campos nuevos en `brand-kit.json`

Cada producto necesita campos adicionales que alimentan al generador:

```json
{
  "id": "bag-in-box",
  "tipo_producto": "aceite-liquido-freido",
  "accion_tipica": "verter desde grifo dosificador hacia sartén o freidora",
  "usos_tipicos": ["freír profundo", "saltear", "aderezar en frío"],

  "voz_marca": {
    "tono": "cercano, técnico-confiable, sin diminutivos",
    "no_decir": ["barato", "lo mejor del mercado", "100% natural"],
    "ejemplos_propios": [
      "El aceite que rinde más en cada uso.",
      "Punto de humo: 230°C. Listo para freír sin humear.",
      "Rinde 40% más que un aceite estándar."
    ]
  }
}
```

> **Nota sobre `ejemplos_propios`**: 3 frases reales mueven la aguja más que 10 adjetivos.
> El LLM imita tono mucho mejor con ejemplos que con descripciones abstractas.

### 2. `config/campañas.yaml` — Biblioteca base (fallback sin internet)

Plantillas de campaña por tipo de producto. Se usan cuando no hay conexión o como
punto de partida para el generador LLM.

```yaml
campañas_base:
  aceite-liquido-freido:
    - tipo: carrusel
      nombre: "por-que-rinde-mas"
      slides:
        - rol: hook
          instruccion: "Keep [IMAGE 1] exactly. Show it bold and centered on a clean
                        warm-light kitchen counter, vertical 4:5 framing, top 250px clear..."
          copy_overlay: "Por qué rinde 40% más"
        - rol: detalle-macro
          instruccion: "Keep [IMAGE 1] exactly. Macro shot of golden oil flowing from
                        the dispenser, slow motion feel, vertical 4:5..."
          copy_overlay: "Punto de humo: 230°C"
        - rol: contexto-uso
          instruccion: "Keep [IMAGE 1] exactly. Hand pouring oil into a hot pan with
                        food sizzling, natural cooking moment, vertical 4:5..."
          copy_overlay: "Frituras crujientes, sin sabores extraños"
        - rol: beneficio
          instruccion: "Keep [IMAGE 1] exactly. Side-by-side visual: same amount of
                        oil, more food fried, vertical 4:5..."
          copy_overlay: "Misma cantidad. Más comida."
        - rol: cta
          instruccion: "Keep [IMAGE 1] exactly. Hero shot with logo space at bottom,
                        vertical 4:5, dramatic warm lighting..."
          copy_overlay: "Pedilo en tiendas seleccionadas"

    - tipo: reel
      nombre: "vertido-perfecto"
      slide_hero:
        instruccion: "Keep [IMAGE 1] exactly. Macro of oil being poured into a pan,
                      9:16 vertical, cinematic..."
      animacion: "subtle pour motion, 4 seconds, food steaming below"
      copy_overlay: "Así se vierte un aceite que rinde."
```

### 3. Estructura de copy generado (no solo "copy_sugerido")

El generador LLM debe producir caption completa, no solo una frase. Estructura por campaña:

```json
{
  "copy": {
    "hook": "El aceite que rinde 40% más.",
    "cuerpo": "Punto de humo de 230°C, sin humear ni sobrecalentar.\nMisma cantidad, más comida frita.",
    "cta": "Pedilo en tiendas seleccionadas. Link en bio.",
    "hashtags": ["#aceiteolein", "#freirsano", "#cocinaargentina",
                 "#tipsdecocina", "#freidoraperfecta"]
  }
}
```

- `hook`: máximo 125 caracteres (lo visible antes del "...ver más" en feed)
- `cuerpo`: 2–4 líneas, separadas con `\n` para que respire
- `cta`: acción concreta + dónde
- `hashtags`: mezcla de nicho específico (3-5) + amplios (2-3), no más de 10

### 4. `scripts/utils/campaign_generator.py` — Generador con Groq API

```python
from groq import Groq

# Modelos GRATUITOS disponibles en Groq free tier (verificado abril 2026):
#   - qwen/qwen3-32b               → mejor adherencia a JSON estructurado (1000 req/día)
#   - llama-3.3-70b-versatile      → mejor calidad general (1000 req/día)
#   - llama-3.1-8b-instant         → 14400 req/día, para iteración rápida
MODELO_PRIMARIO = "qwen/qwen3-32b"
MODELO_FALLBACK = "llama-3.3-70b-versatile"

def generar_campañas(brand_kit: dict, producto: dict, formatos: list[str]) -> list[dict]:
    """Genera campañas completas (no escenas sueltas) para Instagram."""
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    response = client.chat.completions.create(
        model=MODELO_PRIMARIO,
        messages=[{
            "role": "user",
            "content": prompt_generador_campañas(brand_kit, producto, formatos)
        }],
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)["campañas"]
```

El prompt que se pasa al modelo incluye:
- `descripcion_visual` del producto
- `accion_tipica` y `usos_tipicos`
- `identidad_visual.tono_visual` y `palabras_clave_estilo`
- `voz_marca.tono`, `no_decir`, `ejemplos_propios`
- `iluminacion_preferida` y `ambientes_marca`
- Formatos solicitados: `carrusel`, `post_unico`, `reel`, `story_set`
- Instrucción de formato: cada campaña con N slides coherentes narrativamente,
  cada slide con instrucción kontext (`[IMAGE 1]`) + copy_overlay
- Copy estructurado: hook (125 chars), cuerpo, CTA, hashtags (mezcla nicho + amplios)

### 5. `scripts/crear_post.py` — CLI unificado

```bash
# Default: muestra menú de campañas
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box

# Elegir campaña específica
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --campaña 2

# Batch: genera todas las campañas
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --todas

# Formato específico (default: carrusel feed 4:5)
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box \
                             --formato reel              # 9:16 + animación
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box \
                             --formato story             # 9:16 estático
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box \
                             --formato post_unico        # 4:5 single

# Variaciones por slide (en una sola request a fal.ai, no N requests separadas)
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --variaciones 3

# Forzar regeneración del cache de campañas
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --refresh

# Solo imagen, sin Canva
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --sin-canva
```

**Defaults para Instagram (importante):**
- `--formato carrusel` con aspect ratio `4:5` (feed vertical)
- Reels en `9:16` con `imagen-a-video` activo solo si `--formato reel`
- `1:1` queda como flag opcional (`--formato cuadrado`), no es default

**Zonas seguras al generar imágenes verticales:**
- Top 250px y bottom 250px se reservan para UI de Instagram
- El modelo recibe esto como restricción de composición en cada instrucción kontext
- El producto y elementos clave se mantienen en la zona central segura

**Variaciones eficientes**: pasar `num_images=N` en una sola llamada a fal.ai en vez de
hacer N llamadas. Más barato y más rápido.

### 6. Caching de campañas e historial

```
marcas/<marca>/escenas-cache.json   ← campañas generadas, persistidas
marcas/<marca>/historial.jsonl      ← log de qué se generó y publicó
```

Generar campañas en cada corrida es desperdicio. El cache se invalida solo con `--refresh`
o cuando cambia `brand-kit.json`. El historial permite feedback loop manual: marcar qué
campañas funcionaron en Instagram y pedirle al LLM "generá más como las que marqué bien".

```jsonl
{"campaña": "por-que-rinde-mas", "formato": "carrusel", "fecha": "2026-04-26",
 "imagenes": [...], "post_url_canva": "...", "performance": null}
```

### 7. Skill de Claude Code: `post-completo`

Encadena el script Python con Canva MCP en un solo comando de Claude Code:

```
Uso: "crea un carrusel de aceite-olein"

El skill:
1. Llama crear_post.py → obtiene N imágenes generadas + copy completo
2. Sube imágenes a Canva como assets
3. Genera carrusel/post/story con copy estructurado del brand-kit + logo + tipografía
4. Devuelve link editable
```

---

## Stack de herramientas

| Componente | Herramienta | Costo |
|---|---|---|
| Generación de campañas | Groq API — Qwen3 32B / Llama 3.3 70B | **Gratis** (1000 req/día c/u) |
| Generación de imagen | fal.ai flux-kontext-multi | ~$0.06 por imagen |
| Edición de imágenes | fal.ai flux-kontext | ~$0.04 por imagen |
| Imagen a video (Reels) | fal.ai (Kling/Veo image-to-video) | ~$0.30–0.80 por clip |
| Diseño del post | Canva MCP (via Claude Code) | Gratis (plan Canva) |
| Orquestación | Claude Code | Incluido |

> **Nota sobre modelos LLM**: se usan exclusivamente modelos del free tier de Groq.
> Llama 4 Maverick fue deprecado en febrero 2026; los recomendados ahora son
> Qwen3 32B (mejor JSON estructurado) y Llama 3.3 70B (mejor calidad general),
> ambos gratuitos con 1000 req/día. Para iteración rápida durante desarrollo,
> Llama 3.1 8B Instant ofrece 14400 req/día.

---

## Fallback si Groq no está disponible

El sistema tiene 3 niveles de fallback para generar campañas:

```
1. Groq API (LLM)         → campañas creativas específicas al producto   [preferido]
2. campañas.yaml (base)   → plantillas predefinidas por tipo_producto    [fallback]
3. Plantilla mínima       → 1 carrusel de 3 slides hardcoded              [último recurso]
```

---

## Orden de implementación

- [ ] **Fase 1 — Datos**: añadir `tipo_producto`, `accion_tipica`, `usos_tipicos`,
      `voz_marca` (con `ejemplos_propios`) a brand-kits
- [ ] **Fase 2 — Campañas base**: crear `config/campañas.yaml` con plantillas
      iniciales por tipo (carrusel, reel, story_set, post_unico)
- [ ] **Fase 3 — Generador**: `scripts/utils/campaign_generator.py` con Qwen3 32B
      (primario) + Llama 3.3 70B (fallback) + YAML (último recurso). Output incluye
      copy completo estructurado (hook + cuerpo + CTA + hashtags)
- [ ] **Fase 4 — Pipeline**: `scripts/crear_post.py` CLI con defaults verticales
      (4:5 / 9:16), caching en `escenas-cache.json`, `num_images` para variaciones,
      logging a `historial.jsonl`
- [ ] **Fase 5 — Reels**: integración imagen-a-video en fal.ai para `--formato reel`
- [ ] **Fase 6 — Skill**: `.claude/skills/post-completo.md` que encadena script + Canva MCP
- [ ] **Fase 7 — Test end-to-end** con aceite-olein y aurora-skincare:
      validar carrusel 4:5, reel 9:16, story set, y un post único
