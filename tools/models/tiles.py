"""배경 소품의 재료 그림: 벽돌, 나뭇결, 너와, 회벽, 돌, 이끼, 천. 이음매 없이 이어지는 정사각 그림 일곱 장을 먹선 그림체로 그린다.
색은 바탕색에 곱하는 값이다 (화면 값 v → v² × 3배, src/gfx/tiles.ts). blender -b -P tools/models/tiles.py -- <저장할 폴더>, 묶기는 tools/models/tiles.mjs"""
import os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'heroes'))
import numpy as np
from scene import save
S = 1024; F = np.float32; V, U = [q.astype(F) / S for q in np.meshgrid(np.arange(S)[::-1], np.arange(S), indexing='ij')]        # u 오른쪽, v 위쪽
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); mix = lambda a, b, k: a + (b - a) * k
def noise(fx, fy, seed, u=None, v=None):
    """이어지는 값 잡음 (가로 fx칸, 세로 fy칸)"""
    r = np.random.default_rng(seed).random((fy, fx)).astype(F); x, y = (U if u is None else u) * fx, (V if v is None else v) * fy; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    g = lambda jj, ii: r[jj % fy, ii % fx]; return mix(mix(g(j, i), g(j, i + 1), a), mix(g(j + 1, i), g(j + 1, i + 1), a), b)
def fbm(fx, fy, seed, o=4, **k): return sum(noise(fx << i, fy << i, seed + i, **k) * .5 ** i for i in range(o)) / sum(.5 ** i for i in range(o))
def rnd(i, j, k, ni, nj): return np.random.default_rng(k).random((nj, ni)).astype(F)[j % nj, i % ni]
def cells(n, seed, jit=.85, u=None, v=None):
    """이어지는 보로노이: 가장 가까운 점까지의 거리, 둘째와의 차이, 칸 번호, 점에서 본 자리"""
    R = np.random.default_rng(seed).random((n, n, 3)).astype(F); x, y = (U if u is None else u) * n, (V if v is None else v) * n; i, j = np.floor(x).astype(int), np.floor(y).astype(int); d1 = np.full_like(x, 9); d2 = d1.copy(); w = d1.copy(); px = d1.copy(); py = d1.copy()
    for b in (-1, 0, 1):
        for a in (-1, 0, 1):
            q = R[(j + b) % n, (i + a) % n]; dx, dy = x - (i + a + .5 + (q[..., 0] - .5) * jit), y - (j + b + .5 + (q[..., 1] - .5) * jit); d = np.hypot(dx, dy); m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); w = np.where(m, q[..., 2], w); px = np.where(m, dx, px); py = np.where(m, dy, py)
    return d1, d2 - d1, w, px, py
def strokes(n, seed, ang, L, W, keep=.5):
    """짧은 붓 자국 (n×n개). 0..1"""
    out = np.zeros_like(U); g = np.random.default_rng(seed)
    for _ in range(int(n * n * keep)):
        x, y, a, l = g.random(), g.random(), ang + g.normal() * .22, L * (.5 + g.random()); dx, dy = (U - x + .5) % 1 - .5, (V - y + .5) % 1 - .5; p, q = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a); t = np.clip(np.abs(p) / l, 0, 1); out = np.maximum(out, ss(1, .3, np.abs(q) / (W * np.sqrt(1 - t * t) + 1e-5)) * (t < 1))
    return out
def done(k, rgb, name, out):
    """평균을 1로 맞추고 저장한다"""
    rgb = np.clip(np.stack(np.broadcast_arrays(*rgb), -1), .03, 3).astype(F); m = rgb.mean((0, 1)); print('%-7s mean %s' % (name, np.round(m, 2))); rgb = np.clip(rgb / m.mean(), 0, 3); save('%s/%d_%s.png' % (out, k, name), np.concatenate([np.sqrt(rgb / 3), np.ones((S, S, 1), F)], 2))

