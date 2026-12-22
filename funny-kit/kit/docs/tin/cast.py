# Life inside the tin, reusable 3D models (pouch characters and the tin). Blender 5.3 (PyPI bpy), Cycles CPU.
# House style is the funny account's satin toy look (docs/funny-account/STYLE.md). LOOK switches materials,
# 'toy' (default, clay toy feel, saturated, not glossy), 'vinyl' (glossy alternate) or 'lowpoly'. Everything is procedural so a scene script can import this file and build
# characters anywhere. No real brand marks, the tin label is an original design with a placeholder name.
#
#   /tmp/bvenv/bin/python docs/tin/cast.py -- <shot> <out.png> [samples] [res] [look]
#   shots  turn_sarge turn_rookie turn_dave faces lineup rig tin_closed tin_open tin_lid blend
import bpy, bmesh, math, os, random, sys, zlib
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'funny-account', 'fonts', 'fredoka.ttf')
LABEL_NAME = 'Pedro'           # made up parody name owner picked Dec 17, swappable
LABEL_FLAVOR = 'Frosted Ice'
BRUSH_FONT = os.path.join(HERE, 'fonts', 'Inter-BlackItalic.otf')   # SIL OFL, only the base shapes, brushed in brush_word

LOOKS = {
    # house style since Dec 17 2026, owner's pick. Clay toy feel, saturated colors, satin not glossy (soft highlights)
    'toy':     dict(rough=0.5, coat=0.18, coatR=0.42, flat=False, rows=1.0, seg=40, sub=2, look='None', vt='Standard',
                    bg=(0.0, 0.42, 1.0), paperbump=0.06, exposure=-0.55),
    'vinyl':   dict(rough=0.35, coat=1.0, coatR=0.14, flat=False, rows=1.0, seg=40, sub=2, look='AgX - Punchy',
                    bg=(1.0, 0.80, 0.18), paperbump=0.06),
    'lowpoly': dict(rough=0.9, coat=0.0, coatR=0.5, flat=True, rows=0.35, seg=10, sub=0, look='AgX - Medium High Contrast',
                    bg=(0.50, 0.78, 0.98), paperbump=0.0),
}
LOOK = 'toy'
L = LOOKS[LOOK]

def set_look(name):
    global LOOK, L
    LOOK = name; L = LOOKS[name]

def lin(c): return tuple(x ** 2.2 for x in c)

