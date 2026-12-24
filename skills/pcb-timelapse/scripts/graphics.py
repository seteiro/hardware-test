"""Shared Skia primitives. Imported by the renderer and board preview."""
if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()
    raise SystemExit()

from functools import lru_cache
from itertools import groupby

import numpy as np
import skia as S
from PIL import Image, ImageFilter

from timeline import clamp

INK, GREY, MUTED = "102038", "45576E", "63748B"
RULE, WHITE, BG = "D9E2EB", "FFFFFF", "F3F6FA"
rect = S.Rect.MakeXYWH


@lru_cache(4096)
def brush(color, alpha=1, stroke=0):
    paint = S.Paint(AntiAlias=True, Color=(round(255*clamp(alpha)) << 24) | int(color, 16))
    if stroke:
        paint.setStyle(S.Paint.kStroke_Style)
        paint.setStrokeWidth(stroke)
        paint.setStrokeCap(S.Paint.kRound_Cap)
        paint.setStrokeJoin(S.Paint.kRound_Join)
    return paint


def box(c, x, y, w, h, color, radius=0, alpha=1, stroke=0):
    if w > 0 and h > 0:
        c.drawRoundRect(rect(x, y, w, h), radius, radius, brush(color, alpha, stroke))


def line(c, x, y, u, v, color=RULE, width=1, alpha=1):
    c.drawLine(x, y, u, v, brush(color, alpha, width))


def dot(c, x, y, radius, color, alpha=1):
    c.drawCircle(x, y, radius, brush(color, alpha))


def path(points, close=True):
    p = S.Path()
    if points:
        p.moveTo(*points[0])
        for point in points[1:]:
            p.lineTo(*point)
        if close:
            p.close()
    return p


def fade(c, x, y, w, h, alpha):
    c.saveLayerAlpha(rect(x, y, w, h), round(255*clamp(alpha)))


FAMILIES = {
    "h": ("Helvetica Neue", "Arial", "Roboto", "Liberation Sans", "DejaVu Sans"),
    "a": ("Avenir Next", "Segoe UI", "Noto Sans", "DejaVu Sans"),
    "m": ("Menlo", "Consolas", "Liberation Mono", "DejaVu Sans Mono"),
    "c": ("PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei"),
}
manager = S.FontMgr.RefDefault()


@lru_cache(4096)
def face(style, ch):
    weight = S.FontStyle(int(style[1])*100, 5, S.FontStyle.kUpright_Slant)
    for family in FAMILIES[style[0]] + FAMILIES["c"]:
        candidate = manager.matchFamilyStyle(family, weight)
        if candidate and candidate.unicharToGlyph(ord(ch)):
            return candidate
    candidate = manager.matchFamilyStyleCharacter("", weight, ["zh-Hans"], ord(ch))
    if candidate:
        return candidate
    raise ValueError(f"No installed font for U+{ord(ch):04X}. Install a matching font.")


@lru_cache(2048)
def font(style, sample, size):
    value = S.Font(face(style, sample), size)
    value.setSubpixel(True)
    value.setEdging(S.Font.Edging.kAntiAlias)
    value.setHinting(S.FontHinting.kNone)
    return value


@lru_cache(8192)
def runs(s, size, style):
    result = []
    for _, letters in groupby(s, key=lambda ch: face(style, ch).uniqueID()):
        part = "".join(letters)
        f = font(style, part[0], size)
        result.append((part, f, f.measureText(part)))
    return result


def width(s, size, style="h7"):
    return sum(w for _, _, w in runs(s, size, style))


class Text:
    """Check the full string before rendering, including multi-font text."""
    def __init__(self, privacy):
        self.privacy = privacy
        self.words = set()

    def capture(self, s):
        if s not in self.words:
            self.privacy.check(s)
            self.words.add(s)

    def __call__(self, c, value, x, y, size, color=INK, style="h7", align="l", limit=0, alpha=1):
        s = str(value)
        if not s or alpha <= 0:
            return 0
        self.capture(s)
        w = width(s, size, style)
        if limit and w > limit:
            size *= limit/w
            w = width(s, size, style)
        if align == "c":
            x -= w/2
        elif align == "r":
            x -= w
        for part, f, advance in runs(s, size, style):
            c.drawString(part, x, y, f, brush(color, alpha))
            x += advance
        return w


def image(c, im, x, y, w, h):
    if hasattr(S, "SamplingOptions"):
        c.drawImageRect(im, rect(x, y, w, h), S.SamplingOptions(S.FilterMode.kLinear))
    else:
        c.drawImageRect(im, rect(x, y, w, h), S.Paint(FilterQuality=S.kLow_FilterQuality))


def hero_image(filename, fit_silhouette=False):
    with Image.open(filename) as source:
        im = source.convert("RGBA")
    if fit_silhouette:
        # KiCad can include a broad, translucent floor shadow in the PNG. Keep it
        # out of the fit so the solid outline registers with the vector drawing.
        alpha = im.getchannel("A")
        if alpha.getextrema()[1] == 255:
            im.putalpha(alpha.point(lambda a: max(0, round((a-200)*255/55))))
    bounds = im.getchannel("A").getbbox()
    if not bounds:
        raise ValueError("Empty hero image")
    im = im.crop(bounds)
    im.thumbnail((1500, 900), Image.Resampling.LANCZOS)
    pad = max(4, round(max(im.size)*.075))
    base = Image.new("RGBA", (im.width+pad*2, im.height+pad*2))
    shadows = ((.29, .31, .22), (.13, .10, .2), (.065, .015, .7))
    if fit_silhouette:
        shadows = ((.12, .15, .18), (.045, .035, .24))
    for offset, blur, opacity in shadows:
        shadow = Image.new("RGBA", base.size, (18, 43, 53, 0))
        mask = Image.new("L", base.size)
        mask.paste(im.getchannel("A"), (pad, pad+round(offset*pad)))
        shadow.putalpha(mask.filter(ImageFilter.GaussianBlur(blur*pad)).point(
            lambda x: round(x*opacity)))
        base.alpha_composite(shadow)
    base.alpha_composite(im, (pad, pad))
    result = S.Image.fromarray(np.asarray(base))
    return (result, im.size) if fit_silhouette else result


def hero(c, im, cx, cy, w, h):
    scale = min(w/im.width(), h/im.height())
    w, h = im.width()*scale, im.height()*scale
    image(c, im, cx-w/2, cy-h/2, w, h)
