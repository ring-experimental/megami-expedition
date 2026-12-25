"""티크: 구리 톱니쥐의 모양. 정면·옆·뒤 도면(art-src/ref/tick_*.png)에서 치수를 읽어 빚는다. 앞 +z, 위 +y, 티크의 왼쪽 +x.
몸은 달걀꼴 겉면 위에 판을 한 장씩 떠서 붙이고, 판 사이 틈으로 검은 뼈대와 톱니가 보인다"""
from kit import *
from kai_gear import gear

HALF = math.pi / 2
def poly1(K, x): K = A(K, float); return np.interp(x, K[:, 0], K[:, 1])
def soft1(K, x): return curve1(K, clamp(x, K[0][0], K[-1][0])).reshape(np.shape(x))

# ───────────────────────── 겉면 위의 영역을 외곽선으로 ─────────────────────────
# 네 모서리(1 왼아래, 2 오른아래, 4 오른위, 8 왼위)가 안쪽인지에 따라 칸을 지나는 선. 변 0 아래, 1 오른쪽, 2 위, 3 왼쪽
_CELL = {1: [(0, 3)], 2: [(1, 0)], 3: [(1, 3)], 4: [(2, 1)], 5: [(0, 3), (2, 1)], 6: [(2, 0)], 7: [(2, 3)], 8: [(3, 2)], 9: [(0, 2)], 10: [(1, 0), (3, 2)], 11: [(1, 2)], 12: [(3, 1)], 13: [(0, 1)], 14: [(3, 0)]}
def contour(g, a0, a1, b0, b1, h=.0025, step=.0045, least=2e-4):
    """g(a, b) < 0 인 영역의 외곽선들. 안쪽이 왼쪽에 오게 돈다"""
    X, Y = np.arange(a0, a1 + h, h), np.arange(b0, b1 + h, h); G = g(np.repeat(X, len(Y)), np.tile(Y, len(X))).reshape(len(X), len(Y))
    G[0] = np.maximum(G[0], 1e-4); G[-1] = np.maximum(G[-1], 1e-4); G[:, 0] = np.maximum(G[:, 0], 1e-4); G[:, -1] = np.maximum(G[:, -1], 1e-4); G = np.where(G == 0, 1e-9, G)
    nx, pt = {}, {}
    def cross(e):
        if e not in pt: k, i, j = e; i2, j2 = (i + 1, j) if k == 0 else (i, j + 1); t = G[i, j] / (G[i, j] - G[i2, j2]); pt[e] = (X[i] + (X[i2] - X[i]) * t, Y[j] + (Y[j2] - Y[j]) * t)
        return e
    s = (G < 0).astype(int); c = s[:-1, :-1] + s[1:, :-1] * 2 + s[1:, 1:] * 4 + s[:-1, 1:] * 8
    for i, j in zip(*np.nonzero((c > 0) & (c < 15))):
        E = ((0, i, j), (1, i + 1, j), (0, i, j + 1), (1, i, j))
        for a, b in _CELL[int(c[i, j])]: nx[cross(E[a])] = cross(E[b])
    out = []
    while nx:
        k, v = nx.popitem(); L = [k]
        while v != k: L.append(v); v = nx.pop(v)
        P = A([pt[e] for e in L]); ar = .5 * abs((P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum())
        if ar > least: d = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum(); out.append(resample(np.c_[P, np.zeros(len(P))], max(int(d / step), 12), True)[:, :2])
    return sorted(out, key=len, reverse=True)

# ───────────────────────── 작은 부품 ─────────────────────────
def put(m, p, z, roll=0.0):
    """z축으로 만든 물건을 p에 바깥 방향 z로 놓는다"""
    return m.xf(basis(z) @ rot('z', roll), p)
def zl(prof, n=36): return lathe(prof, n).xf(rot('x', HALF))                   # z축 둘레로 돌린 것
def dome(p, n, r=.0062, h=.0046, k=14): return button(p, n, r, h, k, rim=False)
def screw(r, h, gap=.17, base=.45, n=26):
    """일자 홈이 팬 나사 머리 (z 바깥)"""
    t = math.asin(gap); u = np.linspace(t, math.pi - t, n // 2); half = np.stack([np.cos(u), np.sin(u)], 1) * r * .93; k = h * base; o = [zl([(r, 0), (r, k * .7), (r * .95, k), (0, k)], n)]
    for s in (0, 1): m = slab(half, h - k, r=min(h * .28, r * .12), n=3, back=False, dome=h * .12); o.append(m.xf(rot('z', math.pi * s), (0, 0, k)))
    return join(o)
def cog(R, r, n, d, **o):
    """앞뒤가 막힌 톱니바퀴 (z축)"""
    Q = gear(R, r, n, d, **o); return sharp(weld(join([grid(Q, closed_u=True), tess(Q[-1]), tess(Q[0], flip=True)])), 34)
def ringat(c, X, Y, r, n=48): t = np.linspace(0, TAU, n, endpoint=False); return c + A(X) * (np.cos(t) * r)[:, None] + A(Y) * (np.sin(t) * r)[:, None]
def ribs(P, r, k, n=26, d=.10, **o):
    """주름진 관: 길 P를 따라 k번 잘록하다"""
    w = np.abs(np.sin(np.linspace(0, math.pi * k, len(P)))) ** .55; return sweep(P, r * lerp(1 - d, 1, w), n=n, **o)

# ───────────────────────── 몸통의 겉면 ─────────────────────────
# 높이, 반너비, 가운데 z, 앞뒤 반깊이
EGG = [(.0665, .010, -.090, .024), (.070, .034, -.088, .062), (.076, .052, -.085, .086), (.086, .070, -.082, .107), (.100, .088, -.078, .1235), (.139, .1205, -.066, .160), (.170, .1360, -.064, .1765), (.215, .1530, -.057, .1925), (.245, .1610, -.0555, .1955), (.300, .1695, -.051, .198),
       (.345, .1715, -.0415, .2035), (.392, .1670, -.0315, .2025), (.434, .1600, -.0235, .1945), (.463, .1545, -.0145, .1855), (.510, .1440, .003, .168), (.550, .1305, .0185, .1475), (.593, .1120, .025, .118), (.637, .0900, .028, .085), (.665, .0650, .030, .055)]
class Egg:
    """a: 앞 가운데에서 왼쪽(+x)으로 잰 길이, b: 옆선을 따라 아래에서 위로 잰 길이"""
    E, R0 = 2.22, .165
    def __init__(s):
        K = A(EGG); y = np.linspace(K[0, 0], K[-1, 0], 1200); v = curve1(EGG, y); r = (v[:, 0] + v[:, 2]) / 2
        s.b = np.r_[0, np.cumsum(np.hypot(np.diff(y), np.diff(r)))]; s.y, s.v = y, v; s.top = s.b[-1]
    def at(s, y): return [np.interp(y, s.y, s.v[:, i]) for i in range(3)]
    def Y(s, b): return np.interp(b, s.b, s.y)
    def B(s, y): return np.interp(y, s.y, s.b)
    def __call__(s, a, b, off=0.0):
        a, b = np.broadcast_arrays(A(a, float), A(b, float)); y = s.Y(b); w, zc, d = s.at(y); t = a / s.R0; c, q = np.cos(t), np.sin(t); e = 2 / s.E
        P = np.stack([w * np.sign(q) * np.abs(q) ** e, y, zc + d * np.sign(c) * np.abs(c) ** e], -1)
        return P + s.n(a, b) * np.broadcast_to(A(off, float), a.shape)[..., None] if np.any(off) else P
    def n(s, a, b, h=6e-4): a, b = np.broadcast_arrays(A(a, float), A(b, float)); return norm(np.cross(s(a + h, b) - s(a - h, b), s(a, np.minimum(b + h, s.top)) - s(a, np.maximum(b - h, 0))))
    def fx(s, x, y, back=False):
        """앞(뒤)에서 본 (x, y) → (a, b)"""
        x, y = A(x, float), A(y, float); t = np.arcsin(clamp(np.abs(x) / s.at(y)[0], 0, 1) ** (s.E / 2)); t = np.pi - t if back else t; return np.where(x < 0, -1, 1) * t * s.R0, s.B(y)
    def fz(s, z, y):
        """왼쪽에서 본 (z, y) → (a, b)"""
        y = A(y, float); _, zc, d = s.at(y); k = clamp((z - zc) / d, -1, 1); return np.arccos(np.sign(k) * np.abs(k) ** (s.E / 2)) * s.R0, s.B(y)
    def spot(s, ab, off=0.0): a, b = ab; return s(a, b, off), s.n(a, b)
egg = Egg()
TH = .0075                                                                    # 판의 두께. 겉면이 판의 바깥이다
COL_A, COL_B = A((0, .521, .166)), A((0, .637, -.055)); COL_N = norm(A((0, COL_A[2] - COL_B[2], -(COL_A[1] - COL_B[1])))); COL_C = (COL_A + COL_B) / 2        # 목둘레의 면
UP = [(-.215, .474), (-.1954, .4556), (-.106, .3634), (-.0446, .3215), (.0225, .2935), (.0895, .274), (.17, .2675)]         # 허리 틈의 위쪽 선 (z, y)
LOW = [(-.2175, .4555), (-.2038, .4388), (-.131, .3410), (-.045, .285), (.042, .2544), (.134, .2488), (.17, .2475)]          # 아래쪽 선
SEAM = [(.364, -.106), (.419, -.0725), (.470, -.055), (.517, -.068), (.576, -.102), (.66, -.150)]                              # 가슴판과 등판 사이 (y, z)
HOLE = (-.008, .472, .0690)                                                   # 어깨 구멍 (z, y, 반지름)
FRONTZ = [(.066, -.055), (.090, -.012), (.120, .016), (.185, .028), (.235, .0226), (.30, .02)]                                # 앞 아랫배 판의 옆 끝 (y, z)
REARZ = [(.066, -.066), (.100, -.150), (.157, -.2000), (.2405, -.1960), (.2907, -.1700), (.313, -.1360), (.345, -.1290), (.50, -.129)]      # 뒷판의 옆 끝
MID = .0009                                                                   # 좌우 판이 만나는 실금의 반너비
def archu(x): return .3850 - 2.85 * x * x
def archl(x): return .3677 - 3.06 * x * x
def below(p): return (p - COL_C) @ COL_N
def plate(fn, h=.0095, **o):
    """영역 하나를 판으로. fn(x, y, z, a): 모두 음수면 안쪽인 조건들"""
    def g(a, b): p = egg(a, b); return np.max(np.stack([np.broadcast_to(k, a.shape) for k in fn(p[:, 0], p[:, 1], p[:, 2], a)]), 0)
    return join([panel(lambda a, b: egg(a, b), C, th=TH, off=-TH, h=h, r=.0042, **o) for C in contour(g, -.012, math.pi * egg.R0 + .012, 0, egg.top)])
def torso():
    """앞판, 등판, 아랫배, 깃, 리벳"""
    ed = math.pi * egg.R0; o = {}
    hole = lambda z, y: HOLE[2] - np.hypot(z - HOLE[0], y - HOLE[1])
    col = lambda x, y, z: below(np.stack([x, y, z], 1)) + .012
    o['chest'] = plate(lambda x, y, z, a: [.0118 - x, soft1(SEAM, y) + .0036 - z, archu(x) - y, soft1(UP, z) - y, hole(z, y), col(x, y, z)])
    o['strut'] = plate(lambda x, y, z, a: [np.abs(x) - .0092, archu(x) + .004 - y, col(x, y, z), -z], lift=lambda a, b: np.full_like(a, -.0035))
    o['belly'] = plate(lambda x, y, z, a: [MID - a, y - archl(x), soft1(UP, z) - y, -.02 - z])
    o['abdf'] = plate(lambda x, y, z, a: [MID - a, y - soft1(LOW, z), soft1(FRONTZ, y) - z])
    o['backp'] = plate(lambda x, y, z, a: [a - ed + MID, z - soft1(SEAM, y) + .0036, soft1(UP, z) - y, hole(z, y), col(x, y, z)])
    o['abdb'] = plate(lambda x, y, z, a: [a - ed + MID, y - soft1(LOW, z), z - soft1(REARZ, y), .1155 - y])
    o['abdu'] = plate(lambda x, y, z, a: [a - ed + MID, y - .1125, z - soft1(FRONTZ, y) + .0035, .0675 - y])
    # 어깨 구멍의 테
    t = np.linspace(0, TAU, 72, endpoint=False); ab = egg.fz(HOLE[0] + np.cos(t) * .0722, HOLE[1] + np.sin(t) * .0722)
    o['lip'] = orient(strap(egg(*ab), egg.n(*ab), .0052, th=.0125, off=-.0080, e=4, n=12, closed=True))
    # 깃: 목둘레를 두른 띠. 앞 가운데에 사다리꼴 혀가 내려온다
    th = np.unique(np.r_[np.linspace(0, TAU, 100, endpoint=False), np.linspace(-.30, .30, 26) % TAU]); a = np.where(th > math.pi, th - TAU, th) * egg.R0
    def drop(q):
        """목둘레 면에서 q만큼 내려온 자리의 b"""
        lo, hi = np.zeros(len(a)), np.full(len(a), egg.top)
        for _ in range(34): m = (lo + hi) / 2; k = below(egg(a, m)) < -q; lo, hi = np.where(k, m, lo), np.where(k, hi, m)
        return (lo + hi) / 2
    x = np.abs(egg(a, drop(.02))[:, 0]); tg = clamp((.0375 - x) / .0135) * (np.abs(a) < .1); W = .0400 + .0230 * tg
    o['collar'] = shell(np.stack([egg(a, drop(W * k - .001), .0125 - .0040 * k + .0012 * math.sin(k * math.pi)) for k in np.linspace(1, 0, 9)]), th=.0100, closed_u=True)
    # 리벳과 나사
    D, L = [], []; fr, sd, bk = egg.fx, egg.fz, (lambda x, y: egg.fx(x, y, True))
    for q in [fr(.088, .442), fr(.0240, .444), fr(.0262, .4040), fr(.104, .3690), sd(.045, .3180), sd(-.064, .3925), sd(-.080, .3680), fr(.0165, .3535), fr(.095, .3165), fr(.084, .1507), sd(.0504, .2330), sd(.0480, .1510),
              bk(.114, .580), bk(.116, .531), bk(.0905, .4800), sd(-.0960, .514), sd(-.0985, .4210), sd(-.1165, .3930), sd(-.1563, .4360), bk(.020, .4320), bk(.092, .4130), bk(.122, .302), bk(.0200, .3316), bk(.0200, .2256), bk(.080, .1480), sd(-.146, .3320)]: D.append(dome(*egg.spot(q, -.0006)))
    for q in (fr(.084, .4844), fr(.0717, .3390), sd(-.195, .3785)): L.append(put(screw(.0072, .0042), *egg.spot(q, -.0006), .6))
    for i, (u, k) in enumerate([(.36, 1), (.80, 0), (1.22, 1), (1.62, 0), (2.02, 0), (2.45, 1), (2.90, 0)]):       # 깃을 따라
        a1 = u * egg.R0; b1 = egg.b[np.argmin(np.abs(below(egg(np.full(1200, a1), egg.b)) + .0215))]; p, n = egg.spot((a1, b1), .0098); (L if k else D).append(put(screw(.0066, .0036), p, n, i * .9) if k else dome(p, n, .0056, .0040))
    D.append(dome(*egg.spot(egg.fx(.0135, .4640), .0080), .0052, .0038)); o['rivet'] = join(D); o['slot'] = join(L); return o

def core():
    """판 속의 검은 뼈대: 갈비처럼 골이 졌다"""
    na = 156; a = np.linspace(-math.pi, math.pi, na, endpoint=False) * egg.R0; f = np.abs(((np.arange(na) / na * 26) % 1) - .5) * 2
    R = [egg(a, np.full(na, b), -.0175 - .0035 * smooth(.62, .92, f)) for b in np.linspace(.004, egg.top * .985, 70)]
    return weld(join([grid(np.stack(R), closed_u=True), fan(R[0], R[0].mean(0), flip=True), fan(R[-1], R[-1].mean(0))]))
def neck():
    """주름진 목과 놋쇠 목테"""
    t = np.linspace(0, 1, 66); P = COL_C + COL_N * (t * .112 - .034)[:, None]; k = np.abs(np.sin(t * math.pi * 6)) ** .55; r = lerp(.93, 1.0, k)
    X = np.broadcast_to(A((1., 0, 0)), P.shape); T = np.broadcast_to(COL_N, P.shape); Y = np.cross(T, X); o = dict(neck=sweep(P, .078 * r, .094 * r, n=60, fr=(T, X, Y), cap=(False, False)))
    q = lathe([(1.010, -.0085), (1.050, -.0080), (1.062, -.0055), (1.062, .0055), (1.050, .0080), (1.010, .0085)], 64); c = COL_C + COL_N * .0185; q.v = c + X[0] * (q.v[:, :1] * .078) + COL_N * q.v[:, 1:2] + Y[0] * (q.v[:, 2:3] * .094); q.n = None; q.uv = q.uv * .086; o['ring'] = orient(q); b, h = [], []
    for i in range(14): u = TAU * (i + .5) / 14; d = X[0] * math.sin(u) * .078 + Y[0] * math.cos(u) * .094; b.append(dome(c + d * 1.058, norm(X[0] * math.sin(u) / .078 + Y[0] * math.cos(u) / .094), .0034, .0024, 10))
    for s in (1, -1):
        for x0, x1, z in ((.030, .050, .098), (.041, .063, .086)): h.append(sweep(spline(A([(s * x1, .520, z + .024), (s * lerp(x1, x0, .5), .556, z + .006), (s * x0, .600, z - .010)]), 14), .0042, n=10))
    o['ringb'] = join(b); o['pipe'] = join(h); return o
def inner():
    """허리 틈의 톱니와 용수철"""
    o = [put(join([cog(.0215, .0165, 9, .008), zl([(.0088, 0), (.0088, .007), (.0070, .0082), (0, .0082)], 18)]), *egg.spot(egg.fz(.0158, .2700), -.0170), .2), put(cog(.0500, .0420, 20, .012), *egg.spot(egg.fz(-.1700, .3960), -.0215), .1)]
    a0, b0 = egg.fz(-.0930, .3170); a1, b1 = egg.fz(-.1230, .3700); t = np.linspace(0, 1, 150); ax = egg(lerp(a0, a1, t), lerp(b0, b1, t), -.0125); T, X, Y = frames(ax); u = t * TAU * 7
    o.append(sweep(ax + X * (np.cos(u) * .0085)[:, None] + Y * (np.sin(u) * .0085)[:, None], .0020, n=7)); return join(o)
KEY0, KEYD = A((0, .5370, -.1500)), norm(A((0, .747, -.665)))
def keybase(): return put(zl([(.0335, -.012), (.0335, .0035), (.0310, .0065), (.0250, .0070), (.0235, .0120), (.0215, .0145), (.0130, .0145)], 34), KEY0, KEYD)
def key():
    """나비꼴 손잡이가 달린 태엽 열쇠. 축은 KEYD"""
    t = np.linspace(0, TAU, 40, endpoint=False); c = .112; o = [zl([(.0120, -.012), (.0120, .052), (.0165, .0530), (.0178, .0560), (.0178, .0830), (.0165, .0860), (.0120, .0875)], 26)]
    def g(a, b): x = np.abs(a); return smin(np.hypot(x - .0540, b - c) - .0385, np.maximum(np.maximum(x - .0230 - .30 * np.maximum(b - .098, 0), b - c - .012), .0790 - b), .030)
    P = contour(g, -.11, .11, .06, .17, .002, .0035)[0]; f = panel(lambda a, b: np.stack([a, 0 * a, b], 1), P, th=.0068, h=.006, r=.0040, holes=[np.c_[s * .0540 + np.cos(t) * .0205, c + np.sin(t) * .0205] for s in (1, -1)]); o += [f, f.copy().xf(rot('z', math.pi))]
    for s in (1, -1): o.append(orient(strap(np.stack([s * .0540 + np.cos(t) * .0212, 0 * t, c + np.sin(t) * .0212], 1), np.stack([-np.cos(t), 0 * t, -np.sin(t)], 1), .0070, th=.0034, off=-.0012, e=4, n=10, closed=True)))
    return join(o).xf(np.stack([A((1., 0, 0)), np.cross(KEYD, (1, 0, 0)), KEYD], 1), KEY0)

# ───────────────────────── 머리 ─────────────────────────
# 앞뒤 z, 위, 아래, 반너비, 가장 넓은 높이, 위쪽 둥글기
HEAD = [(-.0445, .688, .678, .012, .683, 2.2), (-.0400, .710, .664, .050, .682, 2.2), (-.026, .744, .654, .088, .680, 2.25), (.000, .794, .641, .1175, .677, 2.3), (.030, .833, .620, .1365, .673, 2.3), (.060, .852, .600, .1435, .670, 2.3), (.090, .859, .584, .1455, .667, 2.3), (.130, .857, .567, .1420, .661, 2.2),
        (.171, .841, .5565, .1290, .654, 2.0), (.200, .822, .5545, .1130, .649, 1.88), (.230, .799, .556, .0955, .645, 1.80), (.250, .782, .559, .0855, .642, 1.80), (.270, .757, .563, .0785, .640, 1.85), (.290, .724, .5685, .0725, .638, 1.98), (.305, .705, .575, .0665, .637, 2.1), (.320, .692, .583, .0580, .636, 2.2), (.334, .682, .592, .0470, .637, 2.2),
        (.345, .670, .605, .0330, .639, 2.2), (.352, .656, .622, .0170, .641, 2.2)]
class Skull:
    def __init__(s, n=500): K = A(HEAD); s.z = np.linspace(K[0, 0], K[-1, 0], n); s.V = curve1(HEAD, s.z)
    def F(s, p):
        q = clamp(p[:, 2], s.z[0], s.z[-1]); t, b, w, yw, eu = (np.interp(q, s.z, s.V[:, i]) for i in range(5)); y = p[:, 1] - yw; up = y > 0; h = np.where(up, t - yw, yw - b); e = np.where(up, eu, 2.75)
        return (((np.abs(p[:, 0]) / w) ** e + (np.abs(y) / np.maximum(h, 1e-3)) ** e) ** (1 / e) - 1) * np.minimum(w, h) + np.abs(p[:, 2] - q)
    def d(s, p, e=4e-4): f = s.F(p); g = np.stack([s.F(p + np.eye(3)[i] * e) - f for i in range(3)], 1) / e; return f / np.maximum(np.linalg.norm(g, axis=1), .25)
skull = Skull()
EYE, EYE_N, EYE_R = A((.0800, .7215, .1990)), norm(A((.640, .10, .76))), .0380
MOUTH = [(0, .5868, .342), (.012, .5835, .336), (.025, .5828, .322), (.042, .5866, .290), (.056, .5960, .255), (.0660, .6050, .225), (.0700, .6110, .214)]
def m1(p): q = p.copy(); q[:, 0] = np.abs(q[:, 0]); return q
def eyeax(q): e = q - EYE; u = e @ EYE_N; return e, u, np.linalg.norm(e - u[:, None] * EYE_N, axis=1)
def base_sdf(p):
    """눈구멍과 입을 파기 전의 두상"""
    q = m1(p); f = skull.d(p); f = smin(f, sd_ell(q, (.0330, .6120, .2900), (.0400, .0340, .0420)), .014)                                  # 수염이 난 볼록한 볼
    f = smax(f, -sd_cap(q, EYE + A((.004, 0, .004)), EYE + A((-.012, -.006, .120)), .0300, .0200), .045)                                       # 눈앞의 오목한 골
    e, u, r = eyeax(q); return smin(f, np.hypot(r - .0440, u + .0085) - .0085 - .0022 * clamp(e[:, 1] / .04, -1, 1), .020)                 # 눈을 두른 두툼한 둔덕
def snapto(P, f, k=6):
    P = A(P, float).copy()
    for _ in range(k): P -= f(P)[:, None] * grad(f, P) * .9
    return P
def linedist(p, P):
    """꺾은선까지의 거리"""
    a, b = P[:-1], P[1:]; ab = b - a; t = clamp(((p[:, None] - a[None]) * ab[None]).sum(2) / (ab * ab).sum(1)[None]); return np.min(np.linalg.norm(p[:, None] - a[None] - ab[None] * t[..., None], axis=2), 1)
_mouth = None
def mouthline():
    global _mouth
    if _mouth is None: _mouth = snapto(spline(A(MOUTH), 60), base_sdf)
    return _mouth
def mouthr(q): return .0014 + .0028 * smooth(.0700, .0560, q[:, 0])                # 입 홈의 굵기: 입꼬리로 갈수록 얕다
def head_sdf(p):
    q = m1(p); f = base_sdf(p); _, u, r = eyeax(q); f = smax(f, -np.maximum(r - EYE_R - .0020, -u - .030), .0050)                           # 눈구멍
    n = (np.abs(q[:, 2] - .28) < .09) & (np.abs(q[:, 1] - .60) < .05) & (q[:, 0] < .09)
    if n.any(): d = linedist(q[n], mouthline()[::3]); f[n] = smax(f[n], mouthr(q[n]) - d, .0055)          # 입
    return f
def eyes():
    """눈: 튀어나온 유리알과 검은 테"""
    g = put(zl([(math.sin(a) * EYE_R, math.cos(a) * EYE_R * .96) for a in np.linspace(math.pi * .62, 0, 24)], 44), EYE + EYE_N * .0010, EYE_N); B = basis(EYE_N); q = ringat(EYE + EYE_N * .0010, B[:, 0], B[:, 1], .0400)
    return dict(eye=g, rim=orient(strap(q, np.broadcast_to(EYE_N, q.shape), .0040, th=.0100, off=-.0060, e=3, n=12, closed=True)))
EYE_C = EYE + EYE_N * .0010; EYE_X = norm(np.cross((0, 1, 0), EYE_N)); EYE_U = np.cross(EYE_N, EYE_X)                              # 눈알의 가운데와 가로축, 위
def lids():
    """구리 눈꺼풀: 눈알 뒤에 숨은 반구 둘. 눈의 가로축으로 돌리면 앞으로 나와 눈을 덮는다"""
    o = []; th = np.linspace(.04, math.pi - .04, 15); ct, sn = np.cos(th)[None, :, None], np.sin(th)[None, :, None]
    for R, s in ((.0397, 1), (.0389, -1)): ph = np.radians(np.linspace(90, 264, 13))[:, None, None] * s; G = EYE_C + R * (EYE_X * ct + sn * (EYE_N * np.cos(ph) + EYE_U * np.sin(ph))); n = grid_normals(G)[2, 7]; o.append(orient(shell(G, th=.0009, side=1 if n @ (G[2, 7] - EYE_C) < 0 else -1)))
    return dict(lid=o[0], low=o[1])
def ray(o, d, f, b=.25, n=80):
    """밖에서 안으로 쏘아 겉면에 닿는 자리와 바깥 방향"""
    o, d = A(o, float), norm(A(d, float)); t = np.linspace(0, b, n); v = f(o + d * t[:, None]); assert (v < 0).any(), ('빗나감', o, d); i = int(np.argmax(v < 0)); lo, hi = t[max(i - 1, 0)], t[i]
    for _ in range(26):
        m = (lo + hi) / 2
        if f((o + d * m)[None])[0] < 0: hi = m
        else: lo = m
    p = o + d * hi; return p, grad(f, p[None])[0]
CREST = [(0, .0420), (.0275, .0440), (.060, .0530), (.12, .0600), (.20, .0635), (.34, .0635)]                     # 정수리 판의 반너비 (앞 끝에서 잰 길이, 너비)
def crest():
    """이마에서 뒤통수로 넘어가는 판"""
    z = np.linspace(.2570, -.0290, 120); M = np.stack([0 * z, np.interp(z, skull.z, skull.V[:, 0]), z], 1); T, L = norm(np.gradient(M, axis=0)), np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=1))]; N = np.stack([0 * z, -T[:, 2], T[:, 1]], 1); X = A((1., 0, 0))
    def fn(a, b):
        n = norm(np.stack([np.interp(b, L, N[:, i]) for i in range(3)], 1)); p = np.stack([np.interp(b, L, M[:, i]) for i in range(3)], 1) + X * a[:, None] + n * .004; n = norm(n + X * (a * 5.5)[:, None])
        for _ in range(7): p = p - n * (base_sdf(p) / np.maximum((grad(base_sdf, p) * n).sum(1), .3))[:, None]
        return p
    W = lambda b: poly1(CREST, b); v = np.linspace(.0275, L[-1] - .030, 20); P = rounded([(0, .0015)] + [(W(b), b) for b in v] + [(-W(b), b) for b in v[::-1]], .004, .005); D = []
    for b in (.040, .078, .116, .220, .255, .290): q = fn(A([W(b) - .0110, .0110 - W(b)]), A([b, b])); D += [dome(p + n * .0056, n, .0056, .0040) for p, n in zip(q, grad(base_sdf, q))]
    return dict(crest=panel(fn, P, th=.0062, h=.0085, r=.0036), crestb=join(D))
