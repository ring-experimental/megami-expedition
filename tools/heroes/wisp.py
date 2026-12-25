"""등불 요정: 육각 놋쇠 등롱과 톱니에 달린 구리 깃 날개, 둘레를 도는 고리. 유리와 불꽃은 게임이 그린다 (creatures.ts의 Wisp).
도면 ref/wisp_turn.png는 가운데 높이에서 가까이 본 그림이라, 앞으로 나온 면을 원근만큼 되돌려 옮긴다"""
import os
from kit import *
from machine import *
from atlas import Part
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref').replace('\\', '/') + '/'
HEIGHT = 1.0
YT, YB, RT, RB, C30, PI = .573, .088, .246, .197, math.cos(math.pi / 6), math.pi
YC, KY, KX = .32, .706, .17                 # 도면의 눈높이, 앞으로 나온 만큼 커지는 정도 (세로, 가로)
HUB = A((.262, .336, 0)); RING = A((3.0, .36, 0)); I3 = np.eye(3)
NODES = {'wisp': (A((0, 0, 0.)), I3), 'wingL': (HUB, I3), 'wingR': (HUB * A((-1, 1, 1)), I3), 'ring': (RING, I3)}
rad = lambda y: lerp(RB, RT, (A(y, float) - YB) / (YT - YB))        # 모서리까지의 반지름
def FR(x, y):
    """도면의 정면 유리면에 그려진 자리 → 면 위의 (가로, 높이)"""
    q = y
    for _ in range(6): q = YC + (y - YC) / (1 + KY * rad(q) * C30)
    return x / (1 + KX * rad(q) * C30), q
turn = lambda m, a: m.copy().xf(rot('y', a), A((0, 0, 0.)))
def side(a):
    """a 방향을 보는 면의 좌표: (가로, 높이, 띄움) → 점"""
    n, t = A((math.sin(a), 0, math.cos(a))), A((math.cos(a), 0, -math.sin(a))); e = lambda x: np.expand_dims(A(x, float), -1)
    return lambda u, y, o=0.0: n * e(rad(y) * C30 + o) + t * e(u) + A((0, 1.0, 0)) * e(y)
def hexa(prof, k=1, puff=0.0, deg=30):
    """여섯 모로 깎은 회전체. prof: [(모서리 반지름, 높이)], k: 한 면의 칸, puff: 면이 부푸는 높이"""
    s = np.arange(k) / k; rows = []
    for r, y in prof:
        q = []
        for i in range(6):
            a, b = PI / 6 + i * PI / 3, PI / 6 + (i + 1) * PI / 3; p0, p1 = A((math.sin(a), math.cos(a))) * r, A((math.sin(b), math.cos(b))) * r; m = (a + b) / 2
            q.append(p0 + (p1 - p0) * s[:, None] + A((math.sin(m), math.cos(m))) * (puff * (1 - (2 * s - 1) ** 2))[:, None])
        q = np.vstack(q); rows.append(np.c_[q[:, 0], np.full(len(q), y), q[:, 1]])
    return sharp(grid(np.stack(rows), closed_u=True), deg)
leaf = lambda c, l, w, a, n=16: A([(c[0] + math.cos(a) * l * x - math.sin(a) * w * y, c[1] + math.sin(a) * l * x + math.cos(a) * w * y) for x, y in ((math.cos(t), math.sin(t) * (1 - .35 * math.cos(t))) for t in np.arange(n) / n * TAU)])

# 한 면: 뾰족한 아치 창과 네 귀의 꽃잎 창살 (도면의 정면에서 잰 자리)
ARCH = [(0, .5835), (.030, .571), (.055, .550), (.075, .524), (.089, .494), (.0965, .464), (.0985, .430), (.0960, .335), (.0900, .235), (.0868, .190), (.0775, .160), (.063, .133), (.045, .110), (.025, .0935), (.010, .0865), (0, .0845)]
LEAF = [((.0850, .5640), .0155, .0085, -.95), ((.0575, .5650), .0125, .0070, 1.42), ((.0815, .5385), .0110, .0070, .25), ((.0955, .5120), .0100, .0036, 1.35), ((.0350, .5795), .0085, .0026, .62),
        ((.0665, .1165), .0078, .0072, 0), ((.0615, .0955), .0130, .0064, 1.02), ((.0445, .0910), .0098, .0066, 1.75), ((.0755, .1330), .0072, .0036, 2.2), ((.0295, .0860), .0070, .0026, -.55)]
