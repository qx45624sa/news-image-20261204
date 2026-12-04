#!/usr/bin/env python3
"""The world in one day: Friday 4 December 2026, drawn as one image.

Reads data.json (26 real, sourced stories from 4 Dec 2026) next to this
file and renders a 1024x1024 PNG to /output/entry.png (or
$MAKEFUN_OUTPUT_DIR / $OUTPUT_PATH, else ./output/entry.png).

Deterministic, offline, STANDARD LIBRARY ONLY: the PNG encoder (zlib +
struct CRCs), the 5x7 bitmap font and the world-map outlines are all
implemented here from scratch. No Pillow, no downloaded fonts, no network,
no clock, no randomness -- two runs write byte-identical files.

Run:  python3 main.py
"""

import json
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
INK = (24, 32, 44)          # near-black text
PAPER = (247, 243, 234)     # warm paper
NAVY = (18, 38, 63)         # header band
NAVY_LT = (38, 64, 96)
OCEAN = (191, 217, 232)     # map sea
LAND = (233, 214, 163)      # map land fill
LAND_EDGE = (150, 122, 66)  # map land outline
GRID = (164, 196, 214)      # map graticule
RED = (178, 34, 22)         # story markers
WHITE = (255, 255, 255)
MUTE = (96, 104, 116)
RULE = (196, 188, 172)

SECTIONS = [
    ("WAR & SECURITY", (178, 34, 22)),
    ("POLITICS & DIPLOMACY", (29, 78, 137)),
    ("ECONOMY & TECHNOLOGY", (30, 122, 52)),
    ("CLIMATE & SCIENCE", (14, 124, 123)),
    ("SPORT, CULTURE & SOCIETY", (122, 74, 18)),
]

# ------------------------------------------------------------------- font
# 5x7 bitmap font, authored here. "#" is a set pixel, "." is clear.
def _g(rows):
    return [sum((1 << (4 - x)) for x, c in enumerate(r) if c == "#")
            for r in rows]

FONT = {
    "A": _g([".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"]),
    "B": _g(["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."]),
    "C": _g([".####", "#....", "#....", "#....", "#....", "#....", ".####"]),
    "D": _g(["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."]),
    "E": _g(["#####", "#....", "#....", "####.", "#....", "#....", "#####"]),
    "F": _g(["#####", "#....", "#....", "####.", "#....", "#....", "#...."]),
    "G": _g([".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."]),
    "H": _g(["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"]),
    "I": _g([".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."]),
    "J": _g(["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."]),
    "K": _g(["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"]),
    "L": _g(["#....", "#....", "#....", "#....", "#....", "#....", "#####"]),
    "M": _g(["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"]),
    "N": _g(["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"]),
    "O": _g([".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."]),
    "P": _g(["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."]),
    "Q": _g([".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"]),
    "R": _g(["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"]),
    "S": _g([".####", "#....", "#....", ".###.", "....#", "....#", "####."]),
    "T": _g(["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."]),
    "U": _g(["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."]),
    "V": _g(["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."]),
    "W": _g(["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"]),
    "X": _g(["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"]),
    "Y": _g(["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."]),
    "Z": _g(["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"]),
    "0": _g([".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."]),
    "1": _g(["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."]),
    "2": _g([".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"]),
    "3": _g(["####.", "....#", "....#", ".###.", "....#", "....#", "####."]),
    "4": _g(["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."]),
    "5": _g(["#####", "#....", "####.", "....#", "....#", "#...#", ".###."]),
    "6": _g([".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."]),
    "7": _g(["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."]),
    "8": _g([".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."]),
    "9": _g([".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."]),
    " ": _g([".....", ".....", ".....", ".....", ".....", ".....", "....."]),
    ".": _g([".....", ".....", ".....", ".....", ".....", ".##..", ".##.."]),
    ",": _g([".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."]),
    ":": _g([".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."]),
    ";": _g([".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."]),
    "!": _g(["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."]),
    "?": _g([".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."]),
    "'": _g(["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."]),
    "-": _g([".....", ".....", ".....", "#####", ".....", ".....", "....."]),
    "/": _g(["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."]),
    "(": _g(["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."]),
    ")": _g([".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."]),
    "%": _g(["#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"]),
    "&": _g([".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"]),
    "+": _g([".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."]),
    "=": _g([".....", ".....", "#####", ".....", "#####", ".....", "....."]),
    '"': _g([".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."]),
    "$": _g(["..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."]),
}

FALLBACK = FONT["?"]


def clean(text):
    """Uppercase, ASCII-only, keep only glyphs we can draw."""
    out = []
    for ch in text.upper():
        if ch in FONT:
            out.append(ch)
        elif ch in "\u2013\u2014":
            out.append("-")
        elif ch == "\u2019":
            out.append("'")
        elif ch == "\u00e9":
            out.append("E")
        elif ch == "\u00f1":
            out.append("N")
        elif ch == "\u00e7":
            out.append("C")
        elif ch == "\u00a3":
            out.append("L")
        else:
            out.append("?")
    return "".join(out)


