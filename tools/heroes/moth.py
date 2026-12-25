"""프리즘 나방: 상아빛 에나멜 머리와 놋쇠 몸, 시곗바늘 더듬이. 몸은 목에서 꼬리까지 한 축으로 뒤로 기운다. 날개는 게임이 그린다 (creatures.ts의 Moth).
도면 ref/moth_turn.png에서 잰 자리를 그대로 쓴다. 옆모습의 가로는 뒤쪽이 +라서 s = -z로 적는다"""
import os
from kit import *
from machine import *
from atlas import Part
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref').replace('\\', '/') + '/'
HEIGHT, PI, I3, UP = 1.0, math.pi, np.eye(3), A((0, 1.0, 0))
XA = A((1.0, 0, 0))
BODY = Limb((0, .32, -.05), (0, -math.cos(math.radians(27)), -math.sin(math.radians(27))))      # 허리에서 꼬리로 내려가는 축. at(d, 가로, 앞)
NECK, NAX = A((0, .598, .02)), norm(A((0, .848, .53)))
EYE, EN, ET = A((.103, .687, .099)), norm(A((.743, 0, .669))), norm(A((.669, 0, -.743)))      # 눈테의 가운데, 보는 쪽, 그 오른쪽
OVAL = 1.10      # 눈테는 도면의 앞모습과 옆모습 모두에서 넓어 보이게 가로로 조금 늘인다
def skull(p):
    """머리: 둥근 투구에서 눈이 앉을 두 자리를 깎고 주둥이를 조금 돋운다"""
    e = 2.2; f = ((np.abs(p[:, 0]) / .150) ** e + (np.hypot(p[:, 1] - .672, p[:, 2] - .065) / .1405) ** e) ** (1 / e); f = (f - 1) * .142
    for s in (1, -1): q = p - EYE * A((s, 1, 1)); f = smax(f, q @ (EN * A((s, 1, 1))) - .0063 - .45 * np.maximum(np.hypot(q @ (ET * A((s, 1, 1))) / OVAL, q[:, 1]) - .0700, 0), .018)
    return f - .0125 * smooth(1.25, .45, np.hypot(p[:, 0] / .064, (p[:, 1] - .592) / .054)) * smooth(.09, .14, p[:, 2])
def seat(o, i):
    """바깥 점 o에서 안쪽 점 i로 가다가 머리 겉면에 닿는 자리"""
    o, i = A(o, float), A(i, float); lo, hi = 0.0, 1.0
    for _ in range(40): c = (lo + hi) / 2; lo, hi = (lo, c) if skull((o + (i - o) * c)[None])[0] < 0 else (c, hi)
    return o + (i - o) * hi
BALL = A((.089, .841, .081)); SOCK = seat(BALL, (.052, .758, .102)); SN = norm(grad(skull, SOCK[None])[0])      # 더듬이의 구슬과 뿌리
SH = [A((.146, .478, -.0175)), A((.132, .387, -.033)), A((.137, .200, -.0785))]; HX = norm(A((.950, .200, .240)))      # 다리의 뿌리, 엉덩이 원판이 보는 쪽
GEM, GN = A((0, .2815, .052)), norm(A((0, -.306, .952)))
HUB = [A((.0855, .489, -.1285)), A((.0855, .408, -.1400))]; HN = [norm(A((.645, .03, -.764))), norm(A((.64, -.06, -.77)))]
flipx = lambda p: A(p) * A((-1.0, 1, 1))
NODES = {'moth': (A((0, 0, 0.)), I3), 'head': (A((0, .612, .03)), I3), 'antL': (SOCK, I3), 'antR': (flipx(SOCK), I3)}
for _i in range(3): NODES['leg%dL' % _i] = (SH[_i], I3); NODES['leg%dR' % _i] = (flipx(SH[_i]), I3)

# ───────────────────────── 겉면 ─────────────────────────
# 배: (자리, 반너비, 앞, 뒤)
EGG = [(.000, .098, .112, .100), (.020, .1115, .127, .116), (.035, .1205, .135, .129), (.060, .131, .1415, .141), (.090, .138, .1415, .150), (.130, .141, .135, .157), (.170, .139, .128, .159), (.210, .1325, .1255, .158), (.255, .121, .122, .152), (.300, .1065, .112, .1405), (.340, .0900, .099, .1235), (.380, .0700, .080, .1005), (.410, .0525, .064, .0755), (.440, .0355, .044, .0465), (.460, .0205, .027, .0210), (.474, .0040, .009, .0020)]
def egg(a, d, o=0.0):
    """축을 도는 각 a(왼쪽 0, 앞 π/2, 뒤 -π/2)와 자리 d의 배 겉면"""
    a, d = np.broadcast_arrays(A(a, float), A(d, float)); k = curve1(EGG, d); q = np.sin(a); f = np.where(q > 0, k[..., 1], k[..., 2]) * q
    P = BODY.at(d, k[..., 0] * np.cos(a), f)
    if np.any(o): n = norm(BODY.X * (np.cos(a) / k[..., 0])[..., None] + BODY.Z * (q / np.where(q > 0, k[..., 1], k[..., 2]))[..., None]); P = P + n * np.expand_dims(np.broadcast_to(A(o, float), a.shape), -1)
    return P
# 가슴: 비스듬한 고리들. (t, 앞 s, 앞 y, 뒤 s, 뒤 y, 반너비)
THX = [(0, -.080, .275, .170, .392, .120), (.14, -.106, .335, .1725, .412, .134), (.32, -.1235, .400, .1685, .460, .1375), (.50, -.130, .450, .158, .505, .1290), (.66, -.120, .492, .135, .548, .1165), (.82, -.102, .527, .103, .592, .098), (1, -.084, .549, .066, .628, .078)]
def chest(a, t):
    a, t = np.broadcast_arrays(A(a, float), A(t, float)); k = curve1(THX, t); F, B = np.stack([-k[..., 0], k[..., 1]], -1), np.stack([-k[..., 2], k[..., 3]], -1); m, u = (F + B) / 2, (F - B) / 2; q = np.sin(a)
    return np.stack([k[..., 4] * np.cos(a), m[..., 1] + u[..., 1] * q, m[..., 0] + u[..., 0] * q], -1)
RIM = [(-90, .392), (-45, .377), (0, .334), (20, .313), (38, .311), (50, .320), (60, .334), (73, .352), (90, .361)]
def chest_grid(n=132, m=36):
    """아래 테두리는 앞에서 보석 둘레로 둥글게 파인다"""
    a = np.arange(n) / n * TAU - PI / 2; b = np.degrees(np.where(a > PI / 2, PI - a, a)); y = curve1(RIM, b); lo, hi = np.zeros(n), np.full(n, .5)
    for _ in range(40): c = (lo + hi) / 2; up = chest(a, c)[:, 1] < y; lo, hi = np.where(up, c, lo), np.where(up, hi, c)
    return np.stack([chest(a, lo + (1 - lo) * k) for k in np.linspace(0, 1, m)])
SKC = A((0, .665, .060)); SKR = [(-.09, .682), (-.068, .666), (-.035, .650), (-.004, .630), (.020, .601), (.060, .579), (.120, .566), (.165, .556), (.22, .548)]
def skull_grid(n=144, m=64):
    ph = np.arange(n) / n * TAU
    def surf(th):
        d = np.stack([np.sin(th) * np.sin(ph), np.cos(th) * np.ones(n), np.sin(th) * np.cos(ph)], 1); lo, hi = np.zeros(n), np.full(n, .4)
        for _ in range(34): c = (lo + hi) / 2; i = skull(SKC + d * c[:, None]) < 0; lo, hi = np.where(i, c, lo), np.where(i, hi, c)
        return SKC + d * lo[:, None]
    lo, hi = np.full(n, .3), np.full(n, 2.9)
    for _ in range(30): c = (lo + hi) / 2; p = surf(c); i = p[:, 1] > curve1(SKR, p[:, 2]); lo, hi = np.where(i, c, lo), np.where(i, hi, c)
    return np.stack([surf(lo * k) for k in np.r_[.006, np.linspace(.03, 1, m - 1)]])