def spike(p, n, d, L, w):
    """짧은 털 한 가닥"""
    t = np.linspace(0, 1, 9); P = p - n * .004 + d * (t * L)[:, None] + n * (np.sin(t * math.pi * .55) * L * .16)[:, None]; T = norm(np.gradient(P, axis=0)); X = norm(np.cross(T, n)); k = np.maximum(1 - t ** 1.6, .02); return sweep(P, w * k, w * .42 * k, n=8, fr=(T, X, np.cross(T, X)), cap=(False, False))
def headbits():
    """코, 이, 볼 원판, 수염, 리벳, 털"""
    o = {}; o['nose'] = sdf_mesh(lambda p: smax(sd_ell(p, (0, .6385, .3480), (.0290, .0215, .0230)), .0068 - np.hypot(np.hypot(np.abs(p[:, 0]) - .0165, (p[:, 1] - .6320) * 1.2), (p[:, 2] - .3680) * .7), .003), (-.036, .606, .318), (.036, .668, .380), .0019, relax=2); T = []
    for s in (1, -1): T.append(slab(rounded([(-.0074, -.0135), (.0074, -.0135), (.0080, .0140), (-.0080, .0140)], .0040, .002), .0068, r=.0026, n=3).xf(rot('x', .30) @ rot('y', s * .16), (s * .0082, .5722, .3245)))
    o['tooth'] = join(T)
    # 볼 원판
    p, n = ray((.30, .6500, .0757), (-1, 0, 0), base_sdf); n = norm(n * A((1, .35, .5))); R = .0425; B = basis(n)
    D = [put(zl([(R, -.012), (R, .0085), (R - .0020, .0110), (R - .0075, .0118), (R - .0085, .0100), (.0225, .0104), (.0220, .0128), (.0205, .0138), (.0185, .0136), (.0178, .0112), (0, .0112)], 44), p, n), put(screw(.0165, .0070), p + n * .0108, n, .85)]
    D += [dome(p + n * .0100 + (B[:, 0] * math.cos(u) + B[:, 1] * math.sin(u)) * .0282, n, .0033, .0027, 10) for u in np.arange(8) * TAU / 8 + .2]; o['cheek'] = join(D); W, V, H = [], [], []
    for r, m, t in (((.0545, .6490, .285), (.150, .6860, .272), (.229, .6640, .165)), ((.0590, .6350, .283), (.165, .6420, .268), (.2513, .5950, .160)), ((.0560, .6200, .285), (.150, .6150, .275), (.2142, .5350, .200))):       # 수염
        q, _ = ray(A(r) + A((.05, 0, .06)), (-.05, 0, -.06), base_sdf); q = q - A((.003, 0, .003)); u = np.linspace(0, 1, 26)[:, None]; W.append(sweep((1 - u) ** 2 * q + 2 * u * (1 - u) * A(m) + u * u * A(t), lerp(.00180, .00035, u[:, 0] ** 1.2), n=6))
    for z, y in ((.1066, .8230), (.1200, .7850), (.0640, .7300), (.0400, .6980), (.1200, .6900)): p, n = ray((.30, y, z), (-1, 0, 0), base_sdf); V.append(dome(p - n * .0004, n, .0058, .0042))
    for x, y in ((.0342, .6950), (.0560, .6780)): p, n = ray((x, y, .50), (0, 0, -1), base_sdf, .4, 120); V.append(dome(p - n * .0004, n, .0052, .0038))
    R_ = np.random.RandomState(7)                                               # 정수리의 털
    for x, z, L, lean in ((-.030, .072, .020, -.5), (-.019, .080, .030, -.45), (-.008, .070, .026, -.15), (.002, .084, .040, .05), (.011, .070, .030, .25), (.021, .080, .034, .42), (.031, .070, .022, .6), (-.013, .052, .024, -.3), (.014, .050, .026, .3)): p, n = ray((x, .95, z), (0, -1, 0), base_sdf); H.append(spike(p, n, norm(A((lean, .62, -.75 + R_.uniform(-.1, .1)))), L * 1.1, .0135))
    o['whisk'], o['headb'], o['fur'] = join(W), join(V), join(H); return o

