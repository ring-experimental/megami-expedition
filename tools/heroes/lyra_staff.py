"""리라의 공명 지팡이. 지팡이는 +Z(머리)로 눕고 손은 원점을 쥔다. 도는 톱니, 결정, 매달린 장식 둘은 따로 움직인다.
머리의 치수는 설정화(lyra_staff.png)의 세운 그림에서 잰 화소이고, 고리 한가운데가 원점이다"""
import os
from kit import *
from atlas import Part
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', '')
U = .00033                                   # 세운 그림 1화소(1.7배 확대본)의 길이
C = A((0, 0, .640))                          # 고리 한가운데
M = np.stack([A((0, -1.0, 0)), A((0, 0, 1.0)), A((-1.0, 0, 0))], 1)     # 그림의 (오른쪽, 위, 보는 이) → 지팡이
L2 = .000636                                 # 눕힌 그림 1화소
zz = lambda x: .640 - (2300.6 - 130 - np.asarray(x, float)) * L2
NODES = {}                                   # 따로 움직이는 조각의 중심과 방향

def pol(a, r): a = np.radians(a); return np.stack([np.cos(a) * r, np.sin(a) * r], -1)
def solid(ring, d, e=5):
    """그림 평면의 외곽선을 두께 2d로 세운다 (모서리 e만큼 깎는다)"""
    m = slab(outline(ring, 9), 2 * d, e, 2, concave=True); m2 = m.copy(); m.v[:, 2] -= d
    # 뒤쪽 모서리도 깎는다
    b = m.v[:, 2] < -d + .01; c = m.v[:, :2].mean(0); return m
def turned(prof, n=30, deg=28): return sharp(lathe(prof, n, 'y'), deg)

