// Free Clipping Tool (tabishapps.com/tools/clipping-tool/). Everything runs in this tab: the browser's own video
// player decodes the file (so multi-GB files work), a canvas draws each 9:16 frame, MediaRecorder writes the MP4.
// Nothing is uploaded. Rules ported from Tabish's clip pipeline (make3.py / fx3.py / qa.py).

const $ = (s) => document.querySelector(s);
const W = 1080, H = 1920, FPS = 30;
const PLATS = { yt: "YouTube Shorts", tt: "TikTok", ig: "Instagram Reels" };
const OFFSET = { yt: 0, tt: 0.2, ig: -0.2 }; // each upload a slightly different file (as make3 does)
const ACCENT = "#ffe14d";
const BIN = 0.25; // analysis bin, seconds
const MAXGAIN = 45; // dB: very quiet game recordings (-55 LUFS) still reach -14
const VAGUE = [/\bwatch what\b/, /\bwait for\b/, /\bwhat happens\b/, /\bwhat happened\b/, /\bwatch this\b/,
  /\bwon'?t believe\b/, /\bcheck (this|it) out\b/, /\bgameplay\b/, /\bwait till\b/, /\bwait until\b/,
  /\btop \d+\b/, /\bcompilation\b/, /\binsane\b/, /\bbest moments\b/];

const S = {
  name: "clip", dur: 0, vw: 0, vh: 0, len: 15, start: 0, end: 15, crop: 0.5, auto: false,
  bins: null, sugs: [], audioOK: false, gainDb: 0, playing: false, sound: false,
  hooks: { yt: ["", ""], tt: ["", ""], ig: ["", ""] }, sameHook: true, tab: "yt",
};
window.__ct = S; // for testing in the console

const mk = (tag, props = {}) => Object.assign(document.createElement(tag), props);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const fmt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}.${Math.floor((t % 1) * 10)}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const store = (k, v) => { try { v === undefined ? (v = localStorage.getItem("ct_" + k)) : localStorage.setItem("ct_" + k, v); } catch (e) {} return v; };

function seek(v, t) {
  return new Promise((res) => {
    const done = () => { v.removeEventListener("seeked", done); res(); };
    v.addEventListener("seeked", done);
    v.currentTime = t;
  });
}

function newVideo() {
  const v = mk("video", { playsInline: true, preload: "auto", crossOrigin: "anonymous" });
  v.style.cssText = "position:fixed;left:-9999px;width:2px;height:2px";
  document.body.append(v);
  return v;
}

// ---------- support check ----------
function pickMime() {
  if (!window.MediaRecorder) return "";
  const list = ["video/mp4;codecs=avc1.640028,mp4a.40.2", "video/mp4;codecs=avc1.4d0028,mp4a.40.2",
    "video/mp4;codecs=avc1.42E01F,mp4a.40.2", "video/mp4;codecs=avc1,mp4a.40.2", "video/mp4",
    "video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];
  return list.find((m) => MediaRecorder.isTypeSupported(m)) || "";
}
const MIME = pickMime();
// local testing only: on localhost with ?save=1 the finished files are also sent to the local dev server
const TEST_SAVE = /^(localhost|127\.0\.0\.1)$/.test(location.hostname) && new URLSearchParams(location.search).has("save");
const EXT = MIME.startsWith("video/mp4") ? "mp4" : "webm";

// ---------- videos ----------
const pv = newVideo(); // preview
const tv = newVideo(); // thumbnails
const av = newVideo(); // analysis (fast pass)
const ev = newVideo(); // export
pv.muted = true; tv.muted = true;
let AC = null, evGain = null, evDest = null, evCeil = null, avAnalyser = null;

async function loadSource(src, name) {
  S.name = (name || "clip").replace(/\.[^.]+$/, "").replace(/[^\w-]+/g, "-").slice(0, 40) || "clip";
  for (const v of [pv, tv, av, ev]) v.src = src;
  await new Promise((res, rej) => {
    pv.onloadedmetadata = res;
    pv.onerror = () => rej(new Error("This browser can't open that file. Try an MP4 (H.264) file."));
  });
  S.dur = pv.duration; S.vw = pv.videoWidth; S.vh = pv.videoHeight;
  S.bins = null; S.sugs = []; S.gainDb = 0; S.peak = null;
  $("#find").textContent = "Find the best moments";
  $("#out").hidden = true; $("#out").innerHTML = "";
  S.len = Math.min(+$("#len").value, Math.max(5, Math.floor(S.dur)));
  setRange(Math.min(2, Math.max(0, S.dur - S.len)), null);
  $("#drop").hidden = true; $("#work").hidden = false;
  $("#info").innerHTML = `<b>${esc(name || "video")}</b> · ${fmt(S.dur)} · ${S.vw}×${S.vh}` +
    (S.vh > S.vw ? " · already vertical" : "");
  $("#sugs").innerHTML = "";
  drawStrip();
  await thumbs();
  $("#find").disabled = false;
  $("#find").focus();
  previewFrame();
}

function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]); }

// ---------- thumbnail strip + graph ----------
const strip = $("#strip"), graph = $("#graph");
let thumbCanvas = null;

async function thumbs() {
  const w = strip.clientWidth, dpr = devicePixelRatio || 1;
  thumbCanvas = mk("canvas", { width: Math.round(w * dpr), height: Math.round(72 * dpr) });
  const c = thumbCanvas.getContext("2d");
  const tw = 72 * dpr * (S.vw / S.vh), n = Math.ceil(thumbCanvas.width / tw);
  for (let i = 0; i < n; i++) {
    const t = clamp(((i + 0.5) / n) * S.dur, 0, S.dur - 0.05);
    await seek(tv, t);
    c.drawImage(tv, i * tw, 0, tw, thumbCanvas.height);
    if (i % 4 === 3) drawStrip();
  }
  drawStrip();
}