def brick():
    """2m: 벽돌 여덟 장 × 스무 줄"""
    x, y = U * 8 + (fbm(5, 9, 1, 3) - .5) * .13, V * 20 + (fbm(9, 5, 2, 3) - .5) * .34; j = np.floor(y).astype(int); x = x + .5 * (j % 2); i = np.floor(x).astype(int); q = lambda k: rnd(i, j, k, 8, 20)
    ax, ay = (x - i - .5) * 128, (y - j - .5) * 51.2; ax, ay = ax + (q(1) - .5) * 5, ay + (q(2) - .5) * 3 + ax * (q(3) - .5) * .04; hx, hy, r = 58.5 - q(4) * 3, 21.0 - q(5) * 2, 6; dx, dy = np.abs(ax) - hx + r, np.abs(ay) - hy + r; d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r + (fbm(40, 40, 7, 2) - .5) * 4
    t = .80 + .42 * q(10); t = np.where(q(11) < .10, t * .60, t); t = np.where(q(12) > .93, t * 1.32, t); w = (q(13) - .5) * .22; br = np.stack([t * (1 + w), t * (1 - w * .3), t * (1 - w)])
    g = fbm(10, 60, 20, 3) - .5; br = br * (1 + .36 * g) * (1 + .16 * (np.round(fbm(12, 12, 24, 3) * 5) / 5 - .5)); br = br * (1 + .30 * ss(-10, -3, d) * ss(4, 14, ay) - .34 * ss(-12, -2, d) * ss(-6, -16, ay))
    mo = np.stack([.70, 1.02, 1.22])[:, None, None] * (.80 + .4 * fbm(24, 24, 30, 3)) * (1 - .45 * ss(6, 0, d) * ss(4, -10, ay)); k = ss(.6, -.6, d); c = mo * (1 - k) + br * k
    e = noise(26, 26, 40); line = ss(2.0 + 1.6 * noise(17, 17, 41), .5, np.abs(d + .4)) * ss(.20, .42, e); cr = ss(.012, .004, np.abs(fbm(5, 5, 50, 4) - .5)) * (rnd(i, j, 51, 8, 20) > .72) * k; pit = ss(.13, .08, cells(56, 60)[0]) * (cells(56, 60)[2] > .80) * k
    return c * (1 - .80 * line) * (1 - .62 * cr) * (1 - .5 * pit)
def wood():
    """1.2m: 결은 세로. 굵은 결, 가는 먹선, 옹이"""
    kn = [(.23, .30, .030), (.74, .78, .024), (.52, .06, .018)]; x = U + (fbm(3, 2, 101, 3) - .5) * .085; pull = 0
    for a, b, r in kn: dx, dy = (U - a + .5) % 1 - .5, (V - b + .5) % 1 - .5; f = np.exp(-(dx / (r * 2.6)) ** 2 - (dy / (r * 5)) ** 2); x = x + np.sign(dx) * f * r * .9 * (1 - np.exp(-(dx / r) ** 2)); pull = np.maximum(pull, np.exp(-((dx / r) ** 2 + (dy / (r * 1.7)) ** 2) * 1.2))
    x = np.mod(x, 1); tone = noise(22, 2, 110, u=x) * .6 + noise(60, 3, 111, u=x) * .4; t = .80 + .42 * np.round(tone * 6) / 6 + .10 * (noise(180, 5, 112, u=x) - .5)
    ln = np.zeros_like(U)
    for n, s, w, lo in ((26, 120, .020, .44), (60, 121, .030, .56)):
        h = noise(n, 1, s, u=x, v=V * 0); z = np.abs((x * n + (h - .5) * .8) % 1 - .5) / n; ln = np.maximum(ln, ss(w / n * 1.6, w / n * .4, z) * ss(lo, lo + .16, noise(n, 7, s + 5, u=x)) * (.55 + .45 * noise(n, 11, s + 7, u=x)))
    k = ss(.45, .95, pull); ring = ss(.45, .9, np.sin(pull * 26)) * ss(.12, .4, pull); c = t * (1 - .72 * ln) * (1 - .55 * k) * (1 - .45 * ring); w = (noise(9, 2, 130, u=x) - .5) * .14; return [c * (1 + w), c, c * (1 - w)]
def slate():
    """너와 여덟 장 × 네 줄 (한 칸이 한 장). v 아래가 처마 쪽"""
    x, y = U * 8, V * 4; i, j = np.floor(x).astype(int), np.floor(y).astype(int); q = lambda k: rnd(i, j, k, 8, 4); lx, ly = x - i + (noise(24, 24, 200) - .5) * .05, y - j + (fbm(16, 8, 201, 3) - .5) * .06; t = .74 + .50 * q(210); w = (q(211) - .5) * .18
    g = np.round(fbm(12, 20, 212, 4) * 6) / 6; c = t * (.88 + .24 * g) * (1 + .20 * ss(.30, .04, ly) - .22 * ss(.55, 1, ly)); gap = np.minimum(lx, 1 - lx) * 128; line = ss(3.6 + 2 * noise(20, 20, 220), 1.0, gap); low = ss(.085, .02, ly + (fbm(34, 16, 221, 3) - .5) * .09); chip = ss(.02, .0, ly - .13 * (q(230) > .72) * ss(.26, .0, np.abs(lx - .2 - .6 * q(231)) + (fbm(48, 24, 232, 3) - .5) * .22))
    st = strokes(16, 240, 1.45, .035, .0016, .6); c = c * (1 - .78 * line) * (1 - .55 * low) * (1 - .7 * chip) * (1 - .45 * st); return [c * (1 + w), c, c * (1 - w * .6)]
