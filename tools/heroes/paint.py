"""그림 입히기. 설정화의 선과 색을 부위별로 골라 모델에 옮기고, 도면에 안 보이는 곳은 같은 색과 필치로 채운다"""
from kit import *
from scene import Ref, load
from atlas import raster, sample, curvature

F4 = np.float32
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F4)
def mixc(a, b, k): return a + (b - a) * np.asarray(k, F4)[:, None]
def lum(c): return c[..., 0] * .3 + c[..., 1] * .59 + c[..., 2] * .11
def hsv(c):
    mx, mn = c.max(-1), c.min(-1); d = mx - mn; r, g, b = c[..., 0], c[..., 1], c[..., 2]
    dd = np.where(d < 1e-6, 1, d)
    h = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60
    return h, np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0), mx

# ───────────────────────── 잡음 ─────────────────────────
_R = np.random.RandomState(5)
_PM = _R.permutation(256); _PM = np.r_[_PM, _PM, _PM]; _RV = _R.rand(256).astype(F4)
def n3(p, f=1.0, seed=0):
    """3차원 값 잡음 0..1"""
    q = np.asarray(p, F4) * f + seed * 17.31
    i = np.floor(q).astype(np.int32); t = q - i; t = t * t * (3 - 2 * t); i &= 255
    def h(a, b, c): return _RV[_PM[_PM[_PM[i[:, 0] + a] + i[:, 1] + b] + i[:, 2] + c]]
    x, y, z = t[:, 0], t[:, 1], t[:, 2]
    l = lambda a, b, k: a + (b - a) * k
    return l(l(l(h(0, 0, 0), h(1, 0, 0), x), l(h(0, 1, 0), h(1, 1, 0), x), y), l(l(h(0, 0, 1), h(1, 0, 1), x), l(h(0, 1, 1), h(1, 1, 1), x), y), z)
def fbm(p, f=1.0, seed=0, o=3):
    s, a, w = 0, 0.5, 0
    for k in range(o): s = s + a * n3(p, f * 2.03 ** k, seed + k); w += a; a *= 0.5
    return s / w
def n2(u, v, seed=0): return n3(np.stack([u, v, np.zeros_like(u)], 1), 1.0, seed)
def line(x, w, soft=None):
    """x=0에 그은 선. w 반너비"""
    s = w * 0.45 if soft is None else soft
    return smooth(w + s, w - s, np.abs(x)).astype(F4)

# ───────────────────────── 설정화 ─────────────────────────
CLS = {
    'navy': lambda h, s, v: (h > 185) & (h < 240) & (s > .14) & (v > .13),
    'cream': lambda h, s, v: (h > 24) & (h < 62) & (s > .055) & (s < .34) & (v > .50),
    'red': lambda h, s, v: ((h < 15) | (h > 348)) & (s > .52) & (v > .25),
    'leather': lambda h, s, v: (h > 11) & (h < 31) & (s > .36) & (s < .72) & (v > .17) & (v < .80),
    'brass': lambda h, s, v: (h > 26) & (h < 52) & (s > .28) & (v > .24),
    'trouser': lambda h, s, v: (h > 12) & (h < 40) & (s > .18) & (s < .46) & (v > .13) & (v < .48),
    'skin': lambda h, s, v: (h > 15) & (h < 38) & (s > .18) & (s < .5) & (v > .60),
    'purple': lambda h, s, v: (h > 255) & (h < 325) & (s > .16) & (v > .14),
    'white': lambda h, s, v: (s < .20) & (v > .55),
    'copper': lambda h, s, v: ((h < 34) | (h > 350)) & (s > .34) & (v > .22),
    'steel': lambda h, s, v: (s < .16) & (v > .25) & (v < .84),
    'violetgrey': lambda h, s, v: ((h > 270) | (h < 20)) & (s > .05) & (s < .34) & (v > .14) & (v < .55),
    'any': lambda h, s, v: (s > .055) | (v < .80),
}
def box(m, r):
    """(2r+1) 창의 합 (빠른 형태 연산용)"""
    a = np.pad(m.astype(np.int32), ((r + 1, r), (0, 0))).cumsum(0); a = a[2 * r + 1:] - a[:-2 * r - 1]
    a = np.pad(a, ((0, 0), (r + 1, r))).cumsum(1); return a[:, 2 * r + 1:] - a[:, :-2 * r - 1]
