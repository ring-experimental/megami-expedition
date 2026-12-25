"""영웅 모델을 빚는 도구 모음 (Blender 5.2 안에서 돈다).

좌표는 게임과 같다: +Y 위, +Z 앞, 인물의 오른손은 -X. Blender로 넘길 때만 축을 바꾼다.
모양은 세 가지 방법으로 만든다.
  sdf_mesh  거리 함수를 부드럽게 섞어 빚는다 (얼굴, 손, 귀, 신발처럼 덩어리진 것)
  sweep/loft 단면을 길을 따라 쓸어 만든다 (소매, 머리카락, 끈, 관)
  Surf.panel 이미 있는 겉면 위에 오려 붙인다 (깃, 주머니, 솔기, 띠)
"""
import math
import numpy as np
import openvdb as vdb

TAU = math.pi * 2
A = np.asarray


# ───────────────────────── 셈 ─────────────────────────
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return np.minimum(np.maximum(x, a), b)
def smooth(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)
def norm(v, axis=-1):
    v = A(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-12)
def rot(axis, a):
    """축(x,y,z 글자나 벡터)과 각도로 3×3 회전"""
    x, y, z = norm({'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis] if isinstance(axis, str) else axis)
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s], [y*x*C + z*s, c + y*y*C, y*z*C - x*s], [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])
def euler(rx=0.0, ry=0.0, rz=0.0): return rot('x', rx) @ rot('y', ry) @ rot('z', rz)
def basis(z, up=(0, 1, 0)):
    """z축이 주어진 방향을 보는 직교 틀 (열벡터 x, y, z)"""
    z = norm(z)
    up = A(up, float)
    if abs(np.dot(z, norm(up))) > 0.999: up = A((1.0, 0, 0)) if abs(z[0]) < 0.9 else A((0, 0, 1.0))
    x = norm(np.cross(up, z))
    return np.stack([x, np.cross(z, x), z], 1)
def spline(pts, n, closed=False, k=0.5, even=True):
    """Catmull-Rom. pts의 열은 좌표 말고 굵기 같은 값이어도 된다"""
    P = A(pts, float)
    if P.ndim == 1: P = P[:, None]
    m = len(P)
    if m == 2 and not closed:
        t = np.linspace(0, 1, n)[:, None]
        return P[0] * (1 - t) + P[1] * t
    segs = m if closed else m - 1
    N = max(n * 4, 64) if even else n
    t = np.linspace(0, segs, N, endpoint=not closed)
    i = np.minimum(t.astype(int), segs - 1)
    f = (t - i)[:, None]
    g = (lambda j: P[j % m]) if closed else (lambda j: P[np.clip(j, 0, m - 1)])
    p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
    if not closed:
        p0 = np.where((i == 0)[:, None], 2 * p1 - p2, p0)
        p3 = np.where((i == segs - 1)[:, None], 2 * p2 - p1, p3)
    m1, m2 = k * (p2 - p0), k * (p3 - p1)
    q = (2*f**3 - 3*f**2 + 1) * p1 + (f**3 - 2*f**2 + f) * m1 + (-2*f**3 + 3*f**2) * p2 + (f**3 - f**2) * m2
    return resample(q, n, closed) if even else q
def resample(q, n, closed=False):
    """길이가 고르게 다시 찍는다 (앞 세 열을 좌표로 본다)"""
    q = A(q, float)
    p = np.vstack([q, q[:1]]) if closed else q
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))]
    t = np.linspace(0, d[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, d, p[:, c]) for c in range(p.shape[1])], 1)
def curve1(keys, x):
    """(x, 값) 점들을 지나는 매끄러운 1차원 곡선 (단조 3차)"""
    K = A(keys, float)
    X, Y = K[:, 0], K[:, 1:]
    d = np.diff(Y, axis=0) / np.diff(X)[:, None]
    m = np.zeros_like(Y)
    m[1:-1] = np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(np.abs(d[1:] + d[:-1]) < 1e-12, 1, d[1:] + d[:-1]), 0)
    m[0], m[-1] = d[0], d[-1]
    x = clamp(A(x, float), X[0], X[-1])
    i = np.clip(np.searchsorted(X, x, 'right') - 1, 0, len(X) - 2)
    h = (X[i + 1] - X[i])
    t = ((x - X[i]) / h)[..., None]
    h = h[..., None]
    r = (2*t**3 - 3*t**2 + 1) * Y[i] + (t**3 - 2*t**2 + t) * h * m[i] + (-2*t**3 + 3*t**2) * Y[i + 1] + (t**3 - t**2) * h * m[i + 1]
    return r[..., 0] if Y.shape[1] == 1 else r
def hash01(*k):
    r = np.random.RandomState((abs(hash(tuple(k))) % (2**31)))
    return r


