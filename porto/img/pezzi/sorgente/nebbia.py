# nebbia morbida per le zone chiuse del porto (fatta da noi, nessun asset esterno, solo PIL)
# uso: python3 nebbia.py <out.png>
import sys, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
W, H = 720, 460
random.seed(19)
# forma a cumulo: tante bolle morbide
shape = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(shape)
blobs = [(0.5, 0.60, 0.40, 0.26), (0.28, 0.56, 0.21, 0.2), (0.72, 0.54, 0.22, 0.21), (0.44, 0.40, 0.19, 0.19), (0.62, 0.38, 0.16, 0.16),
         (0.17, 0.64, 0.14, 0.12), (0.84, 0.64, 0.13, 0.12), (0.35, 0.47, 0.15, 0.15)]
for cx, cy, rx, ry in blobs:
    d.ellipse([(cx - rx) * W, (cy - ry) * H, (cx + rx) * W, (cy + ry) * H], fill=235)
for _ in range(40):
    cx, cy = random.uniform(0.15, 0.85), random.uniform(0.35, 0.7)
    r = random.uniform(0.04, 0.09)
    d.ellipse([(cx - r) * W, (cy - r * 1.3) * H, (cx + r) * W, (cy + r * 1.3) * H], fill=235)
shape = shape.filter(ImageFilter.GaussianBlur(22))
# rumore frattale per la consistenza
def oct(n):
    return Image.effect_noise((n, max(2, n * H // W)), 64).resize((W, H), Image.BICUBIC)
nz = oct(6)
for n, k in ((12, 0.5), (24, 0.3), (48, 0.18)):
    nz = Image.blend(nz, oct(n), k)
nz = nz.point(lambda v: max(0, min(255, int((v - 128) * 1.8 + 205))))
a = ImageChops.multiply(shape, nz).point(lambda v: min(255, int(v * 1.7)))
a = a.filter(ImageFilter.GaussianBlur(6))
# colore: lavanda-latte, alto caldo dorato a destra, ombra viola in basso
top, bot, gold = (255, 244, 232), (160, 142, 200), (255, 212, 140)
col = Image.new("RGB", (W, H))
px = col.load()
for y in range(H):
    t = min(1, max(0, (y / H - 0.3) / 0.5))
    for x in range(W):
        w = max(0, min(1, 1 - (y / H) * 1.9 + (x / W - 0.6) * 0.8)) * 0.6
        c = [top[i] * (1 - t) + bot[i] * t for i in range(3)]
        px[x, y] = tuple(int(c[i] * (1 - w) + gold[i] * w) for i in range(3))
out = col.convert("RGBA"); out.putalpha(a)
out.save(sys.argv[1])
