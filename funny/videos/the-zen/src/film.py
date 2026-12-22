"""The Zen (standalone, Dec 22 2026). A calm new pouch drops into the Pedro tin and Kevin has a bad time.
usage: film.py -- out_dir samples res_pct.  env FRAMES=1,50, CHECK=1 contact check, SHOT=name forces a camera."""
import sys, os, json, math, random
sys.path.insert(0, '/tmp/kit/docs/tin'); sys.path.insert(0, '/tmp/kit2')
import bpy, bmesh
from mathutils import Vector, Matrix
import cast2, cast
HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[sys.argv.index('--') + 1:]
out_dir, samples, res = a[0], int(a[1]), int(a[2])
TL = json.load(open(os.path.join(HERE, 'TIMELINE.json'))); FPS = TL['fps']; NF = int(math.ceil(TL['length'] * FPS)); L_ = TL['lines']
os.makedirs(out_dir, exist_ok=True)
def T(f): return (f - 1) / FPS
def cl(k): return max(0.0, min(1.0, k))
def smooth(k): k = cl(k); return k * k * (3 - 2 * k)
def ev(n): return TL['events'][n]
def ramp(t, a_, b_): return smooth((t - ev(a_)) / (ev(b_) - ev(a_)))
def lerp(a_, b_, k): return a_ + (b_ - a_) * k
def yaw_to(p, q): d = Vector(q[:2]) - Vector(p[:2]); return math.atan2(d.x, -d.y)

sc = cast.new_scene(samples, (1080, 1920)); sc.render.resolution_percentage = res; sc.cycles.denoising_quality = 'BALANCED'
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.render.use_persistent_data = True
mat = cast.mat; lin = cast.lin
C = bpy.data.collections.new('SET'); sc.collection.children.link(C)
def into(o):
    for u in list(o.users_collection): u.objects.unlink(o)
    C.objects.link(o); return o
def smooth_(o):
    for p in o.data.polygons: p.use_smooth = True
    return o
def boxo(name, size, loc, m, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True); o.location = loc
    if bevel: bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    o.data.materials.append(m); into(smooth_(o)); o.parent = parent; return o
rng = random.Random(4)
# =============================== cast ===============================
V = cast.VARIANTS; SC = 0.85
EX_ = ('stern', 'stern_o', 'nervous', 'nervous_o', 'deadpan', 'deadpan_o', 'resigned', 'curious', 'curious_o', 'grim', 'grim_o', 'alarm', 'alarm_o')
XF_ = ('nervous', 'deadpan', 'alarm', 'calm')
ZX_ = ('smug', 'smug_o', 'nervous', 'nervous_o', 'curious', 'curious_o')
V['zen'] = dict(col=(0.95, 0.985, 1.0), seal=(0.74, 0.90, 0.98), W=1.02, H=2.12, T=0.50, wrinkle=0.0, wear=0.0, wet=0.0, eye=0.078, eyesp=0.90, brow_w=0.8, brow_t=0.7, brow_z=0.03, fs=1.42)
P = {nm: cast.make_pouch(nm, var, coll=C, expr='nervous', faces=fc, scale=SC) for nm, var, fc in
     (('sarge', 'sarge', EX_), ('rookie', 'rookie', EX_), ('dave', 'dave', EX_), ('zen', 'zen', ZX_))}
def dark(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.45; return m
_dm = dark('mouth_open', (0.045, 0.006, 0.01)); _dt = dark('tongue_dark', (0.32, 0.04, 0.07))
for _p in P.values():
    for _o in cast.parts(_p):
        if (str(_o.get('expr', '')).endswith('_o') or _o.get('expr') in ('curious', 'alarm')) and _o.type == 'MESH':
            if 'mouth' in _o.name: _o.data.materials.clear(); _o.data.materials.append(_dm)
            elif 'tongue' in _o.name: _o.data.materials.clear(); _o.data.materials.append(_dt)
HN = {nm: 3 + 7 * i for i, nm in enumerate(P)}
def empty_mesh(name, m, par=None):
    o = bpy.data.objects.new(name, bpy.data.meshes.new(name)); o.data.materials.append(m); C.objects.link(o); o.parent = par; return o
_ico = bmesh.new(); bmesh.ops.create_icosphere(_ico, subdivisions=2, radius=1.0); ICV = [v.co.copy() for v in _ico.verts]; ICF = [[v.index for v in f.verts] for f in _ico.faces]
_ic1 = bmesh.new(); bmesh.ops.create_icosphere(_ic1, subdivisions=1, radius=1.0); I1V = [v.co.copy() for v in _ic1.verts]; I1F = [[v.index for v in f.verts] for f in _ic1.faces]
def balls(o, L, vs=ICV, fs=ICF):
    vv, ff = [], []
    for c, r in L:
        n = len(vv); c = Vector(c); r = Vector(r) if isinstance(r, (tuple, list)) else Vector((r, r, r))
        vv += [c + Vector((v.x * r.x, v.y * r.y, v.z * r.z)) for v in vs]; ff += [[i + n for i in f] for f in fs]
    m = o.data; m.clear_geometry(); m.from_pydata(vv, [], ff); m.update()
    for p in m.polygons: p.use_smooth = True
_ho = [None]
# =============================== Kevin, soft clay, late twenties, only his head is ever seen ===============================
# the pastor is a soft clay figure like the hand (owner asked for 3D on Dec 21), true to scale with it, head pivot at the neck
PAST = bpy.data.objects.new('kevin', None); C.objects.link(PAST)
HEAD = bpy.data.objects.new('pastor_head', None); C.objects.link(HEAD); HEAD.parent = PAST; HEAD.location = (0, 1.2, 30.0); HP0 = Vector((0, 1.2, 30.0))
def pmat(name, col, **k): k.setdefault('rough', 0.55); k.setdefault('coat', 0.05); return mat(name, col, **k)
pskin = pmat('pskin', (0.93, 0.70, 0.56), bump=0.05, bscale=1.2); plid = pmat('plid', (0.86, 0.61, 0.48)); phair = pmat('phair', (0.33, 0.19, 0.11), bump=0.03, bscale=1.5); robe = pmat('robe', (0.25, 0.42, 0.36), rough=0.75, coat=0.0, bump=0.06, bscale=1.0)
eyew = pmat('eyew', (0.98, 0.98, 0.97), rough=0.25, coat=0.4); inkm = pmat('inkm', (0.05, 0.04, 0.05), rough=0.3, coat=0.4); lipm = pmat('lipm', (0.78, 0.47, 0.40)); mouthm = dark('pmouth', (0.045, 0.006, 0.012)); tongm = pmat('ptong', (0.80, 0.32, 0.34)); blush = pmat('blush', (0.93, 0.66, 0.54))
frame_m = pmat('frames', (0.12, 0.09, 0.09), rough=0.3, coat=0.4); stolem = pmat('stole', (0.46, 0.20, 0.54), rough=0.8, coat=0.0); goldm = mat('gold', (0.95, 0.70, 0.22), rough=0.3, coat=0.4); sweatm = pmat('sweatm', (0.40, 0.76, 0.98), rough=0.1, coat=0.8); white_m = pmat('collar', (0.97, 0.97, 0.95), rough=0.4)
def hmesh(name, m, par=HEAD): return empty_mesh(name, m, par)
HC0, HR = Vector((0, 0, 40.0)), (6.7, 6.4, 8.0)
def headp(n):
    """Unit direction to a point on the clay head, a bit square in the jaw with a soft chin."""
    x, y, z = n; w = 1 + 0.07 * max(0, -z) * (1 - abs(z)) * 3 + 0.03 * math.sin(5 * x + 2 * z) * 0.4; return Vector((HR[0] * x * w, HR[1] * y * (1 + 0.05 * max(0, -z)), HR[2] * z)) + HC0
_h = bmesh.new(); bmesh.ops.create_icosphere(_h, subdivisions=5, radius=1.0); HV = [headp(v.co.normalized()) for v in _h.verts]; HF = [[v.index for v in f.verts] for f in _h.faces]
from mathutils.bvhtree import BVHTree
HB = BVHTree.FromPolygons(HV, HF)
def fy(x, z, off=0.0):
    h = HB.ray_cast(Vector((x, -40, z)), Vector((0, 1, 0)))[0]; return (h.y if h else -1.0) - off
PH_ = hmesh('p_head', pskin); PH_.data.from_pydata([v - HP0 for v in HV], [], HF); smooth_(PH_); PH_.shape_key_add(name='Basis')
MZ = 35.6
sk = PH_.shape_key_add(name='open'); sb = PH_.shape_key_add(name='bulge')
for i, v in enumerate(HV):
    d = smooth((MZ + 0.4 - v.z) / 3.2) * (1.0 if v.y < 1 else max(0, 1 - (v.y - 1) / 4)); sk.data[i].co = v - HP0 + Vector((0, 0, -d))
    g = math.exp(-((v.x - 5.0) ** 2 + (v.y + 3.6) ** 2 + (v.z - 36.0) ** 2) / 3.4); sb.data[i].co = v - HP0 + Vector((1.0, -0.75, 0)).normalized() * 1.7 * g
def tube(o, pts, r):
    """Clay string through the points, points in pastor space."""
    L = []
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(p), Vector(q); n = max(1, int((q - p).length / (r * 0.35))); L += [(p.lerp(q, i / n) - HP0, r) for i in range(n)]
    balls(o, L + [(Vector(pts[-1]) - HP0, r)], I1V, I1F)
def blobp(name, c, r, m, rot=(0, 0, 0), par=HEAD, sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1.0); o = into(smooth_(bpy.context.object)); o.name = name; o.data.materials.append(m); o.parent = par; o.location = Vector(c) - (HP0 if par is HEAD else Vector()); o.scale = r; o.rotation_euler = rot; return o
def remeshed(o, vox, it=5): a_ = o.modifiers.new('rm', 'REMESH'); a_.mode = 'VOXEL'; a_.voxel_size = vox; a_.use_smooth_shade = True; b_ = o.modifiers.new('sm', 'SMOOTH'); b_.factor = 0.5; b_.iterations = it; return o
PBODY = [PH_]
for q in (-1, 1):
    PBODY += [blobp('ear', (q * 6.75, 0.4, 39.4), (0.75, 1.15, 1.75), pskin, (0, math.radians(q * 10), 0)), blobp('ear_in', (q * 7.15, -0.25, 39.4), (0.4, 0.7, 1.1), plid)]
    pass
PBODY += [blobp('nose', (0, fy(0, 38.2) - 0.25, 38.2), (0.95, 1.0, 1.15), pskin), blobp('nose_l', (-0.66, fy(0, 37.7) + 0.0, 37.75), (0.62, 0.70, 0.56), pskin), blobp('nose_r', (0.66, fy(0, 37.7) + 0.0, 37.75), (0.62, 0.70, 0.56), pskin)]
_r = random.Random(12)
def hairline(az):
    """Lowest hair height for an angle from the front, receding at the temples, a short sideburn, down to the neck at the back."""
    K = [(0, 44.6), (22, 44.5), (38, 44.2), (52, 43.6), (62, 42.0), (70, 39.4), (80, 38.9), (88, 40.9), (100, 40.2), (112, 36.5), (130, 35.0), (180, 34.6)]
    for (a0, z0), (a1, z1) in zip(K, K[1:]):
        if az <= a1: return lerp(z0, z1, smooth((az - a0) / (a1 - a0)))
    return K[-1][1]
def hair_mesh():
    """One smooth clay piece, the head surface lifted above the hairline, combed over from a side part with soft strand grooves."""
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=6, radius=1.0); vs = []
    for v in b.verts:
        n = v.co.normalized(); p = headp(n); az = math.degrees(abs(math.atan2(p.x, -p.y))); d = p.z - hairline(az); k = smooth((d + 0.12) / 0.75); top = smooth((n.z - 0.55) / 0.25)
        g = math.sin(2.1 * p.x + 0.9 * p.y + 1.3 * math.sin(p.y * 0.55)) * 0.6 + math.sin(1.7 * p.y - 1.2 * p.x + 2.0 * math.sin(p.x * 0.5)) * 0.4
        front = smooth((-p.y - 1.0) / 3.5) * smooth((p.z - 44.5) / 2.5); side = smooth((p.z - 41.0) / 4.0)
        lift = 0.45 + 0.75 * top + 0.75 * front + 0.34 * g * k * max(top, 0.55 * side)      # bed head, one piece, wide soft clumps
        vs.append(p + n * lerp(-0.45, lift, k) - HP0)
    fs = [[v.index for v in q.verts] for q in b.faces]; b.free(); o = hmesh('p_hair', phair); o.data.from_pydata(vs, [], fs); return smooth_(o)
