// Board-agnostic 2-to-32-layer Three.js PCB geometry, trace growth, via & forensic airwire renderer.
import * as T from 'three';

const smooth = T.MathUtils.smoothstep, lerp = T.MathUtils.lerp;

export function autoExplode(t, duration = 48) {
  const u = t / Math.max(1, duration);
  return smooth(u, 0.14, 0.23) * (1 - smooth(u, 0.68, 0.78));
}

export function coordinates(data) {
  const bw = Math.max(10, data.board.width_mm || 64);
  const bh = Math.max(10, data.board.height_mm || 52);
  const scale = 11.4 / Math.max(bw, bh);
  const cx = bw * 0.5 * scale;
  const cz = bh * 0.5 * scale;
  const n = Math.max(2, data.stackup.length);
  const heights = new Float32Array(n);
  const toX = (mm) => mm * scale - cx;
  const toZ = (mm) => mm * scale - cz;
  return { bw, bh, scale, cx, cz, n, heights, toX, toZ };
}

function buildOutlineLine(edges, geo) {
  const pts = [];
  if (edges && edges.length) {
    for (const [x1, y1, x2, y2] of edges) {
      pts.push(geo.toX(x1), 0, geo.toZ(y1), geo.toX(x2), 0, geo.toZ(y2));
    }
  } else {
    const { cx, cz } = geo;
    const c = [[-cx, -cz], [cx, -cz], [cx, cz], [-cx, cz]];
    for (let i = 0; i < 4; i++) {
      const a = c[i], b = c[(i + 1) % 4];
      pts.push(a[0], 0, a[1], b[0], 0, b[1]);
    }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pts, 3));
  return g;
}