# ───────────────────────── 메시 ─────────────────────────
class Mesh:
    """v 정점, f 사각형(삼각형은 마지막 번호를 되풀이), uv 면 모서리마다, n 정점 법선(없으면 계산)"""
    def __init__(s, v, f, uv=None, n=None):
        s.v = A(v, float).reshape(-1, 3)
        s.f = A(f, int).reshape(-1, 4)
        s.uv = None if uv is None else A(uv, float).reshape(-1, 4, 2)
        s.n = None if n is None else A(n, float).reshape(-1, 3)
        s.w = {}      # 뼈 이름 → 정점 무게
        s.attr = {}   # 색칠에 쓰는 정점 값
        s.morph = {}  # 표정 이름 → 그 표정일 때의 정점 자리
    def copy(s):
        m = Mesh(s.v.copy(), s.f.copy(), None if s.uv is None else s.uv.copy(), None if s.n is None else s.n.copy())
        m.w = {k: x.copy() for k, x in s.w.items()}
        m.attr = {k: x.copy() for k, x in s.attr.items()}
        m.morph = {k: x.copy() for k, x in s.morph.items()}
        return m
    def xf(s, R=None, t=(0, 0, 0), scale=1.0):
        """크기 → 회전 → 이동"""
        S = np.broadcast_to(A(scale, float), 3)
        R = np.eye(3) if R is None else R
        M = R @ np.diag(S)
        s.v = s.v @ M.T + A(t, float)
        s.morph = {k: x @ M.T + A(t, float) for k, x in s.morph.items()}
        if s.n is not None: s.n = norm(s.n @ np.linalg.inv(M))
        if np.prod(S) < 0: s.flip()
        return s
    def flip(s):
        f = s.f.copy()
        tri = f[:, 2] == f[:, 3]
        s.f = f[:, [0, 3, 2, 1]]
        s.f[tri] = f[tri][:, [0, 2, 1, 1]]
        if s.uv is not None:
            u = s.uv
            s.uv = u[:, [0, 3, 2, 1]]
            s.uv[tri] = u[tri][:, [0, 2, 1, 1]]
        return s
    def mirror(s):
        """x를 뒤집은 짝"""
        m = s.copy()
        m.v[:, 0] *= -1
        if m.n is not None: m.n[:, 0] *= -1
        for x in m.morph.values(): x[:, 0] *= -1
        m.flip()
        sw = lambda k: k[:-1] + {'L': 'R', 'R': 'L'}[k[-1]] if k[-1] in 'LR' else k
        m.w = {sw(k): x for k, x in m.w.items()}
        return m
    def normals(s):
        """면 넓이로 무게를 둔 정점 법선. 같은 자리의 정점은 하나로 본다"""
        a, b, c, d = (s.v[s.f[:, i]] for i in range(4))
        fn = np.cross(c - a, d - b)
        key = np.round(s.v * 20000).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.ravel()
        acc = np.zeros((inv.max() + 1, 3))
        for i in range(4): np.add.at(acc, inv[s.f[:, i]], fn)
        return norm(acc[inv])
    def area(s):
        a, b, c, d = (s.v[s.f[:, i]] for i in range(4))
        return np.linalg.norm(np.cross(c - a, d - b), axis=1).sum() / 2

def join(ms):
    ms = [m for m in ms if m is not None and len(m.v)]
    v, f, uv, n = [], [], [], []
    o = 0
    names = {k for m in ms for k in m.w}
    ats = {k for m in ms for k in m.attr}
    w = {k: [] for k in names}
    at = {k: [] for k in ats}
    hn = any(m.n is not None for m in ms)
    hu = all(m.uv is not None for m in ms)
    for m in ms:
        v.append(m.v); f.append(m.f + o); o += len(m.v)
        if hu: uv.append(m.uv)
        if hn: n.append(m.n if m.n is not None else m.normals())
        for k in names: w[k].append(m.w.get(k, np.zeros(len(m.v))))
        for k in ats: at[k].append(m.attr.get(k, np.full(len(m.v), 1.0 if k == 'ed' else 0.0)))   # 가장자리 거리를 모르면 멀다고 본다
    r = Mesh(np.vstack(v), np.vstack(f), np.vstack(uv) if hu else None, np.vstack(n) if hn else None)
    r.w = {k: np.concatenate(x) for k, x in w.items()}
    r.attr = {k: np.concatenate(x) for k, x in at.items()}
    r.morph = {k: np.vstack([m.morph.get(k, m.v) for m in ms]) for k in {k for m in ms for k in m.morph}}
    return r

def grid(P, closed_u=False, closed_v=False, uv=None):
    """(행 v, 열 u, 3) 점 격자를 면으로 잇는다. 바깥 법선은 u × v 방향"""
    P = A(P, float)
    nv, nu = P.shape[:2]
    j, i = np.meshgrid(np.arange(nv - (not closed_v)), np.arange(nu - (not closed_u)), indexing='ij')
    i, j = i.ravel(), j.ravel()
    i2, j2 = (i + 1) % nu, (j + 1) % nv
    f = np.stack([j * nu + i, j * nu + i2, j2 * nu + i2, j2 * nu + i], 1)
    if uv is None:
        du = np.linalg.norm(np.diff(np.concatenate([P, P[:, :1]], 1) if closed_u else P, axis=1), axis=2).mean(0)
        dv = np.linalg.norm(np.diff(np.concatenate([P, P[:1]], 0) if closed_v else P, axis=0), axis=2).mean(1)
        U, V = np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)]
    else: U, V = uv
    q = np.stack([np.stack([U[i], V[j]], 1), np.stack([U[i + 1], V[j]], 1), np.stack([U[i + 1], V[j + 1]], 1), np.stack([U[i], V[j + 1]], 1)], 1)
    return Mesh(P.reshape(-1, 3), f, q)

def fan(ring, center, flip=False):
    """둘레를 한 점으로 막는다"""
    ring = A(ring, float)
    n = len(ring)
    i = np.arange(n)
    f = np.stack([i, (i + 1) % n, np.full(n, n), np.full(n, n)], 1)
    c = A(center, float)
    B = basis(np.cross(ring - c, np.roll(ring, -1, 0) - c).sum(0))
    p2 = np.vstack([ring, c[None]]) @ B[:, :2]
    p2 -= p2.min(0)
    m = Mesh(np.vstack([ring, c[None]]), f, p2[f])
    return m.flip() if flip else m


