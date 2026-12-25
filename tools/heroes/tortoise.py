"""금고 거북: 무쇠 등딱지가 둥근 금고인 거북. 앞에 숫자판, 옆에 경첩, 뒤에 열쇠 구멍이 달렸다.
치수는 설정화(tortoise_turn.png)에서 쟀다: 1단위 = 310화소, 발바닥이 y=0, 머리가 +Z. 그림은 눈높이 1에서 9.5 떨어져 본 것이라 lens로 원근을 되돌린다.
숫자판과 머리·턱, 다리 넷과 발, 꼬리는 따로 움직인다 (NODES). 그림마다 경첩의 앞뒤가 달라, 정면과 비스듬한 그림대로 양옆 모두 앞에 달았다"""
import os
from kit import *
from machine import *
from atlas import Part
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', 'tortoise_turn.png')
HEIGHT, UP, EYE, FAR = 2.19, 310.0, 1.0, 9.5
I3 = np.eye(3); X1, Y1 = A((1.0, 0, 0)), A((0, 1.0, 0))
def lens(p, sh):
    """도면의 원근: 앞으로 나온 만큼 눈높이와 가운데에서 멀어진다"""
    r = A((math.cos(sh.yaw), 0, -math.sin(sh.yaw))); k = 1 / (1 - (p @ sh.dir) / FAR) - 1; q = p + np.outer((p @ r) * k, r); q[:, 1] += (p[:, 1] - EYE) * k; return q

# ───────────────────────── 등딱지 ─────────────────────────
ZC, EP = -.04, 2.12                          # 꼭대기의 앞뒤 자리, 위에서 본 모양의 네모진 정도
DK = A([(1.915, 0, 0, 0), (1.912, .055, .060, .060), (1.905, .095, .105, .100), (1.885, .168, .190, .200), (1.85, .258, .290, .290), (1.80, .352, .385, .388), (1.75, .426, .455, .460), (1.70, .487, .515, .515), (1.60, .576, .600, .598), (1.50, .637, .660, .655),
        (1.40, .682, .705, .700), (1.30, .714, .738, .734), (1.20, .739, .765, .760), (1.10, .759, .785, .782), (1.00, .775, .800, .800), (.90, .786, .812, .815), (.80, .795, .820, .824), (.65, .804, .828, .832), (.40, .812, .832, .836)])      # (높이, 옆, 앞, 뒤)
_s = np.r_[0, np.cumsum(np.hypot(np.diff(DK[:, 1]), np.diff(DK[:, 0])))]; PF = curve1(np.c_[_s, DK], np.linspace(0, _s[-1], 700))
def ext(y): y = A(y, float); return [np.interp(-y, -PF[:, 0], PF[:, k]) for k in (1, 2, 3)]
def dome(f, y, o=0.0):
    """f: 앞(+Z)에서 왼쪽(+X)으로 돌아간 각, y: 높이, o: 겉면에서 띄움"""
    f, y = np.broadcast_arrays(A(f, float), A(y, float)); x, a, b = ext(y); s, c = np.sin(f), np.cos(f); z = np.where(c > 0, a, b); r = (np.abs(s / np.maximum(x, 1e-6)) ** EP + np.abs(c / np.maximum(z, 1e-6)) ** EP) ** (-1 / EP); P = np.stack([r * s, y, ZC + r * c], -1)
    return P + dnorm(P) * np.expand_dims(A(o, float), -1) if np.any(o) else P
def level(P):
    """겉면에서 0, 안은 음수인 값"""
    y = np.minimum(P[..., 1], 1.9145); x, a, b = ext(y); z = np.where(P[..., 2] > ZC, a, b); return (np.abs(P[..., 0] / np.maximum(x, 1e-5)) ** EP + np.abs((P[..., 2] - ZC) / np.maximum(z, 1e-5)) ** EP) ** (1 / EP) * x - x
def dnorm(P): P = A(P, float); s = P.shape; q = P.reshape(-1, 3) * (1, 1, 1); q = q + (0, 0, 1e-6); return grad(level, q, 2e-3).reshape(s)
def ang(x, z): return np.arctan2(x, A(z, float) - ZC)
def bys(z, y):
    """옆에서 본 자리(앞뒤, 높이) → 왼쪽 겉면의 (각, 높이)"""
    z, y = A(z, float), A(y, float); x, a, b = ext(y); q = clamp(np.abs(z - ZC) / np.where(z > ZC, a, b), 0, .9999); return ang(x * (1 - q ** EP) ** (1 / EP), z), y
def byf(x, y, back=False):
    """앞(뒤)에서 본 자리(가로, 높이) → (각, 높이)"""
    x, y = A(x, float), A(y, float); w, a, b = ext(y); q = clamp(np.abs(x) / w, 0, .9999); z = (1 - q ** EP) ** (1 / EP); return ang(x, ZC - b * z if back else ZC + a * z), y
VIEW = dict(G=(Z1, X1), L=(X1, -Z1), B=(-Z1, -X1))      # 그림마다의 (보는 쪽, 그림의 오른쪽). G는 좌우를 뒤집은 정면: 경첩이 온전히 보이는 쪽을 왼쪽 몸에 쓴다
def seen(P, v): d, r = VIEW[v]; k = 1 / (1 - (P @ d) / FAR); return (P @ r) * k, EYE + (P[..., 1] - EYE) * k
def drawn(v, x, y):
    """도면에서 잰 자리(가로, 높이) → 등딱지의 (각, 높이): 원근과 띠에 맞춰 늘인 만큼을 되돌린다"""
    x, y = np.atleast_1d(A(x, float)), np.atleast_1d(A(y, float)); x = x * ratio(v, x, y, True); a, b = x, y
    for _ in range(14): f, h = bys(-a, b) if v == 'L' else byf(np.abs(a), b, v == 'B'); k = 1 / (1 - (dome(f, h) @ VIEW[v][0]) / FAR); a, b = x / k, EYE + (y - EYE) / k
    f, h = bys(-a, b) if v == 'L' else byf(np.abs(a), b, v == 'B'); return np.stack([f, h], 1)
def ratio(v, x, y, back=False):
    """그림을 가로로 늘이는 비율: 그려진 띠가 모델의 띠에 놓이게 한다. 띠 바깥은 늘이지 않고 민다. back: 도면의 자리에서 모델의 자리로"""
    x, y = A(x, float), A(y, float); out = np.ones(x.shape)
    for line, D, side in () if v == 'G' else ((_F, DLF, -1), (_R, DLR, 1)) if v == 'L' else ((_R, DB, -1),):
        X, Y = seen(dome(*bys(line[:, 0], line[:, 1])), v); D = A(D); i, j = np.argsort(Y), np.argsort(D[:, 1]); m, d = np.interp(y, Y[i], X[i]), np.interp(y, D[j, 1], D[j, 0]); a, b = (d, m) if back else (m, d); a = np.where(np.abs(m) > .16, a, 1); b = np.where(np.abs(m) > .16, b, 1); r = np.where(np.abs(x) < np.abs(a), b / a, (x + b - a) / np.where(x == 0, 1, x)); out = np.where((x < 0) == (side < 0), r, out)
    return np.clip(out, .5, 1.6)
def top(x, z):
    """위에서 내려다본 겉면의 점"""
    x, z = np.broadcast_arrays(A(x, float), A(z, float)); lo, hi = np.full(x.shape, 1.2), np.full(x.shape, 1.9149)
    for _ in range(40): m = (lo + hi) / 2; k = level(np.stack([x, m, z], -1)) < 0; lo, hi = np.where(k, m, lo), np.where(k, hi, m)
    return np.stack([x, lo, z], -1)

