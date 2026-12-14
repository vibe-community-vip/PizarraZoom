<p align="center">
  <img src="docs/icono.png" width="112" alt="Pizarra Zoom">
</p>

<h1 align="center">Pizarra Zoom</h1>

<p align="center">
  <b>Haz zoom, congela la pantalla y dibuja encima, con un estilo moderno.</b><br>
  Los mismos atajos de ZoomIt, ahora con colores suaves, sombras y una pizarra con puntitos al estilo de Miro.
</p>

<p align="center">
  <img alt="Windows 10/11" src="docs/insignias/windows.svg">
  <img alt="Python 3.11+" src="docs/insignias/python.svg">
  <img alt="Licencia MIT" src="docs/insignias/licencia.svg">
  <a href="https://www.skool.com/vibe-community-vip"><img alt="Vibe Community VIP" src="docs/insignias/comunidad.svg"></a>
</p>

![Pizarra oscura (tecla K)](docs/pizarra-oscura.png)

Ideal para **clases, lives, videos de YouTube y llamadas**: explicas un diagrama,
señalas algo de la pantalla o haces zoom a un detalle sin salir de lo que estás
mostrando. Todo corre en tu computadora, sin cuenta ni suscripción.

Este proyecto es **código fuente editable a propósito**, no un instalador cerrado.
Está pensado para que lo ajustes a tu gusto, a mano o pidiéndole los cambios a un
agente de código como Claude Code (ver más abajo).

## 🚀 Únete a la comunidad

