"""비블리(가게 주인): 벗어진 머리와 카이저수염, 외알 안경, 톱니 저울 무늬 앞치마. 치수는 art-src/ref의 돌려 본 설정화(shopkeeper_turn)에서 읽었다"""
import os
from folk import *
from atlas import Part

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', '')

# ───────────────────────── 머리 ─────────────────────────
FORM = [(-.18, .600, .240, .100, 2.40, -.300), (.05, .790, .430, .140, 2.50, -.330), (.20, .900, .592, .170, 2.52, -.400), (.35, .882, .672, .200, 2.54, -.470), (.50, .888, .700, .190, 2.56, -.540), (.65, .892, .706, .140, 2.58, -.600),
        (.80, .896, .704, .070, 2.60, -.650), (1.0, .914, .702, -.030, 2.62, -.700), (1.2, .945, .700, -.090, 2.55, -.720), (1.45, .850, .690, -.090, 2.40, -.700), (1.70, .600, .500, -.050, 2.20, -.400)]
NH = [(1.2500, 0), (1.2420, .0012), (1.2350, .0050), (1.2280, .0106), (1.2215, .0162), (1.2150, .0196), (1.2080, .0196), (1.2000, .0150), (1.1940, .0075), (1.1880, .0012), (1.1810, 0)]
NW = [(1.2500, .0108), (1.2350, .0114), (1.2250, .0128), (1.2150, .0148), (1.2050, .0162), (1.1950, .0150), (1.1810, .0120)]
LID = ([(.0222, 1.2385), (.0245, 1.2416), (.0275, 1.2444), (.0310, 1.2466), (.0345, 1.2480), (.0385, 1.2486), (.0425, 1.2482), (.0465, 1.2468), (.0505, 1.2443), (.0540, 1.2410), (.0568, 1.2376)],
       [(.0222, 1.2385), (.0240, 1.2357), (.0270, 1.2331), (.0305, 1.2313), (.0345, 1.2302), (.0385, 1.2299), (.0430, 1.2302), (.0475, 1.2312), (.0515, 1.2330), (.0545, 1.2351), (.0568, 1.2376)])
BROW = ([(.0150, 1.2652), (.0175, 1.2702), (.0225, 1.2744), (.0300, 1.2787), (.0390, 1.2810), (.0470, 1.2797), (.0540, 1.2747), (.0610, 1.2670), (.0668, 1.2590)],
        [(.0150, 1.2652), (.0185, 1.2622), (.0260, 1.2640), (.0360, 1.2662), (.0460, 1.2662), (.0540, 1.2645), (.0610, 1.2618), (.0668, 1.2590)])
LASH = [(0, .0004), (.05, .0016), (.12, .0023), (.25, .0028), (.45, .0031), (.70, .0031), (.86, .0029), (.95, .0026), (1.0, .0022), (1.06, .0013), (1.13, .0006), (1.20, .0001)]

class Bald(Head):
    """머리가 벗어져 정수리가 그대로 보이는 두상. 살찐 볼과 두 겹 턱, 둥근 코를 덩어리로 보탠다"""
    TOP = ((0, 1.2600, .0340), (.0972, .1047, .1095)); LOW = ((0, 1.2050, .0060), (.0900, .0720, .0680))
    def skull(s, p): return smin(sd_ell(p, *s.TOP), sd_ell(p, *s.LOW), .030)
    def face_sdf(s, p, detail=True):
        q = p.copy(); q[:, 0] = np.abs(q[:, 0]); f = np.maximum(s.SK.f(q, s.relief if detail else None), q[:, 1] - 1.316); f = smin(f, s.skull(q) + .0035, .012)
        if detail: f = smin(f, sd_ell(q, (0, 1.2075, .1395), (.0188, .0150, .0205)), .010); f = smin(f, sd_ell(q, (.0176, 1.2043, .1285), (.0092, .0090, .0120)), .005)
        ax = np.hypot(q[:, 0], .0075) - .0075; g = (s.chin + .0005 + .20 * (.100 - q[:, 2]) + .20 * ax + 4.6 * ax * ax - .0230 * smooth(.02, .06, ax) - q[:, 1]) / 1.0870
        return smin(smax(f, g, .0085), sd_ell(q, (0, 1.1300, .0440), (.0660, .0370, .0520)), .008)
    def seams(s, p):
        """콧방울과 두 겹 턱이 얼굴과 만나는 골: 0이 되는 자리에 먹선을 긋는다"""
        q = p.copy(); q[:, 0] = np.abs(q[:, 0]); f = smin(np.maximum(s.SK.f(q, s.relief), q[:, 1] - 1.316), s.skull(q) + .0035, .012); f = smin(f, sd_ell(q, (0, 1.2075, .1395), (.0188, .0150, .0205)), .010); return sd_ell(q, (.0176, 1.2043, .1285), (.0092, .0090, .0120)) - f
H = Bald(1.1137, 1.2400, .1390, FORM, NH, NW, 1.2075, LID, BROW, (.0385, 1.2395, .0089, .0092), wide=(.0383, 1.2398, .0070, .0072), ear=(-.0010, -.1625, -.0005, .93), sk=(0, -.1920, .0140, .97), neck=((0, 1.030, -.012), (0, 1.165, .010), .0660, .0575), half=.0893, lash=LASH, socket=.85, cheek=.0020, bup=.9, scalp=9,
         extra=lambda u, q: .0016 * bump(u, q, .0400, 1.3745, .0135, .0055) - .0010 * bump(u, q, .0400, 1.3690, .0150, .0030))
def face_z(x, y): return front(lambda p: H.face_sdf(p), A(x, float), A(y, float), z0=.20)

RA, ZA = .095, .012
def ray(a, y):
    """방위각 a(정면 0, 왼쪽 π/2, 뒤 π), 높이 y에서 살갗에 닿는 점"""
    a, y = np.broadcast_arrays(A(a, float), A(y, float)); sh = a.shape; a, y = a.ravel(), y.ravel(); d = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); o = np.stack([0 * a, y, 0 * a + ZA], 1); lo, hi = np.full(len(a), .03), np.full(len(a), .16)
    for _ in range(24): m = (lo + hi) / 2; q = o + d * m[:, None]; v = smin(H.face_sdf(q, False), H.neck_sdf(q), .012); lo, hi = np.where(v < 0, m, lo), np.where(v < 0, hi, m)
    return (o + d * lo[:, None]).reshape(sh + (3,))
def crown(m, y0=1.2830, h=.0086):
    """벗어진 이마와 정수리를 고른 삼각형으로 다시 엮고, 면을 줄일 때 붙들어 둔다. 매끈한 곳을 그냥 줄이면 바늘처럼 가는 면이 남아 외곽선 껍데기가 검은 실금으로 비친다"""
    from mathutils.geometry import delaunay_2d_cdt
    K = len(m.v); gone = (m.v[:, 1] > y0)[m.f].all(1); e = np.vstack([m.f[gone][:, [i, (i + 1) % 4]] for i in range(4)]).astype(np.int64); e = e[e[:, 0] != e[:, 1]]; e = e[~np.isin(e @ A((K, 1)), e @ A((1, K)))]; rim = dict(e.tolist()); L = [int(e[0, 0])]
    while rim[L[-1]] != L[0]: L.append(rim[L[-1]])
    assert len(L) == len(e) == len(rim) and not m.morph and not m.w
    # 정수리에서 내려다보고 편 그림 위에 고른 세모 격자를 깔고 겉면으로 되돌린다
    c, R, n = A((0, 1.2400, .0220)), .105, len(L); d = norm(m.v[L] - c); P = (np.arccos(d[:, 1]) * R / np.hypot(d[:, 0], d[:, 2]))[:, None] * d[:, [0, 2]]; lo, hi = P.min(0), P.max(0); X, Y = np.meshgrid(np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h * .866)); X = X + (np.arange(len(X)) % 2)[:, None] * h / 2
    q = np.stack([X.ravel(), Y.ravel()], 1) + 1e-7; q = q[inside(q, P)]; q = q[seg_dist(q, P) > h * .60]; area = (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum(); r = delaunay_2d_cdt([tuple(map(float, x)) for x in np.vstack([P, q])], [], [list(range(n))[::1 if area > 0 else -1]], 1, 1e-7)
    t = np.hypot(*q.T); d = np.c_[q[:, 0] / t * np.sin(t / R), np.cos(t / R), q[:, 1] / t * np.sin(t / R)]; a, b = np.full(len(q), .05), np.full(len(q), .17)
    for _ in range(26): k = (a + b) / 2; o = H.head_sdf(c + d * k[:, None]) < 0; a, b = np.where(o, k, a), np.where(o, b, k)
    new = c + d * a[:, None]; at = A([(L + list(range(K, K + len(q))))[x[0]] for x in r[3]]); T = at[A([list(x) for x in r[2]])]; v = np.vstack([m.v, new]); fn = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); g = (fn * (v[T].mean(1) - c)).sum(1) < 0; T[g] = T[g][:, ::-1]
    f = np.vstack([m.f[~gone], np.c_[T, T[:, 2]]]); use = np.unique(f); to = np.zeros(len(v), int); to[use] = np.arange(len(use)); out = Mesh(v[use], to[f], n=np.vstack([m.n if m.n is not None else m.normals(), grad(H.head_sdf, new, .001)])[use]); hold = np.r_[m.attr.get('lock', np.zeros(K)), (seg_dist(q, P) > h * 1.7) * 1.0]      # 둘레 한 줄은 풀어 두어 바깥의 성긴 면과 자연스럽게 이어지게 한다
    out.attr = {**{k: np.r_[x, np.zeros(len(q))][use] for k, x in m.attr.items()}, 'lock': hold[use]}; return out

