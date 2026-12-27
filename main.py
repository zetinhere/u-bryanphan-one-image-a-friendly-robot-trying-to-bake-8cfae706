#!/usr/bin/env python3
"""Ta-Da! — a tiny flour-dusted kitchen robot proudly presents its
hilariously lopsided sourdough loaf. Pure-stdlib procedural PNG, 1024x1024,
rendered supersampled (2x) and box-downsampled for smooth edges."""
import math, os, struct, sys, zlib

S = 2                 # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

def C(hexs):
    return bytes((int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16)))

def lerp(a, b, t):
    return bytes(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def span(y, x0, x1, col, alpha=1.0):
    if y < 0 or y >= H: return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0: return
    o = (y * W + x0) * 3; n = x1 - x0 + 1
    if alpha >= 0.999:
        buf[o:o + n * 3] = col * n
    else:
        ia = 1.0 - alpha
        for i in range(o, o + n * 3, 3):
            buf[i]     = int(buf[i] * ia + col[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * ia + col[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * ia + col[2] * alpha)

def rect(x0, y0, x1, y1, col, alpha=1.0):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        span(y, x0 * S, x1 * S, col, alpha)

def vgrad(x0, y0, x1, y1, top, bot):
    for yy in range(int(y0), int(y1) + 1):
        col = lerp(top, bot, (yy - y0) / max(1, y1 - y0))
        for y in range(yy * S, yy * S + S):
            span(y, x0 * S, x1 * S, col)

def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1: continue
        dx = rx * math.sqrt(1 - t * t)
        for y in range(yy * S, yy * S + S):
            span(y, (cx - dx) * S, (cx + dx) * S, col, alpha)

def rrect(x0, y0, x1, y1, r, col, alpha=1.0):
    for yy in range(int(y0), int(y1) + 1):
        dy = 0
        if yy < y0 + r: dy = y0 + r - yy
        elif yy > y1 - r: dy = yy - (y1 - r)
        inset = r - math.sqrt(max(0, r * r - dy * dy)) if dy else 0
        for y in range(yy * S, yy * S + S):
            span(y, (x0 + inset) * S, (x1 - inset) * S, col, alpha)

def polygon(pts, col, alpha=1.0, grad=None):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        c = lerp(grad[0], grad[1], (yy - min(ys)) / max(1, max(ys) - min(ys))) if grad else col
        for i in range(0, len(xs) - 1, 2):
            for y in range(yy * S, yy * S + S):
                span(y, xs[i] * S, xs[i + 1] * S, c, alpha)

def capsule(x1, y1, x2, y2, r, col, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, col, alpha)

def bezier(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        pts.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                    u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    return pts

def blob(cx, cy, rx, ry, wobble, phase=0.0):
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        k = 1 + wobble * math.sin(3 * a + phase) + wobble * 0.6 * math.sin(5 * a + phase * 2)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts

def sparkle(cx, cy, r, col):
    polygon([(cx, cy - r), (cx + r * .22, cy - r * .22), (cx + r, cy),
             (cx + r * .22, cy + r * .22), (cx, cy + r),
             (cx - r * .22, cy + r * .22), (cx - r, cy),
             (cx - r * .22, cy - r * .22)], col)

def heart(cx, cy, r, col, alpha=1.0):
    ellipse(cx - r * .45, cy - r * .25, r * .55, r * .55, col, alpha)
    ellipse(cx + r * .45, cy - r * .25, r * .55, r * .55, col, alpha)
    polygon([(cx - r * .95, cy), (cx + r * .95, cy), (cx, cy + r * 1.15)], col, alpha)

# ---------- palette ----------
CREAM, PEACH = C("#fff3d9"), C("#f9c489")
WALL_T, WALL_B = C("#ffe9c4"), C("#f6b57e")
WOOD, WOOD_D, WOOD_L = C("#9a5a33"), C("#74401f"), C("#c07c46")
TEAL, TEAL_D, MINT = C("#2e8b8b"), C("#17575e"), C("#a8ddd3")
ENAMEL, ENAMEL_D = C("#fdf6e9"), C("#e8d9bd")
ORANGE, CORAL, PINK = C("#f28c3c"), C("#ef6f5c"), C("#ffb3a7")
DARK = C("#263238")
WHITE = C("#ffffff")
CRUST_T, CRUST_B = C("#e8a54b"), C("#a85a1e")
CRUST_D, CRUMB = C("#7c3f12"), C("#ffe3ae")

# ---------- kitchen backdrop ----------
vgrad(0, 0, 1024, 1024, WALL_T, WALL_B)
# faint wall tiles
for gx in range(0, 1025, 128):
    rect(gx, 0, gx + 3, 780, C("#f3cf9f"), 0.55)
for gy in range(0, 781, 128):
    rect(0, gy, 1024, gy + 3, C("#f3cf9f"), 0.55)
# warm sun glow, top-left round window
ellipse(150, 150, 118, 118, C("#fff8e6"))
ellipse(150, 150, 104, 104, C("#ffe29a"))
ellipse(150, 150, 62, 62, C("#ffd166"))
for a in range(0, 360, 45):
    capsule(150 + 74 * math.cos(math.radians(a)), 150 + 74 * math.sin(math.radians(a)),
            150 + 96 * math.cos(math.radians(a)), 150 + 96 * math.sin(math.radians(a)), 6, C("#f4a950"))
rrect(143, 42, 157, 258, 7, C("#c07c46"))
rrect(42, 143, 258, 157, 7, C("#c07c46"))
# shelf with jars, top-right
rect(700, 196, 990, 216, WOOD)
rect(700, 216, 990, 226, WOOD_D)
for jx, jc, jh in [(726, C("#ef6f5c"), 74), (798, C("#ffd166"), 96), (878, C("#7fb069"), 66), (940, C("#e8a54b"), 84)]:
    rrect(jx, 196 - jh, jx + 48, 196, 12, jc)
    rrect(jx + 4, 196 - jh - 14, jx + 44, 196 - jh + 4, 6, WOOD_D)
    ellipse(jx + 15, 196 - jh + 22, 7, 16, WHITE, 0.45)
# hanging utensils
capsule(742, 300, 742, 372, 7, C("#8d6e63"))
ellipse(742, 392, 20, 26, C("#b0bec5"))
capsule(800, 300, 800, 360, 7, C("#8d6e63"))
for dx in (-14, 0, 14):
    capsule(800, 360, 800 + dx, 404, 5, C("#b0bec5"))
capsule(858, 300, 858, 378, 7, C("#8d6e63"))
polygon([(838, 378), (878, 378), (868, 430), (848, 430)], C("#cfd8dc"))
# oven, right background, glowing
rrect(756, 452, 992, 786, 26, C("#5d4037"))
rrect(772, 468, 976, 770, 20, C("#795548"))
rrect(796, 516, 952, 700, 60, C("#3e2723"))
ellipse(874, 616, 70, 76, C("#ff8f3c"), 0.85)
ellipse(874, 632, 46, 52, C("#ffb74d"), 0.9)
ellipse(874, 648, 26, 30, C("#ffe082"))
for kx in (812, 874, 936):
    ellipse(kx, 492, 13, 13, C("#d7ccc8")); ellipse(kx, 492, 5, 5, DARK)
capsule(806, 508, 942, 508, 7, C("#b0bec5"))
rect(796, 716, 952, 732, C("#b0bec5"))
# counter
vgrad(0, 780, 1024, 1024, WOOD_L, WOOD_D)
rect(0, 780, 1024, 800, C("#d99a5b"))
for gy in (852, 922, 986):
    rect(0, gy, 1024, gy + 5, WOOD_D, 0.6)
for gx, gy, gl in [(60, 830, 180), (420, 890, 240), (720, 828, 200), (180, 956, 260), (640, 962, 220)]:
    capsule(gx, gy, gx + gl, gy + 4, 4, WOOD, 0.7)

# ---------- robot shadow ----------
ellipse(470, 902, 300, 44, C("#5d3418"), 0.35)

# ---------- robot body ----------
# stubby legs / feet
rrect(352, 806, 438, 884, 30, TEAL_D)
rrect(512, 806, 598, 884, 30, TEAL_D)
ellipse(388, 888, 62, 26, ORANGE); ellipse(562, 888, 62, 26, ORANGE)
ellipse(368, 880, 26, 10, WHITE, 0.5); ellipse(542, 880, 26, 10, WHITE, 0.5)
# torso: plump enamel capsule
polygon(blob(475, 650, 178, 205, 0.02), TEAL)
polygon(blob(452, 628, 150, 182, 0.02), C("#3aa3a3"))
ellipse(405, 540, 52, 96, WHITE, 0.28)
# belly panel + heart light
ellipse(475, 668, 104, 122, MINT)
ellipse(475, 668, 90, 108, C("#cdeee6"))
heart(475, 640, 30, CORAL)
for i, bc in enumerate([C("#ffd166"), C("#ef6f5c"), C("#7fb069")]):
    ellipse(435 + i * 40, 716, 13, 13, bc)
# apron over lower torso, floury
polygon([(368, 700), (582, 700), (610, 856), (340, 856)], ENAMEL)
polygon([(368, 700), (582, 700), (592, 760), (358, 760)], C("#f3e5c8"))
capsule(392, 700, 430, 612, 13, ENAMEL); capsule(558, 700, 520, 612, 13, ENAMEL)
rrect(428, 768, 522, 838, 14, C("#f3e5c8"))
heart(475, 802, 17, PINK)
polygon(blob(400, 742, 46, 26, 0.25, 1.0), WHITE, 0.85)   # flour smear
polygon(blob(556, 822, 52, 24, 0.25, 3.0), WHITE, 0.8)

# ---------- arms reaching to the tray (behind tray) ----------
capsule(330, 600, 268, 706, 34, TEAL_D)
capsule(330, 600, 268, 706, 26, TEAL)
capsule(620, 600, 712, 700, 34, TEAL_D)
capsule(620, 600, 712, 700, 26, TEAL)
# (mitts are drawn gripping the tray, after the loaf)

# ---------- head ----------
# neck + ear knobs
rect(438, 452, 512, 500, C("#90a4ae"))
ellipse(282, 356, 34, 46, ORANGE); ellipse(668, 356, 34, 46, ORANGE)
ellipse(282, 356, 17, 26, C("#ffd166")); ellipse(668, 356, 17, 26, C("#ffd166"))
# head shell
rrect(292, 196, 658, 486, 96, ENAMEL_D)
rrect(292, 188, 658, 478, 96, ENAMEL)
ellipse(380, 262, 70, 34, WHITE, 0.8)
# face screen
rrect(332, 244, 618, 452, 74, TEAL_D)
rrect(332, 244, 618, 452, 74, C("#1d6a72"))
ellipse(420, 292, 96, 30, WHITE, 0.14)
# eyes: big, sparkling, glancing proudly down-right at the loaf
for ex in (414, 536):
    ellipse(ex, 340, 46, 56, WHITE)
    ellipse(ex + 13, 354, 27, 34, DARK)
    ellipse(ex + 13, 354, 15, 20, C("#123a42"))
    ellipse(ex + 4, 340, 10, 13, WHITE)
    ellipse(ex + 22, 368, 6, 8, WHITE)
    # happy raised brows
    capsule(ex - 34, 272, ex + 30, 260, 9, C("#ffd166"))
# nose nub + open proud smile with tongue
ellipse(475, 378, 11, 8, PINK)
for i in range(21):
    t=i/20; a=math.pi*(0.12+0.76*t)
    ellipse(475+52*math.cos(a), 392+34*math.sin(a), 9, 9, C("#ffd166"))
ellipse(475, 430, 24, 12, C("#ff8fa3"))
# rosy cheeks, one flour-dusted
ellipse(368, 400, 30, 19, PINK, 0.9)
ellipse(582, 400, 30, 19, PINK, 0.9)
polygon(blob(592, 392, 26, 15, 0.3, 2.0), WHITE, 0.9)
polygon(blob(356, 330, 30, 42, 0.3, 0.5), WHITE, 0.55)  # flour dust on face edge
# antenna whisk
capsule(475, 196, 475, 128, 8, C("#90a4ae"))
for dx in (-26, 0, 26):
    capsule(475, 132, 475 + dx, 84, 6, C("#b0bec5"))
ellipse(475, 78, 13, 13, CORAL)

# ---------- floppy chef hat, tilted, flour-dusted ----------
hat = [(352, 226), (606, 196), (614, 140), (352, 168)]
polygon(hat, C("#f3e5c8"))
polygon([(352, 226), (606, 196), (608, 172), (352, 200)], WHITE)
for hx, hy, hr in [(392, 132, 66), (478, 102, 78), (562, 124, 62), (622, 158, 40)]:
    ellipse(hx, hy, hr, hr * 0.82, C("#f3e5c8"))
for hx, hy, hr in [(392, 124, 62), (478, 94, 74), (562, 116, 58), (620, 150, 36)]:
    ellipse(hx, hy, hr, hr * 0.82, WHITE)
ellipse(440, 74, 34, 18, WHITE, 0.9)
# the flop: one puff drooping over the right side
ellipse(632, 188, 26, 42, WHITE)
ellipse(632, 188, 26, 42, C("#f3e5c8"), 0.35)
polygon(blob(452, 128, 58, 26, 0.3, 1.4), C("#fffdf4"), 0.95)
polygon(blob(560, 160, 40, 18, 0.3, 4.0), WHITE, 0.9)
for fx, fy in [(410, 96), (500, 66), (586, 108), (640, 176)]:
    ellipse(fx, fy, 9, 6, C("#efe0c0"))

# ---------- the hilariously lopsided loaf on its tray ----------
ellipse(500, 786, 278, 36, C("#5d3418"), 0.30)          # tray shadow
ellipse(500, 762, 270, 46, C("#8d6e63"))                 # tray
ellipse(500, 752, 270, 46, C("#c9a227"))
ellipse(500, 748, 246, 38, C("#e3b93c"))
ellipse(500, 746, 246, 38, WHITE, 0.18)
# loaf silhouette: huge proud bulge left, droopy melting ear right
loaf = []
loaf += bezier((292, 742), (282, 600), (348, 522), (452, 516))
loaf += bezier((452, 516), (538, 510), (592, 548), (618, 606))
loaf += bezier((618, 606), (694, 592), (748, 638), (736, 696))   # droopy ear
loaf += bezier((736, 696), (730, 742), (676, 756), (612, 752))
loaf += bezier((612, 752), (480, 766), (340, 766), (292, 742))
polygon(loaf, CRUST_B, grad=(CRUST_T, CRUST_B))
# golden top sheen + pale flour patches on crust
ellipse(448, 584, 128, 52, C("#f4bc63"), 0.75)
ellipse(404, 568, 74, 32, C("#ffd98a"), 0.8)
polygon(blob(536, 552, 58, 22, 0.3, 2.2), WHITE, 0.55)
polygon(blob(362, 648, 46, 28, 0.3, 0.8), WHITE, 0.4)
# darker baked underside
ellipse(482, 736, 186, 28, CRUST_D, 0.55)
ellipse(692, 720, 46, 24, CRUST_D, 0.6)
# scoring slashes: pale crumb bursting out, comically uneven, with a crisp ear ridge
for sx, sy, ln, ang in [(368, 602, 84, -24), (478, 570, 110, -18), (578, 602, 68, -30), (672, 658, 52, 14)]:
    dx, dy = ln * math.cos(math.radians(ang)), ln * math.sin(math.radians(ang))
    capsule(sx - dx / 2, sy - dy / 2 + 7, sx + dx / 2, sy + dy / 2 + 7, 13, CRUST_D, 0.55)
    capsule(sx - dx / 2, sy - dy / 2, sx + dx / 2, sy + dy / 2, 12, CRUMB)
    capsule(sx - dx / 2, sy - dy / 2 - 6, sx + dx / 2, sy + dy / 2 - 6, 6, C("#c97a2e"))
    capsule(sx - dx / 2, sy - dy / 2, sx + dx / 2, sy + dy / 2, 6, C("#fff3d6"))
for sx, sy in [(340, 668), (430, 640), (540, 652), (612, 690), (386, 706), (500, 700)]:
    ellipse(sx, sy, 9, 5, C("#ffe3ae"), 0.8)
# one burnt tip on the droopy ear + a wisp of smoke
ellipse(730, 688, 20, 17, C("#4e2a10"))
for i in range(14):
    t = i / 13
    ellipse(730 + 24 * math.sin(t * 5.2), 660 - t * 88, 7 + t * 10, 7 + t * 10, C("#cfd8dc"), 0.5 - t * 0.28)
# steam hearts rising from the loaf
heart(318, 496, 19, C("#ff8fa3"), 0.9)
heart(700, 500, 22, C("#ff8fa3"), 0.9)
heart(512, 470, 16, WHITE, 0.9)
sparkle(238, 520, 30, C("#ffd166")); sparkle(782, 540, 26, C("#ffd166"))
sparkle(700, 452, 20, WHITE); sparkle(300, 438, 18, WHITE)

for mx, my in [(238, 744), (762, 736)]:
    ellipse(mx, my, 42, 38, CORAL); ellipse(mx, my, 32, 28, C("#f48a76"))
    for dx in (-15, 0, 15):
        capsule(mx + dx, my - 22, mx + dx, my + 22, 4, C("#d9543f"), 0.7)
    polygon(blob(mx - 8, my - 14, 21, 12, 0.3), WHITE, 0.9)
polygon(blob(322, 446, 30, 14, 0.3, 1.1), WHITE, 0.8)
polygon(blob(630, 446, 28, 13, 0.3, 2.6), WHITE, 0.8)
# ---------- counter props: flour sack, rolling pin, egg, spill ----------
polygon([(96, 856), (112, 748), (196, 748), (212, 856)], C("#e8d9bd"))
polygon([(112, 748), (196, 748), (202, 786), (106, 786)], C("#d9c49c"))
ellipse(154, 748, 44, 16, WHITE)
heart(154, 820, 16, C("#c07c46"))
capsule(806, 852, 946, 828, 20, C("#d99a5b"))
capsule(776, 858, 812, 852, 11, WOOD_D); capsule(940, 830, 976, 824, 11, WOOD_D)
ellipse(852, 892, 34, 26, WHITE)                       # cracked egg
ellipse(852, 890, 17, 14, C("#ffb703"))
polygon(blob(300, 902, 110, 26, 0.3, 1.0), WHITE, 0.9)   # flour spill
polygon(blob(680, 916, 90, 22, 0.3, 3.0), WHITE, 0.75)
for fx, fy, fr in [(210, 880, 10), (420, 924, 8), (760, 884, 9), (130, 916, 7), (590, 936, 7)]:
    ellipse(fx, fy, fr, fr * 0.6, WHITE, 0.9)
# flour dust motes in the air
import random
random.seed(7)
for _ in range(90):
    fx, fy = random.uniform(60, 964), random.uniform(60, 760)
    r = random.uniform(2.5, 6)
    ellipse(fx, fy, r, r, WHITE, random.uniform(0.25, 0.6))

# ---------- speech bubble: TA-DA! ----------
bubble = blob(820, 332, 162, 82, 0.045, 0.7)
polygon(bubble, C("#e8d9bd"))
polygon([(x, y - 8) for x, y in bubble], WHITE)
polygon([(700, 392), (742, 372), (676, 448)], WHITE)   # tail toward robot
FONT = {
 'T': ["11111","00100","00100","00100","00100","00100","00100"],
 'A': ["01110","10001","10001","11111","10001","10001","10001"],
 '-': ["00000","00000","00000","01110","00000","00000","00000"],
 'D': ["11110","10001","10001","10001","10001","10001","11110"],
 '!': ["00100","00100","00100","00100","00100","00000","00100"],
}
word, px, gap = "TA-DA!", 9, 4
tw = len(word) * (5 * px + gap) - gap
x = 820 - tw / 2; y = 332 - 7 * px / 2 - 4
for ch in word:
    for row, line in enumerate(FONT[ch]):
        for col_i, bit in enumerate(line):
            if bit == '1':
                rrect(x + col_i * px, y + row * px, x + col_i * px + px - 1, y + row * px + px - 1, 3, CORAL)
    x += 5 * px + gap

# ---------- vignette ----------
for i in range(26):
    a = 0.012
    rect(0, i * 2, 1024, i * 2 + 2, C("#8a4b1d"), a * (26 - i) / 26)
    rect(0, 1024 - i * 2 - 2, 1024, 1024 - i * 2, C("#8a4b1d"), a * (26 - i) / 26)

# ---------- downsample 2x and write PNG ----------
out = bytearray(1024 * 1024 * 3)
for yy in range(1024):
    r0 = (yy * 2) * W * 3; r1 = (yy * 2 + 1) * W * 3; o = yy * 1024 * 3
    for xx in range(1024):
        i0 = r0 + xx * 6; i1 = r1 + xx * 6
        out[o]     = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
        out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
        out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
        o += 3

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072]) for y in range(1024))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
assert len(png) <= 1048576, f"PNG {len(png)} bytes exceeds 1 MiB gate cap"
path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
with open(path, "wb") as f:
    f.write(png)
os.chmod(path, 0o644)
print(f"wrote {path} {len(png)} bytes")
