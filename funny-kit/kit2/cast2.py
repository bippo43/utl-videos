"""Kit v2 on top of cast.py (Dec 18 2026).
Adds expressive faces with talking mouth variants, a hand that only ever appears as a soft shadow (never on screen),
a room set (desk, wall, window light), and a contact checker that finds any two objects passing through each other.
Import after putting docs/tin on sys.path:  import cast2; cast = cast2.cast
"""
import math, bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import cast
from cast import blob, stroke, arc, add_blink, mat, lin, area

_old_build_face = cast.build_face
NEW = ('stern', 'grim', 'resigned', 'curious', 'alarm', 'nervous', 'deadpan', 'shut', 'smug')
EXPRS2 = NEW + tuple(e + '_o' for e in NEW if e != 'shut')

def build_face(P0, ch, expr, coll, mats, fc, v):
    base = expr[:-2] if expr.endswith('_o') else expr
    if base not in NEW:
        return _old_build_face(P0, ch, expr, coll, mats, fc, v)
    opened = expr.endswith('_o')
    P = cast.FaceSpace(P0, fc, v.get('fs', 1.5))
    x0, z0 = fc; ex = 0.2 * v['eyesp']; ez = z0 + 0.06; er = v['eye']
    objs = []; name = lambda s: f'{ch}.{expr}.{s}'
    def B(tag, x, z, rx, rz, m, off=0.03, depth=0.04):
        o = blob(P, name(tag), x, z, rx, rz, coll, off=off, depth=depth); o.data.materials.append(mats[m]); objs.append(o); return o
    def line(tag, pts, r, m):
        o = stroke(P, name(tag), pts, r, coll); o.data.materials.append(mats[m]); objs.append(o); return o
    def eye(side, rx, rz, pupil=None, lid=None):
        x = x0 + side * ex
        if pupil is None:
            e = B(f'eye{side}', x, ez, rx, rz, 'eye', depth=0.045)
            h = B(f'hi{side}', x - rx * 0.35, ez + rz * 0.42, rx * 0.32, rx * 0.32, 'hi', off=0.06, depth=0.02)
            add_blink(e, ez); add_blink(h, ez, hide=True)
        else:
            s = B(f'scl{side}', x, ez, rx, rz, 'sclera'); p = B(f'pup{side}', x + pupil[0], ez + pupil[1], rx * 0.38, rx * 0.38, 'eye', off=0.06, depth=0.02)
            add_blink(s, ez, hide=True); add_blink(p, ez)
        if lid is not None:   # heavy upper lid, a straight dark line across the eye at height lid (0 top .. 1 middle)
            ztop = ez + rz * (1 - lid)
            tilt = 0.0
            line(f'lid{side}', [(x - rx * 1.15, ztop + tilt), (x + rx * 1.15, ztop - tilt)], 0.02, 'eye')
    bw = 0.17 * v['brow_w']; bz = ez + er * 1.55 + v['brow_z']; br = 0.016 * v['brow_t']
    def brows(tilt_in, lift=0.0, curve=0.02):
        for side in (-1, 1):
            cx = x0 + side * ex; pts = []
            for i in range(9):
                t = i / 8; xx = cx - bw / 2 + bw * t; inner = (1 - t) if side > 0 else t
                pts.append((xx, bz + lift + curve * math.sin(t * math.pi) + tilt_in * (inner - 0.5)))
            line(f'brow{side}', pts, br, 'brow')
    mz = z0 - 0.3
    def mouth_closed(kind):
        if kind == 'frown': line('mouth', arc(x0, mz - 0.02, 0.18, 0.035), 0.024, 'mouth')
        elif kind == 'flat': line('mouth', [(x0 - 0.09, mz), (x0 + 0.09, mz)], 0.022, 'mouth')
        elif kind == 'small': B('mouth', x0, mz, 0.035, 0.035, 'mouth')
        elif kind == 'wobble': line('mouth', [(x0 - 0.11 + 0.0275 * i, mz + (0.018 if i % 2 else -0.018)) for i in range(9)], 0.018, 'mouth')
        elif kind == 'smirk': line('mouth', [(x0 - 0.1, mz), (x0 + 0.02, mz - 0.01), (x0 + 0.11, mz + 0.04)], 0.022, 'mouth')
    def mouth_open(w, h):
        B('mouth', x0, mz - 0.01, w, h, 'mouth', off=0.03, depth=0.03)
        B('tongue', x0, mz - 0.01 - h * 0.45, w * 0.55, h * 0.32, 'tongue', off=0.045, depth=0.02)
    if base == 'stern':      # Sarge giving orders, angry V brows, heavy lids
        eye(-1, er * 0.8, er * 0.85, lid=0.35); eye(1, er * 0.8, er * 0.85, lid=0.35); brows(-0.09, -0.03, 0.0)
        mouth_open(0.1, 0.075) if opened else mouth_closed('frown')
    elif base == 'grim':     # quiet and serious
        eye(-1, er * 0.8, er * 0.7, lid=0.5); eye(1, er * 0.8, er * 0.7, lid=0.5); brows(-0.03, -0.05, 0.0)
        mouth_open(0.06, 0.045) if opened else mouth_closed('flat')
    elif base == 'resigned': # sad, giving up
        eye(-1, er * 0.8, er * 0.7, lid=0.55); eye(1, er * 0.8, er * 0.7, lid=0.55); brows(0.08, -0.02, 0.0)
        mouth_open(0.06, 0.05) if opened else mouth_closed('frown')
    elif base == 'curious':  # eager, eyebrows up
        eye(-1, er * 0.95, er * 1.15, pupil=(0.0, 0.02)); eye(1, er * 0.95, er * 1.15, pupil=(0.0, 0.02)); brows(0.03, 0.06, 0.03)
        mouth_open(0.06, 0.06) if opened else mouth_closed('small')
    elif base == 'alarm':    # urgent, wide eyes
        eye(-1, er * 1.1, er * 1.35, pupil=(0.02, 0.0)); eye(1, er * 1.1, er * 1.35, pupil=(-0.02, 0.0)); brows(0.08, 0.07, 0.02)
        mouth_open(0.09, 0.08) if opened else mouth_closed('small')
    elif base == 'nervous':  # Dave, worried and shaky
        eye(-1, er * 1.0, er * 1.2, pupil=(0.01, -0.015)); eye(1, er * 1.0, er * 1.2, pupil=(-0.01, -0.015)); brows(0.09, 0.03, 0.0)
        mouth_open(0.075, 0.055) if opened else mouth_closed('wobble')
    elif base == 'deadpan':  # flat, unimpressed
        eye(-1, er * 0.8, er * 0.8, lid=0.5); eye(1, er * 0.8, er * 0.8, lid=0.5); brows(0.0, -0.04, 0.0)
        mouth_open(0.06, 0.035) if opened else mouth_closed('flat')
    elif base == 'smug':
        eye(-1, er * 0.8, er * 0.8, lid=0.45); eye(1, er * 0.8, er * 0.8, lid=0.45); brows(-0.02, 0.0, 0.02)
        mouth_open(0.07, 0.05) if opened else mouth_closed('smirk')
    elif base == 'shut':     # eyes squeezed shut, lying low
        for side in (-1, 1): line(f'lid{side}', arc(x0 + side * ex, ez - 0.02, er * 1.6, 0.05), 0.024, 'eye')
        brows(0.06, -0.01, 0.0); mouth_closed('wobble')
    if v.get('bags'):
        for side in (-1, 1): line(f'bag{side}', arc(x0 + side * ex, ez - er * 1.2, er * 1.2, -0.025, n=10), 0.012, 'brow')
    if v.get('sweat'):
        for i, (dx, dz, s) in enumerate(((-0.33, 0.33, 1.0), (0.36, 0.22, 0.8), (0.27, 0.42, 0.65))):
            B(f'sweat{i}', x0 + dx, z0 + dz, 0.035 * s, 0.055 * s, 'sweat', off=0.04, depth=0.04)
    if v.get('scar'):
        sx, sz = x0 + 0.31, z0 - 0.22
        line('scar', [(sx - 0.05, sz + 0.12), (sx + 0.06, sz - 0.12)], 0.013, 'scar')
        for k in range(3):
            t = 0.25 + 0.25 * k; cx = sx - 0.05 + 0.11 * t; cz = sz + 0.12 - 0.24 * t
            line(f'stitch{k}', [(cx - 0.04, cz - 0.015), (cx + 0.04, cz + 0.015)], 0.009, 'scar')
    return objs