def fringe():
    """귀 둘레와 뒤통수에만 남은 숱 많은 갈색 머리. 톱니 같은 머리 선을 가진 한 덩어리에, 밖으로 말린 뿔 같은 끝을 심는다. 자리는 정면·측면·뒷면 도면의 윤곽에서 읽었다"""
    pi = math.pi; ga, gy = np.linspace(.3, pi, 220), np.linspace(1.150, 1.335, 75); G = ray(ga[None], gy[:, None]); R = np.random.RandomState(11); J = lambda k=1.0: R.uniform(-k, k)
    def row(y): j = clamp((y - gy[0]) / (gy[1] - gy[0]), 0, len(gy) - 1.001); i = int(j); return lerp(G[i], G[i + 1], j - i)
    side = lambda z, y: (float(np.interp(-z, -row(y)[:, 2], ga)), y)                      # 옆 도면의 (z, y) → (방위각, 높이)
    def rear(x, y): r = row(y); k = int(np.argmax(r[:, 0])); return (float(np.interp(-x, -r[k:, 0], ga[k:])), y)
    # 왼쪽 반의 외곽선: 뒤 가운데에서 이마 쪽으로 위 톱니, 앞선, 구레나룻, 귀 둘레, 목덜미
    top = [(pi, 1.2905), (3.02, 1.2955), (2.925, 1.3035), (2.945, 1.2925), (2.82, 1.3005), (2.715, 1.3100), (2.745, 1.2975), (2.61, 1.3070), (2.495, 1.3170), (2.540, 1.3035), (2.41, 1.3130), (2.275, 1.3225), (2.345, 1.3085), (2.21, 1.3185), (2.015, 1.3240), (2.150, 1.3105), (1.97, 1.3185), (1.755, 1.3205), (1.900, 1.3080)]
    front_ = [(-.001, 1.3155), (.010, 1.3170), (.0230, 1.3145), (.0115, 1.3055), (.0250, 1.3090), (.0395, 1.3040), (.0310, 1.2965), (.0450, 1.3000), (.0420, 1.2900), (.0365, 1.2790), (.0440, 1.2840), (.0500, 1.2885), (.0487, 1.2760), (.0450, 1.2635), (.0390, 1.2560), (.0450, 1.2555), (.0400, 1.2470), (.0380, 1.2385), (.0410, 1.2355), (.0345, 1.2310), (.0355, 1.2215), (.0395, 1.2135), (.0480, 1.2130),
              (.0440, 1.2040), (.0360, 1.1990), (.0280, 1.2000), (.0205, 1.2070), (.0195, 1.2165), (.0140, 1.2185), (.0165, 1.2250), (.0145, 1.2360), (.0080, 1.2455), (-.0040, 1.2485), (-.0150, 1.2420), (-.0190, 1.2280), (-.0165, 1.2080), (-.0120, 1.1960), (-.0140, 1.1870), (-.0190, 1.1780), (-.0245, 1.1735), (-.0255, 1.1870), (-.0300, 1.1790), (-.0365, 1.1715)]
    nape = [(.0555, 1.1625), (.0560, 1.1800), (.0470, 1.1690), (.0385, 1.1600), (.0385, 1.1765), (.0300, 1.1670), (.0205, 1.1600), (.0225, 1.1760), (.0120, 1.1665)]
    half = top + [side(z + .0040 * float(smooth(.022, .038, z)), y) for z, y in front_] + [rear(*q) for q in nape] + [(pi, 1.1570)]; mir = lambda P: [(TAU - a + J(.012), y + J(.0008)) for a, y in P[::-1][1:-1]]; E = outline([(a * RA, y) for a, y in half + mir(half)], .0040)
    fold = lambda a: pi - np.abs(A(a, float) / RA - pi)
    def bulk(a, y):
        """살갗에서 잰 숱의 두께: 옆은 두툼하고 뒤는 얇다"""
        s_ = np.interp(y, (1.160, 1.190, 1.215, 1.240, 1.262, 1.285, 1.300, 1.312, 1.325), (.0048, .0090, .0140, .0190, .0212, .0194, .0185, .0170, .0125)); b_ = np.interp(y, (1.160, 1.180, 1.195, 1.215, 1.236, 1.268, 1.290, 1.316), (.0040, .0075, .0110, .0135, .0130, .0140, .0125, .0115)); return lerp(b_, s_, smooth(2.75, 2.05, a))
    BANDS = [([(1.25, 1.2965), (1.45, 1.3040), (1.70, 1.3085), (2.00, 1.3060), (2.30, 1.2975), (2.58, 1.2880)], .0105), ([(1.22, 1.2800), (1.42, 1.2850), (1.70, 1.2885), (2.00, 1.2830), (2.30, 1.2725), (2.60, 1.2620)], .0112), ([(1.26, 1.2650), (1.45, 1.2670), (1.72, 1.2665), (2.00, 1.2600), (2.28, 1.2465), (2.55, 1.2330)], .0118),
             ([(1.95, 1.2380), (2.15, 1.2270), (2.40, 1.2100), (2.62, 1.1960)], .0105), ([(1.98, 1.2150), (2.15, 1.2030), (2.35, 1.1900), (2.55, 1.1790)], .0095), ([(pi, 1.2880), (pi, 1.2500), (pi, 1.2080), (pi, 1.1600)], .0105), ([(2.92, 1.2960), (2.935, 1.2600), (2.95, 1.2200), (2.96, 1.1650)], .0105), ([(2.71, 1.3030), (2.735, 1.2750), (2.755, 1.2350), (2.76, 1.1700)], .0105)]
    BANDS = [(spline([(a * RA, y) for a, y in K], 22)[:, :2], w) for K, w in BANDS]
    def comb(a, y):
        """빗은 물결: 이웃한 다발이 맞닿은 골이 생긴다"""
        q = np.stack([fold(a) * RA, y], 1); return np.max([np.sqrt(clamp(1 - (seg_dist(q, K, False) / w) ** 2)) for K, w in BANDS], 0)
    tuft = lambda a, y, d: bulk(fold(a), y) * (1 - (1 - clamp(d / .025)) ** 2) ** .80 + .0036 * (comb(a, y) - .5) * smooth(.004, .016, d)
    lift = lambda a, y: tuft(a, y, seg_dist(np.stack([a, y], 1), E)); f = lambda a, y: ray(a / RA, y); base = [panel(f, E, th=.0022, off=-.0012, h=.0040, r=.0022, lift=lift, back=False)]
    # 뒤통수: 정수리 가장자리 밑에서 시작해 옆 아래로 길게 흐르는 다발. 끝나는 높이를 어긋나게 두고(줄을 맞추면 비늘처럼 보인다) 가운데 쪽 몇 가닥만 끝이 파도처럼 들려 옆 도면의 뾰족한 윤곽을 만든다
    def strand(s, k, f, a0, y0, a1, y1, h, w):
        """덩어리 겉을 따라 흐르는 한 다발. s 왼쪽 1 · 오른쪽 -1, k 층, f 1이면 끝이 두툼하게 들린다, h 끝이 덩어리에서 뜬 높이, w 반너비"""
        n, j, o = 22, .3 if f else 1, (0, .0012, .0028, .0034)[k]; a0, a1 = (pi - s * (pi - a) + J(.022) for a in (a0, a1)); y1 = y1 + J(.0035) * j; h, w = h * (1 + J(.12) * j), w * (1 + J(.10))
        a = lerp(a0, a1, A((0, .33, .58, .80, .93, 1))) + J(.035) * np.sin(pi * A((0, .30, .50, .68, .84, 1))); y = np.r_[lerp(y0 + J(.0025), y1 - (.0055 if f else .0012), A((0, .36, .62, .86, 1))), y1]; r = A((-.0070, o, o + .08 * h, o + .28 * h, o * .5 + .60 * h, h)) if f else A((-.0070, o, o, o + .06 * h, o + .36 * h, o + h))
        q = ray(a, y); C = spline(q + norm(q - np.stack([0 * a, y, 0 * a + ZA], 1)) * (tuft(a * RA, y, seg_dist(np.stack([a * RA, y], 1), E)) + r)[:, None], n); T = norm(np.gradient(C, axis=0)); Y = [norm(q[0] - A((0, y[0], ZA)))]
        for g in T: Y.append(norm(Y[-1] - g * (Y[-1] @ g)))                                      # 끝이 들려도 겉면이 뒤집히지 않게 뿌리부터 이어서 돌린다
        m = H.lock(C, w, w * .42, n=n, root=.35, peak=.40, sharp=1.0, cone=1.42, out=A(Y[1:]), ridge=.26 * s, roll=J(.12)); t, u = m.attr['hv'], np.abs(m.attr['hu']); ed = (1 - u) * w * np.where(t < .40, 1, 1 - clamp((t - .40) / .60) ** 1.42)
        b = .60 * h * f * smooth(.36, .70, t) * (1 - clamp((t - .70) / .30) ** 1.6) * (m.attr['ho'] < -.5) * (1 - .55 * u); m.v = m.v - A(Y[1:])[np.rint(t * (n - 1)).astype(int)] * b[:, None]; m.attr = {'ed': np.maximum(ed, .00135 * smooth(.70, .88, t))}; return m   # 끝까지 먹이 차서 까맣게 뭉치지 않게
    BACK = [((1,), 0, 1, 3.08, 1.2400, 2.99, 1.1850, .0125, .0140), ((-1,), 0, 1, 2.94, 1.2420, 2.84, 1.1850, .0125, .0140), ((1,), 0, 0, 2.78, 1.2450, 2.67, 1.1850, .0060, .0135), ((1,), 0, 0, 2.50, 1.2500, 2.37, 1.1930, .0050, .0125), ((-1,), 0, 0, 2.64, 1.2480, 2.52, 1.1880, .0055, .0130), ((-1,), 0, 0, 2.38, 1.2520, 2.25, 1.1970, .0040, .0115),
            ((1,), 1, 1, 3.17, 1.2780, 3.17, 1.2160, .0145, .0150), ((1, -1), 1, 1, 2.98, 1.2830, 2.91, 1.2170, .0165, .0145), ((1, -1), 1, 0, 2.82, 1.2900, 2.73, 1.2120, .0070, .0140), ((1, -1), 1, 0, 2.67, 1.2960, 2.57, 1.2160, .0065, .0135), ((1, -1), 1, 0, 2.52, 1.3010, 2.41, 1.2215, .0060, .0138), ((1, -1), 1, 0, 2.37, 1.3040, 2.25, 1.2280, .0050, .0132), ((1, -1), 1, 0, 2.22, 1.3060, 2.09, 1.2360, .0040, .0120),
            ((1,), 2, 1, 3.04, 1.2860, 2.96, 1.2590, .0215, .0140), ((-1,), 2, 1, 2.92, 1.2910, 2.84, 1.2580, .0215, .0145), ((1,), 2, 0, 2.70, 1.2980, 2.56, 1.2540, .0075, .0130), ((-1,), 2, 0, 2.58, 1.3010, 2.44, 1.2570, .0070, .0128), ((1,), 2, 0, 2.42, 1.3050, 2.26, 1.2620, .0060, .0122), ((-1,), 2, 0, 2.30, 1.3060, 2.15, 1.2660, .0050, .0112),
            ((1,), 3, 1, 2.66, 1.3070, 2.80, 1.2855, .0185, .0118), ((-1,), 3, 1, 2.60, 1.3085, 2.74, 1.2850, .0190, .0118)]
    base += [strand(s, *q) for S, *q in BACK for s in S]
    # 옆에서 바깥 위로 말린 끝: 앞에서 뒤로 빗어 넘긴 다발이 덩어리에서 매끄럽게 부풀어 나와 끝만 들린다. [(방위각, 높이, 덩어리 겉에서 뜬 높이 또는(.05를 넘으면) 정면 도면에서 읽은 바깥 윤곽의 x, 위아래 반너비)]
    B = base[0]; bn = B.n if B.n is not None else B.normals(); up = A((0, 1.0, 0))
    HORN = [[(1.360, 1.2860, -.0130, .0060), (1.470, 1.2825, -.0075, .0082), (1.570, 1.2785, -.0035, .0090), (1.655, 1.2757, .1160, .0077), (1.710, 1.2757, .1212, .0058), (1.750, 1.2777, .1252, .0040), (1.778, 1.2808, .1280, .0024), (1.800, 1.2855, .1297, .0004)],
            [(1.460, 1.2700, -.0130, .0062), (1.570, 1.2660, -.0080, .0085), (1.680, 1.2600, -.0040, .0105), (1.780, 1.2537, .1165, .0128), (1.840, 1.2503, .1214, .0102), (1.885, 1.2507, .1255, .0076), (1.920, 1.2525, .1290, .0053), (1.945, 1.2555, .1320, .0031), (1.965, 1.2605, .1344, .0004)],
            [(1.860, 1.2450, -.0130, .0055), (1.930, 1.2400, -.0070, .0072), (1.985, 1.2345, -.0020, .0078), (2.020, 1.2300, .1085, .0074), (2.055, 1.2290, .1140, .0056), (2.080, 1.2297, .1178, .0034), (2.100, 1.2316, .1207, .0004)]]
    for K in HORN:
        out_ = lambda a, y, h: (lambda q: q + norm(q - A((0, y, ZA))) * (float(bulk(a, y)) + h))(ray(a, y)); P = [A((v, y, ZA + v / math.tan(a))) if v > .05 else out_(a, y, v) for a, y, v, r in K]
        Q = spline(np.c_[A(P), A([k[3] for k in K]), A([(k[2] > .05) * 1.0 for k in K])], 17); C, vv, tip = Q[:, :3], np.maximum(Q[:, 3], .0004), Q[-1, :3].copy(); uu = vv * lerp(.60, .85, smooth(.35, .95, np.linspace(0, 1, 17))); g_ = norm(np.gradient(C, axis=0)); C = C - norm(np.cross(g_, up)) * (uu * Q[:, 4])[:, None]; C[-1] = tip
        Tn = norm(np.diff(C, axis=0)); Un = np.cross(Tn, norm(up - Tn * Tn[:, 1:2])); box_ = [C.min(0) - .020, C.max(0) + .018]; near = ((B.v > box_[0] - .012) & (B.v < box_[1] + .012)).all(1); V, N_ = B.v[near], bn[near]
        def over(q):
            """덩어리 겉면에서 잰 높이 (가까운 정점들의 평면을 고르게 섞는다)"""
            out = np.empty(len(q))
            for i in range(0, len(q), 6000): e = q[i:i + 6000, None] - V[None]; d = (e * e).sum(2); w = np.exp(-(d - d.min(1, keepdims=True)) / (2 * .0035 ** 2)); out[i:i + 6000] = (w * (e * N_[None]).sum(2)).sum(1) / w.sum(1)
            return out
        def f_(q):
            h, u = np.full(len(q), 9.0), np.zeros(len(q))
            for i in range(len(C) - 1): ab = C[i + 1] - C[i]; t = clamp((q - C[i]) @ ab / (ab @ ab)); d = q - C[i] - t[:, None] * ab; x = d @ Un[i]; e = np.sqrt(np.maximum((d * d).sum(1) - x * x, 0)); a_, b_ = lerp(uu[i], uu[i + 1], t), lerp(vv[i], vv[i + 1], t); g = (np.sqrt((x / a_) ** 2 + (e / b_) ** 2) - 1) * np.minimum(a_, b_); u = np.where(g < h, (i + t) / (len(C) - 1), u); h = np.minimum(h, g)
            o, k = over(q) + .0016, lerp(.0130, .0050, smooth(.45, .80, u)); return np.minimum(h, o) - np.maximum(1 - np.abs(h - o) / k, 0) ** 3 * k / 6
        g = sdf_mesh(f_, box_[0], box_[1], .0026, relax=2); g.v = g.v + (tip - g.v) * (smooth(.0085, .0010, np.linalg.norm(g.v - tip, axis=1)) * .55)[:, None]; h = over(g.v); keep = h[g.f].max(1) > .0001; g.f = g.f[keep]; g.uv = None; use = np.unique(g.f); m_ = np.zeros(len(g.v), int); m_[use] = np.arange(len(use)); g = Mesh(g.v[use], m_[g.f]); g.attr['ed'] = np.full(len(g.v), .05); base += [g, g.mirror()]
    return base

