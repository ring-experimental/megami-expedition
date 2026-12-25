"""증기 골렘: 쇠 몸통 한가운데에 화로가 있고, 두 어깨는 놋쇠 지붕, 왼쪽 등에는 굴뚝이 섰다. 판은 관절마다 통째로 붙는다.
묶는 자세는 도면(ref/golem_turn.png)과 같고, 손가락만 펴 두었다"""
import os
from kit import *
from machine import *
from atlas import Part
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref').replace('\\', '/') + '/'
HEIGHT, PI = 1.89, math.pi
RAD = math.radians
# ── 관절 (왼쪽) ──
HIP, SPINE, HEAD, LEG = .610, .745, 1.470, .2545
SH, EL = A((.463, 1.288, -.020)), A((.519, .899, -.038)); UP = float(np.linalg.norm(EL - SH)); FD = norm(A((.117, -.975, .190))); WR = EL + FD * UP * .95
HJ = A((.176, HIP, -.015)); KN = HJ + norm(A((.005, -.254, -.013))) * LEG; AN = KN + norm(A((.002, -.254, .0))) * LEG; YAW = .17
ARM, FORE, THIGH, SHIN = Limb(SH, EL - SH), Limb(EL, FD), Limb(HJ, KN - HJ), Limb(KN, AN - KN)
HAND, HS = Limb(WR, FD, (.755, 0, .656)), 1.09; handp = lambda q: HAND.at(A(q, float)[..., 1] * HS, A(q, float)[..., 0] * HS, A(q, float)[..., 2] * HS)     # 손 좌표: 손등 바깥, 손끝 쪽, 엄지 쪽
SKULL, SKZ, PORT = A((0, 1.470, .1080)), .1070, A((0, 1.130, 0)); X1, Y1 = A((1.0, 0, 0)), A((0, 1.0, 0))
sym = lambda q: list(q) + [(-a, b) for a, b in q[::-1] if abs(a) > 1e-9]

# ───────────────────────── 도구 ─────────────────────────
def block(P, w, h, up, c=.28, deg=28):
    """모서리를 깎은 네모 막대. w 옆 반너비, h up 쪽 반두께"""
    P = A(P, float); n = len(P); w, h = np.broadcast_to(A(w, float), n), np.broadcast_to(A(h, float), n); _, X, Y = frames(P, up); q = np.minimum(w, h) * c
    S = np.stack([np.stack(s, 1) for s in ((w, q - h), (w, h - q), (w - q, h), (q - w, h), (-w, h - q), (-w, q - h), (q - w, -h), (w - q, -h))], 1); Q = P[:, None] + X[:, None] * S[..., :1] + Y[:, None] * S[..., 1:]
    return sharp(weld(join([grid(Q, closed_u=True), fan(Q[0], Q[0].mean(0), flip=True), fan(Q[-1], Q[-1].mean(0))])), deg)
def brick(c, x, y, z, d, e=.25):
    """가운데 c, 축 x·y·z, 반지름 d의 모서리 깎은 벽돌 (z 바깥)"""
    q = min(d) * e; z = norm(A(z, float)); c = A(c, float); return block([c - z * d[2], c + z * (d[2] - q), c + z * d[2]], [d[0], d[0], d[0] - q], [d[1], d[1], d[1] - q], y)
def ringp(c, z, r, h, n=30, e=.3, r0=.62):
    """축 z를 두르는 도톰한 테. r0: 속 구멍의 비율"""
    k = min(h * e, r * .2); return turned([(r * r0, -h / 2), (r - k, -h / 2), (r, k - h / 2), (r, h / 2 - k), (r - k, h / 2), (r * r0, h / 2)], c, z, n)
def dense(P, m=48, n=480, closed=False):
    """점 격자를 촘촘히 나눈 겉면의 점과 법선"""
    P = np.concatenate([P, P[:, :1]], 1) if closed else P; a, b = np.linspace(0, P.shape[0] - 1, m), np.linspace(0, P.shape[1] - 1, n); i, j = np.minimum(a.astype(int), P.shape[0] - 2), np.minimum(b.astype(int), P.shape[1] - 2); s, t = (a - i)[:, None, None], (b - j)[None, :, None]; f = lambda X: (X[i][:, j] * (1 - s) + X[i + 1][:, j] * s) * (1 - t) + (X[i][:, j + 1] * (1 - s) + X[i + 1][:, j + 1] * s) * t
    N = grid_normals(P); return f(P), norm(f(N))
def area(fn, a, b, th, c, m=60):
    """겉면 fn(a, b)에서 th만큼 뜬 점들과 바깥 법선. a, b 범위, c 안쪽의 점"""
    X, Y = np.meshgrid(np.linspace(*a, m), np.linspace(*b, m)); p, n = map_normal(fn, X.ravel(), Y.ravel()); n = n * np.sign(((p - A(c, float)) * n).sum()); return p + n * th, n
def pins(S, v, at, r, h, d=-.0004, k=16):
    """도면 v(F 앞, L 왼옆, B 뒤)에서 (가로 자리, 높이) at에 보이는 못들. 앞뒤 그림은 x, 옆 그림은 z로 잰다"""
    P, N = (q.reshape(-1, 3) for q in S); e = A(dict(F=(0, 0, 1), B=(0, 0, -1), L=(1, 0, 0))[v], float); g = np.nonzero(N @ e > .08)[0]; out = []
    for x, y in at: i = g[np.argmin((P[g][:, 2 if v == 'L' else 0] - x) ** 2 + (P[g][:, 1] - y) ** 2)]; out.append(stud(P[i] + N[i] * d, N[i], r, h, k))
    return out
def pipe(P, r, k=40, n=16): return sweep(spline(P, k), r, n=n, cap=(False, False))
def raise_(m, k): m.attr['jn'] = np.full(len(m.v), float(k)); return m
def mark(k, *lists):
    """아직 임자가 없는 조각에 뼈의 번호를 적는다"""
    for l in lists:
        for m in l:
            if 'jn' not in m.attr: raise_(m, k)
def pan(fn, poly, th, r=.004, off=0.0, h=.018, c=(0, 0, 0), holes=(), back=True):
    """겉면 fn(a, b) 위에 얹는 두꺼운 판: 곧은 옆벽, 굴린 모서리, 고른 윗면. c 안쪽의 점"""
    from mathutils.geometry import delaunay_2d_cdt
    ar = lambda P: (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum(); L = [A(q, float) for q in (poly, *holes)]; L = [P if (ar(P) > 0) == (i == 0) else P[::-1] for i, P in enumerate(L)]
    p, n = map_normal(fn, L[0][:, 0], L[0][:, 1]); sg = 1.0 if ((p - A(c, float)) * n).sum() > 0 else -1.0
    def inset(P, k): a, b = [np.stack([-e[:, 1], e[:, 0]], 1) for e in (norm(P - np.roll(P, 1, 0)), norm(np.roll(P, -1, 0) - P))]; m = norm(a + b); return P + m * (k / np.maximum((m * a).sum(1), .5))[:, None]
    def at(q, z): p, n = map_normal(fn, q[:, 0], q[:, 1]); return p + n * sg * (off + z)
    def face(Q, z, bk):
        lo, hi = Q[0].min(0), Q[0].max(0); X, Y = np.meshgrid(np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h * .87)); X = X + (np.arange(X.shape[0]) % 2)[:, None] * h * .5; g = np.stack([X.ravel(), Y.ravel()], 1); g = g[inside(g, Q[0])]
        for q in Q:
            if len(g): g = g[seg_dist(g, q) > h * .5]
        for q in Q[1:]: g = g[~inside(g, q)]
        V = np.vstack(Q + [g]); ec, o = [], 0
        for q in Q: ec += [(o + i, o + (i + 1) % len(q)) for i in range(len(q))]; o += len(q)
        R = delaunay_2d_cdt([tuple(map(float, v)) for v in V], ec, [list(range(len(Q[0])))], 1, 1e-7); v = A([(x.x, x.y) for x in R[0]], float); t = A([list(x) for x in R[2]], int); e = v[t].mean(1)
        for q in Q[1:]: k = ~inside(e, q); t, e = t[k], e[k]
        a, b, d = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; k = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0; t[k] = t[k][:, ::-1]; f = np.c_[t, t[:, 2]]; m = Mesh(at(v, z), f, v[f]); m.attr['ed'] = np.min([seg_dist(v, q) for q in L], 0)
        if bk: m.attr['back'] = np.ones(len(v))
        return m.flip() if bk != (sg < 0) else m
    k = [(0, 0), (0, th - r), (r * .293, th - r * .293), (r, th), (r + min(.0022, r * .6), th)]; out = []
    for P in L:
        g = grid(np.stack([at(inset(P, i), z) for i, z in k]), closed_u=True); g.attr['ed'] = np.repeat([i for i, _ in k], len(P)).astype(float); out.append(g.flip() if sg < 0 else g)
    m = weld(join(out + [face([inset(P, k[-1][0]) for P in L], th, False)])); return join([m, face(L, 0, True)]) if back else m
class Skin:
    """조각의 겉면에 되쏜다: 한 점 o에서 d 쪽으로 나가 닿는 자리"""
    def __init__(s, m): from mathutils.bvhtree import BVHTree; f = m.f; q = f[:, 2] != f[:, 3]; s.b = BVHTree.FromPolygons(m.v.tolist(), np.vstack([f[:, :3], f[q][:, [0, 2, 3]]]).tolist())
    def __call__(s, o, d):
        o, d = np.broadcast_arrays(A(o, float), A(d, float)); out = np.empty(o.shape)
        for i in np.ndindex(o.shape[:-1]): p = s.b.ray_cast(tuple(o[i]), tuple(d[i]))[0]; out[i] = o[i] + d[i] * .3 if p is None else p
        return out
def strip(fn, a, b, th, m=3, lip=0.0, c=None):
    """겉면 fn(t, s)의 띠: t는 길이, s∈[0,1]은 너비"""
    s = np.linspace(0, 1, m)[:, None]; return plate(fn(np.linspace(a, b, 60)[None] + 0 * s, s), th, c=c, lip=lip)[0]

# ───────────────────────── 투구와 깃 ─────────────────────────
def hf(a, b, o=0.0): th = A(a, float) / .1135; return np.stack([(.1135 + o) * np.sin(th), A(b, float) + 0 * th, SKULL[2] + (SKZ + o) * np.cos(th)], -1)
def helmet():
    prof = [(.108, 1.405), (.1125, 1.415), (.1130, 1.46), (.1135, 1.500), (.1135, 1.545)] + [(.1135 * math.cos(t), 1.545 + .098 * math.sin(t)) for t in np.linspace(.12, PI / 2, 13)]; prof[-1] = (0, prof[-1][1])
    I = lathe(prof, 72); I.v[:, 2] = I.v[:, 2] * SKZ / .1135 + SKULL[2]; B, RV = [], []
    q = [(0, 1.4895), (.060, 1.4925), (.112, 1.4995), (.1245, 1.5080), (.1245, 1.5500), (.1130, 1.5580), (.060, 1.5545), (0, 1.5530)]; sl = [(0, 1.5035), (.050, 1.5050), (.0940, 1.5095), (.0940, 1.5390), (.050, 1.5375), (0, 1.5365)]
    B.append(pan(hf, rounded(sym(q), .003, .006), .0135, .0036, .0055, .012, SKULL, [rounded(sym(sl), .0025, .006)]))
    G = panel(hf, rounded(sym([(0, 1.500), (.0975, 1.506), (.0975, 1.542), (0, 1.540)]), .002, .006), th=.0015, off=.0030, h=.010, r=.001, back=False)
    for k in (1, -1):
        B.append(turned([(.0365, -.012), (.0365, .0150), (.0335, .0185), (.0260, .0190), (.0240, .0165), (.0210, .0165), (.0205, .0290), (.0175, .0325), (0, .0335)], (k * .1125, 1.5300, SKULL[2]), (k, 0, 0), 32)); RV.append(stud(hf(k * .1095, 1.5445, .0180), hf(k * .1095, 1.5445, 1) - hf(k * .1095, 1.5445), .0042, .0030, 10))
    t = np.linspace(-1.44, 1.90, 44); y = np.where(np.abs(t) > PI / 2, 1.545 - (np.abs(t) - PI / 2) * .1175, 1.545 + .098 * np.cos(t)); z = np.where(np.abs(t) > PI / 2, -np.sign(t), -np.sin(t)) * SKZ; P = np.stack([0 * t, y, SKULL[2] + z], 1); N = norm(np.stack([0 * t, np.where(np.abs(t) > PI / 2, 0, np.cos(t)), -np.sin(t)], 1))
    B.append(strap(P, N, .0128, .0100, -.0010, 6, 12)); B.append(turned([(.0225, -.012), (.0225, .0090), (.0205, .0110), (.0185, .0120), (.0185, .0235), (.0160, .0268), (0, .0275)], (0, 1.6410, SKULL[2]), Y1, 28))
    return {'helm': [I], 'hbrass': B, 'visor': [G], 'hrivet': RV}

