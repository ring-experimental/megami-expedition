"""리라의 몸: 코트드레스·케이프·옷깃·리본·벨트·치마·소매·손·스타킹·부츠. 정면·측면·뒷면 설정화에서 잰 치수"""
from kit import *

# ───────────────────────── 팔 ─────────────────────────
SH = A((.123, 1.103, -.030))           # 왼어깨 관절
A1, A2 = .314, .576                     # 위팔과 아래팔이 벌어진 각 (설정화는 팔꿈치부터 더 벌어진다)
UP = .195; FO = UP * .95; WR = UP + FO  # 위팔·아래팔 길이 (비율은 게임의 관절과 같다)
D1, D2 = A((math.sin(A1), -math.cos(A1), 0.0)), A((math.sin(A2), -math.cos(A2), 0.0))
O1, O2 = A((math.cos(A1), math.sin(A1), 0.0)), A((math.cos(A2), math.sin(A2), 0.0))
EL = SH + D1 * UP
_d = np.linspace(-.20, .60, 1601); _p = np.where((_d < UP)[:, None], SH + D1 * _d[:, None], EL + D2 * (_d - UP)[:, None])
for _ in range(2): _q = np.concatenate([_p[:1] + (_p[:1] - _p[1:2]) * np.arange(60, 0, -1)[:, None], _p, _p[-1:] + (_p[-1:] - _p[-2:-1]) * np.arange(1, 61)[:, None]]); _p = np.stack([np.convolve(_q[:, i], np.ones(121) / 121, 'valid') for i in range(3)], 1)
_t = norm(np.gradient(_p, axis=0)); _o = np.stack([-_t[:, 1], _t[:, 0], 0 * _d], 1)
def arm(d, o=0.0, z=0.0):
    """왼팔 좌표: 어깨에서 내려간 거리 d, 바깥 o, 앞 z. 팔꿈치에서 둥글게 꺾인다"""
    d = A(d, float); f = lambda T: np.stack([np.interp(d, _d, T[:, i]) for i in range(3)], -1)
    return f(_p) + f(_o) * np.expand_dims(A(o, float), -1) + A((0, 0, 1.0)) * np.expand_dims(A(z, float), -1)
