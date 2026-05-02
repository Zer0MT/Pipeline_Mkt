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
