#!/usr/bin/env python
# Sfidora - Il tuo porto: PEZZI NUOVI (edifici, navi, personaggi, icone).
# Riusa materiali, luci e camera di img/3d/sorgente/scena.py (stesso tramonto, stessa vista isometrica).
# uso: blender -b -P pezzi.py -- <samples> <outdir> <id,id,...|all>
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Euler, Matrix

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMP = int(A[0]) if len(A) > 0 else 32
OUTD = A[1] if len(A) > 1 else "/tmp/pezzi"
WANT = A[2].split(",") if len(A) > 2 else ["all"]

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "3d", "sorgente", "scena.py")
txt = open(SRC).read().split("\n")
# materiali + collezioni + helper + camera/luci/cielo (righe 1..621)
sys.argv = ["x"]
exec("\n".join(txt[:621]), globals())
# funzione casa() (terreno piatto)
i0 = next(i for i, l in enumerate(txt) if l.startswith("def casa("))
i1 = next(i for i, l in enumerate(txt) if l.startswith("def vita("))
QZ = 0.0
def H(x, y):
    return 0.0
exec("\n".join(txt[i0:i1]), globals())

random.seed(11)
# ---------------------------------------------------------------- materiali in più
mat_simple("arance", (0.95, 0.42, 0.04), 0.5)
mat_simple("limoni", (0.95, 0.82, 0.18), 0.5)
mat_simple("verdure", (0.22, 0.45, 0.08), 0.7)
mat_simple("melanzane", (0.22, 0.06, 0.28), 0.3)
mat_simple("pesce_argento", (0.62, 0.66, 0.72), 0.25, 0.7)
mat_simple("ghiaccio", (0.85, 0.92, 0.98), 0.15)
mat_simple("acqua_fontana", (0.05, 0.30, 0.42), 0.05, 0, (0.25, 0.65, 0.75), 0.6)
mat_simple("oro", (1.0, 0.75, 0.25), 0.3, 1.0)
mat_simple("stella_oro", (1.0, 0.52, 0.04), 0.3, 0.85, (1.0, 0.55, 0.08), 0.6)
mat_simple("viola", (0.16, 0.08, 0.42), 0.5)
mat_simple("pelle", (0.80, 0.55, 0.40), 0.6)
mat_simple("blu_notte", (0.05, 0.06, 0.20), 0.55)
mat_simple("giallo_cerata", (0.98, 0.72, 0.06), 0.45)
mat_simple("verde_bottega", (0.08, 0.30, 0.20), 0.55)
mat_simple("grembiule", (0.90, 0.84, 0.70), 0.85)
mat_simple("rosso_mattone", (0.55, 0.20, 0.12), 0.7)
mat_simple("cerchio_legno", (0.38, 0.22, 0.10), 0.7)
mat_simple("bronzo", (0.55, 0.36, 0.16), 0.35, 0.8)
mat_simple("bianco_nave", (0.90, 0.87, 0.80), 0.45)
mat_wood("legno_chiaro", (0.55, 0.38, 0.20), (0.72, 0.52, 0.30), 3)
m, nt, out = node_mat("rete")
b = principled(nt, (0.35, 0.40, 0.30), 0.9); link(nt, b.outputs[0], out.inputs[0]); MATS["rete"] = m
m, nt, out = node_mat("vela")
b = principled(nt, (0.93, 0.86, 0.70), 0.85)
try:
    b.inputs["Subsurface Weight"].default_value = 0.0
except Exception:
    pass
lw = nt.nodes.new("ShaderNodeBsdfTranslucent"); lw.inputs["Color"].default_value = (1.0, 0.72, 0.42, 1)
ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs[0].default_value = 0.25
link(nt, b.outputs[0], ms.inputs[1]); link(nt, lw.outputs[0], ms.inputs[2]); link(nt, ms.outputs[0], out.inputs[0])
MATS["vela"] = m
# tenda a righe blu/latte (pesce)
m, nt, out = node_mat("tenda_blu")
_tc = nt.nodes.new("ShaderNodeTexCoord"); _wv = nt.nodes.new("ShaderNodeTexWave"); _wv.wave_type = "BANDS"; _wv.bands_direction = "X"
_wv.inputs["Scale"].default_value = 1.6; _wv.wave_profile = "SAW"
nt.links.new(_tc.outputs["Object"], _wv.inputs["Vector"])
_cr = nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.interpolation = "CONSTANT"
_cr.color_ramp.elements[0].color = (0.06, 0.22, 0.50, 1); _cr.color_ramp.elements[1].position = 0.5; _cr.color_ramp.elements[1].color = (0.95, 0.90, 0.80, 1)
nt.links.new(_wv.outputs["Fac"], _cr.inputs["Fac"])
_b = principled(nt, (0.9, 0.8, 0.6), 0.8, 0.2); nt.links.new(_cr.outputs["Color"], _b.inputs["Base Color"]); nt.links.new(_b.outputs[0], out.inputs[0])
MATS["tenda_blu"] = m
# holdout per il mare sotto le navi
m, nt, out = node_mat("buco")
ho = nt.nodes.new("ShaderNodeHoldout"); link(nt, ho.outputs[0], out.inputs[0]); MATS["buco"] = m

# ---------------------------------------------------------------- utilità
def curva(pts, r, mat, name="cavo"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o)
    put(o, mat)
    return o

def lastrico(x0, y0, x1, y1, h=0.18, mat="lastricato"):
    box(x0, y0, -h, x1, y1, 0.0, mat, 0.04, "basamento")

def tetto_capanna(x0, y0, x1, y1, z, rh, mat, along_x=True, ov=0.3, name="tetto"):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    X0, X1, Y0, Y1 = x0 - ov, x1 + ov, y0 - ov, y1 + ov
    if along_x:
        ym = (Y0 + Y1) / 2
        v = [bm.verts.new(p) for p in [(X0, Y0, z), (X1, Y0, z), (X1, ym, z + rh), (X0, ym, z + rh), (X0, Y1, z), (X1, Y1, z)]]
        bm.faces.new((v[0], v[1], v[2], v[3])); bm.faces.new((v[3], v[2], v[5], v[4]))
    else:
        xm = (X0 + X1) / 2
        v = [bm.verts.new(p) for p in [(X0, Y0, z), (X0, Y1, z), (xm, Y1, z + rh), (xm, Y0, z + rh), (X1, Y0, z), (X1, Y1, z)]]
        bm.faces.new((v[1], v[0], v[3], v[2])); bm.faces.new((v[2], v[3], v[4], v[5]))
    bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new(name, me); scene.collection.objects.link(t); put(t, mat)
    md = t.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.1
    return t

def timpani(x0, y0, x1, y1, z, rh, mat, along_x=True):
    me2 = bpy.data.meshes.new("timp"); bm = bmesh.new()
    if along_x:
        for xx in (x0, x1):
            a = bm.verts.new((xx, y0, z)); b_ = bm.verts.new((xx, y1, z)); c = bm.verts.new((xx, (y0 + y1) / 2, z + rh - 0.08))
            bm.faces.new((a, b_, c))
    else:
        for yy in (y0, y1):
            a = bm.verts.new((x0, yy, z)); b_ = bm.verts.new((x1, yy, z)); c = bm.verts.new(((x0 + x1) / 2, yy, z + rh - 0.08))
            bm.faces.new((a, b_, c))
    bm.to_mesh(me2); bm.free()
    tp = bpy.data.objects.new("timp", me2); scene.collection.objects.link(tp); put(tp, mat)

def lume(x, y, z, energy=25, r=0.09):
    cyl(x, y, z + 0.12, z + 0.16, 0.06, "ferro", 8, None, "lume_t")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z)); o = bpy.context.active_object; put(o, "lanterna")
    L = bpy.data.lights.new("lume", "POINT"); L.energy = energy; L.color = (1.0, 0.66, 0.32); L.shadow_soft_size = 0.1
    lo = bpy.data.objects.new("lume", L); lo.location = (x, y, z - 0.05); scene.collection.objects.link(lo); put(lo)

def cassetta(x, y, z, frutto, w=0.5, d=0.36):
    box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + 0.2, "legno_chiaro", 0.01, "cassa")
    for i in range(5):
        for j in range(3):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.065, segments=12, ring_count=8,
                location=(x - w / 2 + 0.08 + i * (w - 0.16) / 4 + random.uniform(-0.01, 0.01), y - d / 2 + 0.08 + j * (d - 0.16) / 2, z + 0.22 + random.uniform(0, 0.03)))
            o = bpy.context.active_object; bpy.ops.object.shade_smooth(); put(o, frutto)