HAIR = hair_mesh(); PBODY.append(HAIR)
EYE = {}; EX, EZ = 2.45, 40.5
for q, nm in ((-1, 'l'), (1, 'r')):
    y = fy(q * EX, EZ); rz = math.radians(q * 20)
    EYE[nm] = dict(white=blobp('eyew' + nm, (q * EX, y + 0.05, EZ), (1.22, 0.55, 1.35), eyew, (0, 0, rz)), pupil=blobp('pup' + nm, (q * EX, y - 0.50, EZ), (0.52, 0.16, 0.56), inkm, (0, 0, rz)), glint=blobp('gl' + nm, (q * EX - 0.18, y - 0.66, EZ + 0.2), (0.14, 0.06, 0.15), eyew),
                   lid=blobp('lid' + nm, (q * EX, y + 0.05, EZ), (1.32, 0.68, 1.45), plid, (0, 0, rz)), brow=hmesh('brow' + nm, phair), arc=hmesh('arc' + nm, inkm), ex=hmesh('ex' + nm, inkm))
    lv = EYE[nm]['lid'].data; b_ = bmesh.new(); b_.from_mesh(lv); bmesh.ops.bisect_plane(b_, geom=b_.verts[:] + b_.edges[:] + b_.faces[:], plane_co=(0, 0, 0.02), plane_no=(0, 0, 1), clear_inner=True); bmesh.ops.holes_fill(b_, edges=[e for e in b_.edges if e.is_boundary]); b_.to_mesh(lv); b_.free()
    tube(EYE[nm]['arc'], [(q * EX + 1.05 * math.cos(a_), y - 0.18 + 0.10 * abs(math.cos(a_)), EZ - 0.45 + 0.95 * math.sin(a_)) for a_ in [math.pi * k / 10 for k in range(11)]], 0.17)
    balls(EYE[nm]['ex'], [((q * EX + s_ * u - HP0.x, y - 0.25 - HP0.y, EZ + u - HP0.z), 0.17) for s_ in (-1, 1) for u in [-0.85 + 0.1 * k for k in range(18)]], I1V, I1F)
# age, soft creases pressed into the clay, bags under the eyes and jowls
AGE = []
MO, LIP_, TEE, TNG = hmesh('p_mouth', mouthm), hmesh('p_lip', lipm), hmesh('p_teeth', eyew), hmesh('p_tongue', tongm)
def build_mouth(op, smile):
    """Opening that hugs the face. op is its height in units, smile lifts the corners."""
    w = 2.25 - 0.10 * op; zt = lambda x: MZ + smile * (x / w) ** 2 + 0.10 * op; h = lambda x: op * math.sqrt(max(0, 1 - (x / w) ** 2)) ** 0.8; Y = lambda x, z: fy(x, min(z + 0.35 * op, MZ + 0.6) if z < MZ else z)
    N = 24; X = [-w + 2 * w * i / N for i in range(N + 1)]; vs, fs = [], []
    for x in X:
        for j in range(9): z = zt(x) - h(x) * j / 8; vs.append(Vector((x, Y(x, z) - 0.10, z)) - HP0)
    for i in range(N):
        for j in range(8): k = i * 9 + j; fs.append((k, k + 1, k + 10, k + 9))
    m = MO.data; m.clear_geometry(); m.from_pydata(vs, [], fs); m.update()
    up = [(x, Y(x, zt(x)) - 0.08, zt(x)) for x in X]; lo = [(x, Y(x, zt(x) - h(x)) - 0.08, zt(x) - h(x)) for x in X[::-1]]; tube(LIP_, up + lo if op > 0.12 else up, 0.20)
    if op > 0.5: k = min(1, op - 0.4); balls(TEE, [((x, Y(x, zt(x)) - 0.20, zt(x) - 0.20 - 0.22 * k), (0.30, 0.12, 0.24 * k)) for x in [-1.3 + 0.13 * i for i in range(21)]]); TEE.data.transform(Matrix.Translation(-HP0))
    if op > 1.2: balls(TNG, [((0, Y(0, zt(0) - op) + 0.02, zt(0) - op + 0.42), (1.35, 0.25, 0.42))]); TNG.data.transform(Matrix.Translation(-HP0))
    return op > 0.5, op > 1.2
# stubble, a darker tint pressed into the jaw, chin and upper lip
_at = PH_.data.color_attributes.new('stub', 'FLOAT_COLOR', 'POINT')
for i, v in enumerate(HV):
    az = math.degrees(abs(math.atan2(v.x, -v.y))); top_ = lerp(35.4, 39.0, smooth((az - 22) / 50)); s_ = smooth((top_ - v.z) / 1.1) * (1 - smooth((az - 88) / 14)) * smooth((v.z - 31.5) / 1.5)
    m_ = smooth((2.9 - abs(v.x)) / 0.7) * smooth((v.z - 35.7) / 0.5) * smooth((37.25 - v.z) / 0.5) * (v.y < 0); s_ = max(s_, m_); s_ *= 0.85 + 0.15 * math.sin(9 * v.x) * math.sin(8 * v.z); _at.data[i].color = (s_, s_, s_, 1)
_nt = pskin.node_tree; _b = _nt.nodes['Principled BSDF']; _mx = _nt.nodes.new('ShaderNodeMix'); _mx.data_type = 'RGBA'; _an = _nt.nodes.new('ShaderNodeAttribute'); _an.attribute_name = 'stub'
_S = [i for i in _mx.inputs if i.type == 'RGBA']; _S[0].default_value = _b.inputs['Base Color'].default_value; _S[1].default_value = (*lin((0.40, 0.29, 0.24)), 1); _nt.links.new(_an.outputs['Fac'], _mx.inputs['Factor']); _nt.links.new([o for o in _mx.outputs if o.type == 'RGBA'][0], _b.inputs['Base Color'])
_seg = lambda p, q, r, s_, n: [((Vector(p).lerp(Vector(q), i / n)), lerp(r, s_, i / n)) for i in range(n + 1)]
NECK = empty_mesh('k_neck', pmat('nskin', (0.90, 0.67, 0.53)), HEAD); balls(NECK, [(Vector(p) - HP0, q) for p, q in _seg((0, 1.4, 22), (0, 1.0, 35), 3.7, 3.5, 9)]); COL = empty_mesh('k_hood', robe, HEAD)
balls(COL, [(Vector((4.0 * math.cos(q * math.pi / 14), 1.4 + 4.0 * math.sin(q * math.pi / 14), 27.6)) - HP0, 1.35) for q in range(28)] + [(Vector(p) - HP0, q) for p, q in _seg((0, 1.4, 27), (0, 1.4, 25), 4.6, 4.7, 3)]); remeshed(COL, 0.35, 4)
PALL = [*PBODY, MO, LIP_, TEE, TNG, NECK, COL] + [o for e_ in EYE.values() for o in e_.values()]

FLZ = 0.0
sockw = pmat('sockw', (0.95, 0.94, 0.90), rough=0.95, coat=0.0, bump=0.15, bscale=1.5); sockr = pmat('sockr', (0.85, 0.22, 0.20), rough=0.95, coat=0.0)
sweat = pmat('sweat', (0.55, 0.56, 0.60), rough=0.95, coat=0.0, bump=0.12, bscale=1.0); fskin = pmat('fskin', (0.92, 0.73, 0.60), bump=0.04, bscale=0.8); toen = pmat('toen', (0.97, 0.82, 0.74), rough=0.35)
def group(n): o = bpy.data.objects.new(n, None); C.objects.link(o); return o
def part(n, m, par, L, vox=0.6, it=6): o = empty_mesh(n, m, par); balls(o, L); return remeshed(o, vox, it)
def ringl(cz, R, r, y=0.0, sq=1.0, n=30): return [((R * math.cos(q * 2 * math.pi / n), y + R * sq * math.sin(q * 2 * math.pi / n), cz), r) for q in range(n)]
def make_foot(q):
    g = group(f'foot{q}'); m = fskin if q < 0 else sockw
    L = _seg((0, 3.5, 5.4), (0, 1.5, 24), 5.4, 5.2, 12) + _seg((0, 4.0, 4.9), (0, -10, 6.4), 4.9, 5.6, 8) + _seg((0, 1, 11), (0, -12, 6.6), 5.2, 5.0, 8)
    L += [((x, -16.5 - 1.2 * q * x / 5, 4.4), (4.4, 7.0, 4.2)) for x in (-3.2, 0, 3.2)]
    if q < 0:      # bare foot, big toe on the inside (the feet face -y, so his right foot is at -x)
        part('foot_bare', m, g, L); T_ = [(4.6, -25.2, 2.9), (0.9, -25.6, 2.2), (-2.3, -24.6, 2.05), (-5.0, -22.9, 1.9), (-7.3, -20.4, 1.75)]
        part('toes', m, g, [e for x, y, r in T_ for e in _seg((x * 0.85, y + 6, 3.4), (x, y, r + 0.1), r * 0.95, r, 4)], 0.4, 3)
        for k, (x, y, r) in enumerate(T_): blobp(f'nail{k}', (x, y - r * 0.55, r + 0.1 + r * 0.72), (r * 0.6, r * 0.55, r * 0.24), toen, (math.radians(38), 0, 0), par=g)
    else:
        part('foot_sock', m, g, L + [((0, -22, 4.0), (5.8, 5.0, 3.9))]); part('sock_toe', sockr, g, [((0, -23.2, 4.05), (5.7, 4.6, 4.05))], 0.5, 3)
        for z in (14.2, 17.6): part(f'stripe{z}', sockr, g, ringl(z, 5.0, 0.95, 2.2 - 0.04 * z), 0.4, 2)
    part('leg', sweat, g, _seg((0, 1.6, 27), (0, 1.0, 100), 7.7, 8.0, 36), 0.9, 4); part('cuff', sweat, g, ringl(22.2, 5.4, 1.5, 1.7) + ringl(24.2, 6.0, 1.7, 1.7), 0.5, 3); return g
