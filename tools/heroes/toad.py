"""풀무 두꺼비: 가죽 풀무 몸통, 놋쇠 머리판, 압력계 눈, 구리 포신 입.
치수는 설정화(toad_turn.png)에서 쟀다: 1단위 = 560화소, 발바닥이 y=0, 머리가 +Z. 세 그림 모두 눈높이 EYE에서 본 것이라 앞으로 나온 곳은 조금 낮고 크게 그려져 있다 (View).
풀무(bellows)는 아래 테(toad)에 앉은 채 세로로 늘었다 줄고, 머리판(top)과 그 위의 것들이 풀무의 위 끝을 따라간다. 뼈대는 없다 (NODES)"""
import copy, os
from kit import *
from machine import *
from atlas import Part, sample
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', 'toad_turn.png').replace('\\', '/')
HEIGHT = .98
EYE, FAR, UP = .98, 10.0, 560.0                # 도면을 그린 눈높이와 거리, 1단위의 화소
I3, MIR, PI = np.eye(3), A((-1.0, 1, 1)), math.pi
rad = math.radians


# ───────────────────────── 몸통의 둘레 ─────────────────────────
def oval(th, X, Zf, Zb, z0):
    """위에서 본 둘레. th: 정면 0, 왼쪽(+x) π/2. 앞이 조금 네모지다"""
    c, q = np.cos(th), np.sin(th); e = 2 / (2.15 + .15 * c); f = lambda v: np.sign(v) * np.abs(v) ** e
    return X * f(q), z0 + np.where(c > 0, Zf - z0, z0 - Zb) * f(c)
LIPY = A([(-.325, .776), (-.3, .7695), (-.2, .7455), (-.1, .7235), (0, .7035), (.1, .688), (.2, .671), (.3, .659), (.4, .6525), (.47, .654)])
def lipy(z): return curve1(LIPY, z)             # 머리판 테의 가운데 높이: 뒤로 갈수록 들린다
# 주름의 능선마다: (아래에서 잰 비율, 반너비, 앞, 뒤). 골은 VAL
FOLD = A([(0, .420, .475, -.425), (.067, .455, .546, -.484), (.204, .480, .577, -.513), (.357, .496, .572, -.504), (.511, .479, .545, -.473), (.669, .452, .505, -.427), (.812, .420, .470, -.377), (.944, .392, .452, -.322), (1, .370, .432, -.295)])
VAL = (0, .124, .283, .440, .596, .739, .882, 1); DEEP = .035
H0, A0, N0, NF = A((.462, .235, .147)), A((.394, .100, .240)), norm((.95, 0, .31)), norm((.975, .02, .22))      # 앞다리: 엉덩이, 발목, 엉덩이 축, 몸에 붙는 판의 축
H1, A1, N1 = A((.480, .259, -.191)), A((.455, .126, -.277)), norm((.965, -.07, -.25))   # 뒷다리
SEAT = ((H0 - NF * .068, NF, .090, .135), (H1 - N1 * .078, N1, .110, .115), (A((0, .6050, .4600)), A((0, 0, 1.0)), .132, .045))      # 엉덩이 판과 포신 뿌리가 앉는 자리: (가운데, 법선, 반지름, 둘레가 풀리는 너비)
def press(P):
    """다리와 포신이 붙는 곳은 가죽도 테도 판판하게 눌린다"""
    s = np.where(P[..., :1] < 0, -1.0, 1.0); Q = P * np.concatenate([s, np.ones_like(s), np.ones_like(s)], -1)
    for O, n, R, w in SEAT: q = Q - O; h = q @ n; r = np.linalg.norm(q - h[..., None] * n, axis=-1); Q = Q - (smax(h, np.zeros_like(h), .015) * (1 - smooth(R * .92, R + w, r)))[..., None] * n
    return Q * np.concatenate([s, np.ones_like(s), np.ones_like(s)], -1)
def body(th, t, d=0.0):
    """풀무의 겉면. t: 아래 0, 위 1, d: 안으로 들어간 깊이"""
    th, t, d = np.broadcast_arrays(A(th, float), A(t, float), A(d, float)); k = curve1(FOLD, t); z0 = lerp(.03, .0685, t); x, z = oval(th, k[..., 0] - d, k[..., 1] - d, k[..., 2] + d, z0)
    top = lipy(oval(th, .370, .432, -.295, .0685)[1]) - .016; return press(np.stack([x, lerp(.1985 - .0095 * np.cos(th), top, t), z], -1))
# 띠의 길: 도면의 옆모습에서 잰 (높이, 앞뒤 자리)
ROAD = (A([(.205, .232), (.232, .2430), (.268, .2495), (.320, .250), (.376, .242), (.447, .2245), (.517, .202), (.597, .181), (.660, .166)]), A([(.215, -.321), (.256, -.336), (.295, -.342), (.343, -.336), (.397, -.318), (.464, -.289), (.530, -.259), (.593, -.2305), (.661, -.2015), (.722, -.1815), (.76, -.170)]))
def road(tab, t):
    a, b = np.full_like(t, .3), np.full_like(t, PI - .2)
    for _ in range(36): m = (a + b) / 2; p = body(m, t); f = p[..., 2] > curve1(tab, p[..., 1]); a, b = np.where(f, m, a), np.where(f, b, m)
    return (a + b) / 2
TT = np.linspace(0, 1, 60); PATH = [road(k, TT) for k in ROAD]
def side(t, back=False): return np.interp(A(t, float), TT, PATH[int(back)])      # 띠가 지나는 각
MARK = {}
def mark(k, p, n, r, h, seg=16): MARK.setdefault(k, []).append((A(p, float), r, norm(A(n, float)))); return stud(p, n, r, h, seg)
def body_n(th, t, e=2e-3): return norm(np.cross(body(th + e, t) - body(th - e, t), body(th, t + e) - body(th, t - e)))


# ───────────────────────── 풀무 ─────────────────────────
def leather():
    """일곱 겹 주름. 띠 아래에서 넷으로 나눠 펼친다. attr: ft 높이 비율, fa 각, fk 겹의 자리(정수가 골, 반정수가 능선)"""
    rows = []
    for i in range(7):
        a, b, c = VAL[i], FOLD[i + 1, 0], VAL[i + 1]; da, dc = DEEP * (i > 0), DEEP * (i < 6)
        rows += [(lerp(a, b, k), da * (1 - k), i + k / 2) for k in (0, .07, .30, .62, .90)] + [(b, .0016, i + .5)] + [(lerp(b, c, k), dc * k, i + .5 + k / 2) for k in (.10, .38, .70, .93)]
    rows.append((1, 0, 7)); T, D, K = A(rows).T; out = []; F, B = side(T), side(T, True)
    for a, b, n in ((-F, F, 56), (F, B, 28), (B, TAU - B, 40), (-B, -F, 28)):
        u = np.linspace(0, 1, n + 1); th = a[:, None] + (b - a)[:, None] * u; t = np.broadcast_to(T[:, None], th.shape); w = np.minimum(np.abs(np.abs((th + PI) % TAU - PI) - F[:, None]), np.abs(np.abs((th + PI) % TAU - PI) - B[:, None])) * .46
        q = np.stack([np.cos(th), np.sin(th), np.broadcast_to(np.round(K)[:, None], th.shape)], -1).reshape(-1, 3); j = (fbm(q * A((2.2, 2.2, 3.7)), 1.0, 3, 2).reshape(th.shape) - .5) * 2      # 겹마다 조금씩 다른 굴곡
        pin = np.exp(-(w / .034) ** 2); v = np.abs(K - np.round(K))[:, None] * 2; g = smooth(0, .06, T)[:, None] * smooth(1, .95, T)[:, None]         # pin: 띠에 눌린 곳, v: 골 0 능선 1
        P = body(th, t + j * .0055 * g, D[:, None] * (1 + .30 * j) + g * (pin * (.010 * v + .020 * (1 - v)) - j * .0035)); m = grid(P); m.attr.update(ft=t.ravel(), fa=th.ravel(), fk=np.broadcast_to(K[:, None], th.shape).ravel()); out.append(m)
    return join(out)
def straps():
    """옆구리의 놋쇠 띠 둘 (왼쪽). 못은 도면의 옆모습에서 잰 높이"""
    S, R = [], []
    for back, tt, w in ((False, (.913, .722, .541, .360, .173), .0285), (True, (.929, .786, .643, .500, .351, .188), .0270)):
        t = np.linspace(.992, -.055, 42); th = side(np.maximum(t, 0), back); n = body_n(th, np.maximum(t, .04)); S.append(strap(body(th, t) + n * (.0015 - .018 * (1 - smooth(0, .042, t)))[:, None], n, w, .0135, .0, e=6, n=16)); S[-1].attr['sk'] = np.full(len(S[-1].v), float(back))
        for q in tt: h = side(q, back); m = body_n(h, q); R.append(mark('strap', body(h, q) + m * .0140, m, .0150, .0105, 18))
    return S, R


# ───────────────────────── 아래 그릇 ─────────────────────────
RIM = [(.4130, .4740, -.4240, .1855, .2045), (.4245, .4860, -.4335, .1965, .2155), (.4335, .4950, -.4425, .1970, .2160), (.4380, .4990, -.4465, .1905, .2095), (.4375, .4985, -.4460, .1875, .2065), (.4340, .4950, -.4425, .1850, .2040), (.3935, .4390, -.3960, .1460, .1595), (.3900, .4350, -.3925, .1405, .1540), (.3820, .4260, -.3845, .1390, .1525),
       (.374, .417, -.377, .1340, .1470), (.350, .385, -.350, .1200, .1310), (.300, .330, -.300, .1065, .1150), (.230, .250, -.225, .0960, .1010), (.140, .150, -.130, .0905, .0925), (.050, .060, -.030, .0890, .0900)]
