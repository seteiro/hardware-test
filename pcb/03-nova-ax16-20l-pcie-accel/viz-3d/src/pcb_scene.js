import * as T from 'three';

export const MM=.1;
const smooth=T.MathUtils.smoothstep, clamp=T.MathUtils.clamp;
const progress=(t,a,b)=>clamp((t-a)/(b-a),0,1);
const hash=i=>(Math.sin(i*13.1317+7.79)*43758.54%1+1)%1;
const point=(x,y,z)=>new T.Vector3(x,y,z);
const physical=(color,metalness=.3,roughness=.4)=>new T.MeshStandardMaterial({color,metalness,roughness});
const overlay={transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true};
const add=(parent,object,order=0)=>{
  object.renderOrder=order;
  parent.add(object);
  return object;
};
const flat=(parent,geo,mat,order)=>{
  const mesh=add(parent,new T.Mesh(geo,mat),order);
  mesh.rotation.x=-Math.PI/2;
  return mesh;
};

export function coordinates(data) {
  const cx=data.board.width_mm*MM/2, cz=data.board.height_mm*MM/2;
  const top=data.board.thickness_mm*MM;
  const x=v=>v*MM-cx, z=v=>v*MM-cz;
  // z_mm is measured downwards from F.Cu to each foil's centre.
  const ys=data.stackup.map((l,i)=>i===0?top:i===19?0:top-MM*l.z_mm);
  const layers=ys.map((y,i)=>[y,top/2+8.5*(.5-i/19)]);
  // The JSON exporter collects gr_line only. Rev 0.6 has one additional gr_arc:
  // (58.10,61.45) through (57.15,60.50) to (56.20,61.45) at the J1 key.
  const perimeter=[];
  for(const [a,b,c,d] of data.board.edge_segs) {
    perimeter.push(point(x(a),0,z(b)));
    if(c===58.1 && d===61.45) {
      for(let i=0;i<24;i++){
        const angle=Math.PI*i/24;
        perimeter.push(point(x(57.15+.95*Math.cos(angle)),0,z(61.45-.95*Math.sin(angle))));
      }
    }
  }
  return {cx,cz,x,z,top,layers,perimeter,heights:new Float32Array(20)};
}

export function autoExplode(t) {
  return smooth(t,8,14.8)*(1-smooth(t,38,40.45));
}

function face(data,{x,z,perimeter}) {
  const board=new T.Shape(perimeter.map(p=>new T.Vector2(p.x,-p.z)));
  board.closePath();
  for(const f of data.footprints.filter(f=>f.cat==='hole')) {
    const hole=new T.Path();
    hole.absarc(x(f.x),-z(f.y),f.w*MM/2,0,2*Math.PI,true);
    board.holes.push(hole);
  }
  return board;
}

