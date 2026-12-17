"""Night Shift Operator: a retro-futuristic mission patch.

One original 1024x1024 emblem, drawn procedurally with the
standard library only: a scanline rasterizer at 2x supersampling,
box-downsampled to 1024x1024, fixed seed, hand-encoded PNG.

Design, sleeve-readable: a stitched circular patch on deep navy.
Inside, a robot operator's helmeted head in cream and teal, a
crescent moon for a halo, a ringed planet on an orbit swoosh,
retro sunset stripes on the horizon, and crisp block lettering:
AI OPS above, NIGHT SHIFT on the banner below.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS
RNG = random.Random(1115)

INK = (16, 20, 38)
NAVY = (18, 26, 58)
NAVY_DEEP = (10, 14, 36)
PATCH = (24, 36, 78)
CREAM = (250, 238, 210)
TEAL = (42, 178, 168)
TEAL_DARK = (22, 112, 116)
ORANGE = (248, 140, 52)
RED = (226, 76, 60)
YELLOW = (252, 204, 84)
PINK = (240, 120, 140)
GLOW = (150, 244, 224)

# 5x7 block font, only the glyphs the patch needs.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    " ": ("00000",) * 7,
}


class Canvas:
    """Tiny scanline rasterizer over an RGB bytearray."""

    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        count = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + count * 3] = bytes(color) * count
        else:
            inv = 255 - alpha
            for i in range(count):
                j = base + i * 3
                self.px[j] = (color[0] * alpha + self.px[j] * inv) // 255
                self.px[j + 1] = (color[1] * alpha + self.px[j + 1] * inv) // 255
                self.px[j + 2] = (color[2] * alpha + self.px[j + 2] * inv) // 255

    def rect(self, x, y, w, h, color, alpha=255):
        for row in range(int(y * SS), int((y + h) * SS)):
            self.span(row, x * SS, (x + w) * SS - 1, color, alpha)

    def poly(self, points, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for row in range(max(0, int(min(ys))), min(H - 1, int(max(ys)))):
            yc = row + 0.5
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(row, nodes[i], nodes[i + 1], color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, rot=0.0):
        if rot:
            pts = []
            cosr, sinr = math.cos(rot), math.sin(rot)
            for i in range(64):
                t = 2 * math.pi * i / 64
                ex, ey = rx * math.cos(t), ry * math.sin(t)
                pts.append((cx + ex * cosr - ey * sinr,
                            cy + ex * sinr + ey * cosr))
            self.poly(pts, color, alpha)
            return
        for row in range(int((cy - ry) * SS), int((cy + ry) * SS)):
            dy = (row / SS + 0.25 - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(row, (cx - dx) * SS, (cx + dx) * SS, color, alpha)

    def outlined_ellipse(self, cx, cy, rx, ry, color, width=4.0, rot=0.0):
        self.ellipse(cx, cy, rx + width, ry + width, INK, rot=rot)
        self.ellipse(cx, cy, rx, ry, color, rot=rot)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color, alpha)
        self.ellipse(x1, y1, width / 2, width / 2, color, alpha)
        self.ellipse(x2, y2, width / 2, width / 2, color, alpha)

    def polyline(self, points, width, color, alpha=255):
        for i in range(len(points) - 1):
            self.line(points[i][0], points[i][1],
                      points[i + 1][0], points[i + 1][1],
                      width, color, alpha)

    def arc(self, cx, cy, rx, ry, start, end, width, color, alpha=255,
            rot=0.0):
        pts = []
        cosr, sinr = math.cos(rot), math.sin(rot)
        for i in range(61):
            t = start + (end - start) * i / 60
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * cosr - ey * sinr,
                        cy + ex * sinr + ey * cosr))
        self.polyline(pts, width, color, alpha)

    def rounded_rect(self, x, y, w, h, r, color, alpha=255):
        pts = []
        for cx, cy, a0 in ((x + r, y + r, math.pi),
                           (x + w - r, y + r, -math.pi / 2),
                           (x + w - r, y + h - r, 0),
                           (x + r, y + h - r, math.pi / 2)):
            for i in range(9):
                t = a0 + (math.pi / 2) * i / 8
                pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        self.poly(pts, color, alpha)

    def outlined_rounded_rect(self, x, y, w, h, r, color, width=4.0):
        self.rounded_rect(x - width, y - width, w + 2 * width,
                          h + 2 * width, r + width, INK)
        self.rounded_rect(x, y, w, h, r, color)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def block_text(c, text, cx, cy, cell, color):
    """Crisp 5x7 block lettering, centred on (cx, cy)."""
    width = len(text) * 6 * cell - cell
    x0 = cx - width / 2
    y0 = cy - 3.5 * cell
    for n, ch in enumerate(text):
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    c.rect(x0 + (n * 6 + col) * cell,
                           y0 + row * cell, cell, cell, color)


def star(c, cx, cy, r, color=YELLOW):
    c.poly([(cx, cy - r), (cx + r * 0.24, cy - r * 0.24),
            (cx + r, cy), (cx + r * 0.24, cy + r * 0.24),
            (cx, cy + r), (cx - r * 0.24, cy + r * 0.24),
            (cx - r, cy), (cx - r * 0.24, cy - r * 0.24)], color)


def draw_backdrop(c):
    for row in range(0, SIZE, 4):
        c.rect(0, row, SIZE, 4, lerp(NAVY, NAVY_DEEP, row / SIZE))
    for _ in range(110):
        x = RNG.uniform(8, 1016)
        y = RNG.uniform(8, 1016)
        if math.hypot(x - 512, y - 512) < 468:
            continue
        r = RNG.uniform(1.6, 3.6)
        c.ellipse(x, y, r, r, CREAM, alpha=RNG.randint(90, 220))
    for sx, sy, sr in ((86, 130, 16), (946, 96, 13), (70, 880, 13),
                       (958, 906, 17), (140, 512, 10), (890, 512, 10)):
        star(c, sx, sy, sr, CREAM)


def draw_patch_shell(c):
    cx = cy = 512
    # Drop shadow, cream merrowed edge, navy field.
    c.ellipse(cx + 14, cy + 20, 446, 446, (4, 6, 18), alpha=170)
    c.outlined_ellipse(cx, cy, 444, 444, CREAM, 7)
    c.ellipse(cx, cy, 414, 414, PATCH)
    # Retro ring bands just inside the edge.
    c.arc(cx, cy, 398, 398, 0, 2 * math.pi, 13, ORANGE)
    c.arc(cx, cy, 378, 378, 0, 2 * math.pi, 7, TEAL)
    # Stitching: dashed cream circle over the orange band.
    for i in range(72):
        t0 = i / 72 * 2 * math.pi
        t1 = t0 + 0.045
        c.line(cx + 429 * math.cos(t0), cy + 429 * math.sin(t0),
               cx + 429 * math.cos(t1), cy + 429 * math.sin(t1),
               6, RED)
    # Stars inside the field.
    for _ in range(70):
        t = RNG.uniform(0, 2 * math.pi)
        r = 368 * math.sqrt(RNG.uniform(0, 1))
        x, y = cx + r * math.cos(t), cy + r * math.sin(t)
        if math.hypot(x - cx, y - 470) < 240:
            continue
        s = RNG.uniform(1.8, 4.2)
        c.ellipse(x, y, s, s, CREAM, alpha=RNG.randint(110, 240))
    for sx, sy, sr in ((252, 300, 18), (786, 392, 15), (300, 612, 13),
                       (742, 636, 12)):
        star(c, sx, sy, sr)


def draw_horizon(c):
    """Retro sunset stripes and a dark ridge, clipped by hand to
    stay inside the patch circle."""
    cx = 512
    stripes = ((700, RED), (728, ORANGE), (756, YELLOW))
    for y, col in stripes:
        half = math.sqrt(max(0, 372 ** 2 - (y + 12 - 512) ** 2)) - 6
        c.rect(cx - half, y, 2 * half, 17, col)
    ridge = [(196, 812), (330, 742), (452, 792), (574, 736),
             (700, 790), (828, 812), (796, 862), (228, 862)]
    c.poly(ridge, NAVY_DEEP)
    c.polyline(ridge[:6], 6, TEAL)
    # A tiny dish on the ridge, still listening.
    c.line(646, 772, 646, 724, 8, CREAM)
    c.arc(646, 706, 40, 40, math.pi * 0.95, math.pi * 1.95, 11, CREAM)
    c.line(646, 724, 622, 690, 6, CREAM)
    c.ellipse(618, 686, 8, 8, RED)
    for r in (26, 44):
        c.arc(618, 686, r, r, math.pi * 1.05, math.pi * 1.55, 5,
              TEAL, alpha=200)


def draw_operator(c):
    cx = 512
    # Crescent moon halo behind the helmet, upper right.
    c.ellipse(668, 300, 118, 118, YELLOW)
    c.ellipse(716, 272, 102, 102, PATCH)
    star(c, 756, 408, 20)
    # Ringed planet, upper left, on the orbit line.
    c.outlined_ellipse(282, 252, 52, 52, TEAL, 5)
    c.ellipse(264, 234, 30, 16, GLOW, alpha=160, rot=-0.5)
    c.arc(282, 252, 96, 30, 0.12 * math.pi, 0.92 * math.pi, 11,
          ORANGE, rot=-0.28)
    c.arc(282, 252, 96, 30, 1.12 * math.pi, 1.92 * math.pi, 11,
          ORANGE, rot=-0.28)
    # Shoulders / suit collar.
    suit = [(cx - 196, 742), (cx - 150, 640), (cx + 150, 640),
            (cx + 196, 742)]
    c.poly(suit, TEAL_DARK)
    c.polyline(suit + [suit[0]], 6, INK)
    c.poly([(cx - 150, 640), (cx + 150, 640), (cx + 118, 700),
            (cx - 118, 700)], TEAL)
    # Chest console: three lit keys and a status bar.
    c.outlined_rounded_rect(cx - 92, 692, 184, 44, 12, NAVY_DEEP, 4)
    for i, col in enumerate((RED, YELLOW, GLOW)):
        c.ellipse(cx - 56 + i * 42, 714, 12, 12, col)
    c.rect(cx + 38, 706, 42, 16, TEAL)
    # Helmet dome.
    c.outlined_ellipse(cx, 452, 196, 206, CREAM, 7)
    c.ellipse(cx - 108, 356, 74, 104, (255, 250, 234), alpha=200,
              rot=0.35)
    # Retro stripes over the dome.
    c.arc(cx, 452, 168, 178, math.pi * 1.18, math.pi * 1.82, 20, ORANGE)
    c.arc(cx, 452, 140, 150, math.pi * 1.2, math.pi * 1.8, 13, RED)
    # Antenna with a beacon.
    c.line(cx + 128, 300, cx + 186, 196, 10, INK)
    c.outlined_ellipse(cx + 194, 182, 21, 21, RED, 4.5)
    c.ellipse(cx + 186, 174, 7, 7, CREAM)
    for r in (36, 56):
        c.arc(cx + 194, 182, r, r, -math.pi * 0.45, math.pi * 0.15, 5,
              ORANGE, alpha=210)
    # Ear pods / headset.
    for sign in (-1, 1):
        c.outlined_ellipse(cx + sign * 198, 470, 36, 52, TEAL, 5)
        c.ellipse(cx + sign * 198, 470, 16, 26, TEAL_DARK)
    # Visor: deep navy, two calm glowing eyes, small smile of a
    # machine that likes the night shift.
    c.outlined_rounded_rect(cx - 148, 372, 296, 196, 88, NAVY_DEEP, 6)
    c.ellipse(cx - 74, 424, 72, 34, (70, 110, 160), alpha=130, rot=-0.35)
    for sign in (-1, 1):
        ex = cx + sign * 62
        c.ellipse(ex, 456, 27, 34, GLOW)
        c.ellipse(ex, 464, 12, 17, NAVY_DEEP)
        c.ellipse(ex - 9, 442, 7, 7, CREAM)
        c.arc(ex, 408, 34, 17, math.pi * 1.12, math.pi * 1.88, 7, GLOW)
    c.arc(cx, 498, 42, 30, 0.12 * math.pi, 0.88 * math.pi, 8, GLOW)
    c.ellipse(cx - 112, 508, 20, 11, PINK, alpha=200)
    c.ellipse(cx + 112, 508, 20, 11, PINK, alpha=200)
    # Headset microphone boom.
    c.polyline([(cx + 196, 512), (cx + 168, 576), (cx + 92, 592)],
               11, INK)
    c.outlined_ellipse(cx + 80, 592, 17, 13, RED, 4, rot=0.2)
    # Orbit swoosh crossing in front, with a satellite on it.
    c.arc(cx, 500, 318, 118, 0.06 * math.pi, 0.94 * math.pi, 13,
          ORANGE, rot=-0.16)
    c.arc(cx, 500, 318, 118, 0.06 * math.pi, 0.94 * math.pi, 5,
          YELLOW, rot=-0.16)
    sx, sy = 818, 492
    c.outlined_rounded_rect(sx - 20, sy - 15, 40, 30, 6, CREAM, 4)
    c.outlined_rounded_rect(sx - 66, sy - 11, 42, 22, 4, TEAL, 3.5)
    c.outlined_rounded_rect(sx + 24, sy - 11, 42, 22, 4, TEAL, 3.5)
    c.ellipse(sx, sy, 7, 7, RED)


def draw_lettering(c):
    # Top arc label, straight and crisp, clear of the antenna.
    star(c, 322, 162, 13)
    block_text(c, "AI OPS", 498, 162, 8, CREAM)
    # Banner ribbon across the bottom of the patch.
    ribbon = [(212, 796), (812, 796), (848, 852), (812, 908),
              (212, 908), (176, 852)]
    c.poly(ribbon, RED)
    c.polyline(ribbon + [ribbon[0]], 6, INK)
    c.poly([(212, 796), (812, 796), (826, 822), (198, 822)],
           (244, 116, 92), alpha=170)
    for sign in (-1, 1):
        fold = [(512 + sign * 300, 908), (512 + sign * 336, 852),
                (512 + sign * 300, 796), (512 + sign * 262, 852)]
        c.poly(fold, (168, 48, 40))
    block_text(c, "NIGHT SHIFT", 512, 852, 8.5, CREAM)
    # Two rivet dots pinning the banner, screen-print style.
    for rx in (228, 796):
        c.outlined_ellipse(rx, 852, 9, 9, YELLOW, 3)


def render():
    c = Canvas()
    draw_backdrop(c)
    draw_patch_shell(c)
    draw_horizon(c)
    draw_operator(c)
    draw_lettering(c)
    out = bytearray(SIZE * SIZE * 3)
    src = c.px
    for y in range(SIZE):
        row0 = (2 * y) * W * 3
        row1 = row0 + W * 3
        dst = y * SIZE * 3
        for x in range(SIZE):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            j = dst + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] +
                          src[i1 + 1] + src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] +
                          src[i1 + 2] + src[i1 + 5]) >> 2
    return bytes(out)


def encode_png(rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    png = encode_png(render())
    print("Night Shift Operator Patch: %dx%d PNG, %d bytes"
          % (SIZE, SIZE, len(png)))
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as handle:
            handle.write(png)
    except OSError:
        pass


if __name__ == "__main__":
    main()