def rim(th, r):
    X, Zf, Zb, yf, yb = r; x, z = oval(th, X, Zf, Zb, .025); return press(np.stack([x, lerp(yb, yf, (1 + np.cos(th)) / 2), z], -1))
def bowl():
    th = np.linspace(0, TAU, 132, endpoint=False); Q = [rim(th, r) for r in RIM]; m = join([grid(np.stack(Q), closed_u=True).flip(), fan(Q[-1], Q[-1].mean(0), flip=True)]); m = sharp(weld(m), 24)
    R = []
    for a in [rad(d * k) for d in (0, 14.8, 33, 54, 73, 91.5, 110, 128.5, 147, 164, 180) for k in ((1,) if d in (0, 180) else (1, -1))]:
        f = lambda a, k: rim(A([a]), [lerp(p, q, k) for p, q in zip(RIM[5], RIM[6])])[0]
        n = norm(np.cross(f(a, .4) - f(a, .6), f(a + .01, .5) - f(a - .01, .5))); c = f(a, .5); n = n if n @ (c - A((0, c[1] - .02, .025))) > 0 else -n; R.append(mark('bowl', c - n * .001, n, .0125, .0070))
    i = rim(th, RIM[0]); lid = fan(i, i.mean(0) + (0, .004, 0)); return m, R, lid


# ───────────────────────── 머리판 ─────────────────────────
DX, DZ, DC, TOP = .384, .3705, .0725, .8975
def dome(th, s):
    """둥근 머리판. s: 꼭대기 0, 둘레 1"""
    x, z = np.sin(th), np.cos(th); y = lipy(DC + DZ * z) + .017; q = 1.5 - .2 * z; return np.stack([DX * x * s, y + (TOP - y) * np.maximum(1 - s * s, 0) ** (1 / q), DC + DZ * z * s], -1)
def dome_at(x, z): th = np.arctan2(x / DX, (z - DC) / DZ); s = np.hypot(x / DX, (z - DC) / DZ); return dome(A(th, float), A(s, float))
def dome_n(p, e=2e-3):
    f = lambda x, z: dome_at(x, z); return norm(np.cross(f(p[0], p[2] + e) - f(p[0], p[2] - e), f(p[0] + e, p[2]) - f(p[0] - e, p[2])))
def headplate():
    th = np.linspace(0, TAU, 112, endpoint=False); s = np.sin(np.linspace(0, 1, 34)[1:] * PI / 2); P = dome(th[None], s[:, None]); m = join([grid(P, closed_u=True).flip(), fan(P[0], (0, TOP, DC))]); q = np.vstack([dome(A(.6), s)[None][0]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([[(0, TOP, DC)], q]), axis=0), axis=1))]
    a = np.arctan2(m.v[:, 0] / DX, (m.v[:, 2] - DC) / DZ); r = np.interp(np.hypot(m.v[:, 0] / DX, (m.v[:, 2] - DC) / DZ), np.r_[0, s], L); m = weld(m); a = np.arctan2(m.v[:, 0] / DX, (m.v[:, 2] - DC) / DZ); r = np.interp(np.hypot(m.v[:, 0] / DX, (m.v[:, 2] - DC) / DZ), np.r_[0, s], L)
    m.uv = np.stack([np.sin(a) * r, np.cos(a) * r], 1)[m.f]; return m          # 꼭대기에서 고르게 펼친 원판
RIV = (13, 50, 82, 108, 137, 166)
def dome_x(z, y):
    """옆모습의 (z, y)에 놓인 머리판 위의 점 (왼쪽)"""
    a, b = 0.0, DX * math.sqrt(max(1 - ((z - DC) / DZ) ** 2, 0)) - 1e-6
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if dome_at(m, z)[1] > y else (a, m)
    return dome_at((a + b) / 2, z)
SEAM = A([(-.065, .735), (-.055, .765), (-.03, .810), (.010, .850), (.06, .873), (.115, .886)])      # 머리판의 이음선: 도면의 옆모습 (z, y)
def domerivets():
    o = []
    for d in RIV:
        for s in (1, -1): p = dome(A(rad(d * s)), A(.953)); n = dome_n(p); o.append(mark('dome', p - n * .001, n, .0125, .0085))
    for z, y in ((-.0595, .791), (-.0235, .8365), (.018, .8665), (.0625, .885)):        # 이음선을 따라 박은 작은 못
        for s in (1, -1): p = dome_x(z, y) * (s, 1, 1); n = dome_n(p); o.append(mark('dome', p - n * .001, n, .0080, .0050, 10))
    return o
def lip():
    th = np.linspace(0, TAU, 120, endpoint=False); x, z = oval(th, .3965, .4545, -.3075, .0685); P = np.stack([x, lipy(z), z], 1); T = norm(np.roll(P, -1, 0) - np.roll(P, 1, 0)); N = norm(np.cross((0, 1.0, 0), T)); U = np.cross(T, N)
    return sweep(P, .0135, .0245, sec=ellipse(20, 5), closed=True, fr=(T, N, U))
def under(): th = np.linspace(0, TAU, 96, endpoint=False); x, z = oval(th, .389, .447, -.300, .0685); P = np.stack([x, lipy(z) - .012, z], 1); return fan(P, P.mean(0), flip=True)
def bandf(a, b, d=0.0): x, z = oval(A(a, float) / .39, .4050 + d, .4630 + d, -.31, .0685); return np.stack([x, A(b, float), z], -1)
def band():
    """입을 받치는 앞 띠: 가운데가 포신을 감싸며 넓어진다"""
    H = [(0, .6645), (.15, .6640), (.25, .6680), (.34, .6745), (.400, .6840), (.427, .6850), (.445, .6770), (.4525, .6620), (.450, .6460), (.438, .6340), (.418, .6270), (.34, .6160), (.28, .6100), (.22, .6040), (.182, .5980), (.158, .5880), (.143, .5720), (.133, .5520), (.120, .5320), (.090, .5160), (0, .5100)]
    H = A(H); q = spline(np.c_[H, np.zeros(len(H))], 400)[:, :2]; k = int(np.argmax(q[:, 0])); half = lambda c, u: np.stack([np.interp(u, np.linspace(0, 1, len(c)), c[:, i]) for i in (0, 1)], 1); u = np.sin(np.linspace(0, PI / 2, 58)) ** .8
    ln = lambda c: resample(np.c_[c, np.zeros(len(c))], 300)[:, :2]; T, B = half(ln(q[:k + 1]), u), half(ln(q[k:][::-1]), u); T, B = (np.vstack([(c * (-1, 1))[:0:-1], c]) for c in (T, B)); h = np.linalg.norm(T - B, axis=1); r = .0085
    V = [np.zeros_like(h)] + [np.minimum(o, h * x) for o, x in ((.0009, .06), (.0034, .16), (r, .30))] + [h * x for x in (.42, .58)] + [h - np.minimum(o, h * x) for o, x in ((r, .30), (.0034, .16), (.0009, .06))] + [h]; W = np.stack([B + norm(T - B + 1e-9) * v[:, None] for v in V]); ed = seg_dist(W.reshape(-1, 2), np.vstack([B, T[::-1]])).reshape(W.shape[:2]); a, b = W[..., 0], W[..., 1]
    w = bandf(a, b); o = norm(bandf(a, b, .01) - w); k = clamp(ed / r); f1, f2 = grid(w + o * (.0215 * np.sqrt(np.maximum(1 - (1 - k) ** 2, 0)))[..., None]), grid(w)
    for m, x in ((f1, 0), (f2, 1.0)): m.uv = (W.reshape(-1, 2) + (x, 0))[m.f]; m.attr.update(ed=ed.ravel(), pa=a.ravel(), pb=b.ravel())
    f2.flip()
    m = weld(join([f1, f2]), 2e-6)
    R = [mark('band', bandf(s * a, b, .0212), norm(bandf(s * a, b, .03) - bandf(s * a, b, 0)), r, r * .67) for a, b, r in ((.4265, .6555, .0125), (.1190, .6170, .0070)) for s in (1, -1)]
    return m, R
MOUTH = A((0, .5435, 0))
def barrel():
    """나팔 모양 포신과 못 박은 고리, 그을린 속"""
    o = turned([(.0800, .5000), (.0880, .5015), (.0925, .5050), (.0935, .5100), (.0935, .5530), (.0920, .5575), (.0870, .5595), (.0850, .5620), (.0846, .5800), (.0852, .6050), (.0880, .6290), (.0935, .6500), (.1010, .6640), (.1075, .6690), (.1135, .6730), (.1168, .6810), (.1178, .6920), (.1165, .7040), (.1125, .7140), (.1060, .7205), (.0995, .7215), (.0950, .7185), (.0925, .7110)], MOUTH, Z1, 64, 40)
    i = turned([(.0935, .7125), (.0900, .6950), (.0835, .6700), (.0745, .6380), (.0670, .6100), (.0625, .5850), (.0610, .5600), (.0605, .5200), (0, .5195)], MOUTH, Z1, 56)
    R = [mark('barrel', MOUTH + A((math.cos(a), math.sin(a), 0)) * .0930 + (0, 0, .5315), A((math.cos(a), math.sin(a), 0)), .0078, .0055, 12) for a in (np.arange(12) + .5) / 12 * TAU]; return o, i, R
def joint(): return turned([(.1130, .4300), (.1115, .4520), (.1060, .4740), (.0985, .4920), (.0900, .5030), (.0830, .5075), (.0815, .5150), (.0815, .5900)], MOUTH, Z1, 56)

