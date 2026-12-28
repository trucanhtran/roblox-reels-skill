"""Vẽ texture quần áo (màu + normal map) bằng numpy trên khung trải phẳng của một hình hộp.
Khung: F (trước) | R (+x) | B (sau) | L (-x) xếp ngang, T (nắp trên) nằm trên F. Đơn vị là stud."""
import bpy, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PPS = 400
srgb = lambda c: np.where(c < .0031, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
_t = {}
def scan(name):  # ảnh vải xám, chuẩn hóa về trung bình 0, lệch chuẩn 1
    if name not in _t:
        im = bpy.data.images.load(os.path.join(HERE, "texture", name)); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., 0]; bpy.data.images.remove(im); _t[name] = (a - a.mean()) / a.std()
    return _t[name]
def noise(shape, sy, sx, seed):  # nhiễu mượt lặp được; sy, sx = cỡ đốm (px)
    r = np.random.default_rng(seed).standard_normal(shape); fy, fx = np.fft.fftfreq(shape[0])[:, None], np.fft.rfftfreq(shape[1])[None]
    n = np.fft.irfft2(np.fft.rfft2(r) * np.exp(-2 * (np.pi * np.pi) * ((fy * sy) ** 2 + (fx * sx) ** 2)), s=shape); return (n / n.std()).astype(np.float32)
def image(name, rgb, data=False):
    h, w = rgb.shape[:2]; im = bpy.data.images.new(name, w, h); p = np.ones((h, w, 4), np.float32); p[..., :3] = np.clip(rgb, 0, 1)
    if data: im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(p.ravel()); im.pack(); return im
