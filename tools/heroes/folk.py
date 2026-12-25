"""이웃 사람들(바일·마르타·포피·상점 주인)의 공통 몸. 카이의 얼굴·손·신발을 틀로 삼아 치수만 바꿔 빚는다.
Head는 얼굴 한 벌(두상·코·귀·목·눈꺼풀·눈썹), Frame은 팔다리의 치수다. 옷은 사람마다 따로 만든다 (bail.py, marta.py, …)"""
from kit import *
import kai_head as KH, kai_body as KB
from head import Skull, sections, front, table, bump

KC, KE, KTIP = KH.CHIN, KH.EYE, 1.3585           # 카이의 턱끝, 눈, 코끝 높이
KIN, KOUT = .0268, .0707                          # 카이의 눈구석, 눈꼬리

def form(w=1.0, d=1.0, over={}):
    """카이의 얼굴 단면 표를 너비 w, 앞뒤 d배로. over: {높이: {열: 값}} (열: 1 앞, 2 반너비, 3 넓은 자리, 4 둥글기, 5 뒤)"""
    out = []
    for r in KH.FORM:
        q = [r[0], .95 + (r[1] - .95) * d, r[2] * w, .95 + (r[3] - .95) * d, r[4], .95 + (r[5] - .95) * d]
        for k, x in over.get(r[0], {}).items(): q[k] = x
        out.append(tuple(q))
    return out

