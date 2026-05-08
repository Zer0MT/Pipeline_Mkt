# Guía de uso — Sistema de generación de contenido visual con IA

Este documento explica cómo usar el sistema, qué puedes hacer con él y cuáles son sus limitaciones actuales.

---

## ¿Qué es este sistema?

Un entorno personal para generar imágenes, vídeos y posts de Instagram completos usando inteligencia artificial, sin necesidad de Photoshop ni fotógrafo. Todo funciona desde la terminal de Windows con comandos simples.

El sistema conoce la identidad visual de tu marca (colores, iluminación, estilo, productos) y la aplica automáticamente. El flujo principal genera campañas de Instagram completas: imágenes con fal.ai + copy + instrucciones para montar el diseño en Canva.

El generador usa Claude API como motor primario (dos llamadas: escenas temp=0.85 + copy temp=0.55), con Groq como fallback si Claude no tiene créditos. Cada instrucción kontext se valida automáticamente antes de enviarse a fal.ai — si es genérica o usa vocabulario IA, se regenera sin intervención manual.

---

## Flujo de trabajo principal — Campañas de Instagram

```
brand-kit.json + referencias/producto/
    │
    ▼
crear_post.py  →  Claude genera 4 campañas (Groq fallback / YAML si no hay key)
    │
    ▼
Menú interactivo  →  Eliges campaña
    │
    ▼
fal.ai genera imágenes (flux-kontext o flux-pro-ultra)
    │
    ▼
outputs/  +  canva-data-<campaña>.json  +  historial.jsonl
    │
    ▼
Canva MCP  →  Post listo para publicar
```

---

## Antes de empezar (una sola vez)

```powershell
# 1. Crear y activar el entorno virtual
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar claves en el archivo .env
# FAL_KEY=fal_...       (requerida siempre)
# GROQ_API_KEY=gsk_...  (opcional; sin ella usa plantillas YAML)
```

Obtén tu key de fal.ai en: **fal.ai** → Settings → API Keys

---

## Lo que puedes hacer

### 1. Generar una campaña completa de Instagram (flujo principal)

```powershell
# Muestra menú de campañas y genera la que elijas
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml

# Campaña específica por número del menú
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --campaña 1

# Todas las campañas en batch
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --todas

# Forzar regeneración de campañas (útil si editaste el brand-kit)
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --refresh

# Solo imágenes, sin instrucciones de Canva
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --sin-canva

# Varias variaciones por slide (compara 3 opciones antes de elegir)
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --variaciones 3

# Preview de escenas antes de gastar créditos (muestra instrucciones kontext sin llamar a fal.ai)
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --preview

# Upscaling automático 2× de todas las imágenes generadas
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --upscale
```

**Formatos disponibles:**

| Flag | Ratio | Resolución | Ideal para |
|---|---|---|---|
| `--formato carrusel` (default) | 4:5 | 1080×1350 | Carrusel Instagram |
| `--formato post_unico` | 4:5 | 1080×1350 | Post individual |
| `--formato reel` | 9:16 | 1080×1920 | Reel (genera vídeo si la campaña lo incluye) |
| `--formato story` | 9:16 | 1080×1920 | Stories |
| `--formato cuadrado` | 1:1 | 1080×1080 | Feed cuadrado |

**Campañas disponibles para aceite-olein / botella-pet-845ml:**

| Campaña | Tipo | Descripción |
|---|---|---|
| `por-que-rinde-mas` | Carrusel 5 slides | Rendimiento técnico y economía |
| `vertido-perfecto` | Reel 1 slide | Macro del vertido elegante + vídeo Kling |
| `ciencia-del-freido` | Carrusel 4 slides | Educativo sobre temperatura 230°C |
| `oleín-post-unico` | Post único | Hero shot editorial premium |
| `accion-en-cocina` | Post único | **Escena narrativa** (mano inclinando botella PET en sartén) con tipografía expresiva jerárquica en paleta Oleín |