def moustache():
    """양 끝을 말아 올린 콧수염. 가운데에서 끝까지 빗은 가닥을 겹친다"""
    K = A([(-.0020, 1.1862, .0068, .0075, .0062), (.0080, 1.1846, .0102, .0092, .0070), (.0180, 1.1828, .0136, .0100, .0076), (.0300, 1.1806, .0150, .0100, .0078), (.0430, 1.1764, .0124, .0090, .0080), (.0540, 1.1738, .0092, .0074, .0085), (.0630, 1.1756, .0070, .0058, .0092), (.0692, 1.1822, .0046, .0038, .0098), (.0692, 1.1910, .0012, .0012, .0104)])
    Q = spline(np.c_[K[:, :2], np.zeros(len(K)), K[:, 2:]], 30); z = face_z(np.abs(Q[:, 0]), Q[:, 1]); z = np.convolve(np.pad(z, 3, 'edge'), np.ones(7) / 7, 'valid'); C = np.c_[Q[:, 0], Q[:, 1], z + Q[:, 5]]; rx, ry = Q[:, 3], Q[:, 4]; T = norm(np.gradient(C, axis=0)); O = norm(np.stack([C[:, 0] * 5.5, 0 * z, np.ones(len(z))], 1)); O = norm(O - T * (O * T).sum(1, keepdims=True)); U = np.cross(O, T); L = []; R = np.random.RandomState(4)
    b = sweep(C, rx * .86, ry * .80, n=18, fr=(T, U, O)); b.attr['ho'] = np.full(len(b.v), -.35); b.attr['hv'] = np.full(len(b.v), .3); L.append(b)
    at = lambda i, v, h: C[i] + U[i] * rx[i] * v + O[i] * (ry[i] * math.sqrt(max(1 - v * v, 0)) * .82 + h)
    for j, (v, i1, w) in enumerate(((.80, 29, .0036), (-.84, 24, .0038), (-.50, 26, .0046), (.48, 28, .0046), (-.16, 28, .0050), (.16, 29, .0050), (-.70, 17, .0036), (-.98, 12, .0030), (-.98, 18, .0030), (.94, 20, .0028))):
        n = 8; I = np.linspace(1 + R.randint(0, 2), i1, n).astype(int); P = [at(i, v * lerp(.75, 1.0, smooth(0, .25, t)) + .05 * math.sin(3 * t + j) - (.25 * smooth(.6, 1, t) if i1 < 21 else 0), .0004 + .0006 * (j % 3)) for i, t in zip(I, np.linspace(0, 1, n))]; g = KH.lock(P, w, w * .55, out=None, cen=(0, 1.183, .02), seed=j + 3, root=.45, peak=.40, sharp=.9, cone=1.5, bend=.03); L.append(g)
    m = join(L); return [m, m.mirror()]

MONO = (A((.0415, 1.2365)), .0265)
def monocle():
    """왼눈의 외알 안경: 놋쇠 테, 귀 쪽 고리, 끈까지 늘어진 쇠사슬"""
    c, r = MONO; n = norm(A((.30, .02, 1.0))); a = np.linspace(0, TAU, 48, endpoint=False); B = basis(n); d = B[:, 0] * np.cos(a)[:, None] + B[:, 1] * np.sin(a)[:, None]
    # 테의 앞뒤 자리: 눈썹과 볼에 닿지 않게 띄운다
    x = c[0] + d[:, 0] * r; y = c[1] + d[:, 1] * r; fz = face_z(x, y); need = fz + .0050 + .0030 * smooth(1.252, 1.262, y); z0 = (need - d[:, 2] * r).max(); o = A((c[0], c[1], z0)); P = o + d * r; out = {'brass': [], 'spark': [], 'chain': []}
    fr = lambda P: (norm(np.roll(P, -1, 0) - np.roll(P, 1, 0)), d, np.broadcast_to(n, P.shape)); out['brass'].append(sweep(P, .0029, .0036, sec=ellipse(10, 2.6), closed=True, fr=(norm(np.roll(P, -1, 0) - np.roll(P, 1, 0)), d * -1, np.broadcast_to(n, P.shape))))
    q = o + B[:, 0] * (r + .0085) - n * .0005; out['brass'].append(sweep(np.stack([o + B[:, 0] * (r + .001), q]), .0017, n=8)); out['brass'].append(button(q - n * .0015, n, .0052, .0042, 16))
    # 유리의 반사: 테 안쪽을 따라가는 가는 빛줄기 둘
    for a0, a1, rr, w in ((1.95, 2.85, .80, .0011), (-1.05, -.55, .82, .0008)): t = np.linspace(a0, a1, 14); k = np.sin(np.linspace(0, math.pi, 14)) ** .6; Q = o + (B[:, 0] * np.cos(t)[:, None] + B[:, 1] * np.sin(t)[:, None]) * r * rr; out['spark'].append(sweep(Q, w * k + .00005, .0003, n=6, up=n, cap=(False, False)))
    # 사슬: 고리에서 턱 옆을 지나 앞치마 끈까지. 고리마다 번갈아 눕는다
    e = q + n * .001; K = [e, (.0790, 1.2160, e[2] - .004), (.0850, 1.1880, .0900), (.0885, 1.1580, .0850), (.0905, 1.1280, .0850), (.0935, 1.1060, .0860), (.0990, 1.0880, .0880)]; P = spline(K, 200); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); m = int(L / .0068)
    for i in range(m):
        p, t = along(P, (i + .5) / m); X = norm(np.cross(t, n)); Y = np.cross(t, X); u = X if i % 2 else Y; a = np.linspace(0, TAU, 12, endpoint=False); Q = p + t * (np.cos(a) * .0046)[:, None] + u * (np.sin(a) * .0027)[:, None]; v = np.cross(t, u); T = norm(np.roll(Q, -1, 0) - np.roll(Q, 1, 0)); out['chain'].append(sweep(Q, .00125, n=5, closed=True, fr=(T, np.cross(np.broadcast_to(v, Q.shape), T), np.broadcast_to(v, Q.shape))))
    return out

# ───────────────────────── 몸 ─────────────────────────
F = Frame((.170, 1.036, -.040), .250, .2037, .585, .645, 1.085, .075, .2530, .138, YAW=.42, hand=.88, hz=.024, height=1.3625)
BODY = Loft([(.600, .1800, .176, -.104), (.650, .1830, .184, -.108), (.700, .1830, .193, -.109), (.740, .1820, .203, -.110), (.775, .1850, .211, -.112), (.800, .1865, .209, -.115), (.850, .1850, .198, -.122), (.900, .1810, .184, -.128), (.950, .1770, .167, -.132), (1.000, .1740, .149, -.128), (1.040, .1700, .126, -.118),
             (1.065, .1660, .111, -.108), (1.085, .1625, .101, -.098), (1.097, .1560, .094, -.092), (1.107, .1365, .088, -.084), (1.116, .1115, .082, -.076), (1.126, .0890, .078, -.069), (1.140, .0780, .074, -.060)], 2.2)
SKIRT = Loft([(.340, .2120, .2035, -.160), (.415, .2090, .2030, -.160), (.500, .2020, .2015, -.150), (.550, .1990, .2010, -.145), (.600, .1945, .2015, -.140), (.650, .1900, .2030, -.135), (.700, .1870, .2060, -.130), (.735, .1860, .2090, -.128), (.760, .1880, .2150, -.126)], 2.25, zc=.020, disp=lambda th, y: (lambda a, v: (.0062 * np.sin(a * 4.6 + .7 + .35 * np.sign(th)) + .0022 * np.sin(a * 9.7 + 1.9 * np.sign(th))) * v ** 1.3 * smooth(.10, .55, a) * smooth(1.62, 1.35, a))(np.abs(A(th, float)), clamp((.700 - A(y, float)) / .32)))
OPEN = [(.600, .0010), (.930, .0010), (.960, .0220), (1.000, .0470), (1.060, .0725), (1.100, .0790), (1.126, .0835), (1.140, .0770)]
OV, OB, OP = .0008, .0060, .0112                  # 몸판에서 뜬 높이: 조끼 위, 앞치마 가슴판, 가슴판 위에 얹는 것
def wrap(L, y0):
    """겉면을 가로 길이로 펼친다. fn(a, b, off): a는 정면에서 잰 길이, b는 높이. inv(x, y): 정면 도면의 자리를 그 길이로"""
    t = np.linspace(0, 2.9, 500); P = L(t, np.full(500, y0)); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    th = lambda a: np.sign(a) * np.interp(np.abs(a), S, t); return (lambda a, b, off=0.0: L(th(A(a, float)), A(b, float), off)), (lambda x, y: np.sign(x) * np.interp(np.abs(L.theta(A(x, float), A(y, float))), t, S)), (lambda q: np.interp(q, t, S)), th
BW, BI, BS, BT = wrap(BODY, .880); KW, KI, KS, KT = wrap(SKIRT, .580)
bw = lambda off: (lambda a, b: BW(a, b, off)); kw = lambda off: (lambda a, b: KW(a, b, off))
def nb(a, b): return BODY.normal(BT(A(a, float)), A(b, float))
def nk(a, b): return SKIRT.normal(KT(A(a, float)), A(b, float))
def bodyf(p):
    """몸판 단면의 안팎 (안쪽이 음수)"""
    y = clamp(p[..., 1], .60, 1.14); w, zf, zb, e, zc = BODY.at(y); return (np.abs(p[..., 0]) / w) ** e + (np.abs(p[..., 2] - zc) / np.where(p[..., 2] > zc, zf - zc, zc - zb)) ** e - 1
def bodyn(P):
    e = 1.5e-3; return norm(np.stack([bodyf(P + v) - bodyf(P - v) for v in np.eye(3) * e], -1))
def crest(x, z, off=0.0):
    """어깨 위: 위에서 본 (x, z)에서 몸판 겉면에 닿는 점"""
    lo, hi = .95, 1.139
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if bodyf(A((x, m, z), float)) < 0 else (lo, m)
    p = A((x, lo, z)); return p + bodyn(p[None])[0] * off
def vhem(a): return .700 - .006 * smooth(.8, 1.6, a) - .024 * smooth(1.75, 3.05, a)

SLV = [(-.047, .004), (-.045, .018, -.004, .002), (-.038, .034, -.006, .002), (-.026, .0500, -.008, .002), (-.010, .0600, -.009, .002), (.015, .0640, -.008, .002), (.045, .0640, -.006, .000), (.080, .0615, -.002, -.004), (.115, .0595, .003, -.008), (.145, .0580, .007, -.012), (.170, .0560, .010, -.0135), (.190, .0520, .011, -.0135)]
SK2 = (.86, 1.27)
def armhole(n=72, off=0.0):
    """소매가 조끼 몸판을 뚫고 나오는 자리를 따라 도는 고리 (왼쪽)"""
    P = A([tuple(p) + (0,) * (4 - len(p)) for p in SLV], float); a = np.linspace(0, TAU, n, endpoint=False); d = np.linspace(-.046, .175, 240); V = curve1([tuple(r) for r in P], d); out = np.zeros(n)
    for i, x in enumerate(a):
        q = F.arm(d, V[:, 1] + math.cos(x) * V[:, 0] * SK2[0], V[:, 2] + math.sin(x) * V[:, 0] * SK2[1]); w, zf, zb, e, zc = BODY.at(clamp(q[:, 1], .60, 1.14)); v = (np.abs(q[:, 0]) / w) ** e + (np.abs(q[:, 2] - zc) / np.where(q[:, 2] > zc, zf - zc, zc - zb)) ** e - 1
        k = np.nonzero((v < 0) & (q[:, 1] < 1.14))[0]; out[i] = d[k[-1]] if len(k) else d[0]
    for _ in range(3): out = (np.roll(out, 1) + 2 * out + np.roll(out, -1)) / 4
    V = curve1([tuple(r) for r in P], out); q = F.arm(out, V[:, 1] + np.cos(a) * V[:, 0] * SK2[0], V[:, 2] + np.sin(a) * V[:, 0] * SK2[1]); return resample(q, n, True)