class Head:
    """chin·eye: 턱끝과 눈동자 높이, zg: 미간 z, form: 두상 단면 표, nh·nw: 코의 높이와 반너비 표 [(y, 값)], tip: 코끝 높이.
    lid: 보통 눈의 (윗선, 아랫선) 안쪽 → 바깥쪽, brow: 보통 눈썹의 (윗선, 아랫선), iris·wide: (x, y, rx, ry). 나머지 표정은 카이의 것을 이 눈매에 맞춰 옮긴다"""
    def __init__(s, chin, eye, zg, form, nh, nw, tip, lid, brow, iris, wide=None, loop=None, ear=(0, 0, 0, 1.0), sk=(0, 0, 0, 1.0), nape=(-.008, .074), neck=None, half=.0913, lip=1.0, cheek=0.0, socket=1.0, jaw=.0, extra=None, lash=1.0, bup=1.0, scalp=.078):
        s.scalp = scalp; s.chin, s.eye, s.zg, s.tip = chin, eye, zg, tip
        s.SK = Skull(sections(chin, eye, zg, form)); s.NH, s.NW = table(nh), table(nw); s.sx = half / .0913; s.half = half
        s.nape, s.earp, s.skp, s.lip, s.cheek, s.socket, s.jaw, s.extra = nape, ear, sk, lip, cheek, socket, jaw, extra
        s.neckp = neck or ((0, chin - .101, -.024), (0, chin + .064, .005), .056, .0505)
        s.lid, s.browl, s.iris, s.lashk, s.bup = lid, brow, iris, lash, bup
        s.wide = wide or (iris[0] - .0018, iris[1] + .0004, iris[2] * .68, iris[3] * .67)
        U = A(lid[0]); s.xi, s.xo = U[0, 0], U[-1, 0]; m = (s.xi + s.xo) / 2; w = s.xo - s.xi
        s.loop = loop or (m, eye, w * .740, w * .61); s._H = None
        s.top = s.skp[1] + 1.558 * 1.0                       # 두상 꼭대기 (대략)
    # ── 자리 바꾸기 ──
    def ky(s, y): return np.interp(y, [s.chin - .3, s.chin, s.tip, s.eye, s.eye + .3], [KC - .3, KC, KTIP, KE, KE + .3])
    def tokai(s, P):
        """이 얼굴의 자리를 카이 얼굴의 자리로 (칠하는 값을 그대로 쓰려고)"""
        return P[:, 0] / s.sx, s.ky(P[:, 1]), P[:, 2] - (s.zg - .1318)
    # ── 겉면 ──
    def relief(s, x, y):
        x = np.abs(x); t = x / s.NW(y); h = s.NH(y) * (1 - smooth(.05, 1.0, t)); u, q = x / s.sx, s.ky(y)
        h = h + s.lip * (.0045 * bump(u, q, 0, 1.3230, .020, .0130) + .0032 * bump(u, q, 0, 1.3285, .0125, .0042) + .0020 * bump(u, q, 0, 1.3120, .0110, .0042) - .0015 * bump(u, q, 0, 1.3195, .016, .0034))
        h = h - s.socket * .0082 * bump(u, q, .0370, 1.3885, .0215, .0165)
        h = h - .0012 * bump(u, q, 0, 1.3020, .018, .0055) + .0014 * bump(u, q, 0, 1.2850, .013, .0090) + s.cheek * bump(u, q, .050, 1.345, .020, .016)
        return h if s.extra is None else h + s.extra(u, q)
    def skull(s, p):
        x, y, z, k = s.skp; q = (p - A((x, y, z)) - A((0, 1.45, 0))) / k + A((0, 1.45, 0)); return smin(sd_ell(q, (0, 1.450, .020), (.1005, .108, .108)), sd_ell(q, (0, 1.385, s.nape[0]), (.090, .085, s.nape[1])), .05) * k
    def face_sdf(s, p, detail=True):
        q = p.copy(); q[:, 0] = np.abs(q[:, 0]); f = s.SK.f(q, s.relief if detail else None); f = smin(f, s.skull(q) + .0035, .02)
        ax = np.hypot(q[:, 0], .0075) - .0075; ax = ax / s.sx; g = (s.chin + .0005 + .20 * (.100 - q[:, 2]) + .20 * ax + 4.6 * ax * ax - s.jaw * smooth(.02, .06, ax) - q[:, 1]) / 1.0870
        return smax(f, g, .0085)
    def surf(s, x, y):
        X, Y = np.linspace(0, s.half * 1.055, 97), np.linspace(s.eye - .042, s.eye + .064, 107)
        if s._H is None: s._H = front(lambda p: s.face_sdf(p), *np.meshgrid(X, Y))
        u = clamp(np.abs(x) / X[-1] * 96, 0, 95.999); v = clamp((y - Y[0]) / (Y[-1] - Y[0]) * 106, 0, 105.999); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; T = s._H
        return (T[j, i] * (1 - a) + T[j, i + 1] * a) * (1 - b) + (T[j + 1, i] * (1 - a) + T[j + 1, i + 1] * a) * b
    def soft_n(s, p, e=.012):
        K = s.SK; f = lambda q: np.hypot(q[:, 0], q[:, 2] - K.zc) - K.R(np.arctan2(q[:, 0], q[:, 2] - K.zc), q[:, 1]); return norm(np.stack([f(p + v) - f(p - v) for v in np.eye(3) * e], 1))
    def ear_sdf(s, q):
        x, y, z, k = s.earp; c = A((.0985, 1.378, -.004)); return KH.ear_sdf((q - A((x, y, z)) - c) / k + c) * k
    def neck_sdf(s, p):
        a, b, ra, rb = s.neckp; f = sd_cap(p * A((1, 1, .96)), a, b, ra, rb); q = p.copy(); q[:, 0] = np.abs(q[:, 0]); d = A((0, s.chin - KC, 0)); k = ra / .056
        return smin(f, sd_cap(q, A((.014 * k, 1.205, .018)) + d, A((.052 * k, 1.335, -.016)) + d, .011 * k, .013 * k), .016)
    def head_sdf(s, p):
        q = p.copy(); q[:, 0] = np.abs(q[:, 0]); f = smin(s.face_sdf(p), s.neck_sdf(p), .012); c = A((.0985, 1.378, -.004)) + A(s.earp[:3]); r = .062 * s.earp[3]
        near = (q[:, 0] > c[0] - .030) & (np.abs(q[:, 1] - c[1]) < r) & (np.abs(q[:, 2] - c[2]) < r); e = np.full(len(p), 1.0)
        if near.any(): e[near] = s.ear_sdf(q[near])
        # 이마 선 위의 두피는 머리 덩어리 안쪽으로 잘라 낸다
        k = smooth(s.eye + s.scalp, s.eye + s.scalp + .020, p[:, 1]); return smin(np.maximum(f, lerp(-.05, s.cap(p) + .0040, k)), e, .007)
    def mesh(s, lo=None, hi=None, h=.0042):
        w = s.earp[0] + .135; return sdf_mesh(s.head_sdf, lo or (-w, s.neckp[0][1] + .015, -.135 + s.skp[2]), hi or (w, s.top + .022, .185), h, relax=3)
    # ── 눈 ──
    def lids(s):
        """카이의 표정마다 눈꺼풀이 움직인 만큼을 이 눈매에 옮긴다. 감는 쪽은 눈이 열린 정도에 맞춰 줄이고, 치뜨는 쪽은 그대로 둔다"""
        U, L = A(s.lid[0]), A(s.lid[1]); KU, KL = (A(q) for q in KH.LIDS['normal']); g = (s.xo - s.xi) / (KOUT - KIN); X = np.linspace(s.xi, s.xo, 9); kx = KIN + (X - s.xi) / g
        fu, fl = np.interp(X, U[:, 0], U[:, 1]), np.interp(X, L[:, 0], L[:, 1]); r = (fu - fl)[2:7].mean() / (np.interp(kx, KU[:, 0], KU[:, 1]) - np.interp(kx, KL[:, 0], KL[:, 1]))[2:7].mean(); s.open = r; out = {'normal': s.lid}
        for k, (u, l) in KH.LIDS.items():
            if k == 'normal': continue
            q = []; m = max(r, .85) if k == 'wide' else r
            for P, K, W in ((u, KU, U), (l, KL, L)): P = A(P, float); x = s.xi + (P[:, 0] - KIN) * g; q.append(np.c_[x, np.interp(x, W[:, 0], W[:, 1]) + (P[:, 1] - np.interp(P[:, 0], K[:, 0], K[:, 1])) * m])
            if np.shape(u) == np.shape(l) and np.allclose(u, l): q = [(q[0] + q[1]) / 2] * 2                      # 감은 눈: 두 선이 하나로 만난다
            q[1][0], q[1][-1] = q[0][0], q[0][-1]; out[k] = tuple(q)
        return out
    def brows(s):
        T, B = A(s.browl[0]), A(s.browl[1]); K = KH.BROWS['normal']; k0, k1 = A(K[0][0]), A(K[0][-1]); g = (T[-1, 0] - T[0, 0]) / (k1[0] - k0[0]); th = lambda t, b: (np.interp(np.linspace(.02, .07, 9), t[:, 0], t[:, 1]) - np.interp(np.linspace(.02, .07, 9), b[:, 0], b[:, 1])).mean()
        r = th(T, B) / th(A(K[0]), A(K[1]))
        def f(P, N, W):
            """표정마다 가운데 선은 카이와 같은 만큼 움직이고, 굵기는 이 사람의 것을 따른다"""
            P, N = A(P, float), A(N, float); x = T[0, 0] + (P[:, 0] - k0[0]) * g; d = P[:, 1] - np.interp(P[:, 0], N[:, 0], N[:, 1]); return np.c_[x, np.interp(x, W[:, 0], W[:, 1]) + d * s.bup]
        out = {}
        for k, (t, b) in KH.BROWS.items():
            if k == 'normal': out[k] = s.browl; continue
            t, b = f(t, K[0], T), f(b, K[1], B); b[0], b[-1] = t[0], t[-1]; out[k] = (t, b)
        return out
    def eyes(s, **o):
        from eyes import Eyes
        ix, iy, rx, ry = s.iris; g = (s.xo - s.xi) / (KOUT - KIN); kx, ky_, kz, bx, by, bz = KH.BALL
        # 안구가 얼굴 겉면에서 들어간 깊이를 카이와 같게
        dk = float(KH.surf(A([.0470]), A([1.3943]))[0]) - (kz + bz * math.sqrt(1 - ((.0470 - kx) / bx) ** 2 - ((1.3943 - ky_) / by) ** 2)); cx, cy = ix - .0070 * g, iy + .0017
        z = float(s.surf(A([ix]), A([iy]))[0]) - dk - bz * math.sqrt(1 - ((ix - cx) / (bx * g)) ** 2 - ((iy - cy) / by) ** 2); s.ball = (cx, cy, z, bx * g, by * max(g * .9, .9), bz)
        k = s.lashk; W = [(0, .0008), (.05, .0034), (.10, .0022), (.20, .0034), (.42, .0043), (.70, .0043), (.86, .0047), (.95, .0054), (1.0, .0060), (1.06, .0038), (1.13, .0019), (1.20, .0002)]
        W = W if np.isscalar(k) else k; k = k if np.isscalar(k) else 1.0; r = rx / .0119; o = {**dict(lash=[(t, w * k) for t, w in W], sparks=((-.0060 * r, .0042 * r, .0030 * r), (.0052 * r, -.0062 * r, .0013 * r))), **o}
        return Eyes(s.surf, s.ball, s.loop, s.lids(), s.brows(), s.iris, s.wide, **o)
    # ── 머리카락 뿌리 ──
    def cen(s): return KH.CEN + A(s.skp[:3])
    def cap(s, p, lo=.0065, hi=.0190):
        """두피를 덮는 머리 덩어리의 겉면"""
        q = p - A(s.skp[:3]); up = smooth(1.40, 1.50, q[:, 1] + (.02 - q[:, 2]) * .42); return s.skull(p) - lerp(lo, hi, up)
    def lock(s, P, w, th=None, **o): return KH.lock(P, w, th, cen=s.cen(), **o)
    def hug(s, at, tip, lift=.006, f=None, **o): return KH.hug(at, tip, lift, f=f or s.cap, cen=s.cen(), **o)
    def on_cap(s, d, off=0.0, f=None): return KH.on_cap(d, off, f or s.cap, s.cen())
    # ── 음영용 법선 ──
    def normals(s, m, ball=False):
        """얼굴 법선을 매끈한 덩어리에 가깝게 눕힌다 (kai_rig.face_normals와 같은 셈)"""
        v = m.v; n = m.n if m.n is not None else m.normals(); e = norm((v - A((0, s.eye - .009, -.030))) / A((.112 * s.sx, .150, .150)) ** 2 * .0144); e = norm(e * .45 + s.soft_n(v) * .55); x, y, z = s.tokai(v)
        k = smooth(-.010, .045, z) * smooth(.099, .086, np.abs(x)) * smooth(1.262, 1.290, y); nose = np.exp(-(x / .016) ** 2 - ((y - 1.358) / .022) ** 2) * (z > .115); k = k * (.90 - .45 * nose)
        if ball: k = np.full(len(v), .80)
        m.n = norm(n * (1 - k)[:, None] + e * k[:, None]); return m