# ---------------- materials ----------------
def mat(name, col, rough=None, coat=None, emis=0.0, bump=0.0, bscale=40.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1)
    b.inputs['Roughness'].default_value = L['rough'] if rough is None else rough
    c = L['coat'] if coat is None else coat
    if c: b.inputs['Coat Weight'].default_value = c; b.inputs['Coat Roughness'].default_value = L['coatR']
    if emis: b.inputs['Emission Color'].default_value = (*lin(col), 1); b.inputs['Emission Strength'].default_value = emis
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 10
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.01
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def pouch_mat(name, col, seal_col, zb, wear=0.0, wet=0.0):
    """Off white pouch, papery bump, greyer crimped seal bands at the ends (object z beyond +-zb from the middle)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes; Lk = nt.links.new
    b.inputs['Roughness'].default_value = max(0.12, L['rough'] - wet * 0.25)
    if L['coat'] or wet:
        b.inputs['Coat Weight'].default_value = min(1.0, L['coat'] + wet); b.inputs['Coat Roughness'].default_value = L['coatR'] * (1 - 0.6 * wet)
    tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Object'], sx.inputs[0])
    # seal mask from |z - mid|
    mid = N.new('ShaderNodeMath'); mid.operation = 'SUBTRACT'; mid.inputs[1].default_value = zb[1]; Lk(sx.outputs['Z'], mid.inputs[0])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; Lk(mid.outputs[0], ab.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = zb[0] - 0.03; mr.inputs['From Max'].default_value = zb[0] + 0.02
    Lk(ab.outputs[0], mr.inputs['Value'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*lin(col), 1); mix.inputs[7].default_value = (*lin(seal_col), 1)
    Lk(mr.outputs['Result'], mix.inputs['Factor'])
    base = mix.outputs[2]
    if wet:
        # damp darker blotches for Dave
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 3.0; n2.inputs['Detail'].default_value = 3
        r2 = N.new('ShaderNodeMapRange'); r2.inputs['From Min'].default_value = 0.52; r2.inputs['From Max'].default_value = 0.62
        r2.inputs['To Max'].default_value = 0.55 * wet
        Lk(n2.outputs['Fac'], r2.inputs['Value'])
        m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs[7].default_value = (*lin(tuple(c * 0.86 for c in col)), 1)
        Lk(r2.outputs['Result'], m2.inputs['Factor']); Lk(base, m2.inputs[6]); base = m2.outputs[2]
    Lk(base, b.inputs['Base Color'])
    # paper fibre bump everywhere, crimp ridges across the seal bands
    pb = L['paperbump'] + wear * 0.12
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 55; nz.inputs['Detail'].default_value = 12
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 26.0
    wv.inputs['Distortion'].default_value = 0.6
    wm = N.new('ShaderNodeMath'); wm.operation = 'MULTIPLY'; Lk(wv.outputs['Fac'], wm.inputs[0]); Lk(mr.outputs['Result'], wm.inputs[1])
    ws = N.new('ShaderNodeMath'); ws.operation = 'MULTIPLY_ADD'; Lk(wm.outputs[0], ws.inputs[0]); ws.inputs[1].default_value = 1.0
    nzs = N.new('ShaderNodeMath'); nzs.operation = 'MULTIPLY'; Lk(nz.outputs['Fac'], nzs.inputs[0]); nzs.inputs[1].default_value = 0.35
    Lk(nzs.outputs[0], ws.inputs[2])
    bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 0.01
    bp.inputs['Strength'].default_value = (0.22 + wear * 0.35) if not L['flat'] else 0.12
    Lk(ws.outputs[0], bp.inputs['Height']); Lk(bp.outputs['Normal'], b.inputs['Normal'])
    return m

# ---------------- geometry helpers ----------------
def link(o, coll):
    coll.objects.link(o); return o

def finish(o, m, sub=None, smooth=True):
    o.data.materials.append(m)
    flat = L['flat']
    for p in o.data.polygons: p.use_smooth = smooth and not flat
    s = L['sub'] if sub is None else sub
    if s and not flat:
        md = o.modifiers.new('sub', 'SUBSURF'); md.levels = min(s, 2); md.render_levels = s
    return o

def mesh_obj(name, verts, faces, coll):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    return link(bpy.data.objects.new(name, me), coll)

def ellipsoid(name, center, r, coll, rot_z=0.0, seg=20):
    """r = (rx, ry, rz). Returns a UV sphere mesh object."""
    seg = max(8, seg if not L['flat'] else 8)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me), coll); o.location = center; o.rotation_euler = (0, 0, rot_z); return o

# ---------------- the pouch ----------------
class Pouch:
    """A pouch standing up on z=0. W width (x), T thickness (y), H height (z), E seal band length."""
    def __init__(self, W=1.15, T=0.52, H=3.0, E=0.18, p=2.3):
        self.W, self.T, self.H, self.E, self.p = W, T, H, E, p
        self.zb = H / 2 - E      # body half length from the middle
    def half_thick(self, z):
        d = abs(z - self.H / 2); R = 0.42; seal = 0.018
        if d >= self.zb: return seal
        if d <= self.zb - R: return self.T / 2
        s = (self.zb - d) / R
        return seal + (self.T / 2 - seal) * math.sin(s * math.pi / 2) ** 0.7
    def half_width(self, z):
        # the bulging body pulls the paper in a little near the seals, the seal bands fan back out
        d = abs(z - self.H / 2); R = 0.42
        if d >= self.zb: return self.W / 2 * (0.93 + 0.03 * min(1, (d - self.zb) / self.E))
        if d <= self.zb - R: return self.W / 2
        s = (self.zb - d) / R
        return self.W / 2 * (0.90 + 0.10 * math.sin(s * math.pi / 2) ** 0.8)
    def front_y(self, x, z):
        a = self.half_width(z); b = self.half_thick(z); u = min(0.999, abs(x) / a)
        return -b * (1 - u ** self.p) ** (1 / self.p)
    def normal_angle(self, x, z):
        e = 0.01; dy = (self.front_y(x + e, z) - self.front_y(x - e, z)) / (2 * e)
        return math.atan(dy)
    def to3d(self, x, z, off=0.0):
        return Vector((x, self.front_y(x, z) - off, z))
    def body(self, name, coll, wrinkle=0.0, seed=1):
        n = L['seg']; rnd = random.Random(seed)
        zs = []
        base = int(64 * L['rows'])
        for i in range(base + 1):
            t = i / base; zs.append(t * self.H)
        # extra rows near the seal transitions so the bulge rounds cleanly
        for c in (self.H / 2 - self.zb, self.H / 2 + self.zb):
            for k in range(-4, 5): zs.append(c + k * 0.035)
        zs = sorted(set(round(z, 4) for z in zs if 0 <= z <= self.H))
        verts = []; faces = []
        for z in zs:
            a = self.half_width(z); b = self.half_thick(z)
            for j in range(n):
                th = 2 * math.pi * j / n; c, s = math.cos(th), math.sin(th)
                x = a * math.copysign(abs(c) ** (2 / self.p), c); y = b * math.copysign(abs(s) ** (2 / self.p), s)
                if wrinkle and b > 0.05:
                    w = noise.noise(Vector((x * 2.2, y * 2.2 + seed, z * 2.2))) * wrinkle
                    y *= 1 + w
                verts.append((x, y, z))
        R = len(zs)
        for i in range(R - 1):
            for j in range(n):
                a0 = i * n + j; a1 = i * n + (j + 1) % n
                faces.append((a0, a1, a1 + n, a0 + n))
        # caps, fan to a center vertex
        for (row, rev) in ((0, True), (R - 1, False)):
            ci = len(verts); verts.append((0, 0, zs[row]))
            for j in range(n):
                a0 = row * n + j; a1 = row * n + (j + 1) % n
                faces.append((ci, a1, a0) if rev else (ci, a0, a1))
        return mesh_obj(name, verts, faces, coll)

class FaceSpace:
    """Draw faces in a small design space, scaled by k around the face center onto the pouch front."""
    def __init__(self, P, fc, k):
        self.P, self.fc, self.k = P, fc, k
    def m(self, x, z): return (self.fc[0] + (x - self.fc[0]) * self.k, self.fc[1] + (z - self.fc[1]) * self.k)
    def to3d(self, x, z, off=0.0): return self.P.to3d(*self.m(x, z), off)
    def normal_angle(self, x, z): return self.P.normal_angle(*self.m(x, z))

def stroke(P, name, pts, r, coll, off=0.018, ring=10):
    """Tube following 2D face points (x, z) laid on the pouch front."""
    ring = ring if not L['flat'] else 5
    r *= getattr(P, 'k', 1.0) ** 0.75
    path = [P.to3d(x, z, off) for x, z in pts]
    verts = []; faces = []
    for i, c in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        nrm = Vector((math.sin(P.normal_angle(c.x, c.z)), -math.cos(P.normal_angle(c.x, c.z)), 0)).normalized()
        bn = t.cross(nrm).normalized(); nrm = bn.cross(t).normalized()
        for k in range(ring):
            a = 2 * math.pi * k / ring
            verts.append(tuple(c + r * (math.cos(a) * nrm * 0.55 + math.sin(a) * bn)))
    for i in range(len(path) - 1):
        for k in range(ring):
            a0 = i * ring + k; a1 = i * ring + (k + 1) % ring
            faces.append((a0, a1, a1 + ring, a0 + ring))
    for (i, rev) in ((0, True), (len(path) - 1, False)):
        ci = len(verts); verts.append(tuple(path[i]))
        for k in range(ring):
            a0 = i * ring + k; a1 = i * ring + (k + 1) % ring
            faces.append((ci, a1, a0) if rev else (ci, a0, a1))
    return mesh_obj(name, verts, faces, coll)

def arc(cx, cz, w, h, n=14, t0=0.0, t1=math.pi):
    """Points of an arc. h>0 bows up, h<0 bows down. Spans x cx-w/2..cx+w/2."""
    return [(cx - w / 2 + w * (i / n), cz + h * math.sin(t0 + (t1 - t0) * i / n)) for i in range(n + 1)]

def blob(P, name, x, z, rx, rz, coll, off=0.022, depth=0.028, tilt=0.0):
    k = getattr(P, 'k', 1.0); rx *= k; rz *= k
    o = ellipsoid(name, P.to3d(x, z, off), (rx, depth, rz), coll, rot_z=P.normal_angle(x, z))
    o.rotation_euler[1] = tilt; return o

def add_blink(o, cz, hide=False):
    """Shape key that closes an open eye part to a slit around height cz (world z of the eye center)."""
    o.shape_key_add(name='Basis'); k = o.shape_key_add(name='blink'); k.value = 0.0
    loc = o.location.z
    for v, kv in zip(o.data.vertices, k.data):
        z = v.co.z + loc
        kv.co.z = (cz + (z - cz) * 0.06) - loc
        if hide: kv.co.y = v.co.y + 0.25   # sink highlights and whites into the body so a closed eye is one clean line
    return k

# face layouts, in face coordinates (x across, z up) relative to the face center
EXPRS = ('calm', 'sleeping', 'scared', 'crying', 'relieved', 'flat')

COL = dict(eye=(0.03, 0.03, 0.04), hi=(1, 1, 1), mouth=(0.78, 0.02, 0.12), tongue=(1.0, 0.40, 0.55),
           sclera=(0.98, 0.98, 0.96), tear=(0.0, 0.80, 1.0), brow=(0.20, 0.13, 0.10), blush=(1.0, 0.32, 0.42))

def build_face(P, ch, expr, coll, mats, fc, v):
    """Make one expression's parts. fc=(x0,z0) face center. v=variant settings. Returns the list of objects."""
    P = FaceSpace(P, fc, v.get('fs', 1.5))
    x0, z0 = fc; ex = 0.2 * v['eyesp']; ez = z0 + 0.06; er = v['eye']
    objs = []; name = lambda s: f'{ch}.{expr}.{s}'
    def eye_open(side, rx, rz, pupil=None, dx=0.0):
        x = x0 + side * ex + dx
        if pupil is None:
            e = blob(P, name(f'eye{side}'), x, ez, rx, rz, coll, off=0.03, depth=0.045); e.data.materials.append(mats['eye'])
            h = blob(P, name(f'hi{side}'), x - rx * 0.35, ez + rz * 0.42, rx * 0.32, rx * 0.32, coll, off=0.06, depth=0.02)
            h.data.materials.append(mats['hi']); add_blink(e, ez); add_blink(h, ez, hide=True); objs.extend([e, h])
        else:
            s = blob(P, name(f'scl{side}'), x, ez, rx, rz, coll, off=0.03, depth=0.04); s.data.materials.append(mats['sclera'])
            p = blob(P, name(f'pup{side}'), x + pupil[0], ez + pupil[1], rx * 0.36, rx * 0.36, coll, off=0.06, depth=0.02)
            p.data.materials.append(mats['eye']); add_blink(s, ez, hide=True); add_blink(p, ez); objs.extend([s, p])
    def line(tag, pts, r, m):
        o = stroke(P, name(tag), pts, r, coll); o.data.materials.append(m); objs.append(o); return o
    bw = 0.17 * v['brow_w']; bz = ez + er * 1.55 + v['brow_z']; br = 0.014 * v['brow_t']
    def brows(tilt_in, lift=0.0, curve=0.02):
        # tilt_in > 0 raises the inner ends (worried), < 0 lowers them (stern)
        for side in (-1, 1):
            cx = x0 + side * ex
            pts = []
            for i in range(9):
                t = i / 8; x = cx - bw / 2 + bw * t
                inner = (1 - t) if side > 0 else t
                pts.append((x, bz + lift + curve * math.sin(t * math.pi) + tilt_in * (inner - 0.5)))
            line(f'brow{side}', pts, br, mats['brow'])
    mz = z0 - 0.3
    if expr == 'calm':
        eye_open(-1, er * 0.78, er); eye_open(1, er * 0.78, er)
        brows(0.0, 0.0, 0.025)
        line('mouth', arc(x0, mz, 0.2, -0.05, t0=0, t1=math.pi), 0.024, mats['mouth'])
    elif expr == 'sleeping':
        for side in (-1, 1):
            line(f'lid{side}', arc(x0 + side * ex, ez - 0.01, er * 1.6, -0.045), 0.022, mats['eye'])
        brows(0.0, -0.03, 0.015)
        m = blob(P, name('mouth'), x0 + 0.02, mz + 0.02, 0.035, 0.04, coll, off=0.03, depth=0.03); m.data.materials.append(mats['mouth']); objs.append(m)
    elif expr == 'scared':
        eye_open(-1, er * 1.05, er * 1.3, pupil=(0.015, -0.01)); eye_open(1, er * 1.05, er * 1.3, pupil=(-0.015, -0.01))
        brows(0.07, 0.05, 0.02)
        m = blob(P, name('mouth'), x0, mz - 0.01, 0.07, 0.095, coll, off=0.03, depth=0.03); m.data.materials.append(mats['mouth']); objs.append(m)
    elif expr == 'crying':
        for side in (-1, 1):
            # squeezed shut, bowed up
            line(f'lid{side}', arc(x0 + side * ex, ez - 0.02, er * 1.6, 0.05), 0.024, mats['eye'])
            tz = ez - 0.06
            pts = [(x0 + side * (ex + 0.02 + 0.01 * math.sin(i)), tz - 0.055 * i) for i in range(7)]
            t = line(f'tear{side}', pts, 0.03, mats['tear'])
            d = blob(P, name(f'drop{side}'), pts[-1][0], pts[-1][1] - 0.04, 0.045, 0.06, coll, off=0.05, depth=0.04)
            d.data.materials.append(mats['tear']); objs.append(d)
        brows(0.09, 0.02, 0.0)
        m = blob(P, name('mouth'), x0, mz - 0.02, 0.11, 0.07, coll, off=0.03, depth=0.03); m.data.materials.append(mats['mouth']); objs.append(m)
        tg = blob(P, name('tongue'), x0, mz - 0.055, 0.06, 0.03, coll, off=0.045, depth=0.02); tg.data.materials.append(mats['tongue']); objs.append(tg)
    elif expr == 'relieved':
        for side in (-1, 1):
            line(f'lid{side}', arc(x0 + side * ex, ez - 0.025, er * 1.6, 0.045), 0.022, mats['eye'])
        t = blob(P, name('tear'), x0 + ex + 0.05, ez - 0.13, 0.03, 0.045, coll, off=0.05, depth=0.03); t.data.materials.append(mats['tear']); objs.append(t)
        brows(0.05, 0.0, 0.02)
        line('mouth', arc(x0, mz, 0.24, -0.065), 0.024, mats['mouth'])
    elif expr == 'flat':
        for side in (-1, 1):
            x = x0 + side * ex
            e = blob(P, name(f'eye{side}'), x, ez - er * 0.35, er * 0.78, er * 0.5, coll, off=0.03, depth=0.045); e.data.materials.append(mats['eye'])
            add_blink(e, ez - er * 0.35); objs.append(e)
            line(f'lid{side}', [(x - er * 0.95, ez - er * 0.05), (x + er * 0.95, ez - er * 0.05)], 0.022, mats['eye'])
        brows(-0.01, -0.06, 0.0)
        line('mouth', [(x0 - 0.1, mz), (x0 + 0.1, mz)], 0.022, mats['mouth'])
    # variant extras that show in every expression
    if v.get('bags') and expr not in ('sleeping',):
        for side in (-1, 1):
            line(f'bag{side}', arc(x0 + side * ex, ez - er * 1.2, er * 1.2, -0.025, n=10), 0.012, mats['brow'])
    if v.get('sweat'):
        for i, (dx, dz, s) in enumerate(((-0.33, 0.33, 1.0), (0.36, 0.22, 0.8), (0.27, 0.42, 0.65))):
            d = blob(P, name(f'sweat{i}'), x0 + dx, z0 + dz, 0.035 * s, 0.055 * s, coll, off=0.04, depth=0.04)
            d.data.materials.append(mats['sweat']); objs.append(d)
    if v.get('scar'):
        sx, sz = x0 + 0.31, z0 - 0.22
        line('scar', [(sx - 0.05, sz + 0.12), (sx + 0.06, sz - 0.12)], 0.013, mats['scar'])
        for k in range(3):
            t = 0.25 + 0.25 * k; cx = sx - 0.05 + 0.11 * t; cz = sz + 0.12 - 0.24 * t
            line(f'stitch{k}', [(cx - 0.04, cz - 0.015), (cx + 0.04, cz + 0.015)], 0.009, mats['scar'])
    return objs

