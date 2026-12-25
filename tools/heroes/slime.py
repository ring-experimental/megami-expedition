"""증기 슬라임: 녹아내린 종 모양의 젤리와 압력계 눈, 정수리의 밸브와 증기관. 젤리 속의 심장과 거품, 입은 게임이 그린다 (src/gfx/jelly.ts).
도면 없이 초상화(public/art/portraits/slime.webp)에서 비율과 색을 쟀다"""
from kit import *
from machine import *
from atlas import Part
from paint import *

HEIGHT, PI, I3 = 1.17, math.pi, np.eye(3)
COLORS = {'gel': '#5fcdb0', 'brow': '#5fcdb0', 'brass': '#b98f4a', 'rivet': '#c9a05a', 'dial': '#f0ecdf', 'needle': '#1a1512', 'wheel': '#9c4a36', 'hole': '#15100d'}
# 옆모습: (반지름, 높이). 마지막 둘은 땅에 닿는 밑면이다
PROF = [(0, .985), (.060, .982), (.120, .971), (.185, .947), (.245, .910), (.298, .860), (.340, .800), (.370, .730), (.386, .655), (.392, .580), (.393, .505), (.396, .430), (.407, .355), (.428, .285), (.460, .220), (.500, .160), (.536, .112), (.558, .072), (.560, .040), (.543, .014), (.505, .001), (.420, 0), (0, 0)]
FOLD = TAU / 7                              # 치마는 일곱 갈래. 골 하나가 정면에 온다
dirs = lambda a: np.stack([np.sin(a), 0 * a, np.cos(a)], -1)
def shape(a, y):
    """방위 a, 높이 y에서 반지름에 곱하는 값: 갈래는 둥글게 나오고 골은 좁게 패인다"""
    s = np.abs(np.sin(a / FOLD * PI)); k = s ** 1.15 * 2 - 1; b = np.round(a / FOLD - .5); w = 1 + .10 * np.sin(b * 2.4 + 1.1)
    f = 1 - lerp(.45, 1.0, smooth(.10, .26, y)) * np.exp(-(a / .34) ** 2)                 # 배 한가운데는 평평하다
    return 1 + (.165 * smooth(.42, .04, y) * k * w + .034 * smooth(.62, .32, y) * smooth(.0, .25, y) * (k - .2)) * f
# 눈: 놋쇠 압력계. 가운데는 살갗 위, z축이 보는 쪽
EYE, EYAW, EPIT = A((.172, .700, .338)), .30, -.05
ER = euler(0, EYAW, 0) @ rot('x', EPIT)
VALVE, PIPE = A((.034, .980, -.010)), A((-.122, .962, -.010)); LEAN = norm(A((-.23, 1.0, 0))); WHEEL = VALVE + A((0, .112, 0)); MOUTH = PIPE + LEAN * .128
NODES = {'slime': (A((0, 0, 0.)), I3), 'top': (A((0, .97, 0)), I3), 'wheel': (WHEEL, I3), 'eyeL': (EYE, ER), 'eyeR': (EYE * A((-1, 1, 1)), np.diag([-1., 1, 1]) @ ER @ np.diag([-1., 1, 1]))}
AWAY = A((3.0, 0, 0))                       # 눈두덩은 멀찍이 두고 굽는다. 게임이 눈 위로 옮긴다 (드러나 있을 때만 그늘이 져야 한다)
for s in 'LR': NODES['needle' + s] = NODES['eye' + s]; NODES['brow' + s] = (NODES['eye' + s][0] + AWAY * (1 if s == 'L' else -1), NODES['eye' + s][1])

