---
nombre: "Producto Lifestyle"
descripcion: "Producto integrado en escena de uso cotidiano con protagonismo emocional"
modelo_recomendado_ref: "modelos_recomendados.imagen_lifestyle"
ratio: "4:5"
casos_uso:
  - Instagram post
  - Campaña de awareness
  - Lifestyle content
---

# PROMPT

{{producto.descripcion_visual}} placed in {{ambiente_seleccionado}}, intimate lifestyle moment, {{elemento_recurrente_1}} nearby, warm and inviting atmosphere, {{marca.iluminacion_preferida.tipo_principal}} during {{marca.iluminacion_preferida.momento_dia}}, {{marca.iluminacion_preferida.calidad}}, {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} with {{marca.especificaciones_tecnicas.fotografia.lente_preferida}}, {{marca.especificaciones_tecnicas.fotografia.profundidad_campo}}, color palette of {{paleta.primario_1}} and {{paleta.secundario_1}}, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, authentic lifestyle editorial photography, emotional brand storytelling

# PARAMETROS

num_inference_steps: 30
guidance_scale: 3.5
