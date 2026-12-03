#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown - Entry 3: 'First Firefly'.

A tiny ginger kitten in a dusk garden reaches one paw toward a single
glowing firefly. Painted from scratch with Pillow: no external assets,
no network, fully deterministic. Writes /output/entry.png (1024x1024,
well under the 1 MiB gate).
"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

SS = 3                    # supersample factor for smooth edges
W = H = 1024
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


def vgrad(size, stops):
    """Vertical gradient image from a list of (pos, rgb) stops."""
    w, h = size
    base = Image.new("RGB", (1, h))
    px = base.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                f = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                px[0, y] = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
                break
        else:
            px[0, y] = stops[-1][1]
    return base.resize((w, h))


def radial_glow(layer, cx, cy, radius, color, max_alpha):
    """Soft radial glow: a solid disc on its own layer, heavily blurred,
    then pasted in place. True falloff, no hard disc edge."""
    glow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(
        [cx - radius, cy - radius, cx + radius, cy + radius],
        fill=color + (max_alpha,))
    glow = glow.filter(ImageFilter.GaussianBlur(radius * 0.55))
    layer.paste(glow, (0, 0), glow)


def ellipse(d, box, **kw):
    d.ellipse(box, **kw)


def main():
    S = SS
    img = vgrad((W * S, H * S), [(0.0, SKY_TOP), (0.55, SKY_MID), (1.0, SKY_LOW)])
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img)

    # --- stars -----------------------------------------------------------
    for _ in range(90):
        x = random.uniform(20, W - 20) * S
        y = random.uniform(15, H * 0.55) * S
        r = random.uniform(0.8, 2.4) * S
        a = random.randint(90, 210)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 244, 214, a))

    # --- distant fireflies (soft glowing dots, small cores) ------------
    for (fx, fy, fr) in [(0.16, 0.30, 3), (0.86, 0.22, 3), (0.10, 0.52, 3),
                         (0.92, 0.48, 3), (0.30, 0.16, 2), (0.70, 0.12, 3)]:
        x, y = fx * W * S, fy * H * S
        radial_glow(img, x, y, fr * 7 * S, GLOW, 90)
        d.ellipse([x - fr * S, y - fr * S, x + fr * S, y + fr * S],
                  fill=(255, 240, 180, 255))

    # --- grassy ground ----------------------------------------------------
    ground_y = int(H * 0.78) * S
    d.ellipse([-80 * S, ground_y - 40 * S, (W + 80) * S, (H + 160) * S],
              fill=GRASS_DARK + (255,))
    d.ellipse([-120 * S, ground_y + 10 * S, (W + 120) * S, (H + 200) * S],
              fill=GRASS + (255,))

    # grass blades along the bottom
    for _ in range(70):
        x = random.uniform(0, W) * S
        base = random.uniform(H * 0.86, H * 1.0) * S
        hgt = random.uniform(18, 46) * S
        lean = random.uniform(-14, 14) * S
        col = random.choice([GRASS, GRASS_LIGHT, (38, 92, 64)])
        d.polygon([(x - 3 * S, base), (x + 3 * S, base),
                   (x + lean, base - hgt)], fill=col + (255,))

    # a few soft clover leaves near the kitten
    for (lx, ly, lr) in [(0.20, 0.90, 26), (0.84, 0.93, 30), (0.10, 0.84, 20)]:
        x, y = lx * W * S, ly * H * S
        for ang in (20, 110, 200, 290):
            a = math.radians(ang)
            cx, cy = x + math.cos(a) * lr * 0.55 * S, y + math.sin(a) * lr * 0.55 * S
            d.ellipse([cx - lr * 0.45 * S, cy - lr * 0.45 * S,
                       cx + lr * 0.45 * S, cy + lr * 0.45 * S],
                      fill=GRASS_LIGHT + (255,))

    # --- the firefly (hero light, upper right, in the kitten's eyeline) --
    fx, fy = 0.76 * W * S, 0.20 * H * S
    radial_glow(img, fx, fy, 120 * S, GLOW, 130)
    radial_glow(img, fx, fy, 48 * S, (255, 236, 170), 170)
    # dotted flight trail curving in from the right
    for i, t in enumerate([0.0, 0.12, 0.24, 0.36, 0.48]):
        tx = fx + (30 + t * 190) * S
        ty = fy + (t * t * 260 - t * 40) * S
        r = (7 - i) * S
        d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=GLOW + (200 - i * 30,))
    d.ellipse([fx - 16 * S, fy - 16 * S, fx + 16 * S, fy + 16 * S],
              fill=(255, 246, 205, 255))
    d.ellipse([fx - 7 * S, fy - 7 * S, fx + 7 * S, fy + 7 * S],
              fill=(255, 255, 240, 255))
    # tiny wings, kept faint so they read as a glow, not a shape
    d.ellipse([fx - 30 * S, fy - 18 * S, fx - 10 * S, fy - 4 * S],
              fill=(255, 255, 255, 45))
    d.ellipse([fx + 10 * S, fy - 18 * S, fx + 30 * S, fy - 4 * S],
              fill=(255, 255, 255, 45))

    # ------------------------------------------------------------------
    # Kitten (sitting, facing viewer, gazing up-right at the firefly)
    # Center the body around x=0.47W; head center (0.47W, 0.42H).
    # ------------------------------------------------------------------
    cx = 0.47 * W * S
    d = ImageDraw.Draw(img)

    # tail: thick curve wrapping around the base on the right, cream tip
    def _bez(p0, p1, p2, t):
        return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
    tail_pts = [_bez((cx + 130 * S, 0.88 * H * S), (cx + 300 * S, 0.97 * H * S),
                     (cx + 330 * S, 0.76 * H * S), t / 100) for t in range(101)]
    for i in range(len(tail_pts) - 1):
        wdt = max(8, int(36 * S * (1 - i / len(tail_pts) * 0.35)))
        d.line([tail_pts[i], tail_pts[i + 1]], fill=FUR + (255,), width=wdt)
    for i in (30, 55, 78):
        x, y = tail_pts[i]
        d.ellipse([x - 17 * S, y - 17 * S, x + 17 * S, y + 17 * S],
                  fill=STRIPE + (255,))
    # tail tip (cream)
    tx, ty = tail_pts[-1]
    d.ellipse([tx - 20 * S, ty - 20 * S, tx + 20 * S, ty + 20 * S],
              fill=CREAM + (255,))

    # body: sitting loaf with haunches
    d.ellipse([cx - 165 * S, 0.52 * H * S, cx + 165 * S, 0.92 * H * S],
              fill=FUR + (255,))
    # belly / chest patch (lighter)
    d.ellipse([cx - 105 * S, 0.58 * H * S, cx + 105 * S, 0.90 * H * S],
              fill=FUR_LIGHT + (255,))
    d.ellipse([cx - 82 * S, 0.62 * H * S, cx + 82 * S, 0.88 * H * S],
              fill=CREAM + (255,))
    # haunch shading
    d.ellipse([cx - 165 * S, 0.70 * H * S, cx - 60 * S, 0.92 * H * S],
              fill=FUR_DARK + (90,))
    d.ellipse([cx + 60 * S, 0.70 * H * S, cx + 165 * S, 0.92 * H * S],
              fill=FUR_DARK + (90,))
    # back stripes
    for sx, sy, sw in [(-0.10, 0.56, 16), (0.02, 0.54, 18), (0.13, 0.56, 16)]:
        x = cx + sx * W * S
        d.ellipse([x - sw * S, sy * H * S, x + sw * S, (sy + 0.05) * H * S],
                  fill=STRIPE + (255,))

    # left front leg (planted, straight down)
    d.rounded_rectangle([cx - 118 * S, 0.66 * H * S, cx - 52 * S, 0.90 * H * S],
                        radius=30 * S, fill=FUR + (255,))
    d.ellipse([cx - 118 * S, 0.86 * H * S, cx - 52 * S, 0.94 * H * S],
              fill=FUR_LIGHT + (255,))
    # right front leg raised toward the firefly (reaching paw, extended
    # clear of the body silhouette so the reach reads at a glance)
    d.line([(cx + 95 * S, 0.82 * H * S), (cx + 235 * S, 0.52 * H * S)],
           fill=FUR + (255,), width=66 * S)
    d.ellipse([cx + 62 * S, 0.78 * H * S, cx + 128 * S, 0.86 * H * S],
              fill=FUR + (255,))
    # raised paw (open, toes visible, bigger and higher than before)
    px, py = cx + 252 * S, 0.485 * H * S
    d.ellipse([px - 56 * S, py - 60 * S, px + 56 * S, py + 52 * S],
              fill=FUR_LIGHT + (255,))
    for toe_dx in (-32, 0, 32):
        d.ellipse([px + toe_dx * S - 15 * S, py - 68 * S,
                   px + toe_dx * S + 15 * S, py - 40 * S],
                  fill=FUR_LIGHT + (255,))
    # pink toe beans
    d.ellipse([px - 26 * S, py + 2 * S, px + 26 * S, py + 38 * S],
              fill=PINK + (255,))
    for bean_dx in (-30, 0, 30):
        d.ellipse([px + bean_dx * S - 10 * S, py - 34 * S,
                   px + bean_dx * S + 10 * S, py - 14 * S],
                  fill=PINK_DEEP + (255,))

    # ------------------------------------------------------------------
    # Head: big, round, slightly tilted toward the firefly
    # ------------------------------------------------------------------
    hx, hy = cx + 18 * S, 0.40 * H * S
    hr = 168 * S

    # ears
    def ear(side):
        ex = hx + side * 105 * S
        ey = hy - 118 * S
        d.polygon([(ex - 62 * S, ey + 58 * S), (ex + 62 * S, ey + 58 * S),
                   (ex + side * 18 * S, ey - 78 * S)], fill=FUR + (255,))
        d.polygon([(ex - 34 * S, ey + 44 * S), (ex + 34 * S, ey + 44 * S),
                   (ex + side * 10 * S, ey - 44 * S)], fill=PINK + (255,))
        # ear tuft
        d.ellipse([ex - 12 * S, ey - 88 * S, ex + 12 * S, ey - 62 * S],
                  fill=FUR_LIGHT + (255,))
    ear(-1)
    ear(1)

    # head ball
    d.ellipse([hx - hr, hy - hr * 0.92, hx + hr, hy + hr * 0.95],
              fill=FUR + (255,))
    # forehead stripes
    for sdx, sdy in [(-58, -108), (-16, -122), (28, -122), (70, -108)]:
        d.ellipse([hx + sdx * S - 9 * S, hy + sdy * S - 22 * S,
                   hx + sdx * S + 9 * S, hy + sdy * S + 22 * S],
                  fill=STRIPE + (255,))
    # cheek fluff
    d.ellipse([hx - hr - 6 * S, hy + 18 * S, hx - hr + 52 * S, hy + 86 * S],
              fill=FUR_LIGHT + (255,))
    d.ellipse([hx + hr - 52 * S, hy + 18 * S, hx + hr + 6 * S, hy + 86 * S],
              fill=FUR_LIGHT + (255,))
    # blush
    d.ellipse([hx - 132 * S, hy + 42 * S, hx - 62 * S, hy + 88 * S],
              fill=(244, 150, 150, 90))
    d.ellipse([hx + 62 * S, hy + 42 * S, hx + 132 * S, hy + 88 * S],
              fill=(244, 150, 150, 90))

    # ---- eyes: huge, amber, gazing up-right at the firefly ------------
    def eye(side):
        ex = hx + side * 68 * S
        ey = hy - 18 * S
        # eye white rim / outline
        d.ellipse([ex - 52 * S, ey - 56 * S, ex + 52 * S, ey + 56 * S],
                  fill=(255, 250, 240, 255))
        # amber iris
        d.ellipse([ex - 44 * S, ey - 48 * S, ex + 44 * S, ey + 48 * S],
                  fill=EYE_AMBER + (255,))
        # iris shading (darker ring)
        d.ellipse([ex - 44 * S, ey - 48 * S, ex + 44 * S, ey + 48 * S],
                  outline=(150, 84, 16, 255), width=4 * S)
        # pupil, shifted up-right toward the firefly
        d.ellipse([ex + 2 * S, ey - 34 * S, ex + 38 * S, ey + 30 * S],
                  fill=EYE_DARK + (255,))
        # big sparkle highlight
        d.ellipse([ex - 30 * S, ey - 42 * S, ex - 2 * S, ey - 14 * S],
                  fill=(255, 255, 255, 255))
        # small sparkle
        d.ellipse([ex + 8 * S, ey + 12 * S, ex + 24 * S, ey + 28 * S],
                  fill=(255, 255, 255, 220))
        # golden firefly reflection in the eye
        d.ellipse([ex + 14 * S, ey - 40 * S, ex + 30 * S, ey - 24 * S],
                  fill=GLOW + (255,))
        # upper lash line
        d.arc([ex - 52 * S, ey - 56 * S, ex + 52 * S, ey + 56 * S],
              start=200, end=340, fill=FUR_DARK + (255,), width=6 * S)
    eye(-1)
    eye(1)

    # ---- nose, mouth, whiskers -----------------------------------------
    nx, ny = hx + 12 * S, hy + 62 * S
    d.polygon([(nx - 26 * S, ny - 6 * S), (nx + 26 * S, ny - 6 * S),
               (nx, ny + 22 * S)], fill=PINK_DEEP + (255,))
    d.ellipse([nx - 26 * S, ny - 12 * S, nx + 26 * S, ny + 4 * S],
              fill=PINK + (255,))
    # mouth: tiny "w" curve under the nose
    d.arc([nx - 34 * S, ny + 14 * S, nx - 2 * S, ny + 46 * S],
          start=10, end=170, fill=(120, 70, 50, 255), width=5 * S)
    d.arc([nx + 2 * S, ny + 14 * S, nx + 34 * S, ny + 46 * S],
          start=10, end=170, fill=(120, 70, 50, 255), width=5 * S)
    # whiskers
    for (wx, wy, wdx, wdy) in [(-1, 0, -1, -0.28), (-1, 1, -1, 0.02),
                               (-1, 2, -1, 0.32),
                               (1, 0, 1, -0.28), (1, 1, 1, 0.02),
                               (1, 2, 1, 0.32)]:
        x0 = hx + wx * 96 * S
        y0 = hy + (58 + wy * 12) * S
        d.line([(x0, y0), (x0 + wdx * 120 * S, y0 + wdy * 120 * S)],
               fill=(255, 244, 228, 200), width=3 * S)

    # warm rim light on the firefly side of the head
    rim = Image.new("RGBA", img.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.arc([hx - hr + 8 * S, hy - hr * 0.92 + 8 * S,
            hx + hr - 8 * S, hy + hr * 0.95 - 8 * S],
           start=300, end=60, fill=(255, 220, 140, 110), width=10 * S)
    rim = rim.filter(ImageFilter.GaussianBlur(4 * S))
    img = Image.alpha_composite(img, rim)

    # gentle vignette to pull the eye to the kitten
    vig = Image.new("L", img.size, 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-int(W * 0.25 * S), -int(H * 0.25 * S),
                int(W * 1.25 * S), int(H * 1.25 * S)], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(180 * S))
    black = Image.new("RGBA", img.size, (8, 20, 30, 255))
    img = Image.composite(img, black, vig.point(lambda p: 255 - int((255 - p) * 0.28)))

    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    size = os.path.getsize(OUT)
    print(f"wrote {OUT}: {W}x{H} PNG, {size} bytes")
    assert size <= 1_048_576, "over the 1 MiB gate"
    assert W <= 1024 and H <= 1024


if __name__ == "__main__":
    main()
