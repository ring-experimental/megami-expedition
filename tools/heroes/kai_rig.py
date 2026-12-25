"""카이의 뼈대와 무게"""
from kit import *
from rig import *
import kai_body as B, kai_gear as Q

HIP, SPINE, HEAD, LEGX, LEG = 0.745, 0.800, 1.235, 0.080, 0.330
SPLAY = math.asin((0.141 - LEGX) / (2 * LEG))        # 다리가 벌어진 각
KNEE = A((LEGX + math.sin(SPLAY) * LEG, HIP - math.cos(SPLAY) * LEG, 0.0))
ANKLE = A((LEGX + math.sin(SPLAY) * 2 * LEG, HIP - math.cos(SPLAY) * 2 * LEG, 0.0))
CLAV = A((0.045, 1.185, -0.020))
COLS = (0.62, 1.55, 2.55)                             # 자락 기둥의 각 (정면 0, 옆 π/2)
SCF = [(0.0750, 1.1750, 0.1080), (0.0860, 1.0980, 0.1330), (0.0935, 1.0280, 0.1412), (0.0965, 0.9520, 0.1440)]
TAIL_AT, TAIL_R = A((0.080, 1.235, -0.070)), rot('y', -0.42) @ rot('x', 0.55)     # 뒤로 늘어진 스카프 끝

def rig():
    r = Rig(); m = A((-1, 1, 1))
    r.add('hips', None, (0, HIP, 0)); r.add('spine', 'hips', (0, SPINE, 0)); r.add('head', 'spine', (0, HEAD, 0))
    import kai_head as H
    for s, k in ((-1, 'R'), (1, 'L')):
        S = A((s, 1, 1)); Ra = rot('z', s * B.ARM)
        r.add('eye' + k, 'head', A(H.BALL[:3]) * S)
        r.add('sh' + k, 'spine', CLAV * S)
        r.add('arm' + k, 'spine', B.SH * S, Ra); r.add('fore' + k, 'arm' + k, B.arm(B.UP) * S, Ra); r.add('elb' + k, 'arm' + k, B.arm(B.UP) * S, Ra); r.add('hand' + k, 'fore' + k, B.arm(B.WR) * S, Ra)
        for f, (P, _) in B.finger_joints().items():
            par = 'hand' + k
            for i in range(2 if f == 'thumb' else 3): par = r.add('%s%d%s' % (f, i, k), par, B.hand_to_world(P[i]) * S, Ra)
        Rl = rot('z', s * SPLAY)
        r.add('leg' + k, 'hips', (s * LEGX, HIP, 0), Rl); r.add('shin' + k, 'leg' + k, KNEE * S, Rl); r.add('knee' + k, 'leg' + k, KNEE * S, Rl)
        r.add('foot' + k, 'shin' + k, ANKLE * S, rot('y', s * B.FOOT_YAW))
        for i, th in enumerate(COLS):
            p = [B.SKIRT(A(th), A(y))[None] if False else B.SKIRT(np.array([th]), np.array([y]))[0] * S for y in (0.838, 0.655, 0.462)]
            r.chain('sk%d_' % i, 'hips', p, k, kind='skirt', stiff=[.55, .60, .60][i], drag=.55, grav=.25, r=.030, hit=['leg' + k, 'shin' + k], leg=k, ang=s * th)
    r.add('plate', 'spine', B.SH * m)
    r.add('pack', 'spine', (0, 1.02, -0.125))
    r.chain('scf', 'spine', SCF, kind='tail', stiff=.38, drag=.45, grav=.55, r=.022, hit=['spine'])
    r.chain('tail', 'spine', [TAIL_AT + TAIL_R @ A((0, -0.14 * i, 0.0)) for i in range(6)], kind='tail', stiff=.045, drag=.26, grav=.95, wind=1.3, r=.035, hit=['pack', 'spine', 'hips'])
    return r

def torso(p):
    """몸통에 붙은 것: 허리에서 골반으로, 겨드랑이에서 어깨로 섞인다"""
    s = smooth(.825, .945, p[:, 1]); w = {'hips': 1 - s}; rest = s
    for k, x in (('R', -1), ('L', 1)):
        d = np.linalg.norm((p - B.SH * A((x, 1, 1))) * A((1, .85, .8)), axis=1)
        c = smooth(.098, .030, d) * smooth(1.06, 1.15, p[:, 1]) * .85; w['sh' + k] = c * s; rest = rest - w['sh' + k]
    w['spine'] = rest; return w
