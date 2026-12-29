/* IsmaVibe · Google Play edition: a welcome note the first time the app opens.
   It says what this edition does (Sonos speakers with TIDAL) and that the
   project, free and open source, covers much more. Shown once per device
   (localStorage "vdWelcome"); the other editions never show it.
   Costs nothing: a few lines of HTML, drawn once. */
(function () {
  if (document.documentElement.dataset.edition !== "play") return;
  let seen = false;
  try { seen = localStorage.getItem("vdWelcome") === "1"; } catch (e) {}
  if (seen) return;

  const T = {
    es: {
      title: "Bienvenido a Isma<b>Vibe</b> 🎧",
      body: "Esta edición funciona con tus parlantes <b>Sonos</b> y con <b>TIDAL</b>.",
      more: "IsmaVibe es un proyecto libre y de código abierto que abarca mucho más. Conoce el proyecto completo en <b>github.com/latchdrift/IsmaVibe</b>",
      ok: "Entendido"
    },
    en: {
      title: "Welcome to Isma<b>Vibe</b> 🎧",
      body: "This edition works with your <b>Sonos</b> speakers and <b>TIDAL</b>.",
      more: "IsmaVibe is a free and open-source project that covers much more. Discover the full project at <b>github.com/latchdrift/IsmaVibe</b>",
      ok: "Got it"
    }
  };

  function show() {
    const t = T[window.VDLANG === "en" ? "en" : "es"];
    const css = document.createElement("style");
    css.textContent =
      "#vdwel{position:fixed;inset:0;z-index:60;display:flex;align-items:center;justify-content:center;padding:18px;background:rgba(0,0,0,.78)}" +
      "#vdwel .wb{width:min(460px,100%);background:#15131b;border:1px solid rgba(255,255,255,.12);border-radius:20px;padding:24px 24px 20px;" +
      "box-shadow:0 20px 60px rgba(0,0,0,.6);color:#e9e7ef;font:15px/1.5 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;text-align:center}" +
      "#vdwel h2{margin:0 0 12px;font-size:23px}" +
      "#vdwel h2 b{background:linear-gradient(90deg,var(--acc,#b46cff),var(--acc2,#ff5ea8));-webkit-background-clip:text;background-clip:text;color:transparent}" +
      "#vdwel p{margin:0 0 12px}#vdwel p.m{color:#b8b4c4;font-size:14px;word-break:break-word}#vdwel p.m b{color:#e9e7ef}" +
      "#vdwel button{margin-top:6px;font:inherit;font-weight:700;border:0;border-radius:999px;padding:11px 30px;color:#fff;cursor:pointer;" +
      "background:linear-gradient(90deg,var(--acc,#b46cff),var(--acc2,#ff5ea8))}" +
      "#vdwel button:focus-visible{outline:3px solid #fff;outline-offset:3px}";
    document.head.appendChild(css);
    const box = document.createElement("div");
    box.id = "vdwel";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.innerHTML = '<div class="wb"><h2>' + t.title + '</h2><p>' + t.body + '</p><p class="m">' + t.more +
      '</p><button type="button" id="vdwelok">' + t.ok + '</button></div>';
    document.body.appendChild(box);
    const ok = document.getElementById("vdwelok");
    function close() {
      try { localStorage.setItem("vdWelcome", "1"); } catch (e) {}
      box.remove();
      window.vdBack = prevBack;
    }
    ok.onclick = close;
    // the Back button (phone, TV remote) closes it too
    const prevBack = window.vdBack;
    window.vdBack = function () { close(); return true; };
    setTimeout(() => ok.focus(), 50);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", show); else show();
})();
