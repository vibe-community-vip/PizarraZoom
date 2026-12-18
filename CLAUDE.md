# Pizarra Zoom — contexto para agentes de código

Versión moderna de ZoomIt (Sysinternals) para Windows: zoom de pantalla, dibujo y
texto encima, pizarras con cuadrícula de puntos. Se comparte con la comunidad Vibe
Community VIP (repo `vibe-community-vip/PizarraZoom`). Responde siempre en español.

## Origen y prioridades

Nació para reemplazar el ZoomIt de Kevin en videos y lives (Alt+1 zoom, Alt+2
dibujar, Alt+5 zoom en vivo, pluma 4, ajustar a cuadrícula). La queja era solo
visual: rojo puro, sin sombra, fuente vieja, fondo negro puro. Por eso:

1. **Los atajos y el comportamiento de ZoomIt no se cambian** sin pedirlo: la gente
   los tiene en la memoria muscular.
2. **Lo visual sí se cuida**: paleta suave, sombra, tipografía, pizarra gris con puntos.
3. **Cero latencia al pulsar el atajo**: nada pesado en el camino de `open()`.

## Arquitectura (`pizarra/`)

| Archivo | Qué hace |
|---|---|
| `app.py` | `QApplication`, bandeja, instancia única (mutex), enrutado de atajos. |
| `hotkeys.py` | `RegisterHotKey` en un hilo con bucle de mensajes propio; emite `triggered(nombre)` al hilo de Qt. `register()` devuelve si Windows aceptó el atajo. |
| `overlay.py` | Ventana a pantalla completa (sin marco, siempre encima). Estados `zoom` (encuadre sigue al mouse) y `draw`. Texto, pizarras, deshacer, copiar/guardar, animaciones. |
| `drawing.py` | `Item` (trazo, figura o texto), cómo se pinta con sombra, fuente, pizarra con puntos y ajuste a la cuadrícula. Todo lo estético está aquí. |
| `eraser.py` | Borrador: `hits()` (¿el barrido toca el trazo?) para `B` y `cut()` (pedazos que sobreviven) para la goma `Shift+B`. |
| `livezoom.py` | Zoom en vivo con `Magnification.dll` (`MagSetFullscreenTransform`). |
| `config.py` | Paleta, colores de pizarras y lectura del `.env` (`PIZARRA_*`). |
| `icon.py` | Ícono de la bandeja dibujado en código. |

## Decisiones no obvias

- **DPI:** `HighDpiScaleFactorRoundingPolicy.PassThrough` en `main()`. Todo se
  guarda en píxeles lógicos; la captura (`QScreen.grabWindow(0)`) viene en píxeles
  físicos con su `devicePixelRatio`, por eso `src_rect` se multiplica por `sd` al
  pintar. Probado con un monitor al 100 % y otro al 125 %.
- **Encuadre del zoom:** `src = anchor * (1 - 1/zoom)`. El punto bajo el cursor
  queda bajo el cursor (como ZoomIt) y el borde de la pantalla se alcanza llevando
  el mouse al borde. La salida "telescopio" usa la misma fórmula con `zoom → 1`.
- **Zoom en vivo:** la transformación de la Lupa es de **todo el escritorio**
  (medido: el píxel `s` muestra `offset + s/zoom`). Con `offset = cursor * (1 - 1/zoom)`
  en coordenadas absolutas, el punto bajo el cursor es el real (los clics caen bien
  sin `MagSetInputTransform`, que exigiría UIAccess) y el monitor del cursor nunca
  muestra nada fuera de sí. Un cálculo relativo al monitor mostraba el contenido de
  otro monitor.
- **Sombra:** varias pasadas del mismo trazo, más anchas y transparentes, hacia
  abajo (`SHADOW_PASSES`). Un blur real sería demasiado caro a cada movimiento. El
  texto usa pasadas más cortas (`TEXT_SHADOW_PASSES`) porque con las de los trazos
  se veía borroso sobre la pizarra clara.
- **Rendimiento:** fondo (`_bg_cache`) y trazos terminados (`_layer`) se cachean
  como pixmaps; por cada movimiento solo se repinta el trazo en curso. Deshacer o
  cambiar de pizarra reconstruye la capa.
- **Deshacer = historial de fotos** (`history`): antes de cada cambio se guarda una
  copia de la lista `items`. Así una pasada del borrador o `E` se deshace de una vez.
  Por eso el borrador **crea `Item` nuevos** y nunca modifica los existentes.
- **Goma:** la figura se aplana en puntos cada 1.5 px y se parte donde la toca; los
  pedazos son trazos libres. La punta de una flecha cortada queda como `poly`.
