---
nombre: "Producto Detalle Macro"
descripcion: "Primer plano extremo mostrando texturas, materiales y detalles del packaging"
modelo_recomendado_ref: "modelos_recomendados.imagen_producto_consistente"
ratio: "1:1"
casos_uso:
  - Instagram post
  - Stories
  - Detalle de producto en web
---

# PROMPT

Extreme close-up macro shot of {{producto.descripcion_visual}}, focus on label texture and glass material of {{producto.formato}}, intricate surface details clearly visible, {{marca.especificaciones_tecnicas.fotografia.profundidad_campo}}, soft reflections and caustics, {{marca.iluminacion_preferida.tipo_principal}}, color accent of {{paleta.acento_1}} against {{paleta.primario_1}} background, {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} macro lens, hyper-detailed material textures, minimalist centered composition, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, luxury product macro photography

# PARAMETROS

num_inference_steps: 35
guidance_scale: 4.0
