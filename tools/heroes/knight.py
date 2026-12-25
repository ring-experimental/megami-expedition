"""태엽 기사: 판갑은 관절마다 통째로 붙고, 찢어진 천과 허벅지 판은 다리를 따라 흔들린다. 묶는 자세가 도면(ref/knight_turn.png)의 자세와 같다"""
import os
from kit import *
from machine import *
from atlas import Part
import kai_body as KB
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref').replace('\\', '/') + '/'
HEIGHT = 1.66
HIP, SPINE, HEAD, UP, LEG, HK = .600, .640, 1.190, .2657, .250, 1.55
SH = A((.275, 1.100, -.055)); EL = SH + norm(A((.110, -.240, -.030))) * UP; WR = EL + norm(A((.017, -.245, .072))) * UP * .95
HJ = A((.158, HIP, .0)); KN = HJ + norm(A((.022, -.248, .004))) * LEG; AN = KN + norm(A((.000, -.250, -.022))) * LEG; YAW = .42
ARM, FORE, THIGH, SHIN = Limb(SH, EL - SH), Limb(EL, WR - EL), Limb(HJ, KN - HJ), Limb(KN, AN - KN)
def handp(q): q = A(q, float) * HK; return WR + FORE.D * q[..., 1:2] + FORE.X * q[..., 0:1] + FORE.Z * q[..., 2:3]
FT = rot('y', YAW); foot = lambda q: A(q, float) @ FT.T + A((AN[0], 0, AN[2]))
KEYC = A((0, 1.045, -.232))
PI = math.pi

# ───────────────────────── 투구 ─────────────────────────
class Helm(Loft):
    """앞은 뱃머리처럼 꺾이고 옆과 뒤는 둥근 통. e는 앞쪽의 네모진 정도"""
    def raw(s, th, y):
        th, y = np.broadcast_arrays(A(th, float), A(y, float)); w, zf, zb, e, zc = s.at(y); c, q = np.cos(th), np.sin(th); e = np.where(c > 0, e, 2.25)
        return np.stack([w * np.sign(q) * np.abs(q) ** (2 / e), y, zc + np.where(c > 0, zf - zc, zc - zb) * np.sign(c) * np.abs(c) ** (2 / e)], -1)
HS = Helm([(1.16, .118, .172, -.128, 1.50), (1.20, .128, .181, -.132, 1.50), (1.25, .1385, .186, -.1350, 1.50), (1.30, .1415, .191, -.1330, 1.50), (1.340, .1415, .195, -.1290, 1.52), (1.370, .1405, .193, -.1240, 1.54), (1.42, .1360, .184, -.1150, 1.60), (1.47, .1280, .172, -.1030, 1.70), (1.50, .1210, .162, -.0950, 1.78), (1.53, .1180, .158, -.0920, 1.8)], zc=.006)
class Wrap:
    """겉면을 가로 호의 길이와 높이로 편다"""
    def __init__(s, L, y): t = np.linspace(0, PI, 1441); s.t, s.P = t, L.raw(t, y); s.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.P, axis=0), axis=1))]
    def th(s, a): return np.sign(a) * np.interp(np.abs(a), s.s, s.t)
    def x(s, x): i = int(np.argmax(s.P[:, 0])); return np.sign(x) * np.interp(np.abs(x), s.P[:i + 1, 0], s.s[:i + 1])
    def z(s, z): return float(np.interp(-z, -s.P[:, 2], s.s))
HW = Wrap(HS, 1.36)
hs = lambda a, b, o=0.0: HS(HW.th(A(a, float)), b, o)
sym = lambda q: list(q) + [(-a, b) for a, b in q[::-1] if abs(a) > 1e-9]

def helmet():
    I, B, RV, X, Z = [], [], [], HW.x, HW.z
    # 머리통: 옆과 뒤는 아래까지, 앞은 눈 위까지만
    th = np.linspace(0, TAU, 120, endpoint=False); d = np.minimum(th, TAU - th); yb = lerp(1.412, 1.262, smooth(.86, 1.12, d)); v = np.linspace(0, 1, 26); I.append(shell(HS(th[None] + 0 * v[:, None], lerp(yb[None], 1.500, v[:, None])), .006, closed_u=True))
    a = np.linspace(1.16, TAU - 1.16, 90); q = HS(a, 1.263, .001); B.append(sweep(q, .0095, .0125, n=12, up=(0, 1, 0)))
    # 정수리의 못 박은 띠와 뚜껑: 앞이 조금 낮다
    tilt = lambda P: P + A((0, 1.0, 0)) * (-.085 * P[..., 2:3]); th = np.linspace(0, TAU, 96, endpoint=False); R = [HS(th, 1.4880, .0010), HS(th, 1.4895, .0060), HS(th, 1.5040, .0080), HS(th, 1.5190, .0070), HS(th, 1.5230, .0040)]; g, _ = plate(tilt(np.stack(R)), .004, c=(0, 1.504, .03), closed_u=True); I += g
    c = A((0, 0, .030)); top = HS(th, 1.5215, .0040); rows = [top] + [A((0, 1.5215 + .0290 * (1 - s ** 2.2), 0)) + c + (top - A((0, 1.5215, 0)) - c) * A((s, 0, s)) for s in (.985, .93, .84, .70, .52, .32, .14)]; m = grid(tilt(np.stack(rows)), closed_u=True); f = fan(tilt(rows[-1]), tilt(A((0, 1.5505, .030))));
    for k in (m, f):
        if k.normals()[:, 1].sum() < 0: k.flip()
    I.append(weld(join([m, f])))
    for i in range(12): t = (i + .5) / 12 * TAU; p = tilt(HS(np.array([t]), np.array([1.5045]), .0078))[0]; RV.append(stud(p, HS.normal(np.array([t]), np.array([1.5045]))[0], .0066, .0050))
    # 놋쇠 십자와 눈 둘레, 경첩까지 한 판
    s0, zb = Z(.008), 1.395; sl = [(0, 1.3725), (X(.050), 1.3780), (X(.100), 1.3870), (Z(.080), 1.3895), (Z(.071), 1.3860), (Z(.074), 1.3700), (Z(.082), 1.3610), (X(.100), 1.3580), (X(.050), 1.3480), (0, 1.3390)]
    boss = [(s0 + math.cos(t) * .0310, zb + math.sin(t) * .0310) for t in np.linspace(2.35, -2.10, 16)]
    q = [(0, 1.5120), (X(.0150), 1.4960), (X(.0310), 1.4800), (X(.0205), 1.4620), (X(.0180), 1.4350), (X(.0210), 1.4100), (X(.0360), 1.3985), (X(.0800), 1.4030), (X(.1180), 1.4100), (Z(.045), 1.4150)] + boss + [(Z(.030), 1.3580), (Z(.045), 1.3470), (Z(.080), 1.3420), (X(.1060), 1.3370), (X(.0600), 1.3260), (X(.0300), 1.3180), (X(.0205), 1.3060), (X(.0185), 1.2700), (X(.0185), 1.2150), (X(.0150), 1.1900), (0, 1.1790)]
    B.append(panel(lambda a, b: hs(a, b), rounded(sym(q), .0040, .0055), th=.0085, off=.0035, h=.0078, r=.0042, holes=[rounded(sym(sl), .0030, .0050)]))
    B.append(turned([(.0215, 0), (.0215, .0035), (.0185, .0060), (.0150, .0062), (.0140, .0045), (.0060, .0045), (.0050, .0075), (0, .0082)], hs(s0, zb, .0100), HS.normal(HW.th(A([s0])), A([zb]))[0], 28)); B[-1] = join([B[-1], B[-1].mirror()])
    for a, b in ((X(.0145), 1.4780), (X(.0150), 1.3935), (X(.0110), 1.3215), (X(.0135), 1.2000), (X(.128), 1.4030)):
        for k in (1, -1): p = hs(A([a * k]), A([b]), .0118)[0]; RV.append(stud(p, HS.normal(HW.th(A([a * k])), A([b]))[0], .0050, .0036, 12))
    # 얼굴 가리개: 세로 숨구멍 셋씩
    q = [(0, 1.3300), (X(.0600), 1.3380), (X(.1100), 1.3480), (Z(.040), 1.3560), (Z(.030), 1.3500), (Z(.044), 1.3150), (Z(.046), 1.2820), (Z(.040), 1.2580), (Z(.062), 1.2500), (X(.1150), 1.2420), (X(.0800), 1.2250), (X(.0400), 1.2020), (0, 1.1830)]
    slit = lambda x, a, b: [(X(x) + dx, y) for dx, y in rounded([(-.0066, a), (.0066, a), (.0066, b), (-.0066, b)], .0060, .0045)]
    H = [[(k * a, b) for a, b in slit(x, y0, y1)] for x, y0, y1 in ((.0375, 1.2290, 1.3040), (.0625, 1.2400, 1.3110), (.0865, 1.2530, 1.3160)) for k in (1, -1)]
    I.append(panel(lambda a, b: hs(a, b), rounded(sym(q), .0040, .0055), th=.0055, off=.0005, h=.0078, r=.0030, holes=H))
    # 안쪽의 어둠과 눈빛
    a, b = np.meshgrid(np.linspace(-1.25, 1.25, 41), np.linspace(1.19, 1.416, 15)); D = grid(HS(a, b, -.0110)); D = D if D.normals()[:, 2].sum() > 0 else D.flip()
    e = lambda a, b: hs(a, b, -.0075); E = [panel(e, [(k * (X(.0600) + math.cos(t) * .0360), 1.3680 + .0030 * math.cos(t) + math.sin(t) * .0085 * (1 - .35 * math.cos(t) ** 2)) for t in np.linspace(0, TAU, 28, endpoint=False)][::k], th=.0012, h=.005, r=.001, back=False) for k in (1, -1)]
    for k, m in zip((1, -1), E): m.attr['eu'] = (m.attr['pa'] * k - X(.0600)) / .0360; m.attr['ev'] = (m.attr['pb'] - 1.3680) / .0085
    return {'helm': I, 'hbrass': B, 'hrivet': RV, 'void': [D], 'eye': E}

