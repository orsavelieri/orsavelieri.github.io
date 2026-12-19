#!/usr/bin/env python
# Sfidora - mappa del territorio (stessi materiali, sole e cielo di img/3d/sorgente/scena.py)
# uso: blender -b -P mappa.py -- <samples> <out.png> <zone.json>
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Euler, Matrix, noise

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMP = int(A[0]) if len(A) > 0 else 64
OUTP = A[1] if len(A) > 1 else "/tmp/mappa.png"
ZJ = A[2] if len(A) > 2 else "/tmp/zone.json"
HERE = os.path.dirname(os.path.abspath(__file__))
txt = open(os.path.join(HERE, "..", "..", "3d", "sorgente", "scena.py")).read().split("\n")
sys.argv = ["x"]
exec("\n".join(txt[:621]), globals())
random.seed(5)
CUR[0] = "mappa"

def mat_mare(name):
    m, nt, out = node_mat(name)
    geo = nt.nodes.new("ShaderNodeNewGeometry"); tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 2.6, 1.0)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(45)); link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.9; n1.inputs["Detail"].default_value = 6
    link(nt, mp.outputs[0], n1.inputs["Vector"])
    bp = bump(nt, n1.outputs["Fac"], 0.08, 0.3)
    b = principled(nt, (0.035, 0.02, 0.11), 0.08, 0.5)
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    # tono: viola notte, un filo più chiaro vicino alle coste (rumore largo)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.12; link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.05, 0.04, 0.20, 1); rp.color_ramp.elements[1].color = (0.11, 0.07, 0.30, 1)
    link(nt, nz.outputs["Fac"], rp.inputs["Fac"]); link(nt, rp.outputs["Color"], b.inputs["Base Color"])
    # riflesso dorato raccolto: colonna stretta sotto il sole (destra-alto)
    ds = nt.nodes.new("ShaderNodeVectorMath"); ds.operation = "DOT_PRODUCT"; ds.inputs[1].default_value = tuple(R_H)
    link(nt, geo.outputs["Position"], ds.inputs[0])
    dd = nt.nodes.new("ShaderNodeVectorMath"); dd.operation = "DOT_PRODUCT"; dd.inputs[1].default_value = tuple(F_H)
    link(nt, geo.outputs["Position"], dd.inputs[0])
    sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = 7.5
    link(nt, ds.outputs["Value"], sub.inputs[0])
    ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; link(nt, sub.outputs[0], ab.inputs[0])
    ms_ = nt.nodes.new("ShaderNodeMapRange"); ms_.inputs["From Min"].default_value = 0.0; ms_.inputs["From Max"].default_value = 3.5
    ms_.inputs["To Min"].default_value = 1.0; ms_.inputs["To Max"].default_value = 0.0; link(nt, ab.outputs[0], ms_.inputs["Value"])
    md_ = nt.nodes.new("ShaderNodeMapRange"); md_.inputs["From Min"].default_value = -9; md_.inputs["From Max"].default_value = 3
    md_.inputs["To Min"].default_value = 0.0; md_.inputs["To Max"].default_value = 1.0; link(nt, dd.outputs["Value"], md_.inputs["Value"])
    mp2 = nt.nodes.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (3.0, 0.8, 1.0)
    mp2.inputs["Rotation"].default_value = (0, 0, math.radians(45)); link(nt, tc.outputs["Object"], mp2.inputs["Vector"])
    gn = nt.nodes.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 2.4; gn.inputs["Detail"].default_value = 3
    link(nt, mp2.outputs[0], gn.inputs["Vector"])
    gt = nt.nodes.new("ShaderNodeMapRange"); gt.inputs["From Min"].default_value = 0.5; gt.inputs["From Max"].default_value = 0.66
    link(nt, gn.outputs["Fac"], gt.inputs["Value"])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; link(nt, ms_.outputs[0], m1.inputs[0]); link(nt, md_.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; link(nt, m1.outputs[0], m2.inputs[0]); link(nt, gt.outputs[0], m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = 0.9; link(nt, m2.outputs[0], m3.inputs[0])
    ge = nt.nodes.new("ShaderNodeEmission"); ge.inputs["Color"].default_value = (1.0, 0.74, 0.36, 1); link(nt, m3.outputs[0], ge.inputs["Strength"])
    ad = nt.nodes.new("ShaderNodeAddShader"); link(nt, b.outputs[0], ad.inputs[0]); link(nt, ge.outputs[0], ad.inputs[1])
    link(nt, ad.outputs[0], out.inputs[0]); MATS[name] = m
mat_mare("mare_mappa")
# rocce del terreno: più toni (grigio viola, ocra, bruno) e bagnasciuga scuro
_tn = MATS["terreno"].node_tree
for nd in _tn.nodes:
    if nd.type == "VALTORGB" and abs(nd.color_ramp.elements[0].color[0] - 0.30) < 0.01:
        e = nd.color_ramp.elements
        e[0].position = 0.25; e[0].color = (0.20, 0.17, 0.19, 1)
        e[1].position = 0.8; e[1].color = (0.56, 0.46, 0.34, 1)
        e.new(0.45).color = (0.36, 0.29, 0.25, 1)
        e.new(0.62).color = (0.46, 0.40, 0.38, 1)
    if nd.type == "MIX" and nd.data_type == "RGBA":
        try:
            if abs(nd.inputs[6].default_value[0] - 0.42) < 0.01 and not nd.inputs[6].is_linked:
                nd.inputs[6].default_value = (0.24, 0.20, 0.21, 1)
        except Exception:
            pass
    if nd.type == "TEX_NOISE" and abs(nd.inputs["Scale"].default_value - 2.0) < 0.01:
        nd.inputs["Scale"].default_value = 4.5; nd.inputs["Detail"].default_value = 10
    if nd.type == "MAP_RANGE" and abs(nd.inputs["From Max"].default_value - 0.45) < 0.01:
        nd.inputs["From Max"].default_value = 0.22
mat_simple("ulivo_m", (0.11, 0.15, 0.06), 0.85)
mat_simple("cipresso_m", (0.025, 0.075, 0.03), 0.8)
# roccia grigio-calda a più toni
m, nt, out = node_mat("roccia_calda")
tc_ = nt.nodes.new("ShaderNodeTexCoord")
nz_ = nt.nodes.new("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = 1.2; nz_.inputs["Detail"].default_value = 10
link(nt, tc_.outputs["Object"], nz_.inputs["Vector"])
rp_ = nt.nodes.new("ShaderNodeValToRGB"); e_ = rp_.color_ramp.elements
e_[0].position = 0.3; e_[0].color = (0.13, 0.12, 0.13, 1); e_[1].position = 0.75; e_[1].color = (0.40, 0.38, 0.36, 1)
e_.new(0.45).color = (0.23, 0.21, 0.21, 1); e_.new(0.6).color = (0.32, 0.28, 0.25, 1)
link(nt, nz_.outputs["Fac"], rp_.inputs["Fac"])
b_ = principled(nt, (0.3, 0.3, 0.3), 0.9, 0.2); link(nt, rp_.outputs["Color"], b_.inputs["Base Color"])
vo_ = nt.nodes.new("ShaderNodeTexVoronoi"); vo_.inputs["Scale"].default_value = 3.5; link(nt, tc_.outputs["Object"], vo_.inputs["Vector"])
bp_ = bump(nt, vo_.outputs["Distance"], 0.6, 0.1); link(nt, bp_.outputs["Normal"], b_.inputs["Normal"])
link(nt, b_.outputs[0], out.inputs[0]); MATS["roccia_calda"] = m
mat_simple("muretto", (0.80, 0.72, 0.60), 0.9)

def P(s, d, z=0.0):
    v = R_H * s + F_H * d
    return Vector((v.x, v.y, z))

# ---------------------------------------------------------------- rilievo
# (s, d, rs, rd, h, ripidità, terrazze)
BLOBS = [
    (0.0, 10.5, 10.0, 5.5, 2.0, 1.6, 0),    # colline
    (-5.5, 8.5, 5.0, 4.0, 1.7, 1.6, 0),
    (5.5, 9.0, 5.5, 4.2, 1.5, 1.6, 0),
    (0.0, 4.6, 6.5, 2.8, 0.6, 2.5, 0),      # retro del porto
    (-9.3, 2.2, 3.4, 6.0, 2.3, 1.7, 0.36),  # costa a terrazze con scogliera
    (-7.5, 6.0, 4.0, 3.5, 1.6, 2.0, 0),
    (7.0, -1.8, 1.4, 1.1, 0.75, 3.0, 0),    # isolotti
    (9.0, 0.9, 0.95, 0.85, 0.55, 3.0, 0),
    (5.0, -4.6, 0.85, 0.75, 0.5, 3.0, 0),
    (-5.5, -7.0, 1.0, 0.85, 0.8, 4.0, 0),   # scoglio del faro
]
def H(s, d):
    best = -0.45
    for (s0, d0, rs, rd, h, k, ter) in BLOBS:
        r = math.sqrt(((s - s0) / rs) ** 2 + ((d - d0) / rd) ** 2)
        f = max(0.0, min(1.0, (1 - r) * k))
        f = f * f * (3 - 2 * f)
        z = -0.45 + (h + 0.45) * f
        if ter and z > 0.15:
            q = math.floor(z / ter) * ter
            z = q + (z - q) * 0.25
        best = max(best, z)
    if best > 0.0:
        best += 0.18 * noise.noise(Vector((s * 0.35, d * 0.35, 1.7))) * min(1, best)
    return best

S0, S1, D0, D1, N = -17, 15, -12, 16, 300
me = bpy.data.meshes.new("terra"); bm = bmesh.new()
rows = []
for j in range(N + 1):
    d = D0 + (D1 - D0) * j / N
    row = []
    for i in range(N + 1):
        s = S0 + (S1 - S0) * i / N
        row.append(bm.verts.new(P(s, d, H(s, d))))
    rows.append(row)
for j in range(N):
    for i in range(N):
        bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
bm.to_mesh(me); bm.free()
terra = bpy.data.objects.new("terra", me); scene.collection.objects.link(terra)
for p in me.polygons:
    p.use_smooth = True
put(terra, "terreno")
terra.data.materials.append(MATS["roccia_calda"]); terra.data.materials.append(MATS["muretto"])
for pl in me.polygons:
    c = pl.center
    sc_, dc_ = c.dot(R_H), c.dot(F_H)
    if pl.normal.z < 0.88:
        pl.material_index = 1

bpy.ops.mesh.primitive_plane_add(size=90, location=P(0, 2, 0.0))
put(bpy.context.active_object, "mare_mappa")

# ---------------------------------------------------------------- vegetazione
ULIVI = []
def ulivo_(s, d, sc=1.0):
    ULIVI.append((s, d))
    p = P(s, d, H(s, d))
    cyl(p.x, p.y, p.z - 0.05, p.z + 0.22 * sc, 0.03 * sc, "legno_scuro", 6, None, "tronco")
    blob(p.x, p.y, p.z + 0.4 * sc, 0.32 * sc, 0.32 * sc, 0.2 * sc, "ulivo_m", 0.09, 5, 3, "ulivo")
def cipresso_(s, d, sc=1.0):
    p = P(s, d, H(s, d))
    cyl(p.x, p.y, p.z - 0.05, p.z + 0.95 * sc, 0.15 * sc, "cipresso_m", 16, 0.025 * sc, "cipresso")
def pino_(s, d, sc=1.0):
    p = P(s, d, H(s, d))
    cyl(p.x, p.y, p.z - 0.05, p.z + 0.45 * sc, 0.035 * sc, "legno_scuro", 6, None, "tronco")
    blob(p.x, p.y, p.z + 0.5 * sc, 0.32 * sc, 0.32 * sc, 0.1 * sc, "ulivo_m", 0.06, 5, 2, "pino")

n = 0
while n < 80:
    s, d = random.uniform(-6, 9), random.uniform(5.8, 13)
    if H(s, d) > 0.6:
        ulivo_(s, d, random.uniform(0.8, 1.2)); n += 1
n = 0
while n < 38:
    s, d = random.uniform(-6, 9), random.uniform(5.5, 13)
    if H(s, d) > 0.6:
        cipresso_(s, d, random.uniform(0.8, 1.3)); n += 1
for (s, d) in [(6.8, -1.6), (7.4, -2.2), (9.0, 1.0), (5.0, -4.5)]:
    pino_(s, d, random.uniform(0.8, 1.1))
for (s, d) in [(6.3, -1.4), (7.6, -1.3), (8.7, 0.5)]:
    p = P(s, d, H(s, d)); blob(p.x, p.y, p.z, 0.22, 0.22, 0.15, "roccia", 0.1, 3, 2, "sasso")

# ---------------------------------------------------------------- casette (porto e borgo)
INTONACI = ["ocra", "rosa", "giallo", "latte", "rosa", "ocra"]
def casetta(s, d, w=0.34, h=0.42, mat=None, z=None):
    p = P(s, d, H(s, d) if z is None else z)
    mat = mat or random.choice(INTONACI)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x, p.y, p.z + h / 2 - 0.05))
    o = bpy.context.active_object; o.scale = (w, w * 0.85, h + 0.1); o.rotation_euler = (0, 0, math.radians(45)); put(o, mat)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=w * 0.78, radius2=0, depth=w * 0.5, location=(p.x, p.y, p.z + h + w * 0.25))
    o = bpy.context.active_object; o.rotation_euler = (0, 0, 0); put(o, "coppi")
    # finestrelle calde sui due lati visibili
    for (dx, dy) in ((1, 0), (0, 1)):
        v = Vector((dx, dy, 0)); v.rotate(Euler((0, 0, math.radians(45))))
        off = Vector((dx * w / 2 * 1.0, dy * w * 0.85 / 2, 0)); off.rotate(Euler((0, 0, math.radians(45))))
        if random.random() < 0.8:
            bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x + off.x * 1.02, p.y + off.y * 1.02, p.z + h * 0.6))
            o = bpy.context.active_object; o.scale = (0.02 if dx else 0.08, 0.08 if dx else 0.02, 0.1)
            o.rotation_euler = (0, 0, math.radians(45)); put(o, "vetro_caldo")

