"""Nhân vật R6 hoodie đen, bản 2: tóc là các lọn lá trơn dựng riêng (không voxel), khối bo mịn, quần có nếp gấp thật. Chạy: blender -b --factory-startup -P kenh/blender/hoodie_den_v2.py   (NHAP=1 để xem nháp)
Đơn vị: 1 = 1 stud. Chân z=0, mặt nhìn về -y. Tay chân đầu gắn vào khớp (empty khop_*) để diễn hoạt.
px(): đổi tọa độ điểm ảnh của ảnh mẫu 648x938 sang tọa độ quanh cằm."""
import sys, os, bpy, bmesh, math, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from nan import Head
bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time(); NHAP = bool(os.environ.get("NHAP")); C = bpy.context
LEG, TOR = 2.41, 2.17; ZT = LEG + TOR; SK = (.74, .48, .315)
px = lambda x, y: ((x - 318) / 126.5, (320 - y) / 126.5)

# ---------- vật liệu ----------
def mat(name, col, rough, bump=0, scale=60, mottle=0, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec
    if bump or mottle: tc = nt.nodes.new("ShaderNodeTexCoord")
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 4; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .02
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    if mottle:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 7; n.inputs["Detail"].default_value = 9; r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .75
        r.color_ramp.elements[0].color = (*[c * (1 - mottle) for c in col], 1); r.color_ramp.elements[1].color = (*[c * (1 + mottle) for c in col], 1); nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    return m
M = dict(da=mat("da", SK, .55), ao=mat("ao", (.0075, .0075, .008), .9, .25, 90, spec=.12), vien=mat("ao_vien", (.0035, .0035, .004), .9, spec=.2), quan=mat("quan", (.026, .024, .027), .92, .3, 130, .2, spec=.12), trang=mat("giay", (.82, .82, .82), .45), de=mat("de_giay", (.70, .70, .71), .55), toc=mat("toc", (.006, .006, .007), .44, spec=.26))

def hairmat():  # vệt sáng mảnh chạy dọc lọn: noise kéo dài theo UV (u ngang, v dọc)
    m = M["toc"]; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; uv = nt.nodes.new("ShaderNodeUVMap"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (17, .8, 1); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = 3
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .32; bp.inputs["Distance"].default_value = .012; r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = .36; r.inputs["To Max"].default_value = .56
    nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs[0]); nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"])
hairmat()
# ---------- dựng khối ----------
def fin(o, m, bev=0, seg=3, smooth=True):
    o.data.materials.append(M[m])
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = seg; b.limit_method = "ANGLE"
    if smooth: o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); w = o.modifiers.new("wn", "WEIGHTED_NORMAL"); w.keep_sharp = True
    return o
def mesh(name, V, F, m, **k):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); C.collection.objects.link(o); return fin(o, m, **k)
def box(name, x0, x1, y0, y1, z0, z1, m, bev=.045, seg=3):
    V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; return mesh(name, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, bev=bev, seg=seg)