def vest():
    """진갈색 조끼: 등 솔기에서 만나는 두 판, 소맷부리 테, 등의 띠"""
    out = []; v = np.r_[np.linspace(0, .6, 26), np.linspace(.6, 1, 26)[1:]]; u = np.linspace(0, 1, 52)
    for s in (1, -1):
        TH = np.zeros((len(v), len(u)))
        for _ in range(4): y0 = vhem(TH[0] if _ else u * np.pi); y1 = lerp(1.1235, 1.137, smooth(2.1, 2.8, TH[-1] if _ else u * np.pi)); yy = y0[None] + (y1 - y0)[None] * v[:, None]; a0 = BODY.theta(curve1(OPEN, yy[:, :1]), yy[:, :1]); TH = a0 + (np.pi - .004 - a0) * u[None]
        fold = .0026 * np.sin(np.abs(TH) * 6 + yy * 34) * smooth(.93, .86, yy) * smooth(1.6, 2.2, TH) + .0040 * smooth(.735, .690, yy) * smooth(1.2, 1.7, TH); P = BODY(TH * s, yy, OV + fold); out.append(shell(P if s > 0 else P[:, ::-1], .0060))
    q = armhole(); N = np.stack([BODY.normal(A(np.arctan2(p[0], p[2] - .01)), A(min(p[1], 1.135))) for p in q]); T = norm(np.roll(q, -1, 0) - np.roll(q, 1, 0)); Y = norm(N - T * (N * T).sum(1, keepdims=True)); g = sweep(q + Y * .0006, .0036, .0030, n=10, closed=True, fr=(T, np.cross(Y, T), Y)); out += [g, g.mirror()]
    k = [(-.080, .7965), (.080, .7965), (.092, .8100), (.080, .8235), (-.080, .8235), (-.092, .8100)]; fb = lambda a, b: BODY.back(a, b); out.append(panel(fb, rounded(k, .004), th=.0050, off=.0012, h=.010, flip=True)); bt = []
    for x in (-.066, .066): th = np.pi - BODY.theta(x, .810); bt.append(button(BODY(th, .810, .0060), BODY.normal(th, .810), .0088, .0058, 18))
    return out, bt

def shirt():
    """흰 셔츠: 앞섶, 접어 내린 깃"""
    y = np.linspace(.950, 1.128, 22); a = np.linspace(-.62, .62, 28); out = [grid(BODY(np.broadcast_to(a[None], (22, 28)), np.broadcast_to(y[:, None], (22, 28)), -.0068))]; f = lambda a, b: BODY.front(a, b)
    out.append(panel(f, rounded([(-.0125, .960), (.0125, .960), (.0125, 1.100), (-.0125, 1.100)], .002, .006), th=.0026, off=-.0070, h=.008)); th = BODY.theta(0.0, 1.0290); bt = [button(BODY(0.0, 1.0290, -.0042), BODY.normal(0.0, 1.0290), .0056, .0030, 16)]
    n = 84; a = np.linspace(-1, 1, n); m = lambda K: np.where(a[:, None] < 0, A((-1, 1, 1)), 1) * curve1(K, np.abs(a))
    T = m([(0, 0, 1.1600, -.0520), (.15, .0380, 1.1570, -.0450), (.30, .0665, 1.1500, -.0210), (.45, .0780, 1.1400, .0070), (.60, .0735, 1.1295, .0370), (.74, .0590, 1.1195, .0625), (.87, .0370, 1.1080, .0830), (.95, .0190, 1.0985, .0935), (1.0, .0085, 1.0920, .0965)])
    E = m([(0, 0, 1.1330, -.0690), (.15, .0480, 1.1300, -.0600), (.30, .0810, 1.1240, -.0330), (.45, .0900, 1.1140, .0020), (.60, .0850, 1.0990, .0360), (.74, .0720, 1.0820, .0680), (.86, .0560, 1.0660, .0930), (.94, .0430, 1.0580, .1040), (1.0, .0240, 1.0700, .1030)])
    B = m([(0, 0, 1.1250, -.0560), (.15, .0400, 1.1220, -.0490), (.30, .0680, 1.1150, -.0230), (.45, .0790, 1.1030, .0070), (.60, .0740, 1.0920, .0380), (.74, .0590, 1.0830, .0640), (.87, .0360, 1.0740, .0850), (.95, .0180, 1.0680, .0940), (1.0, .0085, 1.0660, .0960)])
    o = norm((T + E) / 2 - A((0, 1.09, 0.0))); rows = [lerp(B, T, t) for t in (0, .35, .7, .93)] + [lerp(T, E, t) + o * (.0070 * math.sin(math.pi * min(t * 1.02, 1)) ** .7) for t in (.03, .12, .28, .46, .64, .82, 1.0)]
    out.append(shell(np.stack(rows), .0044)); return out, bt

def bowtie():
    """붉은 나비넥타이"""
    w = lambda y: float(BODY(0.0, y)[2]); out = []; n = 24; t = np.linspace(0, 1, n); c0 = A((.0100, 1.0715, .1130)); c1 = A((.0610, 1.0690, .0980)); C = lerp(c0, c1, t[:, None]); C[:, 2] += .0035 * np.sin(np.pi * t)
    hh = curve1([(0, .0118), (.12, .0135), (.35, .0190), (.65, .0262), (.88, .0300), (1.0, .0268)], t); ht = curve1([(0, .0080), (.25, .0098), (.6, .0100), (.88, .0075), (1.0, .0050)], t); a = np.linspace(0, TAU, 40, endpoint=False); T = norm(np.gradient(C, axis=0)); X = np.tile(A((0, 1.0, 0)), (n, 1)); Z = norm(np.cross(T, X)); S = np.zeros((n, 40, 2)); e = ellipse(40, 2.7)
    for i in range(n): r = 1 + (.20 * np.cos(a * 6 + .5) * np.abs(np.sin(a)) ** .0 * (1 - smooth(.05, .75, t[i])) + .06 * np.cos(a * 4 + 2) * smooth(.2, .6, t[i])) * np.abs(np.cos(a * 1.0 - np.pi / 2)) ** .5; S[i] = e * r[:, None]
    g = sweep(C, hh, ht, sec=S, fr=(T, X, Z), cap=(False, .45)); out += [g, g.mirror()]
    def knot(p):
        q = p - A((0, 1.0720, .1150)); f = smax(np.sqrt((q[:, 0] / (.0140 + .010 * np.abs(q[:, 1]))) ** 2 + (q[:, 2] / .0125) ** 2) * .0120 - .0120, np.abs(q[:, 1]) - .0158, .007); return f - .0009 * np.cos(q[:, 0] * 520 + 1.0) * smooth(0, .006, q[:, 2])
    out.append(sdf_mesh(knot, (-.022, 1.050, .096), (.022, 1.094, .134), .0030, relax=2)); return out

def gearline(R, r, n=12, w=(.150, .168)):
    q = []
    for i in range(n):
        for da, x in ((-w[1], r), (-w[0], R), (w[0], R), (w[1], r)): a = math.pi / 2 - (i / n * TAU + da); q.append((math.cos(a) * x, math.sin(a) * x))
    return A(q)
SEAM = {}
def apron():
    """앞치마: 가슴판, 치마, 주머니 셋, 톱니와 저울 무늬"""
    out = {k: [] for k in ('bib', 'skirt', 'bpock', 'pock', 'pencil', 'handle', 'wrench', 'emblem', 'stud')}
    th = lambda x, y: BS(BODY.theta(A(x, float), A(y, float))); half = [(0, 1.0000), (th(.095, 1.0), 1.0000), (th(.118, .996), .9960), (th(.131, .985), .9850), (th(.1345, .970), .9700), (th(.1400, .950), .9500), (th(.1500, .900), .9000), (BS(1.180), .8500), (BS(1.330), .8250), (BS(1.500), .8000), (BS(1.640), .7800), (BS(1.700), .7660), (BS(1.700), .7520)]
    k = spline([(a, b) for a, b in half[3:-1]], 40)[:, :2]; pts = [(0, 1.0)] + [half[1], half[2]] + [tuple(q) for q in k] + [(BS(t), .7145 + .0340 * (t / 1.62) ** 1.5) for t in np.linspace(1.700, 0, 14)]; pts = pts + [(-a, b) for a, b in pts[::-1][1:-1]]; SEAM['bib'] = [outline(pts, .009)]; out['bib'] = [panel(bw(OB), SEAM['bib'][0], th=.0050, off=0.0, h=.0105)]
    # 치마: 정면에서 옆구리까지만 두른다
    te = np.pi / 2 + .02; u = np.linspace(-te, te, 112); hem = lambda a: .3765 + .0065 * smooth(0, .60, a) + .0170 * smooth(.55, 1.35, a); v = np.linspace(0, 1, 44); y0 = hem(np.abs(u)); yy = y0[None] + (.752 - y0[None]) * v[:, None]; out['skirt'] = [shell(SKIRT(np.broadcast_to(u[None], yy.shape), yy), .0050)]
    # 가슴 주머니와 연필꽂이
    X = float(th(.113, .86)); SEAM['bpock'] = [rounded([(-X, .8030), (X, .8030), (X, .9280), (-X, .9280)], .010, .006)]; out['bpock'].append(panel(bw(OP), SEAM['bpock'][0], th=.0034, off=0.0, h=.010)); x0, x1 = float(th(.0730, .86)), float(th(.1165, .86)); xs = (x0 + x1) / 2
    SEAM['bpock'].append(rounded([(x0, .8070), (x1, .8070), (x1, .9080), (x0, .9080)], (.013, .013, .004, .004), .005)); out['bpock'].append(panel(bw(OP + .0034), SEAM['bpock'][1], th=.0034, off=0.0, h=.008, lift=lambda a, b: .0094 * clamp(1 - ((a - xs) / (x1 - xs)) ** 4) * smooth(.820, .872, b)))
    for a, y1 in ((xs - .0095, .9425), (xs + .0085, .9370)): P = np.stack([BW(a, y, OP + .0070) for y in np.linspace(.888, y1, 5)]); out['pencil'].append(sweep(P, .0054, n=14, cap=(True, .75)))
    out['stud'].append(button(BW(-float(th(.100, .917)), .917, OP + .0034), nb(-float(th(.100, .917)), .917), .0050, .0032, 14))
    # 무늬: 톱니 고리 안에 저울
    c = .8850; o = OP + .0034; f = bw(o); pn = lambda q, t=.0030, d=0.0, h=.006, r=.0014, **kw_: out['emblem'].append(panel(f, A(q) + A((0, c)), th=t, off=d, h=h, r=r, **kw_)); [m.attr.__setitem__('pid', np.full(len(m.v), float(i))) for i, m in enumerate(out['bpock'])]; ci = lambda x, y, r, n=40: np.stack([x + r * np.cos(np.linspace(0, TAU, n, endpoint=False)), y + r * np.sin(np.linspace(0, TAU, n, endpoint=False))], 1)
    pn(outline(gearline(.0668, .0568), .0050), .0040, holes=[ci(0, c, .0490, 64)]); em = lambda P, r, z=.0010: out['emblem'].append(sweep(np.stack([BW(a, b + c, o + z) for a, b in P]), r, A(r) * .8, n=8, up=(0, 0, 1)))
    ring_ = ci(0, 0, .0476, 64); P = np.stack([BW(a, b + c, o + .0006) for a, b in ring_]); out['emblem'].append(sweep(P, .0011, n=6, closed=True))
    em([(0, -.031), (0, -.010), (0, .012), (0, .034)], [.0030, .0026, .0023, .0021]); out['emblem'].append(button(BW(0.0, c + .0385, o), nb(0.0, c), .0040, .0040, 12, rim=False)); out['emblem'].append(button(BW(0.0, c + .0285, o + .0008), nb(0.0, c), .0062, .0036, 18))
    em([(-.0335, .0285), (-.0290, .0255), (-.0180, .0272), (-.0060, .0290), (.0060, .0290), (.0180, .0272), (.0290, .0255), (.0335, .0285)], [.0008, .0017, .0019, .0021, .0021, .0019, .0017, .0008])
    pn(rounded([(-.0195, -.0365), (.0195, -.0365), (.0180, -.0305), (.0085, -.0275), (.0050, -.0220), (-.0050, -.0220), (-.0085, -.0275), (-.0180, -.0305)], .0015, .003), .0036, h=.005)
    for s in (-1, 1):
        x = s * .0285; pn(np.vstack([ci(x, -.0085, .0140, 40)[np.linspace(20, 40, 15).astype(int) % 40] * A((1, .62)) + A((0, -.0032))]), .0034, h=.004); em([(x, .0250), (x - .0128, -.0085)], .0008, .0006); em([(x, .0250), (x + .0128, -.0085)], .0008, .0006)
    # 아래 주머니 둘. 왼쪽(+x)에는 자루 둘과 스패너가 꽂혔다
    a0, a1 = float(KI(.0605, .58)), float(KI(.1735, .58)); am = (a0 + a1) / 2; ah = (a1 - a0) / 2
    for s in (1, -1):
        q = rounded([(a0, .5170), (a1, .5170), (a1 - .004, .6560), (a0 + .002, .6400)], (.022, .026, .004, .004), .006); SEAM['pock'] = [q]; g = panel(lambda a, b, s=s: KW(a * s, b), q, th=.0042, off=.0006, h=.010, lift=lambda a, b, s=s: (.0158 if s > 0 else .0060) * smooth(.545, .610, b) * clamp(1 - ((a - am) / ah) ** 6), flip=s < 0); out['pock'].append(g)
    for x, y1 in ((.0820, .6880), (.1100, .6940)): a = float(KI(x, .64)); P = np.stack([KW(a, y, .0072) for y in np.linspace(.618, y1, 5)]); out['handle'].append(sweep(P, .0082, n=16, cap=(True, .8)))
    a = float(KI(.1460, .67)); p = KW(a, .6760, .0066); z = nk(a, .6760); B = basis(z)
    arc = lambda r, t0, t1, n: [(math.cos(t) * r, math.sin(t) * r) for t in np.linspace(t0, t1, n)]; jaw = [(.0062, .0190), (.0062, .0060)] + arc(.0074, .30, -math.pi - .30, 9) + [(-.0062, .0060), (-.0062, .0190)] + [(-.0125, .0165)] + arc(.0165, 2.55, math.pi + .92, 8) + [(-.0070, -.0800), (.0070, -.0800)] + arc(.0165, -.92, .60, 8) + [(.0125, .0165)]
    out['wrench'].append(slab(outline(jaw, .003), .0052, .0014, 2, concave=True).xf(B @ rot('z', -.05), p - z * .0026)); return out