# porto: molo a L, casette in fila, faro piccolo, gozzo
K = 1.4
def PS(s, d):
    return (s * K, 1.8 + (d - 1.8) * K)
for k, s in enumerate([-1.5, -0.95, -0.4, 0.15, 0.7, 1.25]):
    ss, dd = PS(s, 2.45 + 0.08 * (k % 2))
    casetta(ss, dd, 0.42 * K, (0.55 + 0.12 * (k % 3)) * K, INTONACI[k])
def boxsd(s0, s1, d0, d1, z0, z1, mat):
    c = P((s0 + s1) / 2, (d0 + d1) / 2, (z0 + z1) / 2)
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.active_object; o.scale = (abs(s1 - s0), abs(d1 - d0), z1 - z0)
    o.rotation_euler = (0, 0, math.atan2(R_H.y, R_H.x)); put(o, mat); return o
a_, b_ = PS(-2.3, 1.05); c_, d_ = PS(2.2, 1.95)
boxsd(a_, c_, b_, d_, -0.3, 0.2, "pietra_molo")
a_, b_ = PS(0.6, 0.0); c_, d_ = PS(1.0, 1.1)
boxsd(a_, c_, b_, d_, -0.3, 0.18, "pietra_molo")
pf = P(*PS(2.0, 1.25), 0.2)
cyl(pf.x, pf.y, pf.z, pf.z + 0.75, 0.15, "bianco_faro", 16, 0.11, "faretto")
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(pf.x, pf.y, pf.z + 0.84)); put(bpy.context.active_object, "lanterna_faro")
for s in (-1.8, -0.6, 0.4):
    p = P(*PS(s, 1.6), 0.2); bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(p.x, p.y, p.z + 0.32)); put(bpy.context.active_object, "lanterna")
