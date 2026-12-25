"""대종 카리용: 떠다니는 큰 종. 문자판이 얼굴이고, 어깨의 쇠망치 팔 둘, 등의 놋쇠 망치 여섯, 정수리의 톱니와 검은 침, 입 아래의 추가 따로 움직인다.
치수는 설정화(carillon_turn.png)에서 잰 '도면 자'(175화소 = 1)로 적고, 마지막에 fin이 게임 크기로 옮긴다. 팔과 추는 땅에 닿지 않게 도면보다 짧다"""
import os
from machine import *
from atlas import Part, sample
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', '')
K, Y0 = 1.06, .479                                      # 도면 자 → 게임 크기, 바닥의 높이
U = 175 / K
HEIGHT = 4.5
G = lambda p: (A(p, float) - (0, Y0, 0)) * K
ZERO = A((0.0, 0, 0))

# ── 관절 (왼쪽, 도면 자) ──
AX = norm(A((.988, .156, 0)))                           # 어깨 축
S, E = A((1.17, 2.565, 0.0)), A((1.55, 1.43, -.175))    # 어깨, 팔꿈치
W, FA = norm(E - S), norm(A((-.07, -1.0, .23)))         # 위팔과 아래팔의 방향
L2, CUT = 1.04, .50                                     # 팔꿈치에서 망치 한가운데까지, 도면보다 줄인 만큼
H = E + FA * L2
FZ = norm(Z1 - FA * (Z1 @ FA)); FX = np.cross(-FA, FZ)  # 망치의 앞과 바깥
TURN = math.radians(33); HA = FZ * math.cos(TURN) + FX * math.sin(TURN)     # 망치의 축: 앞이 33도 벌어진다
DC, DN = A((0, 2.11, 1.065)), norm(A((0, .1942, .981))); DU = np.cross(DN, (1.0, 0, 0)); DR = np.stack([A((1.0, 0, 0)), DU, DN], 1)   # 문자판
HUB = A((0, 4.21, 0.0)); GA, GB, GC, GD = A((0, 4.21, -.013)), A((-.495, 3.745, -.075)), A((.495, 3.77, -.075)), A((-.45, 4.235, -.075))
NB, NT = A((.022, 4.155, .215)), A((.645, 4.615, 1.20)); NV = norm(NT - NB)             # 침의 뿌리, 끝, 방향
HAM = {'ham0L': (A((.455, 3.49, -.27)), A((.99, 4.52, -.45))), 'ham1L': (A((.815, 3.275, -.30)), A((1.475, 3.93, -.52))), 'ham2L': (A((.94, 2.94, -.25)), A((1.76, 3.185, -.33)))}
PEND = A((0, 1.234, 0)); BALL, DISC = .885, .271         # 추: 축, 공과 원판의 높이

PINS, _stud = [], stud
def stud(p, n, r, h, k=14):
    """못. 칠할 때 둘레에 먹을 두르려고 자리를 적어 둔다"""
    PINS.append((A(p, float), r)); return _stud(p, n, r, h, k)
I3 = np.eye(3); MX = A((-1.0, 1, 1))
NODES = {'carillon': (G((0, 2.3, 0)), I3), 'sideL': (G((.9, 2.9, 0)), I3), 'crown': (G((0, 3.9, 0)), I3), 'gearA': (G(GA), I3), 'gearB': (G(GB), I3), 'gearC': (G(GC), I3), 'gearD': (G(GD), I3), 'needle': (G(NB), I3), 'pend': (G(PEND), I3),
         'armL': (G(S), I3), 'foreL': (G(E), I3), 'hourhand': (G(DC), DR), 'minhand': (G(DC), DR), **{k: (G(p), I3) for k, (p, _) in HAM.items()}}
NODES.update({k[:-1] + 'R': (c * MX, R) for k, (c, R) in list(NODES.items()) if k[-1] == 'L'})

# ───────────────────────── 모난 부품 ─────────────────────────
def fr(z, x):
    """셋째 열이 z, 첫 열이 x에 가까운 틀"""
    z = norm(A(z, float)); x = A(x, float); x = norm(x - z * (x @ z)); return np.stack([x, np.cross(z, x), z], 1)
def cbox(w, h, c): return [(w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c), (-w + c, -h)]
def octo(r, b=.05):
    """마주 보는 변 사이의 반이 r인 팔각형. 꼭짓점은 b만큼 깎는다"""
    R = r / math.cos(math.pi / 8); P = A([(math.cos(t), math.sin(t)) for t in (np.arange(8) + .5) * math.pi / 4]) * R; out = []
    for i in range(8): p = P[i]; out += [p + (P[i - 1] - p) * b, p + (P[(i + 1) % 8] - p) * b]
    return A(out)
def prism(poly, rows, R, c, r=None):
    """볼록한 다각형을 R의 셋째 축을 따라 세운다. rows: [(자리, 안으로 들인 만큼)], r: 정다각형이면 한가운데에서 변까지"""
    P = A(poly, float); q = np.roll(P, -1, 0)
    if (P[:, 0] * q[:, 1] - q[:, 0] * P[:, 1]).sum() < 0: P = P[::-1]
    a, b = norm(P - np.roll(P, 1, 0)), norm(np.roll(P, -1, 0) - P); n1, n2 = np.c_[a[:, 1], -a[:, 0]], np.c_[b[:, 1], -b[:, 0]]; m = n1 + n2; m = m / np.maximum((m * n1).sum(1), .3)[:, None]
    Q = np.stack([np.c_[P - m * i if r is None else P * (1 - i / r), np.full(len(P), z)] for z, i in rows]); g = join([grid(Q, closed_u=True), fan(Q[0], Q[0].mean(0), flip=True), fan(Q[-1], Q[-1].mean(0))])
    return weld(g).xf(R, A(c, float))
def fin(m):
    m.v = (m.v - (0, Y0, 0)) * K
    if m.uv is not None: m.uv = m.uv * K
    return m

# ───────────────────────── 종 ─────────────────────────
# 단면 (반지름, 높이): 안쪽 위에서 내려와 입술을 돌아 바깥을 타고 오른다
SEC = [('in', [(.002, 3.44), (.30, 3.42), (.55, 3.33), (.68, 3.16), (.735, 2.9), (.755, 2.6), (.79, 2.2), (.85, 1.86), (.95, 1.60), (1.05, 1.43), (1.12, 1.30), (1.165, 1.20), (1.19, 1.11), (1.205, 1.055)]),
       ('lip', [(1.205, 1.055), (1.222, 1.036), (1.25, 1.028), (1.295, 1.026), (1.318, 1.032)]),
       ('rim', [(1.318, 1.032), (1.338, 1.050), (1.350, 1.078), (1.353, 1.105), (1.346, 1.138), (1.332, 1.170), (1.318, 1.192), (1.305, 1.200), (1.288, 1.202)]),
       ('flare', [(1.288, 1.202), (1.274, 1.235), (1.252, 1.275), (1.222, 1.322), (1.186, 1.372), (1.150, 1.420), (1.115, 1.465), (1.080, 1.508)]),
       ('rid4', [(1.080, 1.508), (1.097, 1.510), (1.108, 1.522), (1.112, 1.542), (1.106, 1.563), (1.090, 1.578), (1.060, 1.583)]),
       ('band2', [(1.060, 1.583), (1.042, 1.612), (1.022, 1.648), (1.000, 1.688), (.980, 1.726), (.962, 1.762)]),
       ('rid3', [(.962, 1.762), (.980, 1.764), (.993, 1.777), (.998, 1.797), (.992, 1.817), (.975, 1.829), (.945, 1.832)]),
       ('wall', [(.945, 1.832), (.932, 1.88), (.916, 1.94), (.901, 2.00), (.884, 2.09), (.869, 2.18), (.855, 2.27), (.844, 2.37), (.835, 2.47), (.827, 2.57), (.820, 2.67), (.815, 2.77), (.812, 2.858)]),
       ('rid2', [(.812, 2.858), (.832, 2.860), (.845, 2.871), (.850, 2.887), (.845, 2.904), (.830, 2.914), (.806, 2.916)]),
       ('band1', [(.806, 2.916), (.803, 2.96), (.800, 3.00), (.797, 3.045), (.794, 3.09), (.790, 3.136)]),
       ('rid1', [(.790, 3.136), (.806, 3.139), (.817, 3.151), (.821, 3.170), (.816, 3.190), (.800, 3.203), (.772, 3.206)]),
       ('dome', [(.772, 3.206), (.760, 3.245), (.735, 3.290), (.700, 3.334), (.655, 3.372), (.600, 3.405), (.550, 3.426), (.498, 3.440)]),
       ('cap', [(.498, 3.440), (.506, 3.452), (.502, 3.466), (.470, 3.494), (.432, 3.526), (.415, 3.533), (.30, 3.537), (.15, 3.539), (.002, 3.540)])]
CR = [((1.02, -47.2, 2.2), (1.19, -45.0, 1.4), (1.30, -42.6, .75), (1.46, -40.0, .05)), ((1.02, 49.0, 2.5), (1.19, 50.6, 1.2), (1.30, 52.6, .65), (1.41, 55.0, .05)), ((1.02, 141.6, 2.7), (1.19, 142.6, 1.2), (1.30, 144.8, .7), (1.42, 149.0, .05)), ((1.02, 17.0, 3.1), (1.075, 17.1, 1.5), (1.135, 17.4, .05))]     # 금: (높이, 가운데 각, 반너비 각)
NC = 168
def cols(y):
    """높이 y에서 세로줄 168개의 각(도). 금의 두 가장자리는 금을 따라간다. 결과: 각, 금마다 왼쪽 줄의 번호"""
    u = np.arange(NC) / NC * 360.0 - 180; a = u.copy(); J = []; d = np.arange(NC)
    for q in CR:
        c, w = curve1(q, A([y]))[0]; j = int((np.mean([k[1] for k in q]) + 180) / 360 * NC); J.append(j); k = 1 - smooth(q[-1][0], q[-1][0] + .34, y)
        a += k * ((c - w - u[j]) * smooth(-13, 0, d - j) * (d <= j) + (c + w - u[j + 1]) * smooth(14, 1, d - j) * (d > j))
    return np.radians(a), J
