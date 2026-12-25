"""카이의 장비: 등에 멘 보일러와 증기검. 설정화의 뒷면·측면·소품 도면에서 읽었다"""
from kit import *

PC = A((0.0, 0.0, -0.176))        # 보일러 축
def tube(pts, r, n=12, k=40, **o): return sweep(spline(pts, k), r, n=n, **o)
def disc(prof, c, z, n=36):
    """z 방향으로 선 회전체. prof (반지름, 높이)"""
    B = basis(z); return lathe(prof, n).xf(np.stack([B[:, 0], B[:, 2], -B[:, 1]], 1), c)

def pack():
    out = {}
    br, dk, st, le = [], [], [], []
    # 몸통: 아래는 가로 탱크에 물리고 위는 테와 둥근 지붕
    body = [(0.0000, 0.985), (0.0650, 0.987), (0.0735, 1.004), (0.0750, 1.012), (0.0750, 1.168), (0.0760, 1.170), (0.0810, 1.1715), (0.0825, 1.1740), (0.0825, 1.1850), (0.0810, 1.1880), (0.0760, 1.1900), (0.0745, 1.1960), (0.0700, 1.2070),
            (0.0610, 1.2180), (0.0480, 1.2265), (0.0330, 1.2310), (0.0280, 1.2325), (0.0280, 1.2400), (0.0265, 1.2425), (0.0200, 1.2430), (0.0, 1.2430)]
    br.append(lathe(body, 56).xf(None, PC))
    # 굴뚝 마개: 네 기둥 위의 원판
    for a in range(4):
        p = PC + A((math.sin(a * math.pi / 2 + 0.78) * 0.0160, 0, math.cos(a * math.pi / 2 + 0.78) * 0.0160))
        br.append(sweep(np.stack([p + A((0, y, 0)) for y in (1.240, 1.262)]), 0.0030, n=8, cap=(False, False)))
    br.append(lathe([(0.0, 1.2600), (0.0255, 1.2600), (0.0275, 1.2620), (0.0275, 1.2720), (0.0255, 1.2745), (0.0, 1.2765)], 32).xf(None, PC))
    dk.append(lathe([(0.0, 1.2400), (0.0090, 1.2400), (0.0090, 1.2620), (0.0, 1.2620)], 14).xf(None, PC))
    # 테의 못
    rv, rn = [], []
    for i in range(16):
        a = i / 16 * TAU; n = A((math.sin(a), 0, math.cos(a))); rv.append(PC + n * 0.0820 + A((0, 1.1795, 0))); rn.append(n)
    # 압력계
    z = A((0, 0, -1.0)); c = PC + A((0, 1.1020, -0.0700))
    br.append(disc([(0.0400, -0.004), (0.0430, 0.000), (0.0430, 0.0120), (0.0410, 0.0165), (0.0365, 0.0180), (0.0335, 0.0165), (0.0320, 0.0120)], c, z, 48))
    out['pdial'] = [disc([(0.0325, 0.0115), (0.020, 0.0118), (0.0, 0.0120)], c, z, 48)]
    nd = []
    X, Y = A((-1.0, 0, 0)), A((0, 1.0, 0))          # 뒤에서 본 오른쪽은 -x
    P = lambda u, v, h: c + X * u + Y * v + z * h
    nd.append(sweep(np.stack([P(-0.0130, -0.0125, 0.0145), P(0.0, 0.0, 0.0145), P(0.0165, 0.0175, 0.0145)]), [0.0020, 0.0022, 0.0006], [0.0009, 0.0010, 0.0006], n=6, up=z)); nd.append(disc([(0.0045, 0.0118), (0.0040, 0.0160), (0.0, 0.0170)], c, z, 14))
    dk += nd
    # 가로 탱크
    T = A((0.0, 0.9560, -0.176))
    prof = [(0.0, -0.1330), (0.0140, -0.1330), (0.0150, -0.1310), (0.0150, -0.1240), (0.0300, -0.1235), (0.0480, -0.1220), (0.0600, -0.1180), (0.0660, -0.1110), (0.0670, -0.1040), (0.0670, -0.0960), (0.0700, -0.0940), (0.0710, -0.0900), (0.0700, -0.0860), (0.0675, -0.0840),
            (0.0675, -0.0720), (0.0750, -0.0700), (0.0765, -0.0660), (0.0765, -0.0580), (0.0750, -0.0545), (0.0725, -0.0530)]
    full = prof + [(r, -x) for r, x in prof[::-1]]
    br.append(lathe(full, 56, axis='x').xf(None, T))
    for s in (-1, 1):
        for i in range(6):
            a = i / 6 * TAU + 0.3; rv.append(T + A((s * 0.1215, math.sin(a) * 0.0430, math.cos(a) * 0.0430))); rn.append(A((s * 1.0, 0, 0)))
        for a in (-0.55, -0.05, 0.42):
            n = A((0, -math.sin(a), -math.cos(a))); rv.append(T + n * 0.0722 + A((s * 0.0440, 0, 0))); rn.append(n)
    # 몸통과 탱크를 잇는 띠
    def saddle(a0, a1, y0, k=0.0):
        a = np.linspace(a0, a1, 40)
        Pq = np.stack([np.sin(a) * 0.0755, y0 + 0.0 * a, -np.cos(a) * 0.0755], 1); return Pq
    a = np.linspace(-1.45, 1.45, 46); y = 1.0120 + 0.030 * smooth(0.55, 1.25, np.abs(a)) + 0.0
    Pq = PC + np.stack([np.sin(a) * 0.0758, y, -np.cos(a) * 0.0758], 1); Nq = np.stack([np.sin(a), 0 * a, -np.cos(a)], 1)
    br.append(strap(Pq, Nq, 0.0085, 0.0045))
    for i in (4, 12, 20, 25, 33, 41): rv.append(Pq[i] + Nq[i] * 0.0042); rn.append(Nq[i])
    out['privet2'] = [rivets(rv, A(rn), 0.0040, 0.0030, 10)]
    # 강철 관: 지붕 옆에서 솟아 옆구리로 돌아 들어간다 (왼쪽 +x)
    hose = [(0.0560, 1.2130, -0.176), (0.0740, 1.2330, -0.176), (0.1000, 1.2520, -0.176), (0.1280, 1.2470, -0.178), (0.1420, 1.2200, -0.180), (0.1440, 1.1700, -0.182), (0.1430, 1.1250, -0.182), (0.1340, 1.1000, -0.180), (0.1130, 1.0920, -0.178), (0.0920, 1.0920, -0.176)]
    hp = spline(hose, 110); t = np.linspace(0, 1, 110)
    rr = 0.0105 + 0.0009 * np.sign(np.sin(t * 190)) * smooth(0.06, 0.12, t) * smooth(0.95, 0.88, t)
    st.append(sweep(hp, rr, n=14, cap=(False, False)))
    def collar(p, d, r, L): return sweep(np.stack([p - A(d) * L / 2, p - A(d) * L * 0.3, p + A(d) * L * 0.3, p + A(d) * L / 2]), [r * 0.94, r, r, r * 0.94], n=18, cap=(0.15, 0.15))
    p, T1 = along(hp, 0.045); br.append(collar(p, T1, 0.0165, 0.014)); p, T1 = along(hp, 0.085); br.append(collar(p, T1, 0.0145, 0.008))
    p, T1 = along(hp, 0.93); br.append(collar(p, T1, 0.0150, 0.016)); p, T1 = along(hp, 0.60); br.append(collar(p, T1, 0.0130, 0.008))
    br.append(disc([(0.0290, 0.0), (0.0290, 0.006), (0.0260, 0.009), (0.0190, 0.0095)], PC + A((0.0700, 1.0920, 0)), A((1.0, 0, 0)), 28))
    # 작은 세로 통 (오른쪽 -x)
    S = A((-0.1080, 0, -0.178))
    br.append(lathe([(0.0, 1.0420), (0.0260, 1.0420), (0.0310, 1.0450), (0.0320, 1.0500), (0.0320, 1.0560), (0.0300, 1.0580), (0.0300, 1.1320), (0.0315, 1.1340), (0.0315, 1.1390), (0.0290, 1.1420), (0.0200, 1.1540), (0.0110, 1.1580), (0.0110, 1.1640), (0.0, 1.1640)], 32).xf(None, S))
    ep = spline([(-0.0700, 1.1330, -0.176), (-0.0850, 1.1370, -0.176), (-0.0900, 1.1600, -0.177), (-0.0960, 1.1790, -0.178), (-0.1060, 1.1810, -0.178), (-0.1080, 1.1660, -0.178), (-0.1080, 1.1560, -0.178)], 40)
    br.append(sweep(ep, 0.0072, n=12, cap=(False, False))); br.append(disc([(0.0170, 0.0), (0.0170, 0.004), (0.0140, 0.007), (0.0090, 0.0075)], PC + A((-0.0720, 1.1330, 0)), A((-1.0, 0, 0)), 20))
    le.append(strap(S + np.stack([np.sin(np.linspace(0, TAU, 33)[:-1]) * 0.0302, np.full(32, 1.0900), np.cos(np.linspace(0, TAU, 33)[:-1]) * 0.0302], 1), np.stack([np.sin(np.linspace(0, TAU, 33)[:-1]), np.zeros(32), np.cos(np.linspace(0, TAU, 33)[:-1])], 1), 0.0090, 0.0040, closed=True))
    sp = spline([(-0.1080, 1.0440, -0.178), (-0.1100, 1.0200, -0.178), (-0.1180, 1.0030, -0.178), (-0.1230, 0.9900, -0.177)], 20); st.append(sweep(sp, 0.0075, n=12, cap=(False, False)))
    # 등받이 가죽
    k = rounded([(-0.0700, 0.930), (0.0700, 0.930), (0.0620, 1.160), (-0.0620, 1.160)], 0.020, 0.010)
    m = slab(k, 0.0240, 0.0090, 4, back=False); m.xf(None, (0, 0, -0.1290)); le.append(m)
    # 탱크를 매단 가죽끈
    for s in (-1, 1):
        a = np.linspace(-0.2, 3.6, 30); q = T + np.stack([np.full(30, s * 0.0790), np.cos(a) * 0.0676, -np.sin(a) * 0.0676], 1); le.append(strap(q, np.stack([0 * a, np.cos(a), -np.sin(a)], 1), 0.0075, 0.0045))
    out['pbrass'] = br; out['pdark'] = dk; out['psteel'] = st; out['pleather'] = le
    return out