def cast(P, yaw, u, y):
    """도면(yaw에서 본 그림)의 자리 → 격자 겉면의 점과 법선. 옆모습의 u는 s"""
    r, d = A((math.cos(yaw), 0, -math.sin(yaw))), A((math.sin(yaw), 0, math.cos(yaw))); N = grid_normals(P, True); N *= np.sign((N * (P - P.reshape(-1, 3).mean(0))).sum()); q = P.reshape(-1, 3); n = N.reshape(-1, 3)
    e = np.hypot(q @ r - u, q[:, 1] - y) + (n @ d < .05) * 9; i = e.argmin(); p, k = q[i], n[i]; g = r * (u - p @ r) + UP * (y - p[1]); return p + g - d * ((g @ k) / max(k @ d, .15)), k
SIDE = PI / 2
def chestat(z, y):
    """옆에서 본 자리(z, y)에 놓이는 왼쪽 가슴 겉면의 점과 법선"""
    z, y = np.broadcast_arrays(A(z, float), A(y, float)); a, t = np.zeros(z.shape), np.full(z.shape, .45)
    for _ in range(16): P = chest(a, t); da, dt = (chest(a + 1e-4, t) - P) / 1e-4, (chest(a, t + 1e-4) - P) / 1e-4; ey, ez = y - P[..., 1], z - P[..., 2]; D = da[..., 1] * dt[..., 2] - da[..., 2] * dt[..., 1]; a = np.clip(a + (ey * dt[..., 2] - ez * dt[..., 1]) / D, -1.45, 1.45); t = np.clip(t + (da[..., 1] * ez - da[..., 2] * ey) / D, .01, .98)
    n = norm(np.cross(da, dt)); return chest(a, t), n * np.sign(n[..., :1])
def eggat(z, y):
    """옆에서 본 자리(z, y)에 놓이는 왼쪽 배 겉면의 점과 법선"""
    z, y = np.broadcast_arrays(A(z, float), A(y, float)); q = np.stack([z * 0, y, z], -1) - BODY.O; d, f = q @ BODY.D, q @ BODY.Z; k = curve1(EGG, d); a = np.arcsin(np.clip(f / np.where(f > 0, k[..., 1], k[..., 2]), -.99, .99)); P = egg(a, d); return P, norm(egg(a, d, .01) - P)
def hugged(at, c, rows, n=64, tube=True, wave=None):
    """겉면에 붙는 둥근 테. at: 겉면 함수, c: 옆에서 본 가운데 (z, y), rows: [(반지름, 겉면에서 뜬 높이)], wave: 둘레를 따라 물결치는 (수, 깊이)"""
    t = np.arange(n) / n * TAU; w = 0 if wave is None else wave[1] * np.sign(np.sin(t * wave[0] + .01)); out = []
    for r, h in rows: P, N = at(c[0] + np.cos(t) * r, c[1] + np.sin(t) * r); out.append(P + N * (h + w * (h > 0))[..., None] if wave is not None else P + N * h)
    if tube: return orient(grid(np.stack(out), closed_u=True, closed_v=True))
    P, N = at(c[0], c[1]); g = grid(np.stack(out), closed_u=True); f = fan(out[-1], P + N * rows[-1][1]); g.attr['rb'] = np.tile((w if wave else t * 0) > 0, len(rows)).astype(float); f.attr['rb'] = np.zeros(len(f.v)); m = weld(join([g, f])); return m.flip() if (m.normals() @ N).sum() < 0 else m

def husk(ms, keep):
    """밖에서 보이지 않는 안쪽 면을 덜어 낸다: 가장자리에서 keep까지만 남긴다 (멀리서 쓰는 성긴 면에서 안감이 겉으로 비치지 않게)"""
    for m in ms:
        if 'back' not in m.attr: continue
        k = ~((m.attr['back'][m.f] > .5).all(1) & (m.attr['ed'][m.f] > keep).all(1)); m.f = m.f[k]; m.uv = m.uv[k]; u, i = np.unique(m.f, return_inverse=True); m.f = i.reshape(-1, 4); m.v = m.v[u]; m.n = None if m.n is None else m.n[u]; m.attr = {a: x[u] for a, x in m.attr.items()}
    return ms

# ───────────────────────── 조각 ─────────────────────────
def head():
    P = skull_grid(); N = -grid_normals(P, True); N *= np.sign((N[8:] * (P[8:] - SKC)).sum()); K = len(P); th = .010; rim = P[-1]; t = norm(P[-1] - P[-3]); n = N[-1]
    rows = list(P) + [rim - n * th * (1 - math.cos(x)) / 2 + t * th * .5 * math.sin(x) for x in (PI * .25, PI * .5, PI * .75, PI)]; back = [0] * (K + 2) + [1, 1]
    for i in range(3, 20, 2): rows.append(P[-i] - N[-i] * th); back.append(1)
    g = grid(np.stack(rows), closed_u=True); g.attr['back'] = np.repeat(A(back, float), P.shape[1]); q = rows[-1]; f = fan(q, q.mean(0) + (0, .02, 0)); f.attr['back'] = np.ones(len(f.v)); c = fan(P[0], P[0].mean(0) + (0, .0002, 0), flip=True); c.attr['back'] = np.zeros(len(c.v)); shell_ = weld(join([g, f, c]))
    # 투구 판을 잇는 못
    R = [cast(P, 0, s * x, y) for x, y in ((.0355, .7735), (.0195, .7505), (.040, .730), (.037, .657)) for s in (1, -1)]; R += [cast(P, s * SIDE, s * u, y) for u, y in ((-.043, .800), (-.008, .7915), (.0035, .744), (.0295, .740), (-.0255, .7285), (-.0135, .671), (-.0145, .644), (-.077, .583)) for s in (1, -1)]
    R += [cast(P, PI, s * x, y) for x, y in ((.065, .7865), (.070, .754), (.0705, .7175), (.063, .681)) for s in (1, -1)]
    r = [stud(p - n * .0008, n, .0036, .0024, 12) for p, n in R]
    # 눈테와 엄니
    ring = [oval(turned([(.050, -.030), (.0680, -.028), (.0705, -.020), (.0712, .0000), (.0706, .0100), (.0680, .0168), (.0643, .0196), (.0605, .0188), (.0584, .0154), (.0578, .0060), (.0560, .0000), (.050, -.002)], EYE, EN, 60))]; o = ring[0].v - EYE; ring[0].attr.update(gu=o @ ET / OVAL, gv=o[:, 1], gh=o @ EN)
    r2 = [stud(EYE + (ET * math.cos(a) * OVAL + UP * math.sin(a)) * .0644 + EN * .0190, EN, .0036, .0024, 12) for a in np.radians((83, 30, -15, -51))]
    B = seat((.0700, .5620, .230), (.0700, .6000, .110)); tusk = spline([(0, .008, -.010, .0140), (.0014, -.0060, .0006, .0158), (.0006, -.0225, .0085, .0153), (-.0055, -.0385, .0185, .0121), (-.0140, -.0510, .0285, .0069), (-.0235, -.0605, .0370, .0012)], 30); horn = [sweep(tusk[:, :3] + B, tusk[:, 3], n=18, cap=(True, .6))]; e = tusk[-1, :3] - tusk[0, :3]; horn[0].attr['hv'] = clamp((horn[0].v - B - tusk[0, :3]) @ e / (e @ e))
    ax = norm(A((.14, -.66, .74))); ring.append(turned([(.0120, -.024), (.0200, -.022), (.0212, -.016), (.0212, .0010), (.0196, .0040), (.0172, .0046), (.0162, .0030), (.0160, -.004), (.0120, -.006)], B, ax, 32))
    ring.append(turned([(.0100, -.012), (.0200, -.009), (.0208, -.0005), (.0198, .0035), (.0165, .0058), (.0130, .0054), (.0112, .0030), (.0100, -.001)], SOCK, SN, 32)); return shell_, r, ring, r2, horn
def oval(m): m.v = m.v + ET * (((m.v - EYE) @ ET) * (OVAL - 1))[:, None]; return m
def lens(s):
    """유리알. 좌우가 같은 쪽에서 빛을 받게 따로 칠한다"""
    R, H = .0585, .0305; q = (R * R + H * H) / (2 * H); a = np.linspace(0, math.asin(R / q), 12); m = oval(turned([(math.sin(x) * q, .0085 - (q - H) + math.cos(x) * q) for x in a[::-1]], EYE, EN, 44))
    if s < 0: m = m.mirror()
    e = EYE * A((s, 1, 1)); t = ET * A((1, 1, s)); m.attr['lu'] = (m.v - e) @ t / (R * OVAL); m.attr['lv'] = (m.v - e)[:, 1] / R; return m