function drawStrip() {
  const dpr = devicePixelRatio || 1, w = strip.clientWidth;
  for (const cv of [strip, graph]) { cv.width = Math.round(w * dpr); cv.height = Math.round(cv.clientHeight * dpr); }
  const c = strip.getContext("2d");
  c.fillStyle = "#1a1a1d"; c.fillRect(0, 0, strip.width, strip.height);
  if (thumbCanvas) c.drawImage(thumbCanvas, 0, 0, strip.width, strip.height);
  const x = (t) => (t / S.dur) * strip.width;
  // dim outside the selection
  c.fillStyle = "rgba(0,0,0,.62)";
  c.fillRect(0, 0, x(S.start), strip.height);
  c.fillRect(x(S.end), 0, strip.width - x(S.end), strip.height);
  c.strokeStyle = ACCENT; c.lineWidth = 3 * dpr;
  c.strokeRect(x(S.start), 1.5 * dpr, x(S.end) - x(S.start), strip.height - 3 * dpr);
  c.fillStyle = ACCENT;
  for (const t of [S.start, S.end]) c.fillRect(x(t) - 4 * dpr, 0, 8 * dpr, strip.height);
  // graph: motion (white) and loudness (yellow), suggestions (numbered)
  const g = graph.getContext("2d");
  g.clearRect(0, 0, graph.width, graph.height);
  if (S.bins) {
    const { mot, rms } = S.bins, n = mot.length, mx = pct(mot, 0.98) || 1;
    const plot = (arr, max, col) => {
      g.beginPath();
      for (let i = 0; i < n; i++) {
        const px = (i / n) * graph.width, py = graph.height - clamp(arr[i] / max, 0, 1) * (graph.height - 4 * dpr);
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      g.strokeStyle = col; g.lineWidth = 1.5 * dpr; g.stroke();
    };
    plot(mot, mx, "rgba(255,255,255,.75)");
    if (S.audioOK) plot(S.bins.loud, 1, "rgba(255,225,77,.85)");
    S.sugs.forEach((s, i) => {
      g.fillStyle = "rgba(47,69,255,.35)";
      g.fillRect(x(s.start), 0, x(s.end) - x(s.start), graph.height);
      g.fillStyle = "#fff"; g.font = `700 ${12 * dpr}px system-ui`; g.fillText(String(i + 1), x(s.start) + 4 * dpr, 14 * dpr);
    });
  }
  g.fillStyle = ACCENT;
  g.fillRect(x(S.start), 0, 2 * dpr, graph.height); g.fillRect(x(S.end) - 2 * dpr, 0, 2 * dpr, graph.height);
}

function pct(arr, p) { const a = Array.from(arr).sort((x, y) => x - y); return a[Math.floor(p * (a.length - 1))]; }

// drag on the strip: grab a handle to change length, or click/drag the middle to move the window
let drag = null;
function stripPointer(e) {
  if (!S.dur) return;
  const r = strip.getBoundingClientRect(), t = clamp(((e.clientX - r.left) / r.width) * S.dur, 0, S.dur);
  const near = (a) => Math.abs(((a - t) / S.dur) * r.width) < 12;
  if (e.type === "pointerdown") {
    strip.setPointerCapture(e.pointerId);
    drag = near(S.start) ? "s" : near(S.end) ? "e" : "m";
    if (drag === "m") drag = { off: t >= S.start && t <= S.end ? t - S.start : S.len / 2 };
  }
  if (!drag) return;
  if (drag === "s") setRange(clamp(t, Math.max(0, S.end - 60), S.end - 3), S.end);
  else if (drag === "e") setRange(S.start, clamp(t, S.start + 3, Math.min(S.dur, S.start + 60)));
  else setRange(clamp(t - drag.off, 0, Math.max(0, S.dur - S.len)), null);
  if (e.type === "pointerup") { drag = null; previewFrame(); }
}
for (const ev2 of ["pointerdown", "pointermove", "pointerup"]) strip.addEventListener(ev2, stripPointer);

function setRange(start, end) {
  const tail = Math.max(0, S.dur - 0.3); // the very last frames of many files decode as black
  S.start = Math.min(start, Math.max(0, tail - 3));
  S.end = Math.min(tail, end == null ? S.start + S.len : end);
  S.len = S.end - S.start;
  const L = S.len;
  $("#selinfo").innerHTML = `${fmt(S.start)} → ${fmt(S.end)} · <b>${L.toFixed(1)} s</b>` +
    (L < 12 ? ' <span class="warn">under 12 s</span>' : L > 35 ? ' <span class="warn">over 35 s</span>' : L > 25 ? ' <span class="soft">over 25 s: shorter usually keeps more viewers</span>' : "");
  drawStrip();
}

// ---------- find moments (fast pass: motion, brightness, loudness) ----------
async function analyse() {
  const btn = $("#find"); btn.disabled = true;
  if (!AC) AC = new (window.AudioContext || window.webkitAudioContext)();
  await AC.resume();
  if (!avAnalyser) {
    const src = AC.createMediaElementSource(av);
    avAnalyser = AC.createAnalyser(); avAnalyser.fftSize = 2048;
    const mute = AC.createGain(); mute.gain.value = 0;
    src.connect(avAnalyser); avAnalyser.connect(mute); mute.connect(AC.destination);
  }
  const n = Math.ceil(S.dur / BIN);
  const acc = { mot: new Float32Array(n), luma: new Float32Array(n), cx: new Float32Array(n), rms: new Float32Array(n), cnt: new Float32Array(n), mcnt: new Float32Array(n) };
  const cw = 96, ch = Math.max(16, Math.round(96 * S.vh / S.vw));
  const small = mk("canvas", { width: cw, height: ch }), sc = small.getContext("2d", { willReadFrequently: true });
  let prev = null;
  const buf = new Float32Array(avAnalyser.fftSize);
  const RATE = 8;
  await seek(av, 0);
  av.muted = false; av.volume = 1; av.playbackRate = RATE;
  const bar = $("#findbar"); bar.hidden = false;
  await new Promise((resolve) => {
    let stuck = 0, last = -1, prevT = -1;
    // sampled on a timer, not requestVideoFrameCallback: frame callbacks stop in covered windows
    const onFrame = () => {
      if (av.ended) return;
      const t = av.currentTime;
      if (t === prevT) { setTimeout(onFrame, 15); return; }
      prevT = t;
      const i = Math.min(n - 1, Math.floor(t / BIN));
      sc.drawImage(av, 0, 0, cw, ch);
      const d = sc.getImageData(0, 0, cw, ch).data;
      const lum = new Float32Array(cw * ch);
      let sum = 0;
      for (let p = 0, q = 0; p < d.length; p += 4, q++) { lum[q] = 0.299 * d[p] + 0.587 * d[p + 1] + 0.114 * d[p + 2]; sum += lum[q]; }
      acc.luma[i] += sum / lum.length; acc.cnt[i]++;
      if (prev) {
        let m = 0, wx = 0;
        for (let q = 0; q < lum.length; q++) { const df = Math.abs(lum[q] - prev[q]); m += df; wx += df * (q % cw); }
        acc.mot[i] += m / lum.length; acc.cx[i] += m ? wx / m / cw : 0.5; acc.mcnt[i]++;
      }
      prev = lum;
      avAnalyser.getFloatTimeDomainData(buf);
      let r = 0; for (const s of buf) r += s * s;
      acc.rms[i] = Math.max(acc.rms[i], Math.sqrt(r / buf.length));
      bar.style.setProperty("--p", (t / S.dur * 100).toFixed(1) + "%");
      if (!av.ended) setTimeout(onFrame, 15);
    };
    setTimeout(onFrame, 50);
    av.onended = resolve;
    const watchdog = setInterval(() => { // stalled or tab hidden too long: finish with what we have
      if (av.currentTime === last) { if (++stuck > 20) { clearInterval(watchdog); av.pause(); resolve(); } } else stuck = 0;
      last = av.currentTime;
      if (av.ended) clearInterval(watchdog);
    }, 500);
    av.play().catch(() => { av.muted = true; av.play().catch(resolve); });
  });
  av.pause(); av.playbackRate = 1; bar.hidden = true;
  // fill empty bins with the previous value (leading empty bins take the first measured value, not 0 = "dark")
  const mot = new Float32Array(n), luma = new Float32Array(n), cx = new Float32Array(n), rms = acc.rms;
  const first = (cnt, sum, def) => { for (let i = 0; i < n; i++) if (cnt[i]) return sum[i] / cnt[i]; return def; };
  const l0 = first(acc.cnt, acc.luma, 0), m0 = first(acc.mcnt, acc.mot, 0), c0 = first(acc.mcnt, acc.cx, 0.5);
  for (let i = 0; i < n; i++) {
    luma[i] = acc.cnt[i] ? acc.luma[i] / acc.cnt[i] : (i ? luma[i - 1] : l0);
    mot[i] = acc.mcnt[i] ? acc.mot[i] / acc.mcnt[i] : (i ? mot[i - 1] : m0);
    cx[i] = acc.mcnt[i] ? acc.cx[i] / acc.mcnt[i] : (i ? cx[i - 1] : c0);
  }
  S.audioOK = pct(rms, 0.9) > 1e-4;
  // loudness 0..1 on a dB scale, and its jump over the previous 2 s (hits, shots, crashes)
  const db = Array.from(rms, (r) => 20 * Math.log10(r + 1e-6));
  const lo = pct(db, 0.1), hi = pct(db, 0.99);
  const loud = new Float32Array(n), jump = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    loud[i] = clamp((db[i] - lo) / (hi - lo || 1), 0, 1);
    let mn = 1; for (let k = Math.max(0, i - 8); k < i; k++) mn = Math.min(mn, loud[k]);
    jump[i] = Math.max(0, loud[i] - mn);
  }
  // smooth the action centre for the auto crop (2 s window)
  const cxs = new Float32Array(n);
  for (let i = 0; i < n; i++) { let s = 0, c = 0; for (let k = Math.max(0, i - 4); k <= Math.min(n - 1, i + 4); k++) { s += cx[k]; c++; } cxs[i] = s / c; }
  S.bins = { mot, luma, cx: cxs, rms, loud, jump };
  suggest();
  btn.disabled = false; btn.textContent = "Find moments again";
}

