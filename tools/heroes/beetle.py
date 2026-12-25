"""장수풍뎅이 기령. 망치로 두드린 놋쇠 갑옷과 검은 쇠 몸통, 구리 고리를 두른 긴 뿔.
치수는 설정화(beetle_turn.png)에서 쟀다: 1단위 = 310화소, 발바닥이 y=0, 머리가 +Z. 높이와 앞뒤는 옆모습, 좌우 너비는 앞뒤 모습을 따른다.
세 그림은 모두 살짝 위에서 본 것이라(CAM) 그 시선으로 도면의 화소를 겉면에 되쏘아 못, 이음줄, 새긴 톱니의 자리를 얻는다.
딱지날개 둘과 머리, 다리 여섯은 따로 움직인다 (NODES). 뼈대는 없다"""
import os
from kit import *
from machine import *
from atlas import Part, sample
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', 'beetle_turn.png')
HEIGHT = 1.92
UP = 310.0                                     # 1단위의 화소
WHITE = A((1.0, 1, 1))


# ───────────────────────── 도면을 보는 시선 ─────────────────────────
class Cam:
    """cx: 몸 가운데의 화소, by: 바닥의 화소, yaw·pit: 정면에서 돌아간 각과 내려다보는 각"""
    def __init__(s, cx, by, yaw, pit):
        a, b = math.radians(yaw), math.radians(pit); s.cx, s.by, s.u, s.yaw, s.pit = cx, by, UP, a, b
        s.rt = A((math.cos(a), 0, -math.sin(a))); s.dir = A((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b))); s.up = np.cross(s.dir, s.rt)
    def px(s, p): return s.cx + (p @ s.rt) * s.u, s.by - (p @ s.up) * s.u
    def cast(s, f, q, lo=-1.3, hi=1.3, n=520):
        """화소들 q를 겉면 f=0에 되쏜다"""
        q = A(q, float).reshape(-1, 2); o = ((q[:, :1] - s.cx) * s.rt + (s.by - q[:, 1:]) * s.up) / s.u; t = np.linspace(hi, lo, n)
        v = f((o[:, None] + t[None, :, None] * s.dir).reshape(-1, 3)).reshape(len(q), n) < 0; k = v.any(1); o, v = o[k], v[k]      # 빗나간 화소는 버린다
        i = v.argmax(1); a, b = t[np.maximum(i - 1, 0)], t[i]
        for _ in range(26): m = (a + b) / 2; k = f(o + m[:, None] * s.dir) < 0; b = np.where(k, m, b); a = np.where(k, a, m)
        return o + b[:, None] * s.dir
