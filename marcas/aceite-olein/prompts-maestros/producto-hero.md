---
nombre: "Producto Hero Dark"
descripcion: "Producto como protagonista sobre fondo negro con iluminación premium dorada"
modelo_recomendado_ref: "modelos_recomendados.imagen_escena_creativa"
ratio: "1:1"
casos_uso:
  - Instagram post
  - Campaña de lanzamiento
  - Hero banner web
---

# PROMPT

{{producto.descripcion_visual}}, placed on a dark polished surface, dramatic side lighting with golden rim light, deep black background with subtle metallic reflections, accompanied by {{elemento_recurrente_1}} and {{elemento_recurrente_2}}, shot on {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} with {{marca.especificaciones_tecnicas.fotografia.lente_preferida}}, {{marca.especificaciones_tecnicas.fotografia.profundidad_campo}}, {{marca.especificaciones_tecnicas.fotografia.composicion}}, color palette of deep black {{paleta.primario_1}} and golden {{paleta.primario_2}}, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, {{marca.identidad_visual.tono_visual}}, high resolution editorial photography, luxury food brand photography

# PARAMETROS

num_inference_steps: 30
guidance_scale: 3.5