def antenna():
    """시곗바늘 더듬이. 정면에서 본 자리를 x + z가 고른 평면에 세운다 (앞에서도 옆에서도 같은 모양으로 보인다)"""
    fn = lambda a, b: np.stack([A(a, float), A(b, float), BALL[2] - (A(a, float) - BALL[0])], -1); nz = norm(A((1.0, 0, 1.0)))
    out = [(.2585, 1.0890), (.2475, 1.0640), (.2345, 1.0385), (.2275, 1.0240), (.2238, 1.0130), (.2165, 1.0135), (.2100, 1.0000), (.2062, .9870), (.2046, .9740), (.2042, .9612), (.1930, .9612), (.1820, .9570), (.1720, .9510), (.1660, .9440), (.1590, .9355), (.1525, .9260), (.1480, .9170), (.1462, .9060), (.1410, .8985), (.1335, .8915), (.1260, .8825), (.1190, .8715), (.1168, .8600), (.1115, .8535), (.1030, .8525), (.0955, .8570), (.0905, .8630), (.0912, .8725), (.1030, .8768), (.1130, .8860), (.1203, .8965), (.1236, .9060), (.1268, .9155), (.1355, .9235), (.1440, .9335), (.1497, .9430), (.1535, .9520), (.1580, .9590), (.1602, .9690), (.1605, .9800), (.1588, .9912), (.1730, .9965), (.1850, 1.0027), (.1955, 1.0112), (.2046, 1.0238), (.2022, 1.0310), (.2115, 1.0338), (.2230, 1.0448), (.2400, 1.0665)]
    H = [outline([(.2032, 1.0070), (.1920, .9955), (.1820, .9890), (.1712, .9838), (.1700, .9700), (.1668, .9550), (.1760, .9612), (.1860, .9665), (.1952, .9680), (.1952, .9800), (.1985, .9950)], .004), outline([(.1395, .9180), (.1300, .9130), (.1272, .8990), (.1370, .9040)], .003), A([(.1052 + math.cos(t) * .0050, .8652 + math.sin(t) * .0050) for t in np.arange(12) / 12 * TAU])]
    P = outline(out, .005); B = [panel(fn, P, th=.0052, h=.006, r=.0040, back=False, holes=H, keep=True), panel(fn, P, th=.0052, h=.006, r=.0040, back=False, holes=H, keep=True, flip=True)]
    def curl(q, r0, r1, n=30): q = spline(q, n); B.append(sweep(fn(q[:, 0], q[:, 1]), np.linspace(r0, r1, n), np.linspace(.0050, .0042, n), n=10, up=nz, cap=(True, True)))
    curl([(.1590, .9500), (.1565, .9620), (.1500, .9705), (.1400, .9745), (.1290, .9720), (.1205, .9640), (.1175, .9530), (.1200, .9440), (.1280, .9405), (.1355, .9440), (.1360, .9510), (.1310, .9530)], .0050, .0030); curl([(.1235, .9650), (.1190, .9690), (.1165, .9690)], .0032, .0028, 6)
    curl([(.1640, .9470), (.1750, .9495), (.1870, .9480), (.1965, .9410), (.2003, .9300), (.1965, .9175), (.1860, .9095), (.1750, .9095), (.1675, .9170), (.1680, .9265), (.1745, .9300), (.1775, .9250)], .0050, .0030)
    curl([(.1290, .9130), (.1245, .9205), (.1190, .9225), (.1150, .9180)], .0036, .0022, 10); curl([(.1420, .9010), (.1490, .9030), (.1525, .8980), (.1510, .8930)], .0038, .0022, 10)
    # 구슬과 자루
    B.append(turned([(math.sin(x) * .0178, -math.cos(x) * .0178) for x in np.linspace(.02, PI - .02, 18)], BALL, nz, 28)); d = norm(BALL - SOCK)
    for k in (1, -1): B.append(turned([(.0100, .0140), (.0100, .0176), (.0088, .0188), (.0050, .0192), (0, .0194)], BALL, nz * k, 24))
    B.append(turned([(.0088, -.004), (.0088, .030), (.0116, .0305), (.0122, .0330), (.0122, .0385), (.0112, .0410), (.0080, .0418), (.0076, .050)], SOCK, d, 24)); return B
def screw(c, n, r, h, a):
    """일자 홈이 파인 나사머리. a: 도면의 옆모습에서 홈이 누운 각"""
    t = np.linspace(math.asin(.0026 / r), PI - math.asin(.0026 / r), 17); D = np.c_[np.cos(t) * r, np.sin(t) * r]; B = basis(n, UP); return [slab(D @ np.array([[math.cos(q), math.sin(q)], [-math.sin(q), math.cos(q)]]), h, .0020, 3).xf(B, A(c, float)) for q in (a, a + PI)]
def tube(a, b, prof, n=20, k=1.0, cap=(.3, .3)):
    """곧은 팔다리 마디. prof: [(비율, 반지름)]"""
    a, b = A(a, float), A(b, float); t, r = A(prof, float).T; return sweep(a + (b - a) * t[:, None], r * k, n=n, cap=cap, up=(1, 0, 0))
def claw(P, n=12): q = spline(P, 14); return sweep(q[:, :3], q[:, 3], n=n, cap=(True, .5))
drum = lambda c, prof, ax=XA, n=36: turned(prof, c, ax, n)
def pinned(ms, z, y, r=.0040, h=.0028):
    """조각들의 바깥 겉면에서 옆모습의 자리(z, y)에 못을 박는다"""
    v, n = np.vstack([m.v for m in ms]), np.vstack([m.normals() for m in ms]); e = np.hypot(v[:, 2] - z, v[:, 1] - y) + (n[:, 0] < .2) * 9; i = np.where(e < max(e.min() + .001, .005), v[:, 0] - e * 2, -9).argmax(); k = n[i]
    return stud(A((v[i, 0] - (k[1] * (y - v[i, 1]) + k[2] * (z - v[i, 2])) / k[0], y, z)) - k * .0006, k, r, h, 12)
