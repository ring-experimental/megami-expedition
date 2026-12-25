"""두상 만들기. 높이마다의 가로 단면(앞 → 볼 → 옆 → 뒤)을 이어 얼굴을 빚고, 코와 입 둘레를 얹고, 턱 밑을 잘라 낸다.
인물마다 단면 표와 몇 가지 치수만 다르다 (kai_head.py, lyra_head.py)"""
from kit import *

class Skull:
    """rows: [(y, [(x, z) 앞에서 뒤로])]. 세로축(0, zc)에서 본 거리 R(각, 높이)로 바꿔 둔다"""
    def __init__(s, rows, zc=0.012, na=361, ny=321):
        rows = sorted(rows); ys = A([r[0] for r in rows], float); s.zc = zc
        s.a = np.linspace(0, math.pi, na); T = []
        for y, P in rows:
            P = A(P, float); q = spline(np.c_[P[:, 0], np.zeros(len(P)), P[:, 1]], 400, k=.5)
            # 좌우 대칭이라 앞뒤 끝에서 매끈하게 이어지도록 거울 점을 붙여 푼다
            M = np.vstack([P[2:0:-1] * A((-1, 1)), P, P[-2:-4:-1] * A((-1, 1))]); q = spline(np.c_[M[:, 0], np.zeros(len(M)), M[:, 1]], 900, k=.5)
            an = np.arctan2(q[:, 0], q[:, 2] - zc); r = np.hypot(q[:, 0], q[:, 2] - zc); o = np.argsort(an); an, r = an[o], r[o]
            T.append(np.interp(s.a, an, r))
        T = A(T); s.y0, s.y1 = ys[0], ys[-1]; s.y = np.linspace(s.y0, s.y1, ny)
        # 높이 방향은 자연 3차 스플라인
        n = len(ys); h = np.diff(ys); K = np.zeros((n, n)); B = np.zeros((n, T.shape[1])); K[0, 0] = K[-1, -1] = 1
        for i in range(1, n - 1): K[i, i - 1], K[i, i], K[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; B[i] = 6 * ((T[i + 1] - T[i]) / h[i] - (T[i] - T[i - 1]) / h[i - 1])
        m = np.linalg.solve(K, B); i = np.clip(np.searchsorted(ys, s.y) - 1, 0, n - 2); t = (s.y - ys[i])[:, None]; H = h[i][:, None]
        s.T = T[i] + t * ((T[i + 1] - T[i]) / H - H * (2 * m[i] + m[i + 1]) / 6) + t * t * m[i] / 2 + t ** 3 * (m[i + 1] - m[i]) / (6 * H)
    def R(s, an, y):
        u = clamp(np.abs(an) / math.pi, 0, 1) * (len(s.a) - 1); v = clamp((y - s.y0) / (s.y1 - s.y0), 0, 1) * (len(s.y) - 1)
        i, j = np.minimum(u.astype(int), len(s.a) - 2), np.minimum(v.astype(int), len(s.y) - 2); fu, fv = u - i, v - j; T = s.T
        return (T[j, i] * (1 - fu) + T[j, i + 1] * fu) * (1 - fv) + (T[j + 1, i] * (1 - fu) + T[j + 1, i + 1] * fu) * fv
    def f(s, p, add=None):
        """대략의 거리 함수. add(x, y): 앞으로 더 내미는 높이 (코, 입)"""
        def g(p):
            an = np.arctan2(p[:, 0], p[:, 2] - s.zc); r = np.hypot(p[:, 0], p[:, 2] - s.zc); q = s.R(an, p[:, 1])
            if add is not None: q = q + add(p[:, 0], p[:, 1]) * np.maximum(np.cos(an), 0) * (np.abs(an) < 1.2)
            return r - q
        e = 6e-4; d = g(p); G = np.stack([(g(p + v) - g(p - v)) / (2 * e) for v in np.eye(3) * e], 1)
        return d / np.maximum(np.linalg.norm(G, axis=1), 1.0) + np.maximum(p[:, 1] - s.y1, 0) + np.maximum(s.y0 - p[:, 1], 0)

def sections(chin, eye, zg, table, eb=2.25, n=11, m=9, rows=27):
    """얼굴 단면을 몇 값으로 적은 표에서 만든다. 눈에서 턱끝까지를 1로 놓고, 앞뒤(z)는 미간 zg에서 .95 물러난 축에서 잰다.
    table: (높이 t: 턱끝 0 · 눈 1, 앞 가운데, 반너비, 가장 넓은 자리의 앞뒤, 둥글기, 뒤). 둥글기 2가 타원이고 클수록 앞면이 넓게 펴지며 볼에서 돌아간다.
    둥글기와 볼의 자리는 VRoid 기본 모델(Base_Male·Base_Female, CC0)의 단면을 재서 참고했다"""
    L = eye - chin; C = zg - .95 * L; K = A(table, float); T = np.linspace(K[0, 0], K[-1, 0], rows); V = curve1([tuple(r) for r in K], T); out = []
    f, b = np.linspace(0, np.pi / 2, n), np.linspace(np.pi / 2, 0, m)[1:]
    for t, (z0, w, zw, e, zb) in zip(T, V):
        F = np.c_[w * np.sin(f) ** (2 / e), zw + (z0 - zw) * np.cos(f) ** (2 / e)]; B = np.c_[w * np.sin(b) ** (2 / eb), zw + (zb - zw) * np.cos(b) ** (2 / eb)]
        P = np.vstack([F, B]) * L; P[:, 1] += C; P[np.abs(P[:, 0]) < 1e-6, 0] = 0; q = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > .0012]; q[-1] = True; out.append((chin + t * L, P[q]))
    return out

def front(sdf, x, y, z0=0.30, n=40):
    """앞에서 (x, y)로 들어가 겉면에 닿는 z"""
    x, y = np.broadcast_arrays(A(x, float), A(y, float)); sh = x.shape; x, y = x.ravel(), y.ravel(); z = np.full(len(x), z0)
    for _ in range(n):
        d = sdf(np.stack([x, y, z], 1)); z = z - np.maximum(d, -.004) * .8
        if np.abs(d).max() < 2e-5: break
    return z.reshape(sh)
def table(keys):
    """(y, 값) 표를 매끈하게 읽는 함수"""
    K = sorted(keys); y = A([k[0] for k in K], float); v = A([k[1] for k in K], float)
    d = np.gradient(v, y)
    def f(q):
        q = clamp(q, y[0], y[-1]); i = np.clip(np.searchsorted(y, q) - 1, 0, len(y) - 2); h = y[i + 1] - y[i]; t = (q - y[i]) / h
        return (2 * t ** 3 - 3 * t * t + 1) * v[i] + (t ** 3 - 2 * t * t + t) * h * d[i] + (3 * t * t - 2 * t ** 3) * v[i + 1] + (t ** 3 - t * t) * h * d[i + 1]
    return f
def bump(x, y, cx, cy, sx, sy): return np.exp(-((x - cx) / sx) ** 2 - ((y - cy) / sy) ** 2)