# ───────────────────────── 귀 ─────────────────────────
EB, EBN = A((.1080, .7780, .0420)), norm(A((.80, .50, -.02)))                                     # 귀뿌리와 그 방향
EC, EN = A((.1760, .8415, -.0220)), norm(A((.760, .04, .650))); ED = norm(np.cross((0, 1, 0), EN)); EU = np.cross(EN, ED)        # 귓바퀴의 가운데, 여는 쪽, 바깥뒤 방향, 위
NOTCH = {1: [(.16, .10, .016), (.02, .07, .010)], -1: [(-.42, .12, .021), (-.60, .05, .010)]}                                    # 귓바퀴의 패임: 각, 너비, 깊이
def ear(s=1, nu=132):
    ph = np.unique(np.r_[np.linspace(-math.pi, math.pi, nu, endpoint=False), np.concatenate([np.linspace(c - w * 1.2, c + w * 1.2, 13) for c, w, _ in NOTCH[s]])]); c, q = np.cos(ph), np.sin(ph)
    k = 1 + .035 * np.cos(ph * 2 - .5) + .020 * np.sin(ph * 3); cut = np.max([clamp(1 - np.abs(ph - a) / w) ** .8 * d for a, w, d in NOTCH[s]], 0)
    rad = ED * c[:, None] + EU * q[:, None]; Pr = EC + ED * (c * .1190 * k)[:, None] + EU * (q * .1080 * k)[:, None] + A((.004, -.012, .040)) * np.exp(-(np.angle(np.exp(1j * (ph + 2.62))) / .62) ** 2)[:, None]
    E1 = norm(ED - EBN * (ED @ EBN)); E2 = np.cross(EBN, E1); E2 = E2 if E2 @ EU > 0 else -E2; Pb = EB + (E1 * c[:, None] + E2 * q[:, None]) * .0430
    L = np.linalg.norm(Pr - Pb, axis=1)[:, None]; far = (c * .5 + .5)[:, None]; C1 = Pb + EBN * (.30 * L + .006); C2 = Pr - EN * lerp(.020, .060, far) - rad * L * .22
    R = [(1 - t) ** 3 * Pb + 3 * t * (1 - t) ** 2 * C1 + 3 * t * t * (1 - t) * C2 + t ** 3 * Pr for t in np.linspace(0, 1, 20)]; R = [P - rad * (cut * float(smooth(.72, 1, t)))[:, None] for P, t in zip(R, np.linspace(0, 1, 20))]; Pr = R[-1]
    # 앞가장자리는 안으로 말린다
    rc = .0060 + .0125 * np.exp(-(np.angle(np.exp(1j * (ph - 2.75))) / .95) ** 2)
    for a in np.linspace(0, math.pi * .86, 8)[1:]: R.append(Pr - rad * (rc * (1 - math.cos(a)))[:, None] + EN * (rc * math.sin(a))[:, None])
    G = np.stack(R); j = int(np.argmin(np.abs(ph))); back = grid_normals(G, True)[10, j] @ EN < 0; m = orient(shell(G, th=.0056, closed_u=True, side=-1 if back else 1)); return m if s > 0 else m.mirror()
