"""증기 골렘의 뼈대와 무게: 판은 관절마다 통째로, 허리의 판과 엉덩이의 주름관만 휜다. 화로의 불꽃 세 겹은 뼈가 따로 있어 저마다 너울거린다"""
from kit import *
from rig import *
from machine import Limb
import golem as M

FIRE = (.212, .250, .288)                   # 불꽃 겹의 깊이 (golem.py의 fire)
def rig():
    r = Rig(); r.add('hips', None, (0, M.HIP, 0)); r.add('spine', 'hips', (0, M.SPINE, 0)); r.add('head', 'spine', (0, M.HEAD, 0))
    for i, z in enumerate(FIRE): r.add('fire%d' % i, 'spine', (0, float(M.PORT[1]) - .145, z))
    for s, k in ((-1, 'R'), (1, 'L')):
        S = A((s, 1.0, 1.0)); Q = np.diag(S); T = lambda L: Q @ L.R @ Q
        r.add('plate' + k, 'spine', M.SH * S); r.add('arm' + k, 'spine', M.SH * S, T(M.ARM)); r.add('fore' + k, 'arm' + k, M.EL * S, T(M.FORE)); r.add('elb' + k, 'arm' + k, M.EL * S, T(Limb(M.EL, M.ARM.D + M.FORE.D))); r.add('hand' + k, 'fore' + k, M.WR * S, T(M.HAND))      # 손은 팔뚝보다 안으로 돌아가 있다: 그 각은 golem.ts가 이 행렬에서 읽는다
        for f, (P, _) in M.finger_joints().items():
            par = 'hand' + k
            for i in range(2 if f == 'thumb' else 3): par = r.add('%s%d%s' % (f, i, k), par, M.handp(P[i]) * S, T(M.HAND))
        r.add('leg' + k, 'hips', M.HJ * S, T(M.THIGH)); r.add('shin' + k, 'leg' + k, M.KN * S, T(M.SHIN)); r.add('knee' + k, 'leg' + k, M.KN * S, T(Limb(M.KN, M.THIGH.D + M.SHIN.D))); r.add('foot' + k, 'shin' + k, M.AN * S, rot('y', s * M.YAW))
    return r
def weights(P):
    torso = lambda v: (lambda t: {'hips': 1 - t, 'spine': t})(smooth(.785, .905, v[:, 1]))
    H = lambda v: smooth(-.050, .062, (v - M.HJ - (.006, .012, .006)) @ norm(A((.52, -.85, 0))))            # 엉덩이의 주름관: 위는 골반, 아래는 허벅지
    by = lambda m, key, names: setattr(m, 'w', {b: (np.abs(m.attr[key] - i) < .5) * 1.0 for i, b in enumerate(names) if b})
    ON = dict(head='helm hbrass visor hrivet', spine='collar cbrass crivet void barrel flange srivet shrib band brivet fpipe pbase pring privet hearth bars latch gauge dial needle wheel tank tpipe trivet tdark stack sbrass srivet2 soot', hips='belt blrivet buckle pelvis pvrivet', plateL='pauld prvt pgear', footL='firon fbrass frivet fdark')
    one = {n: b for b, q in ON.items() for n in q.split()}
    for p in P:
        n, m = p.name, p.mesh
        if n in one: setw(m, **{one[n]: 1.0})
        elif n in ('waist', 'wrib'): m.w = torso(m.v)
        elif n == 'flame': by(m, 'fl', ('fire0', 'fire1', 'fire2'))
        elif n in ('airon', 'abrass', 'acopper', 'asteel', 'arib', 'arivet', 'aslot'): by(m, 'jn', ('armL', 'elbL', 'foreL'))
        elif n in ('hplate', 'hiron', 'hrivet2', 'hdark', 'hrib'): by(m, 'fg', [x != 'thumb2' and x + 'L' for x in M.FG])
        elif n in ('liron', 'lbrass', 'lrivet', 'lrib'):
            j = m.attr['jn']; k = H(m.v); q = lambda i: (np.abs(j - i) < .5) * 1.0; m.w = {'legL': q(0) + q(4) + q(3) * k, 'hips': q(3) * (1 - k), 'kneeL': q(1), 'shinL': q(2)}
    for p in P: assert p.mesh.w, p.name; assert np.abs(sum(np.asarray(x, float) for x in p.mesh.w.values()) - 1).max() < 1e-6, p.name
INFO = dict(height=M.HEIGHT, dims=dict(hip=M.HIP, spine=M.SPINE - M.HIP, neck=M.HEAD - M.SPINE, shX=float(M.SH[0]), shY=float(M.SH[1]) - M.SPINE, shZ=float(M.SH[2]), arm=M.UP, legX=float(M.HJ[0]), leg=M.LEG), foot=float(M.AN[1]), faceY=1.5215)       # 어깨 지붕은 golem.ts가 팔을 따라 돌린다
