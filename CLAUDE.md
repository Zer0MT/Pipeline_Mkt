# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Comandos principales

Activar el entorno virtual (PowerShell) antes de ejecutar cualquier script:
```powershell
.venv\Scripts\Activate.ps1
```

Generar una imagen:
```powershell
python scripts/generar_imagen.py --marca aurora-skincare --producto serum-vitamina-c --plantilla producto-bodegon
python scripts/generar_imagen.py --marca aurora-skincare --producto serum-vitamina-c --plantilla ecommerce-fondo-blanco --variaciones 3

# Edición kontext con foto del producto (el modelo edita en vez de generar desde cero)
python scripts/generar_imagen.py --marca aurora-skincare --producto serum-vitamina-c --plantilla kontext-producto-bodegon-editorial --imagen-producto marcas/aurora-skincare/referencias/serum-frontal.jpg

# Edición kontext con producto + logo (usa flux-kontext-multi automáticamente)
python scripts/generar_imagen.py --marca aceite-olein --producto bag-in-box --plantilla kontext-producto-fondo-comida --imagen-producto marcas/aceite-olein/referencias/producto-frontal.jpg --imagen-logo marcas/aceite-olein/referencias/logo/logo-principal.png
```

Generación por lotes:
```powershell
python scripts/generar_lote.py ejemplo-lanzamiento --dry-run   # previsualizar sin gastar créditos
python scripts/generar_lote.py ejemplo-lanzamiento
```

Generar vídeo desde imagen existente:
```powershell
python scripts/generar_video.py --imagen marcas/aurora-skincare/outputs/imagen.png --marca aurora-skincare --plantilla video-producto-rotacion
python scripts/generar_video.py ... --preset slow-dolly-in   # override de movimiento de cámara
python scripts/generar_video.py listar-presets               # ver presets disponibles
```

Entrenar un LoRA:
```powershell
python scripts/entrenar_lora.py --marca aurora-skincare --producto serum-vitamina-c --carpeta-imagenes marcas/aurora-skincare/referencias --trigger-word AURORA_SERUM
```

Generar campaña completa de Instagram (pipeline automático):
```powershell
# Muestra menú de campañas disponibles y genera la elegida
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box

# Campaña específica (número del menú)
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --campaña 1

# Todas las campañas en batch
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --todas

# Formato específico (carrusel 4:5 por defecto)
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --formato reel
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --formato story
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --formato post_unico

# Forzar regeneración del cache de campañas
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --refresh

# Solo imágenes sin flujo de Canva
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --sin-canva

# Preview de escenas antes de gastar créditos (Mejora 8)
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --preview

# Upscaling automático 2× de todas las imágenes generadas (Mejora 9)
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --upscale
```

Upscaling manual de una imagen existente:
```powershell
python scripts/upscale.py marcas/aceite-olein/outputs/imagen.png
python scripts/upscale.py marcas/aceite-olein/outputs/imagen.png --factor 4 --creativity 0.4 --resemblance 0.8
```

Analizar y marcar performance de campañas (para alimentar el sistema de aprendizaje):
```powershell
# Marcar performance de campañas sin calificar (interactivo)
python scripts/performance.py marcar --marca aceite-olein

# Ver historial completo de campañas con su performance
python scripts/performance.py ver --marca aceite-olein
python scripts/performance.py ver --marca aceite-olein --nivel alta

# Exportar resumen de campañas de alto performance (para referencia)
python scripts/performance.py exportar --marca aceite-olein
```

Adaptar campaña a otro formato (carrusel → story o reel):
```powershell
# Adaptar slide hero de un carrusel a formato story 9:16
python scripts/adaptar_formato.py --marca aceite-olein --campaña por-que-rinde-mas --de carrusel --a story

# Usar un slide específico como base (--slide 2 = segundo slide del carrusel)
python scripts/adaptar_formato.py --marca aceite-olein --campaña por-que-rinde-mas --de carrusel --a story --slide 2

# Generar múltiples variaciones del story
python scripts/adaptar_formato.py --marca aceite-olein --campaña por-que-rinde-mas --a story --variaciones 3
```