def rbox(name, x0, x1, y0, y1, z0, z1, m, rad=.06, n=26, disp=None):
    """hộp bo góc tròn đều, lưới dày; disp(p, nor) -> độ nhô theo pháp tuyến (nếp vải)"""
    lo, hi = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float); V, F = [], []; e = rad * (1 - np.cos(np.linspace(0, np.pi / 2, 6)))
    ax = [np.concatenate([lo[i] + e[:-1], np.linspace(lo[i] + rad, hi[i] - rad, n), (hi[i] - e[:-1])[::-1]]) for i in range(3)]
    for k in range(3):
        u, v = [i for i in range(3) if i != k]
        for side in (lo[k], hi[k]):
            U, W = np.meshgrid(ax[u], ax[v], indexing="ij"); P = np.zeros((*U.shape, 3)); P[..., u], P[..., v], P[..., k] = U, W, side; b = sum(len(q) for q in V); V.append(P.reshape(-1, 3)); a, c = U.shape
            F += [(b + i * c + j, b + i * c + j + 1, b + (i + 1) * c + j + 1, b + (i + 1) * c + j) for i in range(a - 1) for j in range(c - 1)]
    P = np.concatenate(V); inn = np.clip(P, lo + rad, hi - rad); N = P - inn; N /= np.maximum(1e-9, np.linalg.norm(N, axis=1, keepdims=True)); P = inn + N * rad
    if disp: P = P + N * disp(P, N)[:, None]
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); C.collection.objects.link(o); o.data.materials.append(M[m]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); return o
def folds(xc, q):
    """nếp quần: dồn ở gấu trên giày, vài đường xiên ở háng"""
    L = [(.80, .10, .035, .022, 0), (.89, -.13, .04, .020, .12), (1.0, .16, .045, .014, -.15), (1.13, -.2, .05, .009, .15), (2.27, .30 * q, .04, .012, -.18 * q), (2.13, .42 * q, .05, .010, -.2 * q), (1.66, -.12, .07, .005, 0)]
    def f(P, N):
        t = (P[:, 0] - xc) + .8 * P[:, 1] * np.sign(P[:, 0] - xc); d = np.zeros(len(P))
        for z, k, w, a, c in L: u = P[:, 2] - z - k * t - .02 * np.sin(5 * t + z * 9); d += a * (np.exp(-(u / w) ** 2) - .7 * np.exp(-((u + w * 1.7) / w) ** 2)) * np.exp(-((t - c) / .5) ** 2)
        return 1.7 * d * (1 - np.abs(N[:, 2])) * np.where(np.abs(N[:, 0]) > .5, .45, 1)
    return f
def prism(name, pts, axis, a, b, m, **k):
    """đùn đa giác 2D: axis y -> pts (x,z); axis x -> pts (y,z)"""
    n = len(pts); f = (lambda p, t: (p[0], t, p[1])) if axis == "y" else (lambda p, t: (t, p[0], p[1])) if axis == "x" else (lambda p, t: (p[0], p[1], t)); return mesh(name, [f(p, a) for p in pts] + [f(p, b) for p in pts], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, **k)
def tube(name, pts, rad, m, cyc=False, flat=1, res=8):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = 1; c.bevel_resolution = res; c.resolution_u = 14; c.use_fill_caps = True; s = c.splines.new("NURBS" if 0 else "BEZIER"); s.bezier_points.add(len(pts) - 1); rad = rad if hasattr(rad, "__len__") else [rad] * len(pts)
    for p, q, r in zip(s.bezier_points, pts, rad): p.co = q; p.radius = r; p.handle_left_type = p.handle_right_type = "AUTO"
    s.use_cyclic_u = cyc; o = bpy.data.objects.new(name, c); C.collection.objects.link(o); dg = C.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); o = bpy.data.objects.new(name, me); C.collection.objects.link(o); return fin(o, m)
def toe(name, c, r, e, m, n=48):
    """khối bầu hơi vuông (superellipsoid), e<1 = vuông hơn"""
    pw = lambda v: np.sign(v) * np.abs(v) ** e; V = []; F = []
    for i in range(n + 1):
        f = -math.pi / 2 + math.pi * min(max(i / n, .004), .996)
        for j in range(2 * n): a = math.pi * j / n; V.append((c[0] + r[0] * pw(math.cos(f)) * pw(math.cos(a)), c[1] + r[1] * pw(math.cos(f)) * pw(math.sin(a)), c[2] + r[2] * pw(math.sin(f))))
    for i in range(n):
        for j in range(2 * n): k = (j + 1) % (2 * n); F.append((i * 2 * n + j, i * 2 * n + k, (i + 1) * 2 * n + k, (i + 1) * 2 * n + j))
    return mesh(name, V, F + [tuple(range(2 * n))[::-1], tuple(range(n * 2 * n, (n + 1) * 2 * n))], m)
def ell(name, c, r, m): bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=c); o = C.object; o.name = name; o.scale = r; bpy.ops.object.transform_apply(location=False, rotation=False); return fin(o, m)
def fuse(name, obs, voxel, it, m):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; C.view_layer.objects.active = obs[0]
    for o in obs: o.modifiers.clear()
    bpy.ops.object.join(); o = C.object; o.name = name; r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; s = o.modifiers.new("s", "SMOOTH"); s.iterations = it; s.factor = .5
    me = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; me.materials.clear(); return fin(o, m)