> Las campañas 1–4 se generan con Claude API (Groq fallback) y cambian en cada `--refresh`. Las plantillas del YAML siempre están disponibles como fallback.

---

#### Modos de generación de imagen

El sistema soporta dos modos según el tipo de campaña:

**Kontext (default):** usa `flux-kontext` con la foto del producto como referencia `[IMAGE 1]`. El modelo mantiene el envase exacto y lo coloca en distintas escenas. Ideal para carruseles donde necesitas consistencia de producto.

**Libre:** usa `flux-pro-ultra` sin imagen de referencia. El prompt describe la escena de acción desde cero (p. ej., una mano vertiendo aceite). Produce imágenes más naturales y narrativas, pero el modelo interpreta libremente el aspecto del producto. Actualmente activo en la campaña `frie-mejor-leon`.

---

#### Canva Design (nuevo)

Las campañas con `canva_design` exportan instrucciones completas de diseño tipográfico al archivo `canva-data-<campaña>.json`. Incluye:

- Zonas de layout: texto gancho, headline jerárquico, sub-headline, badges
- Paleta de colores exacta (hex)
- Tipografía recomendada (Anton / Impact / Bebas Neue)
- Instrucciones para crear brush strokes o rectángulos con opacidad como alternativa

Actualmente activo en la campaña `frie-mejor-leon`. El JSON se guarda en `marcas/<marca>/outputs/`.

---

### 2. Crear el post en Canva después de generar las imágenes

```
/post-completo
```

O dale la instrucción directamente a Claude Code:
```
Crea el post de la campaña frie-mejor-leon en Canva
```

El skill lee el `canva-data-<campaña>.json`, sube los assets a Canva MCP y arma el diseño con la tipografía y paleta del brand-kit. Devuelve un link editable.

---

### 3. Generar una imagen suelta (sin pipeline de campaña)

Útil para pruebas rápidas o para usar plantillas `.md` individuales.

```powershell
# Imagen simple desde plantilla
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla producto-hero

# Con foto del producto (kontext — mantiene el envase exacto)
python scripts/generar_imagen.py `
  --marca aceite-olein `
  --producto bag-in-box `
  --plantilla kontext-producto-fondo-comida `
  --imagen-producto marcas/aceite-olein/referencias/producto/Oleofinos_Render_Olein_1.png

# Con producto + logo (activa flux-kontext-multi automáticamente)
python scripts/generar_imagen.py `
  --marca aceite-olein `
  --producto bag-in-box `
  --plantilla kontext-producto-fondo-comida `
  --imagen-producto marcas/aceite-olein/referencias/producto/Oleofinos_Render_Olein_1.png `
  --imagen-logo marcas/aceite-olein/referencias/logo/logo.png

# Varias variaciones
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla producto-hero --variaciones 3
```

**Plantillas disponibles para aceite-olein:**

| Plantilla | Modo | Descripción |
|---|---|---|
| `producto-hero` | Generación | Producto como protagonista, fondo negro, iluminación dorada |
| `macro-aceite-vertiendose` | Generación | Macro del aceite cayendo desde el grifo |
| `escena-fritura` | Generación | Frituras en acción, cocina industrial |
| `cocina-profesional` | Generación | Contexto de cocina de alto rendimiento |
| `editorial-tecnico` | Generación | Estilo editorial técnico con datos |
| `ecommerce-fondo-neutro` | Generación | Fondo limpio para e-commerce |
| `kontext-producto-fondo-comida` | Edición `--imagen-producto` | Mantiene el envase exacto + escena gastronómica |
| `kontext-producto-escena-profesional` | Edición `--imagen-producto` | Mantiene el envase + cocina industrial |
| `mano-vertiendo-aceite` | Edición `--imagen-producto` | Mantiene el envase exacto de referencia, lo muestra siendo sostenido y vertiendo aceite en sartén caliente |

---

### 4. Generar un lote de imágenes

Ideal cuando necesitas un pack completo para una campaña.

```powershell
# Ver el plan y coste estimado sin gastar créditos
python scripts/generar_lote.py ejemplo-lanzamiento --dry-run