def face_parts(H, eyes=None, h=.0042, **o):
    """얼굴 조각들 (atlas.Part). 눈 둘레는 표정에 따라 변형한다"""
    from atlas import Part
    m = H.mesh(h=h, **o); Y = eyes or H.eyes(); m = Y.hole(m); H.Y = Y
    return [Part('lids', Y.lids(), 'skin', dens=3.4, mirror=True, lw=.8, face=True), Part('ball', Y.eyeball(), 'ball', dens=3.6, mirror=True, lw=0, face=True), Part('lash', Y.lashes(), 'lash', dens=.6, mirror=True, lw=.2, face=True),
            Part('lashlow', Y.lower(), 'lash', dens=.5, mirror=True, lw=0, face=True), Part('brow', Y.brow(), 'brow', dens=1.3, mirror=True, lw=.3, face=True), Part('spark', join([Y.spark(1), Y.spark(-1)]), 'spark', dens=.5, lw=0, face=True), Part('head', m, 'skin', dens=1.0, lw=.8)]

# ───────────────────────── 몸 ─────────────────────────
class Frame:
    """팔다리의 치수. SH 왼어깨, ARM 팔이 벌어진 각, UP 위팔 길이(아래팔은 .95배), HIP·SPINE·HEAD 관절 높이, LEGX·LEG 다리, FX 발의 가로 자리, YAW 발끝이 벌어진 각, hand 손의 크기(카이의 배수)"""
    def __init__(s, SH, ARM, UP, HIP, SPINE, HEAD, LEGX, LEG, FX, YAW=.40, hand=1.0, hz=.012, height=1.62):
        s.SH, s.ARM, s.UP, s.FO, s.WR = A(SH, float), ARM, UP, UP * .95, UP * 1.95; s.HIP, s.SPINE, s.HEAD, s.LEGX, s.LEG, s.FX, s.YAW, s.hk, s.hz, s.height = HIP, SPINE, HEAD, LEGX, LEG, FX, YAW, hand, hz, height
        s.AD, s.AO = A((math.sin(ARM), -math.cos(ARM), 0.0)), A((math.cos(ARM), math.sin(ARM), 0.0)); s.SPLAY = math.asin((FX - LEGX) / (2 * LEG)); q = A((math.sin(s.SPLAY), -math.cos(s.SPLAY), 0)) * LEG
        s.KNEE = A((LEGX, HIP, 0)) + q; s.ANKLE = s.KNEE + q; s.FOOT = A((FX, 0, 0)); s.k = UP / KB.UP
    def arm(s, d, o=0.0, z=0.0): e = lambda x: np.expand_dims(A(x, float), -1); return s.SH + s.AD * e(d) + s.AO * e(o) + A((0, 0, 1.0)) * e(z)
    def hand(s, q): q = A(q, float) * s.hk; return s.SH + s.AD * (s.WR + q[..., 1:2]) + s.AO * q[..., 0:1] + A((0, 0, 1.0)) * (q[..., 2:3] + s.hz)
    def glove(s, bare=False):
        """카이의 장갑을 이 팔 끝에 옮긴다. bare: 맨손 (손목 주름 없이 매끈하다)"""
        m = KB.glove()['glove'][0]; q = np.stack([m.attr['hx'], m.attr['hy'], m.attr['hz']], 1); m.v = s.hand(q); m.n = None; return m
    def trousers(s, path, hip, cut, wr=(), amp=.0042, wid=.0095, h=.0065, lo=None, top=None, gap=.0):
        """바지. path: [((x, y, z), 굵기)] 왼다리, hip: 골반 타원체 (가운데, 반지름), cut: 두 다리가 갈라지는 높이"""
        def sd(p):
            q = p.copy(); q[:, 0] = np.abs(q[:, 0]); z = A((1, 1, .94)); leg = None
            for (a, ra), (b, rb) in zip(path[:-1], path[1:]): d = sd_cap(q * z, A(a) * z, A(b) * z, ra, rb); leg = d if leg is None else smin(leg, d, .02)
            f = smin(leg, sd_ell(q, *hip), .05); f = np.where(p[:, 1] < cut, np.maximum(f, gap - q[:, 0]), f); return f - wrinkle(q, wr, amp, wid)
        r = max(x[1] for x in path); w = max(x[0][0] for x in path) + r + .02; return sdf_mesh(sd, (-w, lo if lo is not None else path[-1][0][1] - .02, -r - .05), (w, top or hip[0][1] + hip[1][1] + .01, r + .06), h, relax=2)