def crest():
    """투구 위의 붉은 솔과 놋쇠 받침. 옆 도면의 윤곽을 따라 부채처럼 편다 (z 앞, y 위)"""
    zy = lambda q: np.stack([.030 - A(q, float)[:, 0], A(q, float)[:, 1]], 1); n = 150
    base = resample(np.c_[zy([(-.093, 1.548), (-.050, 1.560), (.000, 1.566), (.050, 1.562), (.090, 1.547), (.122, 1.520), (.145, 1.475), (.158, 1.430), (.168, 1.405)]), np.zeros(9)], n)[:, :2]
    top = resample(np.c_[zy([(-.142, 1.620), (-.105, 1.638), (-.060, 1.650), (.000, 1.657), (.055, 1.653), (.105, 1.638), (.150, 1.606), (.188, 1.556), (.205, 1.505), (.218, 1.450), (.232, 1.412), (.250, 1.386)]), np.zeros(12)], n)[:, :2]
    s = np.linspace(0, 1, n); cut = np.zeros(n)
    for c, w, d in ((.175, .016, .16), (.500, .018, .20), (.735, .016, .15)): cut = np.maximum(cut, d * np.clip(1 - np.abs(s - c) / w, 0, 1))
    end = smooth(.86, 1.0, s); top = base + (top - base) * (1 - cut)[:, None]; hr = .0016 * np.sin(s * 210) * (np.sin(s * 57) * .5 + .8); rows = []
    for t, w in ((-.02, .0170), (.10, .0185), (.35, .0220), (.65, .0275), (.90, .0325), (.985, .0310), (1.0, .0240)):
        p = base + (top - base) * t; h = w * lerp(1, .62, end) * lerp(1.0, .86, smooth(.03, .0, s)) + hr * smooth(.0, .4, t); rows.append((p, h))
    L = [np.stack([h * k, p[:, 1], p[:, 0]], 1) for k in (1,) for p, h in rows] + [np.stack([0 * s, (top[:, 1]) + .0016, top[:, 0]], 1)] + [np.stack([-h, p[:, 1], p[:, 0]], 1) for p, h in rows[::-1]]
    G = np.stack(L); m = grid(G); ends = [fan(G[:, i], G[:, i].mean(0)) for i in (0, -1)]; m = weld(join([m] + ends));
    d = ((m.v[:, None, [2, 1]] - lerp(base, top, .5)[None]) ** 2).sum(2).argmin(1); m.attr['cs'] = s[d]; b_, t_ = base[d], top[d]; m.attr['ct'] = clamp(((m.v[:, [2, 1]] - b_) * (t_ - b_)).sum(1) / np.maximum(((t_ - b_) ** 2).sum(1), 1e-9))
    # 받침: 솔의 뿌리를 물고 있는 ㄷ자 띠
    T = norm(np.gradient(base, axis=0)); N = np.stack([-T[:, 1], T[:, 0]], 1); N *= np.sign((N * (top - base)).sum(1, keepdims=True)); i = np.arange(0, n, 3); q = base[i]; k = N[i]; sec = [(-.0225, -.020), (-.0250, -.004), (-.0250, .0050), (-.0215, .0075), (-.0190, .0040), (.0190, .0040), (.0215, .0075), (.0250, .0050), (.0250, -.004), (.0225, -.020)]
    H = np.stack([np.stack([np.full(len(q), x), q[:, 1] + k[:, 1] * y, q[:, 0] + k[:, 0] * y], 1) for x, y in sec]); h = weld(join([grid(np.concatenate([H, H[:1]]))] + [fan(H[:, j], H[:, j].mean(0)) for j in (0, -1)]))
    return {'crest': [m], 'hbrass': [h]}

def gorget():
    """목 가리개: 앞이 뾰족하게 꺾여 내려온 두 겹의 깃과, 그 안쪽에 선 옆깃"""
    I, RV = [], []; n = 112; a = np.linspace(0, TAU, n, endpoint=False); d = np.abs((a + PI) % TAU - PI); at = lambda k: curve1(k, d)
    def ring_(w, zf, zb, y, e=1.60):
        c, q = np.cos(a), np.sin(a); e = np.where(c > 0, e, 2.2); return np.stack([w * np.sign(q) * np.abs(q) ** (2 / e), y, np.where(c > 0, zf, zb) * np.sign(c) * np.abs(c) ** (2 / e)], 1)
    A0 = ring_(.150, .214, .124, at([(0, 1.163), (.35, 1.176), (.7, 1.197), (1.1, 1.212), (PI / 2, 1.226), (2.4, 1.246), (PI, 1.250)])); A1 = ring_(.171, .200, .168, at([(0, 1.092), (.35, 1.106), (.7, 1.126), (1.1, 1.142), (PI / 2, 1.156), (2.4, 1.186), (PI, 1.194)])); A2 = ring_(.192, .238, .207, at([(0, 1.036), (.35, 1.058), (.7, 1.082), (1.1, 1.108), (PI / 2, 1.128), (2.4, 1.140), (PI, 1.137)]))
    g, P = plate(np.stack([lerp(A0, A1, t) + A((0, 0, .004)) * math.sin(t * PI) for t in np.linspace(0, 1, 9)]), .0065, c=(0, 1.2, 0), closed_u=True, lip=.0034); I += g
    B1 = lerp(A1, A0, .10); B1 = B1 * A((1.022, 1, 1.018)); on = BODY(a, A2[:, 1], .0215) + A((0, 0, 1.0)) * (.016 * np.exp(-(d / .30) ** 2))[:, None]; A2 = np.where((d < 1.9)[:, None], on, lerp(on, A2, .5)); g, Q = plate(clear(np.stack([lerp(B1, A2, t) - A((0, 1, 0)) * .005 * math.sin(t * PI) + norm(B1 * A((1, 0, 1))) * .007 * math.sin(t * PI) for t in np.linspace(0, 1, 9)]), .0205), .0065, c=(0, 1.2, 0), closed_u=True, lip=.0042); I += g
    N = grid_normals(Q, True); row = 4
    for t in (.44, .72, 1.02, 1.9, 2.35, 2.75, PI):
        for k in ((1, -1) if t < 3 else (1,)): j = int(np.argmin(np.abs((np.arctan2(Q[row, :, 0], Q[row, :, 2]) - k * math.atan2(math.sin(t) * .18, math.cos(t) * .21) + PI) % TAU - PI))); RV.append(stud(Q[row, j] - N[row, j] * .0004, N[row, j], .0064, .0048))
    # 앞의 작은 덩굴 장식
    for k in (1, -1):
        q = [(k * x, y) for x, y in ((.016, 1.0720), (.026, 1.0690), (.031, 1.0770), (.040, 1.0850), (.050, 1.0820), (.053, 1.0900), (.046, 1.0940))]; p = np.array([Q[row, int(np.argmin(np.abs(Q[row, :, 0] - x) + (Q[row, :, 2] < 0) * 9))] for x, _ in q]); w = np.stack([A([x for x, _ in q]), A([y for _, y in q]), p[:, 2] + .0060], 1); w[:, 2] += (p[:, 1] - w[:, 1]) * .55; RV.append(sweep(spline(w, 26), np.r_[np.linspace(.0045, .0034, 20), np.linspace(.0032, .0014, 6)], .0030, n=8, cap=(.6, .6), up=(0, .4, 1)))
    # 옆깃: 투구 옆에 서 있는 판. 앞쪽 끝에 못
    for k in (1, -1):
        t = np.linspace(.84, 2.75, 40); c, q = np.cos(t), np.sin(t); e = np.where(c > 0, 1.8, 2.2); r = lambda w, zf, zb, y: np.stack([k * w * np.abs(q) ** (2 / e), y, np.where(c > 0, zf, zb) * np.sign(c) * np.abs(c) ** (2 / e)], 1); top = curve1([(.84, 1.236), (1.05, 1.256), (1.5, 1.262), (2.2, 1.256), (2.75, 1.246)], t); low = curve1([(.84, 1.158), (1.3, 1.190), (2.75, 1.215)], t)
        g, P = plate(np.stack([lerp(r(.158, .186, .128, low), r(.166, .196, .130, top), v) for v in np.linspace(0, 1, 7)]), .0060, c=(0, 1.2, 0), lip=.0034); I += g; N = grid_normals(P); j = 2 if abs(P[3, 0, 2]) > abs(P[3, -1, 2]) and P[3, 0, 2] > 0 else -3; RV.append(stud(P[3, j] - N[3, j] * .0004, N[3, j], .0066, .0050))
    M = lathe([(.112, 1.05), (.108, 1.12), (.103, 1.20), (.100, 1.30)], 48); M.v[:, 2] += .010
    return {'gorget': I, 'grivet': RV, 'mail': [M]}