def lat(r, y, t): return np.stack([r * np.sin(t), np.broadcast_to(y, np.shape(t)), r * np.cos(t)], -1)
def bell():
    out = []; J = cols(2.0)[1]; a, b = J[0] + 1, J[2]; idx = np.arange(NC)
    sectors = [np.arange(a, b + 1), np.r_[np.arange(b + 1, NC), np.arange(0, a)]]
    for name, pr in SEC:
        pr = A(pr); r, y = pr[:, 0], pr[:, 1]; T = norm(np.gradient(pr, axis=0)); Th = np.stack([cols(v)[0] for v in y]); P = np.stack([lat(r[i], y[i], Th[i]) for i in range(len(r))])
        N = np.stack([np.stack([T[i, 1] * np.sin(Th[i]), np.full(NC, -T[i, 0]), T[i, 1] * np.cos(Th[i])], -1) for i in range(len(r))])
        def put(c, gap=None):
            m = grid(P[:, c]); m.n = N[:, c].reshape(-1, 3).copy(); k = np.ones(len(m.f), bool); v = np.arange(len(k)) // (len(c) - 1); ym = (y[v] + y[v + 1]) / 2; j = np.arange(len(k)) % (len(c) - 1)
            for q, g in zip(CR, J): k &= ~((c[j] == g) & (c[j + 1] == g + 1) & (ym < q[-1][0] - .01))
            m.f, m.uv = m.f[k], m.uv[k]
            if len(m.f): m.attr['back'] = np.full(len(m.v), 1.0 if name == 'in' else 0.0); m.attr['sec'] = np.full(len(m.v), float([s for s, _ in SEC].index(name))); out.append(m)
        for c in sectors: put(c)
        for g in (J[0], J[2]): put(A((g, g + 1), int))
    # 금의 안쪽 벽
    ot = A([p for n, q in SEC if n in ('lip', 'rim', 'flare') for p in q][3:]); inn = A(SEC[0][1])[::-1]
    for q, g in zip(CR, J):
        ys = ot[ot[:, 1] < q[-1][0], 1]; ro = ot[ot[:, 1] < q[-1][0], 0]; ri = np.interp(ys, inn[:, 1], inn[:, 0])
        for s in (0, 1):
            t = A([cols(v)[0][g + s] for v in ys]); f = np.linspace(0, 1, 4)[None]; r = ro[:, None] * (1 - f) + ri[:, None] * f; P = np.stack([r * np.sin(t)[:, None], np.repeat(ys[:, None], 4, 1), r * np.cos(t)[:, None]], -1)
            m = grid(P if s else P[:, ::-1]); m.attr['sec'] = np.full(len(m.v), 20.0); m.attr['back'] = np.zeros(len(m.v)); out.append(m)
    return out
def wall_r(y): q = A([p for n, s in SEC[2:] for p in s]); return float(np.interp(y, q[:, 1], q[:, 0]))
def rivet_at():
    """종 몸통의 못 자리"""
    out = []
    for n, y in ((22, 2.775), (24, 1.878)):
        for i in range(n):
            t = i / n * TAU; r = wall_r(y); p = A((r * math.sin(t), y, r * math.cos(t)))
            if math.hypot(p[2], y - 2.515) < .43 or (p[2] > 0 and math.hypot(p[0], y - DC[1]) < .655): continue
            out.append((p, norm(A((math.sin(t), .10, math.cos(t))))))
    return out
FLC = A((.855, 2.515, 0.0))
def flange():
    B = [turned([(.386, -.24), (.390, -.02), (.386, .008), (.366, .026), (.332, .036), (.305, .044), (.292, .040), (.286, .018), (.22, .012), (.12, .012)], FLC, AX, 64)]; b = basis(AX)
    pts = [(FLC + (b[:, 0] * math.cos(t) + b[:, 1] * math.sin(t)) * .338 + AX * .030, AX) for t in np.radians(np.arange(10) * 36 + 90)]
    return B, [stud(p, n, .031, .024) for p, n in pts], pts
def neck():
    """어깨 축: 종에 박힌 구릿빛 목"""
    b = basis(AX); out = [turned([(.150, -.335), (.150, -.262), (.137, -.250), (.132, -.10), (.10, -.09)], S, AX, 32)]
    return out + [stud(S - AX * .185 + (b[:, 0] * math.cos(t) + b[:, 1] * math.sin(t)) * .130, b[:, 0] * math.cos(t) + b[:, 1] * math.sin(t), .024, .016, 12) for t in np.radians(np.arange(6) * 60 + 30)]

# ───────────────────────── 문자판 ─────────────────────────
def case():
    ring = turned([(.620, -.62), (.620, -.40), (.620, -.20), (.620, -.058), (.613, -.046), (.603, -.042), (.601, -.018), (.592, -.004), (.573, .004), (.552, .002), (.535, -.006), (.527, -.020), (.508, -.036), (.492, -.045), (.487, -.056)], DC, DN, 96)
    return [ring] + [stud(DC + A((s * .612, 0, 0)) - DN * .235, (s, 0, 0), .042, .032, 18) for s in (1, -1)]
def dial():
    a = np.linspace(0, TAU, 72, endpoint=False); q = np.stack([np.stack([np.cos(a) * r, np.sin(a) * r, np.full(72, z)], 1) for r, z in ((.489, -.075), (.489, -.050), (.40, -.0465), (.25, -.0425), (.10, -.0405))])
    m = weld(join([grid(q[1:], closed_u=True), fan(q[-1], (0, 0, -.040))])); m.uv = m.v[:, :2][m.f].copy(); return [m.xf(DR, DC), grid(q[:2], closed_u=True).xf(DR, DC)]
def hand(prof, a, z0, z1):
    """a도 쪽을 가리키는 바늘. prof: [(길이, 반너비)]"""
    q = A(prof); p = np.vstack([np.c_[q[:, 0], q[:, 1]], np.c_[q[::-1, 0], -q[::-1, 1]]]); m = slab(p, z1 - z0, .004, 2, concave=True); m.xf(rot('z', math.radians(a)), (0, 0, z0)); return m.xf(DR, DC)
def hands():
    hr = [hand([(0, .017), (.06, .020), (.15, .029), (.200, .022), (.232, .011), (.243, .020), (.256, .021), (.268, .011), (.292, .036), (.318, .032), (.432, .0015)], -34, -.034, -.020), turned([(.046, -.036), (.046, -.018), (.0, -.018)], DC, DN, 24)]
    mn = [hand([(0, .013), (.05, .015), (.12, .020), (.180, .012), (.187, .010)], -148, -.016, -.003), hand([(.238, .010), (.262, .013), (.33, .009), (.442, .0012)], -148, -.016, -.003)]
    c, s = math.cos(math.radians(-148)), math.sin(math.radians(-148)); o = DC + DR @ A((c * .213, s * .213, 0)); t = np.linspace(0, TAU, 20, endpoint=False); P = np.stack([o + DR @ A((math.cos(x) * .029, math.sin(x) * .029, -.0095)) for x in t])
    mn.append(sweep(P, .0095, .0065, n=8, up=DN, closed=True)); cap = [turned([(.057, -.016), (.057, .004), (.050, .013), (.034, .015), (.030, .010), (.026, .010), (.024, .018), (.013, .024), (0, .025)], DC, DN, 28)]
    return hr, mn, cap

# ───────────────────────── 정수리 ─────────────────────────
LO = [(.395, 3.528), (.386, 3.62), (.388, 3.69), (.424, 3.765), (.443, 3.83), (.432, 3.89), (.385, 3.936), (.30, 3.962), (.226, 3.995), (.174, 4.055), (.147, 4.13)]
LI = [(.255, 3.528), (.248, 3.60), (.246, 3.655), (.268, 3.715), (.288, 3.775), (.272, 3.828), (.226, 3.853), (.165, 3.864), (.116, 3.888), (.090, 3.932)]
def crown():
    # 톱니를 앞뒤에서 붙드는 두 장의 멍에
    hO = spline([(*p, 0) for p in LO], 26)[:, :2]; hI = spline([(*p, 0) for p in LI], 24)[:, :2]; t = np.radians(np.linspace(-20, 200, 26)[1:-1]); eye = np.c_[np.cos(t), np.sin(t)] * .140 + HUB[:2]
    poly = np.vstack([hO, eye, hO[::-1] * (-1, 1), hI * (-1, 1), hI[::-1]]); B = []
    for s in (1, -1):
        for z0 in (.088,):
            m = slab(poly, .054, .010, 2, concave=True); m.attr['back'] = (m.v[:, 2] < .001) * 1.0
            if s < 0: m.xf(rot('y', math.pi))
            m.v += (0, 0, s * z0); B.append(m)
        for x in (.366, -.366): B.append(stud((x, 3.842, s * .140), (0, 0, s), .032, .020, 16))
    # 앞뒤의 고리
    half = np.vstack([hO, [(.128, 4.165), (.100, 4.18), (.092, 4.05)], hI[::-1]])
    for s in (1, -1):
        m = slab(half, .152, .012, 2, concave=True); bk = m.v[:, 2] < .006; m.v[:, 2] -= .076; m.xf(fr((-1.0 * s, 0, 0), (0, 0, s))); B.append(m)
        for x in (1, -1): B.append(stud((x * .074, 3.842, s * .366), (x, 0, 0), .032, .020, 16))
    B.append(turned([(0, -.232), (.042, -.232), (.052, -.224), (.052, -.200), (.080, -.196), (.086, -.186), (.086, -.166), (.118, -.160), (.120, -.146), (.120, .146), (.118, .160), (.100, .166), (.098, .186), (.090, .194), (.074, .197), (.072, .222), (.060, .230), (0, .232)], HUB, Z1, 36))
    # 침을 문 고리
    B.append(turned([(.050, -.075), (.066, -.060), (.070, -.015), (.066, .018), (.056, .024), (.044, .020)], NB, NV, 24))
    # 정수리의 턱과 톱니 받침
    B.append(turned([(.205, 3.530), (.200, 3.572), (.150, 3.590), (.135, 3.640), (.120, 3.655), (0, 3.660)], ZERO, (0, 1, 0), 32))
    for c, s in ((GB, -1), (GC, 1)):
        foot = A((s * .470, 3.40, -.135)); top = A((c[0], c[1], -.135)); R = fr(top - foot, (1.0, 0, 0)); L = np.linalg.norm(top - foot); B.append(prism(cbox(.058, .026, .010), [(0, 0), (L - .02, .012), (L + .02, .02)], R, foot)); B.append(turned([(0, -.09), (.062, -.09), (.066, -.082), (.066, -.02), (.030, -.015), (.030, .10), (0, .10)], (c[0], c[1], -.09), Z1, 24))
    d = GD - HUB; a = A((-.10, 4.215, -.118)); b = A((GD[0], GD[1], -.118)); B.append(prism(cbox(.030, .016, .006), [(0, 0), (np.linalg.norm(b - a), .006)], fr(b - a, (0, 1.0, 0)), a)); B.append(turned([(0, -.034), (.036, -.034), (.040, -.028), (.040, .012), (.018, .016), (.018, .09), (0, .09)], b, Z1, 18))
    return B