CAM = dict(L=Cam(1023.7, 1046.4, 83, 8), F=Cam(350.0, 1020.0, 0, 12.8), B=Cam(1665.0, 1064.4, 180, 12.8))
def near(V, L, r=1e9, closed=False):
    """점마다 3차원 꺾은선까지의 거리와 선을 따라온 비율. r보다 먼 점은 세지 않는다"""
    L = A(L, float); L = np.vstack([L, L[:1]]) if closed else L; d, u = np.full(len(V), 9.0), np.zeros(len(V)); a, e = L[:-1], np.diff(L, axis=0); l2 = np.maximum((e * e).sum(1), 1e-14); S = np.r_[0, np.cumsum(np.sqrt(l2))]
    ix = np.nonzero(((V > L.min(0) - r) & (V < L.max(0) + r)).all(1))[0]
    for q in np.array_split(ix, len(ix) // 16000 + 1):
        if not len(q): continue
        w = V[q][:, None] - a[None]; t = clamp((w * e[None]).sum(2) / l2); m = ((w - t[..., None] * e[None]) ** 2).sum(2); k = m.argmin(1); i = np.arange(len(q)); d[q] = np.sqrt(m[i, k]); u[q] = (S[k] + t[i, k] * np.sqrt(l2[k])) / S[-1]
    return d, u


# ───────────────────────── 둥근 지붕 ─────────────────────────
class Dome:
    """z를 따라 (반너비, 꼭대기, 가장 넓은 높이, 그 아래 깊이)가 바뀌는 지붕. g=1이 겉면"""
    def __init__(s, f, n=2.4): s.f, s.n = f, n
    def h(s, y, t, m, b): return np.where(y > m, np.maximum(t - m, 1e-3), b)
    def g(s, p): w, t, m, b = s.f(p[..., 2]); y = p[..., 1]; return ((np.abs(p[..., 0]) / w) ** s.n + (np.abs(y - m) / s.h(y, t, m, b)) ** s.n) ** (1 / s.n)
    def f0(s, p): return s.g(p) - 1
    def d(s, p, e=1e-3): g = s.g(p); G = np.stack([s.g(p + k) - g for k in np.eye(3) * e], -1) / e; return (g - 1) / np.maximum(np.linalg.norm(G, axis=-1), .8)
    def n_(s, p): return grad(s.g, A(p, float).reshape(-1, 3), 1e-3)
    def sx(s, z, y): w, t, m, b = s.f(z); y = A(y, float); return w * np.maximum(1 - (np.abs(y - m) / s.h(y, t, m, b)) ** s.n, 0) ** (1 / s.n)
    def ty(s, x, z): w, t, m, b = s.f(z); return m + (t - m) * np.maximum(1 - (np.abs(x) / w) ** s.n, 0) ** (1 / s.n)
    def ez(s, x, y, a=-.34, b=-1.0):
        """x, y에서 뒤쪽 겉면의 z"""
        for _ in range(40): m = (a + b) / 2; a, b = (m, b) if s.g(A((x, y, m))) < 1 else (a, m)
        return a
    def ring(s, z, a, k=1.0):
        """단면을 도는 점. a: +x에서 위로 도는 각"""
        w, t, m, b = s.f(np.full_like(A(a, float), z)); c, q = np.cos(a), np.sin(a); e = 2 / s.n; h = np.where(q > 0, t - m, b); return np.stack([np.sign(c) * np.abs(c) ** e * w * k, m + np.sign(q) * np.abs(q) ** e * h * k, np.full_like(c, z)], -1)
def keyed(*K):
    """(z, 반너비, 꼭대기, 가장 넓은 높이, 아래 깊이)의 줄들을 잇는다"""
    K = sorted(K); return lambda z: tuple(np.maximum(v, 1e-3) for v in np.moveaxis(curve1(K, A(z, float)), -1, 0))
def wing_(z):
    z = A(z, float); k = clamp((-.18 - z) / .775); w = np.where(z > -.18, .535 - .245 * (z + .18) ** 2, .535 * (1 - k ** 2.3) ** .476); k = clamp((-.17 - z) / .785); q = np.sqrt(1 - clamp((-.35 - z) / .605) ** 2)
    return np.maximum(w, 1e-3), np.where(z > -.17, 1.101 - .9 * np.abs(z + .17) ** 2.3, .474 + .627 * (1 - k ** 2.2) ** .56), .474 + .186 * q, .45 * q + .01
WING = Dome(wing_)
PRO = Dome(keyed((.05, .470, 1.045, .64, .6), (.158, .487, 1.062, .64, .6), (.21, .492, 1.069, .64, .6), (.28, .482, 1.075, .64, .6), (.36, .455, 1.073, .64, .6), (.43, .420, 1.052, .635, .6), (.49, .384, 1.026, .625, .6), (.545, .335, .990, .62, .6), (.575, .312, .966, .62, .6), (.60, .285, .946, .62, .6), (.645, .235, .9116, .62, .6), (.70, .16, .85, .62, .6)), 2.25)
BODY = Dome(keyed((.56, .17, .80, .60, .13), (.50, .225, .86, .60, .165), (.42, .315, .96, .595, .20), (.33, .385, 1.0, .59, .235), (.25, .425, 1.015, .59, .27), (.16, .450, 1.025, .595, .295), (.06, .470, 1.035, .60, .325), (-.06, .487, 1.050, .60, .365), (-.20, .490, 1.052, .60, .365), (-.35, .480, 1.036, .60, .363), (-.50, .455, .998, .60, .360), (-.65, .398, .918, .59, .315), (-.78, .312, .808, .57, .235), (-.87, .212, .685, .55, .145), (-.925, .100, .575, .52, .06), (-.94, .03, .53, .515, .02)), 2.2)


class Sky:
    """가운데 C에서 본 방향을 평면에 편다 (한가운데 n0). 지붕을 이 평면의 외곽선대로 오린다"""
    def __init__(s, dome, C, n0, e1, R=.5): s.D, s.C, s.R = dome, A(C, float), R; s.n = norm(n0); s.x = norm(A(e1, float) - s.n * (A(e1, float) @ s.n)); s.y = np.cross(s.n, s.x)
    def __call__(s, a, b):
        a, b = A(a, float), A(b, float); r = np.hypot(a, b); k = np.where(r < 1e-9, 1 / s.R, np.sin(r / s.R) / np.maximum(r, 1e-9)); d = np.cos(r / s.R)[..., None] * s.n + (a * k)[..., None] * s.x + (b * k)[..., None] * s.y; lo, hi = np.zeros_like(r), np.full_like(r, 1.4)
        for _ in range(34): m = (lo + hi) / 2; q = s.D.g(s.C + d * m[..., None]) < 1; lo, hi = np.where(q, m, lo), np.where(q, hi, m)
        return s.C + d * lo[..., None]
    def inv(s, P): d = norm(A(P, float) - s.C); t = np.arccos(clamp(d @ s.n, -1, 1)); x, y = d @ s.x, d @ s.y; k = s.R * t / np.maximum(np.hypot(x, y), 1e-9); return np.stack([x * k, y * k], -1)


def band(sky, poly, w=.0165, th=.0125, inset=.0140, off=-.0025, step=.0125):
    """평면의 외곽선을 따라 겉면에 두르는 테"""
    n = int(np.linalg.norm(np.diff(np.vstack([poly, poly[:1]]), axis=0), axis=1).sum() / step); q = resample(np.c_[poly, np.zeros(len(poly))], n, True)[:, :2]; t = norm(np.roll(q, -1, 0) - np.roll(q, 1, 0)); s = np.sign((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum())
    c = q + np.stack([-t[:, 1], t[:, 0]], 1) * s * inset; P = sky(c[:, 0], c[:, 1]); return strap(P, sky.D.n_(P), w, th, off, 4.5, 16, closed=True)


# ───────────────────────── 딱지날개 ─────────────────────────
def edge_wing():
    """왼쪽 딱지날개의 둘레: 앞 안쪽 모서리에서 바깥으로 돌아 뒤끝을 지나 솔기로 올라온다"""
    P = [(x, WING.ty(x, z), z) for x, z in ((.016, .000), (.050, .052), (.098, .098), (.150, .124), (.205, .1335))]
    P += [(WING.sx(z, y), y, z) for z, y in ((.128, .995), (.130, .962), (.142, .919), (.158, .866), (.171, .819), (.177, .773), (.173, .727), (.158, .680), (.130, .638), (.087, .606), (.022, .574), (-.053, .552), (-.150, .540), (-.282, .533), (-.400, .527), (-.484, .521), (-.570, .513), (-.650, .503), (-.720, .491), (-.780, .479), (-.830, .467), (-.875, .457))]
    P += [(x, y, WING.ez(x, y)) for x, y in ((.115, .450), (.075, .448), (.050, .455), (.040, .475), (.037, .53), (.035, .61), (.032, .70), (.028, .79), (.024, .87))]
    P += [(x, WING.ty(x, z), z) for x, z in ((.020, -.68), (.016, -.55), (.012, -.40), (.010, -.24), (.010, -.10), (.0115, -.03))]; return spline(A(P, float), 330, closed=True)
SKYW = Sky(WING, (0, .62, -.34), (.72, .66, -.22), (0, 0, -1))
# 옆모습의 화소로 적은 자리들
S_RIV = [(1016.7, 778.8), (1142, 776.7), (1015.3, 801.7), (1147.2, 801.2), (1012, 841.2), (1163, 741), (1156.7, 880.5), (1182, 880.8), (1243.2, 882.8), (1073, 851.7), (1100.3, 853), (1100.3, 885.3)]
S_LINE = dict(ring=[(1149, 748), (1152.5, 762), (1156.8, 783), (1161.6, 807), (1165.8, 831.7), (1168.7, 858.3), (1169.6, 893)], hor=[(1006.3, 792.2), (1030, 788), (1060, 785.2), (1090, 785), (1120, 787), (1155.6, 790.7)])
S_HATCH = [[(1049.2, 789.2), (1057, 798.3), (1065.8, 808)], [(1060.3, 796), (1068, 804), (1076.5, 814.8)], [(1134.5, 829.5), (1135.6, 833)], [(1137.6, 829), (1139, 832.6)], [(1141, 827), (1142.4, 831.4)], [(1166, 824), (1175, 824.6), (1185, 829)], [(1167, 824.4), (1174, 827), (1180.5, 831)],
           [(1222, 774), (1228, 782), (1234, 792)], [(1228, 774), (1234, 783), (1238.5, 791)], [(1263, 858), (1268, 868), (1275.5, 876)], [(1268, 855), (1274, 866), (1281, 875)], [(1273.5, 851), (1279, 861), (1285, 870)]]
B_HATCH = [[(1629, 862), (1625.5, 868), (1622, 877)], [(1634, 862), (1630, 870), (1627, 880)], [(1586.5, 936), (1591, 946), (1596, 956)], [(1592, 934.5), (1597.5, 946), (1603.5, 957)], [(1598.5, 934), (1603.5, 943), (1609, 953)], [(1606, 742), (1614.5, 750)], [(1613, 741), (1621, 749)], [(1567, 748), (1574, 742.5)], [(1571, 752.5), (1580, 745.5)], [(1548, 848), (1553.5, 858)]]
S_PATCH = [(1066, 842.8), (1105.5, 845.2), (1109.7, 849), (1109.7, 893.5), (1066, 890)]
P_PATCH = [(918.8, 714), (970, 722), (977, 745), (970, 806.5), (963.2, 808), (936, 799.5), (912.5, 794.6), (910, 790), (913.2, 760), (916, 736)]
P_RIV = [(853.2, 780.8), (870, 801.2), (880.8, 834.8), (879.2, 867.2), (908.4, 876), (955.2, 845.2)]; P_CRIV = [(927.2, 731.2), (918.8, 785.2), (954.8, 795.2)]
P_HATCH = [[(918.5, 850), (922.5, 860)], [(923, 846), (927.5, 857)], [(912, 838), (920, 833)], [(935, 848), (937, 853)], [(939, 847), (941, 852)], [(893, 708), (900, 714), (907, 718)], [(887, 709), (893, 714.5)]]
H_U = [(720, 745), (730, 763.3), (745, 785), (761.7, 803.3), (773.3, 813.3), (775.4, 818.5), (771.7, 830), (766.7, 842), (757.5, 851), (745, 857)]
H_RIV = [(738.7, 793), (751.2, 808), (765.5, 822)]
H_HATCH = [[(765.8, 890.8), (768.3, 883.3), (773.3, 875.8), (781.7, 871.7), (788, 870.8)], [(748.5, 878.5), (757, 884), (765.8, 890.8)], [(819, 906), (833, 900), (847, 895)], [(808, 796), (815, 802)], [(812, 797), (819, 803)], [(816.5, 796.5), (820.5, 801.5)], [(788, 796), (797, 800.5), (804, 801.5)], [(790.5, 799.5), (799.5, 803)], [(751, 866.5), (757, 864), (762, 859.5)]]
H_GRV = [[(702, 768), (712, 789), (727, 816), (738.5, 839), (747, 853.5)], [(712, 778), (724, 802), (737, 825), (748, 844), (752.5, 852)], [(728, 803), (740, 822), (750, 838), (757, 850)], [(716, 795), (727, 817), (736, 835), (745, 852)], [(694, 742), (700, 762), (707, 779)], [(718.5, 762), (727, 780), (736, 792)]]

def onto(cam, dome, pts, n=0):
    P = CAM[cam].cast(dome, spline(A(pts, float), n) if n else pts); return P
MARK = {}                                       # 칠할 때 쓰는 선과 자리 (겉면 위의 3차원 점)

def wing():
    E = edge_wing(); poly = SKYW.inv(E); f = SKYW; m = panel(f, poly, th=.012, off=-.012, h=.0175, r=.0055); m.attr['ed'] = near(f(m.attr['pa'], m.attr['pb']), E, closed=True)[0]; m.n = None; bd = band(SKYW, poly)
    g = WING.f0; R = np.vstack([onto('L', g, S_RIV), [(x, WING.ty(x, z), z) for x, z in ((.070, -.360), (.070, -.440))], onto('B', g, [(1636.2, 967.2)])]); N = WING.n_(R); rv = [stud(p - n * .001, n, .0125, .0075, 16) for p, n in zip(R, N)]
    # 솔기까지 이어지는 테: 위에서는 뒤로 휘어 뒷모습의 아치가 된다
    ring = onto('L', g, S_LINE['ring'], 40); top = A([(x, WING.ty(x, z), z) for x, z in ((.045, -.402), (.10, -.395), (.16, -.387), (.22, -.380), (.275, -.374))]); K = [(spline(np.vstack([top, ring[::5], ring[-1:]]), 100), .0044, 0), (onto('L', g, S_LINE['hor'], 46), .0040, 0)]
    K += [(onto('L', g, h, 9), .0028, 1) for h in S_HATCH] + [(onto('B', g, h, 9), .0028, 1) for h in B_HATCH]; K = [k for k in K if len(k[0]) > 2]; G = []
    for cam, q, r in (('L', (1220, 830.8), .088), ('L', (1045.8, 866.7), .089), ('B', (1578.2, 888.8), .077)): c = onto(cam, g, [q])[0]; n = WING.n_(c)[0]; b = basis(n); G.append((c, b, r))
    MARK['wing'] = dict(poly=poly, line=K, riv=R, gear=G, patch=spline_loop('L', g, S_PATCH, 90))
    # 꼭대기의 손잡이 둘
    kn = []
    for q in ((1040, 738), (1091.2, 735.2)): c = onto('L', g, [q])[0]; n = norm(WING.n_(c)[0] + (0, .5, 0)); MARK.setdefault('knob', []).append(c); kn.append(turned([(.036, -.006), (.036, .004), (.031, .0085), (.019, .0095), (.0160, .015), (.0165, .022), (.0225, .0275), (.0250, .034), (.0245, .041), (.0195, .0485), (.0105, .0525), (0, .0535)], c, n, 24, 40))
    return m, bd, rv, kn
def spline_loop(cam, g, pts, n): q = outline(pts, 4.0); return CAM[cam].cast(g, q)


# ───────────────────────── 앞가슴 ─────────────────────────
def edge_pro():
    """앞가슴 판의 왼쪽 반 둘레: 앞 테의 한가운데에서 아래 모서리, 뒤 테의 한가운데로"""
    H = [(0, .9116, .643), (.094, .898, .642), (.172, .861, .625), (.226, .817, .600), (.269, .760, .575), (.290, .696, .563), (.304, .640, .562), (.320, .603, .574), (.345, .578, .556), (.378, .560, .500), (.402, .546, .435), (.418, .556, .400), (.442, .606, .356), (.468, .650, .285), (.484, .676, .238), (.490, .702, .214), (.487, .734, .210), (.479, .782, .225), (.466, .830, .231), (.440, .870, .221), (.38, .926, .203), (.30, .984, .187), (.15, 1.045, .168), (0, 1.062, .160)]; return A(H, float)
SKYP = Sky(PRO, (0, .60, .32), (0, 1, .10), (1, 0, 0), .42)
HORN2 = [(.955, .425, .105, 1.55), (1.03, .452, .085, 1.40), (1.095, .492, .066, 1.22), (1.146, .537, .048, 1.10), (1.181, .585, .033, 1.05), (1.203, .632, .019), (1.211, .672, .0055)]     # 짧은 뿔: (높이, 앞, 굵기, 옆 너비 ÷ 굵기)
class Path:
    """가운데 면(x=0)을 지나는, 굵기가 바뀌는 길. K: [(높이, 앞, 굵기[, 옆 너비 ÷ 굵기])]. 가장 가까운 자리를 이어서 찾아 마디가 지지 않는다"""
    def __init__(s, K, n=260): K = A([tuple(k) + (1.0,) * (4 - len(k)) for k in K], float); S = spline(np.c_[0 * K[:, 0], K], n); s.S = S[:, 1:]; s.T = np.gradient(S[:, 1:3], axis=0); s.i = np.arange(n); s.n = n
    def at(s, t, c): return np.interp(t, s.i, c)
    def __call__(s, p):
        c = s.S[::10, :2]; t = (((p[:, None, 1:] - c[None]) ** 2).sum(2).argmin(1) * 10).astype(float)
        for _ in range(4): ty, tz = s.at(t, s.T[:, 0]), s.at(t, s.T[:, 1]); t = clamp(t + ((p[:, 1] - s.at(t, s.S[:, 0])) * ty + (p[:, 2] - s.at(t, s.S[:, 1])) * tz) / np.maximum(ty * ty + tz * tz, 1e-12), 0, s.n - 1)
        return np.sqrt((p[:, 0] / s.at(t, s.S[:, 3])) ** 2 + (p[:, 1] - s.at(t, s.S[:, 0])) ** 2 + (p[:, 2] - s.at(t, s.S[:, 1])) ** 2) - s.at(t, s.S[:, 2])
def pro_solid(p, K=Path(HORN2)): return smin(PRO.d(p), K(p), .125)
def patch_pro(g):
    """목 뒤 구리 덧판의 둘레 (SKYP의 평면). 옆에서 보이는 앞선과 아랫선은 도면에서, 등성이 너머는 가운데 가까이까지 잇는다. 뒤쪽은 테가 자른다"""
    T = lambda x, z: (x, PRO.ty(x, z), z); return outline(SKYP.inv(np.vstack([[T(.078, .350)], onto('L', g, [(916, 736), (913.4, 760), (910.4, 787), (913.5, 794.4), (936, 799.5), (962, 807.5)]), [(PRO.sx(.12, .77), .77, .12), T(.36, .12), T(.2, .12), T(.078, .12)]])), .008)
def pronotum():
    H = edge_pro(); E = np.vstack([H, (H * A((-1, 1, 1)))[-2:0:-1]]); poly = spline(SKYP.inv(E), 420, closed=True); B = SKYP(poly[:, 0], poly[:, 1]); lo = poly.min(0) - .06; w = 640; st = (poly.max(0) + .06 - lo).max() / w
    X, Y = np.meshgrid(lo[0] + (np.arange(w) + .5) * st, lo[1] + (np.arange(w) + .5) * st); q = np.stack([X.ravel(), Y.ravel()], 1); im = (seg_dist(q, poly) * np.where(inside(q, poly), -1, 1)).reshape(w, w); cut = lambda p: (lambda c: sample(im, (c[:, 0] - lo[0]) / st, (c[:, 1] - lo[1]) / st))(SKYP.inv(p))
    f = lambda p: smax(smax(pro_solid(p), -(PRO.d(p) + .015), .004), cut(p).astype(float), .008); m = sdf_mesh(f, (-.52, .50, .13), (.52, 1.25, .70), .0092)
    d = PRO.d(m.v); m.attr['ed'] = near(m.v, B, closed=True)[0]; m.attr['back'] = ((d < -.010) & (np.abs(pro_solid(m.v)) > .006)).astype(float)
    m.n = None; bd = band(SKYP, poly)
    g = pro_solid; R = np.vstack([onto('L', g, P_RIV), onto('L', g, P_CRIV)]); N = grad(g, R, 1e-3); rv = [stud(p - n * .001, n, .0125, .0075, 16) for p, n in zip(R, N)]; rv += [stud(p * A((-1, 1, 1)) - n * A((-1, 1, 1)) * .001, n * A((-1, 1, 1)), .0125, .0075, 16) for p, n in zip(R, N)]
    MARK['pro'] = dict(line=[(onto('L', g, h, 12), .0030, 1) for h in P_HATCH], riv=R, patch=patch_pro(g)); return m, bd, rv


# ───────────────────────── 머리와 긴 뿔 ─────────────────────────
HC, HR = A((0, .645, .58)), A((.262, .225, .335)); AXE = norm(A((.862, 0, .507))); EC = A((.2060, .662, .7165))       # 머리의 한가운데와 크기, 눈이 보는 쪽, 눈테의 한가운데
def plate_sd(p):
    q = np.abs(p - HC) / HR; g = ((q[:, 0] ** 2.4 + q[:, 1] ** 2.4) ** (2.6 / 2.4) + q[:, 2] ** 2.6) ** (1 / 2.6); e = 1e-3
    G = np.stack([(((np.abs(p + d - HC) / HR)[:, 0] ** 2.4 + (np.abs(p + d - HC) / HR)[:, 1] ** 2.4) ** (2.6 / 2.4) + (np.abs(p + d - HC) / HR)[:, 2] ** 2.6) ** (1 / 2.6) - g for d in np.eye(3) * e], -1) / e; return smax((g - 1) / np.maximum(np.linalg.norm(G, axis=-1), 1.5), (np.abs(p[:, 0]) - EC[0]) * AXE[0] + (p[:, 2] - EC[2]) * AXE[2] - .004, .045)
HORN = [(.700, .838, .094, 1.06), (.755, .870, .100, 1.12), (.812, .906, .100, 1.07), (.885, .965, .095, .92), (.985, 1.017, .0885, .83), (1.083, 1.059, .0805, .87), (1.181, 1.083, .0730, .93), (1.279, 1.0915, .0690, .96), (1.330, 1.0910, .0665, .98), (1.377, 1.0835, .0600, .98), (1.430, 1.0700, .0585, 1.10), (1.462, 1.0600, .0560, 1.12)]
SPUR = [(.900, .892, .046, .70), (.945, .871, .025, .75), (.985, .8575, .0065)]; PRONG = [(1.440, 1.046, .046, .95), (1.492, 1.008, .046, .92), (1.535, .960, .034, .92), (1.576, .917, .0185), (1.622, .879, .0040)]
YL = A([(0, .586), (8, .580), (14, .561), (20, .531), (24.4, .512), (28, .522), (33, .537), (38.5, .540), (45, .527), (55, .499), (63, .478), (70, .492), (80, .521), (90, .541), (115, .575), (180, .60)])
def low(p): return np.interp(np.degrees(np.arctan2(np.abs(p[:, 0]), p[:, 2] - .58)), YL[:, 0], YL[:, 1])
def rear(p): return .583 + .072 * smooth(.69, .87, p[:, 1]) - .010 * smooth(.62, .50, p[:, 1])
def head_solid(p, H=Path(HORN), S=Path(SPUR, 120), R=Path(PRONG, 160)): return smin(smin(smin(plate_sd(p), H(p), .034), S(p), .022), R(p), .016)
def hem():
    """머리판의 가장자리를 도는 길: 아랫단을 앞으로 돌고, 뒤 가장자리를 위로 넘는다"""
    def cut(o, d, z=None):
        r0, r1 = np.zeros(len(d)), np.full(len(d), .5)
        for _ in range(26):
            r = (r0 + r1) / 2; q = o + d * r[:, None]
            if z is not None: q[:, 2] = rear(q) + z
            k = head_solid(q) < 0; r0, r1 = np.where(k, r, r0), np.where(k, r1, r)
        q = o + d * r0[:, None]
        if z is not None: q[:, 2] = rear(q) + z
        return q
    a = np.radians(np.linspace(-84, 84, 113)); y = np.interp(np.abs(np.degrees(a)), YL[:, 0], YL[:, 1]) + .008; L = cut(np.c_[0 * a, y, 0 * a + .58], np.stack([np.sin(a), 0 * a, np.cos(a)], 1))
    b = np.radians(np.linspace(-20, 200, 131)); T = cut(np.tile(A((0, .645, .6)), (len(b), 1)), np.stack([np.cos(b), np.sin(b), 0 * b], 1), .008); return spline(np.vstack([L, T])[::3], 420, closed=True)
def head():
    f = lambda p: smax(smax(head_solid(p), low(p) - p[:, 1], .006), rear(p) - p[:, 2], .007)
    m = sdf_mesh(f, (-.30, .455, .56), (.30, 1.66, 1.20), .0088); k = low(m.v); m.attr['ed'] = np.minimum(np.abs(m.v[:, 1] - k) + .3 * (m.v[:, 1] > .75), np.abs(m.v[:, 2] - rear(m.v))); m.attr['back'] = ((m.v[:, 2] < rear(m.v) + .0035) | (m.v[:, 1] < k + .0025)).astype(float) * (m.v[:, 1] < .9)
    g = head_solid; R = onto('L', g, H_RIV); N = grad(g, R, 1e-3); r2 = onto('L', g, [(772.8, 867.5)]); n2_ = grad(g, r2, 1e-3); rv = [stud(p - n * .001, n, .0115, .0070, 16) for p, n in zip(R, N)] + [stud(r2[0] - n2_[0] * .001, n2_[0], .0070, .0045, 12)]
    U = onto('L', g, H_U, 60); e = U[-1]; fr = Cam(0, 0, 0, 0); U = np.vstack([U, fr.cast(g, [(e[0] * (1 - t) * UP, -lerp(e[1], .634, t * (2 - t)) * UP) for t in np.linspace(.12, 1, 8)])])
    MARK['hd'] = dict(u=U, line=[(onto('L', g, h, 14), .0030, 1) for h in H_HATCH] + [(onto('L', g, h, 26), .0026, 1) for h in H_GRV], riv=R, riv2=r2); return m, rv, sweep(hem(), .0105, n=12, closed=True)
def eyes():
    b = basis(AXE); a = np.linspace(0, TAU, 56, endpoint=False); T = EC + AXE * .004 + np.outer(np.cos(a) * .098, b[:, 0]) + np.outer(np.sin(a) * .100, b[:, 1]); up = clamp(np.sin(a - .35)) ** 1.5
    ring = sweep(T, .0155 + .0045 * up, .021 + .006 * up, n=14, fr=(norm(np.roll(T, -1, 0) - np.roll(T, 1, 0)), norm(T - EC), np.broadcast_to(AXE, T.shape)), closed=True)
    sock = turned([(.098, -.050), (.098, -.004), (.086, .004), (.076, -.012), (0, -.012)], EC, AXE, 40, 40); m = lathe([(math.cos(t), math.sin(t)) for t in np.linspace(-.25, math.pi / 2, 20)], 48); q = m.v.copy(); m.attr.update(eu=q[:, 0], ev=-q[:, 2], ew=q[:, 1]); m.v = EC + AXE * .008 + (q * A((.0790, .070, .0840))) @ np.stack([b[:, 0], b[:, 2], -b[:, 1]], 1).T; m.n = None
    k = np.stack([m.attr['eu'], m.attr['ev']], 1); m.uv = (norm(k + 1e-12) * (np.arccos(clamp(m.attr['ew'], -1, 1)) * .080)[:, None])[m.f]       # 가운데서 고르게 펼친 원판: 극좌표로 펼치면 면을 줄일 때 빛점이 각진다
    return ring, sock, m
def hornring():
    """뿔을 비스듬히 두른 구리 고리. 앞이 뾰족하게 처진다"""
    a = np.linspace(0, TAU, 72, endpoint=False); t = np.linspace(0, 1, 9); d = norm(A((0, -.610, .792))); Q = []
    for k in t:
        c = lerp(A((0, 1.4090, 1.0805)), A((0, 1.5225, 1.0650)), k); r = 1 + .045 * (2 * k - 1) ** 2; f = clamp(np.sin(a)) ** 5 * lerp(.016, .004, k)
        t_ = clamp(np.sin(a)); Q.append(c + np.outer(np.where(np.sin(a) > 0, np.sign(np.cos(a)) * (.52 * np.abs(np.cos(a)) + .48 * (1 - t_ ** 2.1)), np.cos(a)) * lerp(.0800, .0770, k) * r, (1, 0, 0)) + np.outer(np.sin(a) * lerp(.1085, .1040, k) * r, d) - np.outer(f, (0, 1, 0)))
    P = np.stack(Q); C = P.mean(1, keepdims=True); m, P = plate(P, .011, C, closed_u=True, lip=.0065); m[0] = sharp(m[0], 34); R, N = [], []
    for u in (.045, .160): p, n = on(P, .5, u); R.append(p); N.append(n)
    N = [n if n[0] > 0 else n for n in N]; rv = [stud(p - n * .001, n, .0115, .0070, 16) for p, n in zip(R, N)]; rv += [stud(p * A((-1, 1, 1)) - n * A((-1, 1, 1)) * .001, n * A((-1, 1, 1)), .0115, .0070, 16) for p, n in zip(R, N)]; MARK['ring'] = dict(riv=A(R)); return m, rv
def steel():
    K = A([(1.420, 1.072, .040, .040), (1.470, 1.066, .0600, .053), (1.523, 1.0545, .0715, .0575), (1.571, 1.0455, .0690, .055), (1.620, 1.0390, .0610, .0505), (1.669, 1.0275, .0530, .0455), (1.717, 1.0090, .0450, .0385), (1.765, .9835, .0360, .0305), (1.813, .9520, .0265, .0220), (1.862, .9130, .0160, .0130), (1.895, .8820, .0075, .0065), (1.915, .8615, .0012, .0012)]); S = spline(np.c_[np.zeros(len(K)), K], 44)
    m = sweep(S[:, :3], S[:, 4], S[:, 3], n=28, sec=ellipse(28, 2.15), up=(0, 0, 1), cap=(False, True)); m.attr['sa'] = m.v[:, 0]; return m
def jaw():
    """쇠 턱: 앞의 각진 덩어리와 목 밑, 아랫입술, 굽은 집게 한 쌍"""
    H = A([(0, .895), (.060, .894), (.086, .886), (.108, .852), (.134, .806), (.155, .762), (.166, .710), (.166, .650), (.120, .620)]); pl = outline(np.vstack([H, (H * (-1, 1))[:0:-1]]), .010)
    def loft(R): Q = np.stack([np.c_[pl[:, 0] * k, np.full(len(pl), y), .76 + (pl[:, 1] - .76) * d] for y, k, d in R]); g = grid(Q, closed_u=True); return sharp(weld(join([g, tess(Q[0]), tess(Q[-1])])), 30)
    o = [loft([(.605, .90, .92), (.545, .97, .985), (.500, .99, 1.0), (.470, .93, 1.005), (.445, .82, 1.0), (.428, .735, .97), (.424, .70, .94)])]
    o.append(loft([(.440, .66, .93), (.408, .60, .90), (.394, .50, .84), (.391, .42, .76)]))
    # 목 밑: 뒤로 갈수록 올라간다
    a = np.linspace(0, TAU, 44, endpoint=False); Q = np.stack([np.stack([np.cos(a) * w, y + np.sin(a) * h, np.full(44, z)], 1) for z, y, w, h in ((.845, .480, .085, .050), (.800, .475, .135, .085), (.730, .485, .170, .108), (.650, .505, .190, .112), (.570, .530, .195, .110), (.500, .550, .190, .110))]); o.append(weld(join([grid(Q, closed_u=True), fan(Q[0], Q[0].mean(0)), fan(Q[-1], Q[-1].mean(0))])))
    J = A([(.150, .468, .775), (.226, .388, .846), (.180, .354, .928), (.086, .356, 1.006)]); md = []
    for i, r in ((0, .0245), (1, .0250), (2, .0235)):
        d = norm(J[i + 1] - J[i]); p = np.stack([J[i] + d * (.0 if i else -.03), lerp(J[i], J[i + 1], .5) + (0, -.004 * i, 0), J[i + 1] - d * (.004 if i < 2 else 0)]); k = spline(p, 9); md.append(sweep(k, r * np.linspace(1.04, .96, 9), n=16, cap=(.35, .35 if i < 2 else .8)))
    md.append(turned([(.036, -.02), (.036, .006), (.031, .012), (.0, .012)], J[0] - norm(J[1] - J[0]) * .004, J[1] - J[0], 24, 40)); return join(o), join(md)


# ───────────────────────── 쇠 몸통 ─────────────────────────
SEG = (.500, .435, .372, .300, .205, .085, -.060, -.205, -.362, -.514, -.640, -.745, -.840, -.905, -.938)
def body():
    a = np.linspace(0, TAU, 96, endpoint=False); R = []
    for i, (z0, z1) in enumerate(zip(SEG[:-1], SEG[1:])):
        for t, k in ((0, .975), (.02, 1.0), (.25, 1.012), (.6, 1.014), (.90, 1.006), (1.0, .985)): R.append(BODY.ring(lerp(z0, z1, t), a, k))
    Q = np.stack(R); m = weld(join([grid(Q, closed_u=True), fan(Q[0], Q[0].mean(0)), fan(Q[-1], Q[-1].mean(0))])); m = sharp(m, 24); return m
def collar():
    """목의 주름통: 고개를 끄덕여도 모양이 그대로인, 가로축을 도는 통"""
    x = np.linspace(-1, 1, 89); r = .236 * (1 - np.abs(x * .985) ** 2.4) ** (1 / 2.4) * (1 + .016 * np.cos(x * math.pi * 25)); m = lathe([(q, k * .256) for q, k in zip(r, x)], 48, 'x'); m.v += A((0, .66, .50)); return m
def neckwall():
    """앞가슴 판과 몸통 사이를 막는 검은 벽. 고개를 숙여도 속이 비쳐 보이지 않는다"""
    a = np.linspace(-.06, math.pi + .06, 44); P = np.stack([lerp(BODY.ring(.42, a, .96), PRO.ring(.42, a, .968), t) - np.outer(np.sin(np.full(44, t * math.pi)), (0, 0, .02)) for t in np.linspace(0, 1, 5)]); return shell(P, .006)
def bellows():
    a = np.linspace(-.35, math.pi + .35, 90); R = []
    for i, z in enumerate(np.linspace(.055, .285, 41)): R.append(BODY.ring(z, a, 1.028 + .014 * math.cos(i * math.pi / 2.5)))
    P = np.stack(R); return grid(P)
def sideplate():
    """딱지날개 앞자락 아래의 못 박은 쇠판"""
    f = lambda z, y: np.stack([BODY.sx(z, y) * 1.012, y, z], -1); q = rounded([(.104, .615), (.098, .535), (.060, .507), (-.045, .487), (-.110, .466), (-.150, .449), (-.190, .448), (-.206, .474), (-.206, .615)], .022, .010); m = panel(f, q, th=.010, h=.014, flip=True); r = []
    for z, y in ((.074, .541), (-.166, .486)): p = f(A(z), A(y)); n = BODY.n_(p)[0]; r.append(stud(p + n * .009, n, .0115, .0070, 16))
    return m, r
def cables(): return hose([(.415, .580, .110), (.458, .520, .122), (.436, .440, .140), (.375, .395, .160)], .0150, .0105, .82, 9) + hose([(.420, .590, .080), (.462, .515, .092), (.432, .425, .108), (.370, .385, .120)], .0120, .0095, .82, 9)
def spurwheel(): return join([m for m in cog((.4535, .603, .1996), (1, .02, .23), .0790, .040, 13, .022, spokes=5, hub=.020, sw=.0065, k=3)])
def under():
    """딱지날개를 열면 보이는 속: 쇠 갈비, 맞물린 톱니 둘, 접어 둔 얇은 구리 날개"""
    ribs = [sweep(BODY.ring(z, np.linspace(.10, math.pi - .10, 46), 1.010), .0115, .0072, n=10) for z in (.030, -.135, -.290, -.440, -.580, -.695)]; g = []
    for z, R, n, up in ((-.060, .078, 12, 0), (-.2145, .092, 14, .22)): c = A((0, BODY.ty(0, z) + .0125, z)); k = BODY.n_(c)[0]; g += cog(c, k, R, R * .56, n, .0125, up=(math.sin(up), 0, math.cos(up)), spokes=4, hub=R * .24, sw=R * .085, k=3)
    v = np.linspace(0, 1, 26); u = np.linspace(0, 1, 25); z = lerp(.045, -.735, v); w0, w1 = curve1([(0, 1.17), (.12, 1.22), (.5, 1.24), (.8, 1.27), (1, 1.36)], v), curve1([(0, .98), (.12, .74), (.45, .62), (.75, .76), (.93, 1.02), (1, 1.22)], v)
    P = np.stack([BODY.ring(zz, lerp(a, b, u), 1.0) for zz, a, b in zip(z, w0, w1)]); N = BODY.n_(P).reshape(P.shape); P = P + N * (.0175 + .0050 * np.abs(((u * 6) % 1) * 2 - 1) * smooth(0, .15, v)[:, None])[..., None]; wg = shell(P, .0030, N); hg = turned([(.026, -.01), (.026, .012), (.020, .018), (0, .018)], P[0, 12] - N[0, 12] * .006, N[0, 12], 20, 40)
    return ribs, g, wg, hg
def scutellum():
    """솔기 앞의 작은 방패판"""
    q = rounded([(-.112, .150), (.112, .150), (.096, .112), (.046, .058), (0, .012), (-.046, .058), (-.096, .112)], .014, .008); m = panel(lambda x, z: np.stack([x, WING.ty(x, np.minimum(z, .16)) - .020, z], -1), q, th=.012, h=.014, flip=True); return m
def loops():
    """어깨의 손잡이 고리와 받침"""
    f = pro_solid; q = CAM['F'].cast(f, [(248.0, 784.0)])[0]; a = A((abs(q[0]), q[1], q[2])); k = A((.385, 0, .215)); k[1] = PRO.ty(k[0], k[2]); na, nk = PRO.n_(a)[0], PRO.n_(k)[0]
    MARK['loop'] = [a, k]; P = spline([a - na * .01, a + na * .040 + (0, .012, -.01), (.408, .995, .418), (.434, 1.040, .366), (.443, 1.042, .310), (.432, 1.000, .255), k + nk * .030, k - nk * .01], 46); o = [sweep(P, .0125, n=14)]
    for c, n, d in ((a, na, P[4] - P[0]), (k, nk, P[-5] - P[-1])): o.append(turned([(.034, -.006), (.034, .006), (.029, .0115), (.0195, .0125), (.0175, .017), (.0125, .018)], c, norm(n + norm(d) * .6), 26, 40))
    return o


# ───────────────────────── 다리 ─────────────────────────
LEG = [dict(hip=(.335, .415, .205), end=(.530, .407, .438), knee=(.594, .3925, .480), ank=(.587, .129, .578), beads=[(.602, .098, .606), (.632, .067, .648), (.662, .051, .688)], tips=[(.716, .002, .790), (.793, .002, .862)], col=(.098, .078), iron=False, spike=[(.115, -2.5, .026)]),
       dict(hip=(.365, .374, .055), end=(.640, .4545, -.052), knee=(.703, .430, -.087), ank=(.755, .150, -.097), beads=[(.783, .108, -.103), (.818, .080, -.125), (.852, .061, -.148)], tips=[(.915, .002, -.178), (.972, .002, -.250)], col=(.084, .068), iron=False, spike=[(.150, .15, .040)]),
       dict(hip=(.365, .337, -.255), end=(.550, .441, -.479), knee=(.613, .430, -.524), ank=(.587, .144, -.618), beads=[(.604, .105, -.643), (.637, .078, -.684), (.670, .060, -.726)], tips=[(.728, .002, -.816), (.793, .002, -.853)], col=(.080, .066), iron=True, spike=[(.105, 2.15, .038), (.180, 2.15, .040), (.150, -.4, .034)])]
def loc(m, L, k):
    """축을 따라간 자리(ld)와 도는 각(la), 어느 마디인지(lk)를 남긴다"""
    q = m.v - L.O; d = q @ L.D; m.attr.update(ld=d, la=np.arctan2(q @ L.Z, q @ L.X), lk=np.full(len(d), float(k))); return m
def leg(i):
    G = LEG[i]; v = {k: A(G[k], float) for k in ('hip', 'end', 'knee', 'ank')}; out = dict(m=[], i=[], d=[]); F = Limb(v['hip'], v['end'] - v['hip'], (0, 1, 0)); L = np.linalg.norm(v['end'] - v['hip']); R0, r0 = G['col']
    # 골반: 쇠 공과 두 겹 고리
    out['i'].append(sweep(np.stack([F.at(-.01), F.at(.03)]), R0 * .84, n=48)); out['i'].append(loc(sharp(F.can([(.020, R0 * .86), (.024, R0 * .97), (.034, R0), (.052, R0), (.062, R0 * .96), (.066, R0 * .86), (.066, r0 * 1.02)], n=76, cap=False), 32), F, 3)); out['i'].append(loc(sharp(F.can([(.050, r0 * .98), (.076, r0 * 1.02), (.084, r0 * .98), (.088, r0 * .88), (.088, .050)], n=76, cap=False), 32), F, 3))
    fe = [(.070, .040), (.074, .052), (.086, .0605), (.110, .0650), (.145, .0635), (.190, .0565), (.235, .0515), (L - .038, .0520), (L - .024, .0555), (L - .017, .0610), (L - .004, .0615), (L, .0580), (L, .0440), (L - .012, .0400)]; b = out['i' if G['iron'] else 'm']; b.append(loc(sharp(F.can(fe, k=.97, n=76), 38), F, 0))
    # 무릎: 주름진 속과 공, 아래로 벌어진 정강이
    out['d'] += hose([F.at(L - .02), lerp(v['end'], v['knee'], .5), v['knee']], .0370, .0125, .84, 24); S = Limb(v['knee'], v['ank'] - v['knee'], (1, 0, 0)); H = np.linalg.norm(v['ank'] - v['knee']); h = H / .281
    b.append(loc(S.can([(-.0510, .004), (-.0490, .016), (-.0415, .0300), (-.0280, .0415), (-.0100, .0480), (.0080, .0490), (.0240, .0460), (.0340, .0400)], n=64), S, 2))
    sh = [(.010, .040), (.0125, .0525), (.030, .0545), (.060, .0530), (.100, .0515), (.140, .0480), (.190, .0425), (.225, .0420), (.248, .0470), (.260, .0545), (.270, .0580), (.279, .0575), (.2815, .0530), (.2815, .0400), (.270, .0360)]; b.append(loc(sharp(S.can([(d * h, r) for d, r in sh], n=80), 40), S, 1))
    for d, a, l in G['spike']: q = S.X * math.cos(a) + S.Z * math.sin(a); p = S.at(d) + q * .040; b.append(loc(sweep(spline([p - S.D * .012, p + q * l * .55 + S.D * .010, p + q * l + S.D * .030], 9), np.linspace(1, .06, 9) * .0155, n=16, cap=(False, .6)), S, 4))
    # 발: 마디 셋과 발톱 둘
    B = [A(q, float) for q in G['beads']]; T = [A(q, float) for q in G['tips']]; out['d'] += hose([S.at(H - .02), S.at(H + .004), B[0]], .0270, .0110, .84, 22); mid = (T[0] + T[1]) / 2; pts = [v['ank']] + B + [mid]
    for k, r in enumerate((.0345, .0325, .0305)):
        t = norm(pts[k + 2] - pts[k]); f = r / .0345; m = turned([(.004, -.0270), (.0180, -.0260), (.0270, -.0190), (.0325, -.0060), (.0345, .0080), (.0325, .0180), (.0250, .0235), (.0060, .0250)], (0, 0, 0), (0, 0, 1), 48, 42); m.v *= f; q = basis(t); m.xf(q, B[k]); m.attr.update(ld=(m.v - B[k]) @ t, lk=np.full(len(m.v), 5.0)); b.append(m)
    side = norm(np.cross(mid - B[2], (0, 1, 0)))
    for t in T: s = 1 if (t - mid) @ side > 0 else -1; o = B[2] + norm(mid - B[2]) * .010 + side * s * .010; e = lerp(o, t, .45) + side * s * .012 + (0, .034, 0); K = spline([o, lerp(o, e, .55) + (0, .010, 0), e, lerp(e, t, .62) + (0, .010, 0) + side * s * .004, t], 24); out['i'].append(sweep(K, curve1([(0, .0185), (.25, .0205), (.55, .0165), (.85, .0070), (1, .0014)], np.linspace(0, 1, 24)), n=24, cap=(False, .5)))
    return out


# ───────────────────────── 조각 ─────────────────────────
PIV = dict(head=(0, .66, .50), shellL=(.09, 1.02, .10), leg0L=LEG[0]['hip'], leg1L=LEG[1]['hip'], leg2L=LEG[2]['hip'])
NODES = {}
for k_, c_ in PIV.items():
    NODES[k_] = (A(c_, float), np.eye(3))
    if k_[-1] == 'L': NODES[k_[:-1] + 'R'] = (A(c_, float) * A((-1, 1, 1)), np.eye(3))

def parts():
    P = []
    def add(name, m, mat, node='beetle', **o): p = Part(name, join(m) if isinstance(m, list) else m, mat, **o); p.node = node; P.append(p); return p
    m, bd, rv, kn = wing(); add('wband', bd, 'band', 'shellL', mirror=True, lw=.55, dens=1.0); add('wing', m, 'wing', 'shellL', mirror=True, dens=1.12, bdens=.42); add('wingriv', rv, 'riv', 'shellL', mirror=True, lw=.35, dens=.8); add('knob', kn, 'knob', 'shellL', mirror=True, lw=.6, dens=.9)
    m, bd, rv = pronotum(); add('pband', bd, 'band', lw=.55, dens=.85); add('pro', m, 'pro', dens=.95, bdens=.10); add('proriv', rv, 'riv', lw=.35, dens=.7)
    m, rv, hm = head(); add('hhem', hm, 'band', 'head', lw=.55, dens=.8); add('hplate', m, 'hd', 'head', dens=1.0, bdens=.2); add('hdriv', rv, 'riv', 'head', mirror=True, lw=.35, dens=.8)
    ring, sock, eye = eyes(); add('eyering', ring, 'trim', 'head', mirror=True, lw=.7); add('sock', sock, 'dark', 'head', mirror=True, dens=.4, lw=.4); add('eye', eye, 'eye', 'head', mirror=True, dens=1.9, lw=.7)
    m, rv = hornring(); add('hring', m, 'copper', 'head'); add('hringriv', rv, 'riv', 'head', lw=.35, dens=.8); add('hsteel', steel(), 'steel', 'head', dens=1.05)
    a, b = jaw(); add('jaw', a, 'jaw', 'head', dens=.8); add('mand', b, 'iron', 'head', mirror=True, lw=.8, dens=.8)
    add('body', body(), 'body', dens=.62); add('collar', collar(), 'dark', dens=.50, lw=.5); add('bellow', bellows(), 'dark', dens=.55, lw=.5); add('nwall', neckwall(), 'dark', dens=.3, lw=.3); add('cable', cables(), 'dark', mirror=True, dens=.4, lw=.4)
    m, r = sideplate(); add('splate', [m] + r, 'iron', mirror=True, dens=.7, lw=.7); add('swheel', spurwheel(), 'rust', mirror=True, dens=.8, lw=.7)
    a, g, w, h = under(); add('rib', a, 'inn', dens=.4, lw=.5); add('ugear', g, 'ugear', dens=.6, lw=.4); add('cwing', w, 'cwing', mirror=True, dens=.7, lw=.6, bdens=.2); add('chinge', h, 'inn', mirror=True, dens=.4, lw=.5)
    add('scut', scutellum(), 'trim', dens=.8, bdens=.1); add('loop', loops(), 'trim', mirror=True, dens=.8, lw=.7)
    for i in range(3):
        o = leg(i); n = 'leg%dL' % i
        if o['m']: add('lg%db' % i, o['m'], 'leg', n, mirror=True, dens=.92, lw=.85)
        add('lg%di' % i, o['i'], 'legi', n, mirror=True, dens=.92 if LEG[i]['iron'] else .75, lw=.85); add('lg%dd' % i, o['d'], 'dark', n, mirror=True, dens=.4, lw=.4)
    return P
COLORS = dict(band='#dcb468', wing='#c79a4e', riv='#d9a878', knob='#c79a4e', pro='#c79a4e', hd='#c79a4e', trim='#d2a75c', dark='#3a322e', eye='#3f9b57', copper='#bf7052', steel='#c9ccce', jaw='#5a5653', iron='#5a5653', body='#4c4946', rust='#8a5a3c', inn='#4a4744', ugear='#8d6a3c', cwing='#b56a4a', leg='#c79a4e', legi='#5a5653')


# ───────────────────────── 칠 ─────────────────────────
CLS.update(bbrass=lambda h, s, v: (h > 25.5) & (h < 56) & (s > .24) & (v > .26), bcopper=lambda h, s, v: ((h < 25.5) | (h > 345)) & (s > .24) & (v > .30), biron=lambda h, s, v: (s < .24) & (v > .11) & (v < .62), bsteel=lambda h, s, v: (s < .16) & (v > .28))
def clean(a, lo, grow=2):
    """먹선을 지운 그림: 어두운 선을 둘레의 색으로 메운다. 선은 겉면 위에 따로 또렷하게 긋는다"""
    k = dil(lum(a) < lo, grow); w = (~k).astype(F4); r = a.copy(); left = k.copy()
    for q in (2, 4, 8, 16):
        W = blur(w, q); B = np.stack([blur(a[..., i] * w, q) for i in range(3)], -1) / np.maximum(W, 1e-4)[..., None]; m = left & (W > .14); r[m] = B[m]; left &= ~m
    return r
class Tilt(Sheet):
    """기울여 본 도면 한 장면. lo보다 어두운 선은 지우고, 위는 밝고 아래는 어둡게 칠한 큰 명암을 반쯤 덜어 낸다 (빛은 게임이 준다)"""
    px = Cam.px
    def __init__(s, img, cam, box_, lo, flip=False, even=.45):
        x0, y0, x1, y1 = box_; a = img[y0:y1, x0:x1]; a = np.ascontiguousarray(a[:, ::-1] if flip else a); c = Cam(x1 - cam.cx if flip else cam.cx - x0, cam.by - y0, math.degrees(cam.yaw) * (-1 if flip else 1), math.degrees(cam.pit))
        s.cx, s.by, s.u, s.yaw, s.rt, s.dir, s.up = c.cx, c.by, c.u, c.yaw, c.rt, c.dir, c.up; a = clean(a, lo); h, q, v = hsv(a); m = (CLS['bbrass'](h, q, v) | CLS['bcopper'](h, q, v)).astype(F4)
        if even: L = lum(a); W = blur(m, 34); g = blur(L * m, 34) / np.maximum(W, 1e-3); a = np.where((W > .05)[..., None], a * ((.585 / np.maximum(g, .2)) ** even)[..., None], a).astype(F4)
        if even:        # 놋쇠의 밝은 자리가 허옇거나 풀빛으로 뜨지 않게 빛깔을 모은다
            h, q, v = hsv(a); m = CLS['bbrass'](h, q, v); g = np.where(h > 40.5, 40.5 + (h - 40.5) * .3, h); C = v * np.maximum(q, .50); a = np.where(m[..., None], np.stack([v, v - C + C * g / 60, v - C], -1), a)
        s.a = clamp(a).astype(F4); s.h, s.w = a.shape[:2]; s.h_, s.s_, s.v_ = hsv(s.a); s.m, s.off = {}, {}
def sheets():
    img = load(RD)[::-1][..., :3].astype(F4); o = {}
    for k, b in (('L', (640, 440, 1335, 1100)), ('F', (30, 440, 670, 1100)), ('B', (1345, 440, 1985, 1100))): o[k] = Tilt(img, CAM[k], b, .345); o['i' + k] = Tilt(img, CAM[k], b, .125, even=0)
    b = (640, 440, 1335, 1100); o['R'] = Tilt(img, CAM['L'], b, .345, True); o['iR'] = Tilt(img, CAM['L'], b, .125, True, 0); return o

BRASS = [hexc(h) for h in ('#7f5930', '#a5783e', '#c4974e', '#d8b05e', '#ecca84')]; COPPER = [hexc(h) for h in ('#8d583a', '#a86c4b', '#be7d59', '#d0916b', '#e4b38c')]; IRON = [hexc(h) for h in ('#2f2c2b', '#454140', '#5b5754', '#76726e', '#989590')]
STEEL = [hexc(h) for h in ('#73777b', '#989ca0', '#bcc0c2', '#d8dbdc', '#f1f2f2')]; RUST = [hexc(h) for h in ('#4a2f22', '#6b4430', '#8a5a3e', '#a4704d', '#be8b62')]; INNER = [hexc(h) for h in ('#2c2622', '#3d342d', '#50443a', '#66574a', '#7f6e5c')]
def toothed(R, n=10, a0=.05):
    """새긴 톱니의 둘레 (평면)"""
    q = []
    for i in range(n):
        for d, r in ((-.27, .80), (-.20, .99), (.20, .99), (.27, .80)): t = (i + d) / n * TAU + a0; q.append((math.cos(t) * r * R, math.sin(t) * r * R))
    return A(q)

class Beetle(Painter):
    PAL = dict(Painter.PAL, brass='#c4974e', copper='#be7d59', iron='#5b5754', steel='#bcc0c2'); FILL = .5
    def run(s):
        for i, p in enumerate(s.at.parts):
            if not s.begin(i): continue
            s.so = min(.62 / (s.at.scale * p.dens), .0024); s.Q = s.P.copy(); s.Q[:, 0] = np.abs(s.Q[:, 0]); getattr(s, 'm_' + p.mat)()       # so: 먹선 가장자리의 번짐 (텍셀 반 칸 남짓), Q: 왼쪽으로 접은 자리
        s.aux[~s.at.ok, 2] = 0      # 조각 사이의 빈자리는 발광 1로 차 있다. 그대로 두면 눈을 밝힐 때 멀리서(밉맵) 이음매로 빛이 샌다
        for p in s.at.parts:        # 두 짝이 한 조각(몸통·머리)에 함께 드는 것은 다 칠한 뒤 한 덩어리로 잇는다. 묶는 쪽(rig.merge)은 조각마다 한쪽만 고를 수 있어 그대로 두면 왼쪽 눈과 고리가 빠진다
            if p.mirror and p.node[-1] != 'L': m, k = p.mesh, p.mesh.uv; m.uv = p.uvp; j = join([m, m.mirror()]); m.uv = k; p.mesh, p.uvp, p.mirror = j, j.uv, False
    # ── 붓 ──
    def blot(s, T, f=6.5, seed=0, up=.10, th=(.345, .455, .580, .690), q=None, k=1.0):
        """수채로 얼룩진 쇠붙이: 잡음을 다섯 색으로 끊는다"""
        P = s.P if q is None else q; w = n3(P, 21, seed + 81) - .5; n = fbm(P * A((1, 1.25, 1), F4) + w[:, None] * .035, f, seed + 80, 3) + up * (s.N[:, 1] * .5) + (n3(P, 70, seed + 82) - .5) * .03
        c = np.repeat(T[0][None], len(P), 0)
        for t, e in zip(T[1:], th): c = mixc(c, t, smooth(e - .010, e + .010, n))
        return lerp(T[2][None], c, k).astype(F4)
    def take(s, c, cls, base, views, k=.9, keep=.72, gate=None, lo=.34, hi=.74, eps=.014, cut=5, fill=None):
        """도면을 옮긴다. 놋쇠에 섞여 든 잿빛 바탕은 버린다. fill 0: 둘레로 번지지 않는다"""
        f = s.FILL; s.FILL = f if fill is None else fill; q = s.art(c, cls, base, views, lo, hi, k, 7, cut, gate, eps, keep=keep)[0]; s.FILL = f; return mixc(q, c, smooth(.42, .33, hsv(q)[1])) if cls == 'bbrass' else q
    def ink(s, c, d, w, k=.92, col=INK): g = smooth(w + s.so, w - s.so, d); return mixc(c, col, g * k)
    def strokes(s, c, L, k=.9):
        """겉면 위의 획들. (점들, 반너비, 끝을 뺄지)"""
        for q, w, tp in L: d, u = near(s.Q, q, w * 3); v = w * (np.sqrt(clamp(np.sin(u * math.pi))) * .8 + .2 if tp else 1.0) * (.82 + .36 * n3(s.Q, 70, 7)); c = s.ink(c, d, v, k)
        return c
    def rings(s, c, R, r=.0125, w=.0050):
        """못 둘레의 먹선. 작은 못은 대가리의 색까지 칠해 둔다 (면을 줄여 못이 각지거나 사라져도 둥글게 보인다)"""
        for q in R:
            d = np.linalg.norm(s.Q - A(q, F4), axis=1); c = mixc(c, INK, smooth(r + w + s.so, r + w - s.so, d) * .93)
            if r < .02: k = smooth(r + s.so, r - s.so, d); c = mixc(c, hexc('#d9a272'), k); s.AO = np.maximum(s.AO, k)
        return c
    def finish(s, c, b, scr=.5, met=1.0, hat=.6, ink=.8, wear=.7, occ=None):
        """눌린 틈과 긁힘, 닳은 모서리 (Painter.metal의 마무리와 같다)"""
        c = mixc(c, b * A((.42, .34, .28), F4), clamp((smooth(.78, .30, s.AO) + smooth(-20, -110, s.cv) * .8) * .75)); q = s.P @ A([[.7, .5, .1], [-.5, .8, .2], [.1, -.2, .95]], F4).T
        g = smooth(.82, .87, n3(q * A((14, 170, 60), F4), 1.0, 51)) * smooth(.50, .66, n3(s.P, 17, 52)) * scr; c = c * (1 - g * .35)[:, None]
        g = smooth(.84, .88, n3(q[:, [1, 0, 2]] * A((16, 190, 60), F4), 1.0, 53)) * smooth(.52, .68, n3(s.P, 15, 54)) * scr; c = c * (1 + g * .35)[:, None]
        c = s.wear(c, wear, .0030, (1.28, 1.28, 1.26)); c = mixc(c, INK, smooth(.26, .10, s.AO) * ink); s.end(c, met, occ=occ, hat=hat)
    def patch(s, c, w, loop, seed=5, hole=False):
        """덧댄 구리판: w 자리, loop 둘레, hole 다른 것이 덮은 자리"""
        d, _ = near(s.Q, loop, .03, True); d = np.where(hole, 9.0, d); q = s.blot(COPPER, 8, seed, .12); q = s.take(q, 'bcopper', COPPER[2], 'L', .85, .8, cut=3); q = q * (1 + .22 * smooth(.012, .006, d) * smooth(.003, .006, d))[:, None]; return s.ink(mixc(c, q, w), d, .0042)
    def covered(s, r=.030):
        """닫힌 딱지날개가 덮는 자리. 열면 드러나므로 구운 그늘을 믿지 않는다"""
        q = SKYW.inv(s.Q.astype(float)); p = MARK['wing']['poly']; d = seg_dist(q, p) * np.where(inside(q, p), 1, -1); d = np.where(s.Q[:, 0] < .03, np.where((s.Q[:, 1] > .60) & (s.Q[:, 2] < .0), 1.0, d), d); return smooth(-.004, r, d).astype(F4)
    def within(s, px, cam='L'):
        """옆모습의 다각형 안에 드는 자리"""
        c = CAM[cam]; x, y = c.px(s.Q.astype(float)); return (inside(np.stack([x, y], 1), px) & ((s.N * np.where(s.P[:, :1] < 0, A((-1, 1, 1)), WHITE) @ c.dir) > .02)).astype(F4)
    def engrave(s, c, G, dim=None):
        """새긴 톱니들: 둘레와 가운데 고리 둘"""
        for c0, b, R in G:
            ix = np.nonzero(np.linalg.norm(s.Q - A(c0, F4), axis=1) < R * 1.25)[0]
            if not len(ix): continue
            q = (s.Q[ix] - c0) @ b; e = toothed(R); d = seg_dist(q[:, :2], e); r = np.hypot(q[:, 0], q[:, 1]); m = np.zeros(len(c), F4); m[ix] = inside(q[:, :2], e); a = np.arctan2(q[:, 1], q[:, 0]); g = np.full(len(c), 9.0)
            g[ix] = np.minimum(d, np.minimum(np.abs(r - R * .415) + .02 * ((a > -1.1) & (a < -.5)), np.abs(r - R * .20) + .02 * ((a > 1.9) & (a < 2.5)))); hi = np.full(len(c), 9.0); hi[ix] = np.abs(d - .0058) + .02 * (m[ix] < .5); c = c * (1 - .07 * m)[:, None]; c = c * (1 + .16 * smooth(.0022, .0008, hi))[:, None]; c = s.ink(c, g, .0031)
        return c
    # ── 놋쇠 ──
    def m_wing(s):
        M = MARK['wing']; b = BRASS[2]; bk = smooth(.3, .7, s.bk); s.AO = lerp(s.AO, .85, bk); c = s.blot(BRASS, 6.0, 1, .30); c = s.take(c, 'bbrass', b, 'LB', .92, .78)
        g2 = M['gear'][1]; q = (s.Q - A(g2[0], F4)) @ g2[1]; hole = inside(q[:, :2], toothed(g2[2])) & (np.abs(q[:, 2]) < .06); w = s.within(S_PATCH) * ~hole; c = s.patch(c, w, M['patch'], hole=hole); c = s.engrave(c, M['gear'])
        c = s.strokes(c, M['line']); c = s.rings(c, M['riv']); c = s.rings(c, MARK['knob'], .0365, .0034); c = s.ink(c, np.abs(s.ed - .0352), .0026)
        # 안쪽: 어두운 바탕에 결을 따라 선 갈빗대
        P = s.Q; i = s.blot(INNER, 7, 9, 0); x = np.abs((((P[:, 2] + .35 * P[:, 0]) * 9.0) % 1) - .5); i = mixc(i, INNER[0], line(x, .07, .03) * .8); i = mixc(i, INNER[4], line(x - .13, .035, .02) * .5); c = mixc(c, i, bk); s.finish(c, mixc(np.repeat(b[None], len(c), 0), INNER[2], bk), .55, met=1.0 - .4 * bk)
    def m_pro(s):
        M = MARK['pro']; b = BRASS[2]; c = s.blot(BRASS, 6.5, 2, .24); x, y, z = s.Q.T; c = s.take(c, 'bbrass', b, 'LRB', .92, .78); c = s.take(c, 'bbrass', b, 'F', .85, .78, gate=smooth(.15, .20, x), fill=0)
        c = mixc(c, BRASS[2], .8 * smooth(.32, .18, x) * smooth(.80, .90, y) * smooth(1.07, .99, y) * smooth(.40, .48, z) * smooth(.57, .42, lum(c)))      # 뿔 앞 이마의 짙은 얼룩은 옅게
        # 짧은 뿔의 오목한 앞면: 그늘과 부챗살 홈
        w = np.interp(y, (.95, .985, 1.03, 1.095, 1.146, 1.181, 1.203), (.215, .165, .125, .081, .053, .035, .020)); u = x / w; f = smooth(.05, .40, s.N[:, 2]) * smooth(.955, .995, y) * smooth(1.200, 1.165, y) * smooth(.40, .43, z) * smooth(1.10, .80, u); c = c * lerp(1.0, A((.84, .74, .64), F4), (f * .75)[:, None])
        for k, y0, y1 in ((0, .990, 1.125), (.20, .972, 1.165), (.39, .985, 1.130), (.57, .966, 1.170), (.75, .985, 1.145), (.92, 1.000, 1.175)): t = (y - y0) / (y1 - y0); c = s.ink(c, np.where((t > 0) & (t < 1) & (f > .05), np.abs(u - k) * w, 9.0), .0026 * np.sqrt(np.maximum(np.sin(clamp(t) * math.pi), 0)), .85)
        q = SKYP.inv(s.Q.astype(float)); L = smax(seg_dist(q, M['patch']) * np.where(inside(q, M['patch']), -1, 1), .0405 - s.ed, .010).astype(F4)
        q = s.blot(COPPER, 8, 5, .10, (.27, .41, .57, .68)); q = q * (1 + .20 * smooth(-.014, -.008, L) * smooth(-.004, -.007, L))[:, None]; c = mixc(c, q, smooth(.001, -.001, L)); c = s.ink(c, np.abs(L), .0042)
        c = s.strokes(c, M['line']); c = s.rings(c, M['riv']); c = s.rings(c, MARK['loop'], .0345, .0034); c = s.ink(c, np.abs(s.ed - .0352), .0026); c = mixc(c, INNER[1], smooth(.3, .7, s.bk)); s.finish(c, b, .55)
    def m_hd(s):
        M = MARK['hd']; b = BRASS[2]; Q = s.Q; y = Q[:, 1]; hz = smooth(.80, .98, y) * smooth(.80, .86, Q[:, 2])      # 뿔: 결을 따라 길게 흐른다
        c = s.blot(BRASS, 7.0, 3, .10); an = np.arctan2(Q[:, 0], Q[:, 2] - np.interp(y, *A([(k[0], k[1]) for k in HORN]).T)); st = np.stack([an * 1.05, y * 1.15 + .3 * n3(Q, 5, 91), an * 0 + 3], 1); c = mixc(c, s.blot(BRASS, 3.1, 4, 0, (.33, .45, .58, .69), st.astype(F4)), hz)
        I = s.within(np.vstack([H_U, (738, 859), (680, 861), (680, 738)])); H = np.maximum(I, smooth(.82, .88, y) * smooth(.79, .82, Q[:, 2])); c = s.take(c, 'bbrass', b, 'LRF', .9, .78, gate=1 - H); c = s.take(c, 'bbrass', b, 'LR', .85, .78, gate=H, fill=0)
        # 뿔 밑동: U자 선 안쪽은 구리빛으로 물들고, 앞에는 세로 홈이 파였다
        x = Q[:, 0]; U = M['u']; du, _ = near(Q, U, .12); w = np.interp(y, (.62, .70, .755, .812, .885, .985, 1.083), (.080, .0996, .112, .107, .0874, .0735, .070)); u = x / w; fr = smooth(.30, .60, s.N[:, 2]) * I
        q = s.blot(COPPER, 9, 6, .1, (.33, .45, .60, .72)); q = s.take(q, 'bcopper', COPPER[2], 'LR', .7, .8, cut=2); g = fr * smooth(1.0, .74, y); c = mixc(c, BRASS[2], g * .6); c = c * lerp(1.0, A((.88, .77, .66), F4), (g * .85)[:, None]); c = mixc(c, q, I * smooth(.078, .030, du + (n3(Q, 24, 17) - .5) * .02) * smooth(1.0, .90, y) * .92)
        for k, y0, y1 in ((0, .655, .945), (.125, .662, .850), (.25, .660, .925), (.36, .668, .835), (.46, .674, .885)): t = (y - y0) / (y1 - y0); c = s.ink(c, np.where((t > 0) & (t < 1) & (s.N[:, 2] > .12), np.abs(u - k - .02 * np.sin(y * 23 + k * 40)) * w, 9.0), .0029 * np.minimum(np.sqrt(np.maximum(np.sin(clamp(t) * math.pi), 0)), 1.15 * (1 - clamp(t))), .9)
        az = np.degrees(np.arctan2(x, Q[:, 2] - .58)); c = s.ink(c, np.where((az > 2.2) & (az < 25) & (y < .65), np.abs(y - low(Q) - .034), 9.0), .0022 * smooth(26, 20, az) + .0004)
        o = np.where(s.P[:, :1] < 0, A((-1, 1, 1)), WHITE) * s.P - EC; t = o @ AXE; o = o - t[:, None] * AXE; r = np.linalg.norm(o, axis=1); a = np.arctan2(o[:, 1], o @ basis(AXE)[:, 0]); c = s.ink(c, np.where((np.abs(t) < .06) & (n2(a * 1.3 + 9, a * 0, 98) > .36), np.abs(r - .1245 - .004 * np.sin(a)), 9.0), .0021, .85)
        c = s.strokes(c, M['line']); c = s.ink(c, du, .0036); c = s.rings(c, M['riv'], .0115); c = s.rings(c, M['riv2'], .0070, .0042);
        at_ = np.arctan2(s.P[:, 0], s.P[:, 2] - np.interp(y, *A([(k[0], k[1]) for k in HORN]).T)); u = at_ * 2.3 + .12 * np.sin(y * 9); k = np.abs(((u + .25) % 1) - .5) / 2.3 * .068; on_ = n2(np.floor(u + .25) * 13.7, y * 4.2, 97); c = s.ink(c, k + .004 * smooth(.60, .52, on_), .0022 * smooth(.52, .70, on_) * hz * smooth(1.54, 1.42, y) + 1e-5 - s.so * .5, .75); c = mixc(c, INNER[1], smooth(.4, .8, s.bk)); s.finish(c, b, .5)
    def m_band(s):
        b = BRASS[3]; c = s.blot(BRASS, 5.5, 11, .15, (.24, .36, .49, .67)); x = s.a('gu'); c = mixc(c, BRASS[4] * 1.04, line(x + .0035, .0028, .002) * smooth(.42, .55, n3(s.Q, 11, 12)) * .75); s.finish(c, b, .25, wear=.5)
    def m_trim(s): c = s.blot(BRASS, 9, 13, .15, (.32, .42, .54, .68)); s.finish(c, BRASS[2], .3)
    def m_knob(s): c = s.blot(BRASS, 11, 14, .25, (.32, .42, .56, .68)); s.finish(c, BRASS[2], .2)
    def m_riv(s): c = s.tone(hexc('#d9a272'), .05, 60, 15); c = mixc(c, hexc('#f3d0a8'), smooth(.72, .92, s.cv * 0 + n3(s.Q, 90, 16)) * .6); c = mixc(c, INK, smooth(.30, .14, s.AO) * .7); s.end(c, 1.0, hat=.2)
    def m_copper(s):
        c = s.blot(COPPER, 9, 21, .1); fr = smooth(1.05, 1.09, s.P[:, 2]); c = c * (1 - .20 * fr * smooth(.002, -.002, s.P[:, 0]))[:, None]; c = s.ink(c, np.where(fr > .5, np.abs(s.P[:, 0]), 9.0), .0016, .8); c = s.rings(c, MARK['ring']['riv'], .0115); s.finish(c, COPPER[2], .5)
    # ── 강철·쇠 ──
    def m_steel(s):
        P = s.P; y = P[:, 1]; zc = np.interp(y, [1.42, 1.523, 1.62, 1.717, 1.813, 1.915], [1.078, 1.0545, 1.039, 1.009, .952, .8615]); hz = np.interp(y, [1.42, 1.523, 1.62, 1.717, 1.813, 1.915], [.060, .0715, .061, .045, .0265, .0012]); an = np.arctan2(P[:, 0] / np.maximum(hz, .004) * 1.2, (P[:, 2] - zc) / np.maximum(hz, .004)); q = np.stack([an * 1.25, y * .75, an * 0 + 7], 1).astype(F4)
        c = s.blot(STEEL, 1.55, 31, 0, (.30, .42, .55, .66), q); u = an * 1.6 + .15 * y; k = np.abs((u % 1) - .5) / 1.6 * hz; on_ = n2(np.floor(u) * 9.1, y * 4.5, 33); c = s.ink(c, k + .004 * smooth(.58, .50, on_), .0022 * smooth(.50, .68, on_) * smooth(1.88, 1.76, y) - s.so * .5, .8); s.finish(c, STEEL[2], .5, wear=.4)
    def m_iron(s, views=('iL', 'iF', 'iB'), seed=41, scr=.7):
        if s.p.name == 'splate': s.AO = lerp(s.AO, np.maximum(s.AO, .80), s.covered())
        c = s.blot(IRON, 8, seed, .16); c = s.take(c, 'biron', IRON[2], views, .8, .85, cut=3); s.finish(c, IRON[2], scr, met=.8)
    def m_jaw(s):
        c = s.blot(IRON, 8, 42, .12); c = s.take(c, 'biron', IRON[2], ('iL', 'iR', 'iF'), .8, .85, cut=3); Q = s.Q; f = smooth(.80, .85, Q[:, 2]) * smooth(.60, .56, Q[:, 1]); c = s.ink(c, np.where(f > .5, np.abs(Q[:, 0] - .0), 9.0), .0022); c = s.ink(c, np.where((f > .5) & (Q[:, 1] > .435), np.abs(Q[:, 0] - .079), 9.0), .0018, .8); s.finish(c, IRON[2], .8, met=.8)
    def m_body(s):
        P = s.Q; z, y = P[:, 2], P[:, 1]; hid = s.covered(); s.AO = lerp(s.AO, np.maximum(s.AO, .80), hid); c = s.blot(IRON, 7, 43, .05, k=.6); br = [hexc(h) for h in ('#2f2624', '#463834', '#5b4a44', '#735f57', '#8d776d')]; c = mixc(c, s.blot(br, 7, 43, .05, k=.6), smooth(-.30, -.42, z)); c = s.take(c, 'biron', IRON[2], ('iL', 'iR'), .6, .85, gate=1 - hid, cut=3)
        e = np.min([np.abs(z - q) for q in SEG[1:-1]], 0); c = s.ink(c, e, .0030, .9); k = np.abs(((y * 1.0 + P[:, 0] * .6 + n3(P, 9, 44) * .2) * 14 % 1) - .5); c = mixc(c, INK, line(k, .05, .03) * smooth(.62, .70, n3(P * A((9, 9, 30), F4), 1, 45)) * .5); s.finish(c * .92, IRON[2], .7, met=.75)
    def m_dark(s): c = s.blot([hexc(h) for h in ('#1d1816', '#2c2421', '#3c322d', '#4e423b', '#63554b')], 14, 46, .1); c = mixc(c, INK, smooth(-10, -70, s.cv) * .55); s.finish(c, hexc('#3c322d'), .3, met=.35, hat=.4)
    def m_rust(s): c = s.blot(RUST, 16, 47, .1); s.finish(c, RUST[2], .8, met=.7)
    def m_inn(s): s.AO = np.maximum(s.AO, .8); c = s.blot(IRON, 9, 48, .1); s.finish(c, IRON[2], .5, met=.8)
    def m_ugear(s): s.AO = np.maximum(s.AO, .72); c = s.blot([a * .80 for a in BRASS], 12, 49, .1); s.finish(c, BRASS[1], .6)
    def m_cwing(s):
        """접은 구리 날개: 접힌 금과 잎맥"""
        s.AO = np.maximum(s.AO, .85); c = s.blot(COPPER, 8, 50, .1); u, v = s.a('gu'), s.a('gv'); c = mixc(c, COPPER[0], smooth(-25, -90, s.cv) * .8); k = np.abs(((v * 9 + u * 3) % 1) - .5); c = mixc(c, COPPER[0], line(k, .035, .02) * .7); s.finish(c, COPPER[2], .5, wear=.5)
    # ── 다리 ──
    def m_leg(s, T=BRASS, cls='bbrass', views='LFB', met=1.0, seed=61):
        d, a, k = s.a('ld'), s.a('la'), np.round(s.a('lk')); c = s.blot(T, 9, seed, .10); c = s.take(c, cls, T[2], views, .85, .8, cut=3, eps=.010); sh, fe = (k == 1), (k == 0); w = lambda x: np.abs((x + math.pi) % TAU - math.pi)
        # 정강이의 V자 깃과 발목 테, 넓적다리의 이음선
        g = np.where(sh, np.minimum(np.abs(d - (.066 - .034 * np.minimum(w(a - .85), 1.15))), np.abs(d - .248)), 9.0); c = s.ink(c, g, .0023); g = np.where(fe, np.minimum(np.abs(d - .108 - .006 * np.cos(a)), np.abs(w(a) - 2.05 - .35 * np.sin(d * 16)) * .055 + .02 * ((d < .13) | (d > .26))), 9.0); c = s.ink(c, g, .0021, .85)
        # 축을 따라 그은 짧은 획
        for i, (a0, d0, d1) in enumerate(((.35, .115, .175), (.52, .130, .170), (2.3, .10, .19), (-1.1, .12, .20), (-1.3, .15, .21), (1.45, .17, .225), (-2.4, .11, .17))): q = np.where((sh | fe) & (d > d0) & (d < d1), w(a - a0 - (d - d0) * 1.1) * .05, 9.0); c = s.ink(c, q, .0019 * np.sqrt(np.maximum(np.sin(clamp((d - d0) / (d1 - d0)) * math.pi), 0)), .85)
        s.finish(c, T[2], .5, met=met)
    def m_legi(s): s.m_leg(IRON, 'biron', ('iL', 'iF', 'iB'), .8, 62)
    # ── 유리 눈 ──
    def m_eye(s):
        u, v, w = -s.a('eu'), s.a('ev'), s.a('ew')       # u: 앞쪽이 +
        c = np.repeat(hexc('#46a45f')[None], len(u), 0); t = fbm(np.stack([u, v, w], 1), 2.6, 71, 2) - .5; c = mixc(c, hexc('#2b7a45'), smooth(.66, .60, np.hypot(u + .06, v + .10) + t * .25) * .85); c = mixc(c, hexc('#3f9a58'), smooth(.34, .30, np.hypot(u + .17, v + .10) + t * .12)); c = mixc(c, hexc('#2f8049'), line(np.hypot(u + .17, v + .10) - .32, .018, .012) * .8)
        a = np.arctan2(v, u); q = np.hypot(u, v); c = mixc(c, hexc('#8fd89a'), smooth(.075, .055, np.abs(q - .74 + t * .1)) * smooth(-3.0, -2.75, a) * smooth(-.9, -1.2, a) * .9); c = mixc(c, hexc('#1f5f36'), smooth(.80, 1.0, q) * .75)
        for a0, da, r0, dr, h in ((-2.45, .20, .705, .062, '#d3f4da'), (-1.92, .13, .720, .045, '#b5e8c0')): c = mixc(c, hexc(h), smooth(1.12, .92, np.hypot((a - a0) / da, (q - r0) / dr)))
        c = mixc(c, INK, smooth(.968, .992, q) * .92); h = np.hypot((u - .30) * .86 + (v - .40) * .5, ((v - .40) * .86 - (u - .30) * .5) * 1.45)
        c = mixc(c, hexc('#a8e0b6'), smooth(.36, .33, h)); c = mixc(c, hexc('#f0fbf3'), smooth(.31, .28, h)); g = lerp(.42, .62, smooth(.9, .2, q)); g = np.maximum(g, smooth(.31, .28, h) * .9); k = smooth(-.02, .06, w); c = mixc(INK[None], c, k); s.end(c, 0.0, occ=np.ones(len(u), F4), hat=0.0, glow=g * smooth(1.02, .92, q) * k)
