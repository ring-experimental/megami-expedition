"""리라의 뼈대와 무게"""
from kit import *
from rig import *
import lyra_body as B, lyra_head as H

HIP, SPINE, HEAD, LEGX, LEG = .700, .860, 1.175, .069, .315
KNEE, ANKLE = A((LEGX, HIP - LEG, 0.0)), A((LEGX, HIP - 2 * LEG, 0.0))
CLAV = A((.040, 1.120, -.030))
# 치마 기둥의 각 (정면 0, 옆 π/2). 왼쪽 셋째 기둥에 가방이 얹힌다
COLS = (0.0, .60, 1.13, 1.78, 2.45, math.pi); SKY = (.855, .720, .590, .455)
CCOL = (.62, 1.45, 2.30, math.pi); CV = (.46, .73, 1.0)                     # 케이프 기둥의 각과 마디의 자리 (목 0 → 자락 1)
HCOL = (0.0, .50, .98, 1.42); HY = (1.250, 1.140, 1.035, .930, .815)        # 뒷머리 기둥의 방위와 마디 높이
OUTER = [(.1330, 1.2950, -.0640), (.1560, 1.1900, -.0960), (.1920, 1.0700, -.1200), (.2060, .9750, -.1080), (.1960, .8950, -.1000)]
LOCK = [(.1010, 1.2850, .0490), (.0945, 1.2150, .0550), (.0920, 1.1500, .0750), (.0960, 1.0930, .0940), (.0830, 1.0280, .0990)]
BACKL = [(.1080, 1.2850, -.0480), (.1000, 1.2050, -.0540), (.1070, 1.1150, -.0680)]
MCH = [(-.1010, 1.3180, .1240), (-.1050, 1.2600, .1040), (-.1100, 1.2000, .0900), (-.1180, 1.1380, .0880)]
HATP = [(.0400, 1.6100, -.0980), (.0980, 1.6020, -.1760), (.1560, 1.5450, -.2310), (.2265, 1.4350, -.3035)]
BOWP = [(0, 1.1405, .0830), (0, 1.0480, .1000)]
_s = lambda s: A((s, 1, 1))