def joint(name, loc, obs, parent=None):
    e = bpy.data.objects.new("khop_" + name, None); e.empty_display_size = .3; e.location = loc; C.collection.objects.link(e); C.view_layer.update()
    if parent: e.parent = parent; e.matrix_parent_inverse = parent.matrix_world.inverted()
    C.view_layer.update()
    for o in obs: o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
    return e

# ---------- chân, giày ----------
def leg(q):
    x0, x1 = (-.002, .995) if q > 0 else (-.995, .002); xc = (x0 + x1) / 2; out = [rbox("quan", x0, x1, -.49, .49, .6, LEG - .012, "quan", .055, 40, folds(xc, q))]
    out.append(prism("giay", [(.5, .08), (.5, .72), (-.485, .72), (-.505, .55), (-.505, .08)], "x", x0 - .004, x1 + .004, "trang", bev=.05, seg=5))
    out.append(toe("mui", (xc, -.29, .08), (.499, .47, .41), .72, "trang"))
    sole = [(xc + .507, .512), (xc - .507, .512)] + [(xc - .507 * abs(math.cos(a)) ** .72 * (1 if math.cos(a) > 0 else -1), -.29 - .495 * math.sin(a) ** .72) for a in np.linspace(0, math.pi, 33)]
    out.append(prism("de", sole, "z", 0, .115, "de", bev=.03, seg=4))
    out.append(prism("luoi", [(-.3, .80), (-.515, .80), (-.555, .74), (-.565, .62), (-.63, .43), (-.5, .34), (-.3, .34)], "x", xc - .27, xc + .27, "trang", bev=.05, seg=6))
    for i in range(4): z = .68 - i * .062; y = -.558 - max(0, .62 - z) * .36; out.append(tube("day", [(xc - .3, y + .05, z - .014), (xc - .16, y - .002, z), (xc, y - .008, z + .003), (xc + .16, y - .002, z), (xc + .3, y + .05, z - .014)], [.012, .018, .02, .018, .012], "trang"))
    return joint("chan_" + "tp"[q > 0], (xc, 0, LEG), out)
legs = [leg(-1), leg(1)]

# ---------- thân áo ----------
HEM = .2; body = [rbox("than", -.998, .998, -.5, .5, LEG + HEM - .03, ZT, "ao", .06), rbox("lai_ao", -.992, .992, -.494, .494, LEG + .006, LEG + HEM - .012, "ao", .05), box("ron_lai", -.975, .975, -.478, .478, LEG + .1, LEG + HEM + .05, "vien", 0)]
pk = [px(*p) for p in ((262, 479), (374, 479), (384, 492), (393, 511), (400, 531), (405, 550), (405, 569), (231, 569), (231, 550), (236, 531), (243, 511), (252, 492))]
pk = [(x, z + ZT) for x, z in pk]; body.append(prism("tui", pk, "y", -.548, -.49, "ao", bev=.035, seg=8)); cx, cz = 0, ZT - 1.6
body.append(tube("chi_tui", [(cx + (x - cx) * .945, -.549, cz + (z - cz) * .91) for x, z in pk[:7]] , .0045, "vien", res=3)); body.append(tube("chi_tui", [(cx + (x - cx) * .945, -.549, cz + (z - cz) * .91) for x, z in [pk[0]] + pk[:6:-1]], .0045, "vien", res=3))
# cổ áo và mũ trùm
R = [(0, -.50, -.215), (.13, -.515, -.10), (.34, -.47, .035), (.62, -.24, .10), (.73, .1, .12), (.58, .46, .12), (0, .62, .12)]; ring = R + [(-x, y, z) for x, y, z in R[-2:0:-1]]; rr = [.04, .085, .125, .145, .15, .16, .17]; rr = rr + rr[-2:0:-1]
hood = [tube("c", [(x, y, z + ZT) for x, y, z in ring], rr, "ao", cyc=True), toe("m1", (0, .56, ZT - .14), (.70, .23, .34), .8, "ao"), ell("m2", (0, .53, ZT - .3), (.56, .2, .42), "ao"), ell("m3", (0, .52, ZT - .5), (.34, .15, .36), "ao")]
body.append(fuse("mu_trum", hood, .02, 22, "ao"))
I = [(0, -.545, -.175), (.12, -.565, -.055), (.29, -.52, .085), (.52, -.27, .185), (.60, .1, .205), (.46, .36, .21), (0, .46, .21)]; body.append(tube("vien_mu", [(x, y, z + ZT) for x, y, z in I + [(-x, y, z) for x, y, z in I[-2:0:-1]]], .012, "vien", cyc=True, res=3))
body.append(prism("co_v", [(-.24, ZT + .03), (.24, ZT + .03), (0, ZT - .2)], "y", -.507, -.3, "da", smooth=False)); bpy.ops.mesh.primitive_cylinder_add(radius=.5, depth=.3, vertices=64, location=(0, 0, ZT + .02)); body.append(fin(C.object, "da")); C.object.name = "co"
for x, z, s in ((-.215, -.9, 1), (.225, -.84, -1)):  # dây rút
    body.append(tube("day_rut", [(x * .93, -.585, ZT - .035), (x, -.575, ZT - .16), (x + .012 * s, -.535, ZT - .45), (x, -.528, ZT + z + .1)], .0155, "ao")); body.append(tube("dau_day", [(x, -.528, ZT + z + .11), (x - .002, -.528, ZT + z)], .02, "ao"))