function suggest() {
  const { mot, luma, jump } = S.bins, n = mot.length, mx = pct(mot, 0.95) || 1;
  const score = Array.from(mot, (m, i) => luma[i] < 20 ? -1 : 0.6 * clamp(m / mx, 0, 1.3) + (S.audioOK ? 0.4 * jump[i] : 0));
  const L = Math.min(n, Math.max(1, Math.round(S.len / BIN))), cands = [];
  for (let s = 0; s + L <= n; s += 2) {
    if (luma[s] < 20 || luma[s + 1] < 20) continue; // never open on a dark frame
    if (luma[s + L - 1] < 20 || luma[Math.max(s, s + L - 2)] < 20) continue; // or end on one (fade-outs, black tails)
    let sum = 0, best = -9, bi = s;
    for (let i = s; i < s + L; i++) { sum += score[i]; if (score[i] > best) { best = score[i]; bi = i; } }
    cands.push({ s, score: sum / L + 0.5 * best, peak: bi });
  }
  cands.sort((a, b) => b.score - a.score);
  const picked = [];
  for (const c of cands) {
    if (picked.every((p) => Math.abs(p.s - c.s) >= L)) picked.push(c);
    if (picked.length === 5) break;
  }
  // start ~1.5 s before the peak when the window allows it, so the hit lands early
  S.sugs = picked.map((c) => {
    const lum = (t) => S.bins.luma[clamp(Math.floor(t / BIN), 0, S.bins.luma.length - 1)];
    const okAt = (st) => lum(st) >= 20 && lum(st + S.len - 0.3) >= 20 && st + S.len <= S.dur - 0.3;
    let start = clamp(Math.max(c.s, c.peak - 6) * BIN, 0, Math.max(0, S.dur - S.len));
    if (!okAt(start)) start = c.s * BIN; // the shift toward the peak ran into a dark start or end: keep the checked window
    return { start, end: start + S.len, peak: c.peak * BIN, score: c.score };
  });
  const box = $("#sugs"); box.innerHTML = "";
  if (!S.sugs.length) {
    box.textContent = S.dur <= S.len + 0.5 ? "The whole video fits in one clip, so there is nothing to choose: it uses all of it."
      : "No clear moments found. Drag the yellow box on the strip to pick one yourself.";
    drawStrip(); return;
  }
  S.sugs.forEach((s, i) => {
    const b = mk("button", { type: "button", className: "sug" });
    b.innerHTML = `<b>${i + 1}</b> ${fmt(s.start)}`;
    b.onclick = () => { setRange(s.start, s.end); S.peak = s.peak; for (const x of box.children) x.setAttribute("aria-pressed", x === b); previewFrame(); };
    box.append(b);
  });
  box.firstChild.click();
  drawStrip();
}

// ---------- the frame recipe (shared by preview, export and cover) ----------
function cxAt(t) {
  if (!S.bins) return 0.5;
  return S.bins.cx[clamp(Math.floor(t / BIN), 0, S.bins.cx.length - 1)];
}

function fitText(c, text, size, maxW, weight = 800) {
  let s = size;
  c.font = `${weight} ${s}px Bricolage, "Arial Black", system-ui, sans-serif`;
  while (c.measureText(text).width > maxW && s > 24) { s -= 4; c.font = `${weight} ${s}px Bricolage, "Arial Black", system-ui, sans-serif`; }
  return s;
}

function outlined(c, text, x, y, size, fill, alpha = 1) {
  c.save();
  c.globalAlpha = alpha;
  c.lineJoin = "round"; c.miterLimit = 2;
  c.lineWidth = size * 0.2; c.strokeStyle = "#000";
  c.strokeText(text, x, y);
  c.fillStyle = fill; c.fillText(text, x, y);
  c.restore();
}

function opts() {
  const p = S.tab;
  return {
    hook: S.sameHook ? S.hooks.yt : S.hooks[p],
    answer: $("#ans").value.trim(),
    cta: [$("#cta1").value.trim(), $("#cta2").value.trim()].filter(Boolean),
    wm: $("#wm").value.trim(),
  };
}