def pesce(x, y, z, rot, L=0.34):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=12, ring_count=8, location=(x, y, z))
    o = bpy.context.active_object; o.scale = (L / 2, L / 7, L / 9); o.rotation_euler = (0, 0, rot)
    bpy.ops.object.shade_smooth(); put(o, "pesce_argento")
    # coda
    me = bpy.data.meshes.new("coda"); bm = bmesh.new()
    a = bm.verts.new((-L / 2 + 0.02, 0, 0)); b_ = bm.verts.new((-L / 2 - 0.09, -0.06, 0.01)); c = bm.verts.new((-L / 2 - 0.09, 0.06, 0.01))
    bm.faces.new((a, b_, c)); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("coda", me); scene.collection.objects.link(t); t.location = (x, y, z); t.rotation_euler = (0, 0, rot); put(t, "pesce_argento")

def botte(x, y, z=0.0, h=0.6, r=0.24):
    cyl(x, y, z, z + h, r, "legno", 20, None, "botte")
    for zz in (z + 0.12, z + h - 0.12):
        cyl(x, y, zz - 0.025, zz + 0.025, r + 0.015, "ferro", 20, None, "cerchio")

def rete_drappo(x, y, z, sx, sz, rot=0.0, sag=0.25):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=18, y_subdivisions=12, size=1)
    o = bpy.context.active_object
    for v in o.data.vertices:
        u, w = v.co.x + 0.5, v.co.y + 0.5
        v.co = Vector(((u - 0.5) * sx, math.sin(u * math.pi) * sag * (0.3 + w * 0.7) * 0.6, (w - 1) * sz - math.sin(u * math.pi) * sag * 0.4))
    o.location = (x, y, z); o.rotation_euler = (0, 0, rot)
    md = o.modifiers.new("wf", "WIREFRAME"); md.thickness = 0.018
    put(o, "rete")
    return o

def merli(x0, y0, x1, y1, z, mat, along_x=True, step=0.45, w=0.24, h=0.26, d=0.3):
    L = (x1 - x0) if along_x else (y1 - y0)
    n = int(L / step)
    for k in range(n + 1):
        t = k * L / n
        if along_x:
            box(x0 + t - w / 2, y0 - d / 2 + (y1 - y0) / 2, z, x0 + t + w / 2, y0 + d / 2 + (y1 - y0) / 2, z + h, mat, 0.02, "merlo")
        else:
            box(x0 - d / 2 + (x1 - x0) / 2, y0 + t - w / 2, z, x0 + d / 2 + (x1 - x0) / 2, y0 + t + w / 2, z + h, mat, 0.02, "merlo")

def finestra_y(u, zc, Y, lit=True, ww=0.42, wh=0.7, arco=False, mat_fr="latte"):
    box(u - ww / 2 - 0.09, Y - 0.02, zc - wh / 2 - 0.09, u + ww / 2 + 0.09, Y + 0.025, zc + wh / 2 + 0.09, mat_fr, 0.01, "cornice")
    box(u - ww / 2, Y - 0.02, zc - wh / 2, u + ww / 2, Y + 0.04, zc + wh / 2, "vetro_caldo" if lit else "vetro_scuro", 0.01, "vetro")

def finestra_x(u, zc, X, lit=True, ww=0.42, wh=0.7, mat_fr="latte"):
    box(X - 0.02, u - ww / 2 - 0.09, zc - wh / 2 - 0.09, X + 0.025, u + ww / 2 + 0.09, zc + wh / 2 + 0.09, mat_fr, 0.01, "cornice")
    box(X - 0.02, u - ww / 2, zc - wh / 2, X + 0.04, u + ww / 2, zc + wh / 2, "vetro_caldo" if lit else "vetro_scuro", 0.01, "vetro")

def albero_vaso(x, y, s=1.0, mat="chioma"):
    cyl(x, y, 0, 0.35 * s, 0.22 * s, "vaso", 16, 0.17 * s, "vaso")
    cyl(x, y, 0.3 * s, 0.9 * s, 0.04 * s, "legno_scuro", 8, None, "tronco")
    blob(x, y, 1.05 * s, 0.38 * s, 0.38 * s, 0.32 * s, mat, 0.12, 3, 3, "chioma")

# ---------------------------------------------------------------- EDIFICI
def p_mercato():
    lastrico(-2.0, -1.7, 2.0, 1.7)
    # bottega sul retro (ocra, coppi, finestre calde) e banchi all'aperto davanti
    x0, y0, x1, y1 = -1.8, -1.55, 1.8, -0.45
    box(x0, y0, 0, x1, y1, 2.3, "ocra", 0.03, "bottega")
    box(x0 - 0.05, y0 - 0.05, 0, x1 + 0.05, y1 + 0.05, 0.25, "pietra_grezza", 0.02, "zoccolo")
    box(x0 - 0.08, y0 - 0.08, 2.2, x1 + 0.08, y1 + 0.08, 2.32, "latte", 0.02, "cornicione")
    for (px, py) in [(x1, y1), (x0, y1)]:
        box(px - 0.1, py - 0.1, 0.25, px + 0.1, py + 0.1, 2.2, "latte", 0.01, "cantonale")
    tetto_capanna(x0, y0, x1, y1, 2.32, 0.55, "coppi", along_x=True, ov=0.25)
    timpani(x0, y0, x1, y1, 2.32, 0.55, "ocra", True)
    for u in (-1.2, 0.0, 1.2):
        box(u - 0.32, y1 - 0.02, 0.0, u + 0.32, y1 + 0.05, 1.15, "vetro_caldo" if u != 0 else "legno_scuro", 0.01, "vano")
        box(u - 0.42, y1 - 0.02, 1.15, u + 0.42, y1 + 0.07, 1.27, "latte", 0.01, "architrave")
        finestra_y(u, 1.75, y1, u != 1.2, 0.36, 0.5)
    finestra_x(-1.0, 1.75, x1, True, 0.36, 0.5)
    # insegna
    box(-0.6, y1 + 0.05, 1.32, 0.6, y1 + 0.1, 1.5, "verde_bottega", 0.01, "insegna")
    # due banchi con tende a righe corte (lasciano vedere la frutta)
    for (sx, frutti) in ((-0.95, ("arance", "limoni", "verdure")), (0.95, ("melanzane", "arance", "limoni"))):
        for (px, py) in ((sx - 0.75, -0.3), (sx + 0.75, -0.3), (sx - 0.75, 0.35), (sx + 0.75, 0.35)):
            cyl(px, py, 0, 1.75, 0.035, "legno_scuro", 8, None, "palo")
        me = bpy.data.meshes.new("tenda"); bm = bmesh.new()
        v = [bm.verts.new(p) for p in [(sx - 0.85, -0.4, 1.8), (sx + 0.85, -0.4, 1.8), (sx + 0.85, 0.5, 1.55), (sx - 0.85, 0.5, 1.55)]]
        bm.faces.new(v); bm.to_mesh(me); bm.free()
        t = bpy.data.objects.new("tenda", me); scene.collection.objects.link(t); put(t, "tenda_righe")
        t.modifiers.new("sol", "SOLIDIFY").thickness = 0.04
        box(sx - 0.8, 0.45, 1.38, sx + 0.8, 0.52, 1.56, "tenda_righe", 0.01, "balza")
        box(sx - 0.75, 0.25, 0, sx + 0.75, 1.05, 0.62, "legno", 0.02, "banco")
        for k, fr in enumerate(frutti):
            cassetta(sx - 0.5 + k * 0.5, 0.65, 0.62, fr, 0.46, 0.5)
    # cassette a terra davanti
    cassetta(-1.55, 1.35, 0.0, "limoni", 0.42, 0.34); cassetta(1.5, 1.35, 0.0, "verdure", 0.42, 0.34)
    box(1.35, -0.25, 0, 1.75, 0.15, 0.3, "legno_chiaro", 0.01, "cassa")
    blob(-0.05, 1.4, 0.2, 0.2, 0.18, 0.22, "tela", 0.05, 3, 2, "sacco")
    lume(-0.95, 0.05, 1.5, 14); lume(0.95, 0.05, 1.5, 14)
    albero_vaso(1.85, -0.2, 0.7)