bodyj = joint("than", (0, 0, LEG), body)

# ---------- tay ----------
def arm(q):
    a, b = (1.012, 2.0) if q > 0 else (-2.0, -1.012); z = LEG; o = [rbox("tay_ao", a, b, -.5, .5, z + .27, ZT, "ao", .06), rbox("ban_tay", a + .004, b - .004, -.496, .496, z, z + .32, "da", .06)]
    zz = z + .44; e = .004; o.append(tube("chi_tay", [(a - e + .05, -.501, zz), (b + e - .05, -.501, zz)], .005, "vien", res=3)); return joint("tay_" + "tp"[q > 0], ((a + b) / 2, 0, ZT - .3), o, bodyj)
arm(-1); arm(1)

# ---------- mặt: vẽ texture ----------
def face_img(N=2048):
    W, H = 1.3, 1.3; ss = 2; S = N * ss; srgb = lambda c: np.where(np.array(c) < .0031, np.array(c) * 12.92, 1.055 * np.array(c) ** (1 / 2.4) - .055); img = np.ones((S, S, 3), np.float32) * srgb(SK).astype(np.float32)
    def fill(P, col, al=1.0, clip=None):
        P = np.array([((x + W / 2) / W * S, z / H * S) for x, z in P]); x0, y0 = np.maximum(0, np.floor(P.min(0)).astype(int) - 1); x1, y1 = np.minimum(S, np.ceil(P.max(0)).astype(int) + 1); X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); k = np.zeros(X.shape, bool)
        for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
            if ay != by: k ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
        if clip is not None: k &= clip[y0:y1, x0:x1]
        img[y0:y1, x0:x1][k] = img[y0:y1, x0:x1][k] * (1 - al) + np.array(col, np.float32) * al; full = np.zeros((S, S), bool); full[y0:y1, x0:x1] = k; return full
    def sm(P, n=24, cyc=False):
        P = np.array(P, float); Q = np.vstack([P[-1], P, P[:2]]) if cyc else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
        for i in range(len(Q) - 3):
            for t in np.linspace(0, 1, n, endpoint=False): a, b, c, d = Q[i:i + 4]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        return np.array(out + ([] if cyc else [P[-1]]))
    def stroke(P, w, col, al=1.0):  # w: bề dày tại từng điểm, theo điểm ảnh mẫu
        c = sm(P); u = np.linspace(0, 1, len(c)); w = np.interp(u, np.linspace(0, 1, len(w)), w) / 2; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1); fill([px(*p) for p in np.vstack([c + n * w[:, None], (c - n * w[:, None])[::-1]])], col, al)
    K, brown = (.02, .018, .02), (.45, .27, .18)
    for up, lo, iris, brow, lash in (
        ([(263, 223.5), (272, 222.6), (285, 222.6), (297, 223.2), (305, 225)], [(303, 233), (296, 239), (284, 240.5), (273, 237), (267, 230)], (290.5, 228.5), [(260, 211), (275, 207.6), (291, 208.6), (306, 213.4)], [(260, 224), (268, 222), (285, 221.4), (298, 222.2), (307, 225.6)]),
        ([(331, 225), (339, 223.2), (351, 222.6), (364, 222.6), (373, 223.5)], [(369, 230), (363, 237), (352, 240.5), (340, 239), (333, 233)], (345.5, 228.5), [(330, 213.4), (345, 208.8), (360, 206.6), (376, 208.6)], [(329, 225.6), (338, 222.2), (351, 221.4), (368, 222), (376, 224)])):
        e = fill([px(*p) for p in sm(up + lo, cyc=True)], (.95, .95, .95)); ci = lambda r, c=iris: [px(c[0] + r * math.cos(a), c[1] + r * 1.08 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 72)[:-1]]
        fill(ci(9.6), (.1, .095, .1), clip=e); fill(ci(7.4), K, clip=e); fill([px(x, y) for x, y in [(up[0][0] - 2, 214)] + [(up[-1][0] + 2, 214), (up[-1][0] + 2, 226), (up[0][0] - 2, 226)]], (.45, .45, .5), .35, clip=e)
        stroke(lash, (1, 3.4, 4, 3.4, 1), K); stroke(lo, (.3, 1.1, 1.3, 1.1, .3), (.25, .16, .12), .8); stroke(brow, (1.6, 5.8, 6.6, 4.6) if iris[0] < 318 else (4.6, 6.6, 5.8, 1.6), K)
        m = iris[0] < 318; stroke([(x + (-1 if m else 1), y) for x, y in ([(272, 243.5), (284, 246), (296, 244)] if m else [(341, 244), (353, 246), (365, 243.5)])], (.2, 1.1, .2), brown, .4); stroke([(px_, y - 4.2) for px_, y in lash[1:4]], (.2, 1, .2), brown, .5)
    stroke([(294, 271.5), (306, 272), (320, 271), (331, 269), (337, 267), (341, 263.5)], (2.2, 2.6, 2.8, 2.8, 2.6, 1.4), K); stroke([(293.2, 267.5), (293.8, 271), (295, 275)], (1, 2.4, 1), K); stroke([(311, 280.5), (317, 281.5), (323, 280.5)], (.3, 1.8, .3), brown, .55)
    img = img.reshape(N, ss, N, ss, 3).mean((1, 3)); im = bpy.data.images.new("mat_nhan_vat", N, N); px4 = np.ones((N, N, 4), np.float32); px4[..., :3] = img; im.pixels.foreach_set(px4.ravel()); im.pack(); return im