def harness():
    """목 뒤로 넘어가는 앞치마 끈과 놋쇠 버클, 갈색 허리띠와 매듭, 등의 나비 매듭"""
    out = {k: [] for k in ('strap', 'sbuckle', 'sash', 'band', 'bowb')}
    K = [(.1120, .9440, OP), (.1120, .9850, OP), (.1122, 1.0060, .0080), (.1120, 1.0280, .0032), (.1098, 1.0520, .0032)]; P = [BODY.front(x, y, o) for x, y, o in K] + [crest(x, z, .0032) for x, z in ((.1062, .070), (.1010, .040), (.0965, .012), (.0905, -.018), (.0780, -.044), (.0560, -.064), (.0290, -.0745), (0, -.0775))]
    P = spline(P, 80); N = bodyn(P); y, z = P[:, 1], P[:, 2]; t = np.linspace(0, 1, 80); w = lerp(.0125, .0088, smooth(.62, .85, t)); g = strap(P, N, w, .0044, cap=True); out['strap'] += [g, g.mirror()]; i = lambda y1: int(np.argmin(np.abs(y[:40] - y1))); bk = out['sbuckle']
    for s in (1,):
        j = i(1.0285); Z = N[j]; Y = norm(P[j + 1] - P[j - 1]); X = np.cross(Y, Z); c = P[j] + Z * .0052; bk.append(frame_loop(c, X, Y, Z, .0158, .0122, .0036, .22, 36)); bk.append(sweep(np.stack([c - Y * .0115 + Z * .001, c + Y * .001 + Z * .0030, c + Y * .0115 + Z * .0016]), .0017, n=8, up=Z)); st = strap(np.stack([c - Y * h + Z * -.0004 for h in np.linspace(-.026, .026, 9)]), Z, .0118, .0030, off=-.0012); out['strap'] += [st, st.mirror()]
        j = i(1.0010); Z = N[j]; Y = norm(P[j + 1] - P[j - 1]); X = np.cross(Y, Z); c = P[j] + Z * .0050; bk.append(frame_loop(c, X, Y, Z, .0160, .0105, .0030, .55, 36))
        j = i(.9745); Z = N[j]; c = P[j] + Z * .0036; r, h = .0158, .0072; B = basis(Z); bk.append(lathe([(r, -.001), (r, h * .40), (r * .93, h * .72), (r * .80, h * .76), (r * .72, h * .55), (r * .62, h * .55), (r * .55, h * .90), (r * .30, h * 1.05), (0, h * 1.05)], 30).xf(np.stack([B[:, 0], B[:, 2], -B[:, 1]], 1), c))
    bk += [m.mirror() for m in list(bk)]
    # 허리띠
    ys = lambda t: .7185 + .0340 * (np.abs(t) / 1.62) ** 1.5; t = np.linspace(-1.74, 1.74, 110); so = .0142
    for dy, w, o, a in ((0, .0165, 0, 0), (.0062, .0058, .0022, 0), (-.0085, .0048, .0018, 0)): y = ys(t) + dy + .0012 * np.sin(t * 9 + dy * 400); out['sash'].append(strap(BODY(t, y, so + o + .0008 * np.sin(t * 13)), BODY.normal(t, y), w, .0052, e=4))
    zk = float(BODY(0.0, .7180, so)[2]) + .0060
    def knot(p): q = p - A((.0010, .7175, zk)); q = q @ rot('z', .06); f = smax(np.sqrt((q[:, 0] / (.0200 + .10 * np.maximum(q[:, 1], 0))) ** 2 + (q[:, 2] / .0135) ** 2) * .0130 - .0130, np.abs(q[:, 1]) - .0170, .009); return f - .0013 * np.cos(q[:, 0] * 380 + q[:, 1] * 60 + .6) * smooth(0, .006, q[:, 2])
    out['sash'].append(sdf_mesh(knot, (-.032, .692, zk - .020), (.034, .744, zk + .022), .0034, relax=2)); g = lambda x, y, o: SKIRT(SKIRT.theta(x, y), min(y, .735), o)
    for K, w in (([(-.0060, .7120, .0150), (-.0220, .7020, .0150), (-.0360, .6860, .0100), (-.0470, .6690, .0066), (-.0560, .6535, .0060)], .0150), ([(.0070, .7110, .0140), (.0210, .6990, .0140), (.0320, .6780, .0095), (.0400, .6480, .0064), (.0460, .6120, .0050), (.0505, .5820, .0046), (.0530, .5660, .0044)], .0138)):
        P = spline([g(*q) for q in K], 28); N = norm(np.stack([SKIRT.normal(SKIRT.theta(p[0], p[1]), min(p[1], .735)) for p in P])); out['sash'].append(strap(P, N, w * np.r_[np.linspace(.62, 1, 8), np.ones(20)], .0050, e=4))
    # 등: 옆구리에서 이어지는 앞치마 끈과 나비 매듭
    t = np.linspace(1.62, TAU - 1.62, 90); y = .7505 + .0015 * np.sin(t * 5); out['band'].append(strap(BODY(t, y, .0052), BODY.normal(t, y), .0118, .0044)); zb = float(BODY(np.pi, .7480, .0052)[2])
    def bk_knot(p): q = p - A((0, .7470, zb - .0050)); f = smax(np.sqrt((q[:, 0] / .0145) ** 2 + (q[:, 2] / .0115) ** 2) * .0115 - .0115, np.abs(q[:, 1]) - .0135, .008); return f - .0010 * np.cos(q[:, 0] * 420) * smooth(0, -.006, q[:, 2])
    out['bowb'].append(sdf_mesh(bk_knot, (-.024, .728, zb - .024), (.024, .766, zb + .012), .0032, relax=2))
    for s in (1, -1):
        # 고리: 매듭에서 나가 아래로 처졌다가 접혀 돌아오는 띠
        d = norm(A((s * .62, -.72, -.32))); o = norm(np.cross(d, A((s * .72, .62, 0.0)))); o = o * np.sign(-o[2]); L = .076; q = [A((s * .006, .7470, zb - .0050)) + d * a + o * b for a, b in ((0, .0010), (.018, .0085), (.040, .0120), (.062, .0085), (.0745, .0020), (.0760, -.0010), (.0735, -.0040), (.060, -.0062), (.038, -.0050), (.016, -.0030), (0, -.0010))]; P = spline(q, 44); T = norm(np.gradient(P, axis=0)); X = norm(np.cross(d, o)); N = np.cross(T, X); l = clamp(((P - q[0]) @ d) / L); w = lerp(.0085, .0180, smooth(0, .75, l)); m = sweep(P, w, .0019, sec=ellipse(12, 5), fr=(T, np.cross(N, T), N), cap=(False, False)); out['bowb'].append(m)
        q = [(s * .0070, .7380, zb - .0060), (s * .0150, .7150, zb - .0085), (s * .0240, .6850, zb - .0120), (s * .0310, .6500, zb - .0170), (s * .0365, .6120, zb - .0195)]; P = spline(q, 24); out['bowb'].append(strap(P, A((s * .10, .12, -1.0)), np.r_[np.linspace(.0085, .0115, 8), np.full(16, .0118)], .0040, e=4))
    return out

def sleeve():
    """팔꿈치까지 걷어 올린 셔츠 소매 (왼쪽)"""
    R = [(.020, 1.3, 0, .050, .0030), (.060, .4, 0, .060, .0034), (.082, -.5, 0, -.050, .0036), (.108, .9, 0, .055, .0040), (.128, -.2, 0, .048, .0042), (.150, .6, 0, -.040, .0044), (.100, 2.6, 0, -.060, .0034), (.136, 2.9, 0, .050, .0042), (.090, -1.7, 0, .055, .0036), (.125, -1.5, 0, -.048, .0042), (.160, -.9, 0, .030, .0036), (.158, 1.9, 0, .030, .0036)]
    m = tube(F, SLV, 76, [r + (.0112,) for r in R], k=SK2); a = np.linspace(0, TAU, 73)[:-1]; rows = []
    for i, (d, rx, rz, o, z) in enumerate([(.2240, .0400, .0560, .012, -.012), (.2330, .0420, .0590, .013, -.0125), (.2365, .0455, .0635, .0135, -.013), (.2340, .0488, .0672, .014, -.0135), (.2230, .0505, .0692, .014, -.014), (.2080, .0510, .0700, .0135, -.0145), (.1920, .0506, .0696, .013, -.0145), (.1780, .0498, .0686, .012, -.0145), (.1700, .0480, .0664, .0115, -.014), (.1680, .0450, .0630, .011, -.0135)]):
        k = 1 + .016 * np.sin(a * 5 + i * .5) * smooth(1, 4, i) + .012 * np.sin(a * 9 - i * .8 + 1) * smooth(1, 4, i); rows.append(F.arm(d + .0035 * np.cos(a - .6) - .0030 * np.sin(a * 2 + 1), o + np.cos(a) * rx * k, z + np.sin(a) * rz * k))
    return m, shell(np.stack(rows)[:, ::-1], .0050, closed_u=True)

JT = KB.finger_joints(); JT = {k: ([q + A((0, 0, (q[1] - P[0][1]) * sp)) for q in P], r * (1.05 if k != 'thumb' else 1.08)) for (k, (P, r)), sp in ((kv, {'index': .085, 'middle': .025, 'ring': -.035, 'pinky': -.095}.get(kv[0], 0)) for kv in JT.items())}  # 손가락을 조금 벌려 서로 붙지 않게 한다
FORE = [(.185, .0440, .0500, .012, -.012), (.235, .0452, .0515, .012, -.008), (.270, .0450, .0530, .009, -.003), (.300, .0428, .0520, .006, .004), (.345, .0362, .0462, .002, .013), (.378, .0305, .0405, .001, .020), (.398, .0282, .0370, .000, .0232), (.415, .0240, .0320, .000, .0240), (.440, .0120, .0180, .000, .0240)]
def hand():
    """걷어 올린 소매 아래의 굵은 팔과 맨손: 한 덩어리로 빚는다"""
    hk = F.hk
    def loc(p): q = p - F.SH; return q @ F.AO, q @ F.AD, q[:, 2]
    def sd(p):
        o, d, z = loc(p); V = curve1(FORE, d); r = np.sqrt(((o - V[:, 2]) / V[:, 0]) ** 2 + ((z - V[:, 3]) / V[:, 1]) ** 2); arm = np.maximum(np.maximum((r - 1) * np.minimum(V[:, 0], V[:, 1]) * .92, .186 - d), d - .440)
        q = np.stack([o, d - F.WR, z - F.hz], 1) / hk; w = lerp(.0360, .0480, smooth(0, .052, q[:, 1])); t = lerp(.0275, .0210, smooth(0, .065, q[:, 1])); f = (np.sqrt((q[:, 0] / t) ** 2 + ((q[:, 2] + .0015) / w) ** 2) - 1) * np.minimum(t, w) * .9
        f = smax(f, q[:, 1] - (KB.KN + .004) + .16 * np.abs(q[:, 2] - .010), .016); f = smax(f, -.030 - q[:, 1], .012); f = smin(f, sd_cap(q, (-.0040, .0080, .0180), (-.0080, .0400, .0400), .0185, .0160), .014)
        for n, (P, r) in JT.items():
            e = None
            for i in range(3): c = sd_cap(q, P[i], P[i + 1], r * (1 - .06 * i), r * (1 - .06 * (i + 1))); e = c if e is None else smin(e, c, .003)
            for i in (1, 2): e = e + .0008 * np.exp(-(np.linalg.norm(q - P[i], axis=1) / (r * .95)) ** 6) * np.exp(-(((q - P[i]) @ norm(P[i + 1] - P[i])) / .0020) ** 2)
            f = smin(f, e, .0085 if n == 'thumb' else .0105)
            if n != 'thumb': f = smin(f, sd_ell(q, P[0] + A((.0075, .002, 0)), (.0085, .0105, .0085)), .007)
        return smin(f * hk, arm, .020)
    P = np.stack([F.arm(d, o, z) for d in (.186, .56) for o in (-.05, .06) for z in (-.07, .10)]); m = sdf_mesh(sd, tuple(P.min(0)), tuple(P.max(0)), .0033, relax=2); o, d, z = loc(m.v); m.attr['ad'] = d; m.attr['hx'], m.attr['hy'], m.attr['hz'] = o / hk, (d - F.WR) / hk, (z - F.hz) / hk; m.attr['aa'] = np.arctan2(z - np.interp(d, [r[0] for r in FORE], [r[4] for r in FORE]), o); return m

