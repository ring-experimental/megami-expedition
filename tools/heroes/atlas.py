"""모든 조각을 한 장의 그림에 펼치고(UV), 칠에 쓸 자리·법선·가림 정도를 텍셀마다 구한다"""
import bpy
from kit import *
from scene import to_obj, to_b, load

class Part:
    """name 조각 이름, mesh, mat 칠하는 방법, dens 해상도 배율, mirror 좌우 짝이 같은 그림을 쓴다, lw 외곽선 굵기, face 표정에 따라 변형하는 얼굴 조각(안팎을 손대지 않는다)"""
    def __init__(s, name, mesh, mat, dens=1.0, mirror=False, lw=1.0, group=None, bdens=0.35, face=False):
        s.name, s.mesh, s.mat, s.dens, s.mirror, s.lw, s.group, s.bdens, s.face = name, mesh if face else orient(mesh), mat, dens, mirror, lw, group or name, bdens, face

def tris(m):
    """사각형을 삼각형 둘로. 돌려주는 값: (정점 번호, uv)"""
    f = m.f
    quad = f[:, 2] != f[:, 3]
    t = np.vstack([f[:, [0, 1, 2]], f[quad][:, [0, 2, 3]]])
    u = None if m.uv is None else np.concatenate([m.uv[:, [0, 1, 2]], m.uv[quad][:, [0, 2, 3]]])
    return t, u

def smart_uv(m, angle=60):
    """거리 함수로 빚은 덩어리는 Blender의 자동 펼치기를 쓴다. 크기는 실제 길이에 맞춘다"""
    c = m.copy(); c.uv = None; c.n = None
    o = to_obj('uvtmp', c)
    bpy.context.view_layer.objects.active = o
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0, area_weight=0.6, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    me = o.data
    u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', u); u = u.reshape(-1, 2)
    st = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', st)
    ct = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', ct)
    uv = np.zeros((len(m.f), 4, 2))
    for i in range(4): uv[:, i] = u[st + np.minimum(i, ct - 1)]
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    m.uv = uv
    t, tu = tris(m)
    a = np.abs(np.cross(tu[:, 1] - tu[:, 0], tu[:, 2] - tu[:, 0])).sum() / 2
    m.uv = uv * math.sqrt(m.area() / max(a, 1e-12))
    return m

def islands(m):
    """uv가 이어진 면끼리 번호를 붙인다"""
    f, uv = m.f, m.uv
    key = np.concatenate([f.reshape(-1, 1).astype(np.int64), np.round(uv.reshape(-1, 2) * 1e5).astype(np.int64)], 1)
    _, k = np.unique(key, axis=0, return_inverse=True)
    k = k.ravel().reshape(-1, 4)
    lab = np.arange(k.max() + 1)
    while True:
        a = lab[k].min(1)
        new = lab.copy()
        for i in range(4): np.minimum.at(new, k[:, i], a)
        new = new[new]
        if (new == lab).all(): break
        lab = new
    _, isl = np.unique(lab[k[:, 0]], return_inverse=True)
    return isl.ravel()

def skyline(rects, W, H):
    """왼쪽 아래부터 채운다. 안 들어가면 None"""
    order = np.argsort([-max(h, 0) * 1.0 - w * 0.02 for w, h in rects])
    sky = np.zeros(W, int)
    pos = [None] * len(rects)
    for i in order:
        w, h = rects[i]
        if w > W: return None
        # 폭 w 창의 최댓값이 가장 낮은 곳
        if w == 1: mx = sky
        else:
            k = int(math.floor(math.log2(w))); a = sky
            for j in range(k): a = np.maximum(a[:len(a) - (1 << j)], a[(1 << j):])
            mx = np.maximum(a[:W - w + 1], a[w - (1 << k): w - (1 << k) + W - w + 1])
        x = int(np.argmin(mx)); y = int(mx[x])
        if y + h > H: return None
        sky[x:x + w] = y + h; pos[i] = (x, y)
    return pos

