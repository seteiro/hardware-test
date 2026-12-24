"""Render only selected preview PNGs or encode a complete 1080p MP4."""
import subprocess
import tempfile
from pathlib import Path

from parse_logs import Privacy, arguments, read, save
from timeline import ease, label, project


def options():
    parser = arguments(__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", help="Comma-separated screen times in seconds")
    mode.add_argument("--out", type=Path, help="Output MP4 path")
    return parser.parse_args()


if __name__ == "__main__":
    args = options()

from cards import Card
from wide import WideCard
from graphics import (BG, GREY, INK, MUTED, RULE, WHITE, S, Text, box, brush, dot,
                      image, line, path, rect)

W, H, FPS = 1920, 1080, 30
LEFT = 624


class Scene:
    def __init__(self, config, runs, clock, workdir):
        self.cfg, self.clock = config, clock
        self.privacy = Privacy(config)
        self.text = Text(self.privacy)
        self.privacy.check([r.data for r in runs])
        boards = {m["geometry_json"] for m in config["models"]}
        boards.update(workdir.resolve().glob("board_*.json"))
        geometries = {p: read(p) for p in boards}
        for geo in geometries.values():
            self.privacy.check(geo)
        self.single = len(runs) == 1
        card_type = WideCard if self.single else Card
        self.cards = [card_type(i, m, run, geometries[m["geometry_json"]], clock, self.text)
                      for i, (m, run) in enumerate(zip(config["models"], runs))]
        self.compare_cost = all(card.show_price for card in self.cards)
        self.span = WideCard.SPAN if self.single else (910 if self.compare_cost else 1030)
        self.bands = [self.band(card) for card in self.cards]
        self.background = self.backdrop()

    def backdrop(self):
        s = S.Surface(W, H)
        c = s.getCanvas()
        c.clear(brush(BG).getColor())
        text, cfg = self.text, self.cfg
        for i, card in enumerate(self.cards):
            y = 49+(i-(len(self.cards)-1)/2)*14
            x = 72-6*i
            line(c, 43, y, x, y, card.color, 3.4)
            line(c, x, y, x+10, y-10, card.color, 3.4)
            line(c, x+10, y-10, 91, y-10, card.color, 3.4)
            dot(c, 91, y-10, 5, card.color)
            dot(c, 91, y-10, 2.2, WHITE)
            card.shell(c)
        title = cfg.get("title_zh")
        length = text(c, cfg["title_en"], 114, 62, 43, limit=860 if title else 1390)
        if title:
            text(c, "·", 132+length, 61, 40, MUTED)
            text(c, title, 161+length, 60, 34, INK, "c6", limit=1370-length)
        text(c, cfg.get("subtitle", ""), 44, 104, 24, GREY, "h5", limit=1430)
        text(c, cfg.get("board_tag", ""), 1876, 52, 22, INK, "m7", "r", 320)
        text(c, cfg.get("board_subtag", ""), 1876, 93, 18, GREY, "a6", "r", 320)
        box(c, 42, 779, 1836, 222, WHITE, 18)
        box(c, 42, 779, 1836, 222, RULE, 18, 1, 1.2)
        line(c, 430, 802, 430, 978, RULE, 1.2)
        text(c, cfg["footer_left"], 44, 1047, 20, GREY, "h5", limit=1120)
        return s.makeImageSnapshot()

    def band(self, card):
        s = S.Surface(self.span*5, 24)
        c = s.getCanvas()
        c.clear(brush("E7EDF4").getColor())
        factor = self.span*5/self.clock.total
        for start, end, kind in card.run.data["activity"]:
            box(c, factor*start, 0, factor*(end-start), 24, card.color,
                alpha=1 if kind == "model" else .36)
        return s.makeImageSnapshot()

    def axis(self, c, prices, intro, final):
        for i in range(6):
            x = LEFT+self.span*i/5
            value = (f"${max(prices)*i/5:.2f}" if prices else label(self.clock.total*i/5))
            self.text(c, value, x, 817, 16, MUTED, "m4", "c", 125)
            line(c, x, 829, x, 976, "E2E8EF")
        if self.compare_cost:
            self.text(c, "COST", 1694, 817, 16, GREY, "a7", "r")
        self.text(c, "SCORE" if intro or final else "STATUS", 1842, 817, 16, GREY, "a7", "r")

    def summary(self, c, t, at, rate):
        intro, final = t < self.clock.intro, t >= self.clock.end
        cards, text = self.cards, self.text
        prices = [card.run.data["prices"][0] for card in cards] if self.compare_cost else []
        if intro and prices and not self.single:
            text(c, "COST RATIO", 74, 826, 17, GREY, "a7")
            ratio = f"{max(prices)/min(prices):.1f}×" if min(prices) else "—"
            text(c, ratio, 72, 915, 86, limit=320)
            text(c, "Highest vs. lowest cost", 74, 964, 22, GREY, "h5")
        else:
            text(c, "LOGGED TIME", 70, 830, 17, GREY, "a7")
            box(c, 234, 803, 166, 39, INK if not final else "EAF0F6", 20)
            speed = f"{rate:.1f}" if rate < 10 else f"{rate:.0f}"
            text(c, "PREVIEW" if intro else "FINAL" if final else speed+"× speed", 317, 829, 18,
                 GREY if final else WHITE, "h7", "c", 144)
            text(c, label(self.clock.total if intro else at), 67, 908, 65, INK, "m7", limit=335)
            accent = cards[0].color if self.single else "475569"
            for name, col, x in [("Model", accent, 71), ("Tool run", accent if self.single else "ABBBCF", 178),
                                 ("Idle", "E3E9F0", 310)]:
                box(c, x, 946, 16, 16, col, 3, .36 if self.single and name == "Tool run" else 1)
                text(c, name, x+24, 960, 17, GREY, "h5")
        if self.single:
            cards[0].timeline(c, self.bands[0], at, intro, final)
        else:
            self.comparison(c, t, at, intro, final, prices)
        if final and self.cfg.get("repo_url"):
            length = text(c, self.cfg["repo_url"], 1876, 1047, 20, INK, "h7", "r", 470)
            text(c, self.cfg.get("repo_label", ""), 1866-length, 1047, 20, GREY, "h5", "r", 660-length)
        else:
            right = self.cfg.get("footer_intro_right" if intro else "footer_replay_right", "")
            text(c, right, 1876, 1047, 20, GREY, "h5", "r", 670)

    def comparison(self, c, t, at, intro, final, prices):
        cards, text, span = self.cards, self.text, self.span
        self.axis(c, prices if intro else None, intro, final)
        now = LEFT+span*at/self.clock.total
        for i, card in enumerate(cards):
            y = 902+(i-(len(cards)-1)/2)*(70 if len(cards) == 2 else 52)
            run = card.run
            done = at >= run.seconds
            text(c, card.model.get("short_name", card.model["name"]), 460, y+7, 21, limit=147)
            box(c, LEFT, y-12, span, 24, "EFF3F8", 6)
            if intro and prices:
                length = span*prices[i]/(max(prices) or 1)
                box(c, LEFT, y-12, length*ease(t/self.clock.intro*4), 24, card.color, 6)
            else:
                x = LEFT+span*min(run.seconds, self.clock.total if intro else at)/self.clock.total
                c.save()
                c.clipRRect(S.RRect.MakeRectXY(rect(LEFT, y-12, span, 24), 6, 6), doAntiAlias=True)
                c.clipRect(rect(LEFT, y-12, x-LEFT, 24))
                image(c, self.bands[i], LEFT, y-12, span, 24)
                c.restore()
                if done or intro:
                    line(c, x, y-13, x, y+13, card.color, 2)
                    # Give late finishes an opaque label inside the completed band.
                    tx = x+10 if x < LEFT+span-112 else x-102
                    box(c, tx, y-11, 92, 22, WHITE, 4, .96)
                    text(c, label(run.seconds), tx+46, y+6, 16, GREY, "m7", "c", 86)
                else:
                    dot(c, x, y, 7, WHITE)
                    dot(c, x, y, 5, card.color)
                if not (final or intro):
                    if done and tx <= now <= tx+92:
                        line(c, now, y-22, now, y-13, INK, 1.5, .6)
                        line(c, now, y+13, now, y+22, INK, 1.5, .6)
                    else:
                        line(c, now, y-22, now, y+22, INK, 1.5, .6)
            if prices:
                amount = prices[i] if intro else run.paid(at)[0]
                text(c, f"${amount:.2f}", 1694, y+8, 22, INK, "m7", "r", 128)
            if intro or done:
                text(c, card.score, 1842, y+8, 22, card.dark, "m7", "r", 130)
            else:
                state = {"model": "Generating", "tool": "Tool run", "idle": "Waiting"}[run.state(at)]
                text(c, state, 1842, y+7, 19, card.dark, "h7", "r", 127)
        if not (intro or final):
            c.drawPath(path([(now-6, 825), (now+6, 825), (now, 834)]), brush(INK))

    def frame(self, t):
        # With no outro the last sampled frame falls just before completion.
        if self.single and (self.clock.frames-1)/FPS <= t < self.clock.end:
            t = self.clock.end
        surface = S.Surface(W, H)
        c = surface.getCanvas()
        c.drawImage(self.background, 0, 0)
        at, rate = self.clock.real(t)
        for card in self.cards:
            card.draw(c, t, at)
        self.summary(c, t, at, rate)
        return surface.makeImageSnapshot()


def encode(scene, runs, workdir, out):
    from synth_audio import synth
    video = scene.cfg["video"]
    out.parent.mkdir(parents=True, exist_ok=True)
    # Publish only after every caption has passed and the encoder exits cleanly.
    with tempfile.TemporaryDirectory(dir=out.parent) as directory:
        tmp = Path(directory)
        audio, movie = tmp/"effects.wav", tmp/"video.mp4"
        synth(audio, runs, scene.clock)
        cmd = [video["ffmpeg_bin"], "-loglevel", "error", "-nostdin", "-f", "rawvideo",
               "-pixel_format", "rgba", "-video_size", "1920x1080", "-framerate", "30",
               "-i", "-", "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
               "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
               "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
               "-c:v", "libx264", "-preset", "fast", "-crf", str(video.get("crf", 14)),
               "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", "60", "-c:a", "aac",
               "-b:a", "192k", "-ar", "48000", "-ac", "2", "-map_metadata", "-1",
               "-movflags", "+faststart", str(movie)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for n in range(scene.clock.frames):
                frame = scene.frame(n/FPS)
                proc.stdin.write(frame.toarray(colorType=S.ColorType.kRGBA_8888_ColorType).tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg encoding failed")
        scene.privacy.check(scene.text.words)
        save(workdir/"screen_text.json", sorted(scene.text.words))
        movie.replace(out)


def main(args):
    config, runs, clock = project(args)
    scene = Scene(config, runs, clock, args.workdir)
    if args.preview is not None:
        for t in map(float, args.preview.split(",")):
            if not 0 <= t <= clock.duration:
                raise ValueError("Preview time outside video")
            scene.frame(t).save(str(args.workdir/f"preview_{t:g}.png"), S.kPNG)
    else:
        encode(scene, runs, args.workdir, args.out)
        print(clock.frames, "frames,", len(scene.text.words), "display strings")


if __name__ == "__main__":
    main(args)