def trousers():
    P = [((.0800, .565, .000), .0930), ((.0925, .505, .002), .0785), ((.0965, .455, .006), .0770), ((.1025, .385, .006), .0735), ((.1080, .335, .003), .0680), ((.1125, .280, -.012), .0665), ((.1140, .230, -.0155), .0635), ((.1160, .180, -.015), .0575), ((.1210, .140, -.013), .0590), ((.1260, .098, -.012), .0560)]
    C = A([list(c) + [r] for c, r in P])[::-1]; leg = lambda y: [np.interp(y, C[:, 1], C[:, i]) for i in (0, 2, 3)]
    def on(q):
        """정면 도면의 (x, y)를 바지 앞면(1)이나 뒷면(-1)에 얹는다"""
        x, y, f = (tuple(q) + (1,))[:3]; cx, cz, r = leg(y); return (x, y, cz + f * math.sqrt(max(r * r - (x - cx) ** 2, 1e-6)) / 1.03)
    W = [([on(q) for q in K], k, w) for K, k, w in (([(.170, .348), (.155, .305), (.137, .266)], 1.0, 1.0), ([(.045, .347), (.060, .318), (.090, .286)], .9, 1.0), ([(.172, .166), (.148, .174), (.120, .159), (.097, .139)], 1.15, 1.0), ([(.170, .146), (.145, .1495), (.120, .1405), (.095, .131)], 1.0, .85), ([(.106, .206), (.092, .175), (.075, .145)], .8, .9),
         ([(.050, .372, -1), (.105, .350, -1), (.163, .364, -1)], 1.0, 1.0), ([(.058, .338, -1), (.110, .322, -1), (.168, .345, -1)], .9, 1.0), ([(.065, .160, -1), (.112, .142, -1), (.170, .160, -1)], 1.0, 1.0), ([(.070, .132, -1), (.115, .119, -1), (.172, .133, -1)], .85, .85), ([(.022, .520, -1), (.075, .503, -1), (.135, .516, -1)], .9, 1.1))]
    def folds(p, amp, wid):
        """길 K를 따라가며 양 끝이 잦아드는 주름"""
        d = np.zeros(len(p)); near = (p[:, 1] < .56)
        for K, k, w in W:
            K = spline(K, 10); best = np.full(len(p), 9.0); t0 = np.zeros(len(p))
            for i in range(9): ab = K[i + 1] - K[i]; t = clamp((p - K[i]) @ ab / (ab @ ab)); q = np.linalg.norm(p - K[i] - t[:, None] * ab, axis=1); m = q < best; best = np.where(m, q, best); t0 = np.where(m, (i + t) / 9, t0)
            x = best / (w * wid); d += amp * k * np.sin(np.pi * clamp(t0, .02, .98)) ** .7 * (np.exp(-x * x) * 1.25 - .45 * np.exp(-(x / 2.2) ** 2)) * near
        return d
    hip = ((0, .616, -.006), (.1760, .0880, .1010)); zs = A((1, 1, 1.03))
    def sd(p):
        q = p.copy(); q[:, 0] = np.sqrt(q[:, 0] ** 2 + .0070 ** 2); leg = None
        for (a, ra), (b, rb) in zip(P[:-1], P[1:]): d = sd_cap(q * zs, A(a) * zs, A(b) * zs, ra, rb); leg = d if leg is None else smin(leg, d, .02)
        f = smin(leg, sd_ell(q, *hip), .05); f = f - folds(q, .0046, .0078); return smax(f, (.0880 + .150 * (q[:, 2] + .012) + .060 * (q[:, 0] - .125) - q[:, 1]) * .98, .0045)
    m = sdf_mesh(sd, (-.215, .060, -.135), (.215, .715, .110), .0060, relax=2); bt = []
    for x in (-.110, .110):
        lo, hi = -.150, -.010
        for _ in range(24): z = (lo + hi) / 2; lo, hi = (z, hi) if sd(A([[x, .6300, z]]))[0] > 0 else (lo, z)
        q = A((x, .6300, lo)); bt.append(button(q, grad(sd, q[None])[0], .0070, .0045, 14))
    return m, bt

def shoes():
    """목이 낮은 갈색 끈 구두"""
    B = Boot(F, [(.100, .0410, -.002, -.020), (.150, .0400, -.004, -.022)], k=(1.06, .88, .93), top=.140, toe=.003, wr=[((-.040, .070, .080), (.042, .068, .082), .6)], sole=.0200, heel=.0170); out = B.base(); L, T = [], []; q = out['sole'][1].v; z_ = np.linspace(-.080, .175, 70) * B.k[2]; Y_ = np.linspace(.0205, .075, 90); h_ = np.stack([[(lambda v: Y_[np.argmax(v < 0)] if (v < 0).any() else .0205)(B.sd(np.stack([np.full(90, x), Y_, np.full(90, z)], 1))) for z in z_] for x in (-.018, 0, .018)]).max(0); h_ = np.where((z_ > -.045) & (z_ < .085), h_, .0205); h_ = np.convolve(np.pad(h_, 3, 'edge'), np.ones(7) / 7, 'valid'); g = out['sole'][0]; g.v[:, 1] += np.maximum(np.interp(g.v[:, 2], z_, h_) + .0030 - .0285, 0); g.n = None
    c = q.mean(0); q[:, [0, 2]] = c[[0, 2]] + (q[:, [0, 2]] - c[[0, 2]]) * 1.030; out['sole'][1].n = None
    def on(x, z, h=0.0):
        """위에서 내려다본 (x, z)에서 신발 겉면에 닿는 점"""
        x, z = np.broadcast_arrays(A(x, float), A(z, float)); sh = x.shape; x, z = x.ravel(), z.ravel(); y = np.full(len(x), .19)
        for _ in range(60): y = y - np.maximum(B.sd(np.stack([x, y, z], 1)), -.004) * .75
        q = np.stack([x, y, z], 1); return (q + grad(B.sd, q) * np.broadcast_to(A(h, float), sh).reshape(-1, 1)).reshape(sh + (3,))
    for s in (-1, 1):
        k = [(s * .0050, .0980), (s * .0150, .0960), (s * .0250, .0800), (s * .0300, .0560), (s * .0290, .0300), (s * .0080, .0300), (s * .0070, .0560)]; T.append(panel(lambda a, b: on(a, b), rounded(k, .003, .004), th=.0030, off=-.0004, h=.007, flip=True))
    for i, z in enumerate((.0480, .0590, .0700, .0810)):
        x = np.linspace(-1, 1, 11) * (.0165 - .0008 * i); L.append(sweep(on(x, z + .0050 * x / .0165, .0040 + .0010 * (1 - (x / .0165) ** 2)), .0019, n=7)); L.append(sweep(on(x, z - .0050 * x / .0165, .0046 + .0010 * (1 - (x / .0165) ** 2)), .0019, n=7))
        for s in (-1, 1): q = on(s * .0172, z + .001, .0030); L.append(button(q, norm(q - A((0, .045, z))), .0026, .0014, 10, rim=False))
    c = on(0.0, .0440, .0060)
    for s in (-1, 1):
        q = spline([c, c + A((s * .012, .0035, .008)), c + A((s * .025, .0010, .012)), c + A((s * .028, -.0040, .004)), c + A((s * .014, -.0005, .001)), c], 26); q = np.maximum(q, 0) * 0 + q; y = on(q[:, 0], q[:, 2], .0030)[:, 1]; q[:, 1] = np.maximum(q[:, 1], y); L.append(sweep(q, .0018, n=7))
        q = spline([c, c + A((s * .010, .000, .012)), c + A((s * .018, -.010, .026)), c + A((s * .022, -.018, .036))], 16); q[1:] = on(q[1:, 0], q[1:, 2], .0026); L.append(sweep(q, .0018, n=7))
    L.append(sweep(np.stack([c + A((-.004, .001, 0)), c + A((.004, .001, 0))]), .0042, .0034, n=10)); out['tongue'] = T; out['lace'] = L; return {k: [B.world(m) for m in v] for k, v in out.items()}

# ───────────────────────── 조각 모으기 ─────────────────────────
def parts():
    P = face_parts(H, h=.0040); add = lambda n, m, mat, **o: P.append(Part(n, join(m) if isinstance(m, list) else m, mat, **o))
    # 숱 많은 눈썹: 가운데를 도톰하게
    b = [p for p in P if p.name == 'head'][0]; b.dens, b.mesh = 1.25, crown(b.mesh); b = [p for p in P if p.name == 'brow'][0].mesh; up = .0034 * np.sin(np.pi * b.attr['bv']) ** .7 * smooth(0, .12, b.attr['bu']) * smooth(1, .8, b.attr['bu']); b.v[:, 2] += up
    for x in b.morph.values(): x[:, 2] += up
    add('hbase', fringe(), 'hair', dens=1.10, lw=.8); add('must', moustache(), 'hair', dens=1.75, lw=.7)
    m = monocle(); add('mono', m['brass'], 'brassfine', lw=.55, dens=1.2); add('monoglint', m['spark'], 'glint', lw=0, dens=.6); add('chain', m['chain'], 'brassfine', lw=.3, dens=.5)
    m, bt = vest(); add('vest', m, 'vest', dens=.95); add('vbutton', bt, 'horn', lw=.4, dens=.7); m, bt2 = shirt(); add('shirt', m[:2], 'linen', lw=.4, dens=.8); add('collar', m[2:], 'linen', lw=.75, dens=.9); add('sbutton', bt2, 'linen', lw=.3, dens=.6); add('bowtie', bowtie(), 'redtie', lw=.8, dens=1.0)
    a = apron(); add('bib', a['bib'], 'canvas', lw=.9, dens=1.05); add('skirt', a['skirt'], 'canvas', dens=1.0); add('bpock', a['bpock'], 'canvas', lw=.5, dens=1.05); add('pock', a['pock'], 'canvas', lw=.6, dens=1.05); add('pencil', a['pencil'], 'pencil', lw=.5, dens=.7); add('handle', a['handle'], 'wood', lw=.6, dens=.7)
    add('wrench', a['wrench'], 'steel', lw=.6, dens=.8); add('emblem', a['emblem'], 'emblem', lw=.45, dens=1.15); add('bstud', a['stud'], 'buckle', lw=.3, dens=.6)
    h = harness(); add('strap', h['strap'], 'webbing', lw=.6, dens=.9); add('sbuckle', h['sbuckle'], 'buckle', lw=.5, dens=1.0); add('sash', h['sash'], 'sash', lw=.7, dens=.95); add('band', h['band'], 'webbing', lw=.6, dens=.8); add('bowb', h['bowb'], 'webbing', lw=.7, dens=.9)
    m, c = sleeve(); add('sleeve', m, 'linen', mirror=True, dens=.9); add('cuff', c, 'linen', mirror=True, dens=.95, lw=.9); add('hand', hand(), 'flesh', mirror=True, dens=.9, lw=.8)
    m, bt = trousers(); add('trouser', m, 'trous', dens=.72); add('tbutton', bt, 'horn', lw=.3, dens=.5); b = shoes(); add('boot', b['boot'], 'shoe', mirror=True, dens=.95, lw=.9); add('sole', b['sole'], 'sole', mirror=True, dens=.55, lw=.8); add('tongue', b['tongue'], 'shoe', mirror=True, dens=.9, lw=.4); add('lace', b['lace'], 'lace', mirror=True, dens=.55, lw=.35)
    return P
COLORS = dict(skin='#eec3a2', flesh='#eec3a2', hair='#85644c', brow='#6b4c38', lash='#17100c', ball='#f4f0ea', spark='#ffffff', glint='#ffffff', brassfine='#c99c52', buckle='#b88d50', vest='#6b4937', horn='#8f6a48', linen='#f0e6d6', redtie='#b8402f', canvas='#c7ab85', pencil='#a97c4c', wood='#87603f', steel='#8b8a88', emblem='#b08a52', webbing='#b08f62', sash='#7f583d', trous='#584738', shoe='#84563b', sole='#54443a', lace='#5a3a28')

