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
      /^\d/.test(token)?'#ec9eff':/^(assert|def|return|for|if|in|and|or|True|False|None|raise)$/.test(token)?'#ff8ec8':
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

  const u={script:{value:map},baseline:{value:0},height:{value:420},tick:{value:0},wipe:{value:0},time:{value:0}};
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
        float scan=0.016*sin(xy.y*0.65 - time*24.0);
        float border=min(min(xy.x,2048.-xy.x),min(xy.y,height-xy.y));
        vec3 ink=mix(vec3(.015,.046,.086),vec3(.034,.124,.172),1.-st.x)+scan;
        ink+=line*vec3(.024,.138,.185);
        ink+=vec3(.12,.58,.75)*exp(-border*.22);
        ink+=beam*mix(vec3(.18,.90,1.),vec3(1.,.68,.22),spot)*(.72+spot*1.15);
        ink+=vec3(.82,.52,.14)*exp(-xy.x*.062)*line;
        ink=mix(ink,glyph.rgb,glyph.a);
        ink+=vec3(.55,.86,1.)*exp(-abs(front)*47.)*random*min(wipe*50.,1.);
        gl_FragColor=vec4(ink,(.86+.14*glyph.a)*smoothstep(-.045,.0,front));
      }`
  });
  const mesh=new T.Mesh(new T.PlaneGeometry(),material);
  mesh.name='Orchestrator / Python • live stream projected onto PCB';
  mesh.renderOrder=15;
  scene.add(mesh);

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

    // Orchestrator badge + live source filename
    ctx.fillStyle='rgba(76, 232, 255, 0.16)';
    ctx.fillRect(36,20,252,44);
    ctx.strokeStyle='#53e8ff';
    ctx.lineWidth=2;
    ctx.strokeRect(36,20,252,44);
    ctx.fillStyle='#72f4ff';
    ctx.font='bold 27px '+mono;
    ctx.fillText('ORCHESTRATOR',56,51);

    const fileLabel=chapter.source_file||'nova_ax16_20l.py';
    ctx.font='600 31px '+mono;
    ctx.fillStyle='#d8f0ff';
    ctx.fillText(fileLabel,314,54);
    ctx.fillStyle='#6698b4';
    ctx.fillText(' / '+chapter.id,314+ctx.measureText(fileLabel).width+10,54);

    // Animated throughput bars + live line counter on header right
    const pulse=0.55+0.45*Math.sin(t*18.0);
    ctx.fillStyle=`rgba(94, 255, 224, ${pulse.toFixed(3)})`;
    ctx.beginPath(); ctx.arc(1512,44,8,0,Math.PI*2); ctx.fill();
    for(let b=0;b<5;b++){
      const bh=10+20*Math.abs(Math.sin(t*14.0+b*1.15));
      ctx.fillStyle=b===4?'#ffb866':'#55e8ff';
      ctx.fillRect(1540+b*13,56-bh,8,bh);
    }
    ctx.fillStyle='#7cf8e2';
    ctx.textAlign='right';
    ctx.font='600 30px '+mono;
    ctx.fillText('STREAM  '+pad(active+1,3)+' / '+pad(lines.length,3),2004,54);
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
    const smoothGlide=scrolling?Math.pow(frac,1.25)*rowH:0;
    const baseIndex=scrolling?active-(visibleRows-1):0;
    const startIdx=Math.max(0,baseIndex-1);
    const endIdx=Math.min(lines.length-1,active);

    const fontSize=narrow?44:36;
    let activeBaselineY=headerH+rowH;

    for(let idx=startIdx;idx<=endIdx;idx++){
      const slot=idx-baseIndex;
      const y=headerH+50+slot*rowH-smoothGlide;
      const isActive=idx===active;
      const topNorm=T.MathUtils.clamp((y-headerH)/(rowH*2.2),0,1);
      const ageAlpha=isActive?1.0:(0.22+0.68*topNorm);

      ctx.globalAlpha=ageAlpha;
      if(isActive){
        ctx.fillStyle='rgba(36, 178, 224, 0.14)';
        ctx.fillRect(128,y-39,W-140,rowH-8);
        ctx.fillStyle='#ffb85c';
        ctx.fillRect(124,y-39,5,rowH-8);
        activeBaselineY=y;
      }

      ctx.font='600 27px '+mono;
      ctx.fillStyle=isActive?'#ffca74':'#6f9ab4';
      ctx.fillText(pad(idx+1,3),38,y);

      ctx.font='600 '+fontSize+'px '+mono;
      const raw=lines[idx];
      const shown=isActive
        ? raw.slice(0,Math.max(2,Math.ceil(Math.min(1,frac*1.45)*raw.length)))
        : raw;
      const endX=python(ctx,shown,154,y,2006);

      if(isActive){
        const blink=0.55+0.45*Math.sin(t*28.0);
        ctx.fillStyle=`rgba(110, 245, 255, ${blink.toFixed(3)})`;
        ctx.fillRect(Math.min(endX+4,1992),y-32,18,38);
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
    return {height:panelH,baseline:activeBaselineY};
  };

  return (chapter,index,t,e,top,enabled)=>{
    const {t0,t1,code_lines}=chapter;
    const end=index===5?49.6:t1;
    const progress=T.MathUtils.clamp((t-t0)/Math.max(0.001,end-t0),0,0.99999);
    const cursor=progress*code_lines.length;
    const active=Math.min(code_lines.length-1,Math.floor(cursor));
    const wipe=smooth(t,48.93,50.43);
    const narrow=innerWidth<700 && innerWidth/innerHeight<.95;
    mesh.visible=enabled && wipe<1;

    if(mesh.visible) {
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
      const width=narrow?lerp(18.0,20.4,e):lerp(12.2,13.6,e);
      mesh.scale.set(width,width*u.height.value/W,1);
      mesh.rotation.x=-Math.PI/2+lerp(lerp(.14,.58+.24*e,back),.87,dock);
      mesh.position.set(
        -.75*dock,
        top+lerp(lerp(.56,.95,back)+smt*.38,.48,dock)+.035*Math.sin(t*1.6),
        lerp(lerp(-.36,-3.22,back)-smt*1.52,5.20,dock)
      );
      if(narrow) {
        mesh.position.set(0,top+lerp(4.55,6.9,e)+5.8*dock,-4.25);
        mesh.rotation.x=-Math.PI/2+.56+.37*e;
      }
    }
    return active;
  };
}

// Multi-Agent Parallel Sub-Agent 3D Holo-Terminals + Glowing 3D Tether Lines
function createSubAgents(scene,subagents,geo){
  if(!subagents || !subagents.length) return ()=>{};

  const SW=1152, SH=420;
  const group=new T.Group();
  group.name='Parallel Sub-Agent Swarm Holo-Terminals';
  scene.add(group);

  // 4-quadrant non-overlapping spatial slots around the 20-layer board
  const slots={
    si:   { side:-1, upper:true,  px:-8.55, pz:-2.25, rotY: 0.25, rotX:-0.26 },
    pi:   { side: 1, upper:true,  px: 8.65, pz:-2.25, rotY:-0.25, rotX:-0.26 },
    dfm:  { side:-1, upper:false, px:-7.25, pz: 4.95, rotY: 0.16, rotX:-0.52 },
    mech: { side: 1, upper:false, px: 7.35, pz: 4.95, rotY:-0.16, rotX:-0.52 },
  };

  const cards=subagents.map((cfg,slotIdx)=>{
    const canvas=document.createElement('canvas');
    canvas.width=SW; canvas.height=SH;
    const ctx=canvas.getContext('2d');
    const map=new T.CanvasTexture(canvas);
    map.anisotropy=8;
    map.minFilter=T.LinearFilter;
    map.magFilter=T.LinearFilter;

    const accentColor=new T.Color(cfg.accent);
    const u={
      tex:{value:map}, wipe:{value:0}, opacity:{value:1},
      tint:{value:accentColor.clone()}, time:{value:0}
    };
    const mat=new T.ShaderMaterial({
      uniforms:u,transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true,
      vertexShader:`varying vec2 st; void main(){
        st=vec2(uv.x,1.-uv.y); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
      fragmentShader:`
        uniform sampler2D tex; uniform float wipe,opacity,time; uniform vec3 tint; varying vec2 st;
        float noise(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
        void main(){
          vec2 xy=vec2(st.x*1152., st.y*420.);
          float rnd=noise(floor(xy/vec2(9.,6.)));
          float front=st.x*.78+st.y*.22+.16*rnd-1.22*wipe;
          if(front<-.045) discard;
          vec4 g=texture2D(tex,vec2(st.x,1.-st.y));
          float border=min(min(xy.x,1152.-xy.x),min(xy.y,420.-xy.y));
          float scan=0.015*sin(xy.y*0.8 - time*26.0);
          vec3 bg=mix(vec3(.014,.040,.076), vec3(.026,.082,.128), 1.-st.x)+scan;
          bg+=tint*0.42*exp(-border*.20);
          vec3 col=mix(bg, g.rgb, g.a);
          col+=tint*1.2*exp(-abs(front)*45.)*rnd*min(wipe*45.,1.);
          gl_FragColor=vec4(col, opacity*(.84+.16*g.a)*smoothstep(-.045,.0,front));
        }`
    });
    const panelW=6.15, panelH=panelW*(SH/SW);
    const mesh=new T.Mesh(new T.PlaneGeometry(panelW,panelH),mat);
    mesh.name='SubAgent / '+cfg.badge;
    mesh.renderOrder=16;
    group.add(mesh);

    // 3D glowing tether line from card corner to real PCB subsystem coordinate
    const lineGeo=new T.BufferGeometry().setFromPoints([new T.Vector3(),new T.Vector3(),new T.Vector3()]);
    const lineMat=new T.LineBasicMaterial({color:accentColor.clone(),transparent:true,opacity:0.65,depthWrite:false});
    const tether=new T.Line(lineGeo,lineMat);
    tether.renderOrder=13;
    group.add(tether);

    // Target beacon dot on the PCB surface
    const dotMat=new T.MeshBasicMaterial({color:accentColor.clone(),transparent:true,opacity:0.9,depthWrite:false,toneMapped:false});
    const dot=new T.Mesh(new T.SphereGeometry(0.11,12,12),dotMat);
    dot.renderOrder=17;
    group.add(dot);

    const slot=slots[cfg.id]||slots.si;
    // Convert anchor_mm (KiCad mm) to Three.js world XZ using geo.cx / geo.cz
    const ax=cfg.anchor_mm[0]*0.1-geo.cx;
    const az=cfg.anchor_mm[1]*0.1-geo.cz;

    let lastKey='';

    const drawCard=(t,state,statusColor,cursor)=>{
      const lines=cfg.lines;
      const active=Math.min(lines.length-1,Math.floor(cursor));
      const frac=cursor-active;
      const visibleRows=4;
      const headerH=70;
      const rowH=78;

      ctx.clearRect(0,0,SW,SH);

      // Header accent bar
      ctx.fillStyle=statusColor;
      ctx.fillRect(0,0,SW,5);

      // Agent badge pill
      ctx.fillStyle='rgba(8, 22, 38, 0.85)';
      ctx.fillRect(22,16,320,42);
      ctx.strokeStyle=statusColor;
      ctx.lineWidth=2.5;
      ctx.strokeRect(22,16,320,42);

      // Pulsing status LED
      const pulse=state==='FAIL'?(0.35+0.65*Math.abs(Math.sin(t*22))):(0.6+0.4*Math.sin(t*14+slotIdx));
      ctx.fillStyle=statusColor;
      ctx.globalAlpha=pulse;
      ctx.beginPath(); ctx.arc(46,37,8,0,Math.PI*2); ctx.fill();
      ctx.globalAlpha=1;

      ctx.font='bold 27px '+mono;
      ctx.fillStyle=statusColor;
      ctx.fillText(cfg.badge,68,46);

      // Filename
      ctx.font='600 24px '+mono;
      ctx.fillStyle='#9fc7df';
      ctx.fillText(cfg.file,362,46,450);

      // Right-hand live state pill (AUDITING / FAIL / PATCHING / CAD PASS)
      const label=state==='FAIL'?'▲ REV04 FAIL':state==='PATCH'?'⚡ PATCHING':state==='PASS'?(cfg.id==='mech'?'✓ 0 COLLISIONS':'✓ CAD PASS'):'● AUDITING';
      ctx.textAlign='right';
      ctx.font='bold 26px '+mono;
      ctx.fillStyle=statusColor;
      ctx.fillText(label,SW-26,46);
      ctx.textAlign='left';

      // Divider
      ctx.fillStyle='rgba(110, 180, 210, 0.28)';
      ctx.fillRect(0,headerH,SW,2);

      // Clipped 4-row continuous scrolling stream
      ctx.save();
      ctx.beginPath();
      ctx.rect(0,headerH+4,SW,SH-headerH-12);
      ctx.clip();

      const scrolling=active>=visibleRows-1;
      const glide=scrolling?Math.pow(frac,1.2)*rowH:0;
      const baseIndex=scrolling?active-(visibleRows-1):0;
      const startIdx=Math.max(0,baseIndex-1);

      for(let idx=startIdx;idx<=active;idx++){
        const s=idx-baseIndex;
        const y=headerH+56+s*rowH-glide;
        const isActive=idx===active;
        const topFade=T.MathUtils.clamp((y-headerH)/(rowH*1.8),0,1);
        ctx.globalAlpha=isActive?1.0:(0.24+0.68*topFade);

        if(isActive){
          ctx.fillStyle=state==='FAIL'?'rgba(255, 78, 106, 0.22)':state==='PASS'?'rgba(75, 245, 184, 0.14)':'rgba(65, 195, 245, 0.13)';
          ctx.fillRect(14,y-42,SW-28,rowH-12);
          ctx.fillStyle=statusColor;
          ctx.fillRect(14,y-42,6,rowH-12);
        }

        ctx.font='600 24px '+mono;
        ctx.fillStyle=isActive?statusColor:'#6b95b0';
        ctx.fillText(pad(idx+1,2),32,y);

        ctx.font='600 29px '+mono;
        const raw=lines[idx];
        const shown=isActive
          ? raw.slice(0,Math.max(2,Math.ceil(Math.min(1,frac*1.45)*raw.length)))
          : raw;
        const endX=python(ctx,shown,86,y,SW-38);

        if(isActive){
          const blink=0.5+0.5*Math.sin(t*30+slotIdx*2);
          ctx.fillStyle=statusColor;
          ctx.globalAlpha=blink;
          ctx.fillRect(Math.min(endX+4,SW-30),y-28,15,34);
          ctx.globalAlpha=1;
        }
      }
      ctx.restore();
      ctx.globalAlpha=1;

      // Corner reticles
      ctx.fillStyle=statusColor;
      for(const x of [0,SW]) for(const y of [0,SH]){
        ctx.fillRect(x,y,x?-34:34,y?-4:4);
        ctx.fillRect(x,y,x?-4:4,y?-24:24);
      }
      map.needsUpdate=true;
    };

    return {cfg,slot,mesh,tether,lineGeo,lineMat,dot,dotMat,u,accentColor,ax,az,panelW,panelH,drawCard,getKey:()=>lastKey,setKey:k=>{lastKey=k;}};
  });

  const tmpColor=new T.Color();
  const failColor=new T.Color('#ff4e6a');
  const patchColor=new T.Color('#ffbe55');
  const passColor=new T.Color('#4bf5b8');

  return (t,e,enabled,camera)=>{
    const narrow=innerWidth<700 && camera.aspect<.95;
    const wipe=smooth(t,48.55,50.05);
    group.visible=enabled && !narrow && wipe<1;
    if(!group.visible) return;

    const top=geo.heights[0], bottom=geo.heights[geo.heights.length-1];
    const smt=smooth(t,38.8,41.2);
    const dock=smooth(t,46.6,48.2);
    const exp=e; // 0..1

    for(let i=0;i<cards.length;i++){
      const c=cards[i];
      const {cfg,slot}=c;
      const spawn=smooth(t,cfg.spawn_t,cfg.spawn_t+0.75);
      const vis=spawn>0.01 && wipe<1;
      c.mesh.visible=vis;
      c.tether.visible=vis && spawn>0.25 && wipe<0.8;
      c.dot.visible=c.tether.visible;
      if(!vis) continue;

      // Determine authentic Red-Team state from real Rev 0.4 -> 0.5 -> 0.6 audit timeline
      let state='AUDIT';
      if(cfg.fail_window[0]>=0 && t>=cfg.fail_window[0] && t<cfg.fail_window[1]) state='FAIL';
      else if(t>=cfg.patch_window[0] && t<cfg.patch_window[1]) state='PATCH';
      else if(t>=cfg.pass_t) state='PASS';

      const statusHex=state==='FAIL'?'#ff4e6a':state==='PATCH'?'#ffbe55':state==='PASS'?'#4bf5b8':cfg.accent;
      tmpColor.set(statusHex);
      c.u.tint.value.copy(tmpColor);
      c.lineMat.color.copy(tmpColor);
      c.dotMat.color.copy(tmpColor);

      // Compute fast continuous code cursor synced to agent active lifetime
      const activeDur=Math.max(1.0, 49.0-cfg.spawn_t);
      const prog=T.MathUtils.clamp((t-cfg.spawn_t)/activeDur, 0, 0.99999);
      const cursor=prog*cfg.lines.length;

      const key=state+'/'+Math.round(t*90);
      if(key!==c.getKey()){
        c.setKey(key);
        c.drawCard(t,state,statusHex,cursor);
      }
      c.u.wipe.value=wipe;
      c.u.time.value=t;
      c.u.opacity.value=spawn;

      // Dynamic 3D placement: 100% inside 1080p frame & clear of HUD / L01-L20 / Orchestrator across all 6 chapters
      const bob=0.04*Math.sin(t*1.8+i*1.7);
      let px,py,pz,rx,ry;
      if(slot.upper){
        // Upper-left (SI) & Upper-right (PI): tucked cleanly between HUD & L01/L02, pulling inward on closeups
        px=slot.side*lerp(lerp(6.8, 10.1, exp), 8.45, smt)+slot.side*1.2*dock;
        py=top+lerp(lerp(1.10, 1.28, exp), 1.38, smt)+bob+0.35*dock;
        pz=lerp(lerp(-3.0, -3.55, exp), -3.75, smt);
        rx=lerp(-0.20, -0.16, exp);
        ry=slot.side*-0.24;
      } else {
        // Front-left (DFM) & Front-right (MECH): cleanly inside bottom corners, stepping wide on Ch6 dock
        px=slot.side*lerp(lerp(5.9, 8.1, exp), 6.8, smt)+slot.side*2.1*dock;
        py=bottom+lerp(lerp(0.18, -0.35, exp), 0.16, smt)+bob+0.25*dock;
        pz=lerp(lerp(4.35, 5.05, exp), 4.18, smt)-0.75*dock;
        rx=lerp(-0.56, -0.40, exp);
        ry=slot.side*-0.16;
      }

      const closeupScale=lerp(0.76, 0.96, exp);
      const popScale=(0.82+0.18*spawn)*closeupScale;
      c.mesh.scale.setScalar(popScale);
      c.mesh.position.set(px,py,pz);
      c.mesh.rotation.set(rx,ry,0,'YXZ');

      // Update glowing 3D tether from card inner edge to real PCB layer anchor
      const ay=geo.heights[Math.min(geo.heights.length-1,cfg.layer_idx)]+0.06;
      const sx=px-slot.side*(c.panelW*0.42*popScale);
      const sy=py+(slot.upper?-c.panelH*0.42*popScale:c.panelH*0.36*popScale);
      const sz=pz+(slot.upper?0.15:-0.2);
      const mx=lerp(sx,c.ax,0.52);
      const my=lerp(sy,ay,0.35)+(slot.upper?0.25:0.15);
      const mz=lerp(sz,c.az,0.52);

      const posAttr=c.lineGeo.attributes.position;
      posAttr.setXYZ(0,sx,sy,sz);
      posAttr.setXYZ(1,mx,my,mz);
      posAttr.setXYZ(2,c.ax,ay,c.az);
      posAttr.needsUpdate=true;
      c.lineMat.opacity=(0.55+0.25*(state==='FAIL'?1:0))*spawn*(1-wipe);

      c.dot.position.set(c.ax,ay,c.az);
      const dotPulse=1.0+0.35*Math.sin(t*(state==='FAIL'?20:9)+i);
      c.dot.scale.setScalar(dotPulse*spawn);
      c.dotMat.opacity=0.92*spawn*(1-wipe);
    }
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

export function createCodePlanes(scene,stackup,geo,subagents=[]) {
  const screen=createScreen(scene);
  const swarm=createSubAgents(scene,subagents,geo);
  const tags=ruler(scene,stackup,geo);
  const dims=dimensions(scene,geo);
  return (chapter,id,t,e,lit,enabled,camera)=>{
    const line=screen(chapter,id,t,e,geo.heights[0],enabled);
    swarm(t,e,enabled,camera);
    tags(e,lit,enabled,camera);
    dims(t,enabled);
    return line;
  };
}
