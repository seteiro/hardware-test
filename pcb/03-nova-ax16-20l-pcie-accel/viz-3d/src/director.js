import * as T from 'three';
import { OrbitControls } from '../vendor/OrbitControls.js';

const smooth=T.MathUtils.smoothstep, mix=T.MathUtils.lerp;
const rad=T.MathUtils.degToRad;

function studio(renderer) {
  const room=new T.Scene();
  room.background=new T.Color(0x324865);
  const panel=new T.PlaneGeometry();
  function light(x,y,z,w,h,color,power){
    const mat=new T.MeshBasicMaterial({color:new T.Color(color).multiplyScalar(power),
      side:T.DoubleSide,toneMapped:false});
    const m=new T.Mesh(panel,mat);
    m.position.set(x,y,z); m.scale.set(w,h,1); m.lookAt(0,0,0);
    room.add(m);
  }
  light(-3,5,2,5,4,0xfff7e7,4);
  light(4,1,-3,2,6,0x9acdff,5);
  light(0,3,-5,8,.9,0xeffbff,7);
  light(2,-3,3,6,2,0x9fb1d5,1.1);
  light(-6,0,0,.7,6,0xc3f8ff,5);
  light(0,1,6,7,1.1,0xffffff,2.2);
  const pmrem=new T.PMREMGenerator(renderer);
  const rt=pmrem.fromScene(room,.025,.1,40);
  pmrem.dispose(); panel.dispose();
  room.children.forEach(o=>o.material.dispose());
  return rt.texture;
}

function deck(scene) {
  const u={intensity:{value:1}};
  const grid=new T.Mesh(new T.PlaneGeometry(180,180),new T.ShaderMaterial({
    transparent:true,depthWrite:false,uniforms:u,
    vertexShader:`varying vec2 p;
      void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec2 p;uniform float intensity;
      float pen(vec2 v,float w){
        vec2 d=abs(fract(v-.5)-.5)/max(vec2(1.e-5),fwidth(v));
        return 1.-smoothstep(.0,w,min(d.x,d.y));
      }
      void main(){
        float r=length(p*vec2(.69,1.));
        vec2 d=abs(fract(p*.5-.5)-.5);
        float plus=(1.-smoothstep(.02,.05,max(d.x,d.y)))*pen(p*.5,1.6);
        float major=pen(p,1.18);
        float fine=pen(p*10.,.95)*(1.-smoothstep(.27,.6,length(fwidth(p*10.))));
        float opacity=.036*fine+.13*major+.42*plus;
        gl_FragColor=vec4(.24,.65,.82,opacity*intensity*exp(-.0053*r*r));
      }`
  }));
  grid.rotation.x=-Math.PI/2; grid.renderOrder=-3; scene.add(grid);
  const shadow=new T.Mesh(new T.PlaneGeometry(28,16),new T.ShaderMaterial({
    transparent:true,depthWrite:false,
    uniforms:{strength:{value:0}},
    vertexShader:`varying vec2 p; void main(){p=uv-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`uniform float strength;varying vec2 p;
      void main(){ vec2 q=p*p;gl_FragColor=vec4(.001,.007,.018,strength*exp(-dot(q*q,vec2(89.,210.)))); }`
  }));
  shadow.rotation.x=-Math.PI/2;shadow.renderOrder=-2;scene.add(shadow);
  return (t,e)=>{
    grid.position.y=-.48-4.62*e;
    shadow.position.y=grid.position.y+.005;
    shadow.material.uniforms.strength.value=(.3+.48*smooth(t,39,43))*(1-.65*e);
    u.intensity.value=(1-.39*e)*(1-.68*smooth(t,46,51));
  };
}

export function createDirector(scene,renderer,camera) {
  scene.environment=studio(renderer);
  scene.environmentIntensity=.84;
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  const key=new T.DirectionalLight(0xd6f3ff,2.04);
  key.position.set(-6.5,12.5,-5);
  key.castShadow=true;
  Object.assign(key.shadow.camera,{left:-11,right:11,top:9,bottom:-9,near:1,far:36});
  key.shadow.mapSize.set(2048,2048);
  key.shadow.normalBias=.009; key.shadow.bias=-.00014;
  const rim=new T.DirectionalLight(0x85bdff,1.82);
  rim.position.set(3,3,-10);
  const fill=new T.DirectionalLight(0xcbf6ff,.8);
  fill.position.set(-4,2,6);
  const strip=new T.PointLight(0xffeed2,0,24);
  const blue=new T.PointLight(0x91cfff,0,20);
  blue.position.set(-8,4,-4.6);
  scene.add(key,rim,fill,strip,blue,new T.HemisphereLight(0xc1e8ff,0x8a9ebc,.43));
  const floor=deck(scene);
  const orbit=new OrbitControls(camera,renderer.domElement);
  orbit.minDistance=1.1; orbit.maxDistance=120;
  orbit.enableDamping=false;
  const cold=new T.Color(0xd6f3ff), warm=new T.Color(0xffdfb9);
  const target=new T.Vector3();
  function update(t,e,director,controls) {
    floor(t,e);
    const hero=smooth(t,47,51.4);
    key.color.lerpColors(cold,warm,hero);
    key.castShadow=t>=40;
    strip.position.set(mix(-6,6,smooth(t,46,56)),4.9,5.1);
    strip.intensity=34*hero;
    blue.intensity=37*hero;
    scene.environmentRotation.y=hero*.73;
    if(!director) return;
    // Pose is a pure function of show time. One complete orbit ends on the port side.
    const settle=smooth(t,38.8,41), board=smooth(t,7.8,12)*(1-settle);
    const turn=smooth(t,49.8,56);
    const yaw=rad(mix(-14+11*smooth(t,0,7)+board*(4+13*Math.sin((t-16)*.22))-9*settle,-29,hero)-360*turn);
    const docking=smooth(t,46.8,48.3)*(1-smooth(t,48.65,50.9))*(1-e);
    const route=smooth(t,17.2,21)*(1-smooth(t,28.9,32));
    const base=mix(55+6*Math.sin(t*.26),23+3*Math.sin(t*.22)+8*route,e);
    const pitch=rad(mix(mix(base,19+4*Math.cos(turn*2*Math.PI),hero*(1-e)),14,docking));
    const stack=smooth(e,.08,.82);
    const narrow=innerWidth<700 && camera.aspect<.95;
    const wide=narrow?mix(21.2,25.4,stack):mix(23.7,32.3,stack);
    const high=mix(mix(11.75,13.45,settle),19.8+.48*route,e);
    const heroHigh=11.2+1.8*Math.sin(turn*Math.PI)**2;
    const height=mix(mix(high,heroHigh,hero*(1-e)),21.7,docking);
    const width=mix(mix(wide,24.7,hero*(1-e)),33.5,docking);
    const safety=controls ? Math.max(1, .81/(1-153/Math.max(450,innerHeight))) : 1;
    const padding=controls ? .058+.04*stack : 0;
    const span=Math.max(height*safety*(1+padding),width/camera.aspect);
    const distance=span/(2*Math.tan(rad(camera.fov/2)));
    const center=mix(mix(.02,.99,settle),1.04,hero);
    const lift=narrow?-2.2:controls?Math.min(span,20)*(.024+.019*stack):0;
    target.set(mix(-.47*hero,-1.62,docking),mix(mix(center,1.19,e),2.36,docking)-lift,
      mix(.08,-.44,settle));
    camera.position.set(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),Math.cos(yaw)*Math.cos(pitch))
      .multiplyScalar(distance).add(target);
    camera.lookAt(target);
    orbit.target.copy(target);
  }
  return {update,orbit};
}