def barchetta(s, d, L=0.5, ang=0):
    p = P(s, d, 0.02)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=16, ring_count=8, location=p)
    o = bpy.context.active_object; o.scale = (L / 2, L / 6, L / 8); o.rotation_euler = (0, 0, math.radians(45 + ang))
    bpy.ops.object.shade_smooth(); put(o, random.choice(["fascia_blu", "giallo", "rosa", "ocra"]))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=16, ring_count=8, location=(p.x, p.y, p.z + L / 14))
    o2 = bpy.context.active_object; o2.scale = (L / 2.4, L / 8, L / 30); o2.rotation_euler = o.rotation_euler; put(o2, "legno")
barchetta(*PS(0.0, 0.55), 0.95, 90); barchetta(*PS(1.5, 0.4), 0.9, 70); barchetta(3.2, -2.2, 0.85, 20); barchetta(-2.6, -3.4, 0.8, -30)

# borgo a terrazze sulla costa
random.seed(23)
placed = []
tries = 0
while len(placed) < 17 and tries < 3000:
    tries += 1
    s, d = random.uniform(-11.5, -7.0), random.uniform(-2.5, 6.0)
    z = H(s, d)
    if z < 0.3:
        continue
    # solo sul piano di una terrazza (non sul gradino) e lontano dalle altre
    zz = [H(s + e1, d + e2) for e1, e2 in ((0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25))]
    if max(zz) - min(zz) > 0.12:
        continue
    if any((s - a) ** 2 + (d - b) ** 2 < 0.55 ** 2 for a, b in placed):
        continue
    placed.append((s, d))
    casetta(s, d, random.uniform(0.34, 0.46), random.uniform(0.4, 0.6))
