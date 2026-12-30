// Chapter-synced 5-terminal 3D Multi-Agent Holo-Screens (STANDBY -> LIVE -> LOCKED, zero endless loops).
import * as T from 'three';

const smooth = T.MathUtils.smoothstep, lerp = T.MathUtils.lerp;
const mono = 'Menlo,Consolas,"Liberation Mono",monospace';
const pad = (i, w = 2) => String(i).padStart(w, '0');

function syntaxLine(c, line, x, y, maxX) {
  const tokens = line.match(/#.*$|'[^']*'|"[^"]*"|\d+(?:\.\d+)?|[a-zA-Z_]\w*|\s+|./g) || [];
  for (let i = 0; i < tokens.length; i++) {
    const tk = tokens[i];
    c.fillStyle = tk[0] === '#' ? '#7dbbd2' : (tk[0] === "'" || tk[0] === '"') ? '#ffd284' :
      /^\d/.test(tk) ? '#eb9eff' : /^(assert|def|return|for|if|in|and|or|True|False|None|FAIL|FATAL|ERROR)$/.test(tk) ? '#ff7ba8' :
      tokens[i + 1] === '(' ? '#58ecff' : tokens[i + 1] === '.' ? '#96bcff' : '#d6eefc';
    const w = c.measureText(tk).width;
    if (x + w > maxX) break;
    c.fillText(tk, x, y);
    x += w;
  }
  return x;
}

function makeTerminal(scene, { wPx, hPx, worldW, name, renderOrder }) {
  const canvas = document.createElement('canvas');
  canvas.width = wPx;
  canvas.height = hPx;
  const ctx = canvas.getContext('2d');
  const map = new T.CanvasTexture(canvas);
  map.anisotropy = 8;
  map.minFilter = T.LinearFilter;
  map.magFilter = T.LinearFilter;

  const u = { tex: { value: map }, tint: { value: new T.Color('#4deeff') }, opacity: { value: 1 }, time: { value: 0 } };
  const mat = new T.ShaderMaterial({
    uniforms: u, transparent: true, depthWrite: false, side: T.DoubleSide, forceSinglePass: true,
    vertexShader: `varying vec2 st; void main(){ st=vec2(uv.x,1.-uv.y); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `
      uniform sampler2D tex; uniform vec3 tint; uniform float opacity,time; varying vec2 st;
      void main(){
        vec2 xy=vec2(st.x*${wPx.toFixed(1)}, st.y*${hPx.toFixed(1)});
        vec4 g=texture2D(tex,vec2(st.x,1.-st.y));
        float b=min(min(xy.x,${wPx.toFixed(1)}-xy.x),min(xy.y,${hPx.toFixed(1)}-xy.y));
        float scan=0.012*sin(xy.y*0.7-time*18.0);
        vec3 bg=mix(vec3(.015,.042,.078),vec3(.028,.085,.132),1.-st.x)+scan;
        bg+=tint*0.42*exp(-b*0.22);
        vec3 col=mix(bg,g.rgb,g.a);
        gl_FragColor=vec4(col,opacity*(0.86+0.14*g.a));
      }`,
  });
  const worldH = worldW * (hPx / wPx);
  const mesh = new T.Mesh(new T.PlaneGeometry(worldW, worldH), mat);
  mesh.name = name;
  mesh.renderOrder = renderOrder;
  scene.add(mesh);
  return { canvas, ctx, map, u, mesh, wPx, hPx, worldW, worldH, lastKey: '' };
}

function drawTerminalFrame(term, { badge, file, status, accent, lines, cursor, locked, standbyMsg, t }) {
  const { ctx, wPx: W, hPx: H } = term;
  ctx.clearRect(0, 0, W, H);

  ctx.fillStyle = accent;
  ctx.fillRect(0, 0, W, 5);

  // Badge pill
  ctx.fillStyle = 'rgba(8,22,38,0.88)';
  ctx.fillRect(20, 14, 300, 42);
  ctx.strokeStyle = accent;
  ctx.lineWidth = 2.5;
  ctx.strokeRect(20, 14, 300, 42);
  ctx.font = 'bold 25px ' + mono;
  ctx.fillStyle = accent;
  ctx.fillText(badge, 36, 44);

  // Source filename
  ctx.font = '600 24px ' + mono;
  ctx.fillStyle = '#a4cce3';
  ctx.fillText(file || '', 340, 44, W - 640);

  // Status badge on right
  ctx.textAlign = 'right';
  ctx.font = 'bold 24px ' + mono;
  ctx.fillStyle = accent;
  ctx.fillText(status, W - 24, 44);
  ctx.textAlign = 'left';

  ctx.fillStyle = 'rgba(110,180,210,0.28)';
  ctx.fillRect(0, 68, W, 2);

  if (standbyMsg) {
    ctx.textAlign = 'center';
    ctx.font = '600 28px ' + mono;
    ctx.fillStyle = '#6c95b0';
    ctx.fillText(standbyMsg, W * 0.5, H * 0.56);
    ctx.textAlign = 'left';
    term.map.needsUpdate = true;
    return;
  }

  const rows = 5;
  const rowH = Math.floor((H - 86) / rows);
  const active = Math.min(lines.length - 1, Math.floor(cursor));
  const frac = locked ? 1.0 : (cursor - active);

  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 72, W, H - 80);
  ctx.clip();

  const scrolling = !locked && active >= rows - 1;
  const glide = scrolling ? Math.pow(frac, 1.2) * rowH : 0;
  const base = Math.max(0, active - (rows - 1));
  const start = Math.max(0, base - 1);

  for (let idx = start; idx <= active; idx++) {
    const slot = idx - base;
    const y = 72 + rowH * 0.72 + slot * rowH - glide;
    const isAct = idx === active;
    ctx.globalAlpha = isAct ? 1.0 : T.MathUtils.clamp((y - 72) / (rowH * 1.9), 0.25, 0.9);
    if (isAct) {
      ctx.fillStyle = locked ? 'rgba(255,66,98,0.18)' : 'rgba(62,198,246,0.14)';
      ctx.fillRect(14, y - rowH * 0.58, W - 28, rowH - 8);
      ctx.fillStyle = accent;
      ctx.fillRect(14, y - rowH * 0.58, 6, rowH - 8);
    }
    ctx.font = '600 22px ' + mono;
    ctx.fillStyle = isAct ? accent : '#6c94ae';
    ctx.fillText(pad(idx + 1, 3), 30, y);

    ctx.font = '600 27px ' + mono;
    const raw = lines[idx] || '';
    const shown = isAct && !locked ? raw.slice(0, Math.max(2, Math.ceil(Math.min(1, frac * 1.45) * raw.length))) : raw;
    const endX = syntaxLine(ctx, shown, 96, y, W - 36);
    if (isAct && !locked) {
      ctx.fillStyle = accent;
      ctx.globalAlpha = 0.55 + 0.45 * Math.sin(t * 26);
      ctx.fillRect(Math.min(endX + 4, W - 28), y - 24, 14, 30);
    }
  }
  ctx.restore();
  ctx.globalAlpha = 1;
  term.map.needsUpdate = true;
}

export function createCodePlanes(scene, stackup, geo, subagents = [], meta = {}) {
  const lead = makeTerminal(scene, { wPx: 1408, hPx: 420, worldW: 7.4, name: 'Orchestrator Terminal', renderOrder: 15 });
  const slots = [
    { side: -1, upper: true },
    { side: 1, upper: true },
    { side: -1, upper: false },
    { side: 1, upper: false },
  ];

  const subs = (subagents || []).slice(0, 4).map((cfg, i) => {
    const term = makeTerminal(scene, { wPx: 1088, hPx: 390, worldW: 4.5, name: 'SubAgent ' + cfg.badge, renderOrder: 16 });
    const lGeo = new T.BufferGeometry().setFromPoints([new T.Vector3(), new T.Vector3()]);
    const lMat = new T.LineBasicMaterial({ color: new T.Color(cfg.accent || '#49eeff'), transparent: true, opacity: 0.6 });
    const line = new T.Line(lGeo, lMat);
    line.renderOrder = 13;
    scene.add(line);
    const dot = new T.Mesh(
      new T.SphereGeometry(0.10, 10, 10),
      new T.MeshBasicMaterial({ color: new T.Color(cfg.accent || '#49eeff'), toneMapped: false })
    );
    dot.renderOrder = 17;
    scene.add(dot);
    return { cfg, slot: slots[i], term, line, lGeo, lMat, dot };
  });

  const lockFinalAt = meta.lock_final_t ?? 42.5;
  const leadBadge = meta.lead_badge || 'ORCHESTRATOR';

  return (chapter, chIdx, t, explode, enabled, camera) => {
    const narrow = innerWidth < 700 && camera.aspect < 0.95;
    lead.mesh.visible = enabled;

    // Center-top Lead terminal (single-pass per chapter; freezes cleanly at finale)
    const lines = chapter.code_lines || ['# waiting...'];
    const dur = Math.max(0.5, chapter.t1 - chapter.t0);
    const lockedLead = t >= lockFinalAt;
    const prog = lockedLead ? 1.0 : T.MathUtils.clamp((t - chapter.t0) / dur, 0, 0.9999);
    const cursor = lockedLead ? lines.length - 1 : prog * lines.length;
    const active = Math.min(lines.length - 1, Math.floor(cursor));

    if (lead.mesh.visible) {
      const leadAccent = lockedLead ? (meta.final_accent || '#4bf5b8') : '#4eeeff';
      lead.u.tint.value.set(leadAccent);
      lead.u.time.value = lockedLead ? 0 : t;
      const key = chIdx + '/' + (lockedLead ? 'LOCK' : Math.round(t * 60));
      if (key !== lead.lastKey) {
        lead.lastKey = key;
        drawTerminalFrame(lead, {
          badge: leadBadge,
          file: chapter.source_file || chapter.id,
          status: lockedLead ? (meta.final_status || 'LOCKED') : `LIVE ${pad(active + 1, 3)} / ${pad(lines.length, 3)}`,
          accent: leadAccent,
          lines,
          cursor,
          locked: lockedLead,
          standbyMsg: null,
          t,
        });
      }
      lead.mesh.position.set(0, geo.heights[0] + lerp(1.9, 2.35, explode), -4.1);
      lead.mesh.rotation.set(-0.22, 0, 0);
    }

    // 4 side sub-agent holo-terminals (STANDBY -> LIVE single pass -> LOCKED verdict)
    for (const s of subs) {
      const show = enabled && !narrow;
      s.term.mesh.visible = show;
      if (!show) {
        s.line.visible = false;
        s.dot.visible = false;
        continue;
      }
      const { cfg, slot } = s;
      const tStart = cfg.spawn_t ?? 0;
      const tEnd = cfg.lock_t ?? (cfg.pass_t ?? (tStart + 6.5));
      const inStandby = t < tStart;
      const isLocked = t >= tEnd;
      const hasFail = cfg.fail_window && cfg.fail_window[0] >= 0 && t >= cfg.fail_window[0];
      const accent = inStandby ? '#4d6f8a' : (hasFail ? '#ff4664' : isLocked ? '#4bf5b8' : (cfg.accent || '#49eeff'));
      const status = inStandby ? 'STANDBY' : isLocked ? (hasFail ? 'LOCKED · FAIL' : 'LOCKED · PASS') : 'LIVE';

      s.term.u.tint.value.set(accent);
      s.term.u.time.value = (inStandby || isLocked) ? 0 : t;
      s.lMat.color.set(accent);
      s.dot.material.color.set(accent);

      const pSub = inStandby ? 0 : isLocked ? 1 : T.MathUtils.clamp((t - tStart) / Math.max(0.5, tEnd - tStart), 0, 0.9999);
      const subCursor = isLocked ? (cfg.lines.length - 1) : pSub * cfg.lines.length;
      const subKey = status + '/' + (inStandby || isLocked ? 'STATIC' : Math.round(t * 60));
      if (subKey !== s.term.lastKey) {
        s.term.lastKey = subKey;
        drawTerminalFrame(s.term, {
          badge: cfg.badge,
          file: cfg.file,
          status,
          accent,
          lines: cfg.lines || ['# idle'],
          cursor: subCursor,
          locked: isLocked,
          standbyMsg: inStandby ? (cfg.standby_msg || 'AWAITING PHASE') : null,
          t,
        });
      }

      const px = slot.side * lerp(6.9, 7.6, explode);
      const py = slot.upper ? geo.heights[0] + lerp(0.85, 1.15, explode) : geo.heights[geo.n - 1] - lerp(0.25, 0.45, explode);
      const pz = slot.upper ? -2.2 : 3.5;
      s.term.mesh.position.set(px, py, pz);
      s.term.mesh.rotation.set(slot.upper ? -0.18 : -0.38, slot.side * -0.22, 0, 'YXZ');

      s.line.visible = !inStandby;
      s.dot.visible = !inStandby;
      if (!inStandby && cfg.anchor_mm) {
        const ax = geo.toX(cfg.anchor_mm[0]);
        const az = geo.toZ(cfg.anchor_mm[1]);
        const ay = geo.heights[Math.min(geo.n - 1, cfg.layer_idx || 0)] + 0.08;
        const pos = s.lGeo.attributes.position;
        pos.setXYZ(0, px - slot.side * (s.term.worldW * 0.45), py, pz);
        pos.setXYZ(1, ax, ay, az);
        pos.needsUpdate = true;
        s.dot.position.set(ax, ay, az);
      }
    }
    return active;
  };
}
