// Minimal zero-dependency binary GLB 2.0 loader (works over HTTP and bundled file:// data URIs).
import * as T from 'three';

const TYPE_SIZE = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const COMP_ARRAY = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };

async function fetchArrayBuffer(url) {
  const bundled = window.__PCB3D_OFFLINE_ASSETS__;
  const src = (bundled && bundled[url]) ? bundled[url] : url;
  const res = await fetch(src);
  if (!res.ok) throw new Error('GLB HTTP ' + res.status);
  return res.arrayBuffer();
}

export async function loadOptionalGLB(url) {
  if (!url) return null;
  const buf = await fetchArrayBuffer(url);
  const view = new DataView(buf);
  if (view.getUint32(0, true) !== 0x46546c67) throw new Error('Invalid GLB header');

  let offset = 12, jsonChunk = null, binChunk = null;
  while (offset + 8 <= buf.byteLength) {
    const len = view.getUint32(offset, true);
    const kind = view.getUint32(offset + 4, true);
    offset += 8;
    if (kind === 0x4e4f534a) jsonChunk = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, offset, len)));
    else if (kind === 0x004e4942) binChunk = new Uint8Array(buf, offset, len);
    offset += len;
  }
  if (!jsonChunk || !binChunk) return null;

  const readAcc = (idx) => {
    const acc = jsonChunk.accessors[idx];
    const bv = jsonChunk.bufferViews[acc.bufferView];
    const Ctor = COMP_ARRAY[acc.componentType];
    const comps = TYPE_SIZE[acc.type] || 1;
    const byteOffset = (bv.byteOffset || 0) + (acc.byteOffset || 0);
    const arr = new Ctor(binChunk.buffer, binChunk.byteOffset + byteOffset, acc.count * comps);
    return { arr, comps };
  };

  const root = new T.Group();
  root.name = 'Mechanical GLB Assembly';
  const defaultMat = new T.MeshStandardMaterial({ color: 0x7e8ea2, metalness: 0.72, roughness: 0.34 });

  for (const mdef of (jsonChunk.meshes || [])) {
    for (const prim of (mdef.primitives || [])) {
      const geo = new T.BufferGeometry();
      if (prim.attributes.POSITION !== undefined) {
        const p = readAcc(prim.attributes.POSITION);
        geo.setAttribute('position', new T.BufferAttribute(new Float32Array(p.arr), p.comps));
      }
      if (prim.attributes.NORMAL !== undefined) {
        const n = readAcc(prim.attributes.NORMAL);
        geo.setAttribute('normal', new T.BufferAttribute(new Float32Array(n.arr), n.comps));
      } else {
        geo.computeVertexNormals();
      }
      if (prim.indices !== undefined) {
        const ix = readAcc(prim.indices);
        geo.setIndex(new T.BufferAttribute(ix.arr.slice(), 1));
      }
      let mat = defaultMat;
      if (prim.material !== undefined && jsonChunk.materials?.[prim.material]) {
        const pbr = jsonChunk.materials[prim.material].pbrMetallicRoughness || {};
        const bc = pbr.baseColorFactor || [0.55, 0.62, 0.70, 1];
        mat = new T.MeshStandardMaterial({
          color: new T.Color(bc[0], bc[1], bc[2]),
          metalness: pbr.metallicFactor ?? 0.65,
          roughness: pbr.roughnessFactor ?? 0.38,
        });
      }
      const mesh = new T.Mesh(geo, mat);
      mesh.name = mdef.name || 'mech_part';
      root.add(mesh);
    }
  }
  return root;
}
