"""입체 눈. 안구(흰자와 오목하게 파인 홍채), 두께가 있는 눈꺼풀, 속눈썹, 눈썹을 만들고 표정마다의 모양을 변형 목표(mesh.morph)로 단다.
눈꺼풀 곡선은 표정 도면에서 읽은 앞모습 좌표이고, 깊이는 안구와 얼굴 겉면에서 셈한다. 한쪽(+x)만 만들고 반대쪽은 거울 짝이다"""
from kit import *

def path(P, n, ends=0.0):
    """점들을 매끈하게 이어 n+1개로 고르게 나눈다. ends: 양 끝을 촘촘하게"""
    P = A(P, float); q = spline(np.c_[P, np.zeros(len(P))], 400, k=.5)[:, :2]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, 1, n + 1); t = t + ends * (smooth(0, 1, t) - t)
    return np.stack([np.interp(t * L[-1], L, q[:, i]) for i in (0, 1)], 1)

class Eyes:
    N = 26                                   # 눈꺼풀 한 장의 마디 수
    def __init__(s, H, ball, loop, lids, brows, iris, wide_iris, th=.0026, dish=.0034, lash=None, low=(.22, .74), sparks=((-.0060, .0042, .0030), (.0052, -.0062, .0013)), shut=None, spikes=None, blend=(.44, .88), rings=(0, .03, .08, .16, .27, .40, .55, .70, .85, 1.0)):
        """H(x,y): 얼굴 겉면 z. ball: 안구 (cx,cy,cz,rx,ry,rz). loop: 눈꺼풀 조각의 바깥 테두리 (cx,cy,a,b).
        lids: {표정: (윗선, 아랫선)} 안쪽 → 바깥쪽, brows: {표정: (윗선, 아랫선)}, iris: (cx,cy,rx,ry)
        shut: 감은 눈의 속눈썹 두께, spikes: {표정: [(뿌리, 끝, 반너비, 휨)]} 속눈썹에서 갈라져 나온 가닥"""
        s.H, s.ball, s.loop, s.th, s.dish, s.iris, s.wide = H, ball, loop, th, dish, iris, wide_iris
        s.low, s.sparks, s.spk = low, sparks, spikes
        s.G = list(rings); s.blend = blend                      # 눈꺼풀이 안구에서 얼굴로 옮겨 가는 자리 (loop 비율)
        s.shut = shut or [(0, .0006), (.05, .0030), (.11, .0024), (.3, .0040), (.55, .0046), (.8, .0042), (.93, .0034), (1.0, .0024)]
        s.lash = lash or [(0, .0008), (.05, .0034), (.10, .0022), (.20, .0034), (.42, .0043), (.70, .0043), (.86, .0047), (.95, .0054), (1.0, .0060), (1.06, .0038), (1.13, .0019), (1.20, .0002)]
        s.E = {}
        for k, (u, l) in lids.items():
            U = path(u, s.N, .35); L = path(l, s.N, .35); L[0], L[-1] = U[0], U[-1]
            s.E[k] = np.vstack([U, L[-2:0:-1]])                    # 안쪽 구석 → 위 → 바깥 구석 → 아래
        s.B = {k: (path(t, 26), path(b, 26)) for k, (t, b) in brows.items()}
    # ── 깊이 ──
    def bz(s, x, y):
        cx, cy, cz, rx, ry, rz = s.ball; return cz + rz * np.sqrt(np.maximum(1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2, .015))
    def q(s, x, y): cx, cy, a, b = s.loop; return np.hypot((x - cx) / a, (y - cy) / b)
    def env(s, x, y):
        """눈꺼풀이 미끄러지는 면: 안구를 감싸다가 테두리에서 얼굴과 만난다"""
        q = s.q(x, y); h = s.H(x, y); return np.where(q < 1, lerp(s.bz(x, y) + s.th, h, smooth(*s.blend, q)), h)
    # ── 조각 ──
    def _mesh(s, f, keys, **o):
        """f(표정) → 격자 점들. 기본 표정의 격자에 나머지 표정을 변형으로 단다"""
        g = grid(f('normal'), **o); g.morph = {k: grid(f(k), **o).v for k in keys}; return g
    def lids(s):
        n = 2 * s.N; an = np.r_[np.pi - np.pi * np.linspace(0, 1, s.N + 1), -np.pi * np.linspace(0, 1, s.N + 1)[1:-1]]
        cx, cy, a, b = s.loop; O = np.stack([cx + a * np.cos(an), cy + b * np.sin(an)], 1)
        G = s.G
        def f(k):
            E, E0 = s.E[k], s.E['normal']; rows = []
            z = s.env(E[:, 0], E[:, 1]); zb = s.bz(E[:, 0], E[:, 1])
            rows.append(np.c_[E, np.minimum(zb - .0016, z - .003)]); rows.append(np.c_[E, z - .0014])
            for g in G:
                # 눈을 감아도 쌍꺼풀 위쪽은 조금만 따라 내려온다
                P = lerp(E0, O, g) + (E - E0) * (1 - float(smooth(0, .75, g))); rows.append(np.c_[P, s.env(P[:, 0], P[:, 1]) + lerp(.0005, .0001, float(smooth(.82, 1, g))) - .0008 * (1 - min(g / .05, 1)) ** 2])
            return np.stack(rows)[:, ::-1]
        m = s._mesh(f, [k for k in s.E if k != 'normal'], closed_u=True)
        # 앞에서 편 그림 자리. 두께 면은 눈 안쪽 빈자리에 눕힌다
        E = s.E['normal']; T = norm(np.roll(E, -1, 0) - np.roll(E, 1, 0)); I = np.stack([T[:, 1], -T[:, 0]], 1); u = m.v[:, :2].copy(); u[:n] = (E + I * .0030)[::-1]; u[n:2 * n] = (E + I * .0006)[::-1]; m.uv = u[m.f]
        r = np.repeat(np.r_[-2, -1, G], n); up = np.tile((np.arange(n) <= s.N)[::-1] * 1.0, len(G) + 2); m.attr['ring'] = r.astype(float); m.attr['upper'] = up
        return facing(m)
    def eyeball(s):
        n = 44; an = np.linspace(0, TAU, n, endpoint=False); D = np.stack([np.cos(an), np.sin(an)], 1)
        cx, cy, a, b = s.loop; O = np.stack([cx + a * .83 * np.cos(an), cy + .0006 + b * .93 * np.sin(an)], 1)
        R = [.16, .34, .52, .68, .80, .90, .97, 1.0]; G = [.06, .16, .30, .46, .64, .82, 1.0]
        def f(k):
            ix, iy, rx, ry = s.wide if k == 'wide' else s.iris; c = A((ix, iy)); rows = []
            for r in R:
                P = c + D * A((rx, ry)) * r; rows.append(np.c_[P, s.bz(P[:, 0], P[:, 1]) - s.dish * (1 - r * r)])
            rim = c + D * A((rx, ry))
            for g in G: P = lerp(rim, O, g); rows.append(np.c_[P, s.bz(P[:, 0], P[:, 1])])
            return np.stack(rows)
        def build(k):
            Q = f(k); ix, iy, *_ = s.wide if k == 'wide' else s.iris; return join([grid(Q, closed_u=True), fan(Q[0], (ix, iy, s.bz(ix, iy) - s.dish), flip=True)])
        m = build('normal'); m.morph = {'wide': build('wide').v}; m.uv = flat_uv(m)
        # 칠에 쓰는 값: 홍채 가운데에서 잰 거리(1이 테두리)와 자리
        rr = np.r_[np.repeat(np.r_[R, 1 + A(G)], n), np.repeat(R[0], n), 0.0]; m.attr['rho'] = rr
        ix, iy, rx, ry = s.iris; m.attr['iu'] = (m.v[:, 0] - ix) / rx; m.attr['iv'] = (m.v[:, 1] - iy) / ry
        return facing(m)
    def lashes(s):
        W = A(s.lash); n = s.N; m = int(round(n * (W[-1, 0] - 1))); idx = np.r_[np.arange(n + 1), n + 1 + np.arange(m)]
        def f(k):
            E = s.E[k][idx].copy(); t = np.r_[np.linspace(0, 1, n + 1), 1 + (np.arange(m) + 1) / n]; w = np.interp(t, W[:, 0], W[:, 1])
            if np.abs(s.E[k][1:n] - s.E[k][:n:-1]).max() < 1e-6:
                d = norm(E[n] - E[n - 2]); E[n + 1:] = E[n] + d * (np.arange(m) + 1)[:, None] * .0005; w = np.interp(t, [q[0] for q in s.shut] + [1.0 + m / n], [q[1] for q in s.shut] + [.0002])
            T = np.gradient(E, axis=0); T = norm(T); 
            for _ in range(3): T = norm(T + .5 * (np.vstack([T[:1], T[:-1]]) + np.vstack([T[1:], T[-1:]])))
            N = np.stack([-T[:, 1], T[:, 0]], 1); rows = []                    # 진행 방향의 왼쪽 = 눈 바깥
            for a, z in ((-.10, -.0010), (.02, .0010), (.30, .0024), (.66, .0026), (1.0, .0017), (.70, .0002)):
                P = E + N * (w * a)[:, None]; rows.append(np.c_[P, s.env(P[:, 0], P[:, 1]) + z * clamp(w / .0030, .25, 1)])
            return np.stack(rows, 1)
        m = facing(s._mesh(f, [k for k in s.E if k != 'normal'], closed_u=True), True)
        return join([m, s.spikes()]) if s.spk else m
    def spikes(s, n=7):
        """속눈썹 가닥. 뿌리에서 끝으로 휘어 나가며 얼굴에서 살짝 뜬다"""
        S = np.linspace(0, 1, n)[:, None]
        def one(k, i):
            p, q, w, b = s.spk.get(k, s.spk['normal'])[i]; p, q = A(p, float), A(q, float); a = q - p; c = (p + q) / 2 + A((-a[1], a[0])) * b
            P = (1 - S) ** 2 * p + 2 * S * (1 - S) * c + S ** 2 * q; T = norm(np.gradient(P, axis=0) + 1e-9); N = np.stack([-T[:, 1], T[:, 0]], 1); W = np.maximum(w * (1 - S[:, 0]) ** .75, .00005); L = np.linalg.norm(a)
            z = s.env(P[:, 0], P[:, 1]) + .0016 + min(L * .30, .0036) * S[:, 0] ** 1.3; rows = []
            for u, h in ((1, 0), (.45, .62), (-.45, .62), (-1, 0), (0, -.5)): X = P + N * (W * u)[:, None]; rows.append(np.c_[X, z + W * h])
            return grid(np.stack(rows, 1), closed_u=True)
        out = []
        for i in range(len(s.spk['normal'])):
            g = one('normal', i); g.morph = {k: one(k, i).v for k in s.E if k != 'normal'}; out.append(facing(g, True))
        return join(out)
    def lower(s):
        n = s.N
        def f(k):
            L = np.vstack([s.E[k][0], s.E[k][:n - 1:-1]]); u = np.linspace(s.low[0], s.low[1], 15) * (len(L) - 1); i = np.minimum(u.astype(int), len(L) - 2); P = L[i] + (L[i + 1] - L[i]) * (u - i)[:, None]
            w = .00085 * np.sin(np.linspace(0, np.pi, 15)) ** .5; T = norm(np.gradient(P, axis=0)); N = np.stack([T[:, 1], -T[:, 0]], 1); rows = []
            for a, z in ((-.3, -.0008), (.2, .0007), (1.0, .0008), (1.5, -.0004)): q = P + N * (w * a)[:, None]; rows.append(np.c_[q, s.env(q[:, 0], q[:, 1]) + z])
            return np.stack(rows, 1)
        return facing(s._mesh(f, [k for k in s.E if k != 'normal'], closed_u=True), True)
    def brow(s):
        def f(k):
            T, B = s.B[k]; rows = []
            for v, z in ((0, -.0010), (.06, .0008), (.22, .0019), (.5, .0024), (.78, .0019), (.94, .0008), (1, -.0010)): P = lerp(B, T, v); rows.append(np.c_[P, s.env(P[:, 0], P[:, 1]) + z])
            return np.stack(rows, 1)
        m = s._mesh(f, [k for k in s.B if k != 'normal']); n = 27
        m.attr['bv'] = np.tile(A([0, .06, .22, .5, .78, .94, 1]), n); m.attr['bu'] = np.repeat(np.linspace(0, 1, n), 7); m.morph = {'b_' + k: x for k, x in m.morph.items()}; return facing(m)
    def spark(s, side):
        """눈동자의 빛점. 양쪽 눈 모두 보는 사람의 왼쪽 위에 뜬다"""
        out = []
        for dx, dy, r in s.sparks:
            an = np.linspace(0, TAU, 14, endpoint=False)
            def f(k, dx=dx, dy=dy, r=r):
                ix, iy, rx, _ = s.wide if k == 'wide' else s.iris; g = rx / s.iris[2]; x = ix * side + dx * g; y = iy + dy * g; P = np.stack([x + np.cos(an) * r * g, y + np.sin(an) * r * 1.08 * g], 1)
                q = lambda P, o: np.c_[P, s.bz(P[..., 0] * side, P[..., 1]) + o]
                return join([fan(q(P, .0002), np.r_[x, y, s.bz(x * side, y) + .0007])])
            m = f('normal'); m.morph = {'wide': f('wide').v}; out.append(m)
        r = join(out); r.uv = flat_uv(r); return facing(r)
    def hole(s, m, q=.95, snap=False):
        """머리 메시에서 눈꺼풀 조각이 덮는 자리를 뚫고, 둘레를 조각 바로 밑에 붙인다. snap: 구멍 둘레를 조각의 테두리에 맞춰 당긴다"""
        x, y = np.abs(m.v[:, 0]), m.v[:, 1]; e = s.q(x, y); g = (e < 1.35) & (m.v[:, 2] > .045); m.v[g, 2] = lerp(s.H(x[g], y[g]) - .0004, m.v[g, 2], smooth(1.04, 1.34, e[g]))
        k = (s.q(np.abs(m.v[:, 0]), m.v[:, 1]) < q) & (m.v[:, 2] > .045); g = ~k[m.f].all(1); m.f = m.f[g]; m.uv = None if m.uv is None else m.uv[g]
        if snap:
            f = m.f; e = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)]); e = np.sort(e[e[:, 0] != e[:, 1]], 1); u_, n_ = np.unique(e, axis=0, return_counts=True); b = np.unique(u_[n_ == 1])
            b = b[(s.q(np.abs(m.v[b, 0]), m.v[b, 1]) < 1.5) & (m.v[b, 2] > .045)]; cx, cy, a, c = s.loop; sg = np.sign(m.v[b, 0]); dx, dy = (np.abs(m.v[b, 0]) - cx) / a, (m.v[b, 1] - cy) / c; r = np.hypot(dx, dy)
            X_, Y_ = cx + dx / r * a * .975, cy + dy / r * c * .975; m.v[b] = np.c_[X_ * sg, Y_, s.H(X_, Y_) - .0003]; m.n = None
        # 구멍 둘레의 정점은 면을 줄일 때 움직이지 않는다
        m.attr['lock'] = ((s.q(np.abs(m.v[:, 0]), m.v[:, 1]) < q + .16) & (m.v[:, 2] > .045)) * 1.0
        return m
def flat_uv(m): return m.v[m.f][:, :, :2].copy()
def facing(m, closed=False):
    """면이 바깥을 보게 한다: 열린 조각은 앞(+z), 닫힌 조각은 부피로 가린다"""
    a, b, c, d = (m.v[m.f[:, i]] for i in range(4)); fn = np.cross(c - a, d - b)
    if closed: bad = volumes(m, components(m))[0].sum() < 0
    else: bad = (fn[:, 2]).sum() < 0
    return m.flip() if bad else m
def posed(m, w):
    """변형 무게를 섞은 메시 (미리 보기용). w: {목표: 무게}"""
    r = m.copy(); r.v = m.v + sum((m.morph[k] - m.v) * x for k, x in w.items() if k in m.morph) if any(k in m.morph for k in w) else m.v.copy(); r.n = None; return r