for (s, d) in [(-10.6, 3.6), (-7.6, 3.8)]:
    cipresso_(s, d, 1.1)

# faro lontano sullo scoglio
pr = P(-5.5, -7.0, 0)
for k in range(6):
    a = k * math.pi / 3
    q = P(-5.5 + 0.8 * math.cos(a), -7.0 + 0.7 * math.sin(a), 0.1)
    blob(q.x, q.y, q.z, 0.35, 0.3, 0.25, "roccia", 0.12, 2, 2, "scoglio")
zf = H(-5.5, -7.0)
cyl(pr.x, pr.y, zf - 0.1, zf + 1.3, 0.2, "bianco_faro", 24, 0.13, "faro")
cyl(pr.x, pr.y, zf + 1.3, zf + 1.36, 0.2, "ferro", 24, None, "ballatoio")
cyl(pr.x, pr.y, zf + 1.36, zf + 1.56, 0.12, "lanterna_faro", 16, None, "lanterna")
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.15, radius2=0.0, depth=0.18, location=(pr.x, pr.y, zf + 1.65)); put(bpy.context.active_object, "rame")
L = bpy.data.lights.new("luce_faro", "POINT"); L.energy = 40; L.color = (1.0, 0.78, 0.45)
lo = bpy.data.objects.new("luce_faro", L); lo.location = (pr.x, pr.y, zf + 1.46); scene.collection.objects.link(lo)