# Ejecutar el lote
python scripts/generar_lote.py ejemplo-lanzamiento
```

Edita o crea archivos YAML en la carpeta `lotes/` para definir tu propio pack.

---

### 5. Generar un vídeo animando una imagen

Primero necesitas una imagen generada (o cualquier foto del producto).

```powershell
# Ver los movimientos de cámara disponibles
python scripts/generar_video.py listar-presets

# Animar con el movimiento por defecto de la plantilla
python scripts/generar_video.py --imagen marcas/aceite-olein/outputs/imagen.png --marca aceite-olein --plantilla video-aceite-cayendo

# Animar con un preset específico
python scripts/generar_video.py --imagen marcas/aceite-olein/outputs/imagen.png --marca aceite-olein --plantilla video-producto-hero --preset slow-dolly-in
```

**Presets de cámara:** `slow-rotation`, `slow-dolly-in`, `subtle-parallax`, `tilt-up`, `zoom-out`

Los reels del pipeline `crear_post.py` generan vídeo automáticamente cuando la campaña es de tipo `reel`.

---

### 6. Recolectar referencias visuales de Instagram

Descarga posts de cuentas referencia para calibrar el generador con el estilo visual real del mercado. Las imágenes se analizan con Florence-2 y el perfil resultante se inyecta automáticamente en el prompt de Groq.

#### Paso 1 — Autenticación (una sola vez por cuenta)

Instagram bloquea las peticiones anónimas. Necesitas autenticarte con tu sesión activa:

```powershell
# Método recomendado: sessionid desde DevTools
# 1. Abre Instagram en Chrome y entra a tu cuenta
# 2. Abre DevTools (F12) → Application → Cookies → https://www.instagram.com
# 3. Copia el valor de la cookie "sessionid"
# 4. Ejecuta:
python scripts/scraper_referencias.py login-sessionid `
  --ig-user tu_usuario_instagram `
  --sessionid "26527565732%3Axxxxx%3A23%3Ayyyyy"

# La sesión se guarda localmente; no necesitas repetir este paso.
```

> **Seguridad:** El `sessionid` equivale a tu contraseña. No lo compartas. Cierra sesión en Instagram desde otro dispositivo si sospechas que fue comprometido.

#### Paso 2 — Recolectar posts

```powershell
# Recolectar posts de una o varias cuentas con análisis de IA (Florence-2)
python scripts/scraper_referencias.py recolectar `
  --marca aceite-olein `
  --cuenta aceiteolein `
  --cuenta herdezoficial `
  --max-posts 12

# Solo descargar imágenes, sin análisis de IA (más rápido)
python scripts/scraper_referencias.py recolectar `
  --marca aceite-olein `
  --cuenta aceiteolein `
  --sin-ia

# Ver qué referencias tienes ya descargadas
python scripts/scraper_referencias.py listar --marca aceite-olein

# Re-analizar imágenes ya descargadas (sin volver a descargar)
python scripts/scraper_referencias.py analizar --marca aceite-olein --cuenta aceiteolein
```

**Dónde se guardan:**
```
marcas/aceite-olein/referencias/instagram/
└── aceiteolein/
    ├── metadatos.json         ← likes, engagement, hashtags, fecha
    ├── analisis-estilo.json   ← perfil de estilo sintetizado por Florence-2
    └── *.jpg                  ← imágenes descargadas
```

#### Paso 3 — Actualizar campañas con las referencias

```powershell
# Regenerar campañas: Groq recibe automáticamente el perfil de estilo de las referencias
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --refresh
```

El analizador extrae tipo de escena (cocina, exterior, estudio), iluminación (natural, cálida, dramática) y ángulo (overhead, primer plano, 45°) de cada imagen. La síntesis de estilo se guarda en `brand-kit.json` bajo `referencias_instagram.escenas_exitosas`.

> **Rate limiting:** el scraper espera 8–15 segundos entre requests para no activar bloqueos de Instagram. Con 12 posts cuenta aproximadamente 2–3 minutos.

---

