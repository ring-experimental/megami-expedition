"""태엽 기사의 할버드 (무기 뼈의 좌표 그대로: +Z 창끝, -Y 도끼날). 도면 ref/knight_axe.png를 양옆에서 옮긴다"""
import os
from kit import *
from machine import *
from atlas import Part
from paint import *

RD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art-src', 'ref').replace('\\', '/') + '/'
PI = math.pi
# 윤곽 (z, y)
BLADE = [(.800, -.030), (.805, -.070), (.804, -.095), (.795, -.120), (.780, -.138), (.760, -.151), (.735, -.159), (.710, -.161), (.685, -.156), (.659, -.145), (.640, -.158), (.612, -.171), (.580, -.179), (.538, -.184), (.570, -.210), (.610, -.236), (.650, -.258), (.680, -.271), (.692, -.262), (.697, -.278), (.740, -.293), (.800, -.306), (.850, -.312), (.872, -.312), (.883, -.302),
         (.895, -.313), (.950, -.308), (1.000, -.298), (1.028, -.289), (1.034, -.279), (1.053, -.284), (1.090, -.268), (1.130, -.247), (1.172, -.217), (1.140, -.212), (1.110, -.204), (1.085, -.192), (1.060, -.176), (1.047, -.165), (1.020, -.161), (.995, -.150), (.975, -.130), (.960, -.105), (.953, -.075), (.955, -.030)]
BEVEL = A([(.538, -.150), (.610, -.171), (.660, -.200), (.700, -.225), (.760, -.245), (.840, -.257), (.900, -.258), (.960, -.253), (1.020, -.240), (1.060, -.222), (1.092, -.201), (1.172, -.180)])
HOOK = [(.836, .030), (.840, .052), (.846, .070), (.845, .084), (.837, .094), (.822, .101), (.832, .118), (.842, .145), (.847, .180), (.843, .215), (.829, .250), (.860, .230), (.890, .200), (.915, .165), (.933, .130), (.945, .100), (.930, .097), (.921, .085), (.920, .066), (.926, .052), (.930, .030)]
RIDGE = A([(.829, .250), (.858, .215), (.874, .180), (.882, .150), (.884, .124), (.887, .040)])
WING = [(.819, -.036), (.822, -.052), (.838, -.062), (.850, -.078), (.856, -.096), (.853, -.112), (.838, -.124), (.855, -.136), (.872, -.160), (.886, -.194), (.898, -.160), (.912, -.135), (.930, -.121), (.916, -.107), (.910, -.088), (.915, -.064), (.928, -.053), (.940, -.049), (.941, -.036)]
SPEAR = A([(.990, .026), (1.012, .027), (1.026, .033), (1.041, .052), (1.120, .040), (1.200, .0265), (1.290, .0110), (1.348, .0004)])

def axis(prof, n=40): return turned(prof, (0, 0, 0), (0, 0, 1), n)
def axe(poly, half, step=.0095):
    """날붙이 한 장. half(z, y): 그 자리의 두께 절반"""
    P = outline(poly, step); out = []
    for k in (1, -1): m = panel(lambda a, b, k=k: np.stack([k * half(A(a, float), A(b, float)), A(b, float), A(a, float)], -1), P, th=.0002, h=.0085, r=.002, back=False); out.append(m if m.normals()[:, 0].mean() * k > 0 else m.flip())
    t = half(P[:, 0], P[:, 1]) + .0001; g = grid(np.stack([np.c_[k * t, P[:, 1], P[:, 0]] for k in (-1, -.35, .35, 1)]), closed_u=True); v, w = P, np.roll(P, -1, 0); area = (v[:, 0] * w[:, 1] - w[:, 0] * v[:, 1]).sum(); q = norm(np.roll(P, -1, 0) - np.roll(P, 1, 0)); out_ = np.stack([q[:, 1], -q[:, 0]], 1) * np.sign(area); n = g.normals()[:len(P)]
    if (n[:, 2] * out_[:, 0] + n[:, 1] * out_[:, 1]).sum() < 0: g.flip()
    return out + [g]
