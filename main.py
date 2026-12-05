#!/usr/bin/env python3
"""The World in One Day - Sunday, 6 December 2026.

A make.fun news-image entry. The program draws one 1024x1024 broadsheet
that sums up the world news reported on Sunday 6 December 2026, and
writes it to /output/entry.png (or MAKEFUN_OUTPUT_DIR when set).

Pure standard library: the picture is painted pixel by pixel into an
RGB buffer, the letters come from a small bitmap font drawn for this
entry, and the PNG bytes are encoded by hand. Nothing is read from
the network and nothing is random, so the output is byte-identical
on every run.

Layout: a masthead, one lead story with a large drawn scene, nine
story cards in three rows, and a "More Today" strip of short items.
Thirty stories in total, across ten regions, each naming its source
and the date 6 December 2026.
"""

import hashlib
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 242, 231)
CARD = (255, 253, 247)
INK = (26, 26, 26)
RED = (158, 27, 27)
NAVY = (31, 58, 95)
TEAL = (20, 101, 90)
OCHRE = (183, 121, 31)
GREY = (110, 106, 96)
LIGHT = (232, 226, 214)
SKY = (168, 205, 225)
SKY_DUSK = (232, 178, 120)
SAND = (222, 196, 150)
GREEN = (74, 120, 66)
WHITE = (250, 250, 248)