// rel = seconds since clip start, len = clip length, o = text options
function drawFrame(c, v, srcT, rel, len, o) {
  const vw = v.videoWidth, vh = v.videoHeight;
  c.fillStyle = "#000"; c.fillRect(0, 0, W, H);
  let sx = 0, sy = 0, sw = vw, sh = vh;
  if (vw / vh > W / H) {
    sh = vh; sw = vh * W / H;
    sx = S.auto ? clamp(cxAt(srcT) * vw - sw / 2, 0, vw - sw) : S.crop * (vw - sw);
  } else { sw = vw; sh = vw * H / W; sy = (vh - sh) / 2; }
  if ("filter" in c) c.filter = "saturate(1.12) contrast(1.06)";
  c.drawImage(v, sx, sy, sw, sh, 0, 0, W, H);
  if ("filter" in c) c.filter = "none";
  c.textAlign = "center"; c.textBaseline = "middle";
  const ctaDur = o.cta.length ? Math.min(2.4, len * 0.2) : 0, ctaAt = len - ctaDur;
  // hook: pops in with a bounce at y 260-420, stays until the CTA
  const hk = o.hook.filter((x) => x.trim());
  if (hk.length && rel < ctaAt) {
    const k = rel < 0.12 ? 0.6 + (rel / 0.12) * 0.5 : rel < 0.25 ? 1.1 - ((rel - 0.12) / 0.13) * 0.13 : rel < 0.35 ? 0.97 + ((rel - 0.25) / 0.1) * 0.03 : 1;
    c.save(); c.translate(W / 2, 330); c.scale(k, k);
    const sizes = hk.map((t) => fitText(c, t, 92, 960));
    const s = Math.min(...sizes);
    hk.forEach((t, i) => { fitText(c, t, s, 960); outlined(c, t, 0, (i - (hk.length - 1) / 2) * s * 1.12, s, i === 1 ? ACCENT : "#fff"); });
    c.restore();
  }
  // payoff / answer: slams in at the peak (upper third, never over the centre of the action)
  if (o.answer && rel < ctaAt) {
    // no earlier than 45% in, so a question hook gets a moment to land before its answer
    const at = clamp(S.peak != null ? S.peak - S.start : len * 0.6, len * 0.45, Math.max(len * 0.45, ctaAt - 0.8));
    if (rel >= at) {
      const d = rel - at, k = d < 0.15 ? 1.6 - (d / 0.15) * 0.6 : 1;
      const sh = d < 0.15 ? (Math.random() - 0.5) * 8 : 0;
      c.save(); c.translate(W / 2 + sh, 620 + sh); c.scale(k, k);
      const s = fitText(c, o.answer, 120, 960, 900);
      outlined(c, o.answer, 0, 0, s, "#fff");
      c.restore();
    }
  }
  // CTA: small animated text over the last seconds of gameplay (no separate end card)
  if (ctaDur && rel >= ctaAt) {
    const d = rel - ctaAt, a = clamp(d / 0.25, 0, 1);
    c.save(); c.translate(W / 2, 330 + (1 - a) * 40);
    const s = Math.min(...o.cta.map((t) => fitText(c, t, 84, 960)));
    o.cta.forEach((t, i) => { fitText(c, t, s, 960); outlined(c, t, 0, (i - (o.cta.length - 1) / 2) * s * 1.15, s, i === 1 ? ACCENT : "#fff", a); });
    c.restore();
  }
  if (o.wm) {
    c.textAlign = "left";
    const s = fitText(c, o.wm, 40, 600, 700);
    outlined(c, o.wm, 48, H - 360, s, "#fff", 0.7);
  }
}

// ---------- preview ----------
const prev = $("#prev"), pctx = prev.getContext("2d");
pctx.scale(prev.width / W, prev.height / H);

async function previewFrame() {
  if (!S.dur) return;
  if (!S.playing) { await seek(pv, S.start + 0.4); drawFrame(pctx, pv, pv.currentTime, 0.4, S.len, opts()); }
}

function loop() {
  if (S.playing) {
    if (pv.currentTime >= S.end || pv.currentTime < S.start - 0.5) pv.currentTime = S.start;
    drawFrame(pctx, pv, pv.currentTime, pv.currentTime - S.start, S.len, opts());
  }
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);

async function togglePlay() {
  S.playing = !S.playing;
  $("#play").textContent = S.playing ? "Pause" : "Play";
  if (S.playing) { pv.currentTime = S.start; pv.muted = !S.sound; await pv.play().catch(() => {}); }
  else { pv.pause(); }
}

// crop: drag on the preview
let cdrag = null;
prev.addEventListener("pointerdown", (e) => { cdrag = { x: e.clientX, c: S.crop }; prev.setPointerCapture(e.pointerId); });
prev.addEventListener("pointermove", (e) => {
  if (!cdrag) return;
  S.auto = false; $("#auto").checked = false;
  S.crop = clamp(cdrag.c - (e.clientX - cdrag.x) / prev.clientWidth * 0.6, 0, 1);
  $("#crop").value = S.crop; if (!S.playing) previewFrame();
});
prev.addEventListener("pointerup", () => { cdrag = null; });

// ---------- hook checks (make3.lint_hook) ----------
function lint(hook, answer) {
  const txt = hook.join(" ").toLowerCase(), probs = [], warns = [];
  const bad = VAGUE.filter((r) => r.test(txt)).map((r) => r.source.replace(/\\b/g, ""));
  if (bad.length) probs.push(`Too vague (“${bad.join("”, “")}”). Name the concrete moment instead, e.g. “1 car vs a wall of XP cards”.`);
  if (/\[[^\]]*\]/.test(hook.join(" "))) probs.push("Replace the [brackets] from the template with your own words.");
  if (hook.join(" ").includes("?") && !answer) probs.push("A question hook needs its answer on screen: fill in the payoff text.");
  const words = txt.split(/\s+/).filter(Boolean).length;
  if (words > 10) probs.push(`${words} words: keep the hook to 10 words or fewer.`);
  else if (words > 8) warns.push(`${words} words: 8 or fewer reads faster.`);
  if (!words) warns.push("No hook yet: a 2-line hook on the first frame stops the scroll.");
  return { probs, warns };
}

function showLint() {
  const o = opts();
  const all = S.sameHook ? ["yt"] : ["yt", "tt", "ig"];
  let html = "";
  for (const p of all) {
    const r = lint(S.hooks[p], o.answer);
    const tag = S.sameHook ? "" : `<b>${PLATS[p]}:</b> `;
    html += r.probs.map((x) => `<li class="bad">${tag}${esc(x)}</li>`).join("") + r.warns.map((x) => `<li class="soft">${tag}${esc(x)}</li>`).join("");
  }
  $("#lint").innerHTML = html;
  return !$("#lint .bad");
}