def gel():
    n, m = 280, 128; prof = spline(np.c_[A(PROF), np.zeros(len(PROF))], 420)[:, :2]; cut = np.argmax(prof[:, 1] <= .0015)
    t = np.r_[np.linspace(0, cut, m - 8), np.linspace(cut, 419, 9)[1:]]; R, Y = np.interp(t, np.arange(420), prof[:, 0]), np.interp(t, np.arange(420), prof[:, 1])
    a = -PI + (np.arange(n) + .5) / n * TAU; aa, yy = np.meshgrid(a, Y); r = R[:, None] * shape(aa, yy); P = dirs(aa) * r[..., None]; P[..., 1] = yy
    # 갈래의 밑단은 물방울처럼 도톰하다
    k = smooth(.20, .03, yy) * smooth(.0, .012, yy) * (np.abs(np.sin(aa / FOLD * PI)) ** .8); P += dirs(aa) * (k * .014)[..., None]
    N = grid_normals(P, True); d = np.zeros(aa.shape); bump = lambda c, w, h: h * np.exp(-(np.linalg.norm(P - A(c), axis=-1) / w) ** 2)
    for s in (1, -1):
        d += bump((s * .262, .588, .285), .062, .026) + bump((s * .232, .528, .312), .040, -.007)          # 입꼬리의 볼
        q = (P - EYE * A((s, 1, 1))) @ (ER if s > 0 else NODES['eyeR'][1]); o = np.hypot(q[..., 0], q[..., 1]); on = smooth(-.14, -.05, q[..., 2])
        d += on * .012 * np.exp(-((o - .128) / .016) ** 2)                # 눈을 무는 둔덕
    for c, w in ((VALVE, .078), (PIPE, .056)): o = np.hypot(P[..., 0] - c[0], P[..., 2] - c[2]); d += (P[..., 1] > .85) * (.0045 * np.exp(-((o - w) / .012) ** 2))
    P += N * d[..., None]; P[:, :, 1] = np.maximum(P[:, :, 1], 0)
    for s in (1, -1):                      # 눈 속으로는 젤리가 비치지 않게 판 뒤로 물린다
        E = ER if s > 0 else NODES['eyeR'][1]; q = (P - EYE * A((s, 1, 1))) @ E; o = np.hypot(q[..., 0], q[..., 1]); z = np.where((o < .1135) & (q[..., 2] > -.12), np.minimum(q[..., 2], -.022 + .06 * smooth(.100, .1135, o)), q[..., 2]); P += (z - q[..., 2])[..., None] * E[:, 2]
    U = np.r_[0, np.cumsum(np.full(n, TAU * .43 / n))]; dv = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1); dv[m - 9:] *= .22; g = weld(grid(P, closed_u=True, uv=(U, np.r_[0, np.cumsum(dv)]))); return g
def loc(m, R=ER, c=EYE): return m.xf(R, c)
def lug(s):
    """눈테 옆에 달린 귀와 나사"""
    o = outline([(s * .100, -.019), (s * .128, -.017), (s * .1395, -.009, 1), (s * .1395, .009, 1), (s * .128, .017), (s * .100, .019)], .004); o = o if s > 0 else o[::-1]
    return slab(o, .016, .0032, 3).xf(I3, A((0, 0, -.004))), stud(A((s * .1265, 0, .0110)), (0, 0, 1), .0078, .0052, 16)
def eye():
    B = [turned([(.092, -.070), (.104, -.066), (.107, -.060), (.107, .004), (.1095, .006), (.1135, .008), (.1145, .012), (.1145, .024), (.1130, .029), (.1085, .0335), (.1020, .0350), (.0975, .0335), (.0950, .0290), (.0930, .0215), (.0890, .0190), (.0865, .0165)], (0, 0, 0), Z1, 72)]
    B.append(sweep(np.stack([np.cos(t := np.arange(72) / 72 * TAU) * .0895, np.sin(t) * .0895, 0 * t + .0185], 1), .0028, n=8, closed=True, up=(0, 0, 1))); R = []
    for s in (1, -1): b, r = lug(s); B.append(b); R.append(r)
    for i in range(8): a = (i + .5) / 8 * TAU; R.append(stud(A((math.cos(a) * .1050, math.sin(a) * .1050, .0338)), norm(A((math.cos(a) * .25, math.sin(a) * .25, 1))), .0040, .0026, 12))
    D = lathe([(.0878, 0), (.0870, .0008), (0, .0016)], 64).xf(rot('x', PI / 2), A((0, 0, .0160)))
    return [loc(m) for m in B], [loc(m) for m in R], loc(D)