def p_pesca():
    lastrico(-1.7, -1.4, 1.7, 1.4, 0.18, "pietra_molo")
    # banco del pesce: piano con ghiaccio e pesci, tettoia a righe blu, reti stese
    box(-1.3, 0.2, 0, 1.3, 1.1, 0.75, "legno", 0.02, "banco")
    box(-1.25, 0.25, 0.75, 1.25, 1.05, 0.8, "ghiaccio", 0.02, "ghiaccio")
    for i in range(14):
        pesce(-1.05 + (i // 2) * 0.33 + random.uniform(-0.03, 0.03), 0.45 + (i % 2) * 0.35, 0.86, random.uniform(-0.4, 0.4) + (0 if i % 2 else math.pi))
    for (px, py) in [(-1.35, 0.1), (1.35, 0.1), (-1.35, -0.9), (1.35, -0.9)]:
        cyl(px, py, 0, 2.0, 0.06, "legno_scuro", 10, None, "palo")
    me = bpy.data.meshes.new("tettoia"); bm = bmesh.new()
    v = [bm.verts.new(p) for p in [(-1.5, -1.15, 2.1), (1.5, -1.15, 2.1), (1.5, 0.2, 1.85), (-1.5, 0.2, 1.85)]]
    bm.faces.new(v); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("tettoia", me); scene.collection.objects.link(t); put(t, "tenda_blu")
    md = t.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.05
    # mantovana ondulata
    for k in range(12):
        x = -1.45 + k * 0.265
        box(x, 0.17, 1.68, x + 0.22, 0.22, 1.86, "tenda_blu", 0.02, "balza")
    # rete appesa sul lato e reti ammucchiate
    rete_drappo(1.38, -0.4, 1.8, 1.0, 1.2, math.radians(90), 0.25)
    rete_drappo(0.0, -0.95, 1.95, 2.6, 1.1, 0.0, 0.3)
    for k in range(3):
        blob(-0.9 + k * 0.35, -0.55, 0.12, 0.3, 0.25, 0.14, "rete", 0.08, 4, 3, "rete_mucchio")
    blob(0.9, -0.45, 0.1, 0.22, 0.22, 0.1, "corda", 0.04, 3, 2, "cima")
    botte(1.25, -0.55, 0, 0.55, 0.2); botte(0.85, -0.95, 0, 0.5, 0.18)
    # galleggianti arancio della rete
    for k in range(6):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(-1.2 + k * 0.48, -0.88, 1.9)); put(bpy.context.active_object, "arance")
    lume(0.0, -0.2, 1.75, 22)
    # cesta con pesci
    cyl(1.2, 0.0, 0, 0.3, 0.22, "legno_chiaro", 16, 0.26, "cesta")

def p_cantiere():
    lastrico(-2.3, -1.7, 2.3, 1.7, 0.18, "pietra_molo")
    # scalo inclinato con binari di legno verso il mare (lato +y)
    for sx in (-0.45, 0.45):
        box(sx - 0.08, -1.4, 0, sx + 0.08, 1.7, 0.12, "legno_scuro", 0.01, "binario")
    for k in range(9):
        y = -1.3 + k * 0.36
        box(-0.7, y - 0.05, 0, 0.7, y + 0.05, 0.06, "legno", 0.01, "traversa")
    # scafo in costruzione: chiglia + ordinate (costole) e qualche fasciame
    box(-0.06, -1.3, 0.25, 0.06, 1.3, 0.38, "legno_scuro", 0.01, "chiglia")
    for k in range(8):
        y = -1.1 + k * 0.31
        f = 1 - abs((y) / 1.4) ** 2
        rr = 0.75 * max(0.25, f) ** 0.5
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.04, major_segments=24, minor_segments=6,
                                         location=(0, y, 0.32 + rr))
        o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0)
        # tieni solo la metà bassa
        bm = bmesh.new(); bm.from_mesh(o.data)
        for vv in list(bm.verts):
            if vv.co.y > 0.1 * rr:
                bm.verts.remove(vv)
        bm.to_mesh(o.data); bm.free()
        put(o, "legno_chiaro")
    for zz, ww in ((0.45, 0.55), (0.62, 0.68)):
        for s in (-1, 1):
            box(s * ww - 0.04, -0.75, zz, s * ww + 0.04, 0.75, zz + 0.09, "fascia_blu" if zz > 0.5 else "bianco_nave", 0.01, "fasciame")
    # puntelli
    for y in (-0.8, 0.0, 0.8):
        for s in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.9, location=(s * 0.85, y, 0.38))
            o = bpy.context.active_object; o.rotation_euler = (0, s * math.radians(-35), 0); put(o, "legno")
    # capannone aperto a destra
    for (px, py) in [(1.2, -1.5), (2.1, -1.5), (1.2, 0.4), (2.1, 0.4)]:
        box(px - 0.08, py - 0.08, 0, px + 0.08, py + 0.08, 1.7, "legno_scuro", 0.01, "palo")
    box(1.2, -1.5, 0, 2.1, -1.4, 1.6, "legno", 0.01, "parete")
    tetto_capanna(1.2, -1.5, 2.1, 0.4, 1.7, 0.45, "coppi2", along_x=False, ov=0.2)
    # tavole accatastate e tronchi
    for k in range(4):
        box(1.3, -1.25 + k * 0.0, 0 + k * 0.09, 2.0, -0.9, 0.09 + k * 0.09, "legno_chiaro", 0.01, "tavole")
    for k in range(3):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=1.2, location=(-1.65, -0.9 + k * 0.28, 0.13))
        o = bpy.context.active_object; o.rotation_euler = (0, math.radians(90), math.radians(90)); put(o, "legno")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=1.2, location=(-1.65, -0.76, 0.36))
    o = bpy.context.active_object; o.rotation_euler = (0, math.radians(90), math.radians(90)); put(o, "legno")
    # piccola gru a capra
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.6, location=(-1.55 + s * 0.25, 0.9, 1.2))
        o = bpy.context.active_object; o.rotation_euler = (0, s * math.radians(-10), 0); put(o, "legno_scuro")
    curva([(-1.55, 0.9, 2.45), (-1.55, 0.9, 1.0)], 0.015, "corda")
    box(-1.65, 0.8, 0.9, -1.45, 1.0, 1.05, "ferro", 0.01, "carrucola")
    botte(1.7, 1.2, 0, 0.55, 0.2)
    lume(1.65, -0.5, 1.55, 20)