def hairp(ph): return [H.fall(A(ph), A(y), -.045 if y > 1.2 else -.040)[None][0] for y in HY]
def rig():
    r = Rig()
    r.add('hips', None, (0, HIP, 0)); r.add('spine', 'hips', (0, SPINE, 0)); r.add('head', 'spine', (0, HEAD, 0))
    for s, k in ((-1, 'R'), (1, 'L')):
        S = _s(s); Ra, Rf, Rm = rot('z', s * B.A1), rot('z', s * B.A2), rot('z', s * (B.A1 + B.A2) / 2)
        r.add('eye' + k, 'head', A(H.BALL[:3]) * S); r.add('sh' + k, 'spine', CLAV * S)
        r.add('arm' + k, 'spine', B.SH * S, Ra); r.add('fore' + k, 'arm' + k, B.EL * S, Rf); r.add('elb' + k, 'arm' + k, B.EL * S, Rm); r.add('hand' + k, 'fore' + k, B.WRP * S, Rf)
        for f, (P, _) in B.finger_joints().items():
            par = 'hand' + k
            for i in range(2 if f == 'thumb' else 3): par = r.add('%s%d%s' % (f, i, k), par, B.hand_to_world(P[i]) * S, Rf)
        r.add('leg' + k, 'hips', (s * LEGX, HIP, 0)); r.add('shin' + k, 'leg' + k, KNEE * S); r.add('knee' + k, 'leg' + k, KNEE * S); r.add('foot' + k, 'shin' + k, ANKLE * S, rot('y', s * B.FOOT_YAW))
        # 소맷부리: 팔을 들면 아래로 처진다
        r.chain('bell', 'fore' + k, [B.arm(.262) * S, B.arm(.262 + .125) * S], k, kind='tail', stiff=.30, drag=.35, grav=0, r=0, hang=0.8, lim=0.5)
        # 케이프: 어깨에 얹힌 부분은 팔을 따라 반쯤 들리고, 자락은 흔들린다
        r.add('cape' + k, 'spine', B.SH * S)
        for i, th in enumerate(CCOL[:3]): r.chain('cp%d_' % i, 'cape' + k if i < 2 else 'spine', [B.cape_at(A(th), A(v)) * S for v in CV], k, kind='skirt', stiff=.42, drag=.45, grav=0, r=.012, hit=['arm' + k, 'spine'] if i < 2 else ['spine'], hang=0.4, lim=0.5)
        for i, th in enumerate(COLS[1:-1], 1): r.chain('sk%d_' % i, 'hips', [B.SKI(A([th]), A([y]))[0] * S for y in SKY], k, kind='skirt', stiff=.34, drag=.42, grav=0, r=.022, hit=['legL', 'legR', 'shinL', 'shinR'], ang=float(s * th), hang=0.35, lim=0.9)
        r.chain('ho', 'head', A(OUTER) * S, k, kind='hair', stiff=.075, drag=.26, grav=0, wind=.7, r=.016, hit=['spine', 'arm' + k], hang=0.75, lim=1.2)
        r.chain('hf', 'head', A(LOCK) * S, k, kind='hair', stiff=.11, drag=.32, grav=0, wind=.45, r=.012, hit=['spine', 'arm' + k], hang=0.75, lim=1.2)
        r.chain('hb', 'head', A(BACKL) * S, k, kind='hair', stiff=.13, drag=.34, grav=0, wind=.3, r=.012, hit=['spine'], hang=0.6, lim=1)
        for i, ph in enumerate(HCOL[1:], 1): r.chain('hr%d_' % i, 'head', [p * S for p in hairp(ph)], k, kind='hair', stiff=.070, drag=.25, grav=0, wind=.8, r=.024, hit=['spine', 'hips'], hang=0.75, lim=1.2)
    r.chain('cp3_', 'spine', [B.cape_at(A(math.pi), A(v)) for v in CV], kind='skirt', stiff=.42, drag=.45, grav=0, r=.008, hit=['spine'], hang=0.5, lim=0.6)
    for i, th in ((0, 0.0), (5, math.pi)): r.chain('sk%d_' % i, 'hips', [B.SKI(A([th]), A([y]))[0] for y in SKY], kind='skirt', stiff=.34, drag=.42, grav=0, r=.022, hit=['legL', 'legR', 'shinL', 'shinR'], ang=float(th), hang=0.35, lim=0.9)
    r.chain('hr0_', 'head', hairp(0.0), kind='hair', stiff=.070, drag=.25, grav=0, wind=.8, r=.024, hit=['spine', 'hips'], hang=0.75, lim=1.2)
    r.chain('mch', 'head', MCH, kind='tail', stiff=.07, drag=.12, grav=0, r=.006, hit=['spine'], hang=0.95, lim=1.6)
    r.chain('hat', 'head', HATP, kind='tail', stiff=.20, drag=.22, grav=0, r=0, hang=0.15, lim=0.3)
    r.chain('bow', 'spine', BOWP, kind='tail', stiff=.22, drag=.25, grav=0, r=.006, hit=['spine'], hang=0.6, lim=0.7)
    return r

def around(az, cols, names, w):
    """둘레를 따라 이웃한 두 기둥에 나눈다. az: 방위의 절댓값, cols: 기둥의 방위 (오름차순), names(i): 뼈 이름들, w: 세로로 나눈 무게 목록"""
    out = {}
    for i, c in enumerate(cols):
        lo = 1.0 if i == 0 else smooth(cols[i - 1], c, az); hi = 1.0 if i == len(cols) - 1 else 1 - smooth(c, cols[i + 1], az)
        for n, x in zip(names(i), w): out[n] = out.get(n, 0) + lo * hi * x
    return out
def add(a, b, k=1.0):
    for n, x in b.items(): a[n] = a.get(n, 0) + x * k
    return a
def torso(p):
    """몸통: 허리에서 골반으로, 겨드랑이에서 어깨로 섞인다"""
    s = smooth(.845, .965, p[:, 1]); w = {'hips': 1 - s}; rest = s
    for k, x in (('R', -1), ('L', 1)):
        d = np.linalg.norm((p - B.SH * _s(x)) * A((1, .85, .8)), axis=1); c = smooth(.095, .030, d) * smooth(1.00, 1.09, p[:, 1]) * .8; w['sh' + k] = c * s; rest = rest - w['sh' + k]
    w['spine'] = rest; return w