class Boot:
    """왼발 신발 (발 좌표: x 바깥, y 위, z 앞). 발등과 앞코는 카이의 신발과 같은 덩어리를 k배(너비, 높이, 길이)로 쓴다.
    shaft: [(y, 굵기, x, z)] 발목에서 위로, top: 목의 끝, toe: 앞코를 더 둥글게(+) 하는 정도"""
    W = [((-.045, .150, .015), (.045, .130, .025), 1.3), ((-.045, .128, .030), (.040, .152, .018), 1.1), ((-.040, .112, .040), (.042, .112, .040), .9), ((-.045, .140, -.020), (.030, .128, -.046), 1.2), ((.045, .150, -.010), (-.020, .150, -.050), 1.1),
         ((-.035, .070, .086), (.040, .068, .088), .7), ((.044, .170, .010), (.035, .120, .030), .8), ((-.044, .170, .010), (-.035, .120, .030), .8)]
    def __init__(s, F, shaft, k=(1, 1, 1), top=.33, toe=0.0, wr=None, sole=.0185, heel=.015, amp=.0040): s.F, s.S, s.k, s.top, s.toe, s.wr, s.sh, s.hl, s.amp = F, shaft, A(k, float), top, toe, s.W if wr is None else wr, sole, heel, amp
    def sd(s, p):
        q = p / s.k; m = s.k.min(); g = s.toe
        f = smin(sd_ell(q, (0, .058, -.028), (.0420, .060, .0470)), sd_cap(q, (0, .096, .006), (.002, .056, .082), .0390, .0385), .030); f = smin(f, sd_ell(q, (.003, .042 + g * .4, .115), (.0515 + g * .5, .0385 + g, .0610)), .028); f = f - wrinkle(q, s.wr, s.amp, .0075); f = smax(f, .0200 - q[:, 1], .008) * m
        for (y0, r0, x0, z0), (y1, r1, x1, z1) in zip(s.S[:-1], s.S[1:]): f = smin(f, sd_cap(p, (x0, y0, z0), (x1, y1, z1), r0, r1), .024)
        return np.maximum(f, p[:, 1] - s.top)
    def base(s, h=.0055, step=.0):
        m = sdf_mesh(s.sd, (-.10, .01, -.12), (.10, s.top + .012, .20 * s.k[2]), h, relax=2); P = spline([(0, .1800), (.022, .1740), (.042, .1530), (.0530, .1200), (.0520, .0820), (.0430, .0420), (.0390, .0050), (.0410, -.0300), (.0360, -.0590), (.0190, -.0735), (0, -.0765), (-.0190, -.0735), (-.0360, -.0590), (-.0400, -.0300), (-.0370, .0050), (-.0390, .0420), (-.0460, .0820), (-.0480, .1200), (-.0390, .1530), (-.0210, .1740)], 72, closed=True) * s.k[[0, 2]]
        kz = s.k[2]; flat = lambda o, y0, y1, r: slab(o * A((1, -1)), y1 - y0, r, 3).xf(rot('x', -math.pi / 2), (0, y0, 0)); g = flat(P, .0085, .0085 + s.sh, .004); z = g.v[:, 2] / kz; g.v[:, 1] += .0090 * smooth(.10, .19, z) - .0085 * smooth(-.004, .030, z) * (1 - smooth(.10, .19, z)) * (g.v[:, 1] < .02); g.n = None
        o = P[P[:, 1] < -.004 * kz]; o = np.vstack([o, [(-.041 * s.k[0], -.004 * kz)], [(.041 * s.k[0], -.004 * kz)]]); o = o[np.argsort(np.arctan2(o[:, 1] + .035 * kz, o[:, 0]))]; return {'boot': [m], 'sole': [g, flat(o, 0.0, s.hl, .003)]}
    def ax(s, y): K = A(s.S); return np.interp(y, K[:, 0], K[:, 2]), np.interp(y, K[:, 0], K[:, 3])
    def cuff(s, rows, th=.0065, tilt=0.0, gap=0.0, dip=0.0, n=65):
        """목을 두르는 접은 가죽. rows: [(높이, 반지름)] 안에서 밖으로, tilt: 바깥이 높아지는 정도, gap: 앞이 벌어진 각, dip: 앞이 처지는 정도"""
        out = []
        for i, (y, r) in enumerate(rows):
            k = i / (len(rows) - 1); g = gap * (.4 + k); a = np.linspace(g, TAU - g, n)[:None if gap else -1]; x, z = s.ax(y); w = 1 + .02 * np.sin(a * 5 + 1) * k; out.append(np.stack([np.sin(a) * r * w * .95 + x, y + np.sin(a) * tilt - dip * smooth(.9, .1, np.minimum(a, TAU - a)) * k, np.cos(a) * r * w + z], 1))
        return shell(np.stack(out)[::-1], th, closed_u=not gap)
    def band(s, y, r, tilt=0.0, n=56): a = np.linspace(0, TAU, n, endpoint=False); x, z = s.ax(y); return np.stack([np.sin(a) * r * .95 + x, y + np.sin(a) * tilt, np.cos(a) * r + z], 1), np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    def push(s, P, c):
        """점들을 신발 겉면으로 밀어낸다"""
        c = A(c, float); d = norm(P - c); lo, hi = np.zeros(len(P)), np.full(len(P), .16)
        for _ in range(24): m = (lo + hi) / 2; v = s.sd(c + d * m[:, None]); lo, hi = np.where(v < 0, m, lo), np.where(v < 0, hi, m)
        Q = resample(c + d * lo[:, None], len(P))
        for _ in range(3): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
        return Q, grad(s.sd, Q)
    def instep(s, n=40, y=.110, z=.040):
        a = np.linspace(-1, 1, n); k = np.abs(a); return s.push(np.stack([np.sin(a * 1.62) * .0450, y - .075 * k ** 1.7, z - .052 * k ** 1.2], 1) * s.k, A((0, .055, .012)) * s.k)
    def buckle(s, P, N, t, w, h, st, bk, tail=.030, r=.0030):
        """끈 위 비율 t의 자리에 버클을 단다"""
        q, T = along(P, t); i = int(np.argmin(np.linalg.norm(P - q, axis=1))); Z = norm(N[i]); X = norm(T - Z * (T @ Z)); Y = np.cross(Z, X); c = q + Z * .0045; bk.append(frame_loop(c + Z * .0010, X, Y, Z, w, h, r, .28, 28)); bk.append(sweep(np.stack([c + X * w * .9 + Z * .001, c - X * w * .2 + Z * .0035]), .0018, n=6, up=Z))
        if tail: v = np.linspace(-.002, tail, 8); st.append(strap(np.stack([c - X * a - Z * (.0004 + a * a * 9) for a in v]), Z, h * .62 * np.r_[np.ones(6), .85, .45], .004))
    def world(s, m): m.xf(rot('y', s.F.YAW), s.F.FOOT); return m

def tube(F, prof, n=40, ridges=(), top=True, k=(.98, 1.04), side=1):
    """팔을 감싸는 소매·살. prof: [(어깨에서 내려간 거리, 굵기, 바깥, 앞)]. ridges: 주름 (자리, 각, 0, 기울기, 세기)"""
    P = A([tuple(p) + (0,) * (4 - len(p)) for p in prof], float); d = np.unique(np.r_[np.linspace(P[0, 0], P[-1, 0], 48), P[:, 0]]); V = curve1([tuple(r) for r in P], d); C = F.arm(d, V[:, 1], V[:, 2]); a = np.linspace(0, TAU, n, endpoint=False); D, An = np.meshgrid(d, a, indexing='ij'); f = np.zeros_like(D)
    for g in ridges:
        d0, a0, _, sl, amp = g[:5]; w = g[5] if len(g) > 5 else .007 * F.k; x = ((An - a0 + np.pi) % TAU) - np.pi; t = (D - d0 - sl * x) / w; f += amp * (np.exp(-t * t) * 1.2 - .45 * np.exp(-(t / 2.2) ** 2)) * np.exp(-(x / .9) ** 2)
    R = V[:, :1] + f * smooth(-.02, .05, D); Z = A((0, 0, 1.0)); Q = C[:, None] + F.AO * (np.cos(a)[None, :, None] * (R * k[0])[..., None]) + Z * (np.sin(a)[None, :, None] * (R * k[1])[..., None])
    g = grid(Q[::-1], closed_u=True); m = weld(join([g, fan(Q[0], C[0] - F.AD * .002)])) if top else g
    if (m.normals() * (m.v - F.arm(clamp((m.v - F.SH) @ F.AD, d[0], d[-1])))).sum() < 0: m.flip()
    m.attr['ad'] = (m.v - F.SH) @ F.AD; m.attr['aa'] = np.arctan2(m.v[:, 2], (m.v - F.SH) @ F.AO); return m