# 바람통과 관, 밸브, 마개
BOX, BAX = A((.166, 0, -.178)), norm((.15, 1.0, -.24)); VAL0, VAX = A((-.153, 0, -.146)), norm((-.32, .90, -.28)); CAP = A((0, .8925, .006))
BOX[1], VAL0[1] = dome_at(BOX[0], BOX[2])[1] - .009, dome_at(VAL0[0], VAL0[2])[1] - .003; HUB = VAL0 + VAX * .0920
def ventbox():
    """세로 구멍이 뚫린 바람통과 굽은 관"""
    b = basis(BAX, (0, 0, -1.0)); X, Y, Z = b.T; O, V, R = [], [], []; r = .0715      # Y: 뒤쪽, Z: 위
    f = lambda a, h: BOX + np.expand_dims(np.sin(A(a, float) / r), -1) * X * r + np.expand_dims(np.cos(A(a, float) / r), -1) * Y * r + np.expand_dims(A(h, float), -1) * Z
    holes = []
    for a in (-77, -49, -21, 7, 35, 63): t = np.linspace(0, PI, 7); c = rad(a) * r; q = np.vstack([np.c_[c + np.cos(t) * .0082, .0755 + np.sin(t) * .0082], np.c_[c - np.cos(t) * .0082, .0310 - np.sin(t) * .0082]]); holes.append(outline(q, .0055))
    w = PI * r + .001; O.append(panel(f, outline([(-w, .004), (w, .004), (w, .106), (-w, .106)], .012), th=.0055, off=-.0055, h=.018, r=.002, holes=holes, keep=True, flip=False)); V.append(turned([(.0615, .006), (.0615, .104)], BOX, BAX, 30))
    for q in holes: O.append(sweep(f(q[:, 0], q[:, 1]) + 0, .0020, n=6, closed=True))
    O.append(turned([(.082, -.020), (.0895, -.012), (.0905, .001), (.0890, .0055), (.0850, .0075), (.0745, .0080), (.0735, .0105)], BOX, BAX, 48, 40)); O.append(turned([(.0700, .0980), (.0765, .0985), (.0795, .1010), (.0800, .1045), (.0800, .1190), (.0785, .1228), (.0745, .1248), (.0715, .1243), (.0700, .1258), (.0400, .1290), (0, .1300)], BOX, BAX, 48, 34))
    R += [stud(BOX + (X * math.sin(a) + Y * math.cos(a)) * .0812 + Z * .0070, Z, .0038, .0028, 10) for a in np.arange(12) / 12 * TAU]
    d = norm(A((-1.0, .02, -.10))); p0 = BOX + Z * .066 + d * .060; e = A((.020, 0, -.222)); e[1] = dome_at(e[0], e[2])[1]; n = norm(dome_n(e) + (0, .8, 0)); c = p0 + d * .066; c = A((e[0] + n[0] * .055, c[1], c[2] - .012))
    path = spline([p0, p0 + d * .035, lerp(p0 + d * .035, c, .7), c + (.004, -.004, 0), lerp(c, e, .30) + (-.002, .004, 0), lerp(c, e, .65), e], 40); O.append(sweep(path, .0162, n=18)); O.append(turned([(.016, -.002), (.0235, .0), (.0245, .004), (.0245, .010), (.0220, .013), (.0165, .0135)], p0 + d * .0085, d, 24, 40))
    O.append(turned([(.036, -.010), (.0375, -.004), (.0375, .0045), (.0350, .0070), (.0210, .0075), (.0200, .0115), (.0155, .0125)], e, n, 30, 40)); b2 = basis(n); R += [stud(e + (b2[:, 0] * math.cos(a) + b2[:, 1] * math.sin(a)) * .0285 + n * .0068, n, .0032, .0024, 8) for a in np.arange(7) / 7 * TAU]
    return O, V, R
def valve():
    m = [turned([(.040, -.012), (.0420, -.006), (.0420, .0040), (.0395, .0070), (.0275, .0078), (.0255, .0110), (.0240, .0140), (.0235, .0520), (.0262, .0530), (.0265, .0560), (.0265, .0640), (.0245, .0670), (.0150, .0690), (.0110, .0715), (.0098, .0740), (.0098, .0800), (.0130, .0815), (.0130, .0850), (.0090, .0870), (.0085, .0950)], VAL0, VAX, 32, 40)]
    b = basis(VAX); return m, [stud(VAL0 + (b[:, 0] * math.cos(a) + b[:, 1] * math.sin(a)) * .0335 + VAX * .0066, VAX, .0040, .0030, 10) for a in np.arange(8) / 8 * TAU]
def wheel():
    b = basis(VAX); a = np.arange(56) / 56 * TAU; p = lambda t, r, h=0.0: HUB + np.expand_dims(np.cos(t) * r, -1) * b[:, 0] + np.expand_dims(np.sin(t) * r, -1) * b[:, 1] + VAX * h
    o = [sweep(p(a, .0475), .0078, n=12, closed=True)]
    for k in range(4): t = k / 4 * TAU + .5; o.append(sweep(spline([p(A(t), .006, -.004), p(A(t + .10), .026, -.0055), p(A(t), .0475, 0)], 9), np.linspace(.0062, .0048, 9), .0040, n=10))
    o.append(turned([(.0110, -.010), (.0128, -.008), (.0128, .0030), (.0105, .0062), (.0070, .0068), (.0062, .0100), (.0035, .0115), (0, .0118)], HUB, VAX, 20, 40)); return o
def filler(): return turned([(.0600, -.0120), (.0625, -.0060), (.0625, .0080), (.0605, .0115), (.0390, .0125), (.0380, .0150), (.0380, .0250), (.0355, .0285), (.0205, .0295), (.0185, .0330), (.0185, .0500), (.0215, .0550), (.0560, .0560), (.0610, .0580), (.0630, .0620), (.0632, .0770), (.0615, .0830), (.0570, .0860), (.0500, .0868), (.0470, .0855), (0, .0870)], CAP, (0, 1.0, 0), 60, 34)


# ───────────────────────── 압력계 눈 ─────────────────────────
EN = norm((math.sin(rad(17)) * math.cos(rad(17)), math.sin(rad(17)), math.cos(rad(17)) * math.cos(rad(17)))); ER = basis(EN); FACE = .050; EC = A((.217, .853, .3416)) - EN * .082      # 문자판의 법선, 눈꺼풀이 도는 공의 가운데(문자판에서 FACE만큼 뒤)
LIDR, LIDE, LIDS = .111, rad(19), rad(119)                 # 눈꺼풀 겉의 반지름, 쉴 때 아래 끝의 각, 감싸는 각
eye_ = lambda m: m.xf(ER, EC)
def gauge():
    """놋쇠 통, 구리 뒤통, 문자판"""
    h = turned([(.1165, -.0040), (.1185, -.0010), (.1185, .0040), (.1165, .0070), (.1165, .0360), (.1180, .0390), (.1225, .0420), (.1245, .0480), (.1248, .0660), (.1235, .0740), (.1200, .0795), (.1150, .0820), (.1105, .0815), (.1085, .0785), (.1070, .0790), (.1045, .0785), (.1020, .0750), (.1008, .0690), (.1008, .0440)], (0, 0, 0), Z1, 64, 40)
    P = []; a = np.linspace(0, TAU, 56, endpoint=False)
    for z, r, y in ((0, .1160, 0), (-.030, .1130, .001), (-.060, .1035, .004), (-.085, .0890, .008), (-.105, .0710, .013), (-.122, .0490, .018), (-.133, .0260, .021), (-.1365, .0080, .022)): P.append(np.stack([np.cos(a) * r, np.sin(a) * r + y, np.full(56, z)], 1))
    c = join([grid(np.stack(P), closed_u=True).flip(), fan(P[-1], P[-1].mean(0), flip=True)]); d = turned([(.1035, FACE - .0045), (.0945, FACE - .0045), (.0940, FACE), (.0930, FACE + .0012), (.0600, FACE + .0012), (0, FACE + .0012)], (0, 0, 0), Z1, 64, 30); B = []
    for t, r, k in ((117, .0290, 1.60), (48, .0225, 1.35), (0, .0240, .70), (180, .0240, 1.0), (312, .0215, 1.55)): n = A((math.cos(rad(t)), math.sin(rad(t)), 0)); B.append(turned([(r, -.004), (r, .0085 * k), (r * .97, .0105 * k), (r * .80, .0110 * k), (r * .78, .0165 * k), (r * .70, .0185 * k), (0, .0190 * k)], n * .1155 + (0, 0, .0370), n, 26, 40))
    return eye_(h), eye_(weld(c)), eye_(d), [eye_(m) for m in B]
def lid():
    """공 껍질의 한 조각. 제 x축으로 돌면 유리 앞을 스치며 내려온다"""
    ps, ph = np.linspace(LIDE, LIDE + LIDS, 19), np.linspace(-rad(85), rad(85), 27); f = lambda r, s: np.stack(np.broadcast_arrays(np.sin(ph) * r, np.cos(ph) * np.sin(s) * r, np.cos(ph) * np.cos(s) * r), -1)
    P = np.stack([f(LIDR, s) for s in ps]); m = shell(P, .0040); e = sweep(f(LIDR - .0014, LIDE - .004), .0033, n=8, cap=(True, True)); return eye_(m), eye_(e)
def needle():
    """바늘과 가운데 꼭지. 쉴 때 바깥 위를 가리킨다"""
    a = rad(31); z = FACE + .0060; q = [(-.0200, -.0042), (-.0200, .0042), (0, .0058), (.060, .0038), (.0765, 0), (.060, -.0038), (0, -.0058)]; m = slab(outline(q, .006), .0030, .0008, 2); m.xf(rot('z', a), (0, 0, z)); h = turned([(.0125, -.003), (.0128, .0040), (.0120, .0075), (.0095, .0105), (.0055, .0125), (0, .0130)], (0, 0, z), Z1, 24); return eye_(m), eye_(h)