VARIANTS = {
    # body color, seal color, size, face settings, extras
    'sarge':  dict(col=(0.94, 0.86, 0.70), seal=(0.86, 0.79, 0.66), W=1.28, H=2.50, T=0.60, wrinkle=0.10, wear=0.6, wet=0.0,
                   eye=0.07, eyesp=1.0, brow_w=1.2, brow_t=1.5, brow_z=-0.02, bags=True, scar=True),
    'rookie': dict(col=(1.0, 0.95, 0.85), seal=(0.93, 0.88, 0.79), W=1.18, H=2.32, T=0.62, wrinkle=0.0, wear=0.0, wet=0.0,
                   eye=0.085, eyesp=0.95, brow_w=0.9, brow_t=0.9, brow_z=0.0),
    'dave':   dict(col=(0.98, 0.91, 0.76), seal=(0.90, 0.84, 0.72), W=1.36, H=2.50, T=0.70, wrinkle=0.03, wear=0.2, wet=0.0,
                   eye=0.08, eyesp=1.05, brow_w=1.0, brow_t=1.1, brow_z=0.0, sweat=True),
    'extra':  dict(col=(0.99, 0.94, 0.83), seal=(0.92, 0.87, 0.78), W=1.22, H=2.40, T=0.60, wrinkle=0.0, wear=0.0, wet=0.0,
                   eye=0.075, eyesp=1.0, brow_w=1.0, brow_t=1.0, brow_z=0.0),
}