def legs():
    """왼쪽 다리 셋. 도면의 자세 그대로"""
    L = [[], [], []]; R = [[], [], []]; D = [[], [], []]
    q = L[0]; S = SH[0]; q.append(drum(S, [(0, -.004), (.0400, -.004), (.0460, -.001), (.0476, .004), (.0480, .0140), (.0470, .0240), (.0436, .0315), (.0385, .0358), (.0378, .0372), (.0340, .0380), (.0324, .0372), (.0316, .0345), (0, .0345)], n=48)); q += screw(S + (.0345, 0, 0), XA, .0272, .0092, -.92); D[0].append(drum(S, [(.0310, .0350), (.0310, .0354), (0, .0354)], n=32))
    for s, y in ((-.0135, .4775), (.0415, .4470)): R[0].append(stud((S[0] + .0368, y, -s), XA, .0030, .0020, 10))
    q.append(tube((.171, .455, -.001), (.1900, .3690, .0445), [(0, .0205), (.05, .0232), (.14, .0236), (.17, .0222), (.5, .0212), (.82, .0232), (.95, .0246), (1, .0236)])); R[0].append(pinned(q[-1:], .0154, .3994, .0042))
    q.append(drum((.2000, .3570, .0505), [(0, -.026), (.0130, -.0255), (.0165, -.022), (.0168, .0070), (.0150, .0105), (.0105, .0112), (.0098, .0098), (.0092, .0135), (.0060, .0150), (0, .0154)]))
    q.append(tube((.1900, .3615, .0600), (.1175, .4185, .1610), [(0, .0190), (.06, .0232), (.2, .0238), (.45, .0212), (.75, .0170), (.9, .0166), (.97, .0172), (1, .0160)])); R[0].append(pinned(q[-1:], .0840, .3678))
    q.append(drum((.1100, .4240, .1720), [(0, -.0145), (.0120, -.0140), (.0135, -.0100), (.0172, -.0080), (.0176, -.003), (.0176, .0030), (.0172, .0080), (.0135, .0100), (.0120, .0140), (0, .0145)], norm(A((.86, -.18, .47)))))
    q.append(tube((.0985, .4245, .1790), (.0685, .3350, .2105), [(0, .0140), (.05, .0166), (.15, .0168), (.5, .0146), (.8, .0140), (.93, .0152), (1, .0146)]))
    q.append(tube((.0675, .3340, .2108), (.0608, .2870, .2085), [(0, .0096), (.1, .0100), (.8, .0098), (.95, .0112), (1, .0106)], 16)); q.append(tube((.0608, .2870, .2085), (.0600, .2620, .2045), [(0, .0082), (.1, .0086), (.8, .0088), (.95, .0102), (1, .0096)], 16)); q.append(claw([(.0600, .2660, .2050, .0072), (.0603, .2520, .2020, .0070), (.0615, .2400, .1950, .0046), (.0630, .2290, .1865, .0008)]))
    q = L[1]; S = SH[1]; q.append(drum(S + (.010, 0, 0), [(math.sin(x) * .0262, -math.cos(x) * .0262) for x in np.linspace(.02, PI - .02, 18)]))
    q.append(tube((.1470, .3730, -.0290), (.1745, .3000, -.0135), [(0, .0180), (.05, .0206), (.16, .0208), (.2, .0194), (.55, .0184), (.85, .0186), (.95, .0194), (1, .0186)])); q.append(drum((.1790, .2880, -.0115), [(0, -.018), (.0125, -.0175), (.0162, -.015), (.0166, .0080), (.0150, .0112), (.0108, .0118), (.0100, .0102), (.0094, .0138), (.0060, .0150), (0, .0154)]))
    q.append(tube((.1730, .2830, .0010), (.1185, .2385, .0950), [(0, .0150), (.06, .0184), (.2, .0190), (.45, .0162), (.75, .0128), (.92, .0132), (1, .0124)])); q.append(tube((.1170, .2365, .0975), (.0985, .1930, .1240), [(0, .0092), (.1, .0100), (.5, .0098), (.85, .0110), (.95, .0122), (1, .0116)], 16)); q.append(tube((.0985, .1935, .1240), (.0895, .1660, .1335), [(0, .0080), (.1, .0086), (.8, .0094), (.95, .0106), (1, .0100)], 16))
    q.append(claw([(.0870, .1690, .1335, .0066), (.0820, .1560, .1385, .0072), (.0760, .1420, .1400, .0048), (.0712, .1285, .1385, .0008)])); q.append(claw([(.0920, .1690, .1320, .0066), (.0945, .1540, .1300, .0070), (.0940, .1390, .1255, .0046), (.0905, .1245, .1210, .0008)]))
    q = L[2]; S = SH[2]; b = A((.1780, .1070, .0290)); e = b - S; hk = e @ HX; e = e - HX * hk; ln = np.linalg.norm(e); e = e / ln; f = np.cross(HX, e); T = norm(b - (S + HX * .0175))
    def thigh(p, r1=.0478, r2=.0302):
        """엉덩이 원판에서 무릎까지 한 덩어리로 가늘어지는 허벅지"""
        o = p - S; h, u, v = o @ HX, o @ e, np.abs(o @ f); g = (r1 - r2) / ln; a = math.sqrt(1 - g * g); k = u * a - v * g; d = np.where(k < 0, np.hypot(u, v) - r1, np.where(k > a * ln, np.hypot(u - ln, v) - r2, v * a + u * g - r1))
        t = clamp(u / ln); m = lerp(.0175, hk, smooth(.20, 1.0, t) * .5 + clamp((t - .2) / .8) * .5); w = lerp(.0235, .0285, smooth(.2, .95, t)); rd = lerp(.0165, .0270, smooth(.1, .7, t)); x, y = d + rd, np.abs(h - m) - w + rd; q = np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - rd; return smax(q, (p - b) @ T - .0045, .009)
    q.append(sdf_mesh(thigh, np.minimum(S, b) - .062, np.maximum(S, b) + .062, .0046)); q.append(drum(S, [(.0305, .036), (.0305, .0425), (.0298, .0436), (.0284, .0438), (.0275, .0428), (.0272, .036)], HX, 48)); q += screw(S + HX * .0390, HX, .0252, .0080, .765); D[2].append(drum(S, [(.0276, .0412), (.0276, .0416), (0, .0416)], HX, 32))
    q.append(turned([(.0270, -.0125), (.0305, -.0115), (.0317, -.0080), (.0317, .0015), (.0306, .0050), (.0270, .0058)], b, T, 40)); R[2].append(pinned([q[0], q[-1]], .0105, .1050, .0042))
    q.append(drum((.1780, .0820, .0370), [(0, -.0262), (.0100, -.0260), (.0165, -.0245), (.0176, -.0200), (.0180, -.0180), (.0238, -.0172), (.0250, -.0130), (.0252, 0), (.0250, .0130), (.0238, .0172), (.0180, .0180), (.0176, .0205), (.0165, .0245), (.0112, .0256), (.0104, .0238), (.0096, .0262), (.0060, .0272), (0, .0274)], n=40))
    q.append(tube((.1770, .0620, .0355), (.1315, -.0130, -.0435), [(0, .0200), (.06, .0252), (.16, .0262), (.4, .0214), (.65, .0168), (.9, .0150), (1, .0140)])); R[2].append(pinned(q[-1:], 0, .0515))
    q.append(tube((.1312, -.0235, -.0425), (.1310, -.0985, -.0140), [(0, .0165), (.05, .0182), (.12, .0180), (.4, .0142), (.7, .0152), (.88, .0186), (.96, .0212), (1, .0204)])); q.append(drum((.1190, -.0100, -.0520), [(0, -.012), (.0095, -.011), (.0106, .0010), (.0094, .0040), (.0064, .0046), (.0056, .0034), (.0050, .0056), (0, .0062)], norm(A((-.75, .05, -.62))), 24)); D[2].append(tube((.1315, -.012, -.044), (.1312, -.028, -.040), [(0, .0125), (.5, .0118), (1, .0125)], 16))
    q.append(tube((.1310, -.0970, -.0120), (.1310, -.1290, .0040), [(0, .0110), (.1, .0118), (.5, .0132), (.9, .0164), (1, .0158)], 16)); q.append(tube((.1308, -.1290, .0040), (.1290, -.1530, .0125), [(0, .0102), (.1, .0108), (.5, .0126), (.9, .0154), (1, .0148)], 16))
    q.append(claw([(.1250, -.1500, .0140, .0086), (.1205, -.1640, .0230, .0094), (.1130, -.1770, .0305, .0062), (.1040, -.1885, .0345, .0008)])); q.append(claw([(.1325, -.1510, .0110, .0086), (.1350, -.1660, .0140, .0094), (.1330, -.1820, .0155, .0062), (.1272, -.1965, .0140, .0008)])); return L, R, D
def ruff():
    """목을 두르는 깃 두 겹. 끝의 자리는 도면의 세 면에서 쟀다 (앞 가운데부터 뒤 가운데까지)"""
    U = [(0, .460, .152), (.056, .482, .126), (.098, .505, .078), (.135, .534, .016), (.163, .576, -.030), (.150, .578, -.070), (.112, .580, -.102), (.067, .583, -.130), (0, .565, -.142)]; L = [(0, .424, .140), (.049, .443, .118), (.095, .471, .078), (.139, .512, .014), (.171, .543, -.045), (.143, .540, -.090), (.108, .537, -.122), (.055, .534, -.148), (0, .526, -.156)]; B = []
    WU, WL = [.034, .031, .030, .029, .028, .028, .030, .032, .032], [.037, .033, .031, .030, .029, .029, .031, .033, .035]; v = np.linspace(0, 1, 15); u = np.sin(np.linspace(-1, 1, 11) * PI / 2)
    for T, W, off, br in ((U, WU, .0125, 1.0), (L, WL, .0040, 1.0)):
        for k in range(16):
            i = k if k <= 8 else 16 - k; s = 1 if k <= 8 else -1; ph = i * PI / 8 * s; b = NECK + A((math.sin(ph) * .080, -.050 * math.cos(ph), .080 * math.cos(ph))) + NAX * (off - .004); t = A(T[i], float) * (s, 1, 1); o = norm(A((math.sin(ph) * .9, .30, math.cos(ph) * .9))); t = t + o * (.0028 if i % 2 == 0 else 0) + o * (off * .2)
            m = (b + t) / 2 + o * (lerp(.024, .011, i / 8) + off * .5) + (0, .010, 0); C = b[None] * ((1 - v) ** 2)[:, None] + m[None] * (2 * v * (1 - v))[:, None] + t[None] * (v ** 2)[:, None]; T_ = norm(np.gradient(C, axis=0)); X = norm(np.cross(T_, np.broadcast_to(o, T_.shape))); N = np.cross(X, T_); w = W[i] * np.interp(v, [0, .12, .3, .5, .66, .8, .9, .96, 1], [.62, .78, .96, 1, .90, .66, .39, .19, .004])
            P = C[:, None] + X[:, None] * (u[None, :, None] * w[:, None, None]) - N[:, None] * ((.0095 * u ** 2)[None] * (w / W[i])[:, None])[..., None]; e = .0030 * np.sqrt(1 - u ** 2)[None] * np.sqrt(clamp(w / W[i], 0, 1))[:, None]; e[0] = 0; E = N[:, None] * e[..., None]
            g = grid(P + E); h = grid(P - E); h.flip(); h.uv = h.uv + (g.uv[..., 0].max() * 1.3 + .02, 0); U_, V_ = np.meshgrid(u, v)
            for x in (g, h): x.attr.update(pu=U_.ravel(), pv=V_.ravel(), pk=np.full(U_.size, k + (16 if off < .01 else 0.)), back=np.full(U_.size, float(x is h)))
            B.append(orient(weld(join([g, h]))))
    return B