def earring():
    """귀뿌리를 감싼 검은 고무테와 귓구멍 속"""
    B = basis(EBN); o = [sweep(ringat(EB + EBN * h, B[:, 0], B[:, 1], r, 52), w, n=12, closed=True) for h, r, w in ((-.0060, .0520, .0070), (.0065, .0490, .0060))]
    o.append(put(zl([(.0424 * math.sin(a), .0424 * math.cos(a)) for a in np.linspace(math.pi * .80, 0, 22)], 40), EB, EBN)); return join([orient(m) for m in o])      # 귀를 받치는 구슬 관절

# ───────────────────────── 팔 ─────────────────────────
SH, EL, WR = A((.1370, .4740, -.0080)), A((.1580, .3560, .0040)), A((.1140, .3060, .1040)); SHN = norm(A((1, .06, .10)))
def tube(a, b, ra, rb, th=.006, n=36, m=12, bulge=.0, up=(0, 0, 1), lip=.0022, sq=2.3):
    """속이 빈 원통 갑옷. ra, rb: (옆, 앞뒤) 반지름. 양 끝에 도드라진 테"""
    a, b = A(a, float), A(b, float); T = norm(b - a); X = norm(np.cross(up, T)); Y = np.cross(T, X); s = ellipse(n, sq); R = []
    for t in np.r_[0, .04, .08, np.linspace(.13, .87, m), .92, .96, 1]: e = lip * max(float(smooth(.11, .05, t)), float(smooth(.89, .95, t))); r = lerp(A(ra), A(rb), t) * (1 + bulge * math.sin(t * math.pi)) + e; R.append(a + (b - a) * t + X * (s[:, :1] * r[0]) + Y * (s[:, 1:] * r[1]))
    return shell(np.stack(R), th=th, closed_u=True)
