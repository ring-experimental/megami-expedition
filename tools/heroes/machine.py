"""기계 부품: 못, 톱니, 호스, 축을 두르는 철판. 기령(knight·beetle·carillon·wisp·…)이 함께 쓴다"""
from kit import *

Z1 = A((0, 0, 1.0))

def stud(p, n, r=.0056, h=.0040, k=14):
    """둥근 못대가리 (n 바깥)"""
    return button(p, n, r, h, k, rim=False)
def turned(prof, c, z, n=40, deg=None):
    """회전체. prof: [(반지름, 축을 따라 나온 높이)] 아래에서 위로, c에서 z 쪽으로 선다"""
    b = basis(z); m = lathe(prof, n); m.xf(np.stack([b[:, 0], b[:, 2], -b[:, 1]], 1), A(c, float)); return sharp(m, deg) if deg else m
def gear(c, z, R, n=10, th=.0070, hole=.30, up=(0, 1, 0), web=True, tooth=(.80, 1.0), taper=(.27, .17)):
    """톱니바퀴 (z 바깥). web: 가운데 턱과 축머리를 얹는다"""
    q = []
    for i in range(n):
        for da, r in ((-taper[0], tooth[0]), (-taper[1], tooth[1]), (taper[1], tooth[1]), (taper[0], tooth[0])): a = (i + da) / n * TAU; q.append((math.cos(a) * r * R, math.sin(a) * r * R))
    B = basis(z, up); put = lambda m: m.xf(B, A(c, float)); out = [put(slab(outline(q, R * .14), th, th * .22, 2, concave=True))]
    if web: out += [put(lathe([(R * .62, th * .9), (R * .60, th * 1.22), (R * .48, th * 1.22), (R * .46, th * .95)], 32).xf(rot('x', math.pi / 2))), put(lathe([(R * hole, th * .9), (R * hole, th * 1.45), (R * hole * .7, th * 1.6), (0, th * 1.6)], 20).xf(rot('x', math.pi / 2)))]
    return out
def cog(c, z, R, r0, n=10, th=.0070, up=(0, 1, 0), spokes=0, hub=.0, sw=.0, tooth=(.82, 1.0), taper=(.27, .17), k=5):
    """속이 빈 톱니 고리: 바깥은 이, 안은 반지름 r0의 구멍. spokes: 살의 수, hub: 가운데 통의 반지름, sw: 살의 반너비"""
    a = np.arange(n * k * 4) / (n * k * 4) * TAU; f = np.abs(((a / TAU * n + .5) % 1) - .5); r = R * lerp(tooth[1], tooth[0], smooth(taper[1], taper[0], f)); B = basis(z, up); e = th * .22; rows = []
    for q, h in ((r0, 0), (r0, th - e), (r0 + e, th), (r - e, th), (r, th - e), (r, 0)): q = np.broadcast_to(q, a.shape); rows.append(np.stack([np.cos(a) * q, np.sin(a) * q, np.full_like(a, h)], 1))
    g = grid(np.stack(rows), closed_u=True, closed_v=True); out = [face_out(g, (0, 0, th / 2), True)]
    for i in range(spokes): t = (i + .5) / spokes * TAU; d = A((math.cos(t), math.sin(t), 0)); out.append(sweep(np.stack([d * hub * .8 + (0, 0, th * .45), d * (r0 + e) + (0, 0, th * .45)]), sw, th * .40, sec=ellipse(12, 4), up=(0, 0, 1)))
    if hub: out.append(lathe([(hub, 0), (hub, th * 1.2), (hub * .86, th * 1.35), (hub * .5, th * 1.35), (hub * .42, th * 1.1), (0, th * 1.1)], 24).xf(rot('x', math.pi / 2)))
    return [m.xf(B, A(c, float)) for m in out]
def face_out(m, c, tube=False):
    """닫힌 고리나 덩어리의 겉이 바깥을 보게 뒤집는다"""
    n = m.normals(); v = m.v - A(c, float)
    if tube: r = np.hypot(v[:, 0], v[:, 1]); mid = (r.min() + r.max()) / 2; v = np.c_[v[:, :2] * ((r - mid) / np.maximum(r, 1e-9))[:, None], v[:, 2]]
    if (n * v).sum() < 0: m.flip()
    return m
def hose(P, r, step=.0062, k=.80, n=12):
    """마디가 진 관"""
    N = max(int(np.linalg.norm(np.diff(A(P, float), axis=0), axis=1).sum() / step), 5); c = spline(P, N * 4 + 1); w = np.ones(len(c)) * r; w[::4] = r * k; return [sweep(c, w, n=n)]
def rod(P, r, n=14, cap=(.3, .3)): return sweep(A(P, float), r, n=n, cap=cap)

def border(P, closed_u=False):
    """격자의 가장자리를 도는 길들 (두른 판은 위아래 둘)"""
    if closed_u: return [P[0], P[-1]]
    return [np.vstack([P[-1], P[::-1, -1][1:], P[0][::-1][1:], P[:, 0][1:-1]])]
def plate(P, th=.006, c=None, closed_u=False, lip=0.0, m=None, off=0.0, flat=.8):
    """점 격자 P [v, u, 3]로 두께 있는 철판을 만든다. 바깥은 c(가운데 점, 또는 줄마다의 가운데)에서 먼 쪽. lip: 가장자리를 두르는 턱의 굵기. 돌려주는 값: 조각들, 겉면 격자"""
    P = A(P, float); o = P - (P.reshape(-1, 3).mean(0) if c is None else A(c, float))
    if (grid_normals(P, closed_u) * o).sum() < 0: P = P[:, ::-1]
    out = [shell(P, th, closed_u=closed_u)]
    if lip:
        N = grid_normals(P, closed_u)
        for q, n in zip(border(P, closed_u), border(N, closed_u)):
            k = m or max(int(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / (lip * 2.2)), 24); q = resample(q + n * (off - th * .35), k, True); out.append(sweep(q, lip, n=8, closed=True))
    return out, P
