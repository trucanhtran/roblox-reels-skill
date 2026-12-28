"""Gạch: R6-style character, open denim jacket over a black hoodie, blue jeans, messy black hair.
Run:   blender -b --factory-startup -P gach.py          (writes to ./out, or set OUT=folder)
Env:   NHAP=1 quick draft | GOC=0,1,2,3 which views: front, face, three-quarter, back (0 also saves .blend and .glb)
Units: 1 = 1 stud. Feet at z=0, face toward -y. Limbs hang from empties named khop_* (joints).
AO_BAC / QUAN_BAC: how faded the jacket / jeans are (0 = deep indigo, 1 = nearly white)."""
import sys, os, bpy, bmesh, math, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts")); OUT = os.path.abspath(os.environ.get("OUT", "out")); os.makedirs(OUT, exist_ok=True)
from nan import Head; import vai; from vai import Denim, knit, boxuv, frontuv; AO_BAC, QUAN_BAC = .50, .27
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

M["ao"] = knit("ao_thun", (.0135, .0135, .015), .42); M["cuc"] = mat("cuc", (.55, .33, .16), .32); M["cuc"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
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
def rbox(name, x0, x1, y0, y1, z0, z1, m, rad=.06, n=26, disp=None, uvb=None, cut=None):
    """hộp bo góc tròn đều, lưới dày; disp(p, nor) -> độ nhô theo pháp tuyến (nếp vải)"""
    lo, hi = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float); V, F, UV = [], [], []; e = rad * (1 - np.cos(np.linspace(0, np.pi / 2, 6)))
    ax = [np.concatenate([lo[i] + e[:-1], np.linspace(lo[i] + rad, hi[i] - rad, n), (hi[i] - e[:-1])[::-1]]) for i in range(3)]
    for k in range(3):
        u, v = [i for i in range(3) if i != k]
        for side in (lo[k], hi[k]):
            U, W = np.meshgrid(ax[u], ax[v], indexing="ij"); P = np.zeros((*U.shape, 3)); P[..., u], P[..., v], P[..., k] = U, W, side; b = sum(len(q) for q in V); V.append(P.reshape(-1, 3)); a, c = U.shape
            if uvb: X0, X1, Y0, Y1, Z0, Z1 = uvb; DX, DY, DZ = X1 - X0, Y1 - Y0, Z1 - Z0; q = V[-1]; uu = {(1, 0): q[:, 0] - X0, (0, 1): DX + q[:, 1] - Y0, (1, 1): DX + DY + X1 - q[:, 0], (0, 0): 2 * DX + DY + Y1 - q[:, 1]}.get((k, int(side == hi[k])), q[:, 0] - X0); vv = DZ + q[:, 1] - Y0 if k == 2 else q[:, 2] - Z0; UV.append(np.stack([uu / (2 * DX + 2 * DY), vv / (DZ + DY)], -1))
            F += [(b + i * c + j, b + i * c + j + 1, b + (i + 1) * c + j + 1, b + (i + 1) * c + j) for i in range(a - 1) for j in range(c - 1)]
    P = np.concatenate(V); inn = np.clip(P, lo + rad, hi - rad); N = P - inn; N /= np.maximum(1e-9, np.linalg.norm(N, axis=1, keepdims=True)); P = inn + N * rad
    flat = np.concatenate(V); Fa = np.array(F); q = P[Fa]; g = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); bad = np.sum(g * N[Fa].mean(1), 1) < 0; Fa[bad] = Fa[bad][:, ::-1]
    if cut: Fa = Fa[~cut(flat[Fa].mean(1), N[Fa].mean(1))]
    F = Fa.tolist()
    if disp: P = P + N * disp(P, N)[:, None]
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], F)
    if uvb: ul = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx); ul.data.foreach_set("uv", np.concatenate(UV)[idx].astype(np.float32).ravel())
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); C.collection.objects.link(o); o.data.materials.append(M[m]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); return o
def folds(xc, q):
    """nếp quần: dồn ở gấu trên giày, vài đường xiên ở háng"""
    L = [(.80, .10, .035, .022, 0), (.89, -.13, .04, .020, .12), (1.0, .16, .045, .014, -.15), (1.13, -.2, .05, .009, .15), (2.27, .30 * q, .04, .012, -.18 * q), (2.13, .42 * q, .05, .010, -.2 * q), (1.66, -.12, .07, .005, 0)]
    def f(P, N):
        t = (P[:, 0] - xc) + .5 * (P[:, 1] + .49); d = np.zeros(len(P))
        for z, k, w, a, c in L: u = P[:, 2] - z - k * t - .02 * np.sin(5 * t + z * 9); d += a * (np.exp(-(u / w) ** 2) - .7 * np.exp(-((u + w * 1.7) / w) ** 2)) * np.exp(-((t - c) / .5) ** 2)
        return 1.5 * d * (1 - np.abs(N[:, 2])) * np.where(np.abs(N[:, 0]) > .5, .45, 1)
    return f