Scraping de referencias de Instagram (para calibrar estilo visual del generador):
```powershell
# PASO 1 — Autenticar una sola vez (elige el método que funcione)

# Método A: importar sessionid desde DevTools del navegador (más confiable)
# Abre instagram.com → F12 → Application → Cookies → copia el valor de "sessionid"
python scripts/scraper_referencias.py login-sessionid --ig-user TU_USUARIO --sessionid "VALOR_SESSIONID"

# Método B: importar cookies exportadas con extensión Cookie-Editor (JSON plano)
python scripts/scraper_referencias.py login-cookies --ig-user TU_USUARIO --cookies-file instagram_cookies.json

# Método C: importar desde navegador con browser-cookie3 (Chrome/Firefox/Edge)
python scripts/scraper_referencias.py login --ig-user TU_USUARIO --browser chrome

# PASO 2 — Recolectar posts (requiere --ig-user tras autenticar)
python scripts/scraper_referencias.py recolectar --marca aceite-olein --cuenta aceiteolein --max-posts 24 --ig-user TU_USUARIO

# Múltiples cuentas en una sola llamada
python scripts/scraper_referencias.py recolectar --marca aceite-olein --cuenta aceiteolein --cuenta aceitebetis --max-posts 12 --ig-user TU_USUARIO

# Recolectar sin análisis de IA (solo descarga imágenes y metadatos)
python scripts/scraper_referencias.py recolectar --marca aceite-olein --cuenta aceiteolein --sin-ia --ig-user TU_USUARIO

# PASO 3 — Analizar estilo visual con Florence-2 (requiere FAL_KEY)
python scripts/scraper_referencias.py analizar --marca aceite-olein --cuenta aceiteolein

# Listar referencias recolectadas para una marca
python scripts/scraper_referencias.py listar --marca aceite-olein

# Analizar tendencias de hashtags (sin requests nuevas — usa metadatos ya descargados)
python scripts/scraper_referencias.py tendencias --cuenta aceiteolein --cuenta aceitebetis --top 20
python scripts/scraper_referencias.py tendencias --cuenta aceiteolein --min-engagement 0.5 --top 15

# PASO 4 — Regenerar campañas con las nuevas referencias
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box --refresh
```

Instalar dependencias:
```powershell
pip install -r requirements.txt
pip install instaloader        # requerido para scraper_referencias.py
pip install browser-cookie3   # opcional — solo para el método login --browser
```

## Arquitectura

### Flujo de datos principal

`brand-kit.json` + plantilla `.md` → `prompt_composer.py` → prompt resuelto → `fal_client.run()` → URL → `output_manager.py` → archivo en `outputs/`

Todos los scripts CLI siguen el mismo patrón: cargan brand-kit, resuelven plantilla, determinan endpoint, llaman fal.ai con reintentos, guardan output.

### Capas del sistema

**`scripts/utils/`** — utilidades sin estado compartido entre sí:
- `brand_loader.py`: carga y valida `brand-kit.json`; `obtener_por_ruta()` navega el JSON con notación de puntos (ej. `"iluminacion_preferida.tipo_principal"`)
- `prompt_composer.py`: resuelve placeholders `{{...}}` en plantillas `.md`. Tres tipos: directos con prefijo `producto.` o `marca.`, aleatorios sin repetición (definidos en `MAPEO_ALEATORIOS`), y paleta (`MAPEO_PALETA`). Soporta filtros `join()`, `upper`, `lower`. `inyectar_base()` antepone `plantilla-base.md` antes de `# PARAMETROS`
- `output_manager.py`: genera nombres `YYYY-MM-DD_marca_producto_plantilla_v01.ext` con auto-incremento de versión
- `campaign_generator.py`: genera campañas con dos llamadas a Groq — escenas (temp=0.85) + refinado de copy (temp=0.55). Incluye validador de instrucciones kontext con regeneración automática.
- `reference_analyzer.py`: analiza imágenes de referencia con Florence-2 (fal.ai) y extrae perfil de estilo visual estructurado