- **`B` no es un color** (en ZoomIt sí): el azul pasó a `A`.
- **Tab** se atrapa en `event()` (antes de que Qt la use para mover el foco).
- **El clic que fija el zoom** no deja un punto (`_entry_click`).
- **Tinta neutra (`N`)** guarda `neutral=True` y cambia de color al cambiar de pizarra.
- **Rehacer:** `future` guarda lo deshecho; cualquier cambio nuevo (`_push_history`)
  lo vacía. `Ctrl+Shift+Z` y `Ctrl+Y`.
- **Memoria:** color, grosor, tamaño de texto y del borrador se guardan con
  `QSettings` (HKCU\Software\Pizarra Zoom) al cerrar, y `open()` ya no los
  reinicia. Solo con `Overlay(cfg, remember=True)` (lo usa `app.py`); las pruebas
  no tocan el registro.
- **Flecha curva:** `Alt` durante el arrastre inserta un vértice en `points`
  (`[inicio, vértices..., fin]`). Con más de 2 puntos, línea y flecha se pintan con
  `_smooth` (Catmull-Rom a Bézier); la punta toma la dirección del último tramo.
  `nativeEvent` bloquea `SC_KEYMENU` para que soltar Alt no active el menú
  invisible de la ventana y se coma la siguiente tecla.
- **Difuminar (`X`):** `Item.blur=True` sobre `pen`/`line`/`rect`/`ellipse`. No
  pinta color: `paint_item(..., blur_src)` recorta con `blur_area()` una copia
  difuminada de fondo + capa (`blurred()`: achicar y agrandar suavizando, barato).
  Al empezar el arrastre se difumina una sola vez (`_blur_src`); al reconstruir la
  capa, cada difuminado usa lo pintado antes que él. Cambiar de pizarra reconstruye
  la capa. La goma lo quita entero (cortarlo dejaría trazos de color).
- **Texto:** mientras está vacío sigue al mouse (`mouseMoveEvent`), como ZoomIt.
- **Atajos temporales** (`Esc`, `Ctrl+Arriba/Abajo`) se registran solo mientras el
  zoom en vivo está activo; si no, robarían esas teclas a todo el sistema.
- **Foco al abrir:** `SetForegroundWindow` solo funciona si este proceso recibió la
  última tecla. Con un atajo rápido o mandado por SendInput (Puente F1 manda
  `Alt↓1↓1↑Alt↑` de golpe), la tecla soltada llega a la otra app antes de que la
  ventana aparezca y Windows niega el foco: la pizarra se ve, pero `Esc` le llega a
  otra app. `_force_foreground` reintenta con `AttachThreadInput` y `open()` revisa
  otra vez a los 30/120/300 ms. Además, mientras la pizarra está abierta `Esc` es un
  atajo global (`overlay_esc` en `app.py`, llama a `Overlay.escape()`); se libera al
  cerrar y cede su lugar al `Esc` del zoom en vivo.

- **Pintores siempre cerrados:** todo `QPainter` del overlay va con `_painter()`
  (se cierra aunque haya excepción) y cada trazo se pinta con `_safe_paint()`.
  Con `pythonw` las excepciones no se ven, y un pintor abierto sobre un pixmap que
  se destruye tumba el proceso (0xC0000005 en shiboken6, visto el 18-dic).
- **Log:** sin consola, `pizarra_zoom.py` manda stdout/stderr, avisos de Qt y
  `faulthandler` (pila de todos los hilos si el proceso cae) a `logs/pizarra.log`.
  Ante un cierre inesperado, empieza por ahí.

## Cómo probar cambios

- Borrador y deshacer: `.\venv\Scripts\python.exe scripts\prueba_borrador.py`
  (no muestra ventanas; termina en `TODO BIEN`).
- Rehacer, flecha curva, texto y memoria: `scripts\prueba_novedades.py` (igual).
- Estabilidad: `scripts\fuzz_overlay.py [segundos] [semilla]` (sin ventanas; miles
  de acciones al azar; termina en `TODO BIEN`).
- Foco y `Esc` con atajos sintéticos: `scripts\prueba_foco.py`. **Sí** muestra la
  pizarra y manda teclas: espera 20 s sin uso de la PC antes de empezar.
- Estilo: `.\venv\Scripts\python.exe scripts\capturas_demo.py` regenera `docs/*.png`
  con el código real de pintado. Míralas antes de dar un cambio visual por bueno.
- App: `.\venv\Scripts\python.exe pizarra_zoom.py` (con consola). Cierra ZoomIt
  antes, o cambia los atajos en `.env`; la consola dice si algún atajo falló.
- Para probar con entrada sintética (SendInput/keybd_event) hay que hacer el
  proceso consciente del DPI (`SetProcessDpiAwareness(2)`), o las coordenadas del
  segundo monitor salen mal.
