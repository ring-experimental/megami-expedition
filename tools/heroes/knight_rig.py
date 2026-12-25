"""태엽 기사의 뼈대와 무게: 판갑은 관절에 통째로, 천은 흔들리는 기둥에 붙는다"""
from kit import *
from rig import *
from machine import Limb
import kai_body as KB
import knight as M

# 앞뒤 자락의 기둥: 왼쪽 것의 마디 (오른쪽은 뒤집어 쓴다)
FLAP = dict(ff=[(.062, .690, .192), (.064, .530, .200), (.064, .375, .188), (.050, .245, .180)], fb=[(.068, .690, -.172), (.070, .530, -.186), (.068, .375, -.190), (.050, .245, -.194)])
ANG = dict(ff=.31, fb=2.76)
TAS = (.62, .76, .88)                       # 허벅지 판 세 겹이 다리를 따르는 정도
tilt = lambda D: math.atan2(D[0], -D[1])    # 정면에서 본 벌어진 각
def rig():
    r = Rig(); r.add('hips', None, (0, M.HIP, 0)); r.add('spine', 'hips', (0, M.SPINE, 0)); r.add('head', 'spine', (0, M.HEAD, 0)); r.add('key', 'spine', M.KEYC)
    for s, k in ((-1, 'R'), (1, 'L')):
        S = A((s, 1.0, 1.0)); Q = np.diag(S); T = lambda L: Q @ L.R @ Q
        r.add('plate' + k, 'spine', M.SH * S); r.add('arm' + k, 'spine', M.SH * S, T(M.ARM)); r.add('fore' + k, 'arm' + k, M.EL * S, T(M.FORE)); r.add('elb' + k, 'arm' + k, M.EL * S, T(Limb(M.EL, M.ARM.D + M.FORE.D))); r.add('hand' + k, 'fore' + k, M.WR * S, T(M.FORE))
        for f, (P, _) in KB.finger_joints().items():
            par = 'hand' + k
            for i in range(2 if f == 'thumb' else 3): par = r.add('%s%d%s' % (f, i, k), par, M.handp(P[i]) * S, T(M.FORE))
        for i in range(3): r.add('tas%d%s' % (i, k), 'hips', M.HJ * S)
        r.add('leg' + k, 'hips', M.HJ * S, T(M.THIGH)); r.add('shin' + k, 'leg' + k, M.KN * S, T(M.SHIN)); r.add('knee' + k, 'leg' + k, M.KN * S, T(Limb(M.KN, M.THIGH.D + M.SHIN.D))); r.add('foot' + k, 'shin' + k, M.AN * S, rot('y', s * M.YAW))
        for n, P in FLAP.items(): r.chain(n, 'hips', A(P) * S, k, kind='skirt', stiff=.30, drag=.42, grav=.3, r=.022, hang=.7, wind=.5, hit=['leg' + k, 'shin' + k], leg=k, ang=s * ANG[n])
    return r
def weights(P):
    def flap(v, n):
        k = smooth(-.045, .045, v[:, 0]); w = {}
        for s, side, g in ((1, 'L', k), (-1, 'R', 1 - k)):
            for b, x in along_chain(v, A(FLAP[n]) * A((s, 1, 1)), ['%s%d%s' % (n, i, side) for i in range(3)], root='hips', blend=.5).items(): w[b] = w.get(b, 0) + x * g
        return w
    torso = lambda v: (lambda t: {'hips': 1 - t, 'spine': t})(smooth(.655, .800, v[:, 1]))
    by = lambda m, key, names: setattr(m, 'w', {b: (np.abs(m.attr[key] - i) < .5) * 1.0 for i, b in enumerate(names) if b})
    for p in P:
        n, m = p.name, p.mesh
        if n in ('helm', 'hbrass', 'hrivet', 'void', 'eye', 'crest'): setw(m, head=1.0)
        elif n in ('gorget', 'grivet', 'emblem'): setw(m, spine=1.0)
        elif n == 'neck': k = smooth(1.15, 1.26, m.v[:, 1]); setw(m, head=k, spine=1 - k)
        elif n in ('breast', 'brivet', 'belt', 'buckle'): rigid(m, lambda c: (lambda t: {'hips': 1 - t, 'spine': t})(np.where(c[:, 1] > .825, 1.0, clamp((c[:, 1] - .735) / .13))))
        elif n == 'waist': m.w = torso(m.v)
        elif n == 'cloth':
            i = m.attr['ci']; w = {}
            for q, f in ((i < 2.5, torso(m.v)), (np.abs(i - 3) < .5, flap(m.v, 'ff')), (i > 3.5, flap(m.v, 'fb'))):
                for b, x in f.items(): w[b] = w.get(b, 0) + x * q
            m.w = w
        elif n in ('boss',): setw(m, spine=1.0)
        elif n == 'key': setw(m, key=1.0)
        elif n in ('pauld', 'privet'): setw(m, plateL=1.0)
        elif n in ('airon', 'abrass', 'arivet', 'amail', 'aleather'): by(m, 'jn', ('armL', 'elbL', 'foreL'))
        elif n in ('hiron', 'hrivet2', 'hdark'): by(m, 'fg', [b and b + 'L' for b in (x if x != 'thumb2' else '' for x in M.FG)])
        elif n in ('liron', 'lbrass', 'lrivet', 'lmail', 'lleather'): by(m, 'jn', ('legL', 'kneeL', 'shinL'))
        elif n in ('firon', 'fbrass', 'frivet', 'fdark'): setw(m, footL=1.0)
        elif n in ('tasset', 'trivet'): by(m, 'ti', ('tas0L', 'tas1L', 'tas2L'))
    for p in P: assert p.mesh.w, p.name
CAPS = {}
for k in 'LR': CAPS['leg' + k] = ['leg' + k, [0, 0, 0], 'shin' + k, [0, 0, 0], .104]; CAPS['shin' + k] = ['shin' + k, [0, 0, .010], 'shin' + k, [0, -M.LEG, 0], .100]
HELP = {}
for s, k in ((1, 'L'), (-1, 'R')):
    HELP['plate' + k] = ['arm' + k, s * tilt(M.ARM.D), .45]
    for i, t in enumerate(TAS): HELP['tas%d%s' % (i, k)] = ['leg' + k, s * tilt(M.THIGH.D), t]
INFO = dict(height=M.HEIGHT, dims=dict(hip=M.HIP, spine=M.SPINE - M.HIP, neck=M.HEAD - M.SPINE, shX=float(M.SH[0]), shY=float(M.SH[1]) - M.SPINE, shZ=float(M.SH[2]), arm=M.UP, legX=float(M.HJ[0]), leg=M.LEG), foot=float(M.AN[1]), faceY=1.368, legR=1.35, caps=CAPS, helpers=HELP)
