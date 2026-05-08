# MEJORAS_PROMPTS_IMAGENES.md
> Instrucciones para Claude Code — Pipeline_Mkt / Aceite Oleín  
> Aplicar en orden de prioridad. Cada sección indica el archivo exacto a modificar.

---

## CONTEXTO

Este documento contiene:
1. **Correcciones urgentes** al brand-kit y descripción del producto actual (bag-in-box → botella PET)
2. **Mejoras al sistema de prompts** para que las imágenes generadas no se vean producidas por IA
3. **Cambios al pipeline** (`campaign_generator.py`, validador kontext, routing de modelos)
4. **Plantilla maestra** para agregar nuevas marcas o productos correctamente desde el inicio

---

## PARTE 1 — CORRECCIONES URGENTES (hacer primero)

### 1.1 Corregir producto en `marcas/aceite-olein/brand-kit.json`

El producto actual está mal definido. Reemplazar el objeto dentro del array `productos` con el siguiente:

```json
{
  "id": "botella-pet-845ml",
  "nombre": "Aceite Oleín Botella PET 845ml",
  "linea": "Bag in Box",
  "categoria": "aceite vegetal freído",
  "formato": "botella PET transparente 845ml con tapa rosca negra",
  "tipo_producto": "aceite-liquido-freido",
  "accion_tipica": "inclinar botella para verter aceite hacia sartén o freidora",
  "usos_tipicos": ["freír profundo", "saltear", "aderezar en frío"],
  "descripcion_visual": "Botella PET transparente de 845ml con silueta escultórica distintiva: cuerpo inferior amplio y redondeado, cintura central pronunciada con banda texturizada dorada en relieve tipo corona, cuerpo superior más estrecho que afina hacia el cuello, tapa rosca negra mate. Aceite dorado-ámbar brillante visible a través del plástico transparente. Etiqueta central negra con borde marco dorado clásico: logo 'Oleín' en script dorado elegante con ®, texto blanco 'Aceite de Oleína de Palma con Aceite Vegetal Comestible', iconografía técnica de temperatura en blanco y dorado, contenido neto 845 ml.",
  "descripcion_visual_en": "Transparent PET bottle 845ml of golden amber cooking oil. Sculptural shape: wide rounded bottom body, pronounced central waist with golden textured crown band in relief, narrower upper body tapering to neck, black matte screw cap. Black label with gold classic frame border: 'Oleín' in elegant gold script with ®, white product text below, technical temperature icons. Golden amber oil clearly visible through transparent plastic.",
  "restricciones_fisicas_uso": [
    "aceite se agrega ANTES de encender el fuego o con sartén fría/tibia",
    "NUNCA verter aceite sobre comida ya friéndose o aceite ya caliente",
    "la botella se inclina suavemente para controlar el flujo — no se sacude ni se aprieta con fuerza",
    "escena correcta: mano inclinando botella hacia sartén VACÍA o con comida CRUDA sin aceite",
    "escena correcta: producto en segundo plano mientras comida crujiente ya cocinada aparece en primer plano",
    "NUNCA: aceite hirviendo — el aceite no hierve, se sobrecalienta y humea"
  ],
  "lora_entrenado": null,
  "lora_url": null,
  "trigger_word_lora": null,
  "peso_lora_recomendado": 0.85
}
```

> **Nota sobre "Bag in Box":** Es el nombre de la línea/submarca que aparece impreso en la etiqueta, NO el formato del envase. El formato real es botella PET. Mantener el campo `"linea": "Bag in Box"` para referencia.

### 1.2 Actualizar comandos en `aceiteolein.md` y `GUIA.md`

En todos los comandos de ejemplo, reemplazar `--producto bag-in-box` por `--producto botella-pet-845ml`.

Ejemplo:
```bash
# ANTES
python scripts/crear_post.py --marca aceite-olein --producto bag-in-box

# DESPUÉS
python scripts/crear_post.py --marca aceite-olein --producto botella-pet-845ml
```

### 1.3 Unificar paleta de colores

La paleta definitiva es la del `aceiteolein.md` (premium dark), no la del brand-kit.json (terracota familiar). Actualizar el campo `paleta_colores` en `brand-kit.json`:

```json
"paleta_colores": {
  "primarios": [
    {
      "nombre": "Negro Profundo",
      "hex": "#0A0A0A",
      "uso": "Base premium — fondo dominante, etiqueta del producto real"
    },
    {
      "nombre": "Dorado Oleín",
      "hex": "#C9A861",
      "uso": "Logo, marcos, elementos de identidad premium"
    }
  ],
  "secundarios": [
    {
      "nombre": "Ámbar Freído",
      "hex": "#E5A02A",
      "uso": "Aceite en acción, alimentos dorados, calor del freído"
    },
    {
      "nombre": "Blanco Contraste",
      "hex": "#FFFFFF",
      "uso": "Tipografía sobre fondos negros"
    }
  ],
  "acentos": [
    {
      "nombre": "Oro Oscuro",
      "hex": "#B8860B",
      "uso": "Degradados metálicos, detalles premium"
    },
    {
      "nombre": "Rojo Brasa",
      "hex": "#8B0000",
      "uso": "SOLO promociones urgentes y datos de temperatura extrema"
    }
  ]
}
```

---

## PARTE 2 — MEJORAS AL SISTEMA DE PROMPTS

### 2.1 Vocabulario prohibido en instrucciones kontext

En `scripts/utils/campaign_generator.py`, dentro del prompt del sistema que se envía a Groq para generar instrucciones kontext, agregar esta sección explícita:

```python
VOCABULARIO_PROHIBIDO_KONTEXT = """
PALABRAS PROHIBIDAS en instrucciones kontext (activan el look de catálogo IA — eliminar):
beautiful, stunning, perfect, professional photo, high quality, 4K, ultra realistic,
photorealistic, commercial photography, studio quality, warm and cozy, golden hour atmosphere,
bokeh effect, soft focus background, vibrant colors, masterpiece, cinematic lighting (sin especificar fuente),
dramatic lighting, moody lighting, lifestyle photography (sin contexto concreto)

REEMPLAZAR SIEMPRE con:
- Fuente de luz exacta: "single kitchen window left, noon sun slanting 30 degrees across counter"
- Referencia de cámara real: "shot on Canon EOS R5, 85mm f/2.0, focus on bottle label"
- Publicación de referencia: "Saveur Magazine editorial", "Bon Appétit food photography", "Diana Kennedy documentary style"
- Imperfecciones nombradas: "oil droplet on counter surface", "worn grain marks on oak table", "irregular crispy edge on taco"
- Estilo documental: "documentary-style", "candid kitchen moment", "unretouched authentic feel"
"""
```

Inyectar `VOCABULARIO_PROHIBIDO_KONTEXT` al inicio del system prompt de Groq antes de la descripción de la marca.

### 2.2 Ampliar el validador de instrucciones kontext

En `campaign_generator.py`, en la función que valida las instrucciones kontext antes de enviarlas a fal.ai, agregar estos criterios de rechazo adicionales:

```python
# Palabras que activan el look IA — rechazar si aparecen sin calificativo concreto
PALABRAS_RECHAZO = [
    "beautiful", "stunning", "perfect lighting", "professional photo",
    "commercial photography", "studio quality", "vibrant colors",
    "warm and cozy", "bokeh effect", "cinematic" # solo si no va seguido de fuente de luz
]

# La instrucción DEBE contener todos estos elementos
ELEMENTOS_REQUERIDOS = [
    # Cámara
    any(cam in instruccion.lower() for cam in ["canon", "sony", "85mm", "50mm", "f/1", "f/2"]),
    # Fuente de luz geométrica (no solo adjetivo)
    any(luz in instruccion.lower() for luz in ["window", "ventana", "slanting", "lateral", "noon sun", "single light"]),
    # Apertura o profundidad de campo
    any(ap in instruccion.lower() for ap in ["f/1", "f/2", "f/3", "shallow depth", "depth of field"]),
    # Negativos específicos de escena (no solo genéricos)
    "avoid:" in instruccion.lower() or "avoid " in instruccion.lower(),
    # Estilo editorial o documental
    any(est in instruccion.lower() for est in ["documentary", "editorial", "saveur", "bon appétit", "candid"]),
]

# Rechazar si tiene palabras prohibidas Y no tiene elementos requeridos
if any(palabra in instruccion.lower() for palabra in PALABRAS_RECHAZO):
    if not all(ELEMENTOS_REQUERIDOS):
        return False, "instrucción con vocabulario genérico y sin anclaje técnico"
```

### 2.3 Routing de modelos por tipo de escena

En `campaign_generator.py` o `crear_post.py`, implementar routing automático según `escena_tipo`:

```python
ROUTING_MODELO_POR_ESCENA = {
    # Escenas con manos o personas → seedream (mejor anatomía)
    "personas": "seedream",
    "lifestyle": "seedream",
    "familia": "seedream",
    "manos": "seedream",
    "accion": "seedream",

    # Slides hero y hook → flux-kontext-max (mayor adherencia)
    "hero": "flux-kontext-max",
    "hook": "flux-kontext-max",

    # Producto solo, bodegón, close-up → flux-kontext estándar
    "producto": "flux-kontext",
    "bodegon": "flux-kontext",
    "closeup": "flux-kontext",
    "detalle": "flux-kontext",

    # CTA y cierre → flux-kontext (ahorro de costo)
    "cta": "flux-kontext",
    "cierre": "flux-kontext",
}
```

Agregar campo `escena_tipo` a cada slide en `config/campañas.yaml` si no existe.

### 2.4 Quality steps diferenciados

Actualizar la lógica de steps en `crear_post.py`:

```python
QUALITY_STEPS = {
    "hero": 40,      # Slide principal — máxima calidad, el que para el scroll
    "hook": 40,      # Primer slide del carrusel — igual de crítico
    "contexto": 32,  # Slides de contenido medio
    "detalle": 32,   # Close-ups de producto o comida
    "beneficio": 28, # Slides informativos
    "cta": 25,       # Call to action — menos detalle necesario
    "cierre": 25,    # Slide final
}

# Uso:
steps = QUALITY_STEPS.get(slide.get("rol", "contexto"), 28)
```

### 2.5 Nueva plantilla: `kontext-botella-vertiendo-accion`

Crear el archivo `marcas/aceite-olein/prompts-maestros/kontext-botella-vertiendo-accion.md`:

```markdown
---
nombre: kontext-botella-vertiendo-accion
descripcion: Mano inclinando la botella Oleín vertiendo aceite en sartén — escena de acción
modelo_recomendado_ref: modelos_recomendados.imagen_lifestyle
escena_tipo: manos
rol_tipico: hero
ratio: "4:5"
casos_uso:
  - primer slide de carrusel
  - post único de acción
  - hero de campaña de rendimiento
---

# PROMPT

Keep the Oleín oil bottle in [IMAGE 1] exactly as shown — transparent PET body with sculptural waist, black label with gold frame border and gold Oleín script logo, black matte screw cap. Do not alter the bottle shape, label, or colors in any way.

A right hand grips the bottle at mid-body — thumb resting on the front label area, four fingers wrapped around the back, wrist tilted 45 degrees downward. A thin steady stream of golden amber oil pours from the bottle mouth into an empty cold cast iron pan below. Forearm enters frame from upper right. No face visible in frame.

CAMERA: shot on Canon EOS R5, 85mm f/2.0, low angle looking slightly up at the pour action. Focus split between bottle label and oil stream mid-fall. Pan at bottom edge of frame, slightly out of focus.

LIGHT: single large kitchen window on the left, noon sun casting a diagonal warm shaft across the scene. The oil stream catches this light mid-fall — bright amber refracted core, darker edges. Warm specular highlight on the wrist and transparent PET bottle shoulder. Deep warm shadow on the right side of bottle.

OIL STREAM: thin consistent stream, 0.5cm width, golden amber, catches light at center creating bright core, small circular ripple ring forming where it contacts the empty pan surface. Visible surface tension.

BACKGROUND (out of focus): blurred gas stovetop with blue pilot flame glow, talavera tile backsplash in cobalt and cream, wooden spoon handle visible against tiles, warm and domestic.

IMPERFECTIONS: slight oil residue smear on bottle exterior near label lower edge, natural skin texture on hand with visible knuckle lines, one small oil droplet mid-air beside main stream.

STYLE: documentary editorial food photography, candid kitchen action moment, Bon Appétit hands-in-action aesthetic. Not commercial. Not staged.

AVOID: deformed fingers (critical — verify hand anatomy), disconnected oil stream, oil stream not coming from bottle mouth, six fingers, floating bottle not held by hand, symmetrical composition, studio lighting, cold blue tones, clean unused kitchen, plastic-looking oil.

# PARAMETROS
num_inference_steps: 40
guidance_scale: 3.5
```

### 2.6 Agregar `prompt_negativo_escena` al YAML de campañas