// ---------- loudness (ITU-R BS.1770-4, integrated, gated) ----------
function biquad(x, b, a) {
  const y = new Float32Array(x.length);
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) {
    const v = b[0] * x[i] + b[1] * x1 + b[2] * x2 - a[1] * y1 - a[2] * y2;
    x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v;
  }
  return y;
}

function kWeight(x, fs) {
  // stage 1: high shelf (head effect); stage 2: RLB high-pass. Coefficients for any sample rate (as pyloudnorm).
  let f0 = 1681.974450955533, G = 3.999843853973347, Q = 0.7071752369554196;
  let K = Math.tan(Math.PI * f0 / fs);
  const Vh = Math.pow(10, G / 20), Vb = Math.pow(Vh, 0.4996667741545416), a0 = 1 + K / Q + K * K;
  const b1 = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0];
  const a1 = [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0];
  f0 = 38.13547087602444; Q = 0.5003270373238773; K = Math.tan(Math.PI * f0 / fs);
  const d = 1 + K / Q + K * K;
  const a2 = [1, 2 * (K * K - 1) / d, (1 - K / Q + K * K) / d];
  return biquad(biquad(x, b1, a1), [1, -2, 1], a2);
}

function loudness(ab) {
  const fs = ab.sampleRate, chans = [];
  for (let ch = 0; ch < Math.min(2, ab.numberOfChannels); ch++) chans.push(kWeight(ab.getChannelData(ch), fs));
  const blk = Math.round(0.4 * fs), hop = Math.round(0.1 * fs), z = [];
  for (let s = 0; s + blk <= chans[0].length; s += hop) {
    let e = 0;
    for (const y of chans) { let a = 0; for (let i = s; i < s + blk; i++) a += y[i] * y[i]; e += a / blk; }
    z.push(e);
  }
  const L = (e) => -0.691 + 10 * Math.log10(e + 1e-12);
  let g = z.filter((e) => L(e) > -70);
  const active = z.length ? g.length / z.length : 0; // share of 400 ms blocks with any sound at all
  if (!g.length) return { lufs: -70, peak: -90, silence: 99, active: 0 };
  const rel = L(g.reduce((a, b) => a + b, 0) / g.length) - 10;
  g = g.filter((e) => L(e) > rel);
  const lufs = L(g.reduce((a, b) => a + b, 0) / g.length);
  // sample peak with 4x linear oversampling (close to true peak for game audio)
  let pk = 0;
  for (let ch = 0; ch < ab.numberOfChannels; ch++) {
    const d = ab.getChannelData(ch);
    for (let i = 1; i < d.length; i++) { const a = d[i - 1], b = d[i]; for (let k = 0; k < 4; k++) pk = Math.max(pk, Math.abs(a + (b - a) * k / 4)); }
  }
  // longest silence (below -50 dBFS) in 50 ms windows
  const d0 = ab.getChannelData(0), w = Math.round(0.05 * fs);
  let run = 0, longest = 0;
  for (let s = 0; s + w <= d0.length; s += w) {
    let a = 0; for (let i = s; i < s + w; i++) a += d0[i] * d0[i];
    if (10 * Math.log10(a / w + 1e-12) < -50) { run += 0.05; longest = Math.max(longest, run); } else run = 0;
  }
  return { lufs, peak: 20 * Math.log10(pk + 1e-9), silence: longest, active };
}

// ---------- export ----------
const exp = mk("canvas", { width: W, height: H }), ectx = exp.getContext("2d");
let recStream = null;

function setupExportAudio() {
  if (!AC) AC = new (window.AudioContext || window.webkitAudioContext)();
  if (evGain) return;
  const src = AC.createMediaElementSource(ev);
  evGain = AC.createGain();
  const lim = AC.createDynamicsCompressor(); // brick-wall-ish limiter so the gain never clips
  lim.threshold.value = -4; lim.knee.value = 0; lim.ratio.value = 20; lim.attack.value = 0.002; lim.release.value = 0.08;
  const trim = AC.createGain(); trim.gain.value = 0.89; // ~-1 dB headroom after the limiter
  // safety ceiling: the compressor lets fast hits through after a big boost (peaks reached -0.5 dB in testing),
  // so a soft clipper rounds off anything above ~0.66 and never goes past 0.76 (-2.4 dBFS; AAC adds up to ~1 dB). Linear below.
  const ceil = AC.createWaveShaper();
  const N = 4097, curve = new Float32Array(N), K = 0.66, C = 0.76;
  for (let i = 0; i < N; i++) {
    const x = (i / (N - 1)) * 2 - 1, a = Math.abs(x);
    const y = a <= K ? a : K + (C - K) * Math.tanh((a - K) / (C - K));
    curve[i] = Math.sign(x) * y;
  }
  ceil.curve = curve; ceil.oversample = "4x"; evCeil = ceil;
  evDest = AC.createMediaStreamDestination();
  src.connect(evGain); evGain.connect(lim); lim.connect(trim); trim.connect(ceil); ceil.connect(evDest);
}

// a fresh canvas track for every recording (reusing one across recordings made the video stop early in testing)
function freshStream() {
  if (recStream) recStream.getVideoTracks().forEach((t) => t.stop());
  recStream = new MediaStream([...exp.captureStream(FPS).getVideoTracks(), ...evDest.stream.getAudioTracks()]);
}

