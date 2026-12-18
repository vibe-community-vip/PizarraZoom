# Changelog

Todos los cambios notables de **Pizarra Zoom** se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es/1.1.0/)
y este proyecto se rige por [Versionado Semántico](https://semver.org/lang/es/).

## [0.4.2] - 2026-12-18

### Corregido
- **La app podía cerrarse sola** después de un rato de uso intenso (cierre de
  `pythonw.exe` en `shiboken6`). Ahora un error a mitad de un pintado ya no deja
  el pintor abierto: se pierde ese fotograma y la app sigue.

### Agregado
- **Registro de fallos** en `logs/pizarra.log` cuando corre sin consola
  (`pythonw`): errores, avisos de Qt y, si el proceso se cae, la pila de cada
  hilo. Si se vuelve a cerrar sola, ese archivo dice dónde.
- `scripts/fuzz_overlay.py`: repite al azar miles de acciones (colores, K/W,
  borrador, difuminar, deshacer y rehacer, rueda en ráfagas, texto, abrir y cerrar).

## [0.4.1] - 2026-12-16

### Corregido
- **`Esc` a veces no cerraba el zoom a la primera.** Si el atajo se soltaba muy
  rápido (o lo mandaba otra app, como un controlador o un Stream Deck), Windows
  no le daba el foco del teclado a la pizarra y el `Esc` le llegaba a la app de
  atrás. Ahora la pizarra toma el foco aunque Windows ponga trabas, y mientras
  está abierta `Esc` funciona siempre, tenga o no el foco.

## [0.4.0] - 2026-12-14

### Agregado
- **Difuminar con `X`.** Lápiz que difumina lo que tiene debajo (para tapar
  correos, teléfonos o claves en un live). `Ctrl` + arrastrar difumina un
  rectángulo y `Tab` + arrastrar, una elipse. Entra en deshacer, rehacer y el
  borrador.

## [0.3.0] - 2026-12-08

### Agregado
- **Flechas y líneas curvas con `Alt`.** Mientras arrastras, `Alt` fija un vértice
  y la flecha sale curva, pasando suave por él. Se pueden poner varios.
- **Rehacer** con `Ctrl+Shift+Z` o `Ctrl+Y`.
- `scripts/prueba_novedades.py`: prueba de rehacer, flechas curvas, texto y memoria.

### Cambiado
- **El grosor, el color, el tamaño del texto y el del borrador se recuerdan**
  entre una apertura y otra, y también al reiniciar la computadora (antes volvían
  a los del `.env` cada vez).
- **El texto (`T`) sigue al mouse** hasta que escribes la primera letra, como en
  ZoomIt.

## [0.2.0] - 2026-12-07

### Agregado
- **Borrador con dos modos.** `B` borra la línea completa con solo tocarla y
  `Shift+B` es una goma que borra solo el pedazo por donde pasas (las figuras se
  convierten en trazos cortados; la punta de la flecha se borra entera o se
  queda). Funciona con trazos, figuras, flechas y texto. El cursor muestra el
  tamaño del borrador y la rueda lo cambia.
- `scripts/prueba_borrador.py`: prueba automática del borrador y del deshacer.

### Cambiado
- **El azul pasó de la `B` a la `A`** para dejar la `B` al borrador (en ZoomIt la
  `B` es el azul). `Shift+A` es el resaltador azul.
- **`Ctrl+Z` ahora deshace cualquier cambio**, no solo el último trazo: una pasada
  del borrador o un `E` (borrar todo) se recuperan de una vez.

## [0.1.0] - 2026-12-07

Primera versión: lo que hace ZoomIt en el día a día, con estilo moderno.

### Agregado
- **Zoom (`Alt+1`)** con entrada animada, encuadre que sigue al mouse, rueda o
  flechas para el nivel, clic para fijar y dibujar, y salida tipo telescopio que
  encoge lo dibujado hasta su lugar real.
- **Dibujar sin zoom (`Alt+2`)** sobre la pantalla congelada. Dentro del zoom,
  `Alt+2` fija el encuadre.
- **Zoom en vivo (`Alt+5`)** con la API de Lupa de Windows: la pantalla sigue viva,
  `Ctrl+Arriba/Abajo` cambia el nivel y `Esc` sale. El encuadre mantiene el punto
  real bajo el cursor, así que los clics caen donde se ven.
- **Pizarras con cuadrícula de puntos:** `K` gris oscuro (`#1E2027`) y `W` gris muy
  claro (`#F3F3F6`). Las figuras se pegan a los puntos.
- **Figuras como en ZoomIt:** `Shift` línea, `Ctrl` rectángulo (esquinas
  redondeadas), `Tab` elipse, `Ctrl+Shift` flecha con punta rellena.
- **Paleta suave:** coral, ámbar, menta, azul, violeta y una tinta neutra que se
  vuelve grafito sobre la pizarra clara. `Shift` + color = resaltador.
- **Sombra suave** bajo trazos y texto, y trazo libre suavizado con curvas.
- **Texto (`T`)** en Segoe UI Variable seminegrita, con varias líneas, pegar con
  `Ctrl+V` y tamaño con la rueda.
- `Ctrl+Z` deshacer, `E` borrar todo, `Ctrl+C` copiar, `Ctrl+S` guardar PNG.
- Varios monitores y escalas de pantalla (probado con 100 % + 125 %).
- Ícono en la bandeja con arranque con Windows, carpeta de capturas y acceso al
  `.env`. Aviso si un atajo ya lo tiene otra app (por ejemplo ZoomIt).
- `setup.ps1`, `install_startup.py`, `INSTALACION.md` y
  `scripts/capturas_demo.py` para regenerar las imágenes de muestra.
