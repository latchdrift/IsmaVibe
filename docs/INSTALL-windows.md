# VibeDeck en Windows · Windows setup

En este modo el PC hace de servidor y la tablet o el celular abren la consola por WiFi.

1. Instala **Python 3.10 o superior** desde python.org y marca *Add python.exe to PATH*.
2. Descomprime o clona el proyecto, por ejemplo en `I:\Driving wheel classics\GitHub\Sonos-VibeDeck`.
3. Para probar sin parlantes, doble clic en `scripts\demo-windows.bat`.
4. Copia `config.example.json` a `config.json` y llena las credenciales de TIDAL. `country` va en `CO`.
5. En la app de Sonos, pon cualquier canción de TIDAL.
6. Doble clic en `scripts\start-windows.bat`. La consola muestra la línea **From the tablet: http://192.168.x.x:5000**: abre esa dirección en la tablet.
7. La primera vez, Windows pregunta por el firewall. Permite el acceso en **redes privadas**.

**Notas**
- El PC tiene que quedar encendido durante la fiesta.
- Si la tablet no abre la página, revisa que la red WiFi de Windows esté marcada como *Privada* y que los dos equipos estén en la misma red.

---

*English:* install Python 3.10+, copy `config.example.json` to `config.json` and fill in TIDAL credentials, play a TIDAL song on Sonos once, run `scripts\start-windows.bat` and open the printed "From the tablet" address. Allow Python through the firewall on private networks.