_shared = {}
def face_mats():
    if 'eye' not in _shared:
        _shared.update(eye=mat('eye', COL['eye'], rough=0.15, coat=1.0), hi=mat('hi', COL['hi'], rough=0.2, emis=0.6),
                       mouth=mat('mouth', COL['mouth'], rough=0.3), tongue=mat('tongue', COL['tongue'], rough=0.35),
                       sclera=mat('sclera', COL['sclera'], rough=0.2, coat=1.0), tear=mat('tear', COL['tear'], rough=0.08, coat=1.0, emis=0.15),
                       brow=mat('brow', COL['brow'], rough=0.5), sweat=mat('sweat', (0.0, 0.80, 1.0), rough=0.05, coat=1.0, emis=0.1),
                       scar=mat('scar', (0.88, 0.36, 0.42), rough=0.5))
    return _shared

def make_pouch(ch, variant, coll=None, expr='calm', loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, faces=EXPRS):
    """Build a rigged pouch character. Returns its armature object. ch is a unique name."""
    v = VARIANTS[variant]
    coll = coll or bpy.context.scene.collection
    cc = bpy.data.collections.new(ch); coll.children.link(cc)
    P = Pouch(W=v['W'], T=v['T'], H=v['H'])
    body = P.body(f'{ch}.body', cc, wrinkle=v['wrinkle'], seed=zlib.crc32(ch.encode()) % 97)
    finish(body, pouch_mat(f'{ch}.paper', v['col'], v['seal'], (P.zb, P.H / 2), wear=v['wear'], wet=v['wet']))
    # rig, root at the floor, two bend bones
    arm = bpy.data.armatures.new(f'{ch}.rig'); rig = link(bpy.data.objects.new(f'{ch}.rig', arm), cc)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    r = arm.edit_bones.new('root'); r.head = (0, 0, 0); r.tail = (0, 0.6, 0)
    lo = arm.edit_bones.new('lower'); lo.head = (0, 0, 0); lo.tail = (0, 0, P.H * 0.5); lo.parent = r
    up = arm.edit_bones.new('upper'); up.head = (0, 0, P.H * 0.5); up.tail = (0, 0, P.H); up.parent = lo; up.use_connect = True
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
    gl = body.vertex_groups.new(name='lower'); gu = body.vertex_groups.new(name='upper')
    for vt in body.data.vertices:
        t = min(1, max(0, (vt.co.z - P.H * 0.3) / (P.H * 0.4))); t = t * t * (3 - 2 * t)
        gl.add([vt.index], 1 - t, 'REPLACE'); gu.add([vt.index], t, 'REPLACE')
    body.parent = rig
    am = body.modifiers.new('rig', 'ARMATURE'); am.object = rig
    body.modifiers.move(len(body.modifiers) - 1, 0)
    # faces
    mats = face_mats()
    fc = (0.0, P.H * 0.6)
    rig['expressions'] = ','.join(faces)
    for e in faces:
        for o in build_face(P, ch, e, cc, mats, fc, v):
            o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'upper'
            # bone parenting measures from the bone tail, keep the rest placement
            bn = rig.data.bones['upper']
            o.matrix_parent_inverse = (bn.matrix_local @ Matrix.Translation((0, bn.length, 0))).inverted()
            o['expr'] = e
            if not L['flat'] and o.data.shape_keys is None and len(o.data.vertices) > 30:
                pass
            for p in o.data.polygons: p.use_smooth = not L['flat']
    rig.location = loc; rig.rotation_euler = rot; rig.scale = (scale,) * 3
    rig['height'] = P.H; rig['variant'] = variant
    set_expression(rig, expr)
    return rig

