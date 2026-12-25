"""피페: 노래하는 호두나무 오르간. 장식은 도면의 놋쇠 부분을 따라 떠서(trace) 돋을새김으로 붙인다.
도면 ref/pippe_turn.png의 옆모습은 앞이 왼쪽이다. 가로 자리 g는 z = .05 - g로 옮긴다"""
import os
from kit import *
from machine import *
from atlas import Part
from paint import *

HEIGHT = 2.95
RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref').replace('\\', '/') + '/'
U, BY, CX, ZC = 402.5, 1370.0, dict(F=399.7, S=1000.0, B=1627.0), .05
_pic = {}
def pic():
    if not _pic: _pic['a'] = load(RD + 'pippe_turn.png')[::-1, :, :3].astype(F4); _pic['h'] = hsv(_pic['a'])
    return _pic['a'], _pic['h']

# ───────────────────────── 도면에서 장식의 외곽선 뜨기 ─────────────────────────
GOLD = lambda h, s, v: (h > 28.5) & (h < 58) & (s > .26) & (v > .36)
GLASS = lambda h, s, v: (h > 30) & (h < 60) & (s < .62) & (v > .84)
def contours(F, lv=.5):
    """값 lv를 지나는 닫힌 선들 (칸마다 이어 붙인다)"""
    F = np.pad(F, 1); B = F > lv; at = lambda a, b: (lv - a) / (b - a); nb = {}
    q = B[:-1, :-1] * 8 + B[:-1, 1:] * 4 + B[1:, 1:] * 2 + B[1:, :-1] * 1; PAIR = {1: 'LD', 2: 'DR', 3: 'LR', 4: 'TR', 5: 'TLDR', 6: 'TD', 7: 'TL', 8: 'TL', 9: 'TD', 10: 'TRLD', 11: 'TR', 12: 'LR', 13: 'DR', 14: 'LD'}
    for i, j in zip(*np.nonzero((q > 0) & (q < 15))):
        k = PAIR[int(q[i, j])]; e = {'T': (0, i, j), 'D': (0, i + 1, j), 'L': (1, i, j), 'R': (1, i, j + 1)}
        for a, b in zip(k[::2], k[1::2]): nb.setdefault(e[a], []).append(e[b]); nb.setdefault(e[b], []).append(e[a])
    pt = lambda e: (e[2] + at(F[e[1], e[2]], F[e[1], e[2] + 1]), e[1]) if e[0] == 0 else (e[2], e[1] + at(F[e[1], e[2]], F[e[1] + 1, e[2]]))
    out = []
    while nb:
        s0 = c = next(iter(nb)); path = []
        while c in nb:
            n = nb.pop(c); path.append(pt(c)); c = next((x for x in n if x in nb), None)
            if c is None: break
        if len(path) > 5: out.append(A(path) - 1)
    return out
def trace(view, box, cls=GOLD, close=3, grow=1.2, step=.0048, least=.0004, soft=1, hole=.00022, cut=None, plus=None):
    """도면의 한 자리에서 재질 cls가 차지한 모양들. 돌려주는 값: [(바깥 선, [구멍들])], 좌표는 (보는 방향의 가로, 높이)"""
    a, (h, s, v) = pic(); cx = CX[view]; x0, x1, y0, y1 = box; m = 14
    L, R, T, D = int(cx + x0 * U) - m, int(cx + x1 * U) + m, int(BY - y1 * U) - m, int(BY - y0 * U) + m; sl = (slice(T, D), slice(L, R))
    M = cls(h[sl], s[sl], v[sl]); X = (np.arange(L, R) + .5 - cx) / U; Y = (BY - np.arange(T, D) - .5) / U; XX, YY = np.meshgrid(X, Y); M &= (XX > x0) & (XX < x1) & (YY > y0) & (YY < y1)
    if cut is not None: M &= ~cut(XX, YY)
    if plus is not None: M |= plus(XX, YY)
    M = ero(M, 1) | (M & (box_sum(M, 2) > 11)); M = ero(dil(M, close), close) if close else M; F = M.astype(F4)
    for _ in range(soft): F = blur(F, 1)
    lv = .5; G = F if not grow else None
    if grow:      # 먹선의 절반까지 넓힌다
        d = dist(M); G = 1 / (1 + np.exp(np.clip((d - grow) * 2.2, -30, 30)))
        for _ in range(soft): G = blur(G.astype(F4), 1)
    P = [np.stack([(p[:, 0] + L + .5 - cx) / U, (BY - p[:, 1] - T - .5) / U], 1) for p in contours(G, lv)]; ar = lambda p: abs(.5 * (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum())
    P = sorted([p for p in P if ar(p) > hole], key=ar, reverse=True); out = []
    for p in P:
        d = [i for i, (o, _) in enumerate(out) if inside(p[:1], o)[0]]; n = max(int(np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1).sum() / step), 8); q = resample(p, n, True)[:, :2]
        if d and sum(inside(p[:1], h)[0] for h in out[d[-1]][1]) == 0: out[d[-1]][1].append(q)
        elif ar(p) > least: out.append((q, []))
    return out
def box_sum(m, r):
    a = np.pad(m.astype(np.int32), ((r + 1, r), (0, 0))).cumsum(0); a = a[2 * r + 1:] - a[:-2 * r - 1]; a = np.pad(a, ((0, 0), (r + 1, r))).cumsum(1); return a[:, 2 * r + 1:] - a[:, :-2 * r - 1]
def dist(M, n=6):
    """덩어리 밖으로 떨어진 화소 수 (가까운 곳만). 안쪽은 음수"""
    d = np.full(M.shape, float(n)); d[M] = -float(n)
    Y, X = np.mgrid[-n:n + 1, -n:n + 1]; R = np.hypot(X, Y); o = np.argsort(R.ravel()); P = np.pad(M, n)
    for k in o:
        r = R.ravel()[k]
        if r == 0 or r > n: continue
        y, x = divmod(int(k), 2 * n + 1); q = P[y:y + M.shape[0], x:x + M.shape[1]]; hit = q & ~M & (d >= n); d[hit] = r - .5; hit = ~q & M & (d <= -n); d[hit] = .5 - r
    return d