def prism(name, pts, axis, a, b, m, **k):
    """đùn đa giác 2D: axis y -> pts (x,z); axis x -> pts (y,z)"""
    n = len(pts); f = (lambda p, t: (p[0], t, p[1])) if axis == "y" else (lambda p, t: (t, p[0], p[1])) if axis == "x" else (lambda p, t: (p[0], p[1], t)); return mesh(name, [f(p, a) for p in pts] + [f(p, b) for p in pts], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, **k)
def tube(name, pts, rad, m, cyc=False, flat=1, res=8):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = 1; c.bevel_resolution = res; c.resolution_u = 14; c.use_fill_caps = True; s = c.splines.new("NURBS" if 0 else "BEZIER"); s.bezier_points.add(len(pts) - 1); rad = rad if hasattr(rad, "__len__") else [rad] * len(pts)
    for p, q, r in zip(s.bezier_points, pts, rad): p.co = q; p.radius = r; p.handle_left_type = p.handle_right_type = "AUTO"
    s.use_cyclic_u = cyc; o = bpy.data.objects.new(name, c); C.collection.objects.link(o); dg = C.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); o = bpy.data.objects.new(name, me); C.collection.objects.link(o); return fin(o, m)
def toe(name, c, r, e, m, n=48, zmin=-9):
    """khối bầu hơi vuông (superellipsoid), e<1 = vuông hơn"""
    pw = lambda v: np.sign(v) * np.abs(v) ** e; V = []; F = []
    for i in range(n + 1):
        f = -math.pi / 2 + math.pi * min(max(i / n, .004), .996)
        for j in range(2 * n): a = math.pi * j / n; V.append((c[0] + r[0] * pw(math.cos(f)) * pw(math.cos(a)), c[1] + r[1] * pw(math.cos(f)) * pw(math.sin(a)), max(zmin, c[2] + r[2] * pw(math.sin(f)))))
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
def jeans(q, xc, bx):
    d = Denim(bx, 20 + q); D, s = d.dz, d.seam; o, i = ("R", "L") if q > 0 else ("L", "R"); f = lambda P: [(q * a, z) for a, z in P]
    d.fold(folds(xc, q), 7.5); d.blob("F", 0, D * .52, .27, .42, .2); d.blob("F", 0, D * .86, .3, .2, .09); d.blob("B", 0, D * .5, .3, .4, .1); d.blob("B", 0, D * .86, .28, .2, .1)
    s(o, [(0, 0), (0, D)], .03); s(i, [(0, 0), (0, D)], .03, wear=.08); d.ring(.225, dbl=0, groove=False, wear=.16)
    s("F", f([(.5, D - .50), (.36, D - .47), (.24, D - .36), (.17, D - .2), (.14, D)])); q > 0 and s("F", f([(-.27, D), (-.27, D - .42), (-.33, D - .54), (-.5, D - .62)]), groove=False)
    k = -1; s("B", [(a * q * k, z) for a, z in ((-.30, D - .28), (.28, D - .24), (.28, D - .68), (-.01, D - .80), (-.30, D - .70), (-.30, D - .28))], .03); s("B", [(a * q * k, z) for a, z in ((-.28, D - .47), (-.12, D - .54), (-.01, D - .49), (.11, D - .54), (.27, D - .45))], .03, groove=False, wear=.03); s("B", [(a * q * k, z) for a, z in ((-.5, D - .16), (.5, D - .07))])
    return d.finish("jean_" + "tp"[q > 0], QUAN_BAC)