def parts(rig):
    return [o for o in rig.children if 'expr' in o]

def set_expression(rig, expr, frame=None):
    for o in parts(rig):
        hide = o['expr'] != expr
        o.hide_render = hide; o.hide_viewport = hide
        if frame is not None: o.keyframe_insert('hide_render', frame=frame); o.keyframe_insert('hide_viewport', frame=frame)
    rig['expr'] = expr

def pose(rig, lean=0.0, lean_fwd=0.0, squash=1.0, blink=0.0, frame=None):
    """lean and lean_fwd in degrees, squash < 1 squashes down and widens, > 1 stretches. blink 0..1."""
    pb = rig.pose.bones
    for b in ('lower', 'upper'):
        pb[b].rotation_euler = (math.radians(lean_fwd) / 2, 0, -math.radians(lean) / 2)   # bones point up, so bone Z is the side lean axis
    w = 1 / math.sqrt(squash)
    pb['root'].scale = (w, w, squash)
    for o in parts(rig):
        if o.data.shape_keys: o.data.shape_keys.key_blocks['blink'].value = blink
    if frame is not None:
        for b in ('lower', 'upper'): pb[b].keyframe_insert('rotation_euler', frame=frame)
        pb['root'].keyframe_insert('scale', frame=frame)
        for o in parts(rig):
            if o.data.shape_keys: o.data.shape_keys.key_blocks['blink'].keyframe_insert('value', frame=frame)

