"""바일의 뼈대와 무게"""
from folk import *
import bail as M

F, H = M.F, M.H
COLS, HEM = (.62, 1.55, 2.55), (.700, .500)
SK = (M.BODY, .885)
def rig():
    r = bones(F, H, SK, COLS, hem=HEM); r.add('plate', 'spine', F.SH); return r
def weights(P):
    W = Weights(F, H, SK, COLS, HEM); M_ = {p.name: p.mesh for p in P}; W.face(P)
    for p in P:
        n, m = p.name, p.mesh
        if n in ('hbase', 'hair'): setw(m, head=1.0)
        elif n in ('coat', 'lapel', 'collar'): m.w = W.coat(m.v)
        elif n == 'button': rigid(m, W.coat)
        elif n in ('shirt', 'cravat', 'strap'): m.w = W.torso(m.v)
        elif n == 'sbuckle': rigid(m, W.torso)
        elif n in ('sleeve', 'cuff'):
            q = m.mirror() if n == 'cuff' else m; m.attr['ad'] = (m.v * A((-1, 1, 1)) - F.SH) @ F.AD; W.sleeve(m, 'R')
            if n == 'cuff': setw(m, foreR=1.0)
        elif n == 'glove': W.hand(m); flipw(m)
        elif n == 'trouser': m.w = W.legs(m.v)
        elif n == 'boot': W.boot(m)
        elif n == 'sole': setw(m, footL=1.0)
        elif n == 'bcuff': setw(m, shinL=1.0)
        elif n in ('bstrap', 'bbuckle'): W.split(m, .20)
        elif n in ('iron', 'abrass', 'adark', 'arivet'):
            # 어깨 갑옷은 팔을 반쯤만 따라가고, 나머지는 덩어리째 위팔·아래팔에 붙는다
            def g(c):
                d = (c - F.SH) @ F.AD; up = d < .052; return {'plate': up * 1.0, 'armL': (~up & (d < F.UP + .006)) * 1.0, 'foreL': (~up & (d >= F.UP + .006)) * 1.0}
            rigid(m, g)
        elif n in ('hiron', 'hrivet', 'hdark'): m.w = {b + 'L': (np.abs(m.attr['fg'] - i) < .5) * 1.0 for i, b in enumerate(M.FG) if b != 'thumb2'}
    for p in P: assert p.mesh.w, p.name
INFO = info(F, H, M.FACE_BOX, helpers=dict(plate=['armL', F.ARM, .45]))