def p_caserma():
    lastrico(-2.0, -1.8, 2.0, 1.8, 0.18)
    # edificio in pietra a due piani con merli, torretta d'angolo e bandiera
    x0, y0, x1, y1 = -1.6, -1.4, 1.2, 1.0
    box(x0, y0, 0, x1, y1, 2.4, "pietra_molo", 0.03, "muri")
    box(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, 0.4, "pietra_grezza", 0.02, "zoccolo")
    box(x0 - 0.1, y0 - 0.1, 2.4, x1 + 0.1, y1 + 0.1, 2.55, "pietra_grezza", 0.02, "cornice")
    for (a, b_, c, d, ax) in [(x0, y1, x1, y1, True), (x1, y0, x1, y1, False), (x0, y0, x1, y0, True), (x0, y0, x0, y1, False)]:
        if ax:
            merli(a, b_ - 0.0, c, d, 2.55, "pietra_molo", True)
        else:
            merli(a, b_, c, d, 2.55, "pietra_molo", False)
    # portone ad arco e finestre
    box(-0.45, y1 - 0.02, 0.0, 0.25, y1 + 0.06, 1.2, "legno_scuro", 0.01, "portone")
    box(-0.55, y1 - 0.02, 1.2, 0.35, y1 + 0.08, 1.35, "pietra_grezza", 0.01, "architrave")
    for u in (-1.15, 0.85):
        finestra_y(u, 1.0, y1, True, 0.34, 0.55, mat_fr="pietra_grezza")
    for u in (-1.15, -0.1, 0.85):
        finestra_y(u, 1.85, y1, random.random() < 0.7, 0.34, 0.55, mat_fr="pietra_grezza")
    for u in (-0.8, 0.4):
        finestra_x(u, 1.0, x1, True, 0.34, 0.55, mat_fr="pietra_grezza")
        finestra_x(u, 1.85, x1, True, 0.34, 0.55, mat_fr="pietra_grezza")
    # torretta tonda all'angolo +x+y
    tx, ty = x0 + 0.1, y0 + 0.1
    cyl(tx, ty, 0, 3.6, 0.7, "pietra_molo", 32, None, "torre")
    cyl(tx, ty, 3.6, 3.75, 0.8, "pietra_grezza", 32, None, "torre_c")
    for k in range(12):
        a = k * 2 * math.pi / 12
        box(tx + 0.7 * math.cos(a) - 0.1, ty + 0.7 * math.sin(a) - 0.1, 3.75, tx + 0.7 * math.cos(a) + 0.1, ty + 0.7 * math.sin(a) + 0.1, 4.0, "pietra_molo", 0.02, "merlo")
    for a in (math.radians(20), math.radians(70)):
        X = tx + 0.71 * math.cos(a); Y = ty + 0.71 * math.sin(a)
        box(X - 0.06, Y - 0.06, 2.8, X + 0.06, Y + 0.06, 3.2, "vetro_caldo", 0.0, "feritoia")
    x1, y1 = tx, ty
    # asta e bandiera (viola e oro, i colori di Sfidora)
    cyl(x1, y1, 3.75, 5.2, 0.03, "ferro", 8, None, "asta")
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=4, size=1)
    fl = bpy.context.active_object
    for v in fl.data.vertices:
        u = v.co.x + 0.5
        v.co = Vector((u * 0.9, 0.06 * math.sin(u * 5.0), (v.co.y + 0.5) * 0.5))
    fl.location = (x1, y1, 4.65); fl.rotation_euler = (0, 0, math.radians(-30)); put(fl, "viola")
    fl.modifiers.new("sol", "SOLIDIFY").thickness = 0.02
    box(x1 + 0.05, y1 - 0.03, 4.82, x1 + 0.75, y1 + 0.03, 4.98, "oro", 0.0, "striscia")
    bpy.data.objects[-1].rotation_euler = (0, 0, math.radians(-30))
    # cannoncino e palle davanti all'ingresso, lanterne
    x1, y1 = 1.2, 1.0
    cyl(1.2, 1.55, 0.0, 0.1, 0.3, "pietra_grezza", 16, None, "base_cannone")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=0.8, location=(1.2, 1.5, 0.35))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(-75), 0, math.radians(-20)); put(o, "bronzo")
    for k in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.08, location=(1.65 + (k % 2) * 0.17, 1.4 + (k // 2) * 0.15, 0.08)); put(bpy.context.active_object, "ferro")
    lume(-0.65, y1 + 0.25, 1.45, 18); lume(0.45, y1 + 0.25, 1.45, 18)
    curva([(-0.65, y1 + 0.02, 1.62), (-0.65, y1 + 0.25, 1.62)], 0.015, "ferro")
    curva([(0.45, y1 + 0.02, 1.62), (0.45, y1 + 0.25, 1.62)], 0.015, "ferro")

def p_mura():
    # tratto di mura con camminamento, merli e torre tonda in fondo
    L0, L1 = -2.4, 2.0
    box(L0, -0.45, -0.2, L1, 0.45, 1.8, "pietra_molo", 0.03, "muro")
    box(L0 - 0.08, -0.55, -0.2, L1, 0.55, 0.35, "pietra_grezza", 0.02, "zoccolo")
    box(L0, -0.5, 1.8, L1, 0.5, 1.92, "pietra_grezza", 0.02, "cornice")
    merli(L0 + 0.2, 0.32, L1 - 0.2, 0.32, 1.92, "pietra_molo", True, 0.5, 0.3, 0.34, 0.18)
    merli(L0 + 0.2, -0.32, L1 - 0.2, -0.32, 1.92, "pietra_molo", True, 0.5, 0.3, 0.34, 0.18)
    cyl(L1 + 0.3, 0, -0.2, 2.7, 0.85, "pietra_molo", 32, None, "torre")
    cyl(L1 + 0.3, 0, 2.7, 2.85, 0.95, "pietra_grezza", 32, None, "torre_c")
    for k in range(12):
        a = k * 2 * math.pi / 12
        box(L1 + 0.3 + 0.85 * math.cos(a) - 0.13, 0.85 * math.sin(a) - 0.13, 2.85, L1 + 0.3 + 0.85 * math.cos(a) + 0.13, 0.85 * math.sin(a) + 0.13, 3.15, "pietra_molo", 0.02, "merlo")
    for a in (math.radians(10), math.radians(80)):
        box(L1 + 0.3 + 0.86 * math.cos(a) - 0.06, 0.86 * math.sin(a) - 0.06, 1.6, L1 + 0.3 + 0.86 * math.cos(a) + 0.06, 0.86 * math.sin(a) + 0.06, 2.1, "vetro_caldo", 0.0, "feritoia")
    # contrafforti ed edera
    for x in (-1.6, -0.2):
        box(x - 0.2, 0.45, -0.2, x + 0.2, 0.75, 1.3, "pietra_grezza", 0.03, "contrafforte")
    blob(-0.9, 0.5, 0.9, 0.5, 0.12, 0.7, "chioma", 0.15, 3, 3, "edera")
    blob(-2.0, 0.5, 0.5, 0.3, 0.12, 0.45, "chioma", 0.12, 3, 3, "edera")
    blob(L0 - 0.1, 0.4, 0.1, 0.35, 0.3, 0.25, "roccia", 0.15, 2, 2, "sasso")
    lume(L1 + 0.3 + 0.95 * math.cos(math.radians(45)), 0.95 * math.sin(math.radians(45)), 1.4, 16)

def p_piazza():
    # piazzetta lastricata con fontana al centro, panchine, alberi e lampioni
    lastrico(-2.2, -2.2, 2.2, 2.2, 0.18)
    # anello di lastre più chiare
    cyl(0, 0, 0.0, 0.02, 1.35, "latte", 48, None, "anello")
    cyl(0, 0, 0.0, 0.4, 1.0, "pietra_molo", 48, None, "vasca")
    cyl(0, 0, 0.4, 0.44, 0.93, "acqua_fontana", 48, None, "acqua")
    bpy.ops.mesh.primitive_torus_add(major_radius=0.98, minor_radius=0.09, major_segments=64, minor_segments=12, location=(0, 0, 0.46))
    bpy.ops.object.shade_smooth(); put(bpy.context.active_object, "latte")
    cyl(0, 0, 0.4, 1.3, 0.13, "latte", 24, 0.09, "colonna")
    cyl(0, 0, 1.3, 1.42, 0.45, "latte", 32, 0.3, "coppa")
    cyl(0, 0, 1.34, 1.43, 0.4, "acqua_fontana", 32, None, "acqua2")
    cyl(0, 0, 1.42, 1.75, 0.07, "latte", 16, 0.05, "pinnacolo")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, location=(0, 0, 1.8)); put(bpy.context.active_object, "oro")
    # getti d'acqua (archi sottili)
    for k in range(6):
        a = k * math.pi / 3
        pts = []
        for i in range(8):
            t = i / 7
            r = 0.4 + t * 0.4
            z = 1.4 + 0.12 * math.sin(t * math.pi) - t * 0.98
            pts.append((r * math.cos(a), r * math.sin(a), z))
        curva(pts, 0.018, "acqua_fontana", "getto")
    # panchine
    for (x, y, rot) in [(1.65, 0, 90), (0, 1.65, 0), (-1.65, 0, 90), (0, -1.65, 0)]:
        if rot == 0:
            box(x - 0.55, y - 0.15, 0.3, x + 0.55, y + 0.15, 0.38, "legno", 0.01, "seduta")
            for s in (-1, 1):
                box(x + s * 0.45 - 0.06, y - 0.12, 0, x + s * 0.45 + 0.06, y + 0.12, 0.3, "pietra_grezza", 0.01, "piede")
        else:
            box(x - 0.15, y - 0.55, 0.3, x + 0.15, y + 0.55, 0.38, "legno", 0.01, "seduta")
            for s in (-1, 1):
                box(x - 0.12, y + s * 0.45 - 0.06, 0, x + 0.12, y + s * 0.45 + 0.06, 0.3, "pietra_grezza", 0.01, "piede")
    albero_vaso(1.7, 1.7, 1.0, "ulivo"); albero_vaso(-1.7, -1.7, 1.0, "ulivo")
    albero_vaso(-1.75, 1.75, 0.8); albero_vaso(1.75, -1.75, 0.8)
    for (x, y) in [(1.2, -1.2), (-1.2, 1.2)]:
        cyl(x, y, 0, 0.12, 0.1, "ferro", 12, None, "base_l")
        cyl(x, y, 0.12, 1.75, 0.03, "ferro", 8, None, "palo_l")
        lume(x, y, 1.9, 22, 0.1)

def p_chiesetta():
    lastrico(-2.0, -2.3, 2.0, 2.3, 0.18)
    x0, y0, x1, y1 = -1.1, -1.9, 1.1, 1.4
    box(x0, y0, 0, x1, y1, 2.3, "giallo", 0.03, "navata")
    box(x0 - 0.05, y0 - 0.05, 0, x1 + 0.05, y1 + 0.05, 0.3, "pietra_grezza", 0.02, "zoccolo")
    tetto_capanna(x0, y0, x1, y1, 2.3, 0.9, "coppi", along_x=False, ov=0.2)
    timpani(x0, y0, x1, y1, 2.3, 0.9, "giallo", False)
    # facciata (lato +y): lesene, portale, rosone, cornice del timpano color latte
    for u in (x0 + 0.08, x1 - 0.08):
        box(u - 0.12, y1 - 0.02, 0.3, u + 0.12, y1 + 0.08, 2.3, "latte", 0.01, "lesena")
    box(x0 - 0.1, y1 - 0.02, 2.24, x1 + 0.1, y1 + 0.1, 2.36, "latte", 0.01, "cornice")
    box(-0.38, y1 - 0.02, 0.0, 0.38, y1 + 0.07, 1.25, "legno_scuro", 0.01, "portale")
    box(-0.5, y1 - 0.02, 1.25, 0.5, y1 + 0.1, 1.42, "latte", 0.01, "architrave")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=0.06, location=(0, y1 + 0.03, 1.85))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0); put(o, "latte")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.08, location=(0, y1 + 0.04, 1.85))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0); put(o, "vetro_caldo")
    # finestre ad arco sul fianco +x
    for u in (-1.3, -0.4, 0.5):
        finestra_x(u, 1.35, x1, True, 0.3, 0.8)
    # campanile sul retro a destra
    cx, cy = 0.75, -1.55
    box(cx - 0.45, cy - 0.45, 0, cx + 0.45, cy + 0.45, 4.0, "latte", 0.03, "campanile")
    box(cx - 0.5, cy - 0.5, 3.0, cx + 0.5, cy + 0.5, 3.08, "giallo", 0.01, "fascia")
    for (fx, fy) in ((cx + 0.46, cy), (cx, cy + 0.46)):
        if fx != cx:
            box(fx - 0.03, cy - 0.17, 3.2, fx + 0.04, cy + 0.17, 3.75, "vetro_scuro", 0.0, "cella")
        else:
            box(cx - 0.17, fy - 0.03, 3.2, cx + 0.17, fy + 0.04, 3.75, "vetro_scuro", 0.0, "cella")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(cx, cy, 3.45)); put(bpy.context.active_object, "bronzo")
    box(cx - 0.55, cy - 0.55, 4.0, cx + 0.55, cy + 0.55, 4.1, "giallo", 0.01, "cornicione")
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.72, radius2=0.0, depth=0.9, location=(cx, cy, 4.55))
    o = bpy.context.active_object; o.rotation_euler = (0, 0, math.radians(45)); put(o, "coppi2")
    cyl(cx, cy, 5.0, 5.4, 0.02, "ferro", 6, None, "croce")
    box(cx - 0.12, cy - 0.015, 5.22, cx + 0.12, cy + 0.015, 5.26, "ferro", 0.0, "croce")
    # sagrato: gradini, cipresso, lanterna
    box(-0.7, y1, -0.0, 0.7, y1 + 0.55, 0.1, "latte", 0.01, "gradino")
    box(-0.55, y1, 0.1, 0.55, y1 + 0.3, 0.2, "latte", 0.01, "gradino")
    cyl(-1.6, 1.6, 0, 0.3, 0.22, "vaso", 16, 0.17, "vaso")
    blob(-1.6, 1.6, 1.3, 0.28, 0.28, 1.05, "cipresso", 0.08, 3, 3, "cipresso")
    lume(0.7, y1 + 0.2, 1.6, 18)
    curva([(0.7, y1 + 0.0, 1.77), (0.7, y1 + 0.2, 1.77)], 0.015, "ferro")

