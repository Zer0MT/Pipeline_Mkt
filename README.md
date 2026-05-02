# Sistema de Generación de Contenido Visual con IA

Entorno personal para generar imágenes y vídeos de marca coherentes usando fal.ai.

---

## Requisitos previos

- Python 3.11 o superior (comprueba con `python --version`)
- Cuenta en [fal.ai](https://fal.ai)

---

## 1. Obtener tu API key de fal.ai

1. Regístrate o inicia sesión en **https://fal.ai**
2. Ve a **Settings → API Keys** (esquina superior derecha → tu avatar)
3. Haz clic en **"Create new key"**
4. Copia la key (empieza por `fal_...`) — solo se muestra una vez

---

## 2. Configurar el entorno virtual (PowerShell)

### Paso 2a — Permitir scripts en PowerShell (solo la primera vez)

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Paso 2b — Crear el venv

```powershell
python -m venv .venv
```

### Paso 2c — Activar el venv

```powershell
.venv\Scripts\Activate.ps1
```

Verás `(.venv)` al inicio del prompt cuando esté activo.

> Para desactivarlo cuando termines: `deactivate`

---

## 3. Instalar dependencias

Con el venv activo:

```powershell
pip install -r requirements.txt
```

---

## 4. Configurar la API key

Edita el archivo `.env` en la raíz del proyecto y reemplaza el valor:

```
FAL_KEY=fal_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

---

## 5. Generar tu primera imagen

Con el venv activo, desde la raíz del proyecto:

```powershell
python scripts/generar_imagen.py --marca aurora-skincare --producto serum-vitamina-c --plantilla producto-bodegon
```

Para generar varias variaciones a la vez:

```powershell
python scripts/generar_imagen.py --marca aurora-skincare --producto serum-vitamina-c --plantilla producto-bodegon --variaciones 3
```

Para forzar un modelo concreto (sobreescribe el del brand-kit):

```powershell
python scripts/generar_imagen.py --marca aurora-skincare --producto serum-vitamina-c --plantilla ecommerce-fondo-blanco --modelo flux-kontext
```

Los archivos se guardan en `marcas/<slug-marca>/outputs/` con el formato:
```
YYYY-MM-DD_aurora-skincare_serum-vitamina-c_producto-bodegon_v01.png
```

---

## 6. Opciones completas de generar_imagen.py

| Opción | Obligatorio | Descripción |
|---|---|---|
| `--marca` | Sí | Slug de la marca (nombre de carpeta en `marcas/`) |
| `--producto` | Sí | ID del producto definido en `brand-kit.json` |
| `--plantilla` | Sí | Nombre del archivo `.md` en `prompts-maestros/` sin extensión |
| `--variaciones` | No (default: 1) | Número de imágenes a generar |
| `--modelo` | No | Clave de modelo en `config/modelos.yaml` |

Modelos disponibles: `flux-pro-ultra`, `flux-kontext`, `seedream`, `flux-dev`

---

## 7. Generación por lotes

Crea un archivo YAML en la carpeta `lotes/` con la lista de generaciones:

```yaml
nombre: "Nombre del lote"
descripcion: "Descripción opcional"
pausa_segundos: 2  # pausa entre llamadas API (default: 2s)

generaciones:
  - marca: aurora-skincare
    producto: serum-vitamina-c
    plantilla: ecommerce-fondo-blanco
    variaciones: 2

  - marca: aurora-skincare
    producto: serum-vitamina-c
    plantilla: producto-bodegon
    variaciones: 3
    modelo: flux-kontext  # opcional, sobreescribe brand-kit
```

Previsualizar el plan y coste estimado sin gastar créditos:

```powershell
python scripts/generar_lote.py ejemplo-lanzamiento --dry-run
```

Ejecutar el lote completo:

```powershell
python scripts/generar_lote.py ejemplo-lanzamiento
```

El script muestra barra de progreso en tiempo real, reintentos automáticos ante fallos de red y una tabla resumen al finalizar con coste real y archivos generados.

---

## Estructura del proyecto

```
MarketingAgent/
├── marcas/
│   └── aurora-skincare/          <- una carpeta por marca
│       ├── brand-kit.json        <- identidad visual, productos, modelos
│       ├── referencias/          <- imágenes de referencia del producto
│       ├── prompts-maestros/     <- plantillas .md con placeholders
│       ├── loras/                <- pesos .safetensors entrenados
│       └── outputs/              <- imágenes y vídeos generados
├── scripts/
│   ├── generar_imagen.py         <- CLI principal (Fase 1)
│   ├── generar_lote.py           <- generación batch por YAML (Fase 3)
│   ├── generar_video.py          <- animación con Kling (Fase 4)
│   ├── entrenar_lora.py          <- entrenamiento de LoRAs (Fase 5)
│   ├── upscale.py                <- upscaling con Clarity (Fase 5)
│   └── utils/
│       ├── brand_loader.py       <- carga y valida brand-kit.json
│       ├── prompt_composer.py    <- resuelve placeholders de plantillas
│       └── output_manager.py    <- nomenclatura y descarga de archivos
├── config/
│   └── modelos.yaml              <- endpoints y costes de modelos fal.ai
├── lotes/                        <- archivos YAML para generación batch
├── .env                          <- FAL_KEY (no commitear)
├── requirements.txt
└── README.md
```

---

## Añadir una nueva marca

1. Crea la carpeta: `marcas/<slug-marca>/`
2. Crea las subcarpetas: `referencias/`, `prompts-maestros/`, `loras/`, `outputs/`
3. Copia y edita `brand-kit.json` de aurora-skincare como plantilla
4. Añade plantillas `.md` en `prompts-maestros/`
5. Usa `--marca <slug-marca>` en los comandos

---

## Añadir un nuevo producto a una marca

Edita `marcas/<slug-marca>/brand-kit.json` y añade un objeto al array `productos`:

```json
{
  "id": "mi-nuevo-producto",
  "nombre": "Nombre del Producto",
  "categoria": "skincare",
  "formato": "descripción del envase",
  "descripcion_visual": "descripción detallada para el prompt",
  "rutas_referencia": [],
  "lora_entrenado": null,
  "trigger_word_lora": null,
  "peso_lora_recomendado": 0.85
}
```

Luego úsalo con `--producto mi-nuevo-producto`.

---

## Solución de problemas

**`fal_client` no instalado**
```powershell
pip install fal-client
```

**Error de política de ejecución en PowerShell**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**`FAL_KEY` no encontrada**
Asegúrate de que el archivo `.env` existe en la raíz y contiene `FAL_KEY=fal_...`

**El venv no se activa**
Verifica que estás en la carpeta correcta y que creaste el venv con `python -m venv .venv`
