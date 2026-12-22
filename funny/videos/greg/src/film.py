"""Greg can handle it (standalone, Dec 22 2026). Built on the clay kit. Greg is only ever two clay hands and a muffled voice.
usage: film.py -- out_dir samples res_pct.  env FRAMES=1,50, CHECK=1 contact check, SHOT=name forces a camera.
1 unit is about 1.8 cm. Three sets share the origin and only the one in shot is switched on."""
import sys, os, json, math, random, time
sys.path.insert(0, '/tmp/kit/docs/tin'); sys.path.insert(0, '/tmp/kit2')
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix, noise
import types
# one extra face for the kit, 'mild', flat mouth and half open eyes with pupils that can look around
_src = open('/tmp/kit2/cast2.py').read()
_src = _src.replace("'shut', 'smug')", "'shut', 'smug', 'mild')", 1).replace("    elif base == 'smug':", "    elif base == 'mild':\n        eye(-1, er * 0.98, er * 0.80, pupil=(0.0, 0.0), lid=0.10); eye(1, er * 0.98, er * 0.80, pupil=(0.0, 0.0), lid=0.10); brows(0.0, -0.01, 0.0)\n        mouth_open(0.06, 0.035) if opened else mouth_closed('flat')\n    elif base == 'smug':", 1)
cast2 = types.ModuleType('cast2'); cast2.__file__ = '/tmp/kit2/cast2.py'; exec(compile(_src, '/tmp/kit2/cast2.py', 'exec'), cast2.__dict__); cast = cast2.cast
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import hand
a = sys.argv[sys.argv.index('--') + 1:]; out_dir, samples, res = a[0], int(a[1]), int(a[2])
TL = json.load(open(os.path.join(HERE, 'TIMELINE.json'))); FPS = TL['fps']; NF = int(round(TL['length'] * FPS)); L_ = TL['lines']; os.makedirs(out_dir, exist_ok=True)
def T(f): return (f - 1) / FPS
def cl(k): return max(0.0, min(1.0, k))
def smooth(k): k = cl(k); return k * k * (3 - 2 * k)
def ev(n, d=0.0): return TL['events'][n] + d
def ss(t, a_, d): return smooth((t - a_) / d)
def lerp(a_, b_, k): return a_ + (b_ - a_) * k
def ring(u, k, w): return math.exp(-k * u) * math.cos(w * u) if u >= 0 else 0.0
rad = math.radians; V3 = lambda *p: Vector(p)
RX = lambda d: Matrix.Rotation(rad(d), 4, 'X'); RY = lambda d: Matrix.Rotation(rad(d), 4, 'Y'); RZ = lambda d: Matrix.Rotation(rad(d), 4, 'Z'); TR = lambda *p: Matrix.Translation(p if len(p) == 3 else p[0])
sc = cast.new_scene(samples, (1080, 1920)); sc.render.resolution_percentage = res; sc.cycles.denoising_quality = os.environ.get('DN', 'HIGH'); sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.015; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 4
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.render.use_persistent_data = True; sc.cycles.sample_clamp_indirect = 4
lin = cast.lin; SETS = {k: bpy.data.collections.new(k) for k in ('TIN', 'LIP', 'BATH', 'ALL')}
for c_ in SETS.values(): sc.collection.children.link(c_)
CUR = ['TIN']; C = SETS['ALL']
from PIL import Image as _I; _px = np.asarray(_I.open(os.path.join(HERE, 'art/prints.png'))).astype(np.float32) / 65535
_img = bpy.data.images.new('prints', _px.shape[1], _px.shape[0], float_buffer=True, is_data=True); _img.pixels.foreach_set(np.repeat(_px[::-1, :, None], 4, 2).ravel()); _img.update(); _img.pack()
def clay(name, col, rough=0.72, coat=0.0, bump=0.4, tile=6.6, emis=0.0):
    """matte clay with pressed in finger prints. tile is how many units one print sheet covers"""
    m = cast.mat(name, col, rough=rough, coat=coat, emis=emis); m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = coat; m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.3
    if bump:
        nt = m.node_tree; N = nt.nodes; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3; im = N.new('ShaderNodeTexImage'); im.image = _img; im.projection = 'BOX'; im.projection_blend = 0.3; im.interpolation = 'Cubic'
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.055 * tile / 6.6; nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], im.inputs[0]); nt.links.new(im.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m
def into(o):
    for u in list(o.users_collection): u.objects.unlink(o)
    SETS[CUR[0]].objects.link(o); return o
def smo(o): o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); return o
def meshob(n, m, par=None): o = bpy.data.objects.new(n, bpy.data.meshes.new(n)); SETS[CUR[0]].objects.link(o); o.data.materials.append(m); o.parent = par; return o
def group(n, par=None): o = bpy.data.objects.new(n, None); SETS[CUR[0]].objects.link(o); o.parent = par; return o
def fill(o, vv, ff): m = o.data; m.clear_geometry(); m.from_pydata([tuple(p) for p in vv], [], ff); m.polygons.foreach_set('use_smooth', [True] * len(ff)); m.update(); return o
def boxo(n, size, loc, m, bevel=0.0, par=None, seg=4):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = n; o.scale = size; bpy.ops.object.transform_apply(scale=True); o.location = loc
    if bevel: bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = seg
    o.data.materials.append(m); into(smo(o)); o.parent = par; return o
def ball(n, loc, r, m, par=None, sub=4): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); o = into(smo(bpy.context.object)); o.name = n; o.data.materials.append(m); o.parent = par; o.location = loc; o.scale = r; return o
def turned(n, prof, m, par=None, seg=96): o = cast.lathe(n, prof, SETS[CUR[0]], seg=seg); cast.finish(o, m, sub=0); o.parent = par; return o
def tube(o, P, R, NR=16):
    P = [Vector(p) for p in P]; n = len(P); R = R if isinstance(R, (list, tuple)) else [R] * n; vv, ff = [], []; tg = (P[1] - P[0]).normalized(); x = tg.orthogonal().normalized()
    for i in range(n):
        tg = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized(); x = (x - tg * x.dot(tg)).normalized(); y = tg.cross(x); vv += [P[i] + (x * math.cos(2 * math.pi * j / NR) + y * math.sin(2 * math.pi * j / NR)) * R[i] for j in range(NR)]
    for i in range(n - 1): ff += [(i * NR + j, i * NR + (j + 1) % NR, (i + 1) * NR + (j + 1) % NR, (i + 1) * NR + j) for j in range(NR)]
    ff += [tuple(range(NR - 1, -1, -1)), tuple(range((n - 1) * NR, n * NR))]; return fill(o, vv, ff)