// end time (seconds) of the video and audio tracks, read from the MP4 boxes themselves: fragmented MP4
// (moof/traf/tfdt/trun, what Chrome's MediaRecorder writes) and plain MP4 (stts). Returns null for WebM.
async function trackEnds(blob) {
  const dv = new DataView(await blob.arrayBuffer());
  const u32 = (o) => dv.getUint32(o), u64 = (o) => Number(dv.getBigUint64(o));
  const fourcc = (o) => String.fromCharCode(dv.getUint8(o), dv.getUint8(o + 1), dv.getUint8(o + 2), dv.getUint8(o + 3));
  const walk = (off, end, cb) => {
    while (off + 8 <= end) {
      let size = u32(off), hdr = 8;
      const type = fourcc(off + 4);
      if (size === 1) { size = u64(off + 8); hdr = 16; } else if (size === 0) size = end - off;
      if (size < hdr || off + size > end) break;
      cb(type, off + hdr, off + size);
      off += size;
    }
  };
  if (fourcc(4) !== "ftyp") return null;
  const tr = {}, trex = {};
  walk(0, dv.byteLength, (t, s, e) => {
    if (t === "moov") walk(s, e, (t2, s2, e2) => {
      if (t2 === "mvex") walk(s2, e2, (t3, s3) => { if (t3 === "trex") trex[u32(s3 + 4)] = u32(s3 + 12); });
      if (t2 !== "trak") return;
      const k = { type: "", ts: 1, end: 0 }; let id = 0;
      walk(s2, e2, (t3, s3, e3) => {
        if (t3 === "tkhd") id = u32(s3 + (dv.getUint8(s3) ? 20 : 12));
        if (t3 === "mdia") walk(s3, e3, (t4, s4, e4) => {
          if (t4 === "mdhd") k.ts = u32(s4 + (dv.getUint8(s4) ? 20 : 12));
          if (t4 === "hdlr") k.type = fourcc(s4 + 8);
          if (t4 === "minf") walk(s4, e4, (t5, s5, e5) => { if (t5 === "stbl") walk(s5, e5, (t6, s6) => {
            if (t6 === "stts") { let n = u32(s6 + 4), p = s6 + 8, sum = 0; while (n--) { sum += u32(p) * u32(p + 4); p += 8; } k.end = Math.max(k.end, sum); }
          }); });
        });
      });
      tr[id] = k;
    });
    if (t === "moof") walk(s, e, (t2, s2, e2) => {
      if (t2 !== "traf") return;
      let id = 0, def = 0, base = 0, sum = 0;
      walk(s2, e2, (t3, s3) => {
        if (t3 === "tfhd") { const f = u32(s3) & 0xffffff; id = u32(s3 + 4); let p = s3 + 8; if (f & 1) p += 8; if (f & 2) p += 4; if (f & 8) def = u32(p); }
        if (t3 === "tfdt") base = dv.getUint8(s3) ? u64(s3 + 4) : u32(s3 + 4);
        if (t3 === "trun") {
          const f = u32(s3) & 0xffffff; let n = u32(s3 + 4), p = s3 + 8;
          if (f & 1) p += 4; if (f & 4) p += 4;
          const d = def || trex[id] || 0;
          while (n--) { if (f & 0x100) { sum += u32(p); p += 4; } else sum += d; if (f & 0x200) p += 4; if (f & 0x400) p += 4; if (f & 0x800) p += 4; }
        }
      });
      if (tr[id]) tr[id].end = Math.max(tr[id].end, base + sum);
    });
  });
  const out = {};
  for (const k of Object.values(tr)) { if (k.type === "vide") out.video = k.end / k.ts; if (k.type === "soun") out.audio = k.end / k.ts; }
  return out.video ? out : null;
}

function pop() { // short "pop" when the hook appears
  const o = AC.createOscillator(), g = AC.createGain(), t = AC.currentTime;
  o.type = "sine"; o.frequency.setValueAtTime(900, t); o.frequency.exponentialRampToValueAtTime(220, t + 0.09);
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.35, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.12);
  o.connect(g); g.connect(evCeil); o.start(t); o.stop(t + 0.14); // through the ceiling, so pop + loud audio can't clip
}

function frameLuma(v) {
  const c = mk("canvas", { width: 64, height: 36 }).getContext("2d", { willReadFrequently: true });
  c.drawImage(v, 0, 0, 64, 36);
  const d = c.getImageData(0, 0, 64, 36).data;
  let s = 0; for (let i = 0; i < d.length; i += 4) s += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
  return s / (d.length / 4);
}

async function waitVisible(onWait) {
  while (document.hidden) {
    onWait?.();
    await new Promise((r) => document.addEventListener("visibilitychange", r, { once: true }));
  }
}

async function render(p, status, onWait) {
  await waitVisible(onWait); // a background tab records at about 1 frame a second, so never start one there
  const o = opts(); o.hook = S.sameHook ? S.hooks.yt : S.hooks[p];
  let s = clamp(S.start + OFFSET[p], 0, Math.max(0, S.dur - S.len));
  const len = S.len;
  // first frame must be lit (luma >= 20): nudge the start forward
  await seek(ev, s);
  let tries = 0;
  while (frameLuma(ev) < 20 && tries++ < 12 && s + len + 0.25 <= S.dur) { s += 0.25; await seek(ev, s); }
  evGain.gain.value = Math.pow(10, S.gainDb / 20);
  freshStream();
  drawFrame(ectx, ev, s, 0, len, o);
  // make the canvas track pick up this first frame before recording starts, or the recorder opens on a stale
  // frame from the previous clip (seen in testing: frame 0 showed the last clip's CTA)
  const vt = recStream.getVideoTracks()[0];
  for (let k = 0; k < 3; k++) { vt.requestFrame?.(); await new Promise((r) => requestAnimationFrame(r)); drawFrame(ectx, ev, s, 0, len, o); }
  const chunks = [];
  const rec = new MediaRecorder(recStream, { mimeType: MIME, videoBitsPerSecond: 10_000_000, audioBitsPerSecond: 192_000 });
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  const stopped = new Promise((r) => (rec.onstop = r));
  rec.start(1000);
  pop();
  ev.muted = false; ev.volume = 1;
  try { await ev.play(); } catch (e) { // e.g. the browser's autoplay rule: needs a click on the page
    rec.stop(); await stopped;
    return { failed: "The browser didn't let the video play. Click “Make clips” again.", maxGap: 0 };
  }
  // a hidden tab stops drawing while the video keeps playing: pause both and carry on when it is visible again
  const onVis = () => {
    if (document.hidden) { ev.pause(); if (rec.state === "recording") rec.pause(); }
    else { if (rec.state === "paused") rec.resume(); ev.play().catch(() => {}); }
  };
  document.addEventListener("visibilitychange", onVis);
  let lastMedia = s, maxGap = 0;
  await new Promise((resolve) => {
    const tick = () => {
      const now = ev.currentTime, rel = now - s;
      if (!ev.paused || rel >= len) maxGap = Math.max(maxGap, Math.min(now, s + len) - lastMedia);
      lastMedia = now;
      if (rel >= len || ev.ended || now >= ev.duration - 0.06) { ev.pause(); resolve(); return; } // past the last frame the browser shows black
      drawFrame(ectx, ev, now, rel, len, o);
      status((rel / len) * 100);
      setTimeout(tick, 1000 / 60); // a timer, not requestAnimationFrame: rAF drops to 1/s in covered windows
    };
    tick();
  });
  document.removeEventListener("visibilitychange", onVis);
  rec.stop(); await stopped;
  return { blob: new Blob(chunks, { type: MIME.split(";")[0] }), start: s, maxGap };
}

// first guess of the gain from the moment-finding pass (plain RMS, so only a starting point; the file is measured after)
function guessGain() {
  if (!S.bins || !S.audioOK) return S.gainDb || 0;
  const a = Math.floor(S.start / BIN), b = Math.min(S.bins.rms.length, Math.ceil(S.end / BIN));
  let e = 0, n = 0;
  for (let i = a; i < b; i++) { e += S.bins.rms[i] ** 2; n++; }
  if (!n || !e) return 0;
  const est = 10 * Math.log10(e / n) - 3; // per-bin peaks overstate the level a little
  return clamp(-14 - est, -30, MAXGAIN);
}

