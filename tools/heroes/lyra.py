"""리라 한 벌: 조각을 모아 뼈대에 묶고 칠한다"""
import os
from kit import *
import lyra_head as H, lyra_body as B
from atlas import Part
import paint
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', '')
HS = 1.17                                    # 머리는 도면보다 크다 (y 1.19를 붙들고 키운다)

def parts():
    P = []
    def add(d, spec):
        for k, v in d.items():
            mat, o = spec[k]; P.append(Part(k, join(v) if isinstance(v, list) else v, mat, **o))
    head = sdf_mesh(H.head_sdf, (-.13, 1.10, -.12), (.13, 1.50, .17), .0042, relax=3); Y = H.eyes(); head = Y.hole(head, snap=True)
    P += [Part('lids', Y.lids(), 'skin', dens=5.0, mirror=True, lw=.8, face=True), Part('ball', Y.eyeball(), 'ball', dens=5.0, mirror=True, lw=0, face=True), Part('lash', Y.lashes(), 'lash', dens=.8, mirror=True, lw=.15, face=True),
          Part('lashlow', Y.lower(), 'lash', dens=.6, mirror=True, lw=0, face=True), Part('brow', Y.brow(), 'brow', dens=1.7, mirror=True, lw=.2, face=True), Part('spark', join([Y.spark(1), Y.spark(-1)]), 'spark', dens=.6, lw=0, face=True)]
    base, L = H.hair(); P.append(Part('head', head, 'skin', dens=1.0, lw=.8))
    P.append(Part('hbase', base, 'hair', dens=.5, lw=.6)); P.append(Part('hair', join(L), 'hair', dens=.72, lw=.8, bdens=.6))
    add(H.hat(), {'brim': ('hat', dict(lw=.9, bdens=.5)), 'cone': ('hat', dict(lw=.9)), 'band': ('band', dict(lw=.6)), 'hrivet': ('brassbtn', dict(lw=.25)), 'cog': ('cog', dict(lw=.45))})
    add(H.monocle(), {'mono': ('mono', dict(lw=.4)), 'glint': ('glint', dict(lw=0, dens=.5)), 'mchain': ('mono', dict(lw=.18, dens=.45))})
    add(B.bodice(), {'bodice': ('purple', dict(lw=.8))})
    add(B.front(), {'panel': ('cream', dict(lw=.45)), 'ptrim': ('gold', dict(lw=.35)), 'frog': ('brassbtn', dict(lw=.35)), 'pbtn': ('pearl', dict(lw=.2))})
    add(B.collar(), {'collar': ('purple', dict(lw=.6)), 'ctrim': ('gold', dict(lw=.35)), 'ribbon': ('ribbon', dict(lw=.5))})
    add(B.bow(), {'bow': ('ribbon', dict(lw=.55))})
    add(B.cape(), {'cape': ('cape', dict(lw=.9)), 'ctrim2': ('gold', dict(lw=.4)), 'leaf': ('leaf', dict(lw=.3, dens=1.3))})
    add(B.skirt(), {'skirt': ('skirt', dict(lw=1.0)), 'frill': ('frill', dict(lw=.6, dens=.8))})
    add(B.belt(), {'belt': ('belt', dict(lw=.6)), 'buckle': ('brassfine', dict(lw=.4)), 'keeper': ('purple', dict(lw=.4)), 'bag': ('leather', dict(lw=.7)), 'bagflap': ('leather', dict(lw=.55)), 'bagbtn': ('brassbtn', dict(lw=.3))})
    add(B.stocking(), {'stocking': ('stocking', dict(dens=.8))})
    add(B.boot(), {'boot': ('boot', dict(mirror=True)), 'sole': ('sole', dict(mirror=True, dens=.7, lw=.8)), 'cuff': ('cuff', dict(mirror=True, lw=.8)), 'bstrap': ('leather', dict(mirror=True, lw=.5)), 'bbuckle': ('brassfine', dict(mirror=True, lw=.3))})
    add(B.sleeve(), {'sleeve': ('sleeve', dict(mirror=True, lw=.9)), 'bell': ('bell', dict(mirror=True, lw=.6))})
    add(B.hand(), {'hand': ('hand', dict(mirror=True, lw=.6)), 'nail': ('nail', dict(mirror=True, lw=0, dens=.7))})
    return P