FOOT = {q: make_foot(q) for q in (-1, 1)}
HAND = group('hand'); kslv = pmat('kslv', (0.25, 0.42, 0.36), rough=0.8, coat=0.0, bump=0.08, bscale=3)
HM = remeshed(empty_mesh('hand_skin', fskin, HAND), 0.10, 7); HS = remeshed(empty_mesh('hand_sleeve', kslv, HAND), 0.14, 4)
def bones(o):
    """Pinch point at the origin, thumb on -x, index on +x, the other fingers further along +y. o is how far the pinch is open."""
    g = 0.05 + 0.62 * o; r = 0.47
    th = [((-g - r, 0, 0.10), r), ((-g - r - 0.75, 0.15, 1.45), 0.56), ((-1.35 - 0.3 * o, 0.7, 3.1), 0.72), ((-0.4, 1.5, 4.7), 1.0)]
    ix = [((g + r, 0, 0.05), r), ((g + r + 0.85, 0.05, 1.35), 0.52), ((1.75 + 0.3 * o, 0.25, 2.9), 0.58), ((1.0, 0.7, 4.7), 0.72)]
    md = [((0.95 + g, 1.12, 1.15), 0.47), ((1.95 + g, 1.12, 2.15), 0.53), ((2.0 + 0.3 * o, 1.3, 3.1), 0.6), ((1.1, 1.6, 4.9), 0.75)]
    rg = [((1.05 + g, 2.18, 2.35), 0.44), ((2.0 + g, 2.15, 3.0), 0.5), ((1.95 + 0.3 * o, 2.25, 3.3), 0.56), ((1.0, 2.5, 5.0), 0.72)]
    pk = [((1.0 + g, 3.12, 2.7), 0.38), ((1.8 + g, 3.08, 3.3), 0.42), ((1.75 + 0.2 * o, 3.1, 3.6), 0.47), ((0.8, 3.2, 5.1), 0.62)]
    pl = [((0.4, 1.4, 5.1), 1.1), ((0.3, 2.5, 5.3), 1.1), ((0.2, 2.1, 6.6), 1.45), ((0.1, 2.4, 8.4), 1.35), ((0.0, 2.8, 12.0), 1.35), ((0.0, 3.2, 17.0), 1.45)]
    return [th, ix, md, rg, pk, pl]
_ico = bmesh.new(); bmesh.ops.create_icosphere(_ico, subdivisions=2, radius=1.0); ICV = [v.co.copy() for v in _ico.verts]; ICF = [[v.index for v in f.verts] for f in _ico.faces]
_ic1 = bmesh.new(); bmesh.ops.create_icosphere(_ic1, subdivisions=1, radius=1.0); I1V = [v.co.copy() for v in _ic1.verts]; I1F = [[v.index for v in f.verts] for f in _ic1.faces]
def build_hand(o):
    o = round(o, 2)
    if _ho[0] == o: return
    _ho[0] = o; B = bones(o); L = []
    for ch in B:
        for (p, r), (q, s) in zip(ch, ch[1:]):
            p, q = Vector(p), Vector(q); n = max(2, int((q - p).length / (0.3 * min(r, s))))
            L += [(p.lerp(q, i / n), lerp(r, s, i / n)) for i in range(n + 1)]
    balls(HM, L)
    a_, b_ = Vector((0.1, 2.45, 8.9)), Vector((0.0, 3.4, 23.0)); S_ = [(a_.lerp(b_, i / 28), 1.72 + 0.05 * (i % 2)) for i in range(29)] + [((a_ + Vector((1.62 * math.cos(q * 0.45), 1.62 * math.sin(q * 0.45), 0.05))), 0.3) for q in range(14)]
    balls(HS, S_)
PANTS = remeshed(empty_mesh('k_pants', sweat), 0.95, 5); TOP = remeshed(empty_mesh('k_top', robe), 0.95, 5)
def make_palm(q):
    g = group(f'palm{q}'); L = [((0, 0, 2.6), (5.2, 5.6, 2.5))] + _seg((0, 3, 3.0), (0, 13, 6.5), 4.0, 3.9, 6) + _seg((q * 3.8, 1.5, 2.4), (q * 9.2, -4.2, 1.7), 2.0, 1.55, 6)
    for k, (x, l_) in enumerate(((-3.9, 9.4), (-1.3, 11.0), (1.35, 10.6), (3.9, 8.2))): L += _seg((x, -3.5, 2.5), (x * 1.45, -3.5 - l_, 1.6), 1.65, 1.4, 7)
    part(f'palm_m{q}', fskin, g, L, 0.42, 4); return g
PALM = {q: make_palm(q) for q in (-1, 1)}
BODY = [PANTS, TOP, *[o for g in PALM.values() for o in g.children]]
KS = 1.72; GR = 1150.0; T1 = math.sqrt(2 * 62 / GR); BONE = 52.0; SPINE = 60.0        # gravity at this scale, 1 unit is about 0.85 cm, a knee drops 62 units in a third of a second
def herm(u, p0, m0, p1, m1=0.0): u = cl(u); return (2 * u ** 3 - 3 * u ** 2 + 1) * p0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (3 * u ** 2 - 2 * u ** 3) * p1 + (u ** 3 - u ** 2) * m1
def hv(u, p0, m0, p1, m1=(0, 0, 0)): return Vector([herm(u, a_, b_, c_, d_) for a_, b_, c_, d_ in zip(p0, m0, p1, m1)])
def joint(A, B, la, lb, out):
    """Middle joint of two bones of fixed length between A and B, bending toward out."""
    d = B - A; D = min(d.length, (la + lb) * 0.999); u = d.normalized(); x = (la * la - lb * lb + D * D) / (2 * D); h = math.sqrt(max(0, la * la - x * x)); w = out - u * out.dot(u); return A + u * x + w.normalized() * h
KX, KY = 28.0, 88.0; HEAD1 = Vector((-2.2, 31.0, 10.9))
def body_at(T_):
    """Every joint from the time since he starts to drop. Free fall first, the knees stop on the carpet, the chest keeps going until the hands catch it, then he slides in."""
    ta = max(0.0, T_); fall = min(1.0, (ta / T1) ** 2); kz = 69 - 62 * fall; b = ta - T1
    if 0 < b < 0.17: kz += 2.6 * math.sin(math.pi * b / 0.17)
    ky = lerp(KY + 2, 84, smooth(ta / T1)); B_ = 0.50; C0, C1 = T1 + B_ - 0.02, T1 + B_ + 0.46; v = -GR * T1
    if ta <= T1: E = Vector((KX, lerp(KY + 2, 84, smooth(ta / T1)), 180.5 - 0.5 * GR * ta * ta))
    elif ta <= C0: E = hv(b / B_, (KX, 84, 118.5), (0, 0, v * B_), (32, 77, 24), (0, -7, 0))
    else: E = hv((ta - C0) / (C1 - C0), (32, 77, 24), (0, -8, 0), (32, 57, 20))
    if ta > C0 - 0.06: c = ta - C0 + 0.06; E.z += -3.0 * math.exp(-9 * c) * math.sin(19 * c)                                  # arms give a little, then push back
    q0 = Matrix.Identity(3).to_quaternion(); q1 = (Matrix.Rotation(math.radians(-6), 3, 'X') @ Matrix.Rotation(math.radians(-90), 3, 'Y')).to_quaternion()
    if ta <= T1: H, Q = E + Vector((0, -3, 50)), q0
    elif ta <= C0: k = b / B_; H = hv(k, (KX, 81, 168.5), (0, 0, v * B_), (9, 63, 11.4), (-7, -26, 0)); Q = q0.slerp(q1, smooth(k * 1.12))
    else: H = hv((ta - C0) / (C1 - C0), (9, 63, 11.4), (-9, -34, 0), HEAD1); c = ta - C0; H.z += 1.5 * math.exp(-10 * c) * abs(math.sin(21 * c)); Q = q1
    K, A, F, P = {}, {}, {}, {}
    pel = None
    for q in (-1, 1):
        phi = 55 * fall; c_, s_ = math.cos(math.radians(phi)), math.sin(math.radians(phi)); az = 22 * s_ + 18 * c_ + FLZ
        K[q] = Vector((KX + q * lerp(9.2, 11.5, fall), ky, kz)); ay = ky + math.sqrt(max(0, BONE ** 2 - (az - kz) ** 2)) if fall > 0.02 else KY + 2; ay = lerp(KY + 2, ay, smooth(fall * 4)); A[q] = Vector((KX + q * lerp(9.2, 11.0, fall), ay, az))
        F[q] = Matrix.Translation((A[q].x, ay - (22 * c_ - 18 * s_), FLZ)) @ Matrix.Rotation(math.radians(q * 6), 4, 'Z') @ Matrix.Rotation(math.radians(phi), 4, 'X') @ Matrix.Translation((0, 20, 0))
    km = (K[-1] + K[1]) / 2; pel = joint(km, E, BONE, SPINE, Vector((0, 1, 0.25))); pel.x = lerp(KX, 30, fall)
    for q in (-1, 1):
        sh = E + Vector((q * 15, 0, 1)); hang = E + Vector((q * 19, -10, -62)); plant = Vector((25, 48, FLZ)) if q < 0 else Vector((47, 52, FLZ)); tp = T1 + (0.33 if q < 0 else 0.37); k = cl((ta - 0.12) / (tp - 0.12))
        P[q] = (sh, hang.lerp(plant, smooth(k ** 1.5)) if k < 1 else plant)
    return dict(E=E, H=H, Q=Q, K=K, A=A, F=F, P=P, pel=pel, tl=T1, th=C0, ts=C1)
BT = body_at(0)
# =============================== one world. the counter top is z 0 and the open Pedro tin sits at the origin, Kevin stands past it ===============================
KO = Vector((-28.0, -18.0, -100.0)); KOM = Matrix.Translation(KO); BUCK = 0.4
R_IN, H_IN = 6.0, 3.6
inner = mat('inner', (0.60, 0.74, 0.86), rough=0.45, coat=0.1, bump=0.04, bscale=6)
FLOOR = cast.lathe('in_shell', [(0.0, -0.02), (R_IN + 0.2, -0.02), (R_IN + 0.3, 0.1), (R_IN + 0.3, H_IN), (R_IN, H_IN), (R_IN, 0.45), (R_IN - 0.25, 0.2), (0.0, 0.2)], C, seg=96); cast.finish(FLOOR, inner, sub=0)
for v in FLOOR.data.vertices: v.co.z = v.co.z - 0.2 if v.co.z < 0.5 else v.co.z      # inside floor is at z 0, the counter is a touch lower
CT = -0.24; TS = 1.82; BZ = 1.8; LT = math.radians(70); LR = 6.302
def tin(name, label):
    root, lid, _ = cast.make_tin(name, C, label, fill=False); ms = [o for o in root.children_recursive if o.type == 'MESH' and not o.hide_render]; lm = [o for o in lid.children_recursive if o in ms]; bm_ = [o for o in ms if o not in lm]
    for o in bm_: o.scale[2] = BZ
    return root, lid, bm_, lm