# ───────────────────────── 다리 ─────────────────────────
C0, C1 = A((.371, 0, .278)), A((.455, 0, -.262)); 
# 발가락: (방향, 끝까지의 거리, 반너비, 높이, 놋쇠 코의 길이). 마지막은 고무가 없는 뒤꿈치
TOE0 = ((-4, .205, .0510, .0610, .0800), (72, .168, .0465, .0570, .0660), (-108, .162, .0450, .0550, .0640)); TOE1 = ((14, .195, .0490, .0590, .0800), (85, .170, .0470, .0570, .0650), (-74, .145, .0430, .0530, .0600), (196, .150, .0500, .0600, .0760))
def screw(c, n, r, up, h=.0100, slot=.0050):
    """일자 홈이 난 나사 머리: 반달 둘. up: 홈의 방향"""
    b = basis(n, np.cross(up, n)); o = []
    for s in (1, -1): t = np.linspace(math.asin(slot / r), PI - math.asin(slot / r), 22); q = np.stack([np.cos(t) * r, s * np.sin(t) * r], 1); o.append(slab(outline(q, .005), h, .0022, 3).xf(b, A(c, float)))
    return o
def leg0():
    d = norm(A0 - H0); L = np.linalg.norm(A0 - H0); o = [turned([(.0600, -.0720), (.0850, -.0720), (.0880, -.0690), (.0888, -.0650), (.0888, -.0500), (.0870, -.0460), (.0830, -.0440), (.0680, -.0435), (.0675, -.0370), (.0715, -.0360), (.0732, -.0320), (.0734, .0)], H0, NF, 48, 38)]
    t = np.linspace(0, 1, 14); o.append(sweep(H0 + d * (t * (L + .048))[:, None], curve1([(0, .0735), (.45, .0725), (1, .0680)], t), n=44, cap=(1.0, False))); K = H0 + N0 * .0600
    o.append(turned([(.0440, -.010), (.0445, .0065), (.0430, .0115), (.0395, .0130), (.0365, .0125), (.0355, .0095), (.0, .0095)], K, N0, 36, 40)); s = screw(K + N0 * .0090, N0, .0330, (0, .76, .65)); b = H0 + d * (L * .60); q = norm(A((-.25, -.35, -.90)) - d * (A((-.25, -.35, -.90)) @ d)); o.append(turned([(.0200, .055), (.0200, .0830), (.0185, .0860), (.0, .0870)], b, q, 22, 40)); return o, s
def drum(p, c, n): return turned(p, c, n, 56, 38)
def leg1():
    O = H1 - N1 * .045; o = [drum([(.0900, -.0320), (.1060, -.0315), (.1090, -.0285), (.1095, -.0240), (.1095, -.0040), (.1080, .0000), (.1040, .0015), (.0990, .0015), (.0985, .0060), (.1020, .0075), (.1035, .0110), (.1030, .0320), (.1000, .0560), (.0930, .0800), (.0840, .0980), (.0755, .1075), (.0700, .1090), (.0690, .1120), (.0720, .1130), (.0730, .1160), (.0715, .1260), (.0660, .1350), (.0560, .1420), (.0420, .1455), (.0400, .1430), (0, .1430)], O, N1)]
    s = screw(O + N1 * .1420, N1, .0365, (0, .74, -.67)); R = []
    for a in (62, -20, -100, 160, 110): x, y = math.cos(rad(a)), math.sin(rad(a)); b = basis(N1); e = b[:, 0] * x + b[:, 1] * y; n = norm(e * .80 + N1 * .60); R.append(mark('leg1', O + e * .0945 + N1 * .0755, n, .0115, .0070, 14))
    d = norm(A1 - H1); L = np.linalg.norm(A1 - H1); t = np.linspace(0, 1, 12); o.append(sweep(H1 + d * (t * (L + .040))[:, None], curve1([(0, .0480), (.6, .0465), (1, .0440)], t), n=36, cap=(False, False))); return o, s, R
def toe(c, az, L, w, h, n, rub=True, s0=.050):
    """발가락: 놋쇠 코(길이 n), 고무 마디, 고무 바닥. 돌려주는 값: 놋쇠, 고무"""
    a = rad(az); d, e, U = A((math.sin(a), 0, math.cos(a))), A((math.cos(a), 0, -math.sin(a))), A((0, 1.0, 0)); s1 = L - n; u = np.linspace(0, PI, 21); pt = lambda s, ww, hh, y=.0125: c + d * s + np.outer(np.cos(u) * ww, e) + np.outer(y + (hh - y) * np.sin(u) ** .84, U)
    k = lambda q, o: np.where(q > .24, np.maximum(1 - ((np.maximum(q, .24) - .24) / .76) ** 2, 0) ** o, 1 - .085 * ((.24 - np.minimum(q, .24)) / .24) ** 2)
    R = [pt(s1 + .007, w * .80, h * .80), pt(s1 - .0005, w * .85, h * .86)] + [pt(s1 + n * q, w * k(q, .40), .0125 + (h - .0125) * k(q, .56)) for q in np.r_[.0, .05, .14, .24, np.sin(np.linspace(0, PI / 2 - .03, 15))[1:] * .76 + .24]]
    b, r = [face_out(grid(np.stack(R)), c + d * (s1 + n * .4) + U * .02)], []; q = np.r_[0, .12, .24, np.sin(np.linspace(0, PI / 2, 12))[1:] * .76 + .24]; o = [(w * 1.07 * k(x, .40), s1 + (n + .0035) * x) for x in q]; o = [(w * .84, s0 - .006)] + o; o = A(o + [(-x, y) for x, y in o[::-1]])
    r.append(slab(resample(np.c_[o, np.zeros(len(o))], 46, True)[:, :2], .0150, .0040, 3).xf(np.stack([np.cross(d, U), d, U], 1), c))
    if rub: S = np.linspace(s0, s1 + .010, 9); g = 1 + .055 * np.sin(np.linspace(0, PI, 9)); r.append(face_out(grid(np.stack([pt(s, w * .80 * j, h * .84 * j, .006) for s, j in zip(S, g)])), c + d * (s0 + s1) / 2 + U * .02))
    for m in b: m.attr['fp'] = np.ones(len(m.v))
    return b, r
def foot(i):
    H, An, C, T = (H0, A0, C0, TOE0) if i == 0 else (H1, A1, C1, TOE1); a = norm(H - An); U = A((0, 1.0, 0)); B, R, V = [], [], []; ds = [A((math.sin(rad(z[0])), 0, math.cos(rad(z[0])))) for z in T]; C_ = C + U * .001
    for z in T: b, r = toe(C, *z, z[0] != 196); B += b; R += r
    if i:
        f = lambda p: smax(smin(smin(sd_cap(p, An + a * .004, C + U * .054, .0505, .0560), sd_ell(p, C + U * .018, (.070, .046, .072)), .045), smin(sd_cap(p, C + U * .030, C + ds[3] * .078 + U * .026, .042, .037), smin(sd_cap(p, C + U * .030, C + ds[0] * .050 + U * .026, .040, .035), sd_cap(p, C + U * .030, C + ds[1] * .042 + U * .026, .040, .035), .02), .02), .030), .0075 - p[:, 1], .005)
        B.append(turned([(.0480, -.0150), (.0545, -.0140), (.0572, -.0100), (.0572, .0075), (.0552, .0125), (.0490, .0140)], An + a * .010, a, 40, 40)); n = norm((.93, 0, -.37)); c = A((.5010, .1330, -.3080))
        V += [turned([(.0300, -.0440), (.0370, -.0400), (.0375, -.0060), (.0355, -.0015), (.0270, -.0005), (.0255, .0015), (.0255, .0050), (.0235, .0070), (.0180, .0072), (.0165, .0050), (0, .0050)], c, n, 32, 40), turned([(.0280, -.030), (.0290, .012), (.0265, .0150), (0, .0160)], An - n * .046 + a * .008, -n, 24, 40)]
    else:
        f = lambda p: smax(smin(smin(sd_cap(p, An + a * .002, C + U * .056, .0725, .0660), sd_ell(p, C + U * .020, (.080, .048, .082)), .045), smin(sd_cap(p, C + U * .032, C + ds[0] * .062 + U * .027, .042, .037), smin(sd_cap(p, C + U * .032, C + ds[1] * .046 + U * .027, .042, .036), sd_cap(p, C + U * .032, C + ds[2] * .044 + U * .027, .042, .036), .02), .02), .030), .0075 - p[:, 1], .005)
        B.append(turned([(.0670, -.0150), (.0750, -.0145), (.0785, -.0110), (.0790, -.0060), (.0790, .0070), (.0770, .0120), (.0720, .0145), (.0660, .0145)], An, a, 48, 40))
    # 발목의 고리에서 판판하게 끝난다
    m = sdf_mesh(lambda p: smax(f(p), (p - An) @ a - (.002 if i == 0 else .012), .004), (C[0] - .15, -.002, C[2] - .15), (C[0] + .15, max(An[1] + .06, .14), C[2] + .16), .0095); m.uv = None; m.attr['fp'] = np.full(len(m.v), 2.0); B.append(m)
    for az, y in (((26, .058), (-56, .058), (150, .055)) if i == 0 else ()):        # 못: 발등의 겉면에 되쏜다
        t = A((math.sin(rad(az)), 0, math.cos(rad(az)))); lo, hi = 0.0, .16; o = lerp(An, C, .45) * (1, 0, 1) + U * y
        for _ in range(30): s = (lo + hi) / 2; lo, hi = (s, hi) if f((o + t * s)[None])[0] < 0 else (lo, s)
        p = o + t * lo; g = grad(f, p[None], 1e-3)[0]; V.append(mark('foot0', p - g * .001, g, .0095, .0058, 14))
    a_ = np.linspace(0, TAU, 40, endpoint=False); R.append(slab(np.stack([C[0] + np.cos(a_) * (.0790 if i else .0880), -(C[2] + np.sin(a_) * (.0790 if i else .0880))], 1), .0150, .0040, 3).xf(np.stack([(1.0, 0, 0), (0, 0, -1.0), (0, 1.0, 0)], 1), (0, 0, 0))); return B, R, V