FEATHER = [[(.325, .462), (.360, .497), (.385, .514), (.420, .540), (.449, .566), (.4515, .562), (.4495, .545), (.441, .522), (.430, .506), (.418, .494), (.385, .471), (.353, .455), (.335, .448), (.312, .446)],
           [(.312, .438), (.345, .452), (.380, .463), (.415, .475), (.4545, .487), (.4535, .480), (.443, .459), (.425, .444), (.400, .433), (.360, .422), (.335, .418), (.312, .418)],
           [(.312, .419), (.355, .419), (.390, .419), (.437, .418), (.4365, .414), (.425, .401), (.405, .391), (.380, .388), (.350, .391), (.325, .397), (.310, .402)],
           [(.312, .400), (.335, .3965), (.360, .387), (.390, .374), (.407, .365), (.402, .361), (.385, .355), (.365, .356), (.340, .365), (.322, .379), (.308, .390)],
           [(.300, .380), (.316, .377), (.332, .363), (.352, .347), (.370, .334), (.366, .331), (.350, .329), (.335, .335), (.318, .348), (.304, .362)]]
COVERT = [[(.292, .440), (.315, .455), (.340, .472), (.3625, .483), (.363, .478), (.358, .463), (.347, .452), (.325, .441), (.305, .432), (.292, .430)], [(.292, .427), (.305, .432), (.335, .442), (.364, .450), (.364, .446), (.358, .432), (.345, .423), (.325, .419), (.303, .416), (.292, .415)],
          [(.292, .415), (.303, .416), (.330, .4175), (.3575, .418), (.357, .413), (.350, .403), (.338, .398), (.320, .3985), (.302, .404), (.292, .405)], [(.290, .405), (.302, .402), (.325, .395), (.348, .390), (.346, .386), (.335, .378), (.320, .376), (.306, .382), (.292, .394)],
          [(.288, .396), (.298, .392), (.313, .376), (.330, .364), (.326, .361), (.314, .358), (.305, .366), (.294, .379)]]
BONE = [(.3565, .5075), (.3590, .5050), (.3570, .4965), (.3510, .4860), (.3350, .4740), (.3180, .4620), (.3080, .4520), (.3025, .4410), (.3000, .4300), (.3000, .4150), (.2990, .4000), (.2950, .3830), (.2860, .3790), (.2740, .3830), (.2760, .3895), (.2810, .3970), (.2840, .4100), (.2830, .4230), (.2790, .4310), (.2750, .4350), (.2730, .4450), (.2760, .4540), (.2830, .4600), (.3050, .4740), (.3300, .4910)]

def pane():
    """앞을 보는 한 면의 조각들: 판, 턱, 못"""
    f = side(0); half = lambda y: rad(y) / 2; fn = lambda a, b: f(a, b)
    right = resample(np.c_[A([FR(*p) for p in ARCH]), np.zeros(len(ARCH))], 90)[:, :2]; arch = np.vstack([right, right[-2:0:-1] * (-1, 1)])
    hole = [leaf(FR(*c), l / 1.05, w / 1.05, a) for c, l, w, a in LEAF]; hole += [h * (-1, 1) for h in hole]
    P = outline([(-half(YB), YB - .012), (half(YB), YB - .012), (half(YT), YT + .010), (-half(YT), YT + .010)], .008)
    B = [sharp(panel(fn, P, th=.0060, off=-.0060, h=.009, r=.0018, holes=[arch] + hole, keep=True), 50)]
    # 아치를 두르는 턱과 위아래 가로대, 양옆 기둥
    B.append(sweep(np.c_[[f(u, y, .0008) for u, y in arch]], .0042, .0036, n=8, closed=True, up=(0, 0, 1)))
    for y0, w in ((FR(0, .5945)[1], .0088), (FR(0, .0675)[1], .0095)): u = np.linspace(-half(y0) + .004, half(y0) - .004, 12); B.append(strap(f(u, np.full(12, y0), -.001), (0, 0, 1), w, .0052, e=6))
    for s in (1, -1): y = np.linspace(YB - .006, YT + .004, 26); B.append(strap(f(s * (half(y) - .0128), y, -.001), (0, 0, 1), .0118, .0078, e=6, n=14))
    R = [stud(f(s * (half(y) - .0128), y, .0065), (0, 0, 1), .0047, .0032, 14) for y in (FR(0, .594)[1], FR(0, .067)[1]) for s in (1, -1)]
    R += [stud(A((u, .0665, .2055 * C30 - .0005)), (0, 0, 1), .0062, .0046, 14) for u in (-.080, -.041, 0, .041, .080)] + [stud(A((u, .5895, .2712 * C30 - .0005)), (0, 0, 1), .0066, .0050, 14) for u in (-.112, -.057, 0, .057, .112)]
    return B, R