def shoulder():
    r = .0525; t = np.linspace(-HALF, HALF, 60); k = np.sin(t); q = r * (1 - .045 * (smooth(.40, .44, k) - smooth(.48, .52, k))); g = zl([(.0290, .0410), (.0290, .0520), (.0270, .0545), (.0230, .0548), (.0220, .0520), (0, .0520)], 34)
    return join([put(join([zl(list(zip(np.maximum(q * np.cos(t), 0), q * k)), 44), g]), SH, SHN), put(screw(.0205, .0085), SH + SHN * .0512, SHN, .72)])
def gasket(): return orient(put(zl([(.050, -.050), (.0655, -.030), (.0670, -.020), (.0640, -.012), (.0560, -.010), (.0520, -.020)], 44), SH, (1, .06, .06)))
def arm():
    o = {}; d, f = norm(EL - A((.1480, .4600, -.0070))), norm(WR - EL); a, e = A((.1480, .4440, -.0055)), EL - d * .0170; L = np.linalg.norm(WR - EL); o['uparm'] = tube(a, e, (.0300, .0370), (.0290, .0345), bulge=.04)
    o['elbow'] = ribs(spline([EL - d * .034, EL - d * .012, EL + f * .010, EL + f * .026], 34), .0215, 5, up=(1, 0, 0)); n = norm(A((1., .05, .15))); c = EL + n * .0235; R = .0255
    o['elbowd'] = join([put(zl([(R, -.022), (R, .0060), (R - .0018, .0082), (R - .0060, .0088), (R - .0072, .0070), (.0125, .0072), (.0122, .0050), (0, .0050)], 34), c, n), put(screw(.0112, .0062), c + n * .0048, n, 1.25)])
    # 아래팔: 팔꿈치 쪽은 둥글게 막힌다
    s = np.linspace(0, 1, 26); ax = EL + f * (lerp(-.0230, L - .0060, s))[:, None]; r = np.interp(s, [0, .03, .08, .16, .30, .60, .88, .92, 1], [.012, .0215, .0290, .0335, .0350, .0315, .0272, .0300, .0298]); T = np.broadcast_to(f, ax.shape); X = np.broadcast_to(norm(np.cross((0, 1, 0), f)), ax.shape); Y = np.cross(T, X); q = ellipse(34, 2.25)
    g = sweep(ax, r * .92, r, sec=q, fr=(T, X, Y), cap=(True, False)); c1 = ax[-1]; E = c1 + X[-1] * (q[:, :1] * r[-1] * .92) + Y[-1] * (q[:, 1:] * r[-1]); o['forearm'] = weld(join([g, grid(np.stack([E, c1 + (E - c1) * .97 + f * .0022, c1 + (E - c1) * .84 + f * .0020, c1 + (E - c1) * .80 - f * .010]), closed_u=True)]))
    o['wrist'] = sweep(np.stack([WR + f * x for x in (-.018, -.008, 0, .008, .016)]), [.0200, .0225, .0205, .0225, .0190], n=26); b = []
    for t in (.30, .70): n = norm(A((.72, .0, .69))); b.append(dome(lerp(a, e, t) + n * .0352, n, .0036, .0028, 10))
    for t, k in ((.36, .0320), (.74, .0285)): n = A((.80, .60, .0)); n = norm(n - f * (n @ f)); b.append(dome(EL + f * (L * t) + n * k, n, .0036, .0028, 10))
    o['armb'] = join(b); return o