def staff():
    out = {k: [] for k in ('stbrass', 'stwood', 'stgear', 'stcrystal', 'stchA', 'stchB')}
    B = out['stbrass']
    def loc(m):
        m.xf(M * U, C)
        if m.uv is not None: m.uv = m.uv * U
        return m
    # 초승달 모양 바깥 고리
    a = np.linspace(130, -123.5, 96); sec = [(304, 21), (316, 33), (368, 33), (375, 26), (375, -26), (368, -33), (316, -33), (304, -21)]
    Q = np.stack([np.c_[pol(a, r), np.full(len(a), c)] for r, c in sec])
    m = join([grid(Q, closed_v=True), tess(Q[:, 0]), tess(Q[:, -1], flip=True)]); B.append(loc(sharp(weld(m), 30)))
    B.append(loc(sharp(solid([(-104, -286), (-173, -262), (-240, -352), (-183, -390), (-136, -347), (-108, -350)], 33), 30)))
    # 바깥 톱니 다섯
    for t in (58, 29, 0, -29, -57):
        p = [(362, -53), (378, -52), (440, -37), (440, 37), (378, 52), (362, 53)]; c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        B.append(loc(sharp(solid([(x * c - y * s, x * s + y * c) for x, y in p], 27), 30)))
    # 안쪽 고리를 받치는 받침 셋
    for t in (90, 31, -34):
        P = np.c_[pol(np.full(2, t), A((312.0, 262.0))), [0, 0]]; B.append(loc(sharp(sweep(P, 17, 14, ellipse(4, ph=math.pi / 4), up=(0, 0, 1), cap=(False, False)), 30)))
    # 꼭대기의 뾰족한 장식
    B.append(loc(turned([(0, 366), (40, 372), (43, 384), (41, 396), (33, 399), (31, 403), (47, 424), (24, 482), (1.5, 541), (0, 543)], 10)))
    # 결정 받침과 앞뒤 발톱
    B.append(loc(turned([(39, -318), (39, -286), (55, -283), (59, -276), (59, -233), (54, -227), (34, -227), (28, -242), (0, -246)])))
    for s in (1, -1):
        P = spline([(0, -268, 46 * s), (0, -222, 84 * s), (0, -166, 121 * s), (0, -108, 113 * s), (0, -48, 97 * s)], 15, k=.35)
        B.append(loc(sharp(sweep(P, np.interp(np.linspace(0, 1, 15), [0, .25, .52, .78, 1], [15, 20, 26, 16, .8]), np.interp(np.linspace(0, 1, 15), [0, .3, .52, .8, 1], [13, 13, 14, 9, .8]), ellipse(4), up=(0, 0, 1), cap=(.2, False)), 34)))
    # 자루 머리: 돌려 깎은 놋쇠
    B.append(loc(turned([(52, -308), (58, -312), (58, -366), (50, -407), (57, -440), (72, -468), (102, -500), (71, -537), (66, -545), (71, -549), (73, -560), (70, -569), (62, -573), (56, -600), (53, -625), (57, -650), (73, -668), (82, -680), (73, -697), (60, -730), (55, -747), (62, -751), (66, -759), (66, -774), (62, -783), (56, -787), (46, -789)], 36)))
    for s in (1, -1):
        # 고리를 떠받치는 휜 날개와 가운데 못
        k = spline([(-134 * s, -338), (-100 * s, -368), (-78 * s, -410), (-68 * s, -466)], 12)[:, :2]; k2 = spline([(-40 * s, -466), (-40 * s, -400), (-40 * s, -330)], 6)[:, :2]
        w = solid(np.vstack([k, k2]), 24, 4); B.append(loc(sharp(w, 30)))
        B.append(loc(button(A((0, -379.0, 52 * s)), (0, 0, s), 38, 16, 26))); B.append(loc(button(A((0, -379.0, 62 * s)), (0, 0, s), 22, 17, 20, rim=False)))
        B.append(loc(button(A((-163, -313.0, 32 * s)), (0, 0, s), 11, 7, 14, rim=False)))
    # 가운데 고리와 끝의 창끝
    ax = lambda prof, n=30: sharp(lathe([(r, float(z)) for r, z in prof], n, 'z'), 28)
    q = [zz(x) for x in (1423, 1427, 1435, 1440, 1445, 1452, 1457, 1462, 1470, 1475)]; B.append(ax(list(zip((.0168, .0196, .0200, .0183, .0190, .0190, .0183, .0200, .0196, .0168), q))))
    f = 1.06; pr = [(27, 0), (90, 20), (155, 36.5), (168, 27), (178, 24), (184, 23), (188, 24), (191, 31), (200, 33.5), (210, 32.5), (216, 26.5), (234, 25), (252, 26.5), (260, 28), (263, 32), (272, 34), (280, 32), (283, 24)]
    B.append(ax([(r * L2 * f, zz(x)) for x, r in pr], 28))
    # 나무 자루: 살짝 굽고 결이 진다
    z = np.linspace(-.566, .385, 60); an = np.linspace(0, TAU, 22, endpoint=False); r = np.interp(z, [-.566, 0, .385], [.0160, .0163, .0168])[:, None] * (1 + .018 * np.sin(an * 3 + z[:, None] * 9) + .012 * np.sin(an * 5 - z[:, None] * 23))
    Q = np.stack([np.cos(an) * r, np.sin(an) * r, np.broadcast_to(z[:, None], r.shape)], -1); g = grid(Q, closed_u=True); g.attr['wa'] = np.tile(an, len(z)); out['stwood'].append(g)
    # ── 도는 톱니 ──
    n = 44; pts = []
    for i in range(n):
        for k, q in ((-.30, 262), (-.22, 262), (-.15, 282), (.15, 282), (.22, 262)): pts.append(((i + k) / n * 360, q))
    pts = A(pts); an, R = pts[:, 0], pts[:, 1]; O = lambda r, c: np.c_[pol(an, r), np.full(len(an), c)]
    Q = np.stack([O(np.full(len(an), 232.0), 12), O(np.full(len(an), 238.0), 17), O(R - 4, 17), O(R, 13), O(R, -13), O(R - 4, -17), O(np.full(len(an), 238.0), -17), O(np.full(len(an), 232.0), -12)])
    G = [sharp(weld(grid(Q, closed_u=True, closed_v=True)), 32)]
    for s in (1, -1):
        p, t = A((-216.0 * s, -149.0, 0)), A((-137.0 * s, -99.0, 0)); d = norm(t - p)
        G.append(sharp(sweep(np.stack([p, p + d * 14, t]), A((25, 24, 1.0)), n=10, up=(0, 0, 1), cap=(.4, False)), 40))
        for c in (1, -1): G.append(button(p + A((0, 0, 14 * c)), (0, 0, c), 28, 14, 22)); G.append(button(p + A((0, 0, 24 * c)), (0, 0, c), 12, 8, 14, rim=False))
    out['stgear'] = [loc(m) for m in G]
    # ── 결정: 육각기둥과 어긋난 육각뿔의 교차 ──
    pl = [(A((math.cos(t), 0, math.sin(t))), 90.0) for t in np.radians(np.arange(0, 360, 60) + 90)]
    for sg in (1, -1):
        for t in np.radians(np.arange(30, 390, 60) + 90): v = A((math.cos(t) * 1.394, sg * 1.0, math.sin(t) * 1.394)); L = np.linalg.norm(v); pl.append((v / L, 204.0 / L))
    N = A([p for p, _ in pl]); D = A([d for _, d in pl]); fs = []
    for i in range(len(pl)):
        pts = []
        for j in range(len(pl)):
            for k in range(j + 1, len(pl)):
                if i in (j, k): continue
                A3 = np.stack([N[i], N[j], N[k]])
                if abs(np.linalg.det(A3)) < 1e-6: continue
                x = np.linalg.solve(A3, A((D[i], D[j], D[k])))
                if (N @ x <= D + 1e-6).all() and not any(np.linalg.norm(x - q) < 1e-5 for q in pts): pts.append(x)
        if len(pts) < 3: continue
        P = A(pts); c = P.mean(0); b = basis(N[i]); t = np.arctan2((P - c) @ b[:, 1], (P - c) @ b[:, 0]); P = P[np.argsort(t)]
        # 모서리를 조금 깎아 빛을 받게 한다: 면을 안쪽으로 줄이고 가장자리는 낮춘다
        inn = c + (P - c) * .95 + N[i] * 0.9; m = join([grid(np.stack([P, inn]), closed_u=True), fan(inn, c + N[i] * .9)]); k = len(P); m.attr['ed'] = np.r_[np.zeros(k), np.ones(2 * k), 1.0]; m.attr['fi'] = np.full(len(m.v), float(i)); m.n = np.repeat(N[i][None], len(m.v), 0); fs.append(m)
    cr = join(fs)
    if volumes(cr, np.zeros(len(cr.v), int))[0].sum() < 0: cr.flip()
    out['stcrystal'].append(loc(cr))
    # ── 매달린 장식 ──
    def link(c, w, h, t, face):
        a = np.linspace(0, TAU, 18, endpoint=False); P = np.stack([np.cos(a) * w * (1 if face else 0), np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8 * h, np.cos(a) * w * (0 if face else 1)], 1) + A(c, float)
        return sweep(P, t, n=7, up=(0, 0, 1) if face else (1, 0, 0), closed=True)
    for key, px, L0, L1 in (('stchA', (-183, -357), 72, 172), ('stchB', (165, -314), 78, 208)):
        P = A((px[0], px[1], 0.0)); H = [link(P + A((0, -L0 / 2 + 8, 0)), 13, L0 / 2, 5.5, False)]; y = -L0 + 10; i = 0
        while y > -L1 + 26: H.append(link(P + A((0, y - 8, 0)), 8.5, 13, 3.6, i % 2 == 0)); y -= 19; i += 1
        H.append(link(P + A((0, y - 4, 0)), 9, 13, 4, False)); cy = y - 14
        if key == 'stchA':
            n = 9; pts = A([((i + k) / n * 360, r) for i in range(n) for k, r in ((-.32, 41), (-.24, 41), (-.15, 56), (.15, 56), (.24, 41))]); an, R = pts[:, 0], pts[:, 1]
            O = lambda r, c: np.c_[pol(an, r), np.full(len(an), c)]; one = np.ones(len(an))
            g = sharp(weld(grid(np.stack([O(one * 22, 5), O(one * 26, 9), O(R - 3, 9), O(R, 6), O(R, -6), O(R - 3, -9), O(one * 26, -9), O(one * 22, -5)]), closed_u=True, closed_v=True)), 34); g.v += P + A((0, cy - 46, 0)); H.append(g)
        else:
            t = np.linspace(100, 395, 40); o = pol(t, 47.0); ii = pol(np.linspace(395, 100, 34), 33.0) + A((13.0, 9.0)); g = slab(np.vstack([o, ii]), 16, 4, 2, concave=True); g.v[:, 2] -= 8; g = sharp(g, 34); g.v += P + A((8, cy - 44, 0)); H.append(g)
        out[key] = [loc(m) for m in H]; NODES[key] = (C + (M * U) @ P, M)
    NODES['stgear'] = (C, M); NODES['stcrystal'] = (C, np.eye(3))
    return {k: join(v) for k, v in out.items()}

