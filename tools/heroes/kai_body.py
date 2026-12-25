"""카이의 몸: 코트·셔츠·벨트·바지·부츠·장갑·견갑·스카프. 정면·측면·뒷면 설정화에서 잰 치수"""
from kit import *

SH = A((0.165, 1.165, -0.030))        # 왼어깨 관절
ARM = 0.300                            # 팔이 수직에서 벌어진 각 (17.2도)
AD = A((math.sin(ARM), -math.cos(ARM), 0.0))   # 왼팔 방향
AO = A((math.cos(ARM), math.sin(ARM), 0.0))    # 왼팔 바깥쪽
UP, FO = 0.210, 0.1995                 # 위팔, 아래팔 길이
def arm(d, o=0.0, z=0.0):
    """왼팔 좌표: 어깨에서 내려간 거리 d, 바깥 o, 앞 z"""
    return SH + AD * np.expand_dims(A(d, float), -1) + AO * np.expand_dims(A(o, float), -1) + A((0, 0, 1.0)) * np.expand_dims(A(z, float), -1)

COAT = Loft([(0.830, 0.139, 0.118, -0.097), (0.860, 0.142, 0.122, -0.100), (0.885, 0.148, 0.127, -0.103), (0.915, 0.157, 0.131, -0.107), (0.940, 0.153, 0.131, -0.109), (0.970, 0.149, 0.129, -0.110),
             (1.000, 0.151, 0.127, -0.111), (1.050, 0.157, 0.122, -0.113), (1.100, 0.167, 0.114, -0.113), (1.140, 0.178, 0.103, -0.109), (1.170, 0.186, 0.089, -0.101), (1.190, 0.189, 0.075, -0.092),
             (1.205, 0.186, 0.062, -0.083), (1.218, 0.172, 0.051, -0.074), (1.230, 0.146, 0.043, -0.067), (1.240, 0.116, 0.039, -0.061), (1.252, 0.086, 0.036, -0.055)], 2.35)
SKIRT = Loft([(0.845, 0.140, 0.120, -0.098), (0.800, 0.161, 0.129, -0.107), (0.750, 0.181, 0.137, -0.118), (0.700, 0.199, 0.143, -0.130), (0.650, 0.214, 0.148, -0.143), (0.600, 0.227, 0.151, -0.155),
              (0.550, 0.2365, 0.154, -0.164), (0.500, 0.2440, 0.156, -0.172), (0.440, 0.2500, 0.158, -0.179)], 2.3)
SHIRT = Loft([(0.730, 0.150, 0.118, -0.09), (0.800, 0.139, 0.124, -0.09), (0.835, 0.128, 0.122, -0.09), (0.862, 0.128, 0.127, -0.09), (0.900, 0.141, 0.143, -0.09), (0.940, 0.141, 0.143, -0.09), (1.000, 0.141, 0.139, -0.09), (1.060, 0.144, 0.131, -0.09),
              (1.110, 0.148, 0.119, -0.09), (1.150, 0.150, 0.104, -0.085), (1.180, 0.150, 0.088, -0.08), (1.205, 0.140, 0.070, -0.07), (1.230, 0.110, 0.054, -0.055), (1.250, 0.080, 0.044, -0.045)], 2.2)
OPEN = [(0.830, 0.071), (0.900, 0.066), (1.000, 0.061), (1.100, 0.061), (1.200, 0.058), (1.235, 0.050), (1.252, 0.045)]
SOPEN = [(0.440, 0.132), (0.500, 0.125), (0.550, 0.118), (0.600, 0.111), (0.650, 0.105), (0.700, 0.099), (0.750, 0.092), (0.800, 0.084), (0.850, 0.074)]