def leg(q):
    x0, x1 = (-.002, .995) if q > 0 else (-.995, .002); xc = (x0 + x1) / 2; bx = (x0, x1, -.49, .49, .6, LEG - .012); M["quan"] = jeans(q, xc, bx); out = [rbox("quan", *bx, "quan", .055, 44, folds(xc, q), bx)]
    out.append(prism("giay", [(.5, .08), (.5, .72), (-.485, .72), (-.505, .55), (-.505, .08)], "x", x0 - .004, x1 + .004, "trang", bev=.05, seg=5))
    out.append(toe("mui", (xc, -.29, .08), (.499, .47, .41), .72, "trang", zmin=.05))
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
# ---------- áo khoác jean ----------
XO = .40; bx = (-1.006, 1.006, -.60, .60, LEG + .16, ZT + .035); d = Denim(bx, 3); D, s = d.dz, d.seam
def jfold(P, N):  # vải áo chùng: nếp ở eo và nách
    z, x = P[:, 2] - bx[4], np.abs(P[:, 0]); f = np.zeros(len(P))
    for z0, k, w, a, c in ((.34, .22, .035, .012, .8), (.47, -.25, .045, .010, .62), (.66, .2, .05, .008, .9), (1.28, .55, .05, .010, .92), (1.12, .6, .05, .007, .95)): u = z - z0 - k * (x - c) - .015 * np.sin(9 * x + 20 * z0 + 3 * np.sign(P[:, 0])); f += a * (np.exp(-(u / w) ** 2) - .7 * np.exp(-((u + w * 1.7) / w) ** 2)) * np.exp(-((x - c) / .3) ** 2)
    return f * (1 - np.abs(N[:, 2])) * np.where(np.abs(N[:, 0]) > .5, .1, 1)
d.fold(jfold, 9); d.ring(.21); d.ring(.03, dbl=0, groove=False)
for q in (-1, 1):
    f = lambda P: [(q * a, z) for a, z in P]
    s("F", f([(XO, D - .60), (1.0, D - .56)])); s("F", f([(.60, D - .60), (.535, .21)])); s("F", f([(.90, D - .57), (.80, .21)])); s("B", f([(.56, D - .62), (.40, .21)])); s("F", f([(XO + .025, .02), (XO + .025, D - .02)]), 0, groove=False); s("F", f([(XO + .155, .02), (XO + .155, D - .02)]), 0, wear=.1)
    s("F", f([(.575, D - .635), (.575, D - .80), (.75, D - .875), (.925, D - .80), (.925, D - .635)]), 0, groove=False, wear=.16); s("F", f([(.47, D - .115), (.63, D - .40), (.885, D - .225), (.84, D - .06)]), 0, groove=False, wear=.16)
    d.blob("F", q * .72, D * .42, .2, .4, .09)