def door():
    """앞면의 경첩과 걸쇠"""
    B, R = [], []; f, g, h = side(0), side(-PI / 3), side(PI / 3); hy = lambda y: rad(y) / 2
    for y in (FR(0, .4905)[1], FR(0, .184)[1]):
        for q, s in ((f, -1), (g, 1)): yy = np.linspace(y - .027, y + .027, 8); B.append(strap(q(s * (hy(yy) - .0150), yy, .0060), norm(q(0, y, 1) - q(0, y, 0)), .0115, .0034, e=5)); R += [stud(q(s * (hy(y + d) - .0165), y + d, .0088), norm(q(0, y, 1) - q(0, y, 0)), .0038, .0030, 12) for d in (-.0185, .0185)]
        a = -PI / 6; c = A((math.sin(a), 0, math.cos(a))) * (float(rad(y)) + .0035); r = .0056
        B.append(turned([(0, -.030), (r * .8, -.030), (r, -.028), (r, -.0165), (r * .72, -.0155), (r, -.0145), (r, -.0005), (r * .72, 0), (r, .0005), (r, .0145), (r * .72, .0155), (r, .0165), (r, .028), (r * .8, .030), (0, .030)], c + A((0, y, 0)), norm(A((math.sin(a) * (RT - RB), YT - YB, math.cos(a) * (RT - RB)))), 14))
    y0, y1 = FR(0, .278)[1], FR(0, .368)[1]
    for q, s in ((f, 1), (h, -1)): yy = np.linspace(y0, y1, 8); B.append(strap(q(s * (hy(yy) - .0135), yy, .0060), norm(q(0, .3, 1) - q(0, .3, 0)), .0084, .0034, e=3)); R += [stud(q(s * (hy(y) - .0135), y, .0088), norm(q(0, .3, 1) - q(0, .3, 0)), .0036, .0030, 12) for y in (y0 + .002, y1 - .002)]
    k = lambda x, y, o: f(*FR(x, y), o); B.append(sweep(spline([k(.108, .318, .010), k(.107, .334, .014), k(.113, .347, .017), k(.126, .352, .016), k(.140, .345, .006), k(.151, .331, -.010), k(.154, .324, -.016)], 26), np.r_[.0030, np.full(24, .0038), .0034], n=10)); B.append(turned([(0, -.006), (.0045, -.0045), (.0062, 0), (.0045, .0045), (0, .006)], k(.1545, .321, -.018), (0, 1, 0), 12))
    return B, R