def normal(H, pps, k=1):
    gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * pps / 2 * k; gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * pps / 2 * k; n = np.stack([-gx, -gy, np.ones_like(H)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
def material(name, rgb, nor, rough=.88, spec=.15):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec
    c = nt.nodes.new("ShaderNodeTexImage"); c.image = image(name + "_mau", rgb); n = nt.nodes.new("ShaderNodeTexImage"); n.image = image(name + "_nor", nor, True); nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(c.outputs[0], b.inputs["Base Color"]); nt.links.new(n.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"]); return m
RAMP = np.array([(0, .006, .009, .019), (.25, .013, .023, .052), (.5, .035, .072, .150), (.75, .125, .205, .335), (1, .40, .50, .62)])  # chàm đậm -> bạc

class Denim:
    def __init__(s, box, seed=0):
        s.box = x0, x1, y0, y1, z0, z1 = box; s.dx, s.dy, s.dz = x1 - x0, y1 - y0, z1 - z0; s.W, s.Hh = 2 * (s.dx + s.dy), s.dz + s.dy; s.shape = (int(s.Hh * PPS), int(s.W * PPS)); s.off = dict(F=s.dx / 2, R=s.dx + s.dy / 2, B=s.dx * 1.5 + s.dy, L=2 * s.dx + 1.5 * s.dy)
        s.F = np.zeros(s.shape, np.float32); s.H = np.zeros(s.shape, np.float32); s.S = np.zeros(s.shape, np.float32); s.seed = seed; s.u = (np.arange(s.shape[1]) + .5) / PPS; s.v = (np.arange(s.shape[0]) + .5) / PPS
    def pos(s):  # tọa độ 3D và pháp tuyến của từng điểm trên bốn mặt bên
        x0, x1, y0, y1, z0, z1 = s.box; u = s.u; e = [s.dx, s.dx + s.dy, 2 * s.dx + s.dy]; f, r, b = u < e[0], (u >= e[0]) & (u < e[1]), (u >= e[1]) & (u < e[2]); x = np.where(f, x0 + u, np.where(r, x1, np.where(b, x1 - (u - e[1]), x0))); y = np.where(f, y0, np.where(r, y0 + u - e[0], np.where(b, y1, y1 - (u - e[2]))))
        return x, y, np.where(r, 1, np.where(f | b, 0, -1)), np.where(f, -1, np.where(b, 1, 0))
    def fold(s, fn, k=9.):  # nếp gấp: sống nếp bạc màu, khe nếp đậm
        x, y, nx, ny = s.pos(); n = int(s.dz * PPS); X, Z = np.meshgrid(x, s.v[:n] + s.box[4]); P = np.stack([X, np.broadcast_to(y, X.shape), Z], -1).reshape(-1, 3); N = np.stack([np.broadcast_to(nx, X.shape), np.broadcast_to(ny, X.shape), 0 * X], -1).reshape(-1, 3); s.F[:n] += k * fn(P, N).reshape(X.shape).astype(np.float32)
    def blob(s, pan, a, z, ra, rz, k): s.F += k * np.exp(-((s.u - s.off[pan] - a) / ra) ** 2)[None] * np.exp(-((s.v - z) / rz) ** 2)[:, None]
    def seam(s, pan, pts, dbl=.035, groove=True, wear=.13, w=.0065, thread=True):
        """đường may: rãnh nối, vải nhăn bạc hai bên, chỉ cam đứt đoạn (dbl = khoảng cách hai hàng chỉ, 0 = một hàng)"""
        P = np.array(pts, float) + [s.off[pan], 0]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = np.arange(0, L[-1], .01); Q = np.stack([np.interp(T, L, P[:, i]) for i in (0, 1)], -1); D = np.gradient(Q, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-9; Nn = np.stack([-D[:, 1], D[:, 0]], 1)
        m = .12; i0, i1 = [int(np.clip(v * PPS, 0, s.shape[1])) for v in (Q[:, 0].min() - m, Q[:, 0].max() + m)]; j0, j1 = [int(np.clip(v * PPS, 0, s.shape[0])) for v in (Q[:, 1].min() - m, Q[:, 1].max() + m)]
        d = np.full((j1 - j0, i1 - i0), 9., np.float32); U, V = np.meshgrid(s.u[i0:i1], s.v[j0:j1])
        for a, b in zip(P[:-1], P[1:]): e = b - a; t = np.clip(((U - a[0]) * e[0] + (V - a[1]) * e[1]) / (e @ e + 1e-12), 0, 1); d = np.minimum(d, np.hypot(U - a[0] - t * e[0], V - a[1] - t * e[1]))
        pk = noise(s.shape, 7, 7, s.seed + 5)[j0:j1, i0:i1]; s.F[j0:j1, i0:i1] += wear * np.exp(-(d / .045) ** 2) * (.55 + .6 * pk); s.H[j0:j1, i0:i1] += .004 * np.exp(-(d / .05) ** 2) * (1 + .5 * pk)
        if groove: g = np.exp(-(d / .006) ** 2); s.F[j0:j1, i0:i1] -= .3 * g; s.H[j0:j1, i0:i1] -= .008 * g
        if thread:
            for o in ((dbl / 2 + .008, -dbl / 2 - .008) if dbl else (.02,)):
                for t in np.arange(.01, L[-1] - .02, .042):
                    k = int(t / .01); a, b = Q[k] + Nn[k] * o, Q[min(k + 2, len(Q) - 1)] + Nn[min(k + 2, len(Q) - 1)] * o; c0, c1, r0, r1 = int((min(a[0], b[0]) - .02) * PPS), int((max(a[0], b[0]) + .02) * PPS), int((min(a[1], b[1]) - .02) * PPS), int((max(a[1], b[1]) + .02) * PPS)
                    c0, r0 = max(c0, 0), max(r0, 0); uu, vv = np.meshgrid(s.u[c0:c1], s.v[r0:r1])
                    if not uu.size: continue
                    e = b - a; q = np.clip(((uu - a[0]) * e[0] + (vv - a[1]) * e[1]) / (e @ e + 1e-12), 0, 1); dd = np.hypot(uu - a[0] - q * e[0], vv - a[1] - q * e[1]); s.S[r0:r1, c0:c1] = np.maximum(s.S[r0:r1, c0:c1], np.clip((w - dd) * PPS + .5, 0, 1))
    def ring(s, z, **k): [s.seam(p, [(-w / 2, z), (w / 2, z)], **k) for p, w in (("F", s.dx), ("R", s.dy), ("B", s.dx), ("L", s.dy))]
    def finish(s, name, base, thread=(.50, .235, .065)):
        sh = s.shape; F = s.F + base; q = s.seed; F += .055 * noise(sh, 90, 60, q + 1) + .018 * noise(sh, 38, 5, q + 2) + .018 * noise(sh, 45, 1.6, q + 3)  # vết giặt, sọc dọc
        for e in (0, s.dx, s.dx + s.dy, 2 * s.dx + s.dy, s.W): F += .13 * np.exp(-((s.u - e) / .035) ** 2)[None] * (.7 + .4 * noise(sh, 14, 6, q + 4))
        tw = scan("vai_cheo.jpg"); tw = np.tile(tw, (sh[0] // tw.shape[0] + 1, sh[1] // tw.shape[1] + 1))[:sh[0], :sh[1]]; F = np.clip(F + .085 * tw, 0, 1); rgb = np.stack([np.interp(F, RAMP[:, 0], RAMP[:, i]) for i in (1, 2, 3)], -1); S = s.S[..., None] * .92; rgb = rgb * (1 - S) + np.array(thread) * (.85 + .1 * tw[..., None]) * S
        return material(name, srgb(rgb), normal(s.H + .0011 * tw + .006 * s.S, PPS))
def knit(name, col, k=.3):  # vải thun hoodie, lặp ô 2.4 stud
    t = scan("vai_thun.jpg"); return material(name, srgb(np.clip(np.array(col) * (1 + k * t[..., None]), 0, 1)), normal(.0011 * t, t.shape[0] / 2.4), .92, .12)
def boxuv(o, scale=1 / 2.4):  # gán UV theo hướng mặt cho vải lặp
    me = o.data; me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); ul = me.uv_layers["UVMap"].data
    for p in me.polygons:
        n = p.normal; k = max(range(3), key=lambda i: abs(n[i])); a, b = [(1, 2), (0, 2), (0, 1)][k]
        for li in p.loop_indices: v = me.vertices[me.loops[li].vertex_index].co; ul[li].uv = (v[a] * scale, v[b] * scale)
def frontuv(o, d):  # chi tiết nhỏ ở mặt trước: chiếu thẳng xuống khung F
    me = o.data; me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); ul = me.uv_layers["UVMap"].data
    for l in me.loops: v = me.vertices[l.vertex_index].co; ul[l.index].uv = ((v.x - d.box[0]) / d.W, (v.z - d.box[4]) / d.Hh)
