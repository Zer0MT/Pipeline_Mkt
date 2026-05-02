---
nombre: "Cocina Profesional"
descripcion: "Producto en contexto de cocina industrial o profesional para posicionamiento B2B y food service"
modelo_recomendado_ref: "modelos_recomendados.imagen_lifestyle"
ratio: "16:9"
casos_uso:
  - Web hero B2B
  - Presentación comercial
  - LinkedIn
  - Catálogo food service
---

# PROMPT

{{producto.descripcion_visual}} placed in a high-end professional stainless steel kitchen environment, commercial frying station with clean industrial equipment, expert hands operating nearby, dramatic overhead pendant lighting creating golden pools on steel surfaces, background of blurred commercial kitchen with bokeh, shot on {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} with {{marca.especificaciones_tecnicas.fotografia.lente_preferida}}, wide aperture for depth separation, color palette of stainless steel silver, deep black #0A0A0A and metallic gold #C9A861, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, professional food service editorial photography, high-end B2B brand communication

# PARAMETROS

num_inference_steps: 30
guidance_scale: 3.5