COL = [(.232, .300, -.105, 1.367, 1.452, 1.467), (.188, .272, -.085, 1.398, 1.468, 1.512), (.180, .264, -.055, 1.447, 1.4735, 1.500), (.157, .241, -.032, 1.447, 1.4735, 1.500)]
def coll(a, k, dy=0.0):
    """목둘레의 고리. k 0 놋쇠 테의 바깥, 1 테의 안쪽, 2 깃의 바깥, 3 깃의 안쪽"""
    w, zf, zb, yf, ys, yb = COL[k]; a = A(a, float); c, s = np.cos(a), np.sin(a); u = s * s if k < 2 else 1 - np.abs(c); y = np.where(c > 0, yf + (ys - yf) * u, yb + (ys - yb) * u); return np.stack([w * s, y + dy, (zf + zb) / 2 + (zf - zb) / 2 * c], -1)
def collar():
    a = np.linspace(0, TAU, 108, endpoint=False); C = (0, 1.40, .09); I, B, RV, V = [], [], [], []
    R0, R1 = coll(a, 0), coll(a, 1); up = norm(np.cross(np.roll(R0, -1, 0) - np.roll(R0, 1, 0), R1 - R0)); up *= np.sign((up * (R0 - C)).sum(1, keepdims=True)); g, P = plate(np.stack([lerp(R0, R1, t) + up * (.0075 + .0020 * math.sin(t * PI)) for t in (0, .5, 1)]), .0150, c=C, closed_u=True); B += g
    D = dense(P, 24, 900, True); RV += pins(D, 'F', [(k * x, y) for x, y in ((.1075, 1.4005), (.165, 1.4250), (.196, 1.4420)) for k in (1, -1)], .0072, .0054) + pins(D, 'B', [(0, 1.4930), (.0675, 1.4905), (-.0675, 1.4905), (.126, 1.4830), (-.126, 1.4830)], .0072, .0054)
    r2, r3 = coll(a, 2), coll(a, 3); m = lerp(r2, r3, .5) + (0, .0045, 0); rows = [coll(a, 1, -.012), lerp(coll(a, 1, .0), r2, .5) * A((1.0, 1, 1)), r2 - (0, .005, 0), lerp(r2, m, .4) + (0, .0015, 0), m, lerp(r3, m, .4) + (0, .0015, 0), r3 - (0, .005, 0)]; I.append(grid(np.stack(rows), closed_u=True))
    I.append(grid(np.stack([coll(a, 3, -.005), coll(a, 3, -.055)]), closed_u=True)); V.append(grid(np.stack([coll(a, 3, -.055), coll(a, 3, -.058) * A((.5, 1, 1)) + A((0, 0, .5 * .1045)) - A((0, 0, 1)) * coll(a, 3)[:, 2:] * .5, np.broadcast_to(A((0, 1.4155, .1045)), (108, 3))]), closed_u=True))
    return {'collar': I, 'cbrass': B, 'crivet': RV, 'void': V}

# ───────────────────────── 몸통 ─────────────────────────
BODY = Loft([(.880, .285, .235, -.185), (.905, .302, .250, -.200), (.950, .318, .262, -.212), (1.000, .338, .267, -.216), (1.050, .354, .268, -.217), (1.100, .363, .268, -.218), (1.200, .365, .266, -.217), (1.280, .354, .262, -.214), (1.330, .344, .256, -.208), (1.375, .332, .246, -.202), (1.410, .320, .236, -.195), (1.440, .306, .226, -.188)], 2.6, zc=.025)
WAIST = Loft([(.740, .226, .194, -.150), (.790, .234, .200, -.157), (.850, .260, .216, -.170), (.900, .286, .236, -.187), (.940, .292, .240, -.190)], 2.6, zc=.02)
def side(z, y, o=0.0):
    """몸통 옆면에서 앞뒤 자리 z, 높이 y인 점"""
    z, y = np.broadcast_arrays(A(z, float), A(y, float)); w, zf, zb, e, zc = BODY.at(y); q = np.where(z > zc, (z - zc) / (zf - zc), (z - zc) / (zc - zb)); return BODY(np.arccos(np.sign(q) * np.abs(clamp(q, -.999, .999)) ** (e / 2)), y, o)
def barrel():
    n = 144; a = np.linspace(0, TAU, n, endpoint=False); c = np.cos(a); y1 = np.where(c > 0, lerp(1.402, 1.335, clamp(c) ** 1.6), lerp(1.402, 1.425, clamp(-c) ** 1.6)); P = [BODY(a, lerp(.905, y1, t)) for t in np.linspace(0, 1, 26)]; P0, P2 = P[-1], coll(a, 0, .004); w = clamp(c)[:, None] ** 1.2
    P1 = lerp(np.stack([P0[:, 0] * .955, P2[:, 1] + .008, P0[:, 2] * .955], 1), (P0 + P2) / 2 - (0, .006, 0), w); P += [(1 - t) ** 2 * P0 + 2 * t * (1 - t) * P1 + t * t * P2 for t in np.linspace(0, 1, 11)[1:]]; P = [WAIST(a, .925, -.01), WAIST(a, .902, .004)] + P; m = grid(np.stack(P), closed_u=True)
    c = m.v[m.f].mean(1); k = (np.hypot(c[:, 0], c[:, 1] - PORT[1]) < .195) & (c[:, 2] > 0); m.f, m.uv = m.f[~k], m.uv[~k]; return m
def torso():
    I, B, RV, SV, RB, ST = [barrel()], [], [], [], [], []
    # 어깨 구멍을 두른 못 박은 테: 몸속의 한 점에서 쏘아 겉면을 따라간다
    K = Skin(I[0]); O = A((.080, 1.220, .0)); f = lambda a, b, o=0.0: (lambda r, t: K(O, np.stack([np.cos(r), np.sin(r) * np.sin(t), np.sin(r) * np.cos(t)], -1)))(np.hypot(a, b), np.arctan2(b, a)); el = lambda t, r, u, d: np.stack([np.cos(t) * r, np.sin(t) * np.where(np.sin(t) > 0, u, d)], -1); t = np.linspace(0, TAU, 80, endpoint=False)
    F1 = pan(f, el(t, .560, .870, .620) + (.050, 0), .0110, .0040, -.0010, .050, O, [el(t, .385, .660, .480) - (.030, 0)], False); D = area(lambda a, b: f(a, b), (-.56, .62), (-.62, .87), .0100, O, 90); D = D[0].reshape(-1, 3), D[1]
    SV += pins(D, 'F', [(.284, 1.4350), (.303, 1.3940), (.324, 1.2720), (.342, 1.1580), (.348, 1.0980), (.353, 1.0420)], .0074, .0054) + pins(D, 'B', [(.270, 1.4400), (.295, 1.3920), (.308, 1.3200), (.322, 1.2400), (.332, 1.1590), (.339, 1.0810)], .0074, .0054)
    # 어깨 이음의 주름관
    S = Limb(SH - ARM.X * .20, ARM.X, Y1); RB.append(S.can([(.035 + i * .009, (.089, .078)[i % 2]) for i in range(18)], .95, n=36, cap=False))
    # 가슴 아래의 놋쇠 띠: 화로 옆에서 뾰족하게 시작해 등의 통 아래에서 끝난다
    t0, t1 = float(BODY.theta(.148, .932)), PI - float(BODY.theta(.066, .932)); t = np.linspace(t0, t1, 90); r = BODY(t, 0 * t + .932); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]; L = d[-1]; fb = lambda a, b: BODY(np.interp(a, d, t), b)
    B.append(pan(fb, rounded([(0, .934), (.026, .905), (L - .030, .905), (L, .918), (L - .012, .960), (.020, .960)], .004, .008), .0160, .0045, .0, .018, (.10, .93, 0)))
    D = area(fb, (.012, L - .012), (.912, .953), .0160, (.10, .93, 0), 300); RV += pins(D, 'F', [(.1750, .9285), (.2560, .9290)], .0100, .0070) + pins(D, 'B', [(.1690, .9380), (.2450, .9330)], .0100, .0070) + pins(D, 'L', [(.075, .9320), (-.060, .9320)], .0100, .0070)
    # 어깨에서 가슴으로 들어오는 관
    P = [(.176, 1.322, .238), (.196, 1.322, .266), (.226, 1.322, .264), (.262, 1.322, .243), (.310, 1.322, .200), (.375, 1.322, .130)]; ST.append(pipe(P, .0178, 40)); q, d_ = along(spline(P, 60), A([.13, .60])); ST += [ringp(q[0], d_[0], .0270, .0230, 28), ringp(q[1], d_[1], .0212, .0090, 24)]
    return {'barrel': I, 'flange': [F1], 'srivet': SV, 'shrib': RB, 'band': B, 'brivet': RV, 'fpipe': ST}

