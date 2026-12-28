"""Titles for the benchmark cut, scaled from a square 1080px canvas."""

from PIL import ImageDraw, ImageFont

RED = "#ff2549"
WHITE = "#fff4ef"


def face(size, condensed):
    names = (
        ["Impact.ttf", "DIN Condensed Bold.ttf", "DejaVuSansCondensed-Bold.ttf"]
        if condensed
        else ["Courier New Bold.ttf", "DejaVuSansMono-Bold.ttf"]
    )
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


class Titles:
    def __init__(self, size):
        self.scale = size / 1080
        self.faces = {k: face(round(k * self.scale), k >= 48) for k in (28, 34, 48, 88)}

    def paint(self, image, name, stats, t, files, commit, progress):
        d = ImageDraw.Draw(image)
        s = self.scale

        def text(x, y, value, k, color=WHITE, align="l", limit=980):
            f = self.faces[k]
            if f.getlength(value) > limit * s:
                f = face(max(10, int(k * s * s * limit / f.getlength(value))), k >= 48)
            d.text((x * s, y * s), value, font=f, anchor=align + "t", fill=color)

        def box(x, y, w, h, color):
            d.rectangle((x * s, y * s, (x + w) * s, (y + h) * s), fill=color)

        for i, h in enumerate([25, 49, 36]):
            box(54 + i * 15, 96 - h, 10, h, RED)
        text(110, 52, "BLOODLINE", 48, RED)
        text(1026, 63, name, 28, align="r", limit=580)
        box(54, 130, 972, 1, "#622331")
        for x in (54, 1026):
            box(x - 6, 130, 12, 1, WHITE)
            box(x, 124, 1, 12, WHITE)
        if t < 0.075 or progress == 1:
            caption = f"{commit:,} COMMIT{'S' if commit != 1 else ''}   /   {files:,} FILE{'S' if files != 1 else ''}"
        elif t < 0.36:
            caption = "ONE TOWER PER FILE"
        elif t < 0.57:
            caption = "MORE LINES, TALLER TOWERS"
        else:
            caption = "EDITS FLASH WHITE"
        text(540, 166, caption, 34, align="m")
        left, right = (f"{files:,}", f"{commit:,}")
        a, b = "FILES", "COMMITS" if commit != 1 else "COMMIT"
        if t < 0.075 or t > 0.76:
            left, right = f"{stats[0] / 1000:.0f} kB", f"{stats[1]:.1f} ms"
            a, b = "BLOOD ENGINE", "REPLAY + LAYOUT"
        box(54, 818, 972, 3, "#45111c")
        box(54, 818, 972 * progress, 3, RED)
        for x, value, caption in [(285, left, a), (795, right, b)]:
            text(x, 856, value, 88, align="m", limit=450)
            text(x, 970, caption, 28, RED, "m")
        box(540, 861, 1, 130, "#622331")