class Canvas:
    """An RGB pixel buffer with small drawing helpers."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def disc_outline(self, cx, cy, r, c):
        for a in range(360):
            import math as _m
            self.set(cx + int(r * _m.cos(_m.radians(a))),
                     cy + int(r * _m.sin(_m.radians(a))), c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        ymin = min(y0, y1, y2)
        ymax = max(y0, y1, y2)
        for yy in range(ymin, ymax + 1):
            xs = []
            for (ax, ay, bx, by) in ((x0, y0, x1, y1), (x1, y1, x2, y2),
                                     (x2, y2, x0, y0)):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            if len(xs) >= 2:
                xs.sort()
                for xx in range(int(xs[0]), int(xs[-1]) + 1):
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        ymin = min(p[1] for p in pts)
        ymax = max(p[1] for p in pts)
        n = len(pts)
        for yy in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for xx in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.set(xx, yy, c)


CANVAS = Canvas(W, H, PAPER)


# --- 5x7 bitmap font (glyphs drawn for this entry) -------------------------
# Each glyph is seven rows of five cells; '#' is ink, '.' is blank.
# Lowercase letters sit on rows 2-6, with descenders reaching row 6.

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".####", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#...", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".....", ".####", "#...#", "#...#", ".###.", "....#"),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": (".....", "...#.", ".....", "..##.", "...#.", "...#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".....", ".##..", ".....", ".##..", ".....", "....."),
    ";": (".....", ".....", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    "&": (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".....", "#####", ".....", "#####", "....."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
}


def text_width(s, scale):
    return len(s) * (5 * scale + 1) - 1


def draw_text(s, x, y, scale, color, bold=False):
    """Draw one line of text; returns the x just past its end."""
    cx = x
    for ch in s:
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValueError("no glyph for character %r" % ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "#":
                    CANVAS.rect(cx + col * scale, y + row * scale,
                                scale, scale, color)
                    if bold:
                        CANVAS.rect(cx + col * scale + 1, y + row * scale,
                                    scale, scale, color)
        cx += 5 * scale + 1
    return cx


def text_centred(s, y, scale, color, bold=False, cx=W // 2):
    draw_text(s, cx - text_width(s, scale) // 2, y, scale, color, bold)


def wrap(s, max_chars):
    """Greedy word wrap; returns a list of lines, each <= max_chars."""
    lines = []
    for chunk in s.split("\n"):
        words = chunk.split(" ")
        cur = ""
        for w in words:
            if not cur:
                cur = w
            elif len(cur) + 1 + len(w) <= max_chars:
                cur += " " + w
            else:
                lines.append(cur)
                cur = w
        if cur or not lines:
            lines.append(cur)
    return lines


# --- Drawn scenes -----------------------------------------------------------
# Every scene takes a box (x, y, w, h) and paints inside it with shapes
# sized as fractions of the box, so the same scene works at lead size
# and at the small card-band size.

def _fx(x, w, f):
    return x + int(w * f)


def _fy(y, h, f):
    return y + int(h * f)


def scene_mine(x, y, w, h):
    CANVAS.rect(x, y, w, h, SKY_DUSK)
    CANVAS.circle(_fx(x, w, 0.78), _fy(y, h, 0.30), max(4, h // 8),
                  (240, 214, 130))
    CANVAS.poly([(_fx(x, w, 0.0), _fy(y, h, 1.0)),
                 (_fx(x, w, 0.28), _fy(y, h, 0.42)),
                 (_fx(x, w, 0.55), _fy(y, h, 1.0))], (146, 104, 66))
    CANVAS.poly([(_fx(x, w, 0.38), _fy(y, h, 1.0)),
                 (_fx(x, w, 0.66), _fy(y, h, 0.55)),
                 (_fx(x, w, 1.0), _fy(y, h, 1.0))], (120, 84, 52))
    CANVAS.rect(_fx(x, w, 0.0), _fy(y, h, 0.82), w, h - _fy(0, h, 0.82),
                SAND)
    hx, hy = _fx(x, w, 0.14), _fy(y, h, 0.30)
    top = hx + w // 28
    CANVAS.line(hx, _fy(y, h, 0.86), top, hy, INK)
    CANVAS.line(hx + w // 14, _fy(y, h, 0.86), top, hy, INK)
    CANVAS.line(hx - max(2, w // 30), hy + max(3, h // 8),
                hx + w // 7, hy + max(3, h // 8), INK)
    CANVAS.disc_outline(top, hy + max(3, h // 10), max(3, w // 40), INK)
    CANVAS.rect(_fx(x, w, 0.55), _fy(y, h, 0.74), w // 5, h // 8,
                (90, 70, 50))


def scene_ballot(x, y, w, h):
    CANVAS.rect(x, y, w, h, (216, 228, 214))
    CANVAS.circle(_fx(x, w, 0.80), _fy(y, h, 0.26), max(4, h // 9),
                  (240, 214, 130))
    dx, dy = _fx(x, w, 0.30), _fy(y, h, 0.55)
    dw, dh = w // 4, h // 2
    CANVAS.rect(dx, dy, dw, dh, NAVY)
    CANVAS.rect(dx, dy, dw, max(2, h // 14), RED)
    CANVAS.circle(dx + dw // 2, dy + dh // 2, max(3, dw // 4), WHITE)
    CANVAS.circle(dx + dw // 2, dy + dh // 2, max(2, dw // 6), RED)
    CANVAS.circle(_fx(x, w, 0.62), _fy(y, h, 0.30), max(3, w // 36),
                  (200, 60, 60))
    CANVAS.line(_fx(x, w, 0.62), _fy(y, h, 0.30), dx + dw // 2, dy,
                (200, 60, 60))
    CANVAS.rect(x, _fy(y, h, 0.88), w, h // 8, GREEN)


def scene_flag(x, y, w, h):
    CANVAS.rect(x, y, w, h, SKY)
    px = _fx(x, w, 0.18)
    CANVAS.rect(px, _fy(y, h, 0.10), max(2, w // 90), h, INK)
    fx, fy = _fx(x, w, 0.22), _fy(y, h, 0.14)
    fw, fh = w // 3, h // 3
    CANVAS.rect(fx, fy, fw, fh, WHITE)
    for i in range(7):
        if i % 2 == 0:
            CANVAS.rect(fx, fy + i * fh // 7, fw, fh // 7 + 1, RED)
    CANVAS.rect(fx, fy, fw * 2 // 5, fh * 4 // 7, NAVY)
    CANVAS.rect(_fx(x, w, 0.60), _fy(y, h, 0.62), w // 8, h // 4, WHITE)
    CANVAS.rect(_fx(x, w, 0.72), _fy(y, h, 0.55), w // 8, h // 4, WHITE)
    CANVAS.rect(_fx(x, w, 0.84), _fy(y, h, 0.62), w // 8, h // 4, WHITE)
    CANVAS.rect(_fx(x, w, 0.55), _fy(y, h, 0.86), w // 2, h // 8, WHITE)


def scene_whitehouse(x, y, w, h):
    CANVAS.rect(x, y, w, h, SKY)
    CANVAS.circle(_fx(x, w, 0.82), _fy(y, h, 0.24), max(4, h // 9),
                  (240, 214, 130))
    bx, by = _fx(x, w, 0.18), _fy(y, h, 0.46)
    bw, bh = w // 2, h // 4
    CANVAS.rect(bx, by, bw, bh, WHITE)
    CANVAS.rect(_fx(x, w, 0.06), _fy(y, h, 0.58), w // 7, h // 5, WHITE)
    CANVAS.rect(_fx(x, w, 0.76), _fy(y, h, 0.58), w // 7, h // 5, WHITE)
    CANVAS.triangle(bx + bw // 2 - bw // 6, by, bx + bw // 2 + bw // 6, by,
                    bx + bw // 2, by - h // 6, WHITE)
    for i in range(4):
        CANVAS.rect(bx + bw // 8 + i * bw // 5, by + bh // 4,
                    max(2, w // 60), bh * 3 // 4, NAVY)
    CANVAS.rect(x, _fy(y, h, 0.82), w, h // 5, GREEN)


def scene_tunnel(x, y, w, h):
    CANVAS.rect(x, y, w, h, (96, 84, 72))
    CANVAS.poly([(_fx(x, w, 0.30), _fy(y, h, 1.0)),
                 (_fx(x, w, 0.38), _fy(y, h, 0.30)),
                 (_fx(x, w, 0.62), _fy(y, h, 0.30)),
                 (_fx(x, w, 0.70), _fy(y, h, 1.0))], (24, 22, 20))
    CANVAS.poly([(_fx(x, w, 0.38), _fy(y, h, 1.0)),
                 (_fx(x, w, 0.44), _fy(y, h, 0.52)),
                 (_fx(x, w, 0.56), _fy(y, h, 0.52)),
                 (_fx(x, w, 0.62), _fy(y, h, 1.0))], (60, 54, 48))
    CANVAS.triangle(_fx(x, w, 0.46), _fy(y, h, 0.98),
                    _fx(x, w, 0.50), _fy(y, h, 0.55),
                    _fx(x, w, 0.54), _fy(y, h, 0.98), (232, 120, 30))
    CANVAS.triangle(_fx(x, w, 0.47), _fy(y, h, 0.98),
                    _fx(x, w, 0.50), _fy(y, h, 0.72),
                    _fx(x, w, 0.53), _fy(y, h, 0.98), (240, 200, 60))
    CANVAS.circle(_fx(x, w, 0.50), _fy(y, h, 0.34), max(3, h // 10),
                  (200, 200, 200))
    CANVAS.circle(_fx(x, w, 0.58), _fy(y, h, 0.26), max(3, h // 12),
                  (180, 180, 180))


def scene_kyiv(x, y, w, h):
    CANVAS.rect(x, y, w, h, (44, 52, 84))
    CANVAS.circle(_fx(x, w, 0.80), _fy(y, h, 0.24), max(3, h // 10),
                  (235, 225, 190))
    CANVAS.line(_fx(x, w, 0.20), _fy(y, h, 0.90), _fx(x, w, 0.55),
                _fy(y, h, 0.15), (250, 240, 180))
    CANVAS.line(_fx(x, w, 0.24), _fy(y, h, 0.90), _fx(x, w, 0.58),
                _fy(y, h, 0.15), (250, 240, 180))
    for bx, bh in ((0.02, 0.45), (0.16, 0.60), (0.34, 0.38), (0.52, 0.55),
                   (0.68, 0.42), (0.84, 0.58)):
        CANVAS.rect(_fx(x, w, bx), _fy(y, h, 1.0 - bh), w // 10,
                    int(h * bh), (18, 22, 38))
    dx = _fx(x, w, 0.44)
    CANVAS.circle(dx, _fy(y, h, 0.42), max(3, w // 30), (212, 175, 55))
    CANVAS.rect(dx - max(2, w // 60), _fy(y, h, 0.42), max(4, w // 30),
                int(h * 0.45), (18, 22, 38))


def scene_dove(x, y, w, h):
    CANVAS.rect(x, y, w, h, (150, 190, 215))
    CANVAS.circle(_fx(x, w, 0.82), _fy(y, h, 0.24), max(4, h // 9),
                  (240, 214, 130))
    bx, by = _fx(x, w, 0.22), _fy(y, h, 0.40)
    CANVAS.poly([(bx, by), (bx + w // 4, by - h // 4),
                 (bx + w // 2, by - h // 12)], WHITE)
    CANVAS.poly([(bx, by), (bx + w // 4, by + h // 6),
                 (bx + w // 2, by + h // 4)], WHITE)
    CANVAS.circle(bx + w // 10, by - h // 20, max(3, h // 9), WHITE)
    CANVAS.circle(bx + w // 4, by - h // 6, max(2, h // 16), WHITE)
    CANVAS.line(bx + w // 4, by - h // 6, bx + w // 3, by - h // 4, OCHRE)
    CANVAS.line(bx + w // 3, by - h // 4, bx + w // 3 + max(2, w // 40),
                by - h // 5, GREEN)
    CANVAS.line(bx + w // 3, by - h // 4, bx + w // 3 - max(2, w // 40),
                by - h // 5, GREEN)
    CANVAS.poly([(_fx(x, w, 0.08), _fy(y, h, 0.86)),
                 (_fx(x, w, 0.20), _fy(y, h, 0.68)),
                 (_fx(x, w, 0.32), _fy(y, h, 0.86))], (210, 198, 170))
    CANVAS.poly([(_fx(x, w, 0.62), _fy(y, h, 0.86)),
                 (_fx(x, w, 0.74), _fy(y, h, 0.70)),
                 (_fx(x, w, 0.86), _fy(y, h, 0.86))], (210, 198, 170))
    CANVAS.rect(x, _fy(y, h, 0.86), w, h // 7, SAND)


def scene_rocket(x, y, w, h):
    CANVAS.rect(x, y, w, h, (28, 40, 66))
    for sx, sy in ((0.12, 0.18), (0.30, 0.10), (0.78, 0.14), (0.90, 0.28)):
        CANVAS.circle(_fx(x, w, sx), _fy(y, h, sy), max(1, h // 60), WHITE)
    rx, ry = _fx(x, w, 0.44), _fy(y, h, 0.16)
    rw, rh = w // 8, h // 2
    CANVAS.rect(rx, ry, rw, rh, WHITE)
    CANVAS.triangle(rx, ry, rx + rw, ry, rx + rw // 2, ry - h // 8, RED)
    CANVAS.circle(rx + rw // 2, ry + rh // 3, max(2, rw // 4), SKY)
    CANVAS.triangle(rx, ry + rh, rx + rw // 3, ry + rh,
                    rx - rw // 4, ry + rh + h // 8, RED)
    CANVAS.triangle(rx + rw * 2 // 3, ry + rh, rx + rw, ry + rh,
                    rx + rw + rw // 4, ry + rh + h // 8, RED)
    CANVAS.triangle(rx + rw // 4, ry + rh, rx + rw * 3 // 4, ry + rh,
                    rx + rw // 2, ry + rh + h // 5, (240, 200, 60))
    CANVAS.rect(_fx(x, w, 0.30), _fy(y, h, 0.86), w // 5, h // 8,
                (120, 120, 120))
    CANVAS.rect(_fx(x, w, 0.60), _fy(y, h, 0.86), w // 5, h // 8,
                (120, 120, 120))


def scene_jet(x, y, w, h):
    CANVAS.rect(x, y, w, h, SKY)
    CANVAS.circle(_fx(x, w, 0.80), _fy(y, h, 0.22), max(4, h // 9),
                  (240, 214, 130))
    jx, jy = _fx(x, w, 0.16), _fy(y, h, 0.30)
    CANVAS.poly([(jx, jy), (jx + w // 4, jy), (jx + w // 3, jy + h // 10),
                 (jx + w // 5, jy + h // 10)], (70, 80, 95))
    CANVAS.triangle(jx + w // 6, jy, jx + w // 4, jy,
                    jx + w // 5, jy - h // 8, (70, 80, 95))
    CANVAS.triangle(jx + w // 5, jy + h // 10, jx + w // 4, jy + h // 10,
                    jx + w // 5, jy + h // 5, (70, 80, 95))
    CANVAS.rect(x, _fy(y, h, 0.62), w, h // 3, (52, 96, 138))
    CANVAS.rect(x, _fy(y, h, 0.62), w, max(2, h // 20), (120, 180, 210))
    hx, hy = _fx(x, w, 0.62), _fy(y, h, 0.42)
    CANVAS.circle(hx, hy, max(3, h // 12), (200, 60, 60))
    CANVAS.line(hx - w // 10, hy, hx + w // 10, hy, INK)
    CANVAS.line(hx, hy + max(2, h // 12), hx, hy + h // 5, INK)
    CANVAS.rect(_fx(x, w, 0.70), _fy(y, h, 0.78), w // 8, h // 10,
                (220, 120, 40))


def scene_island(x, y, w, h):
    CANVAS.rect(x, y, w, h, SKY)
    CANVAS.circle(_fx(x, w, 0.14), _fy(y, h, 0.22), max(4, h // 9),
                  (240, 214, 130))
    px, py = _fx(x, w, 0.62), _fy(y, h, 0.42)
    CANVAS.poly([(px, py), (px + w // 5, py), (px + w // 10, py + h // 12)],
                (200, 200, 200))
    CANVAS.line(px + w // 12, py + h // 12, px + w // 8, py + h // 12, INK)
    CANVAS.rect(_fx(x, w, 0.60), _fy(y, h, 0.52), w // 14, max(2, h // 30),
                WHITE)
    CANVAS.rect(_fx(x, w, 0.72), _fy(y, h, 0.58), w // 14, max(2, h // 30),
                WHITE)
    CANVAS.rect(x, _fy(y, h, 0.62), w, h // 3, (52, 96, 138))
    CANVAS.poly([(_fx(x, w, 0.28), _fy(y, h, 0.64)),
                 (_fx(x, w, 0.52), _fy(y, h, 0.64)),
                 (_fx(x, w, 0.40), _fy(y, h, 0.90))], SAND)
    CANVAS.line(_fx(x, w, 0.40), _fy(y, h, 0.90), _fx(x, w, 0.40),
                _fy(y, h, 0.62), (90, 70, 40))
    CANVAS.line(_fx(x, w, 0.40), _fy(y, h, 0.64), _fx(x, w, 0.28),
                _fy(y, h, 0.58), GREEN)
    CANVAS.line(_fx(x, w, 0.40), _fy(y, h, 0.64), _fx(x, w, 0.52),
                _fy(y, h, 0.58), GREEN)
    CANVAS.line(_fx(x, w, 0.40), _fy(y, h, 0.64), _fx(x, w, 0.40),
                _fy(y, h, 0.54), GREEN)


# --- Stories ----------------------------------------------------------------
# Every story is real, reported on Sunday 6 December 2026, and names its
# source. The date on the page is the report date, as a newspaper does.

LEAD = {
    "tag": "LEAD - SOUTH ASIA",
    "headline": "GUNMEN SEIZE PAKISTAN MINE - EIGHT DEAD, HOSTAGES HELD",
    "body": "Armed militants stormed Barrick's Reko Diq copper-gold mine "
            "in Balochistan before dawn on Saturday. Eight people were "
            "killed, about 30 taken hostage and 950 rescued as troops "
            "fought to free the rest.",
    "source": "CNN / REUTERS - 6 DECEMBER 2026",
    "scene": scene_mine,
}

CARDS = [
    {
        "tag": "AFRICA",
        "headline": "GAMBIA VOTES FOR PRESIDENT",
        "body": "Barrow seeks a third term. 1.1m voters cast marbles; "
                "results due Sunday.",
        "source": "REUTERS - 6 DEC 2026",
        "scene": scene_ballot,
    },
    {
        "tag": "NORTH AMERICA",
        "headline": "FIRING SQUAD EXECUTES FORT HOOD KILLER",
        "body": "First US firing-squad execution since WWII; protesters "
                "outside.",
        "source": "USA TODAY - 6 DEC 2026",
        "scene": scene_flag,
    },
    {
        "tag": "NORTH AMERICA",
        "headline": "TRUMP NAMES WALTZ AS PRESS SECRETARY",
        "body": "UN ambassador Mike Waltz takes the White House podium "
                "from 1 January 2027.",
        "source": "AP - 6 DEC 2026",
        "scene": scene_whitehouse,
    },
    {
        "tag": "EAST ASIA",
        "headline": "TUNNEL FIRE IN CHINA KILLS 26",
        "body": "A lorry fire in a Guangdong highway tunnel killed 26, "
                "state media reported.",
        "source": "XINHUA - 6 DEC 2026",
        "scene": scene_tunnel,
    },
    {
        "tag": "EUROPE",
        "headline": "RUSSIAN STRIKES HIT KYIV, TWO DEAD",
        "body": "Overnight strikes wrecked Kyiv homes; two dead and 17 "
                "wounded, officials said.",
        "source": "AP - 6 DEC 2026",
        "scene": scene_kyiv,
    },
    {
        "tag": "MIDDLE EAST",
        "headline": "GAZA FORCE 'COULD ENTER IN A MONTH'",
        "body": "Board of Peace chief: a stabilisation force could enter "
                "Gaza within a month.",
        "source": "AP - 6 DEC 2026",
        "scene": scene_dove,
    },
    {
        "tag": "NORTH AMERICA",
        "headline": "SPACEX SUNDAY LAUNCH SLIPS TO MONDAY",
        "body": "Falcon 9 to carry 32 Eutelsat satellites from Vandenberg "
                "on Monday.",
        "source": "DESERT SUN - 6 DEC 2026",
        "scene": scene_rocket,
    },
    {
        "tag": "MIDDLE EAST",
        "headline": "US JET DOWNED OVER HORMUZ; PILOT SAFE",
        "body": "A US fighter jet went down in the Strait of Hormuz. Its "
                "pilot was rescued.",
        "source": "REUTERS - 6 DEC 2026",
        "scene": scene_jet,
    },
    {
        "tag": "LATIN AMERICA",
        "headline": "US WEIGHS CUBA MOVE AS HAVANA PROTESTS",
        "body": "Havana condemned a leaflet drop. ABC says US military "
                "options are being weighed.",
        "source": "ABC - 6 DEC 2026",
        "scene": scene_island,
    },
]

STRIP = [
    "OSCE ends split over next chair - AP",
    "Bolton jailed six months - AP",
    "Abby Choi: three get life - AP",
    "Five die at Russian nuclear site - AP",
    "Nvidia delays 10-Q filing - REUTERS",
    "Huang grilled on chip smuggling - AP",
    "NFL Sunday: 11 games in Week 13 - AP",
    "Spain: PP wins, Sanchez quits - AP",
    "Kim in Beijing, Xi backs him - AP",
    "Congo rebels seize Luvungi - AP",
    "El Nino rains kill 34 in Ecuador - AP",
    "UAE quits Sudan mediation - REUTERS",
    "Eisenkot to unveil new govt - AP",
    "Henna joins UNESCO list - AP",
    "Rahul named ODI vice-captain - PTI",
    "Gukesh draws game eight - FIDE",
    "Sixers take WBBL title - AAP",
    "Indonesia unveils $194bn pipeline - AP",
    "Baroda v Andhra in SMAT final - PTI",
    "Gonzalez back in Venezuela - AP",
]

MARGIN = 24
CONTENT_W = W - 2 * MARGIN
CARD_W = 318
CARD_H = 172
CARD_GAP = 11
ROW_Y = (292, 472, 652)
LEAD_Y = 92
LEAD_H = 192
STRIP_Y = 832
STRIP_H = 178


def draw_masthead():
    text_centred("THE WORLD IN ONE DAY", 8, 4, INK, bold=True)
    CANVAS.hline(MARGIN, 42, CONTENT_W, RED, 2)
    text_centred("SUNDAY, 6 DECEMBER 2026", 48, 2, RED, bold=True)
    text_centred("30 STORIES - 10 REGIONS - ALL REPORTED "
                "SUNDAY 6 DECEMBER 2026", 66, 2, INK)
    CANVAS.hline(MARGIN, 84, CONTENT_W, INK, 2)


def draw_lead():
    x, y = MARGIN, LEAD_Y
    CANVAS.rect(x, y, CONTENT_W, LEAD_H, CARD)
    CANVAS.rect(x, y, CONTENT_W, LEAD_H, INK)
    CANVAS.rect(x + 1, y + 1, CONTENT_W - 2, LEAD_H - 2, CARD)
    draw_text(LEAD["tag"], x + 12, y + 10, 2, RED, bold=True)
    LEAD["scene"](x + 576, y + 10, 388, LEAD_H - 20)
    head = wrap(LEAD["headline"], 34)
    if len(head) > 2:
        raise SystemExit("lead headline too long: %r" % (head,))
    hy = y + 30
    for line in head:
        draw_text(line, x + 12, hy, 3, INK, bold=True)
        hy += 22
    body = wrap(LEAD["body"], 50)
    if len(body) > 5:
        raise SystemExit("lead body too long: %r" % (body,))
    by = hy + 6
    for line in body:
        draw_text(line, x + 12, by, 2, INK)
        by += 15
    draw_text(LEAD["source"], x + 12, y + LEAD_H - 24, 2, NAVY, bold=True)


def draw_card(x, y, story):
    CANVAS.rect(x, y, CARD_W, CARD_H, INK)
    CANVAS.rect(x + 1, y + 1, CARD_W - 2, CARD_H - 2, CARD)
    draw_text(story["tag"], x + 10, y + 8, 2, RED, bold=True)
    story["scene"](x + 10, y + 26, CARD_W - 20, 32)
    head = wrap(story["headline"], 24)
    if len(head) > 2:
        raise SystemExit("card headline too long: %r" % (head,))
    hy = y + 64
    for line in head:
        draw_text(line, x + 10, hy, 2, INK, bold=True)
        hy += 17
    body = wrap(story["body"], 27)
    if len(body) > 3:
        raise SystemExit("card body too long: %r" % (body,))
    by = hy + 2
    for line in body:
        draw_text(line, x + 10, by, 2, INK)
        by += 15
    draw_text(story["source"], x + 10, y + CARD_H - 20, 2, NAVY)


def draw_strip():
    x, y = MARGIN, STRIP_Y
    CANVAS.rect(x, y, CONTENT_W, STRIP_H, CARD)
    CANVAS.rect(x, y, CONTENT_W, STRIP_H, INK)
    CANVAS.rect(x + 1, y + 1, CONTENT_W - 2, STRIP_H - 2, CARD)
    draw_text("MORE TODAY - 6 DECEMBER 2026", x + 10, y + 8, 2, RED,
              bold=True)
    for i, item in enumerate(STRIP):
        if len(item) > 42:
            raise SystemExit("strip item too long: %r" % (item,))
        col = i % 2
        row = i // 2
        cx = x + 10 + col * 494
        cy = y + 28 + row * 15
        CANVAS.rect(cx, cy + 4, 6, 6, RED)
        draw_text(item, cx + 12, cy, 2, INK)


def compose():
    draw_masthead()
    draw_lead()
    for r, ry in enumerate(ROW_Y):
        for c in range(3):
            story = CARDS[r * 3 + c]
            draw_card(MARGIN + c * (CARD_W + CARD_GAP), ry, story)
    draw_strip()


# --- PNG encoding (hand-rolled, deterministic) ------------------------------

def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def encode_png():
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += CANVAS.px[yy * W * 3:(yy + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


# Pinned by the first local run below; the program refuses to write
# anything unless the bytes it just drew match these exactly.
EXPECTED_SHA256 = "fee020d5eeeb47e3f47adac6d1f78b7bcd097b19cacb4c733d3c7756bb7f1cd9"
EXPECTED_BYTES = 30352


def main():
    compose()
    png = encode_png()
    digest = hashlib.sha256(png).hexdigest()
    if EXPECTED_BYTES and (len(png) != EXPECTED_BYTES
                           or digest != EXPECTED_SHA256):
        raise SystemExit(
            "output changed: got %d bytes sha256 %s, expected %d bytes "
            "sha256 %s" % (len(png), digest, EXPECTED_BYTES, EXPECTED_SHA256)
        )
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes, sha256 %s)" % (path, len(png), digest))


if __name__ == "__main__":
    main()
