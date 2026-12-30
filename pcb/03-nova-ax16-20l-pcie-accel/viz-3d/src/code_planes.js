import * as T from 'three';

const smooth=T.MathUtils.smoothstep, lerp=T.MathUtils.lerp;
const mono='Menlo,Consolas,"Liberation Mono",monospace';
const pad=(i,w=2)=>String(i).padStart(w,'0');

function makeTexture(w,h,draw) {
  const canvas=document.createElement('canvas');
  canvas.width=w; canvas.height=h;
  draw(canvas.getContext('2d'));
  const map=new T.CanvasTexture(canvas);
  map.anisotropy=8;
  return map;
}

function python(c,line,x,y,maxX=2010) {
  const tokens=line.match(/#.*$|'[^']*'|"[^"]*"|\d+(?:\.\d+)?|[a-zA-Z_]\w*|\s+|./g)||[];
  for(let i=0;i<tokens.length;i++){
    const token=tokens[i];
    c.fillStyle=token[0]==='#'?'#78b8cf':(token[0]==="'"||token[0]==='"')?'#ffd284':
      /^\d/.test(token)?'#ec9eff':/^(assert|def|return|for|if|in|and|or|True|False|None)$/.test(token)?'#ff8ec8':
      tokens[i+1]==='('?'#56ecff':tokens[i+1]==='.'?'#92b8ff':'#d4ecfa';
    const w=c.measureText(token).width;
    if(x+w>maxX) break;
    c.fillText(token,x,y);
    x+=w;
  }
  return x;
}

const W=2048, H=1024;

function createScreen(scene){
  const canvas=document.createElement('canvas');
  canvas.width=W; canvas.height=H;
  const ctx=canvas.getContext('2d');
  const map=new T.CanvasTexture(canvas);
  map.anisotropy=8;
  map.minFilter=T.LinearFilter;
  map.magFilter=T.LinearFilter;

  const u={script:{value:map},baseline:{value:0},height:{value:580},tick:{value:0},wipe:{value:0},time:{value:0}};
  const material=new T.ShaderMaterial({
    uniforms:u,transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true,
    vertexShader:`varying vec2 st; void main(){
      st=vec2(uv.x,1.-uv.y); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
    }`,
    fragmentShader:`
      uniform sampler2D script; uniform float baseline,height,tick,wipe,time; varying vec2 st;
      float noise(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      void main(){
        vec2 xy=vec2(st.x*2048.,st.y*height);
        float random=noise(floor(xy/vec2(11.,7.)));
        float front=st.x*.82+st.y*.18+.15*random-1.20*wipe;
        if(front<-.046) discard;
        vec4 glyph=texture2D(script,vec2(st.x,1.-xy.y/1024.));
        float r=xy.y-baseline+15.;
        float line=1.-smoothstep(24.,32.,abs(r));
        float cursor=smoothstep(.0,.86,tick)*1.04;
        float spot=exp(-pow(abs(st.x-cursor)*11.,2.));
        float beam=exp(-abs(r-26.)*.22);
        float scan=0.018*sin(xy.y*0.65 - time*24.0);
        float border=min(min(xy.x,2048.-xy.x),min(xy.y,height-xy.y));
        vec3 ink=mix(vec3(.015,.046,.086),vec3(.034,.124,.172),1.-st.x)+scan;
        ink+=line*vec3(.024,.138,.185);
        ink+=vec3(.12,.58,.75)*exp(-border*.22);
        ink+=beam*mix(vec3(.18,.90,1.),vec3(1.,.68,.22),spot)*(.72+spot*1.15);
        ink+=vec3(.82,.52,.14)*exp(-xy.x*.062)*line;
        ink=mix(ink,glyph.rgb,glyph.a);
        ink+=vec3(.55,.86,1.)*exp(-abs(front)*47.)*random*min(wipe*50.,1.);
        gl_FragColor=vec4(ink,(.85+.15*glyph.a)*smoothstep(-.045,.0,front));
      }`
  });
  const mesh=new T.Mesh(new T.PlaneGeometry(),material);
  mesh.name='Source / Python • live stream projected onto PCB';
  mesh.renderOrder=15;
  scene.add(mesh);

  // Subtle 3D substrate live KiCad stream strip along the PCB front edge
  const rCanvas=document.createElement('canvas');
  rCanvas.width=2048; rCanvas.height=128;
  const rCtx=rCanvas.getContext('2d');
  const rMap=new T.CanvasTexture(rCanvas);
  rMap.anisotropy=8;
  const rMat=new T.MeshBasicMaterial({map:rMap,transparent:true,depthWrite:false,side:T.DoubleSide,toneMapped:false});
  const ribbon=new T.Mesh(new T.PlaneGeometry(16.4,1.02),rMat);
  ribbon.name='Live KiCad S-expr stream ribbon';
  ribbon.rotation.x=-Math.PI/2;
  ribbon.renderOrder=14;
  scene.add(ribbon);

  let lastDrawKey='';
  const drawStream=(chapter,index,t,cursor,narrow)=>{
    const lines=chapter.code_lines;
    const active=Math.min(lines.length-1,Math.floor(cursor));
    const frac=cursor-active;
    const visibleRows=narrow?4:5;
    const headerH=82;
    const rowH=narrow?108:62;
    const panelH=headerH+visibleRows*rowH+26;

    ctx.clearRect(0,0,W,H);

    // Header bar
    const fileLabel=chapter.source_file||'nova_ax16_20l.py';
    ctx.fillStyle='#63eeff';
    ctx.font='bold 34px '+mono;
    ctx.fillText('</>',42,57);
    ctx.font='600 32px '+mono;
    ctx.fillStyle='#d8f0ff';
    ctx.fillText(fileLabel,136,57);
    ctx.fillStyle='#6698b4';
    ctx.fillText(' / '+chapter.id,136+ctx.measureText(fileLabel).width+10,57);

    // Animated throughput bars + live line counter on header right
    const pulse=0.55+0.45*Math.sin(t*18.0);
    ctx.fillStyle=`rgba(94, 255, 224, ${pulse.toFixed(3)})`;
    ctx.beginPath(); ctx.arc(1512,46,9,0,Math.PI*2); ctx.fill();
    for(let b=0;b<5;b++){
      const bh=10+20*Math.abs(Math.sin(t*14.0+b*1.15));
      ctx.fillStyle=b===4?'#ffb866':'#55e8ff';
      ctx.fillRect(1540+b*13,58-bh,8,bh);
    }
    ctx.fillStyle='#7cf8e2';
    ctx.textAlign='right';
    ctx.font='600 31px '+mono;
    ctx.fillText('STREAM  '+pad(active+1,3)+' / '+pad(lines.length,3),2004,57);
    ctx.textAlign='left';

    // Dividers
    ctx.fillStyle='#244b61';
    ctx.fillRect(0,headerH,W,2);
    ctx.fillRect(124,headerH+1,2,panelH-headerH-1);

    // Clipped continuous sub-pixel scrolling code region
    ctx.save();
    ctx.beginPath();
    ctx.rect(0,headerH+3,W,panelH-headerH-8);
    ctx.clip();

    const scrolling=active>=visibleRows-1;
    // Smooth sub-pixel upward glide as active line progresses
    const smoothGlide=scrolling?Math.pow(frac,1.25)*rowH:0;
    const baseIndex=scrolling?active-(visibleRows-1):0;
    const startIdx=Math.max(0,baseIndex-1);
    const endIdx=Math.min(lines.length-1,active);

    const fontSize=narrow?44:37;
    let activeBaselineY=headerH+rowH;

    for(let idx=startIdx;idx<=endIdx;idx++){
      const slot=idx-baseIndex; // -1..visibleRows-1
      const y=headerH+52+slot*rowH-smoothGlide;
      const isActive=idx===active;
      // Fade old lines softly as they approach the top edge
      const topNorm=T.MathUtils.clamp((y-headerH)/(rowH*2.2),0,1);
      const ageAlpha=isActive?1.0:(0.22+0.68*topNorm);

      ctx.globalAlpha=ageAlpha;
      // Subtle highlight band behind the active streaming line
      if(isActive){
        ctx.fillStyle='rgba(36, 178, 224, 0.14)';
        ctx.fillRect(128,y-41,W-140,rowH-8);
        ctx.fillStyle='#ffb85c';
        ctx.fillRect(124,y-41,5,rowH-8);
        activeBaselineY=y;
      }

      // Line number
      ctx.font='600 28px '+mono;
      ctx.fillStyle=isActive?'#ffca74':'#6f9ab4';
      ctx.fillText(pad(idx+1,3),38,y);

      // Source line (active line rapidly types across with glowing block caret)
      ctx.font='600 '+fontSize+'px '+mono;
      const raw=lines[idx];
      const shown=isActive
        ? raw.slice(0,Math.max(2,Math.ceil(Math.min(1,frac*1.45)*raw.length)))
        : raw;
      const endX=python(ctx,shown,154,y,2006);

      if(isActive){
        // Glowing block caret at typing head
        const blink=0.55+0.45*Math.sin(t*28.0);
        ctx.fillStyle=`rgba(110, 245, 255, ${blink.toFixed(3)})`;
        ctx.fillRect(Math.min(endX+4,1992),y-33,18,40);
      }
    }
    ctx.restore();
    ctx.globalAlpha=1;

    // Corner reticles
    ctx.fillStyle='#58f0ff';
    for(const x of [0,W]) for(const y of [0,panelH]){
      ctx.fillRect(x,y,x?-54:54,y?-5:5);
      ctx.fillRect(x,y,x?-5:5,y?-32:32);
    }

    map.needsUpdate=true;

    // Draw high-speed PCB-edge S-expression ticker ribbon
    rCtx.clearRect(0,0,2048,128);
    rCtx.fillStyle='rgba(4, 15, 28, 0.72)';
    rCtx.fillRect(0,18,2048,92);
    rCtx.fillStyle='#35c9e8';
    rCtx.fillRect(0,18,2048,2);
    rCtx.fillRect(0,108,2048,2);
    rCtx.font='600 32px '+mono;
    const prev=lines[Math.max(0,active-1)]||'';
    const curr=lines[active]||'';
    const next=lines[Math.min(lines.length-1,active+1)]||'';
    const ticker=`  ▸ ${prev}    ///    ⚡ ${curr}    ///    ${next}    ///    ${prev}`;
    const scrollPx=((t*460)%1400);
    rCtx.save();
    rCtx.beginPath(); rCtx.rect(16,20,2016,88); rCtx.clip();
    python(rCtx,ticker,20-scrollPx,76,3600);
    rCtx.restore();
    rMap.needsUpdate=true;

    return {height:panelH,baseline:activeBaselineY};
  };

  return (chapter,index,t,e,top,bottom,enabled)=>{
    const {t0,t1,code_lines}=chapter;
    const end=index===5?49.6:t1;
    const progress=T.MathUtils.clamp((t-t0)/Math.max(0.001,end-t0),0,0.99999);
    const cursor=progress*code_lines.length;
    const active=Math.min(code_lines.length-1,Math.floor(cursor));
    const wipe=smooth(t,48.93,50.43);
    const narrow=innerWidth<700 && innerWidth/innerHeight<.95;
    mesh.visible=enabled && wipe<1;
    ribbon.visible=enabled && t>8.4 && t<47.5;

    if(mesh.visible) {
      // Quantize to 120Hz so deterministic seeks & 60fps capture always redraw smoothly
      const drawKey=index+'/'+Math.round(t*120)+'/'+narrow;
      if(drawKey!==lastDrawKey){
        lastDrawKey=drawKey;
        const {height,baseline}=drawStream(chapter,index,t,cursor,narrow);
        u.height.value=height; u.baseline.value=baseline;
      }
      u.tick.value=cursor-active;
      u.wipe.value=wipe;
      u.time.value=t;

      const back=Math.max(smooth(t,7.3,9.8),e);
      const dock=smooth(t,46.88,48.12);
      const smt=smooth(t,38.8,41);
      const width=narrow?lerp(18.0,20.4,e):lerp(13.2,16.1,e);
      mesh.scale.set(width,width*u.height.value/W,1);
      mesh.rotation.x=-Math.PI/2+lerp(lerp(.14,.58+.24*e,back),.87,dock);
      mesh.position.set(
        -.75*dock,
        top+lerp(lerp(.56,.90,back)+smt*.38,.48,dock)+.035*Math.sin(t*1.6),
        lerp(lerp(-.36,-3.18,back)-smt*1.52,5.20,dock)
      );
      if(narrow) {
        mesh.position.set(0,top+lerp(4.55,6.9,e)+5.8*dock,-4.25);
        mesh.rotation.x=-Math.PI/2+.56+.37*e;
      }
    }

    if(ribbon.visible){
      ribbon.position.set(0, bottom-0.14, 4.92);
      const fadeIn=smooth(t,8.4,9.6), fadeOut=1-smooth(t,46.2,47.5);
      rMat.opacity=0.76*fadeIn*fadeOut;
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
    const line=screen(chapter,id,t,e,geo.heights[0],geo.heights[geo.heights.length-1],enabled);
    tags(e,lit,enabled,camera); dims(t,enabled);
    return line;
  };
}