def plaster():
    """2m 회벽: 흙손 자국, 얼룩, 가는 금"""
    b = np.round((fbm(5, 5, 300, 5) * .7 + fbm(14, 9, 306, 3) * .3) * 9) / 9; c = 1 + .34 * (b - .5); tr = strokes(13, 310, .5, .055, .010, .8) * .07 + strokes(12, 311, 2.4, .045, .008, .6) * -.08; c = c + tr; z = np.abs(fbm(3, 3, 320, 5) - .5); cr = ss(.0075, .002, z) * ss(.50, .62, noise(5, 5, 321)); sp = cells(40, 330); pit = ss(.12, .06, sp[0]) * (sp[2] > .90); stain = ss(.56, .74, fbm(4, 3, 340, 4))
    c = c * (1 - .60 * cr) * (1 - .4 * pit) * (1 - .14 * stain); return [c * (1 - .02 * stain), c * (1 - .05 * stain), c * (1 - .14 * stain)]
def stone():
    """1.2m 다듬은 돌: 정 자국, 이 빠진 자리, 금"""
    b = np.round(fbm(6, 6, 400, 5) * 8) / 8; c = .92 + .62 * (b - .5); st = np.maximum(strokes(15, 410, .9, .026, .0022, .8), strokes(9, 411, 2.2, .020, .0020, .8)); sp = cells(30, 420); pit = ss(.24, .16, sp[0] + (noise(90, 90, 421) - .5) * .12) * (sp[2] > .74); lip = ss(.36, .22, sp[0]) * (sp[2] > .74) * (sp[4] < 0); z = np.abs(fbm(3, 3, 430, 5) - .5); cr = ss(.010, .003, z) * ss(.46, .58, noise(4, 4, 431)); gr = (noise(340, 340, 440) - .5) * .16
    c = (c + gr) * (1 + .22 * lip) * (1 - .52 * st) * (1 - .62 * pit) * (1 - .74 * cr); w = (fbm(3, 3, 450, 3) - .5) * .30; return [c * (1 + w), c, c * (1 - w)]
def moss():
    """1m 이끼: 겹쳐 난 잎 다발"""
    u, v = U + (fbm(6, 6, 500, 3) - .5) * .03, V + (fbm(6, 6, 503, 3) - .5) * .03; hill = fbm(5, 5, 510, 4); c = .55 + .75 * np.round(hill * 7) / 7; r = g = b = c
    for n, s, a in ((15, 520, .55), (27, 521, .75), (44, 522, .85)):
        d, e, w, px, py = cells(n, s, .95, u=u, v=v); k = ss(.52, .46, d + (noise(n * 3, n * 3, s + 9) - .5) * .16) * (w > .32); lit = ss(-.25, .32, py - px * .3 + (w - .5) * .3); t = (.52 + .95 * hill) * (.66 + .62 * np.round(lit * 3) / 3); rim = ss(.05, .0, np.abs(d - .47)) * k * ss(.1, -.2, py); y = .30 * (w - .3)
        t = t * (1 - .70 * rim); r, g, b = (mix(q, t * z, k * a) for q, z in ((r, 1 + y * 1.4), (g, 1 + y * .5), (b, 1 - y)))
    return [r, g, b]
def canvas():
    """2m 천: 올, 접힌 결, 얼룩"""
    we = (np.sin(U * np.pi * 2 * 170) * .5 + np.sin(V * np.pi * 2 * 170) * .5) * .045; f = np.round(fbm(4, 7, 600, 4) * 8) / 8; c = 1 + .22 * (f - .5) + we; st = ss(.60, .78, fbm(5, 5, 620, 4)); c = c * (1 - .13 * st); return [c, c * (1 - .03 * st), c * (1 - .08 * st)]
if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]
    for k, f in enumerate((brick, wood, slate, plaster, stone, moss, canvas)): done(k, f(), f.__name__, out)