def furnace():
    """화로: 둥근 쇠 문틀, 못 박은 놋쇠 테, 밖으로 휜 쇠창살, 그 뒤 깊은 곳의 불"""
    c = PORT; I = [turned([(.243, .120), (.243, .2900), (.2385, .3015), (.2300, .3060), (.2060, .3060)], c, Z1, 88)]; B = [turned([(.2125, .3000), (.2125, .3235), (.2075, .3310), (.1660, .3490), (.1590, .3510), (.1545, .3465), (.1535, .3350), (.1535, .2960)], c, Z1, 88)]
    RV = [stud(c + (math.sin(t) * .1885, math.cos(t) * .1920, .3385), norm(A((math.sin(t) * .385, math.cos(t) * .385, 1))), .0142, .0105, 18) for t in np.arange(12) / 12 * TAU]
    H = turned([(.1537, .2960), (.1510, .2700), (.1500, .2200), (.1480, .1800), (.1350, .1680), (.0800, .1650), (0, .1640)], c, Z1, 64)
    if (H.normals() * (H.v - (0, 1.130, .26))).sum() > 0: H.flip()
    bars = []
    for x in (-.101, -.0345, .0345, .101): h = math.sqrt(.1625 ** 2 - (x * .86) ** 2); t = np.linspace(-1, 1, 17); bars.append(block(np.stack([x * (1.06 - .20 * t * t), c[1] + t * h, .333 + .050 * (1 - t * t)], 1), .0125, .0075, Z1, .3))
    # 불: 앞뒤로 떨어진 세 겹의 불꽃. 겹마다 따로 너울거린다
    low = lambda x, r=.1465: c[1] - np.sqrt(np.maximum(r * r - A(x, float) ** 2, 0)); FL = []; u = np.linspace(0, 1, 13)[:, None]; bz = lambda p, q, r, t: (1 - u) ** 3 * p + 3 * u * (1 - u) ** 2 * q + 3 * u * u * (1 - u) * r + u ** 3 * t
    def fire(i, z, V, T):
        """T 불꽃의 끝 (x, y, 기운 각), V 그 사이의 골. 끝은 뾰족하게 휘고 골은 둥글다"""
        V = A(V, float) + (0, c[1]); out = []; n = len(T) - 1
        for j, (x, y, l) in enumerate(T):
            a, b, t, d = V[j], V[j + 1], A((x, y + c[1])), A((math.sin(l), math.cos(l))); w = A((.55, .0)); hold = lambda v, s, end: v + ((0, .35 * (t[1] - v[1])) if end else (.62 * (t[0] - v[0]), 0))
            out += [bz(a, hold(a, 1, j == 0), t - d * (t[1] - a[1]) * .55 - (.004, 0), t)[:-1], bz(t, t - d * (t[1] - b[1]) * .55 + (.004, 0), hold(b, -1, j == n), b)[:-1]]
        q = np.linspace(V[-1][0], V[0][0], 26); m = panel(lambda a, b: np.stack([A(a, float), A(b, float) + 0 * A(a, float), z - .5 * A(a, float) ** 2 + 0 * A(b, float)], -1), np.vstack(out + [np.c_[q, low(q)][:-1]]), th=.006, h=.010, r=.004, back=False); m.attr['fl'] = np.full(len(m.v), float(i)); FL.append(m)
    fire(0, .212, [(-.1440, -.0150), (-.0920, .0500), (-.0420, .0620), (.0220, .0560), (.0800, .0580), (.1440, -.0200)], [(-.1160, .0830, .25), (-.0620, .1220, -.35), (-.0060, .1340, .30), (.0560, .1180, .40), (.1080, .0920, -.30)])
    fire(1, .250, [(-.1360, -.0540), (-.0900, -.0100), (-.0360, -.0080), (.0260, .0040), (.0780, -.0140), (.1360, -.0580)], [(-.1060, .0360, .35), (-.0540, .0700, .30), (.0060, .0860, -.40), (.0600, .0600, .45), (.1000, .0420, -.20)])
    fire(2, .288, [(-.1240, -.0780), (-.0900, -.0620), (-.0420, -.0560), (.0060, -.0480), (.0460, -.0520), (.0880, -.0640), (.1240, -.0800)], [(-.1040, -.0240, .20), (-.0640, .0120, .45), (-.0140, .0380, -.30), (.0300, .0160, .40), (.0640, .0060, .25), (.1060, -.0280, -.20)])
    # 문의 돌쩌귀와 손잡이 (왼쪽)
    LT = []
    for y in (1.222, 1.045): LT.append(brick((.2260, y, .2920), X1, Y1, Z1, (.0215, .0205, .0190), .3)); LT.append(brick((.2360, y, .2920), X1, Y1, Z1, (.0085, .0250, .0230), .3))
    t = np.linspace(-1, 1, 13); LT.append(sweep(np.stack([.2300 + .0060 * (1 - t * t), 1.1335 + t * .080, 0 * t + .2960], 1), .0088, n=12, cap=(False, False)))
    return {'pbase': I, 'pring': B, 'privet': RV, 'hearth': [H], 'bars': bars, 'flame': FL, 'latch': LT}

DIAL = []
def dials():
    """압력계 셋과 밸브 손잡이"""
    B, D, K, W = [], [], [], []; DIAL.clear()
    for i, (x, y, r) in enumerate(((.236, 1.3610, .0450), (.285, 1.2400, .0450), (.315, 1.1610, .0315))):
        c = BODY.front(x, y); n = BODY.normal(BODY.theta(x, y), y); n = norm(n + (0, .0, (.30, .10, .06)[i])); R = basis(n); B.append(turned([(r, -.030), (r, .0100), (r * .95, .0148), (r * .86, .0155), (r * .80, .0130), (r * .785, .0070), (r * .76, .0060)], c, n, 36)); p = c + n * .0062; q = [p + (R[:, 0] * math.cos(t) + R[:, 1] * math.sin(t)) * r * .79 for t in np.linspace(0, TAU, 28, endpoint=False)]
        f = fan(q, p); f = f if f.normals()[0] @ n > 0 else f.flip(); D.append(f); DIAL.append((p, R[:, 0], R[:, 1], r * .79)); a = .72; d = R[:, 0] * math.sin(a) + R[:, 1] * math.cos(a); K.append(block([p - d * r * .14 + n * .0022, p + d * r * .20 + n * .0022, p + d * r * .56 + n * .0022], [r * .055, r * .052, r * .020], .0010, n, .2)); K.append(stud(p + n * .001, n, r * .095, .0040, 12))
    c = BODY.front(-.292, 1.2280); n = norm(BODY.normal(BODY.theta(-.292, 1.228), 1.228) + (0, 0, .5)); R = basis(n); p = c + n * .0190; t = np.linspace(0, TAU, 40, endpoint=False); W.append(sweep(p + np.outer(np.cos(t), R[:, 0]) * .0355 + np.outer(np.sin(t), R[:, 1]) * .0355, .0072, n=10, closed=True, up=n)); W.append(turned([(.0085, -.034), (.0085, -.004), (.0110, -.002), (.0110, .0060), (.0085, .0085), (0, .0095)], p, n, 18)); W.append(turned([(.0200, -.030), (.0200, -.0150), (.0170, -.0125), (.0080, -.0125)], p, n, 24))
    for i in range(6): d = R[:, 0] * math.cos(i / 6 * TAU + .3) + R[:, 1] * math.sin(i / 6 * TAU + .3); W.append(sweep(np.stack([p + d * .006, p + d * .0340]), .0044, .0030, n=8, up=n, cap=(False, False)))
    return {'gauge': B, 'dial': D, 'needle': K, 'wheel': W}

# ───────────────────────── 허리와 골반 ─────────────────────────
def waist():
    a = np.linspace(0, TAU, 120, endpoint=False); K = .24; f = lambda s, b: WAIST(A(s, float) / K, b); fx = lambda q, s=1: [(s * float(WAIST.theta(x, y)) * K, y) for x, y in q]; I, RB, B, RV, BK = [], [], [], [], []
    # 속의 주름관: 허리를 굽히면 이것만 휜다
    y = np.linspace(.700, .930, 25); RB.append(grid(np.stack([WAIST(a, v, (-.0110, -.0200)[i % 2]) for i, v in enumerate(y)]), closed_u=True))
    # 가운데 판, 곁의 좁은 판, 옆구리 판 (앞과 뒤가 같은 짜임)
    mid = [(.144, .912), (.138, .880), (.112, .838), (.0955, .806), (.0930, .772)]; nar = [(.206, .912), (.198, .884), (.170, .846), (.146, .812), (.1390, .772)]; sid = [(.236, .912), (.226, .872), (.200, .840), (.186, .806), (.182, .772)]
    for bk in (0, 1):
        w = (lambda s, b: WAIST(PI - A(s, float) / K, b)) if bk else f
        I.append(pan(w, rounded(fx(mid) + fx(mid, -1)[::-1], .004, .009), .0150, .0045, -.0070, .022, (0, .85, .02)))
        for s in (1, -1): I.append(pan(w, rounded(fx(nar, s) + fx([(x - .012, v) for x, v in mid], s)[::-1], .004, .009), .0100, .0035, -.0090, .022, (0, .85, .02)))
    for s in (1, -1): q = [(s * u, v) for u, v in fx(sid)] + [(s * (PI * K - u), v) for u, v in fx(sid)[::-1]]; I.append(pan(f, rounded(q, .004, .009), .0130, .0042, -.0070, .022, (0, .85, .02)))
    # 허리띠와 죔쇠
    BL = Loft([(.690, .247, .200, -.166), (.800, .247, .200, -.166)], 2.7, zc=.018); dy = lambda t: -.009 * np.clip(np.cos(t), 0, 1) + .004 * np.clip(-np.cos(t), 0, 1); R = np.stack([BL(a, .745, o) + np.stack([0 * a, h + dy(a), 0 * a], 1) for h, o in ((-.0340, .0010), (-.0400, .0075), (-.0370, .0110), (.0370, .0110), (.0420, .0075), (.0380, .0010))]); g, _ = plate(R, .008, c=(0, .745, .01), closed_u=True); B += g
    D = dense(R[2:4], 12, 900, True); RV += pins(D, 'F', [(k * x, y) for x, y in ((.120, .7380), (.197, .7455)) for k in (1, -1)], .0125, .0088, k=18) + pins(D, 'B', [(0, .7500)] + [(k * x, y) for x, y in ((.1035, .7495), (.194, .7520)) for k in (1, -1)], .0125, .0088, k=18)
    for k in (1, -1): p = BL(A(k * 1.60), A(.745), .0106); RV.append(stud(p, BL.normal(A(k * 1.60), A(.745)), .0125, .0088, 18))
    z = .2180; q = sym([(0, .6715), (.0885, .6715), (.0885, .7920), (.0420, .7945), (.0300, .8430), (0, .8430)]); m = slab(resample(np.c_[rounded(q, .006, .008), np.zeros(len(rounded(q, .006, .008)))], 120, True)[:, :2], .0300, .0060, 3, concave=True); m.v[:, 2] += z - m.v[:, 2].min(); BK.append(sharp(m, 40))
    q = resample(np.c_[rounded([(-.0720, .6870), (.0720, .6870), (.0720, .7790), (-.0720, .7790)], .008, .006), np.zeros(1000)[:len(rounded([(-.0720, .6870), (.0720, .6870), (.0720, .7790), (-.0720, .7790)], .008, .006))]], 64, True); BK.append(sweep(q + (0, 0, z + .0298), .0042, .0032, n=8, closed=True, up=Z1)); BK.append(turned([(.0350, .020), (.0350, .0340), (.0320, .0400), (.0245, .0455), (.0120, .0490), (0, .0500)], (0, .7320, z), Z1, 36))
    for x in (-.0600, .0600):
        for v in (.6990, .7670): BK.append(stud((x, v, z + .0296), Z1, .0052, .0040, 10))
    return {'wrib': RB, 'waist': I, 'belt': B, 'brivet': RV, 'buckle': BK}

def pelvis():
    I, RV = [], []; a = np.linspace(0, TAU, 96, endpoint=False); L = Loft([(.505, .050, .085, -.120), (.530, .070, .130, -.148), (.570, .098, .160, -.157), (.620, .148, .176, -.161), (.660, .196, .183, -.163), (.700, .238, .187, -.164), (.735, .242, .188, -.165)], 2.9, zc=.012); P = [L(a, y) for y in (.505, .512, .525, .550, .580, .615, .650, .690, .735)]; P[0] = P[0] * A((.86, 1, .90)); g = grid(np.stack(P), closed_u=True); f = fan(P[0], P[0].mean(0)); f = f if f.normals()[0, 1] < 0 else f.flip(); I.append(weld(join([g, f])))
    # 앞에 늘어진 판
    q = sym([(0, .4560), (.0640, .4560), (.0755, .4660), (.0880, .6250), (.0640, .6700), (0, .6700)]); fn = lambda x, y: np.stack([A(x, float), A(y, float) + 0 * A(x, float), .2060 + (.665 - A(y, float)) * .075 - 1.2 * A(x, float) ** 2], -1); I.append(pan(fn, rounded(q, .006, .008), .0190, .0050, 0, .020))
    for x, y in ((.0600, .6070), (.0475, .4760)):
        for k in (1, -1): RV.append(stud(fn(k * x, y) + (0, 0, .0176), Z1, .0085, .0062))
    for k in (1, -1): RV.append(stud(L.back(k * .098, .686, -.0004), L.normal(PI - L.theta(k * .098, .686), .686), .0062, .0046))
    return {'pelvis': I, 'pvrivet': RV}

