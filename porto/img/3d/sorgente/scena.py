#!/usr/bin/env python
# Sfidora - Il tuo porto: scena 3D procedurale (nessun asset esterno).
# uso: blender -b -P scena.py -- <res_percent> <samples> <outdir> <shots,separati,da,virgola>
import bpy, bmesh, math, random, sys
from mathutils import Vector, Euler, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RES = int(argv[0]) if len(argv) > 0 else 40
SAMPLES = int(argv[1]) if len(argv) > 1 else 24
OUT = argv[2] if len(argv) > 2 else "/tmp/porto"
SHOTS = argv[3].split(",") if len(argv) > 3 else ["finito"]

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- materiali
def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out

def principled(nt, color, rough=0.8, spec=0.3):
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except Exception:
        pass
    return b

def link(nt, a, b):
    nt.links.new(a, b)

def noise_color(nt, c1, c2, scale=4.0, detail=4.0, coord="Object"):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    link(nt, tc.outputs[coord], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*c2, 1)
    link(nt, nz.outputs["Fac"], ramp.inputs["Fac"])
    return ramp, nz, tc

def bump(nt, height_socket, strength=0.3, dist=0.05):
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = dist
    link(nt, height_socket, bp.inputs["Height"])
    return bp

MATS = {}

def mat_plaster(name, col):
    m, nt, out = node_mat(name)
    c2 = tuple(min(1, x * 1.12) for x in col)
    c1 = tuple(x * 0.82 for x in col)
    ramp, nz, tc = noise_color(nt, c1, c2, scale=1.6, detail=6)
    b = principled(nt, col, 0.92, 0.2)
    link(nt, ramp.outputs["Color"], b.inputs["Base Color"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 40
    link(nt, tc.outputs["Object"], nz2.inputs["Vector"])
    bp = bump(nt, nz2.outputs["Fac"], 0.15, 0.02)
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    link(nt, b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def mat_simple(name, col, rough=0.7, metal=0.0, emis=None, estr=0.0):
    m, nt, out = node_mat(name)
    b = principled(nt, col, rough)
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1)
        b.inputs["Emission Strength"].default_value = estr
    link(nt, b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def mat_stone(name, c1, c2, mortar, scale=1.2, rough=0.85):
    m, nt, out = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = scale
    br.inputs["Color1"].default_value = (*c1, 1)
    br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    br.inputs["Mortar Size"].default_value = 0.025
    br.inputs["Mortar Smooth"].default_value = 0.4
    br.inputs["Brick Width"].default_value = 0.9
    br.inputs["Row Height"].default_value = 0.4
    br.offset = 0.5
    link(nt, tc.outputs["Object"], br.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 8
    link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.35
    link(nt, br.outputs["Color"], mix.inputs[6])
    link(nt, nz.outputs["Color"], mix.inputs[7])
    b = principled(nt, c1, rough, 0.2)
    link(nt, mix.outputs[2], b.inputs["Base Color"])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.3
    link(nt, nz.outputs["Fac"], mul.inputs[0])
    link(nt, br.outputs["Fac"], add.inputs[0]); link(nt, mul.outputs[0], add.inputs[1])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    link(nt, add.outputs[0], inv.inputs[1])
    bp = bump(nt, inv.outputs[0], 0.6, 0.04)
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    link(nt, b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def mat_rock(name):
    m, nt, out = node_mat(name)
    ramp, nz, tc = noise_color(nt, (0.17, 0.17, 0.19), (0.46, 0.45, 0.45), scale=1.5, detail=8)
    b = principled(nt, (0.4, 0.36, 0.32), 0.9, 0.2)
    # muschio scuro in basso (zona bagnata)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    link(nt, geo.outputs["Position"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.1; mr.inputs["From Max"].default_value = 0.35
    link(nt, sep.outputs["Z"], mr.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    link(nt, mr.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = (0.08, 0.09, 0.07, 1)
    link(nt, ramp.outputs["Color"], mix.inputs[7])
    link(nt, mix.outputs[2], b.inputs["Base Color"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 3
    link(nt, tc.outputs["Object"], vor.inputs["Vector"])
    bp = bump(nt, vor.outputs["Distance"], 0.5, 0.1)
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    link(nt, b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def mat_wood(name, c1, c2, scale=3.0):
    m, nt, out = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = scale
    wv.inputs["Distortion"].default_value = 6
    wv.inputs["Detail"].default_value = 3
    link(nt, tc.outputs["Object"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].color = (*c2, 1)
    link(nt, wv.outputs["Fac"], ramp.inputs["Fac"])
    b = principled(nt, c1, 0.6, 0.3)
    link(nt, ramp.outputs["Color"], b.inputs["Base Color"])
    bp = bump(nt, wv.outputs["Fac"], 0.2, 0.01)
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    link(nt, b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def mat_roof(name, col, axis="X"):
    # coppi: onde lungo l'asse locale X (ogni coppo ~0.22)
    m, nt, out = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"; wv.bands_direction = axis
    wv.inputs["Scale"].default_value = 4.5
    wv.inputs["Distortion"].default_value = 0.4
    link(nt, tc.outputs["Object"], wv.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 6
    link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (col[0] * 0.55, col[1] * 0.55, col[2] * 0.6, 1)
    ramp.color_ramp.elements[1].color = (min(1, col[0] * 1.15), col[1] * 1.1, col[2] * 1.0, 1)
    link(nt, nz.outputs["Fac"], ramp.inputs["Fac"])
    b = principled(nt, col, 0.75, 0.3)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.45
    link(nt, ramp.outputs["Color"], mix.inputs[6])
    link(nt, wv.outputs["Color"], mix.inputs[7])
    link(nt, mix.outputs[2], b.inputs["Base Color"])
    bp = bump(nt, wv.outputs["Fac"], 0.9, 0.06)
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    link(nt, b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def mat_terrain(name):
    m, nt, out = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 8
    link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.10, 0.16, 0.05, 1)   # macchia mediterranea
    e[1].position = 0.65; e[1].color = (0.30, 0.30, 0.10, 1)   # erba secca dorata
    link(nt, nz.outputs["Fac"], ramp.inputs["Fac"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    link(nt, geo.outputs["Normal"], sep.inputs[0])
    st = nt.nodes.new("ShaderNodeMapRange")
    st.inputs["From Min"].default_value = 0.62; st.inputs["From Max"].default_value = 0.78
    link(nt, sep.outputs["Z"], st.inputs["Value"])
    rockc, nz2, _ = noise_color(nt, (0.30, 0.24, 0.17), (0.52, 0.42, 0.30), 2.0, 8)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    link(nt, st.outputs[0], mix.inputs[0])
    link(nt, rockc.outputs["Color"], mix.inputs[6])
    link(nt, ramp.outputs["Color"], mix.inputs[7])
    # bagnasciuga e spiaggetta sotto quota 0.25
    pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    link(nt, geo.outputs["Position"], pos.inputs[0])
    sh = nt.nodes.new("ShaderNodeMapRange")
    sh.inputs["From Min"].default_value = 0.05; sh.inputs["From Max"].default_value = 0.45
    link(nt, pos.outputs["Z"], sh.inputs["Value"])
    mix2 = nt.nodes.new("ShaderNodeMix"); mix2.data_type = "RGBA"
    link(nt, sh.outputs[0], mix2.inputs[0])
    mix2.inputs[6].default_value = (0.42, 0.36, 0.30, 1)
    link(nt, mix.outputs[2], mix2.inputs[7])
    b = principled(nt, (0.3, 0.3, 0.2), 0.95, 0.15)
    link(nt, mix2.outputs[2], b.inputs["Base Color"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 2.5
    link(nt, tc.outputs["Object"], vor.inputs["Vector"])
    bp = bump(nt, vor.outputs["Distance"], 0.35, 0.1)
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    link(nt, b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def mat_foliage(name, c1, c2):
    m, nt, out = node_mat(name)
    ramp, nz, tc = noise_color(nt, c1, c2, scale=3, detail=6)
    b = principled(nt, c1, 0.85, 0.2)
    link(nt, ramp.outputs["Color"], b.inputs["Base Color"])
    try:
        b.inputs["Subsurface Weight"].default_value = 0.0
    except Exception:
        pass
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 9
    link(nt, tc.outputs["Object"], vor.inputs["Vector"])
    bp = bump(nt, vor.outputs["Distance"], 0.8, 0.08)
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    # bordo dorato delle chiome (luce del tramonto sul contorno)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    link(nt, bp.outputs["Normal"], lw.inputs["Normal"])
    pw_ = nt.nodes.new("ShaderNodeMath"); pw_.operation = "POWER"; pw_.inputs[1].default_value = 3.0
    link(nt, lw.outputs["Facing"], pw_.inputs[0])
    em_ = nt.nodes.new("ShaderNodeEmission"); em_.inputs["Color"].default_value = (1.0, 0.68, 0.28, 1)
    st2 = nt.nodes.new("ShaderNodeMath"); st2.operation = "MULTIPLY"; st2.inputs[1].default_value = 0.9
    link(nt, pw_.outputs[0], st2.inputs[0]); link(nt, st2.outputs[0], em_.inputs["Strength"])
    ad_ = nt.nodes.new("ShaderNodeAddShader")
    link(nt, b.outputs[0], ad_.inputs[0]); link(nt, em_.outputs[0], ad_.inputs[1])
    link(nt, ad_.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

F_H = Vector((-0.70710678, -0.70710678, 0.0))   # "verso il fondo" (in alto sullo schermo)
R_H = Vector((-0.70710678, 0.70710678, 0.0))    # destra dello schermo
D_FAR = 11.9  # relativo al TARGET (orizzonte assoluto d=18.9)

def mat_water(name):
    m, nt, out = node_mat(name)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # onde: due rumori stirati
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 2.6, 1.0)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(45))
    link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.45; n1.inputs["Detail"].default_value = 6
    n1.inputs["Roughness"].default_value = 0.55
    link(nt, mp.outputs[0], n1.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 0.22; wv.inputs["Distortion"].default_value = 7
    wv.inputs["Detail"].default_value = 4
    link(nt, mp.outputs[0], wv.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    link(nt, n1.outputs["Fac"], add.inputs[0]); link(nt, wv.outputs["Fac"], add.inputs[1])
    bp = bump(nt, add.outputs[0], 0.12, 0.4)
    b = principled(nt, (0.02, 0.015, 0.07), 0.035, 0.7)
    b.inputs["IOR"].default_value = 1.33
    link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    # acqua bassa più chiara vicino alla riva (riva lungo y ~ 1.6)
    sepw = nt.nodes.new("ShaderNodeSeparateXYZ"); link(nt, geo.outputs["Position"], sepw.inputs[0])
    nzs = nt.nodes.new("ShaderNodeTexNoise"); nzs.inputs["Scale"].default_value = 0.6
    link(nt, tc.outputs["Object"], nzs.inputs["Vector"])
    ys = nt.nodes.new("ShaderNodeMath"); ys.operation = "MULTIPLY_ADD"; ys.inputs[1].default_value = 1.4
    link(nt, nzs.outputs["Fac"], ys.inputs[0]); link(nt, sepw.outputs["Y"], ys.inputs[2])
    shr = nt.nodes.new("ShaderNodeMapRange"); shr.inputs["From Min"].default_value = 2.2; shr.inputs["From Max"].default_value = 5.5
    shr.inputs["To Min"].default_value = 1.0; shr.inputs["To Max"].default_value = 0.0
    link(nt, ys.outputs[0], shr.inputs["Value"])
    shc = nt.nodes.new("ShaderNodeMix"); shc.data_type = "RGBA"
    link(nt, shr.outputs[0], shc.inputs[0])
    shc.inputs[6].default_value = (0.02, 0.015, 0.07, 1); shc.inputs[7].default_value = (0.03, 0.07, 0.10, 1)
    link(nt, shc.outputs[2], b.inputs["Base Color"])
    # foschia verso l'orizzonte
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = tuple(F_H)
    link(nt, geo.outputs["Position"], dot.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 8.5; mr.inputs["From Max"].default_value = 15.5
    link(nt, dot.outputs["Value"], mr.inputs["Value"])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.2
    link(nt, mr.outputs[0], pw.inputs[0])
    haze = nt.nodes.new("ShaderNodeEmission")
    hz_ramp = nt.nodes.new("ShaderNodeValToRGB")
    hz_ramp.color_ramp.elements[0].position = 0.0; hz_ramp.color_ramp.elements[0].color = (0.16, 0.08, 0.30, 1)
    hz_ramp.color_ramp.elements[1].position = 1.0; hz_ramp.color_ramp.elements[1].color = (0.95, 0.62, 0.42, 1)
    link(nt, pw.outputs[0], hz_ramp.inputs["Fac"])
    link(nt, hz_ramp.outputs["Color"], haze.inputs["Color"])
    haze.inputs["Strength"].default_value = 1.0
    pw2 = nt.nodes.new("ShaderNodeMath"); pw2.operation = "POWER"; pw2.inputs[1].default_value = 1.4
    link(nt, mr.outputs[0], pw2.inputs[0])
    ms = nt.nodes.new("ShaderNodeMixShader")
    link(nt, pw2.outputs[0], ms.inputs[0])
    link(nt, b.outputs[0], ms.inputs[1]); link(nt, haze.outputs[0], ms.inputs[2])
    # scia di luce del sole sull'acqua (colonna sotto il sole, a destra)
    dots = nt.nodes.new("ShaderNodeVectorMath"); dots.operation = "DOT_PRODUCT"
    dots.inputs[1].default_value = tuple(R_H)
    link(nt, geo.outputs["Position"], dots.inputs[0])
    sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = 5.5
    link(nt, dots.outputs["Value"], sub.inputs[0])
    ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; link(nt, sub.outputs[0], ab.inputs[0])
    ms_ = nt.nodes.new("ShaderNodeMapRange"); ms_.inputs["From Min"].default_value = 0.0; ms_.inputs["From Max"].default_value = 3.2
    ms_.inputs["To Min"].default_value = 1.0; ms_.inputs["To Max"].default_value = 0.0
    link(nt, ab.outputs[0], ms_.inputs["Value"])
    md_ = nt.nodes.new("ShaderNodeMapRange"); md_.inputs["From Min"].default_value = -14; md_.inputs["From Max"].default_value = 15.5
    md_.inputs["To Min"].default_value = 0.15; md_.inputs["To Max"].default_value = 1.0
    link(nt, dot.outputs["Value"], md_.inputs["Value"])
    mp2 = nt.nodes.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (3.0, 0.8, 1.0)
    mp2.inputs["Rotation"].default_value = (0, 0, math.radians(45))
    link(nt, tc.outputs["Object"], mp2.inputs["Vector"])
    gn = nt.nodes.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 2.2; gn.inputs["Detail"].default_value = 3
    link(nt, mp2.outputs[0], gn.inputs["Vector"])
    gt = nt.nodes.new("ShaderNodeMapRange"); gt.inputs["From Min"].default_value = 0.62; gt.inputs["From Max"].default_value = 0.72
    link(nt, gn.outputs["Fac"], gt.inputs["Value"])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; link(nt, ms_.outputs[0], m1.inputs[0]); link(nt, md_.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; link(nt, m1.outputs[0], m2.inputs[0]); link(nt, gt.outputs[0], m2.inputs[1])
    ge = nt.nodes.new("ShaderNodeEmission"); ge.inputs["Color"].default_value = (1.0, 0.78, 0.42, 1)
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = 1.4
    link(nt, m2.outputs[0], m3.inputs[0]); link(nt, m3.outputs[0], ge.inputs["Strength"])
    ad = nt.nodes.new("ShaderNodeAddShader")
    link(nt, ms.outputs[0], ad.inputs[0]); link(nt, ge.outputs[0], ad.inputs[1])
    link(nt, ad.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def mat_halo(name, col, strength):
    m, nt, out = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    link(nt, tc.outputs["Object"], gr.inputs["Vector"])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.4
    link(nt, gr.outputs["Fac"], pw.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.85
    link(nt, pw.outputs[0], mul.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1); em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    link(nt, mul.outputs[0], ms.inputs[0]); link(nt, tr.outputs[0], ms.inputs[1]); link(nt, em.outputs[0], ms.inputs[2])
    link(nt, ms.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

mat_water("acqua")
mat_terrain("terreno")
mat_rock("roccia")
mat_stone("pietra_molo", (0.66, 0.54, 0.40), (0.55, 0.45, 0.34), (0.30, 0.25, 0.20), 1.1)
mat_stone("lastricato", (0.70, 0.60, 0.48), (0.60, 0.50, 0.40), (0.36, 0.30, 0.25), 1.8)
mat_stone("pietra_grezza", (0.45, 0.41, 0.37), (0.36, 0.33, 0.30), (0.22, 0.2, 0.18), 1.6, 0.95)
mat_wood("legno", (0.30, 0.17, 0.08), (0.45, 0.28, 0.13), 3)
mat_wood("legno_scuro", (0.14, 0.08, 0.04), (0.24, 0.14, 0.07), 4)
mat_plaster("ocra", (0.88, 0.50, 0.14))
mat_plaster("rosa", (0.90, 0.46, 0.36))
mat_plaster("giallo", (0.96, 0.74, 0.24))
mat_plaster("latte", (0.92, 0.86, 0.74))
mat_plaster("bianco_faro", (0.93, 0.90, 0.84))
mat_roof("coppi", (0.78, 0.46, 0.28))
mat_roof("coppi2", (0.68, 0.40, 0.25), "Y")
mat_simple("persiana", (0.06, 0.24, 0.13), 0.55)
mat_simple("vetro_scuro", (0.02, 0.02, 0.04), 0.12)
m, nt, out = node_mat("tenda_righe")
_tc = nt.nodes.new("ShaderNodeTexCoord"); _wv = nt.nodes.new("ShaderNodeTexWave"); _wv.wave_type = "BANDS"; _wv.bands_direction = "X"
_wv.inputs["Scale"].default_value = 1.6; _wv.wave_profile = "SAW"
nt.links.new(_tc.outputs["Object"], _wv.inputs["Vector"])
_cr = nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.interpolation = "CONSTANT"
_cr.color_ramp.elements[0].color = (0.95, 0.62, 0.12, 1); _cr.color_ramp.elements[1].position = 0.5; _cr.color_ramp.elements[1].color = (0.95, 0.90, 0.80, 1)
nt.links.new(_wv.outputs["Fac"], _cr.inputs["Fac"])
_b = principled(nt, (0.9, 0.8, 0.6), 0.8, 0.2); nt.links.new(_cr.outputs["Color"], _b.inputs["Base Color"]); nt.links.new(_b.outputs[0], out.inputs[0])
MATS["tenda_righe"] = m
mat_simple("ruggine", (0.18, 0.09, 0.05), 0.8, 0.3)
mat_simple("tratteggio", (1.0, 0.95, 0.85), 0.5, 0, (1.0, 0.92, 0.75), 1.2)
mat_simple("vetro_caldo", (0.4, 0.28, 0.1), 0.3, 0, (1.0, 0.80, 0.36), 4.5)
mat_simple("ferro", (0.03, 0.03, 0.035), 0.45, 0.6)
mat_simple("rame", (0.12, 0.26, 0.22), 0.4, 0.5)
mat_simple("lanterna", (1, 0.8, 0.5), 0.3, 0, (1.0, 0.70, 0.35), 18)
mat_simple("lanterna_faro", (1, 0.85, 0.5), 0.3, 0, (1.0, 0.78, 0.42), 12)
mat_simple("scafo", (0.86, 0.82, 0.72), 0.45)
mat_simple("fascia_blu", (0.05, 0.16, 0.38), 0.4)
mat_simple("carena", (0.05, 0.12, 0.14), 0.6)
mat_simple("corda", (0.62, 0.52, 0.36), 0.9)
mat_simple("tela", (0.88, 0.80, 0.62), 0.9)
mat_simple("piume", (0.95, 0.94, 0.92), 0.7)
mat_simple("ali_grigie", (0.55, 0.57, 0.62), 0.7)
mat_simple("becco", (0.95, 0.70, 0.15), 0.5)
mat_simple("vaso", (0.55, 0.27, 0.15), 0.8)
mat_simple("fiori", (0.85, 0.25, 0.45), 0.7)
mat_simple("fiori2", (0.95, 0.85, 0.85), 0.7)
mat_foliage("chioma", (0.06, 0.12, 0.04), (0.20, 0.26, 0.09))
mat_foliage("cipresso", (0.03, 0.08, 0.03), (0.10, 0.16, 0.06))
mat_foliage("ulivo", (0.26, 0.30, 0.22), (0.50, 0.52, 0.42))
mat_halo("alone", (1.0, 0.68, 0.32), 3.0)
mat_halo("alone_faro", (1.0, 0.80, 0.45), 2.4)
m, nt, out = node_mat("foschia_lontana")
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.22, 0.11, 0.30, 1); em.inputs["Strength"].default_value = 1.0
link(nt, em.outputs[0], out.inputs[0]); MATS["foschia_lontana"] = m
m, nt, out = node_mat("foschia_media")
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.30, 0.17, 0.38, 1); em.inputs["Strength"].default_value = 1.0
link(nt, em.outputs[0], out.inputs[0]); MATS["foschia_media"] = m

# ---------------------------------------------------------------- collezioni
COLL = {}
def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
        COLL[name] = c
    return COLL[name]

CUR = ["base"]
def put(obj, mat=None):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll(CUR[0]).objects.link(obj)
    if mat:
        obj.data.materials.clear()
        obj.data.materials.append(MATS[mat])
    return obj

def box(x0, y0, z0, x1, y1, z1, mat, bevel=0.03, name="box"):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = ((x1 - x0), (y1 - y0), (z1 - z0))
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = 2; md.limit_method = "ANGLE"
    put(o, mat)
    return o

def cyl(x, y, z0, z1, r, mat, verts=24, r2=None, name="cyl"):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=(r if r2 is None else r2), depth=(z1 - z0))
    o = bpy.context.active_object
    o.name = name
    o.location = (x, y, (z0 + z1) / 2)
    bpy.ops.object.shade_smooth() if verts > 12 else None
    put(o, mat)
    return o

def blob(x, y, z, sx, sy, sz, mat, strength=0.35, scale=1.2, sub=3, name="blob", seed=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
    o = bpy.context.active_object
    o.name = name
    o.location = (x, y, z)
    o.scale = (sx, sy, sz)
    o.rotation_euler = (random.random() * 0.4, random.random() * 0.4, random.random() * 6.28)
    tex = bpy.data.textures.new(name + "_t", "CLOUDS")
    tex.noise_scale = scale
    tex.noise_depth = 2
    md = o.modifiers.new("dsp", "DISPLACE"); md.texture = tex; md.strength = strength; md.mid_level = 0.5
    md.texture_coords = "GLOBAL"
    bpy.ops.object.shade_smooth()
    put(o, mat)
    return o

def plane_billboard(x, y, z, size, mat, name="alone"):
    bpy.ops.mesh.primitive_plane_add(size=size)
    o = bpy.context.active_object
    o.name = name
    o.location = (x, y, z)
    o.rotation_euler = CAM_ROT
    put(o, mat)
    o.visible_shadow = False
    o.visible_glossy = False
    o.visible_diffuse = False
    return o

def mat_scia(name, strength):
    m, nt, out = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sp_ = nt.nodes.new("ShaderNodeSeparateXYZ"); link(nt, tc.outputs["Object"], sp_.inputs[0])
    g1 = nt.nodes.new("ShaderNodeMath"); g1.operation = "SUBTRACT"; g1.inputs[0].default_value = 1.0
    link(nt, sp_.outputs["X"], g1.inputs[1])
    g1p = nt.nodes.new("ShaderNodeMath"); g1p.operation = "POWER"; g1p.inputs[1].default_value = 1.4
    link(nt, g1.outputs[0], g1p.inputs[0])
    ay = nt.nodes.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"; link(nt, sp_.outputs["Y"], ay.inputs[0])
    g2 = nt.nodes.new("ShaderNodeMapRange"); g2.inputs["From Min"].default_value = 0.0; g2.inputs["From Max"].default_value = 0.5
    g2.inputs["To Min"].default_value = 1.0; g2.inputs["To Max"].default_value = 0.0
    link(nt, ay.outputs[0], g2.inputs["Value"])
    mpx = nt.nodes.new("ShaderNodeMapping"); mpx.inputs["Scale"].default_value = (5.0, 2.0, 1.0)
    link(nt, tc.outputs["Object"], mpx.inputs["Vector"])
    nz_ = nt.nodes.new("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = 1.6; nz_.inputs["Detail"].default_value = 2
    link(nt, mpx.outputs[0], nz_.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.3; rp.inputs["From Max"].default_value = 0.7
    link(nt, nz_.outputs["Fac"], rp.inputs["Value"])
    m1_ = nt.nodes.new("ShaderNodeMath"); m1_.operation = "MULTIPLY"; link(nt, g1p.outputs[0], m1_.inputs[0]); link(nt, g2.outputs[0], m1_.inputs[1])
    m2_ = nt.nodes.new("ShaderNodeMath"); m2_.operation = "MULTIPLY"; link(nt, m1_.outputs[0], m2_.inputs[0]); link(nt, rp.outputs[0], m2_.inputs[1])
    m3_ = nt.nodes.new("ShaderNodeMath"); m3_.operation = "MULTIPLY"; m3_.inputs[1].default_value = 0.9; link(nt, m2_.outputs[0], m3_.inputs[0])
    em_ = nt.nodes.new("ShaderNodeEmission"); em_.inputs["Color"].default_value = (1.0, 0.74, 0.32, 1); em_.inputs["Strength"].default_value = strength
    tr_ = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms_ = nt.nodes.new("ShaderNodeMixShader")
    link(nt, m3_.outputs[0], ms_.inputs[0]); link(nt, tr_.outputs[0], ms_.inputs[1]); link(nt, em_.outputs[0], ms_.inputs[2])
    link(nt, ms_.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

mat_scia("scia", 2.2)

def scia(x0, y0, length, width, name="scia"):
    me_ = bpy.data.meshes.new(name)
    bm_ = bmesh.new()
    NX = 12
    vv = []
    for i in range(NX + 1):
        u = i / NX
        vv.append((bm_.verts.new((u, -0.5, 0)), bm_.verts.new((u, 0.5, 0))))
    for i in range(NX):
        bm_.faces.new((vv[i][0], vv[i + 1][0], vv[i + 1][1], vv[i][1]))
    bm_.to_mesh(me_); bm_.free()
    o_ = bpy.data.objects.new(name, me_); scene.collection.objects.link(o_)
    o_.location = (x0, y0, 0.02)
    o_.rotation_euler = (0, 0, math.radians(45))
    o_.scale = (length, width, 1)
    put(o_, "scia")
    o_.visible_shadow = False; o_.visible_glossy = False; o_.visible_diffuse = False
    return o_

# ---------------------------------------------------------------- camera e luci
CAM_ROT = Euler((math.radians(55), 0, math.radians(135)))
TARGET = Vector((-5.30, -4.60, 0.0))
cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 21
cam_data.sensor_fit = "VERTICAL"
cam_data.clip_start = 0.1; cam_data.clip_end = 300
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
cam.rotation_euler = CAM_ROT
fwd = CAM_ROT.to_matrix() @ Vector((0, 0, -1))
cam.location = TARGET - fwd * 80
scene.camera = cam

sun_d = bpy.data.lights.new("sole", "SUN")
sun_d.energy = 9.0
sun_d.color = (1.0, 0.58, 0.28)
sun_d.angle = math.radians(4)
sun = bpy.data.objects.new("sole", sun_d)
scene.collection.objects.link(sun)
# luce che arriva da destra (schermo) e un po' dal fondo, bassa sull'orizzonte
to_sun = (R_H * 0.85 + F_H * 0.45).normalized()
el = math.radians(24)
dirv = Vector((to_sun.x * math.cos(el), to_sun.y * math.cos(el), math.sin(el)))
sun.rotation_euler = (-dirv).to_track_quat("-Z", "Y").to_euler()

rim_d = bpy.data.lights.new("controluce", "SUN"); rim_d.energy = 2.5; rim_d.color = (1.0, 0.72, 0.35); rim_d.angle = math.radians(6)
rim = bpy.data.objects.new("controluce", rim_d); scene.collection.objects.link(rim)
_rd = (R_H * 0.45 + F_H * 0.9).normalized(); _el = math.radians(12)
_rv = Vector((_rd.x * math.cos(_el), _rd.y * math.cos(_el), math.sin(_el)))
rim.rotation_euler = (-_rv).to_track_quat("-Z", "Y").to_euler()

# mondo: cielo viola-oro (si vede nei riflessi)
world = bpy.data.worlds.new("cielo")
scene.world = world
world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes):
    wn.nodes.remove(n)
wo = wn.nodes.new("ShaderNodeOutputWorld")
tc = wn.nodes.new("ShaderNodeTexCoord")
sep = wn.nodes.new("ShaderNodeSeparateXYZ")
wn.links.new(tc.outputs["Generated"], sep.inputs[0])
ramp = wn.nodes.new("ShaderNodeValToRGB")
e = ramp.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.10, 0.05, 0.20, 1)
e[1].position = 1.0; e[1].color = (0.06, 0.035, 0.18, 1)
e.new(0.5).color = (0.95, 0.60, 0.32, 1)
e.new(0.56).color = (0.62, 0.30, 0.48, 1)
e.new(0.72).color = (0.30, 0.16, 0.46, 1)
e.new(0.86).color = (0.20, 0.11, 0.38, 1)
mr = wn.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
wn.links.new(sep.outputs["Z"], mr.inputs["Value"])
wn.links.new(mr.outputs[0], ramp.inputs["Fac"])
# bagliore del sole
dot = wn.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
sun_dir_sky = (R_H * 0.55 + F_H * 0.85).normalized()
sdir = Vector((sun_dir_sky.x * math.cos(math.radians(14)), sun_dir_sky.y * math.cos(math.radians(14)), math.sin(math.radians(14))))
dot.inputs[1].default_value = tuple(sdir)
wn.links.new(tc.outputs["Generated"], dot.inputs[0])
cl = wn.nodes.new("ShaderNodeMath"); cl.operation = "MAXIMUM"; cl.inputs[1].default_value = 0
wn.links.new(dot.outputs["Value"], cl.inputs[0])
pw = wn.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 24
wn.links.new(cl.outputs[0], pw.inputs[0])
mul = wn.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 4.0
wn.links.new(pw.outputs[0], mul.inputs[0])
sunc = wn.nodes.new("ShaderNodeMix"); sunc.data_type = "RGBA"; sunc.blend_type = "ADD"
sunc.clamp_result = False
wn.links.new(mul.outputs[0], sunc.inputs[0])
wn.links.new(ramp.outputs["Color"], sunc.inputs[6])
sunc.inputs[7].default_value = (1.0, 0.78, 0.45, 1)
bg = wn.nodes.new("ShaderNodeBackground")
lp = wn.nodes.new("ShaderNodeLightPath")
st_ = wn.nodes.new("ShaderNodeMath"); st_.operation = "MULTIPLY_ADD"; st_.inputs[1].default_value = 0.55; st_.inputs[2].default_value = 0.45
wn.links.new(lp.outputs["Is Glossy Ray"], st_.inputs[0]); wn.links.new(st_.outputs[0], bg.inputs["Strength"])
wn.links.new(sunc.outputs[2], bg.inputs["Color"])
wn.links.new(bg.outputs[0], wo.inputs[0])

# ---------------------------------------------------------------- BASE: mare, terreno, scogli
CUR[0] = "base"

def sd_to_xy(s, d):
    p = R_H * s + F_H * d
    return p.x, p.y

# mare: diamante allineato alla camera, bordo lontano orizzontale
me = bpy.data.meshes.new("mare")
bm = bmesh.new()
pts = [(-60, -60), (60, -60), (60, D_FAR), (-60, D_FAR)]
vs = []
for s, d in pts:
    x, y = sd_to_xy(s, d)
    vs.append(bm.verts.new((x + TARGET.x, y + TARGET.y, 0.0)))
bm.faces.new(vs)
bm.to_mesh(me); bm.free()
mare = bpy.data.objects.new("mare", me)
scene.collection.objects.link(mare)
put(mare, "acqua")

def H(x, y):
    # altezza del terreno: costa lungo y=0..1.6, collina verso -y e verso +x
    shore = 0.55
    if y > -0.2:
        t = min(1.0, (y + 0.2) / 1.9)
        base = shore - 1.6 * (t ** 1.3)
    else:
        base = shore
    yy_ = -y - 2.2
    if yy_ <= 0:
        hill = 0.0
    elif yy_ < 9.8:
        hill = yy_ * 0.40
    else:
        hill = 9.8 * 0.40 - (yy_ - 9.8) * 1.6
    hill += max(0.0, min(10.0, x)) * 0.20 * min(1.0, max(0.0, yy_ / 6.0)) * (1.0 if yy_ < 9.8 else max(0.0, 1 - (yy_ - 9.8) / 3))
    # la collina si abbassa verso il fondo-destra (x molto negativo) per scendere al mare
    fall = min(1.0, max(0.0, (x + 12.0) / 7.0))
    hill *= fall
    # promontorio basso verso destra: oltre x<-15 il terreno va sott'acqua
    if x < -15:
        base -= (-15 - x) * 0.5
    n = (math.sin(x * 0.9 + y * 0.4) * 0.18 + math.sin(x * 0.37 - y * 1.1) * 0.25 + math.sin(x * 2.1 + y * 1.7) * 0.06)
    return base + hill + n * min(1.0, hill * 0.6 + 0.15)

me = bpy.data.meshes.new("terreno")
bm = bmesh.new()
X0, X1, Y0, Y1, STEP = -24, 30, -17, 3.2, 0.3
nx = int((X1 - X0) / STEP) + 1
ny = int((Y1 - Y0) / STEP) + 1
grid = []
for j in range(ny):
    row = []
    for i in range(nx):
        x = X0 + i * STEP; y = Y0 + j * STEP
        row.append(bm.verts.new((x, y, H(x, y))))
    grid.append(row)
for j in range(ny - 1):
    for i in range(nx - 1):
        cx_ = X0 + (i + 0.5) * STEP; cy_ = Y0 + (j + 0.5) * STEP
        if (cx_ - TARGET.x) * F_H.x + (cy_ - TARGET.y) * F_H.y > D_FAR - 0.3 and cx_ < -11.0:
            continue
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
bm.to_mesh(me); bm.free()
ter = bpy.data.objects.new("terreno", me)
scene.collection.objects.link(ter)
for p in me.polygons:
    p.use_smooth = True
put(ter, "terreno")

def roccia(x, y, z, sx, sy, sz):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
    o = bpy.context.active_object
    o.name = "scoglio"
    o.location = (x, y, z); o.scale = (sx, sy, sz)
    o.rotation_euler = (random.random() * 0.5, random.random() * 0.5, random.random() * 6.28)
    t1 = bpy.data.textures.new("vor", "VORONOI"); t1.noise_scale = 0.9 + random.random() * 0.4
    t1.distance_metric = "DISTANCE"; t1.color_mode = "INTENSITY"
    md = o.modifiers.new("d1", "DISPLACE"); md.texture = t1; md.strength = -0.45; md.mid_level = 0.0; md.texture_coords = "GLOBAL"
    t2 = bpy.data.textures.new("cl", "CLOUDS"); t2.noise_scale = 0.35
    md = o.modifiers.new("d2", "DISPLACE"); md.texture = t2; md.strength = 0.12; md.texture_coords = "GLOBAL"
    for f in o.data.polygons:
        f.use_smooth = False
    put(o, "roccia")
    return o

# scogli lungo la costa (escluso il tratto del futuro molo dove c'è la spiaggetta)
for k in range(46):
    x = random.uniform(-16, 26)
    y = random.uniform(0.6, 2.6)
    if -14.5 < x < 10.5 and y < 2.2:
        y = random.uniform(2.0, 2.6) if random.random() < 0.25 else None
        if y is None:
            continue
    r = random.uniform(0.35, 1.0)
    roccia(x, y, -0.15, r * 1.3, r, r * 0.7)
# scogliera frangiflutti verso il faro (in basso a destra sullo schermo)
A = Vector((-11.0, 1.2)); B = Vector((-4.5, 5.8))
for k in range(34):
    t = k / 33.0
    p = A.lerp(B, t)
    off = Vector((random.uniform(-0.9, 0.9), random.uniform(-0.9, 0.9)))
    r = random.uniform(0.6, 1.25)
    roccia(p.x + off.x, p.y + off.y, random.uniform(-0.3, 0.2), r * 1.2, r, r * 0.75)
# piattaforma di roccia sotto il faro
roccia(-4.5, 6.0, -0.2, 2.0, 2.0, 0.85)
# grandi scogli in primo piano (in basso a sinistra)
for (x, y, r) in [(15.5, 5.5, 1.7), (17.5, 3.8, 1.3), (13.6, 7.4, 1.0), (19.5, 6.3, 0.9), (12.2, 4.2, 0.8), (16.4, 8.6, 0.6)]:
    roccia(x, y, -0.25, r * 1.3, r * 1.1, r * 0.95)

# colline lontane nella foschia (profondità)
for (s, d, sx, sz, m) in []:
    x, y = sd_to_xy(s, d)
    o = blob(x + TARGET.x, y + TARGET.y, 0.0, sx, sx * 0.6, sz, m, 0.35, 0.6, 3, "collina_lontana")
    o.visible_shadow = False; o.visible_glossy = False; o.visible_diffuse = False

# vegetazione: pini, cipressi, ulivi, cespugli sulla collina (lontano dalle case)
HOUSE_SPOTS = [(3.0, -2.6), (0.3, -2.7), (-2.5, -2.6)]
def free_spot(x, y, rad=2.4):
    return all((x - hx) ** 2 + (y - hy) ** 2 > rad ** 2 for hx, hy in HOUSE_SPOTS)

def pino(x, y, s=1.0):
    z = H(x, y)
    cyl(x, y, z - 0.2, z + 2.6 * s, 0.11 * s, "legno_scuro", 8, 0.07 * s, "tronco")
    # chioma a ombrello fatta di ciuffi
    for k in range(9):
        a_ = k / 9 * 6.283 + random.uniform(-0.2, 0.2)
        rr = 0.0 if k == 0 else random.uniform(0.55, 1.05) * s
        blob(x + rr * math.cos(a_), y + rr * math.sin(a_), z + (2.75 + random.uniform(-0.1, 0.15)) * s,
             0.62 * s, 0.62 * s, 0.26 * s, "chioma", 0.12 * s, 2.0, 2, "ciuffo")

def cipresso(x, y, s=1.0):
    z = H(x, y)
    o = blob(x, y, z + 1.6 * s, 0.28 * s, 0.28 * s, 1.9 * s, "cipresso", 0.06 * s, 1.2, 3, "cipresso")
    o.rotation_euler = (0, 0, 0)

def ulivo(x, y, s=1.0):
    z = H(x, y)
    cyl(x, y, z - 0.2, z + 0.6 * s, 0.1 * s, "legno_scuro", 8, 0.08 * s, "tronco")
    for k in range(4):
        blob(x + random.uniform(-0.35, 0.35) * s, y + random.uniform(-0.35, 0.35) * s, z + (0.95 + random.uniform(0, 0.25)) * s,
             0.45 * s, 0.45 * s, 0.32 * s, "ulivo", 0.12 * s, 2.2, 2, "ulivo")

for (x, y, s) in [(-12.5, -6.5, 1.1), (5.5, -9.5, 1.2), (8.5, -4.6, 0.9), (-1.5, -10.5, 1.0), (10.5, -8.5, 1.1)]:
    pino(x, y, s)
for (x, y, s) in [(-5.6, -6.8, 1.0), (-6.2, -7.4, 0.85), (4.8, -6.2, 0.9), (6.6, -8.0, 1.1)]:
    cipresso(x, y, s)
cnt = 0
while cnt < 42:
    x = random.uniform(-12, 15) if cnt < 28 else random.uniform(5, 15)
    y = random.uniform(-15, -1.8)
    if not free_spot(x, y, 2.6):
        continue
    if random.random() < 0.45:
        ulivo(x, y, random.uniform(0.7, 1.05))
    else:
        z = H(x, y)
        blob(x, y, z + 0.25, 0.6, 0.6, 0.42, "chioma", 0.25, 1.4, 2, "cespuglio")
    cnt += 1
# fila di alberi sul crinale (spezza la linea dell'orizzonte)
xr = -9.0
while xr < 12:
    yr = -11.6 + random.uniform(-0.6, 0.5)
    if random.random() < 0.3:
        cipresso(xr, yr, random.uniform(0.9, 1.2))
    elif random.random() < 0.5:
        pino(xr, yr, random.uniform(0.8, 1.1))
    else:
        ulivo(xr, yr, random.uniform(0.9, 1.2))
    xr += random.uniform(2.6, 4.0)
# muretti a secco dei terrazzamenti
for (x0, x1, y) in [(-14, -4.8, -8.6), (-1.8, 9.0, -9.0), (-12, 0, -12.6), (2, 12, -12.8)]:
    xs = x0
    while xs < x1:
        z = H(xs + 0.5, y)
        box(xs, y - 0.18, z - 0.6, xs + 1.05, y + 0.18, z + 0.35, "pietra_grezza", 0.04, "muretto")
        xs += 1.0

# molo in rovina (stato iniziale): stessa impronta del molo finito, più basso, sbrecciato, con varchi
CUR[0] = "abbozzo"
xs_ = -15.0
while xs_ < 10.5:
    L_ = random.uniform(1.6, 3.2)
    if random.random() < 0.82:
        box(xs_, -0.5, -1.2, min(10.5, xs_ + L_), 1.5 - random.uniform(0, 0.25), 0.28 + random.uniform(-0.1, 0.06), "pietra_grezza", 0.09, "rudere")
    xs_ += L_ + random.uniform(0.0, 0.25)
yy = 1.5
while yy < 9.0:
    L_ = random.uniform(1.4, 2.4)
    if random.random() < 0.75:
        box(-1.0 + random.uniform(0, 0.15), yy, -1.2, 1.0 - random.uniform(0, 0.15), min(9.1, yy + L_), 0.12 + random.uniform(-0.12, 0.08), "pietra_grezza", 0.09, "rudere_p")
    yy += L_ + random.uniform(0.1, 0.4)
for (x, y) in [(0.75, 5.0), (-8.0, 1.25), (6.0, 1.25)]:
    cyl(x, y, 0.1, 0.42, 0.12, "ruggine", 12, 0.1, "bitta_vecchia")
# piazzole delle case in fila, con contorno chiaro tratteggiato
for (hx_, hy_, hw_, hd_) in [(3.0, -2.6, 2.6, 2.5), (0.3, -2.7, 2.6, 2.7), (-2.5, -2.6, 2.8, 2.5)]:
    zt_ = 0.62
    box(hx_ - hw_ / 2, hy_ - hd_ / 2, zt_ - 1.2, hx_ + hw_ / 2, hy_ + hd_ / 2, zt_, "lastricato", 0.03, "piazzola")
    for (u0, v0, u1, v1) in [(hx_ - hw_ / 2 + 0.12, hy_ - hd_ / 2 + 0.12, hx_ + hw_ / 2 - 0.12, hy_ - hd_ / 2 + 0.12),
                             (hx_ - hw_ / 2 + 0.12, hy_ + hd_ / 2 - 0.12, hx_ + hw_ / 2 - 0.12, hy_ + hd_ / 2 - 0.12),
                             (hx_ - hw_ / 2 + 0.12, hy_ - hd_ / 2 + 0.12, hx_ - hw_ / 2 + 0.12, hy_ + hd_ / 2 - 0.12),
                             (hx_ + hw_ / 2 - 0.12, hy_ - hd_ / 2 + 0.12, hx_ + hw_ / 2 - 0.12, hy_ + hd_ / 2 - 0.12)]:
        n_ = 7
        for k in range(n_):
            t0 = k / n_; t1 = t0 + 0.55 / n_
            ax_, ay_ = u0 + (u1 - u0) * t0, v0 + (v1 - v0) * t0
            bx_, by_ = u0 + (u1 - u0) * t1, v0 + (v1 - v0) * t1
            box(min(ax_, bx_) - 0.04, min(ay_, by_) - 0.04, zt_, max(ax_, bx_) + 0.04, max(ay_, by_) + 0.04, zt_ + 0.03, "tratteggio", 0.0, "tratto")
cyl(-4.5, 6.0, 0.3, 0.75, 0.9, "pietra_grezza", 8, 0.85, "piazzola_faro")

# ---------------------------------------------------------------- MOLO completo
CUR[0] = "molo"
QZ = 0.62
o = box(-15.5, -0.6, -1.4, 11.0, 1.6, QZ, "pietra_molo", 0.05, "banchina")
box(-15.5, -0.6, QZ - 0.02, 11.0, 1.45, QZ + 0.02, "lastricato", 0.0, "lastricato")
o = box(-1.1, 1.6, -1.4, 1.1, 9.2, QZ, "pietra_molo", 0.05, "pontile")
box(-0.98, 1.5, QZ - 0.02, 0.98, 9.08, QZ + 0.02, "lastricato", 0.0, "lastricato_p")
# cordolo in pietra chiara sul bordo
box(-15.5, 1.42, QZ, 11.0, 1.62, QZ + 0.14, "latte", 0.03, "cordolo")
box(1.0, 1.6, QZ, 1.12, 9.2, QZ + 0.14, "latte", 0.02, "cordolo_p1")
box(-1.12, 1.6, QZ, -1.0, 9.2, QZ + 0.14, "latte", 0.02, "cordolo_p2")
box(-1.12, 9.08, QZ, 1.12, 9.22, QZ + 0.14, "latte", 0.02, "cordolo_p3")
# scaletta in pietra lungo il pontile (lato barca)
for k in range(5):
    box(1.1, 3.0 + k * 0.0, QZ - 0.25 - k * 0.22, 1.1 + 0.32 * (k + 1), 4.2, QZ - 0.03 - k * 0.22, "pietra_molo", 0.02, "gradino")
# bitte
for (x, y) in [(0.75, 5.0), (0.75, 7.6), (-0.75, 8.6), (-8.0, 1.25), (6.0, 1.25), (-12.5, 1.25)]:
    cyl(x, y, QZ, QZ + 0.32, 0.12, "ferro", 16, 0.1, "bitta")
    cyl(x, y, QZ + 0.32, QZ + 0.38, 0.17, "ferro", 16, None, "bitta_c")
# casse, barili, rete
box(-3.2, 0.1, QZ, -2.5, 0.8, QZ + 0.55, "legno", 0.02, "cassa")
box(-2.4, 0.2, QZ, -1.9, 0.7, QZ + 0.42, "legno", 0.02, "cassa2")
box(-3.1, 0.2, QZ + 0.55, -2.6, 0.7, QZ + 0.95, "legno", 0.02, "cassa3")
cyl(3.2, 0.5, QZ, QZ + 0.7, 0.28, "legno", 20, None, "barile")
cyl(3.8, 0.3, QZ, QZ + 0.7, 0.28, "legno", 20, None, "barile2")
blob(-6.0, 0.6, QZ + 0.1, 0.6, 0.45, 0.18, "corda", 0.05, 3.0, 3, "rete")
bpy.ops.mesh.primitive_torus_add(major_radius=0.25, minor_radius=0.06, location=(0.2, 8.2, QZ + 0.08))
put(bpy.context.active_object, "corda")
# fioriere sul molo
for (x, y) in [(-4.6, 0.0), (1.6, 0.0), (8.6, 0.0)]:
    cyl(x, y, QZ, QZ + 0.4, 0.26, "vaso", 16, 0.2, "vaso")
    blob(x, y, QZ + 0.55, 0.32, 0.32, 0.25, "chioma", 0.1, 3, 2, "pianta")
    blob(x + 0.1, y + 0.1, QZ + 0.72, 0.14, 0.14, 0.1, "fiori", 0.05, 3, 2, "fiori")

# ---------------------------------------------------------------- CASE
def casa(cname, cx, cy, w, dpt, floors, plaster, roofmat, rot90=False):
    CUR[0] = cname
    FH = 1.15
    zb = min(H(cx + dx, cy + dy) for dx in (-w / 2, w / 2) for dy in (-dpt / 2, dpt / 2)) - 0.4
    z0 = max(QZ, H(cx, cy))
    ztop = z0 + floors * FH + 0.3
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - dpt / 2, cy + dpt / 2
    box(x0 - 0.05, y0 - 0.05, zb - 1.5, x1 + 0.05, y1 + 0.05, z0 + 0.35, "pietra_grezza", 0.03, "zoccolo")
    box(x0, y0, z0 + 0.3, x1, y1, ztop, plaster, 0.03, "muri")
    # fasce marcapiano e cantonali color latte (facciate dipinte liguri)
    box(x0 - 0.04, y0 - 0.04, z0 + 0.3 + FH - 0.07, x1 + 0.04, y1 + 0.04, z0 + 0.3 + FH + 0.05, "latte", 0.01, "fascia")
    box(x0 - 0.08, y0 - 0.08, ztop - 0.12, x1 + 0.08, y1 + 0.08, ztop + 0.06, "latte", 0.02, "cornicione")
    for (px, py) in [(x1, y1), (x1, y0), (x0, y1)]:
        box(px - 0.12, py - 0.12, z0 + 0.3, px + 0.12, py + 0.12, ztop - 0.1, "latte", 0.01, "cantonale")
    # tetto a capanna con coppi, colmo lungo x o y
    ov = 0.35
    rh = 0.85
    me = bpy.data.meshes.new(cname + "_tetto")
    bm = bmesh.new()
    X0, X1, Y0, Y1 = x0 - ov, x1 + ov, y0 - ov, y1 + ov
    zt = ztop + 0.04
    if not rot90:   # colmo lungo x
        ym = (Y0 + Y1) / 2
        v = [bm.verts.new(p) for p in [(X0, Y0, zt), (X1, Y0, zt), (X1, ym, zt + rh), (X0, ym, zt + rh),
                                         (X0, Y1, zt), (X1, Y1, zt)]]
        bm.faces.new((v[0], v[1], v[2], v[3])); bm.faces.new((v[3], v[2], v[5], v[4]))
    else:
        xm = (X0 + X1) / 2
        v = [bm.verts.new(p) for p in [(X0, Y0, zt), (X0, Y1, zt), (xm, Y1, zt + rh), (xm, Y0, zt + rh),
                                         (X1, Y0, zt), (X1, Y1, zt)]]
        bm.faces.new((v[1], v[0], v[3], v[2])); bm.faces.new((v[2], v[3], v[4], v[5]))
    bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new(cname + "_tetto", me)
    scene.collection.objects.link(t)
    put(t, roofmat)
    md = t.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.12
    if rot90:
        t.rotation_euler = (0, 0, 0)
    # coppi: rotazione della texture -> uso oggetto ruotato solo nella mappatura (onde lungo X locali)
    # timpani
    me2 = bpy.data.meshes.new(cname + "_timp")
    bm = bmesh.new()
    if not rot90:
        for xx in (x0, x1):
            a = bm.verts.new((xx, y0, ztop)); b = bm.verts.new((xx, y1, ztop)); c = bm.verts.new((xx, (y0 + y1) / 2, ztop + rh - 0.1))
            bm.faces.new((a, b, c))
    else:
        for yy in (y0, y1):
            a = bm.verts.new((x0, yy, ztop)); b = bm.verts.new((x1, yy, ztop)); c = bm.verts.new(((x0 + x1) / 2, yy, ztop + rh - 0.1))
            bm.faces.new((a, b, c))
    bm.to_mesh(me2); bm.free()
    tp = bpy.data.objects.new(cname + "_timp", me2)
    scene.collection.objects.link(tp)
    put(tp, plaster)
    # comignolo
    chx, chy = (x0 + 0.5, (y0 + y1) / 2 - 0.3) if not rot90 else ((x0 + x1) / 2 - 0.3, y0 + 0.5)
    box(chx - 0.18, chy - 0.18, ztop, chx + 0.18, chy + 0.18, ztop + rh + 0.55, plaster, 0.02, "comignolo")
    box(chx - 0.25, chy - 0.25, ztop + rh + 0.55, chx + 0.25, chy + 0.25, ztop + rh + 0.65, "coppi2", 0.02, "comignolo_c")

    # finestre sulle due facce visibili: +x e +y
    def finestra(face, u, zc, lit=False, closed=False, door=False):
        ww, wh = (0.46, 0.78) if not door else (0.7, 1.0)
        fr = 0.1
        if face == "x":
            X = x1
            def B(u0, u1, z0_, z1_, dep, mat, nm):
                box(X - 0.02, u0, z0_, X + dep, u1, z1_, mat, 0.01, nm)
        else:
            Y = y1
            def B(u0, u1, z0_, z1_, dep, mat, nm):
                box(u0, Y - 0.02, z0_, u1, Y + dep, z1_, mat, 0.01, nm)
        B(u - ww / 2 - fr, u + ww / 2 + fr, zc - wh / 2 - fr, zc + wh / 2 + fr, 0.025, "latte", "cornice")
        B(u - ww / 2, u + ww / 2, zc - wh / 2, zc + wh / 2, 0.04, "vetro_caldo" if lit else ("legno_scuro" if door else "vetro_scuro"), "vetro")
        if door:
            return
        if closed:
            B(u - ww / 2, u, zc - wh / 2, zc + wh / 2, 0.07, "persiana", "persiana")
            B(u + 0.01, u + ww / 2, zc - wh / 2, zc + wh / 2, 0.07, "persiana", "persiana")
        else:
            B(u - ww / 2 - 0.26, u - ww / 2 - 0.02, zc - wh / 2, zc + wh / 2, 0.06, "persiana", "persiana")
            B(u + ww / 2 + 0.02, u + ww / 2 + 0.26, zc - wh / 2, zc + wh / 2, 0.06, "persiana", "persiana")
        B(u - ww / 2 - 0.12, u + ww / 2 + 0.12, zc - wh / 2 - 0.14, zc - wh / 2 - 0.06, 0.14, "latte", "davanzale")

    for face, lo, hi in (("x", y0, y1), ("y", x0, x1)):
        span = hi - lo
        n = max(1, int(span / 1.05))
        us = [lo + span * (k + 0.5) / n for k in range(n)]
        for f in range(floors):
            zc = z0 + 0.3 + f * FH + FH * 0.52
            for k, u in enumerate(us):
                if f == 0:
                    if k == (len(us) // 2):
                        finestra(face, u, z0 + 0.3 + 0.52, door=True)
                    else:
                        finestra(face, u, zc, lit=(random.random() < 0.7))
                else:
                    r = random.random()
                    finestra(face, u, zc, lit=(r < 0.6), closed=(0.6 <= r < 0.72))
        # balconcino con fiori al primo piano
        if floors >= 3:
            u = us[0]
            zc = z0 + 0.3 + 1 * FH + 0.1
            if face == "x":
                box(x1, u - 0.5, zc - 0.08, x1 + 0.4, u + 0.5, zc, "latte", 0.01, "balcone")
                box(x1 + 0.36, u - 0.5, zc, x1 + 0.4, u + 0.5, zc + 0.4, "ferro", 0.0, "ringhiera")
                blob(x1 + 0.25, u - 0.3, zc + 0.15, 0.14, 0.14, 0.12, "fiori", 0.04, 3, 2, "fiori")
                blob(x1 + 0.25, u + 0.3, zc + 0.15, 0.14, 0.14, 0.12, "fiori2", 0.04, 3, 2, "fiori")
            else:
                box(u - 0.5, y1, zc - 0.08, u + 0.5, y1 + 0.4, zc, "latte", 0.01, "balcone")
                box(u - 0.5, y1 + 0.36, zc, u + 0.5, y1 + 0.4, zc + 0.4, "ferro", 0.0, "ringhiera")
                blob(u - 0.3, y1 + 0.25, zc + 0.15, 0.14, 0.14, 0.12, "fiori", 0.04, 3, 2, "fiori")
                blob(u + 0.3, y1 + 0.25, zc + 0.15, 0.14, 0.14, 0.12, "fiori2", 0.04, 3, 2, "fiori")
    # tenda da sole sul piano terra (lato +y)
    if True:
        box(x0 + 0.3, y1 + 0.02, z0 + 1.25, x1 - 0.3, y1 + 0.75, z0 + 1.32, "tenda_righe" if cname == "casa1" else "tela", 0.02, "tenda")

def vita():
    # bar sotto casa1: tavolini con sedie e tenda a righe oro/latte
    CUR[0] = "casa1"
    for (tx, ty) in [(2.3, -0.95), (3.7, -0.95)]:
        tz = 0.62
        cyl(tx, ty, tz, tz + 0.5, 0.05, "ferro", 8, None, "gamba")
        cyl(tx, ty, tz + 0.5, tz + 0.54, 0.3, "latte", 16, None, "tavolino")
        for dx in (-0.42, 0.42):
            box(tx + dx - 0.13, ty - 0.13, tz, tx + dx + 0.13, ty + 0.13, tz + 0.32, "legno", 0.01, "sedia")
            box(tx + dx - 0.13 + (0.1 if dx > 0 else 0), ty - 0.13, tz + 0.32, tx + dx - 0.03 + (0.16 if dx > 0 else 0), ty + 0.13, tz + 0.7, "legno", 0.01, "schienale")
    # panni stesi tra le finestre di casa2 (lato +y)
    CUR[0] = "casa2"
    yl = -2.7 + 2.7 / 2 + 0.3
    zl = 0.62 + 0.3 + 2 * 1.15 + 0.95
    cu_ = bpy.data.curves.new("filo", "CURVE"); cu_.dimensions = "3D"; cu_.bevel_depth = 0.012
    sp_ = cu_.splines.new("POLY"); sp_.points.add(1)
    sp_.points[0].co = (-0.9, yl, zl, 1); sp_.points[1].co = (1.5, yl, zl, 1)
    fo = bpy.data.objects.new("filo", cu_); scene.collection.objects.link(fo); fo.data.materials.append(MATS["ferro"]); put(fo)
    cols = ["piume", "fascia_blu", "tela", "fiori", "piume"]
    for k, cx_ in enumerate([-0.6, -0.15, 0.3, 0.75, 1.2]):
        hgt = random.uniform(0.3, 0.45)
        box(cx_ - 0.16, yl - 0.02, zl - hgt, cx_ + 0.16, yl + 0.02, zl, cols[k], 0.0, "panno")

casa("casa1", 3.0, -2.6, 2.6, 2.5, 4, "ocra", "coppi", False)
casa("casa2", 0.3, -2.7, 2.6, 2.7, 5, "rosa", "coppi", False)
casa("casa3", -2.5, -2.6, 2.8, 2.5, 4, "giallo", "coppi", False)
vita()

# ---------------------------------------------------------------- FARO
CUR[0] = "faro"
FX, FY = -4.5, 6.0
fz = 0.55
cyl(FX, FY, -0.6, fz + 0.5, 1.35, "pietra_molo", 8, 1.25, "basamento")
cyl(FX, FY, fz + 0.5, fz + 0.62, 1.4, "latte", 8, None, "basamento_c")
cyl(FX, FY, fz + 0.6, fz + 5.6, 0.78, "bianco_faro", 32, 0.58, "torre")
for zz in (fz + 2.2, fz + 3.9):
    cyl(FX, FY, zz, zz + 0.45, 0.72 - (zz - fz) * 0.04 + 0.03, "persiana", 32, 0.70 - (zz - fz) * 0.04 + 0.03, "fascia_faro")
cyl(FX, FY, fz + 5.55, fz + 5.72, 0.92, "latte", 32, None, "ballatoio")
bpy.ops.mesh.primitive_torus_add(major_radius=0.88, minor_radius=0.025, location=(FX, FY, fz + 6.05))
put(bpy.context.active_object, "ferro")
for k in range(16):
    a = k / 16 * 6.283
    cyl(FX + 0.88 * math.cos(a), FY + 0.88 * math.sin(a), fz + 5.72, fz + 6.05, 0.018, "ferro", 6, None, "colonnina")
cyl(FX, FY, fz + 5.72, fz + 6.55, 0.5, "lanterna_faro", 16, None, "lanterna")
for k in range(8):
    a = k / 8 * 6.283
    cyl(FX + 0.5 * math.cos(a), FY + 0.5 * math.sin(a), fz + 5.72, fz + 6.55, 0.03, "ferro", 6, None, "montante")
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.56, location=(FX, FY, fz + 6.55), segments=24, ring_count=12)
d = bpy.context.active_object; d.scale = (1, 1, 0.75); bpy.ops.object.shade_smooth()
put(d, "rame")
cyl(FX, FY, fz + 6.9, fz + 7.25, 0.05, "rame", 8, 0.01, "punta")
# porta e finestrelle
box(FX + 0.55, FY - 0.25, fz + 0.62, FX + 0.82, FY + 0.25, fz + 1.55, "legno_scuro", 0.01, "porta_faro")
for zz in (fz + 3.1, fz + 4.8):
    box(FX + 0.5, FY + 0.35, zz, FX + 0.7, FY + 0.55, zz + 0.4, "vetro_caldo", 0.01, "finestrella")
L = bpy.data.lights.new("luce_faro", "POINT"); L.energy = 120; L.color = (1.0, 0.78, 0.45); L.shadow_soft_size = 0.3
lo = bpy.data.objects.new("luce_faro", L); lo.location = (FX, FY, fz + 6.1); coll("faro").objects.link(lo)
plane_billboard(FX, FY, fz + 6.15, 4.2, "alone_faro", "alone_faro")
scia(FX + 1.5, FY + 1.5, 5.5, 0.8, "scia_faro")

# ---------------------------------------------------------------- LAMPIONI
CUR[0] = "lampioni"
LAMPS = [(-8.6, 0.95), (-4.4, 0.95), (2.0, 0.95), (6.6, 0.95), (-0.7, 8.75), (0.7, 3.0)]
for (x, y) in LAMPS:
    z = QZ
    cyl(x, y, z, z + 0.25, 0.14, "ferro", 12, 0.1, "piede")
    cyl(x, y, z + 0.25, z + 2.25, 0.055, "ferro", 12, 0.04, "palo")
    cyl(x, y, z + 2.25, z + 2.35, 0.13, "ferro", 12, 0.09, "collare")
    cyl(x, y, z + 2.35, z + 2.75, 0.14, "lanterna", 6, 0.17, "vetro_lamp")
    cyl(x, y, z + 2.75, z + 2.92, 0.22, "ferro", 6, 0.04, "cappello")
    L = bpy.data.lights.new("lamp", "POINT"); L.energy = 38; L.color = (1.0, 0.64, 0.30); L.shadow_soft_size = 0.15
    lo = bpy.data.objects.new("lamp", L); lo.location = (x, y, z + 2.55); coll("lampioni").objects.link(lo)
    plane_billboard(x, y, z + 2.55, 2.4, "alone", "alone")
    if y < 1.5:      # lampioni della banchina: scia sull'acqua davanti al bordo
        scia(x + 0.75, 1.75, 4.2, 0.5)
    elif y > 8:      # punta del pontile
        scia(x + 0.4, 9.35, 4.0, 0.5)
    else:            # lato barca del pontile
        scia(1.25, 3.6, 3.0, 0.45)

# ---------------------------------------------------------------- BARCA (gozzo ligure)
CUR[0] = "barca"
BX, BY = 2.55, 5.9
LEN, BEAM = 4.4, 1.55
me = bpy.data.meshes.new("scafo")
bm = bmesh.new()
NS, NP = 22, 12
rings = []
for i in range(NS + 1):
    u = -1 + 2 * i / NS
    half = BEAM / 2 * max(0.015, (1 - abs(u) ** 2.1)) ** 0.62
    ztop = 0.48 + 0.28 * u * u
    zbot = -0.32 * (1 - u * u) ** 0.8 + 0.02
    ring = []
    for k in range(NP + 1):
        ph = math.pi * k / NP
        yv = half * math.cos(ph)
        zz = ztop - (ztop - zbot) * (math.sin(ph) ** 0.55)
        ring.append(bm.verts.new((u * LEN / 2, yv, zz)))
    rings.append(ring)
for i in range(NS):
    for k in range(NP):
        bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k + 1], rings[i][k + 1]))
bm.to_mesh(me); bm.free()
hull = bpy.data.objects.new("scafo", me)
scene.collection.objects.link(hull)
for p in me.polygons:
    p.use_smooth = True
put(hull, "scafo")
# materiale scafo a fasce: carena scura sotto il galleggiamento, fascia blu sotto il bordo
m, nt, out = node_mat("scafo_fasce")
geo = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Object"], sep.inputs[0])
ux = nt.nodes.new("ShaderNodeMath"); ux.operation = "DIVIDE"; ux.inputs[1].default_value = LEN / 2
nt.links.new(sep.outputs["X"], ux.inputs[0])
sq = nt.nodes.new("ShaderNodeMath"); sq.operation = "MULTIPLY"; nt.links.new(ux.outputs[0], sq.inputs[0]); nt.links.new(ux.outputs[0], sq.inputs[1])
sh = nt.nodes.new("ShaderNodeMath"); sh.operation = "MULTIPLY_ADD"; sh.inputs[1].default_value = 0.28; sh.inputs[2].default_value = 0.48
nt.links.new(sq.outputs[0], sh.inputs[0])
rel = nt.nodes.new("ShaderNodeMath"); rel.operation = "SUBTRACT"
nt.links.new(sep.outputs["Z"], rel.inputs[0]); nt.links.new(sh.outputs[0], rel.inputs[1])
band = nt.nodes.new("ShaderNodeMath"); band.operation = "GREATER_THAN"; band.inputs[1].default_value = -0.16
nt.links.new(rel.outputs[0], band.inputs[0])
wl = nt.nodes.new("ShaderNodeMath"); wl.operation = "LESS_THAN"; wl.inputs[1].default_value = 0.06
nt.links.new(sep.outputs["Z"], wl.inputs[0])
c1 = nt.nodes.new("ShaderNodeMix"); c1.data_type = "RGBA"
nt.links.new(band.outputs[0], c1.inputs[0]); c1.inputs[6].default_value = (0.86, 0.82, 0.72, 1); c1.inputs[7].default_value = (0.05, 0.18, 0.42, 1)
c2 = nt.nodes.new("ShaderNodeMix"); c2.data_type = "RGBA"
nt.links.new(wl.outputs[0], c2.inputs[0]); nt.links.new(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (0.05, 0.12, 0.13, 1)
b = principled(nt, (0.8, 0.8, 0.8), 0.4, 0.5)
nt.links.new(c2.outputs[2], b.inputs["Base Color"])
nt.links.new(b.outputs[0], out.inputs[0])
MATS["scafo_fasce"] = m
hull.data.materials.clear(); hull.data.materials.append(m); hull.data.materials.append(MATS["legno"])
md = hull.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.05; md.material_offset = 1; md.offset = -1
md2 = hull.modifiers.new("sub", "SUBSURF"); md2.levels = 1; md2.render_levels = 2
# interni: pagliolo, banchi, capodibanda in legno, dritti di prua e poppa alti (tipici del gozzo)
box(-1.7, -0.5, 0.0, 1.7, 0.5, 0.05, "legno", 0.01, "pagliolo")
for xx in (-0.9, 0.2, 1.1):
    hw = BEAM / 2 * max(0.02, (1 - abs(xx / (LEN / 2)) ** 2.1)) ** 0.62 - 0.05
    box(xx - 0.13, -hw, 0.36, xx + 0.13, hw, 0.42, "legno", 0.01, "banco")
for sgn in (-1, 1):
    me = bpy.data.meshes.new("dritto")
    bm = bmesh.new()
    pts = [(sgn * (LEN / 2 - 0.05), 0.75), (sgn * (LEN / 2 + 0.12), 0.95), (sgn * (LEN / 2 + 0.1), 1.05), (sgn * (LEN / 2 - 0.12), 0.8)]
    vs1 = [bm.verts.new((px, -0.04, pz)) for px, pz in pts]
    vs2 = [bm.verts.new((px, 0.04, pz)) for px, pz in pts]
    bm.faces.new(vs1); bm.faces.new(list(reversed(vs2)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vs1[i], vs1[j], vs2[j], vs2[i]))
    bm.to_mesh(me); bm.free()
    dr = bpy.data.objects.new("dritto", me); scene.collection.objects.link(dr); put(dr, "legno_scuro")
# remi
for sgn in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=2.6, location=(0.2, sgn * 0.45, 0.5))
    rm = bpy.context.active_object; rm.rotation_euler = (0, math.radians(86), sgn * 0.12)
    put(rm, "legno")
# cassetta e cima arrotolata a bordo
box(-1.5, -0.3, 0.05, -1.1, 0.3, 0.35, "legno_scuro", 0.01, "gavone")
bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.05, location=(1.4, 0, 0.1))
put(bpy.context.active_object, "corda")
# raggruppa barca, ruota lungo y e posiziona
bobjs = list(coll("barca").objects)
bpy.ops.object.empty_add(location=(0, 0, 0))
root = bpy.context.active_object; root.name = "barca_root"; put(root)
for ob in bobjs:
    ob.parent = root
root.rotation_euler = (0.0, 0.03, math.radians(90))
root.location = (BX, BY, -0.06)
# cima d'ormeggio dalla prua alla bitta del pontile
cu = bpy.data.curves.new("cima", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.025
sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1)
p0 = Vector((BX - 0.05, BY + LEN / 2 - 0.1, 0.55)); p1 = Vector((0.75, 7.6, QZ + 0.32))
sp.bezier_points[0].co = p0; sp.bezier_points[1].co = p1
for bp_ in sp.bezier_points:
    bp_.handle_left_type = bp_.handle_right_type = "AUTO"
sp.bezier_points[0].handle_right = p0.lerp(p1, 0.33) + Vector((0, 0, -0.25))
sp.bezier_points[1].handle_left = p0.lerp(p1, 0.66) + Vector((0, 0, -0.25))
cima = bpy.data.objects.new("cima", cu); scene.collection.objects.link(cima)
cima.data.materials.append(MATS["corda"]); put(cima)

# ---------------------------------------------------------------- GABBIANI
CUR[0] = "gabbiani"
def gabbiano(x, y, z, heading, flap, s=1.0):
    objs = []
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(0, 0, 0), segments=16, ring_count=10)
    body = bpy.context.active_object; body.scale = (2.2 * s, 0.85 * s, 0.8 * s); bpy.ops.object.shade_smooth(); put(body, "piume")
    objs.append(body)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13 * s, location=(0.42 * s, 0, 0.08 * s), segments=12, ring_count=8)
    hd = bpy.context.active_object; bpy.ops.object.shade_smooth(); put(hd, "piume"); objs.append(hd)
    bpy.ops.mesh.primitive_cone_add(radius1=0.04 * s, radius2=0.0, depth=0.18 * s, location=(0.6 * s, 0, 0.06 * s))
    bk = bpy.context.active_object; bk.rotation_euler = (0, math.radians(90), 0); put(bk, "becco"); objs.append(bk)
    for sgn in (-1, 1):
        me = bpy.data.meshes.new("ala")
        bm = bmesh.new()
        # ala a gomito: interno sale, punta scende
        el = math.radians(flap)
        p_in = [(0.15, 0), (-0.2, 0)]
        mid = (0.05 * s, sgn * 0.55 * s, 0.55 * s * math.sin(el))
        tip = (-0.35 * s, sgn * 1.15 * s, 0.55 * s * math.sin(el) - 0.15 * s)
        a = bm.verts.new((0.18 * s, sgn * 0.05, 0.05)); b2 = bm.verts.new((-0.15 * s, sgn * 0.05, 0.05))
        c = bm.verts.new((mid[0] - 0.22 * s, mid[1], mid[2])); d2 = bm.verts.new((mid[0] + 0.12 * s, mid[1], mid[2] + 0.02))
        t = bm.verts.new(tip)
        bm.faces.new((a, b2, c, d2)); bm.faces.new((d2, c, t))
        bm.to_mesh(me); bm.free()
        w = bpy.data.objects.new("ala", me); scene.collection.objects.link(w)
        w.data.materials.append(MATS["piume"]); w.data.materials.append(MATS["ali_grigie"])
        w.data.polygons[1].material_index = 1
        md = w.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.03
        put(w); objs.append(w)
    bpy.ops.object.empty_add(location=(0, 0, 0)); rt = bpy.context.active_object; put(rt)
    for o in objs:
        o.parent = rt
        o.visible_shadow = False
    rt.location = (x, y, z); rt.rotation_euler = (math.radians(random.uniform(-8, 8)), math.radians(-6), math.radians(heading))
    rt.scale = (1.35, 1.35, 1.35)

gabbiano(-5.67, -2.14, 12.0, 200, 25, 0.42)
gabbiano(-5.73, -0.35, 12.0, 160, -10, 0.34)
gabbiano(0.76, 0.05, 12.0, 230, 40, 0.30)

# ---------------------------------------------------------------- render
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.device = "GPU"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for dv in prefs.devices:
    dv.use = (dv.type == "METAL")
cy.samples = SAMPLES
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.02
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transparent_max_bounces = 8
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.blur_glossy = 1.0
scene.render.film_transparent = True
scene.render.resolution_x = 1080
scene.render.resolution_y = 1350
scene.render.resolution_percentage = RES
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "8"
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    try:
        scene.view_settings.look = "Medium High Contrast"
    except Exception:
        pass
scene.view_settings.exposure = 0.35

PIECES = ["molo", "barca", "faro", "casa1", "casa2", "casa3", "lampioni", "gabbiani"]
ALL = ["base", "abbozzo"] + PIECES

def set_state(visible, catchers):
    for name, c in COLL.items():
        on = name in visible or name in catchers
        c.hide_render = not on
        for o in c.objects:
            o.is_shadow_catcher = False
            o.is_holdout = (name in catchers)

import os
os.makedirs(OUT, exist_ok=True)
# info proiezione per l'orizzonte
from bpy_extras.object_utils import world_to_camera_view
hx, hy = sd_to_xy(0, D_FAR)
hp = world_to_camera_view(scene, cam, Vector((hx + TARGET.x, hy + TARGET.y, 0)))
sx, sy = sd_to_xy(0, 0)
with open(os.path.join(OUT, "orizzonte.txt"), "w") as f:
    f.write("%.5f\n" % hp.y)

for shot in SHOTS:
    if shot == "none":
        continue
    if shot == "base":
        set_state(["base", "abbozzo"], [])
    elif shot == "finito":
        set_state(["base"] + PIECES, [])
    elif shot == "base_molo":
        set_state(["base", "abbozzo", "molo"], [])
    elif shot.endswith("_ctx"):
        pz = shot[:-4]
        extra = ["molo"] if pz in ("lampioni", "barca") else []
        set_state(["base", "abbozzo", pz] + extra, [])
    else:
        cat = ["base", "abbozzo"]
        if shot in ("lampioni", "barca"):
            cat.append("molo")
        set_state([shot], cat)
        # anche gli oggetti "base" non visibili come superfici: sono shadow catcher (trasparenti con ombra)
    scene.render.filepath = os.path.join(OUT, shot + ".png")
    bpy.ops.render.render(write_still=True)
    print("FATTO", shot)