bpy.ops.mesh.primitive_cylinder_add(radius=.635, depth=1.25, vertices=128, location=(0, 0, ZT + .625)); hd = C.object; hd.name = "dau"; bv = hd.modifiers.new("b", "BEVEL"); bv.width = .15; bv.segments = 10; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(50)
bpy.ops.object.modifier_apply(modifier="b"); me = hd.data; me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); uv = me.uv_layers[0].data
for p in me.polygons:
    for li in p.loop_indices: v = me.vertices[me.loops[li].vertex_index].co; uv[li].uv = ((v.x + .65) / 1.3, (v.z + .625) / 1.3) if p.normal.y < -.02 else (.02, .02)
fm = mat("mat", SK, .6, spec=.15); tx = fm.node_tree.nodes.new("ShaderNodeTexImage"); tx.image = face_img(); fm.node_tree.links.new(tx.outputs[0], fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); me.materials.append(fm)

# ---------- tóc: từng lọn lá trơn, xếp lớp từ trong ra ngoài ----------
h = Head(crown=(0, -.05)); rng = np.random.default_rng(7); HV, HF, HU, nv = [], [], [], 0
def clump(P, N, w, d, root=.55, peak=.4, tip=1.12, ridge=0., M_=18):
    """khối lá: mặt cắt hình thấu kính, gờ mềm ở giữa, đuôi nhọn dần; không cắt khúc nên không gợn"""
    global nv
    n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = N - T * np.sum(N * T, 1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True); S = np.cross(T, N); t = np.linspace(0, 1, n)
    q = np.where(t < peak, root + (1 - root) * np.sin(t / peak * np.pi / 2), (1 - np.clip((t - peak) / (1 - peak), 0, 1) ** 1.55) ** tip); q = np.maximum(q, .006); a = np.arange(M_) / M_ * 2 * np.pi; x, y = np.cos(a), np.sin(a)
    hh = np.where(y > 0, .75 * np.abs(y) ** 1.25 + .25 * np.clip(1 - np.abs(x - ridge) * 1.3, 0, 1) ** 1.5, -.45 * np.abs(y)); W, D = w * q, d * q ** .8
    V = P[:, None] + S[:, None] * (x[None, :, None] * W[:, None, None]) + N[:, None] * (hh[None, :, None] * D[:, None, None]); off = rng.uniform(0, 50, 2)
    HV.append(V.reshape(-1, 3)); HU.append(np.stack([np.broadcast_to(x * .5 * w / .15, (n, M_)) + off[0], np.broadcast_to(t[:, None], (n, M_)) + off[1]], -1).reshape(-1, 2))
    HF.extend((nv + i * M_ + j, nv + (i + 1) * M_ + j, nv + (i + 1) * M_ + (j + 1) % M_, nv + i * M_ + (j + 1) % M_) for i in range(n - 1) for j in range(M_)); HF.append(tuple(nv + j for j in range(M_))); HF.append(tuple(nv + (n - 1) * M_ + j for j in range(M_))[::-1]); nv += n * M_