cast.build_face = build_face

# ---------------- the hand, only ever a shadow ----------------
def hand_shadow_png(path, size=1024):
    """A pinching hand seen from above, as a soft alpha mask. It is only used to cast a shadow, never shown."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new('L', (size, size), 0); d = ImageDraw.Draw(im); s = size / 1000
    def cap(p0, p1, r):
        (x0, y0), (x1, y1) = p0, p1; n = 24
        for i in range(n + 1):
            t = i / n; x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t; rr = r[0] + (r[1] - r[0]) * t
            d.ellipse(((x - rr) * s, (y - rr) * s, (x + rr) * s, (y + rr) * s), fill=255)
    # wrist and palm come in from the top, fingers point down, thumb and index meet at the pinch point (500, 760)
    d.polygon([(x * s, y * s) for x, y in ((380, 0), (640, 0), (690, 330), (650, 470), (430, 500), (330, 380))], fill=255)
    cap((600, 440), (520, 750), (62, 44))          # index finger
    cap((660, 420), (640, 640), (55, 42))          # middle, curled under
    cap((700, 400), (700, 560), (50, 40))          # ring, curled
    cap((720, 380), (740, 500), (42, 34))          # little finger
    cap((360, 420), (470, 760), (64, 46))          # thumb
    im = im.filter(ImageFilter.GaussianBlur(6 * s)); im.save(path)
    return path

def make_hand_gobo(sc, png, size=3.2):
    """Plane with the hand mask in alpha. Hidden from the camera and from reflections, it only blocks light."""
    me = bpy.data.meshes.new('handgobo'); bm = bmesh.new()
    vs = [bm.verts.new((x * size / 2, y * size / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new()
    for lp, (u, vv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = (u, 1 - vv)
    bm.to_mesh(me); o = bpy.data.objects.new('handgobo', me); sc.collection.objects.link(o)
    m = bpy.data.materials.new('handgobo'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    out = N['Material Output']; b = N['Principled BSDF']; N.remove(b)
    tx = N.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(png); tx.image.colorspace_settings.name = 'Non-Color'
    tr = N.new('ShaderNodeBsdfTransparent'); df = N.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0, 0, 0, 1)
    mx = N.new('ShaderNodeMixShader'); nt.links.new(tx.outputs['Color'], mx.inputs['Fac'])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    o.data.materials.append(m)
    o.visible_camera = False; o.visible_glossy = False; o.visible_diffuse = False; o.visible_transmission = False; o.visible_volume_scatter = False
    o.visible_shadow = True
    return o

# ---------------- room set ----------------
def wood_mat(name='desk'):
    """Warm oak, soft long grain from stretched noise, not stripes."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.08, 1.6, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.4; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.6
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[1].position = 0.7
    cr.color_ramp.elements[0].color = (*lin((0.66, 0.40, 0.20)), 1); cr.color_ramp.elements[1].color = (*lin((0.76, 0.49, 0.26)), 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.5; b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.3
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def box(sc, name, size, loc, m, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel: bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def room(sc, wall_col=(0.05, 0.55, 0.62)):
    """Desk top at z=0 running far back, a painted wall behind, a mug and a book as props. World is a soft neutral sky."""
    desk = box(sc, 'desk', (40, 24, 1.0), (0, 6, -0.5), wood_mat(), bevel=0)
    wall = box(sc, 'wall', (60, 1, 30), (0, 16, 14), mat('wall', wall_col, rough=0.85, coat=0.0, bump=0.02, bscale=8), bevel=0)
    mug = bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.0, depth=6.6, location=(-11, 9.5, 3.3)); mg = bpy.context.object
    mg.data.materials.append(mat('mug', (1.0, 0.32, 0.25), rough=0.35, coat=0.3))
    so = mg.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.12; bv = mg.modifiers.new('bv', 'BEVEL'); bv.width = 0.06; bv.segments = 3
    for p in mg.data.polygons: p.use_smooth = True
    bk = box(sc, 'book', (11, 8, 1.6), (12, 10.5, 0.8), mat('book', (0.98, 0.78, 0.12), rough=0.6, coat=0.0), bevel=0.05)
    bk.rotation_euler = (0, 0, math.radians(-14))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.85, 0.9, 1.0, 1); bg.inputs['Strength'].default_value = 0.35
    return desk, wall

