"""Single-run widescreen card and timeline for render_video.py."""
if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()
    raise SystemExit()

import textwrap

from cards import Card
from graphics import (GREY, INK, MUTED, RULE, WHITE, S, box, brush, dot, fade,
                      hero, image, line, path, rect, width)
from timeline import clamp, ease, label


class WideCard(Card):
    SPLIT = 1068
    FEED = 1094
    RIGHT = 1810
    SPAN = 966

    def __init__(self, i, model, run, geo, clock, text):
        super().__init__(i, model, run, geo, clock, text)
        self.metric = int(model.get("sparkline_metric") == "unconnected")
        self.results = (geo.get("violations"), geo.get("opens"))
        self.rows, self.ends = [], []
        # The parser keeps ASCII code only. Wrap in monospace cells, retaining indentation.
        cells = int((self.RIGHT-self.FEED-72) / width("M", 18, "m4"))
        wrapper = textwrap.TextWrapper(width=cells, subsequent_indent="    ", break_on_hyphens=False)
        for _, snippet in run.data["snippets"]:
            for row in snippet:
                self.rows.extend((part, n > 0) for n, part in enumerate(wrapper.wrap(row)))
            self.ends.append(len(self.rows))

    def panels(self, c):
        self.grid(c, self.SPLIT, 760)
        line(c, self.SPLIT, 198, self.SPLIT, 759)
        x, right = self.FEED, self.RIGHT
        box(c, x, 220, right-x, 269, "F7F9FC", 12)
        box(c, x, 220, right-x, 269, RULE, 12, 1, 1)
        box(c, x+17, 235, 4, 18, self.color, 2)
        self.text(c, "Tool excerpts", x+32, 250, 18, INK, "m7")
        line(c, x+1, 265, right-1, 265)
        line(c, x, 576, right, 576)
        line(c, x, 665, right, 665)
        b = self.board
        cells = [(0, "LAYERS", b.layers), (100, "OUTLINE (mm)", f"{b.width:.2f} × {b.height:.2f}"),
                 (324, "FOOTPRINTS", len(b.modules)), (490, "TRACKS", len(b.tracks)),
                 (628, "VIAS", len(b.vias))]
        for j, (offset, title, value) in enumerate(cells):
            limit = (cells[j+1][0] if j+1 < len(cells) else right-x)-offset-10
            self.text(c, title, x+offset, 607, 15, GREY, "a7", limit=limit)
            self.text(c, value, x+offset, 642, 23, INK, "m7", limit=limit)

    def artwork(self, c, t, at, intro):
        # Fit both silhouettes to the same envelope, excluding the PNG's shadow padding.
        frame = (18, 210, self.SPLIT-36, 536)
        x, y, w, h = frame
        start, end = self.clock.dissolve()
        blend = 1 if intro or t >= end else ease((t-start)/(end-start))
        c.save()
        c.clipRect(rect(1, 198, self.SPLIT-2, 560))
        if blend < 1:
            fade(c, *frame, 1-blend)
            self.board.draw(c, frame, at/self.run.seconds, min(t, self.stop), clip_outline=True)
            c.restore()
        if blend > 0:
            scale = min((w-20)/self.hero_size[0], (h-20)/self.hero_size[1])
            if intro:
                scale *= .96+.04*ease(t/self.clock.intro)
            fade(c, 1, 198, self.SPLIT-2, 560, blend)
            hero(c, self.hero, x+w/2, y+h/2, scale*self.hero.width(), scale*self.hero.height())
            c.restore()
        c.restore()

    def excerpts(self, c, t, at, intro, done):
        x, right = self.FEED, self.RIGHT
        count = min(1, len(self.ends)) if intro else self.run.index_at("snippets", at)
        state = {"model": "Generating", "tool": "Tool run", "idle": "Waiting"}[self.run.state(at)]
        title = "First excerpt" if intro else "Last excerpt" if done else state
        if not count:
            title = "No excerpts" if intro or done else state
        self.text(c, title, right-18, 250, 17, self.dark, "h7", "r")
        if not count:
            self.text(c, "No shareable code" if intro or done else "Waiting for shareable code",
                      (x+right)/2, 383, 19, MUTED, "h5", "c")
            return

        # Keep earlier lines for context. Scroll long submissions within the available time.
        end = self.ends[count-1]
        start = self.ends[count-2] if count > 1 else 0
        first, last = max(0, min(start, end-7)), max(0, end-7)
        since = self.clock.video(self.run.data["snippets"][count-1][0])
        offset = last if done else min(last, first+max(0, t-since)*2.45)
        c.save()
        c.translate(x, 0)
        c.clipRect(rect(1, 266, right-x-2, 220))
        for k in range(int(offset), min(end, int(offset)+8)):
            y = 294+(k-offset)*28
            alpha = clamp((y-276)/15)*clamp((480-y)/15)
            if alpha:
                part, continued = self.rows[k]
                self.code_line(c, part, y, alpha, 18, continued)
        c.restore()

    def readings(self, at, complete):
        checks = self.run.data["checks"][:self.run.index_at("checks", at)]
        series = [[row[k] for row in checks if row[k] is not None] for k in (1, 2)]
        # The final report takes precedence at completion and stays out of the log trend.
        values = [result if complete and result is not None else data[-1] if data else None
                  for data, result in zip(series, self.results)]
        return values, series[self.metric][-20:]

    def checks(self, c, at, complete):
        values, series = self.readings(at, complete)
        x, right = self.FEED, self.RIGHT
        for i, title in enumerate(("DRC", "OPEN")):
            left = x+138*i
            self.text(c, title, left, 519, 15, GREY, "a7")
            value = "—" if values[i] is None else str(values[i])
            self.text(c, value, left, 554, 27, self.dark, "m7", limit=120)
        self.text(c, ("OPEN" if self.metric else "DRC")+" TREND", x+294, 540, 15, GREY, "a7")
        left = x+425
        if len(series) < 2:
            message = "One reading" if series else "No readings" if complete else "Awaiting readings"
            self.text(c, message, right, 541, 17, MUTED, "h5", "r")
            return
        peak = max(1, max(series))
        pts = [(left+(right-left-6)*i/(len(series)-1), 553-40*v/peak)
               for i, v in enumerate(series)]
        c.drawPath(path(pts+[(right-6, 558), (left, 558)]), brush(self.color, .10))
        c.drawPath(path(pts, False), brush(self.color, 1, 2.5))
        for point in pts:
            dot(c, *point, 3, self.color)
        dot(c, *pts[-1], 5, self.color)

    def status(self, c, at, intro, done):
        x, right, m = self.FEED, self.RIGHT, self.model
        if intro:
            badge = "TOP VIEW"
            note = f"Est. time  ·  {m['est_time']}" if m.get("est_time") else "Final board"
        elif done:
            badge = m.get("status_badge") or ("STOPPED" if m.get("finished_ok") is False else "FINISHED")
            note = m.get("summary_note") or "Final board  ·  Top view"
        else:
            p = at/self.run.seconds
            stage = ("Board outline" if p < .18 else "Footprint placement" if p < .38
                     else "Routing" if p < .77 else "Copper fill")
            badge, note = "WORKING", f"{stage}  ·  {100*p:.0f}%"
        w = min(365, width(badge, 18)+56)
        box(c, x, 688, w, 46, self.color, 23, .1)
        dot(c, x+22, 711, 6, self.color)
        self.text(c, badge, x+39, 718, 18, self.dark, "h7", limit=w-52)
        self.text(c, note, right, 718, 20, INK, "h5", "r", right-x-w-20)

    def draw(self, c, t, at):
        intro, done = t < self.clock.intro, t >= self.stop
        at = self.run.seconds if intro or done else at
        c.save()
        c.translate(self.left, 0)
        self.price(c, at)
        self.artwork(c, t, at, intro)
        self.excerpts(c, t, at, intro, done)
        self.checks(c, at, intro or done)
        self.status(c, at, intro, done)
        c.restore()

    def timeline(self, c, band, at, intro, final):
        total, text = self.run.seconds, self.text
        at = total if intro else at
        left, span = 488, self.SPAN
        now = left+span*at/total
        for i in range(6):
            x = left+span*i/5
            text(c, label(total*i/5), x, 825, 17, GREY, "m4", "c", 106)
            line(c, x, 838, x, 931, "E2E8EF")
        c.save()
        c.clipRRect(S.RRect.MakeRectXY(rect(left, 859, span, 52), 8, 8), doAntiAlias=True)
        image(c, band, left, 859, span, 52)
        box(c, now, 859, left+span-now, 52, WHITE, alpha=.83)
        c.restore()
        phases = self.run.data["phases"]
        for seconds, _ in phases:
            x = left+span*seconds/total
            col = self.dark if seconds <= at else MUTED
            line(c, x, 849, x, 920, col, 1.6)
            dot(c, x, 921, 4, col)
        if not (intro or final):
            line(c, now, 847, now, 927, INK, 2.5)
            c.drawPath(path([(now-7, 840), (now+7, 840), (now, 850)]), brush(INK))
        phase = self.run.latest("phases", at)
        caption = "Run overview" if intro else phase[1] if phase else "Session activity"
        text(c, caption, left, 966, 22, INK, "h7", limit=span-144)
        text(c, f"{100*at/total:.0f}%", left+span, 966, 22, self.dark, "m7", "r")

        line(c, 1512, 802, 1512, 978, RULE, 1.2)
        values, _ = self.readings(at, intro or final)
        value = values[self.metric]
        missing = "—" if intro or final else "Pending"
        rows = [("DURATION" if intro else "ELAPSED", label(at)),
                ("OPEN" if self.metric else "DRC", missing if value is None else str(value))]
        if self.show_price:
            rows.append(("COST", f"${self.run.paid(at)[0]:.2f}"))
        for i, (key, value) in enumerate(rows):
            y = 898+(i-(len(rows)-1)/2)*(66 if len(rows) == 2 else 57)
            text(c, key, 1544, y, 16, GREY, "a7")
            text(c, value, 1844, y, 24, INK, "m7", "r", 182)