def s_at(a, z, off):  # tìm s sao cho mặt tóc ở góc a có độ cao z
    lo, hi = .02, 2.3
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if h.at(a, m, off)[2] > z else (lo, m)
    return lo
def lay(a0, a1, z, off, w, d=.085, curl=.1, sway=0, s0=.05, up=.03, n=34, **k):
    """lọn đi từ đỉnh (góc a0) xuống mũi ở góc a1, cao z; bụng lọn ôm đầu, đuôi cong hất ra curl"""
    s1 = s_at(a1, z, off); L = lambda t: s0 + (s1 - s0) * t; A = lambda t: a0 + (a1 - a0) * t ** 1.3
    c = h.curve([(A(0), s0, off * .75), (A(.3) + sway, L(.3), off), (A(.62) + sway * .7, L(.62), off), (A(.86) - sway * .15, L(.87), off + curl * .28), (a1, L(1) - up, off + curl * 1.35)], n); s = np.maximum(.004, c[:, 1]); clump(h.at(c[:, 0], s, c[:, 2]), h.nor(c[:, 0], s), w, d, **k)
# chỏm trơn phủ da đầu, viền theo chân tóc
e = [(0, .70), (30, .73), (48, .86), (62, 1.0), (76, 1.12), (94, 1.12), (112, 1.35), (180, 1.62), (248, 1.35), (266, 1.12), (284, 1.12), (298, 1.0), (312, .86), (330, .73)]; h.cap(e, .035); V, F = h.V[0], h.F; HV.append(V); HU.append(np.stack([np.degrees(np.arctan2(V[:, 0], -V[:, 1])) / 20, V[:, 2]], -1)); HF.extend(tuple(i + nv for i in f) for f in F); nv += len(V)
j = lambda v, k: v + rng.uniform(-k, k)
# lớp 1 (trong): gáy và mai
for i, a in enumerate(range(104, 257, 15)): b = 180 - a; lay(a, a + (6 if i % 2 else -5), j(.20 + .0021 * abs(b), .05), .035, j(.17, .03), curl=.07, sway=(-1) ** i * 4)
for q in (1, -1):
    for a0, a1, z, w in ((94, 98, .54, .15), (80, 81, .56, .13), (68, 66, .64, .115)): lay(q * a0, q * a1, z + .02 * q, .03, w, curl=.045, sway=q * 4)
# lớp 2: thân tóc hai bên và sau, đuôi hất
for i, a in enumerate(range(112, 249, 19)): b = 180 - a; lay(a, a + (9 if i % 2 else -8), j(.50 + .0028 * abs(b), .06), .085, j(.2, .035), .095, .11, (-1) ** i * 6, ridge=.2 * (-1) ** i)
for q, dz in ((1, 0), (-1, .035)):
    for a0, a1, z, w, c in ((100, 108, .70, .17, .1), (84, 92, .64, .15, .09), (72, 77, .76, .13, .07)): lay(q * a0, q * a1, z + dz, .07, w, .09, c, q * -5, ridge=.2 * q)
