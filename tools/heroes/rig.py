"""뼈대와 정점 무게, 게임으로 내보내기"""
import json
from kit import *

class Rig:
    """뼈: 이름, 어미, 묶는 자세에서의 세계 행렬. 게임의 관절(actor.ts의 Biped)과 이름이 같은 뼈는 그 관절을 그대로 쓴다"""
    def __init__(s): s.names, s.par, s.M = [], [], []; s.springs = []
    def add(s, name, parent, pos, R=None):
        M = np.eye(4); M[:3, 3] = pos; M[:3, :3] = np.eye(3) if R is None else R
        s.names.append(name); s.par.append(parent); s.M.append(M); return name
    def pos(s, n): return s.M[s.names.index(n)][:3, 3]
    def R(s, n): return s.M[s.names.index(n)][:3, :3]
    def chain(s, prefix, parent, pts, side='', **o):
        """pts: 마디 자리들과 끝점. 뼈의 -Y가 다음 마디를 본다. o: 흔들림 값 (게임의 springs.ts).
        hang이 있으면 만든 모양이 곧 늘어진 모양이고, 어미 뼈가 기운 만큼만 세상의 아래로 되돌아간다"""
        P = A(pts, float); ns = []
        for i in range(len(P) - 1):
            d = norm(P[i] - P[i + 1]); B = basis(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); R = np.stack([B[:, 0], B[:, 2], -B[:, 1]], 1)
            ns.append(s.add('%s%d%s' % (prefix, i, side), parent if i == 0 else ns[-1], P[i], R))
        s.springs.append(dict(nodes=ns, tip=float(np.linalg.norm(P[-1] - P[-2])), **o))
        return ns

def setw(m, **w):
    """정점 무게. 값은 배열이나 수"""
    m.w = {k: np.broadcast_to(A(x, float), len(m.v)).copy() for k, x in w.items()}
    return m
def rigid(m, fn):
    """덩어리마다 한 무게로 묶는다 (단추처럼 휘면 안 되는 것)"""
    c = components(m); n = c.max() + 1; k = np.maximum(np.bincount(c, minlength=n), 1)
    cen = np.stack([np.bincount(c, m.v[:, i], n) / k for i in range(3)], 1)
    m.w = {b: x[c] for b, x in fn(cen).items()}
    return m
def along_chain(v, P, names, root=None, blend=0.5):
    """꺾은선 P의 마디를 따라 무게를 나눈다. root가 있으면 첫 마디 위쪽을 거기에 묶는다"""
    P = A(P, float); L = np.linalg.norm(np.diff(P, axis=0), axis=1); S = np.r_[0, np.cumsum(L)]
    best = np.full(len(v), 1e9); s = np.zeros(len(v))
    for i in range(len(L)):
        ab = P[i + 1] - P[i]; t = (v - P[i]) @ ab / (ab @ ab)
        tc = np.where(i == 0, np.minimum(t, 1), np.where(i == len(L) - 1, np.maximum(t, 0), clamp(t)))
        d = np.linalg.norm(v - P[i] - tc[:, None] * ab, axis=1); k = d < best - 1e-9; best[k] = d[k]; s[k] = S[i] + tc[k] * L[i]
    w = {}
    acc = np.ones(len(v))
    for i in range(len(names)):
        b = min(L[max(i - 1, 0)], L[min(i, len(L) - 1)]) * blend
        up = smooth(S[i] - b, S[i] + b, s) if (i or root) else np.ones(len(v))
        if i == 0:
            if root: w[root] = 1 - up
            acc = up; w[names[0]] = acc.copy()
        else: w[names[i]] = up * acc; w[names[i - 1]] = w[names[i - 1]] - w[names[i]]; acc = acc * up
    return w