def ring(F, rows, n=57, th=.0055, tilt=(0, 0), top=None):
    """팔을 두르는 두께 있는 고리(소맷부리·손목 통). rows: [(거리, 바깥 반지름, 앞뒤 반지름, 바깥, 앞)] 손목 쪽에서 위로"""
    a = np.linspace(0, TAU, n)[:-1]; out = []
    for i, r in enumerate(rows):
        d, rx, rz, o, z = tuple(r) + (0,) * (5 - len(r)); out.append(F.arm(d + tilt[0] * np.cos(a) + tilt[1] * np.sin(a), o + np.cos(a) * rx, z + np.sin(a) * rz))
    return shell(np.stack(out)[:, ::-1], th, closed_u=True)

# ───────────────────────── 고글 ─────────────────────────
def goggles(c, z, roll, R, bridge, strap, cup=.028, sw=.0150, cen=(0, 1.436, 0), clip=True):
    """이마에 올린 놋쇠 고글 (카이의 고글과 같은 짜임). c: 왼알의 가운데, z: 알이 보는 쪽, roll: 바깥이 처진 각, R: (rx, ry) 알의 반지름, bridge: 두 알을 잇는 가죽의 길(오른쪽 → 왼쪽),
    strap: 머리띠의 길 (왼알 바깥 → 뒤 가운데), cup: 테 뒤 가죽 통의 깊이, cen: 머리띠가 등지는 가운데"""
    rx, ry = R; k = (rx + ry) / 2 / .031; out = {q: [] for q in ('brass', 'lens', 'pad', 'bridge', 'strap', 'buckle')}; n = 44; E = ellipse(n)
    loop = lambda prof: np.stack([np.stack([E[:, 0] * (rx + r * k), E[:, 1] * (ry + r * k), np.full(n, h * k)], 1) for r, h in prof[::-1]])
    for s in (-1, 1):
        S = A((s, 1, 1)); B = basis(norm(A(z, float) * S)) @ rot('z', s * -roll); o = A(c, float) * S
        g = grid(loop([(-.0010, -.0020), (-.0010, .0045), (.0005, .0065), (.0060, .0065), (.0075, .0050), (.0080, .0010), (.0090, -.0010), (.0090, -.0070), (.0080, -.0090), (.0080, -.0170), (.0065, -.0190)]), closed_u=True); out['brass'].append(g.xf(B, o) or g)
        q = np.linspace(1, 0, 7)[:-1]; Q = np.stack([np.stack([E[:, 0] * rx * r, E[:, 1] * ry * r, np.full(n, (.0028 + .0045 * (1 - r * r)) * k)], 1) for r in q]); g = weld(join([grid(Q, closed_u=True), fan(Q[-1], (0, 0, .0073 * k))])); g.attr['lu'] = g.v[:, 0] / rx; g.attr['lv'] = g.v[:, 1] / ry; out['lens'].append(g.xf(B, o) or g)
        e = cup / k; g = grid(loop([(.0060, -.0120), (.0125, -.0140), (.0150, -.0200), (.0145, -.0120 - e * .65), (.0120, -.0120 - e)]), closed_u=True); out['pad'].append(g.xf(B, o) or g)
        # 테와 띠를 잇는 놋쇠 조임쇠
        b = A(strap[0], float) * S; a = o + B[:, 0] * s * (rx + .0050 * k) - B[:, 2] * .0085 * k; d = norm(b - a); L = np.linalg.norm(b - a); up = norm(o + B[:, 0] * s * rx - A(cen, float)); up = norm(up - d * (up @ d)); x = np.cross(up, d); fr = lambda m: tuple(np.broadcast_to(t, (m, 3)) for t in (d, x, up))
        out['buckle'].append(sweep(np.stack([a + d * t for t in np.linspace(-.1, .72, 5) * L]), sw, .0032, sec=ellipse(12, 5), fr=fr(5))); q = a + d * L * .92; out['buckle'].append(frame_loop(q + up * .0014, d, x, up, .0088, sw * 1.28, .0026, .25, 28))
        for t in (-1, 1): out['buckle'].append(button(a + d * L * .30 + x * t * sw * .55 + up * .0030, up, .0030, .0022, 10, rim=False))
    P = spline(bridge, 12); out['bridge'].append(sweep(P, .0100 * k, .0042, sec=ellipse(14, 4), up=(0, 0, 1), cap=(True, True)))
    if clip:
        for s in (-1, 1): p, t = along(P, .5 + s * .30); u = norm(np.cross((0, 0, 1.0), t)); q = np.stack([p + u * h * .0125 * k + A((0, 0, .0035)) for h in (-1, 0, 1)]); out['buckle'].append(sweep(q, .0032 * k, .0028, sec=ellipse(10, 3), up=(0, 0, 1)))
    P = spline([A(p, float) * A((-1, 1, 1)) for p in strap] + [A(p, float) for p in strap[-2::-1]], 64); Y = norm(P - A(cen, float)); T = norm(np.gradient(P, axis=0)); Y = norm(Y - T * (Y * T).sum(1, keepdims=True)); out['strap'].append(sweep(P, sw, .0030, sec=ellipse(12, 5), fr=(T, np.cross(Y, T), Y))); return out