# lớp 3: vảy giữa
for i, a in enumerate(range(118, 243, 24)): lay(a, a + (-10 if i % 2 else 9), j(.86, .06), .125, j(.205, .03), .1, .13, (-1) ** i * -7, ridge=-.2 * (-1) ** i)
for q, dz in ((1, 0), (-1, -.03)):
    for a0, a1, z, w, c in ((92, 104, 1.0, .17, .11), (76, 88, .97, .15, .1)): lay(q * a0, q * a1, z + dz, .105, w, .095, c, q * -6, ridge=.2 * q)
# lớp 4: quanh đỉnh
for i, a in enumerate((128, 153, 178, 204, 231)): lay(a, a + (10 if i % 2 else -9), j(1.17, .04), .165, j(.2, .02), .1, .13, (-1) ** i * 7, ridge=.2 * (-1) ** i)
for q, dz in ((1, 0), (-1, .03)):
    for a0, a1, z, w, c in ((84, 100, 1.24, .165, .12), (100, 116, 1.36, .16, .13)): lay(q * a0, q * a1, z + dz, .145, w, .095, c, q * -7, ridge=.2 * q)
# mái: rẽ ngôi giữa, quét hai bên; mũi đo từ ảnh mẫu. (góc gốc, góc mũi, cao mũi, cách đầu, rộng, võng ngang)
for a0, a1, z, o, w, sw in ((-2, 2, .90, .05, .15, -4), (-22, -17, .93, .05, .15, -6), (24, 18, .94, .05, .15, 6), (-44, -36, .86, .045, .14, -6), (46, 37, .86, .045, .14, 6), (-60, -54, .72, .04, .125, -5), (60, 54, .72, .04, .125, 5)): lay(a0, a1, z, o, w, .085, .02, sw, up=0)
for a0, a1, z, o, w, sw, rg in ((-66, -61, .64, .085, .13, -6, .2), (66, 62, .62, .085, .13, 6, -.2), (-54, -50, .74, .105, .14, -9, .2), (56, 51, .76, .105, .14, 9, -.2), (-40, -36, .83, .125, .15, -12, .25), (42, 38, .82, .125, .15, 12, -.25), (3, -4, .87, .12, .17, 3, 0), (-24, -18, .84, .15, .16, -14, .25), (26, 25, .85, .15, .16, 13, -.25), (-8, 5, .77, .17, .165, -11, .25), (12, 14, .88, .175, .14, 9, -.25)): lay(a0, a1, z, o, w, .095, .035, sw, up=0, ridge=rg, tip=1.25)
for a0, a1, z, o, w, sw in ((-68, -75, 1.0, .15, .12, -8), (70, 78, 1.02, .15, .12, 8), (-50, -66, 1.14, .175, .125, -10), (52, 68, 1.17, .175, .125, 10), (-72, -84, 1.32, .16, .12, -8), (74, 86, 1.3, .16, .12, 8)): lay(a0, a1, z, o, w, .095, .1, sw, ridge=.2)
# đỉnh: hai mảng vồng lên từ ngôi chữ V, hai sợi cong mảnh
def free(pts, away, w, d, **k):
    P = h.curve(pts, 34); n = P[0] - np.array(away, float); N = []
    for t in np.gradient(P, axis=0): t = t / np.linalg.norm(t); n = n - t * n.dot(t); n /= np.linalg.norm(n); N.append(n.copy())
    clump(P, np.array(N), w, d, **k)
for q in (-1, 1):
    for P, w, bk in (([(.015, -.12, 1.49), (.15, -.2, 1.655), (.36, -.27, 1.635), (.56, -.31, 1.47), (.71, -.33, 1.40)], .165, (.1, .5, .9)), ([(.015, .06, 1.5), (.18, .05, 1.68), (.43, .05, 1.64), (.65, .05, 1.47), (.80, .05, 1.45)], .17, (.1, .1, .6)), ([(.015, .22, 1.49), (.18, .32, 1.65), (.40, .42, 1.55), (.55, .52, 1.35), (.68, .6, 1.31)], .18, (0, 0, .7))): free([(q * x, y, z + .015 * q) for x, y, z in P], (q * bk[0], *bk[1:]), w, .1, ridge=.15 * q)
