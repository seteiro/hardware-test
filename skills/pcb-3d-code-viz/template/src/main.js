// Data-driven entry point for pcb-3d-code-viz (works via HTTP and single-file file:// offline.html).
import * as T from 'three';
import { createDirector } from './director.js';
import { createAudio } from './audio.js';
import { loadOptionalGLB } from './glb_loader.js';
import { createPCB, coordinates, autoExplode } from './pcb_scene.js';
import { createCodePlanes } from './code_planes.js';

const $ = (id) => document.getElementById(id);
const record = new URLSearchParams(location.search).get('record') === '1';
const fmt = (n) => Number(n).toLocaleString('en-US');
const ts = (t) => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');

async function loadJSON(url, optional = false) {
  const bundled = window.__PCB3D_OFFLINE_DATA__;
  if (bundled) {
    if (url in bundled) return bundled[url];
    if (optional) return null;
  }
  try {
    const res = await fetch(url);
    if (!res.ok) {
      if (optional) return null;
      throw new Error(url + ' HTTP ' + res.status);
    }
    return await res.json();
  } catch (err) {
    if (optional) return null;
    throw err;
  }
}

async function boot() {
  const timeline = await loadJSON('./data/build_timeline.json', false);
  const meta = timeline.meta || {};
  const pcb = await loadJSON(meta.pcb_file || './data/pcb_geometry.json', false);
  const subData = meta.subagents_file === false ? null : await loadJSON(meta.subagents_file || './data/subagents_stream.json', true);
  const forensics = meta.forensics_file ? await loadJSON(meta.forensics_file, true) : (window.__PCB3D_OFFLINE_DATA__?.['./data/forensics.json'] || null);
  const duration = timeline.duration_s || 48;
  const chapters = timeline.chapters || [];
  const mech = meta.mech_glb ? await loadOptionalGLB(meta.mech_glb).catch(() => null) : null;

  // Populate optional brand & price capsule metadata from timeline.meta
  if (meta.title) document.title = meta.title;
  if (meta.brand_title) $('brandTitle').textContent = meta.brand_title;
  if (meta.brand_badge) { $('brandBadge').textContent = meta.brand_badge; $('brandBadge').hidden = false; }
  if (meta.brand_subtitle) $('brandSubtitle').textContent = meta.brand_subtitle;
  if (meta.footer_tag) $('footerTag').textContent = meta.footer_tag;
  if (meta.meta_pill || meta.price_label) {
    $('costRow').hidden = false;
    if (meta.meta_pill) { $('metaPill').textContent = meta.meta_pill; $('metaPill').hidden = false; }
    if (meta.price_label) { $('pricePill').textContent = meta.price_label; $('pricePill').hidden = false; }
  }
  $('drc').textContent = meta.drc_text ?? String(pcb.stats?.drc_violations ?? 0);

  const renderer = new T.WebGLRenderer({
    canvas: $('stage'), alpha: true, antialias: true,
    preserveDrawingBuffer: record, powerPreference: 'high-performance',
  });
  renderer.setClearColor(0, 0);
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;

  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(34, 1, 0.08, 250);
  const director = createDirector(scene, renderer, camera, duration);
  const geo = coordinates(pcb);
  const board = createPCB(scene, pcb, geo, forensics, duration);
  const planes = createCodePlanes(scene, pcb.stackup, geo, subData?.subagents || [], meta);
  const audio = createAudio(meta.bgm_path || null, duration);

  if (mech) {
    scene.add(mech);
    $('mech').hidden = false;
  }

  const modes = { code: true, mech: !!mech, director: true, audio: false };
  let t = 0, playing = !record, manual = null, explode = 0, current = -1, line = 0, live = {}, dirty = true;
  let controlsVisible = !record, hudVisible = true;

  const links = chapters.map((ch, i) => {
    const b = document.createElement('button');
    b.innerHTML = '<span>0' + (i + 1) + '</span>' + (ch.short_label || ch.id);
    b.addEventListener('click', () => seek(ch.t0, playing));
    document.querySelector('nav').append(b);
    if (i > 0) {
      const tick = document.createElement('i');
      tick.style.left = (ch.t0 * 100 / duration) + '%';
      $('markers').append(tick);
    }
    return b;
  });

  $('seek').max = duration;
  $('duration').textContent = ts(duration);

  function syncVisibility() {
    $('hud').hidden = !hudVisible;
    $('controls').hidden = !controlsVisible;
    dirty = true;
  }

  function syncButtons() {
    $('playIcon').setAttribute('d', playing ? 'M6 4h4v16H6zM14 4h4v16h-4z' : 'M7 4 20 12 7 20Z');
    for (const k in modes) if ($(k)) $(k).setAttribute('aria-pressed', String(modes[k]));
  }

  function updateHUD(idx) {
    const ch = chapters[idx] || chapters[0];
    if (current !== idx && ch) {
      current = idx;
      $('chapter').innerHTML = '<b>0' + (idx + 1) + '</b>' + (ch.title || ch.id);
      $('subtitle').textContent = ch.subtitle || '';
      if (ch.rev) { $('rev').textContent = ch.rev; $('rev').hidden = false; } else $('rev').hidden = true;
      links.forEach((b, i) => i === idx ? b.setAttribute('aria-current', 'step') : b.removeAttribute('aria-current'));
    }
    for (const [k, v] of Object.entries(live)) {
      const s = fmt(v);
      if ($(k) && $(k).textContent !== s) $(k).textContent = s;
    }
    $('seek').value = t;
    $('spread').value = explode;
    $('clock').textContent = ts(t);
    $('timecode').textContent = ts(t) + ' / ' + ts(duration);
    $('progress').style.setProperty('--p', (100 * t / duration) + '%');

    // Optional bold kinetic alert banner per chapter
    const b = ch?.banner;
    const alertEl = $('alert');
    if (b && t >= (b.t0 ?? ch.t0) && t <= (b.t1 ?? ch.t1)) {
      alertEl.hidden = false;
      alertEl.dataset.level = b.level || 'error';
      alertEl.querySelector('strong').textContent = b.title || '';
      alertEl.querySelector('.alert-detail').textContent = b.subtitle || '';
    } else {
      alertEl.hidden = true;
    }
  }

  function draw() {
    let idx = 0;
    for (let i = chapters.length - 1; i >= 0; i--) {
      if (chapters[i].t0 <= t) { idx = i; break; }
    }
    explode = manual ?? autoExplode(t, duration);
    director.update(t, explode, modes.director, hudVisible && controlsVisible);
    const state = board(t, explode);
    live = state.live;
    if (mech) mech.visible = modes.mech && t >= duration * 0.82;
    line = planes(chapters[idx] || {}, idx, t, explode, modes.code, camera);
    updateHUD(idx);
    audio.update(t, playing, idx + '/' + line);
    renderer.render(scene, camera);
    dirty = false;
  }

  function resize() {
    const w = innerWidth, h = innerHeight;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    dirty = true;
  }

  function seek(sec, run = false) {
    t = T.MathUtils.clamp(Number(sec), 0, duration);
    manual = null;
    playing = run && t < duration;
    syncButtons();
    draw();
    last = performance.now();
  }

  function play() {
    if (!playing && t >= duration) { seek(0, true); return; }
    playing = !playing;
    last = performance.now();
    syncButtons();
    dirty = true;
  }

  async function toggle(id) {
    if (id === 'audio') {
      try { modes.audio = await audio.enable(!modes.audio); } catch { modes.audio = false; }
    } else {
      modes[id] = !modes[id];
    }
    syncButtons();
    dirty = true;
  }

  director.orbit.addEventListener('start', () => { modes.director = false; syncButtons(); });
  director.orbit.addEventListener('change', () => { dirty = true; });
  $('play').onclick = play;
  $('seek').oninput = (ev) => seek(+ev.target.value, playing);
  $('spread').oninput = (ev) => { manual = +ev.target.value; dirty = true; };
  $('auto').onclick = () => { manual = null; dirty = true; };
  $('hide').onclick = () => { controlsVisible = !controlsVisible; syncVisibility(); };
  for (const id in modes) if ($(id)) $(id).onclick = () => toggle(id);

  window.addEventListener('keydown', (ev) => {
    if (ev.ctrlKey || ev.altKey || ev.metaKey || ev.repeat) return;
    const k = ev.key.toLowerCase();
    const map = { c: 'code', m: 'mech', a: 'audio', d: 'director' };
    if (map[k]) toggle(map[k]);
    else if (k === 'h') $('hide').click();
    else if (k === ' ') { ev.preventDefault(); play(); }
    else if (/^[1-6]$/.test(k) && links[Number(k) - 1]) links[Number(k) - 1].click();
  });
  window.addEventListener('resize', resize);

  let last = performance.now();
  function loop(now) {
    if (playing) {
      t = Math.min(duration, t + Math.max(0, now - last) / 1000);
      if (t >= duration) { playing = false; syncButtons(); dirty = true; }
    }
    last = now;
    if (playing || dirty) draw();
    requestAnimationFrame(loop);
  }

  function getStats() {
    let invalidMatrices = 0;
    scene.updateMatrixWorld(true);
    scene.traverse((o) => {
      if (!o.matrixWorld.elements.every(Number.isFinite)) invalidMatrices++;
    });
    return {
      layers: pcb.stackup.length,
      traces: pcb.segments.length,
      vias: pcb.vias.length,
      parts: pcb.footprints.length,
      time: t,
      duration,
      chapter: current + 1,
      line: line + 1,
      invalidMatrices,
    };
  }

  syncVisibility();
  syncButtons();
  resize();
  draw();
  $('loading').hidden = true;

  window.__novaViz = {
    setTime: (sec) => seek(sec),
    getDuration: () => duration,
    setHudVisible: (v) => { hudVisible = !!v; syncVisibility(); draw(); },
    setMode: (m) => {
      if (m === 'pause') { playing = false; syncButtons(); }
      else if (m === 'play') { playing = true; syncButtons(); }
      else if (m === 'record') { controlsVisible = false; playing = false; modes.director = true; manual = null; syncVisibility(); }
      draw();
    },
    getStats,
  };
  requestAnimationFrame(loop);
}

boot().catch((err) => {
  $('loading').textContent = 'Could not start visualizer: ' + err.message;
  console.error(err);
});
