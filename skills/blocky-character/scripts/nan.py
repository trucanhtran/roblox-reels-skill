"""Nặn tóc trong Blender. Chạy: blender -b --factory-startup -P kenh/blender/toc_bin.py
Cách làm: vẽ đường đi từng mảng trên mặt đầu -> tạo khối -> hòa liền (voxel remesh) -> làm mịn -> khắc vài rãnh theo dòng tóc.
Tọa độ đầu: deg quanh đầu (0 = mặt, 90 = bên trái nhân vật), s từ đỉnh (0) qua ngang tai (1) xuống cằm (~1.9), off = cách da đầu. Trục Blender: x phải, y ra sau, z lên.
"""
import bpy, bmesh, math, os, numpy as np
from mathutils import kdtree
EQ, NN, R = .7, 2.5, np.array([.7, .665, .71])

class Head:
    def __init__(s, crown=(0, -.12)): s.crown, s.V, s.F, s.n, s.grooves, s.fine = crown, [], [], 0, [], []
    def at(self, deg, s, off):
        deg, s, off = np.broadcast_arrays(np.asarray(deg, float), np.asarray(s, float), np.asarray(off, float)); th = np.radians(deg); ph = np.clip(s, 0, 1) * np.pi / 2; h = np.sin(ph); a, b, c = h * np.sin(th), np.cos(ph), h * np.cos(th)
        k = (np.abs(a) ** NN + np.abs(b) ** NN + np.abs(c) ** NN) ** (-1 / NN); low = np.maximum(0, s - 1); f = (1 - ph / (np.pi / 2)) ** 2; tk = 1 - .2 * np.maximum(0, low - .55) ** 1.5
        x = a * k * (R[0] + off) * tk + self.crown[0] * f; y = EQ + b * k * (R[1] + off) - low * .8 + .13 * np.cos(ph) ** 2.5; z = c * k * (R[2] + off) * tk + self.crown[1] * f
        return np.stack([x, -z, y], -1)
    def nor(self, deg, s):
        q = np.maximum(.05, s); a = self.at(deg + 3, q, 0) - self.at(deg - 3, q, 0); b = self.at(deg, q + .02, 0) - self.at(deg, q - .02, 0); n = np.cross(b, a); p = self.at(deg, s, 0); c = np.stack([0 * p[..., 0], 0 * p[..., 0], EQ - np.maximum(0, s - 1) * .8], -1)
        n *= np.sign(np.sum(n * (p - c), -1, keepdims=True)); return n / np.linalg.norm(n, axis=-1, keepdims=True)
    def add(self, V, F): self.V.append(V); self.F += [tuple(i + self.n for i in f) for f in F]; self.n += len(V)
    def sweep(self, P, N, w, d, root=.5, peak=.45, tip=.85, cuts=(), depth=.02, kind="plate", ridge=.15, leaf=2.0, fine=False):
        n, M = len(P), 40; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = N - T * np.sum(N * T, 1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True); S = np.cross(T, N); t = np.linspace(0, 1, n)
        q = np.where(t < peak, root + (1 - root) * np.sin(t / peak * np.pi / 2), 1 - (np.maximum(0, t - peak) / (1 - peak)) ** leaf); q = np.maximum(q, .012)
        a = np.arange(M) / M * 2 * np.pi; x, y = np.cos(a), np.sin(a); ax = np.abs(x); r = ridge
        top = {"plate": .62 * np.minimum(1, (1 - ax) * 3.2) + .38 * np.clip(1 - np.abs(x - r) / (1 + np.abs(r)), 0, 1), "blade": np.clip(1 - np.abs(x - r) / (1 - r * np.sign(x - r)), 0, 1), "soft": np.abs(y) ** 1.1}[kind]
        h = np.where(y > 0, top, -np.minimum(.5, (1 - ax) * 1.6))
        W, D = w * q, d * np.minimum(1, q ** .75 * 1.05)
        V = P[:, None] + S[:, None] * (x[None, :, None] * W[:, None, None]) + N[:, None] * (h[None, :, None] * D[:, None, None])
        F = [(i * M + j, (i + 1) * M + j, (i + 1) * M + (j + 1) % M, i * M + (j + 1) % M) for i in range(n - 1) for j in range(M)] + [tuple(range(M)), tuple(range((n - 1) * M, n * M))[::-1]]
        
        if fine: self.fine.append((V.reshape(-1, 3), F)); return  # sợi mảnh để riêng, không hòa, cho cạnh mượt
        self.add(V.reshape(-1, 3), F)
        for u, t0, t1 in cuts:  # khắc rãnh: vị trí ngang u (-1..1), từ t0 tới t1 dọc mảng
            m = (t >= t0) & (t <= t1); g = P[m] + S[m] * (u * W[m])[:, None] + N[m] * (D[m] * (.62 * min(1, (1 - abs(u)) * 3.2) + .38 * max(0, 1 - abs(u - ridge))))[:, None]; v = (t[m] - t0) / (t1 - t0); vv = np.linspace(v[0], v[-1], len(g) * 9); g = np.stack([np.interp(vv, v, g[:, c]) for c in range(3)], -1); self.grooves.append((g, depth * np.sin(np.pi * np.clip(vv, 0, 1)) ** .8))
    def curve(self, path, n=60):
        p = np.array([[a, s, f] for a, s, f in path], float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []; m = len(p) - 3
        for u in np.linspace(0, m, n): i = min(int(u), m - 1); t = u - i; a, b, c, d = p[i:i + 4]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        return np.array(out)
    def lock(self, path, w, d=.1, **k): c = self.curve(path); s = np.maximum(.004, c[:, 1]); self.sweep(self.at(c[:, 0], s, c[:, 2]), self.nor(c[:, 0], s), w, d, **k)
    def free(self, pts, away, w, d, **k):
        P = self.curve(pts); n = P[0] - np.array(away, float); N = []
        for t in np.gradient(P, axis=0): t = t / np.linalg.norm(t); n = n - t * n.dot(t); n /= np.linalg.norm(n); N.append(n.copy())
        self.sweep(P, np.array(N), w, d, **k)
    def cap(self, edge, thick=.05, inner=-.2):
        A, B = 144, 40; d = np.arange(A) * 360 / A; ks = sorted(edge); xs = np.array([k[0] for k in ks] ); ys = np.array([k[1] for k in ks]); e = np.interp(d, np.r_[xs - 360, xs, xs + 360], np.r_[ys, ys, ys]); e = sum(np.roll(e, i) for i in range(-4, 5)) / 9
        u = np.linspace(.01, 1, B)[:, None]; s = u * e; z = np.clip((s / e - .55) / .45, 0, 1); o = thick - (thick - inner) * z * z * (3 - 2 * z); out, inn = self.at(d[None], s, o), self.at(d[None], s, inner - .02)
        V = np.concatenate([out.reshape(-1, 3), inn.reshape(-1, 3)]); K = A * B; F = []
        for i in range(B - 1):
            for j in range(A): j2 = (j + 1) % A; a, b, c, g = i * A + j, i * A + j2, (i + 1) * A + j2, (i + 1) * A + j; F += [(a, g, c, b), (K + a, K + b, K + c, K + g)]
        L = (B - 1) * A
        for j in range(A): j2 = (j + 1) % A; F.append((L + j, K + L + j, K + L + j2, L + j2))
        F += [tuple(range(A)), tuple(range(K, K + A))[::-1]]; self.add(V, F)
    def ball(self, c, r, n=28):
        V, F = [], []
        for i in range(n + 1):
            for j in range(2 * n): p, t = math.pi * max(.02, min(n - .02, i)) / n, math.pi * j / n; V.append((c[0] + r[0] * math.sin(p) * math.cos(t), c[1] + r[1] * math.sin(p) * math.sin(t), c[2] + r[2] * math.cos(p)))
        for i in range(n):
            for j in range(2 * n): a, b = i * 2 * n + j, i * 2 * n + (j + 1) % (2 * n); F.append((a, a + 2 * n, b + 2 * n, b))
        F += [tuple(range(2 * n))[::-1], tuple(range(n * 2 * n, (n + 1) * 2 * n))]; self.add(np.array(V), F)
    def build(self, name, voxel=.011, smooth=6, gw=.016):
        me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(self.V).tolist(), [], self.F); me.validate(); bm = bmesh.new(); bm.from_mesh(me)
        seen = set()  # mỗi mảng tự hướng mặt ra ngoài, để remesh hòa đúng
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
        r = o.modifiers.new("hoa", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; r.use_smooth_shade = True; m = o.modifiers.new("min", "SMOOTH"); m.factor = .5; m.iterations = smooth
        dg = bpy.context.evaluated_depsgraph_get(); e = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = e
        n = len(e.vertices); co = np.empty(n * 3); no = np.empty(n * 3); e.vertices.foreach_get("co", co); e.vertices.foreach_get("normal", no); co, no = co.reshape(-1, 3), no.reshape(-1, 3)
        if self.grooves:
            G = np.concatenate([g for g, _ in self.grooves]); Q = np.concatenate([q for _, q in self.grooves]); kd = kdtree.KDTree(len(G)); [kd.insert(p, i) for i, p in enumerate(G)]; kd.balance(); dz = np.zeros(n)
            for i in range(n):
                p, j, dist = kd.find(co[i])
                if dist < gw * 3.2: dz[i] = Q[j] * math.exp(-(dist / gw) ** 2)
            co -= no * dz[:, None]
        e.vertices.foreach_set("co", co.ravel()); e.update(); s = o.modifiers.new("min2", "SMOOTH"); s.factor = .4; s.iterations = 2; e.polygons.foreach_set("use_smooth", [True] * len(e.polygons))
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="min2")
        for V, F in self.fine:
            m = bpy.data.meshes.new("soi"); m.from_pydata(V.tolist(), [], F); b = bmesh.new(); b.from_mesh(m); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(m); b.free(); m.polygons.foreach_set("use_smooth", [True] * len(m.polygons)); q = bpy.data.objects.new("soi", m); bpy.context.collection.objects.link(q); q.select_set(True)
        o.select_set(True); bpy.ops.object.join(); return o