# ───────────────────────── 뼈대와 무게 ─────────────────────────
from rig import *
def bones(F, H, skirt=None, cols=(0.62, 1.55, 2.55), fingers='LR', hem=(.655, .462), spr={}):
    """카이와 같은 이름의 뼈대. skirt: 자락의 단면(Loft)과 허리 높이, hem: 마디 높이 둘"""
    r = Rig(); r.add('hips', None, (0, F.HIP, 0)); r.add('spine', 'hips', (0, F.SPINE, 0)); r.add('head', 'spine', (0, F.HEAD, 0)); clav = A((.045 * F.k, F.SH[1] + .020 * F.k, F.SH[2] + .010))
    for s, k in ((-1, 'R'), (1, 'L')):
        S = A((s, 1, 1)); Ra = rot('z', s * F.ARM); r.add('eye' + k, 'head', A(H.ball[:3]) * S); r.add('sh' + k, 'spine', clav * S); r.add('arm' + k, 'spine', F.SH * S, Ra)
        r.add('fore' + k, 'arm' + k, F.arm(F.UP) * S, Ra); r.add('elb' + k, 'arm' + k, F.arm(F.UP) * S, Ra); r.add('hand' + k, 'fore' + k, F.arm(F.WR) * S, Ra)
        if k in fingers:
            for f, (P, _) in KB.finger_joints().items():
                par = 'hand' + k
                for i in range(2 if f == 'thumb' else 3): par = r.add('%s%d%s' % (f, i, k), par, F.hand(P[i]) * S, Ra)
        Rl = rot('z', s * F.SPLAY); r.add('leg' + k, 'hips', (s * F.LEGX, F.HIP, 0), Rl); r.add('shin' + k, 'leg' + k, F.KNEE * S, Rl); r.add('knee' + k, 'leg' + k, F.KNEE * S, Rl); r.add('foot' + k, 'shin' + k, F.ANKLE * S, rot('y', s * F.YAW))
        if skirt:
            L, y0 = skirt
            for i, th in enumerate(cols): r.chain('sk%d_' % i, 'hips', [L(np.array([th]), np.array([y]))[0] * S for y in (y0,) + tuple(hem)], k, **{**dict(kind='skirt', stiff=[.55, .60, .60][i], drag=.55, grav=.25, r=.030, hit=['leg' + k, 'shin' + k], leg=k, ang=s * th), **spr})
    return r
class Weights:
    """몸에 붙은 것들의 무게 (kai_rig.py의 셈을 치수로 풀어 쓴 것)"""
    def __init__(s, F, H, skirt=None, cols=(0.62, 1.55, 2.55), hem=(.655, .462), belt=None):
        s.F, s.H, s.skirtp, s.cols, s.hem = F, H, skirt, cols, hem; s.belt = belt
    def torso(s, p):
        F = s.F; k = F.k; t = smooth(F.SPINE + .025, F.SPINE + .145, p[:, 1]); w = {'hips': 1 - t}; rest = t
        for n, x in (('R', -1), ('L', 1)): d = np.linalg.norm((p - F.SH * A((x, 1, 1))) * A((1, .85, .8)), axis=1); c = smooth(.098 * k, .030 * k, d) * smooth(F.SH[1] - .105, F.SH[1] - .015, p[:, 1]) * .85; w['sh' + n] = c * t; rest = rest - w['sh' + n]
        w['spine'] = rest; return w
    def skirt(s, p):
        L, y0 = s.skirtp; lo_ = s.hem[1]; y = clamp(p[:, 1], L.R[0][0], y0); w_, zf, zb, e, zc = L.at(y); x = np.abs(p[:, 0]); dz = p[:, 2] - zc; n = len(s.cols)
        th = np.arctan2(clamp(x / w_, 0, 1.5) ** (e / 2), np.sign(dz) * (np.abs(dz) / np.where(dz > 0, zf - zc, zc - zb)) ** (e / 2)); up = smooth(y0 - .060, y0 - .003, p[:, 1]); lo = smooth(s.hem[0] + .060, s.hem[0] - .060, p[:, 1]); w = {k: v * up for k, v in s.torso(p).items()}
        c = [np.ones(len(p))] * n
        for i in range(n):
            a = smooth(s.cols[i - 1], s.cols[i], th) if i else 1.0; b = smooth(s.cols[i], s.cols[i + 1], th) if i < n - 1 else 0.0; c[i] = a * (1 - b) if not np.isscalar(a) or not np.isscalar(b) else np.ones(len(p))
        for k, sd in (('L', p[:, 0] >= 0), ('R', p[:, 0] < 0)):
            for i in range(n): w['sk%d_0%s' % (i, k)] = c[i] * (1 - up) * (1 - lo) * sd; w['sk%d_1%s' % (i, k)] = c[i] * (1 - up) * lo * sd
        return w
    def coat(s, p):
        """자락이 달린 윗도리"""
        w, T = s.skirt(p), s.torso(p); hi = p[:, 1] > s.skirtp[1] + .001; return {k: np.where(hi, T.get(k, 0 * p[:, 0]), w.get(k, 0 * p[:, 0])) for k in set(w) | set(T)}
    def legs(s, p):
        F = s.F; y = p[:, 1]; g = smooth(F.HIP + .050, F.HIP - .080, y); sd = smooth(-.022, .022, p[:, 0]); ky = F.KNEE[1]; sh = smooth(ky + .036, ky - .036, y); kn = .75 * np.exp(-((y - ky) / .036) ** 2); w = {'hips': 1 - g}
        for k, q in (('L', sd), ('R', 1 - sd)): w['leg' + k] = g * q * (1 - sh) * (1 - kn); w['shin' + k] = g * q * sh * (1 - kn); w['knee' + k] = g * q * kn
        return w
    def boot(s, m, lo=.098, hi=.158):
        F = s.F; z = (m.v - F.ANKLE) @ A((math.sin(F.YAW), 0, math.cos(F.YAW))); f = smooth(hi, lo, m.v[:, 1] - .30 * np.maximum(z, 0)); return setw(m, footL=f, shinL=1 - f)
    def split(s, m, y):
        """덩어리마다 높이로 갈라 발이나 정강이에 묶는다"""
        c = components(m); cy = np.bincount(c, m.v[:, 1]) / np.bincount(c); return setw(m, footL=(cy[c] < y) * 1.0, shinL=(cy[c] >= y) * 1.0)
    def sleeve(s, m, side='L', w=.034):
        F = s.F; w = w * F.k; d = m.attr['ad']; e = .75 * np.exp(-((d - F.UP) / (.030 * F.k)) ** 2); f = smooth(F.UP - w, F.UP + w, d); h = smooth(F.WR - .012, F.WR + .012, d); return setw(m, **{'arm' + side: (1 - f) * (1 - e), 'fore' + side: f * (1 - e) * (1 - h), 'elb' + side: e, 'hand' + side: f * (1 - e) * h})
    def rigidarm(s, m, side='L'):
        """쇠로 된 팔: 덩어리마다 위팔·아래팔·손에 통째로 묶는다"""
        F = s.F; S = A((1 if side == 'L' else -1, 1, 1)); return rigid(m, lambda c: (lambda d: {'arm' + side: (d < F.UP) * 1.0, 'fore' + side: ((d >= F.UP) & (d < F.WR)) * 1.0, 'hand' + side: (d >= F.WR) * 1.0})((c * S - F.SH) @ F.AD))
    def hand(s, m):
        """장갑: 마디마다 나눈다. 정점의 손 좌표(hx·hy·hz)를 쓴다"""
        q = np.stack([m.attr['hx'], m.attr['hy'], m.attr['hz']], 1); D, WW = [], []; hand = smooth(-.016, .018, q[:, 1])
        for f, (P, r) in KB.finger_joints().items():
            P = A(P); n = 2 if f == 'thumb' else 3; w = along_chain(q, P[:n + 1], ['%s%d' % (f, i) for i in range(n)], root='h', blend=.30)
            D.append(np.min([np.linalg.norm(q - P[i] - clamp((q - P[i]) @ (P[i + 1] - P[i]) / ((P[i + 1] - P[i]) @ (P[i + 1] - P[i])))[:, None] * (P[i + 1] - P[i]), axis=1) for i in range(3)], 0) - r); WW.append(w)
        D = np.stack(D, 1); g = np.exp(-(D - D.min(1, keepdims=True)) / .0022); g /= g.sum(1, keepdims=True); out = {'handL': np.zeros(len(q)), 'foreL': 1 - hand}
        for i, w in enumerate(WW):
            for k, x in w.items(): kk = 'handL' if k == 'h' else k + 'L'; out[kk] = out.get(kk, 0) + x * g[:, i] * hand
        m.w = out; return m
    def face(s, P):
        """얼굴 조각과 머리"""
        M = {p.name: p.mesh for p in P}; H = s.H
        for n in ('lids', 'lash', 'lashlow', 'brow'): setw(M[n], head=1.0)
        setw(M['ball'], eyeL=1.0); x = M['spark'].v[:, 0]; setw(M['spark'], eyeL=(x > 0) * 1.0, eyeR=(x < 0) * 1.0)
        for n in ('head', 'lids', 'ball', 'spark', 'brow'): H.normals(M[n], n in ('ball', 'spark'))
        m = M['head']; k = smooth(H.chin - .056, H.chin + .014, m.v[:, 1] - .35 * np.minimum(m.v[:, 2], 0)); setw(m, head=k, spine=1 - k)