def wheel(c, R, root, hole, n, th, hub, sw, up=(0, 1, 0), spokes=6):
    """살이 있는 톱니바퀴. 앞뒤가 같다"""
    m = cog(c, Z1, R, hole, n, th, up, spokes, 0, sw, (root / R, 1.0), (.27, .20), 4)
    q = [(0, -.018), (hub * .42, -.018), (hub * .46, -.010), (hub * .50, -.004), (hub * .72, -.004), (hub * .76, -.010), (hub * .94, -.012), (hub, -.004)]; h = th + .0
    return m + [turned(q + [(r, h - z) for r, z in q[::-1]], c, Z1, 32)]
def needle():
    """검은 정숙 침: 잿빛 자루, 마디, 먹이 엉긴 송곳, 흘러내린 먹"""
    n = 16; at = lambda t, dy=0.0: NB + NV * t + (0, dy, 0); LN = np.linalg.norm(NT - NB)
    sh = [turned([(0, -.05), (.040, -.05), (.042, .0), (.043, .20), (.044, .43)], NB, NV, n, 40)]
    ink = [turned([(.044, .390), (.058, .396), (.062, .412), (.058, .430), (.049, .438), (.049, .448), (.062, .456), (.067, .474), (.062, .492), (.052, .502), (.054, .55), (.052, .64), (.045, .77), (.035, .91), (.022, 1.07), (.0045, 1.24), (0, LN)], NB, NV, n + 4, 34)]
    def drip(t, top, w, y1, r, bulb):
        p = at(t); ys = np.r_[np.linspace(p[1] - .010, p[1] - .06, 5), np.linspace(p[1] - .10, y1 + .06, 8), y1 + .035, y1 + .018, y1 + .004]; k = np.linspace(0, 1, 5); P = np.c_[np.full(16, p[0]), ys, np.full(16, p[2])]; P[:, 0] += .004 * np.sin(np.arange(16) * 1.1)
        rx = np.r_[lerp(w, top, k ** .6), np.linspace(top, r, 8), bulb * .8, bulb, bulb * .72]; ry = np.r_[lerp(.034, top, k), np.linspace(top, r, 8), bulb * .8, bulb, bulb * .72]
        f = norm(A((NV[0], 0, NV[2]))); ink.append(sweep(P, ry, rx, n=9, up=f, cap=(False, .9)))
    drip(.53, .015, .105, 3.755, .0075, .0150); drip(.63, .0085, .045, 4.02, .0055, .0105); drip(.71, .011, .060, 4.215, .0080, .0125); drip(.42, .012, .050, 4.185, .010, .0135)
    return sh, ink

# ───────────────────────── 등의 망치 ─────────────────────────
def hammer(k):
    """어깨에 꽂힌 놋쇠 망치 (왼쪽). 돌려주는 값: 놋쇠, 나무 자루, 종에 붙는 받침"""
    p, h = HAM[k]; D = norm(h - p); L = np.linalg.norm(h - p); q = norm(np.cross(Z1, D)); R = fr(D, q); B, T, F = [], [], []; at = lambda d, o=0.0, z=0.0: p + D * d + q * o + R[:, 1] * z; ham0 = k == 'ham0L'
    # 자루와 아래 소켓
    d0 = .20 if not ham0 else .19; T.append(turned([(.046, d0 - .03), (.046, (d0 + L) / 2 - .06), (.0445, L - .27)], p, D, 16))
    if ham0: B += [turned([(.030, -.02), (.070, -.012), (.074, .010), (.070, .060), (.063, .068), (.061, .150), (.066, .158), (.066, .196), (.058, .206), (.045, .206)], p, D, 24)]; F.append(turned([(.095, -.10), (.095, -.030), (.082, -.012), (.040, -.004)], p, D, 24))
    else:
        B.append(prism(cbox(.066, .058, .014), [(.060, .004), (.072, 0), (.198, 0), (.212, .010)], R, p)); B.append(prism(cbox(.058, .050, .010), [(.02, 0), (.075, 0)], R, p))
        e = norm(A((-.80, -.05, 0)) if k == 'ham2L' else A((-.62, -.36, 0))); n2 = A((-e[1], e[0], 0)); hull = [p + n2 * -.098 + e * .02, p + n2 * -.088 + e * .24, p + n2 * .088 + e * .24, p + n2 * .098 + e * .02]; t0 = math.atan2(e[1], e[0]); c = [p + A((math.cos(t0 + t), math.sin(t0 + t), 0)) * .100 for t in np.linspace(math.pi / 2, math.pi * 1.5, 15)]
        poly = A([x[:2] for x in c] + [x[:2] for x in (hull[0], hull[1], hull[2], hull[3])]); m = slab(poly, .118, .014, 2, back=True); m.v += (0, 0, p[2] - .059); F.append(m)
        for s in (1, -1): F.append(turned([(.058, .050), (.058, .066), (.050, .074), (.044, .070), (.042, .084), (.030, .094), (0, .096)], p, (0, 0, s), 22))
    # 위 소켓, 머리
    B.append(prism(cbox(.070, .062, .016), [(L - .312, .012), (L - .300, 0), (L - .272, .002), (L - .10, .010)], R, p)); B.append(prism(cbox(.106, .118, .014), [(L - .108, .012), (L - .096, 0), (L + .096, 0), (L + .108, .012)], R, p)); B.append(prism(cbox(.056, .074, .012), [(L + .10, 0), (L + .122, 0), (L + .132, .010)], R, p))
    def drum(s):
        prof = [(.078, .100), (.078, .118), (.068, .124), (.068, .150), (.076, .156), (.076, .176), (.096, .180), (.108, .188), (.113, .202), (.113, .258), (.107, .272), (.092, .279), (.05, .283), (0, .284)]; B.append(turned(prof, h, q * s, 28))
    drum(-1)
    if ham0: drum(1)
    else:
        B.append(prism(cbox(.066, .066, .014), [(.098, .004), (.110, 0), (.166, 0), (.178, .008)], fr(q, D), h)); c = [(.165, .000), (.20, .002), (.245, -.006), (.30, -.030), (.352, -.058), (.405, -.092)]
        P = spline([h + q * o + D * d for o, d in c], 15); g = np.linspace(0, 1, 15); B.append(sweep(P, np.interp(g, [0, .25, .55, .8, 1], [.062, .058, .045, .026, .002]), np.interp(g, [0, .3, .6, .85, 1], [.060, .054, .040, .020, .002]), sec=ellipse(12), up=R[:, 1], cap=(False, False)))
    return B, T, F

# ───────────────────────── 팔 ─────────────────────────
def studon(L, d, a, rx, rz, r=.030, h=.020):
    """축을 두른 면의 못 (a도: 바깥 0, 앞 90)"""
    a = math.radians(a); o, z = math.cos(a), math.sin(a); return stud(L.at(d, o * rx, z * rz), norm(L.X * o + L.Z * z), r, h, 14)
def boxstud(L, d, side, u, w, r=.030, h=.020):
    """네모난 소켓의 못. side: 면의 방향(각), u: 면 위의 가로 자리, w: 면까지의 거리"""
    a = math.radians(side); n = L.X * math.cos(a) + L.Z * math.sin(a); t = -L.X * math.sin(a) + L.Z * math.cos(a); return stud(L.O + L.D * d + n * w + t * u, n, r, h, 14)
def frame(L): return np.stack([L.X, np.cross(L.D, L.X), L.D], 1)
def upper():
    L = Limb(S, W); R = frame(L); I, B, C = [], [], []
    I.append(turned([(0, -.118), (.165, -.118), (.195, -.112), (.232, -.112), (.256, -.100), (.265, -.080), (.265, .070), (.256, .092), (.236, .104), (.10, .104)], S, AX, 48))
    B.append(turned([(.236, .096), (.238, .124), (.226, .142), (.200, .150), (.190, .143), (.162, .146), (.153, .160), (.143, .182), (.112, .199), (.06, .208), (0, .210)], S, AX, 44))
    I.append(L.can([(.18, .112), (.225, .126), (.235, .130), (.395, .132), (.402, .143), (.450, .143), (.464, .134), (.466, .098)], n=30, e=2.7))
    I += [studon(L, .315, a, .127, .127) for a in (8, 98, 188, 278)]
    I.append(prism(octo(.095), [(.44, 0), (.88, 0)], R, S)); I.append(prism(cbox(.130, .134, .040), [(.835, .022), (.850, .004), (.880, .004), (.888, .012), (1.035, .008), (1.06, .030)], R, S))
    I += [boxstud(L, .955, 90, -.065, .122), boxstud(L, .955, 0, .070, .118), boxstud(L, .955, 0, -.070, .118), boxstud(L, .955, 180, .0, .118), boxstud(L, .955, 270, .0, .122)]
    I.append(prism(cbox(.036, .044, .010), [(-.02, 0), (.045, 0), (.056, .008)], fr(-L.Z, L.D), L.at(.505, .035, -.090))); C += hose([L.at(*p) for p in ((.51, .035, -.135), (.60, .050, -.215), (.76, .070, -.285), (.95, .080, -.310), (1.10, .075, -.270), (1.20, .060, -.140))], .027, .040, .80, 10)
    return I, B, C
