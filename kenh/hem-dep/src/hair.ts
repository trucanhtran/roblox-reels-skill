// 3D hair as sculpted clumps: few, big, smooth locks that leave the crown, hug the head and end in a curved point.
// Form comes from the shapes and from light/dark clumps side by side, not from drawn strands (kenh/reference/toc-khoi-12-kieu.webp).
// Head space: the head box is 1.25 wide, y 0..1.25, face on +z. th = 0 is the front, + is the figure's left (+x).
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { canvasTex, rng } from "./kit";

export type HairStyle = "spiky" | "messy" | "curtain" | "undercut" | "bowl" | "swept" | "slick" | "wolf" | "curly" | "buzz" | "hawk" | "long" | "pony" | "braid" | "bun" | "afro" | "twin" | "hime" | "layered" | "bob" | "bobcurl";
export type Clip = { kind: "star" | "bow" | "band"; color: string };
type S = { to: number; w?: number; d?: number; off?: number; part?: [number, number]; flare?: number; lift?: number; up?: number; curl?: number; turns?: number; bend?: number; tone?: number; tuck?: number; hook?: number; flick?: number };
const V3 = THREE.Vector3, EQ = .7, T = .011;
const RX = .785, RY = .79, RZ = .795, NN = 2.45; // rounded-box head the hair lies on

