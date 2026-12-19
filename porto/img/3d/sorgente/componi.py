# Composizione: cielo dipinto (numpy) dietro i render, ritaglio dei pezzi, posizioni.json
# uso: blender -b -P componi.py -- <dir_render> <dir_uscita_png>
import bpy, sys, os, json
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
os.makedirs(DST, exist_ok=True)

def load(name):
    im = bpy.data.images.load(os.path.join(SRC, name + ".png"))
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1].copy()  # riga 0 = in alto
    return a

def save(arr, name):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.pixels[:] = np.clip(arr[::-1], 0, 1).astype(np.float32).ravel()
    im.filepath_raw = os.path.join(DST, name + ".png")
    im.file_format = "PNG"
    im.save()

def blur(img, r):
    # box blur separabile ripetuto 3 volte (~gaussiano)
    out = img.copy()
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.pad(out, [(r + 1, r) if i == ax else (0, 0) for i in range(out.ndim)], mode="edge"), axis=ax)
            sl_hi = [slice(None)] * out.ndim; sl_lo = [slice(None)] * out.ndim
            sl_hi[ax] = slice(2 * r + 1, None); sl_lo[ax] = slice(0, -(2 * r + 1))
            out = (c[tuple(sl_hi)] - c[tuple(sl_lo)]) / (2 * r + 1)
    return out

def hexc(hx):
    return np.array([int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)], dtype=np.float32)

base = load("base")
H, W = base.shape[:2]
hor_frac = float(open(os.path.join(SRC, "orizzonte.txt")).read().strip())
hrow = (1 - hor_frac) * H

# ---- cielo
yy = np.arange(H, dtype=np.float32)[:, None] / hrow        # 0 in alto, 1 all'orizzonte
xx = np.arange(W, dtype=np.float32)[None, :] / W
stops = [(0.00, "#1E1250"), (0.30, "#2A1C6E"), (0.58, "#4B2A86"), (0.78, "#8A4A9A"), (0.90, "#D98A8C"), (0.965, "#FFC680"), (1.0, "#FFE3A0")]
sky = np.zeros((H, W, 3), np.float32)
t = np.clip(yy, 0, 1)[:, 0]
for i in range(len(stops) - 1):
    p0, c0 = stops[i]; p1, c1 = stops[i + 1]
    m = (t >= p0) & (t <= p1)
    f = ((t[m] - p0) / (p1 - p0))[:, None]
    sky[m] = (hexc(c0) * (1 - f) + hexc(c1) * f)[:, None, :]
