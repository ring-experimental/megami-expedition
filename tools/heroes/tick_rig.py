"""티크의 뼈대와 무게. 쇠로 된 몸이라 조각마다 거의 한 뼈에 묶는다. 다리는 몸이 아니라 땅에 딸려, 게임이 발을 딛게 푼다(models/creatures.ts)"""
from kit import *
from rig import *
import tick_body as T

NECK = A((0, .6250, .0780)); FING = A(T.KN).mean(0)
_s = lambda s: A((s, 1, 1))
def frame(x, z):
    """x축과 z축이 이 방향인 틀"""
    z = norm(A(z, float)); x = norm(A(x, float) - z * (A(x, float) @ z)); return np.stack([x, np.cross(z, x), z], 1)
def tailpts(n=9): P = spline(A(T.TAIL), 361); return P[np.round(np.linspace(14, 360, n)).astype(int)]
def scarfpts(s, L, ex): K = A((0, .4800, .2010)); return [K + A((s * .006, -.012, -.002)), K + A((ex * .40, -L * .34, .010)), K + A((ex * .82, -L * .70, .004)), K + A((ex, -L, -.010))]
SF = dict(L=(1, .128, .054), R=(-1, .118, -.060))
def rig():
    r = Rig(); r.add('root', None, (0, 0, 0)); r.add('body', 'root', (0, 0, 0)); r.add('head', 'body', NECK); r.add('nose', 'head', (0, .6385, .3280)); r.add('key', 'body', T.KEY0, frame((1, 0, 0), T.KEYD))
    for s, k in ((1, 'L'), (-1, 'R')):
        S = _s(s); N = T.EYE_N * S; X = norm(np.cross((0, 1, 0), N))
        for n in ('lid', 'low'): r.add(n + k, 'head', T.EYE_C * S, frame(X, N))
        r.add('wh' + k, 'head', A((.0540, .6345, .2840)) * S); r.add('ear' + k, 'head', T.EB * S)
        r.add('arm' + k, 'body', T.SH * S); r.add('fore' + k, 'arm' + k, T.EL * S); r.add('paw' + k, 'fore' + k, T.WR * S); h = A((.95, -.42, -.10)); r.add('fing' + k, 'paw' + k, FING * S, frame(h * A((1, s, s)), A((0, .35, 1.))))
        r.add('leg' + k, 'root', T.HC * S); r.add('shin' + k, 'leg' + k, T.KNEE * S); r.add('foot' + k, 'shin' + k, T.ANK * S)
        a, L, ex = SF[k]; r.chain('sf', 'body', scarfpts(a, L, ex), k, kind='tail', stiff=.16, drag=.20, grav=0, wind=.7, r=.012, hit=['chest'], hang=0.9, lim=1.3)
    r.add('tailb', 'body', T.TAIL[0]); r.chain('tl', 'tailb', tailpts(), kind='tail', stiff=.26, drag=.30, grav=0, wind=.35, r=.02, hit=['chest'], bend=.24); return r

def weights(P):
    M = {p.name: p.mesh for p in P}; one = lambda b, *ns: [setw(M[n], **{b: 1.0}) for n in ns]
    one('body', 'chest', 'strut', 'belly', 'abdf', 'backp', 'abdb', 'abdu', 'lip', 'collar', 'rivet', 'slot', 'core', 'ring', 'ringb', 'pipe', 'inner', 'kbase', 'gasket', 'sockc', 'sband', 'sknot'); one('key', 'key')
    one('head', 'head', 'crest', 'crestb', 'tooth', 'cheek', 'headb', 'fur', 'rim', 'eye', 'earring'); one('nose', 'nose'); one('whL', 'whisk'); one('lidL', 'lid'); one('lowL', 'low'); one('earL', 'earL'); one('earR', 'earR')
    m = M['neck']; k = smooth(.004, .066, (m.v - T.COL_C) @ T.COL_N); setw(m, head=k, body=1 - k); m = M['sockd']; setw(m, tailb=.5, body=.5)
    one('armL', 'shoulder', 'uparm'); one('foreL', 'forearm', 'elbowd'); f, d = norm(T.WR - T.EL), norm(T.EL - T.SH); m = M['elbow']; k = smooth(-.016, .016, (m.v - T.EL) @ norm(f + d)); setw(m, foreL=k, armL=1 - k)
    m = M['wrist']; k = smooth(-.010, .012, (m.v - T.WR) @ f); setw(m, pawL=k, foreL=1 - k); rigid(M['armb'], lambda c: (lambda q: dict(armL=1.0 * q, foreL=1.0 * ~q))((c - T.EL) @ norm(f + d) < 0))
    q = lambda m: smooth(-.007, .007, (m.v - FING) @ norm(A((0, -1, .35)))); m = M['hand']; k = q(m); setw(m, fingL=k, pawL=1 - k); one('fingL', 'claw')
    one('legL', 'haunch', 'cover', 'legb', 'hgear', 'kneed'); one('shinL', 'shin'); rigid(M['legd'], lambda c: (lambda q: dict(legL=1.0 * q, shinL=1.0 * ~q))(np.linalg.norm(c - T.KNEE, axis=1) < .05)); m = M['ankle']; k = smooth(.064, .042, m.v[:, 1]); setw(m, footL=k, shinL=1 - k); one('footL', 'foot', 'toes', 'toec')
    m = M['tail']; Q = tailpts(); m.w = along_chain(m.v, Q, ['tl%d' % i for i in range(len(Q) - 1)], root='tailb', blend=.5)
    m = M['stail']; L = m.v[:, 0] > np.interp(m.v[:, 1], [.36, .46], [0, 0]); out = {}
    for k, sd in (('L', components(m)), ('R', None)):
        c = components(m) if sd is None else sd; cen = np.bincount(c, m.v[:, 0]) / np.bincount(c); own = (cen[c] > 0) if k == 'L' else (cen[c] <= 0)
        for n, x in along_chain(m.v, scarfpts(*SF[k]), ['sf%d%s' % (i, k) for i in range(3)], root='body', blend=.5).items(): out[n] = out.get(n, 0) + x * own
    m.w = out
    for p in P: assert p.mesh.w, p.name
CAPS = dict(chest=['body', [0, .20, -.035], 'body', [0, .46, -.015], .172])
INFO = dict(height=.92, dims=dict(hip=float(T.HC[1]), spine=.17, neck=.26, shX=float(T.SH[0]), shY=.11, shZ=float(T.SH[2]), arm=.12, legX=float(T.HC[0]), leg=.10), foot=float(T.ANK[1]), faceY=.70, caps=CAPS)
def check(r):
    a, b, R = A(CAPS['chest'][1]), A(CAPS['chest'][3]), CAPS['chest'][4]
    for sp in r.springs:
        ns = sp['nodes']; pts = [r.pos(n) for n in ns[1:]] + [r.pos(ns[-1]) + r.R(ns[-1]) @ A((0, -sp['tip'], 0))]
        for i, p in enumerate(pts):
            t = clamp((p - a) @ (b - a) / ((b - a) @ (b - a))); d = np.linalg.norm(p - a - t * (b - a))
            if d < R + sp['r']: print('쉬는 자세에서 닿음 %s 마디%d: %.3f < %.3f' % (ns[0], i, d, R + sp['r']))