# ── 물결치는 놋쇠 테 ──
RIM = A([(0, 1.100), (23, .985), (30.5, .880), (43, .792), (53, .752), (62, .705), (77, .568), (90, .540), (106, .540), (117, .598), (127, .652), (136, .655), (146, .580), (158, .508), (170, .550), (180, .585)])
def rimy(f): f = np.degrees(np.abs((A(f, float) + math.pi) % TAU - math.pi)); return sum(np.interp(f + d, RIM[:, 0], RIM[:, 1]) for d in (-1.2, 0, 1.2)) / 3
SEC = [(-.030, .044), (.004, .064), (.024, .063), (.071, .003), (.040, -.060), (.012, -.066), (-.030, -.046)]      # 단면: (밖으로, 위로)
def rim():
    k = np.radians(RIM[:, 0]); f = np.unique(np.r_[np.linspace(0, math.pi, 121), k, k[1:-1] - .012, k[1:-1] + .012]); y = rimy(f); P = dome(f, y) + np.outer(.030 * np.exp(-(f / .42) ** 2), Z1); T = np.gradient(P, axis=0); T[0], T[-1] = (1, 0, 0), (-1, 0, 0); T = norm(T); N = dnorm(P); N[:, 1] = 0; N = norm(N - T * (N * T).sum(1, keepdims=True)); V = np.cross(N, T); V *= np.sign(V[:, 1:2]); rows = []
    S = outline(SEC, .012); g = grid(np.stack([P + N * a + V * b for a, b in S]), closed_v=True); return sharp(face_out2(g, P), 24)
def face_out2(g, C):
    n = g.normals(); k = np.argmin(((g.v[:, None] - C[None, ::3]) ** 2).sum(2), 1)
    if (n * (g.v - C[::3][k])).sum() < 0: g.flip()
    return g
def shellhalf(o=0.0, inner=False, n=90, m=64):
    """x ≥ 0 쪽의 반"""
    f = np.linspace(0, math.pi, n); s = np.linspace(0, 1, m) ** 1.0; end = np.interp(-(rimy(f) - .02), -PF[:, 0], np.arange(len(PF))); Q = []
    for t in s: i = 3 + (end - 3) * t; y = np.interp(i, np.arange(len(PF)), PF[:, 0]); Q.append(dome(f, y))
    Q = np.stack(Q); Q[..., 0][:, [0, -1]] = 0
    if o: Q = Q + dnorm(Q) * o
    g = weld(join([grid(Q)])); c = A((0, .9, ZC))
    if ((g.normals() * (g.v - c)).sum() < 0) != inner: g.flip()
    return g

# ── 겉면을 두르는 띠와 판 ──
def ride(F, w, th, off=-.004, n=60, e=6, cap=True):
    """(각, 높이) 점들을 잇는 띠"""
    q = spline(A(F, float), n); P = dome(q[:, 0], q[:, 1]); return strap(P, dnorm(P), w, th, off, e=e, n=14, cap=cap)
def patch(poly, c, th, off=-.004, h=.016, r=.006, fn=None, **k):
    """겉면에 붙인 판. poly: c(각, 높이)에서 잰 (옆, 위)의 외곽선"""
    f0, y0 = c; R = float(np.linalg.norm(dome(f0, y0)[[0, 2]] - (0, ZC))); m = panel(fn or (lambda a, b: dome(f0 + A(a, float) / R, y0 + A(b, float))), A(poly, float), th, off, h, r, **k); return sharp(m, 50)
def rv(f, y, r=.017, h=.012, o=0.0): P = dome(f, y); n = dnorm(P); return stud(P + n * (o - .001), n, r, h, 18)
# 활 모양 띠 (앞, 높이). 앞쪽은 정면 그림을 따른다
ARCH = [(.320, .836), (.375, .840), (.440, .845), (.497, .858), (.555, .885), (.589, .944), (.588, 1.02), (.575, 1.097), (.558, 1.21), (.536, 1.329), (.505, 1.43), (.467, 1.523), (.395, 1.62), (.285, 1.70), (.150, 1.755), (-.040, 1.785), (-.170, 1.755), (-.280, 1.70), (-.370, 1.63), (-.450, 1.53), (-.505, 1.42), (-.540, 1.30), (-.565, 1.20), (-.585, 1.10), (-.600, .95), (-.610, .80), (-.615, .68)]
_AR = A(ARCH); _k = int(_AR[:, 1].argmax()); _F, _R = _AR[:_k + 1], _AR[_k:][::-1]
DLF = [(-.10, 1.80), (-.176, 1.79), (-.289, 1.70), (-.369, 1.58), (-.424, 1.40), (-.466, 1.21), (-.489, 1.047), (-.489, .934), (-.434, .853), (-.311, .82)]; DLR = [(.10, 1.80), (.243, 1.79), (.373, 1.708), (.469, 1.595), (.54, 1.42), (.598, 1.21), (.63, 1.015), (.647, .708)]; DB = [(-.394, 1.766), (-.4855, 1.46), (-.57, 1.256), (-.6146, .917), (-.6655, .696)]      # 도면에 그려진 띠: 옆그림의 앞·뒤, 뒷그림
SEAM = [(.293, 1.79), (.293, 1.77), (.323, 1.547), (.353, 1.345), (.377, 1.143), (.418, 1.0), (.484, .90), (.565, .82)]
UPB = [(.40, 1.428), (.2, 1.427), (0, 1.426), (-.2, 1.427), (-.4, 1.430), (-.60, 1.437)]; LOB = [(.545, 1.078), (.50, 1.074), (.35, 1.068), (.1, 1.064), (-.2, 1.062), (-.45, 1.062), (-.62, 1.062)]
two = lambda L: np.stack(bys(*A(L, float).T), 1)
def bands():
    B, R = [], []; B.append(ride(two(ARCH), .0315, .024, n=170)); B.append(ride(drawn('G', *A(SEAM).T), .0115, .016, n=60)); B.append(ride(two(UPB), .0440, .026, n=60)); q = two(LOB); q = np.vstack([q, [(2.62, 1.054), (2.88, 1.041), (math.pi, 1.036)]]); B.append(ride(q, .0500, .026, n=90))
    # 정수리를 앞뒤로 잇는 띠
    for a, b, y0, dy in ((0, 1.06, 1.812, .100), (math.pi, math.pi - 1.05, 1.752, .040)): t = np.linspace(0, 1, 9); B.append(ride(np.c_[a + (b - a) * t, y0 - dy * t * t], .0275, .020, n=44))
    # 경첩 뒤의 짧은 띠
    B.append(ride(two([(.330, 1.45), (.370, 1.34), (.398, 1.22), (.420, 1.09)]), .0270, .016, n=30))
    for v, L, o in (('L', [(-.185, 1.456), (.266, 1.456), (-.247, 1.073), (.334, 1.073)], .020), ('B', [(-.185, 1.049), (-.505, 1.074), (-.687, 1.090)], .020), ('L', [(-.053, .618), (.076, .618)], 0), ('G', [(.676, .908)], 0)):
        for x, y in L: R.append(rv(*drawn(v, x, y)[0], o=o))
    R.append(rv(*bys(-.562, 1.436), o=.020))
    return B, R
