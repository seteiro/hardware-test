// Studio lighting + deterministic multi-chapter camera director with OrbitControls handoff.
import * as T from 'three';
import { OrbitControls } from '../vendor/OrbitControls.js';

const smooth = T.MathUtils.smoothstep, lerp = T.MathUtils.lerp;

export function createDirector(scene, renderer, camera, duration = 48) {
  const orbit = new OrbitControls(camera, renderer.domElement);
  orbit.enableDamping = true;
  orbit.dampingFactor = 0.08;
  orbit.maxDistance = 42;
  orbit.minDistance = 4.5;

  // Clean high-contrast studio lighting rig
  scene.add(new T.HemisphereLight(0x8bc9ff, 0x0b1626, 0.95));
  const key = new T.DirectionalLight(0xeef7ff, 1.55);
  key.position.set(11, 18, 12);
  scene.add(key);
  const rim = new T.DirectionalLight(0x4de6ff, 0.75);
  rim.position.set(-14, 9, -11);
  scene.add(rim);
  const warm = new T.PointLight(0xffb45c, 0.45, 36);
  warm.position.set(8, 5, 9);
  scene.add(warm);

  // Subtle floor blueprint grid
  const grid = new T.GridHelper(44, 44, 0x163854, 0x0c2136);
  grid.position.y = -2.85;
  grid.material.transparent = true;
  grid.material.opacity = 0.45;
  scene.add(grid);

  // Normalized 6-beat camera keyframes (clean framing with 5 surrounding holo-terminals)
  const beats = [
    { u: 0.00, pos: [0.0, 14.4, 15.6], tgt: [0.0, 0.2, 0.0] },
    { u: 0.16, pos: [-4.4, 11.4, 17.6], tgt: [0.0, 0.25, 0.0] },
    { u: 0.36, pos: [3.6, 11.8, 17.2],  tgt: [0.0, 0.25, 0.0] },
    { u: 0.56, pos: [0.8, 10.8, 17.4],  tgt: [0.0, 0.2, 0.0] },
    { u: 0.76, pos: [-1.4, 11.6, 14.8], tgt: [0.0, 0.2, 0.0] },
    { u: 0.90, pos: [1.8, 11.4, 16.4],  tgt: [0.0, 0.2, 0.0] },
    { u: 1.00, pos: [4.2, 11.6, 15.8],  tgt: [0.0, 0.2, 0.0] },
  ];

  const posV = new T.Vector3(), tgtV = new T.Vector3();

  return {
    orbit,
    update(t, explode, directorOn, controlsOpen) {
      grid.position.y = lerp(-1.35, -3.45, explode);
      if (!directorOn) {
        orbit.update();
        return;
      }
      const u = T.MathUtils.clamp(t / Math.max(1, duration), 0, 1);
      let i = 0;
      while (i < beats.length - 2 && u > beats[i + 1].u) i++;
      const a = beats[i], b = beats[i + 1];
      const f = smooth((u - a.u) / Math.max(0.0001, b.u - a.u), 0, 1);

      posV.set(
        lerp(a.pos[0], b.pos[0], f) + 0.32 * Math.sin(t * 0.45),
        lerp(a.pos[1], b.pos[1], f) + (controlsOpen ? 0.65 : 0),
        lerp(a.pos[2], b.pos[2], f) + 0.25 * Math.cos(t * 0.38)
      );
      tgtV.set(lerp(a.tgt[0], b.tgt[0], f), lerp(a.tgt[1], b.tgt[1], f), lerp(a.tgt[2], b.tgt[2], f));

      camera.position.copy(posV);
      orbit.target.copy(tgtV);
      camera.lookAt(tgtV);
    },
  };
}
