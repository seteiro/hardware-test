import * as T from 'three';
import { loadGLB, mountMechanics } from './glb_loader.js';
import { createDirector } from './director.js';
import { createAudio } from './audio.js';
import { createPCB, coordinates, autoExplode } from './pcb_scene.js';
import { createCodePlanes } from './code_planes.js';

const $=id=>document.getElementById(id);
const record=new URLSearchParams(location.search).get('record')==='1';
const format=n=>n.toLocaleString('en-US');
const timestamp=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
async function json(url){
  const res=await fetch(url);
  if (!res.ok) throw new Error(url+' HTTP '+res.status);
  return res.json();
}

async function boot(){
  const [data,timeline,subagentsData,assembly]=await Promise.all([
    json('./data/pcb_20l.json'),json('./data/build_timeline.json'),
    json('./data/subagents_stream.json'),loadGLB('./assets/nova_ax16_mech_rev06.glb')
  ]);
  const {duration_s:duration,chapters}=timeline;
  const renderer=new T.WebGLRenderer({canvas:$('stage'),alpha:true,antialias:true,
    preserveDrawingBuffer:record,powerPreference:'high-performance'});
  renderer.setClearColor(0,0);
  renderer.toneMapping=T.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.08;
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(33,1,.075,300);
  const director=createDirector(scene,renderer,camera);
  const audio=createAudio(), geo=coordinates(data), board=createPCB(scene,data,geo);
  const planes=createCodePlanes(scene,data.stackup,geo,subagentsData.subagents);
  const dock=mountMechanics(assembly,geo);
  scene.add(assembly);
  const modes={code:true,mech:true,director:true,audio:false};
  let t=0,playing=!record,manual=null,e=0,current=-1,line=0,live={},dirty=true;
  let controlsVisible=!record,hudVisible=true;
  let glbMeshes=0;
  assembly.traverse(o=>{if(o.isMesh) glbMeshes++;});
  const counts={layers:data.stackup.length,segments:data.segments.length,traces:data.segments.length,
    vias:data.vias.length,vippo:data.vias.filter(v=>v[5]).length,backdrills:data.vias.filter(v=>v[6]>=0).length,
    footprints:data.footprints.length,parts:data.footprints.length,edgeSegments:data.board.edge_segs.length,
    nets:data.stats.nets,glbMeshes,drc:data.stats.drc_violations};
  // Geometry is the source of truth. The supplied timeline text predates the routing export.
  const headings=['Substrate & PCIe Gen5 x16 gold fingers','20-layer symmetric copper stackup',
    format(counts.traces)+' high-speed copper traces',
    format(counts.vias)+' vias · '+format(counts.vippo)+' VIPPO · '+counts.backdrills+' backdrills',
    'Lamination & '+counts.parts+'-component SMT placement','CNC heatsink assembly'];
  const links=chapters.map(({t0},i)=>{
    const button=document.createElement('button');
    const label=['Outline','Stackup','Routing','Vias','SMT','Assembly'][i];
    button.innerHTML='<span>0'+(i+1)+'</span>'+label;
    button.title=label+' ('+(i+1)+')';
    button.addEventListener('click',()=>seek(t0,playing));
    document.querySelector('nav').append(button);
    if(i>0){
      const tick=document.createElement('i');
      tick.style.left=t0*100/duration+'%'; $('markers').append(tick);
    }
    return button;
  });
  data.net_categories.forEach(({id,color})=>{
    const el=document.createElement('span');
    el.style.setProperty('--net',color);
    el.textContent=['PCIe Gen5','QSFP28','DDR5','Power','GND','Control'][id];
    $('legend').append(el);
  });
  $('seek').max=duration;
  $('duration').textContent=timestamp(duration);
  $('drc').textContent=counts.drc;

  function visibility(){
    $('hud').hidden=!hudVisible;
    $('controls').hidden=!controlsVisible;
    dirty=true;
  }
  function range(input,value){
    input.value=value;
    input.style.setProperty('--progress',(100*value/input.max)+'%');
  }
  function display(idx) {
    if(current!==idx) {
      current=idx;
      const chapter=chapters[idx];
      $('chapter').innerHTML='<b>0'+(idx+1)+'</b>'+headings[idx];
      $('subtitle').textContent=chapter.subtitle.replace(/[\d,]+ Nets/,format(counts.nets)+' Nets');
      $('rev').textContent=chapter.rev;
      $('legend').hidden=idx!==2 && idx!==3;
      links.forEach((b,i)=>{if(i===idx) b.setAttribute('aria-current','step'); else b.removeAttribute('aria-current');});
    }
    for(const [id,value] of Object.entries(live)){
      const label=format(value);
      if($(id).textContent!==label) $(id).textContent=label;
    }
    range($('seek'),t); range($('spread'),e);
    $('clock').textContent=timestamp(t);
    $('auto').toggleAttribute('data-locked',manual!==null);
    $('auto').textContent=manual===null?'Auto':Math.round(e*100)+'%';
  }
  function buttons(){
    $('playIcon').setAttribute('d',playing?'M6 4h4v16H6zM14 4h4v16h-4z':'M7 4 20 12 7 20Z');
    $('play').setAttribute('aria-label',playing?'Pause':'Play');
    for(const id in modes) $(id).setAttribute('aria-pressed',String(modes[id]));
  }
  function draw(){
    const idx=chapters.findLastIndex(c=>c.t0<=t);
    e=manual??autoExplode(t);
    director.update(t,e,modes.director,hudVisible && controlsVisible);
    const pixelScale=2*Math.tan(T.MathUtils.degToRad(camera.fov*.5))/renderer.domElement.height;
    const state=board(t,e,pixelScale);
    live=state.live;
    line=planes(chapters[idx],idx,t,e,state.lit,modes.code,camera);
    dock(t,modes.mech,e);
    display(idx);
    audio.update(t,playing,idx+'/'+line);
    renderer.render(scene,camera);
    dirty=false;
  }
  function resize(){
    const w=innerWidth,h=innerHeight;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
    renderer.setSize(w,h,false);
    camera.aspect=w/h;
    camera.updateProjectionMatrix();
    dirty=true;
  }
  function seek(sec,run=false){
    if(!Number.isFinite(sec)) throw new TypeError('Expected seconds');
    t=T.MathUtils.clamp(sec,0,duration);
    manual=null;
    playing=run && t<duration;
    buttons();draw();last=performance.now();
  }
  function play(){
    if(!playing && t>=duration) {seek(0,true); return;}
    playing=!playing;
    last=performance.now();buttons();dirty=true;
  }
  function mode(name){
    if(name==='free'||name==='interactive'||name==='orbit') modes.director=false;
    else if(name==='director'||name==='auto') {modes.director=true;manual=null;}
    else if(name==='record') {controlsVisible=false;playing=false;modes.director=true;manual=null;visibility();}
    else if(name==='play'||name==='pause') {if(playing!==(name==='play')) play();}
    else throw new RangeError('Expected director, orbit, play, pause or record');
    buttons();draw();
  }
  async function toggle(id){
    if(id==='audio'){
      try { modes.audio=await audio.enable(!modes.audio); }
      catch { modes.audio=false; $('audio').title='Audio unavailable'; }
    } else modes[id]=!modes[id];
    buttons();dirty=true;
  }
  director.orbit.addEventListener('start',()=>{ modes.director=false;buttons(); });
  director.orbit.addEventListener('change',()=>{dirty=true;});
  $('play').onclick=play;
  $('seek').oninput=event=>seek(+event.target.value,playing);
  $('spread').oninput=event=>{manual=+event.target.value;dirty=true;};
  $('auto').onclick=()=>{manual=null;dirty=true;};
  $('hide').onclick=()=>{controlsVisible=!controlsVisible;visibility();};
  for(const id in modes) $(id).onclick=()=>toggle(id);
  window.addEventListener('keydown',event=>{
    if(event.ctrlKey||event.altKey||event.metaKey||event.repeat) return;
    const k=event.key.toLowerCase();
    const id={c:'code',m:'mech',a:'audio',d:'director'}[k];
    if(id) toggle(id);
    else if(k==='h') $('hide').click();
    else if(k===' '){event.preventDefault();play();}
    else if(/^[1-6]$/.test(k)) links[Number(k)-1].click();
  });
  window.addEventListener('resize',resize);
  let last=performance.now();
  function frame(now){
    if(playing) {
      t=Math.min(duration,t+Math.max(0,now-last)/1000);
      if(t>=duration){playing=false;buttons();dirty=true;}
    }
    last=now;
    if(playing || dirty) draw();
    requestAnimationFrame(frame);
  }
  function getStats(){
    let invalidMatrices=0,instances=0;
    scene.updateMatrixWorld(true);
    scene.traverse(o=>{
      if(!o.matrixWorld.elements.every(Number.isFinite)) invalidMatrices++;
      if(o.isInstancedMesh) {
        instances+=o.count;
        if(!o.instanceMatrix.array.every(Number.isFinite)) invalidMatrices++;
      }
    });
    if(!camera.matrixWorld.elements.every(Number.isFinite)||!camera.projectionMatrix.elements.every(Number.isFinite)) invalidMatrices++;
    return {...counts,time:t,duration,chapter:current+1,line:line+1,playing,explode:e,live:{...live},
      layerHeights:Array.from(geo.heights),modes:{...modes},hudVisible,controlsVisible,instances,
      invalidMatrices,drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles,
      mechanicalVisible:assembly.visible,renderer:renderer.capabilities.isWebGL2?'WebGL2':'WebGL'};
  }
  visibility();buttons();resize();draw();
  $('loading').hidden=true;
  window.__novaViz={
    setTime:sec=>seek(sec), getDuration:()=>duration, setHudVisible:v=>{hudVisible=!!v; visibility();draw();},
    setMode:mode,getStats
  };
  last=performance.now();
  requestAnimationFrame(frame);
}

boot().catch(err=>{
  $('loading').textContent='Could not start the visualization. '+err.message;
  console.error(err);
});