### 7. Upscaling manual de una imagen

Amplía cualquier imagen generada a 2× o 4× usando el modelo `clarity-upscaler` de fal.ai. Preserva detalles y añade nitidez sin artefactos.

```powershell
# Upscale 2× (por defecto)
python scripts/upscale.py marcas/aceite-olein/outputs/imagen.png

# Upscale 4× con parámetros personalizados
python scripts/upscale.py marcas/aceite-olein/outputs/imagen.png `
  --factor 4 `
  --creativity 0.4 `
  --resemblance 0.8
```

| Parámetro | Rango | Default | Efecto |
|---|---|---|---|
| `--factor` | 2 / 4 | 2 | Factor de ampliación |
| `--creativity` | 0.0–1.0 | 0.35 | Mayor = más detalle añadido (puede cambiar detalles) |
| `--resemblance` | 0.0–1.0 | 0.85 | Mayor = más fiel al original |

La imagen ampliada se guarda junto al original con sufijo `_upscaled`.

El flag `--upscale` en `crear_post.py` aplica upscaling 2× automáticamente a cada slide generado antes de guardarlo.

---

### 8. Entrenar un LoRA para tu producto

Cuando quieres que el modelo aprenda exactamente cómo es tu producto (forma del envase, etiqueta, colores precisos) y lo reproduzca de forma consistente.

```powershell
python scripts/entrenar_lora.py `
  --marca aceite-olein `
  --producto bag-in-box `
  --carpeta-imagenes marcas/aceite-olein/referencias `
  --trigger-word OLEIN_BAG
```

Después del entrenamiento, el LoRA se activa automáticamente con `--modelo flux-dev`.

---

### 9. Añadir una nueva marca

1. Crea la carpeta: `marcas/mi-marca/`
2. Crea las subcarpetas: `referencias/producto/`, `referencias/logo/`, `prompts-maestros/`, `loras/`, `outputs/`
3. Copia `marcas/aceite-olein/brand-kit.json` y edita los 10 campos requeridos
4. Pon la imagen del producto en `referencias/producto/` (se detecta automáticamente)
5. Añade al brand-kit los campos `tipo_producto`, `accion_tipica` y `usos_tipicos` en el producto
6. Añade `voz_marca.tono`, `voz_marca.no_decir` y `voz_marca.ejemplos_propios` a nivel raíz

**Campos mínimos requeridos en brand-kit.json:**
`nombre`, `slug`, `sector`, `descripcion`, `identidad_visual`, `paleta_colores`, `iluminacion_preferida`, `ambientes_marca`, `especificaciones_tecnicas`, `voz_marca`

**Campos opcionales que mejoran la calidad visual:**

| Campo | Ubicación en brand-kit | Efecto |
|---|---|---|
| `escenas_prohibidas` | raíz | Lista de escenas/estilos que el generador evitará explícitamente |
| `identidad_visual.referencias_fotograficas` | `identidad_visual` | Referencias concretas (revista, fotógrafo) que Groq usa para calibrar el estilo |
| `referencias_instagram.escenas_exitosas` | `referencias_instagram` | Escenas de posts reales con buen engagement (auto-poblado por el scraper) |
| `referencias_instagram.hashtags_efectivos` | `referencias_instagram` | Hashtags de alto engagement en la categoría (auto-poblado por el scraper) |

```json
// Ejemplo de campos opcionales
{
  "escenas_prohibidas": [
    "fondos blancos tipo ecommerce",
    "flat lay genérico sin contexto cultural"
  ],
  "identidad_visual": {
    "referencias_fotograficas": [
      "Saveur Magazine — cocinas reales, manos en acción, luz de ventana lateral cálida"
    ]
  },
  "referencias_instagram": {
    "escenas_exitosas": [],
    "hashtags_efectivos": ["#tag1", "#tag2"]
  }
}
```

---

### 10. Añadir una nueva campaña YAML (sin Groq)

Edita `config/campañas.yaml` bajo la clave de `tipo_producto` correspondiente. Cada campaña puede usar:

```yaml
- nombre: mi-campaña
  tipo: post_unico          # carrusel | reel | post_unico
  formato: "4:5"
  descripcion: "Una línea"
  slides:
    - rol: hero

      # Opción A — Kontext (mantiene el producto de referencia)
      instruccion_kontext: "Keep the product in [IMAGE 1] exactly as shown..."
      copy_overlay: "Texto máx 5 palabras"

      # Opción B — Libre (generación desde cero, sin imagen de referencia)
      tipo_generacion: libre
      prompt_generacion: "Cinematic scene in English..."
      num_inference_steps: 28
      guidance_scale: 3.5
      copy_overlay: "VERBO RESULTADO"

  # Opcional: instrucciones de diseño tipográfico para Canva
  canva_design:
    estilo: "expressive-typography"
    layout: [...]
    tipografia: {...}
    colores: {...}

  copy:
    hook: "..."
    cuerpo: "...\n..."
    cta: "..."
    hashtags: ["#tag1"]
