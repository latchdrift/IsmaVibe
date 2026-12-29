# IsmaVibe en Google Play

Todo lo que pide Play Console para publicar la **edición Play** (Sonos + TIDAL), listo para copiar y pegar.

## La edición Play en el código

| | Edición completa (GitHub / Obtainium) | Edición Play |
|---|---|---|
| Formato | APK firmada, en cada Release | AAB firmado, como artefacto de la compilación (nunca en un Release) |
| Sabor de Gradle | `full` | `play` |
| Modos | Sonos, TIDAL, YT, YT Pear | Solo **Sonos Mode** (Sonos + TIDAL) |
| Letras (LRCLIB) | Sí | No |
| Acceso a notificaciones | Sí (TIDAL / YT en el celular) | No se pide (el servicio no existe en esta edición) |
| Bienvenida | No | Una vez, con el botón «Entendido» |
| Testers fundadores y su easter egg | Sí | Sí |

Mismo id de app (`io.github.latchdrift.vibedeck`) y misma llave de firma (huella `C4:85:…:13:B5`): la configuración pasa de una edición a la otra. El motor lo sabe por `VIBEDECK_EDITION=play` (lo pone la app desde `BuildConfig.EDITION`).

**Peso en rendimiento:** ninguno. La bienvenida son unas líneas de HTML que se dibujan una sola vez, y la lista de testers es un JSON pequeño que se lee una vez.

## Testers fundadores

Archivo `vibedeck/testers.json`, una entrada por persona (`link` es opcional y solo se acepta si empieza por `https://`):

```json
{
  "testers": [
    {"name": "Ana", "link": "https://github.com/ana", "song": "Livin' on a Prayer", "artist": "Bon Jovi"}
  ]
}
```

- Salen en **Guía rápida → Acerca de → 🏅 Testers fundadores**, con su canción. Si la lista está vacía, la sección no aparece.
- Cuando suena su canción, el narrador se la dedica justo después de nombrarla, por ejemplo: «…Bon Jovi, «Livin' On A Prayer», del 86. ¡La favorita de Ana! Rock…». Si no se pone `artist`, cualquier versión de esa canción vale.

## Ficha de Play Store

**Nombre de la app** (máx. 30): `IsmaVibe: DJ Deck`

**Categoría:** Música y audio · **Correo:** latchdrift@gmail.com · **Sitio web:** https://github.com/latchdrift/IsmaVibe

**Política de privacidad:** https://github.com/latchdrift/IsmaVibe/blob/main/docs/PRIVACY.md

### Español

**Descripción corta** (máx. 80):
> Tu consola de DJ para los parlantes de casa: sugerencias por vibra y Auto-DJ.

**Descripción completa:**
> IsmaVibe convierte tu tablet, tu celular o tu TV Android en una consola de DJ para la música de tu casa. Funciona con tus parlantes **Sonos** y con **TIDAL**.
>
> 🎧 **Un disco que gira y sugerencias por vibra**
> La canción que suena gira en el centro y a su alrededor orbitan las siguientes, ordenadas por qué tan bien empatan con ella: tempo (BPM), tonalidad en la rueda Camelot de los DJ, género y lo que TIDAL considera parecido. Tocas una y suena después de esta, ya o al final de la cola.
>
> 🤖 **Auto-DJ**
> Cuando se acaba la cola, IsmaVibe elige la siguiente manteniendo la energía, subiéndola o bajándola, como lo haría un DJ.
>
> 📻 **IsmaVibe Radio**
> Un narrador anuncia la siguiente canción como en la radio: quién la canta, quién toca la batería y el bajo, de qué año es y cómo se siente.
>
> 🎉 **Modo fiesta**
> Tus invitados escanean un código QR y piden canciones desde su celular, sin instalar nada, en tu mismo Wi-Fi.
>
> 🌎 **Explora un país**
> Un DJ en pixeles viaja por el mundo con cada canción. Filtra por país y descubre música de cualquier rincón al ritmo que está sonando.
>
> ✨ **Y más:** visualizador en bits como el viejo Winamp, canciones favoritas, temas de colores que laten con la música, modo para TV y control desde la notificación.
>
> **Qué necesitas:** parlantes Sonos en tu Wi-Fi y unas llaves gratuitas de desarrollador de TIDAL (la app te explica cómo sacarlas). ¿No tienes Sonos? Prueba todo con el **modo demo**.
>
> IsmaVibe es **software libre** (GPL-3.0): gratis, sin anuncios y sin cuentas. Solo envía un conteo anónimo de usuarios activos, nada personal. Lo hizo un DJ en silencio, de noche y en fines de semana. El código completo está en github.com/latchdrift/IsmaVibe.
>
> IsmaVibe es un proyecto independiente, sin relación con Sonos, Inc. ni con TIDAL. Sonos y TIDAL son marcas de sus respectivos dueños.