def dil(m, r): return box(m, r) > 0
def ero(m, r): return box(m, r) == (2 * r + 1) ** 2
def blur(x, r):
    a = np.pad(x.astype(np.float64), ((r + 1, r), (0, 0)), mode='edge').cumsum(0); a = (a[2 * r + 1:] - a[:-2 * r - 1]) / (2 * r + 1)
    a = np.pad(a, ((0, 0), (r + 1, r)), mode='edge').cumsum(1); return ((a[:, 2 * r + 1:] - a[:, :-2 * r - 1]) / (2 * r + 1)).astype(F4)

class Sheet(Ref):
    def __init__(s, path, cx, by, u, yaw, flip=False, box_=None, depth0=0.0):
        super().__init__(path, cx, by, u, yaw, flip=flip)
        s.a = s.a[..., :3].astype(F4)
        if box_ is not None:           # 이 장면이 차지한 가로 범위만
            x0, x1 = box_
            if flip: x0, x1 = s.w - x1, s.w - x0
            s.a[:, :x0] = 0.85; s.a[:, x1:] = 0.85
        s.h_, s.s_, s.v_ = hsv(s.a); s.m = {}; s.off = {}
        s.dir = A([math.sin(s.yaw), 0.0, math.cos(s.yaw)])
    def mask(s, cls, close=6, cut=4):
        k = (cls, close, cut)
        if k not in s.m:
            m = CLS[cls](s.h_, s.s_, s.v_)
            m = ero(m, 1); m = dil(m, 1)
            m = ero(dil(m, close), close) if close else m
            m = ero(m, cut) if cut else m
            if cls in s.off: m = m & ~s.off[cls]
            s.m[k] = blur(m, 2)
        return s.m[k]
    def cover(s, cls, *polys):
        """재질 cls에 그림을 옮기지 않을 자리: 모델 좌표(보는 방향의 가로, 높이)의 다각형들. 도면에서만 팔에 가린 옷 따위"""
        X, Y = np.meshgrid(np.arange(s.w) + .5, np.arange(s.h) + .5); off = s.off.setdefault(cls, np.zeros((s.h, s.w), bool))
        for p in polys:
            q = A(p, float); w = q[:, :1] * A((math.cos(s.yaw), 0, -math.sin(s.yaw))) + q[:, 1:] * A((0, 1.0, 0)); x, y = s.px(w); x0, x1, y0, y1 = int(max(x.min(), 0)), int(min(x.max() + 1, s.w)), int(max(y.min(), 0)), int(min(y.max() + 1, s.h)); sub = np.stack([X[y0:y1, x0:x1].ravel(), Y[y0:y1, x0:x1].ravel()], 1); off[y0:y1, x0:x1] |= inside(sub, np.stack([x, y], 1)).reshape(y1 - y0, x1 - x0)
        s.m = {}; return s
    def see(s, V, T, own, step=2):
        """모델을 이 방향에서 본 깊이. 가려진 곳에는 그림을 옮기지 않는다"""
        x, y = s.px(V); P = np.stack([x, y], 1)[T] / step; z = (V @ s.dir)[T]
        W, H = s.w // step + 1, s.h // step + 1
        t, _, _, zb = raster(P, W, H, z)
        s.step, s.zb, s.vid = step, zb, np.where(t >= 0, own[np.maximum(t, 0)], -1)
    def visible(s, P, eps=0.006):
        x, y = s.px(P); i = np.clip((x / s.step).astype(int), 0, s.zb.shape[1] - 1); j = np.clip((y / s.step).astype(int), 0, s.zb.shape[0] - 1)
        z = P @ s.dir
        best = np.zeros(len(P), bool)
        for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            best |= z > s.zb[np.clip(j + b, 0, s.zb.shape[0] - 1), np.clip(i + a, 0, s.zb.shape[1] - 1)] - eps
        return best

def project(P, N, sheets, cls, lo=0.28, hi=0.72, close=6, cut=4, eps=0.006, warp=None, vis=True):
    """텍셀마다 가장 마주 보는 설정화에서 색을 가져온다. 결과: 색, 믿을 만한 정도 0..1"""
    C = np.zeros((len(P), 3), F4); W = np.zeros(len(P), F4)
    for sh in sheets:
        nd = N @ sh.dir
        k = nd > lo
        if not k.any(): continue
        idx = np.nonzero(k)[0]; p = P[idx]
        q = warp(p, sh) if warp else p
        x, y = sh.px(q)
        w = smooth(lo, hi, nd[idx]) * sample(sh.mask(cls, close, cut), x, y)
        if vis: w = w * sh.visible(p, eps)
        k = w > 0.02; idx, x, y, w = idx[k], x[k], y[k], w[k].astype(F4)
        w = w ** 1.5
        C[idx] += sample(sh.a, x, y) * w[:, None]; W[idx] += w
    C /= np.maximum(W, 1e-5)[:, None]
    return C, clamp(W * 1.25).astype(F4)