async function measure(blob) {
  const v = mk("video", { muted: true, preload: "metadata", src: URL.createObjectURL(blob) });
  await new Promise((r) => { v.onloadedmetadata = r; v.onerror = r; });
  let dur = v.duration;
  if (!isFinite(dur)) { v.currentTime = 1e9; await new Promise((r) => (v.ontimeupdate = r)); dur = v.duration; } // webm without duration
  const spec = { w: v.videoWidth, h: v.videoHeight, dur };
  URL.revokeObjectURL(v.src);
  let au = { lufs: NaN, peak: NaN, silence: NaN };
  try { au = loudness(await AC.decodeAudioData(await blob.arrayBuffer())); } catch (e) {}
  return { ...spec, ...au };
}

function qa(m, firstLuma) {
  const rows = [
    ["Size", m.w === W && m.h === H, `${m.w}×${m.h}`],
    ["Format", EXT === "mp4", EXT === "mp4" ? "MP4 (H.264 + AAC)" : "WebM: TikTok and YouTube take it, Instagram may not"],
    m.dur < 12 && S.dur < 12.5 ? ["Length", "warn", `${m.dur.toFixed(1)} s: your whole video is shorter than 12 s, the usual minimum. Fine to post; longer moments usually do better.`]
      : ["Length", m.dur >= 12 && m.dur <= 35, `${m.dur.toFixed(1)} s${m.dur > 25 && m.dur <= 35 ? " (over 25 s)" : ""}`],
    m.noSound ? ["Loudness", "warn", "This video has no sound, so there is nothing to level. Add music or a voiceover in the app when you post."] :
    ["Loudness", Math.abs(m.lufs + 14) <= 1.5 ? true : (m.lufs < -15.5 && S.gainDb >= MAXGAIN - 0.5 ? "warn" : false),
      !isFinite(m.lufs) ? "no audio found" : Math.abs(m.lufs + 14) <= 1.5 ? `${m.lufs.toFixed(1)} LUFS (target −14)`
        : m.lufs < -15.5 && S.gainDb >= MAXGAIN - 0.5 ? `${m.lufs.toFixed(1)} LUFS: the video's own sound is very quiet, so it was boosted as far as is safe (+${MAXGAIN} dB). Fine to post; raise the game volume when you record next time.`
        : `${m.lufs.toFixed(1)} LUFS (target −14)`],
    ["Peak", m.noSound ? true : m.peak <= -1.0, isFinite(m.peak) ? `${m.peak.toFixed(1)} dB (max −1)` : "–"],
    ["No silence", m.noSound ? "warn" : !(m.silence > 0.4), m.noSound ? "the video has no sound" : isFinite(m.silence) ? `longest gap ${m.silence.toFixed(2)} s` : "–"],
    ["First frame", firstLuma >= 20, `brightness ${firstLuma.toFixed(0)} (min 20)`],
  ];
  return rows;
}

async function makeAll() {
  if (!showLint()) { $("#lint").scrollIntoView({ block: "center", behavior: "smooth" }); return; }
  if (S.playing) await togglePlay();
  const plats = Object.keys(PLATS).filter((p) => $("#pl_" + p).checked);
  if (!plats.length) return;
  setupExportAudio();
  await AC.resume();
  S.gainDb = guessGain();
  const out = $("#out"); out.innerHTML = ""; out.hidden = false;
  const btn = $("#make"); btn.disabled = true;
  const note = mk("p", { className: "soft", textContent: "Making your clips in real time. Keep this tab open and in front until it finishes." });
  out.append(note);
  for (const p of plats) {
    const card = mk("div", { className: "res" });
    card.innerHTML = `<h3>${PLATS[p]}</h3><div class="pbar"><i></i></div><div class="body"></div>`;
    out.append(card);
    const bar = card.querySelector(".pbar i"), body = card.querySelector(".body");
    let r, m, firstLuma, lastLuma = 255, attempt = 0;
    while (true) {
      body.textContent = attempt ? (r && r.maxGap > 0.25 ? "Frames were missed (was the tab in the background?). Making it again: keep this tab in front…" : "Fixing the loudness and making it again…") : "Recording…";
      r = await render(p, (pc) => (bar.style.width = pc.toFixed(1) + "%"),
        () => (body.textContent = "Paused: this tab is in the background. Bring it to the front to continue."));
      if (r.failed) { body.textContent = r.failed; note.textContent = ""; btn.disabled = false; return; }
      if (r.maxGap > 0.25 && attempt < 3) { attempt++; continue; }
      await seek(ev, Math.max(r.start, r.start + S.len - 0.2)); lastLuma = frameLuma(ev);
      await seek(ev, r.start); firstLuma = frameLuma(ev);
      body.textContent = "Checking…";
      m = await measure(r.blob);
      const te = await trackEnds(r.blob).catch(() => null);
      m.vend = te ? te.video : m.dur; // WebM: no box check, rely on the drawing-gap check
      if (m.vend < m.dur - 0.6 && attempt < 3) { r.maxGap = 9; attempt++; continue; } // video track ended early: remake
      m.noSound = !isFinite(m.lufs) || m.lufs <= -69 || m.active < 0.2; // the source has no sound (only our hook pop): nothing to level
      if (!m.noSound && Math.abs(m.lufs + 14) > 1.0 && attempt < 3) {
        // the limiter eats part of a big boost, so overshoot a little when raising
        const step = -14 - m.lufs;
        const next = clamp(S.gainDb + step * (step > 0 && attempt ? 1.25 : 1), -30, MAXGAIN);
        if (Math.abs(next - S.gainDb) >= 0.5) { S.gainDb = next; attempt++; continue; } // no point remaking at the same gain
      }
      break;
    }
    bar.style.width = "100%";
    const file = `${S.name}_${p}.${EXT}`;
    const url = URL.createObjectURL(r.blob);
    if (TEST_SAVE) fetch("/_save/" + file, { method: "PUT", body: r.blob }).catch(() => {});
    const rows = qa(m, firstLuma);
    rows.push(["Last frame", lastLuma >= 20 ? true : "warn", lastLuma >= 20 ? `brightness ${lastLuma.toFixed(0)}` : "the clip ends on a dark frame: move the yellow box a little earlier"]);
    const full = m.vend >= m.dur - 0.6;
    rows.splice(3, 0, ["Video to the end", full && r.maxGap <= 0.25, !full ? `video stops at ${m.vend.toFixed(1)} s: keep the tab in front and make it again` : r.maxGap <= 0.25 ? "no missed frames" : `a ${r.maxGap.toFixed(2)} s gap: keep the tab in front and make it again`]);
    body.innerHTML = `<video src="${url}" controls playsinline></video>
      <a class="dl" href="${url}" download="${file}">Download ${file} (${(r.blob.size / 1048576).toFixed(1)} MB)</a>
      <ul class="qa">${rows.map(([k, ok, v]) => `<li class="${ok === "warn" ? "warn" : ok ? "ok" : "bad"}"><b>${k}</b> ${esc(v)}</li>`).join("")}</ul>`;
  }
  // cover image from the peak frame, and the post text
  const peak = S.peak != null && S.peak > S.start && S.peak < S.end ? S.peak : S.start + S.len * 0.5;
  await seek(ev, peak);
  const o = opts();
  drawFrame(ectx, ev, peak, 1, S.len, { ...o, cta: [], answer: "" });
  const cover = await new Promise((r) => exp.toBlob(r, "image/jpeg", 0.9));
  const curl = URL.createObjectURL(cover);
  if (TEST_SAVE) fetch(`/_save/${S.name}_cover.jpg`, { method: "PUT", body: cover }).catch(() => {});
  const extra = mk("div", { className: "res" });
  extra.innerHTML = `<h3>Cover and post text</h3><div class="body"><img src="${curl}" alt="Cover image">
    <a class="dl" href="${curl}" download="${S.name}_cover.jpg">Download cover (JPG)</a>${postText()}</div>`;
  out.append(extra);
  extra.querySelectorAll("button[data-copy]").forEach((b) => (b.onclick = async () => {
    const ta = $("#" + b.dataset.copy);
    let ok = false;
    try { await navigator.clipboard.writeText(ta.value); ok = true; } catch (e) {
      ta.focus(); ta.select(); try { ok = document.execCommand("copy"); } catch (e2) {}
    }
    b.textContent = ok ? "Copied" : "Selected: press Ctrl/Cmd+C";
    setTimeout(() => (b.textContent = "Copy"), 2500);
  }));
  note.textContent = "Done. Upload each file to its own platform (a slightly different file per platform).";
  btn.disabled = false;
}