_caz = None
def skirt(p):
    """치마: 열 기둥 사이를 나눈다. 허리 위는 몸통을 따른다"""
    global _caz
    if _caz is None: q = A([B.SKI(A([t]), A([.65]))[0] for t in COLS]); _caz = np.arctan2(q[:, 0], q[:, 2]); _caz[0], _caz[-1] = 0, math.pi
    y = p[:, 1]; az = np.abs(np.arctan2(p[:, 0], p[:, 2])); up = smooth(.800, .868, y); a = (1 - up) * smooth(SKY[1] - .055, SKY[1] + .055, y); c = (1 - up) * smooth(SKY[2] + .055, SKY[2] - .055, y); b = (1 - up) - a - c
    w = {k: v * up for k, v in torso(p).items()}
    for sd, k in ((p[:, 0] >= 0, 'L'), (p[:, 0] < 0, 'R')): add(w, around(az, _caz, lambda i, k=k: ['sk%d_%d%s' % (i, j, '' if i in (0, 5) else k) for j in range(3)], [a * sd, b * sd, c * sd]))
    return w
def legs(p):
    y = p[:, 1]; g = smooth(.755, .620, y); sd = smooth(-.018, .018, p[:, 0]); sh = smooth(KNEE[1] + .036, KNEE[1] - .036, y); kn = .75 * np.exp(-((y - KNEE[1]) / .034) ** 2); w = {'hips': 1 - g}
    for k, q in (('L', sd), ('R', 1 - sd)): w['leg' + k] = g * q * (1 - sh) * (1 - kn); w['shin' + k] = g * q * sh * (1 - kn); w['knee' + k] = g * q * kn
    return w
def bootw(p):
    z = (p - ANKLE) @ A((math.sin(B.FOOT_YAW), 0, math.cos(B.FOOT_YAW))); f = smooth(.140, .084, p[:, 1] - .32 * np.maximum(z, 0)); return dict(footL=f, shinL=1 - f)