# sole basso a destra, con alone ampio
sx, sy = 0.80 * W, hrow - 0.035 * H
dx = (np.arange(W)[None, :] - sx); dy = (np.arange(H)[:, None] - sy)
r = np.sqrt(dx * dx + dy * dy) / W
glow = np.exp(-(r / 0.30) ** 2) * 0.6 + np.exp(-(r / 0.07) ** 2) * 0.7
disk = np.clip((0.042 - r) / 0.004, 0, 1)
sun_col = hexc("#FFD36B")
sky = sky + glow[..., None] * (sun_col - sky) * 0.85
sky = sky * (1 - disk[..., None]) + np.array([1.0, 0.93, 0.72]) * disk[..., None]
# nuvole sottili e allungate, illuminate dal basso (oro/rosa)
rng = np.random.default_rng(5)
n = rng.random((H // 6 + 1, W // 2 + 1)).astype(np.float32)
n = np.kron(n, np.ones((6, 2), np.float32))[:H, :W]
n = blur(n, 9)
n = blur(np.stack([n, n], -1), 6)[..., 0]
n = (n - n.mean()) / (n.std() + 1e-6)
band = np.exp(-((yy - 0.62) / 0.18) ** 2) + 0.6 * np.exp(-((yy - 0.85) / 0.06) ** 2)
cl = np.clip((n - 0.35) * 0.9, 0, 1) * band
cl_col = np.clip(hexc("#F0A0A8") * (0.6 + 0.4 * yy[..., None]) + 0.25 * glow[..., None], 0, 1)
# nuvole tolte: cielo a fasce pulite
# leggera grana per evitare bande nel WebP
sky += (rng.random((H, W, 1)).astype(np.float32) - 0.5) / 255.0 * 1.5

def over_sky(img):
    a = img[..., 3:4]
    rgb = img[..., :3] * a + sky * (1 - a)
    # bagliore morbido sulle luci (lampioni, finestre, sole)
    lum = rgb.max(-1, keepdims=True)
    hi = np.clip((lum - 0.80) / 0.2, 0, 1) * rgb
    small = hi[::4, ::4]
    g = blur(small, 4)
    g = np.repeat(np.repeat(g, 4, 0), 4, 1)[:H, :W]
    rgb = 1 - (1 - rgb) * (1 - np.clip(g * 0.9, 0, 1))
    # un filo di saturazione in più
    m = rgb.mean(-1, keepdims=True)
    rgb = np.clip(m + (rgb - m) * 1.12, 0, 1)
    # vignetta leggera in viola notte
    v = ((xx - 0.5) ** 2 * 1.2 + (np.arange(H)[:, None] / H - 0.5) ** 2)[..., None]
    rgb = rgb * (1 - 0.35 * np.clip(v * 1.6, 0, 1)) + hexc("#1E1250") * 0.35 * np.clip(v * 1.6, 0, 1)
    return np.concatenate([rgb, np.ones((H, W, 1), np.float32)], -1)

save(over_sky(base), "porto_base")
pos = {"pronto": True,
       "nota": "Tela 1080x1350. Ogni pezzo è un WebP ritagliato con sfondo trasparente: x,y = angolo in alto a sinistra sulla tela, w,h = misura; cx,cy = centro per il rimbalzo. Tutti renderizzati con la stessa camera dello sfondo.",
       "larghezza": W, "altezza": H, "sfondo": "porto_base.webp", "finito": "porto_finito.webp", "ordine_disegno": ["molo", "faro", "casa3", "casa2", "casa1", "barca", "lampioni", "gabbiani"], "pezzi": {}}
if os.path.exists(os.path.join(SRC, "finito.png")):
    save(over_sky(load("finito")), "porto_finito")
for p in ["molo", "barca", "faro", "casa1", "casa2", "casa3", "lampioni", "gabbiani"]:
    f = os.path.join(SRC, p + ".png")
    if not os.path.exists(f):
        continue
    a = load(p)
    cf = os.path.join(SRC, p + "_ctx.png")
    if os.path.exists(cf):
        ctx = load(p + "_ctx")
        ref = load("base_molo" if p in ("lampioni", "barca") else "base")
        lum = lambda im: (im[..., :3] * im[..., 3:4]).mean(-1)
        sh = np.clip(1 - (lum(ctx) + 0.02) / (lum(ref) + 0.02), 0, 0.8)
        mk = a[..., 3]
        near = blur((mk > 0.3).astype(np.float32)[::2, ::2], 12)
        near = np.repeat(np.repeat(near, 2, 0), 2, 1)[:H, :W] > 0.01
        sh = sh * near * (1 - mk)
        sh[sh < 0.06] = 0
        sh = blur(sh, 1)
        sc = hexc("#140A28")
        oa = mk + (1 - mk) * sh
        rgb = (a[..., :3] * mk[..., None] + sc * (sh * (1 - mk))[..., None]) / np.maximum(oa, 1e-4)[..., None]
        a = np.concatenate([rgb, oa[..., None]], -1)
    al = a[..., 3]
    al[al < 0.05] = 0
    m = al > 0.06
    cols = np.where(m.sum(0) >= 4)[0]; rows = np.where(m.sum(1) >= 4)[0]
    if len(cols) == 0:
        continue
    x0, x1 = max(0, cols.min() - 2), min(W, cols.max() + 3)
    y0, y1 = max(0, rows.min() - 2), min(H, rows.max() + 3)
    keep = np.zeros_like(al); keep[y0:y1, x0:x1] = 1
    a[..., 3] = al * keep
    save(a[y0:y1, x0:x1], p)
    pos["pezzi"][p] = {"file": p + ".webp", "x": int(x0), "y": int(y0), "w": int(x1 - x0), "h": int(y1 - y0),
                       "cx": int((x0 + x1) // 2), "cy": int((y0 + y1) // 2)}
with open(os.path.join(DST, "posizioni.json"), "w") as fh:
    json.dump(pos, fh, indent=2, ensure_ascii=False)
print("COMPOSTO", W, H)
