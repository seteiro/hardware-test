"""Draw a native-coordinate final-board reconstruction at a normalized progress."""
if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="Standalone PNG")
    parser.add_argument("--progress", type=float, default=1, help="Fraction from 0 to 1")
    args = parser.parse_args()

from collections import defaultdict, deque

from graphics import S, WHITE, box, brush, dot, line, path, rect
from parse_logs import Privacy, read
from timeline import clamp


def polygon(island):
    outer, holes = island
    p = path(outer)
    p.setFillType(S.PathFillType.kEvenOdd)
    for hole in holes:
        p.addPath(path(hole))
    return p


def chains(tracks):
    """Join neighbours within one net without assuming the file's traversal order."""
    edges = defaultdict(list)
    for i, (a, b, *_) in enumerate(tracks):
        edges[tuple(a)].append(i)
        edges[tuple(b)].append(i)
    remaining = set(range(len(tracks)))
    for seed in range(len(tracks)):
        if seed not in remaining:
            continue
        remaining.remove(seed)
        chain = deque([tracks[seed]])
        for forward in (True, False):
            while True:
                endpoint = chain[-1][1] if forward else chain[0][0]
                adjacent = edges[tuple(endpoint)]
                while adjacent and adjacent[-1] not in remaining:
                    adjacent.pop()
                if not adjacent:
                    break
                i = adjacent.pop()
                remaining.remove(i)
                a, b, *rest = tracks[i]
                if (a == endpoint) != forward:
                    a, b = b, a
                (chain.append if forward else chain.appendleft)([a, b, *rest])
        yield from chain


class Board:
    def __init__(self, geo, model):
        self.x, self.y, xmax, ymax = geo["bbox"]
        self.width, self.height = xmax-self.x, ymax-self.y
        if min(self.width, self.height) <= 0:
            raise ValueError("Empty board bounds")
        self.accent = model["accent_color"]
        self.outline = [polygon(p) for p in geo["outline"]]
        self.modules = []
        for module in geo["modules"]:
            pads = [(polygon(p), pad) for pad in module["pads"] for p in pad["shape"]]
            self.modules.append(([polygon(p) for p in module["court"]], pads))
        nets = defaultdict(list)
        for track in geo["tracks"]:
            nets[track[4]].append(track)
        pairs = set(model.get("diff_pair_nets", []))
        self.paired = sum(len(nets[n]) for n in pairs)
        self.tracks = [t for n in sorted(nets, key=lambda n: (n not in pairs, n))
                       for t in chains(nets[n])]
        self.vias = geo["vias"]
        self.palette = ["486482", "5696AE", "8275A5", "6F969B", "798BA8"]
        self.pours = [(i, polygon(p)) for i, group in geo["fill"] for p in group]
        self.layers = geo["layers"]

    def draw(self, c, frame, progress, screen, clip_outline=False):
        x, y, w, h = frame
        scale = min((w-20)/self.width, (h-20)/self.height)
        px = 1/scale
        c.save()
        c.clipRect(rect(*frame))
        c.translate(x+(w-self.width*scale)/2, y+(h-self.height*scale)/2)
        c.scale(scale, scale)
        c.translate(-self.x, -self.y)
        for p in self.outline:
            c.drawPath(p, brush("FAFCFF"))
            c.drawPath(p, brush("627B96", 1, 1.65*px))
        if clip_outline:
            mask = S.Path()
            mask.setFillType(S.PathFillType.kEvenOdd)
            for p in self.outline:
                mask.addPath(p)
            c.clipPath(mask, doAntiAlias=True)

        fill = clamp((progress-.77)/.18)
        if fill:
            for layer, p in self.pours:
                col = self.palette[layer % len(self.palette)]
                c.drawPath(p, brush(col, fill*min(.18, .6/self.layers)))
                c.drawPath(p, brush(col, fill*.55, .7*px))

        placed = clamp((progress-.18)/.22)
        for court, pads in self.modules[:round(placed*len(self.modules))]:
            for p in court:
                c.drawPath(p, brush("73889D", .86, px))
            for p, pad in pads:
                c.drawPath(p, brush("344A60"))
                dx, dy = pad["drill"]
                if dx and dy:
                    c.save()
                    c.translate(*pad["at"])
                    c.rotate(-pad["angle"])
                    box(c, -dx/2, -dy/2, dx, dy, WHITE, min(dx, dy)/2)
                    c.restore()

        pairs = clamp((progress-.38)/.19)
        start = .53 if self.paired else .38
        routes = clamp((progress-start)/(.84-start))
        count = pairs*self.paired + routes*(len(self.tracks)-self.paired)
        top = int(count)
        pulse = screen*max(20, len(self.tracks)*.3) % max(1, len(self.tracks))
        head = None
        for i, (a, b, size, layer, _) in enumerate(self.tracks[:top+1]):
            if i == top:
                b = [v+(u-v)*(count-top) for v, u in zip(a, b)]
                head = b
            paired = i < self.paired
            color = self.accent if paired else self.palette[layer % len(self.palette)]
            thickness = max(size, (1.9 if paired else 1.1)*px)
            if paired:
                line(c, *a, *b, color, thickness+3*px, .2)
            line(c, *a, *b, color, thickness, .94)
            if routes > .8 and 0 <= pulse-i < 12:
                line(c, *a, *b, self.accent, thickness+1.7*px, 1-(pulse-i)/12)
                if pulse-i < 1:
                    head = b
        for pos, diameter, drill in self.vias[:round(routes*len(self.vias))]:
            dot(c, *pos, max(diameter/2, 2*px), "344D68")
            dot(c, *pos, max(drill/2, px), WHITE)
        if head and count:
            dot(c, *head, 8*px, self.accent, .22)
            dot(c, *head, 4*px, self.accent)
            dot(c, *head, 1.5*px, WHITE)
        c.restore()


if __name__ == "__main__":
    geometry = read(args.geometry)
    Privacy({}).check(geometry)
    surface = S.Surface(1200, 900)
    surface.getCanvas().clear(S.ColorWHITE)
    Board(geometry, {"accent_color": "069874"}).draw(
        surface.getCanvas(), (12, 12, 1176, 876), args.progress, 0)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    surface.makeImageSnapshot().save(str(args.out), S.kPNG)