function postText() {
  const title = $("#title").value.trim(), desc = $("#desc").value.trim(), tags = $("#tags").value.trim();
  const cta = [$("#cta1").value.trim(), $("#cta2").value.trim()].filter(Boolean).join(": ");
  const body = [desc, cta, tags].filter(Boolean).join(" ");
  const yt = (title ? (/#shorts\b/i.test(title) ? title : title + " #shorts") : "");
  const box = (id, label, val) => `<label class="pt"><span>${label} <button type="button" data-copy="${id}">Copy</button></span><textarea id="${id}" rows="${id === "pt_yt" ? 1 : 3}">${esc(val)}</textarea></label>`;
  return box("pt_yt", "YouTube title", yt) + box("pt_body", "Description / caption (YouTube, TikTok, Instagram)", body);
}

// ---------- wiring ----------
function bindHookInputs() {
  const show = () => {
    const h = S.sameHook ? S.hooks.yt : S.hooks[S.tab];
    $("#h1").value = h[0]; $("#h2").value = h[1];
    document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.p === S.tab));
    $(".tabs").hidden = S.sameHook;
  };
  const save = () => { const h = S.sameHook ? S.hooks.yt : S.hooks[S.tab]; h[0] = $("#h1").value; h[1] = $("#h2").value; showLint(); if (!S.playing) previewFrame(); };
  $("#h1").oninput = save; $("#h2").oninput = save;
  $("#same").onchange = () => { S.sameHook = $("#same").checked; if (!S.sameHook) { S.hooks.tt = [...S.hooks.yt]; S.hooks.ig = [...S.hooks.yt]; } S.tab = "yt"; show(); showLint(); };
  document.querySelectorAll(".tabs button").forEach((b) => (b.onclick = () => { S.tab = b.dataset.p; show(); }));
  document.querySelectorAll(".tpl").forEach((b) => (b.onclick = () => { const [a, c] = b.dataset.t.split("|"); $("#h1").value = a; $("#h2").value = c; save(); $("#h1").focus(); }));
  show();
}

function init() {
  const ok = MIME && HTMLVideoElement.prototype.requestVideoFrameCallback && HTMLCanvasElement.prototype.captureStream;
  if (!ok) $("#unsupported").hidden = false;
  if (/Android|iPhone|iPad/i.test(navigator.userAgent)) $("#mobile").hidden = false;
  const drop = $("#drop"), file = $("#file");
  const take = (f) => {
    if (!f) return;
    if (!(f.type.startsWith("video/") || /\.(mp4|mov|m4v|webm|mkv)$/i.test(f.name))) { alert("That doesn't look like a video file. Use an MP4, MOV or WebM."); return; }
    loadSource(URL.createObjectURL(f), f.name).catch((e) => { alert(e.message); $("#work").hidden = true; $("#drop").hidden = false; });
  };
  file.onchange = () => take(file.files[0]);
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); take(e.dataTransfer.files[0]); });
  $("#another").onclick = () => { if (S.playing) togglePlay(); $("#work").hidden = true; $("#drop").hidden = false; $("#out").hidden = true; file.value = ""; };
  $("#find").onclick = analyse;
  $("#len").onchange = () => { S.len = Math.min(+$("#len").value, S.dur); setRange(clamp(S.start, 0, Math.max(0, S.dur - S.len)), null); if (S.bins) suggest(); previewFrame(); };
  $("#play").onclick = togglePlay;
  $("#snd").onclick = () => { S.sound = !S.sound; pv.muted = !S.sound; $("#snd").textContent = S.sound ? "Sound on" : "Sound off"; };
  $("#crop").oninput = () => { S.crop = +$("#crop").value; S.auto = false; $("#auto").checked = false; if (!S.playing) previewFrame(); };
  $("#auto").onchange = () => { S.auto = $("#auto").checked; if (S.auto && !S.bins) $("#autonote").hidden = false; if (!S.playing) previewFrame(); };
  for (const id of ["ans", "cta1", "cta2", "wm", "title", "desc", "tags"]) {
    const el = $("#" + id), saved = ["cta1", "cta2", "wm", "tags"].includes(id) ? store(id) : null;
    if (saved) el.value = saved;
    el.addEventListener("input", () => { if (["cta1", "cta2", "wm", "tags"].includes(id)) store(id, el.value); if (id === "ans") showLint(); if (!S.playing) previewFrame(); });
  }
  bindHookInputs();
  $("#make").onclick = makeAll;
  addEventListener("resize", () => drawStrip());
  // test hook: ?src=/path/on/this/site.mp4 (same site only)
  const q = new URLSearchParams(location.search).get("src");
  if (q && q.startsWith("/") && !q.startsWith("//")) loadSource(q, q.split("/").pop()).catch((e) => alert(e.message));
}

document.fonts?.load('800 80px Bricolage').finally(init) ?? init();
