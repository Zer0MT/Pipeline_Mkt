---
nombre: "Kontext — Producto en Cocina Profesional"
descripcion: "Edición dirigida: mantiene el producto exacto de [IMAGE 1] y lo ubica en cocina industrial. Requiere --imagen-producto. Opcional: --imagen-logo para colocar logo desde [IMAGE 2]."
modelo_recomendado_ref: "modelos_recomendados.imagen_producto_consistente"
ratio: "1:1"
modo_generacion: "edicion"
casos_uso:
  - Contenido B2B food service
  - Campaña cocina profesional
  - Hero web
---

# PROMPT

Keep the product packaging in [IMAGE 1] exactly as shown — the black matte Bag-in-Box form, gold insignia plate, gold Oleín script, white sans-serif text, and silver tap must remain pixel-perfect. Do not recreate the product — preserve it entirely.

Composite the product into a professional industrial kitchen environment: stainless steel prep surfaces, a commercial deep fryer visible in the background with golden oil at optimal temperature, dramatic low-angle shot from countertop level, strong directional lighting from the left creating golden highlights on the stainless steel, deep black shadows, color palette of deep black {{paleta.primario_1}} and golden amber #E5A02A, atmosphere of professional culinary precision, shot on {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} with {{marca.especificaciones_tecnicas.fotografia.lente_preferida}}, {{marca.especificaciones_tecnicas.fotografia.composicion}}, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, {{marca.identidad_visual.tono_visual}}, commercial food service photography

# PARAMETROS

num_inference_steps: 35
guidance_scale: 4.0