def pack(parts, size, pad=5):
    """모든 조각의 섬을 한 장에 배치한다. 결과: part.uvp (화소 단위 uv)"""
    isl = []
    for pi, p in enumerate(parts):
        m = p.mesh
        if m.uv is None: smart_uv(m)
        ids = islands(m); p.isl = ids
        back = m.attr.get('back')
        n = ids.max() + 1
        lo = np.full((n, 2), 1e9); hi = np.full((n, 2), -1e9)
        for i in range(4): np.minimum.at(lo, ids, m.uv[:, i]); np.maximum.at(hi, ids, m.uv[:, i])
        bk = np.zeros(n)
        if back is not None:
            np.add.at(bk, ids, back[m.f].mean(1)); bk /= np.maximum(np.bincount(ids, minlength=n), 1)
        for k in range(n): isl.append((pi, k, lo[k], hi[k] - lo[k], p.dens * (p.bdens if bk[k] > 0.9 else 1.0)))
    def rects(s):
        r = []
        for _, _, _, d, q in isl:
            w, h = (np.ceil(d * s * q) + 2 * pad + 1).astype(int); r.append((max(w, h), min(w, h)) if w < h * 0.35 or h > size * .9 else (w, h))
        return r
    a, b = 200.0, 6000.0
    best = None
    for _ in range(12):
        s = (a + b) / 2; pos = skyline(rects(s), size, size)
        if pos is None: b = s
        else: a = s; best = (s, pos, rects(s))
    s, pos, rc = best
    used = sum(w * h for w, h in rc) / size ** 2
    of = {}
    for (pi, k, lo, d, q), (x, y), (w, h) in zip(isl, pos, rc): of[(pi, k)] = (lo, d, q, x, y, w, h)
    for pi, p in enumerate(parts):
        n = p.isl.max() + 1
        out = np.empty_like(p.mesh.uv)
        L = np.array([np.r_[of[(pi, k)][0], of[(pi, k)][1], of[(pi, k)][2:]] for k in range(n)])
        r = L[p.isl]
        u = (p.mesh.uv - r[:, None, 0:2]) * (s * r[:, None, 4:5])
        dw = r[:, 2] * s * r[:, 4]; dh = r[:, 3] * s * r[:, 4]
        w0, h0 = np.ceil(dw) + 2 * pad + 1, np.ceil(dh) + 2 * pad + 1
        turn = (w0 != r[:, 7]) | (h0 != r[:, 8])
        ut = np.stack([u[..., 1], u[..., 0]], -1)
        u = np.where(turn[:, None, None], ut, u)
        p.uvp = u + r[:, None, 5:7] + pad + 0.5
        p.turned = turn
    print('pack: 섬 %d개, 1단위 %.0f화소, 채움 %.0f%%' % (len(isl), s, used * 100))
    return s