s("B", [(-1, D - .62), (1, D - .62)]); s("R", [(0, 0), (0, D)]); s("L", [(0, 0), (0, D)]); d.blob("B", 0, D * .5, .5, .4, .08); [s("F", [(XO + .05, z), (XO + .125, z)], .012, groove=True, wear=.05, w=.005) for z in np.linspace(.1, D - .5, 5)]
M["jean"] = d.finish("jean_ao", AO_BAC)
jk = rbox("ao_khoac", *bx, "jean", .07, 60, jfold, bx, lambda c, n: ((n[:, 1] < -.5) & (np.abs(c[:, 0]) < XO)) | (n[:, 2] < -.6) | ((n[:, 2] > .5) & (np.abs(c[:, 0]) < .56))); so = jk.modifiers.new("day", "SOLIDIFY"); so.thickness = .035; so.offset = -1; body.append(jk)
def piece(name, pts, y0, y1, bev=.014): o = prism(name, pts, "y", y0, y1, "jean", bev=bev, seg=4); frontuv(o, d); body.append(o)
for q in (-1, 1):
    piece("nep_ao", [(q * (XO - .012), bx[4]), (q * (XO + .15), bx[4]), (q * (XO + .15), ZT - .02), (q * (XO - .012), ZT - .02)], -.628, -.565)
    piece("nap_tui", [(q * x, bx[4] + D + z) for x, z in ((.55, -.612), (.95, -.612), (.95, -.812), (.75, -.905), (.55, -.812))], -.638, -.585); piece("co_ao", [(q * x, bx[4] + D + z) for x, z in ((.43, -.09), (.62, -.45), (.925, -.235), (.88, -.03))], -.675, -.60, .02)
def button(x, y, z, r=.036):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=.028, vertices=40, location=(x, y, z), rotation=(math.pi / 2, 0, 0)); o = fin(C.object, "cuc", bev=.008); o.name = "cuc"; bpy.ops.mesh.primitive_torus_add(major_radius=r * .62, minor_radius=r * .13, location=(x, y - .014, z), rotation=(math.pi / 2, 0, 0), major_segments=32, minor_segments=8); t = fin(C.object, "cuc"); t.name = "cuc"; return [o, t]
for z in np.linspace(.1, D - .5, 5): body += button(-XO - .07, -.638, bx[4] + z)
for q in (-1, 1): body += button(q * .75, -.648, bx[4] + D - .82, .03)
for o in body:
    if o.data.materials and o.data.materials[0] == M["ao"]: boxuv(o)
bodyj = joint("than", (0, 0, LEG), body)

# ---------- tay ----------
sb = (1.012, 2.0, -.5, .5, LEG + .27, ZT); sd = Denim(sb, 9); SD = sd.dz
def sfold(P, N, xc=1.506):
    t = (np.abs(P[:, 0]) - xc) + .7 * P[:, 1]; f = np.zeros(len(P))
    for z0, k, w, a, c in ((.42, .12, .035, .013, .1), (.53, -.16, .045, .012, -.1), (.68, .2, .05, .009, .1), (.98, .3, .05, .013, -.15), (1.09, -.22, .05, .012, .12), (1.22, .32, .055, .008, -.1), (1.62, -.35, .06, .007, .1)): u = P[:, 2] - sb[4] - z0 - k * t - .02 * np.sin(6 * t + 9 * z0); f += a * (np.exp(-(u / w) ** 2) - .7 * np.exp(-((u + w * 1.7) / w) ** 2)) * np.exp(-((t - c) / .5) ** 2)
    return f * (1 - np.abs(N[:, 2])) * np.where(np.abs(N[:, 0]) > .5, .4, 1)
sd.fold(sfold, 8); sd.ring(.27); sd.ring(.03, dbl=0, groove=False); sd.seam("B", [(.1, 0), (.1, SD)]); sd.blob("F", 0, SD * .5, .3, .35, .1); sd.blob("R", 0, SD * .55, .3, .4, .08); M["jean_tay"] = sd.finish("jean_tay", AO_BAC)
def arm(q):
    a, b = (1.012, 2.0) if q > 0 else (-2.0, -1.012); z = LEG; ub = (a, b, *sb[2:]); cu = (1.009, 2.018) if q > 0 else (-2.018, -1.009)
    o = [rbox("tay_ao", *ub, "jean_tay", .06, 40, sfold, ub), rbox("cua_tay", *cu, -.518, .518, z + .25, z + .53, "jean_tay", .035, 30, None, ub), rbox("ban_tay", a + .004, b - .004, -.496, .496, z, z + .32, "da", .06)] + button((a + b) / 2 + q * .33, -.53, z + .39, .03)
    return joint("tay_" + "tp"[q > 0], ((a + b) / 2, 0, ZT - .3), o, bodyj)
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