```

---

## Dónde se guardan los archivos generados

```
marcas/
└── aceite-olein/
    ├── outputs/
    │   ├── 2026-04-27_aceite-olein_bag-in-box_frie-mejor-leon-s1_v01.jpg
    │   ├── 2026-04-27_aceite-olein_bag-in-box_frie-mejor-leon-s1_v01_upscaled.jpg
    │   ├── canva-data-frie-mejor-leon.json   ← instrucciones de diseño para Canva
    │   └── ...
    ├── historial.jsonl     ← registro de todas las campañas ejecutadas
    ├── escenas-cache.json  ← caché de campañas Groq (se invalida con --refresh)
    ├── loras/
    └── referencias/
        └── instagram/
            └── aceiteolein/
                ├── metadatos.json
                ├── analisis-estilo.json
                └── *.jpg
```

El nombre de imagen incluye fecha, marca, producto, nombre de campaña, slide e índice de versión automático.

---

## Coste estimado por operación

| Operación | Modelo | Coste aprox. |
|---|---|---|
| Imagen narrativa libre (sin referencia) | flux-pro-ultra | $0.06 |
| Imagen con referencia visual (kontext) | flux-kontext | $0.04 |
| Imagen con producto + logo (multi-ref) | flux-kontext-multi | $0.06 |
| Imagen estilo editorial alternativo | recraft-v3 | $0.04 |
| Imagen lifestyle | seedream | $0.03 |
| Imagen con LoRA | flux-dev | $0.025 |
| Upscaling 2× de una imagen | clarity-upscaler | ~$0.02 |
| Upscaling 4× de una imagen | clarity-upscaler | ~$0.04 |
| Análisis de imagen con Florence-2 | florence-2-large | ~$0.001 |
| Vídeo 5-10s | Kling pro | $0.35 |
| Entrenamiento LoRA (~1000 pasos) | flux-lora | ~$3.00 |

> Usa siempre `--dry-run` en los lotes para ver el coste antes de ejecutar.
> Una campaña de 4-5 slides kontext cuesta aproximadamente $0.16–$0.20.
> Con `--upscale`, añade ~$0.02 por slide al coste total.
> El scraper de Instagram usa Florence-2 solo si no pasas `--sin-ia` (~$0.01 por 12 imágenes).

---

## Limitaciones actuales

### Calidad y consistencia
- **En modo libre, el modelo interpreta el producto.** Sin referencia de imagen, el modelo genera "una botella Oleín" según su entrenamiento, no la tuya exacta. Para consistencia de envase usa modo kontext.
- **En modo kontext, el modelo puede cambiar detalles menores del packaging.** El LoRA entrenado es más preciso que kontext para fidelidad exacta.
- **Los prompts generan resultados aleatorios.** Dos ejecuciones del mismo comando producen imágenes distintas. Usa `--variaciones 3` y quédate con la mejor.

### Modelos y compatibilidad
- **Imagen de referencia (`instruccion_kontext` / `--imagen-producto`):** solo `flux-kontext` y `seedream`
- **Múltiples referencias (producto + logo):** solo `flux-kontext-multi`
- **LoRA:** solo `flux-dev`
- **Generación libre (sin referencia):** `flux-pro-ultra`, `recraft-v3`, `flux-dev`
- **Los vídeos requieren siempre una imagen base.** No se puede generar vídeo directamente desde prompt de texto.

### Tiempos de espera
- **Las imágenes tardan 15–60 segundos** dependiendo del modelo y la carga de fal.ai.
- **Los vídeos tardan 2–5 minutos** por generación.
- **El entrenamiento de LoRA tarda 5–20 minutos** y no debe interrumpirse.

### Caché de campañas
- **El caché de Groq se invalida** cuando cambia el hash del brand-kit o se usa `--refresh`.
- **Sin `GROQ_API_KEY`**, el sistema usa las plantillas de `config/campañas.yaml` como fallback.
- **Las campañas del YAML siempre están disponibles**, independientemente del caché.
- **Si el prompt supera el límite del modelo (error 413)**, el sistema reintenta automáticamente con un prompt compacto (sin referencias fotográficas, sin escenas prohibidas, con menos ejemplos de copy) antes de cambiar de modelo. La cadena completa: Qwen3-32B full → Qwen3-32B compacto → Llama-3.3-70B full → Llama-3.3-70B compacto → YAML → mínimo hardcoded.

### Scraping de Instagram
- **Requiere autenticación.** Instagram bloquea peticiones anónimas desde 2022. Necesitas autenticarte con `login-sessionid` antes de recolectar.
- **El sessionid caduca** si cierras sesión en Instagram desde ese navegador o si Instagram lo invalida. En ese caso repite el proceso de `login-sessionid`.
- **Rate limiting activo:** el scraper espera 8–15 segundos entre requests. Con 12 posts espera 2–3 minutos. No reducir este intervalo para evitar bloqueos.
- **Los errores 403 en la descarga de imágenes son esperables** en algunos posts (contenido restringido, CDN temporal). El scraper los omite y sigue con el resto.

### Costes
- **Cada generación consume créditos de fal.ai.** No hay caché de imágenes: mismos parámetros = nueva llamada = nuevo coste.
- **Los errores de red en vídeos o LoRAs pueden consumir créditos sin producir output.** Los reintentos automáticos tienen límite (3 intentos).

---

## Preguntas frecuentes

**¿Cuál es la diferencia entre `tipo_generacion: kontext` y `tipo_generacion: libre`?**
Kontext usa tu foto del producto como referencia y el modelo la edita para colocarla en distintas escenas (el envase se preserva). Libre genera la escena completamente desde el prompt de texto, sin restricción de referencia — produce escenas más naturales y narrativas (como personas usando el producto), pero el modelo decide cómo es el envase.

**¿Qué es el `canva_design` en la campaña `accion-en-cocina`?**
Es un bloque de instrucciones de diseño tipográfico que se exporta junto a las imágenes. Define zonas de layout (texto gancho, headline con jerarquía visual fuerte, badges), paleta de colores exacta de Oleín (`#0A0A0A` negro + `#C9A861` dorado) y tipografía recomendada (Anton / Impact) para que el skill `/post-completo` o Canva MCP armen automáticamente un post con tipografía expresiva adaptada a la identidad de la marca.

