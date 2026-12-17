#!/usr/bin/env python3
"""Caption-free gag: an orange cat uses a screaming alarm clock as a pillow.

Pure stdlib procedural rasterizer; writes a deterministic 1024x1024 PNG.
"""
import math, os, struct, zlib

W = H = 1024
px = bytearray(W * H * 3)

def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v

def blend(x, y, col, a):
    if a <= 0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    i = (y * W + x) * 3
    if a >= 1:
        px[i], px[i+1], px[i+2] = col
    else:
        px[i]   = int(px[i]   + (col[0] - px[i])   * a)
        px[i+1] = int(px[i+1] + (col[1] - px[i+1]) * a)
        px[i+2] = int(px[i+2] + (col[2] - px[i+2]) * a)

def shape(bbox, dist_fn, col):
    x0, y0, x1, y1 = [int(v) for v in bbox]
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            blend(x, y, col, clamp(0.5 - dist_fn(x + 0.5, y + 0.5)))

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    R = max(rx, ry) + 2
    def d(x, y):
        dx, dy = x - cx, y - cy
        u = (dx * c + dy * s) / rx
        v = (-dx * s + dy * c) / ry
        return (math.hypot(u, v) - 1.0) * min(rx, ry)
    shape((cx - R, cy - R, cx + R, cy + R), d, col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def ring(cx, cy, r, thick, col, a0=None, a1=None):
    def d(x, y):
        dx, dy = x - cx, y - cy
        if a0 is not None:
            ang = math.atan2(dy, dx)
            # keep only the swept arc between a0 and a1 (radians, CCW in math, CW on screen)
            t = (ang - a0) % (2 * math.pi)
            if t > (a1 - a0) % (2 * math.pi):
                return 1e9
        return abs(math.hypot(dx, dy) - r) - thick / 2
    shape((cx - r - thick, cy - r - thick, cx + r + thick, cy + r + thick), d, col)

def capsule(x1, y1, x2, y2, r, col):
    vx, vy = x2 - x1, y2 - y1
    L2 = vx * vx + vy * vy or 1.0
    def d(x, y):
        t = clamp(((x - x1) * vx + (y - y1) * vy) / L2)
        return math.hypot(x - (x1 + t * vx), y - (y1 + t * vy)) - r
    shape((min(x1, x2) - r - 2, min(y1, y2) - r - 2,
           max(x1, x2) + r + 2, max(y1, y2) + r + 2), d, col)

def poly(pts, col):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    n = len(pts)
    def d(x, y):
        inside = False; best = 1e18
        for i in range(n):
            ax, ay = pts[i]; bx, by = pts[(i + 1) % n]
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                inside = not inside
            vx, vy = bx - ax, by - ay
            t = clamp(((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy or 1))
            best = min(best, math.hypot(x - ax - t * vx, y - ay - t * vy))
        return -best if inside else best
    shape((min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2), d, col)

def outlined_ellipse(cx, cy, rx, ry, fill, line, lw=7, rot=0.0):
    ellipse(cx, cy, rx + lw, ry + lw, line, rot)
    ellipse(cx, cy, rx, ry, fill, rot)

# palette
INK    = (43, 32, 54)
CREAM  = (255, 243, 214)
FACE   = (255, 250, 232)
RED    = (226, 62, 66)
REDD   = (168, 34, 48)
GOLD   = (250, 183, 49)
GOLDD  = (214, 132, 26)
ORANGE = (244, 141, 38)
ORANGED= (205, 96, 20)
PEACH  = (255, 205, 150)
TEAL   = (23, 94, 99)
TEALD  = (14, 66, 72)
PINK   = (244, 130, 150)
WHITE  = (255, 255, 255)
SKY    = (135, 206, 235)

def background():
    for y in range(H):
        t = y / H
        col = (int(255 - 18 * t), int(232 - 62 * t), int(196 - 72 * t))
        row = y * W * 3
        for x in range(W):
            i = row + x * 3
            px[i], px[i+1], px[i+2] = col
    circle(512, 470, 430, (255, 222, 158))          # warm halo disc
    poly([(0, 800), (1024, 800), (1024, 1024), (0, 1024)], TEAL)
    poly([(0, 800), (1024, 800), (1024, 824), (0, 824)], TEALD)
    ellipse(512, 905, 430, 82, (216, 84, 84))       # rug
    ellipse(512, 905, 360, 60, (232, 116, 96))
    ellipse(512, 888, 330, 46, (90, 40, 60))        # contact shadow

def clock():
    # trembling bent legs and feet, buckling under the cat
    for sx, fx in ((400, 345), (624, 685)):
        capsule(sx, 800, fx + (30 if fx < 512 else -30), 862, 21, INK)
        capsule(fx + (30 if fx < 512 else -30), 862, fx, 888, 19, INK)
        outlined_ellipse(fx, 895, 62, 24, REDD, INK, 6)
    for x, y, dx in ((300, 850, -26), (724, 850, 26), (330, 905, -30), (700, 905, 30)):
        capsule(x, y, x + dx, y - 8, 5, INK)       # tremble marks
    # arms crashing cymbals
    capsule(268, 660, 160, 612, 17, INK)
    capsule(756, 660, 864, 612, 17, INK)
    for cx, rot in ((118, -0.7), (906, 0.7)):
        outlined_ellipse(cx, 600, 78, 30, GOLD, INK, 6, rot)
        ellipse(cx, 600, 34, 13, GOLDD, rot)
        circle(cx + (52 if cx < 512 else -52), 622, 24, WHITE)
        ring(cx, 600, 104, 8, RED, 2.4, 3.9) if cx < 512 else ring(cx, 600, 104, 8, RED, -0.75, 0.75)
    # bells (cat will use them as a pillow)
    capsule(330, 330, 300, 250, 13, INK)
    capsule(694, 330, 724, 250, 13, INK)
    outlined_ellipse(292, 238, 118, 92, GOLD, INK, 8, -0.5)
    outlined_ellipse(732, 238, 118, 92, GOLD, INK, 8, 0.5)
    ellipse(258, 205, 46, 20, (255, 214, 110), -0.5)
    ellipse(766, 205, 46, 20, (255, 214, 110), 0.5)
    # ringing arcs escaping sideways
    for r in (168, 216):
        ring(292, 238, r, 11, RED, 2.55, 3.75)
        ring(732, 238, r, 11, RED, -0.6, 0.6)
    # body and face
    outlined_ellipse(512, 582, 278, 278, RED, INK, 9)
    outlined_ellipse(512, 582, 234, 234, FACE, REDD, 5)
    for k in range(12):                              # tick marks, no numerals
        a = k * math.pi / 6
        r = 196
        circle(512 + r * math.sin(a), 582 - r * math.cos(a), 13 if k % 3 == 0 else 8, INK)
    # panicked eyes staring up at the cat
    for cx in (468, 626):
        outlined_ellipse(cx, 548, 42, 52, WHITE, INK, 6)
        circle(cx, 518, 17, INK)
        circle(cx + 6, 512, 6, WHITE)
    capsule(418, 494, 510, 470, 9, INK)              # raised panicked brows
    capsule(676, 494, 584, 470, 9, INK)
    # little hands, spinning uselessly between eyes and mouth
    capsule(547, 632, 482, 584, 10, INK)
    capsule(547, 632, 636, 606, 8, RED)
    circle(547, 632, 15, INK)
    # screaming mouth
    outlined_ellipse(547, 724, 64, 80, (110, 24, 40), INK, 7)
    poly([(500, 668), (594, 668), (586, 700), (508, 700)], WHITE)
    ellipse(547, 772, 42, 28, PINK)
    # sweat flying off
    for cx, cy, r in ((205, 640, 20), (168, 716, 15), (828, 650, 20), (862, 730, 15), (790, 560, 14)):
        poly([(cx, cy - r * 1.7), (cx - r, cy + r * 0.4), (cx + r, cy + r * 0.4)], SKY)
        circle(cx, cy + r * 0.35, r, SKY)

def cat():
    # tail curling down the right side, striped
    for (x1, y1, x2, y2) in ((742, 300, 862, 392), (862, 392, 884, 540), (884, 540, 838, 648)):
        capsule(x1, y1, x2, y2, 46, INK)
    for (x1, y1, x2, y2) in ((742, 300, 862, 392), (862, 392, 884, 540), (884, 540, 838, 648)):
        capsule(x1, y1, x2, y2, 37, ORANGE)
    for x, y, dx, dy in ((828, 372, 26, 34), (884, 500, 4, 40), (862, 606, -22, 32)):
        capsule(x - dx, y - dy, x + dx, y + dy, 11, ORANGED)
    # great draped body across the top of the clock
    outlined_ellipse(528, 338, 348, 128, ORANGE, INK, 9, -0.03)
    ellipse(520, 404, 205, 56, PEACH, -0.03)         # belly crescent spilling over the rim
    for x in (392, 486, 582, 676):                   # back stripes
        capsule(x, 228, x - 14, 292, 15, ORANGED)
    # ears behind the head
    for pts, inner in (
        ([(138, 318), (158, 188), (252, 272)], [(172, 292), (184, 228), (228, 272)]),
        ([(252, 272), (338, 196), (352, 316)], [(278, 274), (322, 232), (330, 296)]),
    ):
        poly([(x + (x - 240) * 0.06, y + (y - 330) * 0.06) for x, y in pts], INK)
        poly(pts, ORANGE)
        poly(inner, PINK)
    # head hanging down the left side, fast asleep
    outlined_ellipse(238, 392, 130, 122, ORANGE, INK, 9)
    for x in (196, 240, 284):
        capsule(x, 286, x - 6, 326, 10, ORANGED)
    ellipse(160, 448, 34, 22, PINK)                  # cheeks
    ellipse(322, 448, 34, 22, PINK)
    ring(184, 398, 34, 8, INK, 0.25, 2.89)           # closed contented eyes
    ring(296, 398, 34, 8, INK, 0.25, 2.89)
    poly([(222, 432), (258, 432), (240, 454)], (214, 72, 96))   # nose
    ring(222, 452, 20, 6, INK, 0.3, 2.6)             # tiny mouth
    ring(262, 452, 20, 6, INK, 0.3, 2.6)
    ellipse(306, 486, 30, 17, PINK, 0.6)             # tongue lolling out
    for y, dy in ((428, -16), (448, 0), (468, 16)):  # whiskers
        capsule(150, y, 52, y + dy, 4, INK)
        capsule(330, y, 420, y + dy, 4, INK)
    # dangling paws, one parked over the clock's face
    for x1, y1, x2, y2 in ((386, 402, 368, 556), (716, 402, 742, 540)):
        capsule(x1, y1, x2, y2, 50, INK)
        capsule(x1, y1, x2, y2, 41, ORANGE)
        outlined_ellipse(x2, y2 + 26, 54, 44, ORANGE, INK, 7)
        ellipse(x2, y2 + 38, 20, 15, PINK)           # paw beans
        for dx in (-30, 0, 30):
            circle(x2 + dx, y2 + 8, 9, PINK)
    # sleep bubbles drifting from the nose (no letters, ever)
    for cx, cy, r in ((128, 268, 17), (88, 206, 25), (58, 128, 36)):
        circle(cx, cy, r, (214, 238, 250))
        ring(cx, cy, r, 5, TEAL)
        circle(cx - r * 0.35, cy - r * 0.35, r * 0.28, WHITE)

def props():
    # emptied water bucket and its puddle: that failed too
    ellipse(872, 928, 104, 24, SKY)
    poly([(806, 848), (918, 848), (900, 926), (824, 926)], (120, 140, 160))
    poly([(806, 848), (918, 848), (912, 880), (812, 880)], (90, 112, 134))
    ring(862, 848, 56, 7, INK, 3.35, 6.05)

def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    background(); clock(); cat(); props()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    print("wrote", out, save_png(out), "bytes")

if __name__ == "__main__":
    main()
