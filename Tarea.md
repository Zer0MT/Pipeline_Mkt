# PROYECTO: Sistema personal de generación de contenido visual con IA

Quiero que construyas conmigo un sistema personal en Python para generar imágenes y vídeos de marca con IA, usando APIs de fal.ai. Trabajo en Windows 11 con PowerShell.
Crea un venv para instalar todas las dependencias.
Antes de escribir nada de código, lee este brief completo y dime: (1) si tienes alguna duda crítica de diseño antes de empezar, (2) tu plan de ejecución por fases, y (3) qué necesitas que confirme antes de la Fase 1.

---

## OBJETIVO DEL SISTEMA

Tener un entorno donde pueda:
1. Gestionar múltiples marcas con sus brand kits estructurados.
2. Generar imágenes de producto coherentes con la identidad de cada marca.
3. Componer prompts automáticamente desde plantillas modulares + datos de marca.
4. Generar variaciones por lotes desde archivos de configuración.
5. Generar vídeos animando imágenes ya generadas.
6. Entrenar y usar LoRAs personalizados por producto/marca.
7. Organizar outputs automáticamente con nomenclatura consistente.

---

## STACK CONFIRMADO

- Python 3.11+
- fal.ai como API principal (paquete oficial: fal-client)
- PowerShell de Windows (NO uses comandos bash)
- Librerías: fal-client, typer, rich, python-dotenv, pyyaml, pillow, requests, jinja2

---

## ESTRUCTURA DE CARPETAS
mi-estudio-ia/
├── .claude/
│   └── skills/                    (lo construiremos en fase 6)
├── marcas/
│   └── aurora-skincare/           (marca de ejemplo para empezar)
│       ├── referencias/
│       ├── brand-kit.json
│       ├── prompts-maestros/
│       ├── loras/
│       └── outputs/
├── scripts/
│   ├── generar_imagen.py
│   ├── generar_lote.py
│   ├── generar_video.py
│   ├── entrenar_lora.py
│   ├── upscale.py
│   └── utils/
│       ├── brand_loader.py        (carga y valida brand-kit)
│       ├── prompt_composer.py     (resuelve placeholders)
│       └── output_manager.py      (organiza archivos)
├── config/
│   └── modelos.yaml               (mapeo de tareas a modelos fal.ai)
├── lotes/                         (archivos YAML para generación batch)
├── .env                           (FAL_KEY)
├── .gitignore
├── requirements.txt
└── README.md

---

## FASES DE CONSTRUCCIÓN

Hazlo en este orden. Detente al final de cada fase, muéstrame lo que hiciste, y espera mi confirmación antes de seguir.

### FASE 1: Fundamentos (haz primero)

1. Crea la estructura completa de carpetas con comandos PowerShell.
2. Crea el `brand-kit.json` de ejemplo (esquema completo más abajo).
3. Crea el `.env` de ejemplo, `.gitignore`, y `requirements.txt`.
4. Crea `config/modelos.yaml` con mapeo de tareas a modelos fal.ai.
5. Crea `scripts/utils/brand_loader.py` que cargue y valide el brand-kit.
6. Crea `scripts/utils/prompt_composer.py` que resuelva los placeholders de las plantillas.
7. Crea `scripts/utils/output_manager.py` que genere nombres `YYYY-MM-DD_marca_escena_v01.png` y guarde archivos.
8. Crea `scripts/generar_imagen.py` con CLI Typer que reciba: --marca, --producto, --plantilla, --variaciones (default 1), --modelo (opcional, sobreescribe el del brand-kit).
9. Crea las primeras dos plantillas en `marcas/aurora-skincare/prompts-maestros/`: `producto-bodegon.md` y `ecommerce-fondo-blanco.md`.
10. Crea README con instrucciones para Windows: cómo crear venv, activarlo en PowerShell, instalar dependencias, configurar API key, ejecutar el primer script.

### FASE 2: Sistema de plantillas completo

- Añadir las plantillas restantes: producto-lifestyle.md, producto-detalle-macro.md, escena-ambiente.md, editorial-flatlay.md.
- Soportar tres tipos de placeholders: directos `{{ruta.al.valor}}`, aleatorios `{{nombre_aleatorio}}` que pickean de listas del JSON, y filtros `{{valor | join(", ")}}`.
- Soportar bloque `plantilla-base.md` que se inyecta en todas las plantillas.