def crown():
    """십자로 얹은 두꺼운 띠와 백합 장식"""
    B, R = [], []; c = A((0, 1.90, ZC)); f = lambda a, b: top(a, ZC + A(b, float)); g = lambda a, b: top(-A(b, float), ZC + A(a, float))
    B.append(panel(f, outline([(-.262, -.066), (.262, -.066), (.312, -.012), (.312, .012), (.262, .066), (-.262, .066), (-.312, .012), (-.312, -.012)], .012), .040, -.010, .018, .008, flip=True)); R += [stud(p + n * .029, n, .019, .014, 18) for x in (.232, -.232) for p in [top(x, ZC)] for n in [dnorm(p)]]
    B.append(panel(g, outline([(.300, 0), (.300, .034), (.268, .060), (0, .056), (-.40, .062), (-.448, .064), (-.500, 0), (-.448, -.064), (-.40, -.062), (0, -.056), (.268, -.060), (.300, -.034)], .012), .046, -.010, .018, .008, flip=True)); R += [stud(p + n * .035, n, .019, .014, 18) for z in (.225, -.425) for p in [top(0.0, ZC + z)] for n in [dnorm(p)]]
    y = lambda v: A((0, v, ZC)); B.append(turned([(.088, -.030), (.086, .012), (.074, .022), (.064, .030), (.066, .040), (.072, .046), (.074, .054), (.070, .062), (.056, .066), (.040, .066)], y(1.905), Y1, 44))
    return B, R, fleur(y(1.945), I3, 1.0, 4)
def fleur(c, B, k=1.0, petals=2, flat=1.0):
    """백합: 가운데 꽃잎은 모가 선 창 모양, 옆 꽃잎은 밖으로 말린다. c 밑동, B 틀(가로, 위, 앞)"""
    out = []; r = curve1([(0, .026), (.03, .030), (.07, .047), (.11, .059), (.14, .056), (.175, .040), (.21, .019), (.238, .0015)], np.linspace(0, .238, 26)); h = np.linspace(-.012, .238, 26); a = np.arange(24) / 24 * TAU; e = (np.abs(np.cos(a)) ** 1.35 + np.abs(np.sin(a)) ** 1.35) ** (-1 / 1.35); Q = np.stack([np.stack([np.cos(a) * e * q, np.full(24, y), np.sin(a) * e * q], 1) for q, y in zip(r, h)]); g = grid(Q, closed_u=True); out.append(sharp(face_out(weld(g), (0, .11, 0)), 32))
    K = [(.010, -.010, .020), (.026, .030, .026), (.050, .072, .031), (.084, .100, .031), (.120, .100, .027), (.147, .076, .019), (.154, .050, .010), (.148, .038, .003)]; q = spline(K, 30)
    for i in range(petals):
        t = i * TAU / petals; d = A((math.cos(t), 0, math.sin(t))); p = d * q[:, :1] + Y1 * q[:, 1:2]; s = np.cross(d, Y1); T = norm(np.gradient(p, axis=0)); out.append(sharp(sweep(p, q[:, 2] * 1.05, q[:, 2] * .62, sec=ellipse(12, 1.7), fr=(T, np.broadcast_to(s, T.shape), np.cross(T, np.broadcast_to(s, T.shape)))), 40))
    return [m.xf(B @ np.diag([k, k, k * flat]), c) for m in out]
def flank():
    """뒤쪽 띠에 붙은 백합 부조"""
    f, y = bys(-.572, 1.165); p = dome(f, y); n = dnorm(p); return fleur(p + n * .018, basis(n), .90, 2, .62) + [ride([(f - .045, y), (f + .045, y)], .017, .030, n=8)]

# ── 경첩 ──
HA, HB = dome(*byf(.476, 1.543)), dome(*byf(.561, .958))
def hinge():
    n0, n1 = dnorm(HA), dnorm(HB); a, b = HA + n0 * .052, HB + n1 * .056; d = norm(b - a); L = np.linalg.norm(b - a); S, B, R = [], [], []; at = lambda y: a + d * ((a[1] - y) / -d[1])
    B.append(turned([(0, 0), (.030, .001), (.036, .007), (.036, .078), (.030, .080)], a, d, 28, 40)); B.append(turned([(0, 0), (.030, .001), (.036, .007), (.036, .086), (.030, .088)], b, -d, 28, 40))
    for y0, y1, r in ((1.524, 1.372, .047), (1.157, 1.010, .050)): S.append(turned([(.020, 0), (r - .006, 0), (r, .006), (r, at_len(at(y0), at(y1)) - .006), (r - .006, at_len(at(y0), at(y1))), (.020, at_len(at(y0), at(y1)))], at(y0), d, 32, 40))
    for y in (1.366, 1.178): B.append(turned([(.026, 0), (.041, .002), (.044, .009), (.041, .017), (.026, .019)], at(y), d, 28, 50))
    S.append(rod([at(1.38), at(1.15)], .029, 20, (0, 0)))
    # 양쪽으로 물린 판: 앞은 놋쇠 귀, 뒤는 무쇠 판
    for y in (1.446, 1.078):
        c = at(y); f = float(ang(c[0], c[2]))
        B.append(patch(outline([(-.135, -.030), (-.118, -.049), (-.02, -.050), (-.02, .050), (-.118, .049), (-.135, .030)], .012), (f, y - .008), .034)); R.append(rv(f - .095 / .62, y - .008, o=.028))
        S.append(patch(outline([(.02, -.054), (.108, -.056), (.112, .050), (.02, .054)], .012), (f, y - .012), .036)); S += [rv(f + .085 / .62, y - .012 + q, .0085, .005, o=.030) for q in (-.025, .025)]
    return S, B, R
def at_len(p, q): return float(np.linalg.norm(A(p) - A(q)))

# ── 숫자판 ──
DC, DN = A((0, 1.302, .688)), norm(A((0, .3256, .9455))); DR = basis(DN)
def dial():
    ring = [turned([(.262, -.080), (.272, -.074), (.274, .026), (.264, .040), (.212, .044), (.202, .036), (.196, .020), (.186, .018)], DC, DN, 72, 34)]; put = lambda m: m.xf(DR, DC); e = .0050
    tri = put(slab(outline([(-.036, .252), (.036, .252), (0, .176)], .008), .050, .006, 2).xf(I3, (0, 0, .022))); blk = lambda x0, x1, y0, y1, z0, z1: put(slab(rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .006, .008), z1 - z0, .006, 2).xf(I3, (0, 0, z0)))
    ring += [tri, blk(.200, .258, -.032, .032, .020, .066), blk(-.258, -.200, -.032, .032, .020, .066), blk(.268, .306, -.052, .052, -.060, .020), blk(-.306, -.268, -.052, .052, -.060, .020)]
    R = [stud(DC + DR @ A((math.cos(t) * .238, math.sin(t) * .238, .040)), DN, .017, .012, 18) for t in (-.80, -2.34, .80, 2.34)]
    turn = [turned([(.188, .014), (.186, .026), (.120, .042), (.108, .050)], DC, DN, 72, 40), turned([(.112, .036), (.110, .056), (.104, .064), (.095, .066), (.092, .070), (.090, .118), (.082, .126), (.066, .127), (.062, .124), (.058, .130), (.052, .136), (.030, .138), (0, .1385)], DC, DN, 56, 30)]
    a = np.arange(24) / 24 * TAU; turn += [rod([DC + DR @ A((math.cos(t) * .0905, math.sin(t) * .0905, z)) for z in (.074, .114)], .0052, 8, (.6, .6)) for t in a]
    return ring, R, turn