def coat():
    """윗도리와 자락"""
    out = {}
    def bump(th, y):
        # 허리 위로 부푼 천과 겨드랑이 주름
        a = np.abs(((th + np.pi) % (2 * np.pi)) - np.pi)
        d = 0.0025 * np.sin(a * 7 + y * 40) * smooth(0.99, 0.90, y) * smooth(0.4, 0.8, a)
        d += 0.0020 * np.sin(a * 5 - y * 60 + 1.0) * smooth(0.86, 0.93, y) * smooth(1.05, 0.96, y)
        return d
    C = Loft(COAT.R, disp=bump)
    ny, nu = 46, 92
    y = np.r_[np.linspace(0.832, 1.15, 28), np.linspace(1.15, 1.252, 19)[1:]]
    t0 = C.theta(curve1(OPEN, y), y)
    u = np.linspace(0, 1, nu)
    TH = t0[:, None] + (2 * np.pi - 2 * t0[:, None]) * u[None]
    P = C(TH, np.broadcast_to(y[:, None], TH.shape))
    m = shell(P, 0.007)
    m.attr['th'] = np.zeros(len(m.v))
    out['coat'] = [m]
    # 자락: 좌우 두 장. 뒤는 트임
    def fold(th, y):
        a = np.abs(((th + np.pi) % (2 * np.pi)) - np.pi)
        v = clamp((0.845 - y) / 0.38)
        s = np.sign(np.sin(th))
        d = (0.0105 * np.sin(a * 6.0 + 0.7 + s * 0.35) + 0.0050 * np.sin(a * 11.0 + 2.0 * s)) * v ** 1.4
        return d * smooth(0.45, 1.05, a) * smooth(np.pi + 0.02, np.pi - 0.35, a)
    S = Loft(SKIRT.R, disp=fold)
    v = np.linspace(0, 1, 34)
    for s in (1, -1):
        u = np.linspace(0, 1, 46)
        hem = lambda a: 0.458 + 0.026 * np.sin(clamp((a - 0.5) / 1.5) * np.pi) + 0.012 * smooth(1.8, 3.1, a)
        TH = np.zeros((len(v), len(u))); Y = np.zeros_like(TH)
        for it in range(3):
            yy = 0.850 + (hem(TH if it else np.broadcast_to(u[None] * np.pi, TH.shape)) - 0.850) * v[:, None]
            a0 = S.theta(curve1(SOPEN, yy), yy)[:, :1]
            slit = 0.026 * smooth(0.655, 0.46, yy[:, -1:]) ** 1.0
            w = S.at(yy[:, -1:])[0]
            a1 = np.pi - np.arcsin(clamp(slit / w) ** (2.3 / 2))
            TH = a0 + (a1 - a0) * u[None]; Y = yy
        P = S(TH * s, Y)
        g = shell(P if s < 0 else P[:, ::-1], 0.0065)   # 겉면이 바깥을 보게
        g.attr['half'] = np.full(len(g.v), s)
        out['coat'].append(g)
    # 깃(라펠): 정면 도면의 외곽선
    lap = []
    for s in (-1, 1):
        k = lambda p: [(s * abs(x), yy) for x, yy in p]
        L = k([(0.0600, 0.955), (0.0670, 0.985), (0.0800, 1.017), (0.0980, 1.058), (0.1160, 1.094), (0.1430, 1.134), (0.1160, 1.1505), (0.0880, 1.1660), (0.0750, 1.1880), (0.0550, 1.2060), (0.0560, 1.100), (0.0585, 1.010)])
        poly = outline(L, 0.006)
        lift = lambda a, b, s=s: 0.0015 + 0.0085 * smooth(0.062, 0.135, np.abs(a)) * smooth(0.98, 1.06, b)
        lap.append(panel(lambda a, b: COAT.front(a, b), poly, th=0.0060, off=0.0010, h=0.009, lift=lift))
        # 윗깃: 목 옆에서 어깨로 떨어지는 뾰족한 깃
        K = k([(0.0720, 1.2020), (0.0880, 1.1670), (0.0990, 1.1795), (0.1250, 1.1810), (0.1585, 1.1735), (0.1420, 1.2020), (0.1200, 1.2300), (0.1040, 1.2430), (0.0850, 1.2440)])
        poly = outline(K, 0.006)
        lift = lambda a, b: 0.0035 + 0.0085 * smooth(1.225, 1.180, b)
        lap.append(panel(lambda a, b: COAT.front(a, b), poly, th=0.0062, off=0.0025, h=0.009, lift=lift))
    out['lapel'] = lap
    # 목 뒤를 두르는 깃
    a = np.linspace(-2.35, 2.35, 60)
    K = [(0.0, .062, .068, 1.234, 1.234), (0.35, .066, .076, 1.276, 1.268), (0.50, .0690, .080, 1.282, 1.272), (0.65, .0740, .090, 1.276, 1.264), (1.0, .0850, .113, 1.240, 1.236)]
    rows = []
    for t in np.linspace(0, 1, 14):
        k = curve1(K, np.array([t]))[0]
        c, q = np.cos(a), np.sin(a)
        sd = smooth(0.35, 1.35, np.abs(a)); fr = smooth(1.45, 2.35, np.abs(a))
        r = lerp(k[0], k[1], sd); y = lerp(k[2], k[3], sd) - 0.024 * fr * smooth(0.0, 0.5, t)
        rows.append(np.stack([q * r, y, -0.008 - c * r * lerp(1.0, 0.80, fr)], 1))
    out['collar'] = [shell(np.stack(rows)[:, ::-1], 0.005)]
    # 단추: 한쪽에만 다섯, 뒤 허리띠에 둘, 어깨에 하나씩
    bt = []
    for x, yy, S_ in ((-0.1095, 1.1220, None), (-0.0895, 0.9825, COAT), (-0.0950, 0.9130, COAT), (-0.1070, 0.7930, SKIRT), (-0.1235, 0.7160, SKIRT)):
        if S_ is None:
            p = COAT.front(x, yy, 0.0125); th = COAT.theta(x, yy); n = COAT.normal(th, yy)
        else:
            th = S_.theta(x, yy); p = S_(th, yy, 0.0005); n = S_.normal(th, yy)
        bt.append(button(p, n, 0.0095, 0.0075))
    # 뒤 허리띠
    k = [(-0.062, 0.908), (0.062, 0.908), (0.080, 0.925), (0.062, 0.942), (-0.062, 0.942), (-0.080, 0.925)]
    out['coat'].append(panel(lambda a, b: COAT.back(a, b), rounded(k, 0.006), th=0.005, off=0.001, h=0.009, flip=True))
    for x in (-0.062, 0.062):
        th = np.pi - COAT.theta(x, 0.925); bt.append(button(COAT(th, 0.925, 0.006), COAT.normal(th, 0.925), 0.0075, 0.0055))
    # 어깨 견장
    for s in (-1, 1):
        p = [COAT(np.pi / 2 * s + 0.0 * s, yv, 0.004) for yv in np.linspace(1.236, 1.196, 9)]
        p = A([[s * x, yv, -0.030] for x, yv in ((0.112, 1.2490), (0.128, 1.2425), (0.144, 1.2350), (0.160, 1.2265), (0.174, 1.2165), (0.184, 1.2060))])
        nr = norm(A([[s * 0.42, 1.0, 0.0]] * 6))
        out['coat'].append(strap(spline(p, 16), nr[0], 0.0150, 0.0055, e=5))
        bt.append(button(A((s * 0.1240, 1.2495, -0.030)), (s * 0.42, 1.0, 0), 0.0076, 0.0058))
    out['button'] = bt
    # 단춧구멍은 색칠에서 긋는다. 주머니 덮개
    for s in (-1, 1):
        k = [(1.02, 0.742), (1.62, 0.712), (1.60, 0.690), (1.00, 0.720)]
        fn = lambda a, b, s=s: SKIRT(a * s, b)
        out['coat'].append(panel(fn, outline(k, 0.008), th=0.0045, off=0.003, h=0.012, r=0.004, flip=s < 0))
    return out

def under_coat(P, gap=0.0095):
    """셔츠가 앞섶 밖에서는 코트보다 안쪽에 있게 누른다"""
    x, y = P[..., 0], P[..., 1]
    e = curve1(OPEN, clamp(y, 0.83, 1.25))
    w = COAT.at(clamp(y, 0.831, 1.251))[0]
    zc = COAT.raw(COAT.theta(np.sign(x + 1e-9) * np.minimum(np.abs(x), w * 0.98), y), y)[..., 2] - gap
    P = P.copy(); P[..., 2] -= np.maximum(P[..., 2] - zc, 0) * smooth(e - 0.024, e - 0.002, np.abs(x))
    return P

def shirt():
    out = {}
    def puff(th, y):
        d = 0.0045 * np.sin(th * 9 + y * 28) * smooth(0.97, 0.89, y) * smooth(0.845, 0.875, y)
        d += 0.0022 * np.sin(th * 5 - y * 55) * smooth(0.90, 0.96, y) * smooth(1.10, 1.0, y)
        return d
    S = Loft(SHIRT.R, disp=puff)
    y = np.linspace(0.850, 1.235, 40)
    a = np.linspace(-1.05, 1.05, 48)
    P = S(np.broadcast_to(a[None], (40, 48)), np.broadcast_to(y[:, None], (40, 48)))
    # V자 앞섶: 안이 드러나도록 뚫는다
    V = lambda yy: 0.047 * clamp((yy - 1.043) / 0.135) ** 0.9
    parts = []
    for s in (-1, 1):
        yy = np.linspace(0.850, 1.225, 40)
        x0 = V(yy) + 0.0004
        t0 = S.theta(x0, yy)
        u = np.linspace(0, 1, 30)
        TH = t0[:, None] + (1.10 - t0[:, None]) * u[None]
        P = under_coat(S(TH * s, np.broadcast_to(yy[:, None], TH.shape), 0.0008 if s < 0 else 0.0))
        parts.append(shell(P if s > 0 else P[:, ::-1], 0.0045))
        # 셔츠 깃
        k = [(0.0465, 1.1980), (0.0440, 1.1640), (0.0470, 1.1480), (0.0610, 1.1230), (0.0700, 1.1500), (0.0720, 1.1900)]
        poly = outline([(s * x, q) for x, q in k], 0.005)
        parts.append(panel(lambda a, b: under_coat(SHIRT.front(a, b), 0.0125), poly, th=0.0045, off=0.003, h=0.008, lift=lambda a, b: 0.004 * smooth(1.19, 1.13, b)))
        # 벨트 아래로 빠져나온 자락
        k = [(0.0010, 0.862), (0.0760, 0.862), (0.0815, 0.7700), (0.0800, 0.7610), (0.0260, 0.7400), (0.0225, 0.7430), (0.0040, 0.8000)]
        poly = outline([(s * x, q) for x, q in k], 0.006)
        parts.append(panel(lambda a, b: SHIRT.front(a, b), poly, th=0.0045, off=0.0015 if s > 0 else 0.003, h=0.010, lift=lambda a, b: 0.004 * np.sin(np.abs(a) * 90) * smooth(0.83, 0.75, b) + 0.004 * smooth(0.83, 0.74, b)))
    out['shirt'] = parts
    # 단추
    bt = []
    for x, yy in ((0.0020, 1.0110), (0.0050, 0.9490), (0.0000, 0.8930)):
        th = S.theta(x, yy); bt.append(button(S(th, yy, 0.0005), S.normal(th, yy), 0.0060, 0.0030, 14))
    th = S.theta(-0.0290, 1.0660); bt.append(button(S(th, 1.0660, 0.0010), S.normal(th, 1.066), 0.0055, 0.0028, 14))
    out['sbutton'] = bt
    # 앞섶 안쪽 가슴
    y = np.linspace(1.02, 1.235, 18); a = np.linspace(-0.40, 0.40, 22)
    P = under_coat(SHIRT(np.broadcast_to(a[None], (18, 22)), np.broadcast_to(y[:, None], (18, 22)), -0.007))
    out['chest'] = [grid(P)]
    return out