def raster(P, W, H, z=None, eps=0.0, chunk=6_000_000):
    """삼각형 P (n,3,2 화소)을 칠한다. z가 있으면 큰 값이 앞. 결과: 삼각형 번호(-1 빈칸), 무게중심 좌표 둘, 깊이"""
    n = len(P)
    tid = np.full(W * H, -1, np.int32); b0 = np.zeros(W * H, np.float32); b1 = np.zeros(W * H, np.float32)
    zb = np.full(W * H, -1e9, np.float32) if z is not None else None
    lo, hi = P.min(1), P.max(1)
    x0 = np.clip(np.floor(lo[:, 0] - 0.5 - eps), 0, W - 1).astype(np.int64); x1 = np.clip(np.ceil(hi[:, 0] - 0.5 + eps), 0, W - 1).astype(np.int64)
    y0 = np.clip(np.floor(lo[:, 1] - 0.5 - eps), 0, H - 1).astype(np.int64); y1 = np.clip(np.ceil(hi[:, 1] - 0.5 + eps), 0, H - 1).astype(np.int64)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    sz = w * h
    d = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 2, 0] - P[:, 0, 0]) * (P[:, 1, 1] - P[:, 0, 1])
    good = np.where(np.abs(d) > 1e-9)[0]
    cs = np.cumsum(sz[good]); s0 = 0
    while s0 < len(good):
        base = cs[s0 - 1] if s0 else 0
        s1 = max(int(np.searchsorted(cs, base + chunk)), s0 + 1)
        t = good[s0:s1]; s0 = s1
        c = sz[t]; tot = int(c.sum())
        rep = np.repeat(np.arange(len(t)), c)
        loc = np.arange(tot) - np.repeat(np.cumsum(c) - c, c)
        tt = t[rep]
        X = x0[tt] + loc % w[tt]; Y = y0[tt] + loc // w[tt]
        px, py = X + 0.5, Y + 0.5
        A0, A1, A2 = P[tt, 0], P[tt, 1], P[tt, 2]
        D = d[tt]
        l1 = ((px - A0[:, 0]) * (A2[:, 1] - A0[:, 1]) - (A2[:, 0] - A0[:, 0]) * (py - A0[:, 1])) / D
        l2 = ((A1[:, 0] - A0[:, 0]) * (py - A0[:, 1]) - (px - A0[:, 0]) * (A1[:, 1] - A0[:, 1])) / D
        l0 = 1 - l1 - l2
        if eps > 0:
            # 변에서 eps 화소까지는 안쪽으로 친다
            e = lambda a, b: np.linalg.norm(b - a, axis=1)
            ad = np.abs(D)
            m = (l0 * ad >= -eps * e(A1, A2)) & (l1 * ad >= -eps * e(A2, A0)) & (l2 * ad >= -eps * e(A0, A1))
        else: m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        i = (Y * W + X)[m]; tm = tt[m]; l0, l1 = l0[m], l1[m]
        if z is None:
            ins = np.minimum(np.minimum(l0, l1), 1 - l0 - l1)
            if eps > 0:
                # 진짜 안쪽이 바깥으로 넓힌 것을 이긴다
                o = np.argsort(ins, kind='stable'); i, tm, l0, l1, ins = i[o], tm[o], l0[o], l1[o], ins[o]
                old = tid[i] >= 0
                oi = np.minimum(np.minimum(b0[i], b1[i]), 1 - b0[i] - b1[i])
                k = ~old | (ins > oi); i, tm, l0, l1 = i[k], tm[k], l0[k], l1[k]
            tid[i] = tm; b0[i] = l0; b1[i] = l1
        else:
            zz = z[tm, 0] * l0 + z[tm, 1] * l1 + z[tm, 2] * (1 - l0 - l1)
            k = zz > zb[i]; i, tm, l0, l1, zz = i[k], tm[k], l0[k], l1[k], zz[k]
            o = np.argsort(zz, kind='stable'); i, tm, l0, l1, zz = i[o], tm[o], l0[o], l1[o], zz[o]
            zb[i] = zz; tid[i] = tm; b0[i] = l0; b1[i] = l1
    r = (tid.reshape(H, W), b0.reshape(H, W), b1.reshape(H, W))
    return r + ((zb.reshape(H, W),) if z is not None else ())