def flipw(m, side='R'):
    """왼쪽 무게를 오른쪽 뼈로"""
    m.w = {(k[:-1] + side if k[-1] in 'LR' and k not in ('fL',) else k): v for k, v in m.w.items()}; return m
def info(F, H, box, caps={}, helpers={}):
    L = F.LEG; k = F.k; C = dict(legL=['legL', [0, 0, 0], 'shinL', [0, 0, 0], .082 * k], legR=['legR', [0, 0, 0], 'shinR', [0, 0, 0], .082 * k], shinL=['shinL', [0, 0, 0], 'shinL', [0, -L, 0], .07 * k], shinR=['shinR', [0, 0, 0], 'shinR', [0, -L, 0], .07 * k],
             hips=['hips', [0, .06, -.02], 'hips', [0, -.20, -.03], .15 * k], spine=['spine', [0, .05, 0], 'spine', [0, .32, -.01], .118 * k], head=['head', [0, H.eye + .045 - F.HEAD, .01], 'head', [0, H.eye - .02 - F.HEAD, 0], .105]); C.update(caps)
    return dict(height=F.height, dims=dict(hip=F.HIP, spine=F.SPINE - F.HIP, neck=F.HEAD - F.SPINE, shX=float(F.SH[0]), shY=float(F.SH[1]) - F.SPINE, shZ=float(F.SH[2]), arm=F.UP, legX=F.LEGX, leg=L), foot=float(F.ANKLE[1]), face=list(box), faceY=H.eye - .02, caps=C, helpers=helpers)