# ── 열쇠 구멍 ──
KEYP = [(0, 1.274), (.034, 1.236), (.060, 1.216), (.098, 1.206), (.108, 1.180), (.132, 1.154), (.124, 1.138), (.104, 1.120), (.104, 1.100), (.134, 1.092), (.134, .974), (.104, .956), (.104, .938), (.132, .912), (.124, .888), (.100, .868), (.092, .848), (.054, .834), (.036, .822), (0, .784)]
def keyhole():
    full = lambda L: A(L + [(-x, y) for x, y in L[-2:0:-1]], float); c = (math.pi, 1.03); q = outline(full(KEYP), .010) - (0, 1.03); a = np.arange(40) / 40 * TAU; o = np.stack([np.sin(a) * .100, np.cos(a) * .118], 1) * (1 + .035 * np.cos(4 * a))[:, None] + (0, .004); t = np.linspace(.42, TAU - .42, 22) + math.pi; h = np.vstack([np.stack([np.sin(t) * .034, np.cos(t) * .034 + .030], 1), outline([(-.014, -.004), (-.031, -.070), (.031, -.070), (.014, -.004)], .008)[1:-1]])
    t = np.linspace(-math.pi + .60, math.pi - .60, 26); h = np.vstack([np.stack([-np.sin(t) * .034, np.cos(t) * .034 + .030], 1), [(.0215, -.016), (.026, -.044), (.031, -.070), (-.031, -.070), (-.026, -.044), (-.0215, -.016)]]); h = outline(h, .0055)
    B = [patch(q, c, .030, r=.008), patch(o, c, .022, .018, h=.011, r=.006, holes=[h], keep=True)]; D = [patch(outline([(-.045, -.080), (.045, -.080), (.045, .075), (-.045, .075)], .014), c, .006, .022, back=False)]
    R = [rv(math.pi - x / .80, y, .0155, .011, .024) for x, y in ((0, 1.212), (.084, 1.158), (-.084, 1.158), (.084, .894), (-.084, .894), (0, .846))]; return B, D, R
# ───────────────────────── 몸과 배 ─────────────────────────
def flesh():
    f = lambda p: smin(sd_ell(p, (0, .66, -.02), (.725, .41, .700)), smin(smin(sd_ell(p, (.42, .60, .40), (.200, .185, .205)), sd_ell(p, (-.42, .60, .40), (.200, .185, .205)), .02), smin(sd_ell(p, (.40, .54, -.43), (.21, .18, .21)), sd_ell(p, (-.40, .54, -.43), (.21, .18, .21)), .02), .08), .10)
    return clipx(lambda p: smax(f(p), p[:, 1] - .98, .03), (-.80, .15, -.82), (.80, 1.02, .80), .028)
def clipx(f, lo, hi, h, **k):
    """좌우가 같은 덩어리의 왼쪽 반을 뜨고 가운데를 x=0에 맞춘다"""
    m = sdf_mesh(f, lo, hi, h, **k); c = m.v[m.f].mean(1); keep = c[:, 0] > 0; m.f = m.f[keep]; e = np.sort(np.vstack([m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 3]], m.f[:, [3, 0]]]), 1); q, n = np.unique(e, axis=0, return_counts=True); b = np.unique(q[n == 1]); b = b[np.abs(m.v[b, 0]) < h]; m.v[b, 0] = 0
    if m.n is not None: m.n[b, 0] = 0; m.n = norm(m.n)
    u, i = np.unique(m.f, return_inverse=True); r = Mesh(m.v[u], i.reshape(-1, 4), None, None if m.n is None else m.n[u]); return r
def belly():
    """배딱지: 앞뒤로 들린 배 모양의 두꺼운 판"""
    y = lambda x, z: .212 + np.where(z > 0, .210, .185) * np.abs(z / .78) ** 1.9 + .030 * smooth(.62, .78, z) + .19 * np.abs(x / .60) ** 2.4 * (1 - .55 * smooth(.45, .78, z)) - .045 * np.exp(-(x / .11) ** 2) * smooth(.45, .75, z); fn = lambda a, b: np.stack([A(a, float), y(A(a, float), A(b, float)), A(b, float)], -1)
    P = outline([(0, .770), (.215, .785), (.270, .745), (.440, .600), (.520, .420), (.560, .200), (.565, -.100), (.530, -.400), (.430, -.600), (.270, -.730), (0, -.760)], .022); P = np.vstack([P[P[:, 0] > .004], [(0, -.76)], np.c_[np.zeros(40), np.linspace(-.72, .73, 40)], [(0, .77)]]); m = panel(fn, P, .070, 0, .030, .020, flip=True); return m
def tail():
    c = spline([(0, .485, -.66), (0, .470, -.76), (0, .440, -.86), (0, .410, -.95), (0, .392, -1.02), (0, .386, -1.058)], 40); t = np.linspace(0, 1, 40); r = lerp(.128, .004, t ** 1.35) * (1 + .070 * (1 - (t * 6 % 1)) * (t < .95)); return sweep(c, r, r * .95, n=26)

# ───────────────────────── 머리 ─────────────────────────
HP, JP, ZH = A((0, .700, .560)), A((0, .700, .860)), .90
# 높이마다의 (반너비, 코끝, 뒤통수). 옆모습의 윤곽과 앞모습의 너비에서 잰 것
UPK = A([(.625, .205, 1.200, .745), (.645, .216, 1.212, .745), (.680, .229, 1.229, .745), (.720, .238, 1.238, .745), (.760, .236, 1.238, .745), (.800, .230, 1.228, .746), (.840, .221, 1.208, .748), (.880, .206, 1.181, .752), (.915, .185, 1.150, .760), (.945, .156, 1.104, .772), (.968, .121, 1.050, .790), (.984, .084, 1.005, .812), (.994, .048, .965, .845), (.999, .0, .905, .895)])
LOK = A([(.548, .0, .950, .900), (.551, .052, 1.000, .850), (.558, .098, 1.055, .812), (.572, .142, 1.100, .780), (.594, .178, 1.134, .760), (.620, .202, 1.157, .748), (.650, .216, 1.170, .742), (.690, .226, 1.176, .740), (.72, .230, 1.176, .740)])
MOUTH = A([(.70, .702), (.86, .702), (.95, .690), (1.01, .672), (1.045, .661), (1.085, .667), (1.13, .675), (1.165, .656), (1.195, .636), (1.24, .620)])
def mouth(z): z = np.clip(A(z, float), .70, 1.24); return curve1(MOUTH, z).reshape(z.shape)
def section(K, y): return np.moveaxis(curve1(K, np.clip(A(y, float), K[0, 0], K[-1, 0])), -1, 0)
def hlevel(K, x, y, z):
    """높이 y의 단면: 뒤는 둥글고 앞은 콧날이 서도록 모인다. 겉면에서 0"""
    w, f, b = section(K, y); w = np.maximum(w * .93, 1e-4); e = .16 * w; x = np.sqrt(x * x + e * e) - e; t = clamp((z - ZH) / np.maximum(f - ZH, 1e-4), 0, 9); u = clamp((ZH - z) / np.maximum(ZH - b, 1e-4), 0, 9); return np.where(z > ZH, x / w + t ** 1.42 - 1, (x / w) ** 2.3 + u ** 2.3 - 1)
def ray(K, a, y):
    """정면에서 a만큼 돌아간 쪽의 겉면"""
    a, y = np.broadcast_arrays(A(a, float), A(y, float)); lo, hi = np.zeros(a.shape), np.full(a.shape, .42)
    for _ in range(34): m = (lo + hi) / 2; k = hlevel(K, m * np.sin(a), y, ZH + m * np.cos(a)) < 0; lo, hi = np.where(k, m, lo), np.where(k, hi, m)
    return np.stack([lo * np.sin(a), y, ZH + lo * np.cos(a)], -1)
def onhead(c, K=UPK):
    """옆에서 본 자리(앞, 높이) → 겉면의 점"""
    c = A(c, float); lo, hi = np.zeros(len(c)), np.full(len(c), .4)
    for _ in range(34): m = (lo + hi) / 2; k = hlevel(K, m, c[:, 1], c[:, 0]) < 0; lo, hi = np.where(k, m, lo), np.where(k, hi, m)
    return np.stack([lo, c[:, 1], c[:, 0]], 1)