free([(-.01, -.06, 1.53), (-.07, -.1, 1.70), (-.19, -.12, 1.80), (-.33, -.12, 1.82), (-.46, -.11, 1.775)], (0, .8, 1.2), .055, .045, tip=1.0); free([(.02, -.06, 1.53), (.09, -.1, 1.69), (.21, -.12, 1.775), (.34, -.12, 1.785), (.47, -.11, 1.72)], (0, .8, 1.2), .06, .045, tip=1.0)
me = bpy.data.meshes.new("toc"); V = np.concatenate(HV); me.from_pydata(V.tolist(), [], HF); U = np.concatenate(HU); ul = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx); ul.data.foreach_set("uv", U[idx].astype(np.float32).ravel()); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
hair = bpy.data.objects.new("toc", me); C.collection.objects.link(hair); hair.location.z = ZT; me.materials.append(M["toc"]); C.view_layer.update()
joint("dau", (0, 0, ZT), [hd, hair], bodyj); g = joint("goc", (0, 0, 0), [])
for e in legs + [bodyj]: e.parent = g
print("DUNG", len(hair.data.vertices), round(time.time() - t0, 1), "s")

# ---------- phòng chụp ----------
sc = C.scene; bg = bpy.data.materials.new("nen"); bg.use_nodes = True; bg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.8, .8, .8, 1); bg.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1; bg.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
pr = [(-14, 0), (7, 0)] + [(7 + 4 * math.sin(a), 4 - 4 * math.cos(a)) for a in np.linspace(.1, math.pi / 2, 16)] + [(11, 20)]; V = [(x, y, z) for x in (-30, 30) for y, z in pr]; n = len(pr); me = bpy.data.meshes.new("nen"); me.from_pydata(V, [], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]); me.polygons.foreach_set("use_smooth", [True] * (n - 1)); fl = bpy.data.objects.new("nen", me); me.materials.append(bg); C.collection.objects.link(fl)
from mathutils import Vector
def area(loc, at, e, size, col=(1, 1, 1)): l = bpy.data.lights.new("den", "AREA"); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new("den", l); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); C.collection.objects.link(o)
area((7, -8, 9), (0, 0, 3.4), 800, 2.6, (1, .98, .95)); area((-8, -9, 5), (0, 0, 3.5), 230, 7); area((-3, 6, 9), (0, 0, 4.6), 200, 3); area((5, 5, 8), (0, 0, 4.6), 120, 3)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .5, .52, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .65
cd = bpy.data.cameras.new("may"); cam = bpy.data.objects.new("may", cd); C.collection.objects.link(cam); sc.camera = cam
def shot(path, ang=0, dist=20, tz=3.42, frame=7.41, el=1.5, res=(648, 938), k=1.5):
    a, e = math.radians(ang), math.radians(el); t = Vector((0, 0, tz)); cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist; cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler(); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.lens = 24 * (dist - .5) / frame
    k = .7 * k / 1.5 if NHAP else k; sc.render.resolution_x, sc.render.resolution_y = int(res[0] * k), int(res[1] * k); sc.render.filepath = os.path.join(HERE, "out", path); bpy.ops.render.render(write_still=True)
sc.render.engine = "CYCLES"; sc.cycles.samples = 12 if NHAP else 64; sc.render.use_persistent_data = True; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"
try: p = C.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
except Exception as e: print("CPU", e)
GOC = os.environ.get("GOC", "0,1,2,3").split(","); sau = "_nhap" if NHAP else ""
def turn(d): g.rotation_euler.z = math.radians(d); C.view_layer.update()
for i, (ten, xoay, kw) in enumerate((("", 0, {}), ("_mat", 0, dict(tz=ZT + .72, frame=2.5, el=1, res=(900, 900), k=1.2)), ("_nghieng", -35, dict(el=6)), ("_sau", 180, {}))):
    if str(i) in GOC: t1 = time.time(); turn(xoay); shot(f"hoodie_den_v2{ten}{sau}.png", **kw); print("ANH", ten, round(time.time() - t1, 1), "s")
turn(0)
if not NHAP and "0" in GOC:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "hoodie_den_v2.blend")); bpy.ops.object.select_all(action="DESELECT")
    for o in [g, *g.children_recursive]: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "hoodie_den_v2.glb"), export_format="GLB", use_selection=True, export_apply=True)
print("XONG", round(time.time() - t0, 1), "s")
