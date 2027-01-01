/* IsmaVibe · modo fiesta y cola nueva
   ---------------------------------------------------------------
   🎉 Modo fiesta: a QR code on this screen. Guests on the same Wi‑Fi scan
   it, open /fiesta on their phone and ask for songs (they go to the end of
   the queue). When someone asks, this deck shows who and what.
   Cola nueva (Sonos): a button in the queue panel to start IsmaVibe's own
   queue now (only the song playing stays). The server also does it by
   itself when a deck opens after a while (see Engine.deck_seen). */
(() => {
  const $ = s => document.querySelector(s);
  const EN = window.VDLANG === "en";
  const T = EN ? {
    btn: "Party mode: guests ask for songs with a QR code", title: "🎉 Party mode",
    intro: "Your guests scan a QR code with their phone and ask for songs, without installing anything. They need to be on the same Wi‑Fi. Their songs go to the end of the queue and the Auto-DJ keeps filling the rest.",
    open: "Start the party", close: "End the party", done: "Done",
    scan: "Scan it with the phone's camera", asked: n => n === 1 ? "1 song asked for" : `${n} songs asked for`,
    nowifi: "This device isn't on a Wi‑Fi network: guests won't be able to open it.",
    toast: (who, t) => `🎉 ${who ? who + " asked for" : "A guest asked for"}: ${t}`,
    fresh: "New", freshT: "Start a new queue: only the song playing stays", sure: "Sure?",
    freshed: "New queue: only the song playing stays", err: "It didn't work: "
  } : {
    btn: "Modo fiesta: los invitados piden canciones con un código QR", title: "🎉 Modo fiesta",
    intro: "Tus invitados escanean un código QR con su celular y piden canciones, sin instalar nada. Tienen que estar en el mismo Wi‑Fi. Sus canciones van al final de la cola y el Auto-DJ sigue llenando el resto.",
    open: "Abrir la fiesta", close: "Cerrar la fiesta", done: "Listo",
    scan: "Escanéalo con la cámara del celular", asked: n => n === 1 ? "1 canción pedida" : `${n} canciones pedidas`,
    nowifi: "Este equipo no está en una red Wi‑Fi: los invitados no podrán abrirlo.",
    toast: (who, t) => `🎉 ${who ? who + " pidió" : "Un invitado pidió"}: ${t}`,
    fresh: "Nueva", freshT: "Empezar una cola nueva: solo queda la que suena", sure: "¿Seguro?",
    freshed: "Cola nueva: solo queda la que suena", err: "No funcionó: "
  };
  const esc = s => String(s || "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

  const css = document.createElement("style");
  css.textContent = `
#partybtn.on{color:#fff;background:rgb(var(--a1) / .28);box-shadow:0 0 0 1px rgb(var(--a1) / .6)}
#party{position:fixed;inset:0;z-index:14;display:none;align-items:center;justify-content:center;background:rgba(0,0,0,.78);padding:16px}
#party.on{display:flex}
#party .pb{width:min(460px,100%);max-height:100%;overflow:auto;background:rgba(16,16,22,.98);border:1px solid var(--line);
  border-radius:var(--r);padding:20px;text-align:center}
#party h2{margin:0 0 10px;font-size:20px}
#party p{color:var(--mut);line-height:1.5;margin:0 0 14px;font-size:15px}
#party .qr{display:block;margin:4px auto 10px;width:min(64vmin,320px);aspect-ratio:1;border-radius:14px;background:#fff;image-rendering:pixelated}
#party .url{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;color:var(--txt);word-break:break-all;user-select:all;-webkit-user-select:all}
#party .cnt{color:var(--mut);font-size:14px;margin:8px 0 14px}
#party .warn{color:#ffb020}
#party .row{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
#party .row button{font-weight:700;border-radius:999px;padding:11px 20px;background:rgba(255,255,255,.08)}
#party .row button.go{color:#fff;background:linear-gradient(90deg,var(--acc),var(--acc2))}
#qfresh{width:auto!important;padding:0 12px;border-radius:12px;font-size:14px;font-weight:700}
#qfresh.sure{color:#fff;background:rgb(var(--a1) / .5)}`;
  document.head.appendChild(css);

  // the 🎉 button, next to the favorites
  const btn = document.createElement("button");
  btn.className = "ib"; btn.id = "partybtn"; btn.title = T.btn; btn.setAttribute("aria-label", T.btn);
  btn.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 14v.01M14 20h.01M17 20h4v-3" stroke-linecap="round"/><rect x="5.6" y="5.6" width="1.8" height="1.8" fill="currentColor" stroke="none"/><rect x="16.6" y="5.6" width="1.8" height="1.8" fill="currentColor" stroke="none"/><rect x="5.6" y="16.6" width="1.8" height="1.8" fill="currentColor" stroke="none"/></svg>';
  const fav = $("#favbtn");
  if (fav) fav.after(btn); else ($("#tools") || document.body).appendChild(btn);

  const ov = document.createElement("div");
  ov.id = "party"; ov.setAttribute("role", "dialog"); ov.setAttribute("aria-label", T.title);
  ov.innerHTML = '<div class="pb"></div>';
  document.body.appendChild(ov);

  let P = {on: false, n: 0}, lastN = null, from = null;
  async function load(){ try { P = await api("/api/party"); } catch(e){} draw(); }
  function draw(){
    btn.classList.toggle("on", !!P.on);
    if (!ov.classList.contains("on")) return;
    const b = ov.querySelector(".pb");
    if (!P.on){
      b.innerHTML = `<h2>${T.title}</h2><p>${T.intro}</p><div class="row"><button class="go" id="pgo">${T.open}</button><button id="pdone">${T.done}</button></div>`;
    } else {
      const local = /\/\/(127\.|localhost)/.test(P.url || "");
      b.innerHTML = `<h2>${T.title}</h2>
        <img class="qr" alt="QR" src="/api/party/qr.svg?u=${encodeURIComponent(P.url || "")}">
        <p style="margin:0 0 4px">${T.scan}</p><div class="url">${esc(P.url)}</div>
        ${local ? `<p class="warn" style="margin-top:10px">${T.nowifi}</p>` : ""}
        <div class="cnt">${T.asked(P.n || 0)}</div>
        <div class="row"><button id="pend">${T.close}</button><button class="go" id="pdone">${T.done}</button></div>`;
    }
    const g = $("#pgo"), e = $("#pend"), d = $("#pdone");
    if (g) g.onclick = () => set(true);
    if (e) e.onclick = () => set(false);
    if (d){ d.onclick = close; if (typeof kbMode !== "undefined" && kbMode) d.focus(); }
  }
  async function set(on){
    try { P = await api("/api/party", {on}); } catch(e){ toast(T.err + e.message); }
    draw();
  }
  async function open(){ from = document.activeElement; ov.classList.add("on"); draw(); await load(); }
  function close(){ ov.classList.remove("on"); if (from && from.focus) from.focus(); }
  btn.onclick = open;
  ov.onclick = e => { if (e.target === ov) close(); };
  const back = window.vdBack;
  window.vdBack = () => { if (ov.classList.contains("on")){ close(); return true; } return back ? back() : false; };

  // called by the deck after every /api/state
  function state(s){
    const p = s && s.party;
    if (!p) return;
    const was = P.on;
    P = Object.assign({}, P, {on: p.on, n: p.n, last: p.last});
    if (lastN !== null && p.n > lastN && p.last) toast(T.toast(p.last.name, `${p.last.title} · ${p.last.artist}`), 5200);
    lastN = p.n;
    if (was !== p.on || ov.classList.contains("on")){
      if (p.on && !P.url) load(); else draw();
    }
    freshBtn();
  }

  // the queue panel: "Nueva" starts IsmaVibe's own queue (Sonos only)
  const qf = document.createElement("button");
  qf.id = "qfresh"; qf.title = T.freshT; qf.textContent = T.fresh;
  const qref = $("#qref");
  if (qref) qref.before(qf);
  function freshBtn(){ qf.hidden = typeof MODE === "undefined" || MODE !== "sonos"; }
  qf.onclick = async () => {
    if (!qf.classList.contains("sure")){
      qf.classList.add("sure"); qf.textContent = T.sure;
      clearTimeout(qf._t); qf._t = setTimeout(() => { qf.classList.remove("sure"); qf.textContent = T.fresh; }, 3500);
      return;
    }
    clearTimeout(qf._t); qf.classList.remove("sure"); qf.textContent = T.fresh;
    try {
      await api("/api/queue", {action: "fresh"});
      toast(T.freshed);
      if (typeof renderQueue === "function") renderQueue();
      if (typeof loadSugg === "function") loadSugg(true);
    } catch(e){ toast(T.err + e.message); }
  };
  freshBtn();

  window.VDFiesta = {state, open, close, isOpen: () => ov.classList.contains("on"), el: ov};
  load();
})();
