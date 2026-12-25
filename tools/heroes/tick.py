"""티크 한 벌: 조각을 모아 뼈대에 묶고 칠한다"""
import os
from kit import *
import tick_body as T
from atlas import Part
import paint
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', '')
CLS.update(cop=lambda h, s, v: ((h < 38) | (h > 350)) & (s > .30) & (v > .20) & ~((s > .74) & (h < 17)), earc=lambda h, s, v: ((h < 52) | (h > 350)) & (s > .26) & (v > .18),
           headc=lambda h, s, v: ((h < 45) | (h > 345)) & (s > .13) & (v > .22) & ~((s > .74) & (h < 17)))

SOFT = .0009                                                                  # 선 가장자리의 최소 번짐 (한 텍셀쯤). 이보다 날카로우면 비스듬한 선이 계단진다
def line(x, w, soft=None): k = np.maximum(w * .45 if soft is None else soft, SOFT); return smooth(w + k, w - k, np.abs(x)).astype(F4)
def parts():
    P = []
    def add(d, spec):
        for k, v in d.items():
            if k in spec: mat, o = spec[k]; P.append(Part(k, join(v) if isinstance(v, list) else v, mat, **o))
    m = dict(mirror=True)
    add(T.torso(), {**{k: ('plate', dict(m, lw=.8)) for k in ('chest', 'belly', 'abdf', 'backp', 'abdb', 'abdu')}, 'strut': ('cop', dict(lw=.4)), 'lip': ('cop', dict(m, lw=.35, dens=.8)), 'collar': ('cop', dict(lw=.7)), 'rivet': ('rivet', dict(m, lw=.30, dens=.8)), 'slot': ('slot', dict(m, lw=.30, dens=.9))})
    P.append(Part('core', T.core(), 'dark', dens=.35, lw=0)); add(T.neck(), {'neck': ('dark', dict(lw=.4, dens=.7)), 'ring': ('brass', dict(lw=.4, dens=.8)), 'ringb': ('brass', dict(lw=.15, dens=.6)), 'pipe': ('brass', dict(lw=.25, dens=.6))})
    P += [Part('inner', T.inner(), 'brass', dens=.8, lw=.3, **m), Part('kbase', T.keybase(), 'brass', dens=.9, lw=.45), Part('key', T.key(), 'brass', dens=1.0, lw=.7)]
    P.append(Part('head', sdf_mesh(T.head_sdf, (-.17, .53, -.06), (.17, .88, .375), .0034, relax=3), 'head', dens=1.35, lw=.9)); E = T.eyes(); e = E['eye']
    P += [Part('eye', join([e, e.mirror()]), 'eye', dens=1.6, lw=0), Part('rim', E['rim'], 'rim', dens=.7, lw=.30, **m)]
    add(T.lids(), {k: ('lid', dict(m, lw=.35, dens=1.2)) for k in ('lid', 'low')})
    add(T.crest(), {'crest': ('crest', dict(lw=.5, dens=1.4)), 'crestb': ('rivet', dict(lw=.28, dens=.8))})
    add(T.headbits(), {'nose': ('nose', dict(lw=.5, dens=1.1)), 'tooth': ('tooth', dict(lw=.4, dens=1.1)), 'cheek': ('brass', dict(m, lw=.45, dens=1.1)), 'whisk': ('whisk', dict(m, lw=0, dens=.5)), 'headb': ('rivet', dict(m, lw=.28, dens=.8)), 'fur': ('fur', dict(lw=.45, dens=.8))})
    P += [Part('earL', T.ear(1), 'ear', lw=.9, bdens=1.0), Part('earR', T.ear(-1), 'ear', lw=.9, bdens=1.0), Part('earring', T.earring(), 'dark', dens=.7, lw=.5, **m), Part('shoulder', T.shoulder(), 'brass', dens=1.0, lw=.6, **m), Part('gasket', T.gasket(), 'dark', dens=.6, lw=.3, **m)]
    add(T.arm(), {'uparm': ('limb', dict(m, lw=.7)), 'forearm': ('limb', dict(m, lw=.7)), 'elbow': ('dark', dict(m, lw=.4, dens=.7)), 'wrist': ('dark', dict(m, lw=.35, dens=.7)), 'elbowd': ('brass', dict(m, lw=.45)), 'armb': ('rivet', dict(m, lw=.2, dens=.7))})
    add(T.hand(), {'hand': ('paw', dict(m, lw=.55)), 'claw': ('claw', dict(m, lw=.45))})
    add(T.haunch(), {'haunch': ('plate', dict(m, lw=.9)), 'cover': ('plate', dict(m, lw=.5)), 'kneed': ('dark', dict(m, lw=.5, dens=.8)), 'legb': ('rivet', dict(m, lw=.28, dens=.8)), 'hgear': ('brass', dict(m, lw=.55, dens=1.1))})
    add(T.shin(), {'shin': ('limb', dict(m, lw=.7)), 'ankle': ('dark', dict(m, lw=.35, dens=.7)), 'legd': ('brass', dict(m, lw=.4))})
    add(T.foot(), {'foot': ('foot', dict(m, lw=.8)), 'toes': ('paw', dict(m, lw=.6)), 'toec': ('claw', dict(m, lw=.45))})
    P.append(Part('tail', T.tail(), 'tail', lw=.8)); add(T.socket(), {'sockc': ('cop', dict(lw=.5)), 'sockd': ('dark', dict(lw=.4, dens=.7))})
    add(T.scarf(), {'sband': ('scarf', dict(lw=.9)), 'sknot': ('scarf', dict(lw=.6)), 'stail': ('scarf', dict(lw=.7))}); return P
