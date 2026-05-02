# Análisis del Sistema MarketingAgent — Mejoras de Calidad y Hoja de Ruta para Producción

## Estado Actual del Sistema

El sistema es un **pipeline de generación de contenido visual para Instagram** basado en:
- **fal.ai** (flux-kontext, flux-pro-ultra, seedream, kling) para generación de imágenes y video
- **Groq** (qwen3-32b + llama-3.3-70b) para generación de campañas y copy
- **Typer + Rich** como CLI interactivo
- **Brand-kit.json** como configuración centralizada de marca
- **Cache de escenas** para evitar regeneraciones costosas

---

## 🔴 Problemas Críticos de Calidad Detectados

### 1. Aceite sobre sartén encendido / Escenas físicamente incorrectas

**El bug más importante que mencionas.** El LLM genera instrucciones como esta del cache actual:

```
"Keep the product in [IMAGE 1] exactly as shown. The Bag-in-Box sits on a weathered wooden table,
a hand pours oil through the dosificador spout into a cast iron pan with sizzling potatoes..."
```

El problema: **el aceite se vierte sobre comida ya cocinándose en una sartén caliente**. Esto es físicamente incorrecto para el producto Oleín Bag-in-Box — el aceite se pone en la sartén *antes* de encender el fuego o con la sartén a temperatura baja inicial. Verter aceite desde el grifo dosificador sobre comida ya friéndose a 230°C causaría salpicaduras peligrosas y destruiría la escena culinaria.

**Ejemplos concretos de errores encontrados en el cache:**

| Slide | Error detectado |
|-------|-----------------|
| `rendimiento-y-economia / hook` | "a hand pours oil... into a cast iron pan with sizzling potatoes" — aceite sobre papas ya friéndose |
| `freido-perfecto / hook` | "Golden oil pouring from tap into deep fryer, chicken pieces sizzling and browning" — aceite sobre freidora en operación |
| `vida-en-la-cocina / prompt_animacion` | "aceite hirviendo en una freidora industrial con burbujas visibles" — el aceite no hierve, se sobrecalienta |
| `accion-en-la-cocina / hero` | "A hand uses the dosing tap to verter... over a cast iron pan with sizzling food below" — aceite sobre comida friéndose |
| Plantilla `escena-fritura.md` | Genera escenas sin el producto visible — solo comida |

**Errores técnicos del prompt del sistema visual default:**
```
"elemento_continuidad": "Oleín golden oil — pouring from dosificador spout into hot pan"
```
Esta línea en `sistema_visual_default` contamina TODAS las campañas generadas, induciendo la escena incorrecta.

### 2. Referencia [IMAGE 3] en instrucción kontext

En `escenas-cache.json`, slide `freido-perfecto / contexto`:
```
"Keep the product in [IMAGE 3] exactly as shown..."
```
El sistema solo sube [IMAGE 1] (producto). Referenciar [IMAGE 3] hace que kontext use una imagen aleatoria o no encuentre referencia — resultado impredecible.

### 3. Copy_overlay truncado sin sentido

```
"copy_overlay": "Freír como un profesional sin"
```
El texto está cortado ("sin" ¿qué?). El LLM recortó el campo y nadie lo validó.

### 4. Historial sin métricas de performance

```json
"performance": null
```
Todos los 17 registros en `historial.jsonl` tienen `performance: null`. El sistema de aprendizaje que usa `_cargar_historial_alto_performance()` para mejorar las siguientes campañas **nunca recibe retroalimentación real** — siempre genera desde cero.

### 5. Prompt `kontext-producto-fondo-comida.md` contradice el brand-kit

```
"dark polished professional kitchen surface... deep black background #0A0A0A"
```
El brand-kit `escenas_prohibidas` lista explícitamente `"fondo negro o very dark studio"`, pero esta plantilla maestra los usa directamente. El validador de campaign_generator no revisa las plantillas `.md`, solo las instrucciones generadas por Groq.

### 6. Escenas de cocina mexicana contradicen instrucciones de escenas prohibidas

El `TERMINOS_PROHIBIDOS_KONTEXT` en `campaign_generator.py` bloquea `"dark background"`, `"black background"`, etc., pero **no bloquea errores semánticos** como "aceite sobre sartén caliente" o frases en español dentro de instrucciones en inglés.

---

## 🟡 Mejoras de Calidad Propuestas

### Mejora 1: Reglas físicas del producto en el prompt

**Acción:** Añadir una sección `restricciones_fisicas` al brand-kit y al prompt de Groq.

```json
// brand-kit.json — añadir en el producto bag-in-box:
"restricciones_fisicas_uso": [
  "aceite se agrega ANTES de encender el fuego o con sartén fría/tibia",
  "NUNCA verter aceite sobre comida ya friéndose o aceite ya caliente",
  "el grifo dosificador se usa con la sartén fuera del fuego o a temperatura inicial baja",
  "el Bag-in-Box no se pone sobre superficies calientes",
  "escena correcta: mano abriendo grifo hacia sartén vacía o con comida cruda"
]
```

**Modificar el prompt de Groq** en `_construir_prompt()` para inyectar estas reglas:
```python
restricciones_str = "\n".join(f"- {r}" for r in producto.get("restricciones_fisicas_uso", []))
if restricciones_str:
    prompt += f"\n## RESTRICCIONES FÍSICAS DE USO (CRÍTICO — viola esto y la imagen es inutilizable)\n{restricciones_str}\n"
```

### Mejora 2: Validador semántico de instrucciones kontext

**Ampliar `_validar_instruccion_kontext()`** con detección de patrones de uso incorrecto:

```python
PATRONES_USO_INCORRECTO = [
    ("sizzling", "pouring"),           # aceite sobre comida ya friéndose
    ("boiling oil", ""),               # aceite "hirviendo" — el aceite no hierve, se quema
    ("hot pan", "pour"),               # verter en sartén caliente
    ("IMAGE 2]", ""),                  # referencia a imagen no subida (solo sube IMAGE 1)
    ("IMAGE 3]", ""),                  # referencia a imagen no existente
]

def _detectar_uso_incorrecto(instruccion: str) -> list[str]:
    errores = []
    i = instruccion.lower()
    for pat_a, pat_b in PATRONES_USO_INCORRECTO:
        if pat_a in i and (not pat_b or pat_b in i):
            errores.append(f"Patrón prohibido: '{pat_a}' + '{pat_b}'")
    return errores
```

### Mejora 3: Corregir `sistema_visual_default.elemento_continuidad`

**Cambiar en `brand-kit.json`:**
```json
// ANTES (incorrecto — induce escena físicamente errónea):
"elemento_continuidad": "Oleín golden oil — pouring from dosificador spout into hot pan"

// DESPUÉS (correcto):
"elemento_continuidad": "Oleín golden oil — flowing from dosificador spout into empty pan or coating golden crispy food already plated"
```

### Mejora 4: Validación del copy_overlay

Añadir validación en `_validar_y_corregir()`:
```python
# Detectar copy_overlay truncado o vacío
overlay = slide.get("copy_overlay", "")
palabras = overlay.strip().split()
if len(palabras) == 0 or (len(palabras) <= 2 and palabras[-1] in PALABRAS_CONECTOR):
    # Regenerar overlay
    slide["copy_overlay"] = _regenerar_overlay(slide, campaña, modelo)
```

### Mejora 5: Sistema de feedback de performance

Añadir comando CLI `performance` para marcar campañas:
```bash
python scripts/performance.py --marca aceite-olein --campaña rendimiento-y-economia --nivel alta
```

Y en `crear_post.py`, mostrar campañas pasadas con `performance=alta` como referencia visual en el preview.

### Mejora 6: Corrección de plantillas maestras

**`kontext-producto-fondo-comida.md`** — eliminar fondo negro y alinear con brand-kit:
```
# ANTES:
"dark polished professional kitchen surface... deep black background #0A0A0A"

# DESPUÉS:
"rustic weathered wood table with natural grain and warm patina, talavera tile
counter in cobalt blue and terracotta behind, natural warm daylight from lateral
window, warm golden-hour tones"
```

**`escena-fritura.md`** — añadir el producto en escena:
```
# AÑADIR al inicio del prompt:
The Oleín Bag-in-Box sits prominently in the lower-right third of the frame.
```

### Mejora 7: Instrucciones temporales más seguras en el prompt

Añadir al prompt de Groq la distinción temporal de la escena:

```
## TEMPORALIDAD DE LA ESCENA (CRÍTICO para aceites)
- ANTES del freído: mano con grifo dosificador vertiendo aceite en sartén VACÍA o con comida CRUDA
- DURANTE el freído: producto en SEGUNDO PLANO, la comida friéndose en PRIMER PLANO
- DESPUÉS del freído: producto como testigo, comida crujiente recién sacada en plato
- NUNCA: aceite vertido sobre comida ya friéndose o sobre aceite ya caliente
```

---

## 🟢 Plan para Lanzar a Producción

### Fase 1 — Estabilización de Calidad (1-2 semanas)

| Tarea | Archivo | Prioridad |
|-------|---------|-----------|
| Añadir `restricciones_fisicas_uso` al brand-kit | `brand-kit.json` | 🔴 Crítica |
| Corregir `elemento_continuidad` en sistema_visual_default | `brand-kit.json` | 🔴 Crítica |
| Ampliar validador kontext con patrones semánticos | `campaign_generator.py` | 🔴 Crítica |
| Corregir plantillas maestras (negros prohibidos) | `kontext-producto-fondo-comida.md`, `escena-fritura.md` | 🔴 Crítica |
| Añadir validación de copy_overlay truncado | `campaign_generator.py` | 🟡 Alta |
| Borrar/refrescar escenas-cache.json con las reglas nuevas | `escenas-cache.json` | 🔴 Crítica |


### Fase 2 — Escalabilidad Multi-marca (4-6 semanas)

#### 2.1 Estructura de proyecto para múltiples marcas

```
marcas/
├── aceite-olein/          ✅ Activa
├── aurora-skincare/       ✅ Activa  
├── [nueva-marca]/         → Plantilla rápida de onboarding
```

Añadir `scripts/onboarding_marca.py` que genere la estructura de carpetas y brand-kit template automáticamente.


### Calidad de Imágenes
- [ ] Corregir `elemento_continuidad` en brand-kit (aceite sobre sartén caliente)
- [ ] Añadir `restricciones_fisicas_uso` al brand-kit
- [ ] Ampliar validador semántico de instrucciones kontext
- [ ] Borrar escenas-cache.json y regenerar con nuevas reglas
- [ ] Corregir plantillas maestras con fondos negros

---

## Prioridad de Acción Inmediata (esta semana)

1. **Corregir brand-kit.json** — `elemento_continuidad` y añadir `restricciones_fisicas_uso`
2. **Borrar `escenas-cache.json`** y regenerar con `--refresh` 
3. **Ampliar el validador** en `campaign_generator.py` con patrones semánticos
4. **Fijar versions en requirements.txt** para reproducibilidad
5. **Corregir `kontext-producto-fondo-comida.md`** — sacar fondos negros prohibidos