# ───────────────────────── 칠 ─────────────────────────
import paint
CLS.update(hair=lambda h, s, v: (h > 12) & (h < 38) & (s > .26) & (s < .58) & (v > .20) & (v < .74), linen=lambda h, s, v: (h > 22) & (h < 52) & (s > .045) & (s < .27) & (v > .58), vest=lambda h, s, v: (h > 6) & (h < 26) & (s > .38) & (s < .66) & (v > .18) & (v < .50), canvas=lambda h, s, v: (h > 26) & (h < 43) & (s > .23) & (s < .43) & (v > .48) & (v < .88),
           trous=lambda h, s, v: (h > 6) & (h < 36) & (s > .26) & (s < .47) & (v > .19) & (v < .43), sash=lambda h, s, v: (h > 13) & (h < 32) & (s > .42) & (s < .66) & (v > .30) & (v < .64), web=lambda h, s, v: (h > 26) & (h < 42) & (s > .33) & (s < .58) & (v > .45) & (v < .86), shoe=lambda h, s, v: (h > 11) & (h < 30) & (s > .42) & (s < .70) & (v > .28) & (v < .72),
           emb=lambda h, s, v: (h > 27) & (h < 43) & (s > .36) & (s < .62) & (v > .50) & (v < .92))
def band(p, w):
    """꺾은선 p를 따라가는 너비 w의 띠 (여러 네모)"""
    p = A(p, float); out = []
    for a, b in zip(p[:-1], p[1:]): t = norm(b - a); n = A((-t[1], t[0])) * w; t = t * w * .6; out.append([a - t - n, b + t - n, b + t + n, a - t + n])
    return out
def sheets():
    f, l, t = (RD + 'shopkeeper_%s.png' % k for k in ('front', 'side', 'turn')); S = {'F': Sheet(f, 832.25, 2418.5, 1642, 0, box_=(300, 1370)), 'M': Sheet(f, 832.25, 2418.5, 1642, 0, flip=True, box_=(300, 1370)), 'L': Sheet(l, 905.25, 2374.6, 1598.5, 90, box_=(505, 1165)), 'R': Sheet(l, 905.25, 2374.6, 1598.5, -90, flip=True, box_=(505, 1165)), 'B': Sheet(t, 1647.5, 1438, 926.3, 180, box_=(1330, 1970))}
    for k in 'FMLR': S[k].a = np.stack([blur(S[k].a[..., i], 1) for i in range(3)], -1)       # 도면이 텍스처보다 촘촘해 그대로 뽑으면 가는 선이 점선이 된다
    # 모델에 이미 있는 테두리·바느질·무늬는 도면에서 옮기지 않는다
    two = lambda P: P + [[(-x, y) for x, y in q] for q in P]; cv = []
    cv += band([(-.14, .9935), (0, .9955), (.14, .9935)], .017) + two(band([(.131, .985), (.1365, .950), (.1445, .900), (.1570, .850), (.1700, .810), (.1790, .775)], .0165)) + two(band([(.1780, .745), (.1830, .660), (.1930, .550), (.1990, .470), (.2050, .410)], .0190)) + two(band([(0, .3790), (.100, .3900), (.150, .4030), (.215, .4230)], .0165))
    cv += two(band([(.0610, .6420), (.1000, .6420), (.1680, .6560)], .0085) + band([(.1690, .6560), (.1740, .5900), (.1735, .5400), (.1560, .5220), (.1100, .5170), (.0800, .5180), (.0670, .5300), (.0620, .6400)], .0125)) + band([(-.1125, .9280), (.120, .9280)], .008) + band([(-.1090, .930), (-.1090, .810), (-.098, .8050), (.1160, .8050)], .0105)
    cv += [[(.0680, .795), (.1220, .795), (.1220, .948), (.0680, .948)], [(math.cos(a) * .0720, .885 + math.sin(a) * .0720) for a in np.linspace(0, TAU, 40, endpoint=False)], [(-.112, .905), (-.088, .905), (-.088, .930), (-.112, .930)], [(.062, .640), (.172, .640), (.172, .702), (.062, .702)]] + two([[(.090, .935), (.137, .935), (.137, 1.010), (.090, 1.010)]])
    fh = [(.0665, 1.340), (.0665, 1.300), (.0695, 1.276), (.0735, 1.246), (.0740, 1.222), (.0715, 1.212), (.0760, 1.196), (.0900, 1.188), (.150, 1.188), (.150, 1.340)]; ms = [(-.002, 1.2010), (.024, 1.2020), (.040, 1.1960), (.052, 1.1890), (.060, 1.1890), (.0630, 1.1990), (.0760, 1.1970), (.0800, 1.1800), (.0720, 1.1640), (.055, 1.1555), (.036, 1.1545), (.018, 1.1590), (-.002, 1.1700)]; wing = [(.0170, 1.2170), (.0300, 1.2170), (.0300, 1.1930), (.0170, 1.1930)]
    S['F'].cover('skin', *two([fh, ms, wing])).cover('vest', *two([[(.088, .980), (.146, .980), (.146, 1.050), (.088, 1.050)]])).cover('shoe', *two([[(.122, .078), (.188, .078), (.188, .125), (.122, .125)]]))
    S['F'].cover('canvas', *cv).cover('web', *two([[(.088, .930), (.138, .930), (.138, 1.046), (.088, 1.046)]])).cover('linen', *two(band([(.292, .8920), (.265, .8890), (.240, .8820), (.210, .8700), (.172, .8490)], .0100))); S['M'].cover('skin', *two([fh, ms, wing]))
    for k, g in (('L', -1), ('R', -1)):
        # 옆 도면의 가슴 주머니와 치마 주머니는 정면 도면과 자리가 달라 뺀다
        h = (lambda z: -z) if k == 'L' else (lambda z: z); q = lambda P: [(h(z), y) for z, y in P]
        S[k].cover('canvas', q([(.240, .792), (.098, .792), (.098, .960), (.120, 1.010), (.240, 1.010)]), q([(.240, .500), (.066, .500), (.066, .712), (.240, .712)]), *[q(b) for b in band([(.0250, .735), (.0250, .400)], .0170) + band([(.020, .397), (.110, .3850), (.205, .4080)], .0150) + band([(.0700, .985), (.0860, .930), (.0850, .860), (.0600, .810), (.0100, .775)], .0165)])
        S[k].cover('hair', *[q([(z + math.cos(t) * .0052, y + math.sin(t) * .0046) for t in np.linspace(0, TAU, 12, endpoint=False)]) for z, y in ((.0385, 1.2790), (.0350, 1.2520), (.0360, 1.2325), (.0400, 1.2560), (.0395, 1.2360), (.0180, 1.2170))])
        S[k].cover('skin', q([(.058, 1.295), (.054, 1.270), (.049, 1.246), (.0455, 1.222), (.0560, 1.214), (.0500, 1.202), (.036, 1.192), (.018, 1.196), (.0115, 1.215), (.0100, 1.236), (-.002, 1.2540), (-.014, 1.2500), (-.0265, 1.230), (-.0250, 1.205), (-.0125, 1.185), (-.020, 1.163), (-.060, 1.155), (-.130, 1.165), (-.130, 1.345), (-.060, 1.350), (-.020, 1.337), (.020, 1.329), (.046, 1.314)])).cover('vest', q([(.125, .935), (.044, .935), (.044, 1.050), (.125, 1.050)])).cover('shoe', q([(.078, .062), (.022, .062), (.022, .115), (.078, .115)]))
        S[k].cover('web', q([(.120, .935), (.050, .935), (.050, 1.045), (.120, 1.045)])).cover('linen', *[q(b) for b in band([(.014, .8560), (-.020, .8700), (-.055, .8740), (-.090, .8680), (-.130, .8500)], .0100)])
    S['B'].cover('vest', [(-.102, .786), (.102, .786), (.102, .834), (-.102, .834)]).cover('linen', *two(band([(.292, .8830), (.263, .8735), (.225, .8600), (.180, .8380)], .0110))).cover('trous', *two([[(.096, .616), (.124, .616), (.124, .644), (.096, .644)]])); return S
FACE_BOX = (-.0580, 1.1180, .0580, 1.1900)