_ic = bmesh.new(); bmesh.ops.create_icosphere(_ic, subdivisions=3, radius=1.0); ICV = np.array([v.co[:] for v in _ic.verts]); ICF = np.array([[v.index for v in f.verts] for f in _ic.faces])
def balls(o, P, R):
    P = np.asarray(P, float); R = np.asarray(R, float)[:, None]; vv = (P[:, None] + ICV[None] * R[:, None]).reshape(-1, 3); ff = (ICF[None] + (np.arange(len(P)) * len(ICV))[:, None, None]).reshape(-1, 3); m = o.data; m.clear_geometry(); m.from_pydata(vv.tolist(), [], ff.tolist()); m.polygons.foreach_set('use_smooth', [True] * len(ff)); m.update(); return o
def remesh(o, vox, it): a_ = o.modifiers.new('rm', 'REMESH'); a_.mode = 'VOXEL'; a_.voxel_size = vox; a_.use_smooth_shade = True; b_ = o.modifiers.new('sm', 'SMOOTH'); b_.factor = 0.5; b_.iterations = it; return o
def crom(P, n):
    P = [Vector((*p, 0)[:3]) for p in P]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        for j in range(n): u = j / n; a_, b_, c_, d_ = P[i - 1:i + 3]; out.append(0.5 * ((2 * b_) + (c_ - a_) * u + (2 * a_ - 5 * b_ + 4 * c_ - d_) * u * u + (3 * b_ - a_ - 3 * c_ + d_) * u ** 3))
    return out + [P[-2]]
LABEL = os.path.join(HERE, 'art/label.png')
if not os.path.exists(LABEL): cast.make_label(LABEL)
# =============================== set 1 and 5, the tin from inside ===============================
CUR[0] = 'TIN'; R_IN, H_IN = 6.0, 3.6; inner = clay('inner', (0.66, 0.84, 0.96), bump=0.12, tile=14)
FLOOR = turned('in_shell', [(0.0, -0.2), (R_IN + 0.3, -0.2), (R_IN + 0.3, H_IN - 0.08), (R_IN + 0.22, H_IN), (R_IN + 0.08, H_IN), (R_IN, H_IN - 0.08), (R_IN, 0.30), (R_IN - 0.09, 0.09), (R_IN - 0.30, 0.0), (0.0, 0.0)], inner, seg=192)
LID = group('lid'); LIDP = [turned('lid_shell', [(0.0, 0.0), (R_IN + 0.45, 0.0), (R_IN + 0.45, 0.45), (0.0, 0.45)], clay('lidwhite', (0.97, 0.96, 0.93), bump=0.1), LID), turned('lid_ring', [(R_IN - 0.35, 0.0), (R_IN - 0.35, -0.07), (0.0, -0.07)], clay('coverin', (0.16, 0.62, 0.98), bump=0.1), LID)]
_pl = turned('lid_print', [(0.0, -0.085), (2.75, -0.085)], cast.disc_texture_mat('pedro_in', LABEL, 2.75), LID, 128); _pl.location = (0, 2.35, 0); LIDP.append(_pl)      # the inside of the lid is printed too, so Pedro reads while it opens
_mp = [n for n in _pl.data.materials[0].node_tree.nodes if n.type == 'MAPPING'][0]; _mp.inputs['Scale'].default_value[1] *= -1
_bs = _pl.data.materials[0].node_tree.nodes['Principled BSDF']; _bs.inputs['Roughness'].default_value = 0.75; _bs.inputs['Coat Weight'].default_value = 0
# =============================== set 2 and 3, inside the lip. gum, lower teeth behind, soft floor ===============================
CUR[0] = 'LIP'; gum = clay('gum', (0.93, 0.30, 0.36), bump=0.55, tile=5.5); gumb = gum.node_tree.nodes['Principled BSDF']; gumb.inputs['Subsurface Weight'].default_value = 0.12; gumb.inputs['Subsurface Radius'].default_value = (0.5, 0.12, 0.1)
enamel = clay('enamel', (0.99, 0.95, 0.84), rough=0.6, bump=0.25, tile=5); cav = clay('cav', (0.36, 0.05, 0.10), bump=0.2, tile=12); TW = 1.62; ARC = 0.030
prof = crom([(-14, 2.4), (-10, 1.5), (-7.5, 0.55), (-5.2, 0.08), (-3.2, 0.0), (-1.4, 0.0), (0.5, 0.0), (0.98, 0.07), (1.28, 0.42), (1.42, 1.1), (1.45, 1.9), (1.55, 2.5), (1.85, 2.78), (2.5, 2.8), (6, 2.7)], 8)
def gum_pt(x, y, z):
    wall = smooth((z - 0.12) / 0.8) * smooth((y - 0.9) / 0.4); k = math.cos(math.pi * x / TW) ** 2; y2 = y + ARC * x * x * smooth((y - 0.2) / 1.2) - 0.20 * k * wall; z2 = z + 0.42 * (1 - k) ** 2 * smooth((z - 1.7) / 1.0)
    n = noise.noise(Vector((x * 0.55, y * 0.55, z * 0.8))); y2 -= 0.10 * n * wall; z2 += 0.16 * noise.noise(Vector((x * 0.4 + 5, y * 0.4, 0))) * smooth((-1.6 - y) / 2.0); return (x, y2, z2)
NX = 260; XW = 13.0; vv = [gum_pt(-XW + 2 * XW * i / NX, p.x, p.y) for i in range(NX + 1) for p in prof]; M_ = len(prof); GUM = fill(meshob('gum', gum), vv, [(i * M_ + j, (i + 1) * M_ + j, (i + 1) * M_ + j + 1, i * M_ + j + 1) for i in range(NX) for j in range(M_ - 1)])
TEETH = []
for i in range(-7, 8):
    x = i * TW; o = boxo(f'tooth{i}', (TW * 0.955, 1.0, 3.3), (x, 1.92 + ARC * x * x, 3.55 + 0.06 * math.sin(i * 2.3)), enamel, 0.36, seg=6); o.rotation_euler = (rad(4), rad(1.6 * math.sin(i * 1.7)), math.atan(2 * ARC * x)); TEETH.append(o)
    o = boxo(f'toothu{i}', (TW * 0.955, 1.0, 3.6), (x, 3.3 + ARC * x * x, 8.9 + 0.08 * math.sin(i * 3.1)), enamel, 0.40, seg=6); o.rotation_euler = (0, 0, math.atan(2 * ARC * x)); TEETH.append(o)
