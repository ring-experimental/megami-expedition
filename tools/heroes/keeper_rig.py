"""비블리(가게 주인)의 뼈대와 무게"""
from folk import *
import keeper as M

F, H = M.F, M.H
COLS, HEM = (.45, 1.25), (.585, .465)
SK = (M.SKIRT, .735)
def rig(): return bones(F, H, SK, COLS, hem=HEM)
def weights(P):
    W = Weights(F, H, SK, COLS, HEM); W.face(P)
    def sash(v):
        """허리띠는 몸통에, 매듭 아래로 늘어진 끈은 치마에 붙인다"""
        t = smooth(.690, .650, v[:, 1]); a, b = W.torso(v), W.skirt(v); return {k: a.get(k, 0) * (1 - t) + b.get(k, 0) * t for k in set(a) | set(b)}
    def chain(c):
        """외알 안경의 쇠사슬: 위는 머리, 끈에 걸린 끝은 가슴을 따라간다"""
        t = smooth(1.092, 1.175, c[:, 1]); return dict(head=t, spine=1 - t)
    for p in P:
        n, m = p.name, p.mesh
        if n in ('hbase', 'must', 'mono', 'monoglint'): setw(m, head=1.0)
        elif n == 'chain': rigid(m, chain)
        elif n in ('vest', 'shirt', 'collar', 'bowtie', 'bib', 'bpock', 'emblem', 'strap', 'band', 'bowb'): m.w = W.torso(m.v)
        elif n in ('vbutton', 'sbutton', 'pencil', 'bstud', 'sbuckle'): rigid(m, W.torso)
        elif n == 'sash': m.w = sash(m.v)
        elif n in ('skirt', 'pock'): m.w = W.skirt(m.v)
        elif n in ('handle', 'wrench'): rigid(m, W.skirt)
        elif n in ('sleeve', 'cuff'): m.attr['ad'] = (m.v - F.SH) @ F.AD; W.sleeve(m)
        elif n == 'hand':
            # 걷은 소매 밑의 팔꿈치는 소매와 똑같이 굽는다
            W.hand(m); w = m.w; m.attr['ad'] = (m.v - F.SH) @ F.AD; W.sleeve(m); e = m.w; k = w.pop('foreL'); m.w = {**w, **{b: e[b] * k for b in ('armL', 'foreL', 'elbL')}, 'handL': w['handL'] + e['handL'] * k}
        elif n == 'trouser': m.w = W.legs(m.v)
        elif n == 'tbutton': rigid(m, W.legs)
        elif n in ('boot', 'tongue', 'lace'): W.boot(m)
        elif n == 'sole': setw(m, footL=1.0)
    for p in P: assert p.mesh.w, p.name
INFO = info(F, H, M.FACE_BOX)