# ───────────────────────── 등: 구리 통, 관, 굴뚝 ─────────────────────────
TK = A((0, 1.0620, -.2820))
def tank():
    C, B, RV, T = [], [], [], Limb(TK, X1, Y1); r = .1200; pr = [(-.135 - .062 * math.sin(t), r * math.cos(t)) for t in np.linspace(PI / 2 - .10, .12, 9)] + [(x, r) for x in np.linspace(-.135, .135, 9)] + [(.135 + .062 * math.sin(t), r * math.cos(t)) for t in np.linspace(.12, PI / 2 - .10, 9)]; C.append(T.can(pr, 1.0, n=64))
    for s in (1, -1):
        B += T.hoop([(s * .1130 + o, r + h) for o, h in ((-.0205, .0005), (-.0205, .0070), (-.0175, .0092), (.0175, .0092), (.0205, .0070), (.0205, .0005))], .004, 64)[0]
        for t in (78.6, 50.2, 21.6, -7.2, -35.2, -64.0): t = RAD(t - 90); d = T.X * math.cos(t) + T.Z * math.sin(t); RV.append(stud(TK + X1 * s * .1128 + d * (r + .0088), d, .0078, .0056, 14))
        B.append(ringp(TK + X1 * s * .2060, X1, .0385, .0200, 32, r0=.3)); B.append(turned([(.030, -.02), (.030, .0)], TK + X1 * s * .198, X1 * s, 24))
        P = [(s * .200, 1.0620, -.2820), (s * .243, 1.0625, -.2815), (s * .270, 1.0800, -.2790), (s * .2755, 1.115, -.2730), (s * .2755, 1.170, -.2640), (s * .2755, 1.218, -.2450), (s * .2755, 1.246, -.2200), (s * .2755, 1.253, -.1800), (s * .2755, 1.253, -.1300)]; B.append(pipe(P, .0235, 54, 18)); q, d = along(spline(P, 120), A([.505])); B.append(ringp(q[0], d[0], .0290, .0130, 26)); z = float(BODY.back(s * .2755, 1.253)[2]); B.append(ringp((s * .2755, 1.253, z - .012), Z1, .0375, .0200, 30))
    # 통 위의 굵은 관: 굴뚝으로 간다
    B.append(ringp((0, 1.1870, -.2820), Y1, .0415, .0330, 34)); B.append(ringp((0, 1.2030, -.2820), Y1, .0350, .0200, 30)); P = [(0, 1.170, -.2820), (0, 1.300, -.2860), (.002, 1.355, -.2930), (.018, 1.392, -.3040), (.050, 1.4080, -.3160), (.085, 1.4100, -.3300), (.125, 1.4100, -.3440)]; B.append(pipe(P, .0245, 44, 18)); d = norm(A((.040, .002, -.0140))); p0 = A((.0640, 1.4095, -.3215)); B += [ringp(p0 + d * x, d, r_, .0125, 28) for x, r_ in ((0, .0320), (.0150, .0365), (.0300, .0335))]
    # 가는 관: 꼭지를 지나 어깨를 넘어 앞가슴까지
    x = -.0950; B += [ringp((x, 1.1900, -.2820), Y1, .0265, .0120, 26), ringp((x, 1.2080, -.2820), Y1, .0165, .0300, 22)]; P = [(x, 1.175, -.2820), (x, 1.250, -.2820), (-.1020, 1.278, -.2815), (-.1250, 1.2900, -.2800), (-.1620, 1.2920, -.2750), (-.1860, 1.3060, -.2700), (-.1950, 1.3350, -.2640), (-.1960, 1.3700, -.2570)]; B.append(pipe(P, .0142, 60, 14))
    P = [(-.1960, 1.3600, -.2590), (-.1970, 1.4200, -.2480), (-.1990, 1.4560, -.2350), (-.2020, 1.4720, -.2050), (-.2060, 1.4790, -.1500), (-.2120, 1.4790, -.0600), (-.2160, 1.4780, .0400), (-.2150, 1.4720, .1150), (-.2100, 1.4570, .1800), (-.2030, 1.4280, .2280), (-.1980, 1.3980, .2500)]; q = spline(P, 90); B.append(sweep(q, .0188, n=16, cap=(False, False))); p, d = along(q, A([.0, .115, .72, .985])); v = A((-.1965, 1.3990, -.2520)); B.append(turned([(0, -.0370), (.0150, -.0345), (.0280, -.0240), (.0355, -.0100), (.0375, .0), (.0355, .0100), (.0280, .0240), (.0150, .0345), (0, .0370)], v, d[0], 30)); B += [ringp(p[0] - d[0] * .004, d[0], .0235, .0200, 26), ringp(p[2], d[2], .0225, .0110, 24), ringp(p[3], d[3], .0235, .0200, 26)]
    for t in np.arange(8) / 8 * TAU: R = basis(d[0]); o = norm(R[:, 0] * math.cos(t) + R[:, 1] * math.sin(t) + d[0] * .30); RV.append(stud(v + o * .0366, o, .0044, .0032, 10))
    D = [turned([(.0190, -.004), (.0170, .0005), (0, .0010)], p[3] + d[3] * .0100, d[3], 20)]
    return {'tank': C, 'tpipe': B, 'trivet': RV, 'tdark': D}

SX, SZ = .1660, -.3520
def stack():
    I, B, RV, S = [], [], [], []; r = .0740; q = spline([(SX, 1.468, SZ), (SX, 1.430, SZ), (SX - .001, 1.380, SZ + .006), (SX - .006, 1.325, SZ + .034), (SX - .016, 1.292, SZ + .078), (SX - .025, 1.284, SZ + .118), (SX - .031, 1.283, SZ + .170)], 40); I.append(sweep(q, r, n=48, cap=(False, False)))
    pr = [(r, 1.456), (r, 1.60), (r, 1.76), (r + .0005, 1.795), (.0790, 1.820), (.0875, 1.8400), (.0985, 1.8560), (.1010, 1.8620)]; m = lathe(pr, 56); m.v += (SX, 0, SZ); I.append(m)
    m = lathe([(.0990, 1.8545), (.1065, 1.8600), (.1080, 1.8660), (.1080, 1.8830), (.1050, 1.8895), (.0980, 1.8910), (.0920, 1.8890), (.0905, 1.8830), (.0880, 1.8660), (.0800, 1.8400)], 56); m.v += (SX, 0, SZ); B.append(m); m = lathe([(.0820, 1.8460), (.0720, 1.8250), (.0640, 1.795), (.0610, 1.74), (.0600, 1.62), (0, 1.615)], 48); m.v += (SX, 0, SZ)
    if (m.normals() * (m.v - (SX, 1.8, SZ))).sum() > 0: m.flip()
    S.append(m)
    for y in (1.7615, 1.4625):
        m = lathe([(r, y - .0245), (r + .0070, y - .0245), (r + .0095, y - .0215), (r + .0095, y + .0215), (r + .0070, y + .0245), (r, y + .0245)], 56); m.v += (SX, 0, SZ); B.append(m); RV += [stud((SX + math.sin(t) * (r + .0090), y, SZ + math.cos(t) * (r + .0090)), (math.sin(t), 0, math.cos(t)), .0090, .0068, 16) for t in np.arange(8) / 8 * TAU]
    c = A((SX - .030, 1.2860, 0)); n = norm(A((.12, .06, -1.0))); c = BODY.back(c[0], c[1]); B.append(turned([(.0900, -.030), (.0900, .0140), (.0860, .0200), (.0780, .0210), (.0730, .0210)], c, n, 48))
    return {'stack': I, 'sbrass': B, 'srivet2': RV, 'soot': S}

# ───────────────────────── 어깨 지붕 ─────────────────────────
DO, DB = A((.365, 1.305, -.0185)), .105; DU, DV = A((math.cos(DB), math.sin(DB), 0)), A((-math.sin(DB), math.cos(DB), 0)); DA, DR, DZ, DE, GV = .312, .2620, .2350, 2.5, .0150
def dome(u, a, o=0.0):
    """u 테두리에서 바깥으로 간 거리, a 앞 0에서 꼭대기 π/2를 넘어 뒤 π까지의 각. 세 축 모두 네모진 타원"""
    u, a = np.broadcast_arrays(A(u, float), A(a, float)); g = lambda x, k: np.sign(x) * np.abs(x) ** k; q = clamp(np.abs(u) / DA, 0, .9999); r = (1 - q ** DE) ** (1 / DE); v, w = r * g(np.sin(a), 2 / DE), r * g(np.cos(a), 2 / DE); P = DO + DU * u[..., None] + DV * (DR * v)[..., None] + Z1 * (DZ * w)[..., None]
    n = norm(DU * (g(clamp(u / DA, 0, 1), DE - 1) / DA)[..., None] + DV * (g(v, DE - 1) / DR)[..., None] + Z1 * (g(w, DE - 1) / DZ)[..., None]); return P + n * np.broadcast_to(A(o, float), u.shape)[..., None], n
rad = lambda u: (1 - (np.abs(A(u, float)) / DA) ** DE) ** (1 / DE)
low = lambda u: -np.arcsin(clamp((.1020 - .046 * (1 - rad(u))) / (DR * rad(u)), 0, .98) ** (DE / 2))        # 앞뒤 판의 아랫변
def rib(u):
    """위 판과 갈리는 등줄기: 옆에서 보면 톱니의 가운데에서 뻗는 곧은 줄"""
    r = rad(u); a, b = np.zeros(r.shape), np.full(r.shape, PI / 2)
    for _ in range(40): m = (a + b) / 2; k = DR * r * np.sin(m) ** (2 / DE) - GV > .795 * DZ * r * np.cos(m) ** (2 / DE); b = np.where(k, m, b); a = np.where(k, a, m)
    return b