def hn(P, K=UPK): return grad(lambda p: hlevel(K, p[:, 0], p[:, 1], p[:, 2]), A(P, float) + (1e-6, 0, 0), 1.5e-3)
def lips(K, a, d):
    """입의 선: 겉면과 만나는 높이를 되풀이해 찾는다. d: 벌어진 틈"""
    y = np.full(a.shape, .67)
    for _ in range(30): y = .5 * y + .5 * (mouth(ray(K, a, y)[:, 2]) + d)
    return y
def cap(K, d, end, n=84, m=40):
    """입술에서 꼭대기(또는 턱 밑)까지의 겉면과, 안으로 말린 입천장"""
    a = np.linspace(0, math.pi, n); y0 = lips(K, a, d); t = np.linspace(0, 1, m); q = np.sin(t * math.pi / 2) ** 1.15; e = ray(K, a, y0); Q = np.stack([ray(K, a, lerp(y0, end, k)) for k in q]); s = np.sign(end - .67); c = A((0, 0, ZH)); r = (e - c) * (1, 0, 1)
    lip = [e + (0, s * .004, 0) - r * .012 + (0, -s * .006, 0), e - r * .045 - (0, s * .005, 0), e - r * .10 + (0, s * .004, 0)]; Q[..., 0][:, [0, -1]] = 0; g = weld(grid(np.concatenate([np.stack([lip[2], lip[1], lip[0]]), Q[0:]])))
    if (g.normals() * (g.v - (0, .74 if s > 0 else .62, ZH))).sum() < 0: g.flip()
    k = np.linspace(.095, 1, 8)[:, None, None]; pal = c + (0, 1, 0) * (e[:, 1:2] * 0 + .675 + s * .035); P = lerp(e[None], np.broadcast_to(pal, e.shape)[None], k); P[..., 1] += s * .020 * np.sin(k[..., 0] * math.pi); P[..., 0][:, [0, -1]] = 0; v = weld(grid(P)); n_ = v.normals()[:, 1].sum()
    if n_ * -s < 0: v.flip()
    return g, v
class Chart:
    """가운데 C에서 본 방향을 평면에 편다: 머리 겉면에 판을 오려 붙이는 데 쓴다"""
    def __init__(s, C, n0, up=(0, 1, 0), R=.2): s.C, s.B, s.R = A(C, float), basis(n0, up), R
    def __call__(s, a, b):
        a, b = np.broadcast_arrays(A(a, float), A(b, float)); r = np.hypot(a, b); k = np.where(r < 1e-9, 1 / s.R, np.sin(r / s.R) / np.maximum(r, 1e-9)); d = np.stack([a * k, b * k, np.cos(r / s.R)], -1) @ s.B.T; lo, hi = np.zeros(r.shape), np.full(r.shape, .45)
        for _ in range(32): m = (lo + hi) / 2; q = s.C + d * m[..., None]; q = hlevel(UPK, q[..., 0], q[..., 1], q[..., 2]) < 0; lo, hi = np.where(q, m, lo), np.where(q, hi, m)
        return s.C + d * lo[..., None]
    def inv(s, P): d = norm(A(P, float) - s.C) @ s.B; t = np.arccos(clamp(d[..., 2], -1, 1)); k = s.R * t / np.maximum(np.hypot(d[..., 0], d[..., 1]), 1e-9); return d[..., :2] * k[..., None]
SIDE = Chart((0, .77, .92), (.80, .12, .58))
BEAK = [(1.200, .858), (1.172, .848), (1.133, .806), (1.090, .766), (1.052, .722), (1.012, .674)]          # 부리 판의 가장자리 (옆모습)
EYE2 = (1.061, .815)
def eyeframe(): c = onhead([EYE2])[0]; n = norm(hn([c])[0] + (0, 0, .35)); return c, n
def head():
    H, V = cap(UPK, .005, .9988); P, R, S = [], [], []; sv = lambda q, st=.009: outline(SIDE.inv(onhead(q)), st)
    P.append(sharp(panel(SIDE, sv([(1.112, .888), (1.070, .930), (1.010, .911), (.956, .871), (.936, .842), (.952, .826), (.985, .829), (1.045, .859)]), .028, .006, .011, .009), 50)); P.append(sharp(panel(SIDE, sv([(.940, .705), (.900, .763), (.862, .795), (.803, .789), (.778, .750), (.770, .702), (.800, .657), (.848, .642), (.890, .644), (.922, .668)]), .016, -.002, .012, .006), 50))
    for z, y, o in ((.841, .761, .013), (.908, .702, .013), (.800, .711, .013), (.848, .671, .013), (.928, .966, 0), (.790, .876, 0)): p = onhead([(z, y)]); R.append(stud(p[0] + hn(p)[0] * o, hn(p)[0], .0105, .0075, 16))
    c, n = eyeframe(); S.append(turned([(.0505 * math.cos(t), .0505 * math.sin(t) - .014) for t in np.linspace(-.1, math.pi / 2, 9)], c, n, 36)); P.append(turned([(.064, -.012), (.0635, .004), (.060, .0085), (.0555, .0095), (.051, .007), (.0495, -.004)], c, n, 44))
    # 목: 겹쳐 물린 고리들
    q = spline([(0, .772, .830), (0, .752, .740), (0, .720, .640), (0, .700, .540), (0, .690, .420)], 61); r = np.interp(np.arange(61), [0, 20, 60], [.196, .212, .224]) * (1 - .075 * (np.arange(61) / 10 % 1) ** 1.5); N = keepx(sweep(q, r * 1.04, r * .98, n=44, cap=(False, False))); return H, V, P, R, S, N
def keepx(m):
    """x=0에 점이 있는 격자의 왼쪽 반"""
    c = m.v[m.f].mean(1); m.f = m.f[c[:, 0] > 0]
    if m.uv is not None: m.uv = m.uv[c[:, 0] > 0]
    return m

# ───────────────────────── 다리 ─────────────────────────
# 어깨(엉덩이) H, 위 통의 위 K와 아래 M, 발목 N, 발바닥 F. 앞의 숫자는 통의 축이 뒤로 기운 정도
LEG = [dict(H=A((.556, .560, .505)), K=A((.604, .440, .540)), M=A((.620, .313, .537)), N=A((.628, .150, .524)), F=A((.630, 0, .524)), lean=(.06, .02)), dict(H=A((.528, .510, -.462)), K=A((.584, .392, -.484)), M=A((.602, .298, -.516)), N=A((.614, .150, -.572)), F=A((.616, 0, -.576)), lean=(.36, .18))]
def tube(R, th=.013, n=64):
    """고리들을 잇는 얇은 통. R: [(가운데, 축, 반지름, 앞이 들린 높이)], 끝은 안으로 말린다"""
    a = np.linspace(0, TAU, n, endpoint=False); Q = []
    for c, d, r, h in R: d = norm(A(d, float)); X = norm(X1 - d * d[0]); Z = np.cross(d, X); Z = Z * np.sign(Z[2]); Q.append((A(c, float) + np.outer(np.cos(a) * r, X) + np.outer(np.sin(a) * r * .97, Z) + np.outer(h * np.sin(a), -d), A(c, float)))
    P = np.stack([q for q, _ in Q]); C = np.stack([np.broadcast_to(c, (n, 3)) for _, c in Q]); i = lambda k, e: P[k] - norm(P[k] - C[k]) * e; g = grid(np.concatenate([np.stack([i(0, th * 2.2), i(0, th * .35)]), P, np.stack([i(-1, th * .35), i(-1, th * 2.2)])]), closed_u=True); k = np.concatenate([C[:1], C[:1], C, C[-1:], C[-1:]]).reshape(-1, 3)
    if (g.normals() * (g.v - k)).sum() < 0: g.flip()
    return sharp(g, 40), P