### English

**Short description** (max 80):
> Your DJ deck for the speakers at home: vibe-matched picks and Auto-DJ.

**Full description:**
> IsmaVibe turns your Android tablet, phone or TV into a DJ deck for the music at home. It works with your **Sonos** speakers and **TIDAL**.
>
> 🎧 **A spinning record and vibe-matched picks**
> The song playing spins in the center, and the next ones orbit around it, ranked by how well they match: tempo (BPM), key on the DJs' Camelot wheel, genre and what TIDAL finds similar. Tap one to play it next, right now or at the end of the queue.
>
> 🤖 **Auto-DJ**
> When the queue runs out, IsmaVibe picks the next song, keeping the energy, raising it or easing off, like a DJ would.
>
> 📻 **IsmaVibe Radio**
> A narrator announces the next song like live radio: who sings it, who plays drums and bass, what year it's from and how it feels.
>
> 🎉 **Party mode**
> Guests scan a QR code and request songs from their phones, nothing to install, on your same Wi-Fi.
>
> 🌎 **Explore a country**
> A pixel DJ travels the world with every song. Filter by country and discover music from anywhere, at the tempo that's playing.
>
> ✨ **And more:** a pixel visualizer like good old Winamp, favorite songs, color themes that pulse with the music, a TV mode and controls in the notification.
>
> **What you need:** Sonos speakers on your Wi-Fi and free TIDAL developer keys (the app explains how to get them). No Sonos? Try everything in **demo mode**.
>
> IsmaVibe is **free software** (GPL-3.0): free of charge, no ads and no accounts. It only sends an anonymous active-user count, nothing personal. It was made by a silent DJ, on nights and weekends. The full source code is at github.com/latchdrift/IsmaVibe.
>
> IsmaVibe is an independent project, not affiliated with Sonos, Inc. or TIDAL. Sonos and TIDAL are trademarks of their respective owners.

### Gráficos

En `docs/play/`: ícono 512×512, gráfico destacado 1024×500 y capturas de celular (1080×1920, 9:16) y tablet (2560×1440, 16:9) tomadas del modo demo (música de mentiras, sin portadas reales).

## Contenido de la app (Play Console → Política → Contenido de la app)

**Acceso a la app:** «Toda la funcionalidad está disponible sin restricciones». Instrucciones para el revisor:
> IsmaVibe controls Sonos speakers on the local network. Without Sonos, open the app, and on the Settings screen that appears turn on "Modo demo" (Demo mode) and tap Save: every feature works with simulated speakers and music. No account or login is needed.

**Anuncios:** No.

**Clasificación de contenido:** categoría «Todas las demás apps» (no es juego). Respuestas: sin violencia, sexo, lenguaje fuerte, drogas, apuestas ni contenido generado por usuarios en línea. ¿Los usuarios pueden interactuar? **No en línea**: el modo fiesta solo funciona dentro de la red Wi-Fi de la casa y nada se publica. ¿Comparte la ubicación? No. ¿Compras digitales? No.