PT, PLID, PTB, PLM = tin('ptin', '/tmp/kit/docs/tin/label.png'); ZT, ZLID, ZTB, ZLM = tin('ztin', os.path.join(HERE, 'art', 'zen_label.png'))
for o in PTB: o.hide_render = True          # the crew's tin is FLOOR, only its lid is needed
bandm = mat('zband', (0.10, 0.60, 0.95), rough=0.4, coat=0.1); zb = cast.lathe('zband', [(3.43, 0.30), (3.43, 1.38)], C, seg=96); cast.finish(zb, bandm, sub=0); zb.parent = ZT; ZTB.append(zb)
LIDP = {'p': Vector((-5.9, 12.6, 0)), 'z': Vector((3.3, 9.6, 0))}
def lean_m(c, yaw, k=0.0): return Matrix.Translation((c.x, c.y, CT + LR * math.sin(LT) + 0.02)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(LT - math.radians(k), 4, 'X') @ Matrix.Scale(TS, 4)
ZT.matrix_world = Matrix.Translation((LIDP['z'].x + 0.3, LIDP['z'].y + 5.75, CT + 0.01)) @ Matrix.Scale(TS, 4); PT.matrix_world = Matrix.Translation((0, 0, -500))
cupm = pmat('cup', (0.98, 0.62, 0.25), rough=0.4, coat=0.2); MUG = cast.lathe('mug', [(0, 0), (3.2, 0), (3.4, 0.3), (3.4, 9.0), (3.0, 9.0), (3.0, 0.6), (0, 0.6)], C); cast.finish(MUG, cupm, sub=0); MUG.location = (LIDP['p'].x - 1.5, LIDP['p'].y + 4.9, CT + 0.01)
def prop(L, n, m, p): o = empty_mesh(n, m); balls(o, L); o.location = p; return o
BRU = [prop(_seg((-1.6, 0.2, 1.4), (2.3, 1.4, 17), 0.42, 0.42, 60), 'brush', pmat('brushc', (0.25, 0.72, 0.60), rough=0.4), MUG.location), prop([((2.0 + 0.16 * k, 0.75, 13.6 + 0.62 * k), (0.42, 0.75, 0.42)) for k in range(6)], 'bristle', pmat('brushw', (0.98, 0.98, 0.97)), MUG.location)]
# =============================== the bathroom ===============================
porc = mat('porc', (0.97, 0.97, 0.96), rough=0.25, coat=0.3); chrome = mat('chrome', (0.75, 0.78, 0.82), rough=0.18, coat=0.6); topm = mat('ctop', (0.90, 0.80, 0.66), rough=0.45, coat=0.2, bump=0.02, bscale=1); cab = mat('cab', (0.93, 0.93, 0.90), rough=0.6)
def tilem(name, a_, g_, s_):
    m = mat(name, a_, rough=0.35, coat=0.2); nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1
    br.inputs['Color1'].default_value = br.inputs['Color2'].default_value = (*lin(a_), 1); br.inputs['Mortar'].default_value = (*lin(g_), 1); br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = s_ * 0.03; br.inputs['Brick Width'].default_value = s_; br.inputs['Row Height'].default_value = s_
    return m, nt, tc, br, b
def wire(T5, swap):
    m, nt, tc, br, b = T5
    if swap:
        sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0]); nt.links.new(sp.outputs['X'], cb.inputs['X']); nt.links.new(sp.outputs['Z'], cb.inputs['Y']); nt.links.new(cb.outputs[0], br.inputs['Vector'])
    else: nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color']); return m
flt = wire(tilem('ftile', (0.94, 0.94, 0.92), (0.62, 0.66, 0.68), 16.0), False); wlt = wire(tilem('wtile', (0.42, 0.74, 0.73), (0.72, 0.90, 0.88), 11.0), True); paint = mat('paint', (0.96, 0.82, 0.66), rough=0.9, coat=0.0); ceil = mat('ceil', (0.98, 0.95, 0.90), rough=0.9, coat=0.0); curt = pmat('curt', (0.94, 0.47, 0.38), rough=0.85, coat=0.0); matm = pmat('bmat', (0.98, 0.76, 0.30), rough=1.0, coat=0.0, bump=0.6, bscale=1.5)
K_ = lambda x, y, z: Vector((x, y, z)) + KO
BATH = [boxo('floor', (420, 320, 2), K_(0, 60, -1), flt), boxo('wall_lo', (420, 2, 118), K_(0, 176, 59), wlt), boxo('wall_hi', (420, 2, 140), K_(0, 176, 187), paint), boxo('trimb', (420, 3.4, 5), K_(0, 175, 119), porc, 0.6), boxo('ceil', (420, 320, 2), K_(0, 60, 250), ceil)]
BATH += [boxo('tub', (170, 62, 50), K_(-136, 142, 25.5), porc, 5.0), boxo('tubrim', (176, 68, 6), K_(-136, 142, 52), porc, 2.6)]
CURT = empty_mesh('curtain', curt); _vs = []; _fs = []; _n = 150
for i in range(_n + 1):
    x = -190 + 84 * i / _n; y = 107 + 2.6 * math.sin(i * 0.55) + 0.8 * math.sin(i * 0.21)
    for j in range(9): _vs.append(Vector((x + (0.02 * (8 - j)) * math.sin(i * 0.4), y * 1.0 - 0.0, 20 + 176 * j / 8)) + KO)
for i in range(_n):
    for j in range(8): k = i * 9 + j; _fs.append((k, k + 9, k + 10, k + 1))
CURT.data.from_pydata(_vs, [], _fs); smooth_(CURT); BATH.append(CURT); BATH.append(boxo('rod', (200, 2.2, 2.2), K_(-120, 107, 199), chrome, 0.9))
_t = cast.lathe('bowl', [(0, 0), (11, 0), (12, 2), (9.5, 12), (12, 24), (19.5, 36), (20.5, 41), (18, 42), (0, 42)], C); cast.finish(_t, porc, sub=0); _t.scale = (1, 1.28, 1); _t.location = K_(128, 128, 0); _s = cast.lathe('seat', [(0, 42.4), (20.5, 42.4), (21.5, 43.6), (20.5, 45), (0, 45.6)], C); cast.finish(_s, porc, sub=0); _s.scale = (1, 1.28, 1); _s.location = _t.location
BATH += [_t, _s, boxo('tank', (46, 19, 40), K_(128, 163, 66), porc, 3.5), boxo('tanklid', (50, 22, 4.5), K_(128, 163, 88.5), porc, 1.6), boxo('roll', (13, 9, 11), K_(170, 166, 60), porc, 3.5)]
BMAT = boxo('bmat', (62, 34, 1.6), K_(-150, 60, 0.85), matm, 0.7); BATH.append(BMAT)
SLABY = 50.0; TOPZ = CT - 0.01
SLAB = boxo('slab', (190, SLABY + 40, 5), (0, (SLABY - 40) / 2, TOPZ - 2.5), topm, 0.8); BACKW = boxo('mirrorw', (420, 2, 260), (0, -42, 20), paint)
BAS = cast.lathe('basin', [(0, 0.05), (14, 0.05), (18.2, 0.5), (19.6, 3.0), (19.2, 3.9), (18.3, 3.6), (16.8, 1.6), (0, 1.2)], C); cast.finish(BAS, porc, sub=0); BAS.scale = (0.78, 0.57, 1); BAS.location = (1.0, 38.3, TOPZ)
FAU = [prop(_seg((0, 0, 0.8), (0, 0, 9), 1.5, 1.2, 26) + [((0, 4.5 - 4.5 * math.cos(q * math.pi / 22), 9 + 4.0 * math.sin(q * math.pi / 22)), 1.15) for q in range(23)] + _seg((0, 9, 9), (0, 9, 7.6), 1.15, 1.15, 5), 'faucet', chrome, (-20.5, 25, TOPZ)), prop(_seg((0, 0, 9.5), (-4.4, -1.5, 13), 0.7, 0.9, 16), 'fhandle', chrome, (-20.5, 25, TOPZ))]
COUNT = [SLAB, BAS, *FAU]
# =============================== stick arms and legs. The Pedros are huge and buff, Zen has black noodles ===============================
NMAT = mat('noodle', (0.045, 0.045, 0.055), rough=0.40, coat=0.25)
CREW = ('sarge', 'rookie', 'dave'); AMAT = {nm: mat('arm_' + nm, tuple(c * 0.985 for c in V[nm]['col']), rough=0.5, coat=0.1) for nm in ('sarge', 'rookie', 'dave')}
ARM = {nm: remeshed(empty_mesh('arm_' + nm, AMAT[nm]), 0.034, 3) for nm in AMAT}
LIMB = {nm: remeshed(empty_mesh('limb_' + nm, NMAT), 0.035, 5) for nm in P}
LG = {'sarge': 0.60, 'rookie': 0.56, 'dave': 0.58, 'zen': 0.19}; BUFF = {'sarge': 1.18, 'rookie': 0.94, 'dave': 1.0}
UA, FA = 0.62, 0.60
#   hand spot for the right side (x mirrored for the left), in the pouch's own turned frame, x out from the middle, y back, z up from the floor, then where the elbow points
POSE = {'hang': ((1.02, -0.18, 0.72), (1, 0.35, 0)), 'cross': ((-0.30, -0.70, 1.08), (1, -0.35, -0.25)), 'hips': ((0.72, -0.30, 0.86), (1, 0.6, 0.2)), 'flex': ((0.98, -0.18, 2.28), (1, 0.0, -0.55)), 'flexlow': ((0.95, -0.30, 1.45), (1, 0.2, -0.4)),
        'point': ((0.72, -1.12, 1.52), (1, 0.4, -0.5)), 'shrug': ((1.28, -0.55, 1.42), (0.8, 0.5, -1)), 'brace': ((1.15, -0.45, 1.72), (1, 0.5, -0.5)), 'mouth': ((0.26, -0.66, 1.52), (1, -0.2, -0.6)), 'share': ((0.62, -1.02, 1.34), (1, 0.4, -0.6)),
        'knees': ((0.66, -0.52, 0.42), (1, 0.1, 0.3)), 'float': ((0.95, -0.05, 2.35), (1, 0.1, 0.4)), 'wave': ((0.98, -0.35, 1.72), (1, 0, -0.6)), 'ask': ((0.88, -0.75, 1.10), (1, 0, -0.5)), 'chest': ((0.12, -0.52, 0.86), (1, -0.1, -0.2))}
