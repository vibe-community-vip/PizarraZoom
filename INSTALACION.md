# Guía de instalación — Pizarra Zoom

Esta guía está escrita para seguirla de principio a fin sin saber programar. Si algo
no sale como dice aquí, salta a [Cuando algo no funciona](#cuando-algo-no-funciona).

**Qué vas a tener al terminar:** pulsas `Alt+1` y la pantalla se acerca; pulsas
`Alt+2` y puedes dibujar y escribir encima; `K` pone una pizarra gris con puntitos
para hacer diagramas. Todo corre en tu computadora, sin cuenta ni suscripción.

---

## Antes de empezar

**Necesitas:**

- **Windows 10 u 11.**
- **Python 3.12.** Es gratis y se instala en 2 minutos.
- **5 minutos.**

---

## Paso 1 — Instalar Python

1. Ve a [python.org/downloads/windows](https://www.python.org/downloads/windows/),
   busca **Python 3.12.x** y descarga **Windows installer (64-bit)**.
2. Al abrirlo, **marca la casilla "Add python.exe to PATH"** abajo del todo. Es el
   paso que más se olvida y el que hace que después nada funcione.
3. Clic en **Install Now** y espera.

Para comprobarlo, abre **PowerShell** (botón Inicio → escribe `powershell` → Enter)
y escribe:

```
python --version
```

Debe responder `Python 3.12.x`. Si dice que no reconoce el comando, vuelve a abrir
el instalador, elige **Modify** y activa "Add to PATH".

## Paso 2 — Descargar Pizarra Zoom

Si tienes Git:

```
git clone https://github.com/vibe-community-vip/PizarraZoom.git
```

Si no: en [la página del proyecto](https://github.com/vibe-community-vip/PizarraZoom)
pulsa el botón verde **Code → Download ZIP** y descomprímelo donde quieras (por
ejemplo en `Documentos`).

## Paso 3 — Instalar

Abre la carpeta, haz **clic derecho sobre `setup.ps1` → Ejecutar con PowerShell**.

El instalador crea un entorno aparte (la carpeta `venv`), descarga lo necesario y
al final te pregunta si quieres que Pizarra Zoom **arranque sola al encender la
computadora**. Responde `s` si sí.

## Paso 4 — Cerrar ZoomIt (si lo usas)

ZoomIt y Pizarra Zoom usan los mismos atajos y no pueden tenerlos los dos a la vez.
Busca el ícono de la lupa de ZoomIt junto al reloj → clic derecho → **Exit**.

Si quieres dejar los dos, cambia los atajos de Pizarra Zoom en el archivo `.env`
(más abajo).

## Paso 5 — Abrir la app

En PowerShell, dentro de la carpeta:

```
.\venv\Scripts\pythonw.exe pizarra_zoom.py
```

No se abre ninguna ventana: aparece un **ícono nuevo junto al reloj** (puede estar
escondido en la flechita `^`). Ya puedes probar `Alt+1`, `Alt+2` y `Alt+5`.

---

## Para recordar los atajos

- `Alt+1` zoom · `Alt+2` dibujar · `Alt+5` zoom en vivo
- Dentro: arrastra para dibujar. `Shift` línea, `Ctrl` rectángulo, `Tab` elipse,
  `Ctrl+Shift` flecha.
- Colores: `R` coral, `O` ámbar, `G` menta, `A` azul, `P` violeta, `N` neutro.
- Borrador: `B` borra la línea completa que toques, `Shift+B` es una goma que borra
  solo el pedazo por donde pasas.
- `X` difuminar (tapa datos). Con `Ctrl` difumina un rectángulo.
- `Alt` mientras arrastras una flecha: agrega un vértice y la flecha sale curva.
- `T` texto · `K` pizarra oscura · `W` pizarra clara · `Ctrl+Z` deshacer ·
  `Ctrl+Shift+Z` rehacer · `E` borrar todo
- `Esc` o clic derecho para salir.

Un clic sobre el ícono de la bandeja te muestra el resumen.

## Cambiar atajos, colores o tamaños

Clic derecho sobre el ícono → **Editar configuración (.env)**. Cada opción tiene
su explicación al lado. Guarda, sal de la app desde el ícono (**Salir**) y vuelve a
abrirla.

---

## Cuando algo no funciona

**Pulso Alt+1 y no pasa nada.**
Seguramente ZoomIt (u otra app) sigue abierto con ese atajo. Al abrir Pizarra Zoom
sale un aviso en la bandeja diciendo qué atajo no pudo tomar. Cierra ZoomIt, sal de
Pizarra Zoom desde su ícono y vuelve a abrirla.

**`setup.ps1` se abre en el Bloc de notas o se cierra de golpe.**
Windows bloquea los scripts por defecto. Abre PowerShell en la carpeta y corre:

```
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

**Quiero ver qué está pasando.**
Ábrela con `python` en lugar de `pythonw`; así se queda una consola con mensajes:

```
.\venv\Scripts\python.exe pizarra_zoom.py
```

**Ya no quiero que arranque con Windows.**
Clic derecho sobre el ícono → desmarca **Arrancar con Windows**.

**Algo más.** Pregunta en la comunidad
[Vibe Community VIP](https://www.skool.com/vibe-community-vip), o abre una terminal
en la carpeta, corre `claude` y cuéntale el problema en español.