lipw = lambda a: .0050 + .0210 * smooth(-.35, .35, np.sin(a)) * (1 - .45 * smooth(.80, 1.0, np.sin(a)))
def pauldron():
    I, RV, G = [], [], []; S = np.sin(np.linspace(0, 1, 26) * 1.30) ** .85; S = S / S[-1]; ue = DA * (1 - .30 ** DE) ** (1 / DE)
    def sheet(fa, fb, m, o=0.0): U = np.broadcast_to(S[:, None] * ue, (26, m)); t = np.linspace(0, 1, m)[None]; u = S * ue; P = dome(U, lerp(fa(u)[:, None], fb(u)[:, None], t), o)[0]; return plate(P, .0130, c=DO + DU * (U * .4)[..., None])[0]
    for f in (lambda x: x, lambda x: PI - x): I += sheet(lambda u: f(low(u)), lambda u: f(rib(u)), 38)
    I += sheet(rib, lambda u: PI - rib(u), 40, .0032)
    # 테두리의 두꺼운 띠: 몸 쪽은 안으로 말려 들고, 아랫변은 판을 따라간다
    t = np.linspace(0, 1, 90)[None]; a = lerp(float(low(0.)), PI - float(low(0.)), t); s = np.linspace(0, 1, 7)[:, None]; w = lipw(a); u = lerp(-w, .0230, s); I += plate(dome(u, a, .0085 - .016 * clamp(-u / .026) ** 2.0)[0], .0180, c=DO)[0]
    for f in (lambda x: x, lambda x: PI - x):
        u = np.linspace(.0010, .2900, 40)[None]; h = np.linspace(-.0060, .0210, 4)[:, None]; I += plate(dome(u, f(low(u) + h / (.245 * rad(u))), .0080)[0], .0165, c=DO + DU * .12)[0]
        u = np.linspace(.016, .3000, 34)
        for d in (-.0062, .0062): I.append(sweep(dome(u, f(rib(u) + d / (.25 * rad(u))), .0040)[0], .0034, .0062, sec=ellipse(8, 3), up=DV))
        k = 1 if f(0.) < 1 else -1        # 못: 도면의 앞뒤 그림에서 잰 자리
        for x, y, r, h in ((.393, 1.514, .0125, .0088), (.496, 1.526, .0125, .0088), (.586, 1.505, .0125, .0088), (.413, 1.420, .0145, .0100), (.427, 1.283, .0145, .0100)):
            x, y = x - .004 * (k < 0) - DO[0], y - DO[1]; u, v = x * DU[0] + y * DU[1], x * DV[0] + y * DV[1]; w = (1 - (u / DA) ** DE - (abs(v) / DR) ** DE) ** (1 / DE); p, n = dome(u, math.atan2(math.copysign((abs(v) / DR) ** (DE / 2), v), k * w ** (DE / 2)), .0030 if r < .013 else -.0004); RV.append(stud(p, n, r, h, 20))
    # 꼭대기를 타고 넘는 두꺼운 띠
    u = np.r_[np.linspace(-.004, .232, 26), .2490]; p, n = dome(u, PI / 2 + .010, .0100); I.append(block(p, .0190, .0155, n[0], .22))
    # 바깥의 톱니
    c = DO + DU * (DA - .0150) + DV * GV; G += gear(c, DU, .1010, 10, .0240, up=DV * math.cos(PI / 10) + Z1 * math.sin(PI / 10), web=False, tooth=(.835, 1.0), taper=(.275, .215)); G[-1] = sharp(G[-1], 32); G.append(turned([(.0440, .020), (.0440, .0290), (.0415, .0320), (.0360, .0320), (.0340, .0290), (.0290, .0290), (.0270, .0330), (.0200, .0385), (.0100, .0415), (0, .0425)], c, DU, 36))
    return {'pauld': I, 'prvt': RV, 'pgear': G}

# ───────────────────────── 팔 ─────────────────────────
def arm():
    I, B, C, ST, RB, RV, DK = [], [], [], [], [], [], []; LV = []
    # 위팔: 네모진 기둥, 지붕 밑의 쇠 덮개, 앞뒤의 증기 피스톤
    I.append(ARM.can([(-.060, .060), (-.040, .078), (.0, .0830), (.340, .0790), (.350, .0740)], .955, o=-.006, n=56, e=5.0)); I.append(ARM.can([(-.055, .082), (-.030, .0960), (.135, .0960), (.143, .0900)], .92, o=-.006, n=56, e=5.0)); RB.append(ARM.can([(-.075, .05), (-.060, .085), (-.020, .092), (.02, .085)], 1.0, n=32))
    a0, a1 = RAD(-101), RAD(80); I += ARM.wrap([(.020, .140), (.060, .1500), (.120, .1550)], a0, a1, .012, n=52, m=7, e=2.4)[0]; B += ARM.wrap([(.112, .1610, .1640), (.1145, .1650, .1690), (.1400, .1650, .1690), (.1425, .1610, .1640)], a0, a1, .012, n=52, m=6, e=2.4)[0]; I += ARM.wrap([(.130, .1420, .1400), (.158, .1420, .1400), (.1800, .1400, .1380)], a0 + .05, a1 - .05, .013, n=48, m=5, e=2.6)[0]
    for z in (.1000, -.1120):
        k = np.sign(z); f = Limb(ARM.at(0, -.004, z), ARM.D); C.append(f.can([(.030, .0235), (.036, .0250), (.226, .0250)], 1.0, n=26, cap=False)); C.append(f.can([(.224, .0250), (.226, .0272), (.243, .0272), (.249, .0245), (.250, .0140)], 1.0, n=26, cap=False)); ST.append(f.can([(.240, .0125), (.352, .0125)], 1.0, n=18, cap=False)); ST.append(f.can([(.336, .0150), (.341, .0195), (.352, .0195), (.366, .0150)], 1.0, n=20));
        for m in (C[-1], C[-2]): m.attr['cz'] = np.full(len(m.v), float(k))
    mark(0, I, B, C, ST, RB)
    # 팔꿈치: 주름진 심과 두 쇠 원판
    X = norm(ARM.X - (0, .085, 0)); E = Limb(EL, X, Y1); pr = [(-.080, .046)]
    for x, r in ((-.066, .0530), (-.054, .0530), (-.052, .0480), (-.047, .0480), (-.045, .0530), (-.033, .0530), (-.031, .0470), (.031, .0470), (.033, .0530), (.045, .0530), (.047, .0480), (.052, .0480), (.054, .0530), (.066, .0530), (.080, .046)): pr.append((x, r))
    RB.append(sharp(E.can(pr, 1.0, n=32), 40))
    for k in (1, -1):
        c = EL + X * k * .0645; I.append(turned([(.050, -.002), (.0900, -.002), (.0945, .0030), (.0945, .0400), (.0905, .0450), (.0800, .0465), (.0440, .0465)], c, X * k, 44)); B.append(turned([(.0430, .040), (.0430, .0540), (.0395, .0590), (.0300, .0605), (0, .0610)], c, X * k, 32)); R = basis(X * k); I.append(block([c + X * k * .0600 - (R[:, 0] * .6 + R[:, 1] * .8) * .0190, c + X * k * .0600 + (R[:, 0] * .6 + R[:, 1] * .8) * .0190], .0065, .0026, X * k, .4))
        for t in (.7, 2.27, 3.84, 5.41): I.append(stud(c + (R[:, 0] * math.cos(t) + R[:, 1] * math.sin(t)) * .0680 + X * k * .0460, X * k, .0062, .0044, 12))
    mark(1, I, B, RB)
    # 아래팔: 나팔처럼 벌어진 통, 놋쇠 테 둘, 앞의 구리판, 바깥의 살창
    pr = [(.0980, .1290), (.1160, .1410), (.1380, .1520), (.1650, .1595), (.2050, .1665), (.2550, .1715), (.3020, .1745)]; at = lambda d: curve1(pr, d); K = .975; I += FORE.hoop([(d, float(at(d)), float(at(d)) * K) for d in np.linspace(.098, .302, 15)], .014, 88)[0]
    B += FORE.hoop([(.0840, .1250, .1220), (.0845, .1300, .1270), (.0880, .1330, .1300), (.1120, .1380, .1345), (.1160, .1360, .1325), (.1165, .1300, .1270)], .014, 88)[0]; g, HP = FORE.hoop([(.2900, .1740, .1700), (.2900, .1790, .1750), (.2930, .1815, .1775), (.3380, .1835, .1795), (.3420, .1810, .1770), (.3425, .1740, .1700)], .016, 88); B += g
    surf = lambda t, d, o=0.0: FORE.at(d, np.cos(t) * (at(d) + o), np.sin(t) * (at(d) + o) * K); nor = lambda t, d: norm(np.cross(surf(t, d - .004) - surf(t, d + .004), surf(t + .01, d) - surf(t - .01, d)))
    D = dense(HP[2:4], 16, 900, True); RV += pins(D, 'F', [(.395, .5990), (.466, .6220), (.566, .6350), (.662, .6340)], .0108, .0078, k=18) + pins(D, 'L', [(.031, .6140), (-.074, .5880)], .0108, .0078, k=18) + pins(D, 'B', [(.347, .5600), (.447, .5715), (.555, .5720), (.655, .5955)], .0108, .0078, k=18)
    f = lambda a, b: surf(1.50 - A(a, float) / .162, A(b, float)); C.append(pan(f, rounded([(-.0255, .1220), (.0255, .1220), (.0255, .2420), (-.0255, .2420)], .004, .008), .0150, .0046, .0, .018, FORE.at(.18))); C += pins(area(f, (-.02, .02), (.128, .236), .0150, FORE.at(.18)), 'F', [(.552, .7800), (.563, .7040)], .0088, .0062); d = np.linspace(.090, .1320, 6); B.append(strap(FORE.at(d, math.cos(1.5) * np.r_[.1390, .1400, .1405, .1430, .1490, .1530], math.sin(1.5) * np.r_[.1360, .1370, .1375, .1400, .1460, .1500]), nor(1.5, .115), .0100, .0075, .0, 5, 12))
    for t0 in (.92, .64): d = np.linspace(.128, .228, 9); p = surf(t0, d, .0005); DK.append(strap(p, nor(t0, .17), .0088 * np.r_[.9, np.ones(7), .9], .0016, .0, 4, 12)); q = np.concatenate([surf(t0 - .0115 / .162, d, .0008), surf(t0 + .0115 / .162, d[::-1], .0008)]); I.append(sweep(resample(q, 40, True), .0034, n=8, closed=True))
    for d in (.1520, .1930, .2340): t = np.linspace(-.31, .31, 11); LV.append(sweep(surf(t, d, .0020), .0098, .0098, n=12, up=FORE.X))
    # 통의 위아래를 막는 속판: 구멍으로 바닥이 비치지 않는다
    I.append(FORE.can([(.040, .055), (.075, .068), (.090, .080), (.0960, .1200)], .97, n=48, cap=False)); DK.append(FORE.can([(.3180, .1720), (.3150, .1200), (.3100, .0)], .97, n=48, cap=False)); B += LV; mark(2, I, B, C, RV, DK); return {'airon': I, 'abrass': B, 'acopper': C, 'asteel': ST, 'arib': RB, 'arivet': RV, 'aslot': DK}

# ───────────────────────── 손 ─────────────────────────
FNG = {'index': (.1010, (.082, .061, .054), .0325, .040), 'middle': (.0340, (.088, .066, .057), .0335, .012), 'ring': (-.0335, (.083, .061, .054), .0325, -.014), 'pinky': (-.0985, (.072, .053, .048), .0300, -.045)}; KNU = .1300
def finger_joints():
    """편 손의 마디 자리 (손 좌표)"""
    J = {}
    for k, (z, L, r, sp) in FNG.items():
        q = [A((.0120, KNU - .10 * abs(z - .034), z))]; d = A((0, math.cos(sp), math.sin(sp)))
        for l in L: q.append(q[-1] + d * l)
        J[k] = (q, r)
    J['thumb'] = ([A((-.010, .0150, .1180)), A((-.008, .0580, .1980)), A((-.006, .1200, .2270)), A((-.010, .1800, .2230))], .0330); return J
