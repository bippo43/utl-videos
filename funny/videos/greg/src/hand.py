"""A clay hand with real joints. Units are cm. Right hand, wrist at the origin, fingers down -z, palm faces -y, thumb on -x, forearm up +z.
Every pose is a flat vector A of 20 angles in degrees, so poses blend and the solver can put fingertips where they have to be."""
import numpy as np
from math import radians as rd
def Rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def eul(r): return Rz(r[2]) @ Ry(r[1]) @ Rx(r[0])
FB = np.array([(-2.75, 0.10, -8.3), (-0.90, 0.25, -8.75), (0.95, 0.20, -8.45), (2.65, 0.0, -7.7)])
FL = np.array([(4.5, 2.8, 1.9), (4.9, 3.2, 2.0), (4.5, 3.0, 1.9), (3.5, 2.3, 1.7)])
FR = np.array([(1.12, .98, .90, .80), (1.16, 1.0, .92, .82), (1.10, .96, .88, .78), (.96, .84, .77, .70)])
TB = np.array((-1.9, -0.5, -2.6)); TL_ = (4.0, 3.3, 2.5); TR_ = (1.55, 1.25, 1.08, .92)
# A = 4 fingers x (curl, spread, middle, tip), thumb (rx, ry, rz, middle, tip), wrist (flex, side)
REST = np.array([18, -4, 28, 14, 20, -1, 32, 16, 24, 2, 36, 18, 28, 6, 38, 18, -28, 38, -20, 16, 14, 8, 0], float)
POINT = np.array([6, -3, 14, 8, 62, 0, 88, 40, 70, 2, 92, 44, 74, 5, 90, 42, -52, 22, -40, 34, 30, 0, 0], float)
def fk(A):
    A = np.radians(np.asarray(A, float)); out = []
    for i in range(4):
        c, sp, m, d = A[4 * i:4 * i + 4]; p = FB[i].copy(); R = Ry(sp); J = [p.copy()]; Rs = []
        for L, a in zip(FL[i], (c, m, d)): R = R @ Rx(-a); p = p + R @ np.array((0, 0, -L)); J.append(p.copy()); Rs.append(R)
        out.append((np.array(J), FR[i], Rs))
    rx, ry, rz, m, d = A[16:21]; R = eul((rx, ry, rz)); p = TB.copy(); J = [p.copy()]; Rs = []
    for L, a in zip(TL_, (0, m, d)): R = R @ Rx(-a); p = p + R @ np.array((0, 0, -L)); J.append(p.copy()); Rs.append(R)
    out.append((np.array(J), np.array(TR_), Rs)); return out
def wrist(A): return Rx(rd(A[21])) @ Ry(rd(A[22]))
def balls(A):
    """tapered chains plus the palm, as (n,3) centres and (n,) radii"""
    P, R = [], []
    def chain(p, q, r, s, n=0):
        n = n or max(2, int(np.linalg.norm(q - p) / (0.28 * min(r, s)) + 1e-3)); u = np.linspace(0, 1, n + 1)[:, None]; P.append(p + (q - p) * u); R.append((r + (s - r) * u)[:, 0])
    ch = fk(A)
    for J, rr, _ in ch:
        for k in range(len(J) - 1): chain(J[k], J[k + 1], rr[k], rr[k + 1])
        for k in (1, 2): P.append(J[k][None]); R.append(np.array([rr[k] * 1.05]))      # knuckles
    W0 = np.array((0, 0, 0.0))
    for i, (r0, r1) in enumerate(((1.55, 1.22), (1.6, 1.26), (1.55, 1.2), (1.4, 1.05))): chain(np.array((-1.1 + 0.75 * i, 0.05, -1.4)), FB[i], r0, r1)
    chain(np.array((-1.4, -0.75, -2.2)), np.array((-1.7, -0.85, -5.0)), 1.5, 1.35)      # the pad under the thumb
    chain(np.array((-2.1, -0.3, -4.4)), ch[4][0][1], 1.0, 1.1, 8); chain(np.array((1.9, -0.6, -2.2)), np.array((2.2, -0.6, -6.2)), 1.35, 1.2)
    w = wrist(A)
    for x in (-0.85, 0, 0.85): chain(np.array((x, 0, -1.2)), w @ np.array((x * 1.0, 0, 3.0)), 1.6, 1.55, 10); chain(w @ np.array((x, 0, 3.0)), w @ np.array((x * 1.35, 0, 16.0)), 1.55, 2.0, 30)
    return np.concatenate(P), np.concatenate(R)
def nails(A):
    out = []
    for i, (J, rr, Rs) in enumerate(fk(A)):
        R = Rs[-1]; r = rr[-1]; c = J[-1] + R @ np.array((0, r * 0.70, r * 0.10)); out.append((c, R, r))
    return out