def skirt(p):
    """벨트 아래 자락: 여섯 기둥 사이를 나눈다"""
    y = clamp(p[:, 1], .44, .845); w_, zf, zb, e, zc = B.SKIRT.at(y); x = np.abs(p[:, 0]); dz = p[:, 2] - zc
    th = np.arctan2(clamp(x / w_, 0, 1.5) ** (e / 2), np.sign(dz) * (np.abs(dz) / np.where(dz > 0, zf - zc, zc - zb)) ** (e / 2))
    up = smooth(.785, .842, p[:, 1]); lo = smooth(.715, .595, p[:, 1]); T = torso(p); w = {k: v * up for k, v in T.items()}
    c = [None] * 3; a, b, d = COLS
    c[0] = smooth(b, a, th); c[2] = smooth(b, d, th); c[1] = 1 - c[0] - c[2]
    for k, sd in (('L', p[:, 0] >= 0), ('R', p[:, 0] < 0)):
        for i in range(3): w['sk%d_0%s' % (i, k)] = c[i] * (1 - up) * (1 - lo) * sd; w['sk%d_1%s' % (i, k)] = c[i] * (1 - up) * lo * sd
    return w
def coat(p):
    w = skirt(p); hi = p[:, 1] > .846; T = torso(p)
    return {k: np.where(hi, T.get(k, 0 * p[:, 0]), w.get(k, 0 * p[:, 0])) for k in set(w) | set(T)}
def legs(p, foot=False):
    """바지. 무릎은 반만 도는 도움뼈로 부피를 지킨다"""
    y = p[:, 1]; g = smooth(.795, .665, y); sd = smooth(-.022, .022, p[:, 0]); sh = smooth(.452, .380, y); kn = .75 * np.exp(-((y - KNEE[1]) / .036) ** 2)
    w = {'hips': 1 - g}
    for k, q in (('L', sd), ('R', 1 - sd)): w['leg' + k] = g * q * (1 - sh) * (1 - kn); w['shin' + k] = g * q * sh * (1 - kn); w['knee' + k] = g * q * kn
    return w
def bootw(m):
    p = m.v; z = (p - ANKLE) @ A((math.sin(B.FOOT_YAW), 0, math.cos(B.FOOT_YAW)))
    f = smooth(.158, .098, p[:, 1] - .30 * np.maximum(z, 0)); return setw(m, footL=f, shinL=1 - f)
def fingers(m):
    """장갑: 마디마다 나눈다"""
    q = np.stack([m.attr['hx'], m.attr['hy'], m.attr['hz']], 1); J = B.finger_joints(); D, WW = [], []
    d = m.v - B.SH; dw = d @ B.AD; hand = smooth(B.WR - .016, B.WR + .018, dw)
    for f, (P, r) in J.items():
        P = A(P); n = 2 if f == 'thumb' else 3; w = along_chain(q, P[:n + 1], ['%s%d' % (f, i) for i in range(n)], root='h', blend=.30)
        dd = np.min([np.linalg.norm(q - P[i] - clamp((q - P[i]) @ (P[i + 1] - P[i]) / ((P[i + 1] - P[i]) @ (P[i + 1] - P[i])))[:, None] * (P[i + 1] - P[i]), axis=1) for i in range(3)], 0) - r
        D.append(dd); WW.append(w)
    D = np.stack(D, 1); s = np.exp(-(D - D.min(1, keepdims=True)) / .0022); s /= s.sum(1, keepdims=True)
    out = {'handL': np.zeros(len(q)), 'foreL': 1 - hand}
    for i, w in enumerate(WW):
        for k, x in w.items(): kk = 'handL' if k == 'h' else k + 'L'; out[kk] = out.get(kk, 0) + x * s[:, i] * hand
    m.w = out; return m

