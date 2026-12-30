import * as T from 'three';

// Static, embedded-buffer glTF 2.0. Keep authored vertices and node transforms in metres.
const components = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array,
  5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const widths = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

// Laser-mark artwork, sampled only on the outward faces of the two end fins.
// It changes the finish without adding, rescaling or displacing any mechanical mesh.
function inscription() {
  const canvas=document.createElement('canvas');
  canvas.width=2048; canvas.height=448;
  const c=canvas.getContext('2d');
  c.fillStyle='#fff';
  for(let i=0;i<4;i++) {
    const x=121+46*i;
    c.beginPath();c.moveTo(x,284);c.lineTo(x+62,156);
    c.lineTo(x+88,156);c.lineTo(x+26,284);c.fill();
  }
  c.font='bold 174px Helvetica,Arial,sans-serif';
  c.fillText('NOVA',392,284);
  c.fillRect(951,146,3,151);
  c.font='500 147px Helvetica,Arial,sans-serif';
  c.fillText('AX16',1017,273);
  c.font='500 45px Menlo,monospace';
  c.textAlign='right';
  c.fillText('PCIe GEN5 ×16',1915,208);
  c.fillText('20L  /  REV 0.6',1915,274);
  const map=new T.CanvasTexture(canvas);
  map.anisotropy=8;
  return map;
}

function finish({ name, pbrMetallicRoughness: p = {}, doubleSided }) {
  const [r,g,b,a] = p.baseColorFactor ?? [1,1,1,1];
  const mat = new T.MeshStandardMaterial({
    name, color: new T.Color(r,g,b), metalness: p.metallicFactor ?? 1,
    roughness: p.roughnessFactor ?? 1, opacity: a, transparent: a < 1,
    side: doubleSided ? T.DoubleSide : T.FrontSide
  });
  if (/sink|bezel|steel|plate/.test(name)) {
    mat.metalness = Math.min(.94, mat.metalness + .14);
    mat.roughness *= name === 'sink' ? .85 : .62;
    mat.envMapIntensity = 1.18;
    // Fine tool marks in object coordinates; derivative filtering suppresses distant moiré.
    const isSink=name==='sink';
    mat.customProgramCacheKey=()=>isSink?'nova-anodized':'nova-steel';
    mat.onBeforeCompile = shader => {
      const coords='varying vec3 vStock, vFace;\n';
      shader.vertexShader=coords+shader.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\nvStock=position*1000.; vFace=normal;');
      shader.fragmentShader=coords+shader.fragmentShader.replace('#include <roughnessmap_fragment>',`
        #include <roughnessmap_fragment>
        float tool=vStock.y+vStock.z;
        float line=sin(tool*19.7 + sin(tool*4.8)*1.2);
        float grain=fract(sin(dot(floor(vStock.xy*vec2(2.,48.)),vec2(43.128,29.76)))*4872.);
        roughnessFactor=clamp(roughnessFactor+.07*line*exp(-5.*fwidth(tool))+.024*(grain-.5),.14,1.);
      `);
      if(!isSink) return;
      shader.uniforms.brand={value:mat.userData.mark??=inscription()};
      shader.fragmentShader='uniform sampler2D brand;\n'+shader.fragmentShader.replace(
        '#include <opaque_fragment>',`
        vec3 mm=vStock;
        float h=clamp((mm.y-8.725)/24.8,0.,1.);
        bool front=abs(mm.z-56.35)<.015 && vFace.z>.9;
        bool back=abs(mm.z-1.8)<.015 && vFace.z<-.9;
        bool fin=mm.y>8.7251;
        float width=mm.z>14.?111.:65.;
        float edge=min(mm.x-47.,47.+width-mm.x);
        // Contact attenuation down the narrow air channels, with a polished cut along each lip.
        if(fin && !front && !back && abs(vFace.z)>.9){
          float open=exp(-.39*min(edge,(1.-h)*24.8));
          outgoingLight*=.095+.905*open;
        } else if(fin) {
          outgoingLight*=.55+.45*h;
          outgoingLight+=vec3(.42,.61,.74)*(.5*exp(-5.*abs(edge))+.32*pow(h,52.));
        }
        if(front || back){
          float x=front?(mm.x-47.)/111.:(112.-mm.x)/65.;
          float slope=x+.12*h;
          float light=pow(max(0.,cos(3.7*slope-.98)),8.);
          outgoingLight*=vec3(.72,.85,.98)*(.51+.29*h+.34*x);
          outgoingLight+=vec3(.081,.118,.147)*light*(.36+.64*h);
          outgoingLight+=vec3(.009,.015,.021)*grain*(.45+.55*h);
          vec2 printUV=vec2(x,back?(h-.5)*1.72+.5:h);
          float mark=texture2D(brand,printUV).a;
          vec3 etch=vec3(.32,.44,.51)+light*vec3(.32,.3,.25);
          outgoingLight=mix(outgoingLight,etch,mark*.86);
        }
        #include <opaque_fragment>`);
    };
  } else if (/tim|pad/.test(name)) mat.roughness = .76;
  return mat;
}

