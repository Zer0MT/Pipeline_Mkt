---
nombre: "Escena Ambiente"
descripcion: "Escena de marca sin producto visible, evoca atmósfera y valores de Aurora Skincare"
modelo_recomendado_ref: "modelos_recomendados.imagen_escena_creativa"
ratio: "16:9"
casos_uso:
  - Web hero banner
  - Brand storytelling
  - Fondo de campaña
---

# PROMPT

{{ambiente_seleccionado}}, {{elemento_recurrente_1}} and {{elemento_recurrente_2}} arranged in minimalist composition, no product visible, pure brand atmosphere, {{marca.iluminacion_preferida.tipo_principal}} during {{marca.iluminacion_preferida.momento_dia}}, {{marca.iluminacion_preferida.calidad}}, color palette of {{paleta.primario_1}} {{paleta.primario_2}} and {{paleta.secundario_1}}, {{marca.identidad_visual.palabras_clave_estilo | join(", ")}}, {{marca.identidad_visual.tono_visual}}, {{marca.especificaciones_tecnicas.fotografia.tipo_camara}}, cinematic wide shot, editorial brand photography, inspired by {{referencia_estetica}}

# PARAMETROS

num_inference_steps: 30
guidance_scale: 3.5
