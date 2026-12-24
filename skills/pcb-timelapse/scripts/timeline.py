"""Inspect the monotone replay clock and its model completion cues."""
import bisect
import math
from itertools import accumulate

from parse_logs import arguments, config_at, read


def clamp(x):
    return min(1.0, max(0.0, x))


def ease(x):
    x = clamp(x)
    return x*x*(3-2*x)


def label(seconds):
    x = round(seconds)
    return f"{x//3600:02}:{x//60%60:02}:{x%60:02}"


class Clock:
    """Distribute extra screen time around starts and finishes.

    Each smoothstep adds a positive, finite amount of time to its neighbourhood.
    The linear term keeps the inverse well defined even for coincident finishes.
    """
    def __init__(self, config, events):
        video = config["video"]
        self.intro = float(video.get("intro_seconds", 5))
        self.replay = float(video.get("replay_seconds", 43))
        self.outro = float(video.get("outro_seconds", 8))
        self.end = self.intro + self.replay
        self.duration = self.end + self.outro
        if (not math.isfinite(self.duration) or min(self.intro, self.outro) < 0
                or self.replay <= 0 or self.duration < 1/30):
            raise ValueError("Invalid video duration")
        self.frames = round(self.duration * 30)
        self.total = max(event["seconds"] for event in events)
        if [m["id"] for m in config["models"]] != [e["id"] for e in events]:
            raise ValueError("Model list changed. Run parse_logs again.")
        anchors = sorted({0, *(e["seconds"]/self.total for e in events)})
        self.windows = [(max(0, a-.12), min(1, a+.12)) for a in anchors]
        self.stops = [self.video(e["seconds"]) for e in events]

    def dissolve(self):
        """Place the single-board dissolve at completion, even with a short outro."""
        last = (self.frames-1)/30
        duration = min(.55, self.replay*.08)
        start = max(self.intro, min(self.end, last-duration))
        return start, min(last, start+duration)

    def video(self, seconds):
        x = clamp(seconds/self.total)
        focus = sum(ease((x-a)/(b-a)) for a, b in self.windows) / len(self.windows)
        return self.intro + self.replay * (.72*x + .28*focus)

    def real(self, screen):
        if screen < self.intro:
            return 0, 0
        if screen >= self.end:
            return self.total, 0
        lo, hi = 0, self.total
        for _ in range(45):
            mid = (lo+hi)/2
            if self.video(mid) <= screen:
                lo = mid
            else:
                hi = mid
        derivative = .72
        for a, b in self.windows:
            u = clamp((lo/self.total-a)/(b-a))
            derivative += .28 * 6*u*(1-u)/(b-a)/len(self.windows)
        return lo, self.total / (self.replay*derivative)


class Run:
    """Look up the latest activity, excerpt, caption and cumulative spend."""
    def __init__(self, event):
        self.data = event
        self.seconds = event["seconds"]
        self.index = {k: [v[0] for v in event[k]]
                      for k in ("charges", "activity", "snippets", "phases", "checks")}
        self.costs = list(accumulate([0] + [row[2] for row in event["charges"]]))

    def index_at(self, key, at):
        return bisect.bisect_right(self.index[key], at)

    def latest(self, key, at):
        i = self.index_at(key, at)
        return self.data[key][i-1] if i else None

    def state(self, at):
        row = self.latest("activity", at)
        return row[2] if row and row[1] > at else "idle"

    def paid(self, at):
        if not self.data["prices"]:
            return []
        i = self.index_at("charges", at)
        amount = self.costs[i]
        if i:
            start, end, weight = self.data["charges"][i-1]
            if at < end:
                amount -= weight*(1-ease((at-start)/(end-start)))
        fraction = 1 if at >= self.seconds else clamp(amount/self.costs[-1])
        return [v*fraction for v in self.data["prices"]]


def project(args):
    config = config_at(args.config)
    events = read(args.workdir / "events.json")
    return config, [Run(e) for e in events], Clock(config, events)


if __name__ == "__main__":
    _, _, clock = project(arguments(__doc__).parse_args())
    print("Frames", clock.frames, "finish cues (s)", [round(x, 3) for x in clock.stops])