# ───────────────────────── 조각 ─────────────────────────
TOPC, BELC = A((0, .6930, .0685)), A((0, .1980, .0300)); BARC, NEC = MOUTH + (0, 0, .5000), EC + EN * (FACE + .0060)
NODES = {'toad': (A((0, 0, 0.)), I3), 'bellows': (BELC, I3), 'top': (TOPC, I3), 'barrel': (BARC, I3), 'cap': (CAP, I3), 'wheel': (HUB, basis(VAX))}
for k_, c_, r_ in (('eyeL', EC, ER), ('lidL', EC, ER), ('needleL', NEC, ER), ('leg0L', H0, None), ('leg1L', H1, None), ('foot0L', A0, None), ('foot1L', A1, None)):
    NODES[k_] = (c_, I3 if r_ is None else r_); NODES[k_[:-1] + 'R'] = (c_ * MIR, I3 if r_ is None else basis(EN * MIR))

def parts():
    P = []
    def add(name, m, mat, node='toad', **o): p = Part(name, join(m) if isinstance(m, list) else m, mat, **o); p.node = node; P.append(p); return p
    m, r, i = bowl(); add('bowl', m, 'bowl', dens=.62, lw=.9); add('bowlriv', r, 'riv', dens=.6, lw=.35); add('floor', i, 'dark', dens=.2, lw=0)
    add('hide', leather(), 'hide', 'bellows', dens=.86, lw=.85); s, r = straps(); add('strap', s, 'strap', 'bellows', mirror=True, dens=1.0, lw=.8); add('strapriv', r, 'riv', 'bellows', mirror=True, dens=.8, lw=.4)
    add('dome', headplate(), 'dome', 'top', dens=1.0); add('domeriv', domerivets(), 'riv', 'top', dens=.8, lw=.4); add('lip', lip(), 'lip', 'top', dens=.9, lw=.8); add('under', under(), 'dark', 'top', dens=.2, lw=0); m, r = band(); add('band', m, 'band', 'top', dens=1.05, lw=.9, bdens=.1); add('bandriv', r, 'riv', 'top', dens=.8, lw=.4); add('joint', joint(), 'boot', 'top', dens=.7, lw=.7)
    o, i, r = barrel(); add('barrel', o, 'copper', 'barrel', dens=1.1); add('throat', i, 'soot', 'barrel', dens=.8, lw=0); add('barrelriv', r, 'riv', 'barrel', dens=.7, lw=.35)
    o, v, r = ventbox(); add('box', o, 'brass', 'top', dens=.8, lw=.7); add('boxin', v, 'dark', 'top', dens=.2, lw=0); m, r2 = valve(); add('stem', m, 'brass', 'top', dens=.8, lw=.6); add('smallriv', r + r2, 'riv', 'top', dens=.6, lw=.25)
    add('wheel', wheel(), 'iron', 'wheel', dens=.8, lw=.6); add('cap', filler(), 'brass', 'cap', dens=.9, lw=.75)
    h, c, d, b = gauge(); add('house', h, 'house', 'eyeL', mirror=True, dens=1.1, lw=.85); add('cone', c, 'cone', 'eyeL', mirror=True, dens=.9, lw=.85); add('dial', d, 'dial', 'eyeL', mirror=True, dens=1.9, lw=.3); add('bolt', b, 'brass', 'eyeL', mirror=True, dens=.7, lw=.6)
    m, e = lid(); add('lid', [m, e], 'lid', 'lidL', mirror=True, dens=1.0, lw=.7, bdens=.2); m, h = needle(); add('needle', m, 'needle', 'needleL', mirror=True, dens=1.2, lw=.45); add('hub', h, 'riv', 'needleL', mirror=True, dens=1.0, lw=.5)
    o, s = leg0(); add('leg0', o, 'leg', 'leg0L', mirror=True, dens=.95, lw=.9); add('screw0', s, 'screw', 'leg0L', mirror=True, dens=.8, lw=.4)
    o, s, r = leg1(); add('leg1', o, 'leg', 'leg1L', mirror=True, dens=.95, lw=.9); add('screw1', s, 'screw', 'leg1L', mirror=True, dens=.8, lw=.4); add('leg1riv', r, 'riv', 'leg1L', mirror=True, dens=.7, lw=.35)
    for i in (0, 1): b, r, v = foot(i); n = 'foot%dL' % i; add('foot%d' % i, b, 'foot', n, mirror=True, dens=.9, lw=.85); add('rub%d' % i, r, 'rubber', n, mirror=True, dens=.5, lw=.7); add('footriv%d' % i, v, 'riv', n, mirror=True, dens=.7, lw=.4)
    return P
COLORS = dict(bowl='#b8893f', riv='#d6aa58', dark='#2a2220', hide='#8a4a33', strap='#cf9f4a', dome='#d0a04a', lip='#d8ac58', band='#d8ac58', boot='#3a322f', copper='#c07050', soot='#3a2620', brass='#cf9f4a', iron='#6a5f68', house='#d8ac58', cone='#b5603f', dial='#efe6d4', lid='#d0a04a', needle='#c0332b', leg='#d0a04a', screw='#d8ac58', foot='#d0a04a', rubber='#3a302e')


# ───────────────────────── 칠 ─────────────────────────
CLS.update(tbrass=lambda h, s, v: (h > 27) & (h < 58) & (s > .30) & (v > .36), tcopper=lambda h, s, v: ((h < 25) | (h > 345)) & (s > .42) & (v > .40), thide=lambda h, s, v: (((h < 26) | (h > 340)) & (s > .42) & (v < .82)) | (v < .20))
tones = lambda t: [hexc(h) for h in t.split()]
BRASS, COPPER = tones('#744a26 #a06e34 #c8903d #deab4a #f3cd6c'), tones('#6b3521 #8f4f35 #b5653f #ce8259 #efc79b')
RUBBER, SOOT, IRON = tones('#1c1311 #2b1f1c #3a2c28 #4b3b35 #66534a'), tones('#120b09 #1f1411 #2c1d18 #3b2820 #523a2d'), tones('#2d2429 #43373d #5a4c53 #75656c #9d8c92')
def fill(a, k, R=(1, 2, 4, 8, 16, 32, 64)):
    """k가 아닌 화소를 둘레의 k 화소로 메운다"""
    w = k.astype(F4); r = a.copy(); left = ~k
    for q in R:
        W = blur(w, q); m = left & (W > .10)
        if m.any(): r[m] = (np.stack([blur(a[..., i] * w, q) for i in range(3)], -1) / np.maximum(W, 1e-4)[..., None])[m]; left &= ~m
    r[left] = a[k].mean(0); return r
class View(Sheet):
    """눈높이 EYE, 거리 FAR에서 본 도면 한 장면"""
    cov = None
    def __init__(s, img, cx, box_, yaw, flip=False):
        x0, x1, y0, y1 = box_; a = img[y0:y1, x0:x1]; s.a = np.ascontiguousarray(a[:, ::-1] if flip else a); s.cx, s.by, s.u, s.yaw, s.flip = (x1 - cx if flip else cx - x0), 946 - y0, UP, rad(yaw), flip; s.h, s.w = s.a.shape[:2]
        s.h_, s.s_, s.v_ = hsv(s.a); s.m, s.off = {}, {}; s.dir, s.rt = A((math.sin(s.yaw), 0, math.cos(s.yaw))), A((math.cos(s.yaw), 0, -math.sin(s.yaw)))
    def px(s, p): m = 1 / (1 - (p @ s.dir) / FAR); return s.cx + (p @ s.rt) * m * s.u, s.by - (EYE + (p[..., 1] - EYE) * m) * s.u
    def mask(s, cls, close=6, cut=4): return super().mask(cls, close, cut) if s.cov is None else s.cov
    def only(s, cls, lo=.30, grow=9, holes=()):
        """그 재질의 그림만 남긴다: 먹선과 다른 재질, 앞에 그려진 것(holes)은 둘레의 색으로 메운다. 선은 겉면 위에 따로 긋는다"""
        c = copy.copy(s); k = CLS[cls](s.h_, s.s_, s.v_); k = ero(k & (lum(s.a) > lo), 1); X, Y = np.meshgrid(np.arange(s.w) + .5, np.arange(s.h) + .5)
        for q in holes: q = A(q, float) * ((-1 if s.flip else 1), 1); k &= ~inside(np.stack([X.ravel(), Y.ravel()], 1), np.stack([s.cx + q[:, 0] * s.u, s.by - q[:, 1] * s.u], 1)).reshape(s.h, s.w)
        c.a = fill(s.a, k); c.cov = blur(dil(k, grow), 2) if not len(holes) else np.ones((s.h, s.w), F4); return c
def sheets():
    img = load(RD)[::-1][..., :3].astype(F4); L = (750, 1465, 375, 1000); o = dict(F=View(img, 397.5, (20, 760, 375, 1000), 0), L=View(img, 1165, L, 90), B=View(img, 1839.4, (1480, 2205, 375, 1000), 180), R=View(img, 1165, L, -90, True))
    for k, v in o.items(): v.tag = k
    return o
