// The channel's blocky people: rounded head, drawn face, 3D hair, painted clothes. Same proportions and pivots as the kit's Char.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { box, toon, canvasTex, INK } from "./kit";
import { faceTex, Expr } from "./faces";
import { makeHair, HairStyle, Clip } from "./hair";

type G = CanvasRenderingContext2D;
export type Paint = (g: G, side: "front" | "back" | "side" | "sleeve") => void; // 256 x 256
export type Outfit = { base: string; paint?: Paint; sleeve?: "short" | "long" | "none"; cuff?: string; pants: string; stripe?: string; shorts?: boolean; shoes: string; sole?: string };
export type Person = { skin: string; hair: HairStyle; color: string; tip?: string; clip?: Clip; wear: Outfit; glasses?: string; hat?: "nonla" | "cap"; scale?: number };

const painted = (base: string, side: "front" | "back" | "side" | "sleeve", paint?: Paint) => {
  const m = new THREE.MeshToonMaterial({ gradientMap: (toon("#ffffff") as THREE.MeshToonMaterial).gradientMap });
  m.map = canvasTex(256, 256, (g) => { g.fillStyle = base; g.fillRect(0, 0, 256, 256); g.lineCap = "round"; g.lineJoin = "round"; paint?.(g, side); }); return m;
};
export class Someone {
  root = new THREE.Group(); hips = new THREE.Group(); head = new THREE.Group();
  armL = new THREE.Group(); armR = new THREE.Group(); legL = new THREE.Group(); legR = new THREE.Group();
  face: THREE.MeshBasicMaterial;
  constructor(public p: Person) {
    const w = p.wear; this.root.add(this.hips); this.root.scale.setScalar(p.scale ?? 1);
    for (const [g, x] of [[this.legL, -.5], [this.legR, .5]] as const) {
      g.position.set(x, 2, 0); this.hips.add(g);
      if (w.shorts) { box(g, .98, 1.05, 1, w.pants, 0, -.52, 0); box(g, .9, .6, .92, p.skin, 0, -1.32, 0, .03); } else box(g, .98, 1.65, 1, w.pants, 0, -.82, 0);
      if (w.stripe) box(g, .04, w.shorts ? 1.05 : 1.65, .3, w.stripe, x < 0 ? -.5 : .5, w.shorts ? -.52 : -.82, 0, false);
      box(g, 1.02, .28, 1.16, w.shoes, 0, -1.74, .06, .035); box(g, 1.06, .14, 1.22, w.sole ?? "#ffffff", 0, -1.93, .06, .03);
    }
    const s = painted(w.base, "side", w.paint); box(this.hips, 2, 2, 1, [s, s, toon(w.base), toon(w.base), painted(w.base, "front", w.paint), painted(w.base, "back", w.paint)], 0, 3, 0);
    for (const [g, x] of [[this.armL, -1.5], [this.armR, 1.5]] as const) {
      g.position.set(x, 3.9, 0); this.hips.add(g); const kind = w.sleeve ?? "short", len = kind === "long" ? 1.6 : 1.0;
      box(g, .94, 2, .96, p.skin, 0, -.9, 0, .04);
      if (kind !== "none") { const m = painted(w.base, "sleeve", w.paint); box(g, 1.03, len, 1.05, [m, m, toon(w.base), toon(w.base), m, m], 0, .12 - len / 2, 0, .04); if (w.cuff) box(g, 1.07, .16, 1.09, w.cuff, 0, .12 - len, 0, .03); }
    }
    this.head.position.set(0, 4, 0); this.hips.add(this.head);
    const hg = new RoundedBoxGeometry(1.25, 1.25, 1.25, 5, .3), hm = new THREE.Mesh(hg, toon(p.skin)); hm.position.y = .625; hm.castShadow = true;
    const ho = new THREE.Mesh(new RoundedBoxGeometry(1.32, 1.32, 1.32, 5, .34), new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide })); hm.add(ho); this.head.add(hm);
    this.face = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
    const fm = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 1.2), this.face); fm.position.set(0, .54, .632); this.head.add(fm);
    this.head.add(makeHair(p.hair, p.color, p.tip, p.clip));
    if (p.glasses) { const m = new THREE.MeshBasicMaterial({ color: p.glasses }); for (const x of [-.225, .225]) { const t = new THREE.Mesh(new THREE.TorusGeometry(.225, .032, 8, 28), m); t.position.set(x, .66, .7); this.head.add(t); } }
    if (p.hat === "nonla") { const c = new THREE.Mesh(new THREE.ConeGeometry(1.6, .9, 28), toon("#f3dc9b")); c.position.y = 1.86; c.castShadow = true; const o = new THREE.Mesh(new THREE.ConeGeometry(1.67, .97, 28), new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide })); c.add(o); this.head.add(c); }
    this.setFace("calm");
  }
  setFace(e: Expr, talk = false, blink = false) { const t = faceTex(e, talk, blink); if (this.face.map !== t) { this.face.map = t; this.face.needsUpdate = true; } }
  rest() { for (const g of [this.armL, this.armR, this.legL, this.legR, this.head, this.hips]) g.rotation.set(0, 0, 0); this.hips.position.y = 0; }
}