def body():
    B, R, D, V = [], [], [], []; b, r = pane()
    for i in range(6): B += [turn(m, i * PI / 3) for m in b]; R += [turn(m, i * PI / 3) for m in r]
    b, r = door(); B += b + [turn(m, PI) for m in b]; R += r + [turn(m, PI) for m in r]
    B.append(hexa([(.226, .570), (.2560, .5705), (.2635, .5735), (.2700, .5775), (.2712, .5800), (.2712, .6010), (.2695, .6045), (.2640, .6065), (.2380, .6070)])); B.append(hexa([(.170, .0420), (.1960, .0425), (.2030, .0445), (.2055, .0480), (.2055, .0830), (.2035, .0870), (.1980, .0895), (.1860, .0905)]))
    # 지붕: 여섯 쪽 둥근 판과 모서리를 덮는 띠
    y = np.linspace(.606, .752, 15); rf = lambda y: np.interp(y, [.606, .615, .630, .650, .670, .690, .710, .730, .745, .752], [.2460, .2420, .2340, .2220, .2080, .1910, .1700, .1430, .1160, .1000])
    B.append(hexa(list(zip(rf(y), y)), 8, .0055)); q = np.linspace(.6065, .749, 18)
    for i in range(6):
        a = PI / 6 + i * PI / 3; d = A((math.sin(a), 0, math.cos(a))); p = d * rf(q)[:, None] + A((0, 1.0, 0)) * q[:, None]; t = norm(np.gradient(p, axis=0)); n = norm(d - t * (t @ d)[:, None]); B.append(strap(p, n, .0125, .0070, -.0020, e=6, n=14))
        R += [stud(p[k] + n[k] * .0046, n[k], .0050, .0038, 14) for k in (1, 6, 10, 14)]
    # 굴뚝, 갓, 고리
    B.append(turned([(.0980, .744), (.1040, .747), (.1045, .753), (.1000, .758), (.0985, .768), (.0960, .772), (.0905, .7745), (.0892, .780), (.0892, .834)], (0, 0, 0), (0, 1, 0), 48))
    for i in range(12):
        a = i * PI / 6; n, u = A((math.sin(a), 0, math.cos(a))), A((math.cos(a), 0, -math.sin(a))); o = outline([(-.0075, -.017, 1), (-.0075, .017, 1), (0, .0260), (.0075, .017, 1), (.0075, -.017, 1), (0, -.0260)], .004); c = n * .0884 + A((0, .803, 0))
        V.append(slab(o, .0016, .0006, 2).xf(np.stack([u, A((0, 1.0, 0)), n], 1), c)); B.append(sweep(c + o[:, :1] * u + o[:, 1:] * A((0, 1.0, 0)) + n * .0010, .0017, n=6, closed=True))
    B.append(turned([(.0880, .834), (.1100, .8265), (.1175, .8275), (.1205, .8330), (.1195, .8385), (.1150, .8430), (.1035, .8480), (.1010, .8540), (.0950, .8650), (.0830, .8780), (.0640, .8905), (.0400, .8990), (.0365, .9000), (.0368, .9050), (.0330, .9090), (.0240, .9115), (.0190, .9130), (.0225, .9190), (.0248, .9270), (.0225, .9385), (.0150, .9475), (.0070, .9510), (0, .9518)], (0, 0, 0), (0, 1, 0), 48))
    t = np.arange(48) / 48 * TAU; B.append(sweep(np.stack([np.cos(t) * .0555, .9845 + np.sin(t) * .0555, 0 * t], 1), .0105, n=12, closed=True, up=(0, 0, 1)))
    # 바닥 사발과 꼭지
    y = np.linspace(-.044, .046, 11); rb = lambda y: np.interp(y, [-.044, -.036, -.022, -.004, .018, .046], [.0900, .1080, .1290, .1480, .1640, .1740]); B.append(hexa(list(zip(rb(y), y)), 6, .0035))
    B.append(turned([(0, -.1000), (.0120, -.0995), (.0270, -.0955), (.0370, -.0870), (.0410, -.0765), (.0420, -.0705), (.0560, -.0690), (.0720, -.0635), (.0850, -.0530), (.0890, -.0440), (.0880, -.0380)], (0, 0, 0), (0, 1, 0), 44))
    # 안: 바닥, 천장, 심지통
    D.append(hexa([(0, .5640), (.2300, .5640)])); D.append(hexa([(.1840, .0920), (0, .0921)])); D.append(turned([(.0400, .0915), (.0420, .0960), (.0400, .1010), (.0260, .1040), (.0230, .1080), (.0260, .1230), (.0240, .1270), (.0150, .1285), (.0120, .1260), (0, .1255)], (0, 0, 0), (0, 1, 0), 28))
    # 날개를 받치는 턱
    for s in (1, -1):
        c = outline([(.2060, .3680), (.2360, .3575), (.2600, .3545), (.2715, .3510), (.2790, .3435), (.2805, .3360), (.2790, .3285), (.2715, .3205), (.2600, .3170), (.2360, .3190), (.2060, .3170)], .004)
        for z in (.0088, -.0148): B.append(slab(c, .0060, .0016, 3).xf(I3, A((0, 0, z))))
        for m in B[-2:]: m.xf(np.diag([s, 1.0, 1.0]), A((0, 0, 0.)))
        R += [stud(A((s * .262, .336, k * .0144)), (0, 0, k), .0082, .0062, 16) for k in (1, -1)]
    return B, R, D, V