const onHead = (th: number, phi: number, off: number) => { // phi 0 = crown, PI/2 = ear height
  const h = Math.sin(phi), a = h * Math.sin(th), b = Math.cos(phi), c = h * Math.cos(th), k = Math.pow(Math.pow(Math.abs(a), NN) + Math.pow(Math.abs(b), NN) + Math.pow(Math.abs(c), NN), -1 / NN);
  return new V3(a * k * (RX + off), EQ + b * k * (RY + off), c * k * (RZ + off));
};
/** a flattened tapered ribbon along points; round tip or point */
const ribbon = (pts: THREE.Vector3[], w: number, d: number, tone: number, grow = 0, center = new V3(0, EQ, 0), blunt = false, fine?: { s: number; o: number; e: number; f: number }) => {
  const N = fine ? 14 : 20, M = fine ? 4 : 18, tg: number[] = [], cv = new THREE.CatmullRomCurve3(pts, false, "centripetal"), pos: number[] = [], uv: number[] = [], col: number[] = [], idx: number[] = [];
  for (let i = 0; i <= N; i++) {
    const t = 1 - Math.pow(1 - i / N, 1.7), p = cv.getPointAt(t), tan = cv.getTangentAt(t), out = p.clone().sub(center); if (p.y < EQ) out.y = 0; out.addScaledVector(tan, -out.dot(tan)); if (out.lengthSq() < 1e-6) out.set(0, 0, 1); out.normalize();
    const side = new V3().crossVectors(tan, out).normalize(), end = blunt ? (t > .94 ? .72 : 1) : Math.pow(Math.max(0, 1 - Math.pow(t, 2.1)), 1.02), q = Math.min(1, .5 + t * 1.5) * end;
    if (grow && i === N) p.addScaledVector(tan, grow * 1.5);
    if (fine) p.addScaledVector(side, fine.s * Math.min(1, .5 + t * 1.6) + fine.f * t * t * t).addScaledVector(out, fine.o * Math.min(1, .4 + t * 3) * (1 - t * .4) + Math.abs(fine.f) * .5 * t * t * t).addScaledVector(tan, fine.e * t * t);
    for (let j = 0; j <= M; j++) { const a = j / M * Math.PI * 2, v = p.clone().addScaledVector(side, Math.cos(a) * (w * q + (q ? grow : 0))).addScaledVector(out, Math.sin(a) * (d * Math.min(1, q * 1.5) * (Math.sin(a) > 0 ? 1.25 : .6) + (q ? grow : 0))); pos.push(v.x, v.y, v.z); uv.push(j / M, 1 - t); col.push(tone, tone, tone); tg.push(tan.x, tan.y, tan.z); }
  }
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) { const a = i * (M + 1) + j, b = a + 1, c = a + M + 1, e = c + 1; idx.push(a, c, b, b, c, e); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); g.setAttribute("hairT", new THREE.Float32BufferAttribute(tg, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
};
const texCache = new Map<string, THREE.Texture>();
const hairTex = (color: string, tip: string) => {
  const k = color + tip; if (texCache.has(k)) return texCache.get(k)!;
  const mix = (a: string, b: string, q: number) => "#" + new THREE.Color(a).lerp(new THREE.Color(b), q).getHexString(), r = rng(91);
  const t = canvasTex(512, 1024, (g) => {
    const l = g.createLinearGradient(0, 0, 0, 1024); l.addColorStop(0, mix(color, "#1a0630", .34)); l.addColorStop(.2, color); l.addColorStop(.62, mix(color, tip, .25)); l.addColorStop(1, mix(color, tip, .8)); g.fillStyle = l; g.fillRect(0, 0, 512, 1024);
    for (let i = 0; i < 16; i++) { const x = r() * 512, w = 14 + r() * 40, dark = i % 2 === 0; g.globalAlpha = .1; g.fillStyle = dark ? mix(color, "#1a0630", .5) : mix(tip, "#ffffff", .2); g.beginPath(); g.moveTo(x, 0); g.quadraticCurveTo(x + w, 520, x + w * .4, 1024); g.lineTo(x - w * .4, 1024); g.quadraticCurveTo(x, 520, x, 0); g.fill(); } g.globalAlpha = 1;
  }); texCache.set(k, t); return t;
};

export const makeHair = (style: HairStyle, color: string, tip?: string, clip?: Clip) => {
  const r = rng(style.length * 97 + style.charCodeAt(0) * 3 + 5), geos: THREE.BufferGeometry[] = [], hull: THREE.BufferGeometry[] = [], G = new THREE.Group(), D = Math.PI / 180;
  const hi = tip ?? "#" + new THREE.Color(color).lerp(new THREE.Color("#ffffff"), .3).getHexString(), j = (k: number) => (r() - .5) * k;
  let turn = 0; const put = (pts: THREE.Vector3[], w: number, d: number, tone = [.8, 1.04, .92, 1.14][turn++ % 4], blunt = false, c?: THREE.Vector3) => { geos.push(ribbon(pts, w, d, tone, 0, c, blunt)); hull.push(ribbon(pts, w, d, 1, T, c, blunt));
    const n = 0; for (let i = 0; i < n; i++) { const u = (i + r()) / n * 2 - 1, fly = r() < .14; geos.push(ribbon(pts, .011 + r() * .017, .012, .72 + r() * .62, 0, c, blunt, { s: u * w * .86, o: d * Math.sqrt(Math.max(.1, 1 - u * u)) * .96, e: blunt ? 0 : j(.12), f: blunt ? 0 : fly ? j(.34) : u * .05 })); } };
  /** one strand from the crown (or parting) at azimuth deg down to height s.to */
  const strand = (deg: number, s: S, blunt = false) => {
    const th = deg * D, off = s.off ?? .02, [px, pz] = s.part ?? [0, -.1], pts: THREE.Vector3[] = [], out = new V3(Math.sin(th), 0, Math.cos(th)), side = new V3(out.z, 0, -out.x), phase = r() * 6;
    const walk: THREE.Vector3[] = []; for (let i = 0; i <= 40; i++) { const p = onHead(th, i / 40 * Math.PI / 2, off), k = 1 - i / 40; walk.push(p.add(new V3(px * k, 0, pz * k))); if (p.y <= s.to) break; }
    let y = walk[walk.length - 1].y; const base = walk[walk.length - 1].clone(); while (y > s.to + .02) { y = Math.max(s.to, y - .07); walk.push(new V3(base.x, y, base.z)); }
    const n = walk.length - 1, L = Math.max(.2, 1.3 - s.to);
    for (let i = 0; i <= 11; i++) { const u = i / 11, f = u * n, a = Math.floor(f), p = walk[a].clone().lerp(walk[Math.min(n, a + 1)], f - a), q = u * u;
      p.addScaledVector(out, (s.flare ?? 0) * q + (s.lift ?? 0) * u * q - (s.tuck ?? 0) * q * q * u); p.y += (s.up ?? 0) * u * q; p.addScaledVector(side, (s.bend ?? 0) * q);
      if (s.curl) { const a2 = phase + u * L * (s.turns ?? 9), m = Math.min(1, u * 3); p.addScaledVector(side, Math.sin(a2) * s.curl * m).addScaledVector(out, (Math.cos(a2) + .6) * s.curl * m); } if (s.hook && u > .62) { const z = (u - .62) / .38; p.addScaledVector(out, -s.hook * z * z); p.y += Math.abs(s.hook) * .42 * z * z * z; } pts.push(p); }
    if (!blunt && s.tone === undefined) { const k = s.flick ?? (r() > .5 ? 1 : -1) * (.05 + r() * .06); for (let i = 7; i <= 11; i++) { const z = (i - 6) / 5; pts[i].addScaledVector(side, k * z * z).addScaledVector(out, .05 * z * z); pts[i].y += .035 * z * z * z; } }
    put(pts, s.w ?? .2, s.d ?? .075, s.tone, blunt);
  };
  const ring = (n: number, from: number, to: number, f: (deg: number, i: number, u: number) => S, blunt = false) => { for (let i = 0; i < n; i++) { const u = n === 1 ? .5 : i / (n - 1), deg = from + (to - from) * u; strand(deg, f(deg, i, u), blunt); } };
  /** strands combed from the hairline over the top toward the back (slicked, tied up) */
  const combed = (n: number, end: number, vol = 0, spread = .62, start = 18) => { for (let i = 0; i < n; i++) { const x = (i / (n - 1) * 2 - 1), pts: THREE.Vector3[] = []; for (let k = 0; k <= 10; k++) { const a = (start + (end - start) * k / 10) * D, c = Math.cos(a), s = Math.sin(a), q = Math.pow(Math.pow(Math.abs(c), NN) + Math.pow(Math.abs(s), NN), -1 / NN), e = 1 - Math.pow(Math.abs(x), 3) * .16; pts.push(new V3(x * spread * (1 + .1 * s), EQ + s * q * (RY + .02 + vol * Math.sin(k / 10 * 3.1)) * e, c * q * (RZ + .01))); } put(pts, .16, .085); } };
  /** a tied bunch: strands from a tie point that arc along dir and fall */
  const tail = (at: THREE.Vector3, dir: THREE.Vector3, len: number, n: number, w: number, tie: string, curl = 0) => {
    for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, o = new V3(Math.cos(a), 0, Math.sin(a)), q = i % 3 ? w : w * .4, l = len * (.86 + r() * .22), pts: THREE.Vector3[] = [];
      for (let k = 0; k <= 9; k++) { const u = k / 9, p = at.clone().addScaledVector(dir, Math.sin(Math.min(1, u * 1.7) * 1.57) * .42).addScaledVector(o, q * Math.sin(Math.min(1, u * 1.5) * 1.75)); p.y += .2 * Math.sin(Math.min(1, u * 2.4) * 3.14) - l * Math.pow(u, 1.35); p.x += Math.sin(u * 5 + i) * curl; pts.push(p); } put(pts, w * .62, w * .3, undefined, false, at.clone().addScaledVector(dir, .35)); }
    const m = new THREE.Mesh(new THREE.TorusGeometry(.12, .055, 8, 18), new THREE.MeshPhongMaterial({ color: tie, shininess: 50 })); m.position.copy(at).addScaledVector(dir, .05); m.quaternion.setFromUnitVectors(new V3(0, 0, 1), dir.clone().normalize()); G.add(m);
  };
  const ball = (p: THREE.Vector3, q: number) => { const f = (z: number) => { const g = new THREE.SphereGeometry(z, 14, 10).translate(p.x, p.y, p.z), n = g.attributes.position.count, t = .86 + r() * .28; g.setAttribute("hairT", new THREE.Float32BufferAttribute(Array.from({ length: n * 3 }, (_, i) => (i % 3 === 1 ? 1 : 0)), 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(new Array(n * 3).fill(t), 3)); return g; }; geos.push(f(q)); hull.push(f(q + T)); };
  // the under layer: covers the scalp down to the ears and the nape, so gaps never show skin
  const under = (side = .55, back = .25, from = 42, brow = 1.12) => { ring(26, from, 318, (a) => ({ to: Math.abs(180 - a) < 75 ? back : side, w: .2, off: -.02, tone: .72 })); ring(9, -44, 44, () => ({ to: brow, w: .2, off: -.02, tone: .78 })); };
  const bangs = (n: number, f: (u: number, i: number) => Partial<S> & { to: number }, blunt = false, half = 46) => ring(n, -half, half, (_, i, u) => ({ w: .2, off: .07, d: .085, ...f(u * 2 - 1, i) }), blunt);

  switch (style) {
    case "messy": under(.5, .2); ring(12, 58, 302, (a, i) => ({ to: (Math.abs(180 - a) < 75 ? .0 : .3) + (i % 2) * .14, w: .2, off: .05, flare: .12 })); ring(9, 48, 312, (_, i) => ({ to: .56 + (i % 2) * .16, w: .23, off: .11, flare: .2, d: .1 })); for (const [a, to, b] of [[-46, .5, -.06], [-30, .78, .02], [-12, .84, .12], [8, .76, .16], [26, .86, .1], [44, .52, .06]]) strand(a, { to, w: .2, d: .09, off: .13, bend: b, flare: .06, part: [-.05, 0] }); put([new V3(.02, 1.46, -.08), new V3(-.14, 1.8, -.06), new V3(.06, 2.06, .02), new V3(.4, 2.0, .1), new V3(.56, 1.78, .12)], .1, .06, 1.08); break;
    case "spiky": under(.6, .4); ring(12, 40, 320, (_, i) => ({ to: .62 + (i % 2) * .2, w: .23, off: .06, lift: .42, up: .12 + (i % 2) * .16, d: .09 })); for (let i = 0; i < 17; i++) { const el = i < 10 ? .62 : 1.12, n = i < 10 ? 10 : 7, a = (i % 10) / n * Math.PI * 2 + (i < 10 ? 0 : .4), c = Math.cos(el), o = new V3(Math.sin(a) * c, Math.sin(el), Math.cos(a) * c), b = new V3(Math.sin(a) * .34 * (i < 10 ? 1.3 : .5), 1.2, Math.cos(a) * .34 * (i < 10 ? 1.3 : .5) - .06), l = .92 + (i % 3) * .14; put([b, b.clone().addScaledVector(o, l * .4), b.clone().addScaledVector(o, l * .75), b.clone().addScaledVector(o, l).add(new V3(j(.16), .06, -.12))], .2, .13); } bangs(6, (u, i) => ({ to: .92 + (i % 2) * .1, flare: .1, bend: u * .12, w: .17 })); break;
    case "curtain": under(.45, .25, 84, 1.17); ring(12, 72, 288, (_, i) => ({ to: .12 + (i % 2) * .08, w: .22, off: .07, flare: .12, hook: .2, flick: 0 })); for (const q of [-1, 1]) for (let i = 0; i < 5; i++) strand(q * (20 + i * 13), { to: [.34, .3, .24, .2, .16][i], w: .17, d: .09, off: .17 - i * .012, part: [q * .03, .36], bend: q * (.3 - i * .06), flare: .16, hook: .24, flick: q * -.05 }); break;
    case "undercut": ring(24, 50, 310, () => ({ to: .42, w: .16, off: -.05, tone: .55 })); ring(12, -60, 230, (_, i) => ({ to: 1.02 + j(.08), w: .2, off: .07 + (i % 2) * .04, part: [-.28, 0], flare: .08 })); for (let i = 0; i < 7; i++) strand(8 + i * 11, { to: .86 - i * .02 + (i % 2) * .08, w: .18, off: .13, part: [-.36, .1], flare: .14, bend: .14 }); break;
    case "bob": { const P: [number, number] = [.28, .3]; under(.4, .3, 84, 1.17);
      ring(12, 76, 284, (_, i) => ({ to: -.1 + (i % 2) * .05, w: .23, off: .07 + (i % 2) * .03, part: [.2, -.05], flare: .12, hook: .24, flick: 0 }));
      for (let i = 0; i < 8; i++) strand(6 - i * 13, { to: [.62, .3, .02, -.1, -.14, -.16, -.16, -.14][i], w: .19, d: .095, off: .19 - i * .008, part: P, bend: [-.5, -.34, -.18, -.08, 0, 0, 0, 0][i], flare: .1, hook: i ? .24 : .04, flick: 0 });
      for (let i = 0; i < 5; i++) { const y = 1.34 - i * .13; put([new V3(.27, 1.52 - i * .02, .42 - i * .1), new V3(.58, y + .08, .6 - i * .11), new V3(.86, y - .2, .24 - i * .09), new V3(.92, .34, -.1 - i * .08), new V3(.84, .0, -.06 - i * .1), new V3(.64, -.12, -.02 - i * .1)], .15, .09); } break; }
    case "bobcurl": { under(.45, .25);
      ring(13, 56, 304, (_, i) => ({ to: .04 + (i % 2) * .1, w: .22, off: .08 + (i % 2) * .05, flare: .13, hook: .3, flick: i % 2 ? .05 : -.05 }));
      ring(7, 104, 256, (_, i) => ({ to: .44 + (i % 2) * .12, w: .24, off: .17, d: .1, flare: .16, hook: .16 }));
      for (const [a, to, b] of [[-50, .3, -.06], [-34, .74, .04], [-17, .8, -.1], [0, .78, -.12], [17, .82, -.1], [33, .72, .06], [50, .26, .06]]) strand(a, { to, w: .19, d: .09, off: .14, part: [.1, .08], bend: b, flare: .06, hook: Math.abs(a) > 45 ? .22 : .04 }); break; }
    case "layered": { const P: [number, number] = [.3, .3]; under(.35, .1, 84, 1.17);
      ring(11, 70, 290, (a, i) => ({ to: (Math.abs(180 - a) < 85 ? -.8 : -.05) + (i % 2) * .18, w: .21, off: .06, part: [.2, 0], flare: .08 }));
      for (let i = 0; i < 5; i++) { const y = 1.3 - i * .14; put([new V3(.27, 1.48 - i * .01, .4 - i * .1), new V3(.62, y + .07, .54 - i * .07), new V3(.86, y - .12, .14 - i * .04), new V3(.84, y - .3, -.34), new V3(.62, y - .48, -.78)], .15, .085); }
      for (let i = 0; i < 9; i++) strand(8 - i * 13, { to: [.72, .56, .62, .4, .3, .34, .16, .22, .3][i], w: .2, d: .1, off: .2 - i * .004, part: P, bend: -.26, flare: .16 + (i % 2) * .1, flick: -.1 }); break; }
    case "bowl": under(.62, .45); ring(20, 44, 316, () => ({ to: .56 + j(.02), w: .19, off: .1, tuck: .05 }), true); bangs(9, () => ({ to: .9 + j(.015), w: .15, off: .1 }), true); break;
    case "swept": under(.5, .3, 60, 1.17); ring(11, 62, 298, (a, i) => ({ to: (Math.abs(180 - a) < 75 ? .06 : .3) + (i % 2) * .12, w: .21, off: .06, flare: .12 })); for (let i = 0; i < 7; i++) strand(18 - i * 13, { to: [.92, .8, .72, .7, .56, .4, .26][i], w: .19, d: .095, off: .16 - i * .006, part: [.24, .28], bend: -.3 + i * .03, flare: .08, flick: -.07 }); for (let i = 0; i < 4; i++) strand(36 + i * 15, { to: [.74, .52, .36, .26][i], w: .16, off: .12, part: [.3, .24], bend: .12, flare: .1, flick: .07 }); ring(6, 110, 250, () => ({ to: .5, w: .24, off: .12, flare: .16, d: .1 })); break;
    case "slick": ring(18, 64, 296, (a) => ({ to: Math.abs(180 - a) < 75 ? .16 : .44, w: .2, off: -.01, d: .06, tone: .8 }));
      for (let i = 0; i < 7; i++) { const u = i / 3 - 1, e = u * u; put([new V3(u * .46, 1.02 - e * .06, .52), new V3(u * .56, 1.3 - e * .12, .7 - e * .08), new V3(u * .62, 1.52 - e * .16, .44 - e * .06), new V3(u * .69, 1.57 - e * .16, .06), new V3(u * .72, 1.44 - e * .14, -.44), new V3(u * .74 + (i % 2 ? .05 : -.05), 1.0 + (i % 2) * .12, -.94)], .19, .06); }
      for (const q of [-1, 1]) for (let i = 0; i < 3; i++) { const y = 1.06 - i * .19; put([new V3(q * .5, y - .02, .5), new V3(q * .73, y + .05, .4), new V3(q * .81, y - .03, -.1), new V3(q * .78, y - .16, -.5), new V3(q * .74, y - .24, -.82)], .15, .035); } break;
    case "wolf": under(.45, .1); ring(9, 100, 260, (_, i) => ({ to: -.38 + (i % 2) * .2, w: .17, off: .04, flare: .22 })); ring(11, 52, 308, (a, i) => ({ to: (Math.abs(180 - a) < 75 ? .2 : .06) + (i % 2) * .18, w: .21, off: .09, flare: .22 })); ring(8, 42, 318, (_, i) => ({ to: .66 + (i % 2) * .14, w: .24, off: .15, flare: .26, d: .1 })); for (const [a, to, b] of [[-48, .3, -.08], [-31, .66, -.1], [-13, .82, -.06], [5, .76, .1], [23, .8, .1], [44, .28, .08]]) strand(a, { to, w: .19, d: .09, off: .14, bend: b, flare: .06, part: [0, .06] }); break;
    case "curly": under(.5, .2); ring(20, 48, 312, () => ({ to: .22 + j(.14), w: .1, d: .08, off: .1, curl: .075, turns: 13 })); ring(17, 40, 320, () => ({ to: .62 + j(.14), w: .11, d: .09, off: .2, curl: .085, turns: 13 })); ring(14, 0, 335, () => ({ to: 1.04 + j(.1), w: .12, d: .1, off: .22, curl: .09, turns: 13 })); bangs(8, () => ({ to: .95 + j(.08), w: .09, d: .07, off: .14, curl: .06, turns: 14 })); break;
    case "buzz": ring(30, 40, 320, (a) => ({ to: Math.abs(180 - a) < 70 ? .35 : .62, w: .15, off: -.055, d: .045, tone: .9 + r() * .15 })); ring(11, -44, 44, () => ({ to: 1.05 + j(.02), w: .12, off: -.055, d: .045 }), true); break;
    case "hawk": ring(26, 46, 314, (a) => ({ to: Math.abs(180 - a) < 70 ? .38 : .62, w: .15, off: -.06, d: .04, tone: .6 })); for (let i = 0; i < 9; i++) for (const s of [-1, 0, 1]) { const z = .6 - i * .155, y = 1.34 - Math.pow(Math.abs(i - 3) / 6, 2) * .22, h = .74 - Math.abs(i - 2.5) * .07; put([new V3(s * .16, y - .1, z), new V3(s * .15, y + h * .45, z - .02), new V3(s * .05, y + h * .82, z + .02), new V3(0, y + h + (s ? -.06 : .06), z + .14)], .12, .08, undefined, false, new V3(0, y, z - .5)); } break;
    case "long": under(.3, .0); ring(22, 50, 310, (a, i) => ({ to: -.95 + j(.14) + (Math.abs(180 - a) < 80 ? -.1 : .1), w: .19, off: .06 + (i % 2) * .03, part: [0, .12], flare: .06 })); for (const s of [-1, 1]) for (let i = 0; i < 4; i++) strand(s * (27 + i * 11), { to: .7 - i * .42, w: .15, off: .11, part: [s * .02, .34], bend: s * .1, flare: .06 }); break;
    case "hime": under(.3, .0); ring(22, 52, 308, () => ({ to: -.98 + j(.03), w: .19, off: .07, part: [0, .05] }), true); bangs(9, () => ({ to: .91 + j(.012), w: .15, off: .1, part: [0, .1] }), true); for (const s of [-1, 1]) for (let i = 0; i < 2; i++) strand(s * (47 + i * 9), { to: .1, w: .14, off: .12, part: [0, .1] }, true); break;
    case "pony": case "bun": { ring(18, 62, 298, (a) => ({ to: Math.abs(180 - a) < 70 ? .22 : .42, w: .19, off: .0, tone: .8 })); combed(8, 165, .07, .58, 44); bangs(style === "bun" ? 5 : 6, (u, i) => ({ to: .95 - Math.abs(u) * .1 + (i % 2) * .04, bend: u * .14 + .06, flare: .05, off: .08, part: [0, .12] })); for (const s of [-1, 1]) strand(s * 56, { to: .2, w: .09, off: .11, part: [0, .2], bend: s * .06 });
      if (style === "pony") tail(new V3(0, 1.36, -.62), new V3(0, .5, -.86), 1.75, 8, .24, clip?.color ?? "#ff5a7a", .03);
      else { const c = new V3(0, 1.62, -.24); ball(c, .27); for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2, pts: THREE.Vector3[] = []; for (let k = 0; k <= 8; k++) { const f = -1.1 + k / 8 * 2.5, b = a + k / 8 * 1.5; pts.push(new V3(c.x + Math.cos(b) * Math.cos(f) * .34, c.y + Math.sin(f) * .3, c.z + Math.sin(b) * Math.cos(f) * .34)); } put(pts, .17, .07, undefined, false, c); } const m = new THREE.Mesh(new THREE.TorusGeometry(.25, .05, 8, 22), new THREE.MeshPhongMaterial({ color: clip?.color ?? "#ffd23b", shininess: 50 })); m.position.set(0, 1.42, -.22); m.rotation.x = Math.PI / 2; G.add(m); } break; }
    case "twin": under(.5, .3); ring(14, 62, 298, (a) => ({ to: (Math.abs(180 - a) < 70 ? .3 : .5), w: .19, off: .04 })); bangs(6, (u, i) => ({ to: .82 + (i % 2) * .07, w: .2, off: .09, flare: .03, part: [0, .08] })); for (const s of [-1, 1]) { strand(s * 54, { to: .22, w: .11, off: .11, part: [0, .1] }); tail(new V3(s * .74, 1.2, -.12), new V3(s * .95, .32, -.05), 1.3, 7, .23, clip?.color ?? "#ff6fae", .035); } break;
    case "braid": under(.5, .3); ring(14, 62, 298, (a) => ({ to: (Math.abs(180 - a) < 70 ? .28 : .46), w: .19, off: .04 })); bangs(8, (u, i) => ({ to: .9 + (u + 1) * .04 + (i % 2) * .03, bend: -.16, off: .09, part: [.22, .1], flare: .04 })); for (const s of [-1, 1]) { for (let i = 0; i < 7; i++) for (const q of [-1, 1]) { const y = .42 - i * .17, w = .125 - i * .006, x = s * (.8 + i * .012); put([new V3(x + q * .1, y + .13, .24), new V3(x + q * .13, y + .02, .31), new V3(x - q * .02, y - .12, .27)], w, .085, undefined, false, new V3(x, y, 0)); } const m = new THREE.Mesh(new THREE.SphereGeometry(.11, 12, 10), new THREE.MeshPhongMaterial({ color: clip?.color ?? "#ff5a7a", shininess: 60 })); m.position.set(s * .88, -.76, .26); G.add(m); for (let i = 0; i < 3; i++) put([new V3(s * .88, -.76, .26), new V3(s * .88 + (i - 1) * .06, -.92, .28), new V3(s * .88 + (i - 1) * .08, -1.1, .26)], .07, .05, undefined, false, new V3(s * .88, -.9, 0)); } break;
    case "afro": ring(22, 46, 314, (a) => ({ to: Math.abs(180 - a) < 75 ? .4 : .6, w: .2, off: -.03 })); ring(7, -44, 44, () => ({ to: 1.14, w: .2, off: -.03 })); for (let i = 0; i < 150; i++) { const y = 1 - i / 149 * 1.62, q = Math.sqrt(Math.max(0, 1 - y * y)), a = i * 2.4, x = Math.cos(a) * q, z = Math.sin(a) * q; if (z > .25 && y < .16) continue; ball(new V3(x * 1.04, 1.12 + y * .9, z * .98 - .06), .19 + r() * .05); } break;
  }
  const mat = new THREE.MeshPhongMaterial({ map: hairTex(color, hi), vertexColors: true, shininess: 20, specular: new THREE.Color(hi).multiplyScalar(.06), side: THREE.DoubleSide });
  // Kajiya-Kay gloss: the highlight runs across the strands and shifts a little from one strand to the next
  mat.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nattribute vec3 hairT; varying vec3 vHT;").replace("#include <fog_vertex>", "#include <fog_vertex>\nvHT = normalMatrix * hairT;");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vHT;").replace("#include <opaque_fragment>", `
      vec3 hL = normalize((viewMatrix * vec4(.35, .8, .6, 0.)).xyz), hH = normalize(hL + normalize(vViewPosition)); float hs = (vColor.r - 1.) * .25;
      float h1 = dot(normalize(vHT + normal * (.10 + hs)), hH), h2 = dot(normalize(vHT + normal * (-.16 + hs)), hH), hf = smoothstep(-.1, .5, dot(normal, hL));
      outgoingLight += hf * (diffuseColor.rgb * pow(max(0., 1. - h2 * h2), 9.) * .26 + mix(diffuseColor.rgb, vec3(1.), .55) * pow(max(0., 1. - h1 * h1), 38.) * .36);
      #include <opaque_fragment>`);
  };
  const flat = (g: THREE.BufferGeometry) => { const n = g.index ? g.toNonIndexed() : g; return n; };
  const me = new THREE.Mesh(mergeGeometries(geos.map(flat)), mat); me.castShadow = true; me.receiveShadow = true; G.add(me);
  G.add(new THREE.Mesh(mergeGeometries(hull.map(flat)), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(.24), side: THREE.BackSide })));
  const pin = (pts: [number, number][], turn = 0) => { const sh = new THREE.Shape(); pts.forEach(([x, y]) => sh.lineTo(x, y)); sh.closePath(); const m = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: .05, bevelEnabled: true, bevelSize: .025, bevelThickness: .025, bevelSegments: 2 }), new THREE.MeshPhongMaterial({ color: clip!.color, shininess: 80 })); if (style === "layered") { m.position.set(.86, .98, .1); m.rotation.set(0, 1.35, .2); G.add(m); return; } m.position.set(.52, 1.16, .84); m.rotation.set(-.15, .45, -.25 + turn); G.add(m); };
  if (clip?.kind === "star") pin(Array.from({ length: 10 }, (_, i) => { const a = i * Math.PI / 5 + Math.PI / 2, q = i % 2 ? .085 : .19; return [Math.cos(a) * q, Math.sin(a) * q] as [number, number]; }));
  if (clip?.kind === "bow") { pin([[0, .03], [.23, .14], [.23, -.14], [0, -.03]]); pin([[0, .03], [.23, .14], [.23, -.14], [0, -.03]], Math.PI); }
  if (clip?.kind === "band") { const m = new THREE.Mesh(new THREE.TorusGeometry(.9, .06, 8, 40, Math.PI), new THREE.MeshPhongMaterial({ color: clip.color, shininess: 60 })); m.scale.set(.96, .9, 1.4); m.position.set(0, .7, .12); G.add(m); }
  return G;
};