def sheets():
    f, d, b, t = (RD + 'lyra_%s.png' % k for k in ('front', 'side', 'back', 'turn')); up = lambda by, u: (by - u * 1.19 * (1 - 1 / HS), u / HS)
    S = {'F': Sheet(f, 765, 2661, 1580, 0), 'L': Sheet(d, 800, 2638, 1692, 90), 'R': Sheet(d, 800, 2638, 1692, -90, flip=True), 'B': Sheet(b, 765, 2686, 1715, 180), 'BL': Sheet(b, 765, 2651, 1640, 180), 'EL': Sheet(d, 800, *up(2638, 1692), 90), 'ER': Sheet(d, 800, *up(2638, 1692), -90, flip=True)}
    for k, cx, by, yaw, fl, bx in (('HF', 436, 1454, 0, False, (150, 730)), ('HL', 1057, 1448, 90, False, (770, 1350)), ('HR', 1057, 1448, -90, True, (770, 1350)), ('HB', 1661, 1447, 180, False, (1380, 1940))): S[k] = Sheet(t, cx, *up(by, 826), yaw, flip=fl, box_=bx)
    return S

class Lyra(Painter):
    # 노란 햇빛 아래에서 도면의 보라로 보이도록 푸르게 잡는다
    PAL = {**Painter.PAL, 'purple': '#665090', 'cream': '#f3e7d4', 'skin': '#ffdcc0', 'hair': '#d3d3e4', 'violetgrey': '#5c4a5a', 'white': '#f1ebe6'}
    PAL0 = {**Painter.PAL0, 'purple': hexc('#69506e'), 'cream': hexc('#f0e4ce'), 'skin': hexc('#ffe5ce'), 'violetgrey': hexc('#6a555c'), 'white': hexc('#f1e5d9'), 'leather': hexc('#8c5f46'), 'brass': hexc('#cba370')}
    def run(s, only=None):
        for i, p in enumerate(s.at.parts):
            if only and p.name not in only: continue
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def fix(s, fn):
        """이미 칠한 자리를 다시 읽어 고친다"""
        y, x = s.at.iy[s.t], s.at.ix[s.t]; s.rgb[y, x] = clamp(fn(s.rgb[y, x]))
    # ── 얼굴 ──
    def m_skin(s):
        b = hexc(s.PAL['skin']); c = s.tone(b, .010, 9); P = s.P; x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; cx, cy, a_, b_ = H.LOOP
        s.AO = lerp(s.AO, 1.0, smooth(1.6, 1.35, np.hypot((x - cx) / a_, (y - cy) / b_)) * smooth(.04, .05, z)); sh = hexc('#e3a48c')
        # 볼과 코끝, 귀에 도는 붉은 기
        bl = np.exp(-((x - .058) / .019) ** 2 - ((y - 1.2830) / .0110) ** 2) * (z > .03); c = mixc(c, hexc('#f79f90'), bl * .42)
        # 볼 위의 짧은 빗금 두엇
        k = np.abs(((P[:, 0] * np.sign(P[:, 0]) * .9 + y * .55) * 155 + .2) % 1 - .5) * 2; c = mixc(c, hexc('#ee8f82'), smooth(.34, .16, k) * smooth(.0125, .0095, np.hypot((x - .0600) * .95, (y - 1.2825) * 2.0)) * (z > .03) * .55)
        ear = smooth(.090, .096, x) * smooth(1.268, 1.276, y) * smooth(1.350, 1.342, y) * smooth(.034, .024, np.abs(z + .012)); c = mixc(c, hexc('#f3b09a'), ear * .35)
        c = mixc(c, hexc('#c07c68'), ear * smooth(-30, -120, s.cv) * .9); c = mixc(c, INK, ear * smooth(-120, -230, s.cv) * .7)
        q, w = project(P, s.N, [s.sheets['EL'], s.sheets['ER']], 'skin', .15, .5, 9, 1, .02); g = smooth(.086, .094, x) * smooth(1.268, 1.276, y) * smooth(1.352, 1.344, y) * smooth(.036, .026, np.abs(z + .013)); c = mixc(c, flat(q, b, .6), w * g)
        # 쌍꺼풀 선과 그 안쪽의 그늘
        fr = smooth(.045, .055, z); q2 = np.stack([x, y], 1); poly = A([(.0240, 1.3366), (.0247, 1.3402), (.0272, 1.3433), (.0320, 1.3454), (.0405, 1.3466), (.0345, 1.3440), (.0292, 1.3408), (.0262, 1.3380)])
        near = (x < .078) & (np.abs(y - 1.340) < .02) & (z > .04); k = np.zeros(len(x), F4)
        if near.any(): d = seg_dist(q2[near], poly); k[near] = smooth(-.0005, .0005, np.where(inside(q2[near], poly), d, -d))
        c = mixc(c, hexc('#e3ab9a'), k * fr * .85)
        cr = spline(np.c_[A([(.0246, 1.3368), (.0290, 1.3412), (.0350, 1.3443), (.0420, 1.3456), (.0490, 1.3457), (.0548, 1.3450)]), np.zeros(6)], 40)[:, :2]; k = np.zeros(len(x), F4)
        if near.any(): d = seg_dist(q2[near], cr, closed=False); k[near] = smooth(.00055, .00020, d - .00020 * np.sin(clamp((q2[near, 0] - .0246) / .0302) * np.pi))
        c = mixc(c, hexc('#54303a'), k * fr * .9)
        if s.p.name == 'lids':
            r, up = s.a('ring'), s.a('upper'); c = mixc(c, hexc('#e09a8c'), smooth(.10, .0, r) * (1 - up) * .55)
            c = mixc(c, mixc(np.repeat(hexc('#d28f84')[None], len(x), 0), hexc('#1d1118'), smooth(.3, .7, up)), smooth(-.2, -.7, r)); return s.end(c, 0.0, occ=np.where(r < -.5, .55, 1.0).astype(F4), hat=0.0)
        # 턱 밑 그늘과 먹 빗금
        n = smooth(1.222, 1.196, y) * smooth(.10, .07, z + (y - 1.20) * .3); c = mixc(c, sh, np.maximum(n * .75, smooth(.62, .25, s.AO) * .6))
        h = np.abs(((P[:, 0] * .9 + y * 1.1 + n3(P, 40, 71) * .004) * 150) % 1 - .5) * 2; c = mixc(c, INK, smooth(1.206, 1.192, y) * (z > -.03) * smooth(.50, .28, h) * .60)
        occ = lerp(1.0, smooth(.05, .45, s.AO), (.8 * smooth(1.232, 1.195, y) + .3) * (1 - smooth(.03, .06, z) * smooth(1.215, 1.235, y))); s.end(c, 0.0, occ=occ, hat=.12)
    def m_ball(s):
        """안구: 윗눈꺼풀 그늘이 지는 흰자와, 아래로 갈수록 환해지는 보라 홍채"""
        x, y = np.abs(s.P[:, 0]), s.P[:, 1]; u, v, r = s.a('iu'), s.a('iv'), s.a('rho'); U = A(H.LIDS['normal'][0]); top = np.interp(x, U[:, 0], U[:, 1]) - y
        c = np.repeat(hexc('#f8f5f6')[None], len(x), 0); e = np.hypot((x - .0488) / .0238, (y - 1.3222) / .0175); c = c * (1 - .14 * smooth(.55, 1.05, e))[:, None]; c = mixc(c, hexc('#f0ccc6'), smooth(.0325, .0275, x) * .55)
        c = mixc(c, hexc('#bdb7cf'), smooth(.0050, .0044, top + (n2(x * 260, x * 0, 31) - .5) * .0008) * .85)
        an = np.arctan2(u, -v); st = n2(an * 9, r * 2.2, 32); b = mixc(np.repeat(hexc('#5d3f92')[None], len(x), 0), hexc('#7b58b4'), smooth(.25, -.20, v)); b = b * (1 + (st - .5) * .26 * smooth(.3, .6, r))[:, None]
        lo = smooth(.05, -.05, v + .10 + .30 * np.abs(u) - .08 * np.cos(an * 3)); b = mixc(b, hexc('#ab7ddb'), lo * .95); lo2 = smooth(.06, -.06, v + .46 + .18 * np.abs(u)) * smooth(.92, .80, r); b = mixc(b, hexc('#dcb0f2'), lo2 * .85)
        b = mixc(b, hexc('#3b2660'), smooth(.0072, .0062, top) * .70); pr = np.hypot(u / .325, (v - .06) / .41)
        b = mixc(b, hexc('#472e74'), smooth(1.05, .97, pr) * .95); b = mixc(b, hexc('#24133f'), line(pr - .98, .10, .06) * .95); b = mixc(b, hexc('#1d1030'), smooth(.84, .89, r + (st - .5) * .03))
        s.end(mixc(c, b, smooth(1.005, .985, r)), 0.0, occ=np.ones(len(x), F4), hat=0.0, glow=smooth(1.0, .9, r) * np.maximum(lo * .12, lo2 * .20))
    def m_lash(s): s.end(s.tone(hexc('#1b1118'), .05, 60), 0.0, occ=np.ones(len(s.P), F4), hat=0.0)
    def m_spark(s): s.end(np.ones((len(s.P), 3), F4), 0.0, occ=np.ones(len(s.P), F4), hat=0.0, glow=.30)
    def m_brow(s):
        v, u = s.a('bv'), s.a('bu'); c = s.tone(hexc('#9b96a8'), .04, 40); g = np.maximum(smooth(.18, .10, v), smooth(.84, .92, v)); g = np.maximum(g, smooth(.035, .015, u)); g = np.maximum(g, smooth(.88, .95, u)); s.end(mixc(c, hexc('#2c2430'), g * .95), 0.0, occ=np.ones(len(v), F4), hat=0.0)
    def m_hair(s):
        """긴 은발: 안쪽과 뿌리는 보랏빛 그늘, 결을 따라 끊긴 흰 붓자국이 정수리와 어깨 높이를 두른다"""
        b, d, h = hexc(s.PAL['hair']), hexc('#9089ab'), hexc('#ffffff'); v, u, o, k = s.a('hv'), s.a('hu'), s.a('ho'), s.a('id'); y = s.P[:, 1]
        c = s.tone(b, .022, 12); c = c * (1 + (n2(k * 311, v * 0, 60) - .5) * .07)[:, None]
        c = mixc(c, d, clamp(smooth(.05, -.55, o) * .90 + smooth(.55, .15, s.AO) * .70)); c = mixc(c, d, smooth(1.395, 1.440, y) * .55); c = mixc(c, d, (s.p.name == 'hbase') * .55 * np.ones(len(y), F4))
        # 그늘 진 결: 가닥의 한쪽 가장자리와 끝으로 갈수록 넓어지는 어두운 줄
        e = u * np.where(k > .5, 1, -1); g = smooth(.30, .62, e + (n2(k * 57, v * 3.2, 67) - .5) * .7) * smooth(.30, .72, v) * smooth(.0, .3, o); c = mixc(c, hexc('#aaa4c2'), g * .75)
        g = smooth(.60, .68, n2(u * 6 + k * 23, v * 1.1 + k * 71, 63)) * smooth(.12, .4, v) * smooth(1.0, .85, v) * smooth(.0, .3, o); c = mixc(c, hexc('#aaa4c2'), g * .60)
        st = n2(u * 6.5 + k * 91, y * 9 + k * 37, 61) * .65 + n2(u * 15 + k * 53, y * 14 + k * 11, 62) * .35; j = (n2(k * 97, u * 1.2, 66) - .5) * .05
        for y0, w, a in ((1.372, .026, .95), (1.085, .036, 1.0), (1.20, .020, .35)): m = np.exp(-((y + j - y0) / w) ** 2) * a; c = mixc(c, h, smooth(.0, .10, m * .60 + st - .98) * smooth(.1, .4, o) * .95)
        # 먹선: 가닥 가운데의 결
        g = np.zeros(len(u), F4); w = .030 + .04 * smooth(.3, .9, v)
        for t in (-.42, .28): g = np.maximum(g, line(u - t - (k - .5) * .5 - (v - .5) * .25 * np.sign(t), w * .5) * smooth(.36, .56, v + (n2(k * 77 + t, v * 0, 64) - .5) * .4) * smooth(1.0, .88, v) * (n2(k * 191 + t * 9, u * 0, 65) > .55))
        c = mixc(c, hexc('#3a3246'), g * .70 * smooth(-.1, .2, o)); c = mixc(c, hexc('#574f70'), smooth(.22, .06, s.AO) * .75); s.end(c, 0.0, occ=lerp(.35, 1.0, smooth(.08, .50, s.AO)), hat=.10)
    # ── 모자 ──
    def m_hat(s):
        br = s.p.name == 'brim'; s.cloth('purple', ('HF', 'HL', 'HR', 'HB'), .0130 if br else 0, inner='#43305f' if br else None, close=4, cut=3, lo=.35, hi=.80, k=.80, stitchk=.0)
        if br:
            # 테두리를 따라가는 바느질과 닳은 가장자리
            an = np.arctan2(s.P[:, 0], s.P[:, 2]); d = s.ed; g = line(d - .0135, .0011) * (((an * 44) % 1) < .62) * (s.bk < .5); e = smooth(.0050, .0015, d) * smooth(.45, .65, n3(s.P, 34, 91)) * (s.bk < .5)
            hx = np.abs((an * 95 + n2(an * 9, d * 30, 92) * 1.4) % 1 - .5) * 2; h = smooth(.55, .25, hx) * smooth(.055, .0, np.abs(d - .150)) * smooth(.50, .62, n2(an * 5, d * 0, 93)) * (s.bk < .5)
            s.fix(lambda c: mixc(mixc(mixc(c, hexc('#2c1f38'), g * .85), c * 1.28, e * .7), INK, h * .45))
    def m_band(s): 
        s.metal((), col='#cc9d50', scr=.8, patina=.7); an = np.arctan2(s.P[:, 0], s.P[:, 2]); v = s.a('gu') / .0236
        # 놋쇠에 그은 붓자국: 밝은 띠와 짧은 빗금
        g = smooth(.55, .75, n2(an * 2.2, v * .4, 97)) * smooth(.75, .45, np.abs(v + .1)); q = np.abs((an * 60 + n2(an * 8, v * 1.5, 98) * 1.5) % 1 - .5) * 2; h = smooth(.45, .2, q) * smooth(.52, .66, n2(an * 2.4 + 9, v * .3, 99)) * smooth(-.9, .3, -v)
        s.fix(lambda c: mixc(c * (1 + .20 * g)[:, None], hexc('#5a3818'), h * .55))
    def m_cog(s): s.metal((), col='#c48f48', scr=.7)
    def m_mono(s): s.metal((), col='#cfa050', scr=.0, patina=.4)
    def m_glint(s): s.end(np.ones((len(s.P), 3), F4) * .97, 0.0, occ=np.ones(len(s.P), F4), hat=0.0, glow=.35)
    # ── 옷 ──
    def m_purple(s): s.cloth('purple', 'FLRB', .0070, inner='#47345f', close=6, cut=4)
    def m_cream(s): s.cloth('cream', 'FL', 0, inner='#c9b797', close=5, cut=4)
    def m_gold(s): s.metal((), col='#d3a95f', scr=.0, patina=.35, met=.75)
    def m_leaf(s):
        s.metal((), col='#cfa254', scr=0, patina=.6, met=.8); x, y = np.abs(s.P[:, 0]) - .1125, s.P[:, 1]; r = np.hypot(x, y - .9835); g = np.maximum(line(r - .0042, .0005), line(np.abs(x) - .0050 - (y - .975) * .30, .0005) * (y < .984)); s.fix(lambda c: mixc(c, hexc('#4a2e18'), g * .8))
    def m_ribbon(s):
        s.cloth('cream', 'FL', 0, close=5, cut=3, tone=.03); s.fix(lambda c: mixc(mixc(c, hexc('#c2a789'), smooth(-6, -45, s.cv) * .55), hexc('#8a6f5e'), smooth(-45, -120, s.cv) * .6))
    def m_pearl(s): c = s.tone(hexc('#d9c6a4'), .05, 60); s.end(s.grime(c, .5, .6), 0.0)
    def m_cape(s): s.cloth('purple', 'FLRB', 0, inner='#7a5744', close=6, cut=4)
    def m_skirt(s):
        s.cloth('purple', 'FLRB', 0, inner='#47345f', close=6, cut=5, gate=smooth(.548, .580, s.P[:, 1]))
        # 자락 위의 금줄
        y = s.P[:, 1]; d = s.a('ed'); n = (n3(s.P, 60, 94) - .5) * .0012; g = smooth(.0060, .0048, np.abs(d - .0290 + n)) * (y < .56) * (s.bk < .5); e = line(np.abs(d - .0290 + n) - .0055, .0007) * (y < .56) * (s.bk < .5); gc = s.tone(hexc('#d3a95f'), .06, 24)
        s.fix(lambda c: mixc(c + (gc * (1 - .30 * smooth(.6, .2, s.AO))[:, None] - c) * g[:, None], INK, e * .75)); yy, xx = s.at.iy[s.t], s.at.ix[s.t]; s.met[yy, xx] = np.maximum(s.met[yy, xx], g * .75)
    def m_frill(s):
        c = s.tone(hexc(s.PAL['white']), .025, 14); c = mixc(c, hexc('#b7abc0'), smooth(-4, -60, s.cv) * .65); c = mixc(c, hexc('#8d7f98'), clamp(smooth(.75, .30, s.AO) * .75 + smooth(.462, .480, s.P[:, 1]) * .35)); c = mixc(c, INK, smooth(-90, -190, s.cv) * .45)
        c = mixc(c, hexc('#d9cbb4'), line(s.ed - .0045, .0006) * (s.P[:, 1] < .445) * .8); c = mixc(c, hexc('#8d7f98'), smooth(.3, .7, s.bk) * .6); s.end(s.grime(c, .3, .4), 0.0, hat=.6)
    def m_stocking(s): s.cloth('violetgrey', 'FB', 0, close=6, cut=5, tone=.03, k=.7); s.fix(lambda c: c * (1 + .20 * np.exp(-((s.P[:, 1] - .385) / .040) ** 2) * smooth(.2, .8, s.N[:, 2]))[:, None])
    def m_sleeve(s): s.cloth('purple', 'FLB', 0, inner='#4c3a50', close=6, cut=4)
    def m_bell(s):
        s.metal('FLB', k=1.0, close=4, cut=2, col='#d0a35a', scr=.0, patina=.3, met=.75); s.fix(lambda c: mixc(c, hexc('#4c3a50'), smooth(.3, .7, s.bk)))
        yy, xx = s.at.iy[s.t], s.at.ix[s.t]; s.met[yy, xx] *= 1 - smooth(.3, .7, s.bk)
    def m_hand(s):
        c = s.tone(hexc(s.PAL['skin']), .012, 9); hx, hy, hz = s.a('hx'), s.a('hy'), s.a('hz'); c = mixc(c, hexc('#f2a894'), smooth(.085, .125, hy) * .35); c = mixc(c, hexc('#d98f7c'), smooth(-25, -110, s.cv) * .75); c = mixc(c, INK, smooth(-150, -300, s.cv) * .5)
        c = mixc(c, hexc('#e0a48c'), smooth(.65, .25, s.AO) * .75); c = mixc(c, hexc('#f4b7a2'), smooth(.2, .9, -(s.N @ B.O2)) * .25); s.end(c, 0.0, hat=.10)
    def m_nail(s): c = s.tone(hexc('#f6b3a4'), .02, 40); s.end(mixc(c, hexc('#fff0ea'), smooth(.45, .8, n3(s.P, 160, 96)) * .4), 0.0, occ=np.ones(len(s.P), F4), hat=0.0)
    # ── 가죽과 놋쇠 ──
    def m_brassfine(s): s.metal((), col='#c99c52', scr=.4)
    def m_brassbtn(s): s.metal((), col='#cfa355', scr=.0, patina=.4)
    def m_leather(s): s.hide('FLRB' if s.p.name == 'bstrap' else (), .0055, col='#855540')
    def m_belt(s): s.hide('FB', .0045, k=.95, col='#80513b')
    def m_boot(s): s.hide(('F', 'BL'), 0, k=.90, col='#7f5038', close=5, cut=5, lo=.45, hi=.85)
    def m_cuff(s): s.hide((), .0070, col='#946a4e')
    def m_sole(s): s.hide((), 0, col='#4a392f', scr=.8)

# ───────────────────────── 표정 ─────────────────────────
FACE_BOX = (-.060, 1.2135, .060, 1.2935)
def faces():
    from face import Faces
    X, Y = [k * 1.6 for k in (261, 653, 1046, 1439)], (416.0, 1129.6); R = [(125, 72), (122, 92), (112, 124), (100, 143), (84, 162), (56, 186), (20, 206)]; top = [(0, 72)]
    return Faces(RD + 'lyra_expr.png', [(x, y) for y in Y for x in X], 1916, 1916, (.0458, 1.3245), top + R + [(-x, y) for x, y in R[::-1]], FACE_BOX, cell=(512, 340))
