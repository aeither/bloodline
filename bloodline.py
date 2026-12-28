"""Render a first-parent Git walk as a film."""

import argparse
import math
import os
import subprocess
import tempfile
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from benchmark import measure
from history import HistoryError, extract
from titles import Titles

ROOT = Path(__file__).resolve().parent
FPS = 30
PALETTE = ["47cbd8", "9b99ff", "478dff", "ff796a", "55afff", "76ebc3"]


def cube():
    points = []
    for axis in range(3):
        for face in [-1, 1]:
            for u, v in [(0, 0), (1, 0), (1, 1), (1, 1), (0, 1), (0, 0)]:
                p = np.roll([face * 0.5, u - 0.5, v - 0.5], axis)
                p[1] += 0.5
                points.append(p)
    return np.array(points, "f4")


def font(size):
    for path in [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "DejaVuSans-Bold.ttf",
    ]:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def smooth(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


class Film:
    def __init__(self, data, name, size, stats=None):
        self.stats = stats
        if stats:
            self.titles = Titles(size)
        self.name, self.size = name, size
        self.lots = []
        self.events = []
        self.districts = {}
        for line in data.splitlines():
            kind, x, y = line.split(" ", 2)
            if kind == "L":
                z, d = y.split(" ", 1)
                self.lots.append(
                    (int(z), int(x), self.districts.setdefault(d, len(self.districts)))
                )
            elif kind == "C":
                self.last = (int(x), y)
            else:
                self.events.append((int(x), int(y), *self.last))
        if not self.events:
            raise ValueError("History contains no file changes")
        a = np.array(self.lots)
        pos = a[:, :2] + np.floor(a[:, :2] / 5) * 0.62
        if np.ptp(pos[:, 1]) > np.ptp(pos[:, 0]):
            pos = pos[:, ::-1]
        self.center = (pos.min(0) + pos.max(0)) / 2
        self.span = max(6, np.ptp(pos, axis=0).max() + 3)
        self.pos = pos
        self.n = len(a)
        self.buf = np.zeros((self.n, 7), "f4")
        self.buf[:, :2] = pos
        palette = (
            ["ef1534", "c6072a", "ff3a41", "a60a21", "ff1230", "fb5162"]
            if stats
            else PALETTE
        )
        self.buf[:, 4:] = (
            np.array([list(bytes.fromhex(c)) for c in palette])[a[:, 2] % len(palette)]
            / 255
        )
        ctx = gl.create_standalone_context(require=330)
        ctx.enable(gl.DEPTH_TEST)
        self.fbo = ctx.simple_framebuffer((size * 2, size * 2), components=3)
        self.fbo.use()
        self.prog = ctx.program(
            vertex_shader=(ROOT / "tower.vert").read_text(),
            fragment_shader=(ROOT / "tower.frag").read_text(),
        )
        self.prog["crimson"].value = bool(stats)
        self.instances = ctx.buffer(self.buf)
        self.vao = ctx.vertex_array(
            self.prog,
            [
                (ctx.buffer(cube()), "3f", "corner"),
                (self.instances, "2f 2f 3f /i", "lot", "state", "tint"),
            ],
        )
        self.fonts = {k: font(round(k * size / 1080)) for k in (24, 30, 38, 64)}
        self.reset()

    def reset(self):
        self.index = 0
        self.lines = np.full(self.n, -1)
        self.updated = np.full(self.n, -100.0)
        self.height = np.zeros(self.n)

    def frame(self, t):
        # One continuous, looping camera move with an opening preview.
        reveal = (t - 0.075) / 0.79
        progress = 1 if reveal < 0 else min(1, reveal) * (0.47 + 0.53 * min(1, reveal))
        target = max(1, round(len(self.events) * progress))
        if target < self.index:
            self.reset()
        for i in range(self.index, target):
            lot, lines, commit, date = self.events[i]
            self.lines[lot] = lines
            self.updated[lot] = t if reveal >= 0 else -100
        self.index = target
        _, _, commit, date = self.events[target - 1]
        if target == len(self.events):
            commit, date = self.last
        alive = self.lines >= 0
        age = t - self.updated
        h = (0.38 + np.log1p(self.lines.clip(0)) ** 4.15 * 0.00215) * alive
        h = np.minimum(h, self.span * 0.22)
        self.height += (h - self.height) * (0.24 if reveal >= 0 else 1)
        self.buf[:, 2] = self.height
        self.buf[:, 3] = np.exp(-age * 60)
        self.instances.write(self.buf)
        a = 0.49 + 0.79 * math.sin(math.pi * t) ** 2
        e = (0.64 if self.stats else 0.54) - (0.46 if self.stats else 0.36) * math.sin(
            math.pi * t
        ) ** 4
        width = self.span * (1.28 - 0.87 * math.sin(math.pi * t) ** 4)
        self.prog["camera"].value = (a, e, width)
        self.prog["focus"].value = tuple(
            self.center
            + np.array([0.055, 0.025]) * self.span * math.sin(math.pi * t) ** 4
        )
        bg = (8, 5, 7) if self.stats else (6, 12, 29)
        self.fbo.clear(*(v / 255 for v in bg), 1, depth=1)
        self.vao.render(instances=self.n)
        s = self.size
        im = (
            Image.frombytes("RGB", (s * 2, s * 2), self.fbo.read())
            .transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            .resize((s, s), Image.Resampling.LANCZOS)
        )
        glow = (
            im.resize((s // 4, s // 4))
            .filter(ImageFilter.GaussianBlur(3))
            .resize((s, s))
        )
        im = ImageChops.add(im, glow.point(lambda x: x * 0.36))
        # Keep the typography clear even as the lens passes over rooftops.
        mask = Image.new("L", (1, s))
        top, bottom = (0.18, 0.76) if self.stats else (0.13, 0.825)
        mask.putdata(
            [
                round(255 * smooth(min((i / s - top) * 7, (bottom - i / s) * 8)))
                for i in range(s)
            ]
        )
        im = Image.composite(im, Image.new("RGB", im.size, bg), mask.resize(im.size))
        if self.stats:
            self.titles.paint(
                im, self.name, self.stats, t, alive.sum(), commit, progress
            )
            return im
        draw = ImageDraw.Draw(im)

        def label(x, y, msg, k, col="#f4f8ff", anchor="la"):
            draw.text(
                (x * s / 1080, y * s / 1080),
                msg,
                font=self.fonts[k],
                fill=col,
                anchor=anchor,
            )

        label(58, 52, "BLOODLINE    /    GIT HISTORY IN 3D", 24, "#72e6f4")
        title = self.name
        while len(title) > 1 and self.fonts[64].getlength(title) > s * 0.88:
            title = title[:-1]
        label(58, 91, title, 64)
        caption = (
            "Every file is a building."
            if t < 0.29
            else "More lines, taller towers."
            if t < 0.52
            else "Edits light up in gold."
            if t < 0.78
            else "Every file is a building."
        )
        label(58, 838, caption, 38, "#ffb781")
        label(1022, 52, date, 24, "#afbed7", "ra")
        label(58, 922, f"{alive.sum():,} files", 38)
        label(
            1022,
            926,
            f"{commit:,} commit" + ("s" if commit != 1 else ""),
            30,
            "#afbed7",
            "ra",
        )
        draw.line(
            (0.055 * s, 0.932 * s, 0.945 * s, 0.932 * s), "#20304b", max(1, s // 240)
        )
        draw.line(
            (0.055 * s, 0.932 * s, (0.055 + 0.89 * progress) * s, 0.932 * s),
            "#ff915e",
            max(1, s // 240),
        )
        return im


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("city.mp4"))
    parser.add_argument("--name")
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Measure the Blood engine and render the crimson benchmark cut",
    )
    parser.add_argument(
        "--seconds", type=int, default=15, choices=range(3, 61), metavar="3-60"
    )
    parser.add_argument(
        "--size", type=int, default=1080, choices=[540, 720, 1080, 1440]
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output exists. Choose another filename.")
    try:
        log = extract(args.repo)
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "engine"
            subprocess.run(
                ["blood", "build", "--release", "-o", binary],
                cwd=ROOT / "city",
                check=True,
            )
            stats = None
            if args.benchmark:
                raw, stats = measure(binary, log)
            else:
                raw = subprocess.check_output([binary], input=log)
            data = raw.decode()
        film = Film(data, args.name or args.repo.resolve().name, args.size, stats)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
            movie = Path(tmp) / "out.mp4"
            with subprocess.Popen(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "rawvideo",
                    "-s",
                    f"{args.size}x{args.size}",
                    "-pix_fmt",
                    "rgb24",
                    "-r",
                    str(FPS),
                    "-i",
                    "-",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "fast",
                    "-crf",
                    "16",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    movie,
                ],
                stdin=subprocess.PIPE,
            ) as enc:
                count = FPS * args.seconds
                for i in range(count):
                    enc.stdin.write(film.frame(i / count).tobytes())
                enc.stdin.close()
                if enc.wait():
                    raise RuntimeError("Encoding failed")
            os.link(movie, args.output)
    except (
        OSError,
        ValueError,
        RuntimeError,
        HistoryError,
        subprocess.CalledProcessError,
    ) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