b_ = {l['i']: l for l in L_}; ln_ = lambda i: b_[i]['t']
KEYS = {  # start time, left arm, right arm
 'sarge': [(-9, 'brace', 'hips'), (ev('zcu') - 0.5, 'cross', 'cross'), (ev('flex'), 'flex', 'flex'), (ev('sink') - 0.1, 'flexlow', 'flexlow'), (ev('jump') - 0.3, 'brace', 'brace'), (ev('jland') + 0.15, 'hang', 'hang')],
 'rookie': [(-9, 'brace', 'brace'), (0.55, 'hang', 'point'), (ev('zcu'), 'hang', 'hang'), (ev('sink'), 'mouth', 'mouth'), (ev('jump') - 0.3, 'brace', 'brace'), (ev('jland') + 0.1, 'mouth', 'mouth')],
 'dave': [(-9, 'brace', 'brace'), (0.9, 'hips', 'hips'), (ln_(2) - 0.05, 'shrug', 'shrug'), (ev('zcu2'), 'hips', 'hips'), (ln_(6) + 0.1, 'shrug', 'hips'), (ev('buckle'), 'hips', 'hips'), (ev('jump') - 0.3, 'brace', 'brace'), (ev('jland') + 0.1, 'hang', 'hang'), (ev('dave') - 0.2, 'hips', 'hips'), (ln_(8) + 0.1, 'hips', 'share'), (ln_(8) + 1.4, 'hips', 'point'), (ev('groan3') + 0.1, 'hips', 'hips'), (ln_(9) + 0.05, 'hips', 'shrug')],
 'zen': [(-9, 'float', 'float'), (ev('land') + 0.02, 'knees', 'knees'), (ln_(1) - 0.05, 'knees', 'wave'), (ln_(1) + 0.75, 'knees', 'chest'), (ln_(1) + b_[1]['dur'] + 0.05, 'knees', 'knees'), (ln_(3) + 0.8, 'ask', 'ask'), (ev('scu'), 'knees', 'knees'), (ev('jump') - 0.3, 'float', 'float'), (ev('jland'), 'knees', 'knees'), (ev('groan3') + 0.2, 'wave', 'knees'), (ln_(9) + 0.3, 'knees', 'knees')]}
def arm_pose(nm, t):
    """Eases from one arm pose to the next with a little overshoot, so nothing snaps."""
    K = KEYS[nm]; j = max(i for i in range(len(K)) if K[i][0] <= t); u = t - K[j][0]; D_ = 0.30 if nm != 'zen' else 0.38; o = []
    k = 1.0 if j == 0 or u > 1.6 else 1 - math.exp(-7.5 * u / D_ * 0.42) * math.cos(9.0 * u / D_ * 0.36) if u > 0 else 0.0
    for s_ in (1, 2):
        a_, b2 = POSE[K[max(0, j - 1)][s_]], POSE[K[j][s_]]; o.append((Vector(a_[0]).lerp(Vector(b2[0]), k), Vector(a_[1]).lerp(Vector(b2[1]), cl(k))))
    return o
def bodypt(nm, co, bone):
    rig = P[nm]; pb = rig.pose.bones[bone]; return rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ Vector(co)
AIR = {}
def set_limbs(nm, t, zf, wob):
    rig = P[nm]; v = V[nm if nm != 'zen' else 'zen']; W_, H_ = v['W'], v['H']; yaw = Matrix.Rotation(rig.rotation_euler.z, 4, 'Z'); org = Vector((rig.location.x, rig.location.y, zf)); L = []; A_ = []; ap = arm_pose(nm, t)
    fr = lambda p: org + (yaw @ Vector(p))
    for q, (hd, el) in zip((-1, 1), ap):
        hd = hd.copy(); hd.z = hd.z if nm != 'zen' else hd.z; S0 = bodypt(nm, (q * (W_ / 2 - 0.07), 0.0, H_ * (0.44 if nm != 'zen' else 0.40)), 'upper' if nm != 'zen' else 'lower'); hw = fr((q * hd.x, hd.y, hd.z)); hint = yaw @ Vector((q * el.x, el.y, el.z))
        if nm != 'zen':
            g = BUFF[nm]; n = 16; E_ = joint(S0, hw, UA, FA, hint); d = hw - E_
            if d.length > FA * 1.02: hw = E_ + d.normalized() * FA
            u1 = (E_ - S0).normalized(); u2 = (hw - E_).normalized(); bul = u2 - u1 * u2.dot(u1); fx = cl(bul.length); bd = bul.normalized() if bul.length > 0.05 else -hint.normalized(); sd = u1.cross(bd).normalized()
            A_ += [(S0 + u1 * 0.05 * k + Vector((0, 0, 0.02)), g * (0.215 - 0.012 * k)) for k in range(4)]                                                  # round shoulder cap
            A_ += [(S0.lerp(E_, k / n), g * lerp(0.135, 0.105, k / n)) for k in range(n + 1)]
            A_ += [(S0.lerp(E_, 0.34 + 0.05 * k) + bd * g * (0.075 + 0.055 * fx) * math.sin(math.pi * (k + 1) / 9), g * (0.120 + (0.055 + 0.045 * fx) * math.sin(math.pi * (k + 1) / 9))) for k in range(8)]       # bicep, grows as he bends
            A_ += [(S0.lerp(E_, 0.28 + 0.05 * k) - bd * g * 0.085 * math.sin(math.pi * (k + 1) / 9), g * (0.115 + 0.035 * math.sin(math.pi * (k + 1) / 9))) for k in range(8)]        # tricep
            A_ += [(E_.lerp(hw, k / n), g * (0.108 + 0.068 * math.exp(-((k / n - 0.30) / 0.20) ** 2) - 0.022 * k / n)) for k in range(n + 1)]
            ps = u2.cross(sd).normalized(); fc = hw + u2 * g * 0.13; A_ += [(fc, g * 0.135)]
            for k in range(4): c_ = fc + sd * g * (k - 1.5) * 0.088; A_ += [(c_ + u2 * g * 0.085, g * 0.066), (c_ + u2 * g * 0.075 + ps * g * 0.075, g * 0.062), (c_ + u2 * g * 0.005 + ps * g * 0.115, g * 0.058)]      # curled fingers
            A_ += [(fc + ps * g * 0.13 + sd * g * (0.13 - 0.05 * k) + u2 * g * 0.05, g * 0.056) for k in range(4)]                                                 # thumb over the front
        else:
            mid = S0.lerp(hw, 0.5) + hint.normalized() * 0.34 + Vector((0, 0, -0.10)) + wob; n = 70
            L += [(S0 * (1 - u) ** 2 + mid * 2 * u * (1 - u) + hw * u * u, 0.050) for u in [k / n for k in range(n + 1)]] + [(hw, 0.082)]
    for q in (-1, 1):
        if nm != 'zen':
            hp = bodypt(nm, (q * W_ * 0.25, 0.0, 0.10), 'lower'); ft = fr((q * 0.36, -0.05, 0.10)); kn = joint(hp, ft + Vector((0, 0, 0.07)), 0.33, 0.33, yaw @ Vector((q * 0.35, -1, 0))); g = BUFF[nm]; n = 8
            n = 24; an = ft + Vector((0, 0, 0.0)); kn = joint(hp, an, 0.32, 0.32, yaw @ Vector((q * 0.45, -1, 0))); L += [(hp.lerp(kn, k / n), 0.056) for k in range(n + 1)] + [(kn.lerp(an, k / n), 0.056) for k in range(n + 1)]
            L += [(ft + (yaw @ Vector((q * 0.02 * k, -0.045 * k, -0.02))), (0.085, 0.085, 0.075)) for k in range(6)]
        else:      # sitting with his legs crossed, one shin in front of the other
            hp = bodypt(nm, (q * W_ * 0.30, -0.05, 0.12), 'lower'); kn = fr((q * 0.80, -0.36, 0.16)); ft = fr((-q * 0.34, -0.60 - (0.17 if q > 0 else 0.0), 0.10)); n = 70; c1 = kn * 1.45 - (hp + ft) * 0.225
            L += [(hp * (1 - u) ** 2 + c1 * 2 * u * (1 - u) + ft * u * u, 0.056) for u in [k / n for k in range(n + 1)]] + [(ft + (yaw @ Vector((-q * 0.05 * k, 0, 0.0))), (0.10, 0.095, 0.085)) for k in range(3)]
    balls(LIMB[nm], L)
    if nm != 'zen': balls(ARM[nm], A_)

# =============================== staging ===============================
def line_at(who, t):
    for i, ln in enumerate(L_):
        if ln['who'] == who and ln['t'] <= t < ln['t'] + ln['dur']: return i, ln
    return None, None
def loud(i, t):
    env = L_[i]['env']; k = int((t - L_[i]['t']) * 50); return env[k] if 0 <= k < len(env) else 0.0
SPOT = {'sarge': (-1.85, 0.85), 'rookie': (-0.62, 2.6), 'dave': (2.12, 1.0), 'zen': (0.28, -0.45)}
G_ = 36.0; V0 = 1.5; Z0 = V0 * ev('land') + 0.5 * G_ * ev('land') ** 2         # how high he is let go so he lands on the beat
def drop(t):
    """Zen's height over the floor. Free fall, one small bounce, then he sits."""
    if t < ev('land'): return max(0.0, Z0 - V0 * t - 0.5 * G_ * t * t)
    u = t - ev('land'); D1 = 0.24
    return 0.42 * 4 * (u / D1) * (1 - u / D1) if u < D1 else 0.0
JD = {'sarge': (0.05, 0.62), 'rookie': (0.0, 1.05), 'dave': (0.03, 0.85), 'zen': (0.0, 0.90)}
def jumpz(nm, t):
    """Everybody is thrown up when Kevin lands, the shot starts with them already in the air."""
    dl, am = JD[nm]; D_ = 0.44; u = t - (ev('jump') - 0.10) - dl * 0.4
    if 0 < u < D_: return am * 4 * (u / D_) * (1 - u / D_)
    w = u - D_; return 0.16 * am * 4 * (w / 0.18) * (1 - w / 0.18) if 0 < w < 0.18 else 0.0
def jl(nm): return ev('jump') - 0.10 + JD[nm][0] * 0.4 + 0.44
def face(nm, t):
    i, ln = line_at(nm, t)
    if ln: return ln['face']
    if nm == 'zen': return 'nervous' if ev('blink_end') < t < ev('jland') + 0.5 else 'smug'
    if nm == 'sarge': return 'alarm' if t < 0.75 or ev('jump') < t < ev('jland') + 0.5 else ('stern' if t < ev('sink') else 'grim')
    if nm == 'rookie': return 'alarm' if t < 1.0 or ev('sink') < t < ev('hug') else 'nervous'
    return 'alarm' if t < 0.85 or ev('jump') < t < ev('jland') + 0.45 else ('nervous' if t < 1.6 else 'deadpan')