FG = ['hand'] + ['%s%d' % (f, i) for f in finger_joints() for i in range(3)]
def hand():
    """왼손: 두툼한 손바닥, 못 박은 손등판, 각진 손가락 마디와 갈색 이음쇠"""
    I, PL, RV, DK, RB, X = [], [], [], [], [], HAND.X; w = lambda q: HAND.at(A(q, float)[..., 1], A(q, float)[..., 0], A(q, float)[..., 2]); tag = lambda m, k: (m.attr.__setitem__('fg', np.full(len(m.v), float(k))), m)[1]
    rows = [(-.090, .098, .060, -.004), (-.030, .118, .064, -.004), (.030, .1330, .0640, -.006), (.090, .1360, .0580, -.004), (.1240, .1320, .0480, .002), (.1340, .1240, .0400, .004)]; P = w([(o, d, 0) for d, _, _, o in rows]); DK.append(tag(block(P, [a for _, a, _, _ in rows], [b for _, _, b, _ in rows], X, .55), 0)); DK.append(tag(sweep(w([(-.018, .0, .060), (-.022, .060, .098), (-.020, .096, .108)]), [.050, .046, .034], n=18, up=X), 0))
    f = lambda a, b: w(np.stack([.0600 - 1.5 * A(a, float) ** 2 - .9 * np.maximum(np.abs(A(a, float)) - .105, 0) ** 1.35 - .10 * np.maximum(-A(b, float) - .01, 0), A(b, float), A(a, float)], -1))
    PL.append(tag(pan(f, rounded([(-.1500, -.0420), (.1500, -.0420), (.1620, -.0300), (.1600, .1190), (.1460, .1320), (-.1420, .1560), (-.1560, .1450), (-.1620, -.0300)], .008, .009), .0190, .0055, .0, .020, w([0, .05, 0])), 0))
    P, N = area(f, (-.150, .150), (-.030, .140), .0190, w([0, .05, 0]), 90); to = lambda q: int(np.argmin(((WR + (P - WR) * HS - A(q, float)) ** 2).sum(1)))
    for q in ((.548, .4540, .159), (.625, .4405, .074), (.693, .4310, -.015)): i = to(q); r = .0215; RV.append(tag(turned([(r, -.004), (r, .0030), (r * .92, .0058), (r * .80, .0063), (r * .74, .0088), (r * .45, .0146), (0, .0166)], P[i], N[i], 26), 0))
    for q in ((.519, .5545, .145), (.640, .5220, -.043)): i = to(q); RV.append(tag(stud(P[i] - N[i] * .0004, N[i], .0072, .0054), 0))
    J = finger_joints()
    for k, (P, r) in J.items():
        n = 2 if k == 'thumb' else 3
        for i in range(3):
            g = 1 + list(J).index(k) * 3 + min(i, n - 1); a, b = P[i], P[i + 1]; t = norm(b - a); L = np.linalg.norm(b - a); c = r * (1.0, .96, .90)[i]; h = c * (1.0 if k != 'thumb' else .95)
            q = [(.10, .94), (.18, 1.0), (.84, .98), (.93, .90)] if i < 2 else [(.10, .94), (.18, 1.0), (.62, .95), (.90, .74), (1.02, .46)]; I.append(tag(block(w(np.stack([a + t * L * x for x, _ in q])), [c * y for _, y in q], [h * y for _, y in q], X, .34), g))
            s = norm(np.cross(t, (1.0, 0, 0))); RB.append(tag(turned([(0, -c * .80), (h * .70, -c * .80), (h * .80, -c * .70), (h * .80, c * .70), (h * .70, c * .80), (0, c * .80)], w(a), w(a + s) - w(a), 16), g)); RB.append(tag(block(w(np.stack([a - t * L * .10 + (h * .62, 0, 0), a + t * L * .16 + (h * .62, 0, 0)])), c * .52, h * .34, X, .3), g))
    for m in I + PL + RV + DK + RB: m.v = WR + (m.v - WR) * HS
    return {'hplate': PL, 'hiron': I, 'hrivet2': RV, 'hdark': DK, 'hrib': RB}