def needle():
    """꼬리가 넓은 검은 바늘. 쉬는 자리에서 위를 본다"""
    o = outline([(0, .074), (.0030, .060), (.0048, .014, 1), (.0098, -.024), (.0112, -.034, 1), (-.0112, -.034, 1), (-.0098, -.024), (-.0048, .014, 1), (-.0030, .060)], .003)
    return loc(slab(o[::-1] if ((o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]).sum() < 0) else o, .0022, .0008, 2, concave=True).xf(I3, A((0, 0, .0222)))), [loc(turned([(.0118, 0), (.0118, .0046), (.0098, .0064), (.0050, .0068), (.0042, .0058), (0, .0058)], (0, 0, .0205), Z1, 28))]
def brow():
    """눈 위에 불거지는 젤리 주름"""
    a = np.linspace(.50, PI - .50, 30); w = np.sin((a - .50) / (PI - 1.0) * PI) ** .55; return loc(sweep(np.stack([np.cos(a) * .118, np.sin(a) * .118, 0 * a], 1), .007 + .021 * w, .008 + .026 * w, n=18, up=(0, 0, 1)), c=EYE + AWAY)
def top():
    B, R, H = [], [], []; f = lambda c, z, r, w, h: [turned([(w * .92, -.022), (w, -.018), (w, h * .72), (w * .95, h), (r * 1.20, h * 1.04), (r * 1.06, h * 1.35), (r, h * 2.0)], c, z, 48)]
    up = A((0, 1.0, 0)); B += f(VALVE, up, .044, .070, .012); B.append(turned([(.044, .020), (.044, .046), (.047, .048), (.047, .058), (.043, .062), (.0350, .064), (.0340, .070), (.0300, .072), (.0280, .080), (.0165, .083), (.0150, .088), (0, .089)], VALVE, up, 48)); B.append(rod([VALVE + up * .080, WHEEL + up * .004], .0098, 18))
    for i in range(6): a = (i + .5) / 6 * TAU; R.append(stud(VALVE + A((math.cos(a) * .0585, .0115, math.sin(a) * .0585)), up, .0072, .0050, 14))
    B += f(PIPE, LEAN, .0290, .049, .011); B.append(turned([(.0290, .018), (.0290, .036), (.0325, .038), (.0325, .046), (.0290, .048), (.0290, .102), (.0360, .104), (.0385, .107), (.0385, .121), (.0365, .1255), (.0320, .1280), (.0285, .1260), (.0270, .1190)], PIPE, LEAN, 44)); H.append(turned([(.0272, .1200), (.0262, .0900), (0, .0890)], PIPE, LEAN, 32))
    b = basis(LEAN)
    for i in range(5): a = (i + .5) / 5 * TAU; R.append(stud(PIPE + b @ A((math.cos(a) * .0400, math.sin(a) * .0400, .0105)), LEAN, .0052, .0038, 12))
    # 둘을 잇는 관
    p, q = PIPE + LEAN * .070, VALVE + up * .053; d = norm(q - p); B.append(rod([p, q], .0112, 18)); L = np.linalg.norm(q - p)
    for x in (.0325, L - .0500): B.append(turned([(.0112, -.0065), (.0158, -.0060), (.0165, -.0040), (.0165, .0040), (.0158, .0060), (.0112, .0065)], p + d * x, d, 24))
    return B, R, H
def wheel():
    t = np.arange(72) / 72 * TAU; w = [sweep(np.stack([np.cos(t) * .080, .0045 * np.cos(t * 5) * 0 + .010 + 0 * t, np.sin(t) * .080], 1), .0118, .0104, n=14, closed=True, up=(0, 1, 0))]
    for i in range(5): a = i / 5 * TAU + .3; d = A((math.cos(a), 0, math.sin(a))); w.append(sweep(np.stack([d * .012 + A((0, .004, 0)), d * .034 + A((0, .0025, 0)), d * .058 + A((0, .0060, 0)), d * .078 + A((0, .0100, 0))]), np.r_[.0092, .0072, .0062, .0074], .0058, n=10, up=(0, 1, 0)))
    w.append(lathe([(.0165, -.010), (.0205, -.008), (.0205, .010), (.0180, .0135), (.0130, .0145)], 32)); return [m.xf(I3, WHEEL) for m in w], [turned([(.0130, .012), (.0128, .0220), (.0105, .0262), (.0040, .0280), (0, .0282)], WHEEL, (0, 1, 0), 20)]