En `config/campañas.yaml`, agregar negativos específicos por tipo de escena. Ejemplo para aceite:

```yaml
negativos_por_escena:
  comida_frita:
    - "plastic-looking food texture"
    - "perfectly uniform golden color on all food pieces"
    - "floating food not on surface"
    - "impossibly clean plate"
  
  producto_solo:
    - "label text incorrect or blurred"
    - "bottle shape distorted"
    - "floating bottle without surface"
    - "symmetrical centered composition"
  
  manos_accion:
    - "deformed fingers"
    - "six fingers"
    - "bent wrist at unnatural angle"
    - "disconnected oil stream"
    - "hand detached from forearm"
  
  cocina_familiar:
    - "IKEA-style modern kitchen"
    - "all-white kitchen"
    - "unused pristine surfaces"
    - "studio setup visible"
    - "cold northern light"
```

---

## PARTE 3 — ESTRUCTURA MAESTRA DEL PROMPT KONTEXT

Esta es la plantilla base que deben seguir TODAS las instrucciones kontext del sistema, tanto las generadas por Groq como las escritas manualmente en plantillas `.md`.

### Template kontext universal

```
Keep [DESCRIPCIÓN DEL PRODUCTO] in [IMAGE 1] exactly as shown — [2-3 características visuales clave del envase]. Do not alter [elemento crítico] in any way.

[ACCIÓN O ESCENA — 2-4 oraciones describiendo qué está pasando físicamente]

CAMERA: shot on [Canon EOS R5 o Sony A7 IV], [focal length] f/[apertura], [ángulo de la cámara]. Focus on [sujeto principal], [descripción de profundidad de campo].

LIGHT: [fuente exacta de luz con geometría] — [cómo cae la luz, qué ilumina, qué queda en sombra]. [Efecto de la luz en el producto o aceite si aplica].

[ELEMENTO ESPECÍFICO DE LA ESCENA — aceite en física, comida con texturas, etc.]

BACKGROUND (out of focus): [2-3 objetos concretos nombrados en el fondo, todos fuera de foco].

IMPERFECTIONS: [1-2 imperfecciones específicas y realistas de esta escena].

STYLE: documentary editorial food photography, [referencia de publicación real: Saveur / Bon Appétit / Diana Kennedy]. Not commercial. Not staged.

AVOID: [3-5 errores específicos que tienden a aparecer EN ESTA escena — no genéricos].
```

### Secciones obligatorias vs opcionales

| Sección | Estado | Por qué |
|---|---|---|
| Keep [producto] exactly | **Obligatoria** | Sin esto kontext regenera el envase |
| CAMERA con focal y apertura | **Obligatoria** | Define el tipo óptico de imagen |
| LIGHT con fuente geométrica | **Obligatoria** | Sin esto la luz es "perfecta" y falsa |
| STYLE con referencia real | **Obligatoria** | Activa el modo documental/editorial |
| AVOID con errores de escena | **Obligatoria** | Previene los fallos más comunes |
| BACKGROUND con objetos nombrados | Recomendada | Evita fondos de catálogo genérico |
| IMPERFECTIONS | Recomendada | Añade credibilidad visual |
| Descripción física del aceite | Solo si hay vertido/aceite visible | |

---

## PARTE 4 — PLANTILLA PARA NUEVA MARCA O PRODUCTO

### 4.1 Checklist antes de crear el brand-kit.json

Antes de escribir una sola línea del brand-kit, responder estas preguntas. Las respuestas dictan directamente los campos del JSON:

**Del producto físico:**
- [ ] ¿Cuál es el material del envase? (PET, vidrio, aluminio, lata, caja, bag-in-box real)
- [ ] ¿Cuál es el tamaño/volumen/peso exacto?
- [ ] ¿Qué colores dominan el envase y la etiqueta?
- [ ] ¿Cómo se sostiene y se usa físicamente? (se inclina, se presiona, se abre con grifo, se espolvorea)
- [ ] ¿Qué NO puede hacer el producto físicamente? (el aceite no hierve, no se puede agitar, etc.)
- [ ] ¿Hay restricciones de seguridad en cómo se muestra? (nunca caliente, nunca sobre fuego directo, etc.)

