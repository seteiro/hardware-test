"""Synthesize non-musical interface taps and completion impacts as stereo PCM."""
import wave
from pathlib import Path

from parse_logs import arguments
from timeline import project

SR = 48000


def synth(out, runs, clock):
    import numpy as np

    random = np.random.default_rng(27)
    frames = clock.frames * (SR//30)
    stereo = np.zeros((frames, 2), dtype=np.float32)

    def insert(when, samples, pan):
        i = max(0, round(when*SR))
        if i < frames:
            segment = samples[:frames-i]
            stereo[i:i+len(segment)] += segment[:, None]*np.sqrt([1-pan, 1+pan])

    def tap(when, pan, level):
        t = np.arange(2400)/SR
        noise = random.normal(size=len(t))
        grain = np.convolve(noise, [.15, .35, -.35, -.15], mode="same")
        body = np.sin(2*np.pi*t*(random.uniform(880, 1030)-3000*t))
        click = (body + .22*grain)*np.exp(-t/.004)*(1-np.exp(-t/.0003))
        insert(when, level*click, pan)

    def impact(when, pan, i):
        # A single damped physical contact, with a short reflected tail.
        t = np.arange(round(.65*SR))/SR
        base = [1150, 725, 245][i]
        ring = sum(amp*np.sin(2*np.pi*base*ratio*t*(1-.03*t))*np.exp(-t/decay)
                   for amp, ratio, decay in [(1, 1, .117), (.29, 2.67, .06), (.12, 4.38, .02)])
        contact = random.normal(0, .12, len(t))*np.exp(-t/.008)
        hit = (ring+contact)*(1-np.exp(-t/.0012))
        insert(when, .23*hit, pan)
        insert(when+.043, .063*hit, -pan)

    for i, run in enumerate(runs):
        pan = 0 if len(runs) == 1 else .48*(2*i/(len(runs)-1)-1)
        tap(min(.08+.1*i, clock.intro*.55), pan, .065)
        impact(min(clock.stops[i], max(0, frames/SR-.045)), pan, i)
        previous = -1
        for start, _ in run.data["snippets"]:
            t = clock.video(start)
            if t > previous+.28:
                tap(t, pan, .023)
                previous = t

    t = clock.intro
    while t < clock.end:
        _, speed = clock.real(t)
        gain = min(1, min(abs(t-s) for s in clock.stops)*3)
        tap(t, random.uniform(-.3, .3), .041*gain)
        t += .29*(clock.total/(speed*clock.replay))**.4 + random.uniform(-.02, .02)
    fade = min(frames, round(.014*SR))
    stereo[-fade:] *= np.linspace(1, 0, fade)[:, None]
    stereo *= .56 / max(.001, float(np.max(np.abs(stereo))))
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as f:
        f.setparams((2, 2, SR, frames, "NONE", "not compressed"))
        f.writeframes(np.round(stereo*32767).astype("<i2").tobytes())


if __name__ == "__main__":
    parser = arguments(__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Output WAV")
    args = parser.parse_args()
    _, runs, clock = project(args)
    synth(args.out, runs, clock)