class Atlas:
    """펼친 그림의 텍셀 묶음. 조각마다 필요한 값만 꺼내 쓴다"""
    def __init__(s, parts, size):
        s.parts, s.size = parts, size
        s.scale = pack(parts, size)
        T, U, off, own = [], [], 0, []
        for i, p in enumerate(parts):
            keep = p.mesh.uv; p.mesh.uv = p.uvp; t, u = tris(p.mesh); p.mesh.uv = keep
            T.append(t + off); U.append(u); own.append(np.full(len(t), i)); p.v0 = off; off += len(p.mesh.v)
        s.T, s.U, s.own = np.vstack(T), np.concatenate(U), np.concatenate(own)
        s.V = np.vstack([p.mesh.v for p in parts])
        s.N = np.vstack([p.mesh.n if p.mesh.n is not None else p.mesh.normals() for p in parts])
        tid, b0, b1 = raster(s.U, size, size, eps=1.2)
        s.ok = tid >= 0
        s.iy, s.ix = np.nonzero(s.ok)
        s.tid = tid[s.ok]; s.b = np.stack([b0[s.ok], b1[s.ok], 1 - b0[s.ok] - b1[s.ok]], 1).astype(np.float32)
        s.part = s.own[s.tid]
        s.order = np.argsort(s.part, kind='stable')
        c = np.bincount(s.part, minlength=len(parts)); e = np.cumsum(c)
        s.rng = [(e[i] - c[i], e[i]) for i in range(len(parts))]
        print('텍셀 %.1fM' % (len(s.tid) / 1e6))
    def sel(s, i): a, b = s.rng[i]; return s.order[a:b]
    def vert(s, sel, X):
        """정점 값을 텍셀로 옮긴다"""
        t = s.T[s.tid[sel]]; b = s.b[sel]
        if X.ndim == 1: return X[t[:, 0]] * b[:, 0] + X[t[:, 1]] * b[:, 1] + X[t[:, 2]] * b[:, 2]
        return X[t[:, 0]] * b[:, :1] + X[t[:, 1]] * b[:, 1:2] + X[t[:, 2]] * b[:, 2:]
    def attr(s, i, sel, name, default=0.0):
        p = s.parts[i]
        a = p.mesh.attr.get(name)
        if a is None: return np.full(len(sel), default, np.float32)
        t = s.T[s.tid[sel]] - p.v0; b = s.b[sel]
        return (a[t[:, 0]] * b[:, 0] + a[t[:, 1]] * b[:, 1] + a[t[:, 2]] * b[:, 2]).astype(np.float32)

def bake_ao(at, size=2048, dist=0.12, samples=48, extra=()):
    """Cycles로 가림 정도를 굽는다. extra: 그림에는 없지만 그늘을 만드는 메시(거울 짝)"""
    sc = bpy.context.scene
    objs = []
    for m in extra: objs.append(to_obj('aoext', m))
    v = at.V; T = at.T; U = at.U / at.size
    me = bpy.data.meshes.new('ao'); me.vertices.add(len(v)); me.loops.add(len(T) * 3); me.polygons.add(len(T))
    me.vertices.foreach_set('co', to_b(v).astype(np.float32).ravel()); me.loops.foreach_set('vertex_index', T.astype(np.int32).ravel())
    me.polygons.foreach_set('loop_start', (np.arange(len(T)) * 3).astype(np.int32))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.astype(np.float32).ravel())
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
    o = bpy.data.objects.new('ao', me); sc.collection.objects.link(o); objs.append(o)
    im = bpy.data.images.new('aoim', size, size, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    mat = bpy.data.materials.new('aomat'); mat.use_nodes = True
    n = mat.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; mat.node_tree.nodes.active = n
    me.materials.append(mat)
    keep = sc.render.engine
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    try:
        pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    except Exception as e: print('GPU 없음', e)
    sc.cycles.samples = samples
    if not sc.world: sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = dist
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    sc.render.bake.margin = 6; sc.render.bake.use_clear = True
    bpy.ops.object.bake(type='AO')
    a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)[..., 0]
    for x in objs:
        d = x.data; bpy.data.objects.remove(x); bpy.data.meshes.remove(d)
    bpy.data.images.remove(im); bpy.data.materials.remove(mat)
    sc.render.engine = keep
    return a       # 줄 0이 v=0 (at의 좌표와 같다)