EX = norm(A((.993, .118, 0)))                            # 팔꿈치 축
def fore():
    L = Limb(E, FA); R = frame(L); I, B, C = [], [], []
    I.append(turned([(0, -.205), (.075, -.205), (.082, -.196), (.112, -.196), (.134, -.184), (.142, -.165), (.142, -.140), (.134, -.124), (.104, -.120), (.104, -.102), (.120, -.094), (.125, -.040), (.120, .026), (.104, .034), (.104, .048), (.150, .052), (.172, .064), (.180, .086), (.180, .150), (.172, .170), (.152, .180), (.124, .182), (.112, .172), (.100, .170), (.096, .194), (.082, .206), (.04, .211), (0, .212)], E, EX, 44))
    I.append(prism(cbox(.144, .136, .042), [(.095, .040), (.125, .006), (.140, 0), (.315, 0), (.322, .010), (.352, .014)], R, E)); I += [boxstud(L, .225, 90, -.095, .132), boxstud(L, .235, 0, .080, .140), boxstud(L, .255, 0, -.075, .140), boxstud(L, .23, 180, .0, .140), boxstud(L, .235, 270, .0, .132)]
    I.append(prism(octo(.104), [(.33, 0), (.70, 0)], R, E)); d1 = L2 - .43; I.append(prism(cbox(.150, .146, .046), [(d1, .022), (d1 + .018, 0), (d1 + .165, 0), (d1 + .185, .012)], R, E)); I += [boxstud(L, d1 + .09, a, u, w) for a, w in ((90, .142), (0, .146), (180, .146), (270, .142)) for u in (.078, -.078)]
    up = -FA; X = np.cross(up, HA); Q = np.stack([X, up, HA], 1)
    I.append(prism(cbox(.222, .258, .046), [(-.240, .036), (-.205, 0), (.205, 0), (.240, .036)], Q, H))
    for s in (1, -1):
        q = Q if s > 0 else np.stack([-X, up, -HA], 1); I.append(prism(octo(.236), [(.20, 0), (.335, 0)], q, H)); I.append(prism(octo(.307, .035), [(.312, .022), (.330, 0), (.514, 0), (.540, .026)], q, H, .307))
        for u, v in ((-.165, .170), (.155, .160), (-.160, -.175), (.150, -.185)): I.append(stud(H + X * s * .220 + HA * u + up * v, X * s, .030, .020, 14))
    I.append(turned([(.120, .22), (.120, .345), (.106, .366), (.04, .370), (0, .370)], H, FA, 26))
    C += hose([L.at(*p) for p in ((.235, .030, -.120), (.330, .045, -.205), (.46, .055, -.262), (.60, .040, -.285), (.735, .0, -.285), (.83, -.055, -.265))], .027, .040, .80, 10); I.append(prism(cbox(.036, .040, .010), [(-.02, 0), (.030, 0), (.040, .008)], fr(-L.Z, L.D), L.at(.235, .030, -.125)))
    return I, B, C

# ───────────────────────── 추 ─────────────────────────
def pend():
    c = A((0, DISC, -.035)); a = np.linspace(-90, 90, 21); B = [turned([(max(math.cos(math.radians(t)) * .182, 1e-4), math.sin(math.radians(t)) * .182) for t in a], (0, BALL, 0), (0, 1, 0), 40)]; Bz = [turned([(.050, DISC + .246), (.050, BALL)], ZERO, (0, 1, 0), 16), turned([(.040, BALL), (.040, 1.72)], ZERO, (0, 1, 0), 12)]
    k = .94; Bz += wheel(c, .318 * k, .272 * k, .222 * k, 13, .070, .098 * k, .0, (0, -1, 0), 0); r = [x for x in cog(c + (0, 0, .012), Z1, .230 * k, .182 * k, 4, .046, (0, 1, 0), 8, 0, .021, (1.0, 1.0), (.27, .2), 14)]; return B, Bz + r + [turned([(.062, BALL - .205), (.066, BALL - .195), (.066, BALL - .168), (.05, BALL - .150)], ZERO, (0, 1, 0), 24), turned([(.064, DISC + .285), (.064, DISC + .325), (.052, DISC + .335)], ZERO, (0, 1, 0), 20)]

# ───────────────────────── 모으기 ─────────────────────────
def parts():
    P = []
    def add(name, mat, m, node=None, mirror=False, **o):
        p = Part(name, fin(join(m)), mat, mirror=mirror, **o); p.node = node or 'carillon'; P.append(p); return p
    add('bell', 'bell', bell(), lw=1.7); add('rivets', 'rivet', [stud(p, n, .036, .028, 16) for p, n in rivet_at()], lw=.8, dens=.9)
    fl, st, _ = flange(); add('flange', 'case', fl, 'sideL', True, lw=1.4); add('flstud', 'rivet', st, 'sideL', True, lw=.8); add('neck', 'copper', neck(), 'sideL', True, lw=1.0, dens=.8)      # 짝이 있는 붙박이는 좌우 마디(sideL·R)에 담는다
    add('case', 'case', case(), lw=1.6); add('dial', 'dial', dial(), lw=.6, dens=1.6); h, m, c = hands(); add('hourhand', 'black', h, 'hourhand', lw=.6); add('minhand', 'black', m, 'minhand', lw=.6); add('cap', 'brass', c, 'minhand', lw=.6)
    add('crown', 'brass', crown(), 'crown', lw=1.1)
    for k, c, R, ro, ho, n, hu, sw in (('gearA', GA, .44, .386, .305, 20, .138, .030), ('gearB', GB, .315, .270, .222, 18, .100, .021), ('gearC', GC, .315, .270, .222, 18, .100, .021), ('gearD', GD, .212, .178, .145, 16, .055, .014)): add(k, 'gear', wheel(c, R, ro, ho, n, .072 if k == 'gearA' else .058, hu, sw), k, lw=1.0)
    sh, ink = needle(); add('needle', 'needle', sh, 'needle', lw=.9); add('nink', 'ink', ink, 'needle', lw=.8)
    for k in HAM: b, t, f = hammer(k); add(k, 'hammer', b, k, True, lw=1.1); add(k + 'w', 'wood', t, k, True, lw=1.1); add(k + 'f', 'hammer', f, 'sideL', True, lw=1.1)
    i, b, c = upper(); add('arm', 'iron', i, 'armL', True, lw=1.4); add('armcap', 'capb', b, 'armL', True, lw=1.1); add('armhose', 'hose', c, 'armL', True, lw=1.0, dens=.8)
    i, b, c = fore(); add('fore', 'iron', i, 'foreL', True, lw=1.4, dens=.86); add('forehose', 'hose', c, 'foreL', True, lw=1.0, dens=.8)
    b, d = pend(); add('ball', 'ball', b, 'pend', lw=1.2, dens=1.2); add('disc', 'gear', d, 'pend', lw=1.0)
    return P

# ───────────────────────── 설정화 ─────────────────────────
def circ(x, y, r): t = np.linspace(0, TAU, 20, endpoint=False); return [(x + math.cos(a) * r, y + math.sin(a) * r) for a in t]
def both(*ps): return [q for p in ps for q in (p, [(-x, y) for x, y in p])]
# 종의 윤곽(세 장면 공통)과, 장면마다 종을 가리는 것들 (도면 자)
_half = [(.41, 3.50), (.50, 3.44), (.62, 3.375), (.70, 3.30), (.755, 3.22), (.79, 3.18), (.79, 2.92), (.82, 2.885), (.79, 2.84), (.80, 2.6), (.825, 2.35), (.865, 2.1), (.905, 1.9), (.955, 1.80), (.955, 1.765), (1.035, 1.59), (1.075, 1.54), (1.14, 1.43), (1.235, 1.26), (1.28, 1.19), (1.325, 1.10), (1.30, 1.055), (1.15, 1.005), (.95, .965), (.65, .925), (.35, .905)]
BODY = _half + [(-x, y) for x, y in _half[::-1]]
HIDE = {
    'F': [circ(0, 2.03, .705), [(.10, 3.45), (.52, 3.45), (.52, 3.28), (.50, 3.05), (.485, 2.60), (.37, 2.60), (.37, 3.10), (.22, 3.08), (.20, 3.30), (.10, 3.33)], [(.28, 3.6), (.40, 3.6), (.40, 3.4), (.28, 3.4)], [(-1.12, .93), (-.93, .93), (-.86, 1.14), (-.80, 1.40), (-.88, 1.40), (-.98, 1.18), (-1.06, 1.12)], [(.30, .86), (.53, .86), (.45, 1.02), (.36, 1.02)]]
         + both([(.745, 2.93), (1.0, 2.93), (1.0, 2.05), (.86, 2.05), (.76, 2.25), (.73, 2.5)], [(.67, 3.42), (.9, 3.42), (.9, 3.12), (.74, 3.14)]) + [circ(s * x, y, .062) for s in (1, -1) for x, y in ((0, 2.775), (.24, 2.775), (.475, 2.775), (.635, 2.775), (.755, 2.775), (.70, 1.865), (.835, 1.87), (.935, 1.90))],
    'L': [[(-.80, 2.80), (-.72, 2.45), (-.67, 2.18), (-.65, 2.05), (-.70, 1.88), (-.84, 1.68), (-.97, 1.50), (-1.3, 1.40), (-1.3, 2.80)], circ(.01, 2.555, .445), [(-.16, 2.25), (.27, 2.25), (.33, 2.1), (.50, 1.72), (.53, 1.3), (.45, 1.02), (.30, .85), (-.13, .85), (-.05, 1.1), (-.04, 1.75)], [(.14, 3.60), (.50, 3.60), (.48, 3.35), (.43, 3.12), (.20, 3.12), (.13, 3.28)],
          [(-.28, 3.6), (-.36, 3.36), (-.36, 3.25), (-.50, 3.10), (-.57, 2.9), (-.585, 2.42), (-.69, 2.42), (-.69, 3.12), (-.72, 3.2), (-.66, 3.40), (-.46, 3.50)], [(-1.06, .93), (-.82, .93), (-.82, 1.10), (-.70, 1.33), (-.78, 1.33), (-.96, 1.12)]]
         + [circ(x, y, .062) for x, y in ((-.825, 2.775), (-.705, 2.775), (-.55, 2.775), (-.375, 2.775), (.385, 2.775), (.55, 2.775), (.70, 2.775), (.81, 2.775), (-.755, 1.865), (-.595, 1.865), (-.405, 1.865), (-.21, 1.865), (.42, 1.865), (.585, 1.87), (.74, 1.885), (.865, 1.90))],
    'B': both([(.745, 2.93), (1.0, 2.93), (1.0, 2.05), (.86, 2.05), (.76, 2.25), (.73, 2.5)], [(.67, 3.42), (.9, 3.42), (.9, 3.12), (.74, 3.14)]) + [[(-.99, .88), (-.77, .88), (-.77, 1.14), (-.64, 1.35), (-.72, 1.35), (-.88, 1.13)]] + [circ(s * x, y, .062) for s in (1, -1) for x, y in ((0, 2.775), (.24, 2.775), (.45, 2.775), (.615, 2.77), (.735, 2.77), (0, 1.845), (.235, 1.85), (.45, 1.855), (.64, 1.865), (.80, 1.88), (.93, 1.90))]}