# ---------------------------------------------------------------- NAVI
def mat_scafo(name, LEN, ztop0, sheer, c_body, c_band, bandw=0.16, c_keel=(0.05, 0.12, 0.13)):
    m, nt, out = node_mat(name)
    geo = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Object"], sep.inputs[0])
    ux = nt.nodes.new("ShaderNodeMath"); ux.operation = "DIVIDE"; ux.inputs[1].default_value = LEN / 2
    nt.links.new(sep.outputs["X"], ux.inputs[0])
    sq = nt.nodes.new("ShaderNodeMath"); sq.operation = "MULTIPLY"; nt.links.new(ux.outputs[0], sq.inputs[0]); nt.links.new(ux.outputs[0], sq.inputs[1])
    sh = nt.nodes.new("ShaderNodeMath"); sh.operation = "MULTIPLY_ADD"; sh.inputs[1].default_value = sheer; sh.inputs[2].default_value = ztop0
    nt.links.new(sq.outputs[0], sh.inputs[0])
    rel = nt.nodes.new("ShaderNodeMath"); rel.operation = "SUBTRACT"
    nt.links.new(sep.outputs["Z"], rel.inputs[0]); nt.links.new(sh.outputs[0], rel.inputs[1])
    band = nt.nodes.new("ShaderNodeMath"); band.operation = "GREATER_THAN"; band.inputs[1].default_value = -bandw
    nt.links.new(rel.outputs[0], band.inputs[0])
    wl = nt.nodes.new("ShaderNodeMath"); wl.operation = "LESS_THAN"; wl.inputs[1].default_value = 0.06
    nt.links.new(sep.outputs["Z"], wl.inputs[0])
    c1 = nt.nodes.new("ShaderNodeMix"); c1.data_type = "RGBA"
    nt.links.new(band.outputs[0], c1.inputs[0]); c1.inputs[6].default_value = (*c_body, 1); c1.inputs[7].default_value = (*c_band, 1)
    c2 = nt.nodes.new("ShaderNodeMix"); c2.data_type = "RGBA"
    nt.links.new(wl.outputs[0], c2.inputs[0]); nt.links.new(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (*c_keel, 1)
    b = principled(nt, (0.8, 0.8, 0.8), 0.4, 0.5)
    nt.links.new(c2.outputs[2], b.inputs["Base Color"])
    nt.links.new(b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def scafo(name, LEN, BEAM, ztop0, sheer, depth, mat, inner="legno", deck=None, transom=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    NS, NP = 26, 12
    rings = []
    for i in range(NS + 1):
        u = -1 + 2 * i / NS
        uu = abs(u) if u > 0 else abs(u) * (1 - transom)
        half = BEAM / 2 * max(0.015, (1 - uu ** 2.1)) ** 0.62
        zt = ztop0 + sheer * u * u
        zb = -depth * (1 - u * u) ** 0.8 + 0.02
        ring = []
        for k in range(NP + 1):
            ph = math.pi * k / NP
            ring.append(bm.verts.new((u * LEN / 2, half * math.cos(ph), zt - (zt - zb) * (math.sin(ph) ** 0.55))))
        rings.append(ring)
    for i in range(NS):
        for k in range(NP):
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k + 1], rings[i][k + 1]))
    bm.to_mesh(me); bm.free()
    h = bpy.data.objects.new(name, me); scene.collection.objects.link(h)
    for p in me.polygons:
        p.use_smooth = True
    put(h, None)
    h.data.materials.append(MATS[mat]); h.data.materials.append(MATS[inner])
    md = h.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.05 * max(1, LEN / 5); md.material_offset = 1; md.offset = -1
    md2 = h.modifiers.new("sub", "SUBSURF"); md2.levels = 1; md2.render_levels = 2
    if deck is not None:
        dm = bpy.data.meshes.new("ponte"); bm = bmesh.new()
        left, right = [], []
        for i in range(1, NS):
            u = -1 + 2 * i / NS
            uu = abs(u) if u > 0 else abs(u) * (1 - transom)
            half = BEAM / 2 * max(0.015, (1 - uu ** 2.1)) ** 0.62 - 0.04
            z = ztop0 + sheer * u * u - deck
            left.append(bm.verts.new((u * LEN / 2, -half, z))); right.append(bm.verts.new((u * LEN / 2, half, z)))
        for i in range(len(left) - 1):
            bm.faces.new((left[i], left[i + 1], right[i + 1], right[i]))
        bm.to_mesh(dm); bm.free()
        d = bpy.data.objects.new("ponte", dm); scene.collection.objects.link(d); put(d, "legno_chiaro")
        d.modifiers.new("sol", "SOLIDIFY").thickness = 0.04
    return h

def half_w(LEN, BEAM, x, transom=0.0):
    u = x / (LEN / 2)
    uu = abs(u) if u > 0 else abs(u) * (1 - transom)
    return BEAM / 2 * max(0.015, (1 - min(1, uu) ** 2.1)) ** 0.62

def vela_quadra(x, z0, z1, w0, w1, bulge=0.25):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=1)
    o = bpy.context.active_object
    for v in o.data.vertices:
        s, t = v.co.x + 0.5, v.co.y + 0.5
        w = w0 + (w1 - w0) * t
        v.co = Vector((bulge * math.sin(s * math.pi) * (0.4 + 0.6 * math.sin(t * math.pi)), (s - 0.5) * w, z0 + (z1 - z0) * t))
    o.location = (x, 0, 0); put(o, "vela")
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.015
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=w1 + 0.3, location=(x, 0, z1 + 0.03))
    p = bpy.context.active_object; p.rotation_euler = (math.radians(90), 0, 0); put(p, "legno_scuro")
    return o

