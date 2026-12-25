"""카이 한 벌: 조각을 모아 뼈대에 묶고 칠한다"""
import os
from kit import *
import kai_head as H, kai_body as B, kai_gear as Q
from atlas import Part
import paint
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref', '')

def parts():
    P = []
    def add(d, spec):
        for k, v in d.items():
            if k not in spec: raise KeyError(k)
            mat, o = spec[k]
            P.append(Part(k, join(v) if isinstance(v, list) else v, mat, **o))
    head = sdf_mesh(H.head_sdf, (-.13, 1.19, -.12), (.13, 1.575, .17), 0.0042, relax=3); Y = H.eyes(); head = Y.hole(head)
    P += [Part('lids', Y.lids(), 'skin', dens=5.0, mirror=True, lw=.8, face=True), Part('ball', Y.eyeball(), 'ball', dens=5.0, mirror=True, lw=0, face=True), Part('lash', Y.lashes(), 'lash', dens=.8, mirror=True, lw=.2, face=True),
          Part('lashlow', Y.lower(), 'lash', dens=.6, mirror=True, lw=0, face=True), Part('brow', Y.brow(), 'brow', dens=1.7, mirror=True, lw=.3, face=True), Part('spark', join([Y.spark(1), Y.spark(-1)]), 'spark', dens=.6, lw=0, face=True)]
    base, L = H.hair()
    P.append(Part('head', head, 'skin', dens=1.0, lw=.8))
    P.append(Part('hbase', base, 'hair', dens=.7, lw=.8)); P.append(Part('hair', join(L), 'hair', dens=.75, lw=.8))
    add(H.goggles(), {'lens': ('lens', dict(lw=.15, dens=1.2)), 'brass': ('brass', dict(lw=.6, group='gog')), 'pad': ('leather', dict(lw=.5, group='gog')), 'bridge': ('leather', dict(lw=.4)), 'clip': ('brass', dict(lw=.35)), 'strap': ('leather', dict(lw=.5)), 'buckle': ('brass', dict(lw=.35))})
    add(B.coat(), {'coat': ('coat', dict()), 'lapel': ('coat', dict(lw=.6)), 'collar': ('coat', dict(lw=.6)), 'button': ('brassbtn', dict(lw=.4))})
    add(B.shirt(), {'shirt': ('shirt', dict(lw=.7)), 'sbutton': ('sbutton', dict(lw=.25)), 'chest': ('skin2', dict(lw=.3, dens=.6))})
    add(B.heart(), {'heartbody': ('brassfine', dict(lw=.4)), 'dial': ('dial', dict(dens=1.6, lw=.2)), 'chain': ('brassfine', dict(lw=.35))})
    add(B.belt(), {'belt': ('belt', dict(lw=.6)), 'buckle': ('brassfine', dict(lw=.45)), 'pouch': ('leather', dict(lw=.7)), 'pouchflap': ('leather', dict(lw=.55)), 'pouchbtn': ('brassbtn', dict(lw=.35))})
    add(B.harness(), {'strap': ('strapl', dict(lw=.55)), 'sbuckle': ('brassfine', dict(lw=.35))})
    add(B.trousers(), {'trouser': ('trouser', dict())})
    add(B.boot(), {'boot': ('boot', dict(mirror=True)), 'sole': ('sole', dict(mirror=True, dens=.7, lw=.8)), 'cuff': ('bootcuff', dict(mirror=True, lw=.8)), 'bstrap': ('leather', dict(mirror=True, lw=.5)), 'bbuckle': ('brassfine', dict(mirror=True, lw=.35))})
    add(B.sleeve(), {'sleeve': ('sleeve', dict(mirror=True))})
    add(B.glove(), {'glove': ('glove', dict(mirror=True, lw=.75)), 'gpatch': ('glove', dict(mirror=True, lw=.4)), 'gstud': ('brassbtn', dict(mirror=True, lw=.2)), 'gcuff': ('glove', dict(mirror=True, lw=.8)), 'cstud': ('brassbtn', dict(mirror=True, lw=.35))})
    add(B.pauldron(), {'plate': ('plate', dict(lw=.8)), 'privet': ('brassbtn', dict(lw=.3)), 'pstrap': ('leather', dict(lw=.5))})
    sc = B.scarf()
    import kai_rig
    for m in sc['tail']: m.xf(kai_rig.TAIL_R, kai_rig.TAIL_AT)
    add(sc, {'scarf': ('scarf', dict(lw=.8)), 'tail': ('scarf', dict(lw=.9))})
    add(Q.pack(), {'pbrass': ('pbrass', dict(lw=.7)), 'pdark': ('dark', dict(lw=.3)), 'pdial': ('gauge', dict(dens=1.4, lw=.2)), 'psteel': ('steel', dict(lw=.6)), 'pleather': ('leather', dict(lw=.5)), 'privet2': ('brassbtn', dict(lw=.25))})
    return P

