La referencia de las imagenes no funcionó

 El parámetro --imagen-referencia pasa la imagen como image_url a flux-kontext, que es un modelo de edición de imágenes. Toma la imagen de entrada como punto de partida, pero   el prompt descriptivo domina — le dice "crea un envase Bag-in-Box negro mate con placa dorada" y el modelo lo reinterpreta desde cero, ignorando la forma real del producto.
  Para que la referencia funcione existe esta opcion:
  
1. Crea un Prompt de edición dirigido — en lugar de describir el producto, la instrucción le dice a kontext "mantén el producto tal cual, solo cambia el fondo y agrega comida"      

  El logo tampoco se está usando — el script solo acepta una imagen de referencia, y se pasó únicamente el render del producto, entonces haz que se tomen como referencia 2 imagenes la del logo y la del producto y que se especifique bien cual es cual.

  ---
  Para el post completo

  El sistema actual solo genera la imagen. Para un post completo con texto/frases integradas tienes que integrar:

  - Canva MCP — diseño completo con texto, logo y composición 

  