def sample(img, x, y, wrap=False):
    """화소 좌표로 이중선형 표본"""
    h, w = img.shape[:2]
    x = np.asarray(x, np.float32) - 0.5; y = np.asarray(y, np.float32) - 0.5
    if wrap:
        i = np.floor(x).astype(np.int64); j = np.floor(y).astype(np.int64); fx, fy = x - i, y - j
        i0, i1, j0, j1 = i % w, (i + 1) % w, j % h, (j + 1) % h
    else:
        x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001)
        i0 = x.astype(np.int64); j0 = y.astype(np.int64); fx, fy = x - i0, y - j0; i1, j1 = i0 + 1, j0 + 1
    if img.ndim == 3: fx, fy = fx[:, None], fy[:, None]
    return (img[j0, i0] * (1 - fx) + img[j0, i1] * fx) * (1 - fy) + (img[j1, i0] * (1 - fx) + img[j1, i1] * fx) * fy

def curvature(m):
    """볼록하면 +, 오목하면 - (대략 1/반지름). 같은 자리 정점은 하나로 본다"""
    key = np.round(m.v * 50000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    N = m.n if m.n is not None else m.normals()
    f = inv[m.f]; c = inv.max() + 1
    vv = np.zeros((c, 3)); vv[inv] = m.v; nn = np.zeros((c, 3)); np.add.at(nn, inv, N); nn = norm(nn)
    s = np.zeros(c); w = np.zeros(c)
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        i, j = f[:, a], f[:, b]; k = i != j; i, j = i[k], j[k]
        d = vv[j] - vv[i]; l2 = np.maximum((d * d).sum(1), 1e-12)
        q = ((nn[j] - nn[i]) * d).sum(1) / l2
        for t in (i, j): np.add.at(s, t, q); np.add.at(w, t, 1)
    s = s / np.maximum(w, 1)
    for _ in range(2):          # 한두 번 번지게
        a = np.zeros(c); w = np.zeros(c)
        for x, y in ((0, 1), (1, 2), (2, 3), (3, 0)):
            i, j = f[:, x], f[:, y]; np.add.at(a, i, s[j]); np.add.at(a, j, s[i]); np.add.at(w, i, 1); np.add.at(w, j, 1)
        s = 0.5 * s + 0.5 * a / np.maximum(w, 1)
    return s[inv]

# ───────────────────────── 칠한 모습 보기 ─────────────────────────
def show(at, rgb, mirror=True, name='show', skip=()):
    """칠한 그림을 입힌 물체를 장면에 놓는다 (rgb: at과 같은 좌표, 줄 0이 v=0)"""
    n = rgb.shape[0]
    im = bpy.data.images.new(name + 'im', n, n); im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(np.concatenate([rgb, np.ones((n, n, 1), np.float32)], 2).astype(np.float32).ravel()); im.update()
    mat = bpy.data.materials.new(name + 'mat'); mat.use_nodes = True; nt = mat.node_tree
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t
    objs = []
    for i, p in enumerate(at.parts):
        if p.name in skip: continue
        m = p.mesh.copy(); m.uv = p.uvp / at.size
        for k, q in enumerate([m, m.mirror()] if (p.mirror and mirror) else [m]):
            o = to_obj(p.name + ('_m' if k else ''), q); o.data.materials.clear(); o.data.materials.append(mat); objs.append(o)
    return objs
def bleed(img, ok, n=6):
    """빈 텍셀에 이웃 색을 번지게 해 밉맵에서 이음매가 보이지 않게 한다"""
    a = img.astype(np.float32).copy(); w = ok.astype(np.float32)
    if a.ndim == 2: a = a[..., None]
    for _ in range(n):
        if w.min() > 0: break
        s = np.zeros_like(a); c = np.zeros_like(w); b = a * w[..., None]
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            s += np.roll(b, (dy, dx), (0, 1)); c += np.roll(w, (dy, dx), (0, 1))
        k = (w == 0) & (c > 0); a[k] = s[k] / c[k][:, None]; w[k] = 1
    return a[..., 0] if img.ndim == 2 else a
