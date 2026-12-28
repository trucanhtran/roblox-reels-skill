// Clay hair. Two tools, both working on the surface of the head:
//   lock(path)  a thick comma-shaped clump whose centre line is drawn in (deg, s, off): deg around the head (0 = face, 90 = its left),
//               s from the crown (0) over ear height (1) down to the chin line (about 1.9), off = distance from the scalp.
//   mass(edge)  one smooth thick shell with a drawn hairline and optional soft relief.
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
type P3 = [number, number, number?];
const V = THREE.Vector3, EQ = .7, NN = 2.5, R = [.765, .765, .775], rad = Math.PI / 180;
export type Relief = (deg: number, s: number) => number;

export class Sculpt {
  geos: THREE.BufferGeometry[] = [];
  crown: [number, number] = [0, -.12];
  at(deg: number, s: number, off = 0) {
    const th = deg * rad, ph = Math.max(0, Math.min(1, s)) * Math.PI / 2, h = Math.sin(ph), a = h * Math.sin(th), b = Math.cos(ph), c = h * Math.cos(th);
    const k = Math.pow(Math.pow(Math.abs(a), NN) + Math.pow(Math.abs(b), NN) + Math.pow(Math.abs(c), NN), -1 / NN), low = Math.max(0, s - 1), f = (1 - ph / (Math.PI / 2)) ** 2, tuck = 1 - .2 * Math.max(0, low - .55) ** 1.5;
    return new V(a * k * (R[0] + off) * tuck + this.crown[0] * f, EQ + b * k * (R[1] + off) - low * .8, c * k * (R[2] + off) * tuck + this.crown[1] * f);
  }
  normal(deg: number, s: number) { const e = .02, p = this.at(deg, s), q = Math.max(.04, s), a = this.at(deg + 3, q).sub(this.at(deg - 3, q)), b = this.at(deg, q + e).sub(this.at(deg, q - e)), n = b.cross(a); if (n.dot(p.sub(new V(0, EQ - Math.max(0, s - 1) * .8, 0))) < 0) n.negate(); return n.normalize(); }
  private push(pos: number[], col: number[], idx: number[]) { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); this.geos.push(g.toNonIndexed()); }
  /** ribbon of clay along world points with given face normals */
  sweep(pts: THREE.Vector3[], nor: THREE.Vector3[], w: number, d: number, o: { root?: number; peak?: number; tone?: number; round?: number } = {}) {
    const N = pts.length - 1, M = 20, pos: number[] = [], col: number[] = [], idx: number[] = [], root = o.root ?? .45, peak = o.peak ?? .5, tone = o.tone ?? 1;
    for (let i = 0; i <= N; i++) {
      const t = i / N, tan = pts[Math.min(N, i + 1)].clone().sub(pts[Math.max(0, i - 1)]).normalize(), up = nor[i].clone().addScaledVector(tan, -nor[i].dot(tan)).normalize(), side = new V().crossVectors(tan, up);
      const q = t < peak ? root + (1 - root) * Math.sin(t / peak * Math.PI / 2) : Math.pow(Math.max(0, Math.cos((t - peak) / (1 - peak) * Math.PI / 2)), o.round ?? .82), dd = d * Math.min(1, Math.pow(q, .8) * 1.05);
      for (let j = 0; j < M; j++) { const a = j / M * Math.PI * 2, x = Math.cos(a), y = Math.sin(a), h = y > 0 ? Math.pow(y, 1.15) : y * .4, p = pts[i].clone().addScaledVector(side, x * w * q).addScaledVector(up, h * dd);
        pos.push(p.x, p.y, p.z); const sh = tone * (y < -.05 ? .5 : .58 + .42 * Math.pow(Math.max(0, y), .55)) * (.82 + .18 * Math.min(1, t * 4)); col.push(sh, sh, sh); }
    }
    for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) { const a = i * M + j, b = i * M + (j + 1) % M, c = a + M, e = b + M; idx.push(a, b, c, b, e, c); }
    this.push(pos, col, idx);
  }
  lock(path: P3[], w0 = .2, d0 = .1, o: { root?: number; peak?: number; tone?: number; round?: number; twist?: number } = {}) {
    const w = w0 * 1.26, d = d0 * .92, cv = new THREE.CatmullRomCurve3(path.map(([a, s, f]) => new V(a / 60, s, f ?? .05)), false, "catmullrom", .5), N = 34, pts: THREE.Vector3[] = [], nor: THREE.Vector3[] = [];
    for (let i = 0; i <= N; i++) { const t = i / N, q = cv.getPoint(t); pts.push(this.at(q.x * 60, Math.max(0, q.y), q.z)); const n = this.normal(q.x * 60, q.y); if (o.twist) { const tn = cv.getTangent(t), sd = this.at(q.x * 60 + 2, q.y).sub(this.at(q.x * 60 - 2, q.y)).normalize(); n.addScaledVector(sd, o.twist * t * t * Math.sign(tn.x || 1)); } nor.push(n.normalize()); }
    this.sweep(pts, nor, w, d, o);
  }
  /** a free clump in space (tufts, tails, buns): points and a centre the face looks away from */
  free(p: [number, number, number][], w: number, d: number, away: [number, number, number], o: { root?: number; peak?: number; tone?: number; round?: number } = {}) { const cv = new THREE.CatmullRomCurve3(p.map((q) => new V(...q))), N = 40, pts = cv.getPoints(N), n = pts[0].clone().sub(new V(...away)), nor: THREE.Vector3[] = [];
    pts.forEach((_, i) => { const t = pts[Math.min(N, i + 1)].clone().sub(pts[Math.max(0, i - 1)]).normalize(); n.addScaledVector(t, -n.dot(t)).normalize(); nor.push(n.clone()); }); this.sweep(pts, nor, w, d, o); }
  /** closed periodic curve through [deg, value] points */
  static loop(k: [number, number][]) { const a = [...k].sort((x, y) => x[0] - y[0]), n = a.length; return (deg: number) => { const x = ((deg % 360) + 360) % 360; let i = a.findIndex((q) => q[0] > x); if (i < 0) i = n; const g = (m: number): [number, number] => { const w = Math.floor(m / n), q = a[((m % n) + n) % n]; return [q[0] + 360 * w, q[1]]; }, [p0, p1, p2, p3] = [g(i - 2), g(i - 1), g(i), g(i + 1)], t = (x - p1[0]) / (p2[0] - p1[0]), h = p2[0] - p1[0], m1 = (p2[1] - p0[1]) / (p2[0] - p0[0]) * h, m2 = (p3[1] - p1[1]) / (p3[0] - p1[0]) * h; return (2 * t ** 3 - 3 * t * t + 1) * p1[1] + (t ** 3 - 2 * t * t + t) * m1 + (-2 * t ** 3 + 3 * t * t) * p2[1] + (t ** 3 - t * t) * m2; }; }
  mass(edge: (deg: number) => number, thick: number | Relief = .1, relief: Relief = () => 0, tone = 1) {
    const A = 180, B = 56, pos: number[] = [], col: number[] = [], idx: number[] = [], T = typeof thick === "number" ? () => thick : thick;
    for (let i = 0; i <= B; i++) for (let j = 0; j < A; j++) {
      const deg = j / A * 360, e = edge(deg), u = i / (B - 6), lip = Math.min(1, u), s = i <= B - 6 ? .015 + (e - .015) * u : e - (i - (B - 6)) / 6 * .07, body = T(deg, s), rl = i <= B - 6 ? relief(deg, s) : 0;
      const k = Math.sqrt(Math.max(0, 1 - Math.pow(Math.max(0, (lip * e - (e - .11)) / .11), 2.4))), off = i <= B - 6 ? .008 + (body + rl) * k : .0 - (i - (B - 6)) / 6 * .03, p = this.at(deg, s, off); pos.push(p.x, p.y, p.z);
      const sh = tone * (i > B - 6 ? .5 : (.7 + .3 * k) * (1 + Math.max(-.34, Math.min(.05, rl * 5)))); col.push(sh, sh, sh);
    }
    for (let i = 0; i < B; i++) for (let j = 0; j < A; j++) { const a = i * A + j, b = i * A + (j + 1) % A, c = a + A, e = b + A; idx.push(a, c, b, b, c, e); }
    this.push(pos, col, idx);
  }
  ball(c: [number, number, number], r: [number, number, number], relief: (a: number, b: number) => number = () => 0) { const g = new THREE.SphereGeometry(1, 48, 32), p = g.attributes.position, col: number[] = []; for (let i = 0; i < p.count; i++) { const v = new V().fromBufferAttribute(p, i), h = relief(Math.atan2(v.x, v.z), v.y); p.setXYZ(i, c[0] + v.x * r[0] * (1 + h), c[1] + v.y * r[1] * (1 + h), c[2] + v.z * r[2] * (1 + h)); const sh = 1 + Math.max(-.4, h * 4); col.push(sh, sh, sh); } g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); g.deleteAttribute("uv"); g.computeVertexNormals(); this.geos.push(g.toNonIndexed()); }
  mesh(mat: THREE.Material) { const m = new THREE.Mesh(mergeGeometries(this.geos), mat); m.castShadow = m.receiveShadow = true; return m; }
}
const gro = (deg: number, c: number, w: number) => { const x = ((deg - c + 540) % 360) - 180; return Math.exp(-(x / w) * (x / w)); }; // a soft groove line