**Scripts CLI** (`generar_imagen.py`, `generar_lote.py`, `generar_video.py`, `entrenar_lora.py`): todos usan Typer + Rich, cargan `.env` con `FAL_KEY`, implementan `_ejecutar_con_reintentos()` con backoff exponencial.

### Resolución de modelo (prioridad)
1. `--modelo` CLI override → busca clave en `config/modelos.yaml` sección `imagen`
2. `modelo_recomendado_ref` del frontmatter de la plantilla → navega el brand-kit para obtener el endpoint
3. Fallback: `flux-pro-ultra`

### Estructura de plantillas `.md`

```
---
frontmatter YAML (nombre, descripcion, modelo_recomendado_ref, ratio, casos_uso)
---

# PROMPT
texto con placeholders {{...}}

# PARAMETROS
num_inference_steps: 30
guidance_scale: 3.5
```

`# PARAMETROS` es opcional. El bloque `plantilla-base.md` se inyecta al final del prompt antes de `# PARAMETROS`.

### LoRAs
Se activan automáticamente en `generar_imagen.py` si el producto tiene `lora_url` en el brand-kit **y** el modelo soporta `soporta_lora: true` (actualmente solo `flux-dev`). `entrenar_lora.py` actualiza `brand-kit.json` automáticamente con `lora_entrenado`, `lora_url` y `trigger_word_lora`.

### Añadir una nueva marca
1. Crear `marcas/<slug>/` con subcarpetas `referencias/`, `prompts-maestros/`, `loras/`, `outputs/`
2. Copiar y editar `brand-kit.json` de aurora-skincare
3. Los 10 campos de `CAMPOS_REQUERIDOS` en `brand_loader.py` son obligatorios

### Plantillas de edición kontext (`modo_generacion: edicion`)

Las plantillas con `modo_generacion: edicion` en su frontmatter están diseñadas para funcionar con `--imagen-producto`. El prompt NO describe el producto desde cero — le dice a kontext "mantén [IMAGE 1] exactamente igual, cambia solo el entorno". Esto evita que el modelo reinterprete o regenere el envase.

- `[IMAGE 1]` = foto del producto (`--imagen-producto`)
- `[IMAGE 2]` = logo (`--imagen-logo`), activa `flux-kontext-multi` automáticamente

### Pipeline automático de campañas (`crear_post.py`)

Flujo completo sin tocar plantillas:

```
brand-kit.json (con tipo_producto, accion_tipica, voz_marca)
    + referencias/producto/*.png
    + referencias/logo/*.png
        │
        ▼
[campaign_generator.py] — Groq API (Qwen3 32B primario / Llama 3.3 70B fallback)
    Genera 4 campañas (carrusel ×2, reel, post_unico) con instrucciones kontext + copy
        │
        ▼
[escenas-cache.json] — persiste campañas por marca/producto (invalidado con --refresh)
        │
        ▼
[crear_post.py] — Usuario elige campaña del menú (o --campaña N / --todas)
    → Sube referencias a fal.ai
    → Llama flux-kontext-multi por slide (num_images=variaciones por request)
    → Si --formato reel: llama Kling imagen-a-video en el slide hero
    → Guarda en outputs/ + loguea en historial.jsonl
    → Instrucciones para Canva (/post-completo)
```

**Campos requeridos en brand-kit para el pipeline automático** (en cada producto):
- `tipo_producto`: clave que indexa las plantillas en `config/campañas.yaml`
- `accion_tipica`: qué hace el usuario con el producto
- `usos_tipicos`: lista de usos

**Campos requeridos en brand-kit a nivel raíz:**
- `voz_marca.tono`, `voz_marca.no_decir`, `voz_marca.ejemplos_propios`