KN = [(.0800, .2830, .1420), (.0960, .2760, .1500), (.1120, .2660, .1500), (.1270, .2560, .1440)]
TIP = [(.0670, .2440, .1520), (.0720, .2230, .1690), (.0870, .2120, .1690), (.1060, .2110, .1620)]
def digit(k, t, r, n=16):
    """마디 둘과 발톱"""
    k, t = A(k, float), A(t, float); d = t - k; L = np.linalg.norm(d); u = A((0, .35, 1.)); u = norm(u - norm(d) * (u @ norm(d))); P = spline([k - d * .10, k + d * .26 + u * L * .10, k + d * .60 + u * L * .10, t], 40); o = []
    for a, b, r0, r1 in ((0, 13, .96, 1.0), (12, 24, .94, .88)): q = P[a:b]; w = np.linspace(0, 1, len(q)); o.append(sweep(q, r * lerp(r0, r1, w) * (1 + .10 * np.exp(-((w - .10) / .10) ** 2) + .08 * np.exp(-((w - .92) / .08) ** 2)), n=n, bulge=.35))
    q = P[22:]; w = np.maximum(1 - np.linspace(0, 1, len(q)) ** 1.5, .03); return join(o), sweep(q, r * .86 * w, r * .80 * w, n=n, cap=(True, False))