SCARF = ('sband', 'sknot', 'stail')

# ───────────────────────── 도면 ─────────────────────────
class Back(Sheet):
    """뒤 도면은 위에서 내려다본 듯 세로가 눌렸다. 높이마다 맞는 자리를 이어 쓴다"""
    YS = ([.070, .452, .457, .637, .700, .773, .859, .949], [1445, 1022, 985, 730, 640, 500, 385, 265])
    def px(s, p): x, _ = super().px(p); return x, np.interp(p[..., 1], *s.YS) * 1.53
def heal(sh, discs=(), strokes=()):
    """그림에서 리벳이나 수염을 지우고 둘레 색으로 메운다. discs: (가로, 세로, 반지름), strokes: (점들, 반너비)"""
    H, W = sh.a.shape[:2]; hole = np.zeros((H, W), bool); M, box_ = 70, []
    def spot(x, y, r):
        a, b, c, d = max(int(x - r), 0), min(int(x + r) + 2, W), max(int(y - r), 0), min(int(y + r) + 2, H); hole[c:d, a:b] |= (np.arange(a, b)[None] - x) ** 2 + (np.arange(c, d)[:, None] - y) ** 2 < r * r
    for x, y, r in discs: spot(x, y, r); box_.append((x - r, y - r, x + r, y + r))
    for pts, r in strokes:
        q = spline(np.c_[A(pts, float), np.zeros(len(pts))], 240)[:, :2]
        for x, y in q: spot(x, y, r)
        box_.append((*(q.min(0) - r), *(q.max(0) + r)))
    a, out = sh.a, sh.a.copy(); noise = (np.random.RandomState(2).rand(H, W, 1) - .5).astype(F4) * .02
    for x0, y0, x1, y1 in box_:                                                 # 구멍마다 둘레만 잘라 좁은 붓에서 넓은 붓으로 메운다
        Y, X = slice(max(int(y0) - M, 0), min(int(y1) + M, H)), slice(max(int(x0) - M, 0), min(int(x1) + M, W)); c, ok = a[Y, X], ~hole[Y, X]; left = ~ok; o = out[Y, X]
        for r in (3, 6, 12, 24, 48):
            w = blur(ok.astype(F4), r); k = left & (w > .12)
            if k.any(): o[k] = np.stack([blur(c[..., i] * ok, r)[k] for i in range(3)], 1) / w[k][:, None]; left = left & ~k
    sh.a = clamp(out + hole[..., None] * noise).astype(F4); sh.h_, sh.s_, sh.v_ = hsv(sh.a); sh.m = {}