**¿Puedo usar mis propias fotos como punto de partida?**
Sí. Usa `--imagen-producto ruta/a/tu/foto.jpg` con cualquier plantilla `kontext-*`. El modelo la toma como referencia y genera variaciones manteniendo el diseño del envase.

**¿El sistema sube mis imágenes a internet?**
Sí, temporalmente a fal.ai. Las imágenes de referencia (producto, logo) se suben al CDN de fal.ai para que el modelo pueda procesarlas. No se usan para entrenar modelos globales.

**¿Cómo fuerzo que se regeneren las campañas con Groq?**
Usa `--refresh`. Esto invalida el caché local y llama de nuevo a Groq para generar 4 campañas nuevas con el prompt actualizado.

**¿Puedo añadir más modelos?**
Sí. Edita `config/modelos.yaml` con el endpoint de fal.ai que quieras usar bajo la sección `imagen`, y referéncialo en el frontmatter de cualquier plantilla `.md`.

**¿Qué pasa si se corta internet durante un entrenamiento?**
El trabajo continúa en los servidores de fal.ai. Consulta tu dashboard en fal.ai para recuperar el archivo `.safetensors`.

**¿Qué hace `--preview`?**
Muestra las instrucciones kontext de cada slide en pantalla (texto) antes de llamar a fal.ai. Útil para revisar si el prompt es correcto antes de gastar créditos. No genera ninguna imagen ni consume créditos.