HIDE['R'] = HIDE['L']
def fill(a, ok):
    """ok가 아닌 자리를 둘레의 색으로 메운다"""
    c, w, L = a * ok[..., None], ok.astype(F4), []; q = lambda x: x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]
    while min(w.shape) > 3:
        L.append((c, w)); h, v = w.shape[0] % 2, w.shape[1] % 2; c, w = q(np.pad(c, ((0, h), (0, v), (0, 0)))), q(np.pad(w, ((0, h), (0, v)))); k = 1 / np.maximum(w, 1); c, w = c * k[..., None], w * k
    o = c / np.maximum(w, 1e-6)[..., None]
    for c, w in L[::-1]: h, v = w.shape; o = np.repeat(np.repeat(o, 2, 0), 2, 1)[:h, :v]; o = np.stack([blur(o[..., i], 1) for i in range(3)], -1); o = c + o * (1 - w)[..., None]
    return o.astype(F4)
class View(Sheet):
    """설정화의 한 장면. 재질마다 먹선과 가린 것을 걷어 낸 바탕 그림(tint)을 만들어 둔다"""
    def __init__(s, name, cx, yaw, x0, x1, flip=False):
        Ref.__init__(s, RD + 'carillon_turn.png', cx, 1137 - Y0 * 175, U, yaw); a = s.a[:, x0:x1, :3]; s.cx = cx - x0; s.name = name
        if flip: a = a[:, ::-1]; s.cx = (x1 - x0) - s.cx
        s.a = np.ascontiguousarray(a).astype(F4); s.h, s.w = s.a.shape[:2]; s.box = (0, 0, s.w, s.h); s.h_, s.s_, s.v_ = hsv(s.a); s.m = {}; s.off = {}; s.sx = -1 if flip else 1; s.dir = A([math.sin(s.yaw), 0.0, math.cos(s.yaw)]); s.T = {}; s.side = A((math.cos(s.yaw), 0, -math.sin(s.yaw)))
    def poly(s, ps):
        m = np.zeros((s.h, s.w), bool)
        for p in ps:
            q = A(p, float); X, Y = s.cx + s.sx * q[:, 0] * 175, 1137 - q[:, 1] * 175; x0, x1, y0, y1 = int(max(X.min(), 0)), int(min(X.max() + 2, s.w)), int(max(Y.min(), 0)), int(min(Y.max() + 2, s.h))
            if x1 > x0 and y1 > y0: g = np.stack(np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5), -1).reshape(-1, 2); m[y0:y1, x0:x1] |= inside(g, np.c_[X, Y]).reshape(y1 - y0, x1 - x0)
        return m
    def tint(s, key):
        """재질의 바탕 그림(먹선을 걷고 밝기를 고르게 한 것)과 믿을 만한 자리"""
        if key in s.T: return s.T[key]
        h, sa, v, L = s.h_, s.s_, s.v_, lum(s.a)
        def mean(x, ok, r): return blur(x * ok, r) / np.maximum(blur(ok.astype(F4), r), 1e-3)
        if key == 'bronze':
            ok = ero(s.poly([BODY]) & ~s.poly(HIDE[s.name]), 3); ok &= ~dil(ero(L < .13, 3), 7)
            ok &= L > .84 * mean(L, ok, 9); r, k, big = 44, .62, 13
        elif key == 'brass': ok = ero((h > 20) & (h < 54) & (sa > .24) & (v > .26), 1); ok &= L > .80 * mean(L, ok, 7); r, k, big = 16, .45, 7
        else: ok = ero((sa < .34) & (v > .15) & (v < .72), 1); ok &= L > .74 * mean(L, ok, 7); r, k, big = 22, .45, 7
        a = fill(s.a, ok); M = blur(ero(dil(ok, big), big + 2), 3); q = np.maximum(blur(lum(a), r), .05); t = dict(bronze=.465, brass=.475, iron=.32)[key]; s.T[key] = a * np.clip((t / q) ** k, .45, 2.2)[..., None], M; return s.T[key]
def sheets(): return dict(F=View('F', 413.5, 0, 0, 790), L=View('L', 1026.8, 90, 795, 1272), R=View('R', 1026.8, -90, 795, 1272, True), B=View('B', 1621.6, 180, 1272, 1990))
# 도면은 눈높이 3.1에서 본 원근이라, 종의 앞쪽 둘레는 가장자리보다 낮게 그려져 있다: (높이, 앞뒤 그림의 처짐, 옆 그림의 처짐)
DROP = [(1.03, .165, .130), (1.20, .190, .152), (1.51, .100, .086), (1.58, .103, .088), (1.77, .063, .054), (1.83, .063, .058), (1.90, .034, .032), (2.6, .012, .010), (2.9, .004, .0), (3.6, .0, .0)]

# ───────────────────────── 칠 ─────────────────────────
BZ = ['#4b3623', '#694d2f', '#87673d', '#a17d4a', '#bd965b', '#d9b87b', '#eed8a4']      # 묵은 청동
BS = ['#443020', '#654a2d', '#87673d', '#a27e4b', '#bb955c', '#d6b77c', '#f0dbab']      # 놋쇠
IR = ['#1e1c1b', '#312e2c', '#45413e', '#5a5550', '#736c65', '#92897f']                   # 검은 쇠
RU = ['#3d2d23', '#573f31', '#725340', '#8c6a52']                                         # 녹
PA = ['#58796a', '#769a86', '#97b59e', '#b3c9b2']                                         # 녹청
WD = ['#2a1e1c', '#42302b', '#5d423a', '#79584c', '#9d7a69']
CU = ['#2f231a', '#493626', '#654d36', '#836748', '#a88a62']
def ramp(l, cols, soft=.17):
    """0..1의 밝기를 몇 단계로 끊어 칠한다"""
    C = A([hexc(c) for c in cols], F4); n = len(cols) - 1; x = clamp(l) * n; i = np.minimum(x.astype(int), n - 1); return C[i] + (C[i + 1] - C[i]) * smooth(.5 - soft, .5 + soft, x - i).astype(F4)[:, None]
def creases(m, deg, bev, thin=.45, step=.012):
    """날카롭게 꺾인 모서리에 늘어놓은 점들과 그 점이 놓인 선분, 볼록한 모서리인지. 너비가 bev보다, 또 이웃 면의 thin배보다 좁게 깎은 면은 그 한가운데를 모서리로 본다"""
    _, inv = np.unique(np.round(m.v * 20000).astype(np.int64), axis=0, return_inverse=True); f = inv.ravel()[m.f]; a, b, c, d = (m.v[m.f[:, i]] for i in range(4)); fn = norm(np.cross(c - a, d - b)); cen = (a + b + c + d) / 4; E, F, V = [], [], []
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)): k = f[:, i] != f[:, j]; E.append(np.sort(f[k][:, [i, j]], 1)); F.append(np.nonzero(k)[0]); V.append(m.f[k][:, [i, j]])
    E, F, V = np.vstack(E), np.concatenate(F), np.vstack(V); o = np.lexsort((E[:, 1], E[:, 0])); E, F, V = E[o], F[o], V[o]; k = np.nonzero((E[1:] == E[:-1]).all(1))[0]; k = k[(fn[F[k]] * fn[F[k + 1]]).sum(1) < math.cos(math.radians(deg))]; f1, f2 = F[k], F[k + 1]
    if not len(k): return (np.zeros((0, 3)),) * 3 + (np.zeros(0, bool),)
    p, q = m.v[V[k, 0]], m.v[V[k, 1]]; e = norm(q - p); across = lambda x: x - (x * e).sum(1, keepdims=True) * e
    def wide(g): return np.max([np.linalg.norm(across(m.v[m.f[g, i]] - p), axis=1) for i in range(4)], 0)
    w1, w2 = wide(f1), wide(f2); w = np.minimum(w1, w2); cx = ((cen[f2] - p) * fn[f1]).sum(1) < 0; sh = np.where((w < bev) & (w < thin * np.maximum(w1, w2)), w / 2, 0)[:, None] * norm(across(cen[np.where(w1 < w2, f1, f2)] - p)); p, q = p + sh, q + sh
    c = np.maximum(np.ceil(np.linalg.norm(q - p, axis=1) / step).astype(int), 1); r = np.repeat(np.arange(len(k)), c); t = (np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c) + .5) / c[r]; return p[r] + (q - p)[r] * t[:, None], p[r], q[r], cx[r]
def near(P, Q, r):
    """점마다 가장 가까운 Q까지의 거리와 번호. r보다 멀면 (r, 0)"""
    from mathutils.kdtree import KDTree
    d, j = np.full(len(P), r, F4), np.zeros(len(P), int)
    if not len(Q): return d, j
    H_ = lambda c: c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791; g = np.unique(np.floor(Q / r).astype(np.int64), axis=0); o = np.stack(np.meshgrid(*[np.arange(-1, 2)] * 3, indexing='ij'), -1).reshape(-1, 3); k = np.nonzero(np.isin(H_(np.floor(P / r).astype(np.int64)), np.unique(H_((g[:, None] + o[None]).reshape(-1, 3)))))[0]
    t = KDTree(len(Q)); [t.insert(q, i) for i, q in enumerate(Q.tolist())]; t.balance(); R = [t.find(p)[1:] for p in P[k].tolist()]
    if len(k): R = A(R); d[k] = np.minimum(R[:, 1], r); j[k] = R[:, 0].astype(int)
    return d, j
def segs(P, a, b, chunk=40000):
    """평면의 점들에서 선분들까지의 거리와 가장 가까운 선분, 선분 위의 자리"""
    ab = b - a; L = np.maximum((ab * ab).sum(1), 1e-12); D, J, T = [], [], []
    for i in range(0, len(P), chunk): p = P[i:i + chunk, None] - a[None]; t = clamp((p * ab).sum(2) / L); q = p - ab * t[..., None]; d = (q * q).sum(2); j = d.argmin(1); r = np.arange(len(j)); D.append(np.sqrt(d[r, j])); J.append(j); T.append(t[r, j])
    return np.concatenate(D), np.concatenate(J), np.concatenate(T)
def strokes(P, lines, soft=.35):
    """붓으로 그은 선들. lines: [(점들 (x, y, 반너비), …)]"""
    a = np.vstack([l[:-1] for l in lines]); b = np.vstack([l[1:] for l in lines]); d, j, t = segs(P, a[:, :2], b[:, :2]); w = a[j, 2] + (b[j, 2] - a[j, 2]) * t; return smooth(w * (1 + soft), w * (1 - soft), d).astype(F4)