# ───────────────────────── 몸통 ─────────────────────────
BODY = Loft([(.440, .200, .110, -.120), (.500, .205, .130, -.135), (.560, .208, .150, -.146), (.620, .208, .165, -.152), (.680, .208, .178, -.156), (.740, .209, .182, -.158), (.790, .213, .184, -.160), (.840, .226, .196, -.176), (.890, .238, .208, -.194), (.950, .246, .214, -.210), (1.010, .246, .211, -.220), (1.070, .232, .196, -.216), (1.120, .196, .172, -.196), (1.165, .150, .146, -.164), (1.200, .124, .128, -.138), (1.230, .112, .110, -.118)], 2.45)
bf = lambda x, y, o=0.0: BODY.front(x, y, o)
def clear(P, gap):
    """점이 몸통 속으로 들어가지 않게 가로로 밀어낸다"""
    t = np.linspace(0, TAU, 720, endpoint=False); S = P.shape; P = P.reshape(-1, 3).copy(); ph, r = np.arctan2(P[:, 0], P[:, 2]), np.hypot(P[:, 0], P[:, 2]); Y = np.linspace(P[:, 1].min(), P[:, 1].max(), 24); R = []
    for y in Y: q = BODY(t, y, gap); a = np.arctan2(q[:, 0], q[:, 2]); i = np.argsort(a); R.append(np.interp(ph, a[i], np.hypot(q[i, 0], q[i, 2]), period=TAU))
    R = np.stack(R); u = clamp((P[:, 1] - Y[0]) / (Y[-1] - Y[0])) * 23; i = np.minimum(u.astype(int), 22); w = u - i; k = np.arange(len(P)); b = R[i, k] * (1 - w) + R[i + 1, k] * w; g = np.maximum(b / np.maximum(r, 1e-6), 1); P[:, 0] *= g; P[:, 2] *= g; return P.reshape(S)
def torso():
    I, RV, M, LT, LB = [], [], [], [], []
    a = np.linspace(0, TAU, 128, endpoint=False); d = np.abs((a + PI) % TAU - PI)
    # 가슴·등판: 아래 테가 앞은 허리로 뾰족하게, 뒤는 활처럼
    lo = np.interp(d, [0, .25, .55, .85, 1.25, 1.75, 2.3, PI], [.792, .812, .842, .838, .822, .820, .846, .864]); lo = (np.roll(lo, 1) + 2 * lo + np.roll(lo, -1)) / 4; v = np.linspace(0, 1, 34)[:, None]; P = BODY(a[None] + 0 * v, lerp(lo[None], 1.196, v), 0.0); g, P = plate(P, .0075, c=(0, 1.0, 0), closed_u=True); I += g
    r = BODY(a, lo + .004, .003); I.append(sweep(resample(r, 170, True), .0060, .0078, n=10, closed=True, up=(0, 1, 0)))
    for t in (.62, .95, 2.30, 2.75):
        for k in (1, -1): y = np.interp(t, d[:65], lo[:65]) + .022; RV.append(stud(BODY(k * t, y, .0005), BODY.normal(k * t, y), .0060, .0045))
    # 옆구리의 죔쇠
    for k in (1, -1):
        t = np.linspace(1.22, 1.62, 9) * k; LT.append(strap(BODY(t, np.full(9, .876), .001), BODY.normal(t, np.full(9, .876)), .0145, .0050)); RV += [stud(BODY(x * k, .876, .0058), BODY.normal(x * k, .876), .0052, .0040) for x in (1.29, 1.55)]
    # 배의 이음판 두 겹과 사슬 옷
    for y0, y1, o in ((.786, .846, -.004), (.738, .800, .000)): R = np.stack([BODY(a, lerp(y0, y1, t), o + .0060 * math.sin(t * PI) + (.0035 if t < .1 else 0)) for t in np.linspace(0, 1, 6)]); g, _ = plate(R, .0055, c=(0, y0, 0), closed_u=True); I += g
    v = np.linspace(.455, .760, 18)[:, None]; M.append(grid(BODY(a[None] + 0 * v, v + 0 * a[None], -.008), closed_u=True)); M[-1] = M[-1] if (M[-1].normals() * (M[-1].v * A((1, 0, 1)))).sum() > 0 else M[-1].flip(); q = BODY(a, .455, -.008); f = fan(q, q.mean(0)); f = f if f.normals()[0, 1] < 0 else f.flip(); M.append(f)
    # 허리띠
    a = np.linspace(0, TAU, 96, endpoint=False); R = np.stack([BODY(a, y + 0 * a, o) for y, o in ((.6830, .0100), (.6850, .0170), (.7200, .0185), (.7550, .0170), (.7570, .0100))]); g, _ = plate(R, .006, c=(0, .72, 0), closed_u=True); LT += g
    c = bf(0.0, .7000, .0200); Z = Z1; LB.append(frame_loop(c + Z * .0045, A((1., 0, 0)), A((0, 1., 0)), Z, .0480, .0385, .0072, .22, 40)); LB.append(sweep(np.stack([c + A((-.046, 0, .007)), c + A((-.030, 0, .012)), c + A((-.006, 0, .009))]), .0048, n=10, up=Z))
    for x in (.104, -.066): p = np.linspace(-1, 1, 7); q = np.stack([bf(x, .7195 + t * .040, .0190) for t in p]); LT.append(strap(q, np.stack([BODY.normal(BODY.theta(x, .72), .72)] * 7), .0115, .0050))
    for x in (.085, .022, -.090): RV.append(stud(bf(x, .7000, .0200), BODY.normal(BODY.theta(x, .70), .70), .0048, .0034, 12))
    # 허벅지 판을 매단 가죽 고리 (앞뒤 좌우)
    for t in (.92, -.92, 2.42, -2.42): y = np.linspace(.752, .640, 12); q = BODY(np.full(12, t), y, .0205 + .008 * smooth(.70, .64, y)); LT.append(strap(q, BODY.normal(np.full(12, t), y), .0165 * np.r_[np.ones(10), .92, .60], .0050)); RV.append(stud(BODY(t, .6560, .0335), BODY.normal(t, .656), .0062, .0046))
    return {'breast': I, 'brivet': RV, 'mail': M, 'belt': LT, 'buckle': LB}

