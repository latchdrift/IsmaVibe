/* IsmaVibe: "About" at the end of the quick guide — technical thanks to every
   piece IsmaVibe stands on, and why it was built. Plain text, drawn once per
   language; costs nothing until the guide is opened. */
(function () {
  const A = {
 "es": {
  "title": "Acerca de",
  "thanks": "Gracias a…",
  "intro": "Para que suene una canción y aparezcan las siguientes, muchas piezas tienen que trabajar juntas. Estas son:",
  "groups": [
   [
    "Los que hacen sonar la música",
    [
     "<b><a href=\"https://www.sonos.com\" target=\"_blank\" rel=\"noopener\">Sonos</a> y la librería libre <a href=\"https://github.com/SoCo/SoCo\" target=\"_blank\" rel=\"noopener\">SoCo</a></b>, por dejar que un programa casero encuentre los parlantes en tu Wi-Fi, lea qué suena y arme la cola como si fuera la app oficial.",
     "<b><a href=\"https://developer.tidal.com\" target=\"_blank\" rel=\"noopener\">TIDAL</a> y su API para desarrolladores</b>, por el catálogo, las portadas y la «radio» de cada canción, de donde salen las sugerencias.",
     "<b><a href=\"https://github.com/pear-devs/pear-desktop\" target=\"_blank\" rel=\"noopener\">Pear Desktop</a></b>, la app libre de YouTube Music que hizo la comunidad, con la API local que deja leer la canción y editar la cola, y <b><a href=\"https://github.com/sigma67/ytmusicapi\" target=\"_blank\" rel=\"noopener\">ytmusicapi</a></b>, por el catálogo y la «radio» de YouTube Music. Entre las dos abrieron la puerta que YouTube Music nunca abrió.",
     "<b>Android y su API de sesiones de medios</b>, la misma que usan los relojes y los carros, por dejar que IsmaVibe maneje la app de TIDAL o de YouTube Music de tu celular como un control remoto. La idea salió de dos proyectos abiertos: <a href=\"https://invent.kde.org/network/kdeconnect-android\" target=\"_blank\" rel=\"noopener\">KDE Connect</a> y el <a href=\"https://github.com/googlesamples/android-media-controller\" target=\"_blank\" rel=\"noopener\">Media Controller Test</a> de Google."
    ]
   ],
   [
    "Los que le dan sentido a cada canción",
    [
     "<b><a href=\"https://getsongbpm.com\" target=\"_blank\" rel=\"noopener\">GetSongBPM</a> y <a href=\"https://www.deezer.com\" target=\"_blank\" rel=\"noopener\">Deezer</a></b>, por el BPM y la tonalidad. Con esos datos y la <b>rueda de Camelot</b>, la misma que usan los DJ para mezclar en armonía, IsmaVibe decide si una canción mantiene, sube o baja la energía.",
     "<b><a href=\"https://www.last.fm\" target=\"_blank\" rel=\"noopener\">Last.fm</a></b>, por las canciones parecidas cuando el catálogo no alcanza.",
     "<b><a href=\"https://musicbrainz.org\" target=\"_blank\" rel=\"noopener\">MusicBrainz</a> y Deezer</b>, por los géneros que hacen la comunidad y los melómanos.",
     "<b><a href=\"https://lrclib.net\" target=\"_blank\" rel=\"noopener\">LRCLIB</a></b>, la base de letras libre y abierta.",
     "<b><a href=\"https://www.wikidata.org\" target=\"_blank\" rel=\"noopener\">Wikidata</a> y <a href=\"https://www.wikipedia.org\" target=\"_blank\" rel=\"noopener\">Wikipedia</a></b>, por los integrantes, el país y la historia de cada artista. Gracias a ellas, <i>Explorar un país</i> puede recorrer la música de cualquier rincón del mundo."
    ]
   ],
   [
    "Los que lo hacen funcionar en cualquier pantalla",
    [
     "<b><a href=\"https://www.python.org\" target=\"_blank\" rel=\"noopener\">Python</a></b>, el corazón de IsmaVibe, y <b><a href=\"https://chaquo.com/chaquopy/\" target=\"_blank\" rel=\"noopener\">Chaquopy</a></b>, que lo lleva completo adentro de una app de Android.",
     "<b>Kotlin y el WebView de Android</b>, por la app de TV, tablet y celular que encuentra tu PC sola en la red.",
     "<b>Windows y su captura de audio por proceso</b>, que manda a la TV solo el sonido de Pear, nada más, y su mezclador, que deja manejar el volumen de Pear desde la consola.",
     "<b><a href=\"https://github.com/features/actions\" target=\"_blank\" rel=\"noopener\">GitHub Actions</a></b>, que compila y firma cada versión en la nube, y <b><a href=\"https://github.com/ImranR98/Obtainium\" target=\"_blank\" rel=\"noopener\">Obtainium</a></b>, que se la lleva a todos sin tiendas de por medio.",
     "<b><a href=\"https://huggingface.co/hexgrad/Kokoro-82M\" target=\"_blank\" rel=\"noopener\">Kokoro</a></b> y <b><a href=\"https://github.com/thewh1teagle/kokoro-onnx\" target=\"_blank\" rel=\"noopener\">kokoro-onnx</a></b>, la voz libre que le da vida al narrador, y <b><a href=\"https://github.com/k2-fsa/sherpa-onnx\" target=\"_blank\" rel=\"noopener\">sherpa-onnx</a></b> y <b><a href=\"https://github.com/espeak-ng/espeak-ng\" target=\"_blank\" rel=\"noopener\">eSpeak NG</a></b>, que la hacen hablar también desde el celular y la tablet.",
     "<b><a href=\"https://ollama.com\" target=\"_blank\" rel=\"noopener\">Ollama</a></b>, <b><a href=\"https://ai.google.dev/gemma\" target=\"_blank\" rel=\"noopener\">Gemma</a></b> y <b><a href=\"https://ai.google.dev/gemini-api\" target=\"_blank\" rel=\"noopener\">Gemini</a></b>, las IA que le escriben al locutor lo que dice, como en una radio en vivo.",
     "<b><a href=\"https://www.goatcounter.com\" target=\"_blank\" rel=\"noopener\">GoatCounter</a></b>, por contar usuarios activos sin recoger un solo dato personal.",
     "<b><a href=\"https://www.nayuki.io/page/qr-code-generator-library\" target=\"_blank\" rel=\"noopener\">QR Code generator de Project Nayuki</a></b>, que dibuja el código QR del modo fiesta."
    ]
   ],
   [
    "Los que le pusieron alma",
    [
     "<b><a href=\"https://github.com/SERRAFON\" target=\"_blank\" rel=\"noopener\">SERRAFON</a></b>, que me mostró Pear Desktop (por él IsmaVibe también suena con YouTube Music), diseñó y programó <i>Estilos y Colores</i> y prueba cada versión antes que nadie.",
     "<b>Marrón</b>, tester y fuente de ideas. Suya es la de elegir la música por continente y por región.",
     "<b>Mi familia</b>, que lo escuchó, lo criticó y le dio ideas: un DJ que viaja por el mundo, y una mano de zombi que tuvo que dejar de parecer un fantasma de Pac-Man.",
     "El <b>DJ en pixeles</b>, sus 210 banderas, sus paisajes y su cementerio: todo dibujado a mano, punto por punto, sin copiar a nadie."
    ]
   ]
  ],
  "why": "Por qué lo hice",
  "note": "<p>Siempre fui un DJ en silencio. De esos que en una reunión están pendientes de la siguiente canción, que leen el ambiente y saben cuándo subirle y cuándo dejar que la música respire, aunque nunca hayan tenido una cabina.</p>\n<p>IsmaVibe nació de eso: de querer que la música de mi casa sonara como si alguien la estuviera cuidando. Que una canción llevara a la otra sin cortar la vibra, y que cualquiera, desde una tablet o un celular, pudiera sumarse.</p>\n<p>Lo construí en mis noches y fines de semana, con mi familia como primer público. Mis hijos le pusieron ideas. Uno quiso que el DJ viajara por el mundo y otro se rió de una mano de zombi que parecía un fantasma de Pac-Man, hasta que quedó bien. Mis amigos lo probaron canción por canción. Por eso IsmaVibe tiene un poco de cada uno de ellos.</p>\n<p>Es gratis y lo seguirá siendo. No es un producto: es mi forma de agradecerle a la música todo lo que me ha dado. Si alguna vez una canción que te sugirió te hizo cerrar los ojos o sacar a bailar a alguien, ya valió la pena.</p>\n<p>Gracias por dejarlo sonar en tu casa.</p>",
  "sign": "— <b>Isma</b> · <i>latchdrift</i> · Bogotá · <a href=\"https://github.com/latchdrift/IsmaVibe\" target=\"_blank\" rel=\"noopener\">github.com/latchdrift/IsmaVibe</a> · software libre (GPL)"
 },
 "en": {
  "title": "About",
  "thanks": "Thanks to…",
  "intro": "For a song to play and the next ones to show up, many pieces have to work together. These are them:",
  "groups": [
   [
    "The ones that make the music play",
    [
     "<b><a href=\"https://www.sonos.com\" target=\"_blank\" rel=\"noopener\">Sonos</a> and the free <a href=\"https://github.com/SoCo/SoCo\" target=\"_blank\" rel=\"noopener\">SoCo</a> library</b>, for letting a home-made program find the speakers on your Wi-Fi, read what's playing and build the queue as if it were the official app.",
     "<b><a href=\"https://developer.tidal.com\" target=\"_blank\" rel=\"noopener\">TIDAL</a> and its developer API</b>, for the catalog, the covers and each song's \"radio\", where the suggestions come from.",
     "<b><a href=\"https://github.com/pear-devs/pear-desktop\" target=\"_blank\" rel=\"noopener\">Pear Desktop</a></b>, the free YouTube Music app the community built, with the local API that lets other apps read the song and edit the queue, and <b><a href=\"https://github.com/sigma67/ytmusicapi\" target=\"_blank\" rel=\"noopener\">ytmusicapi</a></b>, for YouTube Music's catalog and \"radio\". Together they opened the door YouTube Music never did.",
     "<b>Android's media-session API</b>, the one watches and cars use, for letting IsmaVibe drive the TIDAL or YouTube Music app on your phone like a remote. The idea came from two open projects: <a href=\"https://invent.kde.org/network/kdeconnect-android\" target=\"_blank\" rel=\"noopener\">KDE Connect</a> and Google's <a href=\"https://github.com/googlesamples/android-media-controller\" target=\"_blank\" rel=\"noopener\">Media Controller Test</a>."
    ]
   ],
   [
    "The ones that give each song meaning",
    [
     "<b><a href=\"https://getsongbpm.com\" target=\"_blank\" rel=\"noopener\">GetSongBPM</a> and <a href=\"https://www.deezer.com\" target=\"_blank\" rel=\"noopener\">Deezer</a></b>, for BPM and key. With them and the <b>Camelot wheel</b>, the one DJs use to mix in harmony, IsmaVibe decides whether a song keeps, raises or lowers the energy.",
     "<b><a href=\"https://www.last.fm\" target=\"_blank\" rel=\"noopener\">Last.fm</a></b>, for similar songs when the catalog falls short.",
     "<b><a href=\"https://musicbrainz.org\" target=\"_blank\" rel=\"noopener\">MusicBrainz</a> and Deezer</b>, for the genres made by the community and music lovers.",
     "<b><a href=\"https://lrclib.net\" target=\"_blank\" rel=\"noopener\">LRCLIB</a></b>, the free and open lyrics database.",
     "<b><a href=\"https://www.wikidata.org\" target=\"_blank\" rel=\"noopener\">Wikidata</a> and <a href=\"https://www.wikipedia.org\" target=\"_blank\" rel=\"noopener\">Wikipedia</a></b>, for each artist's members, country and story. Thanks to them, <i>Explore a country</i> can travel through the music of any corner of the world."
    ]
   ],
   [
    "The ones that make it work on any screen",
    [
     "<b><a href=\"https://www.python.org\" target=\"_blank\" rel=\"noopener\">Python</a></b>, the heart of IsmaVibe, and <b><a href=\"https://chaquo.com/chaquopy/\" target=\"_blank\" rel=\"noopener\">Chaquopy</a></b>, which carries all of it inside an Android app.",
     "<b>Kotlin and Android's WebView</b>, for the TV, tablet and phone app that finds your PC on the network by itself.",
     "<b>Windows and its per-process audio capture</b>, which sends only Pear's sound to the TV and nothing else, and its mixer, which lets the deck set Pear's volume.",
     "<b><a href=\"https://github.com/features/actions\" target=\"_blank\" rel=\"noopener\">GitHub Actions</a></b>, which builds and signs every version in the cloud, and <b><a href=\"https://github.com/ImranR98/Obtainium\" target=\"_blank\" rel=\"noopener\">Obtainium</a></b>, which delivers it to everyone without app stores.",
     "<b><a href=\"https://huggingface.co/hexgrad/Kokoro-82M\" target=\"_blank\" rel=\"noopener\">Kokoro</a></b> and <b><a href=\"https://github.com/thewh1teagle/kokoro-onnx\" target=\"_blank\" rel=\"noopener\">kokoro-onnx</a></b>, the free voice that brings the narrator to life, and <b><a href=\"https://github.com/k2-fsa/sherpa-onnx\" target=\"_blank\" rel=\"noopener\">sherpa-onnx</a></b> and <b><a href=\"https://github.com/espeak-ng/espeak-ng\" target=\"_blank\" rel=\"noopener\">eSpeak NG</a></b>, which make it speak from phones and tablets too.",
     "<b><a href=\"https://ollama.com\" target=\"_blank\" rel=\"noopener\">Ollama</a></b>, <b><a href=\"https://ai.google.dev/gemma\" target=\"_blank\" rel=\"noopener\">Gemma</a></b> and <b><a href=\"https://ai.google.dev/gemini-api\" target=\"_blank\" rel=\"noopener\">Gemini</a></b>, the AIs that write the host's lines, like live radio.",
     "<b><a href=\"https://www.goatcounter.com\" target=\"_blank\" rel=\"noopener\">GoatCounter</a></b>, for counting active users without collecting a single piece of personal data.",
     "<b><a href=\"https://www.nayuki.io/page/qr-code-generator-library\" target=\"_blank\" rel=\"noopener\">Project Nayuki's QR Code generator</a></b>, which draws the party mode's QR code."
    ]
   ],
   [
    "The ones who gave it a soul",
    [
     "<b><a href=\"https://github.com/SERRAFON\" target=\"_blank\" rel=\"noopener\">SERRAFON</a></b>, who first pointed me to Pear Desktop (IsmaVibe plays YouTube Music too because of him), designed and built <i>Styles and Colors</i>, and tests every version before anyone else.",
     "<b>Marrón</b>, tester and source of ideas. Picking the music by continent and region is his.",
     "<b>My family</b>, who listened to it, criticized it and gave it ideas: a DJ who travels the world, and a zombie hand that had to stop looking like a Pac-Man ghost.",
     "The <b>pixel DJ</b>, his 210 flags, his landscapes and his graveyard: all drawn by hand, dot by dot, copied from no one."
    ]
   ]
  ],
  "why": "Why I built it",
  "note": "<p>I've always been a DJ in silence. The kind of person who, at a gathering, is already thinking about the next song: reading the room, knowing when to turn it up and when to let the music breathe, without ever having had a booth.</p>\n<p>IsmaVibe was born from that: wanting the music at home to sound like someone was taking care of it. One song leading into the next without breaking the vibe, and anyone, from a tablet or a phone, able to join in.</p>\n<p>I built it on nights and weekends, with my family as its first audience. My kids pitched in: one wanted the DJ to travel the world, and another laughed at a zombie hand that looked like a Pac-Man ghost, until we got it right. My friends tested it song by song. That's why IsmaVibe carries a little of each of them.</p>\n<p>It's free and it will stay free. It isn't a product: it's my way of thanking music for everything it has given me. If a song it suggested ever made you close your eyes or pull someone up to dance, it was worth it.</p>\n<p>Thanks for letting it play in your home.</p>",
  "sign": "— <b>Isma</b> · <i>latchdrift</i> · Bogotá · <a href=\"https://github.com/latchdrift/IsmaVibe\" target=\"_blank\" rel=\"noopener\">github.com/latchdrift/IsmaVibe</a> · free software (GPL)"
 }
};
  // the Google Play edition is Sonos + TIDAL only: leave out the parts it doesn't have
  const PLAY = document.documentElement.dataset.edition === "play";
  const NOT_PLAY = /pear-desktop|kdeconnect|Windows|lrclib/;
  const SERRA = {
    es: "<b><a href=\"https://github.com/SERRAFON\" target=\"_blank\" rel=\"noopener\">SERRAFON</a></b>, que diseñó y programó <i>Estilos y Colores</i> y prueba cada versión antes que nadie.",
    en: "<b><a href=\"https://github.com/SERRAFON\" target=\"_blank\" rel=\"noopener\">SERRAFON</a></b>, who designed and built <i>Styles and Colors</i> and tests every version before anyone else."
  };
  function items(list, lang) {
    if (!PLAY) return list;
    return list.filter(x => !NOT_PLAY.test(x))
      .map(x => x.indexOf("github.com/SERRAFON") >= 0 ? SERRA[lang] : x)
      .map(x => x.replace(/,? (y|and) <b><a href="https:\/\/github.com\/ImranR98\/Obtainium"[\s\S]*$/, "."));
  }
  // Testers fundadores: the first people who tested IsmaVibe for Google Play
  let fans = [];
  function fanGroup(lang) {
    if (!fans.length) return "";
    const e = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;"}[c]));
    const title = lang === "en" ? "Founding testers" : "Testers fundadores";
    const intro = lang === "en" ? "The first ones who tested IsmaVibe for Google Play. Their names stay here forever, and when their favorite song plays, the narrator dedicates it to them."
                                : "Los primeros que probaron IsmaVibe para Google Play. Sus nombres quedan aquí para siempre, y cuando suena su canción favorita el narrador se la dedica.";
    return '<details class="ab-g" open><summary>🏅 ' + title + '</summary><p class="ab-fi">' + intro + '</p><ul class="ab-fans">' +
      fans.map(f => '<li><b>' + (f.link ? '<a href="' + e(f.link) + '" target="_blank" rel="noopener">' + e(f.name) + '</a>' : e(f.name)) + '</b>' +
        (f.song ? ' · <i>' + e(f.song) + '</i>' + (f.artist ? ' (' + e(f.artist) + ')' : '') : '') + '</li>').join("") + '</ul></details>';
  }
  function render() {
    const box = document.getElementById("about");
    if (!box) return;
    const lang = window.VDLANG === "en" ? "en" : "es";
    const d = A[lang];
    box.innerHTML = '<h4>' + d.title + '</h4><p class="ab-in"><b>' + d.thanks + '</b> ' + d.intro + '</p>' +
      d.groups.map((g, i) => '<details class="ab-g"' + (i === 0 ? ' open' : '') + '><summary>' + g[0] + '</summary><ul>' +
        items(g[1], lang).map(x => '<li>' + x + '</li>').join("") + '</ul></details>').join("") + fanGroup(lang) +
      '<h4>' + d.why + '</h4><div class="ab-note">' + d.note + '<p class="ab-sign">' + d.sign + '</p></div>' +
      '<p class="ab-id" id="abid"></p>';
    // the anonymous number this install is counted by, to tell your own devices apart on the counter
    fetch("/api/health").then(r => r.json()).then(h => {
      const el = document.getElementById("abid");
      if (!el || !h.install) return;
      el.textContent = (window.VDLANG === "en" ? "This install's anonymous number (active-user count): "
                                               : "Número anónimo de esta instalación (conteo de usuarios activos): ") +
        h.install + " · " + (h.mode || "") + " " + (h.version || "");
    }).catch(() => {});
  }
  const css = document.createElement("style");
  css.textContent = "#about{margin-top:14px;font-size:13px;line-height:1.45}" +
    "#about .ab-in{margin:0 0 8px;color:var(--mut)}#about .ab-in b{color:#fff}" +
    "#about details{border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:8px 12px;margin:0 0 8px;background:rgba(255,255,255,.02)}" +
    "#about summary{cursor:pointer;font-weight:700}#about ul{margin:8px 0 2px;padding-left:18px}#about li{margin:0 0 6px}" +
    "#about a{color:inherit;text-decoration:underline;text-decoration-color:rgba(255,255,255,.35)}" +
    "#about .ab-fi{margin:8px 0 4px;color:var(--mut)}#about .ab-fans li{margin:0 0 3px}" +
    "#about .ab-note p{margin:0 0 9px}#about .ab-sign{color:var(--mut)}" +
    "#about .ab-id{margin:10px 0 0;font-size:11.5px;color:var(--mut);font-family:ui-monospace,Menlo,Consolas,monospace;word-break:break-all;user-select:all}";
  document.head.appendChild(css);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", render); else render();
  fetch("/api/testers").then(r => r.json()).then(t => {
    fans = (t && t.testers) || [];
    if (fans.length) render();
  }).catch(() => {});
})();