def curl():
    """덩굴 소용돌이 무늬 한 칸 (가로 1.17, 세로 1). 덩굴이 위로 넘어가며 안으로 말리고, 가지가 다음 칸으로 내려간다"""
    s = lambda p, w, n=24: np.c_[spline([(x, y, 0) for x, y in p], n)[:, :2], np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)]
    L = [s([(-.585, 0), (-.44, .19), (-.24, .335), (.0, .375), (.21, .29), (.305, .08), (.26, -.15), (.08, -.285), (-.125, -.25), (-.235, -.08), (-.195, .11), (-.03, .205), (.125, .135), (.165, -.02), (.09, -.135), (-.04, -.13), (-.095, -.02), (-.03, .06), (.05, .02)], [.026, .032, .036, .034, .030, .026, .022], 70),
         s([(.18, .315), (.36, .22), (.48, .11), (.585, .0)], [.012, .030, .030, .026], 14), s([(-.585, -.085), (-.46, .06), (-.35, .17), (-.24, .245)], [.022, .024, .018, .008], 12), s([(.33, .10), (.42, .02), (.50, -.05), (.585, -.085)], [.008, .018, .022, .022], 12),
         s([(-.565, .20), (-.53, .33), (-.43, .37), (-.36, .42)], [.008, .030, .026, .006], 12), s([(-.49, .27), (-.43, .29), (-.37, .33)], [.005, .018, .005], 7), s([(.40, .40), (.50, .36), (.545, .26), (.52, .20)], [.006, .028, .022, .008], 11),
         s([(.36, -.19), (.40, -.33), (.32, -.42), (.20, -.42)], [.006, .030, .026, .006], 12), s([(.47, -.24), (.47, -.36), (.42, -.43)], [.006, .022, .006], 8), s([(-.30, -.27), (-.36, -.37), (-.46, -.40), (-.50, -.30), (-.44, -.24)], [.006, .024, .026, .022, .006], 14), s([(-.18, -.38), (-.08, -.41), (.04, -.40)], [.004, .016, .004], 8)]
    return L
_ROMAN = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
def roman():
    """문자판의 로마 숫자 열둘 (12시부터 시계 방향). 발치가 가운데를 향한다"""
    out = []; W_ = dict(I=.024, V=.050, X=.052); h = .042
    for n, txt in enumerate(_ROMAN):
        a = math.radians(30 * n); R, T = A((math.sin(a), math.cos(a))), A((math.cos(a), -math.sin(a))); x = -sum(W_[c] for c in txt) / 2
        def ln(x0, y0, x1, y1, w): out.append(np.array([[*(T * x0 + R * (.393 + y0)), w], [*(T * x1 + R * (.393 + y1)), w]]))
        for c in txt:
            w = W_[c]; m = x + w / 2
            if c == 'I': ln(m, -h, m, h, .0048); e = [(m, .0095)]
            elif c == 'V': ln(m - .016, h, m, -h, .0050); ln(m + .016, h, m, -h, .0026); e = [(m - .016, .009), (m + .016, .009)]
            else: ln(m - .017, h, m + .017, -h, .0050); ln(m + .017, h, m - .017, -h, .0026); e = [(m - .017, .009), (m + .017, .009)]
            for q, r in e:
                for y in ((h, -h) if c != 'V' else (h,)): ln(q - r, y, q + r, y, .0019)
            x += w
    return out
# 어깨에 튄 먹: 앞에서 본 (가로, 높이, 반지름)을 잇는 방울들
BLOT = [[(.338, 3.56, .012), (.345, 3.47, .017), (.352, 3.40, .034)], [(.300, 3.385, .040), (.372, 3.372, .056), (.430, 3.355, .040)], [(.300, 3.385, .034), (.215, 3.372, .020), (.140, 3.378, .009)], [(.215, 3.372, .012), (.165, 3.345, .006)], [(.430, 3.360, .030), (.478, 3.335, .016), (.500, 3.300, .008)],
        [(.262, 3.370, .022), (.257, 3.25, .011), (.256, 3.15, .009), (.256, 3.135, .013)], [(.474, 3.335, .016), (.466, 3.20, .008), (.464, 3.12, .008), (.464, 3.108, .012)], [(.405, 3.35, .042), (.416, 3.22, .030), (.420, 3.08, .025), (.424, 2.92, .017), (.428, 2.76, .011), (.430, 2.66, .011), (.430, 2.638, .019)], [(.372, 3.35, .030), (.384, 3.25, .012), (.386, 3.20, .010)]]