def cape(p):
    """케이프와 그 금테: 만들 때의 격자에서 가장 가까운 칸의 자리(목에서 내려온 비율, 방위)를 쓴다"""
    G = B.CAPE; nv, nu = G.shape[:2]; F = G.reshape(-1, 3); k = np.concatenate([np.argmin(((q[:, None] - F[None]) ** 2).sum(2), 1) for q in np.array_split(p, len(p) // 1500 + 1)]); v = (k // nu) / (nv - 1); az = np.abs(np.arctan2(p[:, 0], p[:, 2] + .026))
    L = p[:, 0] >= 0; ar = smooth(.10, .42, v) * np.exp(-((az - 1.42) / .62) ** 2) * .92
    up = 1 - smooth(CV[0] - .10, CV[0] + .12, v); c = smooth(CV[1] - .11, CV[1] + .11, v); b = 1 - up - c; w = {'spine': up * (1 - ar), 'capeL': up * ar * L, 'capeR': up * ar * ~L}
    for sd, s in ((L, 'L'), (~L, 'R')): add(w, around(az, CCOL, lambda i, s=s: ['cp%d_%d%s' % (i, j, '' if i == 3 else s) for j in range(2)], [b * sd, c * sd]))
    return w
def hairw(m):
    """머리카락: 뒷머리는 기둥 사이를 나누고, 앞뒤 옆머리는 저마다의 사슬을 따른다"""
    p, ch, ph = m.v, m.attr['ch'], m.attr['ph']; out = {'head': (ch == -1) * 1.0}; az = np.abs(np.where(ch == 0, H_az(p), 0))
    w = along_chain(np.c_[0 * p[:, 0], p[:, 1], 0 * p[:, 0]], [(0, y, 0) for y in HY], ['0', '1', '2', '3'], root='head', blend=.55); k = ch == 0; add(out, {'head': w['head'] * k})
    for sd, s in ((p[:, 0] >= 0, 'L'), (p[:, 0] < 0, 'R')): add(out, around(az, HCOL, lambda i, s=s: ['hr%d_%d%s' % (i, j, '' if i == 0 else s) for j in range(4)], [w[str(j)] * k * sd for j in range(4)]))
    for a, pre, P in ((1, 'ho', OUTER), (3, 'hf', LOCK), (5, 'hb', BACKL)):
        for c, s, S in ((a, 'L', 1), (a + 1, 'R', -1)): k = ch == c; add(out, along_chain(p, A(P) * _s(S), ['%s%d%s' % (pre, j, s) for j in range(len(P) - 1)], root='head', blend=.55), k * 1.0)
    m.w = out
def H_az(p):
    """뒷머리의 방위: 뒤 가운데 0"""
    k = curve1(H.OUTL, clamp(p[:, 1], .78, 1.46)); return np.arctan2(p[:, 0] / k[:, 0], -(p[:, 2] - k[:, 2]) / np.maximum(k[:, 2] - k[:, 1], .02))
def fingers(m):
    """맨손: 마디마다 나눈다"""
    q = np.stack([m.attr['hx'], m.attr['hy'], m.attr['hz']], 1); J = B.finger_joints(); D, WW = [], []; hand = smooth(-.018, .016, q[:, 1])
    for f, (P, r) in J.items():
        P = A(P); n = 2 if f == 'thumb' else 3; w = along_chain(q, P[:n + 1], ['%s%d' % (f, i) for i in range(n)], root='h', blend=.30)
        dd = np.min([np.linalg.norm(q - P[i] - clamp((q - P[i]) @ (P[i + 1] - P[i]) / ((P[i + 1] - P[i]) @ (P[i + 1] - P[i])))[:, None] * (P[i + 1] - P[i]), axis=1) for i in range(3)], 0) - r; D.append(dd); WW.append(w)
    D = np.stack(D, 1); s = np.exp(-(D - D.min(1, keepdims=True)) / .0018); s /= s.sum(1, keepdims=True); out = {'handL': np.zeros(len(q)), 'foreL': 1 - hand}
    for i, w in enumerate(WW):
        for k, x in w.items(): kk = 'handL' if k == 'h' else k + 'L'; out[kk] = out.get(kk, 0) + x * s[:, i] * hand
    m.w = out
def nails(m):
    fingers(m); c = components(m); n = c.max() + 1; k = np.bincount(c, minlength=n); m.w = {b: (np.bincount(c, x, n) / k)[c] for b, x in m.w.items()}
def sleeve(d):
    e = .75 * np.exp(-((d - B.UP) / .028) ** 2); f = smooth(B.UP - .032, B.UP + .032, d); b = smooth(.285, .362, d) * .85; return dict(armL=(1 - f) * (1 - e), foreL=f * (1 - e) * (1 - b), elbL=e * (1 - b), bell0L=b)

def weights(P):
    """조각 이름마다 무게를 정한다"""
    M = {p.name: p.mesh for p in P}; one = lambda n, b: setw(M[n], **{b: 1.0})
    for n in ('hbase', 'lids', 'lash', 'lashlow', 'brow', 'brim', 'band', 'hrivet', 'cog', 'mono', 'glint'): one(n, 'head')
    one('ball', 'eyeL'); x = M['spark'].v[:, 0]; setw(M['spark'], eyeL=(x > 0) * 1.0, eyeR=(x < 0) * 1.0)
    for n in ('head', 'lids', 'ball', 'spark', 'brow'): face_normals(M[n], n in ('ball', 'spark'))
    m = M['head']; k = smooth(1.150, 1.215, m.v[:, 1] - .35 * np.minimum(m.v[:, 2], .0)); setw(m, head=k, spine=1 - k)
    hairw(M['hair']); m = M['cone']; m.w = along_chain(np.stack([m.attr['c' + c] for c in 'xyz'], 1), HATP, ['hat0', 'hat1', 'hat2'], root='head', blend=.42)
    m = M['mchain']; y = m.v[:, 1]; m.w = along_chain(np.c_[0 * y, y, 0 * y], [(0, q[1], 0) for q in MCH], ['mch0', 'mch1', 'mch2'], root='head', blend=.5)
    m = M['bow']; bt = m.attr.get('bt', np.zeros(len(m.v))); tl = smooth(1.128, 1.075, m.v[:, 1]) * (bt < .001); setw(m, spine=1 - np.maximum(tl, bt * .35), bow0=np.maximum(tl, bt * .35))
    for n in ('bodice', 'panel', 'ptrim', 'collar', 'ctrim', 'ribbon', 'keeper'): M[n].w = torso(M[n].v)
    for n in ('frog', 'pbtn', 'buckle'): rigid(M[n], torso)
    for n in ('cape', 'ctrim2'): M[n].w = cape(M[n].v)
    rigid(M['leaf'], cape); M['skirt'].w = skirt(M['skirt'].v); M['frill'].w = skirt(M['frill'].v)
    m = M['belt']; T = torso(m.v); k = smooth(.838, .815, m.v[:, 1]) * (m.v[:, 0] > .09) * (m.v[:, 2] > -.02); m.w = {**{b: x * (1 - k) for b, x in T.items()}, 'sk2_0L': k}
    for n in ('bag', 'bagflap', 'bagbtn'): one(n, 'sk2_0L')
    M['stocking'].w = legs(M['stocking'].v); m = M['boot']; m.w = bootw(m.v); one('sole', 'footL'); one('cuff', 'shinL'); m = M['bstrap']; m.w = bootw(m.v); rigid(M['bbuckle'], bootw)
    m = M['sleeve']; m.w = sleeve(m.attr['ad']); m = M['bell']; m.w = sleeve(m.attr['ad']); fingers(M['hand']); nails(M['nail'])
    for p in P: assert p.mesh.w, p.name

def face_normals(m, ball=False):
    """얼굴 법선을 매끈한 덩어리에 가깝게 눕힌다. 툰 음영의 경계가 코와 볼에서 지저분하게 갈라지지 않는다"""
    v = m.v; n = m.n if m.n is not None else m.normals(); e = norm((v - A((0, 1.3150, -.030))) / A((.112, .150, .150)) ** 2 * .0144); e = norm(e * .45 + H.soft_n(v) * .55)
    k = smooth(-.010, .045, v[:, 2]) * smooth(.099, .086, np.abs(v[:, 0])) * smooth(1.195, 1.222, v[:, 1]); nose = np.exp(-(v[:, 0] / .016) ** 2 - ((v[:, 1] - 1.289) / .021) ** 2) * (v[:, 2] > .115); k = k * (.90 - .45 * nose)
    if ball: k = np.full(len(v), .80)
    m.n = norm(n * (1 - k)[:, None] + e * k[:, None]); return m

# 흔들리는 것이 부딪치는 몸: 뼈, 그 안의 자리, 뼈, 그 안의 자리, 굵기
CAPS = dict(legL=['legL', [0, 0, 0], 'shinL', [0, 0, 0], .062], legR=['legR', [0, 0, 0], 'shinR', [0, 0, 0], .062], shinL=['shinL', [0, 0, 0], 'shinL', [0, -LEG, 0], .052], shinR=['shinR', [0, 0, 0], 'shinR', [0, -LEG, 0], .052],
            armL=['armL', [0, -.02, 0], 'foreL', [0, -.05, 0], .046], armR=['armR', [0, -.02, 0], 'foreR', [0, -.05, 0], .046], spine=['spine', [0, .07, -.004], 'spine', [0, .235, -.012], .086], hips=['hips', [0, .10, -.01], 'spine', [0, .05, -.006], .092])
INFO = dict(height=1.6, dims=dict(hip=HIP, spine=SPINE - HIP, neck=HEAD - SPINE, shX=float(B.SH[0]), shY=float(B.SH[1]) - SPINE, shZ=float(B.SH[2]), arm=B.UP, legX=LEGX, leg=LEG), foot=float(ANKLE[1]), face=[-.060, 1.2135, .060, 1.2935], faceY=1.305,
            caps=CAPS, helpers=dict(capeL=['armL', B.A1, .62], capeR=['armR', -B.A1, .62]))
def check(r):
    """쉬는 자세(팔을 내린 영점)에서 마디 끝이 충돌 캡슐 안에 들어가 있으면 알린다"""
    J = dict(hips=(0, HIP, 0), spine=(0, SPINE, 0))
    for s, k in ((-1, 'R'), (1, 'L')): J.update({'arm' + k: B.SH * _s(s), 'fore' + k: B.SH * _s(s) - A((0, B.UP, 0)), 'leg' + k: (s * LEGX, HIP, 0), 'shin' + k: (s * LEGX, HIP - LEG, 0)})
    for sp in r.springs:
        ns = sp['nodes']; pts = [r.pos(n) for n in ns[1:]] + [r.pos(ns[-1]) + r.R(ns[-1]) @ A((0, -sp['tip'], 0))]
        for i, p in enumerate(pts):
            for h in sp.get('hit', ()):
                a, pa, b, pb, R = CAPS[h]; a, b = A(J[a]) + A(pa), A(J[b]) + A(pb); t = clamp((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9)); d = np.linalg.norm(p - a - t * (b - a))
                if d < R + sp['r'] - 1e-4: print('쉬는 자세에서 닿음 %s 마디%d %s: %.3f < %.3f' % (ns[0], i, h, d, R + sp['r']))