def cloth():
    """붉은 겉옷: 가슴의 찢긴 천, 허리에 감긴 천, 앞뒤로 늘어진 자락"""
    up = [(-.120, 1.105), (-.168, 1.085), (-.180, 1.040), (-.172, 1.000), (-.174, .970), (-.166, .935), (-.152, .912), (-.141, .926), (-.127, .903), (-.115, .913), (-.101, .886), (-.097, .861), (-.088, .860), (-.076, .836), (-.060, .806), (-.055, .833), (-.044, .841), (-.031, .811), (-.022, .833), (-.005, .831), (.012, .801), (.020, .791), (.028, .764), (.034, .786), (.050, .784), (.056, .761), (.066, .770), (.079, .751), (.092, .744), (.101, .770), (.118, .768), (.130, .744), (.145, .740), (.161, .712), (.162, .760), (.173, .781), (.177, .800), (.166, .836), (.179, .870), (.166, .900), (.176, .932), (.170, .960), (.181, 1.000), (.184, 1.045), (.168, 1.085), (.120, 1.105)]
    fold = lambda x, y: -.0065 * smooth(1.020, 1.075, y) + .0050 * np.sin(x * 46 + 1.2 + y * 5) * smooth(1.06, .92, y) + .0045 * np.sin(x * 27 - y * 21) + .006 * smooth(.92, .78, y)
    C = [panel(lambda a, b: bf(a, b, 0.0), outline(up, .0075), th=.0050, off=.0110, h=.0105, r=.0022, lift=lambda a, b: fold(a, b), holes=[rounded([(-.085, .866), (-.074, .858), (-.077, .843), (-.086, .850)], .001, .006), rounded([(.040, .834), (.052, .826), (.061, .808), (.047, .806)], .001, .006)])]
    lowq = [(-.146, .842), (-.110, .853), (-.085, .806), (-.050, .782), (.000, .764), (.050, .778), (.100, .768), (.150, .772), (.158, .690), (-.150, .690), (-.150, .776), (-.142, .802)]
    C.append(panel(lambda a, b: bf(a, b, 0.0), outline(lowq, .009), th=.0045, off=.0055, h=.011, r=.0020, lift=lambda a, b: .0035 * np.sin(b * 95 + a * 16)))
    q = [(-.128, .872), (.128, .872), (.128, .690), (-.128, .690)]; C.append(panel(lambda a, b: BODY.back(-a, b, 0.0), outline(q, .009), th=.0045, off=.0050, h=.011, r=.0020, lift=lambda a, b: .0040 * np.sin(b * 90 + a * 12)))
    low = [(-.112, .700), (.112, .700), (.115, .600), (.116, .450), (.117, .332), (.111, .309), (.095, .320), (.083, .299), (.072, .306), (.060, .284), (.055, .320), (.050, .336), (.045, .300), (.036, .268), (.022, .262), (.012, .239), (.000, .214), (-.015, .257), (-.028, .270), (-.035, .301), (-.047, .305), (-.053, .284), (-.062, .331), (-.070, .356), (-.078, .331), (-.085, .304), (-.093, .326), (-.100, .331), (-.105, .317), (-.114, .315), (-.115, .450), (-.114, .600)]
    wave = lambda x, y, s=1: (.0085 * np.sin(x * 62 * s + .6) + .0055 * np.sin(x * 107 * s - 1.1)) * smooth(.700, .560, y)
    def front(a, b): b = A(b, float); z = .1980 + .0100 * smooth(.70, .50, b) - .0120 * smooth(.45, .22, b); return np.stack([A(a, float), b, z - 2.6 * a * a * smooth(.72, .60, b) - 1.4 * a * a], -1)
    dia = lambda x, y, w, h, t=0.0: [(x + t, y + h), (x + w, y), (x, y - h), (x - w, y + .004)]
    C.append(panel(front, outline(low, .0085), th=.0052, off=.0, h=.0105, r=.0022, lift=lambda a, b: wave(a, b), holes=[rounded(dia(-.081, .421, .0095, .032), .001, .007), rounded(dia(.077, .392, .0120, .034), .001, .007)]))
    def rear(a, b): b = A(b, float); z = -.1700 - .0230 * smooth(.70, .45, b) - .0080 * smooth(.45, .22, b); return np.stack([-A(a, float) * (1 + .12 * smooth(.70, .55, b)), b, z + 2.2 * a * a * smooth(.72, .60, b) + 1.2 * a * a], -1)
    C.append(panel(rear, outline([(x, y) for x, y in low], .0085), th=.0052, off=.0, h=.0105, r=.0022, lift=lambda a, b: wave(a, b, .9), holes=[rounded(dia(-.081, .392, .0085, .022), .001, .007), rounded(dia(.080, .392, .0085, .026), .001, .007)]))
    for i, m in enumerate(C): m.attr['ci'] = np.full(len(m.v), float(i))
    # 가슴의 톱니 문장
    n = BODY.normal(0.0, .925); g = cog(bf(0.0, .925, .0225), norm(n), .0850, .0560, 12, .0100, spokes=8, hub=.0240, sw=.0062, tooth=(.84, 1.0), taper=(.25, .19))
    return {'cloth': C, 'emblem': g}

def mark(k, *lists):
    """아직 임자가 없는 조각에 뼈의 번호를 적는다: 0 위쪽, 1 관절, 2 아래쪽"""
    for l in lists:
        for m in l:
            if 'jn' not in m.attr: m.attr['jn'] = np.full(len(m.v), float(k))
def pauldron():
    """왼어깨 덮개: 목 쪽에 세운 깃, 부푼 등, 바깥으로 뻗은 테, 앞의 둥근 톱니 장식"""
    I, B, RV = [], [], []; zc = -.058
    M = curve1([(0, .1950, 1.2900), (.07, .2030, 1.2740), (.15, .2150, 1.2540), (.22, .2300, 1.2470), (.36, .2750, 1.2450), (.52, .3280, 1.2280), (.68, .3760, 1.1870), (.82, .4060, 1.1390), (.91, .4170, 1.1080), (.96, .4300, 1.0920), (1, .4470, 1.0800)], np.linspace(0, 1, 30))
    K = curve1([(0, .1930, 1.0650), (.07, .1950, 1.0610), (.15, .2010, 1.0560), (.22, .2100, 1.0510), (.36, .2350, 1.0400), (.52, .2600, 1.0300), (.68, .2800, 1.0230), (.82, .2920, 1.0170), (.91, .2980, 1.0130), (.96, .3020, 1.0090), (1, .3060, 1.0040)], np.linspace(0, 1, 30))
    rz = np.interp(np.linspace(0, 1, 30), [0, .08, .18, .24, .45, .70, .88, .93, 1.0], [.176, .168, .152, .150, .154, .152, .146, .146, .156]); ph = np.linspace(0, PI, 54); c, s = np.cos(ph)[None], np.sin(ph)[None]
    P = np.stack([K[:, :1] + (M[:, :1] - K[:, :1]) * s ** .94, K[:, 1:] + (M[:, 1:] - K[:, 1:]) * s ** .92, zc + rz[:, None] * np.sign(c) * np.abs(c) ** .92], -1); g, G = plate(P, .0070, c=(.27, 1.03, zc), lip=.0048); B += g
    N = grid_normals(G); fl = (G[0, 0, 0] < G[-1, 0, 0]); i_ = lambda i: i if fl else 29 - i
    for i, js in ((25, (5, 15, 27, 39, 48)), (12, (4, 49)), (7, ())):
        for j in js: RV.append(stud(G[i, j] - N[i, j] * .0005, N[i, j], .0074, .0056))
    c0, n0 = A((.2100, 1.0480, .1240)), norm(A((.40, .02, .92))); B.append(turned([(.0600, -.010), (.0620, .0000), (.0610, .0060), (.0575, .0085), (.0530, .0080), (.0515, .0050), (.0200, .0062), (0, .0062)], c0, n0, 48)); X = basis(n0); B += gear(c0 + n0 * .0052, n0, .0390, 8, .0046, .30, web=False, tooth=(.74, 1.0), taper=(.29, .20)); B.append(turned([(.0135, 0), (.0135, .0035), (.0110, .0060), (0, .0078)], c0 + n0 * .0088, n0, 20))
    return {'pauld': B, 'privet': RV}

