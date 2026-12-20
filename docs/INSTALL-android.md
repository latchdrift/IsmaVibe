# VibeDeck en Android (Termux) · Android setup

Con esto todo corre en la misma tablet o celular, sin PC. El servidor queda corriendo en Termux y la consola la abres en Chrome.

*English summary at the end.*

## 1. Instalar Termux
- Instálalo desde **F-Droid** (f-droid.org) o desde la página de releases de GitHub de Termux. La versión de Play Store está desactualizada y suele fallar con `pkg`.
- Si quieres que la pantalla no se apague, instala también **Termux:API**. Es opcional.

## 2. Copiar el proyecto a la tablet
Tienes dos opciones:
- **Desde GitHub:**
  ```bash
  pkg install -y git
  git clone https://github.com/latchdrift/Sonos-VibeDeck
  cd Sonos-VibeDeck
  ```
- **Desde un zip:** copia el zip a Descargas. Luego, en Termux:
  ```bash
  termux-setup-storage            # acepta el permiso
  pkg install -y unzip
  unzip ~/storage/downloads/Sonos-VibeDeck-v0.1.0.zip -d ~
  cd ~/Sonos-VibeDeck
  ```

## 3. Instalar dependencias
```bash
bash scripts/setup-termux.sh
```

## 4. Probar en modo demo (opcional)
```bash
python -m vibedeck --demo
```
Abre **http://localhost:5000** en Chrome. Para detenerlo, usa `Ctrl+C`: en Termux, Ctrl es la tecla CTRL de la barra extra.

## 5. Configurar
```bash
nano config.json
```
- `tidal_client_id` y `tidal_client_secret`: sácalos de developer.tidal.com → Dashboard → *Create app*.
- `country`: `CO`.
- `speaker_ip`: **recomendado en Android.** Es la IP de cualquier parlante Sonos. La encuentras en la app de Sonos → Configuración → Sistema → Acerca de mi sistema. Android suele bloquear la búsqueda automática (multicast). Si lo dejas vacío, VibeDeck escanea la red, pero eso tarda más.
- `room`: el nombre de la zona tal como aparece en Sonos (ej. `Sala`). Si lo dejas vacío, usa la zona que esté sonando.

Para guardar en nano: `Ctrl+O`, Enter, y luego `Ctrl+X` para salir.

## 6. Antes de la fiesta
1. En la app de Sonos, pon cualquier canción o playlist de **TIDAL**. Así queda en la cola una pista de TIDAL de la que VibeDeck copia el formato.
2. Arranca el servidor:
   ```bash
   bash scripts/start-termux.sh
   ```
3. En Chrome, abre **http://localhost:5000**. Luego ve al menú ⋮ → **Agregar a pantalla principal**, y la próxima vez lo abres como app, a pantalla completa.

## Consejos
- **Que Android no cierre Termux:** en Ajustes → Apps → Termux → Batería, elige "Sin restricciones". El script ya activa `termux-wake-lock`.
- **Pantalla siempre encendida:** el botón ⛶ de la consola pide mantener la pantalla prendida. En localhost funciona.
- **Usar otro celular como control:** si VibeDeck corre en la tablet, desde el celular abre `http://IP-de-la-tablet:5000`. El servidor imprime esa dirección al arrancar.

## En un TV con Android
1. En el TV instala la app **Downloader** desde Google Play.
2. Escribe el enlace del `.apk` de la última versión (está en *Releases*) y descárgalo. Si pide permiso para instalar apps de fuentes desconocidas, actívalo para Downloader.
3. VibeDeck aparece en la fila de apps del TV. Se maneja con el control: flechas para moverte, OK para elegir y Atrás para cerrar paneles.

## Problemas comunes
| Síntoma | Solución |
|---|---|
| "Buscando tu sistema Sonos…" | Pon `speaker_ip` en config.json. Revisa que la tablet esté en la misma red WiFi que los Sonos y no en la red de invitados |
| Sin sugerencias | Revisa el Client ID y el Secret de TIDAL. La canción tiene que venir de TIDAL, o configura `lastfm_api_key` |
| "No TIDAL track found in the Sonos queue" | Pon una canción de TIDAL desde la app de Sonos y vuelve a intentar |
| El botón "Poner después" avisa que Sonos no usa la cola | Estás transmitiendo desde la app de TIDAL. Usa "Sonar ya" o arranca la música desde la app de Sonos |

---

### English summary
Install Termux from F-Droid, then run `bash scripts/setup-termux.sh`. Fill in `config.json`: set the TIDAL client ID and secret, and set `speaker_ip`, which is strongly recommended on Android because multicast discovery is often blocked. Play any TIDAL song on Sonos once, run `bash scripts/start-termux.sh` and open `http://localhost:5000` in Chrome. Use *Add to Home screen* to get a full-screen app.