**Fallbacks del generador** (en orden):
1. Groq Qwen3 32B, prompt completo → 2. Groq Qwen3 32B, prompt compacto (si error 413) → 3. Groq Llama 3.3 70B, prompt completo → 4. Groq Llama 3.3 70B, prompt compacto → 5. `config/campañas.yaml` → 6. plantilla mínima hardcoded

El **prompt compacto** se activa automáticamente cuando Groq devuelve error 413 (request too large). Omite referencias fotográficas, escenas de Instagram y reduce ambientes para reducir tokens. No requiere intervención manual.

**Flujo de generación de campañas (dos llamadas a Groq):**
1. Primera llamada (temp=0.85, max_tokens=3500): genera campañas completas con escenas creativas + copy inicial
2. Validación automática: verifica que cada instrucción kontext tenga lente, fuente de luz y apertura. Si no, la regenera con una llamada adicional.
3. Segunda llamada (temp=0.55, max_tokens=2048): refina el copy para mayor consistencia de voz de marca

**Coherencia visual entre slides (Mejora 1):** `sistema_visual` de la campaña se inyecta como prefijo en cada instrucción kontext antes de llamar a fal.ai.

**Quality steps diferenciados (Mejora 6):** Slides hero/hook usan 35 steps; contexto/detalle/beneficio usan 28; cta/cierre usan 25.

**Routing de modelos por rol (Sprint 3):** slides `hero` y `hook` usan `flux-kontext-max` (mayor adherencia al prompt, $0.08); slides con `escena_tipo: personas/lifestyle/familia` usan `seedream` (mejor renderizado de personas).

**Validador kontext ampliado:** Rechaza instrucciones con términos dark/studio prohibidos (`dark background`, `studio setup`, etc.) y que no incluyan ángulo de cámara explícito. Las instrucciones rechazadas se regeneran automáticamente.

**Estructura viral inyectada:** Para productos de tipo comida/aceite, el prompt de Groq incluye la estructura de posts virales en Instagram México (hook en movimiento, close-up de resultado, contexto familiar, CTA de guardar/etiquetar).

**Historial de alto performance:** Campañas marcadas como "alta" con `performance.py` se inyectan como referencia en el próximo prompt de Groq (`--refresh`).

**`sistema_visual` en fallback YAML:** Todas las campañas del `config/campañas.yaml` tienen ahora su propio `sistema_visual` alineado al brand-kit. Oleín usa estética mexicana (talavera, madera rústica, luz natural de ventana) en vez de dark/industrial.

### Módulo de referencias de Instagram (`scraper_referencias.py`)

Flujo para calibrar el generador con referencias reales del mercado:
```
cuentas de referencia (@cuenta1, @cuenta2)
    → scraper_referencias.py [Instaloader, rate 8-15s]
    → marcas/<marca>/referencias/instagram/<cuenta>/
        ├── metadatos.json (likes, engagement, hashtags, fecha)
        └── *.jpg (imágenes descargadas)
    → reference_analyzer.py [Florence-2 via fal-ai/florence-2-large/image-to-text]
    → brand-kit.json campo referencias_instagram
        ├── escenas_exitosas: ["cocina + overhead + luz cálida: ...", ...]
        └── hashtags_efectivos: ["#tag1", "#tag2", ...]
    → campaign_generator.py lo inyecta en el prompt de Groq automáticamente
```

**Autenticación del scraper** — Instagram bloquea acceso anónimo. Tres métodos (de más a menos confiable):
1. `login-sessionid` — copia el valor de la cookie `sessionid` desde DevTools (F12 → Application → Cookies)
2. `login-cookies` — exporta con extensión Cookie-Editor (JSON plano, no cifrado) y pasa el archivo
3. `login --browser chrome` — requiere `pip install browser-cookie3` (puede fallar en Windows por cifrado DPAPI)

La sesión se guarda en `~/.config/instaloader/session-USUARIO`. Dura semanas sin necesidad de renovar.