def place(nm, t, s):
    rig = P[nm]; i, ln = line_at(nm, t); a_ = loud(i, t) if ln else 0.0; x, y = SPOT[nm] if (nm, s) != ('zen', 'dave_b') else (0.42, 2.3); x, y = (-1.05, 3.1) if (nm, s) == ('rookie', 'dave_b') else (x, y); vis = s not in ('floor', 'hug'); h_ = HN[nm]
    zf = drop(t) if nm == 'zen' else 0.0; zf += jumpz(nm, t); squash = 1.0 + 0.010 * math.sin(t * 2.1 + h_ % 7) + 0.045 * a_; lean = 1.1 * math.sin(t * 1.1 + h_ % 5); fwd = 0.0; wob = Vector()
    yaw = yaw_to((x, y), (0.2, -5.0)) * 0.75
    if s in ('sarge_cu', 'dave_cu', 'dave_b', 'zen_cu', 'zen_up'): yaw = yaw_to((x, y), (cams[s]['o'].location.x, cams[s]['o'].location.y)) if s != 'zen_cu' else yaw_to((x, y), (0.7, -4.4))
    if nm == 'zen':
        if t < ev('land'): squash = 1.05 + 0.02 * t; lean = 5 - 8 * t; fwd = -3; wob = Vector((0.05 * math.sin(38 * t), 0, 0.22))
        else: u = t - ev('land'); squash *= 1 - 0.26 * math.exp(-8 * u) * math.cos(20 * u); lean += 5 * math.exp(-4 * u) * math.sin(12 * u); wob = Vector((0.10 * math.exp(-3.5 * u) * math.sin(22 * u), 0, -0.14 * math.exp(-4 * u) * math.cos(20 * u)))
        ek = smooth((t - ev('look')) / 0.35) * (1 - smooth((t - ev('jland') - 0.6) / 0.3)); fwd -= 9 * ek
        if s == 'zen_up': yaw = lerp(yaw, 0.35, ek)
    else:
        lk = 1 - smooth((t - 0.10) / 0.34); fwd -= 13 * lk; lean += 0.9 * math.sin(t * 58 + h_) * (t < 0.7)            # looking up at what is coming
        u = t - ev('land') - 0.03 * (h_ % 3)
        if 0 < u < 0.26: zf += {'sarge': 0.14, 'rookie': 0.34, 'dave': 0.24}[nm] * 4 * (u / 0.26) * (1 - u / 0.26); lean += 5 * math.sin(math.pi * u / 0.26) * (1 if x < 0 else -1)
        if s == 'hook' and t > 0.5: yaw = lerp(yaw, yaw_to((x, y), SPOT['zen']), 0.55 * smooth((t - 0.5) / 0.25)); fwd += 5 * smooth((t - 0.55) / 0.3)
    if t > ev('jump') - 0.1:
        u = t - jl(nm); squash *= 1 - 0.24 * math.exp(-9 * u) * math.cos(20 * u) if u > 0 else 1.05
        lean += (7 * math.sin(h_ + 1) if u < 0 else 7 * math.sin(h_ + 1) * math.exp(-6 * u) * math.cos(14 * u)) * (nm != 'zen' or 0.6)
        if nm == 'zen': wob = Vector((0, 0, 0.2)) if u < 0 else Vector((0.10 * math.exp(-3.5 * u) * math.sin(22 * u), 0, -0.14 * math.exp(-4 * u) * math.cos(20 * u)))
    if nm == 'sarge' and s == 'sarge_cu': u = t - ev('flex'); squash *= 1 + 0.06 * math.exp(-5 * u) * math.sin(16 * u) if u > 0 else 1; fwd -= 4 * smooth(u / 0.3)
    if s == 'sink':      # side on to the camera so faces show while they watch him
        yaw = {'sarge': 2.05, 'rookie': 1.95, 'dave': -2.05, 'zen': -2.2}[nm]; fwd -= 12
    if s == 'dave_b' and nm == 'dave':
        fwd += 6 * smooth((t - ln_(8) - 1.2) / 0.5) * (1 - smooth((t - ev('groan3')) / 0.3)); g_ = smooth((t - ev('glance')) / 0.25) * (1 - smooth((t - ln_(9) + 0.25) / 0.25)); yaw += 0.62 * g_
    rig.rotation_euler = (0, 0, yaw); rig.location = (x, y, zf + LG[nm] * (1 if nm == 'zen' else 1 - 0.35 * max(0.0, 1 - squash))); rig.scale = (SC,) * 3
    blink = 1.0 if (int(t * 10 + h_ % 17) % 41 == 0) and t > 1 else 0.0
    if nm == 'zen': blink = 1.0 if ev('blink') <= t < ev('blink_end') else 0.0
    cast.pose(rig, lean=lean, lean_fwd=fwd, squash=squash, blink=blink); e = face(nm, t)
    if ln and a_ > 0.12 and (e + '_o') in rig['expressions'].split(','): e = e + '_o'
    cast.set_expression(rig, e)
    for o in rig.children_recursive:
        if o.type == 'MESH' and ('expr' not in o or not vis): o.hide_render = not vis
    LIMB[nm].hide_render = not vis
    if nm != 'zen': ARM[nm].hide_render = not vis
    AIR[nm] = (zf, wob)
# =============================== Kevin ===============================
LE, LH = Vector((28, 72, 136)), Vector((28, 49, 156))
def lean_k(t):
    """Bent over the sink with both hands planted, swaying, breathing hard."""
    br = math.sin(t * 5.2); sw = 1.6 * math.sin(t * 2.3) + 0.5 * math.sin(t * 6.1); gag = sum(math.exp(-((t - ev('sink') - g_) / 0.21) ** 2) for g_ in (0.45, 1.15))
    E = LE + Vector((sw, 0.6 * br - 2.0 * gag, 0.9 * br - 3.0 * gag)); H = LH + Vector((1.5 * sw, 0.8 * br - 3.5 * gag, 1.0 * br - 6.0 * gag)); Q = (Matrix.Rotation(math.radians(4 * math.sin(t * 2.3 + 0.5)), 3, 'Y') @ Matrix.Rotation(math.radians(8 + 9 * gag), 3, 'X')).to_quaternion(); return E, H, Q
PL = {q: Vector((28 + q * 25.5, 64, 100 + CT - 0.4)) for q in (-1, 1)}
# He passes out with the recorded motion of a real person going over backwards (CMU motion capture 90_18, free to use), put on his own bone lengths.
FALL = json.load(open(os.path.join(HERE, 'art', 'fall.json'))); SLOW = 1.15; T0F = 0.55; THIT, TSH, THD = 0.61, 0.70, 0.76
def moc(k, u):
    x = (T0F + max(0.0, u) / SLOW - FALL['t0']) / FALL['dt']; A_ = FALL[k]; x = min(max(x, 0.0), len(A_) - 1.001); i = int(x); a_, b2 = A_[i], A_[i + 1]
    if k[0] == 'Q': return Matrix(a_).to_quaternion().slerp(Matrix(b2).to_quaternion(), x - i)
    return Vector(a_).lerp(Vector(b2), x - i)
def frame_of(f, n):
    """Rotation that sends the hand's own fingers (-y) to f and its palm (-z) to n."""
    f = f.normalized(); n = (n - f * n.dot(f)).normalized(); y, z = -f, -n; x = y.cross(z); return Matrix((x, y, z)).transposed()
def kstate(t):
    u = t - ev('buckle'); E0_, H0_, Q0_ = lean_k(t); K, A, P_, FM, EL, HR = {}, {}, {}, {}, {}, {}; b_ = smooth(u / 0.30); low = smooth((u - 0.80) / 0.45); br = math.sin(t * 2.6)
    dirn = lambda a_, c_: (moc(c_, u) - moc(a_, u)).normalized(); pel0 = Vector((28 + 0.4 * (E0_.x - 28), 113, 106)); h0, h1 = moc('hip', 0), moc('hip', u)
    pm = Vector((28 + (h1.x - h0.x) * 5.5, 113 + (h1.y - h0.y) * 5.5, 106 - (h0.z - h1.z) * 5.92)); pm.z = max(13.0, pm.z); pel = pel0.lerp(pm, b_)
    up = dirn('hip', 'neck'); E = E0_.lerp(pel + up * 56, b_); axh = Vector((1, 0, 0)).lerp(dirn('hpR', 'hpL'), b_).normalized(); axs = Vector((1, 0, 0)).lerp(dirn('shR', 'shL'), b_).normalized()
    E.z = max(E.z, 13.5); E.z += 0.9 * br * low; Q = Q0_.slerp(moc('QH', u), b_); H = H0_.lerp(E + dirn('neck', 'head') * 24 + (Q @ Vector((0, -7, 9))), b_)
    H = H.lerp(E + Vector((-1.5, 34, 3.5)), low); Q = Q.slerp((Matrix.Rotation(math.radians(9), 3, 'Y') @ Matrix.Rotation(math.radians(-80), 3, 'X')).to_quaternion(), low)        # his head rolls a little to one side
    for q, c in ((-1, 'R'), (1, 'L')):
        hip = pel + axh * (q * 9); A0 = Vector((28 + q * 9.2, 92, 22)); kn = hip + dirn('hp' + c, 'kn' + c) * BONE; an = kn + dirn('kn' + c, 'an' + c) * BONE
        an = A0.lerp(an, b_); an.z = max(an.z, lerp(22, 10.5, smooth((u - 0.05) / 0.4))); an.z = lerp(an.z, 10.5, low); an = an.lerp(hip + (Vector((26, -78, 0)) if q > 0 else Vector((-9, -101, 0))) + Vector((0, 0, 10.5 - hip.z)), low); r = an - hip
        if r.length > 2 * BONE - 1: an = hip + r.normalized() * (2 * BONE - 1)
        K[q] = joint(hip, an, BONE, BONE, Vector((0.35 * q, -1, 0.5)).lerp(kn - (hip + an) / 2 + Vector((0.4 * q, 0, 0.3)), b_).lerp(Vector((1.0 * q, 0, 0.25)), low)); K[q].z = max(9.0, K[q].z); A[q] = an
        fq = Matrix.Rotation(math.radians(q * 9), 3, 'Z').to_quaternion().slerp(moc('Q' + c, u), b_).slerp((Matrix.Rotation(math.radians(q * (34 if q > 0 else 48)), 3, 'Y') @ Matrix.Rotation(math.radians(-66), 3, 'X')).to_quaternion(), low); FM[q] = Matrix.Translation(an) @ fq.to_matrix().to_4x4() @ Matrix.Translation((0, -2, -22))
        # his hands hang on to the edge a moment too long, drag off it, then the arms are dead weight
        sh = E + axs * (q * 15) + Vector((0, 0, 1)) * (1 - low); ua, fa = dirn('sh' + c, 'el' + c), dirn('el' + c, 'ha' + c); el = sh + ua * 34; wr = el + fa * 34; g = smooth((u - (0.14 if q > 0 else 0.20)) / 0.26); w0 = PL[q] + Vector((0, 11, 6)); wr = w0.lerp(wr, g)
        if q < 0: el = el.lerp(sh + Vector((-21, -26, 0)), low); wr = wr.lerp(sh + Vector((-39, -52, 0)), low)        # one arm flopped up, one down by his side
        el.z = lerp(max(7.0, el.z), 7.0, low); wr.z = lerp(max(6.0, wr.z), 6.0, low); r = wr - sh
        if r.length > 66.5: wr = sh + r.normalized() * 66.5
        EL[q] = joint(sh, wr, 34, 34, Vector((0.9 * q, 0.8, -0.2)).lerp(el - (sh + wr) / 2, g)); EL[q].z = max(EL[q].z, 7.0); P_[q] = (sh, wr); fd = Vector((0, -1, 0)).lerp((wr - EL[q]).normalized() + Vector((0, 0, -0.35)) * (1 - low), g)
        HR[q] = Matrix.Rotation(math.radians(q * -8), 3, 'Z').to_quaternion().slerp(frame_of(fd, Vector((-0.8 * q, 0.2, -0.3)).lerp(Vector((0.12 * q, 0, 1)), smooth((u - 0.35) / 0.35))).to_quaternion(), g)
    if t >= ev('hug') - 1e-6:
        d = Vector((0, -62, 0)); pel, E, H = pel + d, E + d, H + d
        for q in (-1, 1): K[q] += d; A[q] += d; EL[q] += d; P_[q] = tuple(v + d for v in P_[q]); FM[q] = Matrix.Translation(d) @ FM[q]
    return dict(E=E, H=H, Q=Q, K=K, A=A, F=FM, P=P_, pel=pel, ax=axh, axs=axs, EL=EL, HR=HR)
