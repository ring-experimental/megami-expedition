"""포피의 뼈대와 무게"""
from folk import *
import poppy as M

F, H = M.F, M.H
MIR = lambda s: A((s, 1, 1))
PT = A([M.TIE, (.1520, 1.1810, -.1010), (.1720, 1.1420, -.1210), (.1800, 1.1000, -.1300)])                    # 양 갈래의 꽁지 (왼쪽)
AH = M.ahoge()[1]                                                                                              # 정수리의 한 가닥
KNOT = dict(nka=A([(.0730, 1.1060, .0650), (.1120, 1.1260, .0600), (.1435, 1.1265, .0460)]), nkb=A([(.0715, 1.0965, .0685), (.0965, 1.0560, .0915), (.1305, 1.0135, .0880)]))      # 스카프의 두 끝
WR = A([M.WB + (M.WA - M.WB) * .80, M.WB])                                                                     # 렌치: 가죽 고리에서 아래 끝까지
HEAD = ('hbase', 'hair', 'tie', 'gbrass', 'glens', 'gpad', 'gstrap', 'gbuckle', 'grivet')
def rig():
    r = bones(F, H)
    for s, k in ((-1, 'R'), (1, 'L')): r.chain('pt', 'head', PT * MIR(s), k, kind='hair', stiff=.10, drag=.27, grav=0, wind=.45, r=.014, hit=['spine', 'arm' + k], hang=.65, lim=1.0)
    r.chain('ahg', 'head', AH, kind='hair', stiff=.22, drag=.18, grav=0, wind=.5, r=0, hang=.1, lim=.4)
    for n, P in KNOT.items(): r.chain(n, 'spine', P, kind='tail', stiff=.28, drag=.34, grav=0, wind=.4, r=.006, hit=['spine'], hang=.5, lim=.6)
    # 렌치는 통째로 매달려, 허벅지가 올라오면 밀려난다
    r.chain('wrn', 'hips', WR, kind='tail', stiff=.30, drag=.30, grav=0, r=.028, hit=['legL'], hang=.5, lim=.4)
    return r
def weights(P):
    W = Weights(F, H); W.face(P)
    def low(p):
        """바지: 허리띠 언저리는 윗몸을 따라 휘고, 그 아래는 두 다리를 따른다"""
        w = W.legs(p); h = w.pop('hips')
        for k, x in W.torso(p).items(): w[k] = w.get(k, 0) + x * h
        return w
    for p in P:
        n, m = p.name, p.mesh
        if n in HEAD: setw(m, head=1.0)
        elif n == 'plate': setw(m, eyeL=1.0); H.normals(m, True)
        elif n == 'ahoge': m.w = along_chain(m.v, AH, ['ahg%d' % i for i in range(3)], root='head', blend=.45)
        elif n == 'tail': m.w = along_chain(m.v, PT, ['pt%dL' % i for i in range(3)], root='head', blend=.45)
        elif n in ('shirt', 'collar', 'vee', 'bib', 'pocket', 'strap', 'scarf'): m.w = W.torso(m.v)
        elif n in ('sbutton', 'fitting'): rigid(m, W.torso)
        elif n == 'stail':
            c = components(m); y = (np.bincount(c, m.v[:, 1]) / np.bincount(c))[c]; m.w = {}
            for q, sel in (('nka', y > 1.09), ('nkb', y <= 1.09)):
                for b, x in along_chain(m.v, KNOT[q], [q + '0', q + '1'], root='spine', blend=.45).items(): m.w[b] = m.w.get(b, 0) + x * sel
        elif n == 'sleeve': W.sleeve(m)
        elif n == 'cuff': setw(m, foreL=1.0)
        elif n == 'hand': W.hand(m)
        elif n in ('trouser', 'belt', 'bloop', 'hem', 'bpocket'): m.w = low(m.v)
        elif n == 'bbutton': rigid(m, low)
        elif n in ('wrench', 'wloop'): setw(m, wrn0=1.0)
        elif n in ('tcuff', 'ankle'): setw(m, shinL=1.0)
        elif n in ('boot', 'tongue', 'bstrap', 'lace', 'eyelet'): W.boot(m)
        elif n == 'sole': setw(m, footL=1.0)
    for p in P: assert p.mesh.w, p.name
ARMR = .058                                              # 꽁지가 어깨에 박히지 않게 막는 위팔의 굵기
INFO = info(F, H, M.FACE_BOX, caps=dict(armL=['armL', [0, 0, 0], 'foreL', [0, 0, 0], ARMR], armR=['armR', [0, 0, 0], 'foreR', [0, 0, 0], ARMR]))
