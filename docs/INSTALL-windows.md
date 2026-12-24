# IsmaVibe en Windows · Windows setup

En Windows no hay instalador: el PC hace de servidor y la consola se abre desde cualquier navegador de la casa (el mismo PC, la tablet o el celular).

## Una sola vez
1. Instala **Python 3.10 o superior** desde [python.org](https://www.python.org/downloads/). Al instalarlo, marca **Add python.exe to PATH**.
2. Descarga el proyecto: en GitHub, botón verde **Code → Download ZIP**, y descomprímelo en una carpeta, por ejemplo `C:\IsmaVibe`.

## Cada vez que lo uses
3. Doble clic en `scripts\start-windows.bat`. El archivo:
   - crea `config.json` si no existe;
   - instala o actualiza las librerías que necesita (la primera vez tarda un poco);
   - arranca el servidor.
4. La ventana muestra la línea **From the tablet: http://192.168.x.x:5000**. Abre esa dirección en la tablet o el celular, o `http://localhost:5000` en el mismo PC.
5. La primera vez:
   - Windows pregunta por el firewall: permite el acceso en **redes privadas**.
   - IsmaVibe abre sola la pantalla de configuración (⚙️). Ahí pones las llaves de TIDAL, la llave de GetSongBPM (opcional, para la tonalidad) y la zona de Sonos. No hace falta editar archivos.

Para probar sin Sonos ni llaves: doble clic en `scripts\demo-windows.bat`.

## Notas
- El PC tiene que quedar encendido y con la ventana abierta mientras lo usas. Para cerrarlo: Ctrl+C en la ventana y luego **S**.
- El PC y la tablet deben estar en la misma red WiFi, y esa red debe estar marcada como **Privada** en Windows.
- Para actualizar a una versión nueva, descarga el ZIP otra vez y reemplaza la carpeta, pero conserva tu `config.json` (tiene tus llaves y nunca se sube a GitHub).

---

## English
Windows has no installer: the PC runs the server and you open the deck from any browser on your home network.

1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**.
2. Download the project (**Code → Download ZIP** on GitHub) and unzip it, e.g. to `C:\IsmaVibe`.
3. Double-click `scripts\start-windows.bat`. It creates `config.json` if needed, installs the Python packages and starts the server.
4. Open the printed **From the tablet** address on your tablet or phone, or `http://localhost:5000` on the PC.
5. First run: allow Python through the firewall on **private networks**. The setup screen (⚙️) opens on its own; enter your TIDAL keys, the optional GetSongBPM key and your Sonos room there.

To try it without Sonos or keys, run `scripts\demo-windows.bat`. Keep the PC on and the window open while you use it (Ctrl+C, then **Y**, to stop). When updating, keep your `config.json`.
