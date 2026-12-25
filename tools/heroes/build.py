"""설정화(art-src/ref)를 도면 삼아 인물 모델을 빚고, 펼치고, 굽고, 칠하고, 뼈대에 묶는다. Blender 5.2에서 돌린다.
  blender -b --factory-startup -P tools/heroes/build.py -- <중간 폴더> kai kai_sword lyra …
결과는 정점 배열(.json/.bin)과 그림(.png)이고, 게임용 GLB로 묶는 일은 pack.mjs가 한다. 둘을 잇는 명령이 `npm run heroes`다."""
import importlib, os, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from scene import reset, save
from atlas import Atlas, bake_ao, bleed, tris
import rig

argv = sys.argv[sys.argv.index('--') + 1:]
# 그림은 Blender가 쓰므로 절대 경로여야 한다
OUT, NAMES = os.path.abspath(argv[0]).replace('\\', '/') + '/', argv[1:] or ['kai', 'kai_sword', 'lyra', 'lyra_staff', 'tick']
os.makedirs(OUT, exist_ok=True)


def look(at, ext, sheets, hide=(), n=None):
    """설정화마다 어느 점이 가려지는지 먼저 재 둔다. 반대쪽 몸(ext)도 가리는 데 쓴다"""
    V = np.vstack([at.V] + [m.v for m in ext]); own = [at.own]; T = [at.T]; o = len(at.V)
    for m in ext: a, _ = tris(m); T.append(a + o); own.append(np.full(len(a), -2)); o += len(m.v)
    T = np.vstack(T); own = np.concatenate(own); keep = ~np.isin(own, list(hide))
    for s in sheets.values(): s.see(V, T[keep], own[keep], *([n] if n else []))


def images(name, at, pt):
    """색(알파는 금속도)과 그늘·해칭·발광"""
    a = bleed(.1 + .9 * pt.met, at.ok, 10)
    save(OUT + name + '_map.png', np.concatenate([bleed(pt.rgb, at.ok, 10), a[..., None]], 2)); save(OUT + name + '_aux.png', bleed(pt.aux, at.ok, 10))


def figure(name, dist, scarf=()):
    """뼈대가 있는 인물. scarf는 벗었다 입었다 하는 조각이라 몸의 그늘에 넣지 않는다"""
    M, G = importlib.import_module(name), importlib.import_module(name + '_rig')
    reset(); P = M.parts(); at = Atlas(P, 2048); ext = [p.mesh.mirror() for p in P if p.mirror]; ao = bake_ao(at, 2048, dist, 48, ext)
    off = {i for i, p in enumerate(P) if p.name in scarf}
    if off:
        V = at.V; at.V = V.copy(); at.V[np.unique(at.T[np.isin(at.own, list(off))])] += A((0, 5., 0)); bare = bake_ao(at, 2048, dist, 48, ext); at.V = V
        for i in off: t = at.sel(i); bare[at.iy[t], at.ix[t]] = ao[at.iy[t], at.ix[t]]
        ao = bare
    sh = M.sheets(); look(at, ext, sh, off, 3 if off else None)
    pt = getattr(M, name.capitalize())(at, ao, sh); pt.run(); images(name, at, pt)
    for p in P:
        if p.name == 'head' and any(q.face for q in P): p.mesh.n = (p.mesh.n if p.mesh.n is not None else p.mesh.normals()).copy()
        if p.face: p.mesh.n = None
    R = G.rig(); G.weights(P); gr = {}
    for p in P: gr.setdefault('face' if p.face else 'scarf' if p.name in scarf else 'body', []).append(p)
    rig.write(OUT + name, {k: rig.merge(gr[k], R, at.size) for k in ('body', 'face', 'scarf') if k in gr}, R, G.INFO)
    if 'face' in gr: save(OUT + name + '_face.png', M.faces().img[::-1])


def prop(name, mod, parts='parts', sheets='sheets', painter=None, size=1024, dist=.10):
    """뼈대 없는 물건. 따로 도는 조각(NODES)은 제 축에 맞춰 나눠 담는다. mirror 조각의 짝은 이름 끝의 L을 R로 바꾼 조각에 담는다"""
    M = importlib.import_module(mod); reset(); P = getattr(M, parts)(); at = Atlas(P, size); ext = [p.mesh.mirror() for p in P if p.mirror]; ao = bake_ao(at, size, dist, 48, ext); sh = getattr(M, sheets)(); look(at, ext, sh)
    pt = getattr(M, painter or mod.capitalize())(at, ao, sh); pt.run(); images(name, at, pt)
    gr, nd, ms = {}, getattr(M, 'NODES', {}), {}
    for p in P:
        k = getattr(p, 'node', name)
        if p.mirror and k[-1] == 'L' and k in nd: gr.setdefault(k, []).append((p, 0)); gr.setdefault(k[:-1] + 'R', []).append((p, 1))
        else: gr.setdefault(k, []).append(p)
    for k, ps in gr.items():
        m = ms[k] = rig.merge(ps, None, at.size)
        if k in nd: c, R = nd[k]; m['pos'] = (m['pos'] - c) @ R; m['nrm'] = m['nrm'] @ R; m['on'] = np.c_[m['on'][:, :3] @ R, m['on'][:, 3]]
    rig.write(OUT + name, ms, None, dict(quant=2, nodes={k: dict(p=[float(x) for x in c], m=[float(x) for x in R.T.ravel()]) for k, (c, R) in nd.items()}))


JOBS = {
    'kai': lambda: figure('kai', .14), 'lyra': lambda: figure('lyra', .14), 'tick': lambda: figure('tick', .10, importlib.import_module('tick').SCARF), 'bail': lambda: figure('bail', .14),
    'marta': lambda: figure('marta', .14), 'poppy': lambda: figure('poppy', .12), 'keeper': lambda: figure('keeper', .14),
    'kai_sword': lambda: prop('kai_sword', 'kai', 'sword_parts', 'sword_sheets', 'Sword'), 'lyra_staff': lambda: prop('lyra_staff', 'lyra_staff', painter='Staff'),
    'knight': lambda: figure('knight', .12), 'knight_axe': lambda: prop('knight_axe', 'knight_axe', painter='Axe'), 'carillon': lambda: prop('carillon', 'carillon', size=2048, dist=.30), 'beetle': lambda: prop('beetle', 'beetle', size=2048, dist=.12),
    'slime': lambda: prop('slime', 'slime', size=2048, dist=.10), 'wisp': lambda: prop('wisp', 'wisp', size=1024, dist=.10), 'moth': lambda: prop('moth', 'moth', size=2048, dist=.10),
    'tortoise': lambda: prop('tortoise', 'tortoise', size=2048, dist=.14), 'toad': lambda: prop('toad', 'toad', size=2048, dist=.12), 'golem': lambda: figure('golem', .14), 'pippe': lambda: prop('pippe', 'pippe', size=2048, dist=.25),
}
for n in NAMES: t = time.time(); JOBS[n](); print('[인물] %s %.0f초' % (n, time.time() - t), flush=True)