TEETH.append(boxo('cav', (60, 0.5, 60), (0, 12, 10), cav)); UPG = boxo('upgum', (30, 3.2, 6), (0, 4.6, 12.6), gum, 1.2); TEETH.append(UPG)
sweatm = clay('sweatdrop', (0.10, 0.66, 1.0), rough=0.55, bump=0.2, tile=3)
_dp = [(0, -0.62)] + [(math.sin(rad(q)) * 0.62, -0.62 * math.cos(rad(q))) for q in range(15, 106, 10)] + [(0.50, 0.42), (0.36, 0.72), (0.22, 1.02), (0.10, 1.28), (0.0, 1.38)]
_rd = random.Random(8); DROPS = []
#       land time after 'rain', x, y, size
_ds = [(0.40, 1.95, -0.95, .40), (0.80, -2.0, -0.75, .46), (1.10, 0.15, -1.75, .42), (1.55, -2.7, -1.6, .40), (1.95, 2.2, -1.5, .48), (2.30, -3.1, -0.7, .38), (2.65, 0.75, -2.2, .44), (3.0, 0.9, -1.0, .46), (3.35, 2.6, -2.7, .40), (3.62, -2.1, -0.9, .50), (3.95, 0.3, -1.9, .42), (4.3, -2.8, -1.7, .46), (4.6, 2.5, -1.4, .50), (4.9, -2.1, -0.75, .44), (5.2, 0.1, -1.6, .48), (5.5, 1.9, -1.9, .42), (5.8, -2.6, -1.8, .50), (6.1, 0.8, -1.3, .46), (6.4, -1.95, -0.8, .44), (6.7, 0.2, -2.1, .50), (7.0, 1.6, -1.6, .46), (7.3, -2.7, -1.5, .44), (7.6, .6, -1.5, .46)]
for k, d_ in enumerate(_ds): o = turned(f'drop{k}', _dp, sweatm, seg=40); md = o.modifiers.new('s', 'SUBSURF'); md.levels = md.render_levels = 1; DROPS.append((o, d_))
# =============================== set 4, the bathroom floor ===============================
CUR[0] = 'BATH'; tA = clay('tA', (0.98, 0.93, 0.82), bump=0.2, tile=9); tB = clay('tB', (0.98, 0.66, 0.20), bump=0.2, tile=9); tW = clay('tW', (0.12, 0.62, 0.66), bump=0.2, tile=9); grout = clay('grout', (0.80, 0.76, 0.68), bump=0.1); por = clay('por', (0.98, 0.97, 0.95), rough=0.55, bump=0.25, tile=10); seatm = clay('seatm', (0.96, 0.95, 0.92), rough=0.55, bump=0.2, tile=10)
BFL = [boxo('grout', (80, 70, 0.5), (0, 8, -0.38), grout), boxo('groutw', (80, 0.5, 50), (0, 22.4, 24), grout)]; TS = 4.6
TILES = [boxo(f'ft{i}_{j}', (TS - 0.18, TS - 0.18, 0.5), ((i + 0.5) * TS, (j + 0.5) * TS - 0.4, -0.25), tA if (i + j) % 2 else tB, 0.14, seg=3) for i in range(-6, 6) for j in range(-4, 5)]
TILES += [boxo(f'wt{i}_{j}', (TS - 0.18, 0.5, TS - 0.18), ((i + 0.5) * TS, 22, (j + 0.5) * TS), tW, 0.16, seg=3) for i in range(-6, 6) for j in range(0, 9)]
TY = 8.6; SECT = [(0.0, 2.0, 5.6, 3.9), (0.7, 2.0, 5.7, 4.0), (1.5, 2.0, 5.2, 3.6), (4.2, 1.6, 4.5, 3.1), (6.6, 0.8, 5.3, 4.1), (9.0, -0.3, 7.2, 5.6), (11.2, -0.9, 8.2, 6.5), (12.5, -1.0, 8.5, 6.7), (13.0, -1.0, 8.3, 6.5), (13.15, -1.0, 7.8, 6.0), (13.0, -1.0, 6.7, 5.0), (11.5, -0.8, 6.2, 4.6), (8.5, -0.2, 4.2, 3.2), (7.0, 0.3, 1.6, 1.4), (6.9, 0.3, 0.05, 0.05)]
def loft(n, S, m, sub=2):
    K = 56; vv = [(cx + rx * math.copysign(abs(math.cos(q)) ** 0.92, math.cos(q)), TY + ry * math.copysign(abs(math.sin(q)) ** 0.92, math.sin(q)), z) for z, cx, rx, ry in S for q in [2 * math.pi * k / K for k in range(K)]]
    o = fill(meshob(n, m), vv, [(i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j) for i in range(len(S) - 1) for j in range(K)]); md = o.modifiers.new('s', 'SUBSURF'); md.levels = md.render_levels = sub; return o
BOWL = loft('bowl', SECT, por); SEAT = loft('seat', [(z + 13.75, -1.0, 7.3 + 1.35 * c_, 5.6 + 1.25 * c_) for c_, z in [(math.cos(rad(q)), 0.55 * math.sin(rad(q))) for q in range(0, 361, 30)]], seatm, 1)
SLID = turned('slid', [(0, 0), (1, 0), (1.03, 0.04), (1.0, 0.1), (0, 0.13)], seatm, seg=64); SLID.scale = (7.4, 6.6, 8.0); SLID.matrix_world = TR(7.55, TY, 21.0) @ RY(-80) @ Matrix.Diagonal((7.2, 6.5, 7.5, 1))
TANK = [boxo('tank', (6.2, 15.5, 13), (12.6, TY, 20.6), por, 1.3, seg=6), boxo('tanklid', (7.0, 16.5, 1.7), (12.6, TY, 28.0), por, 0.7, seg=5), boxo('neck', (7.0, 7.5, 6), (10.6, TY, 11.4), por, 1.6, seg=6), boxo('flush', (0.7, 3.2, 0.8), (9.0, TY - 4.6, 24.8), clay('chrome', (0.62, 0.66, 0.72), rough=0.4), 0.3)]
ROLL = [turned('roll', [(1.0, -2.6), (2.7, -2.6), (2.85, -2.4), (2.85, 2.4), (2.7, 2.6), (1.0, 2.6)], tA, seg=48)]; ROLL[0].matrix_world = TR(-6.6, 18.6, 24.5) @ RY(90); ROLL.append(boxo('sheetr', (5.0, 0.16, 5.5), (-6.6, 15.7, 21.8), tA, 0.07)); ROLL.append(boxo('rod', (7.6, 0.7, 0.7), (-6.6, 18.6, 24.5), seatm, 0.3))
_n0 = set(bpy.data.objects); PT = cast.make_tin('pedro', SETS['BATH'], label_png=LABEL, fill=False); PEDRO = [o for o in bpy.data.objects if o not in _n0 and o.type == 'MESH' and 'slotcut' not in o.name]
for o in PEDRO:
    for m in o.data.materials: b_ = m.node_tree.nodes['Principled BSDF']; b_.inputs['Roughness'].default_value = 0.65; b_.inputs['Coat Weight'].default_value = 0