### FASE 3: Generación por lotes

- `scripts/generar_lote.py` que lea YAML de la carpeta `lotes/` con múltiples generaciones programadas y las ejecute en serie respetando rate limits de fal.ai.
- Logs claros con rich mostrando progreso, errores y costes estimados.

### FASE 4: Generación de vídeo

- `scripts/generar_video.py` que tome una imagen previa y la anime con Kling/Runway vía fal.ai.
- Plantillas de vídeo: video-producto-rotacion.md, video-producto-dolly.md, video-lifestyle.md.
- Presets de movimiento de cámara configurables.

### FASE 5: LoRAs

- `scripts/entrenar_lora.py` que tome carpeta de imágenes de un producto, las suba a fal.ai, lance entrenamiento Flux LoRA, descargue el archivo .safetensors y actualice el brand-kit.json automáticamente.
- Modificar `generar_imagen.py` para usar LoRAs cuando estén disponibles.

### FASE 6: Skills de Claude Code

- Crear skills en `.claude/skills/` para que yo pueda usar el sistema desde conversaciones naturales con Claude Code: fal-image-generation, fal-video-generation, lora-training, brand-prompt-composer, output-organization.

### FASE 7 (opcional, al final): Dashboard

- `scripts/dashboard.py` con Streamlit para usar todo desde interfaz web local.

---

## ESQUEMA COMPLETO DEL brand-kit.json

Crea exactamente este archivo en `marcas/aurora-skincare/brand-kit.json`:

```json
{
  "version": "1.0",
  "marca": {
    "nombre": "Aurora Skincare",
    "slug": "aurora-skincare",
    "sector": "cosmética natural",
    "descripcion_corta": "Skincare botánico premium inspirado en la naturaleza nórdica",
    "publico_objetivo": "Mujeres 28-45 años, conscientes, urbanas, valoran ingredientes naturales y diseño minimalista"
  },
  "identidad_visual": {
    "tono_visual": "Minimalista, sereno, orgánico, lujo silencioso. Atmósferas calmadas con luz natural suave. Nunca recargado, nunca estridente.",
    "palabras_clave_estilo": [
      "minimalist editorial",
      "scandinavian aesthetic",
      "soft natural light",
      "organic textures",
      "muted earth tones",
      "kinfolk magazine style",
      "quiet luxury"
    ],
    "referencias_esteticas": [
      "Revista Kinfolk",
      "Fotografía Hasselblad medium format",
      "Estilo visual de Aesop brand photography",
      "Bodegones nórdicos contemporáneos"
    ],
    "evitar": [
      "saturación alta",
      "iluminación dura tipo flash",
      "fondos coloridos",
      "composiciones recargadas",
      "estética kitsch o vintage",
      "elementos digitales o futuristas"
    ]
  },
  "paleta_colores": {
    "primarios": [
      {"nombre": "beige hueso", "hex": "#F5EFE6"},
      {"nombre": "verde salvia", "hex": "#A8B5A0"},
      {"nombre": "marrón terracota suave", "hex": "#C9A88C"}
    ],
    "secundarios": [
      {"nombre": "blanco roto", "hex": "#FAF7F2"},
      {"nombre": "negro carbón", "hex": "#2B2826"}
    ],
    "acentos": [
      {"nombre": "dorado mate", "hex": "#B8956A"}
    ],
    "descripcion_uso": "Paleta cálida y terrosa. Predominan beiges y verdes apagados. Dorado mate solo en detalles puntuales."
  },
  "iluminacion_preferida": {
    "tipo_principal": "luz natural lateral suave de ventana",
    "momento_dia": "primera hora de la mañana o atardecer dorado",
    "calidad": "difusa, con sombras suaves y largas",
    "evitar": "luz cenital dura, flash directo, neones, luz artificial fría"
  },
  "ambientes_marca": {
    "interior": [
      "estudio minimalista con paredes de yeso natural",
      "mesa de mármol travertino sobre fondo neutro",
      "rincón de baño nórdico con cerámica artesanal",
      "encimera de madera de roble claro junto a ventana"
    ],
    "exterior": [
      "jardín mediterráneo al amanecer",
      "playa nórdica de arena clara con bruma",
      "campo de lavanda en luz dorada",
      "bosque escandinavo al alba"
    ],
    "elementos_recurrentes": [
      "rama de eucalipto fresco",
      "piedras de río pulidas",
      "lino arrugado natural",
      "cerámica artesanal sin esmaltar",
      "vidrio facetado",
      "flores secas neutras"
    ]
  },
  "productos": [
    {
      "id": "serum-vitamina-c",
      "nombre": "Serum Vitamina C Aurora",
      "categoria": "skincare",
      "formato": "frasco gotero ámbar de 30ml",
      "descripcion_visual": "Frasco de cristal ámbar oscuro con gotero negro mate y etiqueta minimalista beige con tipografía serif fina",
      "rutas_referencia": [
        "marcas/aurora-skincare/referencias/serum-frontal.jpg",
        "marcas/aurora-skincare/referencias/serum-lateral.jpg",
        "marcas/aurora-skincare/referencias/serum-cenital.jpg"
      ],
      "lora_entrenado": null,
      "trigger_word_lora": null,
      "peso_lora_recomendado": 0.85
    }
  ],
  "especificaciones_tecnicas": {
    "fotografia": {
      "tipo_camara": "medium format digital",
      "lente_preferida": "85mm f/1.8 o 50mm f/2",
      "profundidad_campo": "poco profunda con bokeh suave",
      "composicion": "regla de tercios, espacios negativos amplios",
      "estilo_postproduccion": "ligero grain analógico, contraste suave, tonos cálidos"
    },
    "video": {
      "movimientos_camara_preferidos": [
        "slow dolly in",
        "subtle parallax",
        "slow rotation 90 grados",
        "tilt up suave"
      ],
      "duracion_tipica": "5-8 segundos",
      "ritmo": "lento, contemplativo"
    }
  },
  "formatos_salida": {
    "instagram_post": {"ancho": 1080, "alto": 1080, "ratio": "1:1"},
    "instagram_story": {"ancho": 1080, "alto": 1920, "ratio": "9:16"},
    "instagram_reel": {"ancho": 1080, "alto": 1920, "ratio": "9:16"},
    "web_hero": {"ancho": 1920, "alto": 1080, "ratio": "16:9"},
    "ecommerce_producto": {"ancho": 2000, "alto": 2000, "ratio": "1:1"}
  },
  "modelos_recomendados": {
    "imagen_producto_consistente": "fal-ai/flux-pro/kontext",
    "imagen_escena_creativa": "fal-ai/flux-pro/v1.1-ultra",
    "imagen_lifestyle": "fal-ai/seedream-4",
    "video_producto": "fal-ai/kling-video/v2.5/pro/image-to-video",
    "upscaling": "fal-ai/clarity-upscaler"
  }
}
```

---

## ESPECIFICACIÓN DE LAS PLANTILLAS DE PROMPTS

Las plantillas son archivos `.md` con frontmatter YAML y un cuerpo con placeholders.

### Tipos de placeholders que el sistema debe resolver

1. **Directos:** `{{producto.descripcion_visual}}` lee la ruta exacta del JSON.
2. **Aleatorios:** `{{ambiente_seleccionado}}` significa "pickea uno al azar de `marca.ambientes_marca.interior`". El sistema debe tener un mapeo claro en `prompt_composer.py` de qué nombre aleatorio mapea a qué lista del JSON.
3. **Con filtros:** `{{marca.identidad_visual.palabras_clave_estilo | join(", ")}}` aplica transformaciones (mínimo soporta: join, upper, lower).

### Plantilla de ejemplo a crear: producto-bodegon.md