def room_lights(sc):
    """Window key from the left (soft daylight), warm bounce fill, small top light that the hand shadow uses."""
    key = area(sc, (-14, -6, 13), (0, 0, 1.0), 2600, 8, (1.0, 0.96, 0.9)); key.name = 'key'
    fill = area(sc, (10, -12, 5), (0, 0, 1.2), 500, 10, (1.0, 0.85, 0.72)); fill.name = 'fill'; fill.visible_camera = False; fill.visible_glossy = False
    rim = area(sc, (4, 10, 9), (0, 0, 1.5), 700, 4, (1.0, 0.78, 0.86)); rim.name = 'rim'; rim.visible_camera = False
    top = bpy.data.lights.new('top', 'SPOT'); top.energy = 0.0; top.spot_size = math.radians(70); top.shadow_soft_size = 0.6; top.spot_blend = 0.6
    to = bpy.data.objects.new('top', top); sc.collection.objects.link(to); to.location = (0.0, -1.5, 16); to.rotation_euler = (math.radians(5), 0, 0)
    return key, fill, rim, to

# ---------------- contact checker ----------------
def _bvh(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(oe.matrix_world)
    t = BVHTree.FromBMesh(bm); bb = [oe.matrix_world @ Vector(c) for c in oe.bound_box]; bm.free(); oe.to_mesh_clear()
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    return t, lo, hi

def check_contacts(groups, frames, allow=()):
    """groups is {name: [mesh objects]}. For each frame report pairs of groups whose meshes intersect.
    allow is a set of frozenset pairs that may touch (for example a pouch and the floor it stands on)."""
    sc = bpy.context.scene; bad = []
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        T = {}
        for g, objs in groups.items():
            T[g] = [_bvh(o, dg) for o in objs if not o.hide_render and o.type == 'MESH']
        names = list(T)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if frozenset((a, b)) in allow: continue
                hit = False
                for ta, la, ha in T[a]:
                    for tb, lb, hb in T[b]:
                        if la.x > hb.x or lb.x > ha.x or la.y > hb.y or lb.y > ha.y or la.z > hb.z or lb.z > ha.z: continue
                        if ta.overlap(tb): hit = True; break
                    if hit: break
                if hit: bad.append((f, a, b))
    return bad