RIV = [dict(G=[(.657, .567), (.423, .543), (.748, .507), (.488, .484), (.764, .439), (.539, .402), (.687, .335), (.798, .325), (.544, .301), (.699, .194), (.812, .182), (.546, .162)], L=[(-.380, .547), (-.433, .494), (-.472, .400), (-.640, .322), (-.468, .296), (-.654, .177), (-.468, .151)]),
       dict(L=[(.558, .376), (.582, .307), (.416, .251), (.649, .187), (.487, .149)], B=[(-.737, .532), (-.723, .487), (-.735, .374), (-.756, .306), (-.777, .183)])]
def hit(ms, v, L):
    """도면의 자리들을 겉면에 되쏜다: [(점, 법선)]"""
    m = join([q.copy() for q in ms]); X, Y = seen(m.v, v); D = m.v @ VIEW[v][0]; T = np.vstack([m.f[:, [0, 1, 2]], m.f[:, [0, 2, 3]]]); a, b, c = (np.stack([X[T[:, k]], Y[T[:, k]]], 1) for k in range(3)); d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); d = np.where(np.abs(d) < 1e-12, 1e-12, d); out = []
    for x, y in L:
        q = A((x, y)); u = ((q[0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (q[1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / d; w = ((b[:, 0] - a[:, 0]) * (q[1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (q[0] - a[:, 0])) / d; k = np.nonzero((u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6))[0]
        if not len(k): continue
        z = (1 - u[k] - w[k]) * D[T[k, 0]] + u[k] * D[T[k, 1]] + w[k] * D[T[k, 2]]; t = k[z.argmax()]; P = m.v[T[t]]; n = norm(np.cross(P[1] - P[0], P[2] - P[0])); out.append((P[0] * (1 - u[t] - w[t]) + P[1] * u[t] + P[2] * w[t], n if n @ VIEW[v][0] > 0 else -n))
    return out
def leg(i):
    L = LEG[i]; I, B, R, D = [], [], [], []; H, K, M, N = (L[k] for k in 'HKMN'); d0, d1 = A((0, -1, -L['lean'][0])), A((0, -1, -L['lean'][1])); dn = A((0, -1.0, 0))
    # 어깨: 둥근 판
    w = Limb(H, norm(K - H) + (0, -.35, 0)); I.append(w.can([(-.158, .012), (-.147, .064), (-.115, .112), (-.062, .149), (.0, .166), (.05, .168), (.105, .163), (.118, .154), (.120, .10)], 1.0, n=56))
    # 위아래로 겹친 두 통: 위 통의 앞은 활처럼 들린다
    T1, P1 = tube([(K, d0, .170, .040), (lerp(K, M, .06), d0, .176, .036), (lerp(K, M, .5), lerp(d0, d1, .5), .184, .026), (lerp(K, M, .94), d1, .188, .008), (M, d1, .187, .006)]); U = lerp(M, K, .10); T2, P2 = tube([(U, d1, .172, .0), (lerp(U, N, .1), d1, .176, 0), (lerp(U, N, .5), lerp(d1, dn, .6), .183, 0), (lerp(U, N, .95), dn, .188, 0), (N, dn, .187, 0)]); I += [T1, T2]
    D.append(tube([(lerp(H, K, .55), d0, .10, 0), (lerp(H, K, .85), d0, .148, 0), (K, d0, .160, 0), (lerp(K, M, .5), d0, .164, 0), (M, d1, .166, 0), (lerp(M, N, .6), d1, .168, 0), (N, dn, .168, 0), (N - (0, .035, 0), dn, .12, 0)], .02, 44)[0])
    B.append(sweep(P1[0], .0130, .0115, n=10, closed=True)); a = np.linspace(0, TAU, 60, endpoint=False); e = [N + (0, y, 0) + np.stack([np.cos(a) * r, 0 * a, np.sin(a) * r * .97], 1) for y, r in ((-.024, .180), (-.021, .195), (-.010, .2005), (.010, .2005), (.021, .195), (.024, .180))]; g = grid(np.stack(e), closed_u=True)
    if (g.normals() * (g.v - N) * (1, 0, 1)).sum() < 0: g.flip()
    B.append(sharp(g, 50))
    for v, L in RIV[i].items():
        for p, n in hit([I[0], T1, T2], v, L):
            if n @ VIEW[v][0] > max(n @ VIEW[u][0] for u in 'GLB' if u != v) - .05: R.append(stud(p, n, .0140, .0095, 16))
    return I, B, R, D
CLAW = [[(-.126, .138), (.004, .168), (.128, .134)], [(-.122, .140), (.006, .170), (.126, .132)]]
def foot(i):
    L = LEG[i]; c = L['F']; n = L['N']
    def f(p):
        t = clamp(p[:, 1] / .15); q = p - (c + np.outer(t, (n - c) * (1, 0, 1))); r = np.hypot(q[:, 0], q[:, 2]) - lerp(.200, .182, smooth(0, 1, t)); toe = smin(smin(sd_ell(p, c + (-.114, .050, .112), (.070, .076, .080)), sd_ell(p, c + (.006, .050, .136), (.074, .080, .080)), .012), sd_ell(p, c + (.120, .050, .108), (.068, .074, .080)), .012); return smax(smin(r, toe, .030), smax(.002 - p[:, 1], p[:, 1] - .152, .004), .030)
    m = sdf_mesh(f, c + (-.25, -.02, -.26), c + (.25, .18, .26), .0125); C = []
    for x, z in CLAW[i]: b = c + (x, .058, z); d = norm(A((x * .9, 0, 1.0 if abs(x) < .05 else .9))); q = spline([b, b + d * .045 + (0, .004, 0), b + d * .085 - (0, .020, 0), b + d * .104 - (0, .054, 0)], 18); C.append(sweep(q, np.interp(np.linspace(0, 1, 18), [0, .3, .7, 1], [.040, .040, .026, .003]), np.interp(np.linspace(0, 1, 18), [0, .3, .7, 1], [.036, .034, .022, .003]), n=16))
    return m, C

NODES = {'tortoise': (A((0, 1., 0.)), I3), 'dial': (DC, DR), 'head': (HP, I3), 'jaw': (JP, I3), 'tail': (A((0, .485, -.66)), I3)}
for _i in (0, 1):
    for _k, _s in (('L', 1), ('R', -1)): NODES['leg%d%s' % (_i, _k)] = (LEG[_i]['H'] * (_s, 1, 1), I3); NODES['foot%d%s' % (_i, _k)] = (LEG[_i]['N'] * (_s, 1, 1), I3)
def parts():
    P = []
    def add(name, m, mat, node='tortoise', auto=False, **o):
        m = join(m) if isinstance(m, list) else m; m.uv = None if auto else m.uv; p = Part(name, m, mat, **o); p.node = node; P.append(p); return p      # auto: 두꺼운 판의 옆면도 제 넓이대로 펼친다
    add('dome', shellhalf(), 'dome', lw=0, dens=1.0, mirror=True); add('inner', shellhalf(-.030, True, 40, 24), 'inner', lw=0, dens=.35, mirror=True); add('rim', rim(), 'rim', lw=1.0, mirror=True)
    B, R = bands(); b, r, q = crown(); add('band', B, 'brass', lw=.8, mirror=True); add('flank', flank(), 'brass', lw=.8, mirror=True); add('crown', b, 'brass', lw=.9, auto=True); add('lily', q, 'brass', lw=.9); S, h, q = hinge(); add('hsteel', S, 'steel', lw=.8, mirror=True, auto=True); add('hbrass', h, 'brass', lw=.8, mirror=True, auto=True); add('rivet', R + q, 'rivet', lw=.5, dens=.8, mirror=True)
    g, d, t = dial(); k, v, w = keyhole(); add('ring', g, 'brass', lw=.9); add('turn', t, 'dial', 'dial', lw=.8); add('key', k, 'brass', lw=.9, auto=True); add('void', v, 'void', lw=0, dens=.4); add('rivet2', r + d + w, 'rivet', lw=.5, dens=.8)
    add('flesh', flesh(), 'flesh', lw=0, dens=.7, mirror=True); add('belly', belly(), 'belly', lw=.9, dens=.8, mirror=True, auto=True); add('tail', tail(), 'iron', 'tail', lw=.8, dens=.8)
    H, v, p, r, s, n = head(); J, w = cap(LOK, -.007, .5484); add('skull', H, 'skull', 'head', lw=.9, dens=1.25, mirror=True); add('palate', v, 'mouth', 'head', lw=0, dens=.4, mirror=True); add('bed', w, 'mouth', 'jaw', lw=0, dens=.4, mirror=True); add('hplate', p, 'skull', 'head', lw=.8, dens=1.2, mirror=True, auto=True); add('hrivet', r, 'rivet', 'head', lw=.4, mirror=True); add('eye', s, 'eye', 'head', lw=0, dens=1.6, mirror=True); add('neck', n, 'neck', 'head', lw=.7, dens=.8, mirror=True); add('jaw', J, 'skull', 'jaw', lw=.9, dens=1.1, mirror=True)
    for i in (0, 1):
        I, B, R, D = leg(i); m, c = foot(i); add('liron%d' % i, I, 'iron', 'leg%dL' % i, lw=.8, mirror=True); add('lbrass%d' % i, B[:1], 'brass', 'leg%dL' % i, lw=.6, dens=.8, mirror=True); add('lrivet%d' % i, R, 'rivet', 'leg%dL' % i, lw=.4, dens=.7, mirror=True); add('ldark%d' % i, D, 'dark', 'leg%dL' % i, lw=.5, dens=.5, mirror=True)
        add('foot%d' % i, m, 'iron', 'foot%dL' % i, lw=.9, mirror=True); add('fbrass%d' % i, B[1:], 'brass', 'foot%dL' % i, lw=.6, dens=.8, mirror=True); add('claw%d' % i, c, 'claw', 'foot%dL' % i, lw=.7, mirror=True)
    return P
COLORS = dict(dome='#55555c', inner='#2a2420', rim='#c49a50', brass='#c49a50', steel='#8a8890', rivet='#d0a860', dial='#d4b068', void='#100c0a', mouth='#241b18', flesh='#8a745c', belly='#d2bd94', iron='#5c5b62', skull='#6a6970', eye='#ffb040', neck='#4c4a50', dark='#3a3638', claw='#cdbb98')
def sheets():
    f = RD; S = dict(F=Sheet(f, 352.5, 1100, UP, 0, box_=(60, 650)), G=Sheet(f, 352.5, 1100, UP, 0, flip=True, box_=(60, 650)), L=Sheet(f, 1050, 1100, UP, 90, box_=(655, 1388)), B=Sheet(f, 1675, 1100, UP, 180, box_=(1395, 1965))); q = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    S['L'].cover('iron', q(.285, .56, .83, 1.63), q(-.51, -.27, .86, 1.43), q(-.6, .6, 1.775, 2.0)); S['G'].cover('iron', q(-.7, .7, 1.785, 2.0), q(.40, .80, .86, 1.62)); S['B'].cover('iron', q(-.7, .7, 1.79, 2.0)); return S      # 옆그림의 경첩처럼 모델에 없는 것들


# ───────────────────────── 칠 ─────────────────────────
CLS.update(iron=lambda h, s, v: (s < .22) & (v > .13) & (v < .68), gold=lambda h, s, v: (h > 24) & (h < 54) & (s > .34) & (v > .28), flesh=lambda h, s, v: (h > 12) & (h < 46) & (s > .14) & (s < .48) & (v > .24) & (v < .74), belly=lambda h, s, v: (h > 16) & (h < 58) & (s > .10) & (s < .50) & (v > .28), hinge=lambda h, s, v: (s < .20) & (v > .22) & (v < .92))
def lane(P):
    """등딱지를 앞·옆·뒤로 나누는 값: 활 모양 띠의 앞(>0), 뒤(>0)"""
    y = P[:, 1]; return P[:, 2] - np.interp(y, _F[:, 1], _F[:, 0]), np.interp(y, _R[:, 1], _R[:, 0]) - P[:, 2]
SCROLL = dict(G=[(.115, .300, 1.49, 1.78), (.275, .55, .84, 1.19)], L=[(-.295, -.055, 1.525, 1.70), (.125, .352, 1.525, 1.712), (.158, .572, .59, .81)], B=[(-.590, -.410, .57, .94), (-.80, -.685, .70, .98), (-.56, -.455, 1.50, 1.69)])      # 덩굴무늬가 그려진 자리 (그림마다의 가로, 높이)
_DG = A([(.646, .85), (.545, .94), (.525, 1.103), (.478, 1.345), (.424, 1.547), (.383, 1.80)]); _DL = A(DLF)[::-1]
class Tortoise(Painter):
    FILL, BLOT = 1, .16
    PAL = {**Painter.PAL, 'iron': '#5c5b60', 'shell': '#505157', 'gold': '#bd9250', 'flesh': '#8a745c', 'belly': '#cdb78e', 'hinge': '#7f7d86'}; KEEP = {**Painter.KEEP, 'iron': .85, 'gold': .85, 'flesh': .8, 'belly': .8}; PAL0 = {**Painter.PAL0, 'iron': hexc('#5b595b'), 'gold': hexc('#c0954f'), 'flesh': hexc('#8a745c'), 'belly': hexc('#cdb78e'), 'hinge': hexc('#8d8a93')}
    sec, bend = None, False
    def run(s):
        for i, p in enumerate(s.at.parts):
            s.sec, s.bend = None, False
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def art(s, c, cls, base, views, lo=.28, hi=.72, k=1.0, close=6, cut=4, gate=None, eps=.006, warp=None, keep=None, vis=True, fill=True):
        """그림마다 맡은 구역(sec)이 있으면 그 안에서만 옮긴다: 두 그림의 선이 겹쳐 번지지 않는다"""
        Q, W = np.zeros((len(s.P), 3), F4), np.zeros(len(s.P), F4)
        for v in (views if s.sec else [views]):
            q, w = project(s.P, s.N, [s.sheets[x] for x in v], cls, lo, hi, close, cut, eps, s.warp, vis); w = w * (s.sec[v] if s.sec else 1); Q += q * w[:, None]; W += w
        q = flat(Q / np.maximum(W, 1e-5)[:, None], base, s.KEEP.get(cls, .6) if keep is None else keep); ref = s.PAL0.get(cls); q = q * (base / ref)[None] if ref is not None else q; w = clamp(W) * k * (s.bk < .5) * (smooth(.004, .009, s.ed) if s.p.name in ('hplate', 'belly') else 1); w = w * gate if gate is not None else w
        return mixc(s.spread(c, q, w, base) if fill else c, clamp(q), w), w
    def warp(s, p, sh):
        q = lens(p, sh); v = 'L' if abs(sh.yaw - math.pi / 2) < .1 else 'B' if abs(sh.yaw) > 2 else 'G'
        if s.bend and v != 'G': r = VIEW[v][1]; x = q @ r; q = q + np.outer(x * (ratio(v, x, q[:, 1]) - 1), r)
        return q
    def plane(s, v): X, Y = seen(s.P.astype(float), v); return X * ratio(v, X, Y), Y
    def sectors(s, e=.012):
        a, b = lane(s.P); s.sec = dict(G=smooth(-e, e, a), B=smooth(-e, e, b)); s.sec['L'] = (1 - s.sec['G']) * (1 - s.sec['B'])
    def redo(s, f, met=None):
        """방금 칠한 자리를 다시 읽어 고친다"""
        y, x = s.at.iy[s.t], s.at.ix[s.t]; s.rgb[y, x] = clamp(f(s.rgb[y, x]))
        if met is not None: s.met[y, x] = met
    # ── 등딱지 ──
    def m_dome(s):
        s.sectors(); s.bend = True; s.metal('GLB', base='shell', cls='iron', k=.95, met=.45, scr=.7, patina=.5, close=5, cut=5, lo=.05, hi=.25); y, x = s.at.iy[s.t], s.at.ix[s.t]; c, m = s.rgb[y, x], s.met[y, x]; P = s.P; g = np.zeros(len(P), F4)
        for v, B in SCROLL.items():
            X, Y = s.plane(v)
            k = (X < np.interp(Y, _DG[:, 1], _DG[:, 0]) - .045) if v == 'G' else (X > np.interp(Y, _DL[:, 1], _DL[:, 0]) + .080) if v == 'L' else 1      # 그려진 띠에는 닿지 않게
            for x0, x1, y0, y1 in B: g = np.maximum(g, s.sec[v] * (X > x0) * (X < x1) * (Y > y0) * (Y < y1) * k)
        c, w = s.art(c, 'gold', hexc(s.PAL['gold']), 'GLB', .05, .25, 1.0, 3, 1, gate=g, fill=False); s.rgb[y, x] = clamp(c); s.met[y, x] = lerp(m, .8, w)
    def m_inner(s): c = s.tone(hexc('#2a2320'), .10, 14); s.end(s.grime(c, .7, .9), 0.0, occ=np.full(len(s.P), .25, F4), hat=.6)
    def m_rim(s): a = np.degrees(np.arctan2(np.abs(s.P[:, 0]), s.P[:, 2] - ZC)); f = lambda u, v: smooth(u - 2, u + 2, a) * smooth(v + 2, v - 2, a); s.sec = dict(G=f(-9, 50), L=f(50, 131), B=f(131, 200)); s.metal('GLB', base='gold', cls='gold', k=.92, scr=.8, patina=.7, close=4, cut=3, lo=.10, hi=.40)
    def around(s, e=.10): x, z = s.N[:, 0], s.N[:, 2]; g, b = smooth(-e, e, z - x), smooth(-e, e, -z - x); s.sec = dict(G=g * (z > 0), B=b * (z < 0)); s.sec['L'] = clamp(1 - s.sec['G'] - s.sec['B'])
    def m_brass(s):
        n = s.p.name
        if n == 'band': s.sectors(.02); s.bend = True
        s.metal('G' if n in ('ring', 'hbrass') else 'B' if n in ('key', 'flank') else 'GB' if n == 'lily' else () if n == 'crown' or 'brass' in n else 'GLB', base='gold', cls='gold', k=.92, scr=.7, patina=.7, close=4, cut=3, met=.45 if n in ('ring', 'key') else .9, **(dict(lo=.08, hi=.35) if n == 'band' else {}))      # 넓고 평평한 판은 통째로 번쩍이지 않게
    def m_steel(s): s.metal('G', base='hinge', cls='hinge', k=.9, scr=.9, patina=.6, close=3, cut=2)
    def m_rivet(s): s.metal((), col='#c79c58', scr=0, patina=.3)
    def m_void(s): n = len(s.P); s.end(np.broadcast_to(hexc('#0d0a09'), (n, 3)).copy(), 0.0, occ=np.zeros(n, F4), hat=0.0)
    def m_mouth(s): c = s.tone(hexc('#2b201d'), .08, 20); s.end(c, 0.0, occ=np.full(len(s.P), .3, F4), hat=.4)
    def m_dial(s):
        """도는 숫자판: 돌아도 어색하지 않게 빛은 넣지 않고 눈금만 새긴다"""
        s.BLOT = .05; s.metal((), base='gold', scr=.7, patina=.5, met=.45); del s.BLOT; q = (s.P - A(DC, F4)) @ A(DR, F4); r = np.hypot(q[:, 0], q[:, 1]); a = np.arctan2(q[:, 0], q[:, 1]); on = smooth(.052, .048, q[:, 2]) * smooth(.30, .55, s.N @ A(DN, F4)); g = np.zeros(len(r), F4)
        for n, r0, w in ((100, .162, .0011), (20, .150, .0016), (10, .140, .0021)): k = np.abs(((a / TAU * n + .5) % 1) - .5) / n * TAU * r; g = np.maximum(g, line(k, w) * smooth(r0 - .001, r0 + .001, r) * smooth(.1845, .1825, r))
        g = np.maximum(g, line(r - .1835, .0012)); s.redo(lambda c: mixc(mixc(c, c * .84, on * smooth(.136, .139, r)), INK, g * on * .92))
    # ── 몸 ──
    def m_flesh(s): s.hide('GLB', 0, base='flesh', cls='flesh', close=4, cut=3, scr=.2, lo=.15, hi=.55); s.redo(lambda c: mixc(c, hexc('#3a2c25'), smooth(.62, .16, s.AO) * .55))
    def m_belly(s): s.around(); s.hide('GLB', 0, base='belly', cls='belly', close=4, cut=3, scr=.4, lo=.06, hi=.30)
    def m_iron(s): s.around(); s.metal('GLB', base='iron', cls='iron', k=.9, met=.5, scr=.8, patina=.5, close=4, cut=3, lo=.10, hi=.40)
    def m_neck(s): s.metal('LG', col='#4b494f', cls='iron', k=.8, met=.5, scr=.5, patina=.5, close=4, cut=3)
    def m_dark(s): c = s.tone(hexc('#332c2a'), .10, 24); s.end(s.grime(c, .6, .8), .2, hat=.7)
    def m_claw(s): c = s.tone(hexc('#cdbb98'), .07, 30); t = clamp((s.P[:, 1] - .005) / .07); c = mixc(c, hexc('#7d6a55'), smooth(.55, 1.0, t) * .6); s.end(s.wear(s.grime(c, .6, .8), .3), 0.0)
    def m_skull(s):
        p = s.P
        if s.p.name == 'skull': e = np.interp(p[:, 1], _BK[:, 1], _BK[:, 0]); f = np.maximum(smooth(-.004, .004, p[:, 2] - e), smooth(.118, .108, np.abs(p[:, 0])) * smooth(.86, .87, p[:, 1])); s.sec = dict(G=f, L=1 - f)
        elif s.p.name == 'jaw': f = smooth(.50, .62, s.N[:, 2]); s.sec = dict(G=f, L=1 - f)
        else: f = smooth(-.05, .05, s.N[:, 2] - s.N[:, 0] * 1.15); s.sec = dict(G=f, L=1 - f)
        s.metal('GL', base='iron', cls='iron', k=.95, met=.8, scr=.6, patina=.5, close=4, cut=2, lo=.05, hi=.25)
    def m_eye(s):
        c0, n = eyeframe(); n = norm(n * (.62, 1, 1) + (0, 0, .28)); r = np.linalg.norm(np.cross(s.P - A(c0 - n * .014, F4), A(n, F4)), axis=1) / .050; c = mixc(np.broadcast_to(hexc('#5a2c0c'), (len(r), 3)).copy(), hexc('#c8761a'), smooth(1.0, .72, r)); c = mixc(c, hexc('#ffb640'), smooth(.80, .42, r)); c = mixc(c, hexc('#fff6da'), smooth(.42, .28, r)); s.end(c, 0.0, occ=np.ones(len(r), F4), hat=0.0, glow=smooth(1.05, .5, r))
_BK = A(BEAK)[::-1]