def parts():
    P = []
    def add(name, m, mat, node='slime', auto=False, **o):
        m = join(m) if isinstance(m, list) else m; m.uv = None if auto else m.uv; p = Part(name, m, mat, **o); p.node = node; P.append(p)
    add('gel', gel(), 'gel', lw=1.25); add('brow', brow(), 'brow', 'browL', lw=1.1, dens=.9, mirror=True)
    B, R, D = eye(); n, h = needle(); add('case', B, 'brass', 'eyeL', lw=.9, dens=1.35, mirror=True); add('bolt', R, 'rivet', 'eyeL', lw=.5, dens=1.1, mirror=True); add('dial', D, 'dial', 'eyeL', lw=0, dens=2.0, mirror=True); add('needle', n, 'needle', 'needleL', lw=0, dens=.8, mirror=True); add('hub', h, 'brass', 'needleL', lw=.5, dens=1.1, mirror=True)
    B, R, H = top(); add('fit', B, 'brass', 'top', lw=.9, dens=1.25); add('fbolt', R, 'rivet', 'top', lw=.5); add('hole', H, 'hole', 'top', lw=0, dens=.5); w, n = wheel(); add('wheel', w, 'wheel', 'wheel', lw=.9, dens=1.2); add('nut', n, 'rivet', 'wheel', lw=.6); return P

def sheets(): return {}
T1, T2, T3 = hexc('#5fd0b2'), hexc('#3f9484'), hexc('#2f7470'); GLINE, MINT, CREAM, WHITE = hexc('#153f3c'), hexc('#b6eed2'), hexc('#fbeec8'), hexc('#f1fbf3')
# 붓으로 찍은 하이라이트: (방위(도), 높이, 가로 반지름, 세로 반지름, 기울기, 색, 세기)
SPOT = [(-37, .850, .034, .056, -.62, CREAM, .96), (-17, .893, .009, .015, -.5, CREAM, .85), (-52, .742, .012, .021, -.18, CREAM, .92), (21, .905, .046, .020, -.42, WHITE, .95), (34, .868, .013, .009, -.5, WHITE, .85), (44, .800, .010, .046, .30, WHITE, .34),
        (-74, .520, .0085, .058, .02, CREAM, .60), (-66, .395, .0060, .028, -.05, CREAM, .50), (70, .505, .0085, .066, -.02, CREAM, .52), (61, .360, .0060, .026, .08, MINT, .60), (-112, .700, .016, .036, -.12, CREAM, .80), (118, .690, .013, .040, .12, CREAM, .72),
        (152, .850, .030, .050, .55, CREAM, .92), (171, .893, .009, .014, .5, CREAM, .80), (138, .738, .011, .021, .2, CREAM, .85), (-152, .895, .040, .017, .42, WHITE, .85), (-168, .480, .0080, .060, 0, CREAM, .50), (161, .460, .0065, .048, 0, MINT, .60)]