def vela_aurica(xm, z0, z1, L0, L1, peak=0.5, bulge=0.15, jib=False, xt=None):
    # vela di taglio: quadrilatero (o triangolo se jib) nel piano XZ, poppa verso -X dall'albero
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=1)
    o = bpy.context.active_object
    for v in o.data.vertices:
        s, t = v.co.x + 0.5, v.co.y + 0.5
        if jib:
            # triangolo: base da xm a xt a z0, vertice in alto all'albero
            xa = xm + (xt - xm) * s * (1 - t)
            z = z0 + (z1 - z0) * t * (1 - 0.0 * s)
            v.co = Vector((xa, bulge * math.sin(s * math.pi) * math.sin(max(0.0001, 1 - t) * math.pi / 2), z))
        else:
            xa = xm - (L0 + (L1 - L0) * t) * s
            z = z0 + (z1 - z0) * t + peak * s * t
            v.co = Vector((xa, bulge * math.sin(s * math.pi) * math.sin(t * math.pi * 0.9 + 0.1), z))
    put(o, "vela"); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.015
    bpy.ops.object.shade_smooth()
    return o

def ruota_attorno(objs, px, ang):
    bpy.ops.object.empty_add(location=(px, 0, 0)); e = bpy.context.active_object; put(e)
    for o in objs:
        o.parent = e; o.matrix_parent_inverse = Matrix.Translation((px, 0, 0)).inverted()
    e.rotation_euler = (0, 0, math.radians(ang))
    return e

def nuovi(prima):
    return [o for o in coll(CUR[0]).objects if o.name not in prima]

def albero(x, z0, z1, r=0.06):
    cyl(x, 0, z0, z1, r, "legno_scuro", 12, r * 0.6, "albero")

def bandierina(x, z, size=0.5, mat="oro"):
    me = bpy.data.meshes.new("fiamma"); bm = bmesh.new()
    a = bm.verts.new((x, 0, z)); b_ = bm.verts.new((x, 0, z - size * 0.3)); c = bm.verts.new((x - size, 0.05, z - size * 0.15))
    bm.faces.new((a, b_, c)); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("fiamma", me); scene.collection.objects.link(o); put(o, mat)
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.01

def finestrella(x, y, z, side=1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=0.04, location=(x, y, z))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0); put(o, "vetro_caldo")

def mare_buco(s):
    bpy.ops.mesh.primitive_plane_add(size=s, location=(0, 0, 0.0)); put(bpy.context.active_object, "buco")

def nave_root(name, rotz=80):
    objs = list(coll(name).objects)
    bpy.ops.object.empty_add(location=(0, 0, 0)); root = bpy.context.active_object; put(root)
    for ob in objs:
        if ob.name.startswith("Plane") and ob.data and ob.data.materials and ob.data.materials[0].name == "buco":
            continue
        if ob.parent is None:
            ob.parent = root
    root.rotation_euler = (0, 0.0, math.radians(rotz))

def n_gozzo():
    LEN, BEAM = 3.4, 1.3
    mat_scafo("sc_gozzo", LEN, 0.42, 0.24, (0.86, 0.82, 0.72), (0.05, 0.18, 0.42))
    scafo("gozzo", LEN, BEAM, 0.42, 0.24, 0.3, "sc_gozzo")
    box(-1.3, -0.4, 0.0, 1.3, 0.4, 0.05, "legno", 0.01, "pagliolo")
    for xx in (-0.7, 0.15, 0.85):
        hw = half_w(LEN, BEAM, xx) - 0.05
        box(xx - 0.11, -hw, 0.3, xx + 0.11, hw, 0.36, "legno", 0.01, "banco")
    for sgn in (-1, 1):
        box(sgn * (LEN / 2) - 0.06, -0.035, 0.55, sgn * (LEN / 2) + 0.1, 0.035, 0.9, "legno_scuro", 0.01, "dritto")
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=2.1, location=(0.15, sgn * 0.38, 0.42))
        rm = bpy.context.active_object; rm.rotation_euler = (0, math.radians(86), sgn * 0.12); put(rm, "legno")
    bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.04, location=(-1.05, 0, 0.1)); put(bpy.context.active_object, "corda")
    nave_root("gozzo", 80)
    mare_buco(10)

def n_vela():
    LEN, BEAM = 4.4, 1.55
    mat_scafo("sc_vela", LEN, 0.48, 0.28, (0.92, 0.88, 0.78), (0.75, 0.45, 0.08))
    scafo("vela", LEN, BEAM, 0.48, 0.28, 0.34, "sc_vela")
    box(-1.7, -0.5, 0.0, 1.7, 0.5, 0.05, "legno", 0.01, "pagliolo")
    for xx in (-0.9, 0.2, 1.1):
        hw = half_w(LEN, BEAM, xx) - 0.05
        box(xx - 0.12, -hw, 0.36, xx + 0.12, hw, 0.42, "legno", 0.01, "banco")
    for sgn in (-1, 1):
        box(sgn * (LEN / 2) - 0.06, -0.04, 0.6, sgn * (LEN / 2) + 0.12, 0.04, 1.05, "legno_scuro", 0.01, "dritto")
    albero(0.9, 0.0, 3.2, 0.055)
    prima = set(o.name for o in coll(CUR[0]).objects)
    # vela latina: antenna inclinata e vela triangolare
    a0 = Vector((2.3, 0, 0.75)); a1 = Vector((-1.5, 0, 4.1))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=(a1 - a0).length, location=(a0 + a1) / 2)
    o = bpy.context.active_object; o.rotation_euler = (a1 - a0).to_track_quat("Z", "Y").to_euler(); put(o, "legno_scuro")
    me = bpy.data.meshes.new("latina"); bm = bmesh.new()
    N = 8
    grid = []
    for i in range(N + 1):
        row = []
        for j in range(N + 1 - i):
            s = j / N; t = i / N
            p = a0.lerp(a1, s + t * 0.0) if i == 0 else None
            # punto: interpolazione baricentrica tra a0, a1, scotta (piede di poppa)
            P0, P1, P2 = a0, a1, Vector((-1.6, 0, 0.75))
            w2 = t; w1 = s; w0 = 1 - s - t
            pt = P0 * w0 + P1 * w1 + P2 * w2
            pt.y += 0.35 * w0 * w1 * w2 * 9
            row.append(bm.verts.new(pt))
        grid.append(row)
    for i in range(N):
        for j in range(N - i):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j]))
            if j + 1 < len(grid[i + 1]):
                bm.faces.new((grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bm.to_mesh(me); bm.free()
    vo = bpy.data.objects.new("latina", me); scene.collection.objects.link(vo); put(vo, "vela")
    for p in me.polygons:
        p.use_smooth = True
    vo.modifiers.new("sol", "SOLIDIFY").thickness = 0.015
    ruota_attorno(nuovi(prima), 0.9, 40)
    bandierina(0.9, 3.35, 0.45)
    nave_root("vela", 75)
    mare_buco(14)

def n_peschereccio():
    LEN, BEAM = 6.0, 2.2
    mat_scafo("sc_pesch", LEN, 0.85, 0.35, (0.10, 0.30, 0.55), (0.92, 0.88, 0.78), 0.22)
    scafo("peschereccio", LEN, BEAM, 0.85, 0.35, 0.55, "sc_pesch", "legno", deck=0.2, transom=0.25)
    # cabina con oblò e luce calda
    box(-0.4, -0.7, 0.65, 0.9, 0.7, 1.75, "bianco_nave", 0.04, "cabina")
    box(-0.5, -0.8, 1.75, 1.0, 0.8, 1.85, "fascia_blu", 0.03, "tetto_cabina")
    for yy in (-0.71, 0.71):
        for xx in (-0.05, 0.5):
            box(xx - 0.14, yy - 0.03, 1.2, xx + 0.14, yy + 0.03, 1.48, "vetro_caldo", 0.01, "vetro")
    box(0.89, -0.45, 1.2, 0.93, 0.45, 1.5, "vetro_caldo", 0.01, "vetro_f")
    # albero, picco di carico e reti
    albero(1.6, 0.6, 3.6, 0.06)
    curva([(1.6, 0, 3.4), (2.9, 0, 1.3)], 0.012, "corda")
    curva([(1.6, 0, 3.4), (-2.6, 0, 1.2)], 0.012, "corda")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=2.6, location=(-1.6, 0, 2.0))
    o = bpy.context.active_object; o.rotation_euler = (0, math.radians(-55), 0); put(o, "legno_scuro")
    rete_drappo(-1.9, 0.0, 2.6, 0.05, 1.4, math.radians(90), 0.25)
    for k in range(3):
        blob(-2.0 + k * 0.45, 0.35 * (1 if k % 2 else -1), 0.75, 0.32, 0.3, 0.14, "rete", 0.08, 4, 3, "rete_mucchio")
    # tamburo del verricello, cassette, salvagente
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.7, location=(-0.9, 0, 0.9))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0); put(o, "ruggine")
    for k in range(3):
        box(1.3 + k * 0.0, -0.55 + k * 0.38, 0.65, 1.65, -0.25 + k * 0.38, 0.88, "legno_chiaro", 0.01, "cassa")
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.05, location=(0.25, 0.73, 1.2))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0); put(o, "latte")
    lume(1.6, 0, 3.0, 12, 0.07)
    bandierina(1.6, 3.6, 0.5)
    nave_root("peschereccio", 75)
    mare_buco(20)