def wing():
    """왼 날개: 톱니 축, 놋쇠 뼈, 두 겹의 구리 깃"""
    B, C, R = [], [], []; B += cog(HUB - A((0, 0, .0062)), Z1, .0595, .0365, 12, .0124, spokes=6, hub=.0165, sw=.0042, tooth=(.835, 1.0), taper=(.25, .19))
    B.append(slab(outline(BONE, .004), .0170, .0038, 3, concave=True).xf(I3, A((0, 0, -.0085)))); R += [stud(A((.2905, .4445, k * .0080)), (0, 0, k), .0066, .0044, 16) for k in (1, -1)]
    def blade(poly, z, th, k):
        """앞뒤가 같은 깃 한 장. 가운데가 도톰하고 끝이 조금 뒤로 휜다"""
        P = outline(poly, .0048); P = P if ((P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum() > 0) else P[::-1]; out = []
        w = lambda a, b: z + k * .10 * np.maximum(A(a, float) - .31, 0) ** 1.5
        for s in (1, -1): out.append(panel(lambda a, b: np.stack([A(a, float), A(b, float), w(a, b)], -1), P, th=th / 2, h=.0055, r=.0022, back=False, flip=s < 0, lift=lambda a, b: .0011 * smooth(0, .012, seg_dist(np.stack([a, b], 1), P))))
        return out
    for i, p in enumerate(FEATHER): C += blade(p, (.0010, -.0016)[i % 2], .0032, -1)
    for i, p in enumerate(COVERT):
        for s in (1, -1): C += blade(p, s * (.0052 + .0007 * (i % 2)), .0028, -s * .5)
    return B, C, R
def ring():
    """둘레를 도는 고리: 구리 구슬과 작은 톱니, 이음 고리 넷"""
    t = np.arange(120) / 120 * TAU; B = [sweep(RING + np.stack([np.cos(t) * .5, np.sin(t) * .5, 0 * t], 1), .0098, n=10, closed=True, up=(0, 0, 1))]; C = []
    for a in (.42, -.42, PI + .42, PI - .42): d = A((math.cos(a), math.sin(a), 0)); u = A((-math.sin(a), math.cos(a), 0)); B.append(turned([(.0090, -.013), (.0140, -.012), (.0150, -.008), (.0128, -.004), (.0128, .004), (.0150, .008), (.0140, .012), (.0090, .013)], RING + d * .5, u, 20))
    B += cog(RING + A((-.5, 0, -.009)), Z1, .054, .030, 10, .018, spokes=5, hub=.0165, sw=.0045); u = A((0, 1.0, 0)); C.append(turned([(0, -.034), (.012, -.0320), (.0235, -.0245), (.0320, -.0110), (.0335, 0), (.0320, .0110), (.0235, .0245), (.012, .0320), (0, .034)], RING + A((.5, 0, 0)), u, 28))
    B.append(turned([(.0325, -.0048), (.0362, -.0040), (.0362, .0040), (.0325, .0048)], RING + A((.5, 0, 0)), u, 28)); return B, C
def parts():
    B, R, D, V = body(); P = [Part('cage', join(B), 'brass', lw=.9), Part('crivet', join(R), 'rivet', lw=.35, dens=.7), Part('inner', join(D), 'inner', lw=0, dens=.5), Part('void', join(V), 'void', lw=0, dens=.3)]
    B, C, R = wing(); w = [Part('wbrass', join(B), 'brass', lw=.8, mirror=True), Part('feather', join(C), 'copper', lw=.8, mirror=True), Part('wrivet', join(R), 'rivet', lw=.35, dens=.7, mirror=True)]; B, C = ring(); r = [Part('hoop', join(B), 'brass', lw=.7, dens=.55), Part('bead', join(C), 'copper', lw=.7, dens=.7)]
    for p in w: p.node = 'wingL'
    for p in r: p.node = 'ring'
    return P + w + r

CLS.update(gold=lambda h, s, v: (h > 24) & (h < 56) & (s > .28) & (v > .24), copper=lambda h, s, v: ((h < 30) | (h > 350)) & (s > .30) & (v > .24))
def sheets():
    f = RD + 'wisp_turn.png'; return dict(F=Sheet(f, 417, 1145.8, 821.7, 0, box_=(30, 805)), S=Sheet(f, 1030, 1145.8, 821.7, 90, box_=(820, 1250)), B=Sheet(f, 1653, 1145.8, 821.7, 180, box_=(1270, 2035)), T=Sheet(f, 1030, 1145.8, 821.7, -90, flip=True, box_=(820, 1250)))
def lens(p, sh):
    """도면의 원근: 앞으로 나온 만큼 눈높이에서 멀어진다"""
    d = p @ sh.dir; r = A((math.cos(sh.yaw), 0, -math.sin(sh.yaw))); k = abs(sh.dir[2]) > .5; q = p + np.outer((p @ r) * (KX if k else .10) * np.maximum(d, 0), r); q[:, 1] += (p[:, 1] - YC) * (KY if k else .27) * np.maximum(d, 0); return q
class Wisp(Painter):
    FILL, BLOT = 1, .16
    PAL = {**Painter.PAL, 'gold': '#b8924c', 'copper': '#b4694b'}; KEEP = {**Painter.KEEP, 'gold': .85, 'copper': .80}; PAL0 = {**Painter.PAL0, 'gold': hexc('#b38f4d'), 'copper': hexc('#b56b4c')}
    def run(s):
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def lit(s):
        """등롱 안쪽을 보는 면은 불빛을 받는다"""
        if hasattr(s.p, 'node'): return
        y, x = s.at.iy[s.t], s.at.ix[s.t]; r = np.hypot(s.P[:, 0], s.P[:, 2]); k = smooth(.15, .6, -(s.P[:, 0] * s.N[:, 0] + s.P[:, 2] * s.N[:, 2]) / np.maximum(r, 1e-4)) * (s.P[:, 1] > .088) * (s.P[:, 1] < .57) * (r < .235); s.aux[y, x, 2] = np.maximum(s.aux[y, x, 2], k * (.62 - .42 * smooth(.0, .3, np.abs(s.P[:, 1] - .30)))); s.rgb[y, x] = mixc(s.rgb[y, x], hexc('#d98a3c'), k * .45)
    def m_brass(s): v = () if getattr(s.p, 'node', '') == 'ring' else 'FB' if hasattr(s.p, 'node') else 'FSBT'; s.metal(v, base='gold', cls='gold', k=.92, scr=.6, patina=.8, close=4, cut=2, warp=None if hasattr(s.p, 'node') else lens); s.lit()
    def m_copper(s): v = () if s.p.node == 'ring' else 'FB'; s.metal(v, base='copper', cls='copper', k=.95, scr=.5, patina=.5, close=5, cut=2)
    def m_rivet(s): s.metal((), col='#c49d55', scr=0, patina=.3)
    def m_void(s): s.end(s.tone(hexc('#15100d'), .05), 0.0, occ=np.full(len(s.P), .3, F4), hat=0.0)
    def m_inner(s): s.metal((), col='#a87a3e', scr=.4, patina=.8); y, x = s.at.iy[s.t], s.at.ix[s.t]; r = np.hypot(s.P[:, 0], s.P[:, 2]); s.aux[y, x, 2] = np.where(r < .046, .10, .42 * smooth(.20, .05, r) + .10)