def sheets():
    f, d, b = (RD + 'tick_%s.png' % k for k in ('front', 'side', 'back')); F_ = Sheet(f, 746.5, 2460, 2323, 0); L = Sheet(d, 760.2, 2180.4, 1790, 90); B = Back(b, 765, 0, 2130, 180)
    h = lambda P, r: [(110 + x / .72, 220 + y / .72, r) for x, y in P]; t = lambda P, r: [(220 + x / .8, 1200 + y / .8, r) for x, y in P]; hs = lambda P: [(110 + x / .72, 220 + y / .72) for x, y in P]
    wl = [[(60, 487), (130, 479), (200, 482), (280, 500), (372, 531)], [(30, 598), (100, 570), (180, 550), (260, 545), (362, 549)], [(95, 694), (150, 645), (220, 605), (290, 582), (362, 573)]]
    heal(F_, h([(331, 222), (585, 222), (296, 285), (620, 285), (249, 357), (667, 357), (236, 447), (680, 447), (401, 457), (515, 457), (370, 489), (546, 489), (385, 200), (531, 200), (396, 235), (519, 235), (405, 278), (510, 278)], 19) + t([(264, 105), (579, 105), (257, 184), (586, 184), (391, 352), (451, 352), (288, 378), (565, 378), (252, 425), (590, 425), (265, 728), (577, 728)], 25) + t([(378, 180), (463, 180), (373, 257), (469, 257), (228, 321), (615, 321), (93, 209), (750, 209), (85, 253), (757, 253), (97, 363), (746, 363), (133, 408), (709, 408)], 18),
         [(q, 15) for S_ in (1, -1) for q in ([(746.5 + S_ * x, y) for x, y in ((0, 1108), (57, 1100), (110, 1077), (150, 1053), (176, 1036))], [(746.5 + S_ * x, y) for x, y in ((174, 1044), (160, 1058), (150, 1072))], [(746.5 + S_ * x, y) for x, y in ((99, 850), (80, 900), (58, 948))], [(746.5 + S_ * x, y) for x, y in ((150, 1070), (110, 1090), (66, 1106))], [(746.5 + S_ * x, y) for x, y in ((0, 1100), (18, 1092), (34, 1084))], [(746.5 + S_ * x, y) for x, y in ((205, 1062), (204, 1084))], [(746.5 + S_ * x, y) for x, y in ((82, 834), (121, 855), (156, 895), (180, 950), (182, 985), (172, 1034))])] + [([(746.5, 1010), (746.5, 1060), (746.5, 1112)], 12)] + [(hs(w), 9) for w in wl] + [(hs([(917 - x, y) for x, y in w]), 9) for w in wl])
    c1 = lambda P, r: [(420 + x, 1150 + y, r) for x, y in P]; c2 = lambda P, r: [(420 + x, 1850 + y, r) for x, y in P]; e = lambda P, r: [(60 + x / .85, 420 + y / .85, r) for x, y in P]; es = lambda P: [(60 + x / .85, 420 + y / .85) for x, y in P]
    heal(L, c1([(190, 158), (190, 235), (460, 330), (487, 378), (502, 110), (508, 277), (543, 332), (620, 257), (656, 205), (690, 353), (602, 434), (250, 613), (430, 657), (492, 572), (584, 552), (345, 33), (448, 52), (288, 22)], 20) + c1([(345, 280), (333, 325), (197, 468), (271, 428)], 12) + c2([(410, 76), (265, 60)], 20) + e([(427, 300), (483, 367), (512, 416), (427, 440), (433, 238), (166, 443), (192, 473), (268, 285), (314, 248), (369, 220), (428, 204)], 14),
         [(es(w), 9) for w in ([(160, 514), (230, 497), (300, 493), (372, 501)], [(170, 536), (250, 550), (320, 580), (386, 621)], [(156, 556), (215, 590), (260, 640), (296, 698)])])
    heal(L, [(990, 1860, 101), (406, 1096, 17), (184, 930, 15)], [([(162, 1014), (205, 986), (245, 966), (284, 957), (300, 962)], 10), ([(300, 962), (325, 985), (345, 1020), (353, 1060), (350, 1088)], 10), ([(188, 928), (215, 915), (253, 913), (275, 930), (292, 953)], 10), ([(170, 1090), (205, 1120), (245, 1136), (290, 1136), (330, 1124), (356, 1106), (372, 1088)], 15), ([(350, 1084), (364, 1096), (378, 1108)], 13), ([(318, 1120), (345, 1150), (388, 1198)], 14), ([(326, 1088), (350, 1104), (368, 1090)], 16), ([(243, 1078), (275, 1098), (308, 1112)], 14), ([(160, 1092), (192, 1116)], 13), ([(140, 900), (160, 905), (196, 945), (215, 965)], 10)])
    heal(B, [(x * 1.53, y * 1.53, 21) for x, y in ((341, 798), (658, 798), (338, 879), (661, 879), (374, 971), (625, 971), (295, 1013), (704, 1013), (472, 1048), (526, 1048), (372, 1068), (628, 1068), (293, 1105), (707, 1105), (330, 1189), (669, 1189), (526, 1156), (526, 1274), (380, 1367), (619, 1367), (431, 405), (568, 405), (431, 437), (569, 437), (431, 479), (569, 479))])
    R = Sheet(d, 760.2, 2180.4, 1790, -90, flip=True); R.a = L.a[:, ::-1].copy(); R.h_, R.s_, R.v_ = hsv(R.a); R.m = {}; return {'F': F_, 'L': L, 'R': R, 'B': B}