def mat(name, col, rough): m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; return m
def head():
    bpy.ops.mesh.primitive_cube_add(size=1.25, location=(0, 0, .625)); h = bpy.context.object; b = h.modifiers.new("b", "BEVEL"); b.width = .3; b.segments = 10; h.data.materials.append(mat("da", (.8, .78, .76), .6)); [setattr(p, "use_smooth", True) for p in h.data.polygons]; return h
def eyes(h):
    """mắt tạm, chỉ để xem mái có che mắt không"""
    for q in (-1, 1):
        for r, y, m in ((.215, -.622, mat("vien", (.01, .01, .01), .6)), (.185, -.628, mat("trang", (.95, .95, .95), .4)), (.085, -.634, mat("den", (.01, .01, .01), .3))):
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=.012, vertices=64, location=(q * .225 - (q * .02 if r < .1 else 0), y, .64), rotation=(math.pi / 2, 0, 0)); e = bpy.context.object; e.data.materials.append(m); e.name = "mat"
def render(hair, h, path, views=((0, 0), (52, 0), (180, 0), (-90, 0)), cols=2, res=(1500, 1336), samples=28, hair_col=(.27, .27, .28), head_col=(.86, .66, .52), tilt=4, cao=2.45):
    hair.data.materials.clear(); hair.data.materials.append(mat("dat", hair_col, .4)); h.data.materials.clear(); h.data.materials.append(mat("da2", head_col, .9)); sc = bpy.context.scene; W, H = 2.75 * cao / 2.45, cao; k = len(views); rows = math.ceil(k / cols)
    for i, (v, _) in enumerate(views):
        p = bpy.data.objects.new(f"g{i}", None); sc.collection.objects.link(p); p.location = ((i % cols - (cols - 1) / 2) * W, 0, ((rows - 1) / 2 - i // cols) * H); p.rotation_euler = (math.radians(tilt), 0, math.radians(-v)); p.rotation_mode = "ZXY"
        for o in (hair, h, *[x for x in list(sc.objects) if x.name.startswith("mat") and not x.parent]): c = o.copy(); sc.collection.objects.link(c); c.parent = p
    hair.hide_render = h.hide_render = True
    for x in sc.objects:
        if x.name.startswith("mat") and not x.parent: x.hide_render = True
    def sun(rot, e, ang, col=(1, 1, 1)): l = bpy.data.lights.new("s", "SUN"); l.energy = e; l.angle = math.radians(ang); l.color = col; o = bpy.data.objects.new("s", l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
    sun((48, 0, -32), 3.4, 12, (1, .97, .92)); sun((62, 0, 55), .8, 30, (.85, .92, 1)); sun((-62, 0, 20), 2.2, 10)
    w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.15, .16, .17, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.1
    if os.environ.get('NHAP'): res, samples = (840, 748), 10
    cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = max(W * cols, H * rows * res[0] / res[1]); co = bpy.data.objects.new("c", cam); co.location = (0, -30, .92 - (cao - 2.45) * .5); co.rotation_euler = (math.radians(90), 0, 0); sc.collection.objects.link(co); sc.camera = co
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = res; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "JPEG"; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