**De la identidad visual:**
- [ ] ¿Cuál es la paleta real del envase? (los colores de la etiqueta, no los aspiracionales)
- [ ] ¿Es una marca premium-dark, cálida-familiar, fresca-natural, industrial-B2B?
- [ ] ¿Qué publicaciones o fotógrafos reales representan el estilo visual objetivo?
- [ ] ¿Qué escenas están explícitamente prohibidas por la marca o por física del producto?

**Del tono de voz:**
- [ ] ¿Habla como experto, como amigo, como abuela, como chef profesional?
- [ ] ¿Qué palabras o frases NUNCA debe usar?
- [ ] ¿Cuáles son 3-5 ejemplos de copy real que suena bien para esta marca?

### 4.2 Estructura mínima del brand-kit.json para nueva marca

```json
{
  "version": "1.0",
  "marca": {
    "nombre": "Nombre Comercial",
    "slug": "slug-para-comandos",
    "sector": "categoría del producto",
    "descripcion_corta": "Una línea que describe el producto y su propuesta de valor"
  },
  "esencia": {
    "personalidad": "Cómo habla y se comporta la marca en una frase",
    "mision": "Para qué existe",
    "valores": ["Valor 1", "Valor 2", "Valor 3"]
  },
  "identidad_visual": {
    "tono_visual": "Descripción del estilo visual en 2-3 oraciones. Incluir: ambiente, iluminación, tipo de superficie, sensación general.",
    "referencias_fotograficas": [
      "Publicación Real — descripción de por qué: ángulo, luz, textura",
      "Fotógrafo o estilo — descripción de qué elemento específico captura"
    ],
    "evitar": [
      "Estilo visual que NUNCA debe aparecer",
      "Tipo de composición prohibido",
      "Paleta de color incorrecta"
    ]
  },
  "escenas_prohibidas": [
    "Escena que no puede aparecer por razones de marca",
    "Escena que no puede aparecer por física del producto",
    "Escena que no puede aparecer por restricciones legales o de seguridad"
  ],
  "paleta_colores": {
    "primarios": [
      {
        "nombre": "Nombre descriptivo",
        "hex": "#XXXXXX",
        "uso": "Para qué se usa exactamente"
      }
    ],
    "secundarios": [],
    "acentos": []
  },
  "iluminacion_preferida": {
    "tipo_principal": "Fuente de luz con geometría exacta — de dónde viene, cómo cae",
    "momento_dia": "momento o calidad de luz ideal",
    "calidad": "suave/dura, cálida/fría, difusa/direccional",
    "evitar": "Tipos de iluminación que NO se deben usar"
  },
  "ambientes_marca": {
    "principal": [
      "Ambiente 1 con detalles concretos: superficie, objetos, contexto"
    ],
    "elementos_recurrentes": [
      "Objeto que siempre aparece en las imágenes de la marca",
      "Elemento visual de continuidad"
    ]
  },
  "sistema_visual_default": {
    "paleta_luz": "Descripción de la luz en inglés para prompts — fuente + geometría + calidad",
    "superficie": "Material y estado de la superficie principal donde se apoya el producto",
    "tono_general": "Una oración en español describiendo la sensación visual total",
    "camara": "Cámara, lente y apertura preferida para esta marca",
    "angulos_preferidos": [
      "Ángulo 1 con descripción de qué comunica",
      "Ángulo 2"
    ],
    "prohibido": [
      "Lo que nunca puede aparecer en una imagen de esta marca"
    ]
  },
  "voz_marca": {
    "tono": "Cómo habla la marca — en una frase que capture el espíritu",
    "ejemplos_propios": [
      "Ejemplo de copy real que suena auténtico para esta marca",
      "Otro ejemplo — mínimo 5 para que Groq tenga contexto real"
    ],
    "verbos_clave": ["verbo1", "verbo2", "verbo3"],
    "no_decir": ["palabra prohibida 1", "frase prohibida 2"]
  },
  "modelos_recomendados": {
    "imagen_producto_consistente": "fal-ai/flux-pro/kontext",
    "imagen_escena_creativa": "fal-ai/flux-pro/v1.1-ultra",
    "imagen_lifestyle": "fal-ai/seedream-4",
    "video_producto": "fal-ai/kling-video/v2.5/pro/image-to-video",
    "upscaling": "fal-ai/clarity-upscaler"
  },
  "productos": [
    {
      "id": "id-del-producto",
      "nombre": "Nombre completo del producto",
      "linea": "Nombre de línea o submarca si aplica",
      "categoria": "categoría",
      "formato": "descripción exacta del envase físico",
      "tipo_producto": "clave en config/campañas.yaml",
      "accion_tipica": "qué hace el usuario con este producto físicamente",
      "usos_tipicos": ["uso 1", "uso 2"],
      "descripcion_visual": "Descripción visual COMPLETA en español para contexto interno",
      "descripcion_visual_en": "Full visual description IN ENGLISH for Flux prompt use. Include: material, shape, color, label details, cap/closure. Be specific enough that the model doesn't invent details.",
      "restricciones_fisicas_uso": [
        "Lo que NUNCA puede aparecer visualmente por física del producto",
        "Acción incorrecta que el modelo tiende a generar",
        "Escena correcta de referencia para el modelo"
      ],
      "lora_entrenado": null,
      "lora_url": null,
      "trigger_word_lora": null,
      "peso_lora_recomendado": 0.85
    }
  ],
  "referencias_instagram": {
    "cuentas_referencia": [],
    "cuentas_competencia": [],
    "escenas_exitosas": [],
    "hashtags_efectivos": []
  },
  "formatos_salida": {
    "instagram_post": { "ancho": 1080, "alto": 1080, "ratio": "1:1" },
    "instagram_story": { "ancho": 1080, "alto": 1920, "ratio": "9:16" },
    "instagram_reel": { "ancho": 1080, "alto": 1920, "ratio": "9:16" },
    "web_hero": { "ancho": 1920, "alto": 1080, "ratio": "16:9" },
    "ecommerce_producto": { "ancho": 2000, "alto": 2000, "ratio": "1:1" }
  }
}
```