def arm():
    """왼팔: 겹친 위팔 판, 팔꿈치, 나팔처럼 벌어진 팔뚝"""
    I, B, RV, M, LT = [], [], [], [], []
    M.append(ARM.can([(-.020, .066), (.040, .070), (.120, .069), (.200, .062), (.262, .056)], 1.12)); M.append(FORE.can([(-.040, .054), (.010, .056), (.060, .058), (.120, .052), (.250, .042)], 1.05, z=.004))
    for d0, d1, r0, r1, tr in ((.060, .142, .086, .091, 1), (.112, .186, .082, .087, 1), (.158, .222, .078, .079, 0)):
        R = [(d0, r0 - .006, (r0 - .006) * 1.14), (lerp(d0, d1, .35), r0, r0 * 1.14), (d1, r1, r1 * 1.14)]; g, P = ARM.wrap(R, -2.05, 2.05, .0058, n=46, m=9, dip=.014); I += g
        N = grid_normals(P)
        if tr: k = 0 if (P[0, 23] - SH) @ ARM.D > (P[-1, 23] - SH) @ ARM.D else -1; e = np.stack([P[k] + N[k] * .0010 - ARM.D * h for h in (.011, .0055, .0)]); g, _ = plate(e + 0, .0060, ARM.axis(e)); B += g; RV += [stud(P[4, j] - N[4, j] * .0004, N[4, j], .0060, .0046) for j in (3, 42)]
    LT.append(ARM.tor(.196, .0725, .0085, 1.12, a=np.linspace(1.9, 4.4, 24)))
    # 팔꿈치: 가운데가 접힌 각진 덮개와 앞의 나비꼴 죔쇠. 반만 접힌다
    mark(0, I, B, RV, LT, M[:1]); mark(2, M[1:])
    D = norm(ARM.D + FORE.D); L = Limb(EL + D * .016, D); u = np.linspace(-1, 1, 49); v = np.linspace(-1, 1, 17); U, V = np.meshgrid(u, v); al = -.74 + U * 1.92; hh = lerp(.074, .036, np.abs(U) ** 1.5); k = 1 - np.abs(V) ** 1.35; r = .0800 + .0300 * np.exp(-(U / .50) ** 2) * k + .0060 * k - .010 * np.abs(U) ** 3 - .0085 * smooth(.35, 1.0, V)
    P = L.at(V * hh + .014 * U, np.cos(al) * r, np.sin(al) * r * 1.12); g, P = plate(P, .0062, L.axis(P)); I += g; N = grid_normals(P)
    for q, w in ((0, 1), (-1, -1)): e = np.stack([P[q] + N[q] * .0012, P[q] + N[q] * .0052 + (P[q + w] - P[q]) * .6, P[q + w] + N[q + w] * .0014 + (P[q + 2 * w] - P[q + w]) * .5]); g, _ = plate(e, .0050, L.axis(e)); B += g
    w = [(-.060, .046), (-.034, .040), (-.012, .019), (.014, .017), (.036, .028), (.056, .036), (.072, .016), (.072, -.014), (.056, -.034), (.036, -.026), (.014, -.017), (-.012, -.019), (-.034, -.040), (-.060, -.046), (-.050, 0)]; f = lambda a, b: L.at(-A(b, float), np.cos(PI * .5 - .12 - a / .094) * .096, np.sin(PI * .5 - .12 - a / .094) * .104)
    m = panel(f, outline(w, .0070, True), th=.0060, off=.001, h=.009, r=.0030); q = m.attr['back'] < .5; o = m.normals()[q]; m = m if (o * (m.v[q] - L.axis(m.v[q]))).sum() > 0 else m.flip(); B.append(m)
    for x, y in ((.052, .021), (.057, 0.0), (.052, -.020)): p = f(A([x]), A([y]))[0]; o = norm(p - L.axis(p)); RV.append(stud(p + o * .0064, o, .0062, .0046))
    mark(1, I, B, RV)
    # 팔뚝: 바깥 판이 안쪽 판을 덮는다
    g, P = FORE.wrap([(.106, .0720, .0840, .003, .001), (.130, .0665, .0780, .002, .002), (.190, .0620, .0715, -.002, .004), (.234, .0640, .0705, -.004, .006)], 1.55, 1.55 + PI * 1.24, .0058, n=50, m=12); I += g; edge = [(P, 0), (P, -1)]
    a0, a1 = -1.95, 1.72; g, P = FORE.wrap([(.060, .093, .106, .009, .0), (.086, .081, .094, .007, .0), (.130, .070, .083, .002, .002), (.190, .066, .076, -.002, .004), (.254, .070, .076, -.004, .006)], a0, a1, .0062, n=56, m=14, dip=-.0); I += g; edge += [(P, 0), (P, -1)]; Q = P
    for P, k in edge: N = grid_normals(P); s = 1 if k == 0 else -1; e = np.stack([P[k] + N[k] * .0012 - s * (P[k] - P[k + s]) * t for t in (.0, .55, 1.15)]); g, _ = plate(e, .0062, FORE.axis(e)); B += g
    N = grid_normals(Q)
    for j in (0, -1): s = 1 if j == 0 else -1; e = np.stack([Q[:, j] + N[:, j] * .0012 + s * (Q[:, j + s] - Q[:, j]) * t for t in (0, .8, 1.7)]); g, _ = plate(e, .0062, FORE.axis(e)); B += g
    RV += [stud(lerp(Q[i, j], Q[i + 1, j], .55) + N[i, j] * .0066, N[i, j], .0062, .0046) for i, j in ((0, 14), (0, 28), (0, 42))] + [stud(Q[i, -2] + N[i, -2] * .0060, N[i, -2], .0062, .0046) for i in (3, 11)]
    mark(2, I, B, RV); return {'airon': I, 'abrass': B, 'arivet': RV, 'amail': M, 'aleather': LT}

FG = ['hand'] + ['%s%d' % (f, i) for f in KB.finger_joints() for i in range(3)]
def hand():
    """쇠장갑(왼손): 손가락 마디마다 겹친 판이 따로 논다. 뼈 이름은 카이의 손과 같다"""
    I, RV, DK = [], [], []; J = KB.finger_joints(); w = handp; X, Z = FORE.X, FORE.Z; tag = lambda m, k: (m.attr.__setitem__('fg', np.full(len(m.v), float(k))), m)[1]
    def palm(p): t = lerp(.0230, .0170, smooth(0, .065, p[:, 1])); u = lerp(.0330, .0430, smooth(0, .052, p[:, 1])); f = (np.sqrt((p[:, 0] / t) ** 4 + ((p[:, 2] + .0015) / u) ** 4) ** .5 - 1) * t * .9; f = smax(f, p[:, 1] - .0690 + .16 * np.abs(p[:, 2] - .010), .008); f = smax(f, -.026 - p[:, 1], .004); return smin(f, sd_cap(p, (-.0040, .0080, .0180), (-.0080, .0360, .0380), .0165, .0150), .010)
    m = sdf_mesh(palm, (-.045, -.034, -.060), (.040, .085, .070), .0046, relax=2); m.v = w(m.v); m.n = None; c = m.v.mean(0)
    if (m.normals() * (m.v - c)).sum() < 0: m.flip()
    DK.append(tag(m, 0))
    f = lambda a, b: w(np.stack([.0232 - 5.0 * A(a) ** 2 + .0030 * smooth(.050, .0, b), A(b), A(a) + .0010], -1)); q = [(-.0420, -.0060), (.0400, -.0080), (.0440, .0480), (.0390, .0680), (.0130, .0720), (-.0130, .0700), (-.0400, .0620), (-.0450, .0420)]; P = panel(f, rounded(q, .005, .0040), th=.0072, off=.0015, h=.0072, r=.0036)
    if P.normals()[P.attr['back'] < .5].mean(0) @ X < 0: P.flip()
    I.append(tag(P, 0)); RV += [tag(stud(f(A([a]), A([b]))[0] + X * .0082, X, .0062, .0046), 0) for a, b in ((-.0330, .0540), (-.0110, .0600), (.0110, .0610), (.0320, .0570))]
    for f, (P, r) in J.items():
        n = 2 if f == 'thumb' else 3
        for i in range(3):
            j = min(i, n - 1); k = 1 + list(J).index(f) * 3 + j; a, b = A(P[i]), A(P[i + 1]); t = norm(b - a); L = np.linalg.norm(b - a); e = L * (1.0 if i == 2 else .96); s0 = r * (1.10 - .06 * i)
            q = np.stack([a + t * x for x in ((-L * .04, L * .10, e * .55, e * .84, e) if i == 2 else (-L * .06, L * .06, e * .55, e * .90, e))]); W = A((.92, 1.04, .98, .74, .28) if i == 2 else (.96, 1.08, 1.0, 1.0, .88)) * s0; g = sweep(w(q), W * HK, W * HK * 1.04, sec=ellipse(16, 3.2), up=X, cap=(.25, .25)); I.append(tag(g, k))
            side = norm(np.cross(t, (1.0, 0, 0))); DK.append(tag(sweep(np.stack([w(a - side * r * .98), w(a + side * r * .98)]), r * .80 * HK, n=14, cap=(.25, .25)), k))
    DK.append(tag(FORE.can([(.215, .044), (.250, .042), (.290, .040)], 1.05, z=.004), 0)); return {'hiron': I, 'hrivet2': RV, 'hdark': DK}