# ───────────────────────── 쓸어 만들기 ─────────────────────────
def frames(P, up=(0, 0, 1)):
    """길을 따라 뒤틀리지 않게 옮겨 가는 틀. 돌려주는 값: 접선 T, 옆 X, 위 Y"""
    P = A(P, float)
    T = norm(np.gradient(P, axis=0))
    X, Y = np.zeros_like(P), np.zeros_like(P)
    u = A(up, float)
    u = u - T[0] * np.dot(u, T[0])
    if np.linalg.norm(u) < 1e-6: u = np.cross(T[0], (1.0, 0.3, 0.2))
    Y[0] = norm(u)
    for i in range(1, len(P)):
        a = Y[i - 1] - T[i] * np.dot(Y[i - 1], T[i])
        Y[i] = norm(a)
    X = np.cross(Y, T)
    return T, X, Y

def ellipse(n, e=2.0, ph=0.0):
    """초타원 단면. e=2 타원, 클수록 네모지다"""
    a = np.linspace(0, TAU, n, endpoint=False) + ph
    c, s = np.cos(a), np.sin(a)
    return np.stack([np.sign(c) * np.abs(c) ** (2 / e), np.sign(s) * np.abs(s) ** (2 / e)], 1)

def sweep(P, rx, ry=None, sec=None, n=16, up=(0, 0, 1), twist=0.0, cap=(True, True), closed=False, fr=None, bulge=0.6):
    """길 P를 따라 단면을 쓴다. rx, ry는 마디마다의 반지름. cap은 (처음, 끝)을 둥글게 막을지"""
    P = A(P, float)
    m = len(P)
    rx = np.broadcast_to(A(rx, float), m)
    ry = rx if ry is None else np.broadcast_to(A(ry, float), m)
    sec = ellipse(n) if sec is None else A(sec, float)
    T, X, Y = frames(P, up) if fr is None else fr
    tw = np.broadcast_to(A(twist, float), m)
    c, s = np.cos(tw)[:, None], np.sin(tw)[:, None]
    X, Y = X * c + Y * s, Y * c - X * s
    S = sec if sec.ndim == 3 else np.broadcast_to(sec, (m,) + sec.shape)
    Q = P[:, None] + X[:, None] * (S[..., :1] * rx[:, None, None]) + Y[:, None] * (S[..., 1:2] * ry[:, None, None])
    g = grid(Q, closed_u=True, closed_v=closed)
    out = [g]
    if not closed:
        for e, on in ((0, cap[0]), (-1, cap[1])):
            if on is False or on is None: continue
            r = min(rx[e], ry[e])
            if r < 1e-5: continue
            sg = -1 if e == 0 else 1
            k = 4
            b = bulge if on is True else on
            rings = [P[e] + (Q[e] - P[e]) * math.cos(a) + T[e] * sg * r * b * math.sin(a) for a in np.linspace(0, math.pi / 2, k + 1)[:-1]]
            tip = P[e] + T[e] * sg * r * b
            rings = rings if sg > 0 else rings[::-1]
            gg = grid(np.stack(rings), closed_u=True)
            out.append(gg)
            out.append(fan(rings[-1] if sg > 0 else rings[0], tip, flip=sg < 0))
    r = join(out)
    r.path = P
    return weld(r)

def weld(m, eps=1e-6):
    """겹친 정점을 하나로. uv는 면 모서리에 있으므로 이음매가 남는다"""
    key = np.round(m.v / max(eps, 1e-9)).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    r = Mesh(m.v[first], inv[m.f], m.uv, None if m.n is None else m.n[first])
    r.w = {k: x[first] for k, x in m.w.items()}
    r.attr = {k: x[first] for k, x in m.attr.items()}
    f = r.f
    bad = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | ((f[:, 2] == f[:, 0])) | (f[:, 3] == f[:, 0]) | (f[:, 3] == f[:, 1])
    if bad.any():
        fx = []
        ux = []
        for q, u in zip(f[bad], (r.uv[bad] if r.uv is not None else np.zeros((bad.sum(), 4, 2)))):
            seen, uu = [], []
            for a, b in zip(q, u):
                if a not in seen: seen.append(a); uu.append(b)
            if len(seen) == 3: fx.append(seen + [seen[2]]); ux.append(uu + [uu[2]])
        ok = ~bad
        nf = f[ok] if not fx else np.vstack([f[ok], A(fx, int)])
        if r.uv is not None: r.uv = r.uv[ok] if not fx else np.vstack([r.uv[ok], A(ux, float)])
        r.f = nf
    return r

def lathe(prof, n=32, axis='y', arc=TAU, start=0.0):
    """(반지름, 높이) 단면을 돌린다. 단면은 아래에서 위로, 바깥이 바깥"""
    P = A(prof, float)
    full = abs(arc - TAU) < 1e-6
    a = np.linspace(0, arc, n, endpoint=not full) + start
    Q = np.stack([np.stack([r * np.sin(a), np.full_like(a, y), r * np.cos(a)], 1) for r, y in P])
    m = weld(grid(Q, closed_u=full))
    if axis == 'z': m.xf(rot('x', math.pi / 2))
    if axis == 'x': m.xf(rot('z', -math.pi / 2))
    return m


