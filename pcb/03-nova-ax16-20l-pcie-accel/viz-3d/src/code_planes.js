import * as T from 'three';

const smooth=T.MathUtils.smoothstep, lerp=T.MathUtils.lerp;
const mono='Menlo,Consolas,"Liberation Mono",monospace';
const pad=i=>String(i).padStart(2,'0');

function makeTexture(w,h,draw) {
  const canvas=document.createElement('canvas');
  canvas.width=w; canvas.height=h;
  draw(canvas.getContext('2d'));
  const map=new T.CanvasTexture(canvas);
  map.anisotropy=8;
  return map;
}

function python(c,line,x,y) {
  const tokens=line.match(/#.*$|'[^']*'|\d+(?:\.\d+)?|[a-zA-Z_]\w*|\s+|./g);
  tokens.forEach((token,i)=>{
    c.fillStyle=token[0]==='#'?'#99c8d8':token[0]==="'"?'#ffd088':
      /^\d/.test(token)?'#e8a2ff':/^(assert|True|and|False)$/.test(token)?'#f59acb':
      tokens[i+1]==='('?'#57e7ff':tokens[i+1]==='.'?'#8bafff':'#cde5f5';
    c.fillText(token,x,y);
    x+=c.measureText(token).width;
  });
}

const rowHeight=74, first=154;
// Portrait: wrap the active statement on the same 3D panel, keeping its original syntax.
function portrait(chapter,active) {
  const input=chapter.code_lines[active];
  const chunks=[];
  let rest=input;
  while(rest.length>36) {
    const cut=Math.max(20,rest.slice(0,36).search(/[, (][^, (]*$/)+1);
    const n=cut===20?36:cut;
    chunks.push(rest.slice(0,n));rest=rest.slice(n);
  }
  chunks.push(rest);
  const height=531;
  const map=makeTexture(2048,1024,c=>{
    c.font='bold 67px '+mono;c.fillStyle='#87deff';
    c.fillText('</> nova_ax16_20l.py',65,97);
    c.fillStyle='#80ffe4';c.fillText('RUN  '+pad(active+1)+' / '+pad(chapter.code_lines.length),1430,97);
    c.fillStyle='#416178';c.fillRect(0,142,2048,3);
    c.font='600 84px '+mono;
    chunks.forEach((chunk,i)=>python(c,chunk,i?109:66,253+i*101));
  });
  return {map,height,baseline:height-45};
}

function source(chapter,id,active) {
  const lines=chapter.code_lines;
  const compact=id>0, limit=compact?3:lines.length;
  const scroll=T.MathUtils.clamp(active-1,0,lines.length-limit);
  const rows=lines.slice(scroll,scroll+limit);
  const height=first+rowHeight*(limit-1)+55;
  const map=makeTexture(2048,1024,c=>{
    const font=Math.min(compact?46:48, Math.floor(3100/Math.max(...lines.map(l=>l.length))));
    c.fillStyle='#69e8ff';
    c.font='bold 36px '+mono;
    c.fillText('</>',45,61);
    c.font='600 33px '+mono;
    c.fillStyle='#cdeaff';
    c.fillText('nova_ax16_20l.py',142,60);
    c.fillStyle='#6694af';
    c.fillText(' /  '+chapter.id,466,60);
    c.fillStyle='#76f5de';
    c.textAlign='right'; c.fillText('●  RUN   '+pad(active+1)+' / '+pad(lines.length),2000,60);
    c.textAlign='left';
    c.fillStyle='#224457';
    c.fillRect(0,87,2048,2); c.fillRect(113,88,2,height-88);
    rows.forEach((line,j)=>{
      const index=j+scroll, y=first+j*rowHeight;
      c.globalAlpha=index===active?1:index<active?.86:.56;
      c.font='500 32px '+mono;
      c.fillStyle=index===active?'#ffc876':'#80a7bd';
      c.fillText(pad(index+1),42,y);
      c.font='600 '+font+'px '+mono;
      python(c,line,147,y);
    });
    c.globalAlpha=1;
    c.fillStyle='#53eeff';
    for(const x of [0,2048]) for(const y of [0,height]){
      c.fillRect(x,y,x?-53:53,y?-5:5);
      c.fillRect(x,y,x?-5:5,y?-31:31);
    }
  });
  return {map,height,baseline:first+(active-scroll)*rowHeight};
}

function createScreen(scene){
  const u={script:{value:null},baseline:{value:0},height:{value:0},tick:{value:0},wipe:{value:0}};
  const material=new T.ShaderMaterial({
    uniforms:u,transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true,
    vertexShader:`varying vec2 st; void main(){
      st=vec2(uv.x,1.-uv.y); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
    }`,
    fragmentShader:`
      uniform sampler2D script; uniform float baseline,height,tick,wipe; varying vec2 st;
      float noise(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      void main(){
        vec2 xy=vec2(st.x*2048.,st.y*height);
        float random=noise(floor(xy/vec2(11.,7.)));
        float front=st.x*.82+st.y*.18+.15*random-1.20*wipe;
        if(front<-.046) discard;
        vec4 glyph=texture2D(script,vec2(st.x,1.-xy.y/1024.));
        float r=xy.y-baseline+15.;
        float line=1.-smoothstep(32.,38.,abs(r));
        float cursor=smoothstep(.0,.87,tick)*1.04;
        float spot=exp(-pow(abs(st.x-cursor)*15.,2.));
        float beam=exp(-abs(r-34.)*.2);
        float border=min(min(xy.x,2048.-xy.x),min(xy.y,height-xy.y));
        vec3 ink=mix(vec3(.018,.052,.092),vec3(.038,.134,.179),1.-st.x);
        ink+=line*vec3(.014,.108,.145);
        ink+=vec3(.1,.54,.69)*exp(-border*.24);
        ink+=beam*mix(vec3(.14,.85,1.),vec3(1.,.63,.18),spot)*(.64+spot);
        ink+=vec3(.65,.42,.1)*exp(-xy.x*.078)*line;
        ink=mix(ink,glyph.rgb,glyph.a);
        ink+=vec3(.5,.8,.96)*exp(-abs(front)*47.)*random*min(wipe*50.,1.);
        gl_FragColor=vec4(ink,(.83+.17*glyph.a)*smoothstep(-.045,.0,front));
      }`
  });
  const mesh=new T.Mesh(new T.PlaneGeometry(),material);
  mesh.name='Source / Python • projected onto PCB';
  mesh.renderOrder=15;
  scene.add(mesh);
  // Reuse the same GPU canvas until a line changes; no texture upload on a scan tick.
  let key='';
  return (chapter,index,t,e,top,enabled)=>{
    const {t0,t1,code_lines}=chapter;
    const end=index===5?49.6:t1;
    const cursor=Math.min(.99999,(t-t0)/(end-t0))*code_lines.length;
    const active=Math.floor(cursor);
    const wipe=smooth(t,48.93,50.43);
    const narrow=innerWidth<700 && innerWidth/innerHeight<.95;
    mesh.visible=enabled && wipe<1;
    if(mesh.visible) {
      if(key!==index+'/'+active+'/'+narrow) {
        key=index+'/'+active+'/'+narrow;
        u.script.value?.dispose();
        const src=narrow?portrait(chapter,active):source(chapter,index,active);
        u.script.value=src.map; u.height.value=src.height; u.baseline.value=src.baseline;
      }
      u.tick.value=cursor-active; u.wipe.value=wipe;
      const back=Math.max(smooth(t,7.3,9.8),e);
      const dock=smooth(t,46.88,48.12);
      const smt=smooth(t,38.8,41);
      const width=narrow?lerp(18.4,21.4,e):lerp(14.15,18.7,e);
      mesh.scale.set(width,width*u.height.value/2048,1);
      mesh.rotation.x=-Math.PI/2+lerp(lerp(.13,.58+.25*e,back),.87,dock);
      mesh.position.set(-.8*dock,top+lerp(lerp(.54,.94,back)+smt*.67,.49,dock)+.04*Math.sin(t*1.4),
        lerp(lerp(-.33,-3.12,back)-smt*1.55,5.25,dock));
      if(narrow) {
        mesh.position.set(0,top+lerp(4.55,6.9,e)+5.8*dock,-4.25);
        mesh.rotation.x=-Math.PI/2+.56+.37*e;
      }
    }
    return active;
  };
}

function ruler(scene,stackup,{heights,cx}){
  const holder=new T.Group();
  scene.add(holder);
  const tags=stackup.map(({idx,name,kind,role})=>{
    const side=idx%2===0?-1:1;
    const color={sig:'#61e4ff',gnd:'#5bd9bc',pwr:'#ffb772'}[kind];
    const map=makeTexture(768,92,c=>{
      c.fillStyle='#06121ff0';c.fillRect(0,0,768,92);
      c.fillStyle=color;
      c.fillRect(side===1?0:762,0,6,92);
      c.font='bold 46px '+mono;
      c.fillText('L'+pad(idx+1),27,61);
      c.font='600 41px '+mono;
      c.fillText(name.replace(/(In\d+)\.Cu/,'$1'),143,60);
      c.fillStyle='#c1d7ec';
      c.fillText('· '+(idx===2?'PCIe Gen5 85Ω':role),280,60,466);
    });
    map.colorSpace=T.SRGBColorSpace;
    const number=makeTexture(256,100,c=>{
      c.fillStyle='#071428';c.fillRect(0,0,256,100);
      c.fillStyle=color;c.font='bold 86px '+mono;c.fillText('L'+pad(idx+1),48,82);
    });
    number.colorSpace=T.SRGBColorSpace;
    const mat=new T.SpriteMaterial({map,depthWrite:false,depthTest:false,toneMapped:false});
    const tag=new T.Sprite(mat); tag.name=name; tag.renderOrder=19; holder.add(tag);
    tag.center.set(side===1?0:1,.5);
    const a=side*(cx+.50);
    const link=new T.Line(new T.BufferGeometry().setFromPoints([
      new T.Vector3(side*(cx-.13),0,0),new T.Vector3(a,0,0)]),
      new T.LineBasicMaterial({color,transparent:true,depthWrite:false,depthTest:false}));
    link.renderOrder=18;holder.add(link);
    return {tag,link,a,idx,side,map,number};
  });
  return (e,lit,enabled,camera)=>{
    holder.visible=enabled && e>.57;
    if(!holder.visible) return;
    const narrow=innerWidth<700 && camera.aspect<.95;
    for(const {tag,link,a,idx,side,map,number} of tags) {
      tag.material.map=narrow?number:map;
      const brightness=lit[idx], opacity=smooth(e,.57,.88)*(.84+.16*brightness);
      const z=camera.position.z>0?1.19:-1.19;
      tag.position.set(a,heights[idx],z);
      link.position.set(0,heights[idx],z);
      link.material.opacity=opacity;
      const facing=camera.position.z>0?side:-side;
      tag.center.x=facing===1?0:1;
      tag.material.opacity=opacity;
      tag.material.color.setScalar(.92+brightness*1.8);
      const w=4.68*(.74+.26*e)*(1+.03*brightness);
      if(narrow) tag.scale.set(1.56,.64,1);
      else tag.scale.set(w,w*92/768,1);
    }
  };
}

function dimensions(scene,{cx,cz}){
  const group=new T.Group();
  scene.add(group);
  const map=makeTexture(4096,2048,c=>{
    c.translate(2048,1024);
    c.scale(195,195);
    const rule=(half,h,text)=>{
      c.strokeStyle=c.fillStyle='#70bfd7';
      c.lineWidth=.013;
      c.font='.226px '+mono;
      c.textAlign='center';
      c.fillText(text,0,h+.067);
      c.beginPath();
      for(const sign of [-1,1]){
        c.moveTo(1.08*sign,h); c.lineTo(sign*half,h);
        c.moveTo(sign*half,h-.49); c.lineTo(sign*half,h+.16);
        c.moveTo(sign*half,h); c.lineTo(sign*(half-.13),h-.067);
        c.moveTo(sign*half,h); c.lineTo(sign*(half-.13),h+.067);
        for(let k=1;k<half*10-10;k++){
          const a=sign*(half-k*.1);
          c.moveTo(a,h); c.lineTo(a,h-(k%10?.036:.096));
        }
      }
      c.stroke();
    };
    rule(cx,cz+.64,'167.65 mm');
    c.rotate(-Math.PI/2);
    rule(cz,cx+.64,'68.90 mm');
  });
  map.colorSpace=T.SRGBColorSpace;
  const mesh=new T.Mesh(new T.PlaneGeometry(4096/195,2048/195),
    new T.MeshBasicMaterial({map,transparent:true,depthWrite:false,toneMapped:false}));
  mesh.rotation.x=-Math.PI/2;mesh.renderOrder=10;
  group.add(mesh);
  return (t,enabled)=>{
    group.visible=enabled && t<8.9;
    mesh.material.opacity=.94*(1-smooth(t,7.7,8.9));
  };
}

export function createCodePlanes(scene,stackup,geo) {
  const screen=createScreen(scene), tags=ruler(scene,stackup,geo), dims=dimensions(scene,geo);
  return (chapter,id,t,e,lit,enabled,camera)=>{
    const line=screen(chapter,id,t,e,geo.heights[0],enabled);
    tags(e,lit,enabled,camera); dims(t,enabled);
    return line;
  };
}
