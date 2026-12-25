"""표정 그림에서 이목구비만 떼어 얼굴에 붙일 투명 그림을 만든다"""
from kit import *
from scene import load

def cubic(img, x, y):
    """화소 좌표로 매끄럽게 키운 표본 (Catmull-Rom)"""
    h, w = img.shape[:2]
    x = A(x, np.float32) - .5; y = A(y, np.float32) - .5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - i)[..., None], (y - j)[..., None]
    k = lambda t: (-.5 * t + t * t - .5 * t ** 3, 1 - 2.5 * t * t + 1.5 * t ** 3, .5 * t + 2 * t * t - 1.5 * t ** 3, -.5 * t * t + .5 * t ** 3)
    wx, wy = k(fx), k(fy); o = 0
    for b in range(4):
        r = 0
        for a in range(4): r = r + img[np.clip(j + b - 1, 0, h - 1), np.clip(i + a - 1, 0, w - 1)] * wx[a]
        o = o + r * wy[b]
    return o

class Faces:
    """heads: 칸마다 (코 위 가운데 x, 눈동자 가운데 y) 화소. sx, sy: 1단위의 화소. eye: 모델의 눈 자리 (x, y).
    mask: 가운데에서 잰 화소 다각형 (얼굴 윤곽 안쪽). box: 모델에서 그림이 덮는 (x0, y0, x1, y1)"""
    def __init__(s, path, heads, sx, sy, eye, mask, box, cell=(512, 448), cols=4, soft=(.035, .105), warp=None):
        im = load(path)[::-1][..., :3]
        s.box, s.cell, s.cols, s.n = box, cell, cols, len(heads)
        w, h = cell; rows = -(-len(heads) // cols)
        s.img = np.zeros((rows * h, cols * w, 4), np.float32)
        X, Y = np.meshgrid(lerp(box[0], box[2], (np.arange(w) + .5) / w), lerp(box[3], box[1], (np.arange(h) + .5) / h))
        U, V = warp(X, Y) if warp else (X, Y)
        for k, (cx, ey) in enumerate(heads):
            dx, dy = U * sx, (eye[1] - V) * sy
            c = cubic(im, cx + dx, ey + dy)
            p = np.stack([dx.ravel(), dy.ravel()], 1)
            d = seg_dist(p, mask); ins = inside(p, mask); m = (smooth(0, 5, d) * ins).reshape(h, w)
            # 살색: 가림막 안의 가장 흔한 색
            q = c[m > .9]; skin = np.median(q, 0)
            for _ in range(3): skin = np.median(q[np.abs(q - skin).sum(1) < .10], 0)
            e = np.sqrt((((c - skin) * A((1, 1.1, .8))) ** 2).sum(-1))
            a = smooth(soft[0], soft[1], e) * m
            rgb = clamp(skin + (c - skin) / np.maximum(a, .25)[..., None])
            rgb = np.where(a[..., None] > .02, rgb, skin)
            r, o = divmod(k, cols)
            s.img[r * h:(r + 1) * h, o * w:(o + 1) * w] = np.concatenate([rgb, a[..., None]], 2)
        s.skin = skin
    def sample(s, k, x, y):
        """모델 좌표 (x, y)의 k번 표정"""
        w, h = s.cell; r, o = divmod(k, s.cols)
        u = (x - s.box[0]) / (s.box[2] - s.box[0]); v = (s.box[3] - y) / (s.box[3] - s.box[1])
        ok = (u > 0) & (u < 1) & (v > 0) & (v < 1)
        c = cubic(s.img, (o + clamp(u, .002, .998)) * w, (r + clamp(v, .002, .998)) * h)
        c[~ok] = 0
        return clamp(c)