Pizarra Zoom nace en **[Vibe Community VIP](https://www.skool.com/vibe-community-vip)**,
la comunidad donde construimos herramientas como esta (y como
[WhisperFlow](https://github.com/vibe-community-vip/WhisperFlow)) con IA y Claude Code.
Allí encuentras clases, guías paso a paso, soporte y las novedades de cada proyecto.

**👉 [Únete a Vibe Community VIP](https://www.skool.com/vibe-community-vip)**

## Antes y después

| ZoomIt | Pizarra Zoom |
|---|---|
| ![ZoomIt](docs/antes-zoomit.png) | ![Pizarra Zoom](docs/pizarra-oscura.png) |

- **Paleta suave** en vez del rojo puro: coral, ámbar, menta, azul, violeta y una
  tinta neutra (blanca en lo oscuro, grafito en la pizarra clara).
- **Sombra suave** debajo de trazos y texto, para que se despeguen del fondo.
- **Segoe UI Variable** en seminegrita, con un poco más de aire entre letras.
- **Pizarra gris oscuro (K) o gris muy claro (W)** con puntitos que dan sensación
  de coordenadas. Las figuras se pegan a los puntos, así los diagramas quedan
  alineados sin esfuerzo.
- Trazos suavizados, con puntas y esquinas redondeadas.

![Pizarra clara (tecla W)](docs/pizarra-clara.png)

## Atajos

Los mismos de ZoomIt, para no tener que reaprender nada:

| Atajo | Qué hace |
|---|---|
| `Alt+1` | **Zoom.** Entra con una animación y la imagen sigue al mouse. Rueda o flechas: más o menos zoom. Un clic fija el encuadre y ya puedes dibujar. |
| `Alt+2` | **Dibujar sin zoom.** Congela la pantalla para dibujar o escribir encima. |
| `Alt+5` | **Zoom en vivo.** La pantalla sigue moviéndose (videos, el cursor, todo). `Ctrl+Arriba/Abajo` cambia el zoom, `Esc` o `Alt+5` sale. |

Dentro del modo dibujo:

| Tecla | Qué hace |
|---|---|
| Arrastrar | Trazo libre |
| `Shift` + arrastrar | Línea recta |
| `Ctrl` + arrastrar | Rectángulo |
| `Tab` + arrastrar | Elipse |
| `Ctrl+Shift` + arrastrar | Flecha |
| `Alt` mientras arrastras una flecha o línea | Fija un vértice: lo que sigue sale **curvo** y pasa suave por ese punto (púlsalo varias veces para más curvas) |
| `R` `O` `G` `A` `P` `N` | Coral, ámbar, menta, azul, violeta, neutro (`Y` también es ámbar) |
| `Shift` + color | Resaltador de ese color |
| `B` + arrastrar | **Borrador de línea completa:** borra cada trazo, figura, flecha o texto que toques |
| `Shift+B` + arrastrar | **Goma:** borra solo el pedazo por donde pasas (las figuras quedan cortadas) |
| `X` + arrastrar | **Difuminar:** tapa con desenfoque lo que tocas (correos, teléfonos, claves). Con `Ctrl` difumina un rectángulo y con `Tab`, una elipse |
| Rueda o `↑` `↓` | Grosor de la pluma, tamaño del borrador o tamaño del texto mientras escribes. Se recuerdan para la próxima vez, igual que el color |
| `T` | Escribir texto. Hasta que teclees algo, el texto sigue al mouse. `Enter` = nueva línea, `Esc` = terminar |
| `K` / `W` | Pizarra oscura / clara (otra vez la misma tecla la quita) |
| `Ctrl+Z` | Deshacer (también lo borrado con `B`, `Shift+B` o `E`) |
| `Ctrl+Shift+Z` o `Ctrl+Y` | Rehacer |
| `E` | Borrar todo |
| `Ctrl+C` / `Ctrl+S` | Copiar lo que se ve / guardarlo como PNG en `Imágenes\Pizarra Zoom` |
| `Esc` o clic derecho | Salir (con zoom-out tipo telescopio si estabas en zoom) |

### El borrador

`B` activa el borrador de **línea completa** y `Shift+B` la **goma**. Mantén el
clic y pasa por encima de lo que quieras borrar. El cursor se vuelve un círculo
del tamaño del borrador (con una × cuando borra líneas completas) y la rueda lo
agranda o lo achica. Pulsa la misma combinación otra vez, o elige un color, para
volver a la pluma. Cada pasada se deshace de una sola vez con `Ctrl+Z`.

> **Diferencia con ZoomIt:** en ZoomIt la `B` es el azul. Aquí el azul pasó a la
> `A` (de *azul*) para dejar la `B` al borrador.

![Borrador: B y Shift+B](docs/borrador.png)

Funciona en **varios monitores** (se abre en el que tiene el mouse) y con
**escalas de pantalla de 125 %, 150 %, etc.**: la captura y los trazos se ven
nítidos a la resolución real de cada monitor.

### Difuminar datos

`X` convierte la pluma en un **lápiz que difumina** lo que tiene debajo: pásalo por
encima de un correo, un teléfono o una clave para que no se lea en el live o en el
video. Con `Ctrl` + arrastrar difumina un **rectángulo** completo y con `Tab` +
arrastrar, una elipse. La rueda cambia el grosor del lápiz. Se deshace con
`Ctrl+Z` y se quita con el borrador como cualquier trazo. Pulsa `X` otra vez, o
elige un color, para volver a la pluma.

> En ZoomIt el difuminado va en la `B`. Aquí la `B` ya es el borrador, por eso el
> difuminado usa la `X`.

![Difuminar: antes y después](docs/difuminar.png)

### Flechas curvas

Mientras arrastras una flecha (`Ctrl+Shift`) o una línea (`Shift`), pulsa `Alt`
donde quieras doblarla: ese punto queda fijo y el resto de la flecha sale curvo,
pasando suave por él. Cada `Alt` agrega otro vértice. La punta sigue la dirección
de la curva.

![Flechas curvas con Alt](docs/flecha-curva.png)

![Dibujar sobre la pantalla (Alt+2)](docs/sobre-pantalla.png)

## Requisitos

- **Windows 10 u 11.**
- **Python 3.11 o superior** (recomendado 3.12). Marca "Add to PATH" al instalar.

## Instalación

> **¿Es tu primera vez?** Hay una **[guía paso a paso](INSTALACION.md)** escrita para
> seguirla sin saber programar. Lo de abajo es el resumen.

1. Descarga esta carpeta (`git clone https://github.com/vibe-community-vip/PizarraZoom.git`
   o el botón verde **Code → Download ZIP**).
2. Clic derecho sobre `setup.ps1` → **Ejecutar con PowerShell**. Crea `venv\`,
   instala todo y te pregunta si quieres que arranque con Windows.
3. **Cierra ZoomIt** si lo tienes abierto (usa los mismos atajos).
4. Abre la app:
   ```
   .\venv\Scripts\pythonw.exe pizarra_zoom.py
   ```
   Aparece un ícono en la bandeja (junto al reloj). Desde ahí: arrancar con
   Windows, abrir la carpeta de capturas, editar la configuración o salir.

## Configuración

Todo se cambia en el archivo **`.env`** (el instalador lo crea copiando
`.env.example`, que trae cada opción explicada): atajos, nivel de zoom, grosor y
color iniciales, fuente, sombra, cuadrícula. Después de editarlo, sal desde la
bandeja y vuelve a abrir la app.

**¿Quieres usar Pizarra Zoom y ZoomIt a la vez?** Cambia los atajos en `.env`
(por ejemplo `PIZARRA_HOTKEY_ZOOM=ctrl+alt+1`). Si un atajo ya está ocupado, la
app te avisa en la bandeja en lugar de fallar en silencio.

Los colores de la paleta y de las pizarras están al principio de
`pizarra/config.py`; la sombra, las puntas de flecha y la tipografía, en
`pizarra/drawing.py`. Para ver cómo queda un cambio sin abrir la app:

```
.\venv\Scripts\python.exe scripts\capturas_demo.py
```

Eso regenera las imágenes de `docs/` con el mismo código que pinta la app.
`scripts\prueba_borrador.py` comprueba el borrador y el deshacer sin abrir nada
en pantalla.

## Por qué Python + PySide6 (Qt)

WhisperFlow, el proyecto hermano, usa Python con `keyboard` y `pystray`. Aquí la
pila cambia porque el trabajo es otro: dibujar bonito y rápido en pantalla.

- **Qt dibuja con antialias, curvas, sombras y tipografía de calidad** sin
  librerías extra, y maneja solo el DPI de cada monitor. Con Tkinter o con
  Pillow habría que hacer a mano casi todo eso.
- **Los atajos usan `RegisterHotKey` de Windows**, el mismo mecanismo de ZoomIt:
  el aviso llega al instante y sin vigilar cada tecla que escribes. Si otra app
  tiene el atajo, Windows lo dice y la app te avisa.
- **El zoom en vivo usa la API de Lupa de Windows**, la misma de la Lupa del
  sistema: no hay capturas, así que no hay retraso ni consumo extra.
- **La ventana de dibujo se crea al arrancar** y solo se muestra al pulsar el
  atajo, para que abrir sea inmediato.
- Sigue siendo Python: cualquiera puede leerlo y cambiarlo con Claude Code.

## 🍎🐧 Se buscan versiones para Mac y Linux

Por ahora Pizarra Zoom solo corre en Windows. **Si quieres hacer la versión para
Mac o Linux, eres más que bienvenido.** La mayor parte ya sirve tal cual: el
dibujo, las pizarras, el texto, el borrador y el zoom están hechos con Qt, que
funciona en los tres sistemas. Lo que hay que adaptar son tres piezas:

| Archivo | Qué usa hoy en Windows | Qué haría falta |
|---|---|---|
| `pizarra/hotkeys.py` | `RegisterHotKey` para los atajos globales | En Mac, `Carbon RegisterEventHotKey` o `pynput`; en Linux (X11), `XGrabKey` o `pynput` |
| `pizarra/livezoom.py` | API de Lupa de Windows para el zoom en vivo | En Mac, la API de accesibilidad o una captura continua; en Linux, una captura continua |
| `install_startup.py` / `setup.ps1` | Acceso directo en la carpeta de Inicio | `LaunchAgent` en Mac, `.desktop` de autostart en Linux, y un `install.sh` |

Si te animas, abre un *issue* para avisar que lo estás haciendo y después manda tu
*pull request*. Puedes coordinarte con los demás en la
[comunidad](https://www.skool.com/vibe-community-vip). El `CLAUDE.md` explica
cómo está armado todo, así que Claude Code te puede ayudar desde el primer minuto.

## Editar este proyecto con un agente de código (Claude Code, etc.)

La carpeta incluye un `CLAUDE.md` con el contexto técnico (qué hace cada archivo,
decisiones no obvias, cómo probar cambios). Abre una terminal en esta carpeta,
corre `claude` y pídele en español lo que quieras: otra paleta, otro atajo, una
herramienta nueva.

## Estado y limitaciones

- Probado en Windows 11 con dos monitores (100 % y 125 % de escala).
- Solo Windows por ahora: los atajos y el zoom en vivo usan APIs de Windows (ver
  [Se buscan versiones para Mac y Linux](#-se-buscan-versiones-para-mac-y-linux)).
- El zoom en vivo (`Alt+5`) usa la Lupa de Windows, que amplía todo el escritorio
  a la vez: el monitor donde está el mouse muestra su zona ampliada y el otro
  monitor muestra lo que sigue. Es normal.
- Todavía no tiene el temporizador de descansos ni la grabación de pantalla de
  ZoomIt.

## Licencia

[MIT](LICENSE): úsalo, cámbialo y compártelo.

---

<p align="center">
  Hecho con 🖍️ por <a href="https://www.skool.com/vibe-community-vip">Vibe Community VIP</a>.<br>
  ¿Te sirvió? <a href="https://www.skool.com/vibe-community-vip"><b>Únete a la comunidad</b></a> y cuéntanos qué dibujaste.
</p>