### 4.3 Cómo redactar `descripcion_visual_en` correctamente

Este es el campo más crítico del producto. Lo usa el sistema kontext para decirle al modelo exactamente qué preservar. Reglas:

**Incluir obligatoriamente:**
1. Material del envase (PET transparente, vidrio ámbar, aluminio mate, caja kraft, etc.)
2. Forma general con características únicas (si tiene cintura, si es cuadrada, si tiene asa)
3. Color dominante del contenido si es visible (aceite dorado, líquido verde, crema blanca)
4. Color y material del cierre (tapa rosca negra mate, corcho natural, flip-top rojo)
5. Descripción de la etiqueta: fondo + borde + logo + tipografía + colores exactos
6. Cualquier elemento táctil o texturizado visible (banda en relieve, embossing, grip texturizado)

**Evitar:**
- Adjetivos sin referencia ("beautiful label", "elegant design")
- Tamaños vagos ("medium bottle", "large container")
- Colores sin precisión ("golden color" → "golden amber, approximately #E8A020")

**Ejemplo correcto (Oleín):**
```
Transparent PET bottle 845ml of golden amber cooking oil. Sculptural shape:
wide rounded bottom body, pronounced central waist with golden textured crown
band in relief, narrower upper body tapering to neck, black matte screw cap.
Black rectangular label centered on bottle body with thin gold classic frame border:
'Oleín' in elegant italic gold script with ® registration mark, 'Bag in Box'
in small sans-serif below logo, white body text 'ACEITE DE OLEÍNA DE PALMA'
below, small technical temperature icons at bottom in white and gold.
Golden amber oil (#E8A020) clearly visible through transparent plastic above
and below the label zone.
```

### 4.4 Plantilla maestra para nueva plantilla `.md` de kontext

Usar esta estructura para cualquier nueva plantilla de edición kontext:

```markdown
---
nombre: kontext-[marca]-[escena]
descripcion: Una línea describiendo exactamente qué muestra esta plantilla
modelo_recomendado_ref: modelos_recomendados.imagen_[lifestyle|producto_consistente|escena_creativa]
escena_tipo: [hero|hook|producto|bodegon|manos|lifestyle|familia|detalle|cta]
rol_tipico: [hero|slide_2|slide_3|cierre]
ratio: "4:5"
casos_uso:
  - cuándo usar esta plantilla
  - qué tipo de post genera
---

# PROMPT

Keep {{producto.descripcion_visual_en}} in [IMAGE 1] exactly as shown — [repetir 2-3 características del envase que son las más fáciles de "perder"]. Do not alter [elemento más crítico] in any way.

[PÁRRAFO DE ACCIÓN: 2-4 oraciones describiendo la escena. Sujeto + acción + entorno. Específico y físico.]

CAMERA: shot on {{especificaciones_tecnicas.fotografia.tipo_camara}}, [focal_length] f/[apertura], [ángulo]. Focus on [sujeto], [descripción de profundidad de campo real].

LIGHT: {{sistema_visual_default.paleta_luz}} — [cómo afecta específicamente al producto en esta escena].

[SECCIÓN ESPECÍFICA DE ESCENA: solo si hay aceite en movimiento, comida, manos, etc.]

BACKGROUND (out of focus): [2-3 elementos nombrados del {{ambientes_marca.principal}} fuera de foco].

IMPERFECTIONS: [1-2 imperfecciones físicas específicas de esta escena — no genéricas].

STYLE: documentary editorial food photography, {{identidad_visual.referencias_fotograficas[0]}}. Not commercial. Not staged.

AVOID: [3-5 errores específicos que tienden a ocurrir EN ESTA escena con ESTE producto].

# PARAMETROS
num_inference_steps: [40 para hero/hook | 32 para contexto | 25 para cta]
guidance_scale: 3.5
```

---

## PARTE 5 — VOCABULARIO DE REFERENCIA PARA PROMPTS

### Palabras que ELIMINAN el look de IA — usar siempre

```
# Cámara y óptica
shot on Canon EOS R5 / Sony A7 IV
85mm f/1.8 / 85mm f/2.0 / 50mm f/1.8
shallow depth of field
focus on [sujeto específico]
lens flare from window light (ocasional)

# Luz con geometría real
single kitchen window on the left
noon sun casting diagonal shaft
soft bounce fill from right wall
deep warm shadow pooling behind [objeto]
specular highlight on [superficie específica]
backlit through [material translúcido]

# Estilo documental
documentary-style editorial
candid kitchen moment
Saveur Magazine food editorial
Bon Appétit hands-in-action
Diana Kennedy documentary style
unretouched authentic feel
not commercial / not staged
film grain (muy sutil si aplica)

# Superficies con historia
worn oak table with visible grain
knife marks near edge
small oil droplet on counter
talavera tile with slight color variation
mismatched dishware
used clay comal with smoke stains

# Comida real
irregular crispy edge
oil glistening unevenly across surface
broken crust showing interior
steam rising from specific point
uneven golden-brown coloration
```

### Palabras que ACTIVAN el look de IA — nunca usar

```
beautiful / stunning / gorgeous / perfect
professional photo / high quality / 4K / ultra HD
ultra realistic / photorealistic / hyperrealistic
commercial photography / studio quality
warm and cozy (sin especificar fuente)
golden hour (sin especificar geometría)
bokeh effect / soft focus background
vibrant colors / saturated colors
masterpiece / award-winning
dramatic lighting (sin especificar fuente)
cinematic (sin especificar cámara y luz)
moody / atmospheric (sin detalle)
lifestyle photography (sin contexto)
food styling (activa el look de catálogo)
```

---

## RESUMEN DE CAMBIOS — ORDEN DE IMPLEMENTACIÓN

```
PRIORIDAD CRÍTICA (sin esto el pipeline genera imágenes incorrectas):
□ 1. Corregir brand-kit.json: producto bag-in-box → botella-pet-845ml
□ 2. Actualizar descripcion_visual_en con descripción exacta de la botella real
□ 3. Unificar paleta: eliminar paleta terracota, usar negro+dorado como definitiva
□ 4. Actualizar todos los comandos en GUIA.md y aceiteolein.md

PRIORIDAD ALTA (mejora directa en calidad de imágenes):
□ 5. Agregar VOCABULARIO_PROHIBIDO_KONTEXT al system prompt de Groq en campaign_generator.py
□ 6. Ampliar validador kontext con criterios de rechazo de vocabulario genérico
□ 7. Crear plantilla kontext-botella-vertiendo-accion.md
□ 8. Implementar routing seedream para escenas con escena_tipo: manos/personas/lifestyle

PRIORIDAD MEDIA (mejoras incrementales):
□ 9. Subir quality steps: hero/hook a 40, contexto a 32, cta a 25
□ 10. Agregar prompt_negativo_escena por tipo al campañas.yaml
□ 11. Agregar campo descripcion_visual_en a todos los productos existentes

DOCUMENTACIÓN:
□ 12. Usar la Plantilla Maestra (Parte 4) para cada nueva marca o producto
□ 13. Documentar en CLAUDE.md la estructura de kontext obligatoria (Parte 3)
```