# ---------- tóc ----------
h = Head(crown=(.0, -.06)); L = h.lock; G = lambda *u: [(x, .2 + .08 * (i % 2), .92 - .1 * (i % 2)) for i, x in enumerate(u)]
def leaf(a, s0, s1, w, off, sway=5, lift=.07, d=.1, **k):
    if k.get("kind") == "blade": k["fine"] = True
    k.setdefault("ridge", .12); k.setdefault("peak", .45); k.setdefault("leaf", 1.5); L([(a - sway * .4, s0, off * .7), (a - sway, s0 + (s1 - s0) * .34, off), (a - sway * .3, s0 + (s1 - s0) * .7, off + .015), (a + sway, s1, off + lift)], w, d, **k)
h.cap([(0, .66), (40, .74), (60, .96), (76, 1.12), (94, 1.12), (112, 1.35), (180, 1.6), (248, 1.35), (266, 1.12), (284, 1.12), (300, .96), (320, .74)], .05)
# gáy, sau đầu
for i, a in enumerate((112, 130, 147, 164, 180, 196, 213, 230, 248)): leaf(a, 1.0, (1.2, 1.36, 1.6, 1.7, 1.78, 1.7, 1.6, 1.36, 1.2)[i], .13, .05, (6, -5, 5, -4, 4, 5, -5, 5, -6)[i], .12, .08, cuts=G(.1))
for a, e, k in ((108, 1.14, 7), (130, 1.3, -6), (155, 1.52, 6), (180, 1.6, -6), (205, 1.52, 6), (230, 1.3, 6), (252, 1.14, -7)): leaf(a, .6, e, .2, .08, k, .1, cuts=G(-.4, .3))
for a, e, k in ((118, 1.1, 8), (146, 1.2, -7), (172, 1.24, 7), (199, 1.2, -7), (226, 1.16, 7), (246, 1.08, -8)): leaf(a, .3, e, .22, .13, k, .11, cuts=G(-.35, .1, .45))
for a, e, k in ((130, .8, 8), (160, .92, -7), (190, .9, 7), (220, .84, -8)): leaf(a, .03, e, .27, .18, k, .11, cuts=G(-.45, -.1, .35), d=.12)
# hai bên: ôm đầu, phần hất ra để lọn cong lo
for q, j in ((1, 0), (-1, .05)):
    for a, s0, e, w, o, k, l in ((98, .1, .96, .19, .05, 9, .02), (82, .1, .9 + j, .18, .05, -8, .02), (106, .05, .76 + j, .22, .08, 9, .02), (88, .05, .66, .2, .1, 9, .02), (92, .5, 1.12 + j, .13, .02, 7, .0), (76, .5, 1.2 - j, .12, .02, -6, -.01), (106, .5, 1.14, .14, .02, 6, .01), (68, .4, 1.1 + j, .13, .03, 5, .0)): leaf(q * a, s0, e, w, o, q * k, l, cuts=G(-.35, .3))