def legs():
    """왼다리: 허벅지 통, 무릎 덮개, 정강이 통, 여러 겹의 쇠신"""
    I, B, RV, M, LT = [], [], [], [], []
    M.append(THIGH.can([(-.010, .080), (.060, .078), (.130, .072)], 1.36, z=.006)); R = [(.110, .072, .100, 0, .006), (.150, .0735, .110, 0, .010), (.200, .072, .112, 0, .012), (.224, .070, .106, 0, .010)]; g, _ = THIGH.hoop(R, .006, 60, lip=.0032, e=2.3); I += g; g, _ = THIGH.hoop([(.060, .074, .100, 0, .004), (.112, .074, .104, 0, .006), (.152, .070, .106, 0, .008)], .006, 60, e=2.3); I += g
    RV += [stud(HJ + THIGH.D * .165 + A((.0735, 0, -.030)), (1, 0, 0), .0066, .0050)]
    r = [(.190, .060, .074, 0, -.012)] + [(.205 + i * .0085, (.066, .061)[i % 2], (.084, .077)[i % 2], 0, -.014) for i in range(15)]; LT.append(THIGH.can([(d, a, 0, z) for d, a, b, o, z in r], 1.26))
    # 무릎: 앞을 감싸는 마름모꼴 덮개와 바깥의 둥근 판
    mark(0, I, RV, M); mark(1, LT)
    u, v = np.linspace(-1, 1, 53), np.linspace(-1, 1, 21); U, V = np.meshgrid(u, v); au = np.abs(U); h = np.where(V > 0, lerp(.094, .034, au ** 1.05), lerp(.090, .034, au ** 1.05)); al = PI / 2 + U * 1.86; bl = (1 - V * V); rx = .0700 + .0070 * bl; rz = .1020 + .0300 * bl * (1 - au * .5)
    ridge = .006 * np.exp(-(U / .10) ** 2) * bl; P = np.stack([KN[0] + np.cos(al) * rx, .3520 - V * h, .004 + np.sin(al) * (rz + ridge)], -1); g, P = plate(P, .0068, c=np.stack([np.full_like(V, KN[0]), .3520 - V * h, 0 * V], -1), lip=.0052); B += g; N = grid_normals(P); i, j = P.shape[:2]; RV += [stud(P[a, b] - N[a, b] * .0004, N[a, b], .0062, .0044) for a, b in ((8, 14), (8, 38))]
    B.append(turned([(.0440, -.016), (.0445, .0020), (.0425, .0075), (.0370, .0090), (.0320, .0080), (.0300, .0100), (.0180, .0165), (0, .0185)], A((KN[0] + .070, .3540, -.016)), (1, 0, 0), 40))
    mark(1, B, RV)
    # 정강이: 아래가 물결처럼 끝나는 통
    rows = [(.312, .170, -.024, .094, .100), (.290, .170, -.024, .0965, .102), (.255, .1705, -.021, .0955, .1025), (.220, .172, -.019, .0890, .0970), (.185, .174, -.018, .0835, .0905), (.155, .1765, -.017, .0820, .0890), (.128, .1810, -.015, .0880, .0960), (.100, .1840, -.013, .0960, .1040), (.060, .186, -.012, .100, .108)]
    Kv = sorted(rows); at = lambda y: curve1([tuple(q) for q in Kv], y); a = np.linspace(0, TAU, 72, endpoint=False); yb = .1130 + .0340 * -np.cos(2 * a) + .0130 * np.sin(a) - .004 * np.cos(a); yt = .308 + .006 * np.sin(a); v = np.linspace(0, 1, 22)[:, None]; Y = lerp(yb[None], yt[None], v); q = at(Y)
    e = 2.3; ca, sa = np.cos(a), np.sin(a); f = lambda x: np.sign(x) * np.abs(x) ** (2 / e); keel = .007 * np.exp(-((a - PI / 2) / .13) ** 2); G = np.stack([q[..., 0] + f(ca) * q[..., 2], Y, q[..., 1] + f(sa) * (q[..., 3] + keel)], -1); cen = np.stack([q[..., 0], Y, q[..., 1]], -1); g, G = plate(G, .0065, cen, closed_u=True); I += g
    k = 0 if G[0, 0, 1] < G[-1, 0, 1] else -1; s = 1 if k == 0 else -1; N = grid_normals(G, True); E = np.stack([G[k] + N[k] * .0014, G[k] + N[k] * .0050 + A((0, .006, 0)), G[k + s] + N[k + s] * .0016 + A((0, .002, 0))]); E[2] = lerp(G[k], G[k + s], clamp(.0125 / np.linalg.norm(G[k + s] - G[k], axis=1))[:, None]) + N[k] * .0014; g, _ = plate(E, .0050, np.broadcast_to(cen[0 if cen[0, 0, 1] < cen[-1, 0, 1] else -1], E.shape), closed_u=True); B += g; I.append(sweep(resample(G[-1 if k == 0 else 0], 90, True), .0058, n=8, closed=True))
    for x, y, z in ((.62, .265, 0), (2.52, .265, 0), (.10, .112, 0), (3.02, .118, 0)): i = int(np.argmin(np.abs(a - x))); row = int(np.argmin(np.abs(G[:, 0, 1] * 0 + G[:, np.argmin(np.abs(np.arctan2((G[0, :, 2] + .02) / .1, (G[0, :, 0] - .17) / .09) - (x if x < PI else x - TAU))), 1] - y))); j = int(np.argmin(np.abs(np.arctan2((G[row, :, 2] + .02) / .1, (G[row, :, 0] - .172) / .09) - x))); RV.append(stud(G[row, j] - N[row, j] * .0004, N[row, j], .0070, .0052))
    mark(2, I, B, RV); return {'liron': I, 'lbrass': B, 'lrivet': RV, 'lmail': M, 'lleather': LT}

