/* IsmaVibe · visualizador en bits
   ---------------------------------------------------------------
   LED bars in pixel squares around the center record, like the old
   Winamp spectrum: they jump with each beat of the song and leave a
   small cap that falls slowly.

   IsmaVibe doesn't receive the sound itself (it plays on the Sonos or in
   the TIDAL / YouTube Music app), so the bars follow the song's tempo
   (BPM) and its position: kick on the beat, hi-hats in between, and a bit
   of chance so each beat looks different. Without a BPM it moves calmly.

   Setting per screen (Setup → Efectos visuales), localStorage "vdViz":
     auto (default): on, except on TVs and in the light effects mode
     on / off
   Cost: one canvas, at most 30 frames per second and ~300 small squares
   per frame; it stops when nothing plays, when the screen is hidden or
   when Modo DJ covers the deck. */
(() => {
  const stage = document.getElementById("stage"), lp = document.getElementById("lp");
  if (!stage || !lp) return;
  const get = k => { try { return localStorage.getItem(k); } catch(e){ return null; } };
  function enabled(){
    const v = get("vdViz") || "auto";
    if (v === "on") return true;
    if (v === "off") return false;
    return !document.documentElement.classList.contains("lite") && get("vdTv") !== "1";
  }

  const cv = document.createElement("canvas");
  cv.id = "viz";
  cv.setAttribute("aria-hidden", "true");
  cv.style.cssText = "position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:0";
  stage.insertBefore(cv, stage.firstChild);
  const ctx = cv.getContext("2d");

  let W = 0, H = 0, dpr = 1, box = null, boxAt = 0, colAt = 0, cols = null;
  let lv = [], pk = [], pkAt = [], last = 0, raf = 0, running = false;

  function size(){
    dpr = Math.min(document.documentElement.classList.contains("lite") ? 1 : 2, window.devicePixelRatio || 1);
    W = stage.clientWidth; H = stage.clientHeight;
    cv.width = Math.max(1, Math.round(W * dpr)); cv.height = Math.max(1, Math.round(H * dpr));
    box = null;
  }
  new ResizeObserver(size).observe(stage);
  size();

  function colors(){
    const cs = getComputedStyle(document.documentElement);
    const rgb = v => (cs.getPropertyValue(v).trim() || "255 255 255").split(/\s+/).map(Number);
    return {a: rgb("--a2"), b: rgb("--a1"), c: rgb("--a3")};
  }
  const mix = (p, q, t) => p.map((v, i) => Math.round(v + (q[i] - v) * t));

  // a fixed "random" number per bar and beat (same on every screen)
  function rnd(i, n){ let x = (i * 374761393 + n * 668265263) | 0; x = (x ^ (x >>> 13)) * 1274126177 | 0; return ((x ^ (x >>> 16)) >>> 0) / 4294967295; }

  function songNow(){
    if (typeof S === "undefined" || !S || !S.title) return null;
    const playing = S.state === "PLAYING";
    let pos = typeof posBase === "number" ? posBase : (S.position || 0);
    if (playing && typeof posAt === "number") pos += (performance.now() - posAt) / 1000;
    const c = (typeof sugg !== "undefined" && sugg && sugg.current) || {};
    return {playing, pos, bpm: Number(c.bpm) || 0};
  }

  function frame(t){
    raf = 0;
    const hidden = document.hidden || !enabled() || (window.VDDJ && VDDJ.isOpen && VDDJ.isOpen());
    const song = hidden ? null : songNow();
    const dt = last ? Math.min(0.1, (t - last) / 1000) : 0.033;
    if (t - last < 31){ schedule(); return; }            // ~30 frames per second
    last = t;
    if (!box || t - boxAt > 500){                         // where the record is (it moves with the styles)
      const s = stage.getBoundingClientRect(), r = lp.getBoundingClientRect();
      box = {x: r.left - s.left + r.width / 2, y: r.top - s.top + r.height / 2, d: Math.min(r.width, r.height)};
      boxAt = t;
    }
    if (!cols || t - colAt > 2000){ cols = colors(); colAt = t; }
    const D = box.d;
    if (!D || D < 60){ clear(); return; }
    const N = Math.max(24, Math.min(48, Math.round(D / 7))), SEG = 5;
    if (lv.length !== N){ lv = new Array(N).fill(0); pk = new Array(N).fill(0); pkAt = new Array(N).fill(0); }

    const on = song && song.playing;
    const bpm = song && song.bpm ? song.bpm : 96, calm = song && song.bpm ? 1 : 0.55;
    const beat = song ? song.pos * bpm / 60 : 0, n = Math.floor(beat), ph = beat - n;
    const kick = Math.exp(-ph * 5.5), hat = Math.exp(-((beat * 2) % 1) * 8);
    let alive = false;
    for (let i = 0; i < N; i++){
      const f = Math.min(i, N - i) / (N / 2);            // 0 at the top (highs) … 1 at the bottom (bass)
      let target = 0;
      if (on){
        const bass = kick * (0.35 + 0.65 * f) * (0.55 + 0.45 * rnd(i, n));
        const high = hat * (1 - f) * 0.6 * rnd(i + 97, Math.floor(beat * 2));
        const sway = 0.12 + 0.1 * Math.sin(t / 900 + i * 0.7);
        target = Math.min(1, (bass + high + sway) * calm);
      }
      lv[i] = target > lv[i] ? target : Math.max(0, lv[i] - dt * 2.4);   // fast up, slow down
      if (lv[i] >= pk[i]){ pk[i] = lv[i]; pkAt[i] = t; }
      else if (t - pkAt[i] > 350) pk[i] = Math.max(0, pk[i] - dt * 0.9); // the cap waits, then falls
      if (lv[i] > 0.01 || pk[i] > 0.01) alive = true;
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const px = Math.max(3, Math.round(D * 0.032)), step = px + Math.max(2, Math.round(px * 0.5));
    const r0 = D / 2 + px * 0.6;
    for (let i = 0; i < N; i++){
      const a = -Math.PI / 2 + i * 2 * Math.PI / N, ca = Math.cos(a), sa = Math.sin(a);
      const lit = Math.round(lv[i] * SEG), cap = Math.min(SEG - 1, Math.round(pk[i] * SEG));
      for (let s = 0; s < SEG; s++){
        const r = r0 + s * step, x = Math.round(box.x + ca * r - px / 2), y = Math.round(box.y + sa * r - px / 2);
        let c, al;
        if (s < lit){ c = mix(cols.a, cols.b, s / (SEG - 1)); al = 0.9; }
        else if (s === cap && pk[i] > 0.05){ c = cols.c; al = 0.85; }
        else if (on){ c = cols.c; al = 0.06; }
        else continue;
        ctx.fillStyle = `rgba(${c[0]},${c[1]},${c[2]},${al})`;
        ctx.fillRect(x, y, px, px);
      }
    }
    if (on || alive) schedule(); else { running = false; }
  }
  function clear(){ ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, cv.width, cv.height); running = false; }
  function schedule(){ if (!raf) raf = requestAnimationFrame(frame); running = true; }

  // wake up when something plays (cheap check twice a second)
  setInterval(() => {
    if (!enabled()){ if (running){ cancelAnimationFrame(raf); raf = 0; clear(); } return; }
    if (!running && !document.hidden && typeof S !== "undefined" && S && S.state === "PLAYING") schedule();
  }, 500);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) schedule(); });
  window.VDViz = {refresh(){ box = null; cols = null; schedule(); }};
})();