def merge(parts, rig, size, extra=()):
    """모든 조각(거울 짝 포함)을 한 덩어리의 정점 배열로 만든다. rig가 None이면 뼈대 없는 물건. (조각, 0·1)을 주면 원본·짝 가운데 하나만 담는다.
    m_이름은 표정 변형(자리의 차이), lock은 면을 줄일 때 붙들어 둘 정점"""
    out = dict(pos=[], nrm=[], uv=[], on=[], j=[], w=[], idx=[]); o = 0; only = {id(p[0]): p[1] for p in parts if isinstance(p, tuple)}; parts = [p[0] if isinstance(p, tuple) else p for p in parts]
    B = {n: i for i, n in enumerate(rig.names)} if rig else {}; K = sorted({k for p in parts for k in p.mesh.morph}); lk = any('lock' in p.mesh.attr for p in parts)
    for p in parts:
        for q in ([p.mesh, p.mesh.mirror()] if p.mirror else [p.mesh]):
            if id(p) in only and only[id(p)] != (q is not p.mesh): continue
            u = p.uvp if q is p.mesh else None
            if u is None:
                k = p.mesh.uv; p.mesh.uv = p.uvp; q = p.mesh.mirror(); p.mesh.uv = k; u = q.uv
            f = q.f; tri3 = f[:, 2] == f[:, 3]
            N = q.n if q.n is not None else q.normals(); S = q.normals()
            # 면 모서리를 (정점, uv)로 묶어 정점을 만든다
            c = np.concatenate([f.reshape(-1, 1), np.round(u.reshape(-1, 2) * 64).astype(np.int64)], 1)
            _, first, inv = np.unique(c, axis=0, return_index=True, return_inverse=True); inv = inv.ravel().reshape(-1, 4)
            vi = f.reshape(-1)[first]; uv = u.reshape(-1, 2)[first] / size
            t = np.vstack([inv[:, [0, 1, 2]], inv[~tri3][:, [0, 2, 3]]])
            on = np.c_[S, np.full(len(S), p.lw * (-1 if p.name == 'head' else 1))]
            out['pos'].append(q.v[vi]); out['nrm'].append(N[vi]); out['uv'].append(np.c_[uv[:, 0], 1 - uv[:, 1]]); out['on'].append(on[vi]); out['idx'].append(t + o); o += len(vi)
            for k in K: out.setdefault('m_' + k, []).append((q.morph[k] - q.v)[vi] if k in q.morph else np.zeros((len(vi), 3)))
            if lk: out.setdefault('lock', []).append((q.attr['lock'][vi] > .5) if 'lock' in q.attr else np.zeros(len(vi)))
            if rig is None: continue
            ks = list(q.w); assert ks, '무게가 없습니다: ' + p.name
            W = np.stack([q.w[k] for k in ks], 1); W = np.maximum(W, 0); W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
            J = A([B[k] for k in ks]); top = np.argsort(-W, 1)[:, :4]
            if top.shape[1] < 4: top = np.pad(top, ((0, 0), (0, 4 - top.shape[1])), constant_values=0); pad = True
            ww = np.take_along_axis(W, top, 1); jj = J[top]
            if W.shape[1] < 4: ww[:, W.shape[1]:] = 0
            ww /= np.maximum(ww.sum(1, keepdims=True), 1e-9); jj = np.where(ww > 1e-4, jj, 0)
            out['j'].append(jj[vi]); out['w'].append(ww[vi])
    return {k: np.concatenate(v) for k, v in out.items() if v}

def write(path, meshes, rig, info):
    """tools/heroes/pack.mjs가 읽는 중간 파일: path.json(설명)과 path.bin(배열)"""
    H = dict(meshes=[], bones=[dict(name=n, parent=p, m=[float('%.7g' % x) for x in M.T.ravel()]) for n, p, M in zip(rig.names, rig.par, rig.M)] if rig else [], springs=rig.springs if rig else [], info=info)
    T = dict(j='u2', idx='u4', lock='u2'); off = 0
    with open(path + '.bin', 'wb') as f:
        for name, m in meshes.items():
            e = dict(name=name, at={})
            for k, a in m.items():
                t = T.get(k, 'f4'); b = np.ascontiguousarray(a, '<' + t).tobytes(); f.write(b); e['at'][k] = [off, int(np.prod(a.shape)), a.shape[1] if a.ndim > 1 else 1, t]; off += len(b)
            H['meshes'].append(e)
    json.dump(H, open(path + '.json', 'w'))
    print('쓰기', path, {n: (len(m['pos']), len(m['idx'])) for n, m in meshes.items()}, '%.1fMB' % (off / 1e6))