VENT = PC + A((0, 1.2800, 0))

# ───────────────────────── 증기검 ─────────────────────────
# 설정화(kai_sword.png)의 화소를 게임 길이로: 날은 +Z, 등은 +Y, 압력계는 바깥(-X)
SW = 0.00078                                     # 1800폭으로 줄인 그림의 1화소
def sz(px): return 0.075 + (A(px, float) - 513) * SW
def sy(py): return (200 - A(py, float)) * SW
def gear(R, r, n, d, hole=0.0, duty=0.52, bev=0.12):
    """톱니바퀴 (z축, 두께 d, 가운데 0)"""
    pts = []
    for i in range(n):
        a = TAU * i / n; w = TAU / n
        for k, q in ((-0.5, r), (-0.5 + (1 - duty) * .42, r), (-0.5 + (1 - duty) * .5 + bev * .35, R), (0.5 - (1 - duty) * .5 - bev * .35, R), (0.5 - (1 - duty) * .42, r)):
            b = a + k * w; pts.append((math.cos(b) * q, math.sin(b) * q))
    P = outline(pts, 0.006); P = A(P)
    b = d * .5; e = 0.0022
    c = norm(P)
    rows = [(P - c * e, -b), (P, -b + e), (P, b - e), (P - c * e, b)]
    Q = np.stack([np.c_[p, np.full(len(p), z)] for p, z in rows])
    return Q