HEART = A((0.0010, 1.1080, 0.1235))
HEART_Z = norm(A((0.0, 0.17, 1.0)))
def heart():
    """가슴의 기계 심장: 회중시계처럼 생긴 장치"""
    B = basis(HEART_Z)
    M = np.stack([B[:, 0], B[:, 2], -B[:, 1]], 1)
    body = lathe([(0.0300, -0.010), (0.0345, -0.006), (0.0360, 0.000), (0.0360, 0.0055), (0.0345, 0.0085), (0.0320, 0.0095), (0.0300, 0.0085), (0.0290, 0.0062)], 48).xf(M, HEART)
    dial = lathe([(0.0292, 0.0060), (0.0200, 0.0062), (0.0100, 0.0063), (0.0, 0.0063)], 48).xf(M, HEART)
    d2 = weld(dial)
    X, Y, Z = B[:, 0], B[:, 1], B[:, 2]
    ex = []
    P = lambda x, y, z=0.0: HEART + X * x + Y * y + Z * z
    # 용두와 옆 마개
    for a, r, L in ((0.0, 0.0062, 0.011), (0.78, 0.0050, 0.009), (-0.78, 0.0050, 0.009)):
        d = X * math.sin(a) + Y * math.cos(a)
        q = [P(0, 0) + d * t for t in (0.0340, 0.0350 + L * 0.35, 0.0350 + L * 0.36, 0.0350 + L)]
        ex.append(sweep(np.stack(q), [r * 0.55, r * 0.55, r, r * 0.95], n=14, up=Z, cap=(False, 0.4)))
    # 바늘과 작은 톱니
    ex.append(sweep(np.stack([P(-0.0135, -0.0100, 0.0090), P(0.0165, 0.0130, 0.0090)]), [0.0016, 0.0006], [0.0008, 0.0006], n=6, up=Z))
    ex.append(button(P(0, 0, 0.0070), Z, 0.0038, 0.0032, 14))
    g = []
    for i in range(24):
        a = i / 24 * TAU; r = 0.0088 if (i // 1) % 2 else 0.0072
        g.append((0.0120 + r * math.cos(a), -0.0120 + r * math.sin(a)))
    s = slab(A(g), 0.0016, 0.0004, 2, back=False); s.xf(np.stack([X, Y, Z], 1), HEART + Z * 0.0064); ex.append(s)
    ex.append(button(P(0.0120, -0.0120, 0.0078), Z, 0.0028, 0.0018, 10, rim=False))
    # 목으로 이어진 끈 고리
    ch = []
    for s in (-1, 1):
        q = spline([P(s * 0.0270, 0.0270, 0.0), P(s * 0.0360, 0.0470, -0.004), P(s * 0.0400, 0.0800, -0.016), P(s * 0.0420, 0.1150, -0.040)], 12)
        ch.append(sweep(q, 0.0030, 0.0024, n=8))
    return {'heartbody': [body] + ex, 'dial': [d2], 'chain': ch}

def belt():
    out = {}
    B = Loft([(0.780, 0.150, 0.146, -0.112), (0.848, 0.1455, 0.1360, -0.1045), (0.900, 0.150, 0.150, -0.110)], 2.35)
    a = np.linspace(0, 2 * np.pi, 97)[:-1]
    y0 = 0.848
    sag = lambda t: y0 - 0.0035 * np.cos(t) + 0.0
    P = B(a, sag(a), 0.0); N = B.normal(a, np.full_like(a, y0))
    out['belt'] = [strap(P, N, 0.0225, 0.0062, closed=True)]
    # 겹친 끝과 고리
    q = np.linspace(0.26, 0.80, 16); x = B(q, sag(q), 0.0)
    tip = strap(x, B.normal(q, np.full_like(q, y0)), 0.0215 * np.minimum(1, (np.linspace(1, 0, 16) * 3.2 + 0.25)) ** 0.6, 0.0055, off=0.0052)
    out['belt'].append(tip)
    q = np.linspace(0.505, 0.575, 5); p = B(q, sag(q), 0.0)
    th = 0.54; c, X, Y, Z = B.frame(th, y0)
    lp = frame_loop(c + Z * 0.0060, X, Y, Z, 0.0065, 0.0265, 0.0055, 0.2, 24); out['belt'].append(lp)
    # 버클
    c, X, Y, Z = B.frame(0.0, y0 - 0.0035)
    c = c + Z * 0.0110
    out['buckle'] = [frame_loop(c, X, Y, Z, 0.0325, 0.0255, 0.0052, 0.30, 44)]
    out['buckle'].append(sweep(np.stack([c - X * 0.0325, c - X * 0.0200 + Z * 0.0040, c - X * 0.0040 + Z * 0.0045]), [0.0030, 0.0028, 0.0022], n=8, up=Z))
    # 주머니: (각, 높이, 너비, 키, 두께)
    pk, fl, bt = [], [], []
    for th, y, w, h, d in ((1.02, 0.838, 0.036, 0.056, 0.036), (-1.02, 0.838, 0.036, 0.056, 0.036), (2.45, 0.842, 0.029, 0.043, 0.030)):
        c, X, Y, Z = B.frame(th, y, 0.004)
        Y = norm(Y + Z * -0.04); Z = np.cross(X, Y)
        o = rounded([(-w, -h), (w, -h), (w * 0.96, h), (-w * 0.96, h)], 0.011, 0.005)
        m = slab(o, d, 0.010, 5, dome=0.002); pk.append(place(m, c, X, Y, Z))
        # 덮개: 위에서 넘어와 앞으로 뾰족하게 내려온다
        f = [(-w * 1.07, h * 0.86), (w * 1.07, h * 0.86), (w * 1.07, h * 0.18), (0, -h * 0.20), (-w * 1.07, h * 0.18)]
        def fn(a, b, c=c, X=X, Y=Y, Z=Z, h=h, d=d, w=w):
            a, b = A(a, float), A(b, float)
            k = clamp((b - h * 0.62) / (h * 0.24))
            zz = d + 0.0030 - 0.014 * k ** 2 - 0.006 * (np.abs(a) / w) ** 4
            yy = b + 0.0 * a
            return c + X * a[..., None] + Y * yy[..., None] + Z * zz[..., None]
        fl.append(panel(fn, rounded(f, A([0.006, 0.006, 0.008, 0.012, 0.008]), 0.004), th=0.0055, off=0.0, h=0.008))
        # 덮개 윗면
        top = [c + Y * (h * 0.86 + 0.001) + Z * t for t in (0.0, d * 0.35, d * 0.75, d - 0.004)]
        fl.append(strap(np.stack(top), Y, w * 1.07, 0.0060, off=-0.002, cap=False))
        bt.append(button(c + Y * (h * 0.06) + Z * (d + 0.0060), Z, 0.0062, 0.0050, 14))
    out['pouch'] = pk; out['pouchflap'] = fl; out['pouchbtn'] = bt
    return out

def harness():
    """보일러를 메는 가죽끈"""
    out = {'strap': [], 'sbuckle': []}
    for s in (-1, 1):
        pts, nr = [], []
        for x, y, o in ((0.143, 1.180, 0.0145), (0.1445, 1.140, 0.0150), (0.1440, 1.095, 0.0110), (0.1430, 1.050, 0.0050), (0.1445, 1.010, 0.0035)):
            th = COAT.theta(s * x * 0.985, y); pts.append(COAT(th, y, o)); nr.append(COAT.normal(th, y))
        for th, y in ((1.62, 0.975), (1.95, 0.955), (2.25, 0.945), (2.62, 0.942)):
            pts.append(COAT(th * s, y, 0.0035)); nr.append(COAT.normal(th * s, y))
        # 어깨를 넘어 등으로
        over = [(A((s * 0.040, 1.040, -0.1165)), A((0, 0.0, -1.0))), (A((s * 0.052, 1.100, -0.1170)), A((0, 0.05, -1.0))), (A((s * 0.072, 1.155, -0.1180)), A((0, 0.1, -1.0))), (A((s * 0.098, 1.200, -0.1110)), A((0, 0.4, -1.0))), (A((s * 0.124, 1.238, -0.080)), A((s * 0.2, 1.0, -0.6))), (A((s * 0.134, 1.250, -0.030)), A((s * 0.3, 1.0, 0.0))), (A((s * 0.140, 1.232, 0.030)), A((s * 0.3, 1.0, 0.7)))]
        P = spline(np.vstack([[p for p, _ in over], pts]), 64)
        N = spline(np.vstack([[n for _, n in over], nr]), 64, even=False)
        out['strap'].append(strap(P, N, 0.0155, 0.0052))
        # 버클과 늘어진 끝
        y = 1.093; th = COAT.theta(s * 0.1430, y); c = COAT(th, y, 0.0175); Z = COAT.normal(th, y)
        X = norm(np.cross((0, 1, 0), Z)); Y = np.cross(Z, X)
        out['sbuckle'].append(frame_loop(c, X, Y, Z, 0.0165, 0.0195, 0.0036, 0.25, 32))
        out['sbuckle'].append(sweep(np.stack([c + Y * 0.0195, c + Y * 0.0080 + Z * 0.0030]), 0.0022, n=8, up=Z))
        q = np.stack([c + Y * t - Z * (0.0040 - 0.004 * smooth(0.0, -0.06, t)) + X * s * 0.02 * smooth(-0.01, -0.07, t) for t in np.linspace(0.012, -0.062, 12)])
        out['strap'].append(strap(q, Z, 0.0125 * np.r_[np.ones(9), 0.95, 0.8, 0.5], 0.0045))
    return out

def trousers():
    def sd(p):
        q = p.copy(); s = np.sign(q[:, 0]); q[:, 0] = np.abs(q[:, 0])
        leg = None
        path = [((0.070, 0.745, 0.006), 0.078), ((0.083, 0.640, 0.008), 0.0735), ((0.099, 0.530, 0.006), 0.0660), ((0.1120, 0.450, 0.004), 0.0630), ((0.1210, 0.398, -0.002), 0.0675), ((0.1270, 0.345, -0.010), 0.0600)]
        for (a, ra), (b, rb) in zip(path[:-1], path[1:]):
            d = sd_cap(q * A((1, 1, 0.94)), A(a) * A((1, 1, 0.94)), A(b) * A((1, 1, 0.94)), ra, rb)
            leg = d if leg is None else smin(leg, d, 0.02)
        hip = sd_ell(q, (0, 0.790, 0.008), (0.134, 0.105, 0.106))
        f = smin(leg, hip, 0.05)
        # 좌우가 붙지 않게 가운데를 가른다
        cut = np.minimum(q[:, 0] - 0.0015, 0.660 - p[:, 1])
        f = smax(f, -(q[:, 0] - 0.0) + 0.0 * f - 1.0, 0.01)
        f = np.where(p[:, 1] < 0.662, np.maximum(f, 0.002 + 0.05 * clamp((0.662 - p[:, 1]) / 0.2) * 0 - (q[:, 0] - 0.0)), f)
        w = [((0.030, 0.655, 0.075), (0.130, 0.610, 0.070), 0.9), ((0.028, 0.640, 0.075), (0.105, 0.560, 0.080), 0.8), ((0.020, 0.665, 0.080), (0.110, 0.660, 0.085), 0.7),
             ((0.055, 0.440, 0.060), (0.150, 0.405, 0.062), 1.2), ((0.060, 0.405, 0.066), (0.165, 0.430, 0.040), 1.0), ((0.065, 0.378, 0.066), (0.180, 0.385, 0.020), 1.2), ((0.075, 0.362, 0.060), (0.150, 0.360, 0.056), 0.8),
             ((0.060, 0.430, -0.055), (0.170, 0.400, -0.050), 1.2), ((0.060, 0.392, -0.070), (0.175, 0.420, -0.045), 1.1), ((0.170, 0.450, 0.000), (0.180, 0.390, -0.040), 1.0), ((0.040, 0.690, -0.090), (0.120, 0.640, -0.070), 0.8)]
        return f - wrinkle(q, w, 0.0042, 0.0095)
    m = sdf_mesh(sd, (-.20, 0.335, -.12), (.20, 0.905, .13), 0.0065, relax=2)
    return {'trouser': [m]}

# ───────────────────────── 부츠 ─────────────────────────
FOOT_YAW = 0.40
FOOT = A((0.1410, 0.0, 0.0))
def boot(s=1):
    """왼발(+x) 기준으로 만들고 s로 좌우를 고른다. 발목 아래 좌표계에서 빚는다"""
    out = {}
    lean = lambda y: -0.013 * smooth(0.10, 0.34, y)     # 위로 갈수록 몸 쪽
    def sd(p):
        q = p.copy(); q[:, 0] -= lean(p[:, 1])
        e = A((1.06, 1, 1))
        f = sd_cap(q * e, (0, 0.105, -0.016), (0, 0.230, -0.018), 0.0425, 0.0480)
        f = smin(f, sd_cap(q * e, (0, 0.230, -0.018), (0, 0.345, -0.018), 0.0480, 0.0600), 0.03)
        f = smin(f, sd_ell(q, (0, 0.058, -0.028), (0.0420, 0.060, 0.0470)), 0.03)
        f = smin(f, sd_cap(q, (0, 0.096, 0.006), (0.002, 0.056, 0.082), 0.0390, 0.0385), 0.030)
        f = smin(f, sd_ell(q, (0.003, 0.042, 0.115), (0.0515, 0.0385, 0.0610)), 0.028)
        f = smax(f, 0.0200 - p[:, 1], 0.008)
        w = [((-0.045, 0.150, 0.015), (0.045, 0.130, 0.025), 1.3), ((-0.045, 0.128, 0.030), (0.040, 0.152, 0.018), 1.1), ((-0.040, 0.112, 0.040), (0.042, 0.112, 0.040), 0.9),
             ((-0.045, 0.140, -0.020), (0.030, 0.128, -0.046), 1.2), ((0.045, 0.150, -0.010), (-0.020, 0.150, -0.050), 1.1), ((-0.035, 0.070, 0.086), (0.040, 0.068, 0.088), 0.7), ((0.044, 0.170, 0.010), (0.035, 0.120, 0.030), 0.8), ((-0.044, 0.170, 0.010), (-0.035, 0.120, 0.030), 0.8)]
        f = f - wrinkle(q, w, 0.0040, 0.0075)
        return np.maximum(f, p[:, 1] - 0.330)
    out['boot'] = [sdf_mesh(sd, (-.08, 0.01, -.09), (.08, 0.345, .19), 0.0055, relax=2)]
    # 밑창과 굽
    sole = [(0.000, 0.1800), (0.022, 0.1740), (0.042, 0.1530), (0.0530, 0.1200), (0.0520, 0.0820), (0.0430, 0.0420), (0.0390, 0.0050), (0.0410, -0.0300), (0.0360, -0.0590), (0.0190, -0.0735), (0.0, -0.0765),
            (-0.0190, -0.0735), (-0.0360, -0.0590), (-0.0400, -0.0300), (-0.0370, 0.0050), (-0.0390, 0.0420), (-0.0460, 0.0820), (-0.0480, 0.1200), (-0.0390, 0.1530), (-0.0210, 0.1740)]
    o = spline(sole, 72, closed=True)
    def flat(o, y0, y1, r=0.004):
        m = slab(o * A((1, -1)), y1 - y0, r, 3); return m.xf(rot('x', -math.pi / 2), (0, y0, 0))
    sm = flat(o, 0.0085, 0.0270)
    # 앞코가 살짝 들린 창
    def bend(m):
        z = m.v[:, 2]; m.v[:, 1] += 0.0090 * smooth(0.10, 0.19, z) - 0.0085 * smooth(-0.004, 0.030, z) * (1 - smooth(0.10, 0.19, z)) * (m.v[:, 1] < 0.02); m.n = None; return m
    out['sole'] = [bend(sm)]
    hl = o[o[:, 1] < -0.004]; hl = hl[np.argsort(np.arctan2(hl[:, 0], -(hl[:, 1] + 0.004)))]
    hl = np.vstack([hl, [(-0.041, -0.004)], [(0.041, -0.004)]])
    hl = hl[np.argsort(np.arctan2(hl[:, 1] + 0.035, hl[:, 0]))]
    out['sole'].append(flat(hl, 0.0, 0.0150, 0.003))
    # 접은 목: 앞이 갈라진 두꺼운 가죽
    a = np.linspace(0.10, TAU - 0.10, 64)
    rows = []
    for t, y, r, k in ((0, 0.335, 0.0585, 0), (1, 0.352, 0.0625, 0), (2, 0.362, 0.0690, 0), (3, 0.358, 0.0745, 0), (4, 0.340, 0.0765, .2), (5, 0.318, 0.0780, .5), (6, 0.295, 0.0800, .8), (7, 0.272, 0.0825, 1.0)):
        gap = 0.10 + 0.16 * k
        aa = gap + (TAU - 2 * gap) * np.linspace(0, 1, 64)
        dip = -0.010 * smooth(0.9, 0.15, np.minimum(aa, TAU - aa)) * k
        wav = 0.0016 * np.sin(aa * 5) * k
        rows.append(np.stack([np.sin(aa) * (r + wav) * 0.94 + lean(y), y + dip + 0.004 * np.cos(aa + 2.6) * k, np.cos(aa) * (r + wav) * 1.0 - 0.018], 1))
    out['cuff'] = [shell(np.stack(rows)[::-1], 0.0065)]
    # 갈라진 앞을 메우는 안쪽
    b = lathe([(0.0560, 0.30), (0.0590, 0.335), (0.0640, 0.352)], 40); b.xf(np.diag([0.94, 1, 1.0]), (lean(0.33), 0, -0.018)); out['boot'].append(b)
    # 끈과 버클
    def ring(y, r, w, tilt=0.0, z0=-0.018, k=1.0):
        a = np.linspace(0, TAU, 49)[:-1]
        P = np.stack([np.sin(a) * r * 0.945 * k + lean(y), y + np.cos(a) * tilt, np.cos(a) * r + z0], 1)
        N = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
        return strap(P, N, w, 0.0045, closed=True)
    st = [ring(0.243, 0.0510, 0.0095)]
    bk = []
    def buckle(c, X, Y, Z, w, h):
        bk.append(frame_loop(c + Z * 0.0050, X, Y, Z, w, h, 0.0030, 0.28, 28)); bk.append(sweep(np.stack([c + X * w * 0.9 + Z * 0.005, c - X * w * 0.2 + Z * 0.0075]), 0.0018, n=6, up=Z))
    Z = norm(A((1.0, 0, -0.35))); X = norm(np.cross((0, 1, 0), Z)); c = A((lean(0.243), 0.243, -0.018)) + A((Z[0] * 0.0510 * 0.945, 0, Z[2] * 0.0510)) + Z * 0.004
    buckle(c, X, A((0, 1.0, 0)), Z, 0.0125, 0.0150)
    tail = np.stack([c - X * t + Z * (0.0045 - abs(t) * 0.12) for t in np.linspace(-0.002, 0.030, 8)]); st.append(strap(tail, Z, 0.0088 * np.r_[np.ones(6), .85, .45], 0.004))
    # 발등을 비스듬히 두르는 끈
    n = 40; a = np.linspace(-2.25, 2.25, n)
    pts = []
    for t in a:
        # 발등 위에서 양옆 뒤쪽 아래로
        k = abs(t) / 2.25
        pts.append((math.sin(t * 0.72) * 0.0450, 0.110 - 0.075 * k ** 1.7, 0.040 - 0.052 * k ** 1.2))
    pts = A(pts)
    # 겉면으로 밀어낸다
    C0 = A((0, 0.055, 0.012)); d = norm(pts - C0)
    lo, hi = np.zeros(n), np.full(n, 0.12)
    for _ in range(24):
        mid = (lo + hi) / 2; v = sd(C0 + d * mid[:, None]); lo, hi = np.where(v < 0, mid, lo), np.where(v < 0, hi, mid)
    P = C0 + d * lo[:, None]; P = resample(P, n)
    for _ in range(3): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    N = grad(sd, P)
    st.append(strap(P, N, 0.0110, 0.0050, off=0.0006))
    q, T = along(P, 0.80); Z = grad(sd, q[None])[0]; X = norm(T - Z * (T @ Z)); buckle(q + Z * 0.004, X, np.cross(Z, X), Z, 0.0125, 0.0135)
    out['bstrap'] = st; out['bbuckle'] = bk
    R = rot('y', FOOT_YAW)
    r = {}
    for k, v in out.items():
        m = join(v); m.xf(R, FOOT)
        r[k] = [m if s > 0 else m.mirror()]
    return r

# ───────────────────────── 소매와 장갑 ─────────────────────────
def sleeve():
    """어깨 둥근 머리부터 장갑 속까지. 위쪽 반구는 몸통 안에서 돈다"""
    d = np.r_[-0.052, -0.050, -0.043, -0.030, -0.012, np.linspace(0.008, 0.330, 44)]
    r = curve1([(-0.052, 0.004), (-0.050, 0.014), (-0.043, 0.0290), (-0.030, 0.0420), (-0.012, 0.0505), (0.010, 0.0545), (0.050, 0.0545), (0.100, 0.0530), (0.150, 0.0515), (0.190, 0.0530), (0.215, 0.0545), (0.240, 0.0515), (0.280, 0.0480), (0.330, 0.0440)], d)
    off = curve1([(-0.052, 0.000), (0.0, 0.000), (0.10, 0.002), (0.20, 0.004), (0.33, 0.000)], d)
    zz = curve1([(-0.052, 0.0), (0.05, -0.004), (0.15, -0.014), (0.21, -0.017), (0.27, -0.012), (0.33, -0.004)], d)
    C = arm(d, off, zz)
    n = 40; a = np.linspace(0, TAU, n, endpoint=False)
    X = np.broadcast_to(AO, C.shape); Z = np.broadcast_to(A((0, 0, 1.0)), C.shape)
    ca, sa = np.cos(a), np.sin(a)
    D, An = np.meshgrid(d, a, indexing='ij')
    # 팔꿈치 안쪽(앞)과 바깥 주름
    f = np.zeros_like(D)
    def ridge(d0, a0, da, slope, amp, w=0.007, ln=0.9):
        x = ((An - a0 + np.pi) % TAU) - np.pi
        t = (D - d0 - slope * x) / w
        return amp * (np.exp(-t * t) * 1.2 - 0.45 * np.exp(-(t / 2.2) ** 2)) * np.exp(-(x / ln) ** 2)
    for args in ((0.120, 1.9, 0, 0.030, 0.0042), (0.150, 2.3, 0, -0.030, 0.0045), (0.178, 1.8, 0, 0.020, 0.0055), (0.202, 2.2, 0, -0.012, 0.0062), (0.226, 1.7, 0, 0.022, 0.0060), (0.250, 2.2, 0, -0.018, 0.0048), (0.275, 1.6, 0, 0.012, 0.0042),
                 (0.165, -0.6, 0, 0.020, 0.0040), (0.200, -0.9, 0, -0.022, 0.0052), (0.232, -0.5, 0, 0.018, 0.0050), (0.262, -1.0, 0, -0.012, 0.0042), (0.060, -2.6, 0, 0.055, 0.0042), (0.085, 2.9, 0, -0.050, 0.0042), (0.040, 1.2, 0, 0.040, 0.0028)):
        f += ridge(*args)
    # 손목 위로 부푼 천
    R = r[:, None] * (1 + 0.0 * An) + f * smooth(-0.02, 0.05, D)
    Q = C[:, None] + X[:, None] * (ca[None, :, None] * (R * 0.98)[..., None]) + Z[:, None] * (sa[None, :, None] * (R * 1.04)[..., None])
    g = grid(Q[::-1], closed_u=True)
    top = fan(Q[0], C[0] - AD * 0.002, flip=False)
    m = weld(join([g, top]))
    fn = m.normals()
    if (fn * (m.v - arm(clamp((m.v - SH) @ AD, 0, 0.33)))).sum() < 0: m.flip()
    m.attr['ad'] = (m.v - SH) @ AD
    # 솔기
    return {'sleeve': [m]}

WR = UP + FO                      # 손목까지 거리
HZ = 0.012                        # 손은 살짝 앞
FING = {                          # 손가락: (뿌리 z, 길이 셋, 굵기, 벌어짐)
    'index': (0.0315, (0.0345, 0.0260, 0.0190), 0.0122, 0.07), 'middle': (0.0095, (0.0375, 0.0285, 0.0205), 0.0126, 0.015), 'ring': (-0.0130, (0.0350, 0.0265, 0.0195), 0.0120, -0.05), 'pinky': (-0.0345, (0.0285, 0.0210, 0.0170), 0.0109, -0.11)}
KN = 0.0700                       # 손목에서 손가락 뿌리까지
def finger_joints():
    """편 손의 마디 위치. 손 좌표계: x 손등 바깥, y 손목에서 내려간 거리, z 엄지 쪽"""
    J = {}
    for k, (z, L, r, sp) in FING.items():
        p = A((0.0, KN - 0.16 * abs(z - 0.010), z)); d = A((0, math.cos(sp), math.sin(sp)))
        q = [p]
        for l in L: q.append(q[-1] + d * l)
        J[k] = (q, r)
    d1, d2 = norm(A((-0.30, 0.62, 0.72))), norm(A((-0.22, 0.90, 0.36)))
    a = A((-0.0060, 0.0180, 0.0320)); b = a + d1 * 0.0310; c = b + d2 * 0.0290; e = c + d2 * 0.0230
    J['thumb'] = ([a, b, c, e], 0.0138)
    return J
def hand_to_world(q):
    q = A(q, float)
    return SH + AD * (WR + q[..., 1:2]) + AO * q[..., 0:1] + A((0, 0, 1.0)) * (q[..., 2:3] + HZ)
def glove():
    J = finger_joints()
    def sd(p):
        # 손바닥
        q = p - A((0, 0, 0))
        w = lerp(0.0340, 0.0465, smooth(0.0, 0.052, p[:, 1])); t = lerp(0.0260, 0.0185, smooth(0.0, 0.065, p[:, 1]))
        k = np.sqrt((p[:, 0] / t) ** 2 + ((p[:, 2] + 0.0015) / w) ** 2)
        f = (k - 1) * np.minimum(t, w) * 0.9
        f = smax(f, p[:, 1] - (KN + 0.004) + 0.16 * np.abs(p[:, 2] - 0.010), 0.016)
        f = smax(f, -0.050 - p[:, 1], 0.005)
        # 엄지 두덩
        f = smin(f, sd_cap(p, (-0.0040, 0.0080, 0.0180), (-0.0080, 0.0400, 0.0400), 0.0170, 0.0150), 0.014)
        fs = None
        for name, (P, r) in J.items():
            d = None
            for i in range(3):
                ra, rb = r * (1 - 0.06 * i), r * (1 - 0.06 * (i + 1))
                c = sd_cap(p, P[i], P[i + 1], ra, rb)
                d = c if d is None else smin(d, c, 0.003)
            # 마디 주름
            for i in (1, 2): d = d + 0.0010 * np.exp(-(np.linalg.norm(p - P[i], axis=1) / (r * 0.95)) ** 6) * np.exp(-(((p - P[i]) @ norm(P[i + 1] - P[i])) / 0.0022) ** 2)
            f = smin(f, d, 0.0085 if name == 'thumb' else 0.0060) if fs is None else f
        # 손등 뼈마디
        for name, (P, r) in J.items():
            if name != 'thumb': f = smin(f, sd_ell(p, P[0] + A((0.0065, 0.002, 0)), (0.0085, 0.0105, 0.0085)), 0.007)
        # 손목 주름
        for y0, a in ((-0.006, 0.0022), (-0.020, 0.0026), (-0.034, 0.0020)): f = f - a * np.exp(-((p[:, 1] - y0 - 0.12 * p[:, 2] * (1 if a > .0021 else -1)) / 0.0050) ** 2)
        return f
    m = sdf_mesh(sd, (-.055, -0.055, -.065), (.040, 0.175, .095), 0.0036, relax=2)
    hv = m.v.copy()
    M = np.stack([AO, AD, A((0, 0, 1.0))], 1)
    m.v = hand_to_world(m.v); m.n = norm(m.n @ M.T); m.flip()   # 손 좌표계는 왼손 틀이다
    m.attr['hx'], m.attr['hy'], m.attr['hz'] = hv[:, 0], hv[:, 1], hv[:, 2]
    out = {'glove': [m]}
    # 손등 가죽판
    fn = lambda a, b: hand_to_world(np.stack([0.0245 - 5.2 * a * a - 0.12 * np.maximum(b - 0.010, 0), b, a - 0.001], -1))
    k = rounded([(-0.0290, 0.0060), (0.0270, 0.0030), (0.0290, 0.0500), (-0.0250, 0.0540)], 0.005, 0.004)
    out['gpatch'] = [panel(fn, k, th=0.0032, off=0.0004, h=0.008, r=0.003, flip=False)]
    P = [(-0.0225, 0.0125), (0.0210, 0.0100), (0.0225, 0.0435), (-0.0190, 0.0470)]
    out['gstud'] = [rivets([fn(A(a), A(b)) + AO * 0.0034 for a, b in P], AO, 0.0022, 0.0016, 8)]
    # 나팔 모양 손목 통
    a = np.linspace(0, TAU, 57)[:-1]
    rows = []
    for d, rx, rz, o, z in ((0.404, 0.0365, 0.0405, 0.000, 0.008), (0.385, 0.0390, 0.0425, 0.001, 0.004), (0.365, 0.0430, 0.0465, 0.002, 0.000), (0.345, 0.0475, 0.0510, 0.003, -0.004), (0.325, 0.0525, 0.0560, 0.004, -0.008), (0.305, 0.0575, 0.0605, 0.004, -0.011), (0.290, 0.0610, 0.0640, 0.004, -0.013)):
        k = smooth(0.40, 0.29, d)
        dd = d + 0.013 * np.sin(a) * k * -1.0 + 0.006 * np.cos(a) * k
        rows.append(arm(dd, o + np.cos(a) * rx, z + np.sin(a) * rz))
    g = shell(np.stack(rows)[:, ::-1], 0.0055, closed_u=True)
    if (g.normals()[:200] * (g.v[:200] - arm(0.34))).sum() < 0: pass
    out['gcuff'] = [g]
    # 놋쇠 징 셋: 바깥쪽
    st = []
    for t in (0.75, 0.10, -0.55):
        d = 0.309 + 0.012 * math.sin(t) * -1.0 + 0.005
        p = arm(d, math.cos(t) * 0.0582 + 0.004, -0.011 + math.sin(t) * 0.0612); n = norm(AO * math.cos(t) + A((0, 0, 1.0)) * math.sin(t) - AD * 0.22)
        st.append(button(p, n, 0.0076, 0.0060, 16, rim=False))
    out['cstud'] = st
    return out

# ───────────────────────── 견갑 ─────────────────────────
def pauldron():
    """오른어깨(-x)의 놋쇠 갑옷 두 장"""
    out = {}
    C = A((-0.168, 1.150, -0.036))
    # 단면(정면 도면): 목 쪽 턱 → 어깨 위 → 바깥 아래 입술
    prof = spline([(-0.1340, 1.2430), (-0.1420, 1.2330), (-0.1580, 1.2310), (-0.1850, 1.2220), (-0.2080, 1.2060), (-0.2260, 1.1820), (-0.2370, 1.1560), (-0.2440, 1.1320), (-0.2540, 1.1160)], 26)
    na = 40
    rows = []
    for i, (x, y) in enumerate(prof[:, :2]):
        t = i / 25
        hd = lerp(0.052, 0.0800, smooth(0, 0.55, t)) - 0.004 * smooth(0.7, 1, t)     # 앞뒤 반너비
        a = np.linspace(-1, 1, na)
        ang = a * lerp(1.05, 1.32, smooth(0, 0.6, t))
        # 바깥으로 둥글게 감싼다
        R = hd / math.sin(min(ang.max(), 1.5))
        xo = x + (1 - np.cos(ang)) * R * lerp(0.35, 0.78, smooth(0.1, 0.8, t))
        yo = y - (1 - np.cos(ang)) * R * lerp(0.55, 0.06, smooth(0.05, 0.8, t)) + 0.030 * smooth(0.55, 1.0, t) * (np.abs(a) ** 2.2)
        zo = C[2] + np.sin(ang) * R
        rows.append(np.stack([xo, yo, zo], 1))
    P = np.stack(rows)
    g = shell(P[:, ::-1], 0.0060)
    out['plate'] = [g]
    # 가장자리 테: 둘레를 따라 굵은 턱
    n = grid_normals(P[:, ::-1])
    edge = np.vstack([P[-1], P[::-1, -1][1:], P[0][::-1][1:], P[:, 0][1:-1]])
    out['plate'].append(sweep(resample(edge, 120, True), 0.0042, n=8, closed=True))
    # 둘째 장
    mir = A((-1, 1, 1))
    rows = []
    for i in range(12):
        t = i / 11; ang = np.linspace(-1, 1, 34) * lerp(1.22, 1.12, t); d = lerp(0.046, 0.128, t) - 0.010 * (ang / 1.2) ** 2 * smooth(0.2, 1, t)
        R = lerp(0.0615, 0.0690, smooth(0, 1, t))
        rows.append(arm(d, 0.002 + np.cos(ang) * R, -0.006 + np.sin(ang) * R * 1.02) * mir)
    P2 = np.stack(rows); out['plate'].append(shell(P2[:, ::-1], 0.0055))
    edge = np.vstack([P2[-1], P2[::-1, -1][1:], P2[0][::-1][1:], P2[:, 0][1:-1]])
    out['plate'].append(sweep(resample(edge, 90, True), 0.0034, n=8, closed=True))
    # 못
    N1, N2 = grid_normals(P[:, ::-1])[:, ::-1], grid_normals(P2[:, ::-1])[:, ::-1]
    rv = []
    for i, j in ((21, 4), (21, na - 5), (15, 2), (15, na - 3)): rv.append(button(P[i, j], N1[i, j], 0.0062, 0.0042, 14, rim=False))
    for i, j in ((7, 5), (7, 28)): rv.append(button(P2[i, j], N2[i, j], 0.0056, 0.0040, 14, rim=False))
    out['privet'] = rv
    # 목 쪽에 선 턱
    lip = P[0] + A((0.0, 0.0, 0.0))
    q = np.stack([P[1], P[0] + A((0.004, 0.010, 0)), P[0] + A((0.010, 0.022, 0))]) if False else None
    # 팔에 두른 가죽끈
    a = np.linspace(0, TAU, 41)[:-1]
    L = lambda d, r: SH * A((-1, 1, 1)) + (AD * A((-1, 1, 1))) * d + (AO * A((-1, 1, 1))) * np.cos(a)[:, None] * r + A((0, 0, 1.0)) * (np.sin(a)[:, None] * r * 1.05 - 0.006)
    Pq = L(0.088, 0.0560); Nq = (AO * A((-1, 1, 1))) * np.cos(a)[:, None] + A((0, 0, 1.0)) * np.sin(a)[:, None]
    out['pstrap'] = [strap(Pq[::-1], Nq[::-1], 0.0110, 0.0045, closed=True)]
    return out

# ───────────────────────── 스카프 ─────────────────────────
def scarf():
    out = {'scarf': []}
    n = 96; a = np.linspace(0, TAU, n, endpoint=False)
    def loop(front, side, back, hh, tt, tilt, seed, ph=0.0, amp=0.13, sx=0.0):
        """목을 한 바퀴 도는 천. front·side·back: (반지름, 높이)"""
        c = np.cos(a + ph); s = np.sin(a + ph)
        kf, kb, ks = np.maximum(c, 0) ** 2, np.maximum(-c, 0) ** 2, s ** 2
        R = front[0] * kf + back[0] * kb + side[0] * ks
        Y = front[1] * kf + back[1] * kb + side[1] * ks
        P = np.stack([np.sin(a) * R * 1.0 + sx, Y, np.cos(a) * R - 0.004], 1)
        T = norm(np.roll(P, -1, 0) - np.roll(P, 1, 0))
        o = norm(np.stack([np.sin(a), 0 * a, np.cos(a)], 1)); o = norm(o - T * (o * T).sum(1, keepdims=True))
        u = np.cross(T, o); u = u * np.sign(u[:, 1:2])
        m = 30; b = np.linspace(0, TAU, m, endpoint=False)
        H = hh[0] * kf + hh[2] * kb + hh[1] * ks; W = tt[0] * kf + tt[2] * kb + tt[1] * ks
        B, AA = np.meshgrid(b, a)
        cr = lambda x: 2 * np.abs(np.cos(x / 2)) ** 0.75 - 1.25      # 둥근 등과 날카로운 골
        rr = 1 + amp * 1.05 * cr(3 * B + 2 * AA + seed) + amp * 0.75 * cr(4 * B - 3 * AA + seed * 2) * (np.sin(AA * 2 + seed) * 0.5 + 0.6) + 0.045 * np.sin(AA * 6 + seed + B)
        cx, sy = np.cos(B) * rr, np.sin(B) * rr
        tl = tilt[0] * kf + tilt[2] * kb + tilt[1] * ks
        x = cx * W[:, None]; y = sy * H[:, None]
        x, y = x * np.cos(tl)[:, None] - y * np.sin(tl)[:, None], x * np.sin(tl)[:, None] + y * np.cos(tl)[:, None]
        Q = P[:, None] + o[:, None] * x[..., None] + u[:, None] * y[..., None]
        g = grid(Q, closed_u=True, closed_v=True)
        if (g.normals() * (g.v - np.repeat(P, m, 0))).sum() < 0: g.flip()
        g.attr['sa'] = np.repeat(a, m); g.attr['sb'] = np.tile(b, n)
        return weld(g)
    # 위로 갈수록 좁게 세 겹
    out['scarf'].append(loop((0.0720, 1.2560), (0.0800, 1.2760), (0.0770, 1.2790), (0.0290, 0.0300, 0.0310), (0.0170, 0.0190, 0.0215), (0.35, 0.18, 0.12), 0.5))
    out['scarf'].append(loop((0.0930, 1.2220), (0.0990, 1.2480), (0.0870, 1.2500), (0.0330, 0.0270, 0.0300), (0.0220, 0.0240, 0.0245), (0.30, 0.45, 0.20), 2.1, ph=0.18))
    out['scarf'].append(loop((0.0960, 1.1920), (0.0970, 1.2360), (0.0850, 1.2300), (0.0320, 0.0220, 0.0260), (0.0220, 0.0220, 0.0230), (0.10, 0.55, 0.30), 4.0, ph=-0.22))
    # 앞으로 늘어진 끝
    def tail(path, w, nu=22, nv=46, jag=None, th=0.007, nrm=(0, 0, 1), fold=0.006, seed=0):
        P = spline(path, nv); T = norm(np.gradient(P, axis=0)); N = norm(A(nrm, float) - T * (T @ A(nrm, float))[:, None]); X = np.cross(T, N) * -1
        t = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu)
        W = np.interp(t, np.linspace(0, 1, len(w)), w)
        U, TT = np.meshgrid(u, t)
        z = fold * (np.sin(U * 5.2 + seed + TT * 1.5) + 0.5 * np.sin(U * 9.0 - TT * 4 + seed)) * (0.35 + 0.65 * smooth(0, 0.25, TT) )
        ext = np.zeros_like(U) if jag is None else np.interp(u, np.linspace(-1, 1, len(jag)), jag)[None] * smooth(0.55, 1.0, TT)
        Q = P[:, None] + X[:, None] * (U * W[:, None])[..., None] + N[:, None] * z[..., None] + T[:, None] * ext[..., None]
        g = shell(Q, th)
        if (g.normals()[g.attr['back'] < 0.1] @ A(nrm, float)).sum() < 0: g.flip()
        g.attr['tv'] = g.attr['gv'] / g.attr['gv'].max()
        return g
    jag = [0.000, 0.014, -0.006, 0.020, 0.002, 0.026, 0.004, 0.018, -0.004, 0.012, 0.000]
    out['scarf'].append(tail([(0.0700, 1.2080, 0.0860), (0.0790, 1.1600, 0.1170), (0.0870, 1.0900, 0.1345), (0.0935, 1.0200, 0.1420), (0.0960, 0.9720, 0.1440)], (0.0230, 0.0290, 0.0330, 0.0360, 0.0370), jag=jag, seed=1.0, fold=0.0045))
    out['tail'] = [tail([(0.0, 0, 0), (0, -0.14, 0), (0, -0.28, 0), (0, -0.42, 0), (0, -0.56, 0), (0, -0.70, 0)], (0.030, 0.045, 0.054, 0.058, 0.062, 0.064), nv=70, jag=[-0.01, 0.022, 0.000, 0.030, 0.004, 0.036, 0.000, 0.028, 0.004, 0.020, -0.01], nrm=(0, 0, -1), fold=0.0075, seed=2.0)]
    return out
