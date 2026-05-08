# Aceite Oleín® — Resumen de Marca

**Tagline:** El aceite profesional de alto rendimiento.

## Esencia
Experta y técnica. Eficiente, orientada al rendimiento. Premium sin ser inaccesible.
Valores: Rendimiento · Resistencia · Innovación · Calidad garantizada

## Slug para comandos
`aceite-olein`

## Paleta de color
| Nombre | HEX | Uso |
|---|---|---|
| Negro Profundo | #0A0A0A | Base premium — fondo dominante |
| Dorado Oleín | #C9A861 | Logo y elementos destacados |
| Blanco Contraste | #FFFFFF | Tipografía sobre negro |
| Ámbar Freído | #E5A02A | Producto en acción, calor |
| Oro Oscuro | #B8860B | Degradados metálicos |
| Rojo Brasa | #8B0000 | SOLO promociones urgentes y temperaturas |

## Tipografías (Canva)
- Títulos: **Playfair Display** (Bold 700 / Italic)
- Subtítulos: **Montserrat** (Medium 500, espaciado amplio)
- Cuerpo: **Lato** (Regular 400)
- Datos técnicos: **Roboto Mono** (Medium 500)

## Plantillas disponibles

### Generativas (describen el producto desde cero)
| Plantilla | Descripción | Ideal para |
|---|---|---|
| `producto-hero` | Producto sobre fondo negro con luz dorada | Instagram, hero web |
| `ecommerce-fondo-neutro` | Producto aislado fondo negro premium | Catálogo, e-commerce |
| `macro-aceite-vertiendose` | Macro aceite dorado cayendo | Reels, Stories |
| `escena-fritura` | Comida crujiente con vapor y luz dorada | Post de producto |
| `cocina-profesional` | Producto en cocina industrial B2B | Web, catálogo food service |
| `editorial-tecnico` | Datos técnicos + producto estilo premium | Contenido educativo |

### Edición con kontext (requieren foto real del producto)
Estas plantillas usan `flux-kontext` en modo edición: **mantienen el producto exacto** de la foto y solo cambian el entorno. Evitan que el modelo reinterprete el envase.

| Plantilla | Descripción | Flags requeridos |
|---|---|---|
| `kontext-producto-fondo-comida` | Producto real en escena gastronómica oscura | `--imagen-producto` |
| `kontext-producto-escena-profesional` | Producto real en cocina industrial | `--imagen-producto` |

## Producto principal
- **ID:** `botella-pet-845ml`
- **Línea:** Bag in Box (nombre de línea impreso en etiqueta — el envase real es botella PET)
- **Formato:** Botella PET transparente 845ml, silueta escultórica, banda dorada en relieve, tapa rosca negra, aceite ámbar visible

## Uso rápido
```powershell
# Generativas (sin foto de referencia)
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla producto-hero
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla macro-aceite-vertiendose
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla escena-fritura

# Edición kontext con foto del producto (mantiene el envase real)
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla kontext-producto-fondo-comida --imagen-producto marcas/aceite-olein/referencias/producto-frontal.jpg

# Edición kontext — mano vertiendo aceite (nueva plantilla de acción)
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla kontext-botella-vertiendo-accion --imagen-producto marcas/aceite-olein/referencias/producto-frontal.jpg

# Edición kontext con foto del producto + logo (usa flux-kontext-multi automáticamente)
python scripts/generar_imagen.py --marca aceite-olein --producto botella-pet-845ml --plantilla kontext-producto-fondo-comida --imagen-producto marcas/aceite-olein/referencias/producto-frontal.jpg --imagen-logo marcas/aceite-olein/referencias/logo/logo-principal.png
```