def trunk():
    """가슴, 배, 허리와 소켓"""
    G, R, D, W, M, K = [], [], [], [], [], []; P = chest_grid(); q, P = plate(P, .0085, c=P.mean(1, keepdims=True), closed_u=True); G += husk(q, .080); rim = P[0] if P[0][:, 1].mean() < P[-1][:, 1].mean() else P[-1]; N = grid_normals(P, True)[0]; M.append(sweep(resample(rim - N * .0030, 150, True), .0062, n=10, closed=True))
    R += [stud(p - n * .0006, n, .0048, .0032, 14) for p, n in [cast(P, 0, s * x, y) for x, y in ((.0145, .3765), (.108, .4600)) for s in (1, -1)] + [cast(P, PI, s * .0155, y) for y in (.515, .4775, .4375, .398) for s in (1, -1)] + [cast(P, s * SIDE, u * s, y) for u, y in ((-.050, .4225), (.083, .518), (.061, .4145), (.0905, .380)) for s in (1, -1)]]
    # 배의 판: 아랫단이 다음 판을 덮는다
    gap = .030
    def scale(d0, d1, a0, a1, top=None, n=46, m=10, fl=.0082):
        a = np.linspace(a0, a1, n); s = np.linspace(0, 1, m)[:, None]; e = np.full(n, d0) if top is None else top(a); d = e + (d1 - e) * s; o = fl * smooth(.15, 1, s) ** 1.2; q, p = plate(egg(a, d, o), .0062 if fl > .001 else .0030, c=BODY.axis(egg(a, d))); G.extend(husk(q, .013)); return a
    front, back = (gap, PI - gap), (PI + gap, TAU - gap); V = [.036, .097, .184, .264, .341, .402, .473]; B = [.032, .163, .262, .346, .409, .473]
    for i in range(6): scale(V[i] - (.014 if i else 0), V[i + 1], *front, fl=.0082 if i < 5 else 0, m=10 if i < 5 else 14)
    notch = lambda a: B[0] + .040 * np.sqrt(np.maximum(1 - ((a - 1.5 * PI) * .118 / .036) ** 2, 0))
    for i in range(5): scale(B[i] - (.014 if i else 0), B[i + 1], *back, top=None if i else notch, n=46 if i else 96, fl=.0082 if i < 4 else 0, m=10 if i < 4 else 14)
    for (a0, a1), top in ((front, lambda a: np.full_like(a, V[0])), (back, notch)): a = np.linspace(a0, a1, 70); G.append(sweep(egg(a, top(a), -.0020), .0058, n=10))
    for d, a in ((.1500, -.245), (.1917, -.19), (.2454, -.19), (.2846, -.20), (.3307, -.20), (.3647, -.22), (.3928, -.22), (.1500, -1.107), (.2550, -.988), (.3395, -1.045), (.2503, .14), (.3308, .15), (.3907, .24)):
        i = np.searchsorted(B if a < 0 else V, d); d0 = (B if a < 0 else V)[i - 1] - .014; d1 = (B if a < 0 else V)[min(i, 5 if a < 0 else 6)]; o = .0082 * float(smooth(.15, 1, clamp((d - d0) / (d1 - d0)))) ** 1.2
        for b in (a, PI - a): p = egg(b, d, o); n = norm(p - egg(b, d, o - .01)); R.append(stud(p - n * .0006, n, .0050, .0034, 14))
    G.append(turned([(.0078, -.0120), (.0076, -.0060), (.0056, .0008), (.0030, .0038), (0, .0048)], BODY.at(.4675, 0, .0025), BODY.D, 18))
    s = np.linspace(.0, .395, 20); a = np.arange(48) / 48 * TAU; o = lambda d: -.0115 - .0070 * smooth(.02, .06, d) - .0055 * smooth(.30, .395, d); D.append(orient(weld(join([grid(egg(a, s[:, None], o(s[:, None])), closed_u=True), fan(egg(a, .0, -.0115), BODY.at(0.), flip=True), fan(egg(a, .395, -.0240), BODY.at(.415, 0, .004))]))))
    # 허리: 어두운 관과 살, 등의 덮개
    W.append(BODY.can([(-.085, .080), (-.070, .092), (-.02, .099), (.030, .102), (.060, .096)], 1.04, n=48)); W += [BODY.tor(d, r, .0052, 1.04) for d, r in ((-.006, .1035), (.0075, .1060), (.0210, .1060))]
    for i in range(26): t = (i + .5) / 26 * TAU; r = .1045; W.append(rod([BODY.at(-.030, math.cos(t) * r * .97, math.sin(t) * r * 1.02), BODY.at(.034, math.cos(t) * r * 1.03, math.sin(t) * r * 1.06)], .0040, 8))
    t = np.linspace(-PI / 2 - .34, -PI / 2 + .34, 16); rs = lambda d: np.interp(d, (-.022, -.010, .012, .034, .052, .070), (.1130, .1165, .1180, .1170, .1130, .1060)); Q = [np.stack([BODY.at(d, np.cos(t) * rs(d), np.sin(t) * rs(d)) for d in ds]) for ds in ((-.022, -.012, -.002, .0095), (.0130, .027, .044, .064))]; K += [m for q in Q for m in plate(q, .010, c=BODY.axis(q))[0]]; R += [stud(BODY.at(d, math.cos(x) * .1165, math.sin(x) * .1165), norm(BODY.at(d, math.cos(x), math.sin(x)) - BODY.at(d)), .0050, .0036, 14) for d in (-.004, .026) for x in (-PI / 2 - .235, -PI / 2 + .235)]
    # 보석을 두르는 톱니
    F = cog(GEM - GN * .012, GN, .0672, .0385, 12, .0110, up=UP, tooth=(.80, 1.0), taper=(.25, .20))
    # 다리 소켓: 겉면에 붙는 놋쇠 테와 어두운 속. 어깨에는 주름진 관이 조금 나온다
    lip = lambda r, w, h: [(r, -.006), (r, h * .62), (r + w * .22, h * .92), (r + w * .5, h), (r + w * .78, h * .92), (r + w, h * .62), (r + w, -.006)]
    g = [hugged(chestat, (SH[0][2], SH[0][1]), lip(.0580, .0090, .0052), 72), hugged(chestat, (SH[1][2], SH[1][1]), lip(.0365, .0070, .0046), 56), hugged(eggat, (SH[2][2], SH[2][1]), lip(.0570, .0080, .0135), 72)]
    d = [hugged(chestat, (SH[1][2], SH[1][1]), [(.0368, .0012), (.0330, .0030), (.0200, .0030)], 120, False, (30, .0008)), hugged(eggat, (SH[2][2], SH[2][1]), [(.0572, .0098), (.0450, .0098)], 56, False)]
    k = 34; t = np.arange(k * 4) / (k * 4) * TAU; w = np.where(np.arange(k * 4) % 4 < 2, 0, -.0024); c = SH[0] * (0, 1, 1); d.append(grid(np.stack([np.stack([np.full(len(t), x), c[1] + np.sin(t) * (r + w * f), c[2] + np.cos(t) * (r + w * f)], 1) for x, r, f in ((.108, .0560, 1), (.1415, .0560, 1), (.1445, .0535, .7), (.1445, .0380, 0))]), closed_u=True)); d[-1].attr['rb'] = np.concatenate([np.where(w < 0, 0., 1.)] * 3 + [np.zeros(len(t))]); d[-1] = d[-1].flip() if (d[-1].normals() * (d[-1].v - c - (.120, 0, 0))).sum() < 0 else d[-1]; D[0].attr['rb'] = np.zeros(len(D[0].v))
    G += g + [m.mirror() for m in g]; D += d + [m.mirror() for m in d]
    # 목
    W.append(turned([(.060, -.040), (.0720, -.036), (.0760, -.010), (.0800, .004), (.0800, .010), (.0750, .014), (.0750, .020), (.0800, .024), (.0800, .032), (.0740, .036), (.0700, .060), (0, .060)], NECK, NAX, 56, 40)); W += [turned([(.0760, -.0065), (.0885, -.0050), (.0905, 0), (.0885, .0050), (.0760, .0065)], NECK + NAX * h, NAX, 56) for h in (.0170,)]
    for t in np.arange(20) / 20 * TAU: c = NECK + XA * math.sin(t) * .0790 + np.cross(XA, NAX) * math.cos(t) * .0790; W.append(rod([c + NAX * .020, c + NAX * .058], .0055, 8))
    return G, R, D, W, M, F, K