**Subcomandos disponibles de `scraper_referencias.py`:**
- `login-sessionid` — autenticar con valor de cookie sessionid
- `login-cookies` — autenticar desde archivo JSON de Cookie-Editor o formato Netscape
- `login --browser` — autenticar desde navegador con browser-cookie3
- `recolectar` — descargar posts (acepta `--ig-user`, `--max-posts`, `--sin-ia`, `--cuenta` múltiple)
- `analizar` — re-analizar imágenes ya descargadas con Florence-2
- `listar` — ver resumen de referencias por cuenta

**Campos opcionales del brand-kit para mejorar calidad visual:**
- `escenas_prohibidas`: lista de escenas/estilos que el generador debe evitar para esta marca
- `identidad_visual.referencias_fotograficas`: referencias fotográficas concretas (revista, fotógrafo, estilo)
- `referencias_instagram.escenas_exitosas`: escenas de posts reales con buen engagement (auto-poblado por scraper)
- `referencias_instagram.hashtags_efectivos`: hashtags de alto engagement en la categoría (auto-poblado)

**Nota:** En modo compacto (fallback 413), `escenas_prohibidas` y `referencias_fotograficas` se omiten del prompt de Groq para reducir tokens. Las instrucciones kontext siguen usando el `sistema_visual_default` del brand-kit.

### Canva MCP — Posts completos

Para crear el post en Canva después de generar las imágenes:

```
/post-completo
```

El skill (`scripts/utils/campaign_generator.py`) encadena `crear_post.py` con las llamadas a Canva MCP: sube assets, arma el diseño con tipografía y paleta del brand-kit, devuelve link editable.

### Variables de entorno requeridas
- `FAL_KEY=fal_...` — siempre requerida
- `GROQ_API_KEY=gsk_...` — opcional; sin ella el generador usa `config/campañas.yaml` como fallback

### Configuración
- `.env` en la raíz (no commitear)
- `config/modelos.yaml`: endpoints fal.ai, costes estimados, presets de cámara para vídeo
- `config/campañas.yaml`: plantillas base de campañas por `tipo_producto` (fallback sin Groq)
- Modelos de imagen disponibles: `flux-pro-ultra`, `flux-kontext`, `flux-kontext-multi`, `seedream`, `flux-dev`

### Estructura de archivos clave

```
scripts/
├── crear_post.py          — pipeline principal de campañas Instagram
├── generar_imagen.py      — generación individual con plantillas .md
├── generar_lote.py        — generación por lotes desde YAML
├── generar_video.py       — imagen → video con Kling
├── entrenar_lora.py       — fine-tuning de producto en fal.ai
├── upscale.py             — upscaling 2×/4× via clarity-upscaler
├── performance.py         — gestión de performance: marcar/ver/exportar historial de campañas
├── adaptar_formato.py     — adapta campañas entre formatos (carrusel → story/reel)
├── scraper_referencias.py — scraper Instagram con Instaloader (6 subcomandos: + tendencias)
└── utils/
    ├── brand_loader.py        — carga y validación de brand-kit.json
    ├── prompt_composer.py     — resolución de placeholders {{...}} en plantillas
    ├── output_manager.py      — nombres de archivo y descarga desde URL
    ├── campaign_generator.py  — generador Groq con 2 llamadas + validador kontext + estructura viral
    └── reference_analyzer.py — análisis visual Florence-2 + síntesis de estilo

marcas/<slug>/
├── brand-kit.json
├── escenas-cache.json           — cache de campañas generadas (invalidado con --refresh)
├── historial.jsonl              — log de todas las generaciones
├── outputs/                     — imágenes y videos generados
│   └── canva-data-<campaña>.json
└── referencias/
    ├── producto/                — foto real del producto (auto-detectada)
    ├── logo/                    — logo en variantes
    └── instagram/<cuenta>/      — posts descargados + metadatos.json
```