# ───────────────────────── 모난 덩어리 ─────────────────────────
I3, UP = np.eye(3), A((0, 1.0, 0))
SIDE = np.stack([A((0, 0, -1.0)), UP, A((1.0, 0, 0))], 1)       # (g, 높이, 바깥) → 왼쪽 옆면
BACK = np.stack([A((-1.0, 0, 0)), UP, A((0, 0, -1.0))], 1)      # (뒤에서 본 가로, 높이, 뒤) → 뒷면
TOP = np.stack([Z1, A((1.0, 0, 0)), UP], 1)                     # (앞, 가로, 위)
def zg(g): return ZC - A(g, float)
def chamfer(P, r, s=.010, closed=True):
    """꺾인 꼭짓점을 둥글려 깎은 선, 점마다 가장 가까운 모서리까지의 거리, 바깥으로 1만큼 미는 벡터(모서리 둘레의 점은 함께 움직인다). 열린 선은 양끝 점을 뺀다"""
    P = A(P, float); n = len(P); out, mid, own = [], [], []; N = ring_n(P) if closed else P * 0
    for i in range(n) if closed else range(1, n - 1):
        p, a, b = P[i], P[i - 1] - P[i], P[(i + 1) % n] - P[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; k0 = len(out)
        if -(a @ b) > .87: out.append(p)
        else:
            k = min(r, la * .30, lb * .30); mid.append(p + (a + b) * k * .30)
            if la > 3.2 * k: out.append(p + a * min(k + s, la * .46))
            out += [p + a * k, mid[-1], p + b * k]
            if lb > 3.2 * k: out.append(p + b * min(k + s, lb * .46))
        own += [i] * (len(out) - k0)
    Q = A(out); return Q, (np.linalg.norm(Q[:, None] - A(mid)[None], axis=2).min(1) if mid else np.full(len(Q), 1.0)), N[own]
def ring_n(P):
    """둘레의 점마다 바깥으로 1만큼 미는 벡터 (모서리는 마이터)"""
    a, b = norm(P - np.roll(P, 1, 0)), norm(np.roll(P, -1, 0) - P); nn = lambda e: np.stack([e[:, 1], -e[:, 0]], 1); m = norm(nn(a) + nn(b)); return m / np.maximum((m * nn(a)).sum(1), .55)[:, None]
def ccw(P): P = A(P, float); return P if (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum() > 0 else P[::-1]
def fill(ring, e, flip=False):
    """둘레를 막는 면 (오목해도, 한 줄로 늘어선 점이 있어도, 조금 엇갈려도 된다). e: 점마다의 ed"""
    from mathutils.geometry import delaunay_2d_cdt
    c = ring.mean(0); B = basis(np.cross(ring - c, np.roll(ring, -1, 0) - c).sum(0)); p = (ring - c) @ B[:, :2]; f = delaunay_2d_cdt([tuple(map(float, x)) for x in p], [], [list(range(len(p)))], 1, 1e-9); p2 = A([(x.x, x.y) for x in f[0]]); t = A([list(x) for x in f[2]], int); o = [x[0] if x else -1 for x in f[3]]
    v = np.stack([ring[i] if i >= 0 else c + B[:, :2] @ q for i, q in zip(o, p2)]); a, b, d = p2[t[:, 0]], p2[t[:, 1]], p2[t[:, 2]]; k = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0; t[k] = t[k][:, ::-1]
    f = np.c_[t, t[:, 2]]; m = Mesh(v, f, (p2 - p2.min(0))[f]); m.attr['ed'] = A([e[i] if i >= 0 else np.max(e) for i in o], float); return m.flip() if flip else m
def stack(poly, prof, r=.005, s=.010, R=I3, t=(0, 0, 0), cap=(1, 1), rc=None):
    """다각형을 쌓은 덩어리. prof: [(안으로 들인 만큼, 높이)] 아래에서 위로. attr ed: 모서리까지의 거리"""
    P = ccw(poly); P, ec, N = chamfer(P, r if rc is None else rc, s); e = np.roll(P, -1, 0); hv = min((P[:, 0] * e[:, 1] - e[:, 0] * P[:, 1]).sum() / np.linalg.norm(e - P, axis=1).sum(), .2)      # hv: 폭의 반쯤
    q = A(prof, float); q, ez, _ = chamfer(np.vstack([q[0] + (hv, 0), q, q[-1] + (hv, 0)]), r, s, False)
    Q = np.stack([np.c_[P - N * i, np.full(len(P), z)] for i, z in q]); wall = np.abs(np.gradient(q[:, 1])) > 1e-6; E = np.where(wall[:, None], np.minimum(ez[:, None], ec[None]), ez[:, None]); g = grid(Q, closed_u=True); g.attr['ed'] = E.ravel(); out = [g]
    for k, i, f in ((cap[0], 0, True), (cap[1], -1, False)):
        if k: out.append(fill(Q[i], E[i], f))
    return weld(join(out)).xf(R, A(t, float))
def ext(poly, d, r=.005, R=I3, t=(0, 0, 0), **k): return stack(poly, [(0, 0), (0, d)], r, R=R, t=t, **k)
def bx(x0, x1, y0, y1, z0, z1, r=.006, ax='y', **k):
    """모를 깎은 상자"""
    if ax == 'y': return ext([(z0, x0), (z1, x0), (z1, x1), (z0, x1)], y1 - y0, r, TOP, (0, y0, 0), **k)
    if ax == 'z': return ext([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z1 - z0, r, I3, (0, 0, z0), **k)
    return ext([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x1 - x0, r, np.stack([UP, Z1, A((1.0, 0, 0))], 1), (x0, 0, 0), **k)
def loft(Q, E=None, cap=(1, 1)):
    """단면들을 잇는다. Q [단면, 점, 3], E 모서리까지의 거리"""
    Q = A(Q, float); E = np.full(Q.shape[:2], 1.0) if E is None else np.broadcast_to(E, Q.shape[:2])
    for i in [i for i in (0, 1) if cap[i]]:      # 끝의 먹선이 길게 번지지 않게 곁에 줄을 더한다
        o = slice(None, None, 1 - 2 * i); q, e = Q[o], E[o]; l = np.linalg.norm((q[1] - q[0]).mean(0)); t = [x / l for x in (.0045, .0115) if x < l * .6]; Q, E = (np.stack([x[0], *[lerp(x[0], x[1], k) for k in t], *x[1:]])[o] for x in (q, e))
    g = grid(Q, closed_u=True); L = np.linalg.norm(np.diff(Q.mean(1), axis=0), axis=1); l = np.r_[0, np.cumsum(L)]; k = np.minimum(l if cap[0] else l * 0 + 9, l[-1] - l if cap[1] else 9.0); g.attr['ed'] = np.minimum(E, k[:, None]).ravel(); out = [g]
    for on, i, f in ((cap[0], 0, True), (cap[1], -1, False)):
        if on: out.append(fill(Q[i], np.full(len(Q[i]), .02), f))
    return join(out)
def band(P, N, w, th, r=.004, s=.008, gv=(), cap=(1, 1)):
    """길을 따라가는 네모난 띠. P 밑면의 가운데, N 바깥, w 반너비, th 두께, gv: 골을 파는 자리(반너비의 배수)"""
    P = A(P, float); n = len(P); N = np.broadcast_to(A(N, float), P.shape); T = norm(np.gradient(P, axis=0)); N = norm(N - T * (N * T).sum(1, keepdims=True)); X = np.cross(N, T); w, th = np.broadcast_to(w, n), np.broadcast_to(th, n); Q, E = [], []
    for i in range(n):
        a, b = w[i], th[i]; top = [(a, b)]
        for g in sorted([x for v in gv for x in (v, -v)], reverse=True): top += [(a * g + .0035, b), (a * g, b - .0035), (a * g - .0035, b)]
        q = [(-a, 0), (a, 0)] + top + [(-a, b)]; out, e = [], []
        for j, p in enumerate(q):
            if 3 <= j <= len(q) - 2: out.append(p); e.append((.0040, 0, .0040)[(j - 3) % 3]); continue
            p, u, v = A(p), A(q[j - 1]) - p, A(q[(j + 1) % len(q)]) - p; u, v = u / np.linalg.norm(u), v / np.linalg.norm(v); k = min(r, a * .4, b * .4); m = min(k + s, a * .8, b * .48); out += [p + u * m, p + u * k, p + (u + v) * k * .30, p + v * k, p + v * m]; e += [m, k * .78, 0, k * .78, m]
        Q.append(P[i] + np.outer(A(out)[:, 0], X[i]) + np.outer(A(out)[:, 1], N[i])); E.append(e)
    return loft(np.stack(Q), A(E), cap)
def miter(m, d, k=20):
    """띠의 첫머리를 가운데(x=0) 면에 맞춰 비스듬히 자른다. d 길의 방향, k 단면의 점 수"""
    m.v[:k] -= A((*d, 0.0))[None, :3] * (m.v[:k, :1] / d[0]); return m
def curve(pts, n=24): return spline(np.c_[A(pts, float), np.zeros(len(pts))] if len(pts[0]) == 2 else pts, n)
def drop(m, *dirs, k=.9):
    """보이지 않는 쪽을 보는 면을 버린다"""
    a, b, c, d = (m.v[m.f[:, i]] for i in range(4)); n = norm(np.cross(c - a, d - b)); ok = np.all([n @ norm(A(q, float)) < k for q in dirs], 0); u, j = np.unique(m.f[ok], return_inverse=True); r = Mesh(m.v[u], j.reshape(-1, 4), m.uv[ok]); r.attr = {k_: x[u] for k_, x in m.attr.items()}; return r
def pill(a, b, wa, wb=None, n=9):
    """두 점을 잇는 끝이 둥근 막대의 외곽선"""
    a, b = A(a, float), A(b, float); wb = wa if wb is None else wb; h = math.atan2(*(b - a)[::-1]); t = np.linspace(-math.pi / 2, math.pi / 2, n); f = lambda c, w, o: c + w * np.stack([np.cos(t + h + o), np.sin(t + h + o)], 1); return np.vstack([f(b, wb, 0), f(a, wa, math.pi)])
def relief(view, box, fn, th=.007, dome=.008, w=.014, h=.0075, r=.0034, off=-.0006, flip=False, sel=None, cls=GOLD, **k):
    """도면에서 뜬 장식을 겉면 fn(가로, 높이) 위에 돋운다. 폭이 넓은 곳일수록 도톰하다"""
    out = []
    for o, hs in trace(view, box, cls, **k):
        if sel and not sel(o.mean(0), o): continue
        out.append(puff(fn, o, hs, th, dome, w, h, r, off, flip))
    return out
def puff(fn, o, hs=(), th=.007, dome=.008, w=.014, h=.0075, r=.0034, off=-.0006, flip=False, back=False):
    lift = lambda a, b: dome * smooth(0, w, np.min([seg_dist(np.stack([a, b], 1), q) for q in [o, *hs]], 0)); return tile(fn, o, th, off, h, r, lift, flip, back, holes=hs, keep=bool(len(hs)))
def ride(p, q):
    """점에서 닫힌 선 q까지의 거리와, 가장 가까운 자리까지 선을 따라 잰 길이"""
    d, t = np.full(len(p), 1e9), np.zeros(len(p)); l = 0.0
    for a, b in zip(q, np.roll(q, -1, 0)):
        n = np.linalg.norm(b - a)
        if n < 1e-9: continue
        u = clamp((p - a) @ (b - a) / n ** 2); e = np.linalg.norm(p - a - u[:, None] * (b - a), axis=1); k = e < d; d[k] = e[k]; t[k] = l + u[k] * n; l += n
    return d, t, l
def tile(fn, poly, th, off=0.0, h=.010, r=None, lift=None, flip=False, back=False, holes=(), keep=False, s=1.35):
    """panel과 같지만 옆벽을 외곽선을 따라 길게 따로 펼친다: 먹선과 닳은 빛이 톱니 없이 곧다. ed: 밑선에서 겉을 따라 잰 거리"""
    r = min(th, .004) if r is None else r; m = panel(fn, poly, th, off, h, r, lift, flip, back, holes=holes, keep=keep); ed = m.attr['ed']; p = np.stack([m.attr['pa'], m.attr['pb']], 1); bk = m.attr.get('back', ed * 0) > .5
    k = [0, .3 * r, r]; a1 = math.hypot(.3 * r, .714 * th); arc = [0, a1, a1 + math.hypot(.7 * r, .286 * th)]; E = ed[m.f]; w = np.nonzero((E.min(1) < r * .9) & (E.max(1) < r * 1.02) & ~bk[m.f].any(1))[0]; L = [A(q, float) for q in (poly, *holes)]; c = p[m.f[w]].mean(1); own = np.argmin([ride(c, q)[0] for q in L], 0)
    for j, q in enumerate(L):
        i = w[own == j]
        if len(i): f = m.f[i]; _, t, l = ride(p[f].reshape(-1, 2), q); t = t.reshape(-1, 4); t += l * ((np.ptp(t, axis=1) > l / 2)[:, None] & (t < l / 2)); m.uv[i] = np.stack([t + 90 + 9 * j, np.interp(ed[f], k, arc) * s], -1)
    m.attr['ed'] = np.where(bk, ed, np.where(ed < r, np.interp(ed, k, arc), ed - r + arc[2])); m.attr['gd'] = ed; return m
lathed = turned
def turned(prof, c, z, n=40, deg=None):
    """회전체. 큰 것은 꺾인 자리를 찾아 곁에 줄을 더하고 거기까지의 거리(ed)를 적는다"""
    q = A(prof, float)
    if q[:, 0].max() < .0125: return lathed(prof, c, z, n, deg)
    d = np.diff(q, axis=0); L = np.linalg.norm(d, axis=1); t = np.r_[0, np.cumsum(L)]; h = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); b = np.r_[0, np.degrees(np.diff(h)), 0]; C, i = [], 1
    while i < len(q) - 1:
        j = i
        while j + 1 < len(q) - 1 and abs(b[j + 1]) > 18 and abs(b[i]) > 18 and b[i] * b[j + 1] > 0 and L[j] < .0075: j += 1
        if abs(b[i:j + 1].sum()) > 42: C.append(np.average(t[i:j + 1], weights=np.abs(b[i:j + 1])))
        i = j + 1
    if not C: return lathed(prof, c, z, n, deg)
    x = list(t)
    for u in [v for c_ in C for v in (c_, c_ - .0045, c_ + .0045, c_ - .0115, c_ + .0115)]:
        if 0 < u < t[-1] and np.min(np.abs(A(x) - u)) > .0016: x.append(u)
    x = np.sort(x); e = np.abs(x[:, None] - A(C)[None]).min(1); m = lathed(np.stack([np.interp(x, t, q[:, 0]), np.interp(x, t, q[:, 1])], 1), c, z, n, deg); w = A(z, float) / np.linalg.norm(z); v = m.v - A(c, float); y = v @ w; R = np.linalg.norm(v - y[:, None] * w, axis=1); P = np.stack([np.interp(x, t, q[:, 0]), np.interp(x, t, q[:, 1])], 1); m.attr['ed'] = e[np.argmin((R[:, None] - P[None, :, 0]) ** 2 + (y[:, None] - P[None, :, 1]) ** 2, 1)]; return m
st = lambda *a: np.stack(np.broadcast_arrays(*[A(x, float) for x in a]), -1)
def front(z): return lambda a, b: st(a, b, z)
def side(x): return lambda a, b: st(x, b, zg(a))
def rear(z): return lambda a, b: st(-A(a, float), b, z)
def sym(P):
    """오른쪽 절반의 외곽선에 왼쪽 짝을 이어 붙인다"""
    q = np.vstack([P, A(P, float)[::-1] * (-1, 1)]); return q[np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1e-7]

BAG = {}
def add(mat, *ms, node='pippe', mir=0, dens=1.0):
    """조각을 재질, 마디, 좌우 짝마다 모은다"""
    for m in ms: BAG.setdefault((node, mat, mir, dens), []).extend(m if isinstance(m, (list, tuple)) else [m])

# ───────────────────────── 겉면 ─────────────────────────
RF = .805                                                   # 얼굴이 앞으로 부푼 원통의 반지름
FZ = [(1.0, .320), (1.75, .320), (1.90, .310), (2.0, .295), (2.1, .272), (2.2, .260), (2.5, .250)]
sag = lambda x: RF - np.sqrt(np.maximum(RF * RF - A(x, float) ** 2, .01))
def face(x, y, o=0.0):
    """얼굴판. 정면에서 본 (가로, 높이) → 점"""
    x, y = np.broadcast_arrays(A(x, float), A(y, float)); return st(x, y, curve1(FZ, y) - sag(x) + o)
def face_n(x): a = np.arcsin(A(x, float) / RF); return st(np.sin(a), 0 * a, np.cos(a))
vault = lambda x: 2.135 - .676 + np.sqrt(.676 ** 2 - A(x, float) ** 2)
ARCH = [(.0745, 2.1600), (.100, 2.1470), (.125, 2.1340), (.15, 2.1240), (.20, 2.1040), (.25, 2.0815), (.30, 2.0565), (.35, 2.0240), (.40, 1.9820), (.445, 1.9360)]     # 이마를 두르는 나무 테의 가운데
GILT = [(.030, 2.0895), (.10, 2.0890), (.15, 2.081), (.20, 2.068), (.25, 2.046), (.30, 2.018), (.35, 1.977), (.39, 1.928), (.414, 1.892)]
YAW = math.asin(.239 / RF); EYE = face(.239, 1.732); YB_ = math.asin(.240 / RF); BROW = face(.240, 1.915)
LID, KEY, FOOT = A((0, 1.523, .232)), A((0, 1.460, .200)), 1.84
BN, BD = A((-.24, .90, .02)), norm(A((.765, 0, -.644))); BP = np.cross(BD, UP)      # 풀무: 좁은 끝, 길이 방향, 가로 방향
COG = A((-.410, 1.190, -.4300))
MX = A((-1.0, 1, 1))
NODES = {'pippe': (A((0, 1.20, 0)), I3), 'lid': (LID, I3), 'keys': (KEY, I3), 'browL': (BROW, rot('y', YB_)), 'browR': (BROW * MX, rot('y', -YB_)), 'eyeL': (EYE, rot('y', YAW)), 'eyeR': (EYE * MX, rot('y', -YAW)),
         'pipeM': (A((0, FOOT, float(zg(.358)))), I3), 'pipeL': (A((.40, FOOT, float(zg(.370)))), I3), 'pipeR': (A((-.40, FOOT, float(zg(.370)))), I3), 'bellows': (BN, np.stack([BD, UP, BP], 1)), 'cogB': (COG, I3)}

# ───────────────────────── 아래: 굽도리, 장, 발판 ─────────────────────────
def corner(x, y, sx, sy, z, k=1.0):
    """문틀 귀의 놋쇠 조각과 못"""
    q = A([(0, 0), (.0530, 0), (.0500, -.0165), (.0455, -.0275), (.0420, -.0365), (.0350, -.0460), (.0270, -.0505), (.0185, -.0520), (.0155, -.0580), (0, -.0600)]) * k; o = q * (sx, sy) + (x, y); return [ext(outline(o, .006), .0065, .0022, s=.004, t=(0, 0, z), cap=(0, 1)), turned([(.0105 * k, 0), (.0105 * k, .003), (.0075 * k, .0058), (0, .0066)], (x + sx * .0210 * k, y - sy * .0240 * k, z + .006), Z1, 16)]
def frame(x0, x1, y0, y1, w, z, d=.0085):
    """네모 틀 (가로대 둘, 세로대 둘)"""
    o = dict(r=.0026, s=.004); return [drop(bx(x0, x1, y1 - w, y1, z, z + d, ax='z', **o), (0, 0, -1)), drop(bx(x0, x1, y0, y0 + w, z, z + d, ax='z', **o), (0, 0, -1)), drop(bx(x0, x0 + w, y0, y1, z, z + d - .0006, ax='z', **o), (0, 0, -1)), drop(bx(x1 - w, x1, y0, y1, z, z + d - .0006, ax='z', **o), (0, 0, -1))]
def cabinet():
    # 굽도리: 앞의 두 귀가 조금 나온다
    foot = [(z, x) for x, z in [(-.65, -.392), (-.65, .352), (-.500, .352), (-.484, .336), (.484, .336), (.500, .352), (.65, .352), (.65, -.392)]]; add('woodx', stack(foot, [(0, .130), (0, .208), (.021, .233), (.034, .240)], .005, .034, R=TOP, cap=(0, 0))); add('woodx', drop(stack(foot, [(.0035, .1310), (.0035, .1410)], .002, R=TOP, cap=(1, 0)), UP), dens=.35)
    # 발: 놋쇠 공 넷
    f = [(0, 0), (.040, .0005), (.066, .013), (.0795, .036), (.083, .058), (.079, .081), (.066, .100), (.054, .107), (.0535, .131), (0, .132)]
    add('gold', *[turned(spline(np.c_[A(f[:8], float), np.zeros(8)], 22)[:, :2].tolist() + [(.0545, .109), (.0545, .131), (0, .132)], (.553, 0, z), UP, 32) for z in (.246, -.280)], mir=1)
    # 장: 앞판, 옆판, 뒤판
    add('woody', drop(bx(-.525, .525, .232, .796, .240, .278, ax='z'), (0, 0, -1), UP, (0, -1, 0)), drop(ext([(x, y) for x, y in ((-.1505, .284), (.1505, .284), (.1505, .7465), (-.1505, .7465))], .014, .0045, t=(0, 0, .276)), (0, 0, -1)))
    add('woody', drop(bx(.2015, .4735, .284, .7465, .276, .290, .0045, ax='z'), (0, 0, -1)), mir=1)
    add('gold', *frame(-.1475, .1475, .2885, .742, .0155, .2895), *[m for x, y, a, b in ((-.1475, .742, 1, 1), (.1475, .742, -1, 1), (-.1475, .2885, 1, -1), (.1475, .2885, -1, -1)) for m in corner(x, y, a, b, .2905)])
    add('gold', *frame(.2055, .4695, .2885, .742, .0155, .2895), *corner(.2055, .742, 1, 1, .2905), *corner(.2055, .2885, 1, -1, .2905), mir=1)
    lo = lambda h, s, v: (h > 27) & (h < 58) & (s > .30) & (v > .26)
    add('gold', *relief('F', (.300, .4525, .565, .7215), front(.290), .006, .007, .011, cls=lo, close=2, least=.0006, cut=lambda x, y: (x > .4505) | (y > .7205)), *relief('F', (.300, .4525, .3085, .458), front(.290), .006, .007, .011, close=2, least=.0006, cut=lambda x, y: (x > .4505) | (y < .309)), mir=1)
    add('gold', *relief('F', (-.105, .105, .375, .655), front(.290), .008, .009, .017)); t = np.arange(40) / 40 * TAU
    add('gold', sweep(np.stack([np.cos(t) * .0335, .5155 + np.sin(t) * .0545, np.full(40, .3065)], 1), .0052, n=8, closed=True), turned([(1.0, -.4), (.985, .10), (.90, .42), (.72, .70), (.45, .90), (0, 1.0)], (0, 0, 0), Z1, 32).xf(np.diag([.0290, .0480, .0230]), (0, .5155, .3040)))
    add('gold', turned([(.0190, -.002), (.0190, .004), (.0115, .007), (.0110, .012), (.0190, .017), (.0262, .026), (.0280, .036), (.0255, .047), (.0165, .0565), (0, .0605)], (.2525, .5135, .290), Z1, 28), mir=1)
    add('woody', drop(bx(.590, .6165, .232, .796, -.374, .262), (-1, 0, 0), UP, (0, -1, 0)), drop(bx(.549, .6195, .208, .796, -.3835, -.345), UP, (0, -1, 0), (0, 0, 1)), mir=1)
    add('gold', *[m.xf(SIDE, (.6155, 0, ZC)) for m in frame(-.1840, .3560, .2450, .7625, .0175, 0, .0070)], *relief('S', (-.195, .362, .222, .780), side(.6155), .0085, .004, .010, h=.009, close=4, least=.0008, cut=lambda x, y: (np.abs(x - .083) < .1450) | (np.abs(y - .5025) < .1330)), *[turned([(.0095, 0), (.0095, .003), (.0065, .0055), (0, .0062)], (.6255, y, zg(g)), (1, 0, 0), 14) for g, y in ((-.1605, .7435), (.326, .743), (-.1605, .2615), (.327, .262))], mir=1)
    add('woodx', drop(bx(-.555, .555, .218, .796, -.3735, -.350), (0, 0, 1), UP, (0, -1, 0)))
    for b in ((-.549, -.400, .640, .792), (-.549, -.400, .2365, .385)): add('gold', *relief('B', b, rear(-.3730), .0065, .003, .010, close=4), mir=1)
    # 기둥: 우묵한 판, 물결 까치발, 놋쇠 굽
    add('woody', drop(bx(.522, .6185, .232, .796, .245, .3045, ax='z'), (0, 0, -1), UP, (0, -1, 0)), *[drop(bx(*b, .3035, z, .0030, ax='z', s=.005), (0, 0, -1)) for *b, z in ((.5245, .6160, .5385, .5750, .3120), (.5245, .6160, .3000, .3315, .3120), (.5245, .5445, .3300, .5400, .3114), (.5915, .6160, .3300, .5400, .3114))], mir=1)
    add('gold', *[ext([(-.250, .2335), (-.2865, .2335), (-.2895, .258), (-.2835, .276), (-.2700, .2955), (-.2610, .3040), (-.250, .3040)], .0236, .0035, SIDE, (.5215 + i * .0242, 0, ZC), s=.004) for i in range(4)], mir=1)
    c, k = ((-.4185, .7475), .0465), ((-.2705, .5905), .0325); roll = lambda c, r, x0, x1: turned([(0, x0), (r - .006, x0), (r, x0 + .006), (r, x0 + .013), (r - .003, x0 + .0155), (r - .0005, x0 + .018), (r - .0005, x1 - .018), (r - .003, x1 - .0155), (r, x1 - .013), (r, x1 - .006), (r - .006, x1), (0, x1)], (0, c[1], float(zg(c[0]))), (1, 0, 0), 36)
    add('gold', roll(*c, .5385, .6405), roll(*k, .5300, .6215), mir=1); q = curve([(-.425, .7100), (-.385, .7125), (-.345, .6930), (-.310, .6530), (-.288, .6120), (-.276, .5900)], 26); P = st(.5785, q[:, 1], zg(q[:, 0])); g = np.gradient(q[:, :2], axis=0)
    add('gold', band(P, st(0, -g[:, 0], -g[:, 1]) * -1, .0405, .030, gv=(.60,)), bx(.5375, .6195, .771, .796, .262, .455, .003), mir=1)
    for c_, r, n in ((c[0], .0335, 1.55), (k[0], .0225, 1.35)):      # 옆에서 보이는 소용돌이
        a = np.linspace(0, n * TAU, 44); w = np.linspace(r, r * .16, 44); add('gold', sweep(st(.6405 if r > .03 else .6215, c_[1] + np.sin(a - 1.9) * w, zg(c_[0] + np.cos(a - 1.9) * w)), np.linspace(.0040, .0028, 44), .0030, n=7, up=(1, 0, 0)), mir=1)
    add('woody', ext([(-.400, .772), (-.262, .772), (-.262, .600), (-.285, .635), (-.320, .690), (-.360, .722), (-.400, .735)], .044, .003, SIDE, (.5565, 0, ZC), s=.004), mir=1)
    # 발판 다섯
    add('woodx', stack([(z, x) for x, z in ((-.370, .170), (-.370, .580), (.370, .580), (.370, .170))], [(0, 0), (0, .052), (.007, .066)], .004, R=TOP, cap=(0, 1)), dens=.8); add('woodx', drop(bx(-.340, .340, .050, .134, .100, .322), UP, (0, -1, 0)), dens=.5)
    add('pedal', *[drop(ext([(-.200, .062), (-.4955, .062), (-.4985, .108), (-.4935, .113), (-.200, .1185)], .066, .004, SIDE, (x - .033, 0, ZC)), (0, -1, 0)) for x in (-.265, -.1325, 0, .1325, .265)])

# ───────────────────────── 책상: 놋쇠 턱, 둥근 서랍, 두루마리 팔걸이 ─────────────────────────
YD = [(0, 1.0665), (.10, 1.0680), (.20, 1.0735), (.30, 1.0835), (.40, 1.0985), (.47, 1.1075), (.60, 1.1085)]
yd = lambda x: curve1(YD, np.abs(A(x, float)))
BC, BR = A((0, 1.3240, float(zg(.150)))), .1475             # 두루마리의 축
ARM = [(-.5325, .8605), (-.5335, .920), (-.5265, .970), (-.5080, 1.020), (-.4740, 1.070), (-.4220, 1.106), (-.3550, 1.129), (-.2950, 1.1375), (-.2220, 1.1395)]
CURL = [(-.2360, 1.1600), (-.2050, 1.1620), (-.1700, 1.1800), (-.1400, 1.2100), (-.1150, 1.2500), (-.0900, 1.3100), (-.0600, 1.3650), (-.0200, 1.4070), (.0300, 1.4410), (.0900, 1.4640), (.1450, 1.4700), (.2000, 1.4600), (.2500, 1.4300), (.2850, 1.3850), (.3000, 1.3250), (.2930, 1.2650), (.2650, 1.2150), (.2200, 1.1850), (.1650, 1.1730)]
HEEL = [(.1980, 1.1960), (.1560, 1.1650), (.0950, 1.1090), (.0470, 1.0450), (.0100, .9750), (-.0110, .9150), (-.0190, .8605)]
def rim(path, x, w, th, n, side_=1, gv=(.46,)):
    """옆모습의 바깥 선을 따라 두른 놋쇠 띠"""
    q = curve(path, n); g = norm(np.gradient(q[:, :2], axis=0)); m = np.stack([-g[:, 1], g[:, 0]], 1) * side_; p = q[:, :2] - m * np.broadcast_to(th, n)[:, None]; return band(st(x, p[:, 1], zg(p[:, 0])), st(0, m[:, 1], -m[:, 0]), w, th, gv=gv)
def desk():
    r = lambda x, z: [(z0, x_) for x_, z0 in ((-x, .052), (-x, z), (x, z), (x, .052))]
    add('gold', *[stack(r(.680 - i, .5950 - i), [(0, a), (0, b)], .0042, s_, R=TOP, cap=(0, 0)) for i, a, b, s_ in ((.0165, .7940, .8215, .012), (0, .8200, .8440, .012), (.0035, .8425, .8660, .036))]); add('woodx', drop(ext(r(.6605, .5755), .010, .002, TOP, (0, .7950, 0), cap=(1, 0)), UP), dens=.4)
    add('woodx', stack([(z, x) for x, z in ((-.652, -.3850), (-.652, .054), (.652, .054), (.652, -.3850))], [(.006, .790), (0, .800), (0, .858), (.004, .8635)], .004, R=TOP, cap=(0, 1)))
    # 서랍의 둥근 앞판
    x = np.linspace(-.578, .578, 45); t = curve([(-.470, .860), (-.5035, .8640), (-.5090, .905), (-.5080, .955), (-.4970, 1.000), (-.4760, 1.030), (-.4480, 1.046), (-.4100, 1.050)], 20); k = (t[:, 1] - .860) / .190
    add('woodx', grid(np.stack([st(x, .860 + (yd(x) - .0165 - .860) * b, zg(a)) for a, b in zip(t[:, 0], k)]))); q = np.linspace(-.578, .578, 49)
    add('gold', band(st(q, yd(q) - .0240, zg(-.4500)), (0, .45, 1.0), .0118, .0125, r=.0036), turned([(.0200, -.004), (.0200, .004), (.0120, .008), (.0115, .013), (.0200, .018), (.0285, .027), (.0305, .037), (.0280, .048), (.0180, .058), (0, .062)], (0, .9545, .5570), Z1, 30))
    x = np.linspace(-.578, .578, 25); add('woodx', loft(np.stack([st(np.full(4, a), [yd(a) - .040, yd(a) - .040, yd(a) - .0145, yd(a) - .0145], [.280, .478, .478, .280]) for a in x]), cap=(0, 0)), dens=.6)
def arms():
    add('gold', rim(ARM, .6170, .0450, .0350, 40), rim(CURL, .5810, .0330, np.interp(np.arange(84), [0, 7, 20], [.0540, .0500, .0350]), 84), rim(HEEL, .6170, .0425, .0350, 26), mir=1)
    web = [(-.512, .8605), (-.512, .930), (-.500, .985), (-.470, 1.040), (-.425, 1.075), (-.360, 1.100), (-.290, 1.110), (-.215, 1.112), (-.170, 1.140), (-.125, 1.185), (-.090, 1.250), (-.060, 1.315), (-.025, 1.365), (.020, 1.405), (.080, 1.440), (.145, 1.448), (.200, 1.438), (.245, 1.405), (.275, 1.355), (.280, 1.300), (.262, 1.250), (.225, 1.210), (.165, 1.190), (.110, 1.142), (.046, 1.077), (.003, 1.000), (-.022, .930), (-.034, .8605)]
    w = resample(curve(web, 120), 90)[:, :2]; add('woody', drop(ext(w, .046, .003, SIDE, (.5840, 0, ZC)), (0, -1, 0)), mir=1)
    add('gold', *relief('S', (-.480, -.100, .872, 1.078), side(.6295), .009, .010, .015, close=2, least=.002), mir=1)
    # 이음쇠와 못
    add('gold', ext([(-.2420, 1.1240), (-.2430, 1.1480), (-.2360, 1.1600), (-.2300, 1.1660), (-.2060, 1.1680), (-.1760, 1.1840), (-.1600, 1.1970), (-.1480, 1.1840), (-.1640, 1.1650), (-.1960, 1.1450), (-.2100, 1.1240)], .0880, .0045, SIDE, (.5530, 0, ZC), s=.006), mir=1)
    add('rivet', turned([(.0120, -.004), (.0120, .003), (.0085, .0065), (0, .0078)], (.5970, 1.1730, float(zg(-.1970))), (0, .87, .50), 16), turned([(.0105, -.004), (.0105, .003), (.0075, .006), (0, .0072)], (.5800, 1.2230, float(zg(-.1330))), (0, .62, .78), 16), mir=1)
    # 두루마리: 나무 통, 놋쇠 테, 끝의 소용돌이
    ax = (1.0, 0, 0); add('woody', turned([(BR - .004, .556), (BR, .560), (BR, .712)], BC, ax, 56), turned([(0, .7700), (.060, .7695), (.118, .7680), (.121, .7600)], BC, ax, 48), mir=1)
    add('gold', turned([(.1200, .7000), (.1500, .7000), (.1545, .7035), (.1555, .7090), (.1555, .7160), (.1510, .7190), (.1555, .7220), (.1565, .7270), (.1560, .7700), (.1535, .7800), (.1480, .7855), (.1300, .7860), (.1220, .7835), (.1190, .7780), (.1190, .7640)], BC, ax, 64), mir=1)
    add('gold', *relief('S', (.030, .275, 1.200, 1.356), side(.7690), .009, .009, .013, close=2, least=.003, cut=lambda x, y: np.hypot(x - .150, y - 1.324) > .1230), mir=1)
    a = np.linspace(-.02, 1.02, 22) * math.pi; add('woody', band(st(.6670 + .0465 * np.cos(a), 1.2130 + .0600 * np.sin(a), -.100 + np.sqrt(BR ** 2 - np.minimum((1.2130 + .0600 * np.sin(a) - 1.324) ** 2, .0195))), (0, -.35, 1.0), .0105, .0150), mir=1)
    add('gold', *relief('F', (.628, .706, 1.150, 1.2275), lambda a, b: st(a, b, -.094 + np.sqrt(np.maximum(.0218 - (1.324 - A(b, float)) ** 2, 0) + .0009)), .008, .008, .010, close=2, least=.0008), mir=1)
    # 안쪽 볼
    c = [(-.300, .862), (-.306, 1.130), (-.291, 1.190), (-.256, 1.250), (-.211, 1.304), (-.153, 1.349), (-.100, 1.374), (-.040, 1.388), (.070, 1.392), (.070, .862)]; add('woody', drop(ext(c, .089, .010, SIDE, (.4545, 0, ZC)), (0, -1, 0), (0, 0, -1)), mir=1)

# ───────────────────────── 머리: 부푼 얼굴판, 둥근 지붕, 이마 테 ─────────────────────────
def neck_z(x): return .318 - sag(x)
CREST = [([(0, 2.2480), (.0150, 2.2450), (.0280, 2.2345), (.0390, 2.2215), (.0300, 2.2030), (.0210, 2.1880), (.0130, 2.1760), (0, 2.1700)], 0, -.008), ([(0, 2.1690), (.0100, 2.1590), (.0200, 2.1460), (.0265, 2.1325), (.0205, 2.1185), (.0125, 2.1045), (.0100, 2.0920), (.0130, 2.0780), (.0172, 2.0600), (.0125, 2.0420), (.0040, 2.0300)], 0, .002),
         ([(.0370, 2.2215), (.0470, 2.2210), (.0610, 2.2165), (.0725, 2.2065), (.0785, 2.1920), (.0765, 2.1880), (.0700, 2.1885), (.0660, 2.1955), (.0550, 2.2000), (.0450, 2.1975), (.0365, 2.1880), (.0315, 2.1720), (.0325, 2.1550), (.0400, 2.1435), (.0510, 2.1355), (.0420, 2.1305), (.0280, 2.1275), (.0195, 2.1410), (.0118, 2.1580), (.0095, 2.1750), (.0130, 2.1930), (.0225, 2.2110)], 1, -.003),
         ([(.0260, 2.1275), (.0390, 2.1310), (.0500, 2.1335), (.0610, 2.1280), (.0692, 2.1205), (.0702, 2.1100), (.0660, 2.0998), (.0560, 2.0943), (.0470, 2.0983), (.0425, 2.1033), (.0385, 2.0988), (.0360, 2.0880), (.0375, 2.0780), (.0430, 2.0690), (.0438, 2.0590), (.0380, 2.0512), (.0280, 2.0512), (.0205, 2.0568), (.0140, 2.0750), (.0093, 2.0920), (.0115, 2.1060), (.0190, 2.1180)], 1, -.002)]     # 외곽선, 좌우 짝인지, 앞뒤 자리
def head():
    # 얼굴판
    arch = [(.475, 1.545), (.475, 1.880), (.452, 1.922), (.400, 1.985), (.350, 2.028), (.300, 2.060), (.250, 2.085), (.200, 2.107), (.150, 2.126), (.100, 2.138), (.0, 2.146)]; o = outline(sym(arch), .020)
    add('woody', tile(face, o, .018, -.018, h=.026, r=.006, s=1.0))
    # 앞 테: 이마를 두르다 가운데에서 말린다
    q = curve(ARCH, 40)[:, :2]; z = curve1(FZ, q[:, 1]) - sag(q[:, 0]) + .020; m = norm(np.gradient(q, axis=0)); m = np.stack([-m[:, 1], m[:, 0]], 1); w = np.interp(q[:, 0], [.0745, .105, .15, .445], [.0215, .0180, .0205, .0225])
    add('woodx', band(st(q[:, 0], q[:, 1], .150), Z1, w, z - .158, r=.0050), band(st(q[:, 0], q[:, 1], .150) + np.c_[m * (w * .42 + .0024)[:, None], 0 * w], Z1, w * .58, z - .150, r=.0060), mir=1); zc = float(face(.0745, 2.13)[2]) + .024
    add('woodx', turned([(0, .150), (.0265, .150), (.0265, zc - .006), (.0245, zc - .001), (.0200, zc + .001), (0, zc + .002)], (.0745, 2.1610, 0), Z1, 26), mir=1)
    q = curve(GILT, 44); add('gold', band(face(q[:, 0], q[:, 1]) - face_n(q[:, 0]) * .002, face_n(q[:, 0]), .0095, .0115, r=.0036), mir=1)
    # 꼭대기 장식과 그 뒤의 나무 토막
    zt = lambda b: np.interp(A(b, float), [2.0, 2.06, 2.10, 2.13, 2.25], [.297, .291, .2895, .2885, .2700]); 
    for o, k, d in CREST: q = A(o) if k else sym(o); L = np.linalg.norm(q - np.roll(q, 1, 0), axis=1).sum(); q = spline(np.c_[q, 0 * q[:, 0]], int(L / .0040), True)[:, :2]; add('gold', puff(lambda a, b: st(a, b, zt(b)), q, (), .009, .013, .013, .0050, .0040, d, back=True), mir=k)
    add('woody', ext(outline([(-.068, 2.085), (.068, 2.085), (.068, 2.176), (.052, 2.198), (.030, 2.214), (0, 2.221), (-.030, 2.214), (-.052, 2.198), (-.068, 2.176)], .012), .112, .006, t=(0, 0, .150)))
    # 이마 가운데와 옆머리의 넝쿨, 관자놀이
    add('gold', *relief('F', (-.175, .175, 1.855, 2.04), face, .0075, .008, .011, sel=lambda c, o: abs(c[0]) < .05)); add('gold', *relief('F', (.378, .4745, 1.615, 1.8795), face, .0075, .009, .011, close=2, least=.002), mir=1)
    add('gold', *relief('S', (-.035, .195, 1.480, 1.868), side(.4515), .0110, .009, .014, close=2, least=.004, plus=lambda x, y: (np.abs(x - .0245) < .0185) & (y > 1.835) & (y < 1.8675)), mir=1)
    # 옆벽, 처마, 지붕
    add('woody', drop(ext([(-.1135, 1.235), (.305, 1.235), (.305, 1.900), (-.1135, 1.900)], .020, .005, SIDE, (.4325, 0, ZC)), (0, 1, 0), (0, -1, 0), (-1, 0, 0)), mir=1)
    add('woodz', ext([(.420, 1.868), (.468, 1.868), (.471, 1.890), (.485, 1.905), (.486, 1.934), (.477, 1.950), (.420, 1.958)], .480, .0035, t=(0, 0, float(zg(.340)))), mir=1); x = np.sin(np.linspace(-1, 1, 33) * math.asin(.466 / .676)) * .676
    add('woodx', grid(np.stack([st(x, vault(x), z) for z in np.linspace(-.266, .168, 13)]))); add('woody', drop(ext(np.vstack([np.c_[x, vault(x) - .002], [(.466, 1.86), (-.466, 1.86)]]), .020, .004, t=(0, 0, -.264)), Z1), dens=.4)
    # 입 안, 머리 바닥
    add('dark', drop(bx(-.446, .446, 1.300, 1.605, .100, .172), (0, 0, -1)), dens=.4); add('woodx', bx(-.450, .450, 1.232, 1.262, -.262, .168), dens=.4)
    # 목: 두 볼 사이의 부푼 판, V자 테
    x = np.linspace(-.456, .456, 45); z = neck_z(x); top = 1.236 + (.410 - z) * .68 - .002; add('woody', grid(np.stack([st(x, 1.030 + (top - 1.030) * k, z) for k in np.linspace(0, 1, 10)])))
    V = [(0, 1.0735), (.05, 1.1040), (.10, 1.1350), (.15, 1.1585), (.20, 1.1750), (.25, 1.1915), (.30, 1.2075), (.35, 1.2260), (.40, 1.2525), (.453, 1.2920)]; q = curve(V, 40); add('woodx', miter(band(st(q[:, 0], q[:, 1], neck_z(q[:, 0]) - .002), face_n(q[:, 0]), .0205, .0185, r=.0060, cap=(0, 1)), q[1] - q[0]), mir=1)
    nk = lambda a, b: st(a, b, neck_z(a)); z = lambda q, o=.001: nk(q[:, 0], q[:, 1]) + face_n(q[:, 0]) * o
    y, w = A([(1.1090, .0012), (1.1130, .0078), (1.1190, .0145), (1.1270, .0168), (1.1350, .0122), (1.1430, .0080), (1.1520, .0084), (1.1700, .0084), (1.1900, .0067), (1.2050, .0063), (1.2130, .0086), (1.2225, .0112), (1.2280, .0085), (1.2292, .0012)]).T; t = np.linspace(y[0], y[-1], 40); w = np.interp(t, y, w); add('gold', sweep(z(np.c_[0 * t, t]), w, w * .55 + .0045, n=16, up=(0, 0, 1)))
    q = curve([(.0040, 1.1900), (.0095, 1.2020), (.0170, 1.2110), (.0262, 1.2165)], 14); add('gold', sweep(z(q), np.interp(np.linspace(0, 1, 14), [0, .5, .85, 1], [.0030, .0042, .0036, .0014]), .0070, n=12, up=(0, 0, 1)), mir=1)
    q = curve([(.0720, 1.1930), (.0600, 1.2020), (.0430, 1.2050), (.0240, 1.1970), (.0135, 1.1780), (.0165, 1.1580), (.0300, 1.1470), (.0460, 1.1440), (.0610, 1.1490), (.0690, 1.1580)], 40); a = curve([(.0450, 1.1765), (.0560, 1.1730), (.0680, 1.1800), (.0790, 1.1960), (.0950, 1.2120), (.1150, 1.2215), (.1370, 1.2205)], 34); w = np.linspace(0, 1, 34)
    add('gold', sweep(z(q), np.interp(np.linspace(0, 1, 40), [0, .8, .93, 1], [.0058, .0058, .0078, .0060]), .0085, n=12, up=(0, 0, 1)), sweep(z(a), np.interp(w, [0, .06, .22, .42, .7, 1], [.0050, .0075, .0095, .0095, .0062, .0030]), np.interp(w, [0, .3, 1], [.0085, .0110, .0060]), n=12, up=(0, 0, 1)), mir=1)
    add('gold', *relief('F', (.145, .435, 1.078, 1.192), nk, .0080, .007, .009, close=2, least=.0012, cut=lambda x, y: y < 1.079 + .055 * np.maximum(x - .20, 0) + .13 * np.maximum(x - .30, 0)), mir=1)

# ───────────────────────── 입: 윗입술(뚜껑)과 건반 ─────────────────────────
def lid_yz(x):
    x = np.abs(A(x, float)); t = np.stack([1.567 + .028 * (x / .42) ** 2, .324 - sag(x)], -1); l = np.stack([1.463 + .057 * (x / .44) ** 2.2, .428 - .123 * (x / .44) ** 2], -1); return t, (t + l) / 2 - .016, l
def lid():
    x = np.linspace(-.452, .452, 49); T, C, L = lid_yz(x); s = np.linspace(0, 1, 11)[:, None]; Q, E = [], []
    for i in range(len(x)):
        top = (1 - s) ** 2 * T[i] + 2 * s * (1 - s) * C[i] + s * s * L[i]; lb = L[i] + (-.0225, -.0070); tb = T[i] + (-.046, -.020); bot = (1 - s[::2]) ** 2 * lb + 2 * s[::2] * (1 - s[::2]) * ((lb + tb) / 2 - .014) + s[::2] ** 2 * tb; q, e = [], []
        for c, a, b in ((L[i], top[-2], lb), (lb, L[i], bot[1])): u, v = norm(a - c), norm(b - c); k = .0052; q.append([c + u * k, c + (u + v) * k * .30, c + v * k])
        P = np.vstack([top[:-1], q[0], q[1], bot[1:]]); mid = A([q[0][1], q[1][1]]); Q.append(np.c_[np.full(len(P), x[i]), P]); E.append(np.linalg.norm(P[:, None] - mid[None], axis=2).min(1))
    add('woodx', loft(np.stack(Q), np.stack(E)), node='lid'); q = np.linspace(.0, .440, 34); T, _, _ = lid_yz(q); n = face_n(q) + UP * .4; add('gold', band(st(q, T[:, 0] - .001, T[:, 1] - .003), n, .0062, .0125, r=.0030), node='lid', mir=1)
    add('gold', *relief('F', (-.140, .140, 1.520, 1.645), lambda a, b: st(a, b, curve1(FZ, b) - sag(a) + .010 + .60 * .014 * np.log1p(np.exp((1.562 - A(b, float)) / .014))), .0100, .011, .011, h=.006, off=-.006, close=2, least=.004), node='lid')
    c = [(-.112, 1.5945), (-.150, 1.5880), (-.195, 1.5760), (-.228, 1.5590), (-.2475, 1.5370), (-.2540, 1.5150), (-.2480, 1.4970), (-.2300, 1.4880), (-.112, 1.4865)]; o = curve(c, 60)[:, :2]; o = np.vstack([o[:1], resample(np.c_[o, np.zeros(60)], 40)[1:-1, :2], o[-1:]])
    add('gold', ext(o, .0660, .0050, SIDE, (.4345, 0, ZC), s=.006), node='lid', mir=1); k = A([(-.135, 1.5745), (-.165, 1.5690), (-.198, 1.5590), (-.224, 1.5440), (-.2365, 1.5240), (-.2350, 1.5100), (-.2240, 1.5040), (-.135, 1.5030)])
    add('woodz', drop(ext(outline(k, .006, False), .0060, .0022, SIDE, (.4985, 0, ZC), s=.004), (-1, 0, 0)), node='lid', mir=1); add('gold', turned([(.0225, -.002), (.0225, .003), (.0205, .0095), (.0145, .0155), (.0070, .0185), (0, .0193)], (.5035, 1.5235, float(zg(-.1815))), (1, 0, 0), 26), node='lid', mir=1)
    T, C, L = lid_yz(.425); add('gold', sweep(st(np.linspace(.452, .404, 9), 1.5375, np.linspace(float((T[1] + L[1]) / 2) - .010, float((T[1] + L[1]) / 2) + .006, 9)), np.linspace(.0135, .0095, 9), np.linspace(.0115, .0085, 9), n=12, up=(0, 0, 1)), node='lid', mir=1)
KO, KD, KN = A((0, 1.335, .415)), norm(A((0, .68, -1.0))), norm(A((0, 1.0, .68))); KR = np.stack([A((1.0, 0, 0)), KD, KN], 1)       # 건반이 놓인 비탈
SEP = [-.432, -.389, -.337, -.283, -.228, -.174, -.118, -.058, .003, .063, .122, .180, .234, .287, .339, .390, .433]; lf = lambda x: .1547 * (A(x, float) / .433) ** 2
def keys():
    fan = lambda x, l: x * (1 - (l - lf(x)) / 1.22); g = .0011
    for a, b in zip(SEP[:-1], SEP[1:]):
        p = [(a + g, lf(a + g)), (b - g, lf(b - g)), (fan(b, .305) - g, .305), (fan(a, .305) + g, .305)]; add('ivory', drop(stack(p, [(0, -.0245), (0, 0)], .0026, .006, KR, KO), -KN), node='keys')
    for i in (1, 2, 4, 5, 6, 8, 9, 11, 12, 14, 15):
        x, l = SEP[i], lf(SEP[i]) + .072; w = .0138; p = [(fan(x, l) - w, l), (fan(x, l) + w, l), (fan(x, .305) + w * .92, .305), (fan(x, .305) - w * .92, .305)]; add('ebony', drop(stack(p, [(0, -.002), (.0004, .0130), (.0030, .0205)], .0030, .005, KR, KO), -KN), node='keys')
    h = [(0, -.0537), (.10, -.0470), (.20, -.0270), (.30, .0174), (.35, .0480), (.40, .0886), (.43, .1250), (.455, .1750), (.470, .2250), (.476, .2700)]; r = curve(h, 40)[:, :2]; o = np.vstack([r, [(.476, .292), (-.476, .292)], r[:0:-1] * (-1, 1)])
    add('woodx', stack(o, [(.003, -.0860), (0, -.0800), (0, -.0240)], .0065, .070, KR, KO, cap=(1, 0)), node='keys')

# ───────────────────────── 눈과 눈썹 ─────────────────────────
def eyes():
    R, c = rot('y', YAW), EYE; o = dict(node='eyeL', mir=1); pt = lambda a, b, z=0.0: st(a, b, z)
    add('gold', turned([(.1265, -.016), (.1280, .002), (.1270, .0105), (.1230, .0170), (.1165, .0195), (.1100, .0175), (.1062, .0115), (.1050, .0040), (.1050, -.006)], (0, 0, 0), Z1, 72).xf(R, c), **o)
    hs = [(p - EYE[:2]) for p, _ in trace('F', (.115, .366, 1.605, 1.860), GLASS, 1, 1.1, least=.00018, cut=lambda x, y: np.hypot(x - .239, y - 1.732) > .1010)]; t = np.arange(72) / 72 * TAU
    add('tracery', tile(lambda a, b: pt(a, b), np.stack([np.cos(t), np.sin(t)], 1) * .1120, .0085, .0015, h=.0075, r=.0032, holes=hs, keep=True).xf(R, c), **o); r = np.linspace(0, .1060, 9)
    add('glass', turned([(a, .0010 + .0045 * (1 - (a / .106) ** 2)) for a in r[::-1]] , (0, 0, 0), Z1, 48).xf(R, c), **o)
    add('gold', *relief('F', (.130, .360, 1.845, 1.965), lambda a, b: face(a, b), .0100, .012, .012, h=.006, r=.0040, off=-.002, close=2, grow=1.9, least=.002, cut=lambda x, y: y < 1.8545, plus=lambda x, y: (x > .300) & (x < .341) & (np.abs(y - np.interp(x, [.300, .320, .335, .342], [1.8915, 1.8750, 1.8635, 1.8600])) < np.interp(x, [.300, .320, .335, .342], [.0060, .0055, .0035, .0012]))), node='browL', mir=1)

# ───────────────────────── 파이프 열하나 ─────────────────────────
#        발 x, 발 g, 꼭대기 x, y, 반지름 아래·위, 입: 아래·위 y, 반너비, 틈의 아래·위 y, 발 y
PIPE = [(.0, .358, .0, 2.905, .0705, .0940, 2.262, 2.455, .0460, 2.302, 2.335, 1.965), (.1355, .360, .205, 2.785, .0615, .0825, 2.218, 2.398, .0440, 2.257, 2.288, 1.960), (.253, .365, .375, 2.655, .0510, .0722, 2.160, 2.325, .0420, 2.193, 2.224, 1.900),
        (.371, .372, .515, 2.515, .0480, .0625, 2.082, 2.230, .0400, 2.113, 2.142, 1.850), (.4865, .362, .627, 2.360, .0500, .0540, 1.990, 2.120, .0370, 2.017, 2.043, 1.830), (.5860, .385, .710, 2.205, .0445, .0483, 1.900, 2.013, .0340, 1.925, 1.950, 1.750)]
OVAL = [(0, 0), (.045, .60), (.16, .93), (.36, 1.0), (.60, .90), (.82, .64), (.95, .33), (1.0, 0)]
class Tube:
    def __init__(s, p): s.B, s.T = A((p[0], (1.830, 1.750)[p[0] > .55] if p[0] > .45 else 1.800, float(zg(p[1])))), A((p[2], p[3], float(zg(.494)))); s.k = (p[11] - s.B[1]) / (s.T[1] - s.B[1]); s.B = s.B + (s.T - s.B) * s.k; s.L = np.linalg.norm(s.T - s.B); s.D = norm(s.T - s.B); s.Z = norm(Z1 - s.D * s.D[2]); s.X = np.cross(s.D, s.Z); s.r0, s.r1 = lerp(p[4], p[5], s.k), p[5]
    def r(s, b): return lerp(s.r0, s.r1, clamp(A(b, float) / s.L))
    def at(s, a, b, o=0.0): a, b = np.broadcast_arrays(A(a, float), A(b, float)); r = (s.r(b) + o)[..., None]; return s.B + s.D * b[..., None] + r * (s.X * np.sin(a)[..., None] + s.Z * np.cos(a)[..., None])
    def b(s, y): return (y - s.B[1] - s.r1 * s.Z[1]) / s.D[1]
def pipes():
    for i, p in enumerate(PIPE):
        o = dict(node='pipeL' if i else 'pipeM', mir=int(i > 0)); t = Tube(p); a = np.arange(56) / 56 * TAU; cut = -.60 * t.r1 * np.cos(a); w = .0125; hi = t.L - .12
        row = lambda b, d, k=1.0: t.at(a, b + cut * k, d); R = [t.at(a, b) for b in np.linspace(0, hi, 9)] + [row(lerp(hi, t.L - .004, k), 0, k) for k in (.25, .5, .75, 1.0)] + [row(t.L - .001, -.0010), row(t.L, -.0032), row(t.L, -w + .0032), row(t.L - .001, -w + .0010), row(t.L - .004, -w)] + [t.at(a, t.L + cut * (1 - k) - .004 - .19 * k, -w) for k in (.12, .3, .6, 1.0)] + [t.B + t.D * (t.L - .196) + (t.at(a, t.L) - t.B - t.D * t.L) * .02]
        g = grid(np.stack(R), closed_u=True); g.attr['ed'] = np.repeat(np.r_[np.full(9, .05), .09, .06, .03, .0045, .0010, 0, 0, .0010, .0045, .04, .1, .2, .3, .3] + .0006, 56); g.attr['bore'] = np.repeat(np.r_[np.zeros(17), .04, .12, .3, .6, 1.0, 1.0], 56); g.attr['sa'], g.attr['ca'] = (np.tile(f(a), len(R)) for f in (np.sin, np.cos)); add('gold', g, **o)
        # 입: 볼록한 아랫입술, 틈, 눌린 윗입술
        b0, b1, s0, s1 = (t.b(y) for y in p[6:8] + p[9:11]); H_ = b1 - b0; r = float(t.r(b0)); half = lambda k: curve1(OVAL, k) * r * math.asin(min(p[8] / r, .95))
        def lip(k0, k1, n=16): k = np.linspace(k0, k1, n); q = np.r_[np.c_[half(k), b0 + k * H_], np.c_[-half(k), b0 + k * H_][::-1]]; return outline(q[np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > 1e-4]], .006)
        fn = lambda a, b: t.at(A(a, float) / r, b); k0, k1 = (s0 - b0) / H_, (s1 - b0) / H_
        add('gold', tile(fn, lip(0, k0), .0030, -.0006, h=.008, r=.0026, lift=lambda a, b: .0075 * smooth(b0, s0, b)), tile(fn, lip(k1, 1), .0030, -.0006, h=.010, r=.0026, lift=lambda a, b: .0050 * smooth(b1, s1, b)), **o); add('void', panel(fn, lip(k0 - .02, k1 + .02), .0012, -.0002, h=.012, r=.0010, back=False), dens=.6, **o)

# ───────────────────────── 뒤: 기둥, 널판, 버팀쇠, 풀무 ─────────────────────────
LN = norm(A((0, -.154, -1.0))); LEAN = np.stack([A((-1.0, 0, 0)), norm(A((0, 1.0, -.154))), LN], 1); LO = A((0, 1.27, float(zg(.4150)))); lean = lambda poly, d, o=0.0, r=.004, **k: ext(A(poly, float) * (1, 1.0118) - (0, 1.27 * 1.0118), d, r, LEAN, LO + LN * o, **k)
POST = [(.548, 1.240), (.553, 1.350), (.570, 1.500), (.587, 1.630), (.607, 1.750), (.634, 1.860), (.664, 1.945), (.690, 2.000), (.712, 2.030)]
def upright(a, b, wx, wz, e=2.7, n=12, m=32): t = np.linspace(0, 1, n); P = A(a, float) + (A(b, float) - A(a, float)) * t[:, None]; return loft(np.stack([p + ellipse(m, e)[:, :1] * wx * (-1, 0, 0) + ellipse(m, e)[:, 1:] * A((0, 0, wz)) for p in P]), None, (0, 1))
def back():
    # 파이프 둘을 꽂은 나무 기둥과 놋쇠 테
    add('woody', upright((.436, 1.255, zg(.338)), (.5085, 1.858, zg(.366)), .0580, .0590), upright((.5430, 1.255, zg(.338)), (.6060, 1.795, zg(.386)), .0590, .0560), mir=1)
    for p, y, h, r in ((PIPE[4], 1.8850, .0290, .0655), (PIPE[5], 1.8120, .0290, .0635)):
        t = Tube(p); c = t.B + t.D * (y - t.B[1]) / t.D[1]; add('gold', turned([(r - .013, -h), (r - .002, -h), (r + .0005, -h + .004), (r + .0005, -h + .012), (r - .003, -h + .0145), (r, -h + .017), (r, h - .010), (r - .003, h - .0075), (r + .001, h - .005), (r + .001, h - .001), (r - .002, h + .002), (float(t.r(0)) - .004, h + .002)], c, t.D, 48), mir=1)
    add('gold', *relief('F', (.508, .588, 1.543, 1.748), lambda a, b: st(a, b, zg(.338 + .089 * (A(b, float) - 1.255)) + .0565), .0080, .008, .010, close=3, least=.002), mir=1)
    add('woody', drop(ext([(.262, 1.245), (.400, 1.245), (.500, 1.905), (.262, 1.905)], .944, .006, SIDE, (-.472, 0, ZC)), (0, -1, 0)), dens=.35); a = np.linspace(-.52, .52, 31); add('woody', ext(np.vstack([np.c_[a, 2.098 - .225 * (a / .52) ** 2], [(.52, 1.86), (-.52, 1.86)]]), .020, .005, t=(0, 0, float(zg(.322)))), dens=.6)
    # 바깥 기둥과 말린 꼭대기
    q = curve(POST, 34); g = lambda y: .398 + .155 * (y - 1.27); add('woody', band(st(q[:, 0], q[:, 1], zg(g(q[:, 1]) + .042)), Z1, .0370, .0860, r=.0065), mir=1); c = A((.7190, 2.0150, float(zg(.612))))
    add('woody', turned([(0, 0), (.052, 0), (.0625, .0035), (.0665, .0120), (.0670, .0220), (.0670, .1020), (.0665, .1110), (.0625, .1190), (.052, .1225), (0, .1225)], c, Z1, 40), mir=1); a = np.linspace(0, 1.75 * TAU, 64); w = np.linspace(.0505, .0085, 64)
    for z in (-.0005, .1230): add('woody', sweep(c + st(np.cos(1.9 - a) * w, np.sin(1.9 - a) * w, z), np.linspace(.0056, .0042, 64), .0040, n=8, up=(0, 0, 1)), mir=1)
    px = curve1([(y, x) for x, y in POST], np.linspace(1.24, 2.03, 60)); add('gold', *relief('S', (.462, .545, 1.790, 1.912), lambda a, b: st(np.interp(A(b, float), np.linspace(1.24, 2.03, 60), px) + .0365, b, zg(a)), .0080, .006, .009, close=3, least=.002), mir=1)
    # 널판 다섯과 활 모양 들보, 세로 받침, 놋쇠 버팀
    B = lambda a, b: LO + LEAN[:, 0] * np.expand_dims(A(a, float), -1) + LEAN[:, 1] * (np.expand_dims(A(b, float), -1) - 1.27) * 1.0118; mid = lambda x: 2.005 - .222 * (A(x, float) / .57) ** 2
    for y0, y1, w0, w1 in ((1.255, 1.408, .530, .540), (1.411, 1.549, .540, .552), (1.552, 1.682, .552, .574), (1.685, 1.824, .574, .575)): add('woodx', lean([(-w0, y0), (w0, y0), (w1, y1), (-w1, y1)], .0140, r=.0042, cap=(0, 1)))
    a = np.linspace(.498, -.498, 25); add('woodx', lean(np.vstack([[(-.498, 1.827), (.498, 1.827)], np.c_[a, mid(a)]]), .0140, r=.0042, cap=(0, 1))); a = np.linspace(-.584, .584, 40); P = np.stack([B(x, mid(x)) for x in a]); add('woodx', band(P, LN, .0500, .0300, r=.0060))
    add('woody', *[lean([(k * x, y) for x, y in ((.216, 1.258), (.284, 1.258), (.361, 1.925), (.293, 1.925))], .0200, .0110, cap=(0, 1)) for k in (1, -1)]); add('woodx', drop(bx(-.606, .606, 1.1790, 1.2650, float(zg(.4670)), float(zg(.300))), Z1))
    for p, q in (((-.2815, 1.6045), (.302, 1.811)), ((-.268, 1.499), (.238, 1.3125))):
        add('gold', lean(pill(p, q, .0265), .0105, .0300, .0032, s=.004)); add('rivet', *[turned([(.0115, -.002), (.0115, .003), (.0080, .0068), (0, .0080)], B(*k) + LN * .0400, LN, 16) for k in (p, q)])
    S_ = [(-.672, 2.018), (-.645, 2.065), (-.560, 2.158), (-.445, 2.245), (-.305, 2.311), (-.170, 2.352), (0, 2.369), (.170, 2.352), (.305, 2.311), (.445, 2.245), (.560, 2.158), (.645, 2.065), (.672, 2.018)]; q = curve(S_, 64); zs = lambda x: zg(.527 + .006 * (np.abs(A(x, float)) / .67) ** 2); add('gold', band(st(q[:, 0], q[:, 1], zs(q[:, 0])), (0, 0, -1), .0275, .0115, r=.0034))
    add('rivet', *[turned([(.0105, -.002), (.0105, .003), (.0072, .0062), (0, .0072)], (x, y, float(zs(x)) - .0110), (0, 0, -1), 14) for x, y in S_[1:-1] if abs(x) > .16 and abs(x) != .305 or x == 0])
    a, b = st(.3055, 2.322, zs(.3) - .0110), LO + LEAN @ A((-.2560, (1.956 - 1.27) * 1.0118, .0380)); a[0], b[0] = .3055, .2560; P = a + (b - a) * np.linspace(0, 1, 8)[:, None]; add('gold', band(P, (0, -.1, -1.0), np.linspace(.0200, .0165, 8), .0090, r=.0030), mir=1)
    add('gold', *[lean([(x + u * .985 - v * .17, 1.956 + u * .17 + v * .985) for u, v in ((-.0500, -.0215), (.0500, -.0215), (.0500, .0215), (-.0500, .0215))], .0085, .0300, .0030, s=.004) for x in (-.2525,)], mir=1)
    add('rivet', turned([(.0110, -.002), (.0110, .003), (.0076, .0066), (0, .0078)], a + (0, -.013, -.0085), (0, 0, -1), 14), *[turned([(.0100, -.002), (.0100, .003), (.0070, .0060), (0, .0070)], LO + LEAN @ A((-x, (y - 1.27) * 1.0118, .0380)), LN, 14) for x, y in ((.2205, 1.9615), (.2835, 1.9480))], mir=1)
    # 아래 칸: 뒷기둥, 어두운 안쪽, 막은 한쪽 옆
    add('woody', drop(bx(.549, .622, .860, 1.262, float(zg(.368)), float(zg(.285))), (0, -1, 0)), mir=1); add('dark', drop(bx(-.543, .543, .860, 1.236, .100, .168), (0, -1, 0)), dens=.45); add('woody', drop(bx(-.548, -.522, .860, 1.250, float(zg(.300)), .102), (0, -1, 0)), dens=.5)
    # 크랭크: 쇠판, 축, 막대, 걸쇠
    z = float(zg(.4050)); add('steel', ext([(.300, .862), (.496, .862), (.496, 1.030), (.468, 1.060), (.330, 1.060), (.300, 1.030)], .0140, .0040, BACK, (0, 0, z), s=.005)); add('rivet', *[turned([(.0088, -.002), (.0088, .002), (.0060, .0045), (0, .0052)], (-x, y, z - .0140), (0, 0, -1), 14) for x, y in ((.3300, .9050), (.4660, .9080), (.4680, 1.0230), (.3300, 1.0200))])
    zv = (0, 0, -1.0); add('gold', turned([(.0470, 0), (.0500, .003), (.0500, .0085), (.0465, .0110), (.0330, .0110), (.0310, .0150), (.0310, .0200), (.0250, .0230), (.0215, .0260), (.0215, .0955), (0, .0960)], (-.4150, .9830, z - .0120), zv, 32), ext(pill((.4150, .9830), (.4100, 1.1900), .0215, .0195), .0110, .0032, BACK, (0, 0, COG[2] - .0290), s=.004))
    add('gold', ext(pill((.4100, 1.1900), (.4120, 1.3480), .0195, .0185), .0110, .0032, BACK, (0, 0, COG[2] - .0400), s=.004), turned([(.0300, -.052), (.0300, -.004), (.0330, -.002), (.0330, .004), (.0280, .008), (.0200, .009), (.0180, .013), (0, .014)], COG + (0, 0, -.0510), zv, 28))
    add('gold', *[drop(bx(x0, x1, y0, y1, -.4950, -.375, .003, ax='z', s=.004), Z1) for x0, x1, y0, y1 in ((-.4480, -.4350, 1.2980, 1.4030), (-.3850, -.3720, 1.2980, 1.4030), (-.4480, -.3720, 1.3910, 1.4030))], bx(-.4480, -.3720, 1.2980, 1.4030, -.4300, -.3750, .003, ax='z', s=.004)); add('rivet', turned([(.0085, -.075), (.0085, -.002), (.0065, 0), (0, .001)], (-.4500, 1.3490, -.4725), (-1, 0, 0), 14))
    # 왼쪽 지렛대와 풀무를 당기는 막대
    q = spline([(.4120, 1.3740, -.4000), (.4090, 1.3700, -.4420), (.3960, 1.3560, -.4820), (.3780, 1.3450, -.5150), (.3640, 1.3400, -.5280)], 18); w = np.linspace(0, 1, 18); add('rod', bx(.3760, .4480, 1.3020, 1.4080, -.4300, -.3750, .004, ax='z', s=.005), sweep(q, np.interp(w, [0, .35, .7, 1], [.0360, .0310, .0210, .0200]), .0105, sec=ellipse(18, 3.2), up=(1.0, 0, 0)))
    add('rod', turned([(0, -.0240), (.0170, -.0232), (.0250, -.0160), (.0282, -.0050), (.0282, .0050), (.0250, .0160), (.0195, .0205), (.0190, .0225), (.0150, .0250), (.0100, .0250), (.0090, .0235), (0, .0235)], (.3640, 1.3400, -.5280), (-.25, 0, -1.0), 26), sweep(st(.3640, np.linspace(1.330, .872, 12), np.linspace(-.5270, -.5230, 12)), .0085, n=12)); add('rivet', turned([(.0085, -.004), (.0085, .002), (.0058, .0045), (0, .0052)], (.4120, 1.3180, -.4300), (0, 0, -1), 12))
def cogb(): add('gold', *cog(COG + (0, 0, .0065), (0, 0, -1.0), .0980, .0560, 12, .0130, spokes=0, tooth=(.80, 1.0), taper=(.27, .17)), turned([(.0600, 0), (.0600, .0085), (.0480, .0095), (.0440, .0140), (.0340, .0140), (.0300, .0085)], COG + (0, 0, .0065), (0, 0, -1.0), 40), node='cogB')
def bellows():
    """좁은 끝(BN 위)에서 뒤로 벌어지는 풀무: 나무판 둘 사이에 주름진 가죽"""
    o = dict(node='bellows'); c = BN + (0, .085, 0); at = lambda s, p, y: c + BD * np.expand_dims(A(s, float), -1) + BP * np.expand_dims(A(p, float), -1) + UP * np.expand_dims(A(y, float), -1); L = .765; hw = lambda s: lerp(.046, .176, A(s, float) / L); lo = lambda s: lerp(-.022, -.090, A(s, float) / L); hi = lambda s: lerp(.028, .150, A(s, float) / L)
    for y0, y1, d, k in ((lo(0) - .028, lo(L) - .028, .028, 0), (hi(0), hi(L), .028, 1)):
        n = norm(A((L, y1 - y0))); D = BD * n[0] + UP * n[1]; add('woodb', stack([(-hw(0), 0), (hw(0), 0), (hw(L), L / n[0]), (-hw(L), L / n[0])], [(0, 0), (0, d)], .005, R=np.stack([BP, D, np.cross(BP, D)], 1), t=at(0, 0, y0)), **o)
    s0, s1 = .070, L - .024; ss = np.linspace(s0, s1, 16); e = np.linspace(-1, 1, 11)[1:-1]; T = [(s, -1, (0, -1)) for s in ss[:-1]] + [(s1 - .012, -1, (.25, -1)), (s1, -.94, (1, -.6))] + [(s1, k * .92, (1, 0)) for k in e] + [(s1, .94, (1, .6)), (s1 - .012, 1, (.25, 1))] + [(s, 1, (0, 1)) for s in ss[:-1][::-1]]; Q = []
    m = 6; v = np.linspace(0, 1, m * 4 + 1); zig = 1 - np.abs((v * m) % 2 - 1); zig = zig ** .85
    for s, p, n in T:
        n = norm(A(n, float)); w = float(hw(s)) - .016; amp = lerp(.004, .036, (s - s0) / (s1 - s0)); a, b = float(lo(s)) - .002, float(hi(s)) + .002; Q.append(at(s + n[0] * zig * amp, p * w + n[1] * zig * amp, lerp(a, b, v)))
    g = grid(np.stack(Q, 1)); g.attr['fold'] = np.repeat(zig, len(T)); add('hide', sharp(g, 34), **o)
    # 좁은 끝의 쇠 물부리와 못, 손잡이
    f = lambda s, a, b, y: at(s, a * ellipse(28, 5)[:, 0], y + b * ellipse(28, 5)[:, 1]); q = [(-.112, .0270, .0330, .003), (-.108, .0315, .0375, .003), (-.100, .0345, .0405, .003), (.036, .0540, .0600, .005), (.040, .0575, .0635, .005), (.044, .0600, .0660, .006), (.092, .0665, .0725, .007), (.096, .0640, .0700, .007)]; e = A([0, .004, .012, .010, .001, .001, .001, .004])
    add('steel', loft(np.stack([f(*x) for x in q]), np.repeat(e[:, None], 28, 1), (1, 0)), **o)
    add('rivet', *[turned([(.0085, -.004), (.0085, .002), (.0058, .0045), (0, .0052)], at(.068, k * .0625, y), BP * k, 12) for k in (1, -1) for y in (-.034, .046)], **o); n = norm(A((L, .122))); D = BD * n[0] + UP * n[1]; P = np.stack([BP, D, np.cross(BP, D)], 1); q = at(.555, 0, float(hi(.555)) + .028); add('woodb', ext([(-.036, -.055), (.036, -.055), (.036, .055), (-.036, .055)], .020, .005, P, q), **o); add('gold', *[turned([(0, -.048), (.0075, -.048), (.0085, -.046), (.0085, .046), (.0075, .048), (0, .048)], q + D * k + P[:, 2] * .0235, BP, 14) for k in (-.034, .034)], **o)
    add('woodb', ext([(-.026, 0), (.026, 0), (.026, .082), (-.026, .082)], .018, .005, np.stack([BP, BD, UP * -1], 1), at(L - .012, -.030, float(lo(L)) - .006)), **o)

DENS = {'pippe': 1.0}
def parts():
    BAG.clear(); [f() for f in (cabinet, desk, arms, head, lid, keys, eyes, pipes, back, cogb, bellows)]; out = []; LW = dict(gold=.8, rod=.7, rivet=.35, void=0, dark=0, glass=0, tracery=.4, ivory=.5, ebony=.5, steel=.7, hide=.9)
    for (node, mat, mir, dens), ms in BAG.items(): p = Part('%s_%s%d%s' % (node, mat, mir, '' if dens == 1 else 'd%d' % round(dens * 100)), join(ms), mat, dens=dens, mirror=bool(mir), lw=LW.get(mat, 1.0)); p.node = node; out.append(p)
    return out
def sheets():
    f = RD + 'pippe_turn.png'; mk = lambda cx, yaw, b, **k: Sheet(f, cx, BY, U, yaw, box_=b, **k); s = dict(F=mk(CX['F'], 0, (40, 760)), S=mk(CX['S'] + ZC * U, 90, (763, 1284)), B=mk(CX['B'], 180, (1286, 1960)), T=mk(CX['S'] + ZC * U, -90, (763, 1284), flip=True))
    lever, board, crank, shade = [(-.505, 1.100), (-.285, 1.100), (-.285, 1.240), (-.345, 1.240), (-.345, 1.425), (-.505, 1.425)], [(-.500, .7960), (-.080, .7960), (-.080, .876), (-.500, .876)], [(.280, .840), (.520, .840), (.520, 1.420), (.280, 1.420)], [(-.410, .7950), (-.410, .735), (-.370, .703), (-.270, .717), (-.240, .741), (-.160, .755), (-.040, .757), (-.040, .7950)]
    s['B'].cover('pwood', lever, board, shade).cover('pgold', lever).cover('pline', lever, board, shade, crank); pit = [(-.012, .8625), (.014, .975), (.051, 1.045), (.099, 1.109), (.158, 1.163), (.205, 1.1785), (.700, 1.1785), (.700, .8625)]
    top = [(-.275, 1.985), (-.275, 2.260), (-.130, 2.260), (-.130, 2.170), (.300, 2.170), (.300, 2.080), (-.130, 2.080), (-.130, 1.985)]; low = [(-.700, -.010), (.250, -.010), (.250, .1290), (-.700, .1290)]
    for v, k in (('S', 1), ('T', -1)): q = [[(k * a, y) for a, y in b] for b in ([(g - ZC, y) for g, y in pit], top, low)]; s[v].cover('pwood', *q).cover('pline', *q)
    s['F'].cover('ppipe', [(-.110, 2.000), (.110, 2.000), (.110, 2.215), (.050, 2.254), (-.050, 2.254), (-.110, 2.215)]); return s
COLORS = dict(gold='#c8a050', rod='#c8a050', rivet='#e0c080', dark='#201814', void='#100c0a', glass='#ffd070', tracery='#b06a30', ivory='#f0e8d0', ebony='#26221f', steel='#707070', hide='#b07a50', pedal='#b08048', woodb='#8a6042', woodx='#7a5038', woody='#7a5038', woodz='#7a5038')

# ───────────────────────── 칠 ─────────────────────────
BRASS = lambda h, s, v: (h > 27.5) & (h < 58) & (s > .28) & (v > .27)
CLS.update(pwood=lambda h, s, v: ((h < 28) | (h > 350)) & (s > .24) & (v > .13) & (v < .80), pgold=BRASS, ppipe=BRASS, pline=lambda h, s, v: (v < .21) & dil(BRASS(h, s, v), 6), pglass=lambda h, s, v: (h > 26) & (h < 62) & (v > .66) & (s < .80), ptrace=lambda h, s, v: (h > 14) & (h < 40) & (s > .42) & (v > .22) & (v < .82),
           phide=lambda h, s, v: (h > 12) & (h < 34) & (s > .30) & (v > .16) & (v < .82), ppedal=lambda h, s, v: (h > 18) & (h < 42) & (s > .36) & (v > .38), psteel=lambda h, s, v: (s < .30) & (v > .18) & (v < .72))
def lens(p, sh):
    """정면도의 원근: 발판은 앞으로 나와서 조금 아래에 그려져 있다"""
    if abs(sh.yaw) > .1: return p
    q = p.copy(); q[:, 1] -= .044 * smooth(.22, .44, p[:, 2]) * (p[:, 1] < .136); return q
def disc(p, sh):
    """비스듬히 앉은 눈을 도면의 정면 원에 맞춘다"""
    q = (p - EYE) @ rot('y', YAW); return (q * (1, 1, 0) + EYE).astype(F4)
class Pippe(Painter):
    FILL, BLOT = 1, .14
    PAL = {**Painter.PAL, 'pwood': '#744a33', 'pgold': '#b8924c', 'phide': '#9a6c47', 'psteel': '#6b6053', 'ptrace': '#96591f', 'pglass': '#f6cf74', 'ppedal': '#a5733f'}; KEEP = {**Painter.KEEP, 'pwood': .85, 'pgold': .88, 'ppipe': .88, 'phide': .8, 'psteel': .8, 'ptrace': .9, 'pglass': .9, 'ppedal': .85}; PAL0 = {**Painter.PAL0, 'pwood': hexc('#744a33'), 'pgold': hexc('#b38f4d'), 'ppipe': hexc('#b38f4d'), 'phide': hexc('#96683f'), 'psteel': hexc('#6e675e'), 'ptrace': hexc('#96591f'), 'pglass': hexc('#f6cf74'), 'ppedal': hexc('#a5733f')}
    def run(s):
        ok = s.at.ok.astype(F4); n = blur(ok, 2)
        for _ in range(2): s.ao = np.where(s.at.ok, blur(s.ao * ok, 2) / np.maximum(n, 1e-6), s.ao).astype(F4)
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def edge(s, c, w=.0032, ink=.92, k=.42, a=.0050, b=.0115):
        """모서리의 먹선과 그 곁의 닳은 빛"""
        n = n3(s.P, 34, 81); l = smooth(a, a * 1.35, s.ed) * smooth(b, b * .70, s.ed + (n - .5) * .0050) * smooth(.40, .50, fbm(s.P, 17, 83, 2)); c = clamp(c * (1 + k * l)[:, None]); w = w * (.72 + .56 * n3(s.P, 21, 84)); return mixc(c, INK, smooth(w * 1.30, w * .72, s.ed) * smooth(.10, .20, n3(s.P, 24, 82)) * ink)
    # ── 나무 ──
    def wood(s, ax, base='pwood', views='FSBT', k=.92, warp=lens, tone=1.0, cls='pwood', lines=1.0, hat=.85, P=None):
        """결을 따라 길게 끊긴 띠와 갈라진 먹선. P: 결을 곧게 편 자리"""
        b = hexc(s.PAL[base]); i = 'xyz'.index(ax); o = [j for j in range(3) if j != i]; P = (s.P if P is None else P).copy(); e = np.abs(s.N[:, i]) > .72; j = 2 if i == 0 else 0; P[np.ix_(e, [i, j])] = P[np.ix_(e, [j, i])]      # 마구리: 낙서처럼 보이는 나이테 대신 결을 눕힌다
        def S(t): r = np.ones(3, F4); r[i] = t; return r
        q = P.copy(); w = (fbm(P * S(.55), 3.6, 71, 2) - .5); q[:, o[0]] += w * .075; q[:, o[1]] += w * .055
        c = s.tone(b, .045, 9); g = fbm(q * S(.075), 15, 72, 2); c = c * lerp(.84, 1.0, smooth(.40, .47, g))[:, None] * (1 + .13 * smooth(.545, .60, g))[:, None]; c = c * (1 + (n3(q * S(.03), 88, 73) - .5) * .15)[:, None]
        for f, h, sd, br in ((17, .045, 74, .50), (34, .060, 75, .58)): n = n3(q * S(.055), f, sd); c = mixc(c, c * .36, line(n - .5, h, h * .55) * smooth(br - .04, br + .05, n3(q * S(.20), 11, sd + 9)) * .80 * lines)
        s.FILL = .45; c = c * tone; c, w = s.art(c, cls, b * tone, views, gate=smooth(.0030, .0085, np.where(s.a('gd') > 0, s.a('gd'), s.ed)), close=5, cut=2, k=k, warp=warp) if views else (c, 0)
        c = c * (1 + .07 * smooth(.2, .9, s.N[:, 1]))[:, None]; c = s.edge(c)
        if views: f = np.where((s.P[:, :1] < 0) & ~((s.P[:, 2:] < -.36) & (s.P[:, 1:2] > .87)), A((-1, 1, 1), F4), 1).astype(F4); c = mixc(c, INK, project(s.P * f, s.N * f, [s.sheets[v] for v in 'FSB'], 'pline', .35, .75, 0, 0, warp=warp)[1] * .92)      # 장식 둘레에 그려진 먹선 (왼쪽 절반은 오른쪽을 뒤집어 본다)
        c = s.grime(c, .75, .80); s.end(c, 0.0, hat=hat)
    def m_woodx(s):
        q = s.P.copy(); x, y, z = s.P.T; k = (y > 1.93) & (z > -.285) & (np.abs(x) < .475); q[k, 1] -= (vault(x[k]) - 2.135).astype(F4); k = (y > 1.80) & (z < -.38); q[k, 1] += .222 * (x[k] / .57) ** 2; s.wood('x', P=q)
    def m_woody(s): s.wood('y')
    def m_woodz(s): s.wood('z')
    def m_woodb(s): q = (s.P - A(BN, F4)) @ np.stack([BD, UP, BP], 1).astype(F4); q[:, 1] -= q[:, 0] * np.where(q[:, 1] > .08 + .03 * q[:, 0], .16, -.09).astype(F4); s.wood('x', tone=1.06, views='', P=q)
    def m_pedal(s): s.wood('z', tone=1.0, base='ppedal', cls='ppedal')
    def m_dark(s): c = s.tone(hexc('#24160f'), .10, 12); q = s.P @ A([1, .55, .3], F4); c = mixc(c, INK, line(np.abs((q * 34) % 1 - .5), .16, .06) * .55 * smooth(.35, .6, n3(s.P, 9, 85))); s.end(c, 0.0, hat=.2)
    # ── 쇠붙이 ──
    def grime(s, c, k=0.5, ink=0.75): return mixc(c * (1 - k * smooth(.70, .20, s.AO) * .55)[:, None], INK, smooth(.30, .12, s.AO) * ink * (.6 + .4 * n3(s.P, 40, 3)))
    def brass(s, views='', base='pgold', cls='pgold', col=None, k=.93, met=1.0, scr=.5, patina=.7, warp=lens, lo=.28, hi=.72, band=None):
        """놋쇠와 쇠: 수채 얼룩, 갈색으로 눌린 틈, 긁힘, 먹선"""
        b = hexc(s.PAL[base] if col is None else col); D = s.P; c = s.tone(b, .08, 9); f = fbm(D, 8.5, 61, 3); c = c * (1 - .20 * patina * smooth(.52, .70, fbm(D, 13, 41, 3)) + s.BLOT * (smooth(.47, .50, f) + smooth(.58, .61, f) - .9))[:, None]
        if band is not None: c = c * band[:, None]
        if views: c, w = s.art(c, cls, b, views, lo, hi, k, 4, 2, gate=smooth(.0020, .0065, s.ed), warp=warp)
        y = s.N[:, 1]; c = c * (1 + .24 * smooth(.25, .75, y) - .34 * smooth(.12, .75, -y))[:, None]
        c = mixc(c, b * A((.42, .34, .28), F4), clamp(smooth(.74, .30, s.AO) * .70)); q = D @ A([[.7, .5, .1], [-.5, .8, .2], [.1, -.2, .95]], F4).T
        g = smooth(.84, .89, n3(q * A((11, 120, 45), F4), 1.0, 51)) * smooth(.54, .68, n3(D, 10, 52)) * scr; c = c * (1 - g * .30)[:, None]; g = smooth(.85, .90, n3(q[:, [1, 0, 2]] * A((12, 130, 45), F4), 1.0, 53)) * smooth(.55, .70, n3(D, 9, 54)) * scr; c = c * (1 + g * .32)[:, None]
        c = clamp(c * (1 + .28 * smooth(60, 160, s.cv) * smooth(.40, .55, fbm(D, 20, 9, 2)))[:, None]); c = s.edge(c, .0026, .88, .36, .0038, .0092); s.end(mixc(c, INK, smooth(.26, .10, s.AO) * .8), met, hat=.6)
    TUBE = [(-180, 1.02), (-164, 1.24), (-140, 1.04), (-117, .86), (-96, .66), (-58, .84), (-28, 1.24), (-9, 1.05), (14, .90), (38, .72), (100, .90), (124, 1.06), (180, 1.02)]      # 관을 도는 각마다의 붓띠
    def m_gold(s):
        n = getattr(s.p, 'node', ''); pipe = n[:4] == 'pipe'; r = s.a('bore'); t = None
        if pipe: a = np.degrees(np.arctan2(s.a('sa'), s.a('ca'))) + (n3(s.P * A((1, .35, 1), F4), 14, 91) - .5) * 7; t = np.full(len(a), s.TUBE[0][1], F4); [np.copyto(t, t + (v - u) * smooth(x - 2.2, x + 2.2, a)) for (_, u), (x, v) in zip(s.TUBE, s.TUBE[1:])]; t = np.where(s.a('ca') ** 2 + s.a('sa') ** 2 > .5, t, 1).astype(F4)
        s.FILL, s.BLOT = (0, .02) if pipe else (1, .07); s.brass('F' if pipe else 'FSBT', cls='ppipe' if pipe else 'pgold', warp=disc if n == 'eyeL' else lens, lo=.12 if pipe else .28, hi=.50 if pipe else .72, scr=.2 if pipe else .5, patina=.12 if pipe else .45, band=t)
        if r.max() > 0: y, x = s.at.iy[s.t], s.at.ix[s.t]; k = smooth(.0, .28, r); s.rgb[y, x] = mixc(mixc(s.rgb[y, x], hexc('#6d4a22'), smooth(.01, .06, r) * .75), hexc('#140d08'), k * .95); s.met[y, x] *= 1 - .8 * k
    def m_rod(s): s.brass(patina=.4)
    def m_rivet(s): s.brass(col='#d2a856', scr=0, patina=.3)
    def m_steel(s): s.FILL, s.BLOT = 1, .05; s.brass('', 'psteel', 'psteel', scr=.7, patina=.3)
    def m_void(s): s.end(s.tone(hexc('#120c09'), .05), 0.0, occ=np.full(len(s.P), .3, F4), hat=0.0)
    # ── 건반 ──
    def m_ivory(s): d = (s.P - A(KO, F4)) @ A(KR, F4); c = s.tone(hexc('#efe5cb'), .030, 20); c = mixc(c, hexc('#d8c79c'), smooth(.13, -.02, d[:, 1] - lf(s.P[:, 0])) * smooth(.45, .75, fbm(s.P, 22, 86, 2)) * .5); c = c * lerp(1.0, .80, smooth(.10, .28, d[:, 1] - lf(s.P[:, 0])))[:, None]; c = c * (1 - .16 * smooth(.6, .2, s.N @ A(KN, F4)))[:, None]; s.end(s.grime(s.edge(c, .0021, .88, .0), .6, .9), 0.0, hat=.35)
    def m_ebony(s): d = (s.P - A(KO, F4)) @ A(KR, F4); c = s.tone(hexc('#211c1a'), .08, 24); c = mixc(c, hexc('#6e6660'), smooth(.0050, .0066, s.ed) * smooth(.0110, .0092, s.ed) * (s.N @ A(KN, F4) > .7) * smooth(.30, .42, n3(s.P, 30, 87)) * .8); s.end(c, 0.0, hat=.1)
    # ── 눈 ──
    def m_glass(s):
        q = (s.P - A(EYE, F4)) @ A(rot('y', YAW), F4); r = np.hypot(q[:, 0], q[:, 1]) / .105; b = hexc(s.PAL['pglass']); c, w = s.art(s.tone(b, .05, 14), 'pglass', b, 'F', close=2, cut=1, warp=disc, vis=False); c = mixc(c, hexc('#ffb648'), .40 + .25 * smooth(.45, 1.0, r)); c = mixc(c, hexc('#fff0bd'), smooth(.62, .10, np.hypot(q[:, 0] - .004, q[:, 1] + .030) / .105) * .55); s.end(c, 0.0, occ=np.ones(len(r), F4), hat=0.0, glow=1.0)
    def m_tracery(s): b = hexc(s.PAL['ptrace']); c, w = s.art(s.tone(b, .08, 20), 'ptrace', b, 'F', close=3, cut=1, warp=disc, vis=False); c = s.edge(c, .0022, .75, .55, .0030, .0070); s.end(s.grime(c, .5, .6), .25, hat=.3, glow=.16)
    # ── 가죽 풀무 ──
    def m_hide(s):
        f = s.a('fold'); b = hexc(s.PAL['phide']); c = s.tone(b, .08, 11); c = c * (1 + (fbm(s.P, 34, 5, 2) - .5) * .12)[:, None]; c = c * lerp(.60, 1.14, smooth(-.35, .35, s.N[:, 1]))[:, None] * lerp(.80, 1.0, smooth(.05, .5, f))[:, None]; q = s.P @ A(BD, F4)
        g = smooth(.62, .68, n3(np.stack([q * 7, f * 10, s.P[:, 1] * 3], 1), 1.0, 89)) * smooth(.45, .60, n3(s.P, 8, 90)); c = c * (1 - .30 * g)[:, None]; c = clamp(c * (1 + .30 * smooth(.80, .88, f + (n3(s.P, 20, 88) - .5) * .10))[:, None]); c = mixc(c, INK, np.maximum(smooth(.075, .030, f), smooth(.955, .985, f)) * .88); s.end(s.grime(c, .7, .8), 0.0, hat=.8)