def on(P, i, j, d=0.0):
    """격자 위 비율(i, j) 자리의 점과 법선"""
    N = grid_normals(P); a, b = i * (P.shape[0] - 1), j * (P.shape[1] - 1); i0, j0 = min(int(a), P.shape[0] - 2), min(int(b), P.shape[1] - 2); s, t = a - i0, b - j0; f = lambda X: (X[i0, j0] * (1 - s) + X[i0 + 1, j0] * s) * (1 - t) + (X[i0, j0 + 1] * (1 - s) + X[i0 + 1, j0 + 1] * s) * t
    n = norm(f(N)); return f(P) + n * d, n
def studs(P, at, r=.0056, h=.0040, d=-.0005): return [stud(*on(P, i, j, d), r, h) for i, j in at]

class Limb:
    """곧은 축을 따라 부품을 두른다. O 시작, D 축의 방향, X 바깥(각 0), 앞은 D × X (각 π/2)"""
    def __init__(s, O, D, X=(1, 0, 0)): s.O, s.D = A(O, float), norm(A(D, float)); X = A(X, float); s.X = norm(X - s.D * (X @ s.D)); s.Z = np.cross(s.D, s.X); s.R = np.stack([s.X, -s.D, s.Z], 1)
    def at(s, d, o=0.0, z=0.0): e = lambda x: np.expand_dims(A(x, float), -1); return s.O + s.D * e(d) + s.X * e(o) + s.Z * e(z)
    def ring(s, d, rx, rz=None, o=0.0, z=0.0, a=None, n=44, e=2.0):
        """축에 수직인 고리의 점들. e: 네모진 정도"""
        a = np.linspace(0, TAU, n, endpoint=False) if a is None else a; rz = rx if rz is None else rz; c, q = np.cos(a), np.sin(a); f = lambda x: np.sign(x) * np.abs(x) ** (2 / e); return s.at(np.broadcast_to(A(d, float), a.shape), o + f(c) * rx, z + f(q) * rz)
    def can(s, prof, k=1.0, o=0.0, z=0.0, n=40, e=2.0, cap=True):
        """속이 찬 통. prof: [(자리, 반지름[, 바깥, 앞])], k: 앞뒤 반지름의 배수"""
        Q = np.stack([s.ring(p[0], p[1], p[1] * k, o + (p[2] if len(p) > 2 else 0), z + (p[3] if len(p) > 3 else 0), n=n, e=e) for p in prof]); g = grid(Q, closed_u=True); c = np.repeat(Q.mean(1), n, 0)
        if (g.normals() * (g.v - c)).sum() < 0: g.flip()
        if not cap: return g
        f = [fan(Q[i], Q[i].mean(0)) for i in (0, -1)]
        for m, d in zip(f, (-1, 1)):
            if (m.normals()[0] @ s.D) * d * np.sign(prof[-1][0] - prof[0][0]) < 0: m.flip()
        return weld(join([g] + f))
    def rows(s, R, a0, a1, n=44, dip=0.0, e=2.0, lift=None):
        """두 각 사이를 두르는 겉면의 격자. R: [(자리, 바깥 반지름, 앞뒤 반지름, 바깥, 앞)], dip: 가장자리로 갈수록 올라가는 정도, lift(t, u): 더 부푸는 높이"""
        a = np.linspace(a0, a1, n); u = np.linspace(-1, 1, n); out = []
        for i, r in enumerate(R):
            d, rx, rz, o, z = tuple(r) + (0,) * (5 - len(r)); t = i / max(len(R) - 1, 1); h = 0 if lift is None else lift(t, u); c, q = np.cos(a), np.sin(a); f = lambda x: np.sign(x) * np.abs(x) ** (2 / e); out.append(s.at(d - dip * u * u, o + f(c) * (rx + h), z + f(q) * ((rz or rx) + h)))
        return np.stack(out)
    def axis(s, P): return s.O + s.D * ((P - s.O) @ s.D)[..., None]
    def wrap(s, R, a0, a1, th=.006, lip=.0, n=44, m=9, **o):
        """축을 두르는 철판"""
        K = [tuple(r) + ((r[1],) if len(r) < 3 else ()) + (0,) * (5 - max(len(r), 3)) for r in R]; t = np.linspace(0, 1, len(K)); R = curve1([(a,) + tuple(k) for a, k in zip(t, K)], np.linspace(0, 1, m)); P = s.rows([tuple(r) for r in R], a0, a1, n, **o); return plate(P, th, s.axis(P), lip=lip)
    def hoop(s, R, th=.0055, n=56, lip=0.0, e=2.0):
        """축을 한 바퀴 두르는 고리"""
        P = np.stack([s.ring(*(tuple(r) + ((r[1],) if len(r) < 3 else ()) + (0,) * (5 - max(len(r), 3))), n=n, e=e) for r in R]); return plate(P, th, s.axis(P), closed_u=True, lip=lip)
    def tor(s, d, r, w, k=1.0, o=0.0, z=0.0, n=48, a=None): c = a is None; return sweep(s.ring(d, r, r * k, o, z, a, n), w, n=8, closed=c)