def sword():
    out = dict(swbrass=[], swlea=[], swblade=[], swcop=[], swdark=[], swrivet=[], swdial=[])
    ax = lambda prof, n=32: lathe(prof, n, 'z')           # (반지름, z)
    # 폼멜: 두툼한 모자, 목 고리, 끝의 홈 나사
    g0, g1 = -0.112, 0.036                               # 손잡이 양 끝
    out['swbrass'].append(ax([(0, g0 - .052), (.0190, g0 - .052), (.0215, g0 - .0500), (.0290, g0 - .0490), (.0315, g0 - .0460), (.0318, g0 - .0140), (.0300, g0 - .0110), (.0262, g0 - .0100), (.0262, g0 + .0010), (.0235, g0 + .0030), (.0200, g0 + .0030)], 36))
    out['swdark'].append(slab(rounded([(-.0170, -.0024), (.0170, -.0024), (.0170, .0024), (-.0170, .0024)], .0010, .003), .0012, .0004, 2).xf(rot('x', math.pi) @ rot('z', .5), (0, 0, g0 - .0522)))
    for s in (-1, 1):
        out['swbrass'].append(button(A((s * .0312, 0, g0 - .030)), (s, 0, 0), .0098, .0036, 20))
        out['swdark'].append(slab(rounded([(-.0072, -.0013), (.0072, -.0013), (.0072, .0013), (-.0072, .0013)], .0005, .002), .0008, .0003, 2).xf(np.stack([rot('x', .7) @ A((0, 1, 0)), rot('x', .7) @ A((0, 0, 1)) * s, A((s, 0, 0))], 1), (s * .0350, 0, g0 - .030)))
    # 손잡이: 가죽을 비스듬히 감고 구리 철사를 둘렀다
    n, m = 40, 70; z = np.linspace(g0, g1, m); a = np.linspace(0, TAU, n, endpoint=False); Aa, Z = np.meshgrid(a, z)
    t = (Z - g0) / (g1 - g0); ph = (Aa / TAU + t * 5.2) % 1.0
    r = .0186 + .0012 * np.sin(t * np.pi) + .0016 * (ph ** .6) - .0014 * smooth(.92, 1.0, ph) - .0004
    Q = np.stack([np.cos(Aa) * r * .92, np.sin(Aa) * r * 1.10, Z], -1); h = grid(Q, closed_u=True); h.attr['ed'] = (np.minimum(ph, 1 - ph) * .028).ravel(); out['swlea'].append(h)
    for k, sg in ((0.0, 1), (0.42, 1), (0.18, -1)):
        u = np.linspace(.03, .97, 90); b = TAU * (k + sg * u * 2.6); rr = .0208 + .0012 * np.sin(u * np.pi)
        out['swcop'].append(sweep(np.stack([np.cos(b) * rr * .92, np.sin(b) * rr * 1.10, lerp(g0, g1, u)], 1), .0011, n=6))
    # 고리와 톱니 코등이
    out['swbrass'].append(ax([(.0190, g1 - .004), (.0255, g1 - .004), (.0275, g1 - .002), (.0275, g1 + .010), (.0255, g1 + .0125), (.0330, g1 + .0130), (.0345, g1 + .0150), (.0345, g1 + .0215)], 36))
    c = .0750; R, r = .0940, .0800; Q = gear(R, r, 14, .036)
    def ring(P2, zz): return np.c_[P2, np.full(len(P2), zz)]
    k = len(Q[0]); an = np.arctan2(Q[0][:, 1], Q[0][:, 0]); C = lambda q: np.stack([np.cos(an) * q, np.sin(an) * q], 1)
    rows = [ring(C(.030), -.010), ring(C(.0600), -.010), ring(C(.0625), -.0115), ring(C(.0645), -.0165)] + list(Q[:]) + [ring(C(.0645), .0165), ring(C(.0625), .0115), ring(C(.0600), .010), ring(C(.030), .010)]
    # 옆면(앞뒤)은 둘레와 안쪽 턱을 잇는다
    G = grid(np.stack(rows), closed_u=True); G.v[:, 2] += c; out['swbrass'].append(G)
    # 코등이 앞 받침과 날을 무는 죔쇠
    out['swbrass'].append(ax([(.0400, c + .008), (.0400, c + .024), (.0375, c + .0270), (.0200, c + .0270)], 36))
    bx = lambda y0, y1, z0, z1, hx, r=.003: slab(rounded([(z0, y0), (z1, y0), (z1, y1), (z0, y1)], r, .006), 2 * hx, min(r, .0025), 3).xf(np.stack([A((0, 0, 1.0)), A((0, 1.0, 0)), A((-1.0, 0, 0))], 1), (hx, 0, 0))
    out['swbrass'].append(bx(sy(256), sy(131), sz(531), sz(566), .0235, .004))
    k = [(sz(560), sy(222)), (sz(560), sy(176)), (sz(577), sy(182)), (sz(582), sy(196)), (sz(582), sy(206)), (sz(577), sy(218))]
    P3 = lambda poly, x0, x1, r=.0025, e=.0018, cc=False: slab(rounded(poly, r, .005), abs(x1 - x0), e, 3, concave=cc).xf(np.stack([A((0, 0, 1.0)), A((0, 1.0, 0)), A((-1.0, 0, 0))], 1), (max(x0, x1), 0, 0))
    out['swbrass'].append(P3(k, -.0190, .0190))
    for s in (-1, 1):
        out['swbrass'].append(button(A((s * .0188, float(sy(201)), float(sz(560)))), (s, 0, 0), .0105, .0060, 22))
        out['swdark'].append(slab(rounded([(-.0078, -.0014), (.0078, -.0014), (.0078, .0014), (-.0078, .0014)], .0005, .002), .0008, .0003, 2).xf(np.stack([rot('x', .8) @ A((0, 1, 0)), rot('x', .8) @ A((0, 0, 1)) * s, A((s, 0, 0))], 1), (s * .0250, float(sy(201)), float(sz(560)))))
    # 칼날: 등에서 날까지 (y, 반두께). 끝은 비스듬히 올라간다
    tipz, topz = float(sz(1700)), float(sz(556))
    zz = np.r_[np.linspace(topz, sz(790), 14), np.linspace(sz(800), sz(840), 7), np.linspace(sz(860), sz(1470), 34)[0:], np.linspace(sz(1490), tipz, 34)[0:]]
    lowk = [(556, 234), (780, 234), (796, 236), (812, 244), (826, 258), (834, 267), (850, 268), (1480, 268), (1520, 262), (1560, 249), (1600, 229), (1640, 201), (1675, 171), (1700, 148)]
    low = np.interp(zz, sz([a for a, _ in lowk]), sy([b for _, b in lowk]))
    bevk = [(556, 233.5), (780, 233.5), (834, 234), (1478, 234), (1520, 214), (1560, 190), (1600, 166), (1628, 149.5), (1700, 147.5)]
    bev = np.interp(zz, sz([a for a, _ in bevk]), sy([b for _, b in bevk])); top = np.full(len(zz), float(sy(147))); H = .0092
    fin = smooth(sz(1700), sz(1560), zz)                                     # 끝으로 갈수록 얇다
    ht = H * lerp(.16, 1.0, fin)
    f0, f1 = sz(850), sz(1432); fy, fr = float(sy(193.5)), .0084
    rows = []
    for i, zq in enumerate(zz):
        def side(y):
            """옆면의 반두께: 홈(풀러)을 판다"""
            zc = clamp(zq, f0 + fr, f1 - fr); d = math.hypot(zq - zc, y - fy); return ht[i] - .0034 * float(smooth(fr, fr * .55, A(d)))
        yb, yl, yt = bev[i], low[i], top[i]
        ys = [yt - .0010, lerp(yt, yb, .10), *[fy + fr * q for q in (1.05, .85, .6, .3, 0, -.3, -.6, -.85, -1.05)], lerp(yt, yb, .92), yb]
        ys = np.sort(np.clip(ys, yb, yt - .0010))[::-1]
        L = [(side(y), y) for y in ys]
        edge = [(.0005, yl)]
        rows.append([(-x, y) for x, y in L] + [(-edge[0][0], yl), (edge[0][0], yl)] + [(x, y) for x, y in L[::-1]] + [(ht[i] * .72, yt), (-ht[i] * .72, yt)])
    Q = np.stack([np.c_[A(r), np.full(len(r), z)] for r, z in zip(rows, zz)])
    B_ = grid(Q[:, ::-1], closed_u=True); cap = fan(Q[0][::-1], Q[0].mean(0), flip=True); tip = fan(Q[-1][::-1], Q[-1].mean(0))
    bl = join([B_, cap, tip]); ang = 34
    out['swblade'].append(sharp(weld(bl), ang))
    # 등에 덮은 놋쇠 증기관: 홈 여섯과 못
    hx = .0168
    poly = [(sz(560), sy(214)), (sz(724), sy(214)), (sz(753), sy(172)), (sz(1104), sy(172)), (sz(1122), sy(138)), (sz(560), sy(138))]
    out['swbrass'].append(sharp(P3([(float(a), float(b)) for a, b in poly], -hx, hx, .0016, .0016, True), 40))
    slot = lambda w, h: rounded([(-w, -h), (w, -h), (w, h), (-w, h)], h * .98, .0022)
    for px in (609, 677, 763, 855, 950, 1047):
        for s in (-1, 1): out['swdark'].append(slab(slot(15.5 * SW, 5.6 * SW), .0010, .0005, 2).xf(np.stack([A((0, 0, 1.0)), A((0, 1.0, 0)) * -s, A((s, 0, 0))], 1), (s * (hx - .0002), float(sy(158)), float(sz(px)))))
    for px in (616, 678, 764, 852, 915, 980, 1044): out['swdark'].append(slab(slot(21 * SW, 5.6 * SW), .0010, .0005, 2).xf(np.stack([A((0, 0, 1.0)), A((1.0, 0, 0)), A((0, 1.0, 0))], 1), (0, float(sy(138)) - .0002, float(sz(px)))))
    rv = []
    for px, py in ((573, 158), (720, 158), (808, 158), (903, 158), (995, 158), (1090, 158), (596, 196), (709, 196)):
        for s in (-1, 1): rv.append(button(A((s * hx, float(sy(py)), float(sz(px)))), (s, 0, 0), .0050, .0030, 12, rim=False))
    for px in (574, 720, 808, 1092):
        rv.append(button(A((0, float(sy(138)), float(sz(px)))), (0, 1, 0), .0050, .0030, 12, rim=False))
    out['swrivet'] = rv
    # 구리 압력통
    cy = float(sy(281)); r = .0275; a, b = float(sz(566)), float(sz(745))
    cyl = lambda prof, n=28: ax(prof, n).xf(None, (0, cy, 0))
    out['swcop'].append(cyl([(0, a), (.011, a + .0008), (.0190, a + .0040), (.0245, a + .0095), (r, a + .0160), (r, b - .0160), (.0245, b - .0095), (.0190, b - .0040), (.011, b - .0008), (0, b)]))
    for q in (595, 712):
        z0 = float(sz(q)); out['swcop'].append(cyl([(r - .001, z0 - .0062), (r + .0026, z0 - .0056), (r + .0030, z0 - .0030), (r + .0030, z0 + .0030), (r + .0026, z0 + .0056), (r - .001, z0 + .0062)]))
        for t in np.linspace(0, TAU, 9)[:-1]: rv.append(button(A((math.cos(t) * (r + .0028), cy + math.sin(t) * (r + .0028), z0)), (math.cos(t), math.sin(t), 0), .0030, .0020, 8, rim=False))
    out['swbrass'].append(cyl([(.0066, float(sz(520))), (.0066, a - .004), (.0100, a - .004), (.0100, a + .002)], 16))
    out['swbrass'].append(cyl([(.0100, b - .003), (.0118, b - .002), (.0118, b + .006), (.0080, b + .008), (.0080, b + .012), (.0050, b + .012)], 16))
    pp = [(0, cy, b + .010), (0, cy + .0005, float(sz(782))), (0, cy + .010, float(sz(797))), (0, float(sy(236)), float(sz(802))), (-.010, float(sy(217)), float(sz(806))), (-.0125, float(sy(213)), float(sz(806)))]
    out['swcop'].append(sweep(spline(pp, 30), .0062, n=12))
    fl = A((-.0092, float(sy(213)), float(sz(806)))); out['swbrass'].append(button(fl, (-1, 0, 0), .0118, .0050, 20))
    fl = A((.0092, float(sy(213)), float(sz(806)))); out['swbrass'].append(button(fl, (1, 0, 0), .0100, .0040, 20))
    # 압력계 (바깥쪽)
    gc = A((-hx, float(sy(213)), float(sz(650)))); Rg = .0232
    Bz = np.stack([A((0, 0, 1.0)), A((0, 1.0, 0)), A((-1.0, 0, 0))], 1)      # 얼굴이 -x를 본다
    P = lathe([(Rg * .80, 0), (Rg, .0010), (Rg * 1.02, .0120), (Rg * .98, .0150), (Rg * .88, .0160), (Rg * .84, .0140), (Rg * .84, .0125)], 32, 'z').xf(Bz, gc); out['swbrass'].append(P)
    d = lathe([(Rg * .86, .0128), (Rg * .5, .0130), (0, .0131)], 32, 'z').xf(Bz, gc); d.attr['gx'] = np.zeros(len(d.v)); out['swdial'].append(d)
    nd = slab(rounded([(-.0011, -.0050), (.0011, -.0050), (.0005, .0135), (-.0005, .0135)], .0004, .002), .0010, .0003, 2).xf(Bz @ rot('z', -.8), gc + A((-.0134, 0, 0))); out['swdark'].append(nd)
    out['swdark'].append(button(gc + A((-.0132, 0, 0)), (-1, 0, 0), .0030, .0022, 10, rim=False))
    out['swcop'].append(sweep(A([(-.010, cy + r * .75, float(sz(650))), (-.013, float(sy(236)), float(sz(650)))]), .0075, n=12))
    return {k: join(v) for k, v in out.items()}
GAUGE = A((-0.0168, float(sy(213)), float(sz(650))))