class Slime(Painter):
    FILL, BLOT = 0, .10
    def run(s):
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def m_gel(s):
        x, y, z = s.P.T; a = np.arctan2(x, z); r = np.hypot(x, z); u = a / FOLD; b = np.round(u); e = (u - b) * FOLD * r; id_ = b * 3.7 + 9; wob = (n2(y * 7, id_, 71) - .5) * .030 * smooth(.02, .3, y); e = e + wob      # e: 가까운 골에서의 거리
        lb = np.round(u - .5) + .5; g = (u - lb) * FOLD * r; lid = lb * 5.3 + 31; front = np.exp(-(a / .42) ** 2); nz = fbm(s.P, 9, 3, 3) - .5; fine = fbm(s.P * A((1, .35, 1), F4), 34, 5, 2) - .5
        c = s.tone(T1, .05, 9); up = s.N[:, 1]
        # 큰 색면: 얼굴은 환하고, 정수리와 옆, 치마의 골은 가라앉는다 (붓 자국처럼 두 단으로 끊는다)
        k = smooth(.90, 1.02, y + nz * .10); c = mixc(c, hexc('#4db79d'), k * .8); c = mixc(c, hexc('#7fe6c8'), smooth(.30, .10, np.hypot(x * 1.0, (y - .60) * 1.25) + nz * .10) * (z > 0) * .55)
        side = smooth(.35, 1.0, np.abs(a)) * smooth(PI, 2.5, np.abs(a)); c = mixc(c, T2, side * smooth(.40, .47, .52 * smooth(.56, .12, y) + nz * .62) * .40)
        w = lerp(.088, .030, smooth(.05, .58, y)) * (1 - .62 * front) * (1 + nz * 1.0); mid = np.abs(b) < .5; d = smooth(w, w * .55, np.abs(e)) * np.where(mid, smooth(.24, .10, y + nz * .1), smooth(.70, .52, y + nz * .1)) * smooth(.012, .05, y); c = mixc(c, T2, d * .80); d2 = smooth(w * .52, w * .30, np.abs(e)) * smooth(.52, .34, y + nz * .1) * smooth(.012, .05, y) * (1 - .8 * front); c = mixc(c, T3, d2 * .85)
        # 밑단: 갈래마다 안쪽이 어둡고 가장자리가 밝다
        c = mixc(c, T2, smooth(.135, .110, y + nz * .06) * smooth(.050, .072, y + fine * .02) * smooth(.13, .02, np.abs(g)) * .62); c = mixc(c, hexc('#86dcbd'), smooth(.050, .034, y + fine * .014) * smooth(.004, .016, y) * .75)
        # 골을 따라 흐르는 밝은 결과 어두운 결
        for q, w0, h0, h1, m, k in ((.072, .0050, .10, .60, MINT, .62), (-.060, .0036, .16, .50, MINT, .50), (.112, .0032, .20, .44, MINT, .42), (.092, .0034, .06, .36, T3, .55), (-.090, .0026, .10, .30, T3, .45)):
            f = line(e - q * (1 - .35 * smooth(.1, .5, y)) - (n2(y * 5, id_ + q * 90, 73) - .5) * .02, w0 * (.5 + n2(y * 9, id_ + q * 50, 74))) * smooth(h0, h0 + .06, y) * smooth(h1, h1 - .14, y) * smooth(.30, .45, n2(y * 6 + q * 40, id_, 75)) * (1 - .85 * front); c = mixc(c, m, f * k)
        # 먹선: 골의 바닥과 그 곁의 짧은 빗금
        ht = .30 + .13 * n2(id_, id_ * 0, 76) - .20 * (np.abs(b) < .5); f = line(e, .0046 * smooth(ht, ht * .15, y) + .0008) * smooth(ht, ht - .05, y) * smooth(.004, .03, y); c = mixc(c, GLINE, f * .92)
        for sg in (1, -1):
            q = (y - .035 - .62 * (np.abs(e) - .006)) / .0135; row = np.floor(q); n = n2(row * 7.7, id_ * 1.3 + sg, 77); f = line((q - row - .5) * .0135, .0016 * smooth(.050, .010, np.abs(e))) * (row >= 0) * (row < 4 + 3 * n) * (e * sg > .004) * smooth(.020 + .034 * n, .010 + .030 * n, np.abs(e)) * (n2(id_, sg + 0 * y, 78) > .30) * (1 - (np.abs(b) < .5)); c = mixc(c, GLINE, f * .75)
        # 볼 밑의 음영과 빗금
        for sg in (1, -1):
            q, v = x * sg - .245, y - .548; f = smooth(.050, .026, np.hypot(q * 1.0, (v + .010) * 2.0) + nz * .02) * (z > 0); c = mixc(c, T2, f * .55); t = (q * .55 + v * .9) / .0100; row = np.floor(t); f = line((t - row - .5) * .0100, .0011) * (row > -5) * (row < -1) * smooth(.034, .026, np.abs(q - .006)) * (z > 0); c = mixc(c, GLINE, f * .55)
        # 윤기: 붓으로 찍은 자국
        for q, h, rx, ry, tl, col, k in SPOT + [(math.degrees((i + .5) * FOLD) - 8 + (i % 2) * 3, .112 + .010 * (i % 3), .0135, .030, -.15, CREAM, .88) for i in range(-4, 3)] + [(math.degrees((i + .5) * FOLD) + 5, .066, .0055, .008, 0, CREAM, .75) for i in range(-4, 3)]:
            t = math.radians(q); dx = ((a - t + PI) % TAU - PI) * np.maximum(r, .06); dy = y - h; X = dx * math.cos(tl) + dy * math.sin(tl); Y = -dx * math.sin(tl) + dy * math.cos(tl); f = np.hypot(X / rx, Y / ry) + fine * .22; f = smooth(1.0 + .003 / rx, 1.0 - .003 / rx, f); c = mixc(c, col, f * k)
        # 잔 방울
        rs = np.random.RandomState(11)
        for i in range(120):
            t, h, rr = rs.uniform(-PI, PI), rs.uniform(.05, .90), rs.uniform(.0022, .0062); dx = ((a - t + PI) % TAU - PI) * np.maximum(r, .06); f = np.hypot(dx, y - h)
            if abs(t) < .55 and .44 < h < .80: continue
            c = mixc(c, MINT, smooth(rr + .0008, rr - .0008, f) * .72); c = mixc(c, GLINE, line(f - rr - .0010, .0009) * (dx + (y - h) < 0) * .35 if rr > .0042 else np.zeros(len(f), F4))
        # 놋쇠가 박힌 둘레
        c = mixc(c, T3, smooth(.62, .30, s.AO) * .75); c = mixc(c, GLINE, smooth(.30, .14, s.AO) * .8)
        s.end(c, 0.0, occ=lerp(.45, 1.0, smooth(.15, .60, s.AO)), hat=.30)
    def m_brow(s):
        q = (s.P - EYE - AWAY) @ ER; o = np.hypot(q[:, 0], q[:, 1]) - .118; c = s.tone(T1, .05, 12); c = mixc(c, T2, smooth(.004, -.012, o) * .75); c = mixc(c, MINT, line(o - .012, .0046) * smooth(-.004, .010, q[:, 2]) * .8); c = mixc(c, T3, smooth(-.012, -.024, o) * .7); s.end(c, 0.0, hat=.25)
    def m_brass(s): s.metal((), col='#bd9450', scr=.6, patina=.9)
    def m_rivet(s): s.metal((), col='#cba35e', scr=.1, patina=.4)
    def m_wheel(s): s.metal((), col='#a24d38', scr=.9, patina=.6, met=.35)
    def m_hole(s): s.end(s.tone(hexc('#17110d'), .05), 0.0, occ=np.full(len(s.P), .3, F4), hat=0.0)
    def m_needle(s): s.end(s.wear(s.tone(hexc('#1b1613'), .08), .8, .0012, (2.4, 2.2, 2.0)), 0.0, hat=0.0)
    def m_dial(s):
        """아이보리 문자판: 눈금과 붉은 띠, 가장자리의 그늘"""
        q = (s.P - EYE) @ ER; u, v = q[:, 0], q[:, 1]; r = np.hypot(u, v) / .0865; an = np.arctan2(u, v); c = s.tone(hexc('#f3edda'), .035, 40); c = c * (1 - .30 * smooth(.70, 1.0, r + (fbm(s.P, 60, 81, 2) - .5) * .06))[:, None]; c = c * (1 - .10 * smooth(.02, .06, v))[:, None]
        red = (an > 1.55) & (an < 2.36) & (r > .70) & (r < .85); c = mixc(c, hexc('#bf4438'), red * .88); ink = np.zeros(len(r), F4); ok = np.abs(an) < 2.40
        for st, w, r0, r1 in ((2.36 / 4, .026, .64, .87), (2.36 / 20, .012, .76, .87)): k = np.abs(((an + 2.36) / st + .5) % 1 - .5) * st * r; ink = np.maximum(ink, line(k, w) * (r > r0) * (r < r1) * ok)
        ink = np.maximum(ink, line(r - .885, .010) * ok); s.end(mixc(c, INK, ink * .90), 0.0, occ=np.ones(len(r), F4), hat=0.0)