disc = lambda x, y, r, n=20: [(x + math.cos(t) * r, y + math.sin(t) * r) for t in np.arange(n) / n * TAU]
# 머리판 앞에 그려져 있는 것들: 눈, 바람통, 밸브, 마개, 못 (보는 방향의 가로, 높이)
HOLES = dict(F=[disc(s * .222, .846, .152) for s in (1, -1)] + [[(-.075, .87), (.075, .87), (.075, 1), (-.075, 1)]] + [disc(s * x, y, .021) for s in (1, -1) for x, y in ((.2785, .7105), (.0987, .695), (.3547, .737))],
    L=[[(-.41, .70), (-.41, .86), (-.33, .98), (-.24, 1.0), (-.18, .955), (-.12, .88), (-.12, .81), (-.17, .77), (-.26, .70)], [(.06, .96), (.21, .96), (.21, .885), (.175, .86), (.175, .80), (.065, .80), (.06, .87)], [(.13, .98), (.30, .96), (.30, .90), (.25, .81), (.18, .84), (.14, .87)], [(-.08, 1), (.07, 1), (.07, .888), (-.08, .888)]] + [disc(x, y, .021) for x, y in ((-.2845, .702), (-.128, .724), (.0368, .7525), (.1815, .787), (.258, .81), (-.406, .696), (-.435, .705))] + [disc(x, y, .015) for x, y in ((-.0642, .8857), (-.02, .8677), (.022, .8384), (.0565, .793))],
    B=[[(-.29, .97), (-.10, .97), (-.08, .90), (-.07, .80), (-.26, .775), (-.275, .90)], [(-.11, .91), (-.01, .91), (.02, .84), (.02, .795), (-.06, .795), (-.10, .85)], [(.12, .97), (.26, .95), (.26, .88), (.215, .88), (.215, .79), (.11, .79), (.105, .845), (.145, .90)], [(-.07, 1), (.07, 1), (.07, .888), (-.07, .888)]] + [disc(x, y, .021) for x, y in ((-.249, .779), (-.095, .7975), (.094, .797), (.242, .78), (-.363, .75), (.36, .75))]); HOLES['R'] = HOLES['L']
# 도면에 그려진 주름의 선: 겹의 자리마다 (가로, 높이). 정수가 골, 반정수가 능선
LINES = dict(F={0: [(0, .163), (.3, .187), (.45, .215)], .5: [(0, .18), (.3, .205), (.45, .235)], 1: [(0, .215), (.3, .237), (.45, .263)], 1.5: [(0, .244), (.3, .2605), (.48, .302)], 2: [(0, .282), (.3, .302), (.455, .338)], 2.5: [(0, .315), (.3, .332), (.475, .373)], 3: [(0, .357), (.3, .378), (.44, .412)], 3.5: [(0, .391), (.3, .414), (.449, .448)], 4: [(0, .434), (.3, .458), (.41, .482)], 4.5: [(0, .47), (.3, .497), (.42, .518)], 5: [(0, .513), (.3, .537), (.378, .553)], 5.5: [(0, .545), (.3, .567), (.385, .585)], 6: [(0, .585), (.3, .605)], 6.5: [(0, .61), (.3, .63)], 7: [(0, .64), (.3, .655)]},
    B={0: [(0, .177), (.2, .19), (.28, .197), (.4, .214)], .5: [(0, .228), (.2, .24), (.3, .251), (.45, .275)], 1: [(0, .274), (.2, .284), (.28, .292), (.45, .31)], 1.5: [(0, .317), (.2, .325), (.3, .331), (.46, .35)], 2: [(0, .361), (.2, .366), (.37, .373), (.455, .387)], 2.5: [(0, .409), (.25, .408), (.37, .409), (.47, .418)], 3: [(0, .4535), (.2, .4495), (.36, .446), (.435, .446)], 3.5: [(0, .503), (.2, .495), (.35, .49), (.455, .48)], 4: [(0, .548), (.2, .54), (.34, .528), (.405, .52)], 4.5: [(0, .598), (.2, .585), (.345, .572), (.425, .554)], 5: [(0, .638), (.2, .627), (.32, .613), (.38, .598)], 5.5: [(0, .681), (.2, .667), (.3, .655), (.385, .632)], 6: [(0, .715), (.2, .70), (.3, .685), (.37, .665)], 6.5: [(0, .74), (.3, .715)], 7: [(0, .765), (.3, .74)]},
    L={0: [(-.495, .20), (-.35, .173), (0, .17), (.4, .206), (.44, .217)], .5: [(-.546, .226), (-.35, .198), (0, .195), (.4, .225), (.484, .25)], 1: [(-.533, .253), (-.35, .23), (0, .222), (.4, .265), (.473, .28)], 1.5: [(-.577, .29), (-.35, .261), (0, .25), (.4, .301), (.513, .325)], 2: [(-.545, .327), (-.35, .2975), (0, .300), (.4, .345), (.48, .363)], 2.5: [(-.572, .36), (-.35, .331), (0, .325), (.4, .384), (.504, .41)], 3: [(-.53, .395), (-.35, .369), (0, .368), (.4, .432), (.456, .452)], 3.5: [(-.545, .425), (-.35, .402), (0, .406), (.4, .474), (.473, .498)], 4: [(-.492, .463), (-.35, .4435), (0, .451), (.4, .525), (.417, .54)], 4.5: [(-.505, .497), (-.35, .478), (0, .491), (.4, .575), (.427, .583)], 5: [(-.46, .525), (-.35, .5175), (0, .533), (.37, .62)], 5.5: [(-.47, .557), (-.35, .5495), (0, .575), (.377, .66)], 6: [(-.35, .585), (0, .61), (.322, .695)], 6.5: [(-.35, .61), (0, .636), (.322, .727)], 7: [(-.35, .64), (0, .67), (.322, .76)]})
KN = 36
def unroll(sh, tab, h0, h1, holes, even):
    """도면의 가죽을 겹의 자리(세로)와 가로로 펼친다. 띠와 다리, 포신에 가린 곳은 같은 겹의 옆자리로 메운다"""
    h = np.arange(h0, h1, 1 / UP); k = np.arange(7 * KN + 1) / KN; ks = sorted(tab); Y = np.stack([curve1(tab[i], np.abs(h) if even else h) for i in ks]); Y = np.stack([np.interp(k, ks, Y[:, j]) for j in range(len(h))], 1); X = np.broadcast_to(h, Y.shape); x, y = sh.cx + X * sh.u, sh.by - Y * sh.u
    m = CLS['thide'](sh.h_, sh.s_, sh.v_) & ~dil(ero(CLS['tbrass'](sh.h_, sh.s_, sh.v_), 1), 6); U = sample(sh.a, x.ravel(), y.ravel()).reshape(*Y.shape, 3); w = sample(m.astype(F4), x.ravel(), y.ravel()).reshape(Y.shape) > .6; p = np.stack([X.ravel(), Y.ravel()], 1)
    for q in holes: w &= ~inside(p, A(q)).reshape(Y.shape)
    def run(a, r): a = np.pad(a, ((0, 0), (r + 1, r)) + ((0, 0),) * (a.ndim - 2)).cumsum(1); return a[:, 2 * r + 1:] - a[:, :-2 * r - 1]
    left = ~w; g = w.astype(np.float64); r = U.copy()
    for q in (2, 5, 12, 30, 80, 200): W = run(g, q); t = left & (W > .12 * (2 * q + 1)); r[t] = (run(U * g[..., None], q) / np.maximum(W, 1e-6)[..., None])[t]; left &= ~t
    for _ in range(6):                       # 한 줄이 다 가린 겹은 아래위 겹에서 빌린다
        for d in (KN, -KN): t = left & ~np.roll(left, d, 0); r[t] = np.roll(r, d, 0)[t]; left &= ~t
    return r.astype(F4)