# ───────────────────────── 칠 ─────────────────────────
from paint import *
class FolkPainter(Painter):
    """얼굴과 흔한 재질. H·IRIS·HAIR·BROWC는 사람마다 정한다"""
    H = None; SKIN = '#fbd0a9'; FLUSH = '#f3a586'; SHADE = '#e2a27c'
    IRIS = dict(rim='#120a07', dark='#4b2c20', mid='#7d4c35', light='#b27750', glint='#d79a68', shade='#2a1711'); BROWC = '#50372c'; LASHC = '#17100c'; FRECK = 0.0; BLUSH = .34; LINES = None
    HAIR = dict(base='#5f4336', lo='#3f2a21', hi='#a0785c', hk=1.0); EARV = ('L', 'R')
    def run(s):
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def px(s): return s.at.iy[s.t], s.at.ix[s.t]
    def m_skin(s):
        H = s.H; b = hexc(s.SKIN); c = s.tone(b, .012, 9); P = s.P; x, y, z = H.tokai(P); x = np.abs(x); lx, ly, la, lb = H.loop; X, Y = np.abs(P[:, 0]), P[:, 1]
        s.AO = lerp(s.AO, 1.0, smooth(1.6, 1.35, np.hypot((X - lx) / la, (Y - ly) / lb)) * smooth(.04, .05, z)); head = s.p.name in ('head', 'lids')
        bl = np.exp(-((x - .058) / .020) ** 2 - ((y - 1.352) / .012) ** 2) * (z > .03); c = mixc(c, hexc(s.FLUSH), bl * s.BLUSH)
        c = s.skinx(c, x, y, z)
        # 귀
        ex, ey, ez, ek = H.earp; c0 = A((.0985, 1.378, -.004)); q = (np.stack([X, Y, P[:, 2]], 1) - A((ex, ey, ez)) - c0) / ek + c0; ear = smooth(.094, .100, q[:, 0]) * smooth(1.335, 1.345, q[:, 1]) * smooth(1.42, 1.41, q[:, 1]) * smooth(.045, .03, np.abs(q[:, 2]))
        c = mixc(c, hexc('#f0ab88') * b / hexc('#fbd0a9'), ear * .35); c = mixc(c, hexc('#b9735a'), ear * smooth(-30, -120, s.cv) * .9); c = mixc(c, INK, ear * smooth(-120, -230, s.cv) * .75)
        vs = [s.sheets[k] for k in s.EARV if k in s.sheets]
        if vs: r, w = project(P, s.N, vs, 'skin', .15, .5, 9, 1, .02); g = smooth(.088, .096, q[:, 0]) * smooth(1.332, 1.340, q[:, 1]) * smooth(1.424, 1.416, q[:, 1]) * smooth(.050, .036, np.abs(q[:, 2] + .004)) * smooth(-.034, -.026, q[:, 2]); c = mixc(c, flat(r, b, .6), w * g)
        # 눈썹 아래 안쪽의 그늘과 쌍꺼풀 선: 윗눈꺼풀을 따라 위로 띄운다
        U = A(H.lid[0]); top = np.interp(X, U[:, 0], U[:, 1], left=-9, right=-9); fr = smooth(.045, .055, z); t = (X - H.xi) / (H.xo - H.xi); d = Y - top
        k = smooth(.0005, .0025, d) * smooth(.0125, .0060, d + .012 * clamp(t * 3.2)) * smooth(-.22, -.05, t) * smooth(.42, .22, t); c = mixc(c, hexc('#dda68c') * b / hexc('#fbd0a9'), k * fr * .85)
        cr = .0062 + .0022 * np.sin(clamp(t) * np.pi); c = mixc(c, hexc('#4a2a1f'), line(d - cr * s.CREASE, .00042) * smooth(.02, .12, t) * smooth(.80, .60, t) * fr * .85 * (s.CREASE > 0))
        if s.p.name == 'lids':
            r, up = s.a('ring'), s.a('upper'); c = mixc(c, hexc('#d9957c'), smooth(.10, .0, r) * (1 - up) * .55); c = mixc(c, mixc(np.repeat(hexc('#c98a74')[None], len(x), 0), hexc('#1d120e'), smooth(.3, .7, up)), smooth(-.2, -.7, r))
            return s.end(c, 0.0, occ=np.where(r < -.5, .55, 1.0).astype(F4), hat=0.0)
        if s.LINES: r, w = project(P, s.N, [s.sheets['F']], 'skin', .25, .6, 9, 1, .02); g = s.LINES(x, y, z); c = mixc(c, flat(r, b, .55), w * g)
        n = smooth(1.292, 1.262, y) * smooth(.10, .07, z + (y - 1.27) * .3) * head; c = mixc(c, hexc(s.SHADE), np.maximum(n * .75, smooth(.62, .25, s.AO) * .6))
        h = np.abs(((P[:, 0] * .9 + y * 1.1 + n3(P, 40, 71) * .004) * 150) % 1 - .5) * 2; c = mixc(c, INK, smooth(1.272, 1.256, y) * (z > -.03) * smooth(.55, .30, h) * .75 * head)
        occ = lerp(1.0, smooth(.05, .45, s.AO), (.8 * smooth(1.30, 1.26, y) + .3) * (1 - smooth(.03, .06, z) * smooth(1.29, 1.31, y))); s.end(c, 0.0, occ=occ, hat=.12)
    CREASE = 1.0
    def skinx(s, c, x, y, z):
        """사람마다 보태는 살결 (주근깨, 주름)"""
        return c
    def m_flesh(s):
        """팔과 손의 맨살"""
        c = s.tone(hexc(s.SKIN), .02, 9); c = mixc(c, hexc(s.SHADE), smooth(.70, .25, s.AO) * .7); c = mixc(c, hexc('#b9735a'), smooth(-30, -120, s.cv) * .6); c = mixc(c, INK, smooth(-130, -240, s.cv) * .6); s.end(c, 0.0, hat=.3)
    def m_ball(s):
        H = s.H; I = {k: hexc(v) for k, v in s.IRIS.items()}; x, y = np.abs(s.P[:, 0]), s.P[:, 1]; u, v, r = s.a('iu'), s.a('iv'), s.a('rho'); U = A(H.lid[0]); top = np.interp(x, U[:, 0], U[:, 1]) - y; 
        lx, ly, la, lb = H.loop; c = np.repeat(hexc('#f5f2ee')[None], len(x), 0); e = np.hypot((x - lx) / (la * .72), (y - ly + .002) / (lb * .62)); c = c * (1 - .16 * smooth(.55, 1.05, e))[:, None]; c = mixc(c, hexc('#eac9bd'), smooth(H.xi + .0057, H.xi + .0007, x) * .55)
        sh = smooth(.0052, .0046, top + (n2(x * 260, x * 0, 31) - .5) * .0008); c = mixc(c, hexc('#b9b8c4'), sh * .85); n = len(x)
        an = np.arctan2(u, -v); b = mixc(np.repeat(I['dark'][None], n, 0), I['mid'], smooth(.25, -.25, v)); st = n2(an * 9, r * 2.2, 32); b = b * (1 + (st - .5) * .34 * smooth(.3, .6, r))[:, None]
        lo = smooth(.05, -.05, v + .10 + .34 * np.abs(u) - .10 * np.cos(an * 3)) * smooth(.36, .44, r); b = mixc(b, I['light'], lo * .85); b = mixc(b, I['glint'], smooth(.12, -.02, np.abs(r - .66) - .05) * smooth(-.30, -.60, v) * .5)
        b = mixc(b, I['shade'], smooth(.0070, .0060, top) * .72); b = mixc(b, I['rim'], np.maximum(smooth(.80, .86, r + (st - .5) * .04), smooth(1.05, .95, np.hypot(u / .33, v / .43)))); s.end(mixc(c, b, smooth(1.005, .985, r)), 0.0, occ=np.ones(n, F4), hat=0.0, glow=smooth(1.0, .9, r) * lo * .10)
    def m_lash(s): s.end(s.tone(hexc(s.LASHC), .05, 60), 0.0, occ=np.ones(len(s.P), F4), hat=0.0)
    def m_spark(s): s.end(np.ones((len(s.P), 3), F4), 0.0, occ=np.ones(len(s.P), F4), hat=0.0, glow=.30)
    def m_brow(s):
        v, u = s.a('bv'), s.a('bu'); c = s.tone(hexc(s.BROWC), .05, 40); c = c * (1 + .10 * smooth(.35, .75, v))[:, None]; g = np.maximum(smooth(.20, .11, v), smooth(.82, .90, v)); g = np.maximum(g, smooth(.035, .015, u)); g = np.maximum(g, smooth(.90, .96, u)); s.end(mixc(c, INK, g * .95), 0.0, occ=np.ones(len(v), F4), hat=0.0)
    def m_hair(s): s.PAL = {**s.PAL, 'hair': s.HAIR['base']}; s.hairp(lo=s.HAIR['lo'], hi=s.HAIR['hi'], hk=s.HAIR['hk'], **{k: s.HAIR[k] for k in ('crev', 'omin') if k in s.HAIR}, cen=tuple(s.H.cen() - A((0, .002, .012))))
    def m_brass(s): s.metal([k for k in 'FLRB' if k in s.sheets], k=.75)
    def m_brassfine(s): s.metal((), col='#c99c52', scr=.4)
    def m_brassbtn(s): s.metal((), col='#cfa355', scr=.0, patina=.4)
    def m_steel(s): s.metal((), base='steel', cls='steel', scr=.6)
    def m_dark(s): s.metal((), col='#4a3b30', scr=.2, met=.6)
    def m_leather(s): s.hide([k for k in 'FLRB' if k in s.sheets], .0055)
    def m_leatherfine(s): s.hide((), .0045)
    def m_sole(s): s.hide((), 0, col='#4a392f', scr=.8)
    LENS = ('#8fb0b4', '#6d8f96', '#557077')
    def m_lens(s):
        """고글 알: 푸르스름한 유리에 비스듬한 흰 빛줄기 둘"""
        a, b, d = (hexc(x) for x in s.LENS); u, v = s.a('lu'), s.a('lv'); r = np.hypot(u, v); q = u * .86 - v * .52 + (s.P[:, 0] > 0) * .06; c = mixc(s.tone(a, .02, 40), b, smooth(-.3, .9, u * .3 - v * .9)); c = mixc(c, d, smooth(.72, 1.0, r + v * .10) * .8)
        c = mixc(c, hexc('#e6f1f0'), np.maximum(line(q + .02, .155, .03), line(q - .30, .050, .02)) * smooth(.93, .88, r) * .85); s.end(c, 0.0, occ=np.ones(len(r), F4), hat=0.0, glow=.22)