function laser(scene,{perimeter}) {
  const path=[...perimeter,perimeter[0]];
  const distance=[0], vertices=[], along=[], indices=[];
  for(let i=1;i<path.length;i++) {
    const a=path[i-1], b=path[i], s=vertices.length/3;
    const normal=b.clone().sub(a).normalize().cross(point(0,1,0));
    distance.push(distance[i-1]+a.distanceTo(b));
    for(const k of [i-1,i]) for(const side of [-1,1]) {
      vertices.push(...path[k].clone().addScaledVector(normal,side*.18).toArray());
      along.push(distance[k],side);
    }
    indices.push(s,s+1,s+2,s+2,s+1,s+3);
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
  g.setAttribute('along',new T.Float32BufferAttribute(along,2));
  g.setIndex(indices);
  const u={tip:{value:0},fade:{value:1}};
  const beam=add(scene,new T.Mesh(g,new T.ShaderMaterial({
    ...overlay,uniforms:u,blending:T.AdditiveBlending,
    vertexShader:`attribute vec2 along; varying vec2 v;
      void main(){ v=along; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader:`varying vec2 v; uniform float tip,fade;
      void main(){
        float d=abs(v.y), l=tip-v.x;
        float f=.15*exp(-25.*d*d)+.82*exp(-350.*d*d);
        float hot=exp(-abs(l)*1.5);
        gl_FragColor=vec4(vec3(.17+hot,.88,1.), fade*(f*(.68+hot*5.)*step(0.,l)+.16*exp(-350.*d*d)));
      }`
  })),6);
  const glow=flat(scene,new T.PlaneGeometry(2.4,2.4),new T.ShaderMaterial({
    ...overlay,blending:T.AdditiveBlending,
    vertexShader:`varying vec2 p; void main(){ p=uv-.5; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader:`varying vec2 p; void main(){
      float r=length(p), crosshair=exp(-abs(p.y)*370.)+exp(-abs(p.x)*420.);
      gl_FragColor=vec4(.43,.93,1.,(crosshair+2.*exp(-r*17.))*max(0.,1.-2.*r));
    }`
  }),7);
  return (t,e,h)=>{
    const a=progress(t,0,5.4), tip=a*distance.at(-1);
    u.tip.value=tip;
    u.fade.value=(1-smooth(t,37.8,40.2))*(1-.75*e);
    beam.position.y=h+.007;
    beam.visible=u.fade.value>0;
    glow.visible=a<1;
    const k=distance.findIndex(d=>d>tip);
    if(k>0) glow.position.lerpVectors(path[k-1],path[k],progress(tip,distance[k-1],distance[k])).y=h+.014;
  };
}

function stack(scene,data,geo) {
  const {heights}=geo;
  const shape=face(data,geo), surface=new T.ShapeGeometry(shape,16);
  const rim=new T.BufferGeometry().setFromPoints(geo.perimeter);
  const fr4=physical(0x073280,.28,.33);
  fr4.transparent=true; fr4.side=T.DoubleSide;
  const board=flat(scene,new T.ExtrudeGeometry(shape,{depth:geo.top,bevelEnabled:false,curveSegments:16}),fr4,1);
  board.receiveShadow=true;
  const sweep=laser(scene,geo);
  const materials={sig:0x4cddff,gnd:0x36b8b2,pwr:0xffaa62};
  const layers=data.stackup.map(({idx,kind,name})=>{
    const c=new T.Color(materials[kind]);
    const u={ink:{value:c},alpha:{value:0},focus:{value:0}};
    const foil=flat(scene,surface,new T.ShaderMaterial({
      ...overlay,uniforms:u,
      vertexShader:`varying vec2 p;
        void main(){ p=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
      fragmentShader:`varying vec2 p; uniform vec3 ink; uniform float alpha,focus;
        void main(){
          vec2 q=p*5., fw=fwidth(q);
          vec2 grid=abs(fract(q-.5)-.5)/max(fw,vec2(.0001));
          float mesh=(1.-min(1.,min(grid.x,grid.y)))*(1.-smoothstep(.12,.62,max(fw.x,fw.y)));
          float sheen=pow(max(0.,cos(p.x*.46+p.y*.64)),7.);
          gl_FragColor=vec4(ink*(.22+.27*mesh+.12*sheen+.12*focus),alpha);
          #include <colorspace_fragment>
        }`
    }),2);
    foil.name=name;
    const frame=add(scene,new T.LineLoop(rim,new T.LineBasicMaterial({
      color:c,transparent:true,depthWrite:false
    })),3);
    return {idx,kind,foil,frame,u};
  });
  return (t,e,lit)=>{
    const rise=.08+.92*smooth(t,1.6,5.4), h=heights[0]*rise;
    board.scale.z=rise;
    board.visible=e<.25;
    fr4.opacity=(.09+.68*smooth(t,.8,6)+.23*smooth(t,38,40.5))*(1-smooth(e,0,.25));
    fr4.depthWrite=fr4.opacity>.99;
    sweep(t,e,h);
    const show=smooth(e,.01,.43), dense=smooth(t,17.6,20);
    for(const {idx,kind,foil,frame,u} of layers) {
      const hot=lit[idx];
      foil.visible=frame.visible=show>0;
      foil.position.y=frame.position.y=heights[idx];
      u.alpha.value=show*((kind==='sig'?.052:.135)*(1-.6*dense)+.085*hot);
      u.focus.value=hot;
      frame.material.opacity=show*((kind==='sig'?.44:.34)*(1-.55*dense)+.43*hot);
    }
  };
}

function fingers(scene,{x,z,heights},j1) {
  const gold=physical(0xffaf2e,.77,.32);
  gold.envMapIntensity=.75;
  gold.emissive.setHex(0xff920a);
  const pad=new T.BoxGeometry(1,1,1);
  const mesh=add(scene,new T.InstancedMesh(pad,gold,164));
  const matrix=new T.Matrix4();
  mesh.frustumCulled=false;
  return (t,e)=>{
    mesh.visible=t>=4.8;
    if (!mesh.visible) return;
    gold.emissiveIntensity=.14+.54*Math.exp(-Math.pow((t-6.9)*2,2));
    for(let i=0;i<82;i++) {
      const u=smooth(t,4.8+i*.023,5.33+i*.023);
      // J1 B1..B82 are front contacts. A1 and B81 are short presence-detect pads.
      for(let side=0;side<=1;side++) {
        const short=side?i===0:i===80;
        const length=(short?.33:.43)*u;
        matrix.makeScale(.07,.005,Math.max(length,.00001));
        matrix.setPosition(x(j1.x-11.5+i+(i>=11?2:0)),
          side?heights[19]-.0026:heights[0]+.0026,z(j1.y-5.6)+length*.5);
        mesh.setMatrixAt(2*i+side,matrix);
      }
    }
    mesh.instanceMatrix.needsUpdate=true;
  };
}

// A single instanced quad pass with physical widths, analytic edge AA and a light halo.
function traces(scene,data,{x,z,heights}) {
  const g=new T.InstancedBufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute([0,-1,0, 0,1,0, 1,-1,0, 1,1,0],3));
  g.setIndex([0,1,2,2,1,3]);
  const ends=[], specs=[], colors=[], timing=[];
  const palette=data.net_categories.map(c=>new T.Color(c.color).convertLinearToSRGB().toArray());
  const counts=palette.map(()=>0), seen=counts.slice();
  for(const s of data.segments) counts[s[6]]++;
  // Match the Python invocation order: PCIe, DDR, QSFP, control, PDN/GND.
  const windows=[[0,.203],[.39,.595],[.19,.398],[.79,.97],[.8,.976],[.59,.79]];
  for(const [ax,ay,bx,by,w,layer,cat] of data.segments) {
    const [start,end]=windows[cat];
    const delay=T.MathUtils.lerp(start,end,seen[cat]++/counts[cat]);
    timing.push({delay,layer});
    ends.push(x(ax),z(ay),x(bx),z(by));
    specs.push(w*MM,layer,delay,cat);
    colors.push(...palette[cat]);
  }
  g.instanceCount=timing.length;
  for(const [name,items,n] of [['ends',ends,4],['spec',specs,4],['tint',colors,3]])
    g.setAttribute(name,new T.InstancedBufferAttribute(new Float32Array(items),n));
  const u={uProgress:{value:0},uTime:{value:0},uY:{value:heights},uExplode:{value:0},uPixels:{value:0}};
  const mesh=add(scene,new T.Mesh(g,new T.ShaderMaterial({
    ...overlay, uniforms:u,
    vertexShader:`
      attribute vec4 ends,spec; attribute vec3 tint;
      uniform float uProgress,uY[20],uPixels,uExplode;
      varying vec3 col; varying vec4 v; varying float distanceField;
      void main(){
        float growth=clamp((uProgress-spec.z)*45.,0.,1.);
        vec2 d=ends.zw-ends.xy;
        
        float y=uY[int(spec.y)]+(spec.y==19.?-.001:.001);
        vec2 axis=mix(ends.xy,ends.zw,position.x*growth);
        vec4 clip=projectionMatrix*modelViewMatrix*vec4(axis.x,y,axis.y,1.);
        float radius=.5*spec.x;
        // Minimum one-pixel ribbon in screen space even at grazing camera angles.
        vec4 tangent=projectionMatrix*modelViewMatrix*vec4(d.x,0.,d.y,0.);
        vec2 dir=(tangent.xy*clip.w-clip.xy*tangent.w)*vec2(projectionMatrix[1][1]/projectionMatrix[0][0],1.);
        vec2 screenN=vec2(-dir.y,dir.x)/max(length(dir),.00001);
        float scale=max(radius,uPixels*clip.w*mix(.36,.64,uExplode));
        gl_Position=clip;
        gl_Position.xy+=screenN*vec2(projectionMatrix[0][0],projectionMatrix[1][1])*position.y*4.*scale;
        v=vec4(position.y*4.,growth,position.x,spec.y);
        col=tint; distanceField=dot(axis,vec2(.18,.31))+.07*spec.y;
      }`,
    fragmentShader:`
      varying vec3 col; varying vec4 v; varying float distanceField;
      uniform float uTime,uExplode;
      void main(){
        float a=abs(v.x);
        float aa=clamp(fwidth(v.x)*.57,.08,1.2);
        float body=1.-smoothstep(1.-aa,1.+aa,a);
        float pulse=pow(max(0.,cos(6.283*(distanceField-uTime*.68))),30.);
        float tip=(1.-step(.999,v.y))*v.z;
        float mask=mix(.29,.89,uExplode);
        vec3 color=mix(mix(vec3(.25,.59,.91),col,uExplode),vec3(1.),.66*(pulse+tip)*uExplode);
        gl_FragColor=vec4(color, mask*(body+.24*exp(-.27*a*a)*(1.+pulse+tip))*smoothstep(0.,.1,v.y));
      }`
  })),4);
  mesh.frustumCulled=false;
  return (t,e,lit,pixels)=>{
    const p=progress(t,18,30);
    u.uTime.value=t; u.uProgress.value=p; u.uExplode.value=e; u.uPixels.value=pixels;
    mesh.visible=p>0;
    if(p===0 || p===1) return p*timing.length;
    let n=0;
    for(const {delay,layer} of timing) if(p>delay) {
      n++;
      lit[layer]=Math.max(lit[layer],1-smooth(p-delay,0,.04));
    }
    return n;
  };
}

function barrels(scene,data,{x,z,heights}) {
  const matrix=new T.Matrix4();
  const vias=data.vias.map(([a,b,size,drill,cat,vip,retain],i)=>({
    x:x(a),z:z(b),r:size*MM/2,bore:drill*MM/2,retain,
    // Rev 0.6 BACKDRILL_TABLE: these 12 entries start at F.Cu, the other 90 at B.Cu.
    front:b===56.8 && (retain===5 || retain===6),
    start:30+(vip?3.42:5.7)*(hash(i)*.41+a/167.65*.59)+(vip?0:.83)
  }));
  const drill=vias.filter(v=>v.retain>=0);
  let lockedAt=-1;
  const inst=(shape,mat,count,order)=>{
    const mesh=add(scene,new T.InstancedMesh(shape,mat,count),order);
    mesh.frustumCulled=false;
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);
    return mesh;
  };
  const material=new T.ShaderMaterial({
    transparent:true,depthWrite:false,uniforms:{exploded:{value:0}},
    vertexShader:`varying float edge; varying float depth;
      void main(){
        edge=abs((normalMatrix*normal).z); depth=position.y+.5;
        gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);
      }`,
    fragmentShader:`varying float edge; varying float depth; uniform float exploded;
      void main(){
        float glow=exp(-depth*28.);
        vec3 gold=mix(vec3(.89,.48,.105),vec3(1.,.85,.43),edge*edge);
        gl_FragColor=vec4(gold+glow*.3,(.052+.11*edge*edge+glow*.45)*exploded);
      }`
  });
  const pillars=inst(new T.CylinderGeometry(1,1,1,8,1,true),material,vias.length,5);
  const ends=inst(new T.RingGeometry(.43,1,10).rotateX(-Math.PI/2),
    new T.MeshBasicMaterial({color:0xffba54,...overlay}),2*vias.length,6);
  const rings=inst(new T.TorusGeometry(1,.21,6,20).rotateX(-Math.PI/2),
    new T.MeshBasicMaterial({color:0x2cffff,toneMapped:false,transparent:true,depthWrite:false}),drill.length,7);
  const put=(mesh,i,v,y,r,h=1)=>mesh.setMatrixAt(i,matrix.makeScale(r,h,r).setPosition(v.x,y,v.z));
  return (t,e,lit)=>{
    if(t>=38 && e===lockedAt && !e) return vias.length;
    lockedAt=t>=38?e:-1;
    pillars.visible=t>30 && e>.002;
    ends.visible=t>30; rings.visible=t>33.25 && e>.01;
    if(!ends.visible) return 0;
    let n=0,k=0;
    const top=heights[0],bottom=heights[19],cut=smooth(t,33.25,35.7);
    material.uniforms.exploded.value=smooth(e,0,.55);
    ends.material.opacity=.61+.29*e;
    for(const v of vias) {
      if(t<=v.start) continue;
      const u=smooth(t,v.start,v.start+1.23), bd=v.retain>=0;
      const stop=bd&&!v.front?T.MathUtils.lerp(bottom,heights[v.retain]-.01,cut):bottom;
      const start=v.front?T.MathUtils.lerp(top,heights[v.retain]+.01,cut):top;
      const head=start+(.005+e*.59)*(1-smooth(u,0,.32));
      const foot=T.MathUtils.lerp(head,stop-.003,u);
      const radius=v.r*smooth(u,0,.1);
      put(pillars,n,v,(head+foot)/2,(v.bore+.0025)*smooth(u,0,.1),Math.max(.0001,head-foot));
      put(ends,2*n,v,head+.004,radius);
      put(ends,2*n+1,v,foot,radius);
      if (bd && cut>0 && u>.01) {
        put(rings,k++,v,v.front?head:foot,cut*.062,cut*.062);
        lit[v.retain]=Math.max(lit[v.retain],cut*.45);
      }
      n++;
    }
    pillars.count=n; ends.count=n*2; rings.count=k;
    for(const m of [pillars,ends,rings]) m.instanceMatrix.needsUpdate=true;
    return n;
  };
}

function texture(w,h,draw) {
  const canvas=document.createElement('canvas');
  canvas.width=w; canvas.height=h;
  draw(canvas.getContext('2d'));
  const tex=new T.CanvasTexture(canvas);
  tex.colorSpace=T.SRGBColorSpace;
  tex.anisotropy=8;
  return tex;
}

// The board print is generated in KiCad millimetres, without perspective-baking the reference render.
function artwork(scene,data,{x,z,heights,cx,cz}) {
  const ink=texture(4096,1684,c=>{
    c.scale(4096/data.board.width_mm,1684/data.board.height_mm);
    c.fillStyle=c.strokeStyle='#e7faff';
    c.lineWidth=.105;
    function label(text,a,b,size=1) {
      c.font=`600 ${size}px Menlo,monospace`;
      c.fillText(text,a,b);
    }
    for(let i=0;i<4;i++) {
      c.beginPath(); c.moveTo(12+i*1.8,8.1); c.lineTo(13+i*1.8,8.1);
      c.lineTo(15+i*1.8,3.6); c.lineTo(14+i*1.8,3.6); c.fill();
    }
    label('NOVA',21,8,5.6); label('AX16',38,6.6,3.4); label('COMPUTE / REV 0.6',36,8.6,1.2);
    c.strokeRect(51.9,3,3.8,6); label('20L',52.35,6.65,1.55);
    label('DDR5   x32',79,17.9,1.42); label('U1  /  AX16',76,23.4,1.29);
    label('400  /  BGA',76,43.9,1.18);
    label('J1  /  PCIe    GEN5    x16',72,59.9,1.42);
    label('30° CEM BEVEL',108,59.9,1.05);
    label('4 PHASE',144,56.5,1.35); label('J4 • JTAG',114,14.9);
    label('SMBUS   /   AUX',24,57.4); label('J5  /  12V AUX',142,12.8);
    for(let i=0;i<4;i++) label(['RUN','LINK','GOOD','3V3'][i],103.6,36.9+1.6*i,.86);
    for(const f of data.footprints) {
      if(f.side==='B'||!['asic','ic','ddr5','inductor'].includes(f.cat)) continue;
      c.strokeRect(f.x-f.w*.5-.22,f.y-f.h*.5-.22,f.w+.44,f.h+.44);
      if(f.cat==='ddr5') label(f.ref+' / DQ'+(+f.ref.slice(1)-2),f.x-4.5,16,1.24);
      if(f.cat==='ic'&&f.x<135) label(f.ref,f.x-1,f.y+.5*f.h+1.3);
    }
  });
  const silk=flat(scene,new T.PlaneGeometry(cx*2,cz*2),new T.MeshBasicMaterial({
    map:ink,...overlay,toneMapped:false
  }),8);
  const holes=data.footprints.filter(f=>f.cat==='hole').map(f=>{
    const collar=flat(scene,new T.RingGeometry(.161,.226,40),physical(0xffd67a,.72,.23));
    collar.position.set(x(f.x),0,z(f.y));
    return collar;
  });
  return (t,e)=>{
    silk.position.y=heights[0]+.002;
    silk.material.opacity=smooth(t,39.4,41.5);
    silk.visible=t>39.4;
    for (const h of holes) {
      h.position.y=heights[0]+.002;
      h.visible=t>6.1;
      h.scale.setScalar(smooth(t,6.1,6.7));
    }
  };
}

// Rounded unit box with a short constant-radius bevel at each edge.
function packageBox() {
  const g=new T.BoxGeometry(1,1,1,3,3,3), pos=g.attributes.position, normals=g.attributes.normal;
  const p=point(0,0,0), q=p.clone(), n=p.clone();
  for(let i=0;i<pos.count;i++) {
    p.fromBufferAttribute(pos,i);
    for(const axis of ['x','y','z']) p[axis]=Math.sign(p[axis])*(Math.abs(p[axis])>.4?.5:.457);
    q.copy(p).clampScalar(-.456,.456);
    n.copy(p).sub(q).normalize();
    q.addScaledVector(n,.044);
    pos.setXYZ(i,q.x,q.y,q.z); normals.setXYZ(i,n.x,n.y,n.z);
  }
  return g;
}

function smt(scene,data,{x,z,heights}) {
  const box=packageBox(), cube=new T.BoxGeometry(1,1,1);
  const paints={
    ceramic:physical(0xb68557,.14,.56),black:physical(0x202631,.15,.42),
    solder:physical(0xc6ced9,.83,.26),ceramicBlack:physical(0x101720,.28,.49),
    gold:physical(0xffbd42,.72,.23),chip:physical(0x123f40,.36,.38),
    alloy:physical(0xa1afbb,.78,.4),ferrite:physical(0x4b5360,.4,.42),
    port:physical(0x040a0f,.1,.62)
  };
  paints.alloy.envMapIntensity=.84;
  const buckets=new Map(), labels=[];
  const parts=data.footprints.map((f,i)=>{
    // J1 and the four tooling holes are already present in the substrate chapter.
    const base=f.cat==='hole'||f.ref==='J1';
    let start=42.82+hash(i)*2.58;
    if (['asic','ddr5','qsfp'].includes(f.cat)) start=40.46+['U1','U2','U3','U4','U5','J2','J3'].indexOf(f.ref)*.155;
    else if (['ic','inductor','conn'].includes(f.cat)||f.ref==='J5') start=41.45+hash(i)*1.42;
    const p={f,base,start,side:f.side==='F'?1:-1,pose:new T.Matrix4(),seed:hash(i)};
    if(base) return p;
    function bit(key,a,b,c,w,h,d,detailed=true) {
      const group=key+(detailed?'Hi':'Lo');
      if (!buckets.has(group)) buckets.set(group,{geometry:detailed?box:cube,material:paints[key],items:[]});
      const local=new T.Matrix4().makeScale(w*MM,h*MM,d*MM).setPosition(a*MM,b*MM,c*MM);
      buckets.get(group).items.push({p,local});
    }
    function mark(text,a,b,c,w,d,ink='#d8e2e8',small='') {
      const map=texture(512,192,ctx=>{
        ctx.textAlign='center'; ctx.fillStyle=ink;
        ctx.font='bold 86px Menlo,monospace'; ctx.fillText(text,256,small?97:126,494);
        if(small){ctx.font='bold 49px Menlo,monospace';ctx.fillText(small,256,164,490);}
      });
      const panel=new T.Mesh(new T.PlaneGeometry(w*MM,d*MM),new T.MeshBasicMaterial({
        map,...overlay,toneMapped:false
      }));
      panel.matrixAutoUpdate=false;
      add(scene,panel,9);
      labels.push({p,panel,local:new T.Matrix4().makeRotationX(-Math.PI/2).setPosition(a*MM,(b+.009)*MM,c*MM)});
    }
    const {w,ref,cat}=f;
    // F.Fab cage width is 19 mm. The pads make the overall footprint 20.55 mm wide.
    const d=cat==='qsfp'?19:f.h;
    // The extractor's generic body heights overrun the mechanical TIM contact planes.
    // GLB lower TIM faces at 3.605, 2.755 and 2.615 mm from B.Cu.
    const h=cat==='asic'?2.005:cat==='ddr5'?1.155:/^U1[1-4]$/.test(ref)?1.015:
      f.side==='B' && f.cat==='cap'?Math.min(f.bh,1.32):f.bh;
    if(cat==='asic') {
      for(let a=0;a<20;a++) for(let b=0;b<20;b++)
        bit('gold',(a-9.5)*.8,.13,(b-9.5)*.8,.43,.26,.43,false);
      bit('chip',0,.48,0,w,.46,d);
      bit('black',0,.88,0,16.3,.42,16.3);
      bit('alloy',0,h-.48,0,15.88,.96,15.88);
      mark('NOVA',0,h,0,11.7,5.8,'#203044','AX16 • 400 BGA');
      bit('gold',-7.06,h-.018,-7.06,.7,.035,.7);
    } else if(cat==='qsfp') {
      // The supplied placement is the connector datum near the back of the cage.
      // Its 44 mm shell extends to the bracket opening at the left PCB edge.
      const mid=w/2-f.x, front=-f.x, back=w-f.x;
      for(const side of [-1,1]){
        bit('alloy',mid,h/2,side*(d/2-.19),w,h,.38);
        bit('alloy',mid,side===1?h-.23:.23,0,w,.46,d);
        bit('solder',front+.31,h/2,side*(d/2-.38),.8,h,.75);
        bit('solder',front+.31,side===1?h-.35:.35,0,.8,.71,d);
        for(let k=0;k<8;k++) bit('ferrite',front+3.1+k*5.2,h,side*8.56,3.4,.05,1.08,false);
      }
      bit('port',back-10,h/2,0,19.8,h-.47,d-.45);
      bit('black',front+14,1.26,0,24,1.38,16.7);
      for(let a=0;a<19;a++) bit('gold',front+9,2,(a-9)*.8,7,.14,.4,false);
      for(let col=0;col<6;col++) for(let row=0;row<9;row++)
        bit('port',front+4+col*6,h+.006,(row-4)*1.63,4.16,.025,.51,false);
      mark('100G',back-4,h,0,5.1,2.4,'#243140',ref+' QSFP28');
    } else if(cat==='ic'||cat==='ddr5'||cat==='misc') {
      bit('black',0,h*.57,0,w*.91,h*.86,d*.91);
      const pins=Math.max(4,Math.floor(d/.72));
      for(let k=0;k<pins;k++) for(const sign of [-1,1])
        bit('solder',sign*w*.45,.14,((k+.5)/pins-.5)*d*.88,w*.12,.27,.27,false);
      bit('solder',-w*.34,h,-d*.34,.31,.018,.31);
      if (cat==='ddr5') mark('DDR5',0,h,0,w*.74,3.44,'#c9dce4',ref+' / 6400');
      else mark(ref,0,h,0,w*.63,d*.38);
    } else if(cat==='inductor') {
      bit('black',0,.42,0,w,.84,d);
      bit('ferrite',0,h*.55,0,w*.97,h*.9,d*.97);
      for (const sign of [-1,1]) bit('solder',sign*w*.4,.56,0,.2*w,1.12,d*.81);
      mark('R22',0,h,0,5,2.6);
    } else if(ref==='J5'||cat==='conn') {
      const aux=ref==='J5',nx=aux?4:2,nz=aux?2:5,height=aux?8.1:2;
      bit('ceramicBlack',0,height/2,0,w,height,d);
      for(let a=0;a<nx;a++) for(let b=0;b<nz;b++) {
        const px=((a+.5)/nx-.5)*w,pz=((b+.5)/nz-.5)*d;
        bit('port',px,height,pz,.83*w/nx,.03,.81*d/nz,false);
        bit('gold',px,height+.59,pz,.46,1.18,.46);
      }
    } else {
      const long=w>=d;
      let body=ref.startsWith('C')?'ceramic':cat==='osc'?'alloy':'ceramicBlack';
      if(/^D[1-4]$/.test(ref)){
        paints[ref]=new T.MeshBasicMaterial({color:[0x41ff91,0x4bb6ff,0xffad33,0xfffaeb][+ref[1]-1]});
        body=ref;
      }
      bit(body,0,h*.55,0,.88*w,h*.9,.88*d);
      for(const sign of [-1,1])
        bit('solder',long?sign*w*.38:0,.45*h,long?0:sign*d*.38,w*(long?.24:.94),.9*h,d*(long?.94:.24));
    }
    return p;
  });
  for(const batch of buckets.values()) {
    const m=batch.mesh=add(scene,new T.InstancedMesh(batch.geometry,batch.material,batch.items.length));
    m.frustumCulled=false; m.castShadow=m.receiveShadow=true;
    m.instanceMatrix.setUsage(T.DynamicDrawUsage);
    for(let j=0;j<batch.items.length;j++) m.setColorAt(j,new T.Color().setScalar(.83+.23*batch.items[j].p.seed));
  }
  const matrix=new T.Matrix4(),flip=new T.Matrix4().makeRotationX(Math.PI),unit=new T.Vector3();
  let lockedAt=-1;
  return (t,e)=>{
    // Once all parts are seated, re-use the same instance buffers during orbit.
    if(t>=46.45 && e===lockedAt) return parts.length;
    lockedAt=t>=46.45?e:-1;
    let count=0;
    for(const p of parts) {
      const {f,side,start,base}=p;
      if (base) {
        if(t>=40.45) count++;
        continue;
      }
      const u=progress(t,start,start+1.01);
      p.visible=u>0;
      if (!p.visible) continue;
      if(u>=.54) count++;
      const drop=1-smooth(u,0,.54), rebound=Math.max(0,u-.54);
      const bounce=.115*Math.abs(Math.sin(rebound*20))*Math.exp(-rebound*7)*(1-smooth(u,.87,1));
      const y=heights[side>0?0:19]+side*((1.67+p.seed*1.5)*drop+bounce);
      p.pose.makeRotationY(T.MathUtils.degToRad(f.rot));
      if(side<0) p.pose.multiply(flip);
      p.pose.scale(unit.setScalar(smooth(u,0,.175)));
      p.pose.setPosition(x(f.x),y,z(f.y));
    }
    for(const {mesh,items} of buckets.values()) {
      let k=0;
      for(const {p,local} of items) if(p.visible) mesh.setMatrixAt(k++,matrix.multiplyMatrices(p.pose,local));
      mesh.count=k; mesh.visible=k>0;
      if(k) mesh.instanceMatrix.needsUpdate=true;
    }
    for(const {p,panel,local} of labels) {
      panel.visible=p.visible;
      if(p.visible) {
        panel.matrix.multiplyMatrices(p.pose,local);
        panel.matrixWorldNeedsUpdate=true;
      }
    }
    return count;
  };
}

export function createPCB(scene,data,geo) {
  const structure=stack(scene,data,geo), edge=fingers(scene,geo,data.footprints.find(f=>f.ref==='J1')), route=traces(scene,data,geo);
  const vias=barrels(scene,data,geo), paint=artwork(scene,data,geo), mount=smt(scene,data,geo);
  const lit=new Float32Array(data.stackup.length);
  return (t,e,pixels)=>{
    for (const [i,[y,open]] of geo.layers.entries()) geo.heights[i]=T.MathUtils.lerp(y,open,e);
    lit.fill(0);
    if(t>=8 && t<18) lit[Math.floor((t-8)*2)]=1;
    const drawn=route(t,e,lit,pixels), drilled=vias(t,e,lit), placed=mount(t,e);
    structure(t,e,lit); edge(t,e); paint(t,e);
    return {lit,live:{layers:t>=8?20:1,traces:drawn,vias:drilled,parts:placed}};
  };
}