# ---------------------------------------------------------------- camera dall'alto, un po' inclinata
ROT = Euler((math.radians(38), 0, math.radians(135)))
cam.rotation_euler = ROT
fw = ROT.to_matrix() @ Vector((0, 0, -1))
RT = ROT.to_matrix().transposed()
KEY = [P(-12.6, 2.2, 2.3), P(-12.0, -1.5, 0), P(-10.5, 7.0, 1.6), P(-5.5, 13.5, 1.5), P(0, 15.6, 1.0), P(6.0, 13.0, 1.2), P(10.8, 9.0, 0.5),
       P(9.9, 0.9, 0.6), P(5.0, -5.4, 0), P(-5.5, -7.9, 0), P(-6.4, -7.0, 0), P(-5.5, -7.0, 2.6)]
cs = [RT @ k for k in KEY]
x0, x1 = min(c.x for c in cs), max(c.x for c in cs); y0, y1 = min(c.y for c in cs), max(c.y for c in cs)
side = max(x1 - x0, y1 - y0) * 1.04
cam.location = ROT.to_matrix() @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0)) - fw * 80
cam.data.ortho_scale = side
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.device = "GPU"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"; prefs.get_devices()
for dv in prefs.devices:
    dv.use = (dv.type == "METAL")
cy.samples = SAMP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02; cy.use_denoising = True
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2
scene.render.film_transparent = False
scene.render.resolution_x = scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.view_settings.exposure = 0.75
sun.data.energy = 11.0; sun.data.color = (1.0, 0.62, 0.30)
rim.data.energy = 3.5

