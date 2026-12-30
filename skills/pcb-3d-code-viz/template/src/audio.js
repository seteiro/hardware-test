// Optional synchronized BGM + subtle WebAudio contact impulses (zero network until user gesture).
export function createAudio(bgmPath = null, duration = 48) {
  let ctx, bus, bgm, last = -1, prevLine = '', lastTap = -1, enabled = false;
  const ramp = (node, v, tau = 0.03) => node.gain.setTargetAtTime(v, ctx.currentTime, tau);

  function resolveAsset(path) {
    if (!path) return null;
    const bundled = window.__PCB3D_OFFLINE_ASSETS__;
    return (bundled && bundled[path]) ? bundled[path] : path;
  }

  function start() {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return false;
    ctx = new AC();
    bus = ctx.createGain();
    bus.gain.value = 0;
    bus.connect(ctx.destination);
    const src = resolveAsset(bgmPath);
    if (src) {
      bgm = new window.Audio(src);
      bgm.loop = true;
      bgm.volume = 0.78;
      bgm.preload = 'auto';
    }
    return true;
  }

  function tap(freq, peak, tail) {
    const now = ctx.currentTime;
    const o = ctx.createOscillator(), env = ctx.createGain();
    o.type = 'triangle';
    o.frequency.setValueAtTime(freq, now);
    o.frequency.exponentialRampToValueAtTime(freq * 0.35, now + tail);
    env.gain.setValueAtTime(0.00001, now);
    env.gain.linearRampToValueAtTime(peak, now + 0.002);
    env.gain.exponentialRampToValueAtTime(0.00001, now + tail);
    o.connect(env).connect(bus);
    o.start(now);
    o.stop(now + tail + 0.01);
  }

  return {
    async enable(value) {
      if (value && !ctx && !start()) return false;
      enabled = !!value;
      if (ctx && enabled && ctx.state !== 'running') await ctx.resume();
      if (ctx && !enabled) {
        ramp(bus, 0);
        if (bgm) bgm.pause();
      }
      last = -1;
      return enabled;
    },
    update(t, playing, lineKey) {
      if (!ctx || !enabled) return;
      ramp(bus, playing ? 0.28 : 0);
      if (bgm) {
        if (playing) {
          const targetT = Math.max(0, Math.min(duration - 0.1, t % duration));
          if (bgm.paused) {
            try { bgm.currentTime = targetT; bgm.play().catch(() => {}); } catch {}
          } else if (Math.abs(bgm.currentTime - targetT) > 0.35) {
            try { bgm.currentTime = targetT; } catch {}
          }
        } else if (!bgm.paused) {
          bgm.pause();
        }
      }
      if (playing && t > last && last >= 0 && t - last < 0.35) {
        if (lineKey !== prevLine && t - lastTap > 0.20) {
          tap(2850, 0.05, 0.04);
          lastTap = t;
        }
      }
      last = t;
      prevLine = lineKey;
    },
  };
}
