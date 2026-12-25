"""만든 메시를 Blender로 옮기고, 살펴보는 그림을 뽑는다"""
import math
import numpy as np
import bpy
from kit import *

def reset():
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights, bpy.data.armatures, bpy.data.curves):
        for x in list(c): c.remove(x)

def to_b(v): return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)
def from_b(v): return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)
def col(c):
    c = c.lstrip('#')
    s = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in s]

def to_obj(name, m, color='#bbbbbb', smooth_=True):
    f = m.f
    tri = f[:, 2] == f[:, 3]
    cnt = np.where(tri, 3, 4)
    loops = np.zeros(cnt.sum(), np.int32)
    start = np.r_[0, np.cumsum(cnt)[:-1]]
    for i in range(4):
        ok = i < cnt
        loops[start[ok] + i] = f[ok, i]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(m.v)); me.loops.add(len(loops)); me.polygons.add(len(f))
    me.vertices.foreach_set('co', to_b(m.v).astype(np.float32).ravel())
    me.loops.foreach_set('vertex_index', loops)
    me.polygons.foreach_set('loop_start', start.astype(np.int32))
    if m.uv is not None:
        u = np.zeros((len(loops), 2), np.float32)
        for i in range(4):
            ok = i < cnt
            u[start[ok] + i] = m.uv[ok, i]
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', u.ravel())
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.full(len(f), smooth_))
    if m.n is not None and smooth_: me.normals_split_custom_set_from_vertices(to_b(m.n).astype(np.float32))
    me.validate(clean_customdata=False)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    mat = bpy.data.materials.get('c' + color)
    if not mat:
        mat = bpy.data.materials.new('c' + color)
        mat.diffuse_color = (*col(color), 1)
    me.materials.append(mat)
    return o

def shot(path, views, at=(0, 0.8, 0), size=2.0, w=500, h=700, persp=None, light='STUDIO', color='MATERIAL', cavity=True, outline=True, _alpha=False):
    """views: 정면에서 돌아간 각(도) 또는 (각, 올려본 각). 여러 장을 한 줄로 붙인다"""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = light; sh.color_type = color
    sh.show_cavity = cavity; sh.cavity_type = 'BOTH'; sh.show_object_outline = outline
    sh.show_shadows = False
    sc.display.render_aa = '8'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.film_transparent = _alpha
    sc.view_settings.view_transform = 'Standard'
    if not sc.world: sc.world = bpy.data.worlds.new('w')
    sc.world.color = (0.32, 0.32, 0.34)
    sh.background_type = 'WORLD'
    cam = bpy.data.objects.get('lookcam')
    if not cam:
        cam = bpy.data.objects.new('lookcam', bpy.data.cameras.new('lookcam'))
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'PERSP' if persp else 'ORTHO'
    if persp: cam.data.angle = math.radians(persp)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.ortho_scale = size
    cam.data.clip_end = 100; cam.data.clip_start = 0.01
    from mathutils import Matrix, Vector
    ims = []
    for i, vw in enumerate(views):
        yaw, pit = (vw if isinstance(vw, (tuple, list)) else (vw, 0))
        yaw, pit = math.radians(yaw), math.radians(pit)
        d = A([math.sin(yaw) * math.cos(pit), math.sin(pit), math.cos(yaw) * math.cos(pit)])
        dist = (size / 2 / math.tan(math.radians(persp) / 2)) if persp else 10
        eye = A(at, float) + d * dist
        B = basis(d)
        M = np.eye(4)
        for k in range(3): M[:3, k] = to_b(B[:, k][None])[0]
        M[:3, 3] = to_b(eye[None])[0]
        cam.matrix_world = Matrix(M.tolist())
        sc.render.filepath = path + '.%d.png' % i
        sc.render.image_settings.file_format = 'PNG'
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath)
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
        ims.append(a.reshape(h, w, 4)); bpy.data.images.remove(im)
        import os; os.remove(sc.render.filepath)
    save(path, np.concatenate(ims, 1))

def save(path, a):
    """a: 아래 줄부터 담긴 (h, w, 3|4) 0..1"""
    a = A(a, np.float32)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    if a.shape[2] == 3: a = np.concatenate([a, np.ones(a.shape[:2] + (1,), np.float32)], 2)
    im = bpy.data.images.new('out', a.shape[1], a.shape[0], alpha=True)
    im.pixels.foreach_set(a.ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)
def load(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)

# ───────────────────────── 도면과 겹쳐 보기 ─────────────────────────
class Ref:
    """설정화 한 장면. cx: 몸 가운데의 가로 화소, by: 발바닥 화소(위에서부터), u: 1단위의 화소, yaw: 보는 방향(도)"""
    def __init__(s, path, cx, by, u, yaw, box=None, flip=False):
        s.a = load(path)[::-1]
        if flip: s.a = s.a[:, ::-1]; cx = s.a.shape[1] - cx
        s.cx, s.by, s.u, s.yaw = cx, by, u, math.radians(yaw)
        s.box = box or (0, 0, s.a.shape[1], s.a.shape[0])
        s.h, s.w = s.a.shape[:2]
    def px(s, p):
        """게임 좌표 → 화소(가로, 세로)"""
        x = p[..., 0] * math.cos(s.yaw) - p[..., 2] * math.sin(s.yaw)
        return s.cx + x * s.u, s.by - p[..., 1] * s.u
    def sample(s, X, Y, img=None):
        a = s.a if img is None else img
        X = clamp(A(X) - 0.5, 0, s.w - 1.001); Y = clamp(A(Y) - 0.5, 0, s.h - 1.001)
        i, j = X.astype(int), Y.astype(int)
        fx, fy = (X - i)[..., None], (Y - j)[..., None]
        return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy

def overlay(path, ref, box, zoom=1.0, k=0.5, shaded=True):
    """box: 화소 (x0, y0, x1, y1). 모델을 도면 위에 반투명으로 겹치고 윤곽을 초록으로 긋는다"""
    x0, y0, x1, y1 = box
    w, h = int((x1 - x0) * zoom), int((y1 - y0) * zoom)
    sc = bpy.context.scene
    c = ((x0 + x1) / 2 - ref.cx) / ref.u
    at = A([c * math.cos(ref.yaw), (ref.by - (y0 + y1) / 2) / ref.u, -c * math.sin(ref.yaw)])
    import os
    tmp = path + '.tmp.png'
    shot(tmp, [math.degrees(ref.yaw)], at=at, size=(y1 - y0) / ref.u, w=w, h=h, _alpha=True)
    m = load(tmp)[::-1]; os.remove(tmp)
    X, Y = np.meshgrid(x0 + (np.arange(w) + 0.5) / zoom, y0 + (np.arange(h) + 0.5) / zoom)
    r = ref.sample(X, Y)[..., :3]
    al = m[..., 3:4]
    o = r * (1 - al * k) + m[..., :3] * al * k
    s = al[..., 0] > 0.5
    e = np.zeros_like(s)
    e[1:, :] |= s[1:, :] != s[:-1, :]; e[:, 1:] |= s[:, 1:] != s[:, :-1]
    o[e] = (0.0, 0.9, 0.1)
    save(path, np.concatenate([r, o, m[..., :3] * al + 0.4 * (1 - al)], 1)[::-1])