def hand():
    f = norm(WR - EL); a, b = WR + f * .010, A(KN).mean(0); d = norm(b - a); X = A((.95, -.42, -.10)); P = spline([a - d * .004, lerp(a, b, .35), lerp(a, b, .75), b + d * .004], 20); s = np.linspace(0, 1, 20); T = norm(np.gradient(P, axis=0)); X = norm(X - T * (T @ X)[:, None])
    m = [sweep(P, np.interp(s, [0, .2, .6, .9, 1], [.0165, .0215, .0285, .0300, .0270]), np.interp(s, [0, .3, .7, 1], [.0165, .0185, .0165, .0120]), sec=ellipse(30, 2.6), fr=(T, X, np.cross(T, X)))]; c = []
    for i, (k, t) in enumerate(zip(KN, TIP)): u, v = digit(k, t, .0082 if i == 0 else .0098); m.append(u); c.append(v)
    return dict(hand=join(m), claw=join(c))

# ───────────────────────── 다리 ─────────────────────────
HC, HR = A((.1560, .1900, -.0880)), A((.0570, .1200, .1090))                                  # 넓적다리의 가운데와 반지름
KNEE, ANK, YAW = A((.1640, .1270, -.0090)), A((.1300, .0500, -.1080)), .36
FK = A((math.sin(YAW), 0, math.cos(YAW))); FX = A((FK[2], 0, -FK[0])); CUFF = norm(A((.05, -.62, .78))); CUF0 = HC + A((.004, -.036, .040))
def haunch_sdf(p):
    e = sd_ell(p, HC, HR); t = (p - CUF0) @ CUFF; r = np.linalg.norm(p - CUF0 - t[:, None] * CUFF, axis=1); f = smin(e, np.maximum(r - .0430, np.maximum(t - .0480, -t)), .045)
    return smax(smax(f, t - .0480, .005), -np.maximum(r - .0340, .010 - t), .004)
def haunch():
    X = A((1., 0, 0)); o = dict(haunch=sdf_mesh(haunch_sdf, (.08, .055, -.215), (.235, .325, .060), .0036, relax=3)); o['kneed'] = join([sweep(np.stack([KNEE - X * .0245, KNEE + X * .0245]), .0270, n=36, bulge=.22)] + [sweep(np.stack([KNEE + X * (x - .0035), KNEE + X * (x + .0035)]), .0288, n=36, bulge=.2) for x in (-.015, .015)])
    # 바깥에 덧댄 판: 도면의 둥근 이음선
    f = haunch_sdf
    def fn(a, b):
        p = np.stack([np.zeros(len(a)), b + .1840, a - .1060], 1); p[:, 0] = HC[0] + .004 + HR[0] * np.sqrt(np.maximum(1 - ((p[:, 1] - HC[1]) / HR[1]) ** 2 - ((p[:, 2] - HC[2]) / HR[2]) ** 2, .0004))
        for _ in range(6): p[:, 0] -= f(p) / np.maximum(grad(f, p)[:, 0], .30)
        return p
    P = spline(np.c_[A([(.0690, -.0660), (.0790, -.0300), (.0760, .012), (.0540, .058), (.0180, .0880), (-.0220, .0905), (-.0560, .0660), (-.0740, .0180), (-.0720, -.0360), (-.0480, -.0780), (.0000, -.0960), (.0500, -.0960)]), np.zeros(12)], 110, closed=True)[:, :2]
    o['cover'] = panel(fn, P, th=.0060, off=-.0004, h=.0095, r=.0038, flip=True); b = []
    for q in ((.0660, .0100), (.0350, .0600), (-.0140, .0760), (-.0620, .0440), (.0640, -.0480), (-.0380, -.0700)): p = fn(A([q[0]]), A([q[1]])); n = grad(f, p)[0]; b.append(dome(p[0] + n * .0054, n, .0060, .0044))
    o['legb'] = join(b); p = fn(A([-.0170]), A([.0050])); n = norm(grad(f, p)[0] * A((1, .5, .5))); p = p[0]
    o['hgear'] = join([put(cog(.0510, .0405, 8, .0120), p + n * .0100, n, .20), put(zl([(.0280, .0), (.0280, .0060), (.0262, .0080), (.0225, .0080), (.0215, .0060), (0, .0060)], 34), p + n * .0155, n), put(screw(.0195, .0085), p + n * .0205, n, .75)]); return o
def shin():
    d = norm(ANK - KNEE); m = []; o = dict(shin=tube(KNEE + d * .0110, ANK - d * .0180, (.0300, .0310), (.0185, .0200), th=.0055, bulge=.03, lip=.0030), ankle=ribs(spline([ANK - d * .032, ANK - d * .010, ANK + A((0, -.012, .004))], 20), .0170, 3, n=24))
    for s in (1, -1): m.append(put(zl([(.0185, -.016), (.0185, .0050), (.0168, .0070), (.0125, .0072), (.0115, .0052), (.0085, .0052), (.0080, .0074), (0, .0076)], 28), ANK + FX * s * .0170, FX * s))
    n = norm(A((-1, 0, .12))); m.append(put(zl([(.0270, -.010), (.0270, .0050), (.0250, .0072), (.0190, .0076), (.0178, .0056), (.0140, .0056), (.0132, .0078), (0, .0080)], 32), KNEE + n * .0320, n)); o['legd'] = join(m); return o