def sabaton():
    """왼발의 쇠신 (발 좌표: x 바깥, y 위, z 앞)"""
    I, B, RV, DK = [], [], [], []
    ax = [(-.108, .040, .100, .0), (-.095, .054, .125, .0), (-.060, .064, .150, .0), (-.010, .067, .148, .0), (.040, .0720, .128, .0), (.080, .0790, .110, .001), (.120, .0850, .088, .002), (.160, .0820, .066, .002), (.190, .0640, .047, .001), (.206, .0380, .031, .0), (.212, .0100, .022, .0)]
    a = np.linspace(-.12, PI + .12, 45); f = lambda x, e: np.sign(x) * np.abs(x) ** (2 / e)
    def on_(Z, o=0.0):
        """발 겉면의 점. Z: 점마다의 앞뒤 자리"""
        q = curve1(ax, clamp(Z, -.108, .212)); c, k = np.cos(a), np.sin(a); return np.stack([q[..., 2] + f(c, 2.5) * (q[..., 0] + o), np.maximum(.012 + f(k, 2.1) * (q[..., 1] - .012 + o), .003), Z], -1)
    mid = lambda P: np.stack([0 * P[..., 0], 0 * P[..., 0] + .03, np.minimum(P[..., 2], .15)], -1); s = np.sin(clamp(a, 0, PI))[None] ** 1.6; up = np.exp(-((a[None] - PI / 2) / .13) ** 2)
    def band(z0, z1, o, th=.0058, lip=.0026, bow=.052, m=10):
        """발등을 가로지르는 판. bow: 가운데가 앞으로 나온 정도"""
        t = np.linspace(0, 1, m)[:, None]; P = on_(lerp(z0, z1, t) + bow * s, o + .0030 * smooth(.85, 1.0, t)); g, P = plate(P, th, mid(P), lip=lip); return g, P
    g, P = band(-.062, .012, .0120); I += g; N = grid_normals(P); g, _ = band(-.004, .046, .0090); I += g; g, _ = band(.030, .080, .0062); I += g
    for j in (3, 41): RV.append(stud(P[4, j] - N[4, j] * .0004, N[4, j], .0068, .0050))
    # 앞코: 각진 놋쇠 판
    z = np.r_[np.linspace(.074, .200, 20), .206, .2105][:, None]; P = on_(z + .052 * s * smooth(.200, .074, z), .0075); P[..., 1] += .006 * up * smooth(.215, .15, z); g, P = plate(P, .0070, mid(P)); B += g; c = P[-1] if P[-1, 0, 2] > P[0, 0, 2] else P[0]; m = fan(c, c.mean(0) + A((0, 0, .003))); m = m if m.normals()[0, 2] > 0 else m.flip(); B.append(m)
    N = grid_normals(P); i = 5 if P[-1, 0, 2] > P[0, 0, 2] else -6; RV += [stud(P[i, j] - N[i, j] * .0004, N[i, j], .0066, .0048) for j in (4, 40)]
    # 뒤꿈치
    a2 = np.linspace(-1.75, 1.75, 40); q = lambda y, o: np.stack([np.sin(a2) * (.0640 + o), np.full(40, y), -.040 - np.cos(a2) * (.0700 + o) + .012 * smooth(1.2, 1.75, np.abs(a2))], 1); g, _ = plate(np.stack([q(y, o) for y, o in ((.012, .004), (.045, .0055), (.085, .004), (.120, .000), (.140, -.004))]), .0060, c=(0, .07, -.02)); I += g; g, _ = plate(np.stack([q(y, o) for y, o in ((.0075, .0085), (.0090, .0105), (.0290, .0110), (.0310, .0090))]), .0050, c=(0, .02, -.02)); B += g
    # 속과 밑창
    z = np.linspace(-.080, .200, 26); m = grid(on_(z[:, None] + 0 * s, -.0065)); m = m if (m.normals() * (m.v - A((0, .03, .05)))).sum() > 0 else m.flip(); DK.append(m); DK.append(lathe([(.058, .085), (.062, .120), (.060, .165)], 32)); DK[-1].v[:, 2] = DK[-1].v[:, 2] * 1.12 - .022
    z = np.linspace(-.104, .204, 30); w = curve1(ax, z)[:, 0] + np.interp(z, [-.10, -.06, .04, .09], [.010, .006, .006, -.001]); o = np.vstack([np.c_[w, z], np.c_[-w, z][::-1]]); g = slab(resample(np.c_[o * A((1, -1)), 0 * o[:, 0]], 90, True)[:, :2], .0150, .004, 3); g.xf(rot('x', -PI / 2)); DK.append(g)
    out = {'firon': I, 'fbrass': B, 'frivet': RV, 'fdark': DK}
    for ms in out.values():
        for m in ms: m.v = foot(m.v); m.n = None
    return out

def tassets():
    """허벅지 판 세 겹(왼쪽)"""
    I, RV = [], []; a = np.linspace(.62, PI - .70, 44); u = np.linspace(-1, 1, 44)
    for i, (y0, y1, w0, w1) in enumerate(((.710, .614, .216, .250), (.640, .548, .234, .266), (.574, .468, .248, .284))):
        t = np.linspace(0, 1, 9)[:, None]; w = lerp(w0, w1, t ** .85); zf = lerp(.158, .160, t); zb = lerp(-.140, -.142, t); y = lerp(y0, y1, t) + .014 * u[None] ** 2 * t * (1 if i < 2 else .8); f = lambda x: np.sign(x) * np.abs(x) ** (2 / 2.7); c, s = np.cos(a)[None], np.sin(a)[None]; P = np.stack([f(s) * w, y, .006 + np.where(c > 0, zf - .006, .006 - zb) * f(c)], -1)
        g, P = plate(P, .0064, c=(0.0, .6, .0), lip=.0034); I += g; N = grid_normals(P); k = [2, 6] if P[0, 0, 1] > P[-1, 0, 1] else [6, 2]
        for r in ((k[0], k[1]) if i < 2 else (k[1],)): RV += [stud(P[r, j] - N[r, j] * .0004, N[r, j], .0068, .0052) for j in (3, 40)]
        for m in g: m.attr['ti'] = np.full(len(m.v), float(i))
        for m in RV: m.attr.setdefault('ti', np.full(len(m.v), float(i)))
    return {'tasset': I, 'trivet': RV}

def key():
    """등의 태엽 열쇠: 축은 뒤를 보고, 손잡이는 옆에서 보이는 두 고리"""
    B = [turned([(.0560, -.012), (.0580, .0000), (.0560, .0080), (.0480, .0110), (.0400, .0100), (.0360, .0130), (.0250, .0140), (0, .0140)], KEYC, (0, 0, -1), 44)]; S = [turned([(.0190, .008), (.0190, .038), (.0235, .040), (.0245, .046), (.0235, .052), (.0205, .054), (.0205, .098), (.0165, .102), (0, .102)], KEYC, (0, 0, -1), 32)]
    q = []
    for t in np.linspace(-.35, PI - .30, 26): q.append((.1340 + .0560 * math.cos(t), .0880 + .0560 * math.sin(t)))
    q = [(.128 + .055 * math.cos(t), .090 + .055 * math.sin(t)) for t in np.linspace(-.55, PI + .10, 26)] + [(.0740, .0640), (.0600, .0340), (.0580, .0)]; r = [(.1660, .0), (.1690, .0360)]
    half = r[1:] + [(x, y) for x, y in q]; O = [(.1650, .0)] + half; O = O + [(x, -y) for x, y in half[::-1] if abs(y) > 1e-9][1:] if False else O + [(x, -y) for x, y in half[:-1][::-1]]
    ring_ = lambda y: [(.128 + .0300 * math.cos(t), y + .0300 * math.sin(t)) for t in np.linspace(0, TAU, 28, endpoint=False)]
    for k in (1, -1): f = (lambda k: lambda a, b: np.stack([0 * A(a, float) + .0085 * k, KEYC[1] + A(b, float), KEYC[2] + .018 - A(a, float)], -1))(k); m = panel(f, resample(np.c_[A(O, float), np.zeros(len(O))], 150, True)[:, :2][::1], th=.0045, h=.0085, r=.0045, holes=[ring_(.090), ring_(-.090)], back=False, flip=k < 0); S.append(m)
    ed = lambda q: grid(np.stack([np.stack([np.full(len(q), x), KEYC[1] + q[:, 1], KEYC[2] + .018 - q[:, 0]], 1) for x in (-.0085, .0085)]), closed_u=True); E = [resample(np.c_[A(O, float), np.zeros(len(O))], 150, True)[:, :2]] + [A(ring_(y)) for y in (.090, -.090)]
    for i, q in enumerate(E): m = ed(q); c = q.mean(0); n = m.normals(); out = ((m.v[:, 1] - KEYC[1] - c[1]) * n[:, 1] + (-(m.v[:, 2] - KEYC[2] - .018) - c[0]) * -n[:, 2]).sum(); m = m.flip() if (out > 0) == (i > 0) else m; S.append(m)
    S.append(turned([(.0125, 0), (.0125, .004), (.009, .008), (0, .0095)], KEYC + A((.0120, 0, -.120)), (1, 0, 0), 18)); S.append(turned([(.0125, 0), (.0125, .004), (.009, .008), (0, .0095)], KEYC + A((-.0120, 0, -.120)), (-1, 0, 0), 18)); return {'boss': B, 'key': S}