# ───────────────────────── 거리 함수로 빚기 ─────────────────────────
def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * h * k / 6
def smax(a, b, k): return -smin(-a, -b, k)
def sd_ell(p, c, r, R=None):
    """타원체(어림 거리)"""
    q = p - A(c, float)
    if R is not None: q = q @ R
    r = A(r, float)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return np.where(k1 < 1e-9, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
def sd_ball(p, c, r): return np.linalg.norm(p - A(c, float), axis=-1) - r
def sd_cap(p, a, b, ra, rb=None):
    """굵기가 변하는 둥근 막대"""
    rb = ra if rb is None else rb
    a, b = A(a, float), A(b, float)
    ba = b - a
    pa = p - a
    h = clamp((pa @ ba) / max(ba @ ba, 1e-12))
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - lerp(ra, rb, h)
def sd_box(p, c, b, r=0.0, R=None):
    q = p - A(c, float)
    if R is not None: q = q @ R
    q = np.abs(q) - (A(b, float) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def sd_plane(p, c, n): return (p - A(c, float)) @ norm(n)

def grad(f, p, e=1e-4):
    g = np.zeros_like(p)
    for c in range(3):
        d = np.zeros(3); d[c] = e
        g[:, c] = f(p + d) - f(p - d)
    return norm(g)

def sdf_mesh(f, lo, hi, h, relax=3, project=4):
    """거리 함수의 0면을 사각형 메시로 뜬다. 격자 계단은 0면으로 다시 밀어 없앤다"""
    lo, hi = A(lo, float), A(hi, float)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    arr = np.empty(n, np.float32)
    ys, zs = lo[1] + np.arange(n[1]) * h, lo[2] + np.arange(n[2]) * h
    Y, Z = np.meshgrid(ys, zs, indexing='ij')
    for i in range(n[0]):
        p = np.stack([np.full(Y.size, lo[0] + i * h), Y.ravel(), Z.ravel()], 1)
        arr[i] = f(p).reshape(Y.shape)
    arr = np.clip(arr, -3 * h, 3 * h)
    g = vdb.FloatGrid(3 * h)
    g.copyFromArray(arr)
    g.gridClass = vdb.GridClass.LEVEL_SET
    pts, quads = g.convertToQuads(isovalue=0.0)
    v = lo + A(pts, float) * h
    q = A(quads, int)
    # 법선이 바깥을 보게
    m = Mesh(v, q)
    gn = grad(f, v)
    a, b, c, d = (v[q[:, i]] for i in range(4))
    fn = np.cross(c - a, d - b)
    if (fn * gn[q[:, 0]]).sum() < 0: m.f = m.f[:, ::-1]
    m.v = settle(f, m.v, m.f, h, relax, project)
    m.n = grad(f, m.v, h * 0.25)
    return m

def settle(f, v, q, h, relax=3, project=4):
    """이웃 평균으로 고르게 편 뒤 0면으로 되돌리기를 되풀이한다"""
    E = np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]])
    E = np.unique(np.sort(E, 1), axis=0)
    deg = np.bincount(E.ravel(), minlength=len(v)).astype(float)[:, None]
    def proj(v, k):
        for _ in range(k):
            g = grad(f, v, h * 0.2)
            v = v - g * clamp(f(v), -h, h)[:, None]
        return v
    v = proj(v, project)
    for _ in range(relax):
        s = np.zeros_like(v)
        np.add.at(s, E[:, 0], v[E[:, 1]])
        np.add.at(s, E[:, 1], v[E[:, 0]])
        d = s / np.maximum(deg, 1) - v
        g = grad(f, v, h * 0.2)
        v = v + 0.6 * (d - g * (d * g).sum(1, keepdims=True))
        v = proj(v, 2)
    return v


# ───────────────────────── 겉면 위에 오려 붙이기 ─────────────────────────
def seg_dist(p, poly, closed=True):
    """2차원 점들에서 꺾은선까지의 거리"""
    A0 = A(poly, float)
    B0 = np.roll(A0, -1, 0) if closed else A0[1:]
    A1 = A0 if closed else A0[:-1]
    best = np.full(len(p), 1e9)
    for a, b in zip(A1, B0):
        ab = b - a
        t = clamp(((p - a) @ ab) / max(ab @ ab, 1e-14))
        best = np.minimum(best, np.linalg.norm(p - a - t[:, None] * ab, axis=1))
    return best
def inside(p, poly):
    x, y = p[:, 0], p[:, 1]
    r = np.zeros(len(p), bool)
    P = A(poly, float)
    for (x1, y1), (x2, y2) in zip(P, np.roll(P, -1, 0)):
        c = (y1 > y) != (y2 > y)
        if y2 != y1: r ^= c & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return r
def outline(pts, step=0.006, smooth_=False):
    """꼭짓점(셋째 값이 1이면 둥근 점)을 잇는 외곽선을 고르게 찍는다"""
    P = A([p[:2] for p in pts], float)
    if smooth_:
        n = max(int(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1).sum() / step), 8)
        return spline(P, n, closed=True)
    out = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        k = max(int(np.linalg.norm(b - a) / step), 1)
        out.append(a + (b - a) * np.arange(k)[:, None] / k)
    return np.vstack(out)
def rounded(pts, r, step=0.004):
    """모서리를 반지름 r로 굴린 외곽선"""
    P = A(pts, float); n = len(P); out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        u, v = norm(a - b), norm(c - b)
        rr = r if np.isscalar(r) else r[i]
        k = min(rr, np.linalg.norm(a - b) * 0.48, np.linalg.norm(c - b) * 0.48)
        for t in np.linspace(0, 1, 5): out.append((1 - t) ** 2 * (b + u * k) + 2 * t * (1 - t) * b + t * t * (b + v * k))
    return outline(out, step)

def map_normal(fn, a, b, e=2e-4):
    P = fn(a, b)
    du = fn(a + e, b) - fn(a - e, b)
    dv = fn(a, b + e) - fn(a, b - e)
    return P, norm(np.cross(du, dv))

