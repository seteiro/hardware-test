"""Render PCB cards. Use render_video.py to compose a frame."""
if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()
    raise SystemExit()

import keyword
import re

from board import Board
from graphics import (GREY, INK, MUTED, RULE, WHITE, box, brush, dot, fade, hero,
                      hero_image, line, path, rect, width)
from timeline import clamp, ease, label


class Card:
    def __init__(self, i, model, run, geo, clock, text):
        self.model, self.run, self.clock, self.text = model, run, clock, text
        self.w = 1836 if len(clock.stops) == 1 else 1800 // len(clock.stops)
        self.left = 42 + i*(self.w + (36 if self.w == 900 else 18))
        self.stop = clock.stops[i]
        self.color, self.dark = model["accent_color"], model["dark_color"]
        self.score = f"{model['score']}/100" if model.get("score") is not None else "—"
        self.board = Board(geo, model)
        if len(clock.stops) == 1:
            self.hero, self.hero_size = hero_image(model["hero_png"], fit_silhouette=True)
        else:
            self.hero = hero_image(model["hero_png"])
        self.show_price = model["show_price"]
        if self.show_price and not run.data["prices"]:
            raise ValueError("Price settings changed. Run parse_logs again.")

    def shell(self, c):
        w, text, m = self.w, self.text, self.model
        c.save()
        c.translate(self.left, 0)
        for pad in range(8, 0, -1):
            box(c, -pad*.6, 132-pad*.3, w+pad*1.2, 628+pad*.8, INK, 18+pad*.5, .005)
        top, height = (130, 630) if w == 1836 else (129, 628)
        box(c, 0, top, w, height, WHITE, 18)
        box(c, 0, top, w, height, RULE, 18, 1, 1.2)
        box(c, 20, 148, 5, 31, self.color, 2.5)
        limit = w-325 if self.show_price else w-(135 if m.get("effort_badge") else 56)
        span = text(c, m["name"], 36, 172, 24, limit=limit)
        if m.get("effort_badge"):
            x = 48+span
            box(c, x, 149, 62, 28, self.color, 7, .11)
            text(c, m["effort_badge"], x+31, 169, 15, self.dark, "a7", "c", 52)
        line(c, 1, 197, w-1, 197)
        self.panels(c)
        c.restore()

    def grid(self, c, w, bottom):
        for x in range(18, w-14, 16):
            for y in range(216, bottom-11, 16):
                dot(c, x, y, .85, RULE)
        for x in (26, w-26):
            for y in (222, bottom-23):
                line(c, x-5, y, x+5, y, "A8B6C6", 1.3)
                line(c, x, y-5, x, y+5, "A8B6C6", 1.3)

    def panels(self, c):
        self.grid(c, self.w, 615)
        line(c, 1, 615, self.w-1, 615)

    def opening(self, c, t):
        zoom = .96+.04*ease(t/self.clock.intro)
        hero(c, self.hero, self.w/2, 405, (self.w-48)*zoom, 406*zoom)
        est = self.model.get("est_time")
        cells = [("EST. TIME", est) if est else ("LOGGED TIME", label(self.run.seconds))]
        if self.show_price:
            cells.append(("COST", f"${self.run.data['prices'][0]:.2f}"))
        cells.append(("SCORE", self.score))
        step = self.w/len(cells)
        for i, (key, value) in enumerate(cells):
            x = step*(i+.5)
            if i:
                line(c, step*i, 645, step*i, 725)
            self.text(c, key, x, 662, 17, GREY, "a7", "c")
            self.text(c, value, x, 717, 38, self.dark if key == "SCORE" else INK, "h7", "c", step-24)

    def finished(self, c):
        w, m = self.w, self.model
        box(c, 17, 633, w-34, 55, self.color, 12, .095)
        dot(c, 44, 660, 12, self.color)
        if m.get("finished_ok"):
            line(c, 38, 660, 42, 664, WHITE, 2.6)
            line(c, 42, 664, 50, 656, WHITE, 2.6)
        else:
            box(c, 39, 655, 10, 10, WHITE, 1.4)
        self.text(c, m["status_badge"], 68, 668, 22, self.dark, limit=w-244)
        self.text(c, self.score, w-33, 670, 30, self.dark, "h7", "r", 132)
        self.text(c, m.get("summary_note", ""), 22, 729, 20, INK, "h5", limit=w-165)
        if m.get("raw_score") is not None:
            self.text(c, f"Raw {m['raw_score']:.2f}", w-23, 729, 18, GREY, "h5", "r", 112)

    def code_line(self, c, row, y, alpha, size=17, continuation=False):
        self.text.capture(row)
        size = min(size, size*(self.w-78)/max(1, width(row, size, "m4")))
        x = 50
        self.text(c, "·" if continuation else "›", 31, y, 18, self.dark, "m7", "c", alpha=alpha)
        for chunk in re.findall(r"\w+|\W+", row):
            color = ("7749A0" if keyword.iskeyword(chunk) else
                     "137C70" if chunk.isnumeric() else
                     "2463A2" if chunk.isupper() or chunk == "pcbnew" else "2C405A")
            x += self.text(c, chunk, x, y, size, color, "m4", alpha=alpha)

    def roll(self, c, at, t, small):
        y = 507 if small else 211
        box(c, 13, y, self.w-26, 604-y, "F7F9FC", 11)
        box(c, 13, y, self.w-26, 604-y, RULE, 11, 1, 1)
        h = 31 if small else 42
        box(c, 23, y+8, 4, h-16, self.color, 2)
        self.text(c, "Tool excerpts", 36, y+h/2+6, 16, INK, "m7")
        self.text(c, label(at), self.w-29, y+h/2+6, 15, MUTED, "m4", "r")
        y += h
        line(c, 14, y, self.w-14, y)
        entry = self.run.latest("snippets", at)
        if entry is None:
            self.text(c, "Waiting for shareable code", self.w/2, (y+604)/2+6,
                      18, MUTED, "h5", "c")
            return
        start, rows = entry
        n = 2 if small else 12
        offset = min(max(0, len(rows)-n), max(0, t-self.clock.video(start))*2.45)
        spacing = 28
        for k in range(int(offset), min(len(rows), int(offset)+n+1)):
            baseline = y+24+(k-offset)*spacing
            alpha = clamp((baseline-y-14)/10)*clamp((598-baseline)/10)
            if alpha > 0:
                self.code_line(c, rows[k], baseline, alpha)

    def spark(self, c, at):
        checks = self.run.data["checks"][:self.run.index_at("checks", at)]
        values = [[r[k] for r in checks if r[k] is not None] for k in (1, 2)]
        text = "  ·  ".join(f"{seq[-1]} {name}" for seq, name in zip(values, ["DRC", "OPEN"])
                             if seq) or "DRC pending"
        w = min(self.w-250, width(text, 20)+38)
        box(c, 22, 633, w, 38, self.color, 19, .10)
        self.text(c, text, 22+w/2, 659, 20, self.dark, "h7", "c", w-25)
        metric = int(self.model.get("sparkline_metric") == "unconnected")
        series = values[metric][-20:]
        right = self.w-30
        if len(series) < 2:
            self.text(c, f"{self.board.layers} LAYERS", right, 658, 15, MUTED, "a7", "r")
            return
        self.text(c, ["DRC", "OPEN"][metric], right-158, 658, 14, GREY, "a7", "r")
        peak = max(1, max(series))
        pts = [(right-140+140*i/(len(series)-1), 668-30*v/peak) for i, v in enumerate(series)]
        c.drawPath(path(pts+[(right, 671), (right-140, 671)]), brush(self.color, .10))
        c.drawPath(path(pts, False), brush(self.color, 1, 2.5))
        dot(c, *pts[-1], 4, self.color)

    def active(self, c, t, at):
        progress = at/self.run.seconds
        blend = ease((progress-.17)/.08)
        if blend < .5:
            fade(c, 0, 198, self.w, 417, 1-2*blend)
            self.roll(c, at, t, False)
            c.restore()
        if blend > 0:
            fade(c, 0, 198, self.w, 417, blend)
            self.board.draw(c, (25, 208, self.w-50, 290), progress, t)
            c.restore()
        if blend > .5:
            fade(c, 0, 198, self.w, 417, 2*blend-1)
            self.roll(c, at, t, True)
            c.restore()
        self.live_status(c, at, progress)

    def live_status(self, c, at, progress):
        self.spark(c, at)
        event = self.run.latest("phases", at)
        stage = ("Tool activity" if progress < .2 else "Footprint placement" if progress < .38
                 else "Routing" if progress < .77 else "Copper fill")
        caption = event[1] if event else ("Replay  ·  " + stage)
        self.text(c, caption, 22, 720, 26, limit=self.w-44)

    def price(self, c, at):
        if not self.show_price:
            return
        usd, cny = self.run.paid(at)
        box(c, self.w-201, 142, 185, 42, INK, 21, .91)
        box(c, self.w-201, 142, 185, 42, self.color, 21, 1, 1.65)
        self.text(c, f"${usd:.2f} / ¥{cny:.2f}", self.w-108.5, 170, 18.5, WHITE, "m7", "c", 164)

    def draw(self, c, t, at):
        c.save()
        c.translate(self.left, 0)
        intro = t < self.clock.intro
        self.price(c, self.clock.total if intro else at)
        c.clipRect(rect(1, 198, self.w-2, 553))
        if intro:
            self.opening(c, t)
        elif t < self.stop:
            self.active(c, t, at)
        else:
            duration = min(.42, (self.clock.duration-self.stop)*.4)
            blend = ease((t-self.stop)/duration) if duration > 0 else 1
            if blend < 1:
                fade(c, 0, 198, self.w, 417, 1-blend)
                self.board.draw(c, (25, 208, self.w-50, 290), 1, self.stop)
                c.restore()
            # Dissolve the images continuously, but never superimpose two sets of captions.
            if blend < .5:
                fade(c, 0, 498, self.w, 253, 1-2*blend)
                self.roll(c, self.run.seconds, self.stop, True)
                self.live_status(c, self.run.seconds, 1)
                c.restore()
            fade(c, 0, 198, self.w, 417, blend)
            zoom = .96+.04*ease((t-self.stop)/.45)
            hero(c, self.hero, self.w/2, 405, (self.w-48)*zoom, 406*zoom)
            c.restore()
            if blend > .5:
                fade(c, 0, 615, self.w, 136, 2*blend-1)
                self.finished(c)
                c.restore()
        c.restore()