def sheets():
    f = RD + 'kai_front.png'; d = RD + 'kai_side.png'; b = RD + 'kai_back.png'; t = RD + 'kai_turn.png'
    return {'F': Sheet(f, 753.5, 2644, 1567.3, 0), 'L': Sheet(d, 799, 2637, 1591, 90), 'R': Sheet(d, 799, 2637, 1591, -90, flip=True), 'B': Sheet(b, 765, 2581, 1508.7, 180),
            'TB': Sheet(t, 1668, 1453, 829.63, 180, box_=(1384, 1952))}

class Kai(Painter):
    PAL = {**Painter.PAL, 'navy': '#4b648f'}          # 노란 햇빛 아래에서 도면의 남색으로 보이도록 푸르게 잡는다
    def run(s, only=None):
        for i, p in enumerate(s.at.parts):
            if only and p.name not in only: continue
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def m_skin(s):
        b = hexc(s.PAL['skin']); c = s.tone(b, .012, 9)
        P = s.P; x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        # 눈꺼풀 조각이 덮는 둘레는 틈 그늘을 받지 않는다
        s.AO = lerp(s.AO, 1.0, smooth(1.6, 1.35, np.hypot((x - .0488) / .0325, (y - 1.3942) / .0268)) * smooth(.04, .05, z))
        sh = hexc('#e2a27c')
        # 볼과 코끝, 귀에 도는 붉은 기
        bl = np.exp(-((x - .058) / .020) ** 2 - ((y - 1.352) / .012) ** 2) * (z > .03); c = mixc(c, hexc('#f3a586'), bl * .34)
        ear = smooth(.094, .100, x) * smooth(1.335, 1.345, y) * smooth(1.42, 1.41, y) * smooth(.045, .03, np.abs(z)); c = mixc(c, hexc('#f0ab88'), ear * .35)
        c = mixc(c, hexc('#b9735a'), ear * smooth(-30, -120, s.cv) * .9); c = mixc(c, INK, ear * smooth(-120, -230, s.cv) * .75)
        # 귀는 측면 도면의 선을 옮긴다
        q, w = project(P, s.N, [s.sheets['L'], s.sheets['R']], 'skin', .15, .5, 9, 1, .02); g = smooth(.088, .096, x) * smooth(1.332, 1.340, y) * smooth(1.424, 1.416, y) * smooth(.050, .036, np.abs(z + .004)) * smooth(-.034, -.026, z)
        c = mixc(c, flat(q, b, .6), w * g)
        # 쌍꺼풀 선과 눈썹 아래 안쪽의 그늘 (도면에서 읽은 자리)
        fr = smooth(.045, .055, z); q2 = np.stack([x, y], 1)
        poly = A([(.0197, 1.4027), (.0204, 1.4073), (.0240, 1.4113), (.0303, 1.4140), (.0400, 1.4158), (.0374, 1.4138), (.0312, 1.4108), (.0283, 1.4070), (.0262, 1.4035), (.0218, 1.4015)])
        near = (x < .075) & (np.abs(y - 1.405) < .02) & (z > .04); k = np.zeros(len(x), F4)
        if near.any(): d = seg_dist(q2[near], poly); k[near] = smooth(-.0005, .0005, np.where(inside(q2[near], poly), d, -d))
        c = mixc(c, hexc('#dda68c'), k * fr * .85)
        cr = spline(np.c_[A([(.0275, 1.4056), (.0303, 1.4087), (.0346, 1.4107), (.0403, 1.4119), (.0455, 1.4124), (.0510, 1.4124)]), np.zeros(6)], 40)[:, :2]; k = np.zeros(len(x), F4)
        if near.any(): d = seg_dist(q2[near], cr, closed=False); k[near] = smooth(.00055, .00020, d - .00018 * np.sin(clamp((q2[near, 0] - .0275) / .0235) * np.pi))
        c = mixc(c, hexc('#4a2a1f'), k * fr * .9)
        if s.p.name == 'lids':
            # 눈꺼풀의 두께 면: 위는 속눈썹 그늘, 아래는 붉은 살
            r, up = s.a('ring'), s.a('upper'); c = mixc(c, hexc('#d9957c'), smooth(.10, .0, r) * (1 - up) * .55)
            c = mixc(c, mixc(np.repeat(hexc('#c98a74')[None], len(x), 0), hexc('#1d120e'), smooth(.3, .7, up)), smooth(-.2, -.7, r))
            return s.end(c, 0.0, occ=np.where(r < -.5, .55, 1.0).astype(F4), hat=0.0)
        # 턱 밑 그늘과 먹 빗금
        n = smooth(1.292, 1.262, y) * smooth(.10, .07, z + (y - 1.27) * .3)
        c = mixc(c, sh, np.maximum(n * .75, smooth(.62, .25, s.AO) * .6))
        h = np.abs(((P[:, 0] * .9 + y * 1.1 + n3(P, 40, 71) * .004) * 150) % 1 - .5) * 2
        c = mixc(c, INK, smooth(1.272, 1.256, y) * (z > -.03) * smooth(.55, .30, h) * .75)
        occ = lerp(1.0, smooth(.05, .45, s.AO), (.8 * smooth(1.30, 1.26, y) + .3) * (1 - smooth(.03, .06, z) * smooth(1.29, 1.31, y)))
        s.end(c, 0.0, occ=occ, hat=.12)
    def m_skin2(s):
        c = s.tone(hexc('#e9b48c'), .02, 9); c = mixc(c, hexc('#a86a4e'), smooth(.7, .2, s.AO) * .7); s.end(c, 0.0, hat=.3)
    def m_ball(s):
        """안구: 윗눈꺼풀 그늘이 지는 흰자와, 아래가 밝은 갈색 홍채"""
        x, y = np.abs(s.P[:, 0]), s.P[:, 1]; u, v, r = s.a('iu'), s.a('iv'), s.a('rho'); U = A(H.LIDS['normal'][0]); top = np.interp(x, U[:, 0], U[:, 1]) - y
        c = np.repeat(hexc('#f5f2ee')[None], len(x), 0); e = np.hypot((x - .0488) / .0235, (y - 1.3922) / .0165)
        c = c * (1 - .16 * smooth(.55, 1.05, e))[:, None]; c = mixc(c, hexc('#eac9bd'), smooth(.0325, .0275, x) * .55)
        sh = smooth(.0052, .0046, top + (n2(x * 260, x * 0, 31) - .5) * .0008); c = mixc(c, hexc('#b9b8c4'), sh * .85)
        # 홍채: 위는 짙고 아래로 갈수록 밝다. 결은 가운데에서 뻗는다
        an = np.arctan2(u, -v); b = mixc(np.repeat(hexc('#4b2c20')[None], len(x), 0), hexc('#7d4c35'), smooth(.25, -.25, v)); st = n2(an * 9, r * 2.2, 32)
        b = b * (1 + (st - .5) * .34 * smooth(.3, .6, r))[:, None]
        lo = smooth(.05, -.05, v + .10 + .34 * np.abs(u) - .10 * np.cos(an * 3)) * smooth(.36, .44, r); b = mixc(b, hexc('#b27750'), lo * .85)
        b = mixc(b, hexc('#d79a68'), smooth(.12, -.02, np.abs(r - .66) - .05) * smooth(-.30, -.60, v) * .5)
        b = mixc(b, hexc('#2a1711'), smooth(.0078, .0070, top) * .72)
        b = mixc(b, hexc('#120a07'), np.maximum(smooth(.80, .86, r + (st - .5) * .04), smooth(1.05, .95, np.hypot(u / .33, v / .43))))
        s.end(mixc(c, b, smooth(1.005, .985, r)), 0.0, occ=np.ones(len(x), F4), hat=0.0, glow=smooth(1.0, .9, r) * lo * .10)
    def m_lash(s): s.end(s.tone(hexc('#17100c'), .05, 60), 0.0, occ=np.ones(len(s.P), F4), hat=0.0)
    def m_spark(s): s.end(np.ones((len(s.P), 3), F4), 0.0, occ=np.ones(len(s.P), F4), hat=0.0, glow=.30)
    def m_brow(s):
        v, u = s.a('bv'), s.a('bu'); c = s.tone(hexc('#50372c'), .05, 40); c = c * (1 + .10 * smooth(.35, .75, v))[:, None]
        g = np.maximum(smooth(.20, .11, v), smooth(.82, .90, v)); g = np.maximum(g, smooth(.035, .015, u)); g = np.maximum(g, smooth(.90, .96, u)); s.end(mixc(c, INK, g * .95), 0.0, occ=np.ones(len(v), F4), hat=0.0)
    def m_hair(s): s.hairp()
    def m_brass(s): s.metal('FLR', k=.75)
    def m_brassfine(s): s.metal((), col='#c99c52', scr=.4)
    def m_brassbtn(s): s.metal((), col='#cfa355', scr=.0, patina=.4)
    def m_plate(s): s.metal('FRB', k=.85)
    def m_pbrass(s): s.metal(('TB',), k=.55, scr=1.0, col='#bd8f47')
    def m_steel(s): s.metal((), base='steel', cls='steel', scr=.6)
    def m_dark(s): s.metal((), col='#4a3b30', scr=.2, met=.6)
    def m_leather(s): s.hide('FLRB', .0055)
    def m_strapl(s): s.hide(('F',), .0042, k=.7)
    def m_belt(s):
        s.hide('FB', .0050, k=.95)
    def m_sbutton(s): c = s.tone(hexc('#b9a888'), .06, 60); c = s.grime(c, .5, .6); s.end(c, 0.0)
    def m_coat(s): s.cloth('navy', 'FLRB', .0095, inner='#283a5a', close=6, cut=3)
    def m_shirt(s): s.cloth('cream', 'FL', .0075, inner='#c9b797', close=5, cut=4, stitchk=.35)
    def m_trouser(s): s.cloth('trouser', 'FLRB', 0, close=5, cut=4)
    def m_sleeve(s):
        d = s.a('ad'); s.cloth('navy', 'FLB', 0, close=6, cut=4)
        y, x = s.at.iy[s.t], s.at.ix[s.t]; c = s.rgb[y, x]
        # 소매 뒤 솔기
        q = s.P - (B.SH + B.AD * d[:, None]); u = q @ B.AO; w = q[:, 2] + .012
        an = np.arctan2(w, u); g = line((an + 2.35) * .05, .0011) * smooth(.02, .05, d) * smooth(.30, .27, d)
        s.rgb[y, x] = mixc(c, INK, g * .55)
    def m_glove(s): s.hide('FLB', .0060, k=.95, close=5, cut=4)
    def m_boot(s): s.hide('FLB', 0, k=.95, col='#784d38', close=5, cut=4)
    def m_bootcuff(s): s.hide('FLB', .0080, k=.95, col='#8a6144', close=5, cut=4)
    def m_sole(s): s.hide((), 0, col='#4a392f', scr=.8)
    def m_scarf(s):
        b = hexc(s.PAL['red']); c = s.tone(b, .06, 14)
        tl = s.p.name == 'tail'
        sa, sb = s.a('sa'), s.a('sb')
        g = n2((s.P[:, 0] + s.P[:, 2]) * 40, s.P[:, 1] * 200, 81); c = c * (1 + (g - .5) * .06)[:, None]
        c = c * (1 + .16 * smooth(15, 70, s.cv))[:, None]
        c = mixc(c, hexc('#7d241f'), smooth(-15, -75, s.cv) * .75); c = mixc(c, INK, smooth(-85, -190, s.cv) * .75)
        # 골을 따라 긋는 빗금
        h = np.abs(((s.P[:, 0] * .5 + s.P[:, 1] * 1.0 + s.P[:, 2] * .3 + n3(s.P, 50, 82) * .003) * 190) % 1 - .5) * 2
        k = smooth(.62, .34, s.AO) * smooth(.45, .60, n3(s.P, 22, 83))
        c = mixc(c, INK, k * smooth(.62, .30, h) * .65)
        # 도면에 그려진 주름과 먹선
        if not tl: c, w = s.art(c, 'red', b, ('F', 'L', 'R'), .30, .75, k=.92, close=9, cut=4)
        # 올 풀린 끝
        v = s.a('gv'); u = s.a('gu')
        if tl:
            L = v.max(); fz = smooth(L - .10, L - .01, v)
            g = line(((u * 260 + n2(u * 90, v * 8, 84) * 1.4) % 1) - .5, .20) * fz; c = mixc(c, hexc('#7d241f'), g * .6)
            for x0 in (.012, .098): c = mixc(c, INK, line(u - x0 - (n2(v * 9, u * 0, 85) - .5) * .003, .0009) * smooth(.25, .5, n2(v * 22, u * 0, 86)) * .5)
            q = np.abs(((u * .7 + v * .35) * 120 + n2(u * 60, v * 20, 87)) % 1 - .5) * 2; m = smooth(.62, .74, n2(u * 14, v * 5.5, 88)); c = mixc(c, INK, m * smooth(.45, .25, q) * .5)
        c = s.wear(c, .25, .0020); c = s.grime(c, .45, .7)
        s.end(c, 0.0, hat=.8)
    def m_lens(s):
        """고글 알: 푸르스름한 유리에 비스듬한 흰 빛줄기 둘"""
        u, v = s.a('lu'), s.a('lv'); r = np.hypot(u, v); q = u * .86 - v * .52 + (s.P[:, 0] > 0) * .06
        c = mixc(s.tone(hexc('#8fb0b4'), .02, 40), hexc('#6d8f96'), smooth(-.3, .9, u * .3 - v * .9))
        c = mixc(c, hexc('#557077'), smooth(.72, 1.0, r + v * .10) * .8)
        g = np.maximum(line(q + .02, .155, .03), line(q - .30, .050, .02)) * smooth(.93, .88, r); c = mixc(c, hexc('#e6f1f0'), g * .85)
        s.end(c, 0.0, occ=np.ones(len(r), F4), hat=0.0, glow=.22)
    def m_dial(s):
        """심장의 문자판"""
        Z = B.HEART_Z; b = basis(Z); q = s.P - B.HEART; u, v = q @ b[:, 0], q @ b[:, 1]
        r = np.hypot(u, v); an = np.arctan2(u, v)
        c = s.tone(hexc('#d9b566'), .06, 60); c = c * (1 - .25 * smooth(.018, .030, r))[:, None]
        ink = np.zeros(len(r), F4)
        for q0, w in ((.0270, .00035), (.0205, .0003), (.0105, .0003)): ink = np.maximum(ink, line(r - q0, w))
        t = np.abs(((an / TAU * 60) % 1) - .5) * 2; big = np.abs(((an / TAU * 12) % 1) - .5) * 2
        ink = np.maximum(ink, smooth(.80, .90, t) * (r > .0245) * (r < .0268)); ink = np.maximum(ink, smooth(.93, .965, big) * (r > .0215) * (r < .0268))
        c = mixc(c, hexc('#3a2412'), ink * .9)
        # 가운데 작은 창으로 새는 불빛
        g = smooth(.0100, .0060, r); c = mixc(c, hexc('#ffd98a'), g * .8)
        s.end(c, .35, occ=np.ones(len(r), F4), hat=0.0, glow=g * .75 + .12)
    def m_gauge(s): s.gaugep(Q.PC + A((0, 1.1020, -0.0700)), (-1, 0, 0), (0, 1, 0), .0325)