**¿En qué se diferencia `--upscale` de escalar en Canva?**
`--upscale` usa `clarity-upscaler` de fal.ai, un modelo de IA que reconstruye detalle al ampliar. Escalar en Canva (o cualquier software de edición) solo interpola píxeles — el resultado es más borroso. Usa `--upscale` cuando necesites la imagen a 4K o para imprimir.

**¿Para qué sirven las referencias de Instagram?**
Para que el generador de campañas (Groq) conozca qué tipo de escenas funcionan bien en tu categoría. Las imágenes se analizan con Florence-2 y el perfil extraído (tipo de escena, iluminación, ángulo) se inyecta como contexto en el prompt de Groq. Cuanto más precisas sean las referencias, más alineadas estarán las campañas con el estilo visual del mercado.

**¿Hay riesgo de que me baneen de Instagram por scrapear?**
El riesgo es bajo si eres cauteloso: usa una cuenta de baja actividad (no tu cuenta personal principal), respeta el rate limiting incorporado (8–15s entre requests), y no scrapees más de 20-30 posts por sesión. El scraper no da likes, no sigue cuentas ni interactúa — solo lee posts públicos.

**¿Por qué falla el scraper con "403 Forbidden" aunque esté autenticado?**
Los errores 403 al descargar imágenes individuales son normales en Instagram — algunos CDN URLs tienen caducidad corta. El scraper los omite y continúa. Si el 403 aparece al acceder al perfil en sí (antes de descargar), la sesión puede haber caducado: repite `login-sessionid`.

**¿Qué hago si Groq falla con el error 413?**
No tienes que hacer nada — el sistema reintenta automáticamente con un prompt más compacto. Si ves en los logs `"usando prompt compacto"`, significa que el brand-kit tiene muchos campos opcionales y el prompt completo excedía el límite del modelo. El resultado sigue siendo funcional; si quieres máxima calidad, usa `GROQ_API_KEY` con Llama-3.3-70B que tiene límite más alto.

---

## Atajos rápidos para recordar

```powershell
# Campaña completa de Instagram (menú interactivo)
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml

# Preview de escenas antes de gastar créditos
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --preview

# Campaña con upscaling automático 2×
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --upscale

# Regenerar campañas desde Groq (nuevo brief o tras editar brand-kit)
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml --refresh

# Imagen suelta con referencia de producto
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla kontext-producto-fondo-comida --imagen-producto marcas/aceite-olein/referencias/producto/Oleofinos_Render_Olein_1.png

# Upscaling manual de una imagen
python scripts/upscale.py marcas/aceite-olein/outputs/imagen.png

# Autenticar scraper de Instagram (primera vez)
python scripts/scraper_referencias.py login-sessionid --ig-user mi_usuario --sessionid "valor_de_sessionid"

# Recolectar referencias de Instagram
python scripts/scraper_referencias.py recolectar --marca aceite-olein --cuenta aceiteolein --max-posts 12

# Ver outputs recientes
Get-ChildItem marcas\aceite-olein\outputs | Sort-Object LastWriteTime -Descending | Select-Object -First 10 Name

# Animar imagen a vídeo
python scripts/generar_video.py --imagen marcas/aceite-olein/outputs/<nombre>.jpg --marca aceite-olein --plantilla video-aceite-cayendo --preset slow-dolly-in
```