PT[0].matrix_world = TR(4.3, TY * 0.74 + 5.2 - 4.1, 2.40) @ RZ(-8) @ RX(66) @ RZ(6) @ Matrix.Scale(0.78, 4)
TOI = group('toilet'); TS_ = 0.74
for o in (BOWL, SEAT, SLID, *TANK): mw = o.matrix_world.copy() if o is SLID else o.matrix_basis.copy(); o.parent = TOI; o.matrix_basis = mw
TOI.matrix_world = TR(0.6, 5.2, 0) @ Matrix.Scale(TS_, 4); TY = TY * TS_ + 5.2
# =============================== cast ===============================
CUR[0] = 'ALL'; V = cast.VARIANTS; SC = 0.85; FX = {'sarge': ('deadpan', 'deadpan_o'), 'rookie': ('curious', 'curious_o', 'mild', 'mild_o', 'nervous', 'nervous_o'), 'dave': ('mild', 'mild_o')}
P = {n: cast.make_pouch(n, n, coll=C, expr=f[0], faces=f, scale=SC) for n, f in FX.items()}
XP = [(-1.85, 2.5, 18), (1.85, 2.6, -16), (-3.5, 1.4, 40), (3.5, 1.5, -40)]
P.update({f'x{k}': cast.make_pouch(f'x{k}', 'extra', coll=C, expr='mild', faces=('mild',), scale=SC) for k in range(4)}); ORDER = list(P)
PARTS = {n: cast.parts(r) for n, r in P.items()}; BODY = {n: next(o for o in r.children if 'expr' not in o) for n, r in P.items()}; GEO = {n: cast.Pouch(W=V[v]['W'], T=V[v]['T'], H=V[v]['H']) for n, v in [(q, q if q in V else 'extra') for q in P]}
def dark(name, col): m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.6; return m
_dm = dark('mouth_open', (0.045, 0.006, 0.01)); _dt = dark('tongue_dark', (0.32, 0.04, 0.07))
for pp in PARTS.values():
    for o in pp:
        if o['expr'].endswith('_o') or o['expr'] == 'curious':
            if '.mouth' in o.name: o.data.materials.clear(); o.data.materials.append(_dm)
            elif '.tongue' in o.name: o.data.materials.clear(); o.data.materials.append(_dt)
for n, b_ in BODY.items():
    q = b_.data.materials[0].node_tree.nodes['Principled BSDF']; q.inputs['Roughness'].default_value = 0.72; q.inputs['Coat Weight'].default_value = 0.0; q.inputs['Specular IOR Level'].default_value = 0.3
for m in cast._shared.values():
    b_ = m.node_tree.nodes['Principled BSDF']; b_.inputs['Coat Weight'].default_value = 0.15; b_.inputs['Roughness'].default_value = max(0.35, b_.inputs['Roughness'].default_value)
def show(n, vis):
    BODY[n].hide_render = not vis
    if not vis:
        for o in PARTS[n]: o.hide_render = True
SQ = {n: 1.0 for n in P}
def pose(n, loc, yaw=0.0, face=None, look=(0, 0), lean=0.0, fwd=0.0, sq=1.0, blink=0.0, M=None):
    show(n, True); r = P[n]; r.matrix_world = (M if M is not None else TR(*loc) @ RZ(yaw)) @ Matrix.Scale(SC, 4); cast.set_expression(r, face); cast.pose(r, lean=lean, lean_fwd=fwd, squash=sq, blink=blink); SQ[n] = sq
    for o in PARTS[n]:
        if o['expr'] == face and any(q in o.name for q in ('.pup', '.eye', '.hi')): o.delta_location = (look[0] * 0.055, 0, look[1] * 0.055)
def line_at(who, t): return next((l for l in L_ if l['who'] == who and l['t'] - 0.02 <= t < l['t'] + l['dur']), None)
def talk(who, base, t): l = line_at(who, t); return base + '_o' if l and l['env'][min(len(l['env']) - 1, int((t - l['t'] + 0.02) * 50))] > 0.30 else base
def blinks(t, *ts): return 1.0 if any(abs(t - b) < 0.07 for b in ts) else 0.0
def breathe(n, t): return 1 + 0.008 * math.sin(t * 2.2 + ORDER.index(n) * 1.9)
# =============================== the tiny seatbelt ===============================
strapm = clay('strap', (0.16, 0.17, 0.24), bump=0.15, tile=2); metal = clay('metal', (0.70, 0.73, 0.78), rough=0.45, bump=0.1, tile=2); redb = clay('redb', (0.93, 0.13, 0.13), rough=0.5, bump=0.1, tile=2); bodyb = clay('bodyb', (0.12, 0.12, 0.17), rough=0.6, bump=0.1, tile=2)
BELT = dict(sh=meshob('b_sh', strapm), lap=meshob('b_lap', strapm), stalk=meshob('b_stalk', strapm)); BUCK = group('buckle'); TONG = group('tongue')
BUCKP = [boxo('bk0', (0.30, 0.16, 0.36), (0, 0, 0), bodyb, 0.05, BUCK), boxo('bk1', (0.20, 0.06, 0.13), (0, -0.09, 0.04), redb, 0.028, BUCK)]; TONGP = [boxo('tg0', (0.24, 0.07, 0.27), (0, 0, 0), metal, 0.03, TONG), boxo('tg1', (0.13, 0.05, 0.22), (0, 0, -0.17), metal, 0.02, TONG)]
ANCH = [turned(f'an{k}', [(0, 0.10), (0.10, 0.10), (0.17, 0.05), (0.18, -0.06), (0, -0.06)], metal, seg=32) for k in range(3)]; BALL = [*BELT.values(), *BUCKP, *TONGP, *ANCH]
def surf(n, ph, z, off):
    """point on the pouch at angle ph (degrees, -90 is the front) and height z, pushed out by off. Pouch space, squash included."""
    g = GEO[n]; A, B = g.half_width(z), g.half_thick(z); p = g.p; c, s = math.cos(rad(ph)), math.sin(rad(ph)); f = lambda c, s: Vector((A * math.copysign(abs(c) ** (2 / p), c), B * math.copysign(abs(s) ** (2 / p), s), z))
    q = f(c, s); e = Vector((math.copysign(abs(q.x / A) ** (p - 1), c) / A, math.copysign(abs(q.y / B) ** (p - 1), s) / B, 0)).normalized(); w = 1 / math.sqrt(SQ[n]); q = q + e * off; return Vector((q.x * w, q.y * w, q.z * SQ[n])), e