class Keeper(FolkPainter):
    H = H; SKIN = '#f0c29e'; FLUSH = '#ea9f82'; SHADE = '#cb8f74'; BLUSH = .16; CREASE = .62; BROWC = '#7a5a44'; LASHC = '#17100c'
    IRIS = dict(rim='#1c1512', dark='#574c48', mid='#7e736e', light='#a59a94', glint='#c6bcb6', shade='#332b28'); HAIR = dict(base='#84644a', lo='#573d2f', hi='#b8977a', hk=1.0, crev=.6); EARV = ()
    PAL = {**Painter.PAL, 'linen': '#f3e8d6', 'vest': '#6c4936', 'canvas': '#c9ab86', 'trous': '#584637', 'sash': '#855940', 'web': '#a98359', 'red': '#b8432f', 'skin': '#f0c29e'}; KEEP = {**Painter.KEEP, 'linen': .55, 'vest': .70, 'canvas': .66, 'trous': .78, 'sash': .70, 'web': .65, 'shoe': .72, 'emb': .60, 'skin': .55, 'hair': .85}
    PAL0 = {**Painter.PAL0, 'linen': hexc('#f4ead9'), 'vest': hexc('#6e4b37'), 'canvas': hexc('#caad88'), 'trous': hexc('#594739'), 'sash': hexc('#87593f'), 'web': hexc('#a98359'), 'shoe': hexc('#84543a'), 'emb': hexc('#c39a64'), 'skin': hexc('#f0c29e'), 'red': hexc('#b44638')}
    def v(s, k): return [x for x in k if x in s.sheets]
    def wear(s, c, k=.35, w=.0022, tint=(1.35, 1.30, 1.22)): return super().wear(c, k * {'linen': .25, 'canvas': .40}.get(s.p.mat, 1), w, tint)
    def skinx(s, c, x, y, z):
        """도면의 주름·콧방울·볼을 얼굴에 옮긴다. 외알 안경이 가린 왼쪽 눈가는 오른쪽을 뒤집어 쓴다"""
        P, N = s.P, s.N; b = hexc(s.SKIN); X, Y, Z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; lx, ly, la, lb = s.H.loop
        rf, wf = project(P, N, [s.sheets['F']], 'skin', .20, .55, 9, 1, .02); rm, wm = project(P, N, [s.sheets['M']], 'skin', .20, .55, 9, 1, .02)
        m = (P[:, 0] > 0) & ((np.hypot(X - .0415, Y - 1.2360) < .0370) | ((X > .058) & (Y < 1.252) & (Y > 1.08))); r = np.where(m[:, None], rm, rf); w = np.where(m, wm, wf) * lerp(1.0, smooth(.44, .66, N[:, 2]), smooth(1.150, 1.140, Y))
        eye = smooth(1.10, 1.26, np.hypot((X - lx) / la, (Y - ly) / lb)); lip = 1 - smooth(.052, .044, X) * smooth(1.1385, 1.1440, Y) * smooth(1.2000, 1.1940, Y) * (Z > .05); brow = 1 - smooth(.0745, .0700, X) * smooth(1.2560, 1.2590, Y) * smooth(1.2850, 1.2810, Y) * smooth(.010, .014, X)
        c = mixc(c, flat(r, b, .60), w * smooth(.045, .062, Z) * eye * lip * brow)
        r, w = project(P, N, [s.sheets['L'], s.sheets['R']], 'skin', .20, .55, 9, 1, .02); c = mixc(c, flat(r, b, .60), w * smooth(.062, .045, Z) * smooth(1.090, 1.100, Y))
        # 눈 밑의 처진 살: 도면의 가는 활 모양 선
        q = np.stack([X, Y], 1); B_ = A([(.0555, 1.2238), (.0500, 1.2196), (.0440, 1.2178), (.0380, 1.2182), (.0320, 1.2206), (.0268, 1.2246), (.0232, 1.2290)]); k = (Z > .06) & (Y > 1.210) & (Y < 1.236) & (X > .018) & (X < .062); d = np.full(len(X), 9.0); d[k] = seg_dist(q[k], spline(B_, 24)[:, :2], False); w = .00065 * smooth(.0600, .0500, X) * smooth(.0205, .0300, X); c = mixc(c, hexc('#7a4a38'), line(d, w + 1e-5) * (w > .0001) * .85); c = mixc(c, hexc(s.SHADE), smooth(.0050, .0, d) * smooth(1.2180, 1.2240, Y + .0040 * smooth(.0060, .0160, np.abs(X - .0410))) * .22)
        k = (X > .013) & (X < .032) & (Y > 1.192) & (Y < 1.217) & (Z > .10)
        if s.p.name == 'head' and k.any(): e = s.H.seams(P[k].astype(float)).astype(F4); g = np.zeros(len(P), F4); g[k] = line(e - .0002, .00085 * smooth(1.2150, 1.2060, Y[k])) * smooth(1.2150, 1.2125, Y[k]) * smooth(1.1945, 1.1975, Y[k]) * smooth(.0140, .0175, X[k]); c = mixc(c, INK, g * .9)
        return c
    def m_skin(s):
        # 옷깃에 가려 까맣게 구워진 목은 고개를 돌리면 드러나므로 그늘을 옅게 한다
        if s.p.name == 'head': s.AO = np.maximum(s.AO, .34 * smooth(1.135, 1.118, s.P[:, 1] - .35 * np.minimum(s.P[:, 2], 0)))
        super().m_skin()
        if s.p.name != 'head': return
        # 두 겹 턱 아래의 목: 도면처럼 고르게 그늘진 살갗과 가로 주름
        y, x = s.px(); Y = s.P[:, 1]; k = smooth(1.1190, 1.1120, Y - .10 * smooth(.05, -.05, s.P[:, 2]) * .30); c = mixc(s.tone(hexc(s.SKIN), .02, 9), hexc(s.SHADE), .62 + .25 * smooth(.60, .20, s.AO)); a = np.arctan2(s.P[:, 0], s.P[:, 2] + .01)
        for y0, w in ((1.1050, .50), (1.0900, .42)): c = mixc(c, hexc('#6b3d2e'), line(Y - y0 - .010 * a * a, .00055 * smooth(w, w * .5, np.abs(a))) * .75)
        s.rgb[y, x] = mixc(s.rgb[y, x], c, k)
    def m_hair(s):
        must = s.p.name == 'must'; s.PAL = {**s.PAL, 'hair': s.HAIR['base']}; Y = s.P[:, 1]; b = hexc(s.HAIR['base'])
        if s.p.name == 'hbase':
            s.AO = 1 - (1 - s.AO) * .62; c = s.tone(b, .05, 14); c = c * (1 + (n2((s.P[:, 0] + s.P[:, 2]) * 30, Y * 420, 71) - .5) * .10)[:, None]; c = mixc(c, hexc(s.HAIR['lo']), smooth(.60, .15, s.AO) * .55); s.end(c, 0.0, hat=.35)
        else: s.hairp(lo=s.HAIR['lo'], hi=s.HAIR['hi'], hk=s.HAIR['hk'], crev=s.HAIR['crev'], cen=(0, 1.150, .050) if must else (0, 1.236, .012), halo=((.31, .07, .9),) if must else ((.44, .15, .6),))
        y, x = s.px(); c = s.rgb[y, x]
        if must: s.rgb[y, x] = mixc(c, hexc('#543829'), smooth(.020, .005, np.abs(s.P[:, 0])) * smooth(1.176, 1.190, Y) * .65); return
        # 도면의 결과 윤기: 마주 보는 도면 하나를 골라 옮긴다
        c = mixc(c, hexc('#5c4435'), smooth(1.236, 1.204, Y) * .70); N = s.N; nl, nb, nf = np.abs(N[:, 0]) + 1e-4, np.maximum(-N[:, 2], 0), np.maximum(N[:, 2], 0); kb, kf = smooth(.43, .55, nb / (nb + nl)), smooth(.52, .62, nf / (nf + nl)); C, W = np.zeros_like(c), np.zeros(len(c), F4)
        for v, g in (('LR', (1 - kb) * (1 - kf)), ('B', kb), ('F', kf)): r, w = project(s.P, N, [s.sheets[q] for q in v], 'hair', .20, .48, 5, 3, .040); w = w * g; C += r * w[:, None]; W += w
        r = flat(C / np.maximum(W, 1e-4)[:, None], b, s.KEEP['hair']); s.FILL = .75; c = s.spread(c, r, clamp(W), b); s.FILL = 0; c = mixc(c, clamp(r), clamp(W) * .92)
        c = c * (1 - .22 * smooth(-.25, -.85, N[:, 1]))[:, None]; c = mixc(c, INK, smooth(.24, .08, s.AO) * .55)
        if s.p.name == 'hbase': c = mixc(c, INK, smooth(.0015, .0007, s.ed) * .75)
        s.rgb[y, x] = clamp(c)
    def m_flesh(s):
        """걷어 올린 팔과 맨손: 도면의 털과 그늘, 손톱"""
        s.part(.70)
        b = hexc(s.SKIN); c = s.tone(b, .02, 9); c = mixc(c, hexc(s.SHADE), smooth(.70, .25, s.AO) * .7); c = mixc(c, hexc('#b9735a'), smooth(-30, -120, s.cv) * .6); c = mixc(c, INK, smooth(-130, -240, s.cv) * .6)
        d = s.a('ad'); r, w = project(s.P, s.N, [s.sheets[k] for k in 'FLB'], 'skin', .25, .65, 9, 2, .02); c = mixc(c, flat(r, b, .60), w * smooth(.405, .375, d) * smooth(.257, .270, d))
        q = np.stack([s.a('hx'), s.a('hy'), s.a('hz')], 1)
        for k, (J_, r0) in JT.items():
            J_ = A(J_); ax = norm(J_[3] - J_[2]); L = np.linalg.norm(J_[3] - J_[2]); o = norm(A((.55, 0, .83)) if k == 'thumb' else A((1.0, 0, 0))); u = norm(np.cross(ax, o)); o = np.cross(u, ax); e = q - J_[2]; t = (e @ ax - L * .45) / (r0 * 1.25); l = (e @ u) / (r0 * .66); f = np.maximum(np.abs(l), np.abs(t - .5) * 2) ; f = np.where(np.minimum(np.abs(l), np.abs(t - .5) * 2) > .55, np.hypot(np.maximum(np.abs(l) - .55, 0), np.maximum(np.abs(t - .5) * 2 - .55, 0)) / .45 * .45 + .55, f); on = (e @ o > r0 * .35) & (np.abs(e @ u) < r0 * 1.1)
            c = mixc(c, hexc('#f7d6bf'), on * smooth(1.0, .92, f) * .85); c = mixc(c, INK, on * line(f - 1.0, .085) * .80)
            for i in (1, 2): g = np.exp(-((q - J_[i]) @ norm(J_[i + 1] - J_[i]) / .0011) ** 2) * (np.linalg.norm(q - J_[i], axis=1) < r0 * 1.25) * ((q - J_[i])[:, 0] > r0 * .45) * smooth(r0 * .85, r0 * .55, np.abs((q - J_[i]) @ u)); c = mixc(c, hexc('#8f5743'), g * .55 * (k != 'thumb' or i == 2))
        s.end(c, 0.0, hat=.3)
    def part(s, k=.62):
        """팔과 옆구리가 맞닿아 생긴 그늘은 팔을 벌리면 사라지므로 옅게 굽는다"""
        q = s.N @ F.AO.astype(F4) * (1 if s.p.mirror else np.sign(s.P[:, 0])); s.AO = 1 - (1 - s.AO) * (1 - k * (smooth(.05, .60, -q) if s.p.mirror else smooth(.45, .80, q) * smooth(.735, .775, s.P[:, 1]) * smooth(1.06, 1.02, s.P[:, 1])))
    def m_glint(s): s.end(np.ones((len(s.P), 3), F4), 0.0, occ=np.ones(len(s.P), F4), hat=0.0, glow=.20)
    def m_linen(s):
        if s.p.mirror: s.part(.70)
        if s.p.name in ('collar', 'shirt'): s.AO = np.maximum(s.AO, .46 * smooth(1.055, 1.075, s.P[:, 1]))      # 목에 가린 옷깃 안쪽도 같다
        if s.p.name in ('sleeve', 'cuff'): s.cv = np.maximum(s.cv, -20); s.FILL = .85
        s.cloth('linen', s.v('FLRB') if s.p.name in ('sleeve', 'cuff') else (), 0 if s.p.name in ('sleeve', 'sbutton', 'cuff') else .0055, inner='#c3b2a0', stitchk=.35, close=6, cut=4); s.FILL = 0
    def m_vest(s): s.part(.60); s.cloth('vest', s.v('FLRB'), .0070, inner='#40291f', stitchk=.55, close=6, cut=4)
    def m_canvas(s): s.cloth('canvas', s.v('F' if s.p.name in ('bpock', 'pock') else 'FLR'), 0, inner='#9c8062', close=6, cut=4); s.dash({'bib': .0110, 'skirt': .0110, 'pock': .0085, 'bpock': .0070}[s.p.name])
    def dash(s, d, per=.0138, duty=.68, w=.00092, k=.84):
        """가장자리를 따라가는 끊긴 바느질 땀. 판은 펼친 외곽선에서, 치마는 격자에서 길이를 잰다"""
        n = s.p.name; i = np.nonzero((np.abs(s.ed - d) < w * 3) & (s.bk < .5))[0]; e = s.ed[i]
        if n == 'skirt': u, v = s.a('gu')[i], s.a('gv')[i]; hem = np.abs(v - e) < .0012; t = np.where(hem, u, v); on = hem | (v > .010); on &= v < .345
        else:
            q = np.stack([s.a('pa')[i], s.a('pb')[i]], 1); pid = s.a('pid')[i] if n == 'bpock' else np.zeros(len(i)); t = np.zeros(len(i)); on = np.ones(len(i), bool)
            for j, L in enumerate(SEAM[n]):
                m = np.nonzero(np.abs(pid - j) < .5)[0]; L = A(L, float); B_ = np.roll(L, -1, 0) - L; l = np.linalg.norm(B_, axis=1); S0 = np.r_[0, np.cumsum(l)[:-1]]
                for a in range(0, len(m), 20000): g = m[a:a + 20000]; r = q[g][:, None] - L[None]; h = clamp((r * B_[None]).sum(2) / np.maximum(l * l, 1e-12)[None]); D = np.linalg.norm(r - h[..., None] * B_[None], axis=2); b = D.argmin(1); z = np.arange(len(g)); t[g] = (S0[b] + h[z, b] * l[b]) * (per * round(l.sum() / per) / l.sum())
        f = np.abs((t / per) % 1 - .5) * 2; g = line(e - d, w) * smooth(duty + .07, duty - .07, f) * on; y, x = s.px(); y, x = y[i], x[i]; s.rgb[y, x] = mixc(s.rgb[y, x], INK, g * k)
    def m_redtie(s): s.cloth('red', s.v('FLR'), 0, tone=.03, close=5, cut=5)
    def m_trous(s): s.cloth('trous', s.v('FLRB'), 0, close=6, cut=4)
    def m_sash(s): s.cloth('sash', s.v('FLR'), 0, close=6, cut=5)
    def m_webbing(s): s.cloth('web', s.v('FLRB') if s.p.name == 'strap' else (), .0032 if s.p.name == 'strap' else 0, close=5, cut=4, stitchk=.45)
    def m_shoe(s): s.hide((), 0 if s.p.name == 'boot' else .0040, col='#85553a', scr=.4); s.over('shoe', 'FLRB', '#85553a')
    def m_sole(s): c = s.tone(hexc('#5b483c'), .07, 24); c = c * (1 + .10 * smooth(.2, .9, s.N[:, 1]))[:, None]; c = c * (1 - .30 * smooth(.62, .22, s.AO))[:, None]; s.end(c, 0.0, hat=.6)
    def m_lace(s): c = s.tone(hexc('#8a5f3e'), .05, 40); c = c * (1 - .35 * smooth(.75, .30, s.AO))[:, None]; s.end(c, 0.0, hat=.3)
    def m_horn(s): s.end(s.tone(hexc('#8a6244'), .06, 40), 0.0, hat=.3)
    def m_wood(s): s.hide((), 0, col='#82553a', scr=.6); s.over('sash', 'F', '#82553a')
    def m_pencil(s): s.hide((), 0, col='#b98a57', scr=.5)
    def m_steel(s): s.metal((), col='#8c8d90', scr=.6)
    def m_emblem(s): c = s.tone(hexc('#b78b5a'), .05, 26); c = c * (1 - .26 * smooth(.72, .30, s.AO))[:, None]; s.end(c, 0.0, hat=.6); s.over('emb', 'F', '#b78b5a'); y, x = s.px(); s.rgb[y, x] = mixc(s.rgb[y, x], INK, smooth(.0015, .0007, s.ed) * .78 * ('ed' in s.p.mesh.attr))
    def m_buckle(s): s.metal((), col='#b0854f', scr=.3, patina=.5)
    def over(s, cls, views, col):
        """이미 칠한 위에 도면의 결을 옅게 얹는다"""
        y, x = s.px(); c, w = s.art(s.rgb[y, x], cls, hexc(col), s.v(views), .30, .75, k=.85, close=6, cut=4); s.rgb[y, x] = clamp(c)

def faces():
    from face import Faces
    q = [(0, 123), (60, 123), (90, 126), (97, 140), (103, 153), (124, 158), (127, 188), (100, 210), (60, 232), (0, 241)]
    return Faces(RD + 'shopkeeper_expr.png', [(x, y) for y in (354.2, 1090.7) for x in (345.8, 1011.0, 1675.1, 2340.7)], 2235, 2208, (0.0, 1.2395), q + [(-x, y) for x, y in q[::-1][1:-1]], FACE_BOX, cell=(512, 340))