def weights(P):
    """조각 이름마다 무게를 정한다"""
    M = {p.name: p.mesh for p in P}
    one = lambda n, b: setw(M[n], **{b: 1.0})
    for n in ('hbase', 'hair', 'pad', 'bridge', 'clip', 'lens', 'lids', 'lash', 'lashlow', 'brow'): one(n, 'head')
    one('ball', 'eyeL'); x = M['spark'].v[:, 0]; setw(M['spark'], eyeL=(x > 0) * 1.0, eyeR=(x < 0) * 1.0)
    for n in ('head', 'lids', 'ball', 'spark', 'brow'): face_normals(M[n], n in ('ball', 'spark'))
    m = M['head']; k = smooth(1.215, 1.285, m.v[:, 1] - .35 * np.minimum(m.v[:, 2], .0)); setw(m, head=k, spine=1 - k)
    for p in P:
        n, m = p.name, p.mesh
        if n in ('coat', 'lapel', 'collar'): m.w = coat(m.v)
        elif n == 'button': rigid(m, coat)
        elif n in ('shirt',): T = torso(m.v); L = legs(m.v); lo = smooth(.80, .74, m.v[:, 1]) * .45; m.w = {k: T.get(k, 0) * (1 - lo) + L.get(k, 0) * lo for k in set(T) | {'hips', 'legL', 'legR'}}
        elif n in ('sbutton', 'heartbody', 'dial'): rigid(m, torso)
        elif n in ('chest', 'chain', 'belt'): m.w = torso(m.v)
        elif n in ('pouch', 'pouchflap', 'pouchbtn'): rigid(m, lambda c: {'hips': np.ones(len(c))})
        elif n == 'sbuckle': rigid(m, torso)
        elif n == 'trouser': m.w = legs(m.v)
        elif n in ('boot',): bootw(m)
        elif n == 'sole': one(n, 'footL')
        elif n == 'cuff': one(n, 'shinL')
        elif n in ('bstrap', 'bbuckle'): c = components(m); f = np.zeros(len(m.v)); cy = np.bincount(c, m.v[:, 1]) / np.bincount(c); setw(m, footL=(cy[c] < .16) * 1.0, shinL=(cy[c] >= .16) * 1.0)
        elif n == 'sleeve':
            d = m.attr['ad']; e = .75 * np.exp(-((d - B.UP) / .030) ** 2); f = smooth(B.UP - .034, B.UP + .034, d); setw(m, armL=(1 - f) * (1 - e), foreL=f * (1 - e), elbL=e)
        elif n == 'glove': fingers(m)
        elif n in ('gpatch', 'gstud'): one(n, 'handL')
        elif n in ('gcuff', 'cstud'): one(n, 'foreL')
        elif n in ('plate', 'privet', 'pstrap'):
            c = components(m, 1e-4); cy = np.bincount(c, m.v[:, 1]) / np.bincount(c); low = (cy[c] < 1.135) if n != 'pstrap' else np.ones(len(m.v), bool); setw(m, armR=low * 1.0, plate=(~low) * 1.0)
        elif n == 'scarf':
            c = components(m); cy = np.bincount(c, m.v[:, 1]) / np.bincount(c); tl = cy[c] < 1.15; w = along_chain(m.v, SCF, ['scf0', 'scf1', 'scf2'], root='spine'); h = smooth(1.245, 1.300, m.v[:, 1]) * .45
            m.w = {k: np.where(tl, w.get(k, 0), {'spine': 1 - h, 'head': h}.get(k, 0)) for k in ('spine', 'head', 'scf0', 'scf1', 'scf2')}
        elif n == 'tail': m.w = along_chain(m.v, [TAIL_AT + TAIL_R @ A((0, -0.14 * i, 0.0)) for i in range(6)], ['tail%d' % i for i in range(5)])
        elif n in ('pbrass', 'pdark', 'pdial', 'psteel', 'pleather', 'privet2'): one(n, 'pack')
    # 고글 띠와 어깨끈처럼 이름이 겹치는 조각은 자리로 가른다
    for p in P:
        if p.name in ('strap', 'buckle', 'brass'):
            m = p.mesh
            if m.v[:, 1].mean() > 1.33: setw(m, head=1.0)
            elif p.name == 'buckle': rigid(m, lambda c: {'hips': np.ones(len(c))})
            else: m.w = torso(m.v)
    for p in P: assert p.mesh.w, p.name

def face_normals(m, ball=False):
    """얼굴 법선을 매끈한 덩어리에 가깝게 눕힌다. 툰 음영의 경계가 코와 볼에서 지저분하게 갈라지지 않는다"""
    import kai_head as H
    v = m.v; n = m.n if m.n is not None else m.normals()
    e = norm((v - A((0, 1.385, -0.030))) / A((0.112, 0.150, 0.150)) ** 2 * 0.0144)
    e = norm(e * .45 + H.soft_n(v) * .55)
    k = smooth(-.010, .045, v[:, 2]) * smooth(.099, .086, np.abs(v[:, 0])) * smooth(1.262, 1.290, v[:, 1])
    nose = np.exp(-(v[:, 0] / .016) ** 2 - ((v[:, 1] - 1.358) / .022) ** 2) * (v[:, 2] > .115)
    k = k * (.90 - .45 * nose)
    if ball: k = np.full(len(v), .80)
    m.n = norm(n * (1 - k)[:, None] + e * k[:, None]); return m

CAPS = dict(legL=['legL', [0, 0, 0], 'shinL', [0, 0, 0], .082], legR=['legR', [0, 0, 0], 'shinR', [0, 0, 0], .082], shinL=['shinL', [0, 0, 0], 'shinL', [0, -LEG, 0], .07], shinR=['shinR', [0, 0, 0], 'shinR', [0, -LEG, 0], .07],
            hips=['hips', [0, .06, -.02], 'hips', [0, -.20, -.03], .15], spine=['spine', [0, .05, 0], 'spine', [0, .32, -.01], .118], pack=['spine', [0, .06, -.19], 'spine', [0, .36, -.176], .115], head=['head', [0, .20, .01], 'head', [0, .14, 0], .105])
INFO = dict(height=1.62, dims=dict(hip=HIP, spine=SPINE - HIP, neck=HEAD - SPINE, shX=float(B.SH[0]), shY=float(B.SH[1]) - SPINE, shZ=float(B.SH[2]), arm=B.UP, legX=LEGX, leg=LEG), foot=float(ANKLE[1]), face=[-.060, 1.284, .060, 1.364], faceY=1.375,
            caps=CAPS, helpers=dict(plate=['armR', -B.ARM, .42]))
