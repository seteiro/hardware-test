// Synchronized Public Domain Dvorak New World Symphony (4th mvt) BGM + subtle contact impulses.
// No audio requests or AudioContext are made before a user gesture.
export function createAudio(){
  let ctx, bus, hum, shimmer, bgm, last=-1, prevLine='', lastTap=-1, enabled=false;
  const ramp=(node,v,tau=.026)=>node.gain.setTargetAtTime(v,ctx.currentTime,tau);
  function start(){
    const Audio=window.AudioContext||window.webkitAudioContext;
    if(!Audio) return false;
    ctx=new Audio();
    bus=ctx.createGain();bus.gain.value=0;bus.connect(ctx.destination);
    hum=ctx.createGain();hum.gain.value=0;hum.connect(bus);
    for(const hz of [60,120,180.4]){
      const o=ctx.createOscillator();
      o.frequency.value=hz;
      const amp=ctx.createGain();amp.gain.value=60/hz;
      o.connect(amp).connect(hum);o.start();
    }
    const buffer=ctx.createBuffer(1,ctx.sampleRate,ctx.sampleRate);
    const data=buffer.getChannelData(0);
    for(let i=0;i<data.length;i++) data[i]=2*Math.random()-1;
    const air=ctx.createBufferSource();air.buffer=buffer;air.loop=true;
    const band=ctx.createBiquadFilter();band.type='bandpass';band.frequency.value=3400;band.Q.value=5;
    shimmer=ctx.createGain();shimmer.gain.value=0;
    air.connect(band).connect(shimmer).connect(bus);air.start();
    bgm=new window.Audio('./assets/bgm_dvorak_56s.mp3');
    bgm.loop=true;
    bgm.volume=0.82;
    bgm.preload='auto';
    return true;
  }
  function tap(freq,peak,tail,delay=0){
    const now=ctx.currentTime+delay;
    const o=ctx.createOscillator(), env=ctx.createGain();
    o.type='triangle'; o.frequency.setValueAtTime(freq,now);
    o.frequency.exponentialRampToValueAtTime(freq*.31,now+tail);
    env.gain.setValueAtTime(.00001,now);
    env.gain.linearRampToValueAtTime(peak,now+.0017);
    env.gain.exponentialRampToValueAtTime(.00001,now+tail);
    o.connect(env).connect(bus); o.start(now); o.stop(now+tail+.01);
  }
  return {
    async enable(value){
      if (value && !ctx && !start()) return false;
      enabled=value;
      if(ctx && enabled && ctx.state!=='running') await ctx.resume();
      if(ctx && !enabled) {
        ramp(bus,0);
        if(bgm) bgm.pause();
      }
      last=-1;
      return enabled;
    },
    update(t,playing,line){
      if(!ctx || !enabled) return;
      ramp(bus,playing?.32:0);
      if (bgm) {
        if (playing) {
          const targetT = Math.max(0, Math.min(55.9, t % 56));
          if (bgm.paused) {
            try { bgm.currentTime = targetT; bgm.play().catch(()=>{}); } catch {}
          } else if (Math.abs(bgm.currentTime - targetT) > 0.35) {
            try { bgm.currentTime = targetT; } catch {}
          }
        } else if (!bgm.paused) {
          bgm.pause();
        }
      }
      if (playing) {
        ramp(hum,t>=8 && t<40?.035:.012,.25);
        ramp(shimmer,t>=18 && t<30?.030+.015*Math.sin(11*t):.001,.11);
        if (t>last && last>=0 && t-last<.35) {
          if(line!==prevLine && t-lastTap>0.18) { tap(3190,.055,.045); lastTap=t; }
          if(t>=30 && t<38 && Math.floor(t*7)!==Math.floor(last*7)) tap(1820,.05,.035);
          for(const event of [40.45,48.9,50.26,50.91]) if(last<event && t>=event) {
            tap(380,.36,.16);tap(4100,.24,.05);tap(1260,.20,.08,.046);
          }
        }
      }
      last=t;prevLine=line;
    }
  };
}