def parts():
    W, LT, B, RV, S, D = [], [], [], [], [], []
    W.append(axis([(0, -.700), (.0315, -.700), (.0322, -.40), (.0315, -.10), (.0320, .20), (.0315, .500), (0, .500)], 32))
    # 감은 가죽: 양 끝의 띠와 비스듬히 엇갈리는 끈
    for z0, z1 in ((-.243, -.203), (.163, .203)): LT.append(axis([(.0310, z0), (.0365, z0 + .002), (.0385, z0 + .008), (.0385, z1 - .008), (.0365, z1 - .002), (.0310, z1)], 36)); RV += [stud((k * .0383, 0, (z0 + z1) / 2), (k, 0, 0), .0058, .0044, 14) for k in (1, -1)]
    LT.append(axis([(.0322, -.215), (.0338, -.200), (.0338, .160), (.0322, .175)], 32))
    def lace(z0, turn, pitch, n, w, off):
        t = np.linspace(0, turn * TAU, n); r = .0348 + off; p = np.stack([np.cos(t) * r, np.sin(t) * r, z0 + t / TAU * pitch], 1); return strap(p, np.stack([np.cos(t), np.sin(t), 0 * t], 1), w, .0042, 0, cap=True)
    LT += [lace(-.198, 4.1, .086, 150, .0185, 0.0), lace(.158, 1.55, -.150, 70, .0135, .0036)]
    # 놋쇠: 물미, 고리, 자루목
    B.append(axis([(0, -.870), (.0010, -.8695), (.0355, -.786), (.0345, -.779), (.0255, -.774), (.0245, -.760), (.0400, -.759), (.0425, -.754), (.0410, -.744), (.0375, -.741), (.0370, -.699), (.0410, -.696), (.0435, -.686), (.0410, -.676), (.0330, -.673)]))
    for t in np.arange(4) / 4 * TAU: d = A((math.cos(t), math.sin(t), 0)); B.append(turned([(.0140, 0), (.0135, .002), (.0005, .0270), (0, .0272)], A((0, 0, -.718)) + d * .0360, d, 20))
    B.append(axis([(.0320, .472), (.0455, .474), (.0480, .480), (.0480, .499), (.0455, .505), (.0380, .507)])); B.append(axis([(.0400, .752), (.0485, .754), (.0520, .761), (.0520, .782), (.0485, .789), (.0455, .791), (.0455, .966), (.0440, .973), (.0385, .975), (.0385, .979), (.0400, .982), (.0400, .994), (.0380, .999), (.0255, 1.001)], 44))
    D.append(axis([(.0385, .500), (.0385, .756)], 36))
    for k in (1, -1): z = np.linspace(.503, .757, 9); q = np.stack([k * (.0395 + 0 * z), 0 * z, z], 1); B.append(strap(q, (k, 0, 0), .0185, .0050, e=6)); B[-1].v[:, 0] -= k * .0
    RV += [stud(A((math.cos(t), math.sin(t), 0)) * (.0440 if i % 2 == 0 else .0378) + A((0, 0, z)), (math.cos(t), math.sin(t), 0), .0105 if i % 2 else .0085, .0085 if i % 2 else .0062, 16) for z in (.555, .630, .705) for i, t in enumerate(np.arange(4) / 4 * TAU)]
    for k in (1, -1): RV += [stud((k * .0450, .002, z), (k, 0, 0), .0076, .0058, 16) for z in (.811, .947)]
    for k in (1, -1): f = A((k, 0, 0)); B += cog(A((k * .0415, 0, .881)), f, .0325, .0165, 8, .0085, hub=.0150, sw=.004, tooth=(.76, 1.0), taper=(.27, .19)); B.append(turned([(.0225, .0), (.0225, .0070), (.0200, .0090), (.0165, .0090), (.0150, .0070), (.0120, .0072), (.0085, .0130), (0, .0150)], (k * .0415, 0, .881), f, 28))
    # 창끝: 능선이 선 마름모. 밑동은 오목하게 벌어진다
    z = np.unique(np.r_[SPEAR[:, 0], np.linspace(1.0, 1.045, 8), np.linspace(1.05, 1.34, 10)]); r = np.interp(z, SPEAR[:, 0], SPEAR[:, 1]); t = np.interp(z, [.99, 1.03, 1.055, 1.20, 1.348], [.0230, .0170, .0190, .0120, .0003]); dm = A([(1, 0), (.42, .42), (0, 1), (-.42, .42), (-1, 0), (-.42, -.42), (0, -1), (.42, -.42)], float); g = grid(np.stack([np.c_[dm[:, 0] * a, dm[:, 1] * b, np.full(8, h)] for a, b, h in zip(t, r, z)]), closed_u=True); g = g if (g.normals() * (g.v * A((1, 1, 0)))).sum() > 0 else g.flip(); S.append(sharp(g, 18))
    # 도끼날: 날을 세운 면의 경계에서 꺾인다
    E = A(BLADE[13:34], float); up = lambda a, b: np.stack([a, b], -1).reshape(-1, 2)
    def half(a, b): b, s = np.broadcast_arrays(b, a); e = seg_dist(up(a, b), E).reshape(np.shape(a)); bev = b < np.interp(a, BEVEL[:, 0], BEVEL[:, 1]); d = seg_dist(up(a, b), BEVEL).reshape(np.shape(a)); return np.where(bev, lerp(.0012, .0125, clamp(e / np.maximum(e + d, 1e-5))), lerp(.0125, .0190, smooth(.0, .16, d)))
    S += axe(BLADE, half); H = A(HOOK, float); S += axe(HOOK, lambda a, b: lerp(.0016, .0150, clamp(seg_dist(up(a, b), H).reshape(np.shape(a)) / np.maximum(seg_dist(up(a, b), H) + seg_dist(up(a, b), RIDGE), 1e-5).reshape(np.shape(a)))))
    for k in (1, -1): m = panel(lambda a, b, k=k: np.stack([k * (half(A(a, float), A(b, float)) + .0005), A(b, float), A(a, float)], -1), outline(WING, .0065), th=.0068, h=.0075, r=.0034, back=False, flip=k > 0); B.append(m); RV += [stud((k * .0255, y, z), (k, 0, 0), .0072, .0056, 16) for z, y in ((.883, -.062), (.884, -.118))]
    P = [Part('pole', join(W), 'wood', dens=.62), Part('wrap', join(LT), 'leather', lw=.6, dens=.8), Part('xbrass', join(B), 'brass', lw=.8), Part('xrivet', join(RV), 'rivet', lw=.4, dens=.7), Part('barrel', join(D), 'iron', dens=.7), Part('steel', join(S), 'steel', dens=1.05)]
    return P