def ribbon(o, P_, N_, w, th):
    vv, ff = [], []; n = len(P_); cs = [(-1, -.5), (-.9, -1), (.9, -1), (1, -.5), (1, .5), (.9, 1), (-.9, 1), (-1, .5)]; K = len(cs)
    for i in range(n):
        tg = (P_[min(n - 1, i + 1)] - P_[max(0, i - 1)]).normalized(); nn = (N_[i] - tg * N_[i].dot(tg)).normalized(); wd = tg.cross(nn); vv += [P_[i] + wd * (w / 2 * a_) + nn * (th / 2 * b_) for a_, b_ in cs]
    for i in range(n - 1): ff += [(i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j) for j in range(K)]
    ff += [tuple(range(K - 1, -1, -1)), tuple(range((n - 1) * K, n * K))]; fill(o, vv, ff)
PH0, PH1 = -192.0, -38.0; ZB = 0.46      # the strap comes round his right side and lands on the buckle at the front of the other hip
def set_belt(n, k, anchors, up=1.0):
    """k 0 parked at his side, 1 clicked in. anchors are world points for shoulder, lap, buckle"""
    for o in BALL: o.hide_render = False
    M = P[n].matrix_world; inv = M.inverted(); R3 = M.to_3x3().normalized(); off = 0.078; pt = lerp(PH0 + 10, PH1, k); zt = lerp(0.92, ZB + 0.20, k) + 0.10 * math.sin(math.pi * k); lift = 0.14 * math.sin(math.pi * cl(k)) + 0.012
    def path(anchor, z0, z1, extra):
        A = inv @ anchor[0]; an = inv.to_3x3() @ anchor[1]; S = [surf(n, lerp(PH0, pt, i / 40), lerp(z0, z1, smooth(i / 40) * 0.5 + 0.5 * i / 40), off + extra + (lift * (i / 40) ** 2)) for i in range(41)]; p0, n0 = S[0]; Q = [(p0.lerp(A, 1 - i / 10) + Vector((0, 0, -0.05 * math.sin(math.pi * i / 10))), (n0.lerp(an.normalized(), 1 - i / 10)).normalized()) for i in range(10)]
        q = Q + S; return [M @ a_ for a_, _ in q], [(M.to_3x3() @ b_).normalized() for _, b_ in q]
    ribbon(BELT['sh'], *path(anchors[0], 1.22, zt, 0.030), 0.150, 0.030); ribbon(BELT['lap'], *path(anchors[1], 0.36, zt - 0.04, 0.0), 0.150, 0.030)
    def at(o, ph, z, of, roll):
        p, e = surf(n, ph, z, of); y = -(R3 @ e); zz = R3 @ Vector((0, 0, 1)); x = y.cross(zz).normalized(); o.matrix_world = Matrix.Translation(M @ p) @ Matrix((x, y, x.cross(y))).transposed().to_4x4() @ RY(roll) @ Matrix.Scale(0.95, 4)
    at(TONG, pt + 3, zt + 0.02 - 0.0 * k, off + 0.105 + lift, lerp(-38, 0, smooth((k - 0.55) / 0.35))); at(BUCK, PH1 + 3, ZB - 0.13, off + 0.105, 0)
    S = [surf(n, lerp(14, PH1 + 6, i / 20), lerp(0.20, ZB - 0.24, i / 20), off) for i in range(21)]; A = inv @ anchors[2][0]; an = inv.to_3x3() @ anchors[2][1]; Q = [(S[0][0].lerp(A, 1 - i / 8), S[0][1].lerp(an.normalized(), 1 - i / 8).normalized()) for i in range(8)] + S
    ribbon(BELT['stalk'], [M @ q[0] for q in Q], [(M.to_3x3() @ q[1]).normalized() for q in Q], 0.13, 0.030)
    for o, (p, nn) in zip(ANCH, anchors): o.matrix_world = Matrix.Translation(p) @ nn.to_track_quat('Z', 'Y').to_matrix().to_4x4()
def beltk(t, a_, b_): d = b_ - a_; return 0.86 * smooth((t - a_) / (d * 0.72)) + 0.14 * smooth((t - b_ + 0.12) / 0.12)
# =============================== Greg's hands, same skin and hoodie in every shot ===============================
HS = 0.55; HB = 0.34; G = json.load(open(os.path.join(HERE, 'grip.json'))); GA, GO = np.array(G['A']), np.array(G['Aopen']); GM = Matrix(np.vstack([np.column_stack([np.array(G['R']), np.array(G['loc'])]), (0, 0, 0, 1)]).tolist())
skin = clay('skin', (0.95, 0.64, 0.48), rough=0.65, tile=9, bump=0.5); skin.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.08; nailm = clay('nail', (0.98, 0.78, 0.67), rough=0.5, bump=0.1); hood = clay('hood', (0.20, 0.62, 0.36), rough=0.9, tile=14, bump=0.6); hood2 = clay('hood2', (0.15, 0.52, 0.29), rough=0.9, tile=14, bump=0.4)
def rings(o, w, zs, rs, K=56):      # a sleeve, straight rings round the forearm so it never pinches
    w = np.asarray(w); vv = [Vector((w @ np.array((r * math.cos(2 * math.pi * k / K), r * math.sin(2 * math.pi * k / K), z))).tolist()) for z, r in zip(zs, rs) for k in range(K)]; n = len(zs)
    fill(o, vv, [(i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j) for i in range(n - 1) for j in range(K)] + [tuple(range(K - 1, -1, -1)), tuple(range((n - 1) * K, n * K))])
class Hand:
    def __init__(s, n, ln=28): s.ln = ln; s.root = group(n); s.sk = remesh(meshob(n + 'sk', skin, s.root), 0.10, 22); s.nl = [ball(f'{n}nl{k}', (0, 0, 0), (1, 1, 1), nailm, s.root) for k in range(5)]; s.cuff, s.slv = meshob(n + 'cf', hood2, s.root), meshob(n + 'sv', hood, s.root); s.all = [s.sk, *s.nl, s.cuff, s.slv]; s.key = None
    def show(s, v):
        for o in s.all: o.hide_render = not v
    def build(s, A):
        key = tuple(np.round(A, 1))
        if key == s.key: return
        s.key = key; balls(s.sk, *hand.balls(A))
        for o, (c, R, r) in zip(s.nl, hand.nails(A)): o.matrix_local = Matrix.Translation(c) @ Matrix(R.tolist()).to_4x4() @ RX(-6) @ Matrix.Diagonal((r * 0.70, r * 0.36, r * 0.95, 1))
        w = hand.wrist(A); rings(s.cuff, w, (4.8, 4.5, 4.3, 4.4, 4.8, 6.4, 6.9, 7.2), (2.6, 2.75, 3.0, 3.25, 3.4, 3.4, 3.3, 3.1))
        zz = [6.7, 6.5, 6.7, 7.2] + [8 + 1.5 * k for k in range(s.ln)]; rings(s.slv, w, zz, [3.1, 3.5, 3.85, 4.1] + [4.25 + 0.045 * k + 0.13 * math.sin(k * 2.1) * math.exp(-k / 8) for k in range(s.ln)])