def wingroots():
    """날개를 받치는 등의 톱니와 짧은 축"""
    G, H = [], []
    for c, n, R, k, e in ((HUB[0], HN[0], .0385, 12, A((.1500, .5240, -.1620))), (HUB[1], HN[1], .0290, 10, A((.1275, .3790, -.1690)))):
        q = R / .0385; G += cog(c, n, R, R * .30, k, .0090, up=UP, tooth=(.80, 1.0), taper=(.28, .18)); H.append(turned([(R * .56, .0085), (R * .56, .0120), (R * .52, .0135), (R * .44, .0137), (R * .43, .0175), (R * .40, .0190), (R * .34, .0192), (R * .33, .0250), (R * .30, .0270), (0, .0275)], c, n, 32))
        a = c + n * .0200; d = norm(e - a); r = .0100 * (.82 + .18 * q); H.append(turned([(0, -.006), (r * .70, -.005), (r * .92, 0), (r, .006), (r, np.linalg.norm(e - a) - .004), (r * .93, np.linalg.norm(e - a) - .001), (r * .62, np.linalg.norm(e - a)), (r * .56, np.linalg.norm(e - a) - .0016), (r * .46, np.linalg.norm(e - a) + .0010), (0, np.linalg.norm(e - a) + .0020)], a, d, 22))
    return G + H
def gem():
    """길쭉한 여섯 모 보석과 보랏빛 틀"""
    Y = norm(UP - GN * (UP @ GN)); at = lambda q, h: GEM + XA * q[0] + Y * q[1] + GN * h; hexa = lambda x, y0, y1: [(0, y0), (x, y1), (x, -y1), (0, -y0), (-x, -y1), (-x, y1)]
    def loft(rows): g = grid(np.stack([[at(q, h) for q in hexa(*r)] for r, h in rows]), closed_u=True); r = rows[-1]; f = fan([at(q, r[1]) for q in hexa(*r[0])], at((0, 0), r[1])); b = fan([at(q, rows[0][1]) for q in hexa(*rows[0][0])], at((0, 0), rows[0][1]), flip=True); return sharp(orient(join([g, f, b])), 12)
    return loft([((.0255, .0430, .0222), -.004), ((.0285, .0473, .0246), .0030), ((.0124, .0270, .0186), .0160)]), loft([((.0352, .0562, .0297), -.008), ((.0352, .0562, .0297), -.0010), ((.0334, .0538, .0285), .0022), ((.0284, .0474, .0247), .0008)])

def parts():
    h, hr, ring, r2, horn = head(); G, R, D, W, M, F, K = trunk(); L, LR, LD = legs(); g, bz = gem()
    P = [Part('skull', h, 'ivory', dens=1.75), Part('skrivet', join(hr), 'ivorypin', lw=.35, dens=.7), Part('horn', join(horn), 'horn', lw=.8, dens=1.2, mirror=True), Part('goggle', ring[0], 'ring', lw=.8, dens=1.15, mirror=True), Part('collar', join(ring[1:]), 'collar', lw=.8, mirror=True), Part('gogpin', join(r2), 'goldpin', lw=.35, dens=.7, mirror=True), Part('lensL', lens(1), 'lens', lw=0, dens=1.3), Part('lensR', lens(-1), 'lens', lw=0, dens=1.3)]
    for p in P: p.node = 'head'
    a = Part('ant', join(antenna()), 'needle', lw=.75, dens=1.1, mirror=True); a.node = 'antL'; P.append(a)
    P += [Part('trunk', join(G), 'gold', lw=.95), Part('trivet', join(R), 'goldpin', lw=.4, dens=.7), Part('roots', join(wingroots()), 'gold', lw=.7, mirror=True), Part('lip', join(M), 'lip', lw=.7, dens=.8), Part('frame', join(F), 'frame', lw=.6), Part('bezel', bz, 'bezel', lw=.4), Part('gem', g, 'gem', lw=.5, dens=1.6), Part('waist', join(W), 'bronze', lw=.4, dens=.6), Part('spine', join(K), 'spine', lw=.5), Part('core', join(D), 'dark', lw=0, dens=.4), Part('ruff', join(ruff()), 'feather', lw=.8, dens=1.05)]
    for i in range(3):
        q = [Part('leg%d' % i, join(L[i]), 'gold', lw=.8, mirror=True)] + ([Part('legpin%d' % i, join(LR[i]), 'goldpin', lw=.35, dens=.7, mirror=True)] if LR[i] else []) + ([Part('legdark%d' % i, join(LD[i]), 'dark', lw=0, dens=.4, mirror=True)] if LD[i] else [])
        for p in q: p.node = 'leg%dL' % i
        P += q
    return P

CLS.update(gold=lambda h, s, v: (h > 20) & (h < 56) & (s > .15) & (v > .24), goldt=lambda h, s, v: (h > 20) & (h < 56) & (s > .15) & (v > .24), ivory=lambda h, s, v: (h > 16) & (h < 64) & (s < .50) & (v > .40), violet=lambda h, s, v: (h > 245) & (h < 335) & (s > .10) & (v > .35), pinkish=lambda h, s, v: ((h < 32) | (h > 330)) & (s > .12) & (s < .55) & (v > .22))
class View(Sheet):
    """앞에 놓인 다른 부품은 그 둘레의 먹선까지 빼고 그림을 옮긴다. mine: 지금 칠하는 덩어리의 조각 번호들 (다른 조각 가까이는 옮기지 않는다)"""
    near = None
    def see(s, V, T, own, step=2):
        super().see(V, T, own, step); s.zd = np.where(s.vid == -1, s.zb[s.vid != -1].min(), s.zb)
        for a in (0, 1): s.zd = np.maximum.reduce([np.roll(s.zd, k, a) for k in range(-3, 4)])
    def mine(s, ids, r=4, f=3): s.near = None if ids is None else 1 - clamp(blur(dil((s.vid != -1) & ~np.isin(s.vid, ids), r + f), f) * 1.02)
    def mask(s, cls, close=6, cut=4):
        m = super().mask(cls, close, cut); k = cls, close, cut, 1
        if cls != 'goldt': return m
        if k not in s.m: s.m[k] = (m * smooth(.45, 1, blur(m, 7))).astype(F4)
        return s.m[k]
    def visible(s, P, eps=.006):
        x, y = s.px(P); x, y = x / s.step, y / s.step; b = super().visible(P, eps) * smooth(.0155, .0110, sample(s.zd, x, y) - P @ s.dir)
        return b if s.near is None else b * sample(s.near, x, y)