class Carillon(Painter):
    BEND = dict(bell=48, case=48, copper=48, needle=48, ink=80, capb=40)      # 재질마다 먹선을 긋기 시작하는 꺾임(도)
    def run(s):
        ok = s.at.ok.astype(F4); s.ao = (blur(s.ao * ok, 2) / np.maximum(blur(ok, 2), 1e-3)).astype(F4) if s.ao.shape == ok.shape else s.ao
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def begin(s, i):
        n = super().begin(i)
        if not n: return n
        s.D = (s.P / K + A((0, Y0, 0), F4)).astype(F4); s.L = .64 * s.N[:, 1] + .56 * np.abs(s.N[:, 2]) - .30 * s.N[:, 0] - .10; q, a, b, cx = creases(s.p.mesh, s.BEND.get(s.p.mat, 34), .068 if s.p.mat == 'iron' else .040, .9 if s.p.mat == 'gear' else .45); R = []
        for m in (cx, ~cx):
            d, j = near(s.P, q[m], .055); k = np.nonzero(d < .055)[0]
            if len(k): a_, b_ = a[m][j[k]], (b - a)[m][j[k]]; p = s.P[k] - a_; t = clamp((p * b_).sum(1) / np.maximum((b_ * b_).sum(1), 1e-12)); d[k] = np.minimum(np.linalg.norm(p - b_ * t[:, None], axis=1), d[k])
            R.append(d)
        s.vx, s.cr = R[0], np.minimum(*R); return n
    # ── 붓 ──
    def pat(s, f, seed=0, st=(1, 1, 1), o=3): return clamp(.5 + (fbm(s.D * A(st, F4), f, seed, o) - .5) * 2.7)
    def dab(s, f, seed=0): return clamp(.5 + (fbm(s.D @ A([[.62, .5, .1], [-1.1, 1.3, .3], [.2, -.3, 1.0]], F4).T, f, seed, 3) - .5) * 2.7)      # 비스듬히 문지른 자국
    def crisp(s, c, n=11, soft=.20):
        """번진 색을 붓 자국처럼 몇 단계로 끊는다"""
        L = np.maximum(lum(c), 1e-3); x = L * n + (n3(s.D * A((1, .6, 1), F4), 15, 92) - .5) * .55; i = np.floor(x); return c * ((i + smooth(.5 - soft, .5 + soft, x - i)) / n / L).astype(F4)[:, None]
    def cast(s, key, views, warp=None, lo=.22, hi=.50, vis=True, eps=.05):
        """설정화의 붓 자국. 가장 마주 보는 장면을 고르되 가린 자리는 다음 장면으로 메운다. 결과: 색, 믿을 만한 정도"""
        n = len(s.D); C, W_, B_ = np.zeros((n, 3), F4), np.zeros(n, F4), np.zeros(n, F4); j = (n3(s.D, 5, 91) - .5) * .22
        for v in views:
            sh = s.sheets[v]; nd = (s.N @ sh.dir).astype(F4); k = np.nonzero(nd > lo)[0]
            if not len(k): continue
            q = s.D[k] if warp is None else warp(s.D[k], sh); a, m = sh.tint(key); X, Y = sh.cx + (q @ sh.side) * 175, 1137 - q[:, 1] * 175; w = sample(m, X, Y) * smooth(lo, hi, nd[k])
            if vis: w = w * sh.visible(s.P[k], eps)
            g = w * np.exp(16 * (nd[k] + j[k] * (1 if v in 'FB' else -1))); C[k] += sample(a, X, Y) * g[:, None]; W_[k] += g; B_[k] = np.maximum(B_[k], w)
        return s.crisp(C / np.maximum(W_, 1e-6)[:, None]), clamp(B_).astype(F4)
    def lines(s, c, lw=.008, ink=.92, wear=.7, hi=None, brk=.14):
        """모서리의 먹선과 그 곁의 닳은 자리"""
        w = lw * (.66 + .68 * n3(s.D, 7, 77))
        if wear: e = smooth(w * 1.0, w * 1.5, s.cr) * smooth(lw * 4.4, lw * 2.6, s.vx + (n3(s.D, 22, 80) - .5) * lw * 1.6) * smooth(.42, .47, fbm(s.D, 8, 79, 2)); c = mixc(c, clamp(c * 1.40 + .05) if hi is None else hexc(hi), e * wear)
        return mixc(c, INK, line(s.cr, w, .0024) * ink * smooth(brk - .05, brk + .03, n3(s.D, 6, 78)))
    def pins(s, c):
        """못 둘레의 먹과 그 아래의 그늘"""
        P, R = A([p for p, _ in PINS]), A([r for _, r in PINS]); d, j = near(s.D, P - (0, .016, 0), .09); c = mixc(c, c * .52, smooth(2.0, 1.15, d / R[j]) * (near(s.D, P, .09)[0] > R[j] * 1.02) * (d < .09) * .75); d, j = near(s.D, P, .09); e = d - R[j]; return mixc(c, INK, smooth(-.0025, .0005, e) * smooth(R[j] * .30 + .0025, R[j] * .30 - .0020, e) * (d < .09) * .92)
    def rings(s, c, o, z, R, h0=-9.0):
        """회전체를 도는 먹선. R: [(반지름, 반너비)]"""
        z = norm(A(z, float)).astype(F4); q = s.D - A(o, F4); h = q @ z; r = np.linalg.norm(q - np.outer(h, z), axis=1); w = .7 + .6 * n3(s.D, 6, 76)
        for x, k in R: c = mixc(c, INK, line(r - x, k * w, .0024) * (h > h0) * .90)
        return c
    def scratch(s, c, k=1.0, f=1.0):
        q = s.D @ A([[.7, .5, .1], [-.5, .8, .2], [.1, -.2, .95]], F4).T * f; g = smooth(.80, .84, n3(q * A((3.4, 74, 9), F4), 1.0, 51)) * smooth(.62, .68, n3(s.D, 5 * f, 52)) * k; c = c * (1 - g * .32)[:, None]
        g = smooth(.82, .86, n3(q[:, [1, 0, 2]] * A((3.8, 82, 9), F4), 1.0, 53)) * smooth(.58, .64, n3(s.D, 4.6 * f, 54)) * k; return c * (1 + g * .38)[:, None]
    def nicks(s, c, n, seed, L=(.025, .085), w=.0042, ok=None):
        """군데군데 찍히고 갈라진 자국: 먹선 하나와 그 아래의 빛"""
        rs = np.random.RandomState(seed); k = np.arange(len(s.D)) if ok is None else np.nonzero(ok)[0]
        if not len(k): return c
        Q, W_ = [], []
        for i in rs.choice(k, n):
            b = basis(s.N[i].astype(float)); a = rs.uniform(-.9, .9) + (math.pi / 2 if rs.rand() < .35 else 0); t, o = b[:, 0] * math.cos(a) + b[:, 1] * math.sin(a), b[:, 1] * math.cos(a) - b[:, 0] * math.sin(a); l = rs.uniform(*L); u = np.linspace(-1, 1, 44); z = np.interp(u, np.linspace(-1, 1, 6), np.cumsum(rs.normal(0, .0042, 6))); Q.append(s.D[i] + np.outer(u * l / 2, t) + np.outer(z + u * u * rs.uniform(-.012, .012), o)); W_.append(w * (1 - u ** 4) * rs.uniform(.7, 1.3) + .0006)
        Q, W_ = np.vstack(Q), np.concatenate(W_); d, j = near(s.D, Q - (.002, .008, 0), .03); c = mixc(c, clamp(c * 1.35 + .04), smooth(W_[j] * 1.5, W_[j] * .8, d) * (d < .03) * .7); d, j = near(s.D, Q, .03); return mixc(c, INK, smooth(W_[j] * 1.35, W_[j] * .65, d) * (d < .03) * .88)
    def hard(s, cols, key='brass', views='', k=.75, base=.50, f=4.2, st=(1, 1, 1), amp=.46, form=.17, lw=.008, ink=.92, wear=.7, met=1.0, scr=1.0, warp=None, hat=.6, extra=None, vis=True, sh=0.0, hi=None, lo=.30, hi_=.58, brk=.14):
        """딱딱한 재질: 붓 얼룩으로 칠한 바탕에 설정화의 색을 옮기고, 모서리에 먹선을 긋는다"""
        sh = sh + form * s.N[:, 1] + .05 * s.N[:, 2]; c = ramp(base + amp * (s.pat(f, 11 + s.i, st) - .5) + amp * .40 * (s.pat(f * 3.3, 12 + s.i, st) - .5) + sh, cols)
        if views: q, w = s.cast(key, views, warp, lo, hi_, vis); c = mixc(c, q * (1 + .9 * clamp(sh, -.3, .3))[:, None], w * k)
        if extra: c = extra(c)
        c = c * lerp(.50, 1.0, smooth(.10, .72, s.AO))[:, None]; c = s.scratch(c, scr); c = s.lines(c, lw, ink, wear, hi, brk); c = s.pins(c); s.end(mixc(c, INK, smooth(.20, .07, s.AO) * .75), met, hat=hat)
    # ── 종 ──
    def around(s, p, sh):
        """종의 둘레를 도면의 원근에 맞춘다"""
        r = np.maximum(np.hypot(p[:, 0], p[:, 2]), .05); z = p @ sh.dir.astype(F4); k = curve1(DROP, p[:, 1])[:, 0 if sh.name in 'FB' else 1]; q = p * (1 / (1 - z / 17.0))[:, None]; q[:, 1] = p[:, 1] - k * z / r; return q.astype(F4)
    def rust_(s, c, k=1.0, th=.0):
        """녹청: 못과 턱 아래로 흘러내린 얼룩. th가 크면 적게 낀다"""
        y = s.D[:, 1]; an = np.arctan2(s.D[:, 0], s.D[:, 2]); a = s.pat(1.9, 31, (1, .42, 1)); b = s.pat(6.5, 32, (1, .55, 1)); m = smooth(.70 + th, .715 + th, a * .70 + b * .30 + .10 * smooth(.35, .75, n2(an * 6.0, y * .5, 33)))
        return mixc(c, ramp(.45 + .8 * (s.pat(7, 34, (1, .6, 1)) - .5), PA), m * k)
    def m_bell(s):
        D, N = s.D, s.N; sec = np.round(s.a('sec')).astype(int); y = D[:, 1]; an = np.arctan2(D[:, 0], D[:, 2]); isin = lambda *k: np.isin(sec, k); face, rid = isin(2, 3, 5, 7, 9, 11, 12), isin(4, 6, 8, 10)
        s.D = np.where(isin(7, 9, 5)[:, None], D * A((1, .30, 1), F4), D * A((1, 1.7, 1), F4)); a, b, e = s.pat(2.6, 1), s.pat(7.5, 2), s.pat(19, 3, o=2); s.D = D
        c = ramp(.47 + .34 * (a - .5) + .22 * (b - .5) + .08 * (e - .5) + .06 * N[:, 1], BZ); c = s.rust_(c, .9 * face)
        q, w = s.cast('bronze', 'FLRB', warp=s.around, vis=False); c = mixc(c, q * (1 + .10 * (e - .5))[:, None], w * face * smooth(.012, .030, s.cr) * .92)
        # 턱: 위는 밝고 아래는 어둡게 도는 둥근 띠
        c = mixc(c, ramp(.47 + .36 * N[:, 1] + .26 * (b - .5) + .14 * (a - .5), BZ), rid * 1.0); c = mixc(c, s.rust_(c, .80 * rid * smooth(.50, .53, .42 * n2(an * 15 + 11, y * 26, 36) + .30 * n2(an * 37, y * 40, 37) + .20 * (1 - N[:, 1]))) * (.90 + .22 * N[:, 1])[:, None], rid * 1.0)
        # 소용돌이 무늬를 새긴 띠 둘
        for k, n, y0, y1 in ((9, 20, 2.916, 3.136), (5, 26, 1.583, 1.762)):
            t = np.nonzero(sec == k)[0]
            if not len(t): continue
            u = np.abs(an[t]) / TAU * n; i = np.floor(u); x = (u - i - .5) * 1.17; v = ((y[t] - y0) / (y1 - y0) - .5) * 1.02; f = np.where(i % 2 == 0, 1.0, -1.0); L = curl(); cell = L + [l_ * (1, -1, 1) + (o, 0, 0) for o in (1.17, -1.17) for l_ in L]; X = np.stack([x, v * f], 1); wob = (n3(D[t], 9, 41) - .5)[:, None] * .035
            g = strokes(X + wob, cell); h = strokes(X + wob + np.stack([np.full(len(t), -.045), .050 * f], 1), cell); d = c[t]; d = d * (.93 + .10 * b[t])[:, None]; d = mixc(d, hexc(BZ[5]), h * (1 - g) * .50); d = mixc(d, hexc('#2b1c10'), g * (.72 + .25 * n3(D[t], 13, 42))); c[t] = d
        c = s.nicks(c, 46, 7, ok=isin(2, 3, 7, 11))
        # 금의 벽과 안쪽
        c = mixc(c, ramp(.20 + .35 * (b - .5), BZ), (sec == 20) * 1.0); c = mixc(c, ramp(.16 + .25 * (a - .5), BZ) * .72, isin(0) * 1.0); c = mixc(c, ramp(.34 + .3 * (b - .5), BZ), isin(1) * .8)
        c = c * lerp(.58, 1.0, smooth(.10, .70, s.AO))[:, None]; c = s.scratch(c, .55, .7); c = s.lines(c, .0125, .94, .75, brk=.07); c = s.pins(c)
        # 튄 먹
        t = np.nonzero((D[:, 2] > 0) & (y > 2.55) & isin(7, 8, 9, 10, 11, 12) & (D[:, 0] > .05))[0]; X = D[t][:, :2] + (np.stack([n3(D[t], 16, 61), n3(D[t], 16, 62)], 1) - .5) * .018; d = np.full(len(t), 9.0)
        for l_ in BLOT: l_ = A(l_); r, j, u = segs(X, l_[:-1, :2], l_[1:, :2]); d = np.minimum(d, r - (l_[j, 2] + (l_[j + 1, 2] - l_[j, 2]) * u))
        g = smooth(.0035, -.0035, d); gl = smooth(-.010, -.014, d) * smooth(.62, .66, n3(D[t] * A((1, .45, 1), F4), 13, 63)) * .5; c[t] = mixc(mixc(c[t], hexc('#0d0b0c'), g), hexc('#4b4a55'), gl); blot = np.zeros(len(y), F4); blot[t] = g
        s.end(c, .85 * (1 - blot) * (1 - .7 * smooth(.0, .06, c[:, 1] - c[:, 0])), hat=.6 * (1 - blot))
    def m_rivet(s): s.hard(BS, base=.52, f=11, amp=.20, form=.42, lw=.006, ink=.0, wear=.0, scr=.2)
    def m_case(s):
        if s.p.name == 'flange': return s.hard(BS, 'brass', 'LFB', k=.55, base=.43, f=3.2, amp=.42, form=.10, lw=.0105, scr=.8, extra=lambda c: s.rings(s.rust_(c, .85, .05), FLC, AX, ((.299, .0085), (.374, .0050))), sh=.16 * s.L - .02)
        q = (s.D - DC) @ DR; a = np.arctan2(q[:, 0], q[:, 1]); sh = .13 * np.cos(a + .6) * smooth(-.07, -.05, q[:, 2]) - .02; s.hard(BS, 'brass', 'FLR', k=.55, base=.44, f=3.0, amp=.42, form=.12, lw=.0105, scr=.8, warp=s.around, extra=lambda c: s.rings(s.rust_(c, .85, .05), DC, DN, ((.579, .0050), (.532, .0075), (.500, .0105)), -.06), sh=sh)
    def m_copper(s): s.hard(CU, base=.44, f=7, form=.24, lw=.007, scr=.5)
    # ── 문자판 ──
    def m_dial(s):
        q = (s.D - DC) @ DR; u, v = q[:, 0], q[:, 1]; r = np.hypot(u, v); a = np.arctan2(u, v); n, m = s.pat(3.4, 5), s.pat(11, 6); c = mixc(np.repeat(hexc('#efe4c0')[None], len(u), 0), hexc('#dccb9b'), smooth(.18, .50, r + (n - .5) * .16)); c = mixc(c, hexc('#d0bc8a'), smooth(.76, .775, n * .75 + m * .25) * .55 * smooth(.14, .30, r)); c = mixc(c, hexc('#bba06e'), smooth(.84, .855, n * .6 + m * .4) * .45 * smooth(.14, .30, r)); c = c * (1 + (s.pat(26, 7, o=2) - .5) * .05)[:, None]
        c = mixc(c, hexc('#a0865a'), smooth(.435, .489, r) * .50); w = .0030 * (.7 + .6 * n3(s.D, 30, 8)); ink = np.zeros(len(u), F4)
        for x, k in ((.476, 1.3), (.450, .9), (.336, 1.3), (.320, .7)): ink = np.maximum(ink, line(r - x, w * k, .0016))
        d = np.abs((np.degrees(a) / 6 + .5) % 1 - .5) * math.radians(6) * r; ink = np.maximum(ink, line(d, .0019, .0012) * (r > .450) * (r < .476)); d = np.abs((np.degrees(a) / 30 + .5) % 1 - .5) * math.radians(30) * r; ink = np.maximum(ink, line(d, .0042, .0014) * (r > .447) * (r < .476)); ink = np.maximum(ink, strokes(np.stack([u, v], 1) + (np.stack([n3(s.D, 40, 9), n3(s.D, 40, 10)], 1) - .5) * .003, roman(), .30))
        c = mixc(c, hexc('#241a13'), ink * (.80 + .20 * n3(s.D, 22, 11))); c = mixc(c, hexc('#8d7146'), smooth(.0022, .0, np.abs(n3(s.D * A((1, 1, 0), F4), 5.5, 12) - .5) * .06) * smooth(.60, .72, n3(s.D, 3.0, 13)) * .55); s.end(c * lerp(.66, 1.0, smooth(.15, .78, s.AO))[:, None], 0.0, hat=.5, glow=smooth(.50, .485, r) * (1 - .9 * ink))      # 문자판은 속에서 빛난다
    def m_black(s): c = ramp(.30 + .40 * (s.pat(9, 14) - .5) + .10 * s.N[:, 2], ['#120e0d', '#1f1917', '#2e2622', '#463b34']); s.end(mixc(c, hexc('#6a5a4c'), smooth(.011, .005, s.vx) * .8), .35, hat=.2)
    # ── 정수리와 망치 ──
    def m_brass(s): s.hard(BS, 'brass', 'FB', k=.55, base=.45, f=4.0, form=.06, sh=.17 * s.L, lw=.0090)
    def m_gear(s): s.hard(BS, 'brass', 'FB' if s.p.name != 'disc' else '', k=.45, base=.46, f=5.0, amp=.40, form=.05, sh=.12 * s.L, lw=.0074, scr=.6, brk=-1)
    def m_hammer(s):
        k = s.p.name[:5]; p, h = HAM[k]; D = norm(h - p); q = norm(np.cross(Z1, D)); o = (s.D - h) @ q; low = -(s.N @ D); claw = (o > .19) * (s.p.name == k) * (k != 'ham0L')
        def ex(c): t = o * 17 + n2(o * 30, s.D[:, 2] * 14, 87) * .7; g = line(np.abs(t % 1 - .5), .10, .05) * smooth(.05, .35, low + .5 * (n3(s.D, 20, 88) - .5)); return mixc(c, INK, g * claw * .75)
        s.hard(BS, 'brass', 'FB', k=.58, base=.46, f=4.4, form=.08, sh=.17 * s.L - .10 * claw * smooth(-.1, .5, low), lw=.0088, extra=ex)
    def m_ball(s):
        an = np.arctan2(s.D[:, 0], s.D[:, 2]); la = (s.D[:, 1] - BALL) / .182; on = lambda o: (an - o + math.pi / 2) % math.pi - math.pi / 2; nz = n2(an * 3.1 + 5, la * 3.4, 90) - .5
        def ex(c):
            a = on(-.42); d = np.hypot(a / .62, (la + .38) / .30) + .55 * nz; c = mixc(c, hexc('#a07b48'), smooth(1.0, .95, d) * .80); c = mixc(c, hexc('#c49c61'), smooth(.52, .47, np.hypot((a + .06) / .66, (la + .33) / .32) + .4 * nz) * .75)
            b = on(.74); t = (la * .62 + b * .80) * 4.3; g = line(np.abs(t % 1 - .5), .105, .045) * smooth(.36, .43, n2(np.floor(t) * 7.3, (la - b) * 2.2, 91)) * smooth(.50, .40, np.abs(b)) * smooth(.62, .50, np.abs(la + .10)); return s.rust_(mixc(c, INK, g * .85), .85, .05)      # 왼쪽의 빛과 오른쪽의 빗금
        s.hard(BZ, base=.27, f=4.6, amp=.26, form=.04, sh=.10 * s.L, scr=.25, extra=ex)
    def m_wood(s):
        p, h = HAM[s.p.name[:-1]]; d = norm(h - p); q = s.D - p; t = q @ d; e = q - np.outer(t, d); b = basis(d); an = np.arctan2(e @ b[:, 1], e @ b[:, 0]); g = n2(an * 3.2 + 9, t * 1.5, 21) * .6 + n2(an * 8 + 5, t * 3.2, 22) * .4; c = ramp(.42 + 1.0 * (g - .5) + .20 * s.L, WD, .22)
        c = mixc(c, hexc('#1f1412'), smooth(.80, .84, n2(an * 6 + 3, t * 2.2, 23)) * .75); c = c * lerp(.50, 1.0, smooth(.12, .70, s.AO))[:, None]; s.end(c, 0.0, hat=.8)
    # ── 팔 ──
    def long(s, p, sh):
        """짧게 줄인 아래팔을 도면의 길이로 늘리고, 망치를 도면마다의 각으로 돌린다"""
        d = (p - E) @ FA; q = p + np.outer(CUT * np.interp(d, [.34, L2 - .43], [0, 1]), FA); m = d > L2 - .27; a = math.radians(14) if sh.name in 'FB' else -TURN; c = H + FA * CUT; e = q - c; u, z, x = e @ FA, e @ FZ, e @ FX; r = c + np.outer(u, FA) + np.outer(z * math.cos(a) - x * math.sin(a), FZ) + np.outer(z * math.sin(a) + x * math.cos(a), FX); return np.where(m[:, None], r, q).astype(F4)
    def slot(s, c, o, z, r, up, w=.0155):
        """일자 나사 홈"""
        q = s.D - A(o, F4); x = norm(A(up, float) - norm(z) * (A(up, float) @ norm(z))); t = np.cross(norm(z), x); u, v = q @ x, q @ t; d = np.maximum(np.abs(v) - w, np.abs(u) - r); on = (q @ norm(z)) > 0; c = mixc(c, hexc('#1c140e'), smooth(.0035, -.0035, d) * on * .95); return mixc(c, clamp(c * 1.6 + .10), smooth(.004, .007, d) * smooth(.018, .012, d) * (v > 0) * on * .55)
    def m_iron(s):
        f = s.p.name == 'fore'; o, ax = (E, FA) if f else (S, W); q = s.D - o; t = q @ ax; e = q - np.outer(t, ax); fist = smooth(L2 - .30, L2 - .26, t) if f else np.zeros(len(t), F4); an = np.arctan2(e @ FX, e @ FZ)
        def ex(c):
            a, b = s.dab(4.2, 71), s.dab(11, 72); c = mixc(c, ramp(.50 + .9 * (s.dab(9, 73) - .5) + .12 * s.L, RU), smooth(.585, .60, a * .74 + b * .26) * lerp(.16, .74, fist)); a, b = s.dab(4.6, 74), s.dab(12, 75); c = mixc(c, ramp(.5 + .8 * (b - .5), ['#454c4b', '#565f5e', '#697270']), smooth(.64, .655, a * .74 + b * .26) * lerp(.12, .62, fist))
            shaft = smooth(.20, .24, t) * (1 - fist); g = n2(an * 7 + 3, t * 2.4, 76) * .7 + n2(an * 15, t * 5, 77) * .3; c = mixc(c, INK, smooth(.71, .73, g) * smooth(.15, -.25, s.L) * shaft * .75)
            c = s.nicks(c, 26 if f else 8, 11, (.03, .13), .0040, fist > .5 if f else t > .5)
            return s.slot(c, E + EX * .19, EX, .080, (0, .66, -.75)) if f else c
        s.hard(IR, 'iron', 'FLB', k=.34, base=.40, f=3.6, amp=.34, form=.02, sh=.25 * s.L, lw=.0092, wear=.62, scr=1.0, warp=s.long if f else None, extra=ex, met=.9, hi='#9a8e81', lo=.45, hi_=.72)
    def m_capb(s): s.hard(BS, base=.46, f=4.0, amp=.40, form=.04, sh=.20 * s.L, lw=.0085, extra=lambda c: s.slot(c, S + AX * .15, AX, .118, (0, .78, -.62)))
    def m_hose(s): c = ramp(.36 + .5 * (s.pat(8, 81) - .5) + .012 * clamp(s.cv, -30, 30) + .16 * s.L, ['#1b1918', '#2c2927', '#403c39', '#57524d', '#777067']); s.end(mixc(c, INK, smooth(-6, -26, s.cv) * .85) * lerp(.55, 1.0, smooth(.12, .72, s.AO))[:, None], .25)
    def gleam(s, c, t0, t1, col, k=.8):
        """침을 따라 끊기며 흐르는 빛"""
        q = s.D - NB; t = q @ NV; e = q - np.outer(t, NV); u = norm(A((0, 1.0, 0)) - NV * NV[1]); a = np.arctan2(e @ np.cross(NV, u), e @ u); w = .10 + .17 * n2(t * 9, a * 0 + 3, 85); g = np.maximum(line(a - 1.42 + .08 * np.sin(t * 11), w, .05), line(a + .62, w, .05)) * smooth(.30, .34, n2(t * 6, a * 0 + 7, 86)); g = np.maximum(g, np.maximum(line(a - 1.95, w * .35, .04), line(a + 1.15, w * .35, .04)) * smooth(.45, .50, n2(t * 8, a * 0 + 5, 89)) * .7); return mixc(c, hexc(col), g * smooth(t0, t0 + .02, t) * smooth(t1, t1 - .12, t) * (np.linalg.norm(e, axis=1) < .072) * k)
    def m_needle(s): c = ramp(.38 + .5 * (s.pat(6, 82) - .5) + .26 * s.L, ['#171516', '#282527', '#3d383b', '#575155', '#7b7478']); c = s.gleam(s.scratch(c, .8), .02, .42, '#b8b0b4', .85); s.end(s.lines(c, .007, .8, .5) * lerp(.55, 1.0, smooth(.12, .72, s.AO))[:, None], .9)
    def m_ink(s): c = ramp(.16 + .22 * (s.pat(7, 83) - .5) + .10 * s.N[:, 1], ['#0a0809', '#131013', '#221f26', '#3d3a46']); c = mixc(c, hexc('#6f6d7e'), smooth(.74, .80, s.N[:, 1] * .75 + .25 * n3(s.D, 14, 84) + .05) * .5); s.end(s.gleam(c, .39, 1.16, '#a3a1ac', .85), .35, hat=.1)
