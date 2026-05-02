---
nombre: "Editorial Flatlay"
descripcion: "Composición cenital flatlay de producto con elementos de marca"
modelo_recomendado_ref: "modelos_recomendados.imagen_escena_creativa"
ratio: "1:1"
casos_uso:
  - Instagram post
  - Editorial
  - Catálogo impreso
---

# PROMPT

Flat lay composition from directly above, {{producto.descripcion_visual}} as centerpiece, surrounded by {{elemento_recurrente_1}}, {{elemento_recurrente_2}} and {{elemento_recurrente_3}}, arranged on {{ambiente_interior}}, {{marca.iluminacion_preferida.calidad}}, long soft shadows from {{marca.iluminacion_preferida.tipo_principal}}, color palette of {{paleta.primario_1}} {{paleta.primario_2}} and {{paleta.acento_1}}, generous negative space on one side for text overlay, {{marca.especificaciones_tecnicas.fotografia.tipo_camara}} overhead shot, {{marca.especificaciones_tecnicas.fotografia.composicion}}, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, Kinfolk magazine editorial style, professional flatlay photography

# PARAMETROS

num_inference_steps: 30
guidance_scale: 3.5