def near(V, L):
    """점마다 3차원 꺾은선까지의 거리"""
    d = np.full(len(V), 9.0); a, e = L[:-1], np.diff(L, axis=0); l2 = np.maximum((e * e).sum(1), 1e-14); ix = np.nonzero(((V > L.min(0) - .03) & (V < L.max(0) + .03)).all(1))[0]
    for q in np.array_split(ix, len(ix) // 16000 + 1):
        if len(q): w = V[q][:, None] - a[None]; t = clamp((w * e[None]).sum(2) / l2); d[q] = np.sqrt(((w - t[..., None] * e[None]) ** 2).sum(2).min(1))
    return d

class Toad(Painter):
    PAL = dict(Painter.PAL, brass='#c8903d', copper='#b5653f', steel='#5a4c53'); FILL, BLOT = 1, .16
    def run(s):
        S = s.sheets
        for k in 'FLBR': b, c = S[k].only('tbrass'), S[k].only('tcopper', .24); S.update({'b' + k: b, 'c' + k: c, 'd' + k: S[k].only('tbrass', holes=HOLES[k])})
        O = [disc(0, .5485, .158, 30), [(-.13, .50), (.13, .50), (.12, .40), (-.12, .40)]]; s.skin = {k: unroll(S[k], LINES[k], *v) for k, v in dict(F=(-.56, .56, O, True), B=(-.56, .56, [], True), L=(-.60, .56, [[(-.60, .68), (-.44, .68), (-.44, .60), (-.47, .45), (-.60, .44)]], False)).items()}
        for i, p in enumerate(s.at.parts):
            if s.begin(i): s.so = min(.62 / (s.at.scale * p.dens), .0024); s.Q = s.P * np.where(s.P[:, :1] < 0, MIR, 1).astype(F4); getattr(s, 'm_' + p.mat)()
        s.aux[~s.at.ok, 2] = 0
    # ── 붓 ──
    def blot(s, T, q, seed=0, up=.16, th=(.33, .44, .585, .70), k=1.0):
        """잡음을 다섯 색으로 끊은 수채 얼룩. q: 결을 따라 늘린 자리"""
        q = np.asarray(q, F4); n = fbm(q, 1.0, seed + 80, 3) + up * s.N[:, 1] * .5 + (n3(q, 6, seed + 82) - .5) * .05; c = np.repeat(T[0][None], len(q), 0)
        for t, e in zip(T[1:], th): c = mixc(c, t, smooth(e - .012, e + .012, n))
        return lerp(T[2][None], c, k).astype(F4)
    def ink(s, c, d, w, k=.92, col=INK): return mixc(c, col, smooth(w + s.so, w - s.so, d) * k)
    def rings(s, c, key, w=.0046):
        """못 둘레의 먹선"""
        for q, r, _ in MARK.get(key, ()): d = np.linalg.norm(s.P - A(q, F4), axis=1); c = mixc(c, INK, smooth(r + w + s.so, r + w - s.so, d) * .92)
        return c
    def take(s, c, views, base=BRASS[2], k=.95, keep=.80, lo=.30, hi=.70, off={}, gate=None, eps=.012):
        """도면의 색을 옮긴다. off: 보는 방향마다 도면이 모델과 어긋난 만큼 (가로, 높이)"""
        w = lambda p, h: p + (h.rt * off.get(h.tag, (0, 0))[0] + A((0, 1.0, 0)) * off.get(h.tag, (0, 0))[1]).astype(F4); return s.art(c, 'tbrass', base, views, lo, hi, k, 0, 0, gate, eps, w, keep)[0]
    def done(s, c, b, scr=.6, met=1.0, hat=.6, wear=.7, ink=.8, occ=None):
        """눌린 틈, 긁힘, 닳은 모서리"""
        c = mixc(c, b * A((.42, .33, .27), F4), clamp((smooth(.74, .28, s.AO) + smooth(-20, -110, s.cv) * .8) * .75)); q = s.P @ A([[.7, .5, .1], [-.5, .8, .2], [.1, -.2, .95]], F4).T
        g = smooth(.82, .87, n3(q * A((14, 170, 60), F4), 1.0, 51)) * smooth(.50, .66, n3(s.P, 17, 52)) * scr; c = c * (1 - g * .45)[:, None]
        g = smooth(.84, .88, n3(q[:, [1, 0, 2]] * A((16, 190, 60), F4), 1.0, 53)) * smooth(.52, .68, n3(s.P, 15, 54)) * scr; c = c * (1 + g * .30)[:, None]
        c = s.wear(c, wear, .0030, (1.28, 1.27, 1.20)); c = mixc(c, INK, np.maximum(smooth(.24, .09, s.AO) * ink, smooth(-70, -190, s.cv) * .72)); s.end(c, met, hat=hat, occ=occ)
    # ── 머리판 ──
    def m_dome(s):
        """도면마다 보이는 쪽 반을 테에서 꼭대기까지 길이대로 펴서 옮긴다. 위에서 내려다보아도 그림이 늘어지지 않는다"""
        P = s.P.astype(float); x, z = P[:, 0] / DX, (P[:, 2] - DC) / DZ; r = np.maximum(np.hypot(x, z), 1e-4); C = np.zeros((len(P), 3)); W = np.full(len(P), 1e-5)
        for k in 'FLBR':
            h = s.sheets['d' + k]; f, g = k in 'FB', 1 if k in 'FL' else -1; w = smooth(.40, .88, (z if f else x) * g / r); j = np.nonzero(w > .01)[0]; a, b = (x[j], z[j] * g) if f else (z[j], x[j] * g); m = np.sqrt(np.maximum(1 - a * a, 1e-3)); B = np.linspace(1, 0, 13)
            Y = np.stack([(dome_at(a * DX, DC + g * q * m * DZ) if f else dome_at(g * q * m * DX, DC + a * DZ))[:, 1] for q in B]); D = m * B[:, None] * (DZ if f else DX); L = np.vstack([0 * a, np.cumsum(np.hypot(np.diff(Y, axis=0), np.diff(D, axis=0)), 0)]); u = (1 - clamp(b / m)) * 12; i = np.minimum(u.astype(int), 11); J = np.arange(len(j))
            y = lerp(Y[0] + .012, Y[-1] - .018, lerp(L[i, J], L[i + 1, J], u - i) / L[-1]); C[j] += sample(h.a, h.cx + (P[j] @ h.rt) * h.u, h.by - y * h.u) * w[j, None]; W[j] += w[j]
        q = flat((C / W[:, None]).astype(F4), BRASS[2], 1.0); c = s.blot(BRASS, s.P * A((7, 9, 7), F4), 1, .10); c = q * lerp(1, c / BRASS[2], .36)
        e = spline(np.c_[0 * SEAM[:, :1], SEAM], 40)[:, 1:]; L = np.stack([dome_x(a, b) for a, b in e]); t = np.linspace(0, 1, 9)[1:]; L = np.vstack([L, dome_at(L[-1, 0] * (1 - t), L[-1, 2] + .022 * np.sin(t * PI / 2))]); d = near(s.Q.astype(float), L); c = s.ink(c * (1 + .16 * smooth(.0085, .005, d) * smooth(.002, .005, d))[:, None], d, .0021); s.done(s.rings(c.astype(F4), 'dome'), BRASS[2], .8)
    def m_lip(s):
        P = s.P; s.AO = np.maximum(s.AO, .62); h = P[:, 1] - lipy(P[:, 2]); a = np.arctan2(P[:, 0], P[:, 2] - .07); c = s.blot(BRASS, np.stack([a * 3.2, h * 30, a * 0], 1), 2, .25); c = s.take(c, ('bF', 'bL', 'bB', 'bR'), off=dict(F=(0, .008), B=(0, -.006))); o = smooth(.2, .5, np.hypot(s.N[:, 0], s.N[:, 2])); c = c * (1 - .20 * o * smooth(-.012, -.015, h))[:, None]; c = c * (1 + .14 * smooth(.012, .019, h))[:, None]; s.done(s.ink(c, np.where(o > .4, np.abs(h + .0130), 9.0), .0015, .85), BRASS[2], .5)
    def m_band(s):
        a, b = s.a('pa'), s.a('pb'); s.AO = np.maximum(s.AO, .62); c = s.blot(BRASS, np.stack([a * 7, b * 22, a * 0], 1), 3, .1); c = s.take(c, ('bF', 'bL', 'bR'), off=dict(F=(0, .010))); c = s.ink(c, np.where((b < .652) & (s.bk < .5), np.abs(s.ed - .0125), 9.0), .0015, .85); s.done(s.rings(c, 'band'), BRASS[2], .5)
    # ── 그릇과 풀무 ──
    def m_bowl(s):
        P = s.P; f = (1 + np.cos(np.arctan2(P[:, 0], P[:, 2] - .025))) / 2; v = (P[:, 1] - lerp(.1595, .1460, f)) / (lerp(.2160, .1970, f) - lerp(.1595, .1460, f)); a = np.arctan2(P[:, 0], P[:, 2]); up = smooth(-.12, -.02, v); c = s.blot(BRASS, np.stack([a * 3.5, P[:, 1] * 16, np.hypot(P[:, 0], P[:, 2]) * 7], 1), 4, .2)
        c = s.take(c, ('bF', 'bL', 'bB', 'bR'), eps=.02); c = mixc(c * A((.74, .66, .60), F4), c, up); c = c * (1 + .15 * smooth(.80, .9, v))[:, None]; c = s.ink(c, np.abs(v - .765) * .054, .0015, .85); c = s.ink(c, np.abs(v + .06) * .054, .0020); s.done(s.rings(c, 'bowl'), BRASS[2], .5)
    def m_hide(s):
        k = s.a('fk').astype(float); P = s.P.astype(float); n = norm(s.N * A((1, 0, 1)) + 1e-9); C = np.zeros((len(P), 3)); W = np.full(len(P), 1e-5)
        for v, d, h, h0 in (('F', n[:, 2], P[:, 0] / (1 - P[:, 2] / FAR), -.56), ('B', -n[:, 2], -P[:, 0] / (1 + P[:, 2] / FAR), -.56), ('L', np.abs(n[:, 0]), -P[:, 2] / (1 - np.abs(P[:, 0]) / FAR), -.60)): w = smooth(.42, .80, d); C += sample(s.skin[v], (h - h0) * UP + .5, k * KN + .5) * w[:, None]; W += w
        g = np.minimum(*[np.hypot(np.abs(P[:, 1]) - h[1], P[:, 2] - h[2]) for h in (H0, H1)]); s.AO = np.where((g < .15) & (np.abs(P[:, 0]) > .30), np.maximum(s.AO, .40), s.AO).astype(F4); c = flat((C / W[:, None]).astype(F4), hexc('#98513a'), 1.0, .22, .40) * 1.08; g = fbm(s.P, 60, 5, 2) - .5; c = c * (1 + g * .16)[:, None]; c = mixc(c, INK, smooth(-70, -190, s.cv) * .45); c = mixc(c, INK, smooth(.22, .08, s.AO) * .8); s.end(c, 0.0, hat=.8)
    def m_strap(s):
        x, v, k = s.a('gu'), s.a('gv'), s.a('sk'); q = x * (1 - 2 * k); c = s.blot(BRASS, np.stack([x * 30, v * 6, k * 9], 1), 6, .1); c = s.take(c, ('bL', 'bR')); c = c * (1 - .26 * smooth(.0180, .0205, q))[:, None]; c = s.ink(c, np.abs(q - .0190), .0013, .8); s.done(s.rings(c, 'strap'), BRASS[2], .7)
    def m_boot(s): r = np.hypot(s.P[:, 0], s.P[:, 1] - .5435); c = s.blot(RUBBER, np.c_[s.P[:, :2] * 14, s.P[:, 2:] * 40], 7, .3); c = s.ink(c, np.abs(((s.P[:, 2] - .43) / .0215 % 1) - .5) * .0215, .0014, .55); s.done(c, RUBBER[2], .3, met=0.0, hat=.6)
    # ── 포신 ──
    def soot(s, c, w, seed=31):
        """그을음: 입 쪽일수록 짙게 튄 얼룩"""
        n = fbm(s.P, 26, seed, 3) * .72 + n3(s.P, 150, seed + 5) * .28; return mixc(c, SOOT[1], smooth(.0, .05, n + w - 1.0) * .88)
    def m_copper(s):
        P = s.P; a = np.arctan2(P[:, 1] - .5435, P[:, 0]); z = P[:, 2]; c = s.blot(COPPER, np.stack([np.cos(a) * 2.6, np.sin(a) * 2.6, z * 7], 1), 8, .22); c = s.art(c, 'tcopper', COPPER[2], ('cL', 'cR'), .25, .65, .9, 0, 0, None, .012, None, .85)[0]
        c = s.soot(c, .17 + .20 * smooth(.62, .70, z) - .10 * smooth(.708, .718, z) + .12 * smooth(.3, -.8, np.sin(a)) - .3 * smooth(.565, .555, z)); c = s.ink(c, np.abs(z - .5600), .0020); s.done(s.rings(c, 'barrel', .0040), COPPER[2], .7, met=.9)
    def m_soot(s): z = s.P[:, 2]; c = s.blot(SOOT, s.P * 16, 9, 0); b = s.blot(COPPER, s.P * A((20, 20, 9), F4), 9, 0) * A((.62, .55, .50), F4); c = mixc(c, b, smooth(.625, .650, z) * .92); c = s.soot(c, .36, 33); c = s.ink(c, np.abs(z - .6330), .0022, .8); s.end(c * lerp(.35, 1, smooth(.56, .64, z))[:, None], .3, hat=.3, occ=np.maximum(smooth(.10, .62, s.AO), .55 * smooth(.60, .66, z)))
    # ── 눈 ──
    def eye(s): q = (s.P - EC.astype(F4)) @ ER.astype(F4); return q, np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 1], q[:, 0])
    def m_house(s): q, r, a = s.eye(); c = s.blot(BRASS, np.stack([np.cos(a) * 1.7, np.sin(a) * 1.7, r * 9 + q[:, 2] * 12], 1), 10, .3); c = s.take(c, ('bF',), lo=.55, hi=.85, off=dict(F=(-.004, -.003))); c = mixc(c, INK, smooth(.1015, .1000, r) * smooth(.072, .066, q[:, 2]) * .55); s.done(s.ink(c, np.abs(q[:, 2] - .0395), .0016, .8), BRASS[2], .4)
    def m_cone(s): q, r, a = s.eye(); c = s.blot(COPPER, np.stack([np.cos(a) * 1.8, np.sin(a) * 1.8, q[:, 2] * 5], 1), 11, .3); c = s.art(c, 'tcopper', COPPER[2], ('cL', 'cB'), .3, .7, .85, 0, 0, None, .02, None, .85)[0]; s.done(c, COPPER[2], .7, met=.9)
    def m_lid(s): q, r, a = s.eye(); c = s.blot(BRASS, np.stack([q[:, 0] * 11, q[:, 1] * 5, q[:, 2] * 5], 1), 12, .25); c = s.take(c, ('bF',), .7 * BRASS[2] + .3 * BRASS[3], lo=.35, hi=.75, off=dict(F=(-.004, -.003))); s.AO = np.maximum(s.AO, .75); s.done(c, BRASS[2], .4)
    def m_dial(s):
        """상앗빛 문자판: 눈금, 바깥 아래의 붉은 띠, 눈꺼풀에 반쯤 덮인 검은 눈동자"""
        q, r, a = s.eye(); R = r / .0938; c = s.tone(hexc('#efdfc2'), .03, 40); c = mixc(c, hexc('#cbb08a'), smooth(.80, 1.0, R) * .55 + smooth(-.2, .9, q[:, 1] / .0938) * .22); d = np.degrees(a); w = lambda x: np.abs((x + 180) % 360 - 180)
        c = mixc(c, hexc('#b8332a'), ((d > -62) & (d < -6) & (R > .70) & (R < .80)).astype(F4) * .9)
        for n, x0, k in ((37, .82, .0009), (13, .73, .0016)): st = 240 / (n - 1); e = d + 210; i = clamp(np.round((e % 360) / st), 0, n - 1); c = s.ink(c, np.where((R > x0) & (R < .925), np.radians(w(e - i * st)) * r, 9.0), k)
        p = np.hypot(q[:, 0] + .016, q[:, 1] - .030); c = mixc(c, hexc('#1d1310'), smooth(.0315 + s.so, .0315 - s.so, p)); c = mixc(c, hexc('#f7efdf'), smooth(.0060, .0045, np.hypot(q[:, 0] + .027, q[:, 1] - .024)) * .9); c = mixc(c, INK, smooth(.985, 1.01, R) * .9); s.end(c, 0.0, occ=np.ones(len(r), F4), hat=0.0, glow=.35 * smooth(1.0, .9, R) * smooth(.030, .034, p))
    def m_needle(s): c = s.tone(hexc('#b52a22'), .06, 40); c = mixc(c, INK, smooth(.0016, .0006, s.ed) * .5 if 'ed' in s.p.mesh.attr else 0 * s.AO); s.end(c, 0.0, occ=np.ones(len(c), F4), hat=0.0, glow=np.full(len(c), .3, F4))
    # ── 작은 쇠붙이 ──
    def m_riv(s):
        c = s.tone(hexc('#cf9a45'), .06, 60, 15); up = norm(A((-.30, .80, .52))).astype(F4); h = s.N @ up; h = h * .9 - .25; key = {'bowlriv': 'bowl', 'strapriv': 'strap', 'domeriv': 'dome', 'bandriv': 'band', 'barrelriv': 'barrel', 'leg1riv': 'leg1', 'footriv0': 'foot0'}.get(s.p.name)
        for q, r, n in MARK.get(key, ()): j = np.linalg.norm(s.P - q.astype(F4), axis=1) < r * 1.9; w = norm(up - n * (up @ n)); h[j] = s.N[j] @ w.astype(F4)
        c = mixc(c, BRASS[4] * 1.03, smooth(.20, .34, h)); c = mixc(c, BRASS[0], smooth(-.22, -.40, h) * .85); c = mixc(c, INK, smooth(.34, .14, s.AO) * .8); s.end(c, 1.0, hat=.2)
    def m_brass(s): c = s.blot(BRASS, s.P * A((15, 9, 15), F4), 13, .25); v = dict(box=('bB',), stem=('bB',), cap=('bF', 'bL', 'bB', 'bR')).get(s.p.name); c = s.take(c, v, k=.7, eps=.02) if v else c; s.done(c, BRASS[2], .4)
    def m_screw(s): c = s.blot(BRASS, s.P * 17, 14, .15, (.28, .38, .52, .66)); s.done(c, BRASS[2], .3)
    def m_iron(s): s.done(s.blot(IRON, s.P * 18, 15, .3), IRON[2], .5, met=.7)
    def m_dark(s): s.end(s.tone(hexc('#1c1411'), .1, 20), 0.0, hat=0.0)
    # ── 다리 ──
    def m_leg(s):
        i = s.p.name[-1] == '1'; H, An = (H1, A1) if i else (H0, A0); D = norm(An - H).astype(F4); b = basis(D).astype(F4); u = s.N @ b[:, 0], s.N @ b[:, 1]; l = (s.P - H.astype(F4)) @ D; s.AO = np.where(l > np.linalg.norm(An - H) - .05, np.maximum(s.AO, .42), s.AO); c = s.blot(BRASS, np.stack([u[0] * 1.7, u[1] * 1.7, l * 7], 1), 16 + i, .12, (.33, .45, .60, .72)); c = s.take(c, ('bL', 'bB') if i else ('bL',), off=dict(L=(-.014, -.004), B=(.008, .008)) if i else dict(L=(.010, .004)), k=.9, eps=.02); s.done(s.rings(c, 'leg1' if i else '-'), BRASS[2], .8)
    def m_foot(s):
        P, fp = s.P, np.round(s.a('fp')); C = (C1 if s.p.name[-1] == '1' else C0).astype(F4); q = P - C; r = np.hypot(q[:, 0], q[:, 2]); c = s.blot(BRASS, np.stack([q[:, 0] * 11, P[:, 1] * 16, q[:, 2] * 11], 1), 18, .34, (.32, .45, .60, .73)); c = c * (1 - .20 * smooth(.030, .018, P[:, 1]) * (fp == 1))[:, None]
        if C[2] < 0:        # 뒷발목 볼트의 낯: 테와 오목한 접시
            n = norm(A((.93, 0, -.37))).astype(F4); e = P - A((.5010, .1330, -.3080), F4); l = e @ n; e = e - l[:, None] * n; h = np.linalg.norm(e, axis=1); m = (fp == 0) & (l > -.004) & (h < .038); g = e[:, 1] / np.maximum(h, 1e-5) + .25 * (e[:, 0] * -.37 + e[:, 2] * -.93) / np.maximum(h, 1e-5)
            f = np.where(h > .0172, g, -g); k = mixc(np.repeat(BRASS[2][None], len(P), 0), BRASS[4], smooth(.40, .52, f) * smooth(.003, .006, h)); k = mixc(k, BRASS[1], smooth(-.35, -.50, f) * smooth(.003, .006, h)); k = s.ink(k, np.abs(h - .0262), .0014, .9); k = s.ink(k, np.abs(h - .0172), .0012, .8); c = np.where(m[:, None], k, c).astype(F4)
        c = s.ink(c, np.where(fp == 1, np.abs(P[:, 1] - .0275), 9.0), .0015, .85); c = s.ink(c, np.where((fp == 2) & (P[:, 1] < .085), np.abs(P[:, 1] - .064 - .012 * np.sin(np.arctan2(q[:, 0], q[:, 2]) * 3)), 9.0), .0014, .7); s.done(s.rings(c, 'foot0' if C[2] > 0 else '-'), BRASS[2], .6)
    def m_rubber(s): c = s.blot(RUBBER, s.P * 14, 19, .5); s.done(c, RUBBER[2], .3, met=0.0, hat=.5)