H1, H2 = Hand('hr'), Hand('hl', 17)
def grasp(M, k, A2=None): H1.build(GO + (GA - GO) * k if A2 is None else A2); H1.show(True); H1.root.matrix_world = M @ Matrix.Scale(HS, 4) @ GM
def frame(f, p):      # fingers point along f, palm faces p
    f = Vector(f).normalized(); p = Vector(p); p = (p - f * p.dot(f)).normalized(); y, z = -p, -f; return Matrix((y.cross(z), y, z)).transposed().to_4x4()
# =============================== lights ===============================
def al(name, loc, tgt, size, col, E): CUR[0] = name; o = cast.area(sc, loc, tgt, E, size, col); into(o); o.visible_camera = False; o.visible_glossy = False; return o
DAY = al('TIN', (-3.5, -4.0, 13.0), (0, 0.5, 0.5), 5.0, (1.0, 0.95, 0.87), 1550); TKEY = al('TIN', (-2.6, -4.6, 3.3), (0, 0.4, 1.3), 2.0, (1.0, 0.95, 0.88), 90); TFIL = al('TIN', (3.4, -3.8, 2.8), (0, 0.5, 1.2), 2.0, (0.75, 0.88, 1.0), 35)
al('LIP', (-4.6, -7.0, 7.4), (0, 0.3, 1.6), 3.0, (1.0, 0.94, 0.86), 720); al('LIP', (5.2, -6.0, 3.4), (0, 0.5, 1.8), 4.0, (1.0, 0.72, 0.74), 210); al('LIP', (1.5, 0.2, 7.6), (0, 0.4, 1.0), 2.0, (1.0, 0.86, 0.80), 160)
al('BATH', (-10, -18, 30), (0, 2, 5), 9.0, (1.0, 0.96, 0.90), 9500); al('BATH', (16, -14, 18), (0, 2, 5), 12.0, (0.80, 0.90, 1.0), 2600); CUR[0] = 'ALL'
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; _n, _k = sc.world.node_tree.nodes, sc.world.node_tree.links; WB = _n['Background']; _lp = _n.new('ShaderNodeLightPath'); _tc = _n.new('ShaderNodeTexCoord'); _mpw = _n.new('ShaderNodeMapping'); _env = _n.new('ShaderNodeTexEnvironment'); _env.image = bpy.data.images.load(os.path.join(HERE, 'art/room.png')); _mpw.inputs['Rotation'].default_value = [rad(v) for v in (-10, 0, -90)]
_k.new(_tc.outputs['Generated'], _mpw.inputs['Vector']); _k.new(_mpw.outputs['Vector'], _env.inputs['Vector']); _mx = _n.new('ShaderNodeMix'); _mx.data_type = 'RGBA'; _cs = [i for i in _mx.inputs if i.type == 'RGBA']; _k.new(_lp.outputs['Is Camera Ray'], _mx.inputs['Factor']); _cs[0].default_value = (0.95, 0.96, 1.0, 1); _k.new(_env.outputs['Color'], _cs[1]); _k.new([o for o in _mx.outputs if o.type == 'RGBA'][0], WB.inputs['Color'])
_mr = _n.new('ShaderNodeMapRange'); _k.new(_lp.outputs['Is Camera Ray'], _mr.inputs['Value']); _k.new(_mr.outputs[0], WB.inputs['Strength'])
# =============================== shots ===============================
_cd = bpy.data.cameras.new('cam'); CAM = bpy.data.objects.new('cam', _cd); sc.collection.objects.link(CAM); sc.camera = CAM; _cd.clip_start = 0.05; _cd.clip_end = 500; _cd.dof.use_dof = True
def cam(loc, tgt, lens, fstop, roll=0.0, focus=None):
    d = (Vector(tgt) - Vector(loc)); CAM.matrix_world = Matrix.Translation(loc) @ d.to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ RZ(roll); _cd.lens = lens; _cd.dof.aperture_fstop = fstop; _cd.dof.focus_distance = (Vector(focus or tgt) - Vector(loc)).dot(d.normalized())
def set_lid(u):      # u seconds since the lid was shut. front edge comes up first, then it goes
    k = cl(u / 0.95); e = k * k * (1.6 - 0.6 * k); LID.matrix_world = TR(0, 9.0 * e ** 1.6, H_IN + 0.10 + 12.5 * e) @ TR(0, 6, 0) @ RX(-46 * smooth(k * 1.25)) @ TR(0, -6, 0)
    for o in LIDP: o.hide_render = k >= 1
    return smooth(k * 1.6)
def tinlight(k): DAY.data.energy = 1550 * (0.25 + 0.75 * k); _mr.inputs['To Min'].default_value = 0.28 + 0.34 * k; _mr.inputs['To Max'].default_value = 1.5
def tincam(t, u, push=0.0): cam((0.0, -5.15 + push, 1.95), (0.0, 0.2, 2.42), 24, 6.0, focus=(0, -1.0, 1.2))
PY = -0.45; GZ = 1.88; XS, XR = -0.565, 0.522
def others(t, look):
    for k in range(4): x, y, yaw = XP[k]; n = f'x{k}'; pose(n, (x, y, 0.004), yaw, 'mild', look, sq=breathe(n, t), blink=blinks(t % 5.3, 1.4 + 0.83 * k))
def s1(t):
    tinlight(set_lid(t + 0.22)); tincam(t, t); L0 = L_[0]; dn, pn, up = ev('down'), ev('pinch'), ev('lift'); kd = ss(t, dn, pn - dn); kp = ss(t, pn - 0.10, 0.22)
    others(t, (0.0, 0.7)); pose('dave', (-0.02, 1.75, 0.004), 0, 'mild', (0.0, 0.8), sq=breathe('dave', t), blink=blinks(t, 2.9))
    rise = 9.0 * smooth((t - up) / 1.15) ** 1.3 if t > up else 0.0; sway = 5 * math.sin((t - up) * 5) * ss(t, up, 0.3) if t > up else 0.0; gap = 0.17 * (1 - kp)
    hov = V3(0.35 * math.sin(t * 1.55 + 0.4), 0.25 + 0.15 * math.sin(t * 1.1), 1.55 + 0.12 * math.sin(t * 2.3)) * (1 - kd); hov.z += 6.5 * (1 - ss(t, 0.62, 0.75)); g = V3(0, PY, GZ + rise) + hov
    grasp(TR(g) @ RY(sway), kp); H1.show(t > 0.72); piv = TR(0, PY, GZ + rise) @ RY(sway) @ TR(0, -PY, -GZ)
    pose('sarge', 0, face=talk('sarge', 'deadpan', t), look=(0, 0), sq=1 if kp > 0 else breathe('sarge', t), blink=blinks(t, 1.75, pn + 0.02), M=piv @ TR(XS - gap, PY, 0.004) @ RZ(4 * (1 - kp)))
    wig = ss(t, 1.0, 0.25); pose('rookie', 0, face='curious', look=(-0.25 * (1 - wig), lerp(0.1, 1.0, wig)), fwd=-3 * wig * (1 - kp), sq=1 if kp > 0 else breathe('rookie', t), blink=blinks(t, 2.4), M=piv @ TR(XR + gap, PY, 0.004) @ RZ(-5 * (1 - kp)))
