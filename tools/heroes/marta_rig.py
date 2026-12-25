"""마르타의 뼈대와 무게"""
from folk import *
import marta as M

F, H = M.F, M.H
COLS, HEM = (.62, 1.55, 2.55), (.640, .470)
SK = (M.BODY, .795)
RS = A((-1, 1, 1))                                       # 의수는 오른쪽: 왼팔 좌표로 뒤집어 잰다
def rig():
    r = bones(F, H, SK, COLS, fingers='L', hem=HEM); r.add('plate', 'spine', F.SH * RS); return r
def weights(P):
    W = Weights(F, H, SK, COLS, HEM); W.face(P); along_ = lambda c: (c * RS - F.SH) @ F.AD
    # 가방은 한 덩어리로, 매달린 자리의 자락을 따라 흔들린다. 끈의 두 끝은 가방 고리에 붙는다
    bag = {k: float(v[0]) for k, v in W.coat(M.SC[None]).items()}; rings = [M.sat(e * .0750, .0680, .0270) for e in (1, -1)]
    def tied(p):
        w = W.coat(p); k = smooth(.075, .015, np.min([np.linalg.norm(p - q, axis=1) for q in rings], 0)); return {b: w.get(b, 0) * (1 - k) + bag.get(b, 0) * k for b in set(w) | set(bag)}
    for p in P:
        n, m = p.name, p.mesh
        if n in ('hbase', 'hair', 'glens', 'gbrass', 'gpad', 'gbridge', 'gstrap', 'gbuckle'): setw(m, head=1.0)
        elif n in ('coat', 'lapel', 'collar', 'tab', 'pocket'): m.w = W.coat(m.v)
        elif n in ('button', 'sbuckle', 'srivet'): rigid(m, W.coat)
        elif n == 'strap': m.w = tied(m.v)
        elif n in ('belt', 'shirt'): m.w = W.torso(m.v)
        elif n in ('bbuck', 'sbtn'): rigid(m, W.torso)
        elif n in ('satchel', 'tbuckle', 'trivet'): setw(m, **bag)
        elif n == 'sleeve': W.sleeve(m, 'L')
        elif n in ('cuff', 'cbtn'): setw(m, foreL=1.0)
        elif n == 'hand': W.hand(m)
        elif n == 'trouser': m.w = W.legs(m.v)
        elif n == 'boot': W.boot(m)
        elif n == 'sole': setw(m, footL=1.0)
        elif n == 'bcuff': setw(m, shinL=1.0)
        # 의수: 어깨 갑옷은 팔을 반쯤만 따라가고, 나머지는 덩어리째 위팔·아래팔·손에 붙는다. 관만 팔꿈치에서 휜다
        elif n in ('pbrass', 'privet'): setw(m, plate=1.0)
        elif n in ('abrass', 'adark', 'arivet', 'aglass', 'aspring', 'aend', 'hook'): rigid(m, lambda c: (lambda d: dict(armR=(d < .2200) * 1.0, foreR=((d >= .2200) & (d < .4125)) * 1.0, handR=(d >= .4125) * 1.0))(along_(c)))
        elif n == 'ahose': k = smooth(F.UP - .045, F.UP + .045, along_(m.v)); setw(m, armR=1 - k, foreR=k)
    for p in P: assert p.mesh.w, p.name
INFO = info(F, H, M.FACE_BOX, helpers=dict(plate=['armR', -F.ARM, .45]))