from bpy_extras.object_utils import world_to_camera_view
def px(s, d):
    v = world_to_camera_view(scene, cam, P(s, d, max(0.0, H(s, d))))
    return round(v.x * 1080), round((1 - v.y) * 1080)
def pxw(v):
    q = world_to_camera_view(scene, cam, v)
    return q.x * 1080, (1 - q.y) * 1080
def zona_pts(pts, extra=0.0):
    pp = [pxw(v) for v in pts]
    cx = sum(x for x, y in pp) / len(pp); cy_ = sum(y for x, y in pp) / len(pp)
    r = max(math.hypot(x - cx, y - cy_) for x, y in pp) + extra
    return {"x": round(cx), "y": round(cy_), "r": round(r)}
dg = bpy.context.evaluated_depsgraph_get(); dg.update()
molo = [P(*PS(ss, dd), 0.2) for ss in (-2.3, 2.2) for dd in (1.05, 1.95)] + [P(*PS(0.8, 0.0), 0.2)]
borgo = [P(ss, dd, H(ss, dd) + 0.3) for ss, dd in placed]
ul = sorted(ULIVI, key=lambda t: (t[0] - 1.5) ** 2 + (t[1] - 9.5) ** 2)[:int(len(ULIVI) * 0.85)]
colline = [P(ss, dd, H(ss, dd) + 0.4) for ss, dd in ul]
isole = [P(7.0, -1.8, 0.4), P(9.0, 0.9, 0.3), P(5.0, -4.6, 0.3)]
faro = [P(-5.5, -7.0, zf + 0.8)]
uno = pxw(P(0, 0, 0)); due = pxw(P(1.0, 0, 0)); u1 = math.hypot(due[0] - uno[0], due[1] - uno[1])
Z = {"tela": {"w": 1080, "h": 1080},
     "porto": zona_pts(molo, 0.3 * u1),
     "costa": zona_pts(borgo, 0.5 * u1),
     "colline": zona_pts(colline, 0.0),
     "isolotti": zona_pts(isole, 1.2 * u1),
     "farolont": zona_pts(faro, 1.3 * u1)}
os.makedirs(os.path.dirname(ZJ), exist_ok=True)
json.dump(Z, open(ZJ, "w"), indent=1)
scene.render.filepath = OUTP
bpy.ops.render.render(write_still=True)
print("FATTO", Z)