AG = A((ANK[0], 0, ANK[2]))
def foot():
    def sd(p):
        q = p - AG; f, l, y = q @ FK, q @ FX, p[:, 1]; w = np.interp(f, [-.03, 0, .06, .12, .15], [.0190, .0215, .0270, .0380, .0400]); h = np.interp(f, [-.03, -.018, 0, .03, .08, .13, .15], [.022, .040, .048, .043, .034, .026, .023])
        yc = np.minimum(h * .42, .015); hh = np.where(y > yc, h - yc, yc); g = (((np.abs(l) / w) ** 2.3 + (np.abs(y - yc) / hh) ** 2.3) ** (1 / 2.3) - 1) * np.minimum(w, hh); return smax(smax(smax(g, -f - .0270, .030), f - .1360, .010), .0012 - y, .006)
    o = dict(foot=sdf_mesh(sd, (.06, -.004, -.16), (.25, .062, .06), .0032, relax=3)); T, C = [], []; H = A((0, 1., 0))
    for l, an, L in ((-.0270, -.20, .050), (.0010, .02, .060), (.0290, .25, .050)):
        d = FK * math.cos(an) + FX * math.sin(an); k = AG + FK * .1160 + FX * l + H * .0150; P = spline([k, k + d * L * .45 + H * .0085, k + d * L * .95 - H * .0010], 18); r = .0142 * (1 - .10 * (w := np.linspace(0, 1, 18)) + .10 * np.exp(-((w - .45) / .25) ** 2)); T.append(sweep(P, r, r * .92, n=20, bulge=.5))
        c = P[-3]; Q = spline([c + H * .001, c + d * .017 + H * .0035, c + d * .034 - H * .0085], 16); w = np.maximum(1 - np.linspace(0, 1, 16) ** 1.55, .03); C.append(sweep(Q, .0108 * w, .0104 * w, n=16, cap=(True, False)))
    o['toes'] = join(T); o['toec'] = join(C); return o

# ───────────────────────── 꼬리 ─────────────────────────
TAIL = [(0, .1280, -.2050), (0, .1130, -.2360), (.010, .0890, -.2760), (.038, .0800, -.3180), (.076, .1050, -.3550), (.108, .1620, -.3780), (.126, .2330, -.3820), (.130, .3060, -.3680), (.126, .3760, -.3520), (.124, .4420, -.3430), (.134, .5000, -.3570), (.156, .5440, -.3880)]
def tail(n=17, sub=10):
    """마디마다 양 끝이 살짝 조여든 관"""
    P = spline(A(TAIL), n * sub + 1); s = np.linspace(0, 1, len(P)); R = np.interp(s, [0, .06, .2, .5, .8, .95, 1], [.0350, .0345, .0300, .0205, .0118, .0062, .0018]); k = (s * n) % 1; T = frames(P, (1, 0, 0)); return sweep(P, R * np.where((k < 1e-6) | (k > 1 - 1e-6), .91, 1 + .012 * np.cos(k * TAU)), n=22, fr=T, cap=(False, True))
def socket():
    d = norm(A(TAIL[1]) - A(TAIL[0])); c = A((0, .1220, -.2170)); return dict(sockc=put(zl([(.0560, -.010), (.0565, .0040), (.0540, .0075), (.0470, .0085), (.0440, .0060), (.0430, -.004)], 44), c, d), sockd=ribs(np.stack([c + d * x for x in np.linspace(-.02, .026, 24)]), np.linspace(.0430, .0385, 24), 3, n=36))

# ───────────────────────── 빨간 목도리 ─────────────────────────
def scarf():
    """목에 두른 세모 천과 앞의 매듭"""
    na = 150; th = np.linspace(-math.pi, math.pi, na, endpoint=False); f = np.cos(th) * .5 + .5; a = th * egg.R0; B = np.linspace(0, egg.top, 500); Q = below(egg(np.repeat(a, 500), np.tile(B, na))).reshape(na, 500)
    drop = lambda q: A([np.interp(-q[i], Q[i], B) for i in range(na)]); qt = -.026 + .010 * (1 - f) + .004 * np.sin(th * 3 + 1); ql = lerp(.052, .074, smooth(.55, 1.0, f)) + .005 * np.sin(th * 5 + .4) + .004 * np.sin(th * 9 + 2); G = []
    for x in np.linspace(1, 0, 22):
        q = lerp(qt, ql, x); up = np.maximum(-.004 - q, 0); m = math.sin(math.pi * x); fo = .0042 * np.sin(x * 15 + th * 1.4 + .8 * np.sin(th * 2)) * m + .0026 * np.sin(x * 27 - th * 2.3) * m
        p = egg(a, drop(np.maximum(q, -.004)), .0135 + .0125 * max(m, 0) ** .8 + .0040 * (1 - x) + fo) + COL_N * up[:, None]; c = COL_C + COL_N * ((p - COL_C) @ COL_N)[:, None]; G.append(c + (p - c) * (1 - 1.6 * up)[:, None])
    K = A((0, .4800, .2010)); T = []; knot = sdf_mesh(lambda p: sd_ell(p, K, (.0205, .0225, .0170)) + .0016 * np.sin(p[:, 0] * 330 + p[:, 1] * 60) * smooth(.0, .012, np.abs(p[:, 1] - K[1]) + .006), K - .032, K + .032, .0024, relax=2)
    for s, L, ex, sd in ((1, .128, .054, 1), (-1, .118, -.060, 2)):
        m = 30; t = np.linspace(0, 1, m); C = spline([K + A((s * .006, -.012, -.002)), K + A((ex * .40, -L * .34, .010)), K + A((ex * .82, -L * .70, .004)), K + A((ex, -L, -.010))], m); W = np.interp(t, [0, .10, .45, .72, 1], [.0085, .0140, .0275, .0240, .0010]); u = np.linspace(-1, 1, 15)[None]
        D = norm(np.gradient(C, axis=0)); X = norm(np.cross((0, 0, 1.), D)); X = np.where(X[:, :1] < 0, -X, X); N = np.cross(D, X); N = np.where(N[:, 2:3] < 0, -N, N); z = (.0050 * np.sin(u * 3.4 + t[:, None] * 5 + sd) + .0060 * np.cos(u * 2.0) * smooth(0, .3, t)[:, None]) * smooth(0, .15, t)[:, None]
        T.append(shell(C[:, None] + X[:, None] * (u * W[:, None])[..., None] + N[:, None] * z[..., None], th=.0050))
    return dict(sband=shell(np.stack(G), th=.0058, closed_u=True), sknot=knot, stail=T)