# ───────────────────────── 칠 ─────────────────────────
VIEWS = dict(chest='FL', belly='F', abdf='FL', backp='LB', abdb='LB', abdu='', haunch='FLB', cover='L', uparm='FL', forearm='FL', shin='FL')
class Tick(Painter):
    PAL = {**Painter.PAL, 'copper': '#c38266', 'brass': '#cda065', 'dark': '#48433f', 'muz': '#dcb692', 'ear': '#d79a5c', 'red': '#bd3a2e'}
    PAL0 = {**Painter.PAL0, 'cop': hexc('#d08a5c'), 'headc': hexc('#cf8a5c'), 'earc': hexc('#d79c62'), 'brass': hexc('#d3a862')}
    KEEP = {**Painter.KEEP, 'cop': .55, 'headc': .55, 'earc': .65}
    def run(s, only=None):
        for i, p in enumerate(s.at.parts):
            if only and p.name not in only: continue
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    # ── 구리 ──
    def base(s, col='copper', k=1.0):
        """구리 바탕: 얼룩덜룩한 열 자국과 갈색 때, 눌린 자리, 짧은 긁힘"""
        b = hexc(s.PAL[col]) if col[0] != '#' else hexc(col); c = s.tone(b, .075, 15); P = s.P
        q = fbm(P, 13, 71, 3); c = mixc(c, c * A((1.06, .92, .86), F4), smooth(.52, .72, q) * .55 * k); c = mixc(c, c * A((.80, .72, .70), F4), smooth(.56, .74, fbm(P, 24, 73, 3)) * .60 * k)
        return c, b
    def scratch(s, c, k=1.0):
        """겉면을 따라 비스듬히 누운 짧은 긁힘: 어두운 것과 밝은 것"""
        P, m = s.P, np.argmax(np.abs(s.N), 1); u, v = np.where(m == 0, P[:, 2], P[:, 0]), np.where(m == 1, P[:, 2], P[:, 1]); a, b = u * .78 + v * .62, v * .78 - u * .62
        g = smooth(.83, .88, n2(a * 20, b * 330, 51)) * smooth(.52, .66, n3(P, 17, 52)) * k; c = c * (1 - g * .45)[:, None]
        g = smooth(.85, .89, n2(b * 22, a * 350, 58)) * smooth(.54, .68, n3(P, 15, 54)) * k; return c * (1 + g * .34)[:, None]
    def finish(s, c, b, met=.9, hat=.75, wear=.7, occ=None):
        """틈은 갈색으로 눌리고, 모서리는 닳아 밝고, 아주 깊은 곳은 먹이다"""
        d = smooth(.78, .30, s.AO) + smooth(-25, -120, s.cv) * .8; c = mixc(c, b * A((.40, .30, .26), F4), clamp(d * .72)); c = s.wear(c, wear, .0030, (1.36, 1.33, 1.27)); c = mixc(c, INK, smooth(.27, .10, s.AO) * .8); s.end(c, met, hat=hat, occ=occ)
    def hem(s, c, w=.0010, k=.8):
        """덧댄 판의 가장자리에 긋는 먹선"""
        return mixc(c, INK, smooth(w * 2.4, w * .1, s.ed) * k) if 'ed' in s.p.mesh.attr else c
    def m_plate(s):
        c, b = s.base(); v = VIEWS.get(s.p.name, '')
        if v: c, _ = s.art(c, 'cop', b, v, .30, .75, .95, 3, 7, gate=smooth(.0030, .0085, s.ed) if 'ed' in s.p.mesh.attr else None, eps=.012)
        s.finish(s.hem(s.scratch(c)), b)
    def m_cop(s): c, b = s.base(); s.finish(s.hem(s.scratch(c), .0008, .6), b)
    def m_limb(s):
        c, b = s.base(k=.8); c, _ = s.art(c, 'cop', b, VIEWS[s.p.name], .35, .85, .55, 3, 6, eps=.010); s.finish(s.scratch(c, .8), b)
    def m_paw(s): c, b = s.base(k=.8); s.finish(s.scratch(c, .5), b)
    def m_foot(s):
        c, b = s.base(k=.9); q = s.P - A(T.AG, F4); f, l = q @ A(T.FK, F4), q @ A(T.FX, F4); g = np.zeros(len(f), F4)
        for l0, a, e in ((-.0125, .030, .104), (.0010, .044, .100), (.0140, .034, .104)): g = np.maximum(g, line(l - l0 * (1 + (f - .03) * 5) - (n3(s.P, 60, 81) - .5) * .001, .00065) * smooth(a - .006, a + .006, f) * smooth(e + .006, e - .006, f) * (s.N[:, 1] > .2))
        s.finish(mixc(s.scratch(c), INK, g * .75), b)
    def m_claw(s):
        b = hexc('#dba678'); c = s.tone(b, .05, 30); c = mixc(c, hexc('#f3d2a8'), smooth(.45, .75, fbm(s.P, 70, 5, 2)) * .35); s.finish(c, b, .5, .6, .4)
    def m_rivet(s): b = hexc('#d68f62'); c = s.tone(b, .06, 60); s.finish(c, b, 1.0, .5, .4)
    def m_tail(s):
        C_ = spline(A(T.TAIL), 511); k = np.empty(len(s.P), F4)
        for q in np.array_split(np.arange(len(s.P)), len(s.P) // 20000 + 1): k[q] = np.argmin(((s.P[q][:, None] - C_[None]) ** 2).sum(2), 1) / 510 * 17
        f = np.abs(k - np.round(k)) * (np.round(k) > .5) + 9 * (np.round(k) < .5); L_ = np.linalg.norm(np.diff(C_, axis=0), axis=1).sum() / 17
        c, b = s.base(k=.9); c = c * (1 + .10 * smooth(.12, .20, f) * smooth(.34, .22, f))[:, None]; c = c * (1 - .10 * smooth(.2, .8, -s.N[:, 1]))[:, None]; g = n3(s.P * A((1, 1, 1), F4), 210, 83); c = c * (1 + (g - .5) * .10)[:, None]; s.finish(mixc(s.scratch(c, .6), INK, smooth(.0016, .0008, f * L_) * smooth(17.2, 15.5, k) * .9), b)
    # ── 놋쇠와 검은 쇠 ──
    def m_brass(s):
        b = hexc(s.PAL['brass']); c = s.tone(b, .08, 18); c = mixc(c, c * A((.78, .70, .62), F4), smooth(.54, .74, fbm(s.P, 26, 41, 3)) * .7); s.finish(s.scratch(c, .8), b, 1.0, .6, .8)
    def m_slot(s): b = hexc('#d6aa6e'); s.finish(s.tone(b, .07, 60), b, 1.0, .5, .5)
    def m_dark(s):
        b = hexc(s.PAL['dark']); c = s.tone(b, .14, 20); c = mixc(c, hexc('#6d665f'), smooth(20, 90, s.cv) * .55); c = c * (1 + (fbm(s.P, 60, 91, 2) - .5) * .22)[:, None]; s.finish(s.scratch(c, .7), b, .55, .7, .3)
    # ── 머리 ──
    def muzzle(s):
        """수염이 난 볼과 턱: 옅은 색이 덮는 정도와, 콧등 판과의 이음선까지의 거리"""
        P = s.P; x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; zb = np.interp(y, [.55, .596, .622, .661, .694, .707, .74], [.205, .236, .231, .238, .266, .302, .36]); br = np.interp(y, [.60, .651, .684, .72], [.024, .0285, .0440, .058]); d = z - zb; e = np.where(y < .643, .02, x - br)
        return d, e, x, y, z
    def m_head(s):
        c, b = s.base(k=.45); d, e, x, y, z = s.muzzle(); mz = hexc(s.PAL['muz']); ym = np.interp(z, [.214, .225, .255, .290, .322, .342], [.611, .605, .596, .5866, .5828, .5868]); pale = smooth(-.0008, .0008, d) * smooth(-.0008, .0008, e) * smooth(-.006, .000, y - ym); chin = smooth(.608, .572, y) * smooth(.06, .20, z) * (1 - pale)
        lit = lambda q: q * (1 + (fbm(s.P, 34, 31, 2) - .5) * .10)[:, None]; c = mixc(c, lit(np.repeat(mz[None], len(x), 0)), np.maximum(pale, chin * .62))
        q, w = project(s.P, s.N, [s.sheets[v] for v in 'FLRB'], 'headc', .30, .78, 3, 6, .010); ref = mixc(np.repeat(s.PAL0['headc'][None], len(x), 0), hexc('#dcb896'), np.maximum(pale, chin * .62)); L = lum(ref); r = lum(q) / np.maximum(L, 1e-3); r2 = np.where(r < 1, 1 - (1 - r) * .55, 1 + (r - 1) * .5); r3 = np.where(r < .42, r, r2); r3 = np.where(r3 < 1, lerp(r3, 1.0, np.maximum(smooth(.020, .010, np.abs(e)) * (d > -.004), smooth(.012, .005, np.abs(d))) * smooth(.60, .62, y)), r3)
        # 그림의 명암과 먹선만 옮기고 색은 바탕을 따른다. 눈과 이음선 둘레는 직접 긋는다
        ey = np.linalg.norm((np.stack([x, y, z], 1) - A(T.EYE, F4)) * A((1, 1, .8), F4), axis=1); crg = 1 - smooth(.024, .012, x - np.interp(z, [0, .15, .20, .235, .257], [.0635, .0600, .0530, .0440, .042])) * smooth(.690, .715, y); g = w * smooth(.047, .056, ey) * .85 * crg; c = c * (1 + (clamp(r3, .25, 1.5) - 1) * g)[:, None]
        # 콧등 판과 볼의 이음선, 주둥이를 두른 선
        w0 = .0011 * (.8 + .5 * n3(s.P, 50, 32)); k = line(d, w0) * smooth(.588, .596, y) * smooth(.722, .712, y); k = np.maximum(k, line(e, w0 * .8) * (d > 0) * smooth(.645, .652, y) * (y > .644))
        # 코밑 가운데 선과 입, 수염구멍
        k = np.maximum(k, line(x, .0012) * smooth(.300, .320, z) * smooth(.632, .626, y) * (y > .592)); c = mixc(c, INK, k * .85); M = T.mouthline(); near = (np.abs(y - .598) < .03) & (z > .19) & (x < .09); dm = np.full(len(x), 1.0, F4)
        if near.any(): dm[near] = T.linedist(np.stack([x, y, z], 1)[near].astype(float), M[::2])
        c = mixc(c, hexc('#8a5238'), smooth(.0105, .0060, dm) * .40); dp = np.zeros(len(x), F4); dp[near] = -T.base_sdf(np.stack([x, y, z], 1)[near].astype(float)); c = mixc(c, INK, smooth(.0009, .0026, dp + .0006 * (n3(s.P, 120, 35) - .5)) * (dm < .012) * .94)
        for z0, y0 in ((.302, .628), (.294, .618), (.286, .634), (.300, .640), (.281, .622), (.291, .608)): c = mixc(c, hexc('#5a3a2a'), smooth(.0019, .0011, np.hypot(z - z0, y - y0)) * (x > .03) * .9)
        # 이마 가운데의 이음선, 뺨의 이음선, 눈 위의 접힌 선
        k = line(P0 := s.P[:, 0], .0010) * smooth(.705, .715, y) * (z > .10) * .8; k = np.maximum(k, line(s.P[:, 0], .0010) * (z < .02) * .8); zz = z - np.interp(y, [.585, .610, .625, .690, .700], [.115, .090, .080, .1205, .150]); k = np.maximum(k, line(zz, .0010) * ((y < .610) | (y > .690)) * (y < .703) * (x > .08) * .8)
        _, u, r = T.eyeax(np.stack([x, y, z], 1).astype(float)); an = np.arctan2(y - T.EYE[1], (x - T.EYE[0]) * .72 - (z - T.EYE[2]) * .70); k = np.maximum(k, line(r - .0560 - .004 * np.sin(an), .0011) * smooth(.35, .6, an) * smooth(2.9, 2.6, an) * .85); c = mixc(c, INK, k)
        c = mixc(c, hexc('#4a2418'), smooth(.0455, .0405, r) * (np.abs(u) < .03) * .85); s.finish(s.scratch(c, .5), b, .75 * (1 - .75 * np.maximum(pale, chin * .6)), .7)
    def m_crest(s): c, b = s.base(k=.8); c, _ = s.art(c, 'cop', b, 'FLRB', .30, .75, .7, 3, 7, gate=smooth(.003, .008, s.ed), eps=.012); c = mixc(c, INK, line(s.P[:, 0], .0010) * .55); s.finish(s.hem(s.scratch(c)), b)
    def m_eye(s):
        """붉은 유리알: 위는 짙고 아래로 갈수록 달아오른다. 빛점은 두 눈 모두 왼쪽 위"""
        sx = np.where(s.P[:, 0] > 0, 1, -1); E = A(T.EYE, F4) * np.stack([sx, 0 * sx + 1, 0 * sx + 1], 1); f = A((.0, .10, .995), F4); q = (s.P - E) / T.EYE_R; n = A(T.EYE_N, F4) * np.stack([sx, 0 * sx + 1, 0 * sx + 1], 1); v = norm(n * .62 + f * .38); X = norm(np.cross(np.broadcast_to(A((0, 1, 0), F4), v.shape), v)); Y = np.cross(v, X); u, w = (q * X).sum(1), (q * Y).sum(1); r = np.hypot(u, w)
        c = mixc(np.repeat(hexc('#c9240f')[None], len(u), 0), hexc('#ff5a1f'), smooth(.45, -.65, w)); c = mixc(c, hexc('#ffb253'), smooth(.55, .30, np.hypot(u * .9, (w + .46) * 1.5)) * .85); c = mixc(c, hexc('#ff7a35'), smooth(.36, .10, np.hypot(u - .28, w - .10)) * .55); c = mixc(c, hexc('#5c0d08'), smooth(.72, 1.0, r) * .9); c = mixc(c, hexc('#8c160c'), smooth(.25, .75, w) * .45)
        h = np.maximum(smooth(1.05, .92, np.hypot((u + .30) / .24, (w - .40) / .29)), smooth(1.1, .9, np.hypot(u - .30, w + .02) / .085) * .75); c = mixc(c, hexc('#fff3e2'), h); s.end(c, 0.0, occ=np.ones(len(u), F4), hat=0.0, glow=np.maximum(lerp(.62, .22, smooth(.55, 1.0, r)), h * .42))
    def m_lid(s):
        """눈꺼풀: 몸보다 조금 짙은 구리. 뜬 눈에서는 눈알 뒤에 숨어 있으므로 구운 그늘을 쓰지 않는다"""
        b = hexc('#b9714a'); c = s.tone(b, .07, 40); e = s.P - A(T.EYE_C, F4); e[:, 0] = s.P[:, 0] - T.EYE_C[0]; u, v = e @ A(T.EYE_N, F4), e @ A(T.EYE_U, F4) * (1 if s.p.name == 'lid' else -1); a = np.arctan2(v, u) % (2 * math.pi)
        c = mixc(c, hexc('#e6a878'), smooth(1.80, 1.66, a) * .5); c = mixc(c, INK, smooth(1.635, 1.605, a) * .95); c = mixc(c, INK, line(a - 1.86, .012) * .7); s.end(c, .7, occ=np.ones(len(a), F4), hat=.4)
    def m_rim(s): s.end(np.repeat(hexc('#231714')[None], len(s.P), 0), .2, hat=.3)
    def m_nose(s): b = hexc('#2b2626'); c = s.tone(b, .10, 40); q = s.P - A((-.006, .6545, .3560), F4); c = mixc(c, hexc('#a59c97'), smooth(1.05, .80, np.hypot(q[:, 0] / .0120, (q[:, 1] - q[:, 0] * .05) / .0050 + .15 * n3(s.P, 160, 33))) * (s.N[:, 1] > .1) * .9); c = mixc(c, hexc('#5b5350'), smooth(.15, .75, s.N[:, 0] * .7 + s.N[:, 1] * .4) * .35); s.end(mixc(c, INK, smooth(.6, .25, s.AO) * .8), 0.0, hat=.4)
    def m_tooth(s): b = hexc('#f3ead6'); c = s.tone(b, .03, 40); c = mixc(c, hexc('#d9c39c'), smooth(.572, .588, s.P[:, 1]) * .55); s.end(s.grime(c, .5, .7), 0.0, hat=.3)
    def m_whisk(s): s.end(np.repeat(hexc('#2a1a14')[None], len(s.P), 0), 0.0, hat=0.0)
    def m_fur(s): b = hexc('#a35f3a'); c = s.tone(b, .12, 40); s.end(s.grime(mixc(c, hexc('#5a3020'), smooth(.55, .2, s.AO) * .6), .5, .6), 0.0, hat=.6)
    def m_ear(s):
        """귀: 바깥은 구리, 안은 황토색으로 바랬고 결이 둥글게 돈다"""
        S = 1 if s.p.name == 'earL' else -1; P = s.P * A((S, 1, 1), F4); N = s.N * A((S, 1, 1), F4); q = P - A(T.EC, F4); u, v = q @ A(T.ED, F4), q @ A(T.EU, F4); inn = smooth(-.05, .20, N @ A(T.EN, F4)); r = np.hypot(u / .119, v / .108)
        c, b = s.base(k=.8); e = hexc(s.PAL['ear']); i = s.tone(e, .07, 14); deep = np.linalg.norm(P - A(T.EB + T.EBN * .010, F4), axis=1); i = mixc(i, hexc('#9a5a3a'), smooth(.110, .050, deep) * .75); i = mixc(i, hexc('#f0bd78'), smooth(.55, .85, r) * smooth(1.05, .92, r) * .35); g = np.zeros(len(u), F4)
        for R, a0, a1 in ((.095, -.6, 1.7), (.062, -.8, 1.5)): t = np.arctan2(v + .040, u + .070); d = np.hypot(u + .070, v + .040); g = np.maximum(g, line(d - R - .004 * np.sin(t * 3), .0013, .0008) * smooth(a0, a0 + .3, t) * smooth(a1, a1 - .3, t))
        i = mixc(i, hexc('#5a2f1e'), g * .8); c = mixc(c, i, inn); art, w = project(s.P, s.N, [s.sheets[k] for k in ('FL' if S > 0 else 'FR')], 'earc', .25, .70, 3, 7, .012); ref = mixc(np.repeat(s.PAL0['cop'][None], len(u), 0), s.PAL0['earc'], inn); rr = lum(art) / np.maximum(lum(ref), 1e-3); rr = np.where(rr < 1, 1 - (1 - rr) * .6, 1 + (rr - 1) * .6)
        B, wb = project(s.P, s.N, [s.sheets['B']], 'cop', .35, .75, 3, 7, .012); rb = lum(B) / lum(s.PAL0['cop']); c = c * (1 + (clamp(rr, .35, 1.4) - 1) * w * .55)[:, None]; c = c * (1 + (clamp(np.where(rb < 1, 1 - (1 - rb) * .55, rb), .4, 1.35) - 1) * wb * .6)[:, None]; s.finish(s.scratch(c, .7), b, lerp(.85, .45, inn), .75)
    # ── 목도리 ──
    def m_scarf(s):
        b = hexc(s.PAL['red']); c = s.tone(b, .06, 13); g = n2((s.P[:, 0] + s.P[:, 2]) * 60 + s.P[:, 1] * 24, s.P[:, 1] * 260, 21); c = c * (1 + (g - .5) * .08)[:, None]; c = mixc(c, hexc('#6f1c1c'), smooth(-8, -60, s.cv) * .65 + smooth(.75, .30, s.AO) * .35); c = mixc(c, hexc('#dc6148'), smooth(12, 70, s.cv) * .40); c = mixc(c, INK, smooth(-90, -190, s.cv) * .55); s.end(s.grime(s.stitch(c, .0060, .0007, .55, .25), .5, .6), 0.0, hat=1.0)