# lọn sát trán lấp khe
for a, e, k in ((-50, 1.0, 5), (-34, .88, -4), (-18, .84, 4), (-2, .82, -4), (14, .84, 4), (30, .88, 4), (48, 1.0, -5)): L([(a, .12, .06), (a - k, .4, .1), (a, .62, .09), (a + k, e, .06)], .15, .07, cuts=G(.2), leaf=1.5)
# mái: rẽ quanh giữa đỉnh, các mũi nhọn xuống chân mày
F = [([(-6, .05, .14), (-20, .26, .22), (-24, .52, .22), (-9, .78, .2), (5, .98, .15)], .24, .12), ([(-18, .05, .13), (-38, .28, .2), (-44, .56, .2), (-34, .78, .18), (-24, .95, .14)], .21, -.15), ([(-36, .05, .12), (-56, .34, .17), (-60, .66, .16), (-52, .88, .15), (-43, 1.04, .13)], .2, .1), ([(-58, .06, .11), (-74, .4, .11), (-74, .78, .1), (-68, 1.0, .08), (-60, 1.2, .09)], .17, 0),
     ([(4, .05, .15), (18, .26, .23), (24, .5, .23), (15, .72, .21), (4, .88, .17)], .22, -.15), ([(20, .05, .14), (38, .28, .21), (43, .56, .2), (32, .76, .19), (20, .92, .16)], .21, .15), ([(34, .05, .13), (54, .32, .18), (57, .64, .17), (50, .86, .16), (38, 1.02, .14)], .2, -.1), ([(52, .06, .11), (69, .38, .12), (71, .76, .11), (64, .98, .1), (55, 1.15, .1)], .17, .1)]
F.insert(0, ([(-3, .05, .1), (0, .28, .16), (1, .56, .17), (-3, .85, .13)], .26, 0))
for i, (p, w, r) in enumerate(F): L(p, w, .11, cuts=G(-.45, -.05, .38), ridge=r, leaf=1.35, peak=.42, root=.55)
B = dict(kind="blade", ridge=0, root=.3, peak=.4, leaf=1.4, fine=True)
for p in ([(-6, .06, .2), (-25, .3, .26), (-33, .58, .25), (-32, .92, .21)], [(4, .06, .21), (-4, .3, .27), (-8, .56, .26), (-12, .86, .21)], [(28, .06, .2), (44, .32, .26), (49, .62, .25), (46, 1.0, .2)]): L(p, .045, .05, **B)
# lọn cong hất ra: đầu lọn đo từ ảnh mẫu, lặp lại quanh đầu cho góc nghiêng và sau
def rot(P, d): c, n = math.cos(math.radians(d)), math.sin(math.radians(d)); return [(x * c - y * n, x * n + y * c, z) for x, y, z in P]
def flick(tip, w, d=0, y=0, k=1.0, **o):
    """gốc nằm trong khối tóc, chạy men theo dáng đầu rồi cong hất ra ở đầu lọn; bản rộng quay về phía nhìn"""
    x, z = px(*tip); q = 1 if x > 0 else -1; x = abs(x) * k; a = math.atan2(z - .72, x); R0 = math.hypot(x, z - .72); on = lambda da, r: (q * r * math.cos(a + math.radians(da)), y, .72 + r * math.sin(a + math.radians(da)))
    P = [on(50, .7), on(36, .80), on(21, .855), on(8, (R0 + .86) / 2 + .015), on(1, R0 + .07)]; b = (P[0][0], y + 1, P[0][2] - .15); h.free(rot(P, d), rot([b], d)[0], w, .09, root=.45, peak=.45, leaf=1.15, ridge=.1, cuts=[(.15, .15, .8)], **o)
TL = [((206, 150), .12), ((204, 172), .11), ((204, 217), .11), ((220, 244), .1), ((210, 196), .1), ((232, 116), .12)]; TR = [((431, 166), .12), ((431, 187), .11), ((425, 223), .11), ((413, 243), .1), ((428, 205), .1), ((409, 124), .12)]
for i, (t, w) in enumerate(TL + TR):
    q = -1 if t[0] < 318 else 1; flick(t, w, y=(-.24, .0, -.16, -.28, .08, -.2)[i % 6])
    for d, dz in ((32, 9), (62, -8)): flick((t[0], t[1] + dz * (-1) ** i), w * 1.1, d=q * d, y=(.05, -.05)[i % 2], k=.98)