def parts():
    P = []; D = {}
    def add(n, m, mat, **o):
        if n in D: raise ValueError(n)
        D[n] = 1; P.append(Part(n, join(m) if isinstance(m, list) else m, mat, **o))
    h, c = helmet(), crest(); add('helm', h['helm'], 'iron', dens=1.05); add('hbrass', h['hbrass'] + c['hbrass'], 'brass', lw=.8, dens=1.05); add('hrivet', h['hrivet'], 'rivet', lw=.3, dens=.55); add('void', h['void'], 'void', lw=0, dens=.25); add('eye', h['eye'], 'eye', lw=0, dens=.9); add('crest', c['crest'], 'crest', dens=.85)
    g = gorget(); t = torso(); add('gorget', g['gorget'], 'iron', dens=.95); add('grivet', g['grivet'] , 'rivet', lw=.3, dens=.5); add('neck', g['mail'], 'mail', lw=.4, dens=.45)
    add('breast', t['breast'], 'iron', dens=.95); add('brivet', t['brivet'], 'rivet', lw=.3, dens=.5); add('waist', t['mail'], 'mail', lw=.5, dens=.6); add('belt', t['belt'], 'leather', lw=.7); add('buckle', t['buckle'], 'brassfine', lw=.7, dens=.8)
    c = cloth(); add('cloth', c['cloth'], 'cloth', dens=1.0); add('emblem', c['emblem'], 'emblem', lw=.75, dens=.95)
    q = pauldron(); add('pauld', q['pauld'], 'brass', mirror=True, dens=1.0); add('privet', q['privet'], 'rivet', mirror=True, lw=.35, dens=.5)
    a = arm(); add('airon', a['airon'], 'iron', mirror=True, dens=.85); add('abrass', a['abrass'], 'brass', mirror=True, lw=.75, dens=.85); add('arivet', a['arivet'], 'rivet', mirror=True, lw=.3, dens=.5); add('amail', a['amail'], 'mail', mirror=True, lw=.6, dens=.5); add('aleather', a['aleather'], 'leatherfine', mirror=True, lw=.5, dens=.6)
    a = hand(); add('hiron', a['hiron'], 'ironfine', mirror=True, lw=.6, dens=.62); add('hrivet2', a['hrivet2'], 'rivet', mirror=True, lw=.25, dens=.45); add('hdark', a['hdark'], 'dark', mirror=True, lw=.4, dens=.4)
    a = legs(); add('liron', a['liron'], 'iron', mirror=True, dens=.85); add('lbrass', a['lbrass'], 'brass', mirror=True, lw=.8, dens=.9); add('lrivet', a['lrivet'], 'rivet', mirror=True, lw=.3, dens=.5); add('lmail', a['lmail'], 'mail', mirror=True, lw=.5, dens=.4); add('lleather', a['lleather'], 'leatherfine', mirror=True, lw=.6, dens=.6)
    a = sabaton(); add('firon', a['firon'], 'iron', mirror=True, dens=.8); add('fbrass', a['fbrass'], 'brass', mirror=True, lw=.85, dens=.85); add('frivet', a['frivet'], 'rivet', mirror=True, lw=.3, dens=.5); add('fdark', a['fdark'], 'dark', mirror=True, lw=.6, dens=.35)
    a = tassets(); add('tasset', a['tasset'], 'iron', mirror=True, dens=.85); add('trivet', a['trivet'], 'rivet', mirror=True, lw=.3, dens=.5)
    a = key(); add('boss', a['boss'], 'brass', lw=.7, dens=.7); add('key', a['key'], 'brass', dens=.8)
    return P

# ───────────────────────── 칠 ─────────────────────────
CLS.update(iron=lambda h, s, v: (s < .24) & (v > .16) & (v < .80), gold=lambda h, s, v: (h > 26) & (h < 56) & (s > .28) & (v > .24), red=lambda h, s, v: ((h < 16) | (h > 344)) & (s > .42) & (v > .16), belt=lambda h, s, v: (h > 4) & (h < 32) & (s > .24) & (s < .66) & (v > .14) & (v < .66))
def sheets():
    f = RD + 'knight_turn.png'; S = {'F': Sheet(f, 435, 1362, 705, 0, box_=(60, 795)), 'L': Sheet(f, 1031, 1362, 705, 90, box_=(840, 1322)), 'R': Sheet(f, 1031, 1362, 705, -90, flip=True, box_=(840, 1322)), 'B': Sheet(f, 1657, 1362, 705, 180, box_=(1326, 1995))}; return S
class Knight(Painter):
    FILL, BLOT = 1, .16
    PAL = {**Painter.PAL, 'iron': '#605f62', 'gold': '#b8924c', 'red': '#a63c34', 'belt': '#6a4634', 'leather': '#6a4634', 'brass': '#b8924c'}; KEEP = {**Painter.KEEP, 'iron': .85, 'gold': .85, 'red': .70, 'belt': .75}; PAL0 = {**Painter.PAL0, 'iron': hexc('#626163'), 'gold': hexc('#b38f4d'), 'red': hexc('#a63f36'), 'belt': hexc('#6b4836')}
    def run(s):
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def m_iron(s): s.metal('FLRB', base='iron', cls='iron', k=.92, scr=.8, patina=.5, close=4, cut=3)
    def m_ironfine(s): s.metal((), col='#5a5a5e', scr=.8, patina=.5)
    def m_brass(s):
        s.metal('FLRB', base='gold', cls='gold', k=.92, scr=.6, patina=.8, close=4, cut=3)
        if s.p.name == 'pauld':     # 뚫린 자리: 도면의 검은 구멍은 놋쇠로 걸러지지 않아 따로 칠한다
            y, x = s.at.iy[s.t], s.at.ix[s.t]; d = np.hypot(s.P[:, 2] + .066, s.P[:, 1] - 1.166) + (n3(s.P, 90, 8) - .5) * .012; w = smooth(.030, .026, d) * (s.N[:, 0] > .1); s.rgb[y, x] = mixc(s.rgb[y, x], hexc('#15100d'), w); s.aux[y, x, 0] = lerp(s.aux[y, x, 0], .35, w)
    def m_brassfine(s): s.metal((), col='#b8924c', scr=.6)
    def m_emblem(s): s.metal('F', base='gold', cls='gold', k=.6, scr=.4, close=3, cut=2)
    def m_rivet(s): s.metal((), col='#b39a68' if s.p.name in ('privet', 'hrivet') else '#8d8a84', scr=.0, patina=.4)
    def m_dark(s): s.metal((), col='#2d2c30', scr=.3, met=.7)
    def m_leather(s): s.hide('FLRB', 0, base='belt', cls='belt', close=4, cut=3)
    def m_leatherfine(s): s.hide((), 0, col='#5d3d2f')
    def m_mail(s):
        """사슬 옷: 엇갈린 고리를 어두운 바탕에 먹선으로"""
        P = s.P; a = np.arctan2(P[:, 0] - np.sign(P[:, 0]) * (.17 if s.p.name == 'lmail' else .36 if s.p.name == 'amail' else 0), P[:, 2]); u = a * (.075 if s.p.name in ('lmail', 'amail') else .150); v = P[:, 1]; k = .0135; p, q = (u + v) / k, (u - v) / k; e = np.minimum(np.abs((p % 1) - .5), np.abs((q % 1) - .5)); c = s.tone(hexc('#4a494d'), .06, 20); c = mixc(c, hexc('#77767a'), smooth(.20, .34, e) * .55); c = mixc(c, INK, smooth(.13, .06, e) * .9); s.end(s.grime(c, .7, .9), .35, hat=.6)
    def m_void(s): n = len(s.P); s.end(np.broadcast_to(hexc('#0d0b0c'), (n, 3)).copy(), 0.0, occ=np.zeros(n, F4), hat=0.0)
    def m_eye(s):
        u, v = s.a('eu'), s.a('ev'); r = np.hypot(u, v * 1.0); c = mixc(np.broadcast_to(hexc('#c24a10'), (len(u), 3)).copy(), hexc('#ff9a2e'), smooth(1.0, .55, r)); c = mixc(c, hexc('#ffe9a8'), smooth(.55, .12, np.hypot(u * .8, v * 1.1))); s.end(c, 0.0, occ=np.ones(len(u), F4), hat=0.0, glow=smooth(1.05, .4, r))
    def m_crest(s):
        """솔: 뿌리에서 끝으로 뻗은 털의 결"""
        a, t = s.a('cs'), s.a('ct'); g = n2(a * 260, t * 1.6, 7) * .6 + n2(a * 90, t * .8, 9) * .4; c = s.tone(hexc('#9a3530'), .05, 12); c = c * (1 + (g - .5) * .50)[:, None]; c = mixc(c, hexc('#662122'), smooth(.45, .0, t) * .55); c = mixc(c, hexc('#b84c42'), smooth(.82, .97, t) * .45); c = mixc(c, INK, smooth(.74, .82, n2(a * 170, t * .7, 11)) * smooth(.05, .3, t) * smooth(1.0, .75, t) * .75); s.end(s.grime(c, .4, .6), 0.0, hat=.6)
    def m_cloth(s):
        s.cloth('red', 'FB', 0, inner='#6c2422', close=4, cut=3, k=.95); y, x = s.at.iy[s.t], s.at.ix[s.t]; c = s.rgb[y, x]; e = s.ed; c = mixc(c, hexc('#5c1e1d'), smooth(.012, .002, e + (n3(s.P, 160, 4) - .5) * .008) * .55); s.rgb[y, x] = clamp(c)