```markdown
---
nombre: "Producto Bodegón"
descripcion: "Producto como protagonista en composición estática editorial"
modelo_recomendado_ref: "modelos_recomendados.imagen_escena_creativa"
ratio: "1:1"
casos_uso:
  - Instagram post
  - Lookbook
  - Lanzamiento de producto
---

# PROMPT

{{producto.descripcion_visual}}, placed on {{ambiente_seleccionado}}, accompanied by {{elemento_recurrente_1}} and {{elemento_recurrente_2}}, {{marca.iluminacion_preferida.tipo_principal}} during {{marca.iluminacion_preferida.momento_dia}}, shot on {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} with {{marca.especificaciones_tecnicas.fotografia.lente_preferida}}, shallow depth of field, {{marca.especificaciones_tecnicas.fotografia.composicion}}, color palette dominated by {{paleta.primario_1}} and {{paleta.primario_2}}, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, {{marca.identidad_visual.tono_visual}}, high resolution editorial photography, professional product photography

# PARAMETROS

num_inference_steps: 30
guidance_scale: 3.5
```

### Plantilla de ejemplo: ecommerce-fondo-blanco.md

```markdown
---
nombre: "E-commerce Fondo Blanco"
descripcion: "Producto aislado en fondo blanco/neutro para ficha de producto"
modelo_recomendado_ref: "modelos_recomendados.imagen_producto_consistente"
ratio: "1:1"
casos_uso:
  - Shopify
  - Amazon
  - Catálogo
---

# PROMPT

{{producto.descripcion_visual}}, isolated on pure off-white #FAF7F2 seamless background, soft even studio lighting from front and slightly above, no harsh shadows, subtle drop shadow beneath product for grounding, sharp focus throughout the entire product, centered composition with breathing room around edges, ultra-realistic product photography, commercial e-commerce style, 8K resolution, hyper-detailed textures, true-to-life colors of {{producto.nombre}}, no props, no distractions

# PARAMETROS

num_inference_steps: 35
guidance_scale: 4.0
```

---

## DEFINICIÓN DEL config/modelos.yaml

```yaml
# Mapeo de tipos de tarea a modelos fal.ai con sus endpoints y parámetros base
imagen:
  flux-pro-ultra:
    endpoint: "fal-ai/flux-pro/v1.1-ultra"
    soporta_imagen_referencia: false
    coste_aprox_usd: 0.06
  flux-kontext:
    endpoint: "fal-ai/flux-pro/kontext"
    soporta_imagen_referencia: true
    coste_aprox_usd: 0.04
  seedream:
    endpoint: "fal-ai/seedream-4"
    soporta_imagen_referencia: true
    coste_aprox_usd: 0.03
  flux-dev:
    endpoint: "fal-ai/flux/dev"
    soporta_imagen_referencia: false
    soporta_lora: true
    coste_aprox_usd: 0.025

video:
  kling-pro:
    endpoint: "fal-ai/kling-video/v2.5/pro/image-to-video"
    requiere_imagen_base: true
    duracion_max: 10
    coste_aprox_usd: 0.35

upscaling:
  clarity:
    endpoint: "fal-ai/clarity-upscaler"
    coste_aprox_usd: 0.05

entrenamiento_lora:
  flux-lora:
    endpoint: "fal-ai/flux-lora-fast-training"
    imagenes_min: 10
    imagenes_recomendadas: 20
    coste_aprox_usd: 3.0
```

---

## REQUISITOS DE CALIDAD DEL CÓDIGO

- Código limpio, modular, una función hace una cosa.
- Comentarios y docstrings en español.
- Manejo robusto de errores: reintentos en fallos de red (con backoff exponencial), validación de inputs antes de llamar APIs, mensajes de error claros con rich.
- Logs informativos durante generación: qué modelo se usa, qué prompt final se compuso, coste estimado, tiempo, ruta del archivo guardado.
- Type hints en todas las funciones.
- Sin sobreingeniería: no inventes abstracciones que no he pedido.
- Compatible con PowerShell de Windows en todos los comandos del README.

---

## REGLAS DE INTERACCIÓN CONMIGO

1. Antes de empezar la Fase 1, dime tu plan y pregúntame cualquier duda crítica de diseño.
2. Al terminar cada fase, muéstrame qué hiciste y espera mi "ok, sigue" antes de continuar.
3. Si una decisión de diseño tiene impacto importante (estructura de datos, dependencias, nombres clave), pregunta antes de implementar.
4. Si encuentras que algo del brief no funciona o hay una mejor manera, dímelo antes de cambiarlo.
5. No hagas la Fase 7 (Streamlit) hasta que yo lo pida explícitamente.

Empieza ahora con tu plan y tus preguntas iniciales.