def flat(c, base, keep, lo=0.40, hi=0.60):
    """그림에 그려진 명암은 옅게 줄이고(게임이 다시 빛을 준다) 먹선은 그대로 둔다"""
    L = max(float(lum(base)), 1e-3)
    r = lum(c) / L
    r2 = np.where(r < 1, 1 - (1 - r) * keep, 1 + (r - 1) * keep)
    k = smooth(lo, hi, r)
    return c * ((r + (r2 - r) * k) / np.maximum(r, 1e-3))[:, None]
INK = hexc('#140e0b')

# ───────────────────────── 재질별 칠 ─────────────────────────
class Painter:
    """texel 묶음을 부위 재질에 맞게 칠한다. 결과 색 rgb, 금속도, 그늘 자리(occ), 해칭, 발광"""
    PAL = {'navy': '#4c617a', 'cream': '#efe0c4', 'red': '#c23f31', 'leather': '#7d5039', 'brass': '#c2934a', 'trouser': '#4d4037', 'skin': '#fbd0a9', 'hair': '#5f4336', 'steel': '#a9adb2', 'sole': '#4a3a30', 'dark': '#2a2220',
           'purple': '#6a4a80', 'white': '#ece9e6', 'silver': '#dcdae2', 'violetgrey': '#5a4a58', 'copper': '#b5683f'}
    KEEP = {'navy': .62, 'cream': .55, 'red': .60, 'leather': .65, 'brass': .55, 'trouser': .75, 'skin': .5, 'purple': .6, 'white': .5, 'steel': .6, 'violetgrey': .7, 'copper': .55}
    def __init__(s, at, ao, sheets):
        s.at, s.ao, s.sheets = at, ao, sheets
        n = at.size
        s.rgb = np.zeros((n, n, 3), F4); s.met = np.zeros((n, n), F4); s.aux = np.ones((n, n, 3), F4); s.aux[..., 2] = 0      # aux: 그늘, 해칭, 발광 (빈 자리의 빛이 멀리서 솔기로 번지지 않게 끈다)
    def begin(s, i):
        at = s.at; s.i = i; s.p = at.parts[i]; s.t = t = at.sel(i)
        s.P = at.vert(t, at.V).astype(F4); s.N = norm(at.vert(t, at.N)).astype(F4)
        s.AO = sample(s.ao, (at.ix[t] + .5) * s.ao.shape[1] / at.size, (at.iy[t] + .5) * s.ao.shape[0] / at.size).astype(F4)
        if 'cv' not in s.p.mesh.attr: s.p.mesh.attr['cv'] = curvature(s.p.mesh)
        s.cv = s.a('cv'); s.bk = s.a('back')
        s.ed = s.a('ed', 1.0) if 'ed' in s.p.mesh.attr else np.full(len(t), 1.0, F4)
        return len(t)
    def a(s, k, d=0.0): return s.at.attr(s.i, s.t, k, d)
    def end(s, c, met=0.0, occ=None, hat=1.0, glow=0.0):
        t = s.t; y, x = s.at.iy[t], s.at.ix[t]
        s.rgb[y, x] = clamp(c); s.met[y, x] = met
        s.aux[y, x, 0] = smooth(0.10, 0.62, s.AO) if occ is None else occ
        s.aux[y, x, 1] = hat; s.aux[y, x, 2] = glow
    def tone(s, base, k=0.07, f=16.0, seed=0):
        """붓으로 칠한 듯 고르지 않은 바탕"""
        n = fbm(s.P * A((1, .55, 1), F4), f, seed, 2); b = n3(s.P, f * 5, seed + 7)
        return base[None] * (1 + (n - .5) * 2 * k + (b - .5) * k * .5)[:, None]
    def grime(s, c, k=0.5, ink=0.75):
        """움푹한 곳은 어둡게, 아주 깊은 틈은 먹으로"""
        c = c * (1 - k * smooth(0.70, 0.20, s.AO) * 0.55)[:, None]
        g = smooth(0.30, 0.12, s.AO) * ink
        return mixc(c, INK, g * (0.55 + 0.45 * n3(s.P, 160, 3)))
    def wear(s, c, k=0.35, w=0.0022, tint=(1.35, 1.30, 1.22)):
        """닳은 모서리"""
        e = np.maximum(smooth(w, w * 0.2, s.ed) if 'ed' in s.p.mesh.attr else 0, smooth(90, 260, s.cv))
        e = e * smooth(.30, .62, fbm(s.P, 60, 9, 2) + .12) * k
        return clamp(c * (1 + (A(tint, F4) - 1)[None] * e[:, None]))
    def stitch(s, c, d=0.010, w=0.0010, k=0.70, brk=0.30):
        """가장자리를 따라가는 바느질 선"""
        if 'ed' not in s.p.mesh.attr: return c
        g = line(s.ed - d - (n3(s.P, 40, 11) - .5) * 0.0012, w * (0.7 + 0.6 * n3(s.P, 55, 12))) * smooth(brk - .08, brk + .08, n3(s.P, 26, 13))
        return mixc(c, INK, g * k * (s.bk < .5))
    def art(s, c, cls, base, views, lo=.28, hi=.72, k=1.0, close=6, cut=4, gate=None, eps=.006, warp=None, keep=None, vis=True):
        """설정화를 옮겨 온다"""
        q, w = project(s.P, s.N, [s.sheets[v] for v in views], cls, lo, hi, close, cut, eps, warp, vis)
        q = flat(q, base, s.KEEP.get(cls, .6) if keep is None else keep)
        ref = s.PAL0.get(cls)
        if ref is not None: q = q * (base / ref)[None]
        w = w * k * (s.bk < .5)
        if gate is not None: w = w * gate
        if s.FILL: c = s.spread(c, q, w, base)
        return mixc(c, clamp(q), w) if np.isscalar(k) or True else c, w
    FILL, BLOT = 0, 0      # 그림이 닿지 않은 자리에 둘레의 색을 번지게 하는 정도, 금속 바탕의 수채 얼룩
    def spread(s, c, q, w, base, h=.018):
        """그림이 닿지 않은 자리: 같은 조각에서 가까운 그림의 밝기와 색을 이어받는다 (먹선은 빼고 잰다)"""
        g = w * smooth(.38, .62, lum(q) / max(float(lum(base)), 1e-3)); lo = s.P.min(0) - h * 1.5; n = np.ceil((s.P.max(0) - lo) / h).astype(int) + 3; u = (s.P - lo) / h; i = u.astype(int); f = u - i
        if g.sum() < 50: return c
        at = lambda i: (i[:, 0] * n[1] + i[:, 1]) * n[2] + i[:, 2]; k = at((u + .5).astype(int)); G = np.stack([np.bincount(k, g * (q[:, a] if a < 3 else 1), n.prod()) for a in range(4)], -1).reshape(*n, 4); G /= max(np.percentile(G[..., 3][G[..., 3] > 0], 60), 1e-6); out = np.zeros_like(G); m = 1.0
        for r in (1, 1, 2, 2, 4, 6, 10):
            for a in range(3):
                e = min(r, n[a] - 1); z = np.zeros_like(np.take(G, [0], a)); C = np.concatenate([z, np.cumsum(G, a)], a); j = np.arange(n[a]); G = (np.take(C, np.minimum(j + e + 1, n[a]), a) - np.take(C, np.maximum(j - e, 0), a)) / (2 * e + 1)
            out += G * m; m *= .06
        v = np.zeros((len(u), 4)); O = out.reshape(-1, 4)
        for a in range(8): b = A([a >> 2 & 1, a >> 1 & 1, a & 1]); v += O[at(i + b)] * np.prod(np.where(b, f, 1 - f), 1)[:, None]
        r = clamp(v[:, :3] / np.maximum(v[:, 3:], 1e-12) / A(base, float), .45, 1.5); return (c * lerp(1, r, s.FILL * (v[:, 3:] > 1e-11))).astype(F4)
    # 설정화의 밝은 바탕색 (팔레트로 옮길 때 나눈다)
    PAL0 = {'navy': hexc('#4c6072'), 'cream': hexc('#f1e3c8'), 'red': hexc('#c04132'), 'leather': hexc('#7f523b'), 'brass': hexc('#c39a55'), 'trouser': hexc('#574a3f'), 'skin': hexc('#fcd1aa'), 'steel': hexc('#a4a6a4'), 'copper': hexc('#b7683f')}

    # ── 부위 ──
    def cloth(s, cls, views, st=0.010, tone=.05, inner=None, close=6, cut=4, lo=.28, hi=.72, k=1.0, creases=True, stitchk=.7, gate=None):
        base = hexc(s.PAL[cls]); c = s.tone(base, tone)
        # 천 결: 비스듬한 가는 붓자국
        g = n2((s.P[:, 0] + s.P[:, 2]) * 60 + s.P[:, 1] * 24, s.P[:, 1] * 260, 21); c = c * (1 + (g - .5) * .05)[:, None]
        if creases:
            c = c * (1 - .20 * smooth(-8, -55, s.cv))[:, None]; c = c * (1 + .10 * smooth(10, 60, s.cv))[:, None]
            c = mixc(c, INK, smooth(-60, -150, s.cv) * .55)
        w = np.zeros(len(s.P), F4)
        if views: c, w = s.art(c, cls, base, views, lo, hi, k, close, cut, gate)
        if st: c = mixc(s.stitch(c, st, k=stitchk), c, w * .65)
        c = s.wear(c, .22, .0022, (1.30, 1.28, 1.24))
        if inner is not None: c = mixc(c, hexc(inner) * (1 + (g - .5) * .08)[:, None], smooth(.3, .7, s.bk))
        c = s.grime(c, .45, .6)
        s.end(c, 0.0, hat=1.0)
    def hide(s, views, st=0.006, tone=.08, base='leather', cls='leather', k=1.0, close=6, cut=4, col=None, sh=1.0, lo=.28, hi=.72, scr=.5):
        """가죽: 얼룩, 닳은 모서리, 긁힌 자국"""
        b = hexc(s.PAL[base]) if col is None else hexc(col)
        c = s.tone(b, tone, 22)
        c = c * (1 + (fbm(s.P, 95, 5, 2) - .5) * .10)[:, None]
        c = c * (1 - .28 * smooth(-10, -60, s.cv))[:, None]; c = mixc(c, INK, smooth(-60, -140, s.cv) * .6)
        # 윗면이 살짝 바랜다
        c = c * (1 + .10 * smooth(.2, .9, s.N[:, 1]))[:, None]
        w = np.zeros(len(s.P), F4)
        if views: c, w = s.art(c, cls, b, views, lo, hi, k, close, cut)
        # 긁힌 자국
        q = s.P @ A([[.8, .1, .3], [-.2, 1, .1], [.2, .3, .9]], F4).T
        g = smooth(.80, .86, n3(q * A((9, 90, 40), F4), 1.0, 31)) * smooth(.52, .70, n3(s.P, 14, 32)) * scr
        c = c * (1 + g * .38)[:, None]
        if st: c = mixc(s.stitch(c, st, .0009, .65, .22), c, w * .6)
        c = s.wear(c, .55, .0028, (1.42, 1.34, 1.22))
        c = s.grime(c, .6, .75)
        s.end(c, 0.0)
    def metal(s, views=(), base='brass', cls='brass', k=.9, met=1.0, close=5, cut=4, col=None, scr=1.0, lo=.28, hi=.72, patina=1.0, vis=True, warp=None):
        """놋쇠·강철: 녹청 대신 갈색으로 눌린 틈, 밝게 닳은 모서리, 긁힘"""
        b = hexc(s.PAL[base]) if col is None else hexc(col)
        c = s.tone(b, .09, 18)
        pt = smooth(.52, .74, fbm(s.P, 26, 41, 3)) * patina
        c = c * (1 - .22 * pt)[:, None]
        if s.BLOT: f = fbm(s.P, 17, 61, 3); c = c * (1 + s.BLOT * (smooth(.47, .50, f) + smooth(.58, .61, f) - .9))[:, None]
        if views: c, w = s.art(c, cls, b, views, lo, hi, k, close, cut, warp=warp, vis=vis)
        d = smooth(.78, .30, s.AO) + smooth(-20, -110, s.cv) * .8
        c = mixc(c, b * A((.42, .34, .28), F4), clamp(d * .75))
        q = s.P @ A([[.7, .5, .1], [-.5, .8, .2], [.1, -.2, .95]], F4).T
        g = smooth(.82, .87, n3(q * A((14, 170, 60), F4), 1.0, 51)) * smooth(.50, .66, n3(s.P, 17, 52)) * scr
        c = c * (1 - g * .35)[:, None]
        g = smooth(.84, .88, n3(q[:, [1, 0, 2]] * A((16, 190, 60), F4), 1.0, 53)) * smooth(.52, .68, n3(s.P, 15, 54)) * scr
        c = c * (1 + g * .35)[:, None]
        c = s.wear(c, .75, .0030, (1.30, 1.30, 1.28))
        c = mixc(c, INK, smooth(.26, .10, s.AO) * .8)
        s.end(c, met, hat=.6)
    def gaugep(s, c0, U, V, R):
        """압력계 문자판. c0 가운데, U 오른쪽, V 위, R 반지름"""
        q = s.P - A(c0, F4); u, v = q @ A(U, F4), q @ A(V, F4); r = np.hypot(u, v) / R; an = np.arctan2(u, v); k1 = 1 / R
        c = s.tone(hexc('#f0ecdf'), .03, 40); c = c * (1 - .22 * smooth(.74, 1.0, r))[:, None]
        red = (an > .75) & (an < 1.75) & (r > .66) & (r < .88); c = mixc(c, hexc('#c8413a'), red.astype(F4) * .9)
        ink = np.zeros(len(r), F4); ok = np.abs(an) < 2.45
        k = np.abs(((an + 2.35) / .5875 + .5) % 1 - .5) * .5875 * r; ink = np.maximum(ink, line(k, .025) * (r > .66) * (r < .89) * ok)
        k = np.abs(((an + 2.35) / .1175 + .5) % 1 - .5) * .1175 * r; ink = np.maximum(ink, line(k, .0125) * (r > .77) * (r < .89) * ok)
        s.end(mixc(c, INK, ink * .9), 0.0, occ=np.ones(len(r), F4), hat=0.0, glow=0.0)
    def hairp(s, base='hair', lo='#3f2a21', hi='#a0785c', hk=1.0, cen=(0, 1.45, 0.0), halo=((.80, .13, 1.0), (.42, .10, .55)), crev=.7, omin=None):
        """머리카락: 뿌리와 안쪽은 어둡고, 결을 따라 끊긴 붓자국이 정수리를 띠처럼 두른다. halo: (높이각 sin, 너비, 세기), crev: 다발이 맞물린 틈의 먹, omin: 그늘의 가장 어두운 정도"""
        b, d, h = hexc(s.PAL[base]), hexc(lo), hexc(hi)
        v, u, o, k = s.a('hv'), s.a('hu'), s.a('ho'), s.a('id')
        c = s.tone(b, .035, 12)
        # 다발마다 살짝 다른 색
        c = c * (1 + (n2(k * 311, v * 0, 60) - .5) * .10)[:, None]
        c = mixc(c, d, clamp(smooth(.05, -.55, o) * .85 + smooth(.50, .12, s.AO) * .60))
        c = c * (1 + .06 * smooth(.45, 1.0, v))[:, None]
        # 결: 길이 방향으로 길게 끊긴 어두운 줄
        g = smooth(.62, .70, n2(u * 7 + k * 23, v * 1.3 + k * 71, 63)) * smooth(.12, .4, v) * smooth(1.0, .85, v) * smooth(.0, .3, o)
        c = mixc(c, d, g * .55)
        # 윤기: 두상을 두르는 띠 안에서만 결 방향의 짧은 붓자국
        q = norm(s.P - A(cen, F4)); e = q[:, 1] + (n2(k * 97, u * 1.2, 66) - .5) * .16
        st = n2(u * 6.5 + k * 91, v * 1.1 + k * 37, 61) * .65 + n2(u * 15 + k * 53, v * 1.8 + k * 11, 62) * .35
        for e0, w, a in halo:
            m = np.exp(-((e - e0) / w) ** 2) * a
            c = mixc(c, h, smooth(.0, .10, m * .62 + st - 1.02) * smooth(.1, .4, o) * hk * .80)
        # 먹선: 다발의 가장자리와 가운데 결
        w = .035 + .05 * smooth(.3, .9, v)
        g = np.zeros(len(u), F4)
        for t in (-.42, .28): g = np.maximum(g, line(u - t - (k - .5) * .5 - (v - .5) * .25 * np.sign(t), w * .55) * smooth(.36, .56, v + (n2(k * 77 + t, v * 0, 64) - .5) * .4) * smooth(1.0, .88, v) * (n2(k * 191 + t * 9, u * 0, 65) > .50))
        c = mixc(c, INK, g * .75 * smooth(-.1, .2, o))
        c = mixc(c, INK, smooth(.20, .06, s.AO) * crev)
        s.end(c, 0.0, hat=.35, **({} if omin is None else dict(occ=np.maximum(smooth(.10, .62, s.AO), omin))))