export function parseGLB(buffer) {
  const view = new DataView(buffer);
  const word = i => view.getUint32(i,true);
  if (word(0) !== 0x46546c67 || word(4) !== 2 || word(8) !== buffer.byteLength)
    throw new Error('Invalid GLB 2.0 header');
  let json, bin, length;
  for (let i=12; i<buffer.byteLength;) {
    const size=word(i), type=word(i+4);
    i+=8;
    if (i+size>buffer.byteLength) throw new Error('Truncated GLB chunk');
    if (type===0x4e4f534a) json=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,i,size)));
    if (type===0x004e4942) { bin=i; length=size; }
    i+=size;
  }
  if (bin===undefined || json?.asset.version!=='2.0') throw new Error('Missing GLB JSON or BIN');
  const cache = new Map();
  function attribute(i) {
    if (cache.has(i)) return cache.get(i);
    const a=json.accessors[i], b=json.bufferViews[a.bufferView];
    const ArrayType=components[a.componentType], n=widths[a.type];
    if (!ArrayType || !n || !b || b.buffer || a.sparse) throw new Error('Unsupported accessor '+i);
    const bytes=ArrayType.BYTES_PER_ELEMENT, stride=b.byteStride || n*bytes;
    const base=b.byteOffset||0, offset=a.byteOffset||0;
    if (base+b.byteLength>length || offset+(a.count-1)*stride+n*bytes>b.byteLength)
      throw new Error('Out of bounds accessor '+i);
    let data;
    if (stride===n*bytes) data=new ArrayType(buffer,bin+base+offset,a.count*n);
    else {
      data=new ArrayType(a.count*n);
      for(let j=0;j<a.count;j++)
        data.set(new ArrayType(buffer,bin+base+offset+j*stride,n),j*n);
    }
    const attr=new T.BufferAttribute(data,n,!!a.normalized);
    cache.set(i,attr);
    return attr;
  }
  const materials=(json.materials||[]).map(finish);
  const models=json.meshes.map(m=>m.primitives.map(p=>{
    if ((p.mode??4)!==4) throw new Error('Expected triangle primitives');
    const g=new T.BufferGeometry();
    g.setAttribute('position',attribute(p.attributes.POSITION));
    if (p.indices!==undefined) g.setIndex(attribute(p.indices));
    if (p.attributes.NORMAL!==undefined) g.setAttribute('normal',attribute(p.attributes.NORMAL));
    else g.computeVertexNormals();
    g.computeBoundingBox();
    const mesh=new T.Mesh(g,materials[p.material] || finish({}));
    mesh.name=m.name;
    mesh.castShadow=mesh.receiveShadow=true;
    return mesh;
  }));
  function node(index) {
    const spec=json.nodes[index], group=new T.Group();
    group.name=spec.name||'';
    group.userData=spec.extras||{};
    if (spec.matrix) group.applyMatrix4(new T.Matrix4().fromArray(spec.matrix));
    else {
      if (spec.translation) group.position.fromArray(spec.translation);
      if (spec.rotation) group.quaternion.fromArray(spec.rotation);
      if (spec.scale) group.scale.fromArray(spec.scale);
    }
    for(const m of models[spec.mesh]||[]) group.add(m.clone());
    for(const i of spec.children||[]) group.add(node(i));
    return group;
  }
  const root=new T.Group();
  root.name='NOVA-AX16 / Rev 0.6 mechanical assembly';
  for(const i of json.scenes[json.scene??0].nodes) root.add(node(i));
  return root;
}

export async function loadGLB(url) {
  const response=await fetch(url);
  if (!response.ok) throw new Error('Mechanical model HTTP '+response.status);
  return parseGLB(await response.arrayBuffer());
}

// Offset the scene roots relative to their saved pose. No accumulating frame deltas.
export function mountMechanics(root, {cx,cz}) {
  root.scale.setScalar(100);
  root.position.set(-cx,0,-cz);
  const parts=root.children.map((part,i)=>{
    const name=part.name;
    let start=47.06+(i%5)*.10, duration=1.38, x=0, y=.032;
    if (/^B01/.test(name)) { start=48.25; duration=2.06; x=-.045; y=.005; }
    if (/^S01/.test(name)) { start=48.16; duration=2.1; y=.058; }
    if (/^Rear TIM|^Mylar|^P01/.test(name)) {
      y=-.033;
      start=/^P01/.test(name)?48.1:/Mylar/.test(name)?47.68:47.3;
    }
    if (/^M3|^Belleville/.test(name)) { start=49.18+(i%4)*.09; duration=1.48; y=.045; }
    const bounds=new T.Box3();
    for(const m of part.children) if (m.isMesh) bounds.union(m.geometry.boundingBox);
    return {part,start,duration,offset:new T.Vector3(x,y,0),rest:part.position.clone(),
      scale:part.scale.clone(),center:bounds.getCenter(new T.Vector3()).multiply(part.scale).applyQuaternion(part.quaternion)};
  });
  return (t,enabled,explode)=>{
    root.visible=enabled && t>=47 && explode<.01;
    for(const {part,start,duration,offset,rest,scale,center} of parts) {
      const u=T.MathUtils.clamp((t-start)/duration,0,1);
      part.visible=u>0;
      part.position.copy(rest).addScaledVector(offset,1-u*u*(3-2*u));
      const growth=T.MathUtils.smoothstep(u,0,.17);
      part.scale.copy(scale).multiplyScalar(growth);
      part.position.addScaledVector(center,1-growth);
    }
  };
}