def lipanch(x):
    w = lambda x_, z: Vector(gum_pt(x_, 1.44 if z > 0.9 else 1.30, z)); return [(w(x - 0.42, 1.22) + V3(0, -0.12, 0), V3(0, -1, 0.1)), (w(x - 0.60, 0.50) + V3(0, -0.12, 0.02), V3(0, -0.9, 0.35).normalized()), (w(x + 0.66, 0.50) + V3(0, -0.12, 0.02), V3(0, -0.9, 0.35).normalized())]
XA = -0.78; XB = 0.80
def s2(t):
    s = ev('s2'); b0, b1 = ev('buckle'), ev('click'); k = (t - s) / (ev('s3') - s); cam((0.03, -6.35 + 0.35 * smooth(k), 2.15), (0.0, 0.2, 2.02), 31, 6.0, focus=(0, -0.2, 1.3)); _mr.inputs['To Min'].default_value = 0.30
    look = ss(t, b0 - 0.15, 0.17) * (1 - ss(t, b1 + 0.12, 0.17)); cu = ring(t - b1, 9, 18) if t > b1 else 0
    pose('sarge', (XA, 0, 0.004), 0, talk('sarge', 'deadpan', t), (0.45 * look, -0.9 * look), lean=0.0, sq=1 - 0.03 * cu, blink=blinks(t, s + 0.9, b1 + 0.25)); set_belt('sarge', beltk(t, b0, b1), lipanch(XA))
    q = L_[2]['t']; turn = ss(t, b0 + 0.45, 0.3); up_ = 1 - turn; rl = L_[1]['t']
    pose('rookie', (XB, 0, 0.004), -22 * turn, talk('rookie', 'curious', t), (-0.75 * turn, 0.9 * ss(t, rl, 0.2) * up_ - 0.5 * turn * (1 - ss(t, q - 0.1, 0.17))), lean=-2.0 * turn, sq=breathe('rookie', t), blink=blinks(t, s + 0.25, q - 0.2, L_[3]['t'] + 0.55))
def tilt(t): s = ev('s3'); w = ev('worse'); return 11.0 * smooth((t - s - 0.1) / (w - s)) + 21.0 * smooth((t - w) / 2.1) + 0.5 * math.sin(t * 1.7) * ss(t, s, 1)
def slide(t):      # sticks, slips a little, then goes
    u = t - ev('slip'); return 0.0 if u < 0 else 0.30 * smooth(u / 0.35) + (5.2 * (max(0, u - 0.55) / 1.1) ** 2)
def s3(t):
    s = ev('s3'); k = (t - s) / (ev('s4') - s); th = tilt(t); cam((0.05, -7.0, 2.3), (0.05, 0.2, 2.0), 31, 9.0, roll=th, focus=(0, -0.6, 1.3)); _mr.inputs['To Min'].default_value = 0.30; q = L_[4]['t']; q2 = L_[5]['t']; d = slide(t)
    pose('sarge', (XA, 0, 0.004), 0, talk('sarge', 'deadpan', t), (0, 0), blink=blinks(t, s + 0.6, ev('gone') - 0.5, ev('gone', 1.2))); set_belt('sarge', 1.0, lipanch(XA)); lk = ss(t, ev('rain', 0.25), 0.17) * (1 - ss(t, q2 - 0.1, 0.17)); go = ss(t, ev('slip') - 0.1, 0.17)
    if XB + d < 6.5: pose('rookie', (XB + d, -0.02, 0.004 + 0.035 * go), -8 * ss(t, q2 - 0.1, 0.2) * (1 - go) - 14 * go, talk('rookie', 'mild' if t > ev('slip') - 0.05 else 'curious', t), (-0.55 * ss(t, q2 - 0.1, 0.17) * (1 - lk), 0.9 * lk), lean=-6.0 * go * cl(d * 2), blink=blinks(t, s + 0.3, q2 + 0.5, ev('slip', 0.45)))
    g_ = V3(math.sin(rad(th)), 0, -math.cos(rad(th)))      # straight down on screen, in the tilted set
    for o, (tl, x, y, r) in DROPS:
        u = t - ev('rain') - tl; on = -0.62 < u < 0.85; o.hide_render = not on
        if not on: continue
        up_ = -g_.to_track_quat('Z', 'Y').to_matrix().to_4x4().col[2].to_3d(); Rg = (-g_).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        if u < 0: w = -u; st = 1 + 0.10 * math.sin(20 * u); o.matrix_world = TR(V3(x, y, r * 0.6) - g_ * (5.0 * w + 11.0 * w * w)) @ Rg @ Matrix.Diagonal((r / st, r / st, r * 1.05 * st, 1))
        else: f_ = smooth(u / 0.10); m_ = 1 - smooth((u - 0.40) / 0.42); wd = r * lerp(1, 1.75, f_) * lerp(0.6, 1, m_); ht = r * lerp(1.0, 0.36, f_) * m_ + 0.004; o.matrix_world = TR(x + 1.1 * math.sin(rad(th)) * u * u * 2, y, 0.02) @ Matrix.Diagonal((wd, wd * 0.92, ht, 1))
def lying(n, x, y, yaw, head, back):      # on his side on the tile, front to the camera. head 1 points right, -1 left
    M = TR(x, y, 0) @ RZ(yaw) @ RX(-back) @ RY(90 * head) @ TR(0, 0, -GEO[n].H * SC / 2); q = M @ Matrix.Scale(SC, 4); z = min((q @ v.co).z for v in BODY[n].data.vertices); return TR(0, 0, 0.012 - z) @ M
