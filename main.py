#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown - Entry 3: 'First Firefly'.

A tiny ginger kitten in a dusk garden reaches one paw toward a single
glowing firefly. Painted from scratch with PURE PYTHON STDLIB ONLY.

Why stdlib: the first build used Pillow, but Pillow is not installed in
the grader's pinned python3.13 image (stdlib only), so the program run
exited code 1 with ModuleNotFoundError: No module named 'PIL' and the
entry was rejected 422 run_completes. This rewrite renders the SAME
scene with a small hand-rolled rasterizer (bytearray RGB buffer,
scanline fills, distance-falloff glows, 2x supersampling) plus a
hand-rolled PNG encoder (zlib + struct, filter byte 0 per scanline).
No external assets, no network, fully deterministic. Writes
/output/entry.png (1024x1024, well under the 1 MiB gate).
"""
import math
import os
import random
import struct
import zlib

SS = 2                    # supersample factor for smooth edges
W = H = 1024
W2 = H2 = W * SS
OUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")

random.seed(7)

# ---------------------------------------------------------------- palette
SKY_TOP = (16, 42, 66)
SKY_MID = (32, 74, 92)
SKY_LOW = (58, 104, 104)
GRASS_DARK = (18, 52, 40)
GRASS = (30, 78, 56)
GRASS_LIGHT = (52, 112, 76)
FUR = (232, 164, 96)          # warm ginger
FUR_DARK = (206, 128, 66)
FUR_LIGHT = (246, 205, 150)
CREAM = (252, 238, 214)
STRIPE = (186, 110, 54)
PINK = (244, 164, 168)
PINK_DEEP = (232, 120, 130)
EYE_AMBER = (214, 132, 32)
EYE_DARK = (60, 32, 12)
GLOW = (255, 214, 110)


# ---------------------------------------------------------------- canvas
class Canvas:
    """RGB bytearray buffer with scanline shape fills."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def span(self, y, x0, x1, r, g, b, a=255):
        """Fill horizontal span [x0, x1) on row y, alpha-blended."""
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 > self.w:
            x1 = self.w
        if x0 >= x1:
            return
        o = (y * self.w + x0) * 3
        n = x1 - x0
        if a >= 255:
            self.buf[o:o + 3 * n] = bytes((r, g, b)) * n
        elif a > 0:
            ia = 255 - a
            buf = self.buf
            for i in range(n):
                p = o + 3 * i
                buf[p] = (r * a + buf[p] * ia) // 255
                buf[p + 1] = (g * a + buf[p + 1] * ia) // 255
                buf[p + 2] = (b * a + buf[p + 2] * ia) // 255

    def rect(self, x0, y0, x1, y1, color, a=255):
        r, g, b = color
        for y in range(max(0, int(y0)), min(self.h, int(y1) + 1)):
            self.span(y, int(x0), int(x1), r, g, b, a)

    def ellipse(self, cx, cy, rx, ry, color, a=255):
        r, g, b = color
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if dy <= -1.0 or dy >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self.span(y, int(math.ceil(cx - dx)),
                      int(math.floor(cx + dx)) + 1, r, g, b, a)

    def disc(self, cx, cy, rad, color, a=255):
        self.ellipse(cx, cy, rad, rad, color, a)

    def polygon(self, pts, color, a=255):
        r, g, b = color
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x0, y0p = pts[i]
                x1, y1p = pts[(i + 1) % n]
                if (y0p <= yc < y1p) or (y1p <= yc < y0p):
                    t = (yc - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(math.ceil(xs[i])),
                          int(math.floor(xs[i + 1])) + 1, r, g, b, a)

    def thick_line(self, x0, y0, x1, y1, width, color, a=255):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color, a)
        self.disc(x0, y0, width / 2.0, color, a)
        self.disc(x1, y1, width / 2.0, color, a)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, color, a=255, width=1):
        steps = max(8, int(abs(end_deg - start_deg) / 2))
        for i in range(steps + 1):
            t = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            self.disc(cx + rx * math.cos(t), cy + ry * math.sin(t),
                      width / 2.0, color, a)

    def rrect(self, x0, y0, x1, y1, rad, color, a=255):
        self.rect(x0 + rad, y0, x1 - rad, y1, color, a)
        self.rect(x0, y0 + rad, x1, y1 - rad, color, a)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.disc(cx, cy, rad, color, a)

    def glow(self, cx, cy, radius, color, max_a):
        """Soft radial glow: alpha falls off as (1 - d/r)^2, no hard edge."""
        r, g, b = color
        x0 = max(0, int(cx - radius))
        x1 = min(self.w - 1, int(cx + radius) + 1)
        y0 = max(0, int(cy - radius))
        y1 = min(self.h - 1, int(cy + radius) + 1)
        r2 = radius * radius
        buf = self.buf
        w3 = self.w * 3
        for y in range(y0, y1 + 1):
            dy = y + 0.5 - cy
            dy2 = dy * dy
            o = y * w3 + x0 * 3
            for _x in range(x0, x1 + 1):
                dx = _x + 0.5 - cx
                d2 = dx * dx + dy2
                if d2 < r2:
                    d = math.sqrt(d2) / radius
                    f = 1.0 - d
                    a = int(max_a * f * f)
                    if a > 0:
                        ia = 255 - a
                        buf[o] = (r * a + buf[o] * ia) // 255
                        buf[o + 1] = (g * a + buf[o + 1] * ia) // 255
                        buf[o + 2] = (b * a + buf[o + 2] * ia) // 255
                o += 3