export function createPCB(scene, data, geo, forensics = null, duration = 48) {
  const root = new T.Group();
  root.name = 'PCB Stack Assembly';
  scene.add(root);

  const stack = data.stackup;
  const n = stack.length;
  const edgeGeo = buildOutlineLine(data.board.edge_segs, geo);

  // Layer substrate plates + crisp cyan/emerald/amber outlines
  const layerGroups = stack.map((layer, idx) => {
    const g = new T.Group();
    g.name = layer.name;
    const plateMat = new T.MeshStandardMaterial({
      color: idx === 0 || idx === n - 1 ? 0x0b2a3e : 0x091c2e,
      metalness: 0.25,
      roughness: 0.72,
      transparent: true,
      opacity: idx === 0 || idx === n - 1 ? 0.88 : 0.34,
      depthWrite: idx === 0,
    });
    const plate = new T.Mesh(new T.BoxGeometry(geo.cx * 2, 0.045, geo.cz * 2), plateMat);
    g.add(plate);

    const edgeColor = layer.kind === 'pwr' ? 0xffb85c : layer.kind === 'gnd' ? 0x56deb8 : 0x45dfff;
    const outline = new T.LineSegments(edgeGeo, new T.LineBasicMaterial({ color: edgeColor, transparent: true, opacity: 0.85 }));
    outline.position.y = 0.025;
    g.add(outline);
    root.add(g);
    return { g, plateMat, outline };
  });

  // Routed copper trace segments grouped per layer for smooth progressive reveal
  const catColors = (data.net_categories || []).map((c) => new T.Color(c.color || '#45e9ff'));
  const defaultColor = new T.Color('#45e9ff');
  const perLayerSegs = Array.from({ length: n }, () => []);
  for (const s of (data.segments || [])) {
    const li = Math.min(n - 1, Math.max(0, s[5] | 0));
    perLayerSegs[li].push(s);
  }

  const traceMeshes = perLayerSegs.map((segs, li) => {
    const pos = new Float32Array(segs.length * 6);
    const col = new Float32Array(segs.length * 6);
    for (let i = 0; i < segs.length; i++) {
      const [x1, y1, x2, y2, , , ci] = segs[i];
      const c = catColors[ci] || defaultColor;
      const o = i * 6;
      pos[o] = geo.toX(x1); pos[o + 1] = 0.032; pos[o + 2] = geo.toZ(y1);
      pos[o + 3] = geo.toX(x2); pos[o + 4] = 0.032; pos[o + 5] = geo.toZ(y2);
      col[o] = c.r; col[o + 1] = c.g; col[o + 2] = c.b;
      col[o + 3] = c.r; col[o + 4] = c.g; col[o + 5] = c.b;
    }
    const bg = new T.BufferGeometry();
    bg.setAttribute('position', new T.BufferAttribute(pos, 3));
    bg.setAttribute('color', new T.BufferAttribute(col, 3));
    bg.setDrawRange(0, 0);
    const lines = new T.LineSegments(bg, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.94 }));
    layerGroups[li].g.add(lines);
    return { bg, total: segs.length };
  });

  // Vias (InstancedMesh cylinders spanning active stackup height)
  const vias = data.vias || [];
  const viaGeo = new T.CylinderGeometry(1, 1, 1, 8, 1);
  const viaMat = new T.MeshStandardMaterial({ color: 0xf6c96e, metalness: 0.85, roughness: 0.25, emissive: 0x3b2606 });
  const viaMesh = new T.InstancedMesh(viaGeo, viaMat, Math.max(1, vias.length));
  viaMesh.count = 0;
  viaMesh.name = 'Vias';
  root.add(viaMesh);

  // Footprints (InstancedMesh 3D packages colored by component class)
  const fps = (data.footprints || []).filter((fp) => fp.cat !== 'hole');
  const fpGeo = new T.BoxGeometry(1, 1, 1);
  const fpMat = new T.MeshStandardMaterial({ metalness: 0.35, roughness: 0.42 });
  const fpMesh = new T.InstancedMesh(fpGeo, fpMat, Math.max(1, fps.length));
  fpMesh.count = 0;
  fpMesh.name = 'Footprints';
  const catPalette = {
    asic: 0x263242, ic: 0x1e2a38, qsfp: 0x9aa8b8, conn: 0x8ea0b2,
    inductor: 0x3d4854, cap: 0xc29356, res: 0x2e3b4a, diode: 0x45586b,
  };
  for (let i = 0; i < fps.length; i++) {
    fpMesh.setColorAt(i, new T.Color(catPalette[fps[i].cat] || 0x4b5c70));
  }
  if (fpMesh.instanceColor) fpMesh.instanceColor.needsUpdate = true;
  root.add(fpMesh);

  // Optional glowing neon-red 3D forensic broken airwire arcs from data/forensics.json
  const airwireGroup = new T.Group();
  airwireGroup.name = 'Forensic Broken Airwires';
  root.add(airwireGroup);
  const airwires = [];
  const rawUnconn = (forensics && (forensics.unconnected || forensics.airwires)) || [];
  for (const item of rawUnconn) {
    const p0 = item.start_mm || item.from_mm || item.a;
    const p1 = item.end_mm || item.to_mm || item.b;
    if (!p0 || !p1) continue;
    const a = new T.Vector3(geo.toX(p0[0]), 0.14, geo.toZ(p0[1]));
    const b = new T.Vector3(geo.toX(p1[0]), 0.14, geo.toZ(p1[1]));
    const mid = a.clone().lerp(b, 0.5);
    mid.y += Math.max(0.9, a.distanceTo(b) * 0.45);
    const curve = new T.QuadraticBezierCurve3(a, mid, b);
    const tube = new T.Mesh(
      new T.TubeGeometry(curve, 24, 0.045, 8, false),
      new T.MeshBasicMaterial({ color: 0xff3658, transparent: true, opacity: 0.95, toneMapped: false })
    );
    const dotA = new T.Mesh(new T.SphereGeometry(0.11, 10, 10), new T.MeshBasicMaterial({ color: 0xff5a76, toneMapped: false }));
    const dotB = dotA.clone();
    dotA.position.copy(a);
    dotB.position.copy(b);
    airwireGroup.add(tube, dotA, dotB);
    airwires.push({ tube, dotA, dotB });
  }

  const dummy = new T.Object3D();
  const lit = new Float32Array(n);

  return (t, explode) => {
    const u = t / Math.max(1, duration);
    const totalThick = lerp(0.18, Math.min(4.6, 0.72 + n * 0.24), explode);
    for (let i = 0; i < n; i++) {
      const frac = n === 1 ? 0.5 : i / (n - 1);
      const y = (0.5 - frac) * totalThick;
      geo.heights[i] = y;
      layerGroups[i].g.position.y = y;
      layerGroups[i].plateMat.opacity = (i === 0 || i === n - 1) ? lerp(0.92, 0.52, explode) : lerp(0.06, 0.28, explode);
      lit[i] = 0;
    }

    // Progressive copper trace reveal (u: 0.28 -> 0.55)
    const traceP = smooth(u, 0.28, 0.55);
    let shownTraces = 0;
    for (let li = 0; li < n; li++) {
      const tm = traceMeshes[li];
      const count = Math.round(tm.total * traceP);
      tm.bg.setDrawRange(0, count * 2);
      shownTraces += count;
      if (count > 0 && traceP < 1) lit[li] = 0.75;
    }

    // Progressive vias (u: 0.48 -> 0.68)
    const viaP = smooth(u, 0.48, 0.68);
    const shownVias = Math.round(vias.length * viaP);
    viaMesh.count = shownVias;
    const spanY = Math.max(0.18, geo.heights[0] - geo.heights[n - 1]);
    const midY = (geo.heights[0] + geo.heights[n - 1]) * 0.5;
    for (let i = 0; i < shownVias; i++) {
      const [vx, vy, sz] = vias[i];
      const r = Math.max(0.03, sz * 0.5 * geo.scale);
      dummy.position.set(geo.toX(vx), midY, geo.toZ(vy));
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(r, spanY, r);
      dummy.updateMatrix();
      viaMesh.setMatrixAt(i, dummy.matrix);
    }
    if (shownVias > 0) viaMesh.instanceMatrix.needsUpdate = true;

    // Progressive 3D footprints (u: 0.62 -> 0.80)
    const fpP = smooth(u, 0.62, 0.80);
    const shownFps = Math.round(fps.length * fpP);
    fpMesh.count = shownFps;
    for (let i = 0; i < shownFps; i++) {
      const fp = fps[i];
      const topSide = fp.side !== 'B';
      const baseY = topSide ? geo.heights[0] + 0.03 : geo.heights[n - 1] - 0.03;
      const bw = Math.max(0.09, fp.w * geo.scale);
      const bd = Math.max(0.09, fp.h * geo.scale);
      const bh = Math.max(0.05, (fp.bh || 0.8) * geo.scale);
      dummy.position.set(geo.toX(fp.x), baseY + (topSide ? bh * 0.5 : -bh * 0.5), geo.toZ(fp.y));
      dummy.rotation.set(0, T.MathUtils.degToRad(fp.rot || 0), 0);
      dummy.scale.set(bw, bh, bd);
      dummy.updateMatrix();
      fpMesh.setMatrixAt(i, dummy.matrix);
    }
    if (shownFps > 0) fpMesh.instanceMatrix.needsUpdate = true;

    // Glowing forensic airwire arcs (appear in final 35% of timeline)
    const airP = smooth(u, 0.65, 0.72);
    airwireGroup.visible = airwires.length > 0 && airP > 0.01;
    airwireGroup.position.y = geo.heights[0];
    if (airwireGroup.visible) {
      const pulse = 0.72 + 0.28 * Math.sin(t * 10.0);
      for (const a of airwires) {
        a.tube.material.opacity = airP * pulse;
        a.dotA.scale.setScalar(0.85 + 0.35 * pulse);
        a.dotB.scale.setScalar(0.85 + 0.35 * pulse);
      }
    }

    return {
      lit,
      live: {
        layers: explode > 0.05 ? n : 1,
        traces: shownTraces,
        vias: shownVias,
        parts: shownFps,
      },
    };
  };
}