def s4(t):
    s = ev('s4'); cam((0.0, -12.4, 4.3), (0.1, 0.0, 3.15), 27, 9.0, focus=(0, -4.6, 0.5)); _mr.inputs['To Min'].default_value = 0.42; br = 0.10 * math.sin((t - s) * 2.6)
    q, q2 = L_[7]['t'], L_[8]['t']; lk = ss(t, q - 0.15, 0.17) * (1 - ss(t, q2 + 1.2, 0.2))
    pose('sarge', 0, face=talk('sarge', 'deadpan', t), blink=blinks(t, s + 0.55, q2 + 1.05), M=lying('sarge', -1.33, -4.7, 7, 1, 12)); pose('rookie', 0, face=talk('rookie', 'curious', t), look=(0.1, 0.8 * lk), blink=blinks(t, s + 0.35, q2 + 0.4), M=lying('rookie', 1.36, -4.6, -8, -1, 12))
    A = hand.REST.copy(); A[[0, 4, 8, 12]] = (14, 16, 18, 20); A[[3, 7, 11, 15]] = 8; A[[2, 6, 10, 14]] = (16, 18, 18, 18); A[[1, 5, 9, 13]] = (-13, -4, 5, 14); A[21] = 6; A[16] = -2; H1.build(A); H1.show(True); H1.root.matrix_world = TR(-3.9, TY - 5.4, 6.7 + br * 0.6) @ frame((1, -0.03, -0.14), (0.0, 1, 0.22)) @ Matrix.Scale(HB, 4)
    B = hand.REST.copy(); B[[0, 4, 8, 12]] = (50, 52, 54, 56); B[[2, 6, 10, 14]] = (40, 40, 40, 40); B[[3, 7, 11, 15]] = 14; B[[1, 5, 9, 13]] = (-6, -2, 3, 8); B[21] = -8; B[22] = -26; H2.build(B); H2.show(True); H2.root.matrix_world = TR(1.3, TY - 2.35, 11.7 + br * 0.6) @ frame((0.50, -0.86, -0.02), (0, 0, -1)) @ Matrix.Diagonal((-HB, HB, HB, 1))
D5 = (0.0, PY)
def s5(t):
    s = ev('s5'); u = t - s; tinlight(set_lid(u + 0.10)); tincam(t, u, 0.40 * ss(t, ev('buckle5') - 0.2, 1.2)); others(t, (0.0, 0.9 * ss(t, s + 0.5, 0.2))); b0, b1 = ev('buckle5'), ev('click5'); f_ = int(round(t * FPS)); r_ = random.Random(f_ * 7 + 1)
    sh = lambda a_: a_ * (1 if f_ % 2 else -1) * r_.uniform(0.55, 1.0); up_ = ss(t, ev('up') - 0.15, 0.25) * (1 - ss(t, b0 - 0.25, 0.17)); dn = ss(t, b0 - 0.2, 0.17) * (1 - ss(t, b1 + 0.12, 0.17)); cu = ring(t - b1, 9, 18) if t > b1 else 0
    g = V3(0.15 + sh(0.075), PY + 0.25 + sh(0.03), GZ + 1.75 + 6.5 * (1 - ss(t, s + 0.72, 0.75)) + sh(0.045)); grasp(TR(g) @ RY(sh(1.9)) @ RZ(sh(1.2)), 0.0, GO + np.array([sh(2.0) for _ in range(21)] + [0, 0])); H1.show(u > 0.84)
    pose('dave', (*D5, 0.004), 0, 'mild', (0.42 * dn, 1.0 * up_ - 0.85 * dn), fwd=-9 * up_, sq=1 - 0.03 * cu, blink=blinks(t, s + 0.8, ev('up', 0.02), b1 + 0.24))
    set_belt('dave', beltk(t, b0, b1), [(V3(-0.98, PY + 0.95, 0.08), V3(0, 0, 1)), (V3(-1.12, PY + 0.55, 0.08), V3(0, 0, 1)), (V3(1.0, PY + 0.60, 0.08), V3(0, 0, 1))])
SHOT = dict(s1=(s1, 'TIN'), s2=(s2, 'LIP'), s3=(s3, 'LIP'), s4=(s4, 'BATH'), s5=(s5, 'TIN'))
def shot_at(t): return [s for t0, s in TL['shots'] if t >= t0 - 1e-6][-1]
def pose_all(t):
    s = os.environ.get('SHOT', shot_at(t)); f, st = SHOT[s]
    for n in P: show(n, False)
    for o in [*BALL, *H1.all, *H2.all]: o.hide_render = True
    for o, _ in DROPS: o.hide_render = True
    for k in ('TIN', 'LIP', 'BATH'): SETS[k].hide_render = k != st
    f(t); bpy.context.view_layer.update(); return s
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_NOISE' and n.inputs['Detail'].default_value > 3: n.inputs['Detail'].default_value = 3
frames = [int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else list(range(1, NF + 1))
if os.environ.get('CHECK'):
    fz = lambda *q: frozenset(q); bad = []; base = {n: [BODY[n]] for n in P}; base.update({n + '_face': PARTS[n] for n in ('sarge', 'rookie', 'dave')})
    for f in frames:
        t = T(f); s = pose_all(t); g = {n: o for n, o in base.items()}; g.update(strap_sh=[BELT['sh']], strap_lap=[BELT['lap']], stalk=[BELT['stalk']], buck=BUCKP, tong=TONGP, handR=H1.all[:1] + [H1.cuff, H1.slv], handL=H2.all[:1] + [H2.cuff, H2.slv])
        if s in ('s1', 's5'): g.update(tin=[FLOOR], lid=LIDP)
        elif s in ('s2', 's3'): g.update(gum=[GUM], teeth=TEETH, **{f'drop{k}': [o] for k, (o, _) in enumerate(DROPS)})
        else: g.update(tiles=TILES + BFL, bowl=[BOWL], seat=[SEAT], slid=[SLID], tank=TANK, pedro=PEDRO, roll=ROLL)
        ok = {fz(n, n + '_face') for n in ('sarge', 'rookie', 'dave')} | {fz('gum', f'drop{k}') for k in range(len(DROPS))} | {fz('gum', 'teeth'), fz('bowl', 'tank'), fz('bowl', 'seat'), fz('seat', 'slid'), fz('tank', 'slid'), fz('tiles', 'bowl'), fz('seat', 'tank'), fz('strap_sh', 'tong'), fz('strap_lap', 'tong'), fz('strap_sh', 'strap_lap'), fz('stalk', 'buck'), fz('buck', 'tong'), fz('strap_lap', 'buck'), fz('strap_sh', 'buck')}
        if s == 's1' and t >= ev('pinch') - 0.1: ok |= {fz('handR', 'sarge'), fz('handR', 'rookie')}      # held, fingers press in a little
        bad += [(f, a_, b_) for _, a_, b_ in cast2.check_contacts(g, [f], allow=ok)]
    print('CONTACTS', len(bad)); [print('  frame', f, round(T(f), 2), shot_at(T(f)), a_, b_) for f, a_, b_ in bad[:400]]; sys.exit(0)
for f in frames:
    t = T(f); sc.frame_current = f; t0 = time.time(); s = pose_all(t); t1 = time.time(); p = os.path.join(out_dir, f'{f:04d}.png'); cast.render(sc, p[:-4] + '_tmp.png'); os.replace(p[:-4] + '_tmp.png', p); print('frame', f, s, round(t, 2), 'pose', round(t1 - t0, 1), 'render', round(time.time() - t1, 1), flush=True)