**Público objetivo:** 13 años en adelante (13–15, 16–17 y 18+). Así no aplica la política de Familias, que es para menores de 13. Clasificación resultante: 12+ (Teen en Norteamérica), por el lenguaje que pueden traer los títulos del catálogo.

**Apps de noticias, salud, finanzas, gobierno:** No.

### Seguridad de los datos

- ¿Recoge o comparte datos de usuario? **Sí** (solo el conteo de usuarios activos).
- ¿Todos los datos se cifran en tránsito? **Sí** (HTTPS).
- ¿Los usuarios pueden pedir que se borren? **No** se pueden asociar a una persona; desinstalar la app borra el número.
- Tipos de datos recogidos:
  - **Identificadores de dispositivo u otros** → *ID aleatorio de instalación*. Recogido, **no compartido**. Procesado de forma efímera: no. Obligatorio. Propósito: **Analíticas**.
  - **Ubicación aproximada** → el país que GoatCounter deduce de la IP. Recogido, no compartido. Obligatorio. Propósito: **Analíticas**.
- No se recogen: información personal, financiera, de salud, mensajes, fotos, audio, archivos, calendario, contactos, actividad en apps, historial web ni ubicación precisa.
- Los nombres de canciones que se consultan en TIDAL, Deezer, GetSongBPM, MusicBrainz, Wikidata, Last.fm o Gemini son datos del catálogo, no del usuario; las llaves que pone el usuario se quedan en su dispositivo.

### Permisos y API

**Servicio en primer plano** (`FOREGROUND_SERVICE_CONNECTED_DEVICE`). Declaración:
> IsmaVibe controls the user's Sonos speakers over the local Wi-Fi network. The foreground service keeps that connection alive while the app is in the background or the screen is off, so the user-started Auto-DJ can queue the next song on the speakers and the narrator can announce it. The ongoing notification shows the song playing and the next one, with previous / play-pause / next controls. The service starts when the user opens the app and stops when the user closes it from the notification.

Tipo: *Dispositivo conectado*. Hace falta un video corto (enlace de YouTube, puede ser «no listado») grabando la pantalla del celular: abrir IsmaVibe con los Sonos, salir al inicio, mostrar la notificación y pasar de canción desde ahí.

## Firma de la app (hacerlo ANTES de subir el primer AAB)

Para que la edición Play tenga **la misma firma** que la de GitHub (la gente puede pasar de una a otra sin desinstalar, y es la llave ya registrada en la verificación de desarrolladores):

1. Play Console → la app → **Prueba y lanzamiento → Configuración → Integridad de la app → Firma de apps**.
2. Elegir **Usar otra clave de firma de apps → Exportar y subir una clave desde un almacén de claves Java**.
3. Descargar `pepk.jar` y la clave pública de cifrado, y en la carpeta de la llave correr:
   ```
   java -jar pepk.jar --keystore=vibedeck-signing.p12 --alias=vibedeck --output=ismavibe-play-key.zip --include-cert --rsa-aes-encryption --encryption-key-path=encryption_public_key.pem
   ```
   Pide la contraseña de la llave (la nueva). Subir `ismavibe-play-key.zip`.
4. La **clave de carga** es la misma llave: el AAB que sale de GitHub Actions ya viene firmado con ella.

## Prueba cerrada (requisito de las cuentas personales nuevas)

1. Crear un Grupo de Google, por ejemplo `ismavibe-testers@googlegroups.com`, y agregar a los testers (cada uno con su cuenta de Gmail).
2. Play Console → **Prueba cerrada → Crear pista** → testers: ese grupo.
3. Subir el AAB (`IsmaVibe-Play-vX.aab`, del artefacto **IsmaVibe-play-aab** de la compilación).
4. Compartir el enlace de participación. Cada tester acepta, instala desde Play y deja la app instalada.
5. Requisito: **al menos 12 testers inscritos durante 14 días seguidos** (mejor 15, por si alguno se sale). Después se pide el acceso a producción respondiendo el cuestionario de la prueba.
