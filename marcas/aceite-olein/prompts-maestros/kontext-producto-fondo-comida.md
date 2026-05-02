---
nombre: "Kontext — Producto con Escena de Comida"
descripcion: "Edición dirigida: mantiene el producto exacto de [IMAGE 1] y agrega escena gastronómica. Requiere --imagen-producto. Opcional: --imagen-logo para incrustar logo desde [IMAGE 2]."
modelo_recomendado_ref: "modelos_recomendados.imagen_producto_consistente"
ratio: "1:1"
modo_generacion: "edicion"
casos_uso:
  - Instagram post producto en uso
  - Contenido gastronómico
  - Stories de receta
---

# PROMPT

Keep the product packaging in [IMAGE 1] exactly as shown — preserve the black matte Bag-in-Box shape, the gold insignia plate, the gold script logo, the white bold text, and the silver dosing tap without any alterations. Do not regenerate or reimagine the product. Only change the environment around it.

Place the product on a rustic weathered wood table with natural grain and warm patina. Surround it with {{elemento_recurrente_1}} and {{elemento_recurrente_2}} arranged naturally nearby, natural warm daylight from a lateral kitchen window with soft bounce off talavera tile wall in cobalt blue and terracotta behind, golden-amber light catching steam wisps and oil droplets in the air for atmosphere, shot on {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} with {{marca.especificaciones_tecnicas.fotografia.lente_preferida}}, {{marca.especificaciones_tecnicas.fotografia.profundidad_campo}}, {{marca.especificaciones_tecnicas.fotografia.composicion}}, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, warm authentic Mexican kitchen photography, editorial food photography with natural light

# PARAMETROS

num_inference_steps: 35
guidance_scale: 4.0
