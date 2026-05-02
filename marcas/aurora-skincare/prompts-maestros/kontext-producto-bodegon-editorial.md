---
nombre: "Kontext — Producto Bodegón Editorial"
descripcion: "Edición dirigida: mantiene el producto exacto de [IMAGE 1] y compone una escena editorial nórdica. Requiere --imagen-producto."
modelo_recomendado_ref: "modelos_recomendados.imagen_producto_consistente"
ratio: "1:1"
modo_generacion: "edicion"
casos_uso:
  - Instagram post editorial
  - Lookbook
  - Lanzamiento con referencia de producto real
---

# PROMPT

Keep the product in [IMAGE 1] exactly as shown — preserve the amber glass dropper bottle, matte black dropper cap, minimalist beige label, and serif typography without any modification. Do not recreate or reinterpret the product.

Composite the product into a refined Nordic editorial scene: place it on {{ambiente_seleccionado}}, add {{elemento_recurrente_1}} and {{elemento_recurrente_2}} as natural props nearby, {{marca.iluminacion_preferida.tipo_principal}} during {{marca.iluminacion_preferida.momento_dia}}, soft diffused light with long gentle shadows, color palette dominated by {{paleta.primario_1}} and {{paleta.primario_2}}, shot on {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} with {{marca.especificaciones_tecnicas.fotografia.lente_preferida}}, {{marca.especificaciones_tecnicas.fotografia.profundidad_campo}}, {{marca.especificaciones_tecnicas.fotografia.composicion}}, {{marca.especificaciones_tecnicas.fotografia.estilo_postproduccion}}, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, {{marca.identidad_visual.tono_visual}}, high resolution editorial product photography

# PARAMETROS

num_inference_steps: 35
guidance_scale: 4.0