def n_goletta():
    LEN, BEAM = 8.0, 2.4
    mat_scafo("sc_gol", LEN, 0.95, 0.4, (0.12, 0.10, 0.14), (0.85, 0.62, 0.20), 0.14)
    scafo("goletta", LEN, BEAM, 0.95, 0.4, 0.75, "sc_gol", "legno", deck=0.22, transom=0.3)
    # bompresso
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.2, location=(LEN / 2 + 0.7, 0, 1.55))
    o = bpy.context.active_object; o.rotation_euler = (0, math.radians(78), 0); put(o, "legno_scuro")
    # tuga e boccaporto
    box(-2.6, -0.6, 0.7, -1.2, 0.6, 1.15, "legno", 0.03, "tuga")
    for xx in (-2.3, -1.9, -1.5):
        finestrella(xx, 0.61, 0.95)
    box(0.3, -0.45, 0.7, 1.0, 0.45, 1.0, "legno", 0.02, "boccaporto")
    # due alberi con vele auriche + fiocco
    albero(1.5, 0.7, 6.4, 0.08); albero(-1.0, 0.7, 7.0, 0.085)
    ruota_attorno([vela_aurica(1.4, 1.5, 5.4, 2.0, 1.6, 0.6)], 1.4, 38)
    ruota_attorno([vela_aurica(-1.1, 1.5, 6.0, 2.6, 2.0, 0.7)], -1.1, 38)
    vela_aurica(1.5, 1.4, 6.0, 0, 0, jib=True, xt=4.9)
    for x, z in ((1.5, 6.4), (-1.0, 7.0)):
        bandierina(x, z, 0.7)
    curva([(-1.0, 0, 6.9), (-3.95, 0, 1.6)], 0.014, "corda")
    curva([(-1.0, 0, 6.9), (1.5, 0, 6.3)], 0.012, "corda")
    for s in (-1, 1):
        curva([(1.5, 0, 6.0), (1.5, s * 1.05, 1.25)], 0.01, "corda")
        curva([(-1.0, 0, 6.6), (-1.0, s * 1.1, 1.2)], 0.01, "corda")
    lume(-3.6, 0, 1.6, 14, 0.08)
    nave_root("goletta", 72)
    mare_buco(26)

def n_veliero():
    LEN, BEAM = 10.5, 3.0
    mat_scafo("sc_vel", LEN, 1.25, 0.55, (0.20, 0.10, 0.06), (0.85, 0.62, 0.20), 0.2)
    scafo("veliero", LEN, BEAM, 1.25, 0.55, 0.95, "sc_vel", "legno", deck=0.25, transom=0.35)
    # fila di portelli dorati sul fianco e cassero di poppa con finestre calde
    for s in (-1, 1):
        for k in range(7):
            x = -3.2 + k * 0.95
            hw = half_w(LEN, BEAM, x, 0.35)
            box(x - 0.13, s * hw - 0.05, 0.62, x + 0.13, s * hw + 0.05, 0.84, "vetro_caldo", 0.01, "portello")
    box(-5.0, -1.0, 1.0, -3.4, 1.0, 2.2, "legno", 0.04, "cassero")
    box(-5.1, -1.1, 2.2, -3.3, 1.1, 2.3, "oro", 0.02, "cornice_cassero")
    for yy in (-0.6, 0.0, 0.6):
        box(-5.05, yy - 0.15, 1.45, -4.98, yy + 0.15, 1.9, "vetro_caldo", 0.01, "finestra_poppa")
    for yy in (-0.7, 0.7):
        lume(-5.0, yy, 2.55, 14, 0.09)
    # bompresso e polena dorata
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=3.0, location=(LEN / 2 + 1.0, 0, 2.15))
    o = bpy.context.active_object; o.rotation_euler = (0, math.radians(72), 0); put(o, "legno_scuro")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(LEN / 2 + 0.05, 0, 1.6)); put(bpy.context.active_object, "oro")
    # tre alberi con vele quadre
    masts = [(2.6, 9.6), (-0.4, 10.6), (-3.0, 8.4)]
    for (x, top) in masts:
        albero(x, 1.0, top, 0.1)
        cyl(x, 0, top * 0.62, top * 0.62 + 0.1, 0.35, "legno_scuro", 12, None, "coffa")
    for (x, top), sc in zip(masts, (0.9, 1.0, 0.8)):
        b0 = 2.4
        h = (top - b0 - 0.6) / 3
        for k in range(3):
            z0 = b0 + k * h + 0.1
            w1 = (3.0 - k * 0.55) * sc; w0 = w1 * 0.92
            vela_quadra(x, z0, z0 + h - 0.15, w1, w0 if False else w1 - 0.25, 0.28)
        bandierina(x, top + 0.05, 0.9, "oro" if x != -0.4 else "viola")
    vela_aurica(2.7, 2.2, 7.6, 0, 0, jib=True, xt=7.2)
    # sartiame
    for (x, top) in masts:
        for s in (-1, 1):
            hw = half_w(LEN, BEAM, x, 0.35)
            curva([(x, 0, top * 0.62), (x - 0.4, s * hw, 1.45)], 0.012, "corda")
    curva([(2.6, 0, 9.4), (7.4, 0, 2.7)], 0.014, "corda")
    curva([(-0.4, 0, 10.3), (2.6, 0, 9.2)], 0.012, "corda")
    curva([(-3.0, 0, 8.2), (-0.4, 0, 10.0)], 0.012, "corda")
    curva([(-3.0, 0, 8.2), (-5.0, 0, 2.3)], 0.012, "corda")
    nave_root("veliero", 70)
    mare_buco(34)

# ---------------------------------------------------------------- PERSONAGGI (pedine, senza volto)
def pedina_base(col="viola"):
    cyl(0, 0, 0, 0.08, 0.42, col, 40, 0.4, "base")
    cyl(0, 0, 0.08, 0.1, 0.36, "oro", 40, None, "anello")

def corpo(mat, r0=0.27, r1=0.15, h=0.78, z0=0.1):
    cyl(0, 0, z0, z0 + h, r0, mat, 32, r1, "corpo")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r1 + 0.02, location=(0, 0, z0 + h)); o = bpy.context.active_object
    o.scale = (1, 1, 0.55); bpy.ops.object.shade_smooth(); put(o, mat)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, location=(0, 0, z0 + h + 0.2)); bpy.ops.object.shade_smooth()
    put(bpy.context.active_object, "pelle")
    return z0 + h + 0.2

def c_pescatore():
    pedina_base()
    zt = corpo("giallo_cerata")
    # cappello da pioggia
    cyl(0, 0, zt + 0.06, zt + 0.2, 0.19, "giallo_cerata", 24, 0.13, "cappello")
    cyl(0.03, 0, zt + 0.04, zt + 0.08, 0.3, "giallo_cerata", 24, 0.26, "tesa")
    # canna da pesca e cesto
    bpy.ops.mesh.primitive_cylinder_add(radius=0.015, depth=1.5, location=(0.25, 0.15, 1.05))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(-25), math.radians(20), 0); put(o, "legno_scuro")
    curva([(0.38, -0.15, 1.7), (0.45, -0.25, 0.9)], 0.006, "corda")
    cyl(-0.3, 0.12, 0.1, 0.32, 0.13, "legno_chiaro", 16, 0.16, "cesto")

def c_capitano():
    pedina_base()
    zt = corpo("blu_notte")
    # bottoni d'oro e berretto con visiera
    for k in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.025, location=(0.2 - k * 0.025, 0.2 - k * 0.025, 0.45 + k * 0.15)); put(bpy.context.active_object, "oro")
    cyl(0, 0, zt + 0.08, zt + 0.22, 0.17, "blu_notte", 24, 0.19, "berretto")
    cyl(0, 0, zt + 0.22, zt + 0.25, 0.2, "latte", 24, None, "cielo_berretto")
    cyl(0, 0, zt + 0.08, zt + 0.12, 0.175, "oro", 24, None, "fascia_oro")
    box(0.08, 0.08, zt + 0.07, 0.25, 0.25, zt + 0.1, "blu_notte", 0.01, "visiera")
    # cannocchiale
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.4, location=(-0.24, 0.1, 0.6))
    o = bpy.context.active_object; o.rotation_euler = (0, math.radians(35), 0); put(o, "bronzo")