def parts():
    S = dict(stbrass=('brass', dict(lw=.5)), stwood=('wood', dict(lw=.6, dens=.8)), stgear=('gear', dict(lw=.4)), stcrystal=('crystal', dict(lw=.7, dens=1.3)), stchA=('charm', dict(lw=.22, dens=.8)), stchB=('charm', dict(lw=.22, dens=.8)))
    P = [Part(k, m, S[k][0], **S[k][1]) for k, m in staff().items()]
    for p in P: p.node = p.name if p.name in NODES else 'staff'
    return P
class Lying(Sheet):
    """세운 그림을 눕혀서 쓴다 (위 → 오른쪽)"""
    def __init__(s, path, yaw, flip=False):
        super().__init__(path, 0, 0, 1, yaw); k = 1.0 / 1.7; x0, x1 = 400, 920; a = s.a.copy(); a[:, :x0] = .85; a[:, x1:] = .85; a = np.rot90(a, -1)            # 위가 오른쪽이 되게
        h0 = 1530; cx = h0 - (540 + 578 * k); cy = 400 + 348 * k; u = k / U
        if flip: a = a[:, ::-1]; cx = a.shape[1] - cx
        s.a = np.ascontiguousarray(a); s.h, s.w = s.a.shape[:2]; s.u = u; s.cx = cx - (1 if not flip else -1) * .640 * u; s.by = cy; s.h_, s.s_, s.v_ = hsv(s.a); s.m = {}