def sheets():
    f = RD + 'moth_turn.png'; k = 1204, 1004.3; V = dict(F=View(f, 385, *k, 0, box_=(90, 665)), L=View(f, 985, *k, 90, box_=(715, 1330)), B=View(f, 1669, *k, 180, box_=(1385, 1950)), R=View(f, 985, *k, -90, flip=True, box_=(715, 1330)))
    # 두 면에 겹쳐 그려진 이음매와 못은 한 면에서만 옮긴다
    dot = lambda x, y, r=.0085: [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.arange(12) / 12 * TAU]; both = lambda Q: Q + [[(-x, y) for x, y in q] for q in Q]
    V['F'].cover('ivory', *both([[(.098, .50), (.30, .50), (.30, .645), (.110, .640), (.098, .60)], [(.036, .604), (.052, .615), (.078, .615), (.094, .59), (.094, .52), (.036, .52)], [(.047, .800), (.0575, .7760), (.066, .772), (.088, .772), (.10, .84), (.05, .84)]])); V['F'].cover('gold', *both([dot(.185, .3755)]))
    side = [[(-.30, .50), (-.112, .50), (-.112, .60), (-.128, .64), (-.128, .86), (-.30, .86)], [(-.13, .86), (-.13, .772), (-.07, .772), (-.066, .7925), (-.05, .797), (0, .788), (.03, .761), (.048, .723), (.055, .686), (.058, .650), (.12, .650), (.12, .86)]]; ring = [dot(-.091, .752), dot(-.0725, .743), dot(-.0475, .718), dot(-.043, .670), dot(-.0645, .6395), dot(-.061, .456)]
    for k, m in (('L', 1), ('R', -1)): V[k].cover('ivory', *[[(m * x, y) for x, y in q] for q in side]); V[k].cover('gold', *[[(m * x, y) for x, y in q] for q in ring])
    # 몸통에는 등의 톱니와 크랭크를 옮기지 않는다
    bar = lambda a, b, r: [(a[0] + n[0] * r * i + e[0] * j, a[1] + n[1] * r * i + e[1] * j) for d in [np.subtract(b, a)] for n in [A((-d[1], d[0])) / np.hypot(*d)] for e in [d] for i, j in ((-1, 0), (-1, 1), (1, 1), (1, 0))]
    for k, m in (('L', 1), ('R', -1)): V[k].cover('goldt', *[[(m * x, y) for x, y in q] for q in ring[-1:] + [dot(.1324, .480, .047), dot(.129, .406, .030)]]); V[k].cover('gold', *[[(m * x, y) for x, y in q] for q in [dot(.1324, .480, .047), dot(.129, .406, .030)]])
    V['F'].cover('goldt', *both([dot(.115, .082), dot(.0905, .0155), dot(.067, -.034)])); V['B'].cover('goldt', *both([dot(.133, .22), dot(.127, .127), dot(.105, .045), dot(.083, .4925, .046), dot(.0837, .406, .034), bar((.085, .490), (.160, .5290), .019), bar((.0837, .406), (.134, .372), .018)]))
    V['B'].cover('ivory', *both([dot(.089, .668), [(.115, .50), (.30, .50), (.30, .86), (.115, .86)]])); V['B'].cover('gold', *both([dot(.133, .22), dot(.127, .127), dot(.105, .045)])); return V