def c_mercante():
    pedina_base()
    zt = corpo("verde_bottega", 0.3, 0.16)
    # grembiule e cesta di frutta, cappello di paglia
    me = bpy.data.meshes.new("grembiule"); bm = bmesh.new()
    vs = [bm.verts.new(p) for p in [(0.2, 0.06, 0.15), (0.06, 0.2, 0.15), (0.07, 0.15, 0.65), (0.15, 0.07, 0.65)]]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    g = bpy.data.objects.new("grembiule", me); scene.collection.objects.link(g); put(g, "grembiule")
    g.location = (0.09, 0.09, 0); g.modifiers.new("sol", "SOLIDIFY").thickness = 0.02
    cyl(0, 0, zt + 0.08, zt + 0.2, 0.15, "limoni", 24, 0.12, "paglia")
    cyl(0, 0, zt + 0.06, zt + 0.09, 0.27, "limoni", 24, None, "tesa")
    cyl(-0.28, -0.05, 0.1, 0.3, 0.14, "legno_chiaro", 16, 0.17, "cesta")
    for k in range(4):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(-0.28 + 0.06 * math.cos(k * 1.6), -0.05 + 0.06 * math.sin(k * 1.6), 0.33)); put(bpy.context.active_object, "arance" if k % 2 else "limoni")

def c_guardiano():
    pedina_base()
    zt = corpo("rosso_mattone", 0.28, 0.16)
    # mantellina, elmo morione color bronzo, lanterna
    cyl(0, 0, 0.55, 0.85, 0.3, "blu_notte", 24, 0.18, "mantella")
    cyl(0, 0, zt + 0.06, zt + 0.22, 0.17, "bronzo", 24, 0.06, "elmo")
    cyl(0, 0, zt + 0.06, zt + 0.09, 0.26, "bronzo", 24, None, "tesa_elmo")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=1.3, location=(-0.27, 0.05, 0.78)); put(bpy.context.active_object, "legno_scuro")
    lume(0.3, 0.1, 0.45, 6, 0.07)
    box(0.24, 0.04, 0.36, 0.36, 0.16, 0.38, "ferro", 0.0, "base_lume")

# ---------------------------------------------------------------- ICONE
def i_stelle():
    me = bpy.data.meshes.new("stella"); bm = bmesh.new()
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = 1.0 if k % 2 == 0 else 0.45
        pts.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0)))
    c = bm.verts.new((0, 0, 0.32)); c2 = bm.verts.new((0, 0, -0.18))
    for k in range(10):
        bm.faces.new((pts[k], pts[(k + 1) % 10], c))
        bm.faces.new((pts[(k + 1) % 10], pts[k], c2))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("stella", me); scene.collection.objects.link(o); put(o, "stella_oro")
    md = o.modifiers.new("bv", "BEVEL"); md.width = 0.04; md.segments = 3
    o.rotation_euler = (CAM_ROT.to_matrix() @ Matrix.Rotation(math.radians(-12), 3, "Z")).to_euler()

def i_legno():
    random.seed(3)
    for (x, z) in [(-0.4, 0.3), (0.0, 0.3), (0.4, 0.3), (-0.2, 0.64), (0.2, 0.64)]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=1.5, vertices=24, location=(x, 0, z))
        o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, random.uniform(-0.05, 0.05)); put(o, "legno")
        bpy.ops.object.shade_smooth()
        for s in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.185, depth=0.02, vertices=24, location=(x, s * 0.755, z))
            o2 = bpy.context.active_object; o2.rotation_euler = (math.radians(90), 0, 0); put(o2, "legno_chiaro")
    # rotazione per far vedere le sezioni
    objs = list(coll(CUR[0]).objects)
    bpy.ops.object.empty_add(location=(0, 0, 0)); root = bpy.context.active_object; put(root)
    for ob in objs:
        ob.parent = root
    root.rotation_euler = (0, 0, math.radians(20))

def i_pesce():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=16, location=(0, 0, 0.5))
    o = bpy.context.active_object; o.scale = (0.85, 0.22, 0.42); bpy.ops.object.shade_smooth(); put(o, "pesce_argento")
    me = bpy.data.meshes.new("coda"); bm = bmesh.new()
    a = bm.verts.new((-0.7, 0, 0.5)); b_ = bm.verts.new((-1.2, 0, 0.9)); c = bm.verts.new((-1.05, 0, 0.5)); d = bm.verts.new((-1.2, 0, 0.1))
    bm.faces.new((a, b_, c)); bm.faces.new((a, c, d)); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("coda", me); scene.collection.objects.link(t); put(t, "fascia_blu")
    t.modifiers.new("sol", "SOLIDIFY").thickness = 0.05
    me = bpy.data.meshes.new("pinna"); bm = bmesh.new()
    a = bm.verts.new((0.25, 0, 0.88)); b_ = bm.verts.new((-0.35, 0, 0.88)); c = bm.verts.new((-0.25, 0, 1.12))
    bm.faces.new((a, b_, c)); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("pinna", me); scene.collection.objects.link(t); put(t, "fascia_blu")
    t.modifiers.new("sol", "SOLIDIFY").thickness = 0.04
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(0.55, s * 0.17, 0.6)); put(bpy.context.active_object, "blu_notte")
    # fascia blu sul dorso
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=16, location=(0, 0, 0.62))
    o = bpy.context.active_object; o.scale = (0.8, 0.205, 0.3); bpy.ops.object.shade_smooth(); put(o, "fascia_blu")
    objs = list(coll(CUR[0]).objects)
    bpy.ops.object.empty_add(location=(0, 0, 0)); root = bpy.context.active_object; put(root)
    for ob in objs:
        ob.parent = root
    root.rotation_euler = (CAM_ROT.to_matrix() @ Matrix.Rotation(math.radians(-90), 3, "X") @ Matrix.Rotation(math.radians(12), 3, "Y")).to_euler()

# ---------------------------------------------------------------- elenco
PEZZI = [
    ("mercato", p_mercato, 64), ("pesca", p_pesca, 64), ("cantiere", p_cantiere, 64), ("caserma", p_caserma, 64),
    ("mura", p_mura, 64), ("piazza", p_piazza, 64), ("chiesetta", p_chiesetta, 64),
    ("gozzo", n_gozzo, 64), ("vela", n_vela, 64), ("peschereccio", n_peschereccio, 64), ("goletta", n_goletta, 64), ("veliero", n_veliero, 64),
    ("pescatore", c_pescatore, 128), ("capitano", c_capitano, 128), ("mercante", c_mercante, 128), ("guardiano", c_guardiano, 128),
    ("stelle", i_stelle, 0), ("legno", i_legno, 0), ("pesce", i_pesce, 0),
]
ICON_PX = 256
sel = [p for p in PEZZI if "all" in WANT or p[0] in WANT]
for name, fn, ppu in sel:
    CUR[0] = name
    random.seed(hash(name) % 1000)
    fn()

# ---------------------------------------------------------------- render
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.device = "GPU"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for dv in prefs.devices:
    dv.use = (dv.type == "METAL")
cy.samples = SAMP
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transparent_max_bounces = 8
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.blur_glossy = 1.0
scene.render.film_transparent = True
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "8"
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.view_settings.exposure = 0.35

R = CAM_ROT.to_matrix()
loc0 = -fwd * 80
os.makedirs(OUTD, exist_ok=True)
dg = bpy.context.evaluated_depsgraph_get()

def bounds(cname):
    dg.update()
    xs, ys = [], []
    Rt = R.transposed()
    for o in coll(cname).all_objects:
        if o.type not in ("MESH", "CURVE"):
            continue
        if o.data.materials and o.data.materials[0] and o.data.materials[0].name == "buco":
            continue
        oe = o.evaluated_get(dg)
        try:
            me = oe.to_mesh()
        except Exception:
            continue
        mw = oe.matrix_world
        for v in me.vertices:
            p = Rt @ (mw @ v.co - loc0)
            xs.append(p.x); ys.append(p.y)
        oe.to_mesh_clear()
    return min(xs), max(xs), min(ys), max(ys)

for name, fn, ppu in sel:
    for cn, c in COLL.items():
        c.hide_render = (cn != name)
    x0, x1, y0, y1 = bounds(name)
    m = 0.06 * max(x1 - x0, y1 - y0)
    x0 -= m; x1 += m; y0 -= m; y1 += m
    w, h = x1 - x0, y1 - y0
    if ppu == 0:
        s = max(w, h); cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
        x0, x1, y0, y1 = cxm - s / 2, cxm + s / 2, cym - s / 2, cym + s / 2
        w = h = s
        ppu = ICON_PX / s
    cam.data.ortho_scale = h
    cam.location = loc0 + R @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    scene.render.resolution_x = max(8, int(round(w * ppu)))
    scene.render.resolution_y = max(8, int(round(h * ppu)))
    scene.render.filepath = os.path.join(OUTD, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("FATTO", name, scene.render.resolution_x, scene.render.resolution_y)