def sheets():
    f = RD + 'lyra_staff.png'; o = dict(L=Lying(f, -90), R=Lying(f, 90, True))
    for k, y, fl in (('l', -90, False), ('r', 90, True)): o[k] = Sheet(f, 2300.6 - .640 / L2, 323.5, 1 / L2, y, flip=fl); o[k].a[575:] = .85; o[k].h_, o[k].s_, o[k].v_ = hsv(o[k].a)
    return o
class Staff(Painter):
    def run(s):
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def m_brass(s):
        z = s.P[:, 2]; s.metal((), k=0, scr=.7); y, x = s.at.iy[s.t], s.at.ix[s.t]; c = s.rgb[y, x]
        c, w = s.art(c, 'brass', hexc(s.PAL['brass']), 'LR', .35, .8, .85, 5, 3, gate=smooth(.383, .387, z), eps=.004)
        c, w = s.art(c, 'brass', hexc(s.PAL['brass']), 'lr', .35, .8, .85, 5, 3, gate=smooth(.300, .290, z), eps=.004); s.rgb[y, x] = clamp(c)
    def m_gear(s): s.metal('LR', k=.8, close=4, cut=3, scr=.5, lo=.4, hi=.8)
    def m_charm(s): s.metal((), col='#c99c52', scr=.2, patina=.6)
    def m_wood(s):
        P = s.P; z = P[:, 2]; an = np.arctan2(P[:, 1], P[:, 0]); c = s.tone(hexc('#6d4a5e'), .07, 20); L = an * .0165
        g = n3(np.stack([P[:, 0] * 260, P[:, 1] * 260, z * 7], 1), 1, 61); c = c * (1 + (g - .5) * .30)[:, None]
        q = np.abs(((g * 3.0 + z * .8) % 1) - .5) * 2; c = mixc(c, hexc('#38222f'), smooth(.80, .95, q) * .55)
        c = mixc(c, INK, smooth(.93, .985, q) * smooth(.5, .62, n3(P * A((30, 30, 9), F4), 1, 62)) * .8); c = s.wear(c, .4, .0025, (1.25, 1.2, 1.2))
        s.end(s.grime(c, .5, .6), 0.0, hat=.7)
    def m_crystal(s):
        """면마다 도면의 앞면 그림을 돌려 가며 입힌다"""
        q = (s.P - A(C, F4)) @ (M / U).astype(F4); az = np.arctan2(q[:, 0], q[:, 2]); k = np.round(az / (math.pi / 3)); b = az - k * math.pi / 3; r = np.hypot(q[:, 0], q[:, 2]); u = np.sin(b) * r; u = np.where(k.astype(int) % 2, -u, u)
        sh = s.sheets['L']; X = sh.cx + (.640 + q[:, 1] * U) * sh.u; Y = sh.by + u * U * sh.u * .96; low = smooth(-60, -20, q[:, 1])
        c = sample(sh.a, X, Y); base = mixc(np.repeat(hexc('#b36be0')[None], len(u), 0), hexc('#e79af2'), smooth(-.2, .6, n3(s.P, 34, 71) - .3)); c = mixc(base, c, low * .9)
        c = c * (1 + (np.random.RandomState(3).rand(24).astype(F4)[np.clip(np.round(s.a('fi')).astype(int), 0, 23)] - .5) * .35)[:, None]
        e = s.a('ed', 1.0); c = mixc(c, hexc('#5a3192'), smooth(.55, .25, e) * .85); c = mixc(c, hexc('#f7e2ff'), smooth(.45, .75, e) * smooth(1.0, .85, e) * .5)
        s.end(c, 0.0, occ=np.ones(len(u), F4), hat=0.0, glow=lerp(.55, .85, smooth(.2, .7, lum(c))))