const flip = (p: P3[]): P3[] => p.map(([a, s, f]) => [-a, s, f]);
/** a row of clumps that all leave the whorl turning the same way, then swing and flick */
const row = (h: Sculpt, list: [number, number][], o: { turn?: number; from?: number; lift?: number; out?: number; swing?: number; w?: number; d?: number }) => { const po = list.filter((q) => q[0] > 0), ne = list.filter((q) => q[0] < 0);
  if (po.length && ne.length) { const m = (Math.max(...po.map((q) => q[0])) + Math.min(...ne.map((q) => q[0])) + 360) / 2 + (o.swing ?? 13) * .4, e = po[po.length - 1][1] + .03, f = o.from ?? .08, L = (o.lift ?? .1) - .035, g = (t: number) => f + (e - f) * t; h.lock([[m + 4, g(0), L * .6], [m + 8, g(.3), L], [m - 5, g(.66), L + .01], [m - 3, g(.85), L + .05], [m + 7, e, L + .12]], (o.w ?? .22) * 1.15, o.d ?? .11); }
  list.forEach(([a, e]) => { const k = a > 0 ? 1 : -1, T = o.turn ?? 20, f = o.from ?? .08, L = o.lift ?? .1, S = o.swing ?? 13, g = (t: number) => f + (e - f) * t; h.lock([[a - k * T, g(0), L * .6], [a - k * (T + 3), g(.3), L], [a - k * T * .55, g(.66), L + .02], [a + k * S * .3, g(.87), L + (o.out ?? .15) * .45], [a + k * S, e, L + (o.out ?? .15)]], o.w ?? .22, o.d ?? .11); }); };