def paint_sky(cv, stops):
    """Vertical gradient: each row is one flat colour, filled in C."""
    for y in range(cv.h):
        t = y / max(cv.h - 1, 1)
        col = stops[-1][1]
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                f = 0.0 if p1 == p0 else (t - p0) / (p1 - p0)
                col = tuple(int(c0[k] + (c1[k] - c0[k]) * f)
                            for k in range(3))
                break
        cv.span(y, 0, cv.w, col[0], col[1], col[2], 255)


def write_png(path, w, h, rgb):
    """Minimal PNG encoder: filter byte 0 per scanline, zlib level 9."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgb[y * w * 3:(y + 1) * w * 3]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def downsample(cv):
    """2x2 box average to 1024x1024, with a soft elliptical vignette
    (darkens toward the corners, pulling the eye to the kitten)."""
    out = bytearray(W * H * 3)
    buf = cv.buf
    w3 = cv.w * 3
    for y in range(H):
        ey = ((y + 0.5) / H - 0.5) / 0.75
        ey2 = ey * ey
        sy = 2 * y
        for x in range(W):
            ex = ((x + 0.5) / W - 0.5) / 0.75
            t = math.sqrt(ex * ex + ey2)
            m = 1.3 - t
            if m < 0.0:
                m = 0.0
            elif m > 1.0:
                m = 1.0
            m = m * m * (3.0 - 2.0 * m)          # smoothstep
            d = 0.28 * (1.0 - m)
            sx = 2 * x
            base = sy * w3 + sx * 3
            o = (y * W + x) * 3
            for k in range(3):
                v = (buf[base + k] + buf[base + 3 + k]
                     + buf[base + w3 + k] + buf[base + w3 + 3 + k]) // 4
                tgt = (8, 20, 30)[k]
                out[o + k] = int(v * (1.0 - d) + tgt * d)
    return out


def main():
    S = SS
    cv = Canvas(W2, H2)
    paint_sky(cv, [(0.0, SKY_TOP), (0.55, SKY_MID), (1.0, SKY_LOW)])

    # --- stars -----------------------------------------------------------
    for _ in range(90):
        x = random.uniform(20, W - 20) * S
        y = random.uniform(15, H * 0.55) * S
        r = random.uniform(0.8, 2.4) * S
        a = random.randint(90, 210)
        cv.disc(x, y, r, (255, 244, 214), a)

    # --- distant fireflies (soft glowing dots, small cores) ------------
    for (fx, fy, fr) in [(0.16, 0.30, 3), (0.86, 0.22, 3), (0.10, 0.52, 3),
                         (0.92, 0.48, 3), (0.30, 0.16, 2), (0.70, 0.12, 3)]:
        x, y = fx * W * S, fy * H * S
        cv.glow(x, y, fr * 7 * S, GLOW, 90)
        cv.disc(x, y, fr * S, (255, 240, 180), 255)

    # --- grassy ground ----------------------------------------------------
    ground_y = int(H * 0.78) * S
    cv.ellipse(W * S / 2, ground_y - 40 * S + (H + 160 - ground_y + 40) * S / 2,
               (W + 160) * S / 2, (H + 160 - ground_y + 40) * S / 2,
               GRASS_DARK, 255)
    cv.ellipse(W * S / 2, ground_y + 10 * S + (H + 200 - ground_y - 10) * S / 2,
               (W + 240) * S / 2, (H + 200 - ground_y - 10) * S / 2,
               GRASS, 255)

    # grass blades along the bottom
    for _ in range(70):
        x = random.uniform(0, W) * S
        base = random.uniform(H * 0.86, H * 1.0) * S
        hgt = random.uniform(18, 46) * S
        lean = random.uniform(-14, 14) * S
        col = random.choice([GRASS, GRASS_LIGHT, (38, 92, 64)])
        cv.polygon([(x - 3 * S, base), (x + 3 * S, base),
                    (x + lean, base - hgt)], col, 255)

    # a few soft clover leaves near the kitten
    for (lx, ly, lr) in [(0.20, 0.90, 26), (0.84, 0.93, 30), (0.10, 0.84, 20)]:
        x, y = lx * W * S, ly * H * S
        for ang in (20, 110, 200, 290):
            a = math.radians(ang)
            cx, cy = x + math.cos(a) * lr * 0.55 * S, y + math.sin(a) * lr * 0.55 * S
            cv.disc(cx, cy, lr * 0.45 * S, GRASS_LIGHT, 255)

    # --- the firefly (hero light, upper right, in the kitten's eyeline) --
    fx, fy = 0.76 * W * S, 0.20 * H * S
    cv.glow(fx, fy, 120 * S, GLOW, 130)
    cv.glow(fx, fy, 48 * S, (255, 236, 170), 170)
    # dotted flight trail curving in from the right
    for i, t in enumerate([0.0, 0.12, 0.24, 0.36, 0.48]):
        tx = fx + (30 + t * 190) * S
        ty = fy + (t * t * 260 - t * 40) * S
        cv.disc(tx, ty, (7 - i) * S, GLOW, 200 - i * 30)
    cv.disc(fx, fy, 16 * S, (255, 246, 205), 255)
    cv.disc(fx, fy, 7 * S, (255, 255, 240), 255)
    # tiny wings, kept faint so they read as a glow, not a shape
    cv.ellipse(fx - 20 * S, fy - 11 * S, 10 * S, 7 * S, (255, 255, 255), 45)
    cv.ellipse(fx + 20 * S, fy - 11 * S, 10 * S, 7 * S, (255, 255, 255), 45)

    # ------------------------------------------------------------------
    # Kitten (sitting, facing viewer, gazing up-right at the firefly)
    # Center the body around x=0.47W; head center (0.47W, 0.42H).
    # ------------------------------------------------------------------
    cx = 0.47 * W * S

    # tail: thick curve wrapping around the base on the right, cream tip
    def _bez(p0, p1, p2, t):
        return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
    tail_pts = [_bez((cx + 130 * S, 0.88 * H * S), (cx + 300 * S, 0.97 * H * S),
                     (cx + 330 * S, 0.76 * H * S), t / 100) for t in range(101)]
    for i in range(len(tail_pts) - 1):
        wdt = max(8, 36 * S * (1 - i / len(tail_pts) * 0.35))
        cv.thick_line(tail_pts[i][0], tail_pts[i][1],
                      tail_pts[i + 1][0], tail_pts[i + 1][1], wdt, FUR, 255)
    for i in (30, 55, 78):
        x, y = tail_pts[i]
        cv.disc(x, y, 17 * S, STRIPE, 255)
    # tail tip (cream)
    tx, ty = tail_pts[-1]
    cv.disc(tx, ty, 20 * S, CREAM, 255)

    # body: sitting loaf with haunches
    cv.ellipse(cx, 0.72 * H * S, 165 * S, 0.20 * H * S, FUR, 255)
    # belly / chest patch (lighter)
    cv.ellipse(cx, 0.74 * H * S, 105 * S, 0.16 * H * S, FUR_LIGHT, 255)
    cv.ellipse(cx, 0.75 * H * S, 82 * S, 0.13 * H * S, CREAM, 255)
    # haunch shading
    cv.ellipse(cx - 112 * S, 0.81 * H * S, 52 * S, 0.11 * H * S,
               FUR_DARK, 90)
    cv.ellipse(cx + 112 * S, 0.81 * H * S, 52 * S, 0.11 * H * S,
               FUR_DARK, 90)
    # back stripes
    for sx, sy, sw in [(-0.10, 0.56, 16), (0.02, 0.54, 18), (0.13, 0.56, 16)]:
        x = cx + sx * W * S
        cv.ellipse(x, (sy + 0.025) * H * S, sw * S, 0.025 * H * S,
                   STRIPE, 255)

    # left front leg (planted, straight down)
    cv.rrect(cx - 118 * S, 0.66 * H * S, cx - 52 * S, 0.90 * H * S,
             30 * S, FUR, 255)
    cv.ellipse(cx - 85 * S, 0.90 * H * S, 33 * S, 0.04 * H * S,
               FUR_LIGHT, 255)
    # right front leg raised toward the firefly (reaching paw, extended
    # clear of the body silhouette so the reach reads at a glance)
    cv.thick_line(cx + 95 * S, 0.82 * H * S, cx + 235 * S, 0.52 * H * S,
                  66 * S, FUR, 255)
    cv.ellipse(cx + 95 * S, 0.82 * H * S, 33 * S, 0.04 * H * S, FUR, 255)
    # raised paw (open, toes visible, bigger and higher than before)
    px, py = cx + 252 * S, 0.485 * H * S
    cv.ellipse(px, py - 4 * S, 56 * S, 56 * S, FUR_LIGHT, 255)
    for toe_dx in (-32, 0, 32):
        cv.ellipse(px + toe_dx * S, py - 54 * S, 15 * S, 14 * S,
                   FUR_LIGHT, 255)
    # pink toe beans
    cv.ellipse(px, py + 20 * S, 26 * S, 18 * S, PINK, 255)
    for bean_dx in (-30, 0, 30):
        cv.ellipse(px + bean_dx * S, py - 24 * S, 10 * S, 10 * S,
                   PINK_DEEP, 255)

    # ------------------------------------------------------------------
    # Head: big, round, slightly tilted toward the firefly
    # ------------------------------------------------------------------
    hx, hy = cx + 18 * S, 0.40 * H * S
    hr = 168 * S

    # ears
    def ear(side):
        ex = hx + side * 105 * S
        ey = hy - 118 * S
        cv.polygon([(ex - 62 * S, ey + 58 * S), (ex + 62 * S, ey + 58 * S),
                    (ex + side * 18 * S, ey - 78 * S)], FUR, 255)
        cv.polygon([(ex - 34 * S, ey + 44 * S), (ex + 34 * S, ey + 44 * S),
                    (ex + side * 10 * S, ey - 44 * S)], PINK, 255)
        # ear tuft (tucked into the ear tip so it reads as fur, not a
        # floating ball)
        cv.disc(ex, ey - 66 * S, 12 * S, FUR_LIGHT, 255)
    ear(-1)
    ear(1)

    # head ball
    cv.ellipse(hx, hy + 0.015 * hr, hr, hr * 0.935, FUR, 255)
    # forehead stripes
    for sdx, sdy in [(-58, -108), (-16, -122), (28, -122), (70, -108)]:
        cv.ellipse(hx + sdx * S, hy + sdy * S, 9 * S, 22 * S, STRIPE, 255)
    # cheek fluff (tucked into the cheeks so it blends, not a loose disc)
    cv.ellipse(hx - hr - 6 * S + 30 * S, hy + 58 * S, 22 * S, 30 * S,
               FUR_LIGHT, 255)
    cv.ellipse(hx + hr + 6 * S - 30 * S, hy + 58 * S, 22 * S, 30 * S,
               FUR_LIGHT, 255)
    # blush
    cv.ellipse(hx - 97 * S, hy + 65 * S, 35 * S, 23 * S, (244, 150, 150), 90)
    cv.ellipse(hx + 97 * S, hy + 65 * S, 35 * S, 23 * S, (244, 150, 150), 90)

    # ---- eyes: huge, amber, gazing up-right at the firefly ------------
    def eye(side):
        ex = hx + side * 68 * S
        ey = hy - 18 * S
        # eye white rim / outline
        cv.ellipse(ex, ey, 52 * S, 56 * S, (255, 250, 240), 255)
        # amber iris (dark ring first, then amber on top)
        cv.ellipse(ex, ey, 44 * S, 48 * S, (150, 84, 16), 255)
        cv.ellipse(ex, ey, 40 * S, 44 * S, EYE_AMBER, 255)
        # pupil, shifted up-right toward the firefly
        cv.ellipse(ex + 20 * S, ey - 2 * S, 18 * S, 32 * S, EYE_DARK, 255)
        # big sparkle highlight
        cv.ellipse(ex - 16 * S, ey - 28 * S, 14 * S, 14 * S,
                   (255, 255, 255), 255)
        # small sparkle
        cv.ellipse(ex + 16 * S, ey + 20 * S, 8 * S, 8 * S,
                   (255, 255, 255), 220)
        # golden firefly reflection in the eye
        cv.ellipse(ex + 22 * S, ey - 32 * S, 8 * S, 8 * S, GLOW, 255)
        # upper lash line
        cv.arc(ex, ey, 52 * S, 56 * S, 200, 340, FUR_DARK, 255, 6 * S)
    eye(-1)
    eye(1)

    # ---- nose, mouth, whiskers -----------------------------------------
    nx, ny = hx + 12 * S, hy + 62 * S
    cv.polygon([(nx - 26 * S, ny - 6 * S), (nx + 26 * S, ny - 6 * S),
                (nx, ny + 22 * S)], PINK_DEEP, 255)
    cv.ellipse(nx, ny - 4 * S, 26 * S, 8 * S, PINK, 255)
    # mouth: tiny "w" curve under the nose
    cv.arc(nx - 18 * S, ny + 30 * S, 16 * S, 16 * S, 10, 170,
           (120, 70, 50), 255, 5 * S)
    cv.arc(nx + 18 * S, ny + 30 * S, 16 * S, 16 * S, 10, 170,
           (120, 70, 50), 255, 5 * S)
    # whiskers
    for (wx, wy, wdx, wdy) in [(-1, 0, -1, -0.28), (-1, 1, -1, 0.02),
                               (-1, 2, -1, 0.32),
                               (1, 0, 1, -0.28), (1, 1, 1, 0.02),
                               (1, 2, 1, 0.32)]:
        x0 = hx + wx * 96 * S
        y0 = hy + (58 + wy * 12) * S
        cv.thick_line(x0, y0, x0 + wdx * 120 * S, y0 + wdy * 120 * S,
                      3 * S, (255, 244, 228), 200)

    # warm rim light on the firefly side of the head (wide faint pass,
    # then a narrower pass — stands in for the blurred arc)
    cv.arc(hx, hy + 0.015 * hr, hr - 4 * S, (hr - 4 * S) * 0.935,
           300, 420, (255, 220, 140), 55, 20 * S)
    cv.arc(hx, hy + 0.015 * hr, hr - 4 * S, (hr - 4 * S) * 0.935,
           300, 420, (255, 220, 140), 110, 10 * S)

    rgb = downsample(cv)
    out_dir = os.path.dirname(OUT)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    size = write_png(OUT, W, H, rgb)
    print(f"wrote {OUT}: {W}x{H} PNG, {size} bytes")
    assert size <= 1_048_576, "over the 1 MiB gate"
    assert W <= 1024 and H <= 1024


if __name__ == "__main__":
    main()