def set_body(t, J):
    E, pel = J['E'], J['pel']; ax = J.get('ax', Vector((1, 0, 0))); L = [(pel + ax * x, 11.5) for x in (-7, 0, 7)]; W = []
    for q in (-1, 1):
        hip = pel + ax * (q * 9) + Vector((0, 0, -1)); L += _seg(hip, J['K'][q], 10.5, 8.2, 16) + _seg(J['K'][q], J['A'][q] + Vector((0, -1.0, 1.5)), 8.0, 7.7, 16); FOOT[q].matrix_world = KOM @ J['F'][q]
        sh, wr = J['P'][q]; el = J['EL'][q]; W += _seg(sh, el, 7.6, 6.3, 10) + _seg(el, wr, 6.3, 5.2, 10); PALM[q].matrix_world = KOM @ Matrix.Translation(wr) @ J['HR'][q].to_matrix().to_4x4() @ Matrix.Translation((0, -11, -6.0))
    for x in (-8, 0, 8): W += _seg(pel + ax * (x * 0.8) , E + J['axs'] * (x * 1.25), 11.0, 10.5, 16)
    n_ = J['H'] + J['Q'] @ Vector((0, 1.6 * KS, -11.6 * KS)); W += _seg(E, n_, 11.5, 8.6, 14)
    for q in (-1, 1): W += _seg(J['P'][q][0] + Vector((0, 0, 1)), E.lerp(n_, 0.75), 7.8, 7.6, 8)
    balls(PANTS, L); balls(TOP, W); PANTS.matrix_world = TOP.matrix_world = KOM
for e_ in EYE.values(): remeshed(e_['brow'], 0.13, 6)
for q, nm in ((-1, 'l'), (1, 'r')):      # the lid turns inside a squashed holder, so it always hugs the eye
    h_ = group('lidh' + nm); h_.parent = HEAD; h_.location = Vector((q * EX, fy(q * EX, EZ) + 0.05, EZ)) - HP0; h_.rotation_euler = (0, 0, math.radians(q * 20)); h_.scale = (1.31, 0.64, 1.44); o = EYE[nm]['lid']; o.parent = h_; o.location = (0, 0, 0); o.scale = (1, 1, 1)
balls(COL, [(Vector((4.5 * math.cos(q * math.pi / 14), 1.3 + 4.5 * math.sin(q * math.pi / 14), 29.9 + 1.0 * math.sin(q * math.pi / 14))) - HP0, 1.5) for q in range(28)] + [(Vector(p) - HP0, q) for p, q in _seg((0, 1.4, 29.0), (0, 1.4, 26.5), 4.6, 4.9, 4)])
balls(NECK, [(Vector(p) - HP0, q) for p, q in _seg((0, 1.4, 29.0), (0, 1.0, 35), 3.7, 3.5, 9)])
# pale and a bit green, bags under the eyes, sweat that runs down his face
_S[0].default_value = (*lin((0.93, 0.77, 0.66)), 1)
for _m, _c in ((plid, (0.80, 0.62, 0.55)), (bpy.data.materials['nskin'], (0.90, 0.73, 0.62)), (fskin, (0.93, 0.76, 0.65)), (lipm, (0.76, 0.52, 0.47))): _m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin(_c), 1)
_r9 = random.Random(5); SWT = [(-3.9, 43.6, 0.0, 0.42), (-1.4, 44.0, 0.45, 0.36), (1.3, 43.9, 0.2, 0.40), (3.7, 43.7, 0.7, 0.44), (-4.9, 40.2, 0.33, 0.40), (4.9, 40.0, 0.85, 0.42), (-4.4, 37.6, 0.6, 0.36), (4.3, 37.4, 0.1, 0.38)]
DROP = [blobp(f'swt{k}', (x, fy(x, z), z), (r * 0.85, 0.30, r * 1.25), sweatm) for k, (x, z, _, r) in enumerate(SWT)]
KALL = [*PALL, *DROP, *BODY, *[o for g in FOOT.values() for o in g.children]]
def kevin_groan(t):
    for x in TL.get('extra', []):
        if x['t'] <= t < x['t'] + 1.3: u = (t - x['t']) / 1.3; return math.sin(math.pi * u) ** 0.6
    return 0.0
def set_kevin(t, s):
    on = s in ('sink', 'floor', 'hug')
    for o in KALL: o.hide_render = not on
    for g in FOOT.values():
        for o in g.children:
            if o.name.startswith(('leg', 'cuff')): o.hide_render = True
    if not on: return
    J = kstate(t); set_body(t, J)
    T_ = t - ev('buckle'); gr = kevin_groan(t); op = round(1.2 * gr + (0.35 if s != 'hug' else 0.0), 2)
    if s == 'sink' and t > ev('buckle'): op = 0.9
    if s == 'hug': op = max(op, 0.45)
    if s == 'floor': op = 1.6 if T_ < THD else 0.5
    PAST.matrix_world = KOM @ Matrix.Translation(J['H']) @ J['Q'].to_matrix().to_4x4() @ Matrix.Scale(KS, 4) @ Matrix.Translation(-HC0)
    sk = PH_.data.shape_keys.key_blocks; sk['open'].slider_max = 3; sk['open'].value = op * 0.62; hug = 1.0 if s == 'hug' else 0.0; cheek = smooth((T_ - THD + 0.1) / 0.2) if s != 'sink' else 0.0; sk['bulge'].value = (0.55 if s == 'sink' else 0.0) * (1 - gr) * (t < ev('buckle'))
    te, tn = build_mouth(op, lerp(-0.55, 0.62, hug)); TEE.hide_render = not te; TNG.hide_render = not tn; MO.hide_render = op < 0.12
    scare = 0.0; out = smooth((t - ev('buckle') + 0.42) / 0.34) if s == 'sink' else 0.0
    for q, nm in ((-1, 'l'), (1, 'r')):
        e = EYE[nm]; y = fy(q * EX, EZ); e['ex'].hide_render = True
        Rz = Matrix.Rotation(math.radians(q * 20), 3, 'Z'); c0 = Vector((q * EX, y + 0.05, EZ)); on_ = lambda u, v, d: c0 + Rz @ Vector((u, -0.55 * math.sqrt(max(0.05, 1 - (u / 1.22) ** 2 - (v / 1.35) ** 2)) - d, v)) - HP0
        ux = -q * 0.10 + 0.10 * math.sin(t * 3.1); vy = lerp(-0.42, 0.62, out); e['pupil'].location = on_(ux, vy, 0.02); e['glint'].location = on_(ux + 0.18, vy + 0.2, 0.17); shut = hug > 0.5 or out > 0.93 or (s == 'sink' and not out and int(t * 12) % 23 in (0, 1))
        e['pupil'].hide_render = e['glint'].hide_render = shut; k = 1.0 if shut else lerp(0.60, 0.10, scare); e['lid'].rotation_euler = (math.radians(lerp(-62, 78, k)), 0, 0); hp_ = hug > 0.5; e['arc'].hide_render = not hp_; e['white'].hide_render = e['lid'].hide_render = hp_
        ib, ob = lerp(0.50, 0.75, scare), lerp(-0.45, -0.1, scare); tube(e['brow'], [(q * x, fy(q * x, 42.9) - 0.46, 42.9 + lerp(ib, ob, u) + 0.22 * math.sin(math.pi * u)) for x, u in ((0.95, 0), (1.8, 0.3), (2.8, 0.65), (3.8, 1.0))], 0.42)
    HEAD.rotation_euler = (math.radians(1.0 * math.sin(t * 1.7)), 0, 0)
    for o, (x, z, ph, r) in zip(DROP, SWT):
        u = (t * 0.42 + ph) % 1.0; z_ = z - 3.0 * max(0.0, u - 0.45) ** 1.6 * 2.2; x_ = x + 0.10 * math.sin(6 * u) * (u > 0.45); g = min(1.0, u / 0.35) * (1 if u < 0.93 else 0.3); o.location = Vector((x_, fy(x_, z_) + 0.04, z_)) - HP0; o.scale = (r * 0.85 * g, 0.34 * g, r * 1.25 * g)
def hand_state(t):
    """The hand that let him go. Fingers already open on frame one, then it lifts away."""
    k = cl(t / 0.62); return Vector((SPOT['zen'][0] - 0.05, SPOT['zen'][1] - 0.02, Z0 + LG['zen'] + V['zen']['H'] * SC + 0.16)) + Vector((-0.5, 0.4, 7.5)) * (k ** 1.7), lerp(0.50, 1.0, smooth(t / 0.14)), t < 0.62
bpy.data.materials['kslv'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin((0.96, 0.62, 0.18)), 1)        # his buddy's sleeve, not Kevin's
TOPS = [*ZTB, *ZLM, *PLM, MUG, *BRU]
def set_props(t, s):
    inn = s not in ('floor', 'hug'); p, o_, vis = hand_state(t); build_hand(o_); HAND.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(118), 4, 'Z')
    for o in (HM, HS): o.hide_render = not (vis and s == 'hook')
    for o in TOPS + [FLOOR, SLAB]: o.hide_render = not inn
    SLAB.hide_render = s in ('floor', 'hug'); full = s in ('sink', 'floor', 'hug')
    for o in BATH: o.hide_render = not full
    for o in [BAS, *FAU]: o.hide_render = s != 'sink'
    BACKW.hide_render = s != 'zz'
    far = s in ('hook', 'wide')
    for o in TOPS: o.hide_render = not (far or s == 'sink')            # nothing with words on it sits behind a caption
    LIDP['p'], LIDP['z'] = (Vector((-6.0, 11.4, 0)), Vector((4.0, 15.0, 0))) if s in ('hook', 'wide') else (Vector((-5.7, 9.6, 0)), Vector((3.9, 13.4, 0)))
    if s == 'sink': LIDP['p'], LIDP['z'] = Vector((-7.0, 10.6, 0)), Vector((5.6, 9.8, 0))
    ZT.location = (LIDP['z'].x + 1.0, LIDP['z'].y + 5.75, CT + 0.01); MUG.location = (LIDP['p'].x - 1.5, LIDP['p'].y + 4.9, CT + 0.01)
    for o in BRU: o.location = MUG.location
    bpy.context.view_layer.update()      # the lid hangs off the tin, so the tin has to be placed first
    for nm, w0, c, yw in ((PLID, 1.0, LIDP['p'], 0.20), (ZLID, 0.7, LIDP['z'], -0.18)):      # the lids rattle against what they lean on when he lands
        u = t - ev('jump') + 0.1; r_ = 5.0 * w0 * math.exp(-5 * u) * abs(math.sin(15 * u)) if u > 0 else 0.0; nm.matrix_world = lean_m(c, yw, r_)
    set_kevin(t, s)