class Moth(Painter):
    FILL, BLOT = 1, .14
    PAL = {**Painter.PAL, 'gold': '#ba955b', 'ivory': '#e8d9b8', 'violet': '#b06ae0', 'pinkish': '#9a7462', 'needle': '#ab8453'}; KEEP = {**Painter.KEEP, 'gold': .85, 'ivory': .85, 'violet': 1.0, 'pinkish': .85}; PAL0 = {**Painter.PAL0, 'gold': hexc('#b8935a'), 'ivory': hexc('#e7d8b5'), 'violet': hexc('#b06ae0'), 'pinkish': hexc('#a98677')}
    BODY, SHELL = ('trunk', 'trivet', 'lip', 'frame', 'bezel', 'gem', 'waist', 'spine', 'core'), ('skull', 'skrivet'); lit = 0
    def run(s):
        for i, p in enumerate(s.at.parts):
            g = next((g for g in (s.BODY, s.SHELL) if p.name in g), None); ids = None if g is None else [k for k, q in enumerate(s.at.parts) if q.name in g]
            for v in s.sheets.values(): v.mine(ids, 6 if g is s.BODY else 1)
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def tone(s, base, k=.07, f=16.0, seed=0):
        """금속은 그림이 닿지 않는 면에도 명암을 붓으로 나눠 둔다: 위와 앞뒤가 밝고 아래가 어둡다"""
        c = super().tone(base, k, f, seed)
        if not s.lit: return c
        n = s.N; e = n[:, 1] * .62 + np.abs(n[:, 2]) * .42 + np.abs(n[:, 0]) * .12 + (fbm(s.P, 24, 71, 3) - .5) * .55; return c * (1 + s.lit * (.10 * smooth(.50, .54, e) + .11 * smooth(.74, .78, e) - .13 * smooth(.10, .05, e) - .11 * smooth(-.22, -.27, e)))[:, None]
    def metal(s, *a, lit=1.0, **k): s.lit = lit; super().metal(*a, **k); s.lit = 0
    def spread(s, c, q, w, base, h=.018):
        """금속은 둘레에서 밝기만 조금 이어받고 색조는 바탕을 따른다. 밝기는 물감 얼룩처럼 몇 단으로 끊는다"""
        g = super().spread(c, q, w, base, h)
        if not s.lit: return g
        k = lum(g) / np.maximum(lum(c), 1e-4); g = lerp(c, g / np.maximum(k, 1e-4)[:, None], .35); x = np.clip((k - .86) / .075 + (fbm(s.P, 70, 91, 2) - .5) * .9, 0, 4); k = .86 + .075 * (np.floor(x) + smooth(.40, .60, x % 1)); g = g * k[:, None]; return g * np.minimum(1, 1.20 * float(lum(base)) / np.maximum(lum(g), 1e-4))[:, None]
    def over(s, c, k): y, x = s.at.iy[s.t], s.at.ix[s.t]; s.rgb[y, x] = mixc(s.rgb[y, x], hexc(c) if isinstance(c, str) else c, k)
    def m_ring(s):
        """눈테: 볼록한 앞면에 끊긴 밝은 띠, 안쪽 벽과 바깥 옆면은 어둡다"""
        u, v, h = s.a('gu'), s.a('gv'), s.a('gh'); r, a = np.hypot(u, v), np.arctan2(v, u); f = fbm(s.P, 46, 7, 3); s.metal((), col='#a98553', scr=.8, patina=.6, lit=1.3); n = fbm(np.stack([np.cos(a) * 1.6, np.sin(a) * 1.6, r * 30], 1).astype(F4), 1.3, 17, 2)
        s.over('#7a5b39', smooth(.0672, .0684, r + (f - .5) * .002) * .6); s.over('#e6cf9c', smooth(.0610, .0616, r) * smooth(.0662, .0652, r + (f - .5) * .004) * smooth(.50, .54, n + .16 * np.sin(a)) * .75); s.over('#7a5833', smooth(-.30, -.42, np.sin(a) + (f - .5) * .5) * .30)
        s.over('#4b3522', smooth(.0608, .0600, r) * .85); s.over('#20160f', smooth(.0592, .0582, r)); s.over('#2b1e15', line(r - .0607, .0005) * .7); s.over('#6d4e2f', smooth(.0110, .0085, h) * smooth(.066, .068, r) * .6); s.over('#2b1e15', line(h - .0105, .0006) * smooth(.066, .068, r) * smooth(.40, .46, f) * .6)
    def m_collar(s): s.metal((), col='#a07d4d', scr=.6, patina=.8, lit=2.0)
    def m_spine(s): s.metal((), col='#98734a', scr=.5, patina=.7); s.over('#d2b07a', smooth(.0165, .0140, np.abs(s.P[:, 0]) + (fbm(s.P, 60, 7, 2) - .5) * .016) * smooth(-.2, -.5, s.N[:, 2]) * .6)
    def m_gold(s):
        s.metal('FLB' if s.p.mirror else 'FLBR', base='gold', cls='goldt' if s.p.name == 'trunk' else 'gold', k=.95, scr=.25, patina=.8, close=5, cut=2)
        if s.p.name == 'trunk': y, z = s.P[:, 1], s.N[:, 2]; s.over('#1c130d', line(s.P[:, 0], .0012) * np.maximum(smooth(.35, .5, z) * smooth(.347, .349, y), smooth(-.35, -.5, z) * smooth(.393, .395, y)) * .9)
    def m_needle(s): s.metal('FLB', base='needle', cls='gold', k=.95, scr=.4, patina=.4, close=2, cut=1); s.over('#50371f', smooth(.66, .34, np.abs(s.N[:, 0] + s.N[:, 2]) * .7071) * smooth(.8725, .8800, s.P[:, 1]) * .65)
    def m_horn(s):
        """엄니: 뿌리는 놋쇠빛, 끝으로 갈수록 상아빛. 바깥쪽에 밝은 결, 가운데를 도는 가는 금"""
        v = s.a('hv'); f = fbm(s.P, 30, 7, 3); c = mixc(np.broadcast_to(hexc('#a37b49'), (len(v), 3)).astype(F4), hexc('#bd975d'), smooth(.10, .55, v + (f - .5) * .25)); e = s.N[:, 0] * .45 + s.N[:, 1] * .35 + s.N[:, 2] * .8
        c = mixc(c, hexc('#e6cd98'), smooth(.74, .80, e + (f - .5) * .3) * smooth(.10, .2, v) * smooth(.95, .8, v) * .75); c = mixc(c, hexc('#765432'), smooth(.02, -.10, e + (f - .5) * .2) * .75); q = v + .10 * np.cos(np.arctan2(s.N[:, 0], s.N[:, 2])); c = mixc(c, hexc('#2b1e15'), line(q - .52, .010) * .75); c = mixc(c, hexc('#3a2a1c'), smooth(.62, .25, s.AO) * .7); s.end(c, .45, hat=.5)
    def pin(s, col, met):
        """못대가리: 위에서 빛을 받고 아래와 둘레는 어둡다"""
        b = hexc(col); c = s.tone(b, .05, 40) * (.86 + .24 * smooth(-.5, .7, s.N[:, 1] + .35 * s.N[:, 2]))[:, None]; c = mixc(c, b * A((.42, .33, .26), F4), smooth(.62, .25, s.AO) * .8); s.end(c, met, hat=.3)
    def m_goldpin(s): s.pin('#c4a26a', .9)
    def m_ivorypin(s): s.pin('#e0cfaa', .2)
    def m_lip(s):
        s.metal((), col='#9a7848', scr=.4, patina=.8); y, x = s.at.iy[s.t], s.at.ix[s.t]; s.rgb[y, x] = mixc(s.rgb[y, x], hexc('#94707a') * (.72 + .4 * s.AO)[:, None], smooth(.045, .085, s.P[:, 2]) * .9)
    def enamel(s, tone, met):
        b = hexc(s.PAL['ivory']); c = s.tone(b, .045, 14); f = fbm(s.P, 13, 61, 3); c = c * (1 + .07 * (smooth(.47, .50, f) + smooth(.58, .61, f) - .9))[:, None]; c, w = s.art(c, 'ivory', b, 'FLBR', close=4, cut=2, k=.97)
        c = mixc(c, b * A((.60, .48, .36), F4), clamp(smooth(.74, .30, s.AO) * tone)); c = s.wear(c, .5, .0026, (1.10, 1.09, 1.06)); c = mixc(c, INK, smooth(.24, .09, s.AO) * .75); c = mixc(c, hexc('#2c211a') * (.7 + .5 * fbm(s.P, 40, 5, 2))[:, None], smooth(.3, .7, s.bk) * (s.p.name == 'skull')); s.end(c, met * (s.bk < .5), hat=.7)
    def m_ivory(s): s.enamel(.55, .18)
    def m_feather(s):
        """깃: 뿌리 쪽은 위 깃의 그늘, 가운데 맥과 잔맥은 먹선. 깃마다 조금씩 다르다"""
        u, v, k = s.a('pu'), s.a('pv'), np.round(s.a('pk')); h = lambda a: np.abs(np.sin(k * 12.9898 + a * 78.233) * 43758.5453) % 1; b = hexc('#e9d9b8'); c = s.tone(b, .035, 14); w = (n3(s.P, 60, 4) - .5) * .12 + (h(6) - .5) * .10; side = np.where(h(7) > .5, 1, -1)
        c = c * (1 - .075 * smooth(-.03, .03, u * side))[:, None]; c = mixc(c, hexc('#f2e6cb'), smooth(.60, .63, v + w) * smooth(.95, .90, v) * smooth(.66, .58, np.abs(u + .22 * side)) * .6); c = mixc(c, hexc('#cbb38d'), smooth(.55, .52, v + .18 * u * u + w) * .85); c = mixc(c, hexc('#a58c69'), smooth(.33, .30, v + .12 * u * u + w) * .8); c = mixc(c, hexc('#4a3727'), smooth(.20, .10, v) * .85)
        a = .20 + .14 * h(2); e = .82 + .10 * h(3); g = line(u - (h(1) - .5) * .22 * np.sin(v * 3), .058 * (1.15 - .7 * v)) * smooth(a, a + .05, v) * smooth(e, e - .08, v) * .85
        for q, p in ((4, -.46), (5, .44)): a = .24 + .20 * h(q + 5); g = np.maximum(g, line(u - p * (1.1 - .5 * v), .040) * smooth(a, a + .04, v) * smooth(a + .30, a + .24, v) * (h(q) > .40) * .65)
        c = mixc(c, hexc('#2b1e15'), g); c = mixc(c, INK, smooth(.88, 1.0, np.maximum(np.abs(u), smooth(.93, 1.0, v))) * .60)
        c = mixc(c, b * A((.50, .40, .31), F4), clamp(smooth(.66, .26, s.AO) * .8)); c = mixc(c, INK, smooth(.20, .07, s.AO) * .7); c = mixc(c, hexc('#a38d6c') * (.80 + .4 * fbm(s.P, 40, 5, 2))[:, None], smooth(.3, .7, s.bk) * .85); s.end(c, 0.0, hat=.7)
    def m_lens(s):
        """옆모습에 그린 유리알을 눈의 평면에 그대로 붙인다"""
        u, v = s.a('lu'), s.a('lv'); sh = s.sheets['L']; q = np.zeros((len(u), 3)); q[:, 2] = -(-.1045 + u * .0515); q[:, 1] = .6875 + v * .0585; x, y = sh.px(q); c = sample(sh.a, x, y).astype(F4); r = np.hypot(u, v); c = mixc(c, hexc('#1a1512'), smooth(.90, 1.0, r)); s.end(c, 0.0, occ=np.ones(len(u), F4), hat=0.0)
    def m_gem(s):
        b = hexc('#b069e2'); c = np.broadcast_to(b, (len(s.P), 3)).astype(F4); q, w = project(s.P, s.N, [s.sheets['F']], 'violet', .10, .40, 3, 1); c = mixc(c, clamp(q), w); c = c * (.92 + .12 * smooth(-.4, .7, s.N[:, 1] + s.N[:, 0] * .4))[:, None]; s.end(c, 0.0, occ=np.ones(len(s.P), F4), hat=0.0, glow=np.full(len(s.P), .72, F4) + .2 * smooth(.6, .95, lum(c)))
    def m_bezel(s): s.metal((), col='#7c5688', scr=.4, patina=.4); y, x = s.at.iy[s.t], s.at.ix[s.t]; s.aux[y, x, 2] = .10
    def m_frame(s): s.metal('F', base='pinkish', cls='pinkish', k=.9, scr=.5, patina=.8, close=4, cut=2)
    def m_bronze(s): s.metal((), col='#664b34', scr=.6, patina=1.0)
    def m_dark(s):
        r = s.a('rb') if 'rb' in s.p.mesh.attr else np.zeros(len(s.P), F4); s.metal((), col='#2a201a', scr=.2, patina=.6, met=.5); y, x = s.at.iy[s.t], s.at.ix[s.t]; s.rgb[y, x] = mixc(s.rgb[y, x], hexc('#6a4f38') * (.7 + .6 * fbm(s.P, 50, 8, 2))[:, None], smooth(.45, .75, r) * .9); s.aux[y, x, 0] = np.maximum(s.aux[y, x, 0], .45 * smooth(.45, .75, r))