def arm_co(p):
    """세계 좌표 → 팔 좌표 (거리 d, 바깥 o, 앞 z)"""
    k = np.concatenate([np.argmin(((q[:, None, :2] - _p[None, ::4, :2]) ** 2).sum(2), 1) for q in np.array_split(p, len(p) // 4000 + 1)]) * 4
    e = p - _p[k]; return _d[k] + (e * _t[k]).sum(1), (e * _o[k]).sum(1), e[:, 2]

# ───────────────────────── 몸통 ─────────────────────────
BOD = Loft([(.850, .1010, .1245, -.0730), (.870, .0985, .1235, -.0710), (.890, .0965, .1235, -.0700), (.905, .0990, .1265, -.0730), (.922, .1025, .1300, -.0770), (.945, .0990, .1335, -.0790), (.970, .1015, .1375, -.0830), (1.000, .1060, .1405, -.0870),
            (1.030, .1100, .1345, -.0895), (1.060, .1120, .1210, -.0880), (1.090, .1140, .1010, -.0840), (1.115, .1120, .0820, -.0780), (1.135, .0960, .0690, -.0660), (1.152, .0660, .0560, -.0520)], 2.25)
def bodice():
    """몸판. 허리 위로 천이 살짝 부푼다"""
    def puff(th, y):
        a = np.abs(((th + np.pi) % TAU) - np.pi)
        return .0022 * np.sin(a * 8 + y * 60) * smooth(.955, .925, y) * smooth(.885, .905, y) * smooth(.5, .9, a) + .0016 * np.sin(a * 5 - y * 70) * smooth(.93, .97, y) * smooth(1.06, 1.0, y) * smooth(.6, 1.0, a)
    B = Loft(BOD.R, disp=puff); y = np.r_[np.linspace(.872, 1.10, 34), np.linspace(1.10, 1.152, 9)[1:]]; th = np.linspace(-np.pi, np.pi, 97)[:-1]
    return {'bodice': [grid(B(th[None] + 0 * y[:, None], y[:, None] + 0 * th[None]), closed_u=True)]}

# 앞판: 크림색 천과 금테, 놋쇠 매듭 단추 네 줄
PAN = [(.0500, 1.1070), (.0640, 1.0870), (.0715, 1.0500), (.0780, 1.0180), (.0775, .9900), (.0725, .9550), (.0655, .9180), (.0635, .8800)]
FROG = ((1.0705, .0515), (1.0255, .0515), (.9745, .0460), (.9255, .0415))
def front():
    out = {}; fn = lambda a, b: BOD.front(a, b); R = A(PAN)
    top = [(.0330, 1.1300), (.0120, 1.1520)]
    P = np.vstack([R[::-1], A(top), A(top)[::-1] * A((-1, 1)), R * A((-1, 1))])
    out['panel'] = [panel(fn, outline(P, .006), th=.0040, off=.0004, h=.009, r=.002)]
    # 앞단: 살짝 도드라진 가운데 띠
    k = [(-.0092, .880), (.0092, .880), (.0092, 1.150), (-.0092, 1.150)]
    out['panel'].append(panel(fn, outline(k, .006), th=.0016, off=.0040, h=.008, r=.0010))
    gd = []
    for s in (1, -1):
        q = spline(np.vstack([[(.0420, 1.1160)], R]), 46); x, y = q[:, 0] * s - .0052 * s, q[:, 1]; n = BOD.normal(BOD.theta(x, y), y)
        gd.append(strap(BOD.front(x, y), n, .0056, .0034, off=.0036, e=4))
    out['ptrim'] = gd
    fr = []; bt = []
    for y, x in FROG:
        q = np.linspace(-x, x, 25); n = BOD.normal(BOD.theta(q, y + 0 * q), y + 0 * q)
        fr.append(strap(BOD.front(q, y + 0 * q), n, .0060, .0030, off=.0038, cap=False))
        for o in (-.0030, .0030): fr.append(sweep(BOD.front(q, y + o + 0 * q, .0062), .0031, .0028, n=8, up=(0, 1, 0), cap=(False, False)))
        for s in (-1, 1): c = BOD.front(s * x, y, .0046); bt.append(button(c, BOD.normal(BOD.theta(s * x, y), y), .0088, .0100, 20, rim=False)); fr.append(button(BOD.front(s * x, y, .0042), BOD.normal(BOD.theta(s * x, y), y), .0106, .0030, 20, rim=False))
    out['frog'] = fr + bt
    out['pbtn'] = [button(BOD.front(0.0, y, .0052), BOD.normal(0.0, y), .0046, .0026, 14) for y in (1.1095, 1.0520, .9490)]
    return out

# ───────────────────────── 옷깃과 리본 ─────────────────────────
def collar_at(a, t):
    """목을 두르는 세운 깃. a: 정면 0에서 뒤 π까지의 각, t: 아래 0 → 위 1"""
    k = np.abs(a); f = smooth(1.55, .10, k)
    y0 = lerp(1.1560, 1.1470, f); y1 = np.where(k < 1.30, lerp(1.2060, 1.1905, clamp((1.30 - k) / 1.06)), lerp(1.2060, 1.2145, smooth(1.30, 2.8, k)))
    y = lerp(y0, y1, t); w = lerp(.0490, .0482, t); zf = lerp(.0560, .0600, t); zb = lerp(-.0480, -.0430, t)
    c, q = np.cos(a), np.sin(a); zc = .006
    return np.stack([w * np.sign(q) * np.abs(q) ** .92, y, zc + np.where(c > 0, zf - zc, zc - zb) * np.sign(c) * np.abs(c) ** .92], -1)
def collar():
    out = {}; nv, nu = 11, 72; t = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu)
    a0 = lerp(.020, .245, t ** .8)                                   # 앞이 V자로 벌어진다
    an = np.sign(u)[None] * (np.pi - (np.pi - a0[:, None]) * np.abs(u)[None]) if False else (a0[:, None] + (TAU - 2 * a0[:, None]) * ((u + 1) / 2)[None])
    an = np.where(an > np.pi, an - TAU, an); P = collar_at(an, np.broadcast_to(t[:, None], an.shape)); g = shell(P, .0040)
    out['collar'] = [g]
    # 금테: 위와 앞 가장자리
    N = grid_normals(P); e = np.vstack([P[:, 0], P[-1, 1:-1], P[::-1, -1]]); ne = np.vstack([N[:, 0], N[-1, 1:-1], N[::-1, -1]]); c = P.mean((0, 1))
    inw = []
    for i in range(len(e)):
        inw.append(0)
    T = norm(np.gradient(e, axis=0)); X = norm(np.cross(ne, T)); s = np.sign(((c - e) * X).sum(1)); s[s == 0] = 1; up = A((0, -1.0, 0)); X = X * np.where((X @ up) * (np.arange(len(e)) >= nv - 2) * (np.arange(len(e)) <= len(e) - nv + 1) < 0, -1, 1)[:, None]
    q = e + X * .0034 * np.where(np.arange(len(e)) < nv - 1, 1, 1)[:, None]
    q, ne = resample(q, 170), resample(ne, 170)
    for _ in range(5): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4; ne[1:-1] = (ne[:-2] + 2 * ne[1:-1] + ne[2:]) / 4
    out['ctrim'] = [strap(q, ne, .0038, .0032, off=.0002, e=4)]
    # 목 뒤 아래를 두르는 리본
    a = np.linspace(-np.pi, np.pi, 65)[:-1]; f = smooth(1.75, .0, np.abs(a)); y = lerp(1.1745, 1.1500, f); w = lerp(.0520, .0525, f); c_, q_ = np.cos(a), np.sin(a)
    P = np.stack([w * q_, y, .004 + np.where(c_ > 0, .0620, .0520) * c_], 1); n = np.stack([q_, .25 + 0 * a, c_], 1)
    out['ribbon'] = [strap(P, n, .0062, .0040, closed=True)]
    return out

KNOT = A((0.0, 1.1405, .0800))
def bow():
    out = {'bow': []}; K = KNOT
    # 매듭
    def knot(p):
        q = p - K; f = sd_ell(q, (0, 0, 0), (.0112, .0128, .0098)); return f - .0012 * np.cos(q[:, 0] * 900) * smooth(.006, -.004, q[:, 1])
    out['bow'].append(sdf_mesh(knot, K - .018, K + .018, .0020, relax=1))
    for s in (1, -1):
        # 고리: 앞 겹이 나갔다가 바깥에서 접혀 뒤 겹으로 돌아온다
        top = spline([(.0070, 1.1500, 0), (.0280, 1.1475, 0), (.0480, 1.1375, 0), (.0640, 1.1235, 0)], 24)[:, :2]; bot = spline([(.0070, 1.1320, 0), (.0205, 1.1195, 0), (.0350, 1.1060, 0), (.0500, 1.0985, 0)], 24)[:, :2]
        t = np.linspace(0, 1, 24); bu = np.sin(np.pi * clamp(t * .94 + .03) ** .72); nv = 17; w = np.linspace(0, 1, nv)
        def lay(front):
            Q = np.zeros((nv, 24, 3)); Q[..., :2] = bot[None] + (top - bot)[None] * w[:, None, None]
            pl = .0021 * np.cos(w[:, None] * np.pi * 4.0) * (1 - t[None]) ** .8 + .0014 * np.cos(w[:, None] * np.pi * 2 + .5) * t[None]
            arch = .0035 * np.sin(w * np.pi)[:, None]
            Q[..., 2] = (KNOT[2] + .0035 + .0105 * bu[None] - .0110 * t[None] ** 1.6 + pl + arch) if front else (KNOT[2] - .0040 - .0040 * bu[None] - .0070 * t[None] ** 1.6 - arch * .5); return Q
        F_, B_ = lay(True), lay(False); mid = (F_[:, -1] + B_[:, -1]) / 2; R_ = (F_[:, -1:, 2] - B_[:, -1:, 2]) / 2; an = np.linspace(np.pi / 2, -np.pi / 2, 7)[1:-1]; tip = mid[:, None] + np.stack([np.cos(an)[None] * R_ * .8 + 0 * mid[:, :1], -np.cos(an)[None] * R_ * .55, np.sin(an)[None] * R_], -1)
        Q = np.concatenate([F_, tip, B_[:, ::-1]], 1); Q[..., 0] *= s; g = shell(Q if s > 0 else Q[:, ::-1], .0024); g.attr['bt'] = clamp((np.abs(g.v[:, 0]) - .007) / .055); out['bow'].append(g)
        # 늘어진 끝: 가슴의 곡면을 따라 흐른다
        L = [(.0012, 1.1345), (.0085, 1.1330), (.0260, 1.1050), (.0405, 1.0800), (.0505, 1.0620), (.0385, 1.0605), (.0250, 1.0455), (.0190, 1.0700), (.0100, 1.1050)]
        w = lambda x, y, s=s: .0096 + .0040 * np.sin(np.abs(x) * 160 + 1.0 + s * .4) * smooth(1.125, 1.075, y) + .0055 * smooth(1.095, 1.050, y) + .0040 * smooth(1.11, 1.135, y)
        fn = lambda x, y, s=s: BOD.front(x, y) + A((0, .10, 1.0)) * w(x, y)[..., None]
        out['bow'].append(panel(fn, outline([(s * x, y) for x, y in L], .005), th=.0034, off=0.0, h=.007, r=.0015))
    return out

# ───────────────────────── 케이프 ─────────────────────────
CFR = [(0, .0560, 1.1520), (.12, .0650, 1.1330), (.26, .0790, 1.1050), (.42, .0880, 1.0720), (.62, .0890, 1.0300), (.80, .0865, .9900), (1.0, .0850, .9500)]     # 앞: 비율, z, y
CSD = [(0, .0515, 1.1735), (.12, .0700, 1.1710), (.28, .1060, 1.1625), (.42, .1370, 1.1510), (.53, .1565, 1.1290), (.65, .1710, 1.0960), (.80, .1920, 1.0500), (1.0, .2240, .9990)]     # 옆: x, y
CBK = [(0, -.0500, 1.1770), (.12, -.0610, 1.1560), (.28, -.0735, 1.1230), (.45, -.0860, 1.0870), (.65, -.0980, 1.0420), (.83, -.1080, 1.0020), (1.0, -.1175, .9640)]     # 뒤: z, y
CEDGE = [(0, .0060), (.12, .0220), (.24, .0470), (.32, .0590), (.45, .0690), (.62, .0820), (.80, .0915), (1.0, .0975)]           # 앞섶의 x
def cape_at(th, v):
    """어깨를 덮는 천. th: 정면 0, 옆 π/2, 뒤 π. v: 목 0 → 자락 1"""
    v = clamp(v); f, s, b = curve1(CFR, v), curve1(CSD, v), curve1(CBK, v); c, q = np.cos(th), np.sin(th); e = 2.15; zc = -.026 + 0 * v
    x = s[..., 0] * np.sign(q) * np.abs(q) ** (2 / e); fr = c > 0; ac = np.abs(c)
    z = zc + np.where(fr, f[..., 0] - zc, zc - b[..., 0]) * np.sign(c) * ac ** (2 / e)
    k = smooth(0, 1, ac) ** .9; y = lerp(s[..., 1], np.where(fr, f[..., 1], b[..., 1]), k)
    # 팔을 따라 생기는 부드러운 골
    a = np.abs(((th + np.pi) % TAU) - np.pi); w = smooth(.30, 1.0, v); d = -.0075 * w * np.exp(-((a - .82) / .15) ** 2) + .0040 * w * np.exp(-((a - 1.10) / .13) ** 2) - .0070 * w * np.exp(-((a - 2.32) / .17) ** 2) + .0035 * w * np.exp(-((a - 2.66) / .15) ** 2) + .0030 * w * np.sin(a * 6)* smooth(2.6, 3.1, a)
    r = norm(np.stack([x, 0 * x, z - zc], -1)); return np.stack([x, y, z], -1) + r * d[..., None]
def under(p, gap):
    """몸통·소매 속으로 들어간 깊이 (겉면에서 gap만큼 띄운 값)"""
    q = p.reshape(-1, 3).copy(); q[:, 0] = np.abs(q[:, 0]); y = clamp(q[:, 1], .851, 1.151); w, zf, zb, e, zc = BOD.at(y); D = np.where(q[:, 2] > zc, zf - zc, zc - zb)
    k = ((q[:, 0] / w) ** e + (np.abs(q[:, 2] - zc) / D) ** e) ** (1 / e); a = np.where(q[:, 1] < 1.150, (1 - k) * np.minimum(w, D) + gap, -1)
    d, o, z = arm_co(q); r = curve1(SLR, clamp(d, -.040, SEND)); b = np.where(d > -.045, r + gap - np.hypot(o - .001, z + .003), -1); return np.maximum(np.maximum(a, b), 0).reshape(p.shape[:-1])
def cape():
    out = {}; nv, nu = 34, 128; v = np.linspace(0, 1, nv); u = np.linspace(0, 1, nu)
    ex = curve1(CEDGE, v); s = curve1(CSD, v)[..., 0]; t0 = np.arcsin(clamp(ex / s) ** (2.15 / 2))
    TH = t0[:, None] + (TAU - 2 * t0[:, None]) * u[None]; TH = np.where(TH > np.pi, TH - TAU, TH)
    P = cape_at(TH, np.broadcast_to(v[:, None], TH.shape))
    P0 = P.copy(); N = -grid_normals(P)
    for _ in range(10):
        d = under(P, .0080) * smooth(.02, .16, v)[:, None]
        if d.max() < 2e-4: break
        P = P + N * (d * 1.02)[..., None]
    # 밀린 자리가 울퉁불퉁하지 않게 고른다
    D = ((P - P0) * N).sum(2)
    for _ in range(3):
        E = np.pad(D, ((2, 2), (2, 2)), mode='edge'); M_ = np.max([np.roll(np.roll(E, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)[2:-2, 2:-2]; D = np.maximum(D, M_ * .92)
    for _ in range(6): E = np.pad(D, 1, mode='edge'); D = (E[:-2, 1:-1] + E[2:, 1:-1] + E[1:-1, :-2] + E[1:-1, 2:] + 4 * D) / 8
    P = P0 + N * D[..., None]; global CAPE; CAPE = P
    g = shell(P[::-1], .0050); out['cape'] = [g]
    # 금테: 앞섶과 자락을 한 줄로 두른다
    N = grid_normals(P[::-1])[::-1]; e = np.vstack([P[4:, 0], P[-1, 1:-1], P[4:, -1][::-1]]); ne = np.vstack([N[4:, 0], N[-1, 1:-1], N[4:, -1][::-1]]); k = nv - 4
    # 안쪽으로 테의 반 너비만큼 들인다
    iv = lambda a: norm(a); IN = np.vstack([norm(P[4:, 3] - P[4:, 0]), norm(P[-3, 1:-1] - P[-1, 1:-1]), norm(P[4:, -4] - P[4:, -1])[::-1]])
    IN[k - 1] = norm(IN[k - 1] + IN[k]) * 1.35; IN[-k] = norm(IN[-k] + IN[-k - 1]) * 1.35
    q = resample(e + IN * .0052, 300); nn = norm(np.stack([np.interp(np.linspace(0, 1, 300), np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))] / np.linalg.norm(np.diff(e, axis=0), axis=1).sum(), ne[:, i]) for i in range(3)], 1))
    out['ctrim2'] = [strap(q, nn, .0056, .0036, off=-.0004, e=4)]
    # 앞 모서리의 금 장식 (세 잎)
    lf = []
    for sg in (1, -1):
        L = [(.1020, .9680), (.1040, .9900), (.1075, .9925), (.1120, .9925), (.1155, .9905), (.1170, .9870), (.1210, .9870), (.1235, .9835), (.1225, .9795), (.1245, .9770), (.1230, .9735), (.1140, .9700)]
        def fn(a, b, sg=sg):
            # 정면에서 본 자리에 얹는다: 케이프 격자의 앞쪽에서 가장 가까운 칸을 찾아 사이를 잇는다
            a, b = np.broadcast_arrays(A(a, float), A(b, float)); G = P[12:, :34] if sg > 0 else P[12:, -34:][:, ::-1] * A((1, 1, 1)); X_ = np.abs(G[..., 0]); q = np.stack([np.abs(a), b], -1).reshape(-1, 2)
            i = np.argmin((X_.ravel()[None] - q[:, :1]) ** 2 + (G[..., 1].ravel()[None] - q[:, 1:]) ** 2, 1); k = np.argsort((X_.ravel()[None] - q[:, :1]) ** 2 + (G[..., 1].ravel()[None] - q[:, 1:]) ** 2, 1)[:, :6]
            zz = []
            for j in range(len(q)):
                M_ = np.c_[X_.ravel()[k[j]], G[..., 1].ravel()[k[j]], np.ones(6)]; c_, *_ = np.linalg.lstsq(M_, G[..., 2].ravel()[k[j]], rcond=None); zz.append(c_ @ A((q[j, 0], q[j, 1], 1.0)))
            return np.stack([a, b, A(zz).reshape(a.shape)], -1)
        lf.append(panel(fn, outline([(sg * x, y) for x, y in L], .004), th=.0030, off=.0004, h=.006, r=.0012))
    out['leaf'] = lf
    return out

# ───────────────────────── 치마 ─────────────────────────
SKI = Loft([(.900, .0950, .1210, -.0690), (.880, .0985, .1235, -.0710), (.852, .1080, .1290, -.0820), (.800, .1390, .1490, -.1030), (.750, .1640, .1660, -.1260), (.700, .1900, .1820, -.1500), (.642, .2170, .2020, -.1790), (.600, .2340, .2130, -.1970),
            (.550, .2530, .2270, -.2170), (.500, .2700, .2390, -.2360), (.440, .2880, .2510, -.2560)], 2.05)
HEM = .4680
KNI = (.590, 2.545)                                                     # 앞뒤 폭이 옆 폭을 덮는 자리 (정면·뒷면 도면의 긴 먹선)
INV = ((1.105, .085, .0150), (2.020, .080, .0120))                      # 옆 폭에 접어 넣은 주름: 가운데, 반 너비, 깊이
def pleat(th, y):
    a = np.abs(((th + np.pi) % TAU) - np.pi); t = clamp((.858 - y) / .39); g = t ** .8; d = 0 * a
    c = KNI[0]; d = d - .0250 * g * smooth(c - .012, c + .016, a) * (1 - smooth(c + .03, c + .40, a)) ** 1.4
    c = KNI[1]; d = d - .0250 * g * smooth(c + .012, c - .016, a) * (1 - smooth(c - .03, c - .40, a)) ** 1.4
    for c, w, D in INV: ww = w * lerp(.45, 1.0, t); d = d - D * g * smooth(ww, ww * .55, np.abs(a - c))
    # 폭마다 부드러운 골과 허리의 잔주름
    fr = smooth(.0, .5, a) * smooth(np.pi, 2.7, a)
    return d + .0060 * t * np.cos(a * 5.2 + .2) * smooth(.05, .4, a) + .0045 * t * np.exp(-((a - .16) / .10) ** 2) + .0020 * np.sin(a * 17 + np.sin(a * 5) * 2) * smooth(.872, .842, y) * smooth(.74, .82, y) * lerp(.45, 1, fr)
def th_samples(n=176):
    t = list(np.linspace(-np.pi, np.pi, n, endpoint=False))
    for s in (1, -1):
        for c in KNI: t += list(s * (c + np.linspace(-.016, .020, 8)))
        for c, w, _ in INV: t += list(s * (c + w * np.linspace(-1, 1, 13)))
    t = np.unique(np.round(t, 5)); return t[np.r_[True, np.diff(t) > .0035]]
def skirt():
    out = {}; S = Loft(SKI.R, disp=pleat); th = th_samples(); y = np.r_[np.linspace(HEM, .52, 7), np.linspace(.52, .84, 18)[1:], np.linspace(.84, .893, 7)[1:]]
    P = S(th[None] + 0 * y[:, None], y[:, None] + 0 * th[None]); g = shell(P, .0050, closed_u=True); g.attr['th'] = np.arctan2(g.v[:, 0], g.v[:, 2]); out['skirt'] = [g]
    # 속치마: 잔주름이 잡힌 하얀 자락
    n = 340; a = np.linspace(-np.pi, np.pi, n, endpoint=False); yy = np.linspace(0, 1, 12); rows = []
    ph = a * 30 + 2.2 * np.sin(a * 7) + 1.1 * np.sin(a * 13 + 1)
    for v in yy:
        y0 = lerp(.520, .4300, v); k = smooth(HEM + .012, .4400, y0); lo = smooth(HEM + .004, .4300, y0); f = np.full(n, y0); N = SKI.normal(a, np.maximum(f, .4405))
        q = SKI(a, np.maximum(f, .4405)) + N * (pleat(a, np.maximum(f, HEM)) * lerp(1, .55, lo) - .0128 + .0065 * lo + (.0058 * np.sin(ph) + .0024 * np.sin(ph * 2 + .7)) * k)[:, None]; q[:, 1] = y0 + .0042 * np.cos(ph) * k; rows.append(q)
    out['frill'] = [shell(np.stack(rows)[::-1], .0026, closed_u=True)]
    return out

# ───────────────────────── 벨트와 가방 ─────────────────────────
def belt():
    out = {'belt': [], 'buckle': [], 'keeper': [], 'bag': [], 'bagflap': [], 'bagbtn': []}
    B = Loft([(.850, .1030, .1290, -.0760), (.880, .1000, .1275, -.0735), (.910, .1005, .1300, -.0755)], 2.25)
    a = np.linspace(-np.pi, np.pi, 109)[:-1]; y0 = lambda t: .8850 - .0040 * np.cos(t)
    P = B(a, y0(a)); N = B.normal(a, y0(a)); out['belt'].append(strap(P, N, .0165, .0058, closed=True))
    q = np.linspace(.20, .80, 18); out['belt'].append(strap(B(q, y0(q)), B.normal(q, y0(q)), .0158 * np.minimum(1, np.linspace(1, 0, 18) * 3.4 + .28) ** .6, .0050, off=.0050))
    q = np.linspace(.555, .645, 5); out['keeper'].append(strap(B(q, y0(q)), B.normal(q, y0(q)), .0186, .0056, off=.0098, cap=False, n=16)); q = np.linspace(.555, .645, 5)
    for g_ in (1, -1): out['keeper'].append(strap(B(q, y0(q) + g_ * .0178, .0050), A((0, float(g_), 0)), .0066, .0030, cap=False))
    c, X, Y, Z = B.frame(0.0, float(y0(0.0)) - .0015); c = c + Z * .0098; out['buckle'].append(frame_loop(c, X, Y, Z, .0240, .0178, .0042, .26, 44)); out['buckle'].append(sweep(np.stack([c - X * .0240, c - X * .0140 + Z * .0034, c - X * .0045 + Z * .0030]), [.0026, .0025, .0019], n=8, up=Z))
    # 비스듬히 걸친 둘째 벨트: 오른쪽 허리에서 왼쪽 가방으로
    S = Loft([(r[0], r[1] + .0045, r[2] + .0045, r[3] - .0045) for r in SKI.R], 2.05); x_ = np.sin(a); ys = .8390 - .0310 * x_ - .0040 * np.cos(a) + .0060 * x_ ** 2
    P = S(a, ys); N = S.normal(a, ys); out['belt'].append(strap(P, N, .0118, .0052, closed=True)); f = lambda t: .8390 - .0310 * np.sin(t) - .0040 * np.cos(t) + .0060 * np.sin(t) ** 2
    q = np.linspace(.05, .62, 16); out['belt'].append(strap(S(q, f(q)), S.normal(q, f(q)), .0112 * np.minimum(1, np.linspace(1, 0, 16) * 3.2 + .3) ** .6, .0046, off=.0045))
    t = .245; c, X, Y, Z = S.frame(t, float(f(t))); T = norm(S(t + .03, f(t + .03)) - S(t - .03, f(t - .03))); X = T; Y = np.cross(Z, X); c = c + Z * .0072; out['buckle'].append(frame_loop(c, X, Y, Z, .0125, .0160, .0032, .28, 32)); out['buckle'].append(sweep(np.stack([c + X * .0125, c + Z * .0028, c - X * .0090 + Z * .0022]), .0018, n=6, up=Z))
    # 가방: 왼쪽 골반, 앞을 비스듬히 본다
    th = 1.13; c, X, Y, Z = SKI.frame(th, .776, .0085); Y = norm(A((-.20, .98, .02)) - Z * (A((-.20, .98, .02)) @ Z)); X = np.cross(Y, Z); w, h, d = .0520, .0610, .0360
    o = rounded([(-w * .93, -h), (w * .93, -h), (w, h * .96), (-w, h * .96)], .0110, .005); M_ = lambda m: place(m, c, X, Y, Z); out['bag'].append(M_(slab(o, d, .0085, 5, dome=.0015)))
    # 옆면에 덧댄 이음과 바닥 테두리
    rim = np.c_[rounded([(-w * .93, -h), (w * .93, -h), (w, h * .96), (-w, h * .96)], .0110, .004), np.zeros(1)[0] + np.full(len(rounded([(-w * .93, -h), (w * .93, -h), (w, h * .96), (-w, h * .96)], .0110, .004)), d - .0075)]
    out['bag'].append(M_(sweep(resample(rim, 110, True) * A((1.012, 1.010, 1)), .0022, n=8, up=(0, 0, 1), closed=True)))
    def flap(a, b):
        a, b = A(a, float), A(b, float); k = smooth(h * .62, h * 1.06, b); z = d + .0042 - (d + .004) * np.maximum((b - h * .92) / (h * .16), 0) ** 1.6 * 0 - .0060 * k ** 2; y = b; return c + X * a[..., None] + Y * y[..., None] + Z * (z + .0016 * np.cos(a * 60))[..., None]
    f_ = [(-w * 1.06, h * 1.00), (w * 1.06, h * 1.00), (w * 1.07, -h * .02), (w * .66, -h * .20), (0, -h * .26), (-w * .66, -h * .20), (-w * 1.07, -h * .02)]; out['bagflap'].append(panel(flap, rounded(f_, A((.005, .005, .012, .014, .02, .014, .012)), .004), th=.0050, off=0, h=.008))
    a_ = np.linspace(0, 1, 12); ov = np.stack([c + Y * (h * 1.00 + .0055 * math.sin(math.pi * k * .5 + 0) ** 1.0) + Z * lerp(d + .001, -.004, k) for k in a_]); out['bagflap'].append(strap(ov, norm(Y + 0 * Z), w * 1.06, .0050, off=-.0010, cap=False))
    y1, y2 = h * .30, -h * .58; sp = np.stack([c + X * .006 + Y * lerp(y1, y2, k) + Z * (d + .0085 + .0012 * math.sin(k * 5)) for k in np.linspace(0, 1, 12)]); out['bag'].append(strap(sp, Z, .0072 * np.r_[np.ones(9), .92, .75, .45], .0036))
    k = c + X * .006 - Y * h * .10 + Z * (d + .0125); out['bagbtn'].append(frame_loop(k, X, Y, Z, .0112, .0092, .0022, .28, 28)); out['bagbtn'].append(sweep(np.stack([k + Y * .0090, k + Z * .0018, k - Y * .0050 + Z * .0015]), .0014, n=6, up=Z))
    # 벨트에서 가방으로 내려오는 고리 둘
    for sx in (-.70, .72):
        p0 = c + X * w * sx + Y * h * 1.02 + Z * d * .30; t = th + sx * .24; p1 = S(t, float(f(t)) + .004, .006); p2 = S(t, float(f(t)) + .013, .001); q = spline([p0, lerp(p0, p1, .5) + Z * .003, p1, p2], 12); out['belt'].append(strap(q, Z, .0062, .0036))
    return out

# ───────────────────────── 다리 ─────────────────────────
LEGK = [(0.060, 0.0665, -0.0140, 0.0290, 0.0300), (0.110, 0.0675, -0.0150, 0.0275, 0.0285), (0.200, 0.0720, -0.0165, 0.0282, 0.0290), (0.250, 0.0728, -0.0180, 0.0322, 0.0362), (0.300, 0.0750, -0.0155, 0.0398, 0.0425), (0.335, 0.0752, -0.0110, 0.0418, 0.0440), (0.385, 0.0715, 0.0040, 0.0418, 0.0438), (0.420, 0.0705, 0.0100, 0.0428, 0.0445), (0.500, 0.0720, 0.0120, 0.0490, 0.0520), (0.600, 0.0730, 0.0140, 0.0580, 0.0620), (0.700, 0.0700, 0.0160, 0.0650, 0.0720)]
def stocking():
    def sd(p):
        q = p.copy(); q[:, 0] = np.abs(q[:, 0]); k = curve1(LEGK, clamp(q[:, 1], .06, .70)); r = np.sqrt(((q[:, 0] - k[:, 0]) / k[:, 2]) ** 2 + ((q[:, 2] - k[:, 1]) / k[:, 3]) ** 2); f = (r - 1) * np.minimum(k[:, 2], k[:, 3])
        # 무릎뼈와 오금
        f = f - .0035 * np.exp(-((q[:, 1] - .392) / .020) ** 2 - ((q[:, 0] - k[:, 0]) / .022) ** 2) * (q[:, 2] > 0) - .0025 * np.exp(-((q[:, 1] - .300) / .050) ** 2) * smooth(.0, -.03, q[:, 2])
        f = smax(f, .085 - q[:, 1], .004); f = smax(f, q[:, 1] - .72, .01); hip = sd_ell(p, (0, .765, .022), (.098, .092, .088)); f = smin(f, hip, .035)
        return np.where((p[:, 1] < .63), np.maximum(f, .0012 - q[:, 0]), f)
    return {'stocking': [sdf_mesh(sd, (-.16, .08, -.11), (.16, .865, .13), .0062, relax=2)]}

FOOT_YAW = .12
FOOT = A((.0690, 0.0, .0080))
def boot():
    """왼발. 목이 접힌 발목 부츠"""
    out = {}; lean = lambda y: .0030 * smooth(.08, .20, y)
    def sd(p):
        q = p.copy(); q[:, 0] -= lean(p[:, 1]); e = A((1.03, 1, 1))
        f = sd_cap(q * e, (0, .080, -.0200), (0, .165, -.0205), .0370, .0380); f = smin(f, sd_ell(q, (0, .052, -.0240), (.0365, .052, .0425)), .026)
        f = smin(f, sd_cap(q, (0, .076, .0060), (.0005, .046, .0560), .0315, .0320), .026); f = smin(f, sd_ell(q, (.0015, .0350, .0780), (.0425, .0325, .0500)), .024); f = smax(f, .0150 - p[:, 1], .006)
        w = [((-.04, .118, .012), (.040, .106, .016), 1.2), ((-.04, .100, .020), (.036, .112, .012), 1.0), ((-.036, .122, -.02), (.025, .108, -.05), 1.1), ((.040, .118, -.012), (-.02, .122, -.052), 1.0), ((-.030, .058, .058), (.034, .056, .060), .6), ((.038, .135, .004), (.030, .100, .02), .7), ((-.038, .135, .004), (-.030, .100, .02), .7)]
        return np.maximum(f - wrinkle(q, w, .0032, .0062), p[:, 1] - .175)
    out['boot'] = [sdf_mesh(sd, (-.07, .008, -.085), (.07, .185, .145), .0048, relax=2)]
    sole = [(0, .1330), (.018, .1280), (.034, .1130), (.0440, .0870), (.0430, .0560), (.0365, .0240), (.0335, -.004), (.0355, -.0310), (.0310, -.0560), (.0165, -.0680), (0, -.0705), (-.0165, -.0680), (-.0310, -.0560), (-.0345, -.0310), (-.0315, -.004), (-.0335, .0240), (-.0390, .0560), (-.0405, .0870), (-.0320, .1130), (-.0175, .1280)]
    o = spline(sole, 72, closed=True) * A((.93, .97, 1))[:2]; flat = lambda o, y0, y1, r=.003: slab(o * A((1, -1)), y1 - y0, r, 3).xf(rot('x', -math.pi / 2), (0, y0, 0))
    m = flat(o, .0050, .0205); z = m.v[:, 2]; m.v[:, 1] += .0060 * smooth(.08, .14, z) + (.0100 * smooth(.030, -.005, z)) * (m.v[:, 1] < .014); m.n = None; out['sole'] = [m]
    hl = o[o[:, 1] < -.008]; hl = np.vstack([hl, [(-.034, -.008)], [(.034, -.008)]]); hl = hl[np.argsort(np.arctan2(hl[:, 1] + .034, hl[:, 0]))]; out['sole'].append(flat(hl, 0.0, .0170, .002))
    # 접은 목
    rows = []
    for t, y, r, k in ((0, .160, .0405, 0), (1, .180, .0430, 0), (2, .192, .0465, 0), (3, .1940, .0505, .05), (4, .1860, .0533, .25), (5, .1720, .0545, .5), (6, .1550, .0555, .8), (7, .1360, .0575, 1.0)):
        gap = .06 + .34 * k; aa = gap + (TAU - 2 * gap) * np.linspace(0, 1, 60); wv = .0014 * np.sin(aa * 5 + 1) * k; dip = -.0100 * smooth(1.0, .3, np.minimum(aa, TAU - aa)) * smooth(0, .3, k) + .0100 * smooth(.6, .1, np.minimum(aa, TAU - aa)) * (k < .2) * -1.2
        rows.append(np.stack([np.sin(aa) * (r + wv) * .97 + lean(y), y + dip, np.cos(aa) * (r + wv) - .0205], 1))
    out['cuff'] = [shell(np.stack(rows)[::-1], .0052)]
    # 발목을 두르는 끈과 버클
    n = 44; a = np.linspace(-2.5, 2.5, n); C0 = A((0, .060, -.004)); P = A([(math.sin(t * .95) * .05, .088 - .034 * (abs(t) / 2.5) ** 1.5, .046 - .075 * (abs(t) / 2.5) ** 1.2) for t in a]); d = norm(P - C0); lo, hi = np.zeros(n), np.full(n, .11)
    for _ in range(24): mid = (lo + hi) / 2; v = sd(C0 + d * mid[:, None]); lo, hi = np.where(v < 0, mid, lo), np.where(v < 0, hi, mid)
    P = resample(C0 + d * lo[:, None], n)
    for _ in range(3): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    N = grad(sd, P); out['bstrap'] = [strap(P, N, .0088, .0042, off=.0004)]
    q, T = along(P, .735); Z = grad(sd, q[None])[0]; X = norm(T - Z * (T @ Z)); Y = np.cross(Z, X); c = q + Z * .0072; out['bbuckle'] = [frame_loop(c, X, Y, Z, .0118, .0135, .0028, .28, 28), sweep(np.stack([c - X * .0118, c + Z * .0022, c + X * .0060 + Z * .0018]), .0016, n=6, up=Z)]
    q0 = np.stack([q + X * t + Z * (.0072 + .0022 * smooth(0, .02, t) - .0030 * smooth(.012, .034, t)) for t in np.linspace(-.004, .030, 9)]); out['bstrap'].append(strap(q0, Z, .0074 * np.r_[np.ones(6), .95, .8, .5], .0036))
    R = rot('y', FOOT_YAW); return {k: [join(v).xf(R, FOOT)] for k, v in out.items()}

# ───────────────────────── 소매 ─────────────────────────
SLR = [(-.040, .004), (-.037, .0130), (-.030, .0215), (-.020, .0290), (-.006, .0345), (.012, .0368), (.050, .0388), (.100, .0392), (.150, .0402), (.190, .0432), (.215, .0445), (.250, .0462), (.300, .0520), (.340, .0582), (.3835, .0650)]
SEND = .3835
def slv_c(d):
    """소매 가운데의 바깥·앞 치우침"""
    k = curve1([(-.05, 0, 0), (.05, .0010, -.003), (.15, .0010, -.0070), (.21, .0020, -.0080), (.30, .0010, -.0020), (.3835, .0, .0020)], A(d, float)); return k[..., 0], k[..., 1]
def slv(d, a, off=0.0):
    """소매 겉면: 팔을 따라 d, 둘레 a (바깥 0, 앞 π/2)"""
    d, a = np.broadcast_arrays(A(d, float), A(a, float)); r = curve1(SLR, clamp(d, -.040, SEND)); o, z = slv_c(d); f = np.zeros(d.shape)
    for d0, a0, sl, amp, w, ln in ((.150, 2.2, -.022, .0034, .0065, .8), (.176, 1.9, .018, .0046, .0065, .8), (.200, 2.3, -.014, .0052, .0065, .85), (.226, 1.9, .018, .0044, .0065, .8), (.165, -.5, .020, .0034, .0065, .8), (.196, -.9, -.018, .0044, .0065, .8), (.224, -.5, .016, .0036, .0065, .8), (.255, 2.2, -.03, .0030, .008, .9), (.285, -.9, .03, .0026, .009, .9)):
        x = ((a - a0 + np.pi) % TAU) - np.pi; t = (d - d0 - sl * x) / w; f = f + amp * (np.exp(-t * t) * 1.2 - .45 * np.exp(-(t / 2.2) ** 2)) * np.exp(-(x / ln) ** 2)
    # 넓은 소매는 아래로 갈수록 천천히 물결친다
    f = f + .0030 * np.sin(a * 3 + 1.1) * smooth(.24, .37, d); r = r + f * smooth(-.02, .05, d) + off
    return arm(d, o + np.cos(a) * r, z + np.sin(a) * r * 1.02)
def scallop(a):
    """소맷부리 금 자수의 물결 윗선. 여섯 봉우리, 하나는 바깥 한가운데"""
    return SEND - (.0370 + .0230 * np.abs(np.cos(3 * a)) ** .62)
def sleeve():
    out = {}; n = 60; a = np.linspace(0, TAU, n, endpoint=False); d = np.r_[-.037, -.030, -.020, -.006, np.linspace(.012, SEND, 50)]
    P = slv(d[:, None] + 0 * a[None], a[None] + 0 * d[:, None]); g = shell(P, .0045, closed_u=True); top = fan(P[0], arm(-.040, 0, 0));
    if (top.normals()[-1] @ -D1) < 0: top.flip()
    m = join([g, top]); m.attr['ad'], ao, az = arm_co(m.v); m.attr['an'] = np.arctan2(az, ao); m.attr['back'] = np.r_[g.attr['back'], np.zeros(len(top.v))]; m.attr['ed'] = np.r_[g.attr['ed'], np.ones(len(top.v))]; out['sleeve'] = [m]
    # 금 자수를 덧댄 소맷부리
    n = 156; a = np.linspace(0, TAU, n, endpoint=False); t = np.linspace(0, 1, 12); s = scallop(a); D = s[None] + (SEND + .0012 - s[None]) * t[:, None]; P = slv(D, a[None] + 0 * D, .0030); g = shell(P, .0042, closed_u=True); q = arm_co(g.v); g.attr['ad'] = q[0]; g.attr['an'] = np.arctan2(q[2], q[1]); out['bell'] = [g]
    ring = slv(np.full(n, SEND - .0010), a, .0030); out['bell'].append(sweep(resample(ring, 110, True), .0030, .0026, n=8, closed=True, up=D2)); ring = slv(np.full(n, SEND - .0130), a, .0028); out['bell'].append(sweep(resample(ring, 110, True), .0016, .0016, n=6, closed=True, up=D2)); e = slv(s + .0010, a, .0028); out['bell'].append(sweep(resample(e, 260, True), .0018, .0018, n=6, closed=True, up=D2))
    for x in out['bell'][1:]: q = arm_co(x.v); x.attr['ad'] = q[0]; x.attr['an'] = np.arctan2(q[2], q[1]); x.attr['rim'] = np.ones(len(x.v))
    return out

# ───────────────────────── 맨손 ─────────────────────────
HZ = .004                               # 손은 살짝 앞
FING = {'index': (.0225, (.0300, .0215, .0160), .0076, .06), 'middle': (.0072, (.0325, .0235, .0172), .0079, .012), 'ring': (-.0082, (.0305, .0215, .0163), .0075, -.045), 'pinky': (-.0225, (.0240, .0165, .0140), .0066, -.10)}
KN = .0580                              # 손목에서 손가락 뿌리까지
def finger_joints():
    """편 손의 마디 자리. 손 좌표계: x 손등 바깥, y 손목에서 내려간 거리, z 엄지 쪽"""
    J = {}
    for k, (z, L, r, sp) in FING.items():
        q = [A((0.0, KN - .16 * abs(z - .006), z))]; d = A((0, math.cos(sp), math.sin(sp)))
        for l in L: q.append(q[-1] + d * l)
        J[k] = (q, r)
    d1, d2 = norm(A((-.30, .66, .68))), norm(A((-.22, .92, .32))); a = A((-.0040, .0150, .0210)); b = a + d1 * .0270; c = b + d2 * .0250; J['thumb'] = ([a, b, c, c + d2 * .0195], .0086); return J
WRP = EL + D2 * FO
def hand_to_world(q):
    q = A(q, float); return WRP + D2 * q[..., 1:2] + O2 * q[..., 0:1] + A((0, 0, 1.0)) * (q[..., 2:3] + HZ)
def hand():
    J = finger_joints()
    def sd(p):
        w = lerp(.0215, .0318, smooth(0.0, .040, p[:, 1])); t = lerp(.0172, .0122, smooth(0.0, .052, p[:, 1])); k = np.sqrt((p[:, 0] / t) ** 2 + ((p[:, 2] - .0002) / w) ** 2); f = (k - 1) * np.minimum(t, w) * .9
        f = smax(f, p[:, 1] - (KN + .002) + .16 * np.abs(p[:, 2] - .006), .012); f = smax(f, -.085 - p[:, 1], .004)
        f = smin(f, sd_cap(p, (-.0025, .0060, .0110), (-.0050, .0330, .0270), .0112, .0100), .011); f = f + .0016 * np.exp(-((p[:, 1] - .030) / .016) ** 2 - ((p[:, 2] + .002) / .012) ** 2) * (p[:, 0] < 0)
        for name, (P, r) in J.items():
            d = None
            for i in range(3):
                ra, rb = r * (1 - .075 * i), r * (1 - .075 * (i + 1)); c = sd_cap(p, P[i], P[i + 1], ra, rb); d = c if d is None else smin(d, c, .002)
            for i in (1, 2): d = d - .0005 * np.exp(-((p - P[i]) @ norm(P[i + 1] - P[i]) / .0040) ** 2)
            f = smin(f, d, .0070 if name == 'thumb' else .0042)
        for name, (P, r) in J.items():
            if name != 'thumb': f = smin(f, sd_ell(p, P[0] + A((.0042, .001, 0)), (.0052, .0070, .0056)), .005)
        return f
    m = sdf_mesh(sd, (-.035, -.090, -.048), (.028, .142, .070), .0027, relax=2); hv = m.v.copy(); M = np.stack([O2, D2, A((0, 0, 1.0))], 1); m.v = hand_to_world(m.v); m.n = norm(m.n @ M.T); m.flip(); m.attr['hx'], m.attr['hy'], m.attr['hz'] = hv[:, 0], hv[:, 1], hv[:, 2]
    # 손톱
    nl = []
    for name, (P, r) in J.items():
        d = norm(P[3] - P[2]); up = A((1.0, 0, 0)) if name != 'thumb' else norm(A((.72, .10, .50))); up = norm(up - d * (up @ d)); sd_ = np.cross(d, up); c = P[3] + d * r * .10 + up * r * .74; k = r * .62; o = rounded([(-k, -r * .75), (k, -r * .75), (k * .92, r * .80), (-k * .92, r * .80)], k * .55, .0009); g = slab(o, .0010, .0005, 2, dome=.0007); v = g.v.copy(); g.v = c + sd_ * v[:, :1] + d * v[:, 1:2] + up * (v[:, 2:3] - (v[:, :1] / k) ** 2 * r * .20); q = g.v.copy(); g.v = hand_to_world(g.v); g.n = None; g.attr['hx'], g.attr['hy'], g.attr['hz'] = q[:, 0], q[:, 1], q[:, 2]; nl.append(g)
    return {'hand': [m], 'nail': nl}