def solve(targets, sdf, x0, A0, free, prior=0.05, arm=None, iters=60):
    """finds hand placement (3 loc, 3 euler) and angles so tip centres hit targets {finger: point} in the held thing's space, without going into it (sdf)."""
    from scipy.optimize import least_squares
    free = np.array(free); A0 = np.array(A0, float); x0 = np.array(x0, float); idx = sorted(targets)
    lo = np.array([-15, -12, 0, 0] * 4 + [-120, -90, -120, -15, -15, -60, -40], float); hi = np.array([95, 14, 105, 70] * 4 + [60, 100, 60, 60, 70, 70, 40], float)
    def unpack(v): A = A0.copy(); A[free] = v[6:]; return v[:3], v[3:6], A
    def res(v):
        loc, r, A = unpack(v); R = eul(r); ch = fk(A); o = [3 * (R @ ch[i][0][-1] + loc - targets[i]) for i in idx]
        P, S = balls(A); P = P[::3] @ R.T + loc; S = S[::3]; o.append(1.6 * np.minimum(0, sdf(P) - S + 0.03)); o.append(prior * (A[free] - A0[free]) / 10); o.append(prior * 2 * (r - x0[3:6])); o.append(1.2 * (R @ wrist(A) @ np.array((0, 0, 1.0)) - arm) if arm is not None else np.zeros(1))
        return np.concatenate(o)
    v0 = np.concatenate([x0, A0[free]]); L_ = np.concatenate([[-60] * 3, [-7] * 3, lo[free]]); H_ = np.concatenate([[60] * 3, [7] * 3, hi[free]])
    s = least_squares(res, np.clip(v0, L_ + 1e-3, H_ - 1e-3), bounds=(L_, H_), max_nfev=iters); loc, r, A = unpack(s.x); R = eul(r); ch = fk(A)
    err = max(np.linalg.norm(R @ ch[i][0][-1] + loc - targets[i]) for i in idx); P, S = balls(A); pen = float((sdf(P @ R.T + loc) - S).min()); return loc, R, A, err, pen
def box_sdf(hx, hy, hz, r):
    def f(P): q = np.abs(P) - np.array((hx - r, hy - r, hz - r)); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f
if __name__ == '__main__':
    import json
    from multiprocessing import Pool
    # pinching Dave's top corners from above. thumb on the right (+x), index and middle on the left, so his face stays clear. In a frame where the fingers point down and palm faces +x
    bx = box_sdf(0.80, 0.50, 1.5, 0.3); sdf = lambda P: np.minimum(bx(P - np.array((0, 0, -1.1))), P[:, 2] + 3.4)
    arm = np.array((0.62, 0.45, 0.70)); arm /= np.linalg.norm(arm); START = np.array([48, 0, 40, 22, 58, 0, 48, 24, 66, 2, 60, 30, 72, 6, 66, 32, -28, 38, -20, 16, 14, 20, 0], float); tr, ir, mr = .92, .80, .82
    def one(q):
        w, rx, rz = q; T = {4: np.array((0.80 + w + tr, -0.05, -0.1)), 0: np.array((-0.80 - w - ir, -0.30, -0.1)), 1: np.array((-0.80 - w - mr - 0.1, 1.30, 0.0))}
        s_ = solve(T, sdf, (-1.0, 1.0, 12.0, rx, 0.0, math.pi / 2 + rz), START, list(range(22)), prior=0.04, arm=arm, iters=80); return s_[3] * 3 + max(0, -s_[4]) * 3 + 0.002 * np.abs(s_[2] - START).mean() + 0.2 * np.linalg.norm(s_[1] @ wrist(s_[2]) @ np.array((0, 0, 1.0)) - arm), s_, q
    import math
    with Pool(3) as p: R_ = p.map(one, [(0.0, rx, rz) for rx in (-0.3, 0.3) for rz in (-0.4, 0.0, 0.4)])
    for c, s, g in sorted(R_, key=lambda q: q[0])[:2]: print('pinch', round(c, 3), g, 'loc', s[0].round(2), 'err', round(s[3], 3), 'pen', round(s[4], 3), 'forearm', (s[1] @ wrist(s[2]) @ np.array((0, 0, 1))).round(2), s[2].round(0).astype(int).tolist())
    s = min(R_, key=lambda q: q[0])[1]; O = dict(loc=s[0].tolist(), R=s[1].tolist(), A=s[2].tolist()); START = s[2]
    # open, same place, only fingers move
    w = 1.3; T = {4: np.array((0.80 + w + tr, -0.05, 0.3)), 0: np.array((-0.80 - w - ir, -0.30, 0.3)), 1: np.array((-0.80 - w - mr - 0.1, 1.30, 0.4))}
    from scipy.optimize import least_squares
    Rm, loc = s[1], s[0]; f = lambda A: np.concatenate([np.concatenate([Rm @ fk(np.concatenate([A, START[21:]]))[i][0][-1] + loc - T[i] for i in T]), 0.004 * (A - START[:21])])
    r = least_squares(f, START[:21]); O['Aopen'] = np.concatenate([r.x, START[21:]]).tolist(); print('open err', np.abs(f(r.x)[:9]).max().round(3)); json.dump(O, open('grip.json', 'w'))