export const CLAY: Record<string, (h: Sculpt) => void> = {
  // Bin: tousled, layers swing and flick out, leaf cowlick
  bin: (h) => {
    h.mass(Sculpt.loop([[0, .7], [40, .76], [62, 1.2], [100, 1.35], [180, 1.62], [260, 1.35], [298, 1.2], [320, .76]]), .06, undefined, .86);
    row(h, [[112, 1.56], [138, 1.74], [163, 1.84], [186, 1.86], [-150, 1.8], [-126, 1.7], [-106, 1.56]], { from: .55, lift: .06, out: .16, turn: 14, w: .2 });
    row(h, [[82, 1.4], [106, 1.36], [132, 1.36], [158, 1.4], [184, 1.42], [-152, 1.4], [-126, 1.36], [-102, 1.36], [-80, 1.4]], { from: .14, lift: .12, out: .2, turn: 22 });
    row(h, [[74, 1.06], [108, 1.0], [144, .96], [182, .98], [-142, .96], [-108, 1.0], [-74, 1.06]], { from: .05, lift: .18, out: .2, turn: 28, swing: 16, w: .24, d: .12 });
    h.lock([[58, .1, .08], [55, .5, .13], [61, .92, .13], [54, 1.28, .1], [39, 1.5, .13]], .15, .1); h.lock([[-57, .1, .08], [-54, .5, .13], [-60, .92, .13], [-52, 1.26, .1], [-36, 1.46, .13]], .15, .1);
    h.lock([[44, .06, .1], [47, .4, .16], [41, .74, .16], [26, 1.0, .17]], .19, .12); h.lock([[-48, .06, .1], [-51, .4, .16], [-45, .76, .16], [-30, 1.04, .17]], .19, .12);
    h.lock([[26, .05, .11], [30, .38, .18], [25, .68, .18], [10, .92, .18]], .18, .12); h.lock([[-30, .05, .12], [-35, .36, .18], [-29, .7, .18], [-12, .98, .18]], .2, .13); h.lock([[2, .05, .14], [-7, .32, .21], [-5, .62, .21], [9, .85, .21]], .19, .13);
    h.free([[0, 1.46, -.12], [-.09, 1.66, -.1], [.02, 1.86, -.06], [.22, 1.94, 0], [.44, 1.82, .06]], .17, .09, [0, 1.4, -1.6], { root: .35, peak: .5 });
  },
  // Anh Hai: wolf cut, feathered crown, long S-shaped nape and cheek wisps
  haiBro: (h) => {
    h.mass(Sculpt.loop([[0, .7], [40, .74], [64, 1.25], [120, 1.55], [180, 1.7], [240, 1.55], [296, 1.25], [320, .74]]), .06, undefined, .86);
    for (const [a, e, k] of [[112, 2.1, 1], [134, 2.3, -1], [157, 2.42, 1], [180, 2.5, -1], [203, 2.42, 1], [226, 2.3, -1], [248, 2.1, 1]]) h.lock([[a, .8, .04], [a - k * 5, 1.3, .06], [a + k * 5, 1.76, .02], [a - k * 9, e, .15]], .16, .1);
    for (const q of [1, -1]) { const m = (p: P3[]) => (q > 0 ? p : flip(p)); h.lock(m([[72, .5, .05], [70, 1.0, .1], [62, 1.5, .08], [69, 1.95, .1], [57, 2.3, .2]]), .13, .09); }
    row(h, [[92, 1.66], [116, 1.6], [142, 1.58], [168, 1.6], [194, 1.58], [-140, 1.58], [-116, 1.6], [-92, 1.66]], { from: .16, lift: .11, out: .22, turn: 16, swing: 15 });
    row(h, [[70, 1.1], [102, 1.04], [136, 1.0], [172, 1.0], [-152, 1.0], [-118, 1.02], [-84, 1.08]], { from: .05, lift: .19, out: .2, turn: 26, swing: 12, w: .25, d: .12 });
    h.lock([[50, .06, .1], [54, .45, .17], [50, .85, .16], [37, 1.2, .15]], .17, .11); h.lock([[-52, .06, .1], [-56, .45, .17], [-52, .85, .16], [-39, 1.22, .15]], .17, .11);
    h.lock([[-34, .05, .12], [-38, .4, .18], [-32, .74, .18], [-16, .99, .18]], .18, .12); h.lock([[-12, .05, .13], [-16, .38, .2], [-10, .68, .2], [5, .9, .2]], .18, .12); h.lock([[32, .05, .11], [32, .4, .17], [35, .74, .17], [25, 1.0, .17]], .16, .11); h.lock([[10, .05, .14], [10, .38, .21], [14, .66, .21], [26, .87, .2]], .16, .11);
  },
  // Cô Sáu: broad soft waves, parted off centre, a snail curl on the forehead
  sau: (h) => { h.crown = [.06, -.06];
    h.mass(Sculpt.loop([[0, .66], [40, .72], [58, 1.25], [80, 1.5], [102, 1.42], [124, 1.6], [150, 1.56], [180, 1.72], [210, 1.56], [236, 1.6], [258, 1.42], [280, 1.5], [302, 1.25], [320, .72]]), .1, undefined, .86);
    h.lock([[196, .1, .08], [188, .45, .15], [200, .9, .19], [190, 1.35, .17], [200, 1.72, .26]], .25, .13);
    for (const [a, k] of [[88, 1], [116, 1], [144, 1], [172, 1], [-140, -1], [-112, -1], [-86, -1]]) h.lock([[a - k * 8, .1, .07], [a - k * 15, .5, .14], [a + k * 1, .92, .19], [a - k * 6, 1.32, .18], [a + k * 12, 1.68, .3]], .23, .13, { peak: .5 });
    h.lock([[200, .05, .1], [192, .34, .19], [204, .7, .23], [196, 1.0, .23], [208, 1.3, .32]], .25, .14);
    for (const [a, k] of [[76, 1], [110, 1], [146, 1], [178, 1], [-126, -1], [-84, -1]]) h.lock([[a - k * 10, .05, .1], [a - k * 20, .32, .19], [a - k * 4, .66, .24], [a - k * 9, .96, .24], [a + k * 11, 1.27, .37]], .24, .14, { peak: .48 });
    for (const q of [1, -1]) { const m = (p: P3[]) => (q > 0 ? p : flip(p)); h.lock(m([[46, .1, .1], [63, .45, .17], [55, .88, .19], [64, 1.24, .17], [51, 1.6, .17]]), .18, .12, { peak: .5 }); }
    h.lock([[14, .06, .12], [36, .26, .2], [48, .54, .23], [40, .84, .22], [55, 1.12, .3]], .23, .14, { peak: .42 }); h.lock([[4, .06, .13], [-26, .24, .22], [-47, .5, .25], [-40, .84, .23], [-56, 1.13, .31]], .24, .15, { peak: .42 });
    h.lock([[6, .08, .15], [-12, .3, .24], [-24, .55, .25], [-18, .8, .23], [-4, .9, .22], [4, .79, .22], [-4, .7, .23], [-9, .78, .24]], .15, .11, { peak: .35, round: .55 });
  },
  // Chú Bảy: low mass, side part, four broad pieces combed over the top
  bay: (h) => { h.crown = [.3, -.1];
    h.mass(Sculpt.loop([[0, .58], [22, .55], [40, .52], [56, .8], [70, 1.1], [82, 1.36], [98, 1.16], [130, 1.42], [180, 1.58], [230, 1.42], [262, 1.16], [278, 1.36], [290, 1.1], [304, .8], [320, .54], [340, .56]]), .1, (d, s) => -.022 * [130, 165, 200, 235].reduce((q, c) => q + gro(d, c, 5), 0) * Math.min(1, s * 1.5));
    h.lock([[70, .42, .08], [30, .34, .17], [-34, .44, .19], [-72, .74, .15], [-92, 1.04, .16]], .24, .13, { root: .5, peak: .4 }); h.lock([[62, .48, .08], [26, .46, .18], [-20, .56, .21], [-50, .76, .18], [-66, 1.0, .16]], .2, .13, { root: .5, peak: .4 });
    h.lock([[54, .52, .08], [28, .56, .17], [-2, .6, .22], [-28, .66, .23], [-46, .62, .3]], .16, .13, { root: .5, peak: .5 });
    h.lock([[52, .5, .08], [70, .6, .15], [92, .82, .15], [112, 1.12, .2]], .2, .11, { root: .5 });  },
  // Má: big smooth mass, puffed wave of a fringe, soft bun
  ma: (h) => { h.crown = [0, -.2];
    h.mass(Sculpt.loop([[0, .7], [14, .76], [30, .74], [44, .88], [60, 1.14], [70, 1.44], [80, 1.38], [100, 1.14], [140, 1.32], [180, 1.36], [220, 1.32], [260, 1.14], [280, 1.38], [290, 1.44], [300, 1.14], [316, .88], [332, .74], [346, .68]]), .09, (d, s) => -.03 * (gro(d, 128, 6) + gro(d, 162, 6) + gro(d, 198, 6) + gro(d, 232, 6)) * Math.min(1, s * 2));
    h.lock([[-10, .16, .07], [10, .34, .14], [34, .56, .17], [50, .84, .14], [52, 1.34, .13]], .24, .15, { root: .3, peak: .45, round: 1 }); h.lock([[-6, .16, .07], [-22, .36, .15], [-40, .58, .18], [-53, .86, .14], [-54, 1.36, .13]], .23, .15, { root: .3, peak: .45, round: 1 }); h.lock([[-14, .2, .1], [-6, .42, .19], [8, .62, .2], [26, .74, .19], [40, .72, .24]], .19, .13, { root: .3 });
    h.ball([0, 1.74, -.3], [.39, .33, .39], (a, b) => -.1 * Math.pow(Math.max(0, Math.cos(2.5 * (a * .8 + b * 2))), 10)); h.free([[.26, 1.56, -.42], [.44, 1.68, -.56], [.46, 1.9, -.62], [.36, 2.02, -.6]], .09, .06, [0, 1.6, -.3]); },
  // Bà bán rau: long heavy curtain, ends turned in, hooked front pieces
  baCho: (h) => { h.crown = [0, .06];
    h.mass(Sculpt.loop([[0, .62], [30, .68], [50, 1.0], [62, 2.3], [84, 2.66], [104, 2.6], [130, 2.76], [156, 2.68], [180, 2.82], [206, 2.7], [232, 2.76], [256, 2.6], [276, 2.66], [298, 2.3], [310, 1.0], [330, .68]]), (d, s) => .1 + .07 * Math.sin(Math.min(1, s / 2.3) * Math.PI), (d, s) => -.032 * [84, 113, 147, 181, 216, 246, 277].reduce((q, c) => q + gro(d, c + Math.sin(s * 2.4 + c) * 5, 4.5), 0) * Math.min(1, s * 1.5));
    for (const q of [1, -1]) { const m = (p: P3[]) => (q > 0 ? p : flip(p)); h.lock(m([[2, .26, .1], [24, .44, .18], [45, .76, .2], [54, 1.16, .17], [49, 1.6, .14], [32, 1.82, .16]]), .2, .12, { root: .3, peak: .45 }); h.lock(m([[18, .2, .1], [52, .48, .18], [67, 1.0, .2], [70, 1.7, .18], [61, 2.35, .13], [44, 2.66, .17]]), .21, .12, { root: .35, peak: .5 }); } },
  // Tèo: cropped mass with a rolling edge, fat tufts pushed up and forward
  teo: (h) => { h.mass(Sculpt.loop([[0, .72], [16, .8], [32, .68], [46, .8], [56, .94], [66, 1.2], [77, 1.24], [92, 1.02], [130, 1.3], [180, 1.42], [230, 1.3], [268, 1.02], [283, 1.24], [294, 1.2], [304, .94], [316, .72], [334, .82], [348, .74]]), .1);
    h.lock([[70, .16, .05], [58, .3, .11], [52, .46, .13], [64, .6, .2]], .14, .12, { root: .7, peak: .4 }); h.lock([[30, .1, .06], [16, .26, .14], [14, .42, .17], [32, .56, .25]], .16, .14, { root: .7, peak: .4 }); h.lock([[-40, .12, .06], [-38, .3, .13], [-26, .48, .16], [-8, .58, .24]], .17, .14, { root: .7, peak: .4 }); },
  // Bé Na: smooth cap, thick fringe in three pieces, two fat S-shaped tails
  na: (h) => { h.mass(Sculpt.loop([[0, .66], [40, .74], [56, 1.0], [70, 1.32], [100, 1.2], [140, 1.36], [180, 1.42], [220, 1.36], [260, 1.2], [290, 1.32], [304, 1.0], [320, .74]]), .09, (d, s) => -.035 * (gro(d, 180 + Math.sin(s * 5) * 5, 4) + .7 * gro(d, 140, 5) + .7 * gro(d, 220, 5)) * Math.min(1, s * 2));
    h.lock([[36, .08, .08], [43, .4, .15], [39, .72, .15], [25, .96, .16]], .24, .14); h.lock([[-34, .08, .08], [-43, .4, .15], [-41, .74, .15], [-27, .99, .16]], .24, .14); h.lock([[6, .06, .1], [-7, .34, .19], [-7, .64, .2], [7, .88, .19]], .24, .14);
    for (const q of [1, -1]) { h.lock((q > 0 ? (p: P3[]) => p : flip)([[52, .3, .08], [59, .8, .12], [54, 1.2, .1], [41, 1.5, .14]]), .12, .09); h.ball([q * .82, 1.2, -.12], [.12, .14, .14]);
      const T = (p: [number, number, number][], w: number, d: number) => h.free(p, w, d, [q * .9, .3, -.12], { root: .4, peak: .4, round: .8 });
      T([[q * .84, 1.18, -.12], [q * 1.12, 1.36, -.12], [q * 1.36, 1.06, -.1], [q * 1.28, .62, -.1], [q * 1.2, .26, -.1], [q * 1.36, -.04, -.08]], .25, .17); T([[q * .84, 1.18, -.1], [q * 1.04, 1.32, .08], [q * 1.16, .98, .18], [q * 1.08, .56, .16], [q * 1.02, .24, .1], [q * 1.12, .04, .1]], .18, .13); T([[q * .84, 1.18, -.14], [q * 1.04, 1.3, -.32], [q * 1.16, .94, -.42], [q * 1.08, .52, -.4], [q * 1.04, .2, -.32], [q * 1.16, .02, -.34]], .18, .13); } },
};