# ───────────────────────── 다리 ─────────────────────────
def legs():
    I, B, RV, RB, PL = [], [], [], [], []; f = lambda x, e: np.sign(x) * np.abs(x) ** (2 / e); xy = lambda c, a, rx, rz, e: np.stack([c[0] + f(np.cos(a), e) * rx, c[1] + 0 * a, c[2] + f(np.sin(a), e) * rz], -1)
    a = np.linspace(0, TAU, 84, endpoint=False); ca, sa = np.cos(a), np.sin(a)
    # 허벅지 통: 위는 안쪽이 낮게 비스듬히, 뒤 아래는 오금 자리가 파인다
    t = np.linspace(0, 1, 15)[:, None]; yb = .392 + .020 * np.exp(-((a - 1.5 * PI) / .55) ** 2) - .012 * np.exp(-((a - PI / 2) / .8) ** 2); yt = .566 + .050 * ca; Y = lerp(yb[None], yt[None], t); q = curve1([(.370, .1810, .100, .1080, .012), (.430, .1810, .1055, .1140, .009), (.500, .1800, .1085, .1170, .006), (.620, .1780, .1060, .1130, .004)], Y); P = np.stack([q[..., 0] + f(ca, 3) * q[..., 1], Y, q[..., 3] + f(sa, 3) * q[..., 2]], -1); g, P = plate(P, .0130, c=np.stack([q[..., 0], Y, q[..., 3]], -1), closed_u=True); I += g
    D = dense(P, 60, 500, True); RV += pins(D, 'F', [(.141, .5230)], .0088, .0062) + pins(D, 'B', [(.135, .5230)], .0088, .0062)
    # 엉덩이 관절의 주름관
    H = Limb(HJ + (.006, .012, .006), (.52, -.85, 0)); u = np.linspace(0, TAU, 121)[:-1]; c = H.ring(0, .0820, .0760, a=u); g = sharp(sweep(c, .0490 - .0085 * (np.arange(120) % 4 == 0), n=14, closed=True, up=H.D), 50); RB.append(g); RB.append(H.can([(-.060, .030), (-.052, .070), (.055, .075), (.065, .030)], 1.0, n=32)); mark(3, RB)
    # 바깥의 겉판: 뾰족한 속판, 네모진 겉판, 놋쇠 띠
    def arc(r, z, e, k, n, c=(.181, -.012)):
        """네모진 타원의 바깥 반쪽을 길이로 고르게 나눈 점들 (뒤에서 앞으로, k 덮는 비율)"""
        b = np.linspace(-PI / 2, PI / 2, 721); q = np.stack([c[0] + f(np.cos(b), e) * r, c[1] + f(np.sin(b), e) * z], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s = np.linspace(-k, k, n); return [np.interp(s, L / L[-1] * 2 - 1, q[:, i]) for i in (0, 1)]
    def shield(y0, y1, r, z, k, e, th, top=None, m=7, n=60, lip=0.0): X, Z = arc(r, z, e, k, n); y = lerp(y0, y1 + (top(np.linspace(-1, 1, n)) if top else 0), np.linspace(0, 1, m)[:, None]) + 0 * X; G = np.stack([X + 0 * y, y, Z + 0 * y], -1); return plate(G, th, c=np.stack([0 * y + .181, y, 0 * y - .012], -1), lip=lip)
    PL.append((shield(.520, .6350, .1190, .1330, .62, 2.6, .012, lambda u: .0940 * (1 - np.abs(u) ** 1.35), 9)[0], 0)); g, G = shield(.4900, .6720, .1330, .1440, .930, 4.2, .0150, lambda u: -.0360 * np.abs(u) ** 1.8, 9, lip=.0032); PL.append((g, 0)); g, G2 = shield(.4600, .5080, .1410, .1525, .945, 4.2, .0170, m=4); PL.append((g, 1)); N, N2 = grid_normals(G), grid_normals(G2)
    I += [m for g, k in PL if not k for m in g]; B += [m for g, k in PL if k for m in g]
    D, E = dense(G, 60, 500), dense(G2, 20, 500); q = pins(D, 'F', [(.268, .6030), (.280, .5370)], .0100, .0072) + pins(D, 'B', [(.261, .6040), (.275, .5370)], .0100, .0072) + pins(D, 'L', [(-.010, .6000)], .0100, .0072) + pins(E, 'F', [(.217, .4760)], .0098, .0070) + pins(E, 'B', [(.214, .4770)], .0098, .0070); RV += [raise_(m, 4) for m in q]
    for g, _ in PL: mark(4, g)
    mark(0, I, B, RV)
    # 무릎: 가로 누운 주름 심, 양옆의 놋쇠 원판, 앞의 덮개
    kx = [(-.0900, .045), (-.0880, .052)] + [(x + d, r) for x in np.linspace(-.075, .075, 7) for d, r in ((-.0105, .0475), (-.0080, .0580 - 1.2 * x * x), (.0080, .0580 - 1.2 * x * x), (.0105, .0475))] + [(.0880, .052), (.0900, .045)]; RB.append(sharp(Limb(KN, X1, Y1).can(kx, 1.0, n=30), 40))
    for k in (1, -1): B.append(turned([(.030, .080), (.0500, .0880), (.0515, .0920), (.0515, .1060), (.0485, .1100), (.0400, .1115), (.0340, .1090), (.0290, .1090), (.0285, .1200), (.0255, .1240), (0, .1245)], KN, X1 * k, 36))
    b = np.linspace(-1, 1, 45); e = 3.2; zz = lambda x, o: -.004 + (.1600 + o) * (1 - np.abs(x / .1190) ** 3.4) ** (1 / 3.4); kf = lambda x, y, o=0.0: np.stack([.1835 + A(x, float), A(y, float) + 0 * A(x, float), zz(A(x, float), 0) + .012 * (1 - ((A(y, float) - .350) / .075) ** 2) + o], -1)
    I.append(pan(kf, rounded(sym([(0, .2890), (.0600, .2950), (.0900, .3120), (.0985, .3350), (.0985, .3830), (.0720, .4080), (0, .4020)]), .006, .008), .0160, .0055, .0, .018, KN)); B.append(pan(kf, rounded(sym([(0, .3900), (.0700, .3960), (.0930, .3760), (.1010, .3860), (.0760, .4130), (0, .4070)]), .0034, .005), .0120, .0026, .0110, .012, KN)); B.append(turned([(.0360, .0), (.0360, .0060), (.0335, .0140), (.0260, .0220), (.0140, .0265), (0, .0280)], kf(0, .3390, .0140), Z1, 34))
    for k in (1, -1): I.append(block([(KN[0] + k * .0965, KN[1], .0), (KN[0] + k * .0965, KN[1], .070), (.1835 + k * .0925, .3510, .1230)], .0052, .0130, Y1, .3))          # 덮개를 원판에 매단 쇠막대
    D = area(kf, (-.095, .095), (.295, .400), .0160, KN, 90); RV += pins(D, 'F', [(.253, .3800), (.112, .3795)], .0088, .0062); I += pins(D, 'F', [(.257, .3150), (.110, .3165)], .0055, .0038, k=12)
    mark(1, I, B, RV, RB)
    # 정강이 통: 아래로 벌어지고, 밑단은 옆이 낮은 물결
    yb = .1420 + .0100 * clamp(-sa) - .0400 * np.abs(ca) ** 2.2; yt = .332 - .034 * np.exp(-((a - 1.5 * PI) / .6) ** 2); Y = lerp(yb[None], yt[None], np.linspace(0, 1, 17)[:, None]); q = curve1([(.095, .1810, .1280, .1520, .0040), (.140, .1810, .1230, .1480, .0070), (.170, .1810, .1180, .1450, .0090), (.220, .1800, .1110, .1385, .0130), (.260, .1790, .1065, .1330, .0170), (.300, .1780, .1025, .1280, .0210), (.345, .1780, .1000, .1240, .0230)], Y); P = np.stack([q[..., 0] + f(ca, 2.9) * q[..., 1], Y, q[..., 3] + f(sa, 2.9) * q[..., 2]], -1); cen = np.stack([q[..., 0], Y, q[..., 3]], -1); g, P = plate(P, .0130, c=cen, closed_u=True); I += g
    k = 0 if P[0, 0, 1] < P[-1, 0, 1] else -1; e0 = P[k]; o = norm((e0 - cen[0]) * A((1, 0, 1))); h = [(-.0100, .0020), (-.0130, .0070), (-.0100, .0120), (.0110, .0105), (.0150, .0060), (.0150, .0000)]; B += plate(np.stack([e0 + o * d + (0, y, 0) for y, d in h]), .0080, c=(.181, .13, .005), closed_u=True)[0]
    for k in (1, -1): B.append(turned([(.0350, -.030), (.0350, .0060), (.0320, .0095), (.0260, .0100), (.0235, .0075), (.0200, .0075), (.0185, .0110), (0, .0120)], (.181 + k * .1195, .1660, -.0360), (k, .16, 0), 34))
    D = dense(P, 60, 600, True); RV += pins(D, 'F', [(.120, .2650), (.244, .2660), (.112, .1750), (.257, .1760)], .0096, .0070) + pins(D, 'B', [(.111, .1860), (.238, .1860)], .0088, .0062) + pins(D, 'L', [(-.1077, .1770)], .0088, .0062)
    mark(2, I, B, RV); return {'liron': I, 'lbrass': B, 'lrivet': RV, 'lrib': RB}

def boot():
    """왼발: 앞은 놋쇠 토막 셋, 발등은 각진 덮개, 밑창은 가운데가 끊겼다"""
    I, B, RV, DK = [], [], [], []; f = lambda x, e: np.sign(x) * np.abs(x) ** (2 / e); a = np.linspace(-.0, PI, 41)
    ax = [(-.1660, .1790, .0880, .060), (-.1580, .1790, .1010, .088), (-.1350, .1790, .1120, .113), (-.0950, .1795, .1170, .128), (-.040, .1800, .1180, .132), (.020, .1830, .1190, .134), (.080, .1880, .1260, .136), (.120, .1920, .1340, .130), (.165, .1960, .1440, .113), (.205, .1985, .1500, .099), (.232, .1995, .1530, .091), (.2420, .1995, .1510, .080)]
    z = np.r_[-.1745 + .046 * (1 - np.cos(np.linspace(.0, PI / 2, 9))), np.linspace(-.115, .22, 22), .232, .2420]; k = (1 - clamp((-.1285 - z) / .046) ** 2.6) ** (1 / 2.6); q = curve1(ax, np.maximum(z, -.1285)); q[:, 1] *= lerp(.30, 1, k); q[:, 2] = .030 + (q[:, 2] - .030) * lerp(.55, 1, k); P = np.stack([q[:, :1] + f(np.cos(a), 3.4)[None] * q[:, 1:2], .030 + f(np.sin(a), 3.4)[None] * (q[:, 2:] - .030), z[:, None] + 0 * a[None]], -1); g = grid(P); c = np.stack([np.repeat(q[:, 0], 41), 0 * np.repeat(q[:, 0], 41) + .03, np.repeat(z, 41)], 1)
    if (g.normals() * (g.v - c)).sum() < 0: g.flip()
    e0, e1 = fan(P[0], P[0].mean(0)), fan(P[-1], P[-1].mean(0)); e0 = e0 if e0.normals()[0, 2] < 0 else e0.flip(); e1 = e1 if e1.normals()[0, 2] > 0 else e1.flip(); up = weld(join([g, e0, e1])); I.append(up)
    # 뒤꿈치를 감싼 덮개
    K = Skin(up); h = lambda a, b: K(np.stack([0 * A(a, float) + .179, A(b, float) + 0 * A(a, float), 0 * A(a, float) - .060], -1), np.stack([np.sin(A(a, float) / .12), 0 * A(a, float), -np.cos(A(a, float) / .12)], -1)); I.append(pan(h, rounded(sym([(0, .0300), (.190, .0300), (.190, .0420), (.156, .0820), (.108, .1000), (.050, .1040), (0, .1040)]), .006, .010), .0095, .0040, -.0010, .022, (.179, .05, -.06), back=False))
    # 밑창: 앞과 뒤 둘
    out = lambda z0, z1, o: resample(np.c_[rounded(list(zip(curve1(ax, z)[:, 0] + curve1(ax, z)[:, 1] + o, z)) + list(zip(curve1(ax, z)[:, 0] - curve1(ax, z)[:, 1] - o, z))[::-1], .010, .008), np.zeros(9999)[:len(rounded(list(zip(curve1(ax, z)[:, 0] + curve1(ax, z)[:, 1] + o, z)) + list(zip(curve1(ax, z)[:, 0] - curve1(ax, z)[:, 1] - o, z))[::-1], .010, .008))]], 72, True)[:, :2]
    for z0, z1 in ((.006, .238), (-.1800, -.054)):
        z = np.linspace(z0, z1, 14); m = slab(out(z0, z1, .0085), .0370, .0050, 3); m.v = np.stack([m.v[:, 0], m.v[:, 2], m.v[:, 1]], 1); m.n = None; m.flip(); I.append(sharp(m, 38))
    z = np.linspace(-.070, .020, 6); m = slab(out(0, 0, -.004), .0220, .0030, 2); m.v = np.stack([m.v[:, 0], m.v[:, 2] + .011, m.v[:, 1]], 1); m.n = None; m.flip(); DK.append(m)
    for x0, x1 in ((.0380, .1300), (.1530, .2470), (.2660, .3670)): c = (x0 + x1) / 2; w = (x1 - x0) / 2; B.append(block([(c, .0360, .2260), (c, .0360, .2820), (c, .0350, .2990)], [w * .97, w, w * .97], [.0385, .0350, .0325], Y1, .24)); B[-1].v[:, 1] = np.maximum(B[-1].v[:, 1], 0)
    for z in (.170, .062, -.110):
        for k in (1, -1): q = curve1(ax, z); RV.append(stud((q[0] + k * (q[1] + .0082), .0165, z), (k, 0, 0), .0070, .0050))
    return {'firon': I, 'fbrass': B, 'frivet': RV, 'fdark': DK}

def parts():
    P, D = [], {}
    def add(n, m, mat, raw=False, **o):
        if n in D: raise ValueError(n)
        D[n] = 1; m = join(m) if isinstance(m, list) else m; P.append(Part(n, m.copy() if raw else m, mat, **o))
        if raw: P[-1].mesh = m          # 안을 보는 면은 뒤집지 않는다
    h, c = helmet(), collar(); add('helm', h['helm'], 'iron', dens=1.05); add('hbrass', h['hbrass'], 'brass', lw=.75, dens=1.1); add('visor', h['visor'], 'visor', lw=0, dens=1.2); add('hrivet', h['hrivet'], 'rivet', lw=.25, dens=.6)
    add('collar', c['collar'], 'iron', raw=True); add('cbrass', c['cbrass'], 'brass', lw=.8, dens=.95); add('crivet', c['crivet'], 'rivet', lw=.3, dens=.6); add('void', c['void'], 'void', raw=True, lw=0, dens=.2)
    t = torso(); add('barrel', t['barrel'], 'iron', dens=.95); add('flange', t['flange'], 'iron', mirror=True, lw=.8, dens=.8); add('srivet', t['srivet'], 'steel', mirror=True, lw=.3, dens=.5); add('shrib', t['shrib'], 'rib', mirror=True, lw=.6, dens=.45); add('band', t['band'], 'brass', mirror=True, dens=.9); add('fpipe', t['fpipe'], 'brass', mirror=True, lw=.8, dens=.9)
    f = furnace(); add('pbase', f['pbase'], 'iron', dens=.8); add('pring', f['pring'], 'brass', dens=1.0); add('privet', f['privet'], 'rivet', lw=.5, dens=.7); add('hearth', f['hearth'], 'hearth', raw=True, lw=0, dens=.6); add('bars', f['bars'], 'bar', lw=.7, dens=.9); add('flame', f['flame'], 'flame', lw=0, dens=1.2); add('latch', f['latch'], 'brass', mirror=True, lw=.7, dens=.9)
    d = dials(); add('gauge', d['gauge'], 'brass', lw=.7); add('dial', d['dial'], 'dial', lw=0, dens=1.6); add('needle', d['needle'], 'ink', lw=0, dens=.6); add('wheel', d['wheel'], 'brassfine', lw=.6, dens=.8)
    w = waist(); add('wrib', w['wrib'], 'rib', lw=.5, dens=.5); add('waist', w['waist'], 'iron', lw=.7, dens=.85); add('belt', w['belt'], 'brass', dens=.95); add('brivet', t['brivet'], 'rivet', mirror=True, lw=.4, dens=.6); add('blrivet', w['brivet'], 'rivet', lw=.4, dens=.6); add('buckle', w['buckle'], 'brass', lw=.9, dens=1.05)
    p = pelvis(); add('pelvis', p['pelvis'], 'iron', dens=.85); add('pvrivet', p['pvrivet'], 'rivet', lw=.3, dens=.6)
    b = tank(); add('tank', b['tank'], 'copper', dens=.9); add('tpipe', b['tpipe'], 'brass', lw=.8, dens=.85); add('trivet', b['trivet'], 'rivet', lw=.3, dens=.5); add('tdark', b['tdark'], 'void', lw=0, dens=.3)
    s = stack(); add('stack', s['stack'], 'iron', dens=.85); add('sbrass', s['sbrass'], 'brass', dens=.9); add('srivet2', s['srivet2'], 'rivet', lw=.4, dens=.55); add('soot', s['soot'], 'soot', raw=True, lw=0, dens=.3)
    q = pauldron(); add('pauld', q['pauld'], 'brass', mirror=True, dens=1.0); add('prvt', q['prvt'], 'rivet', mirror=True, lw=.45, dens=.65); add('pgear', q['pgear'], 'brass', mirror=True, lw=.9, dens=1.0)
    a = arm(); add('airon', a['airon'], 'iron', mirror=True, dens=.9); add('abrass', a['abrass'], 'brass', mirror=True, lw=.85, dens=.9); add('acopper', a['acopper'], 'copper', mirror=True, lw=.8, dens=.9); add('asteel', a['asteel'], 'steel', mirror=True, lw=.6, dens=.6); add('arib', a['arib'], 'rib', mirror=True, lw=.6, dens=.6); add('arivet', a['arivet'], 'rivet', mirror=True, lw=.4, dens=.6); add('aslot', a['aslot'], 'void', mirror=True, lw=0, dens=.4)
    h = hand(); add('hplate', h['hplate'], 'plate', mirror=True, dens=.95); add('hiron', h['hiron'], 'finger', mirror=True, lw=.8, dens=.8); add('hrivet2', h['hrivet2'], 'rivet', mirror=True, lw=.5, dens=.7); add('hdark', h['hdark'], 'dark', mirror=True, lw=.6, dens=.5); add('hrib', h['hrib'], 'rib', mirror=True, lw=.4, dens=.45)
    l = legs(); add('liron', l['liron'], 'iron', mirror=True, dens=.85); add('lbrass', l['lbrass'], 'brass', mirror=True, lw=.85, dens=.9); add('lrivet', l['lrivet'], 'rivet', mirror=True, lw=.4, dens=.6); add('lrib', l['lrib'], 'rib', mirror=True, lw=.5, dens=.5)
    f = boot(); add('firon', f['firon'], 'iron', mirror=True, dens=.8); add('fbrass', f['fbrass'], 'brass', mirror=True, dens=.9); add('frivet', f['frivet'], 'rivet', mirror=True, lw=.3, dens=.5); add('fdark', f['fdark'], 'dark', mirror=True, lw=.5, dens=.3)
    return P
COLORS = dict(iron='#626266', plate='#626266', finger='#626266', dark='#4a4a50', brass='#c09048', brassfine='#c09048', rivet='#d0a456', copper='#b8724c', rib='#6a4c38', steel='#a2a2a0', void='#141212', soot='#1c1818', ink='#181414', dial='#e8dccb', visor='#ffa02c', flame='#ff8a1c', hearth='#8c3414', bar='#4e4848')

# ───────────────────────── 칠 ─────────────────────────
CLS.update(iron=lambda h, s, v: (s < .17) & (v > .13) & (v < .66), gold=lambda h, s, v: (h > 26.5) & (h < 58) & (s > .28) & (v > .25), cop=lambda h, s, v: (h > 5) & (h < 29) & (s > .34) & (v > .28)); CLS.update(plate=CLS['iron'], dome=CLS['gold'], bar=lambda h, s, v: (s < .30) & (v > .20) & (v < .60))
def sheets():
    f = RD + 'golem_turn.png'; S = {'F': Sheet(f, 429, 1279, 489, 0, box_=(60, 800)), 'L': Sheet(f, 1017, 1279, 489, 90, box_=(812, 1245)), 'R': Sheet(f, 1017, 1279, 489, -90, flip=True, box_=(812, 1245)), 'B': Sheet(f, 1602, 1279, 489, 180, box_=(1247, 1965))}
    for v in S.values():        # 쇠판에 그려진 놋쇠 못과 그 둘레의 먹선은 옮기지 않는다: 못은 따로 빚었다
        g = CLS['gold'](v.h_, v.s_, v.v_); g = dil(ero(g, 1), 4)
        for k in ('iron', 'plate'): v.off[k] = g.copy()
    c = DO + DU * DA + DV * GV; t = np.linspace(0, TAU, 33)[:-1]
    for k in 'LR': S[k].cover('dome', np.stack([c[2] + np.cos(t) * .118, c[1] + np.sin(t) * .118], 1) * A((-1.0 if k == 'L' else 1.0, 1)))
    # 두 그림이 만나는 모서리에 겹쳐 그려진 못, 빚은 것과 자리가 조금 어긋난 못과 테두리 선
    disc = lambda x, y, r=.019: np.stack([x + np.cos(t) * r, y + np.sin(t) * r], 1); ring = lambda y, a, b: np.vstack([np.stack([np.cos(u) * r, y + np.sin(u) * r], 1) for u, r in ((np.linspace(0, TAU, 65), a), (np.linspace(TAU, 0, 65), b))])
    for k, g in (('L', -1.0), ('R', 1.0)):
        S[k].cover('gold', *[disc(g * z, y) for z, y in ((.137, .624), (.198, .935), (-.351, 1.764), (-.295, 1.761), (-.404, 1.761), (-.351, 1.464), (-.296, 1.464), (-.404, 1.464))], disc(g * -.047, .891, .036)); S[k].cover('iron', [(g * z, y) for z, y in ((-.20, .245), (.26, .245), (.26, .60), (-.20, .60))], [(g * z, y) for z, y in ((.17, .965), (.32, .965), (.32, 1.32), (.17, 1.32))])          # 손이 가린 다리, 화로 옆
    S['F'].cover('gold', ring(1.130, .172, .140), *[disc(x, 1.7625) for x in (.111, .1645, .219)]); S['F'].cover('iron', *[[(k * x, y) for x, y in ((.322, 1.06), (.40, 1.06), (.40, 1.30), (.322, 1.30))] for k in (1, -1)]); S['B'].cover('gold', *[disc(-x, y) for x in (.118, .1735, .228) for y in (1.763, 1.4645)])
    return S
class Golem(Painter):
    FILL, BLOT = 1, .16
    PAL = {**Painter.PAL, 'iron': '#59585c', 'gold': '#bd914e', 'dome': '#bd914e', 'cop': '#b6714d', 'bar': '#5f5557'}; KEEP = {**Painter.KEEP, 'iron': .85, 'plate': .85, 'gold': .85, 'dome': .85, 'cop': .80, 'bar': .8}; PAL0 = {**Painter.PAL0, 'iron': hexc('#504f52'), 'plate': hexc('#504f52'), 'gold': hexc('#b98c4b'), 'dome': hexc('#b98c4b'), 'bar': hexc('#5d5254'), 'cop': hexc('#b87657')}
    VIEW = dict(tpipe='FB', fpipe='F', latch='F', gauge='F', hbrass='FB')
    def run(s):
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)(); s.inner()
    def inner(s):
        """판의 안쪽 면은 어둡고 그을었다"""
        if 'back' in s.p.mesh.attr: y, x = s.at.iy[s.t], s.at.ix[s.t]; s.rgb[y, x] *= lerp(1, .42, smooth(.3, .7, s.bk))[:, None]; s.aux[y, x, 0] *= lerp(1, .6, smooth(.3, .7, s.bk))
    def m_iron(s): s.metal(s.VIEW.get(s.p.name, 'FLRB'), base='iron', cls='iron', k=.92, scr=.8, patina=.5, close=4, cut=3, lo=.45, hi=.85)
    def m_plate(s): s.metal('L', base='iron', cls='plate', k=.92, scr=.7, patina=.5, close=4, cut=3)
    def m_finger(s): s.AO = np.maximum(s.AO, .42); s.metal((), col='#535256', scr=.8, patina=.6)          # 주먹을 쥐면 드러나는 마디 끝이 새까맣지 않게
    def m_dark(s): s.metal((), col='#37363a', scr=.4, met=.8)
    def m_brass(s):
        c = 'dome' if s.p.name == 'pauld' else 'gold'; fine = s.p.name in ('latch', 'gauge', 'fpipe', 'hbrass'); s.metal(s.VIEW.get(s.p.name, 'FLRB'), base=c, cls=c, k=.92, scr=.6, patina=.8, close=2 if fine else 4, cut=1 if fine else 3, lo=.45, hi=.85)
    def m_brassfine(s): s.metal((), col='#b98c4b', scr=.5)
    def m_rivet(s): s.metal((), col='#cfa35a', scr=.0, patina=.4)
    def m_copper(s): s.metal('B' if s.p.name == 'tank' else 'FB', base='cop', cls='cop', k=.92, scr=.7, patina=.7, close=4, cut=3, lo=.40, hi=.80)
    def m_steel(s): s.metal((), col='#8f8d8c', scr=.3, patina=.5)
    def m_rib(s):
        """갈색 주름관: 골은 어둡고 마루는 닳았다"""
        if s.p.name == 'hrib': s.AO = np.maximum(s.AO, .42)
        c = s.tone(hexc('#6a4f3b'), .10, 24); c = mixc(c, hexc('#8d6c4d'), smooth(20, 140, s.cv) * .55); c = mixc(c, hexc('#2f221b'), clamp(smooth(-15, -110, s.cv) * .85 + smooth(.62, .22, s.AO) * .7)); s.end(mixc(c, INK, smooth(.26, .10, s.AO) * .8) * (.5 if s.p.name == 'shrib' else 1), .15, hat=.6)
    def m_void(s): n = len(s.P); s.end(np.broadcast_to(hexc('#0f0d0d'), (n, 3)).copy(), 0.0, occ=np.zeros(n, F4), hat=0.0)
    def m_ink(s): n = len(s.P); s.end(np.broadcast_to(hexc('#231c1a'), (n, 3)).copy(), 0.0, occ=np.ones(n, F4), hat=0.0)
    def m_soot(s): d = clamp((1.846 - s.P[:, 1]) / .20); c = mixc(s.tone(hexc('#3a3434'), .16, 30), hexc('#0c0a0a'), smooth(.05, .85, d)); s.end(c, 0.0, occ=1 - smooth(.1, .9, d), hat=.4)
    def m_dial(s):
        """압력계 문자판: 흰 바탕, 둘레의 눈금"""
        q = [np.linalg.norm(s.P - A(p, F4), axis=1) for p, *_ in DIAL]; k = np.argmin(q, 0); c = s.tone(hexc('#eadfce'), .04, 40); ink = np.zeros(len(k), F4)
        for i, (p, U, V, R) in enumerate(DIAL):
            m = k == i; d = s.P[m] - A(p, F4); u, v = d @ A(U, F4), d @ A(V, F4); r = np.hypot(u, v) / R; an = np.arctan2(u, v); ok = np.abs(an) < 2.5; t = lambda st: np.abs(((an + 2.4) / st + .5) % 1 - .5) * st * r
            c[m] = c[m] * (1 - .26 * smooth(.70, 1.0, r))[:, None]; ink[m] = np.maximum(line(t(.6), .045) * (r > .62) * (r < .88), line(t(.2), .020) * (r > .74) * (r < .88)) * ok
        s.end(mixc(c, INK, ink * .85), 0.0, occ=np.ones(len(k), F4), hat=0.0)
    # ── 빛나는 곳 ──
    def m_visor(s):
        x, y = s.a('pa'), (s.a('pb') - 1.5215) / .0205; e = clamp(np.maximum(np.abs(x / .0975) ** 3, np.abs(y) ** 1.6)); f = n2(x * 70, y * 1.3, 5) - .5; c = mixc(np.broadcast_to(hexc('#ffd772'), (len(x), 3)).copy(), hexc('#ff962a'), smooth(.10, .55, e + f * .5)); c = mixc(c, hexc('#a83a12'), smooth(.62, 1.0, e)); s.end(c, 0.0, occ=np.ones(len(x), F4), hat=0.0, glow=lerp(1.0, .55, smooth(.4, 1.0, e)))
    def m_hearth(s):
        """화로 안벽: 깊은 곳이 붉게 달았다"""
        x, y = s.P[:, 0], s.P[:, 1] - 1.127; f = fbm(s.P, 26, 3, 3) - .5; d = smooth(.30, .175, s.P[:, 2]); c = mixc(s.tone(hexc('#6e2c14'), .08, 20), hexc('#a8421b'), d * smooth(-.06, .02, f)); c = mixc(c, hexc('#c9521f'), d * smooth(.10, .085, np.hypot(x, y - .01) + f * .06) * .9); c = mixc(c, hexc('#ee8428'), smooth(-.085, -.10, y + f * .04) * .9); s.end(c, 0.0, occ=np.ones(len(x), F4), hat=0.0, glow=.45 + .30 * d)
    def m_flame(s):
        """불꽃 세 겹: 뒤는 붉은 주황, 앞은 노랗다. 붓으로 칠한 듯 색이 층지고, 결은 위로 흐른다"""
        i, x, y, e = np.round(s.a('fl')).astype(int), s.a('pa'), s.a('pb') - 1.127, s.ed; g = x + (n2(x * 26 + i * 5, y * 30, 31) - .5) * .040; w = n2(g * 40 + i * 7, y * 13, 32) * .65 + n2(g * 88 + i * 3, y * 26, 33) * .35 - .5; k = e / A((.034, .030, .026))[i] * .55 + w * 1.5 + (A((.03, -.03, -.055))[i] - y) * A((3.5, 4.5, 6.0))[i]
        lo, mid, hi = [A([hexc(v) for v in q]) for q in (('#c64c1c', '#dc6121', '#ec7826'), ('#ee7624', '#f8952c', '#fbb03c'), ('#fbab36', '#f7d85c', '#f8ef88'))]; c = lo[i] + (mid[i] - lo[i]) * smooth(.24, .31, k)[:, None]; c = c + (hi[i] - c) * smooth(.70, .77, k)[:, None]; b = i == 2; c[b] = mixc(c[b], hexc('#f79a2e'), smooth(-.108, -.122, y[b] + w[b] * .02)); s.end(c.astype(F4), 0.0, occ=np.ones(len(x), F4), hat=0.0, glow=A((.78, .88, .96))[i])
    def m_bar(s):
        """쇠창살: 불을 등져 가장자리와 뒤쪽이 붉게 달았다"""
        s.metal('F', base='bar', cls='bar', k=.95, scr=.4, patina=.5, met=.7, close=2, cut=1, lo=.40, hi=.80); y, x = s.at.iy[s.t], s.at.ix[s.t]; b = smooth(.45, -.25, s.N[:, 2] + (n3(s.P, 40, 5) - .5) * .3) * (1 - .85 * smooth(.35, .80, np.sign(s.P[:, 0]) * s.N[:, 0]) * (np.abs(s.P[:, 0]) > .07)); s.rgb[y, x] = mixc(s.rgb[y, x], hexc('#b8431a'), b * .85); s.aux[y, x, 2] = b * .30