CLS.update(xsteel=lambda h, s, v: (s < .20) & (v > .26) & (v < .97), xwood=lambda h, s, v: ((h < 24) | (h > 340)) & (s > .22) & (v > .18) & (v < .80), xbrass=lambda h, s, v: (h > 24) & (h < 56) & (s > .28) & (v > .24))
def sheets():
    f, o = RD + 'knight_axe.png', dict(); o = dict(L=Sheet(f, 1077, 757.5, 1120, -90), R=Sheet(f, 1077, 757.5, 1120, 90, flip=True))
    for s in o.values(): s.a[:int(300)] = .85; s.h_, s.s_, s.v_ = hsv(s.a)
    return o
class Axe(Painter):
    FILL, BLOT = 1, .16
    PAL = {**Painter.PAL, 'xsteel': '#9a9b9d', 'xbrass': '#b8924c', 'xwood': '#6b3f38'}; KEEP = {**Painter.KEEP, 'xsteel': .9, 'xbrass': .85, 'xwood': .9}; PAL0 = {**Painter.PAL0, 'xsteel': hexc('#949494'), 'xbrass': hexc('#b38f4d'), 'xwood': hexc('#6f4540')}
    def run(s):
        for i, p in enumerate(s.at.parts):
            if s.begin(i): getattr(s, 'm_' + p.mat)()
    def m_steel(s): s.metal('LR', base='xsteel', cls='xsteel', k=.95, scr=.5, patina=.3, lo=.18, hi=.5, close=5, cut=2)
    def m_brass(s): s.metal('LR', base='xbrass', cls='xbrass', k=.92, scr=.5, patina=.6, close=4, cut=2)
    def m_iron(s): s.metal((), col='#606063', scr=.6, patina=.5)
    def m_rivet(s): s.metal((), col='#b8924c', scr=0, patina=.3)
    def m_wood(s):
        P = s.P; b = hexc(s.PAL['xwood']); c = s.tone(b, .08, 14); a = np.arctan2(P[:, 1], P[:, 0]); g = n2(a * 5.5, P[:, 2] * 5, 5); c = c * (1 + (g - .5) * .40)[:, None]; g = n2(a * 9 + 7, P[:, 2] * 7, 6); c = mixc(c, INK, smooth(.76, .82, g) * .6)
        c, w = s.art(c, 'xwood', b, 'LR', .30, .7, .9, 5, 2); c = s.wear(c, .4, .0028, (1.4, 1.3, 1.2)); s.end(s.grime(c, .5, .7), 0.0)
    def m_leather(s):
        s.hide((), 0, col='#6d4a3b', scr=.8); y, x = s.at.iy[s.t], s.at.ix[s.t]; s.rgb[y, x] = mixc(s.rgb[y, x], INK, line(s.ed, .0012) * .7)