# =============================== lights ===============================
def al(loc, tgt, size, col):
    o = cast.area(sc, loc, tgt, 0, size, col); o.visible_camera = False; o.visible_glossy = False; return o
IKEY = al((-2.6, -4.6, 6.5), (0.3, 1.0, 1.0), 2.6, (1.0, 0.94, 0.86)); IFILL = al((3.8, -4.0, 4.4), (0.5, 1.2, 1.0), 2.4, (0.78, 0.88, 1.0)); IRIM = al((1.0, 5.6, 7.0), (0.2, 1, 1.6), 2.6, (1.0, 0.86, 0.78)); DAY = al((-5.5, -4.0, 17.0), (0, 4.5, 1.0), 8.0, (1.0, 0.97, 0.92))
LDK = al((-2, 0, 22), (0, 16, 5), 9.0, (1.0, 0.97, 0.92)); KK = al((-34, -26, 92), (0, 44, 74), 34, (1.0, 0.94, 0.85)); KF = al((44, -24, 60), (0, 46, 70), 34, (0.80, 0.90, 1.0)); RM = al((10, 74, 142), (0, 110, 0), 80, (1.0, 0.95, 0.88)); TK_ = al((-10, -16, 34), (0, 2, 0), 14, (1.0, 0.95, 0.88))
FK_ = al(K_(-95, 120, 190), K_(27, 75, 8), 46, (1.0, 0.95, 0.88)); FF_ = al(K_(140, 0, 170), K_(27, 75, 8), 60, (0.82, 0.90, 1.0))
if sc.world is None: sc.world = bpy.data.worlds.new('w')
sc.world.use_nodes = True; WORLD = sc.world.node_tree.nodes['Background']; _n = sc.world.node_tree.nodes; _k = sc.world.node_tree.links; _lp = _n.new('ShaderNodeLightPath'); _mr = _n.new('ShaderNodeMapRange')
_k.new(_lp.outputs['Is Camera Ray'], _mr.inputs['Value']); _k.new(_mr.outputs[0], WORLD.inputs['Strength'])
_tc = _n.new('ShaderNodeTexCoord'); _mp = _n.new('ShaderNodeMapping'); _env = _n.new('ShaderNodeTexEnvironment'); _env.image = bpy.data.images.load(os.path.join(HERE, 'art', 'room.png')); _mp.inputs['Rotation'].default_value = [math.radians(v) for v in (-8, 0, -90)]
_k.new(_tc.outputs['Generated'], _mp.inputs['Vector']); _k.new(_mp.outputs['Vector'], _env.inputs['Vector'])
_mx2 = _n.new('ShaderNodeMix'); _mx2.data_type = 'RGBA'; _q2 = [i for i in _mx2.inputs if i.type == 'RGBA']; _k.new(_lp.outputs['Is Camera Ray'], _mx2.inputs['Factor']); _q2[0].default_value = (0.95, 0.97, 1.0, 1); _k.new(_env.outputs['Color'], _q2[1]); _k.new([o for o in _mx2.outputs if o.type == 'RGBA'][0], WORLD.inputs['Color'])
def set_light(t, s):
    f = s in ('floor', 'hug'); k = s == 'sink'; i = not f and not k
    for o in (IKEY, IFILL, IRIM, DAY): o.hide_render = not i
    for o in (KK, KF, TK_): o.hide_render = not k
    for o in (FK_, FF_): o.hide_render = not f
    RM.hide_render = i; LDK.hide_render = s not in ('hook', 'wide'); LDK.data.energy = 1500
    IKEY.data.energy = 330; IFILL.data.energy = 110; IRIM.data.energy = 230; DAY.data.energy = 1650 if s not in ('hook', 'wide') else 1350; KK.data.energy = 60000; KF.data.energy = 22000; TK_.data.energy = 6500; RM.data.energy = 230000; FK_.data.energy = 330000; FF_.data.energy = 110000; RM.hide_render = i or s == 'hug'
    _mr.inputs['To Min'].default_value = 0.46 if i else 0.34; _mr.inputs['To Max'].default_value = 1.15
# =============================== cameras ===============================
cams = {}
def camf(name, f, lens, fstop):
    co = cast.camera(sc, (0, 0, 0), (0, 0, 1), lens=lens, fstop=fstop); co.name = name; co.data.clip_start = 0.05; co.data.clip_end = 1000; cams[name] = dict(o=co, f=f)
def at(loc, tgt): return Vector(loc), Vector(tgt)
def thump(t, z=1.0): return Vector((0, 0, sum(am * z * math.exp(-9 * u) * math.sin(48 * u) for am, u in ((0.6, t - ev('buckle') - THIT), (0.5, t - ev('buckle') - TSH)) if 0 < u < 0.6)))
def tshake(t): return Vector((0, 0, sum(am * math.exp(-8 * u) * math.sin(46 * u) for am, u in ((0.07, t - ev('land')), (0.16, t - ev('jump') + 0.08)) if 0 < u < 0.6)))
camf('hook', lambda t, k: (Vector((0.1, -5.6 + 0.35 * k, 3.5 - 0.5 * k)) + tshake(t), Vector((0.1, 1.2, 3.45 - 1.05 * smooth(t / 0.55))) + tshake(t)), 22.0, 5.0)
camf('zen_cu', lambda t, k: at((0.72, -4.3 + 0.2 * k, 1.75), (0.34, -0.35, 1.45)), 25, 3.2)
camf('zen_up', lambda t, k: at((0.45, -4.1 + 0.35 * k, 1.35), (0.33, -0.35, 1.45)), 25, 3.2)
camf('dave_cu', lambda t, k: at((1.55, -3.35 + 0.2 * k, 2.0), (2.25, 1.15, 2.0)), 24, 3.2)
camf('sarge_cu', lambda t, k: at((-1.15, -3.55 + 0.4 * k, 1.55), (-2.0, 0.95, 2.05)), 23, 3.2)
camf('sink', lambda t, k: (Vector((0.6, -34 + 1.6 * k, 15.5)) + thump(t, 0.4), Vector((0.2, 30, 31.0)) + thump(t, 0.4)), 22.5, 9.0)
camf('hug', lambda t, k: at(K_(28, 56 + 6 * k, 216 - 12 * k), K_(28, 90 + 5 * k, 8)), 26, 5.0)
camf('wide', lambda t, k: (Vector((0.1, -5.55, 3.3)) + tshake(t), Vector((0.1, 1.2, 2.5)) + tshake(t)), 23.0, 5.0)
camf('dave_b', lambda t, k: at((1.75, -4.0 + 0.55 * k, 2.0), (1.62, 1.15, 2.0)), 24, 3.2)
def shot_at(t):
    cur, start = TL['shots'][0][1], 0
    for t0, s in TL['shots']:
        if t >= t0 - 1e-6: cur, start = s, t0
    nxt = min([t0 for t0, s in TL['shots'] if t0 > t] + [TL['length']]); return cur, (t - start) / max(0.1, nxt - start)
def pose_all(t):
    s, k = shot_at(t); s = os.environ.get('SHOT', s)
    co = cams[s]['o']; loc, tgt = cams[s]['f'](t, smooth(k)); loc = loc + Vector((math.sin(t * 1.7), math.cos(t * 1.3), math.sin(t * 2.3))) * 0.008; co.location = loc; co.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
    for nm in P: place(nm, t, s)
    set_props(t, s); set_light(t, s); bpy.context.view_layer.update()
    if s not in ('floor', 'hug'):
        for nm in P: set_limbs(nm, t, *AIR[nm])
    co.data.dof.focus_object = None; co.data.dof.focus_distance = {'hook': 6.2, 'wide': 6.6, 'sink': 66}.get(s, (tgt - loc).length)
    if s in ('floor', 'hug'): co.data.dof.focus_distance = (tgt - loc).length - 12
    bpy.context.view_layer.update(); return s
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_NOISE' and n.inputs['Detail'].default_value > 3: n.inputs['Detail'].default_value = 3
frames = [int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else list(range(1, NF + 1))
if os.environ.get('CHECK'):
    groups = {nm: [o for o in cast.parts(P[nm])] + [c for c in P[nm].children_recursive if c.type == 'MESH' and 'expr' not in c and 'crumbs' not in c.name] for nm in P}
    groups = {k: list(dict.fromkeys(v)) for k, v in groups.items()}
    for nm in P: groups['limb_' + nm] = [LIMB[nm]] + ([ARM[nm]] if nm != 'zen' else [])
    groups.update(shell=[FLOOR], hand=[HM, HS], zlid=ZLM, zbase=ZTB, plid=PLM, mug=[MUG], slab=[SLAB], basin=[BAS], faucet=FAU, floor=[BATH[0]], tub=BATH[5:7], bmat=[BMAT], kevin=[PH_, HAIR], body=[PANTS, TOP], palms=[o for g in PALM.values() for o in g.children], feet=[o for g in FOOT.values() for o in g.children])
    for o in [*LIMB.values(), *ARM.values(), PANTS, TOP, HM, HS]:
        for m_ in o.modifiers: m_.show_viewport = False      # the raw clay balls have the same outline and check far quicker
    base = {frozenset(('limb_' + nm, nm)) for nm in P} | {frozenset((a_, b2)) for a_, b2 in (('body', 'palms'), ('body', 'feet'), ('kevin', 'body'), ('floor', 'palms'), ('floor', 'feet'), ('slab', 'palms'), ('slab', 'faucet'), ('floor', 'body'), ('floor', 'kevin'), ('floor', 'tub'), ('floor', 'bmat'))} | {frozenset(('shell', 'limb_' + nm)) for nm in P}; bad = []
    for f in frames:
        t = T(f); s_ = pose_all(t); bad += [(f, a_, b2) for (_, a_, b2) in cast2.check_contacts(groups, [f], allow=base | ({frozenset(('kevin', 'palms'))} if s_ == 'floor' else set()))]     # his cheek comes down on his own hand
    print('CONTACTS', len(bad)); [print('  frame', f, round(T(f), 2), shot_at(T(f))[0], a_, b2) for f, a_, b2 in bad[:300]]; sys.exit(0)
for f in frames:
    t = T(f); sc.frame_current = f; s = pose_all(t); p = os.path.join(out_dir, f'{f:04d}.png')
    cast.render(sc, p[:-4] + '_tmp.png'); os.replace(p[:-4] + '_tmp.png', p); print('frame', f, s, round(t, 2), flush=True)