# ───────────────────────── 증기검 ─────────────────────────
def sword_parts():
    S = dict(swbrass=('brass', dict(lw=.55)), swlea=('grip', dict(lw=.6)), swblade=('blade', dict(lw=.75, dens=1.1)), swcop=('copper', dict(lw=.45)), swdark=('dark', dict(lw=.2, dens=.6)), swrivet=('rivet', dict(lw=.22, dens=.7)), swdial=('dial', dict(lw=.15, dens=1.5)))
    return [Part(k, m, S[k][0], **S[k][1]) for k, m in Q.sword().items()]
def sword_sheets():
    k = 2720 / 1800; u = k / Q.SW; f = RD + 'kai_sword.png'; bx = None
    o = dict(L=Sheet(f, k * (513 - .075 / Q.SW), k * 200, u, -90), R=Sheet(f, k * (513 - .075 / Q.SW), k * 200, u, 90, flip=True))
    for x in o.values(): x.a[int(k * 345):] = .85; x.h_, x.s_, x.v_ = hsv(x.a)
    return o
class Sword(Painter):
    def run(s):
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def far(s, c, r):
        """바깥면에만 그려진 압력계 자리는 안쪽 면에 옮기지 않는다"""
        d = np.hypot(s.P[:, 1] - c[1], s.P[:, 2] - c[2]); return np.where(s.N[:, 0] > 0, smooth(r, r * 1.25, d), 1.0)
    def m_brass(s):
        z = s.P[:, 2]; s.metal((), k=.0); y, x = s.at.iy[s.t], s.at.ix[s.t]; c = s.rgb[y, x]
        # 톱니 코등이는 설정화가 비스듬히 그려져 있어 옮기지 않는다
        g = np.maximum(smooth(.098, .104, z), smooth(-.108, -.112, z)) * s.far(Q.GAUGE, .030)
        c, w = s.art(c, 'brass', hexc(s.PAL['brass']), 'LR', .35, .8, .85, 5, 3, gate=g, eps=.010); s.rgb[y, x] = clamp(c)
    def m_rivet(s): s.metal((), col='#d2a557', scr=0, patina=.3)
    def m_dark(s):
        # 증기 구멍은 열이 오르면 속이 달아오른다 (발광 그림은 검의 uGlow를 곱한다)
        c = s.tone(hexc('#241a14'), .1, 50); hole = (s.P[:, 2] > float(Q.sz(590))) & (s.P[:, 1] > float(Q.sy(170)))
        s.end(c, .1, occ=np.full(len(s.P), .5, F4), hat=.2, glow=hole * 1.0)
    def m_dial(s): s.gaugep(Q.GAUGE, (0, 0, 1), (0, 1, 0), .0195)
    def m_grip(s):
        s.hide('LR', 0, col='#6e4433', cls='leather', scr=.8, k=.9, close=5, cut=2)
        # 가죽끈이 겹치는 자리
        y, x = s.at.iy[s.t], s.at.ix[s.t]; s.rgb[y, x] = mixc(s.rgb[y, x], INK, line(s.ed, .0011) * .8)
    def m_copper(s): s.metal('LR', base='copper', cls='copper', k=.75, close=5, cut=3, scr=.7)
    def m_blade(s):
        P = s.P; y, z = P[:, 1], P[:, 2]; b = hexc('#aeb2b6'); c = s.tone(b, .035, 14)
        # 날을 세운 면은 밝고, 숫돌 자국이 비스듬하다
        lowk = A([(556, 234), (780, 234), (796, 236), (812, 244), (826, 258), (834, 267), (850, 268), (1480, 268), (1520, 262), (1560, 249), (1600, 229), (1640, 201), (1675, 171), (1700, 148)], float)
        bevk = A([(556, 233.5), (780, 233.5), (834, 234), (1478, 234), (1520, 214), (1560, 190), (1600, 166), (1628, 149.5), (1700, 147.5)], float)
        bev = np.interp(z, Q.sz(bevk[:, 0]), Q.sy(bevk[:, 1])); low = np.interp(z, Q.sz(lowk[:, 0]), Q.sy(lowk[:, 1]))
        e = smooth(.0010, -.0006, y - bev) * (z > float(Q.sz(800))); c = mixc(c, hexc('#d6dadb'), e * .75)
        g = n2(z * 420 + y * 160, y * 10, 91); c = c * (1 + (g - .5) * .10 * e)[:, None]
        g = n2(z * 9, y * 900, 92); c = c * (1 + (g - .5) * .06 * (1 - e))[:, None]
        c, w = s.art(c, 'steel', b, 'LR', .35, .8, .85, 7, 2, eps=.010, gate=s.far(Q.GAUGE, .03))
        # 칼날의 능선과 홈의 먹선
        c = mixc(c, INK, line(y - bev, .0007) * (z > float(Q.sz(836))) * smooth(.25, .45, n2(z * 26, y * 0, 93)) * .7)
        f0, f1 = float(Q.sz(850)), float(Q.sz(1432)); fy, fr = float(Q.sy(193.5)), .0084
        d = np.hypot(z - clamp(z, f0 + fr, f1 - fr), y - fy); inn = smooth(fr, fr * .7, d) * (np.abs(P[:, 0]) > .002)
        c = mixc(c, c * A((.66, .68, .74), F4), inn * .85); c = mixc(c, INK, line(d - fr, .0006) * smooth(.3, .5, n2(z * 20, y * 90, 94)) * .75 * (np.abs(P[:, 0]) > .002))
        # 이가 살짝 나간 날 끝, 열에 그을린 뿌리
        c = c * (1 + .35 * smooth(.0030, .0008, y - low) * e)[:, None]
        t = smooth(float(Q.sz(840)), float(Q.sz(760)), z); c = mixc(c, c * A((.92, .80, .66), F4), t * .5)
        c = s.grime(c, .5, .7); c = mixc(c, INK, smooth(.22, .08, s.AO) * .6)
        hot = np.maximum(np.maximum(inn, smooth(.030, .0, y - low) * .62 * smooth(1.02, .80, z)), smooth(.018, .004, np.abs(d - fr)) * .35) * smooth(float(Q.sz(780)), float(Q.sz(850)), z)
        s.end(c, 1.0, occ=lerp(1.0, smooth(.08, .55, s.AO), .7), hat=.4, glow=clamp(hot))

# ───────────────────────── 표정 ─────────────────────────
# 눈과 눈썹은 입체라서 그림은 코끝 아래만 쓴다
FACE_BOX = (-.060, 1.284, .060, 1.364)
def faces():
    from face import Faces
    X, Y = (366.4, 1028.8, 1691.2, 2353.6), (384, 1107)
    R = [(100, 62), (100, 105), (92, 143), (68, 180), (30, 212)]
    top = [(0, 62)]
    mask = top + R + [(-x, y) for x, y in R[::-1]] + [(-x, y) for x, y in top[:0:-1]]
    return Faces(RD + 'kai_expr.png', [(x, y) for y in Y for x in X], 1766, 1872, (.047, 1.395), mask, FACE_BOX, cell=(512, 340))