/* ---- painted patterns ---- */
const ln = (g: G, c: string, w: number, ...p: number[]) => { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); for (let i = 0; i < p.length; i += 2) g.lineTo(p[i], p[i + 1]); g.stroke(); };
const flower = (g: G, x: number, y: number, r: number, c: string, m: string) => { g.fillStyle = c; for (let i = 0; i < 5; i++) { const a = i * 1.257 - 1.57; g.beginPath(); g.ellipse(x + Math.cos(a) * r * .62, y + Math.sin(a) * r * .62, r * .5, r * .5, 0, 0, 7); g.fill(); } g.fillStyle = m; g.beginPath(); g.arc(x, y, r * .34, 0, 7); g.fill(); };
const flowers = (cs: string[], leaf: string, r = 30): Paint => (g) => { const P = [[40, 44], [128, 20], [214, 56], [84, 118], [176, 124], [30, 190], [122, 204], [222, 206]]; P.forEach(([x, y], i) => { g.fillStyle = leaf; g.beginPath(); g.ellipse(x + r * .95, y + r * .6, r * .55, r * .22, .6, 0, 7); g.fill(); flower(g, x, y, r * (i % 3 ? .85 : 1.05), cs[i % cs.length], "#ffe27a"); }); };
export const WEAR = {
  bin: { base: "#ffcf26", sleeve: "short", cuff: "#ff5a3c", pants: "#2f5be0", stripe: "#ffffff", shorts: true, shoes: "#ff5a3c", paint: (g, s) => { // colour-block tee with a sandal badge
    g.fillStyle = "#19b7a8"; g.fillRect(0, 150, 256, 106); g.fillStyle = "#fff"; g.fillRect(0, 138, 256, 14); if (s === "sleeve") return;
    if (s === "front") { ln(g, "#ff5a3c", 16, 84, 0, 128, 34, 172, 0); g.save(); g.translate(128, 128); g.rotate(-.35); g.fillStyle = INK; g.beginPath(); g.ellipse(0, 0, 36, 60, 0, 0, 7); g.fill(); g.fillStyle = "#ff5a3c"; g.beginPath(); g.ellipse(0, 0, 28, 52, 0, 0, 7); g.fill(); ln(g, "#fff", 11, -22, 8, 0, -28, 22, 8); g.restore(); }
    if (s === "back") { g.font = "900 110px Arial"; g.textAlign = "center"; g.fillStyle = "#ff5a3c"; g.fillText("12", 128, 124); } } },
  haiBro: { base: "#18a8e8", sleeve: "long", cuff: "#ff7a1a", pants: "#3b3f58", shoes: "#ffffff", sole: "#ff7a1a", paint: (g, s) => { // delivery jacket
    g.fillStyle = "#ff7a1a"; g.fillRect(0, 96, 256, 30); g.fillStyle = "#fff36b"; g.fillRect(0, 126, 256, 12); if (s === "front") { g.fillStyle = "#fff"; g.beginPath(); g.moveTo(92, 0); g.lineTo(164, 0); g.lineTo(128, 78); g.fill(); ln(g, INK, 7, 128, 78, 128, 256); ln(g, "#0e6fa3", 8, 28, 190, 88, 190); ln(g, "#0e6fa3", 8, 168, 190, 228, 190); } if (s === "back") { g.font = "900 54px Arial"; g.textAlign = "center"; g.fillStyle = "#fff"; g.fillText("GIAO", 128, 188); g.fillText("LẸ", 128, 240); } } },
  ma: { base: "#b03bd6", sleeve: "long", pants: "#5a2f9e", shoes: "#ff8ac0", paint: (g, s) => { flowers(["#ff8ac0", "#ffd23b", "#7ff0d8"], "#59e08a")(g, s); if (s === "front") { g.fillStyle = "#7a1fa0"; g.fillRect(118, 0, 20, 256); g.fillStyle = "#ffe27a"; for (const y of [40, 100, 160, 220]) { g.beginPath(); g.arc(128, y, 9, 0, 7); g.fill(); } } } },
  bay: { base: "#ff4f4f", sleeve: "short", pants: "#1f9e8f", shorts: true, shoes: "#7a4a2a", sole: "#e8b45a", paint: (g, s) => { // beach shirt
    flowers(["#fff3d0", "#ffd23b"], "#2fc46b", 38)(g, s); if (s === "front") { g.fillStyle = "#ffffff"; g.beginPath(); g.moveTo(78, 0); g.lineTo(178, 0); g.lineTo(128, 110); g.fill(); ln(g, INK, 6, 78, 0, 128, 110, 178, 0); ln(g, INK, 6, 128, 110, 128, 256); } } },
  sau: { base: "#ff7ab8", sleeve: "short", cuff: "#ffffff", pants: "#38c6f0", shoes: "#ffe14a", paint: (g, s) => { g.fillStyle = "#ffffff"; for (let y = 0; y < 5; y++) for (let x = 0; x < 5; x++) { g.beginPath(); g.arc(x * 60 + (y % 2) * 30, y * 58 + 20, 13, 0, 7); g.fill(); } if (s === "front") { g.fillStyle = "#fff"; g.beginPath(); g.ellipse(92, 24, 44, 26, .3, 0, 7); g.ellipse(164, 24, 44, 26, -.3, 0, 7); g.fill(); g.fillStyle = "#e8327e"; g.beginPath(); g.arc(128, 34, 15, 0, 7); g.fill(); } } },
  baCho: { base: "#2ec27e", sleeve: "long", pants: "#26303f", shoes: "#d98a3d", paint: (g, s) => { for (let i = -3; i < 6; i++) { ln(g, "#8ff0b8", 8, i * 52, 0, i * 52, 256); ln(g, "#17915a", 8, 0, i * 52, 256, i * 52); } if (s === "front") { g.fillStyle = "#ffcf3f"; g.beginPath(); g.roundRect(44, 96, 168, 170, 18); g.fill(); ln(g, INK, 6, 44, 256, 44, 110, 212, 110, 212, 256); g.fillStyle = "#e2553d"; g.fillRect(84, 156, 88, 54); } } },
  teo: { base: "#5b3df0", sleeve: "short", cuff: "#c6ff3d", pants: "#ff8f1f", shorts: true, shoes: "#c6ff3d", sole: "#5b3df0", paint: (g, s) => { if (s === "sleeve") return; g.fillStyle = "#c6ff3d"; g.beginPath(); g.moveTo(150, 18); g.lineTo(70, 142); g.lineTo(120, 142); g.lineTo(96, 236); g.lineTo(190, 104); g.lineTo(136, 104); g.closePath(); g.fill(); g.lineWidth = 9; g.strokeStyle = INK; g.stroke(); } },
  na: { base: "#ff9d2e", sleeve: "none", pants: "#e8327e", shoes: "#ffffff", paint: (g, s) => { ["#ff5a5a", "#ffd23b", "#3fd6a0", "#3fa8ff"].forEach((c, i) => { g.fillStyle = c; g.fillRect(0, 60 + i * 50, 256, 26); }); if (s === "front") flower(g, 128, 120, 46, "#ffffff", "#ffb52e"); } },
} satisfies Record<string, Outfit>;
export const CAST: Record<string, Person> = {
  bin: { skin: "#ffcf9e", hair: "messy", color: "#16b8a6", tip: "#7df5d8", wear: WEAR.bin, scale: .9 },
  haiBro: { skin: "#f2b685", hair: "wolf", color: "#3a63f0", tip: "#8fc0ff", wear: WEAR.haiBro },
  ma: { skin: "#ffcfa6", hair: "bun", color: "#7a2f4e", tip: "#c2547e", clip: { kind: "bow", color: "#ffd23b" }, wear: WEAR.ma },
  bay: { skin: "#d99560", hair: "swept", color: "#8791ab", tip: "#d6deef", wear: WEAR.bay },
  sau: { skin: "#ffd5b5", hair: "bobcurl", color: "#ff5f8f", tip: "#ffc4d6", wear: WEAR.sau, glasses: "#ffd23b" },
  baCho: { skin: "#e3a877", hair: "long", color: "#4b3b8f", tip: "#8a74e0", wear: WEAR.baCho, hat: "nonla" },
  teo: { skin: "#c98050", hair: "hawk", color: "#ff4b3a", tip: "#ffc22e", wear: WEAR.teo },
  na: { skin: "#ffd9b8", hair: "twin", color: "#f7b52c", tip: "#ffe58a", clip: { kind: "star", color: "#ff5f8f" }, wear: WEAR.na, scale: .8 },
};