def panel(fn, poly, th=0.004, off=0.0, h=0.010, r=None, lift=None, flip=False, back=True, holes=(), keep=False):
    """fn(a,b)→겉면 위의 점. poly 모양의 얇은 판을 겉면에서 off만큼 띄워 붙인다. 가장자리는 둥글다.
    lift(a,b): 자리마다 더 띄우는 높이. keep: 구멍의 외곽선을 면의 모서리로 붙든다. attr: ed 가장자리까지 거리, pa·pb 평면 좌표"""
    from mathutils.geometry import delaunay_2d_cdt
    P = A(poly, float)
    r = min(th, 0.004) if r is None else r
    rings = [P]
    lo, hi = P.min(0), P.max(0)
    # 안쪽 테두리 두 줄: 둥근 모서리를 살린다
    c = P - np.roll(P, 1, 0); d = np.roll(P, -1, 0) - P
    area = 0.5 * (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum()
    s = 1 if area > 0 else -1
    nn = lambda e: np.stack([-e[:, 1], e[:, 0]], 1) * s
    bis = norm(nn(norm(c)) + nn(norm(d)))
    co = np.maximum((bis * nn(norm(c))).sum(1), 0.45)
    pts = [P]
    for k in (0.30, 1.0):
        q = P + bis * (r * k / co)[:, None]
        ok = inside(q, P) & (seg_dist(q, P) > r * k * 0.80)
        pts.append(q[ok])
    X, Y = np.meshgrid(np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h * 0.87))
    X = X + (np.arange(X.shape[0]) % 2)[:, None] * h * 0.5
    g = np.stack([X.ravel(), Y.ravel()], 1)
    g = g[inside(g, P)]
    if len(g): g = g[seg_dist(g, P) > max(r * 1.5, h * 0.45)]
    for hp in holes:
        g = g[~inside(g, hp)]; pts.append(A(hp, float))
    V = np.vstack(pts + [g])
    n = len(P); ec = []
    if keep:
        o = sum(len(q) for q in pts) - sum(len(q) for q in holes)
        for hp in holes: ec += [(o + i, o + (i + 1) % len(hp)) for i in range(len(hp))]; o += len(hp)
        # 구멍 둘레에도 테두리 두 줄: 모서리가 고르게 둥글다
        far = lambda q: np.min([seg_dist(q, P)] + [seg_dist(q, hp) for hp in holes], 0); g = g[far(g) > max(r * 1.5, h * .45)]; rg = []
        for hp in holes:
            hp = A(hp, float); e0, e1 = norm(hp - np.roll(hp, 1, 0)), norm(np.roll(hp, -1, 0) - hp); t = -1 if (hp[:, 0] * np.roll(hp[:, 1], -1) - np.roll(hp[:, 0], -1) * hp[:, 1]).sum() > 0 else 1; b = norm(np.stack([-e0[:, 1] - e1[:, 1], e0[:, 0] + e1[:, 0]], 1)) * t
            for k in (.30, 1.0): q = hp + b * r * k; rg.append(q[inside(q, P) & (far(q) > r * k * .80) & ~np.any([inside(q, A(x, float)) for x in holes], 0)])
        V = np.vstack(pts + rg + [g])
    loop = list(range(n)) if s > 0 else list(range(n))[::-1]
    res = delaunay_2d_cdt([tuple(map(float, v)) for v in V], ec, [loop], 1, 1e-7)
    v2 = A([(v.x, v.y) for v in res[0]], float); tr = A([list(t) for t in res[2]], int)
    cen = v2[tr].mean(1)
    for hp in holes: tr = tr[~inside(cen, hp)]; cen = v2[tr].mean(1)
    a, b, c_ = v2[tr[:, 0]], v2[tr[:, 1]], v2[tr[:, 2]]
    neg = (b[:, 0] - a[:, 0]) * (c_[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c_[:, 0] - a[:, 0]) < 0
    tr[neg] = tr[neg][:, ::-1]
    ed = seg_dist(v2, P)
    for hp in holes: ed = np.minimum(ed, seg_dist(v2, hp))
    pos, nr = map_normal(fn, v2[:, 0], v2[:, 1])
    if flip: nr = -nr
    q = clamp(ed / r)
    prof = np.sqrt(np.maximum(1 - (1 - q) ** 2, 0))
    base = off + (lift(v2[:, 0], v2[:, 1]) if lift else 0)
    top = pos + nr * (base + th * prof)[:, None]
    f = np.concatenate([tr, tr[:, 2:]], 1)
    m = Mesh(top, f, v2[f])
    if flip: m.flip()
    m.attr.update(ed=ed, pa=v2[:, 0], pb=v2[:, 1])
    if back:
        bm = Mesh(pos + nr * (base - 0.0004 * q)[:, None], f, v2[f] + A((hi[0] - lo[0] + 0.01, 0)))
        if not flip: bm.flip()
        bm.attr.update(ed=ed, pa=v2[:, 0], pb=v2[:, 1], back=np.ones(len(v2)))
        m = join([m, bm])
        m = weld(m, 2e-6)
    return m

def strap(path, nrm, w, th=0.004, off=0.0, e=5, n=12, cap=True, closed=False):
    """겉면의 길을 따라가는 납작한 끈. nrm은 바깥 방향"""
    P = A(path, float); N = norm(np.broadcast_to(nrm, P.shape))
    if closed: T = norm(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    else: T = norm(np.gradient(P, axis=0))
    N = norm(N - T * (N * T).sum(1, keepdims=True))
    X = np.cross(N, T)
    m = sweep(P + N * (off + th / 2), np.broadcast_to(w, len(P)), th / 2, sec=ellipse(n, e), fr=(T, X, N), cap=(cap, cap), closed=closed)
    # 바느질 자리: ed 가장자리까지 거리, gu 가로, gv 길이
    C = P + N * (off + th / 2); W = np.broadcast_to(w, len(P)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    k = np.concatenate([np.argmin(((q[:, None] - C[None]) ** 2).sum(2), 1) for q in np.array_split(m.v, len(m.v) // 4000 + 1)])
    d = m.v - C[k]; x = (d * X[k]).sum(1); l = L[k] + (d * T[k]).sum(1)
    e_ = W[k] - np.abs(x)
    if cap and not closed: e_ = np.minimum(e_, np.minimum(l, L[-1] - l) + W[k] * 0.3)
    m.attr.update(ed=np.maximum(e_, 0), gu=x, gv=l)
    return m

def frame_loop(c, X, Y, Z, w, h, r=0.003, corner=0.35, n=36):
    """네모 버클 고리. X 가로 Y 세로 Z 바깥"""
    k = min(w, h) * corner
    p = rounded([(-w, -h), (w, -h), (w, h), (-w, h)], k, min(w, h) * 0.2)
    p = resample(np.c_[p, np.zeros(len(p))], n, True)
    P = A(c) + p[:, :1] * A(X) + p[:, 1:2] * A(Y)
    return sweep(P, r * 1.15, r * 0.85, sec=ellipse(8, 2.6), closed=True, fr=(norm(np.roll(P, -1, 0) - np.roll(P, 1, 0)), np.cross(np.broadcast_to(A(Z, float), P.shape), norm(np.roll(P, -1, 0) - np.roll(P, 1, 0))), np.broadcast_to(A(Z, float), P.shape)))

def button(c, z, r=0.009, h=0.006, n=18, rim=True):
    """가장자리 테가 있는 둥근 단추 (z 바깥)"""
    p = [(r, 0), (r * 1.0, h * 0.30), (r * 0.90, h * 0.55), (r * 0.80, h * 0.52), (r * 0.72, h * 0.62), (r * 0.40, h * 0.92), (0, h)] if rim else [(r, 0), (r * 0.94, h * 0.45), (r * 0.70, h * 0.80), (r * 0.36, h * 0.97), (0, h)]
    m = lathe(p, n)
    B = basis(z)
    return m.xf(np.stack([B[:, 0], B[:, 2], -B[:, 1]], 1), c)

def along(P, t):
    """꺾은선 위 비율 t(0..1)의 점과 접선"""
    P = A(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    x = clamp(A(t, float)) * d[-1]
    q = np.stack([np.interp(x, d, P[:, i]) for i in range(3)], -1)
    e = d[-1] * 0.01
    q2 = np.stack([np.interp(x + e, d, P[:, i]) for i in range(3)], -1); q1 = np.stack([np.interp(x - e, d, P[:, i]) for i in range(3)], -1)
    return q, norm(q2 - q1)


# ───────────────────────── 몸통처럼 쌓은 단면 ─────────────────────────
class Loft:
    """높이마다 (y, 반너비, 앞 z, 뒤 z, 네모진 정도). 각 θ는 정면 0, 왼쪽(+x) π/2, 뒤 π"""
    def __init__(s, rows, e=2.3, zc=None, disp=None):
        R = [tuple(r) + (e,) * (5 - len(r)) for r in rows]
        s.R = sorted(R); s.zc = zc; s.disp = disp
    def at(s, y):
        k = curve1(s.R, y)
        w, zf, zb, e = k[..., 0], k[..., 1], k[..., 2], k[..., 3]
        zc = lerp(zb, zf, 0.45) if s.zc is None else np.full_like(w, s.zc)
        return w, zf, zb, e, zc
    def raw(s, th, y):
        th, y = np.broadcast_arrays(A(th, float), A(y, float))
        w, zf, zb, e, zc = s.at(y)
        c, q = np.cos(th), np.sin(th)
        x = w * np.sign(q) * np.abs(q) ** (2 / e)
        z = zc + np.where(c > 0, zf - zc, zc - zb) * np.sign(c) * np.abs(c) ** (2 / e)
        return np.stack([x, y, z], -1)
    def __call__(s, th, y, off=0.0):
        P = s.raw(th, y)
        if s.disp is not None or np.any(off):
            n = s.normal(th, y)
            d = off + (s.disp(A(th, float), A(y, float)) if s.disp is not None else 0)
            P = P + n * np.broadcast_to(A(d, float), P.shape[:-1])[..., None]
        return P
    def normal(s, th, y):
        e = 2e-3
        a = s.raw(A(th) + e, y) - s.raw(A(th) - e, y)
        b = s.raw(th, A(y) + e) - s.raw(th, A(y) - e)
        return norm(np.cross(a, b))
    def theta(s, x, y):
        """정면에서 본 가로 x에 해당하는 각"""
        w, zf, zb, e, zc = s.at(A(y, float))
        return np.sign(x) * np.arcsin(clamp(np.abs(x) / w, 0, 0.9999) ** (e / 2))
    def front(s, x, y, off=0.0):
        """정면 도면의 (x, y)를 겉면에 얹는다"""
        x, y = np.broadcast_arrays(A(x, float), A(y, float))
        return s(s.theta(x, y), y, off)
    def back(s, x, y, off=0.0):
        x, y = np.broadcast_arrays(A(x, float), A(y, float))
        return s(np.pi - s.theta(x, y), y, off)
    def frame(s, th, y, off=0.0):
        """(자리, 옆 X, 위 Y, 바깥 Z)"""
        p = s(A(th, float), A(y, float), off); z = s.normal(A(th, float), A(y, float))
        x = norm(np.cross((0, 1, 0), z)); return p, x, np.cross(z, x), z

def grid_normals(P, closed_u=False):
    P = A(P, float)
    if closed_u: du = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    else: du = np.gradient(P, axis=1)
    dv = np.gradient(P, axis=0)
    return norm(np.cross(du, dv))

def shell(P, th=0.006, N=None, closed_u=False, side=-1):
    """점 격자(행 v 아래→위 또는 위→아래, 열 u)를 두께 있는 천으로 만든다. 가장자리는 둥글다.
    side=-1이면 안쪽으로 두껍다. attr: ed 가장자리까지 거리, gu·gv 겉면 좌표(길이), back 안감"""
    P = A(P, float)
    nv, nu = P.shape[:2]
    N = grid_normals(P, closed_u) if N is None else N
    Q = P + N * th * side
    M = (P + Q) / 2
    r = th * 0.5
    du = np.linalg.norm(np.diff(np.concatenate([P, P[:, :1]], 1) if closed_u else P, axis=1), axis=2)
    U = np.concatenate([np.zeros((nv, 1)), np.cumsum(du, 1)], 1)
    dv = np.linalg.norm(np.diff(P, axis=0), axis=2)
    V = np.concatenate([np.zeros((1, nu)), np.cumsum(dv, 0)], 0)
    Vc = np.concatenate([V, V[:, :1]], 1) if closed_u else V
    tv0, tv1 = norm(P[0] - P[1]), norm(P[-1] - P[-2])
    def rows(X, side_edge):
        a = lerp(X[0], M[0], 0.35) + tv0 * r * 0.75; b = lerp(X[-1], M[-1], 0.35) + tv1 * r * 0.75
        return np.concatenate([(M[0] + tv0 * r)[None], a[None], X, b[None], (M[-1] + tv1 * r)[None]], 0)
    O, I = rows(P, 0), rows(Q, 0)
    ed_v = np.minimum(V, V[-1:] - V)
    if closed_u: ed = ed_v
    else: ed = np.minimum(ed_v, np.minimum(U, U[:, -1:] - U))
    pad = lambda X: np.concatenate([X[:1] * 0, X[:1] * 0, X, X[-1:] * 0, X[-1:] * 0], 0)
    padk = lambda X: np.concatenate([X[:1], X[:1], X, X[-1:], X[-1:]], 0)
    um, vm = U.mean(0), Vc.mean(1)
    vv = np.r_[vm[0] - th, vm[0] - th * 0.5, vm, vm[-1] + th * 0.5, vm[-1] + th]
    s_ = 1.0
    if closed_u:
        g1 = grid(O, closed_u=True, uv=(um, vv)); g2 = grid(I, closed_u=True, uv=(um + um[-1] + 0.02, vv)); g2.flip()
        g1.attr.update(ed=pad(ed).ravel(), gu=padk(U[:, :-1]).ravel(), gv=padk(V).ravel()); g2.attr.update(ed=pad(ed).ravel(), gu=padk(U[:, :-1]).ravel(), gv=padk(V).ravel(), back=np.ones(O.shape[0] * nu))
        m = join([g1, g2])
    else:
        tu0, tu1 = norm(O[:, 0] - O[:, 1]), norm(O[:, -1] - O[:, -2])
        MO = (O + I) / 2
        e0, e1 = MO[:, 0] + tu0 * r, MO[:, -1] + tu1 * r
        a0, a1 = lerp(O[:, 0], MO[:, 0], 0.35) + tu0 * r * 0.75, lerp(O[:, -1], MO[:, -1], 0.35) + tu1 * r * 0.75
        b0, b1 = lerp(I[:, 0], MO[:, 0], 0.35) + tu0 * r * 0.75, lerp(I[:, -1], MO[:, -1], 0.35) + tu1 * r * 0.75
        W = np.concatenate([e0[:, None], a0[:, None], O, a1[:, None], e1[:, None], b1[:, None], I[:, ::-1], b0[:, None]], 1)
        uu = np.r_[-th, -th * 0.5, um, um[-1] + th * 0.5, um[-1] + th, um[-1] + th * 1.5, um[-1] + th * 2 + (um[-1] - um[::-1]), 2 * um[-1] + th * 2.5, 2 * um[-1] + th * 3]
        m = grid(W, closed_u=True, uv=(uu, vv))
        z = np.zeros((O.shape[0], 1)); o = np.ones((O.shape[0], 1))
        E, GU, GV = pad(ed), padk(U), padk(V)
        m.attr['ed'] = np.concatenate([z, z, E, z, z, z, E[:, ::-1], z], 1).ravel()
        m.attr['gu'] = np.concatenate([GU[:, :1], GU[:, :1], GU, GU[:, -1:], GU[:, -1:], GU[:, -1:], GU[:, ::-1], GU[:, :1]], 1).ravel()
        m.attr['gv'] = np.concatenate([GV[:, :1], GV[:, :1], GV, GV[:, -1:], GV[:, -1:], GV[:, -1:], GV[:, ::-1], GV[:, :1]], 1).ravel()
        m.attr['back'] = np.concatenate([z, z, z.repeat(nu, 1), z, o * .5, o, o.repeat(nu, 1), o], 1).ravel()
    return weld(m, 2e-6)

def tess(ring, flip=False):
    """오목한 둘레도 막을 수 있는 면 (평면)"""
    from mathutils.geometry import tessellate_polygon
    ring = A(ring, float); t = A([list(x) for x in tessellate_polygon([[tuple(p) for p in ring]])], int)
    a, b, c = ring[t[:, 0]], ring[t[:, 1]], ring[t[:, 2]]; N = np.cross(b - a, c - a).sum(0); q = np.roll(ring, -1, 0); R = np.cross(ring - ring.mean(0), q - ring.mean(0)).sum(0)
    if N @ R < 0: t = t[:, ::-1]
    B = basis(R); p2 = ring @ B[:, :2]; p2 -= p2.min(0); f = np.c_[t, t[:, 2]]
    m = Mesh(ring, f, p2[f]); return m.flip() if flip else m
def slab(poly, d, r=0.004, n=4, back=True, dome=0.0, concave=False):
    """평면 외곽선을 두께 d로 밀어내고 앞 모서리를 r로 굴린다 (xy 평면, +z 앞). 오목한 모양은 concave"""
    P = A(poly, float)
    ar = 0.5 * (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum()
    if ar < 0: P = P[::-1]
    c = P.mean(0)
    a_, b_ = norm(P - np.roll(P, 1, 0)), norm(np.roll(P, -1, 0) - P)
    nn = lambda e: np.stack([e[:, 1], -e[:, 0]], 1)
    bis = nn(a_) + nn(b_); bis = norm(bis)
    rows = [(0.0, 0.0), (0.0, max(d - r, d * 0.3))]
    for k in range(1, n + 1):
        t = k / n * math.pi / 2
        rows.append((r * (1 - math.cos(t)), d - r + r * math.sin(t)))
    Q = [np.c_[P - bis * i, np.full(len(P), z)] for i, z in rows]
    if dome:
        last = P - bis * r
        for k in (0.75, 0.5, 0.25): Q.append(np.c_[c + (last - c) * k, np.full(len(P), d + dome * (1 - k * k))])
    g = grid(np.stack(Q), closed_u=True)
    out = [g, tess(Q[-1]) if concave else fan(Q[-1], (c[0], c[1], d + dome))]
    if back: out.append(tess(Q[0], flip=True) if concave else fan(Q[0], (c[0], c[1], 0.0), flip=True))
    return weld(join(out))

def place(m, p, x, y, z): return m.xf(np.stack([x, y, z], 1), p)

def rivets(pts, z, r=0.004, h=0.0025, n=10):
    return join([button(p, zz, r, h, n, rim=False) for p, zz in zip(pts, np.broadcast_to(z, (len(pts), 3)))])

def wrinkle(p, lines, amp=0.003, width=0.006):
    """주름 능선. lines: [(시작 3차원, 끝 3차원, 세기, 너비)]. 양쪽이 살짝 꺼진 둔덕"""
    d = np.zeros(len(p))
    for ln in lines:
        a, b = A(ln[0], float), A(ln[1], float); k = ln[2] if len(ln) > 2 else 1.0; w = (ln[3] if len(ln) > 3 else 1.0) * width
        ab = b - a; t = (p - a) @ ab / max(ab @ ab, 1e-12)
        q = np.linalg.norm(p - a - clamp(t)[:, None] * ab, axis=1)
        fade = smooth(-0.15, 0.25, t) * smooth(1.15, 0.7, t)
        x = q / w
        d += amp * k * fade * (np.exp(-x * x) * 1.25 - 0.45 * np.exp(-(x / 2.2) ** 2))
    return d

def components(m, eps=2e-5):
    """이어진 덩어리 번호 (정점마다). 같은 자리의 정점은 이어진 것으로 본다"""
    key = np.round(m.v / eps).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    f = inv[m.f]; lab = np.arange(inv.max() + 1)
    while True:
        a = lab[f].min(1); new = lab.copy()
        for i in range(4): np.minimum.at(new, f[:, i], a)
        new = new[new]
        if (new == lab).all(): break
        lab = new
    _, c = np.unique(lab, return_inverse=True)
    return c.ravel()[inv]
def volumes(m, c):
    """덩어리마다 부호 있는 부피. 음수면 안팎이 뒤집혔다 (막히지 않은 것은 가운데를 기준으로 어림한다)"""
    k = c[m.f[:, 0]]; n = c.max() + 1
    cen = np.stack([np.bincount(c, m.v[:, i], n) for i in range(3)], 1) / np.maximum(np.bincount(c, minlength=n), 1)[:, None]
    a, b, d, e = (m.v[m.f[:, i]] - cen[k] for i in range(4))
    v = (np.cross(a, b) * d).sum(1) + (np.cross(a, d) * e).sum(1)
    return np.bincount(k, v, n) / 6, np.bincount(k, minlength=n), cen
def orient(m):
    """안팎이 뒤집힌 덩어리를 바로잡는다"""
    c = components(m); v, _, _ = volumes(m, c); bad = v[c[m.f[:, 0]]] < 0
    if bad.any():
        k = m.copy(); k.f = m.f[bad]; k.uv = None if m.uv is None else m.uv[bad]; k.flip()
        m.f[bad] = k.f
        if m.uv is not None: m.uv[bad] = k.uv
    if m.n is not None:
        a, b, d, e = (m.v[m.f[:, i]] for i in range(4)); fn = np.cross(d - a, e - b)
        s = np.bincount(c[m.f[:, 0]], (fn * m.n[m.f].mean(1)).sum(1), c.max() + 1); m.n[s[c] < 0] *= -1
    return m

def sharp(m, deg=35):
    """각이 deg도보다 크게 꺾이는 모서리에서 정점을 갈라 날카롭게 한다"""
    f = m.f; a, b, c, d = (m.v[f[:, i]] for i in range(4)); fn = np.cross(c - a, d - b); ar = np.linalg.norm(fn, axis=1); fn = norm(fn)
    key = np.round(m.v * 50000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    use = [[] for _ in range(inv.max() + 1)]
    for i, q in enumerate(f):
        for v in set(q): use[inv[v]].append(i)
    cs = math.cos(math.radians(deg)); nv, nn, nf, src = [], [], f.copy(), []; memo = {}
    for i, q in enumerate(f):
        for k, v in enumerate(q):
            g = tuple(j for j in use[inv[v]] if fn[i] @ fn[j] > cs); u = memo.get((v, g))
            if u is None:
                memo[(v, g)] = u = len(nv); nv.append(m.v[v]); nn.append(norm((fn[list(g)] * ar[list(g)][:, None]).sum(0))); src.append(v)
            nf[i, k] = u
    r = Mesh(A(nv), nf, m.uv, A(nn)); r.attr = {k: x[src] for k, x in m.attr.items()}; r.w = {k: x[src] for k, x in m.w.items()}
    return r