def text_w(text, scale):
    return len(text) * (5 * scale + scale) - scale


# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        for y in range(y0, y1):
            base = (y * self.w + x0) * 3
            self.px[base:base + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def hline(self, x0, x1, y, color):
        if not (0 <= y < self.h):
            return
        x0 = max(0, x0); x1 = min(self.w, x1)
        if x1 <= x0:
            return
        base = (y * self.w + x0) * 3
        self.px[base:base + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def vline(self, x, y0, y1, color):
        if not (0 <= x < self.w):
            return
        for y in range(max(0, y0), min(self.h, y1)):
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0); dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def disc(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.hline(cx - dx, cx + dx + 1, cy + dy, color)

    def ring(self, cx, cy, r, color):
        for a in range(360):
            import math
            x = cx + int(r * math.cos(math.radians(a)) + 0.5)
            y = cy + int(r * math.sin(math.radians(a)) + 0.5)
            self.set(x, y, color)

    def fill_poly(self, pts, color):
        """Scanline fill of a polygon given as [(x, y), ...]."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.hline(int(xs[j]), int(xs[j + 1]) + 1, y, color)

    def outline_poly(self, pts, color):
        n = len(pts)
        for i in range(n):
            self.line(pts[i][0], pts[i][1], pts[(i + 1) % n][0],
                      pts[(i + 1) % n][1], color)

    def text(self, x, y, s, scale, color):
        s = clean(s)
        cx = x
        for ch in s:
            rows = FONT.get(ch, FALLBACK)
            for ry in range(7):
                bits = rows[ry]
                for rx in range(5):
                    if bits & (1 << (4 - rx)):
                        self.rect(cx + rx * scale, y + ry * scale,
                                  cx + rx * scale + scale,
                                  y + ry * scale + scale, color)
            cx += 6 * scale
        return cx

    def text_right(self, right, y, s, scale, color):
        return self.text(right - text_w(clean(s), scale), y, s, scale, color)

    def text_center(self, cx, y, s, scale, color):
        return self.text(cx - text_w(clean(s), scale) // 2, y, s, scale, color)


def wrap(text, scale, max_w):
    """Greedy word wrap; returns list of lines, each <= max_w px wide."""
    words = clean(text).split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# --------------------------------------------------------------------- png
def _chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(
        ">I", zlib.crc32(body) & 0xFFFFFFFF)


def encode_png(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + _chunk(b"IEND", b""))

# ------------------------------------------------------------- world map
# Coarse continent outlines as (lon, lat) points, equirectangular.
# Written from a world atlas by hand; simplified but recognisable.
CONTINENTS = [
    # North America
    [(-168, 66), (-161, 58), (-153, 58), (-146, 60), (-137, 58), (-130, 54),
     (-125, 49), (-124, 42), (-120, 34), (-114, 29), (-110, 24), (-105, 20),
     (-97, 16), (-92, 15), (-86, 12), (-83, 9), (-79, 9), (-82, 10),
     (-86, 12), (-88, 14), (-90, 14), (-92, 15), (-96, 19), (-97, 23),
     (-97, 26), (-93, 30), (-89, 30), (-84, 30), (-81, 25), (-80, 32),
     (-76, 35), (-74, 40), (-70, 42), (-66, 44), (-60, 47), (-55, 47),
     (-60, 50), (-64, 50), (-60, 52), (-65, 58), (-68, 58), (-72, 62),
     (-78, 62), (-85, 66), (-92, 66), (-95, 69), (-110, 68), (-125, 70),
     (-140, 70), (-155, 71), (-165, 68)],
    # Greenland
    [(-58, 64), (-52, 60), (-44, 60), (-40, 64), (-32, 68), (-25, 70),
     (-20, 74), (-25, 76), (-35, 77), (-50, 76), (-58, 74), (-60, 70)],
    # South America
    [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
     (-70, -23), (-70, -30), (-72, -37), (-73, -44), (-74, -50), (-70, -54),
     (-66, -55), (-68, -50), (-65, -45), (-62, -41), (-58, -38), (-52, -33),
     (-48, -28), (-41, -23), (-39, -17), (-35, -9), (-35, -6), (-40, -3),
     (-44, -2), (-50, 0), (-53, 4), (-58, 6), (-62, 9), (-68, 11),
     (-72, 12), (-76, 10)],
    # Africa
    [(-6, 35), (-10, 31), (-15, 27), (-17, 21), (-17, 15), (-15, 11),
     (-12, 8), (-8, 5), (-4, 5), (0, 6), (6, 4), (9, 4), (9, 0),
     (12, -2), (13, -6), (12, -12), (13, -17), (12, -22), (15, -27),
     (18, -32), (20, -35), (26, -34), (32, -29), (35, -24), (36, -20),
     (40, -15), (40, -10), (42, -5), (46, -1), (51, 2), (51, 10),
     (48, 11), (44, 11), (40, 15), (38, 18), (37, 22), (34, 27),
     (32, 31), (30, 31), (25, 32), (20, 32), (15, 33), (10, 34),
     (5, 35), (0, 36)],
    # Eurasia
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 59), (24, 60), (20, 64), (15, 68), (20, 70), (28, 71),
     (35, 68), (44, 68), (52, 68), (60, 69), (68, 70), (75, 72), (85, 74),
     (95, 76), (105, 77), (112, 74), (120, 73), (128, 72), (135, 71),
     (142, 72), (150, 70), (158, 69), (162, 66), (170, 66), (178, 65),
     (178, 62), (170, 60), (162, 58), (158, 51), (156, 56), (150, 59),
     (142, 59), (140, 55), (138, 50), (135, 43), (130, 42), (127, 40),
     (126, 38), (122, 38), (120, 35), (122, 31), (120, 28), (118, 25),
     (112, 22), (108, 20), (106, 10), (104, 9), (101, 7), (100, 10),
     (98, 14), (96, 16), (94, 17), (92, 21), (90, 22), (88, 22),
     (86, 20), (82, 17), (80, 15), (78, 9), (77, 8), (75, 12), (73, 16),
     (70, 20), (68, 23), (66, 25), (62, 25), (58, 26), (56, 27),
     (54, 27), (52, 28), (50, 29), (48, 30), (50, 26), (52, 25),
     (55, 26), (58, 24), (60, 25), (58, 22), (56, 18), (54, 17),
     (52, 15), (50, 15), (48, 14), (44, 13), (43, 12), (41, 15),
     (39, 20), (38, 22), (36, 28), (35, 30), (34, 31), (36, 36),
     (33, 36), (30, 36), (27, 37), (23, 38), (19, 40), (16, 40),
     (13, 43), (10, 44), (8, 44), (5, 43), (3, 43), (0, 40), (-2, 37),
     (-6, 36), (-9, 37)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (118, -35), (124, -33), (129, -32),
     (132, -32), (135, -35), (137, -35), (140, -38), (145, -38), (147, -39),
     (150, -37), (153, -32), (153, -27), (150, -23), (146, -19), (142, -15),
     (142, -11), (140, -17), (136, -15), (132, -12), (130, -13), (126, -14),
     (122, -17), (118, -20)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51),
     (-3, 50)],
    # Japan
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 36), (140, 38),
     (141, 41), (143, 42), (144, 44), (142, 45), (140, 42), (139, 38),
     (137, 37), (135, 35), (133, 34), (131, 33)],
    # Indonesia (Sumatra / Java / Borneo, merged)
    [(95, 5), (98, 3), (100, 0), (103, -3), (106, -6), (110, -7),
     (114, -8), (118, -9), (120, -10), (119, -5), (117, 0), (115, 2),
     (112, 5), (108, 6), (105, 6), (102, 5)],
    # New Zealand
    [(167, -45), (170, -43), (173, -41), (175, -38), (177, -38),
     (174, -41), (171, -43), (168, -46)],
    # Madagascar
    [(44, -16), (47, -15), (50, -16), (49, -20), (47, -24), (45, -25),
     (43, -22), (43, -18)],
    # Iceland
    [(-22, 64), (-18, 63), (-14, 64), (-15, 66), (-20, 66), (-24, 65)],
]

# Map frame: x 28..996, y 88..348 (lat 84..-58).
MAP_X0, MAP_X1, MAP_Y0, MAP_Y1 = 28, 996, 88, 348
LAT_TOP, LAT_BOT = 84.0, -58.0


def project(lon, lat):
    x = MAP_X0 + (lon + 180.0) / 360.0 * (MAP_X1 - MAP_X0)
    y = MAP_Y0 + (LAT_TOP - lat) / (LAT_TOP - LAT_BOT) * (MAP_Y1 - MAP_Y0)
    return int(x + 0.5), int(y + 0.5)


def draw_map(cv, stories):
    cv.rect(MAP_X0, MAP_Y0, MAP_X1, MAP_Y1, OCEAN)
    # graticule every 30 degrees
    for lon in range(-150, 181, 30):
        x, _ = project(lon, 0)
        cv.vline(x, MAP_Y0, MAP_Y1, GRID)
    for lat in range(-30, 61, 30):
        _, y = project(0, lat)
        cv.hline(MAP_X0, MAP_X1, y, GRID)
    # equator, heavier
    _, yeq = project(0, 0)
    cv.hline(MAP_X0, MAP_X1, yeq, (140, 178, 198))
    for poly in CONTINENTS:
        pts = [project(lon, lat) for lon, lat in poly]
        cv.fill_poly(pts, LAND)
        cv.outline_poly(pts, LAND_EDGE)
    cv.outline_poly([(MAP_X0, MAP_Y0), (MAP_X1, MAP_Y0),
                     (MAP_X1, MAP_Y1), (MAP_X0, MAP_Y1)], NAVY)
    cv.text(36, MAP_Y1 - 18, "WHERE IT HAPPENED - EACH NUMBER MARKS A STORY",
            2, NAVY)
    # story markers, nudged to the nearest free slot on collision,
    # with a leader line back to the true spot
    placed = []
    slots = [(0, 0), (21, 0), (-21, 0), (0, -19), (0, 19), (21, -19),
             (-21, -19), (21, 19), (-21, 19), (42, 0), (-42, 0), (0, -38)]
    for s in stories:
        tx, ty = project(s["lon"], s["lat"])
        bx, by = tx, ty
        for dx, dy in slots:
            cx, cy = tx + dx, ty + dy
            if all(abs(cx - px) >= 21 or abs(cy - py) >= 19
                   for px, py in placed):
                bx, by = cx, cy
                break
        placed.append((bx, by))
        if (bx, by) != (tx, ty):
            cv.line(tx, ty, bx, by, RED)
            cv.disc(tx, ty, 2, RED)
        cv.disc(bx, by, 10, RED)
        cv.ring(bx, by, 10, WHITE)
        num = str(s["n"])
        tw = text_w(num, 1)
        cv.text(bx - tw // 2, by - 3, num, 1, WHITE)


# ------------------------------------------------------------------ layout
def draw_header(cv, title, date_line):
    cv.rect(0, 0, W, 60, NAVY)
    cv.rect(0, 60, W, 84, NAVY_LT)
    cv.text(28, 13, title, 4, WHITE)
    cv.text_right(W - 28, 20, date_line, 3, (255, 214, 130))
    cv.text(28, 68, "26 STORIES FROM AROUND THE WORLD", 2, WHITE)
    cv.text_right(W - 28, 68, "ALL FIRST REPORTED 4 DEC 2026", 2,
                  (255, 214, 130))


def draw_sections(cv, stories):
    y = 356
    col_w = (W - 56 - 16) // 2
    x0 = 28
    for name, color in SECTIONS:
        group = [s for s in stories if s["section"] == name]
        cv.rect(x0, y, W - 28, y + 22, color)
        cv.text(x0 + 8, y + 4, name, 2, WHITE)
        cv.text_right(W - 28 - 8, y + 4, str(len(group)) + " STORIES", 2, WHITE)
        y += 26
        rows = (len(group) + 1) // 2
        for r in range(rows):
            for c in range(2):
                i = r * 2 + c
                if i >= len(group):
                    continue
                s = group[i]
                bx = x0 + c * (col_w + 16)
                cv.disc(bx + 9, y + 13, 9, color)
                num = str(s["n"])
                cv.text(bx + 9 - text_w(num, 1) // 2, y + 10, num, 1, WHITE)
                lines = wrap(s["headline"], 2, col_w - 26)
                ty = y + 1
                for ln in lines[:2]:
                    cv.text(bx + 24, ty, ln, 2, INK)
                    ty += 15
            y += 31
        y += 4


def draw_footer(cv):
    cv.hline(28, W - 28, 982, RULE)
    cv.text_center(W // 2, 992,
                   "DATES ARE 4 DEC 2026 IN AT LEAST ONE TIME ZONE (JST UTC+9).",
                   2, MUTE)
    cv.text_center(W // 2, 1008,
                   "FULL SOURCES IN NEWS.MD - DRAWN BY CODE, NO PHOTOGRAPHS.",
                   2, MUTE)


# --------------------------------------------------------------------- main
def load_data():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "data.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def output_path():
    d = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get("OUTPUT_PATH")
    if d:
        return os.path.join(d, "entry.png") if d.endswith(
            ("output", "out")) or os.path.isdir(d) else d
    if os.path.isdir("/output"):
        return "/output/entry.png"
    return os.path.join("output", "entry.png")


def main():
    data = load_data()
    stories = sorted(data["stories"], key=lambda s: s["n"])
    cv = Canvas(W, H, PAPER)
    draw_header(cv, data["title"], "FRIDAY 4 DECEMBER 2026")
    draw_map(cv, stories)
    draw_sections(cv, stories)
    draw_footer(cv)
    blob = encode_png(cv)
    path = output_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(blob)
    print("wrote %s (%d bytes)" % (path, len(blob)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