# đỉnh: tách chữ V, hai lọn mảnh cong lên
c0 = (0, .0, .9)
for q in (-1, 1):
    for P, w, bk in (([(.03, -.1, 1.5), (.16, -.14, 1.67), (.36, -.16, 1.66), (.54, -.17, 1.52), (.66, -.18, 1.52)], .13, (.1, .9, 1.0)), ([(.03, -.24, 1.46), (.15, -.38, 1.58), (.34, -.46, 1.5), (.5, -.5, 1.3), (.64, -.52, 1.26)], .14, (.1, .6, .8)), ([(.02, .1, 1.5), (.2, .14, 1.66), (.44, .16, 1.6), (.64, .16, 1.4), (.78, .16, 1.38)], .16, (.1, -.6, .8)), ([(.03, .25, 1.48), (.2, .4, 1.58), (.4, .5, 1.44), (.54, .6, 1.24), (.64, .68, 1.24)], .17, (0, 0, .7))): h.free([(q * x, y, z) for x, y, z in P], (q * bk[0], *bk[1:]), w, .1, root=.5, peak=.4, leaf=1.25, ridge=.1, cuts=[(-.35, .15, .8), (.3, .2, .85)])
c0 = (0, 1, 1.3)
h.free([(-.02, -.1, 1.56), (-.06, -.14, 1.72), (-.18, -.16, 1.82), (-.32, -.16, 1.835), (-.47, -.16, 1.78)], c0, .055, .05, root=.5, peak=.45, leaf=1.3, ridge=0); h.free([(.03, -.1, 1.56), (.1, -.14, 1.7), (.22, -.16, 1.79), (.34, -.16, 1.79), (.46, -.16, 1.72)], c0, .06, .05, root=.5, peak=.45, leaf=1.3, ridge=0)
bpy.ops.object.select_all(action="DESELECT"); hair = h.build("toc", voxel=.0085, smooth=4, gw=.0105); hair.location.z = ZT; hair.data.materials.clear(); hair.data.materials.append(M["toc"])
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
    k = .7 * k / 1.5 if NHAP else k; sc.render.resolution_x, sc.render.resolution_y = int(res[0] * k), int(res[1] * k); sc.render.filepath = os.path.join(OUT, path); bpy.ops.render.render(write_still=True)
sc.render.engine = "CYCLES"; sc.cycles.samples = 12 if NHAP else 64; sc.render.use_persistent_data = True; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"
try: p = C.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
except Exception as e: print("CPU", e)
GOC = os.environ.get("GOC", "0,1,2,3").split(","); sau = "_nhap" if NHAP else ""
def turn(d): g.rotation_euler.z = math.radians(d); C.view_layer.update()
for i, (ten, xoay, kw) in enumerate((("", 0, {}), ("_mat", 0, dict(tz=ZT + .72, frame=2.5, el=1, res=(900, 900), k=1.2)), ("_nghieng", -35, dict(el=6)), ("_sau", 180, {}))):
    if str(i) in GOC: t1 = time.time(); turn(xoay); shot(f"gach{ten}{sau}.png", **kw); print("ANH", ten, round(time.time() - t1, 1), "s")
turn(0)
if not NHAP and "0" in GOC:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "gach.blend")); bpy.ops.object.select_all(action="DESELECT")
    for o in [g, *g.children_recursive]: o.select_set(True)
    for o in g.children_recursive:  # GLB nhẹ: giảm lưới và cỡ ảnh, file .blend giữ bản đầy đủ
        if o.type == "MESH" and len(o.data.polygons) > 1500: dc = o.modifiers.new("giam", "DECIMATE"); dc.ratio = .05 if o == hair else .22
    for im in bpy.data.images:
        if im.size[0] > 1024: im.scale(1024, max(1, round(1024 * im.size[1] / im.size[0])))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "gach.glb"), export_format="GLB", use_selection=True, export_apply=True, export_image_format="JPEG", export_image_quality=88)
print("XONG", round(time.time() - t0, 1), "s")