# ---------------- the tin ----------------
def _field(h, w, cell, seed):
    """Smooth random field in -1..1 (upsampled noise)."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(seed)
    small = rng.standard_normal((max(2, h // cell), max(2, w // cell))).astype('float32')
    small = (small - small.min()) / (small.max() - small.min()) * 255
    im = Image.fromarray(small.astype('uint8')).resize((w, h), Image.BICUBIC)
    return np.asarray(im, dtype='float32') / 127.5 - 1

def brush_word(text, height, seed=5, drips=4, bold=0):
    """Red brush lettering drawn here, not a font copy. A heavy italic is laid down letter by letter with a hand
    jitter, then the edges are roughened, dry brush gaps are dragged through the strokes, and drips and splatter
    are added. Returns an RGBA image of the word."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
    rnd = random.Random(seed)
    f = ImageFont.truetype(BRUSH_FONT, height)
    pad = int(height * 0.5)
    W = int(sum(f.getlength(ch) for ch in text) * 1.1) + pad * 2; H = int(height * 1.9) + pad
    m = Image.new('L', (W, H), 0)
    x = pad
    for i, ch in enumerate(text):
        g = Image.new('L', (int(height * 1.6), int(height * 1.8)), 0)
        ImageDraw.Draw(g).text((height * 0.2, height * 0.1), ch, font=f, fill=255)
        g = g.rotate(rnd.uniform(-6, 6), resample=Image.BICUBIC, expand=False)
        dy = rnd.uniform(-0.05, 0.05) * height + (i * -0.04 * height)
        m.paste(255, (int(x - height * 0.2), int(pad * 0.6 + dy)), g)
        x += f.getlength(ch) * rnd.uniform(0.9, 0.97)
    if bold: m = m.filter(ImageFilter.MaxFilter(int(height * bold) * 2 + 1))   # chunkier strokes, more spray paint than type
    a = np.asarray(m, dtype='float32') / 255
    h, w = a.shape
    # rough edges, sample the mask through a wobbly displacement field
    dx = _field(h, w, 18, seed + 1) * height * 0.035 + _field(h, w, 5, seed + 2) * height * 0.01
    dy = _field(h, w, 18, seed + 3) * height * 0.035 + _field(h, w, 5, seed + 4) * height * 0.01
    yy, xx = np.mgrid[0:h, 0:w].astype('float32')
    sx = np.clip(xx + dx, 0, w - 1).astype(int); sy = np.clip(yy + dy, 0, h - 1).astype(int)
    a = a[sy, sx]
    # dry brush streaks, long thin gaps dragged along a slight diagonal
    rng = np.random.default_rng(seed + 9)
    st = Image.fromarray((rng.random((h // 18 + 1, 5)) * 255).astype('uint8')).resize((w, h), Image.BICUBIC)
    st = np.asarray(st.rotate(-8, resample=Image.BILINEAR), dtype='float32') / 255
    fade = np.clip((xx / w - 0.15) * 1.3, 0, 1) * 0.5 + 0.25
    gaps = np.clip((st - (1 - 0.16 * fade)) * 12, 0, 1) * 0.0   # streaks off, they read as glitches on the lid
    edge = np.asarray(Image.fromarray((a * 255).astype('uint8')).filter(ImageFilter.MinFilter(9)), dtype='float32') / 255
    a = a * (1 - gaps * (1 - edge * 0.6))
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'))
    out = ImageOps.expand(out, border=(0, 0, 0, int(height * 0.6)), fill=0)   # room under the letters for drips
    d = ImageDraw.Draw(out)
    # drips from the bottoms of a few strokes
    cols = np.where(a[int(h * 0.62):int(h * 0.8)].sum(0) > 2)[0]
    for k in range(drips):
        if len(cols) == 0: break
        cx = int(rnd.choice(cols)); col = a[:, cx]; ys = np.where(col > 0.5)[0]
        if len(ys) == 0: continue
        y0 = int(ys.max()); ln = rnd.uniform(0.18, 0.45) * height; r = rnd.uniform(0.035, 0.05) * height
        d.rounded_rectangle((cx - r, y0 - r, cx + r, y0 + ln), radius=r, fill=255)
        d.ellipse((cx - r * 1.5, y0 + ln - r * 1.2, cx + r * 1.5, y0 + ln + r * 1.8), fill=255)
    # splatter
    for k in range(40):
        px = rnd.uniform(0.05, 0.95) * w; py = rnd.uniform(0.15, 0.85) * h; s = rnd.uniform(0.004, 0.018) * height
        if a[int(py), int(px)] > 0.1 or rnd.random() < 0.5: continue
        d.ellipse((px - s, py - s, px + s, py + s), fill=255)
    alpha = out.filter(ImageFilter.GaussianBlur(0.8))
    red = Image.new("RGBA", out.size, (205, 0, 28, 255)); red.putalpha(alpha)
    return red

def make_label(path, name=None, flavor=None, size=2048):
    """Original label for the parody tin. Bright white lid, the name big in red spray paint lettering drawn here
    (chunky slanted strokes, rough edges, drips, a dark red drop shadow), and a small icy blue flavor tag under it.
    No real brand's letterforms, layout, strength text or boxed script."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    name = name or LABEL_NAME; flavor = flavor or LABEL_FLAVOR
    S = size; im = Image.new('RGBA', (S, S), (250, 250, 248, 255)); d = ImageDraw.Draw(im)
    c = S / 2
    def crop(im_, pad=14):
        x0, y0, x1, y1 = im_.getchannel('A').point(lambda a: 255 if a > 40 else 0).filter(ImageFilter.MinFilter(int(S * 0.0075) * 2 + 1)).getbbox()
        return im_.crop((max(0, x0 - pad), max(0, y0 - pad), min(im_.width, x1 + pad), min(im_.height, y1 + pad)))
    word = crop(brush_word(name, int(S * 0.24), drips=7, bold=0.035))
    tw = S * 0.86; word = word.resize((int(tw), int(word.height * tw / word.width)), Image.LANCZOS)
    word = crop(word.rotate(10, resample=Image.BICUBIC, expand=True))
    wx = int(c - word.width / 2); wy = int(c - word.height / 2 - S * 0.07)
    shadow = Image.new('RGBA', word.size, (105, 0, 18, 255)); shadow.putalpha(word.getchannel('A'))
    im.alpha_composite(shadow, (wx + int(S * 0.012), wy + int(S * 0.014)))
    im.alpha_composite(word, (wx, wy))
    # icy flavor tag under the name
    f2 = ImageFont.truetype(FONT, int(S * 0.062))
    tw2 = d.textlength(flavor, font=f2); pw = tw2 + S * 0.11; ph = S * 0.095; py = wy + word.height + S * 0.05
    ice = (60, 190, 255); deep = (255, 255, 255)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((c - pw / 2, py, c + pw / 2, py + ph), radius=ph / 2, fill=ice)
    d.text((c - tw2 / 2, py + ph * 0.12), flavor, font=f2, fill=deep)
    for sx in (-1, 1):
        x0 = c + sx * (pw / 2 + S * 0.04); y0 = py + ph / 2; r = S * 0.02
        for k in range(3):
            a = k * math.pi / 3
            d.line((x0 - r * math.cos(a), y0 - r * math.sin(a), x0 + r * math.cos(a), y0 + r * math.sin(a)), fill=ice, width=int(S * 0.007))
    im.convert('RGB').save(path); return path

def disc_texture_mat(name, img_path, R):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes; Lk = nt.links.new
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / (2 * R), 1 / (2 * R), 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    tx = N.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(img_path); tx.extension = 'CLIP'
    Lk(tc.outputs['Object'], mp.inputs['Vector']); Lk(mp.outputs['Vector'], tx.inputs['Vector']); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.5   # keeps the red from washing out under AgX
    Lk(tx.outputs['Color'], hs.inputs['Color']); Lk(hs.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = L['rough'] * 0.8
    if L['coat']: b.inputs['Coat Weight'].default_value = L['coat']; b.inputs['Coat Roughness'].default_value = L['coatR']
    return m

def lathe(name, prof, coll, seg=None):
    """Revolve a (r, z) profile around z. Closed at r=0 points."""
    seg = seg or (96 if not L['flat'] else 24)
    verts = []; faces = []
    n = len(prof)
    for j in range(seg):
        a = 2 * math.pi * j / seg
        for r, z in prof: verts.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(seg):
        j2 = (j + 1) % seg
        for i in range(n - 1):
            faces.append((j * n + i, j2 * n + i, j2 * n + i + 1, j * n + i + 1))
    return mesh_obj(name, verts, faces, coll)

def corner_arc(cx, cz, r, a0, a1, steps=6):
    """Points along a quarter round corner of a lathe profile (angles in degrees, 0 = +r direction)."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
            for i in range(steps + 1)]

def ring_prof(pts, steps=3):
    """Round a polyline profile a little by inserting points near corners (keeps lathe meshes clean)."""
    out = []
    for i, p in enumerate(pts):
        out.append(p)
    return out

TIN_R = 3.4          # outer radius of the base, pouch H about 3 so the tin is about 2.3 pouch lengths across
def make_tin(name='tin', coll=None, label_png=None, lid_open=0.0, n_pouches=13, faces=True, lid_flip=False, fill=True,
             loc=(0, 0, 0)):
    """Base on z=0. lid_open 0 closed, 1 lifted and tilted back on its hinge side. Returns (base_obj, lid_empty)."""
    coll = coll or bpy.context.scene.collection
    cc = bpy.data.collections.new(name); coll.children.link(cc)
    white = mat(f'{name}.plastic', (1.0, 1.0, 0.99), rough=0.32 if not L['flat'] else 0.8)
    inner = mat(f'{name}.inner', (0.90, 0.90, 0.88), rough=0.35 if not L['flat'] else 0.85)
    R = TIN_R; Hb = 1.05; w = 0.14; fl = 0.12
    # base, a shallow cup with a rounded bottom edge and a slim snap ridge
    # straight wall, small round edges, so it reads as a hard plastic puck and not a cushion
    rb = 0.14
    prof = ([(0.0, 0.0), (R - rb - 0.01, 0.0)] + corner_arc(R - rb, rb, rb, -90, 0)[1:] +
            [(R, rb + 0.02), (R, rb + 0.05), (R, Hb - 0.28), (R, Hb - 0.25), (R - 0.03, Hb - 0.22), (R - 0.05, Hb - 0.15),
             (R - 0.05, Hb), (R - w, Hb), (R - w, fl + 0.08), (R - w - 0.08, fl), (0.0, fl)])
    base = lathe(f'{name}.base', prof, cc); finish(base, white, sub=0)
    # inner floor tint
    fl_o = lathe(f'{name}.floor', [(0.0, fl + 0.002), (R - w - 0.06, fl + 0.002)], cc); finish(fl_o, inner, sub=0)
    pouches = []
    if fill:
        rnd = random.Random(11)
        n_out = max(1, n_pouches - 3)
        spots = [(2 * math.pi * k / n_out + 0.1, 2.3, 0.0) for k in range(n_out)] + \
                [(2 * math.pi * k / 3 + 0.6, 0.72, 0.1) for k in range(min(3, n_pouches - n_out))]
        for k, (a, r0, zo) in enumerate(spots):
            v = 'extra'
            rig = make_pouch(f'{name}.p{k}', v, cc, expr='sleeping' if faces else 'calm', faces=('sleeping', 'calm', 'scared') if faces else ('calm',))
            ph = rig['height']
            # lie flat and face up, end to end around the wall like in a real tin, each one a little raised at one end
            # so they overlap like shingles, rolled slightly toward the middle so the faces read from above
            rig.rotation_euler = (0, 0, 0)
            M = (Matrix.Translation((r0 * math.cos(a), r0 * math.sin(a), fl + 0.36 + zo)) @ Matrix.Rotation(a, 4, 'Z')
                 @ Matrix.Rotation(math.radians(9), 4, 'X') @ Matrix.Rotation(-math.radians(14), 4, 'Y')
                 @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
            rig.matrix_world = M
            rig.scale = (0.72, 0.72, 0.72)
            pose(rig, blink=0.0)
            pouches.append(rig)
            if not faces:
                for o in parts(rig): o.hide_render = True; o.hide_viewport = True
    # lid
    lid = bpy.data.objects.new(f'{name}.lid', None); link(lid, cc)
    Rl = R + 0.06; Hl = 0.58; tw = 0.1
    rl = 0.16
    lprof = ([(0.0, Hl), (Rl - rl - 0.01, Hl)] + corner_arc(Rl - rl, Hl - rl, rl, 90, 0)[1:] +
             [(Rl, Hl - rl - 0.02), (Rl, Hl - rl - 0.05), (Rl, 0.06), (Rl, 0.03), (Rl - 0.02, 0.0), (Rl - tw, 0.0), (Rl - tw, Hl - tw), (0.0, Hl - tw)])
    lo = lathe(f'{name}.lidshell', lprof, cc); finish(lo, white, sub=0); lo.parent = lid
    # label disc set slightly into the lid top, with a thin raised rim around it
    lab_r = R * 0.86
    plate = lathe(f'{name}.label', [(0.0, Hl + 0.004), (lab_r, Hl + 0.004)], cc, seg=128)
    plate.data.materials.append(disc_texture_mat(f'{name}.labelmat', label_png, lab_r)); plate.parent = lid
    for p in plate.data.polygons: p.use_smooth = True
    rim = lathe(f'{name}.labelrim', [(lab_r - 0.02, Hl), (lab_r, Hl + 0.035), (lab_r + 0.06, Hl + 0.035), (lab_r + 0.09, Hl)], cc)
    finish(rim, white, sub=0); rim.parent = lid
    # under lid compartment, a cover disc with a crescent slot near one edge
    cov = mat(f'{name}.cover', (0.30, 0.76, 1.0), rough=0.3 if not L['flat'] else 0.85)
    cr = Rl - tw - 0.04; cz = Hl - tw - 0.32
    cvr = lathe(f'{name}.cover', [(0.0, cz), (cr, cz), (cr, Hl - tw), (cr - 0.06, Hl - tw), (cr - 0.06, cz + 0.06), (0.0, cz + 0.06)], cc); finish(cvr, cov, sub=0, smooth=False); cvr.parent = lid
    # slot, cut with a boolean box near the edge, so the compartment reads as a pocket
    slot = bpy.data.objects.new(f'{name}.slotcut', bpy.data.meshes.new('slotcut')); link(slot, cc)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(slot.data); bm.free()
    slot.scale = (2.2, 0.22, 0.4); slot.location = (0, cr - 0.55, cz); slot.parent = lid
    slot.hide_render = True; slot.hide_viewport = True
    bo = cvr.modifiers.new('slot', 'BOOLEAN'); bo.object = slot; bo.operation = 'DIFFERENCE'
    # a little thumb tab on the cover so you can see it is a separate part
    tab = lathe(f'{name}.tab', [(0.0, cz - 0.04), (0.35, cz - 0.04), (0.38, cz)], cc); finish(tab, cov, sub=0, smooth=False)
    tab.location = (0, -cr * 0.55, 0); tab.parent = lid
    # place the lid
    if lid_flip:
        lid.matrix_world = Matrix.Translation((R * 2.35, 0.2, Hl)) @ Matrix.Rotation(math.pi, 4, 'X')
    elif lid_open > 0:
        hinge = Vector((0, R + 0.1, Hb))
        lid.matrix_world = (Matrix.Translation(hinge) @ Matrix.Rotation(-math.radians(105 * lid_open), 4, 'X')
                            @ Matrix.Translation((0, -(R + 0.1), -0.05)))
    else:
        lid.location = (0, 0, Hb - 0.22)
    root = bpy.data.objects.new(f'{name}.root', None); link(root, cc)
    for o in (base, fl_o, lid):
        o.parent = root
    for rig in pouches: rig.parent = root; rig.matrix_parent_inverse = Matrix.Identity(4)
    root.location = loc
    return root, lid, pouches

# ---------------- stage, lights, camera ----------------
def new_scene(samples=64, res=(1080, 1350)):
    bpy.ops.wm.read_factory_settings(use_empty=True); _shared.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.denoising_quality = 'BALANCED'  # Dec 20 2026, owner approved, 7.9 s vs 17.5 s a frame, same look
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = L.get('vt', 'AgX'); sc.view_settings.look = L['look']; sc.view_settings.exposure = L.get('exposure', 0.0)
    sc.cycles.max_bounces = 8
    return sc

def stage(sc, bg=None, floor_gloss=True):
    bg = bg or L['bg']
    me = bpy.data.meshes.new('cyc'); bm = bmesh.new(); prof = []
    for i in range(37): prof.append((-14 + i * 0.5, 0.0))
    Rr = 5.0
    for i in range(1, 25): t = i / 24 * math.pi / 2; prof.append((4.0 + Rr * math.sin(t), Rr - Rr * math.cos(t)))
    for i in range(1, 15): prof.append((9.0, 5.0 + i))
    rows = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (-24, 24)]
    for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me); o = bpy.data.objects.new('cyc', me); sc.collection.objects.link(o)
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(mat('cyc', bg, rough=0.55 if floor_gloss and not L['flat'] else 0.9, coat=0.15 if floor_gloss and not L['flat'] else 0.0))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']
    # the backdrop stays vivid to the camera but bounces no colored light, so whites stay white
    o.visible_diffuse = False; o.visible_glossy = False
    b.inputs['Color'].default_value = (0.92, 0.94, 1.0, 1); b.inputs['Strength'].default_value = 0.55
    return o

def area(sc, loc, target, E, size, col=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = E; l.size = size; l.color = col
    o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o

def lights(sc, target=(0, 0, 1.5), scale=1.0):
    t = Vector(target)
    area(sc, t + Vector((-4, -6, 5)) * scale, t, 1150 * scale ** 2, 4 * scale, (1, 0.95, 0.88))
    area(sc, t + Vector((3, 5, 8)) * scale, t, 650 * scale ** 2, 3 * scale, (1.0, 0.75, 0.85))
    f = area(sc, t + Vector((0, -10, 1.0)) * scale, t, 220 * scale ** 2, 6 * scale); f.visible_camera = False; f.visible_glossy = False

def camera(sc, loc, target, lens=50, fstop=6.0):
    cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    cam.lens = lens; cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop
    tg = bpy.data.objects.new('camt', None); sc.collection.objects.link(tg); tg.location = target; cam.dof.focus_object = tg
    d = Vector(target) - Vector(loc); co.location = loc; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return co

def render(sc, out):
    sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)

# ---------------- shots ----------------
def shot(name, out, samples, res):
    if name.startswith('turn_'):
        ch = name[5:]
        sc = new_scene(samples, (int(1600 * res), int(1000 * res))); stage(sc)
        for i, yaw in enumerate((0, -40, -90, 180)):
            make_pouch(f'{ch}{i}', ch, expr=dict(sarge='flat', dave='scared').get(ch, 'calm'), loc=(-4.2 + 2.8 * i, 0, 0), rot=(0, 0, math.radians(yaw)))
        lights(sc, (0, 0, 1.5), 1.4); camera(sc, (0, -16.5, 3.2), (0, 0, 1.45), lens=50, fstop=16)
    elif name == 'faces':
        sc = new_scene(samples, (int(1800 * res), int(900 * res))); stage(sc)
        for i, e in enumerate(EXPRS):
            make_pouch(f'rk{i}', 'rookie', expr=e, loc=(-5.5 + 2.2 * i, 0, 0))
        lights(sc, (0, 0, 1.5), 1.6); camera(sc, (0, -19.5, 2.6), (0, 0, 1.4), lens=50, fstop=16)
    elif name == 'lineup':
        sc = new_scene(samples, (int(1500 * res), int(1100 * res))); stage(sc)
        make_pouch('Sarge', 'sarge', expr='flat', loc=(-2.6, 0, 0), rot=(0, 0, math.radians(14)))
        make_pouch('Rookie', 'rookie', expr='calm', loc=(0, -0.3, 0))
        make_pouch('Dave', 'dave', expr='scared', loc=(2.7, 0, 0), rot=(0, 0, math.radians(-14)))
        lights(sc, (0, 0, 1.5), 1.2); camera(sc, (0, -12.5, 2.6), (0, 0, 1.45), lens=50, fstop=16)
    elif name == 'rig':
        sc = new_scene(samples, (int(1600 * res), int(1000 * res))); stage(sc)
        for i, (e, kw) in enumerate((('calm', {}), ('scared', dict(squash=0.78)), ('relieved', dict(squash=1.12)),
                                     ('calm', dict(lean=16)), ('calm', dict(blink=1.0)))):
            rg = make_pouch(f'rg{i}', 'rookie', expr=e, loc=(-5.6 + 2.8 * i, 0, 0)); pose(rg, **kw)
        lights(sc, (0, 0, 1.5), 1.5); camera(sc, (0, -20.5, 3.0), (0, 0, 1.45), lens=50, fstop=16)
    elif name in ('tin_closed', 'tin_open', 'tin_lid'):
        sc = new_scene(samples, (int(1400 * res), int(1400 * res))); stage(sc)
        lab = os.path.join('/tmp', 'tin_label.png'); make_label(lab)
        if name == 'tin_closed':
            make_tin(label_png=lab, fill=False)
            lights(sc, (0, 0, 1), 1.5); camera(sc, (0, -13.4, 6.2), (0, 0, 0.5), lens=55, fstop=16)
        elif name == 'tin_open':
            root, lid, _ = make_tin(label_png=lab, lid_open=1.0)
            for o in [lid] + list(lid.children_recursive): o.hide_render = True   # lid is off for this shot, tin_lid shows it
            lights(sc, (0, 0, 1), 1.5); camera(sc, (0, -9.5, 11.0), (0, 0.2, 0.6), lens=46, fstop=16)
        else:
            root, lid, _ = make_tin(label_png=lab, lid_flip=True, fill=True, faces=True)
            # one used pouch poking out of the compartment slot
            lights(sc, (3.9, 0, 1), 1.8); camera(sc, (4.0, -15.0, 11.0), (4.0, 0.3, 0.5), lens=33, fstop=16)
    elif name == 'blend':
        new_scene(32)
        for v, x in (('sarge', -2.8), ('rookie', 0), ('dave', 2.8)):
            make_pouch(v.capitalize(), v, loc=(x, 0, 0))
        lab = os.path.join(HERE, 'label.png')
        make_tin(label_png=lab, fill=True, loc=(0, 8, 0))
        bpy.ops.wm.save_as_mainfile(filepath=out)
        return
    render(bpy.context.scene, out)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if a:
        if len(a) > 4: set_look(a[4])
        shot(a[0], a[1], int(a[2]) if len(a) > 2 else 64, float(a[3]) if len(a) > 3 else 1.0)
