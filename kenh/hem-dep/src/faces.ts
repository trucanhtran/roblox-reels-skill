// 35 drawn expressions: big round white eyes cut by lids, small mouths, comic marks. Drawn from scratch (see kenh/reference/README.md).
import * as THREE from "three";
import { canvasTex, INK } from "./kit";

type Kind = "round" | "arcUp" | "arcDown" | "squeeze" | "star";
// lid/low: how far the upper/lower lid covers the eye (0 open, 1 half); a: lid tilt, + = inner end lower (angry)
type Eye = { k?: Kind; r?: number; lid?: number; a?: number; low?: number; p?: number; x?: number; y?: number; hollow?: boolean };
type Mouth = "smile" | "bigsmile" | "line" | "wave" | "frown" | "o" | "bigO" | "teeth" | "laugh" | "tilt" | "cat" | "tongue" | "pout" | "smirk" | "box" | "tiny";
type Mark = "sweat" | "sweat2" | "blush" | "tears" | "vein" | "gloom" | "sick" | "spark" | "ask" | "bang" | "shiver";
type Face = { l: Eye; r?: Eye; bl?: [number, number]; br?: [number, number]; m: Mouth; mk?: Mark[] }; // brow: [height, tilt]
const both = (e: Eye, m: Mouth, mk: Mark[] = [], brow?: [number, number]): Face => ({ l: e, m, mk, bl: brow, br: brow });

export const FACES = {
  happy: both({ p: .42 }, "smile", [], [22, -6]), sad: both({ p: .5, lid: .35, a: -.4, y: .1 }, "frown", [], [8, -20]),
  angry: both({ p: .32, lid: .5, a: .5 }, "wave", ["vein"], [-6, 24]), confused: { l: { p: .3, lid: .45, a: .1 }, r: { p: .3 }, bl: [-2, 10], br: [30, -8], m: "o", mk: ["ask"] },
  pleased: both({ k: "arcUp" }, "cat", ["blush"]), pain: { l: { k: "squeeze" }, m: "wave", mk: ["sweat"], bl: [-4, 20], br: [-4, 20] },
  scared: both({ p: .11, r: 1.08 }, "teeth", ["sweat2", "shiver"], [26, -22]), serious: both({ p: .4, lid: .6 }, "line", [], [-4, 6]),
  silly: { l: { p: .36, x: -.45, low: .5 }, r: { p: .36, x: .45, low: .5 }, bl: [24, 0], br: [24, 0], m: "tongue" }, flirty: { l: { p: .42, lid: .6 }, r: { k: "arcUp" }, bl: [10, -6], br: [24, -6], m: "smirk", mk: ["blush"] },
  nervous: both({ p: .24, x: -.5, y: .1 }, "wave", ["sweat2"], [18, -18]), tired: both({ p: .4, lid: .95, a: -.15, y: .35 }, "tiny", ["gloom"]),
  shocked: both({ p: .12, r: 1.12 }, "bigO", [], [34, -6]), irritated: both({ p: .34, lid: .75, a: .3, x: .3 }, "wave", ["vein"], [-8, 14]),
  wtf: both({ p: .08, r: 1.16 }, "box", ["gloom"], [30, 10]), rage: both({ p: .13, lid: .4, a: .65, r: 1.05 }, "teeth", ["vein", "shiver"], [-10, 30]),
  disgusted: { l: { p: .3, lid: .8, a: .2, x: .4 }, r: { p: .3, lid: .4, low: .4, x: .4 }, bl: [-6, 14], br: [16, -8], m: "teeth", mk: ["sick"] }, confident: { l: { k: "arcDown" }, bl: [12, -4], br: [12, -4], m: "smirk", mk: ["spark"] },
  dizzy: { l: { p: .4, lid: .8, a: -.2 }, r: { p: .16, low: .3 }, m: "tongue", mk: ["blush"], bl: [8, -8], br: [26, 8] }, concerned: both({ p: .36, lid: .2, a: -.3 }, "wave", ["gloom"], [14, -20]),
  curious: { l: { p: .46, y: -.2 }, r: { p: .46, y: -.2 }, bl: [18, 0], br: [36, -6], m: "o", mk: ["bang"] }, pouty: both({ p: .42, lid: .7, x: -.4 }, "pout", ["blush"], [0, 10]),
  sick: both({ p: .3, lid: .85, y: .4 }, "wave", ["sick", "sweat"], [8, -16]), laughing: both({ k: "squeeze" }, "laugh", ["tears"], [20, -6]),
  ashamed: both({ p: .22, x: .35, y: .5, lid: .15, a: -.3 }, "wave", ["blush", "sweat2"], [16, -22]), incredulous: { l: { p: .26, lid: .85 }, r: { p: .26, lid: .3 }, bl: [-6, 4], br: [32, -6], m: "line" },
  bored: both({ p: .42, lid: .95 }, "line", [], [2, 0]), snooty: { l: { k: "arcDown" }, bl: [26, -4], br: [26, -4], m: "pout" },
  cold: both({ p: .16, lid: .4 }, "teeth", ["shiver"], [10, -14]), calm: both({ p: .42 }, "line", [], [14, 0]),
  crying: both({ p: .48, lid: .25, a: -.45, y: .15 }, "frown", ["tears"], [14, -26]), devious: both({ p: .3, lid: .7, a: .5, x: .3 }, "bigsmile", [], [-8, 24]),
  pensive: both({ p: .36, x: -.45, y: -.35, lid: .1 }, "tilt", [], [16, -6]), excited: both({ k: "star", r: 1.05 }, "bigsmile", ["blush"], [32, -4]),
  triumph: both({ k: "arcUp" }, "laugh", ["spark"], [24, 8]),
} satisfies Record<string, Face>;
export type Expr = keyof typeof FACES;

const EX = [160, 352], EY = 214, R = 86, MY = 392;
const star = (g: CanvasRenderingContext2D, x: number, y: number, r: number, n = 5, k = .45) => { g.beginPath(); for (let i = 0; i < n * 2; i++) { const a = -Math.PI / 2 + i * Math.PI / n, q = i % 2 ? r * k : r; g.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q); } g.closePath(); };

const eye = (g: CanvasRenderingContext2D, e: Eye, i: number, blink: boolean) => {
  const x = EX[i], s = i ? -1 : 1, r = R * (e.r ?? 1), k = blink && (e.k ?? "round") === "round" ? "arcDown" : e.k ?? "round";
  g.lineWidth = 15; g.strokeStyle = INK;
  if (k === "arcUp") { g.beginPath(); g.arc(x, EY + 34, r * .8, Math.PI * 1.08, Math.PI * 1.92); g.stroke(); return; }
  if (k === "arcDown") { g.beginPath(); g.arc(x, EY - 18, r * .8, Math.PI * .1, Math.PI * .9); g.stroke(); return; }
  if (k === "squeeze") { g.beginPath(); g.moveTo(x - 66 * s, EY - 44); g.lineTo(x + 58 * s, EY + 2); g.lineTo(x - 66 * s, EY + 46); g.stroke(); return; }
  // upper lid line y = EY + h + m*(X-x), lower lid is flat
  const h = -r + (e.lid ?? 0) * r, m = (e.a ?? 0) * s, lo = EY + r - (e.low ?? 0) * r, B = 2 * r + 60;
  g.save(); g.beginPath(); g.moveTo(x - B, e.lid || e.a ? EY + h - m * B : EY - B); g.lineTo(x + B, e.lid || e.a ? EY + h + m * B : EY - B); g.lineTo(x + B, e.low ? lo : EY + B); g.lineTo(x - B, e.low ? lo : EY + B); g.closePath(); g.clip();
  g.beginPath(); g.arc(x, EY, r, 0, 7); g.fillStyle = "#fff"; g.fill(); g.stroke();
  g.beginPath(); g.arc(x, EY, r - 7, 0, 7); g.clip();
  const px = x + (e.x ?? 0) * r * .8 + ((e.x ?? 0) === 0 ? 12 * s : 0), py = EY + (e.y ?? 0) * r * .8 + Math.max(0, (e.lid ?? 0) - .3) * r * .45, p = r * (e.p ?? .4);
  if (k === "star") { g.fillStyle = INK; g.beginPath(); g.arc(x, EY, r * .7, 0, 7); g.fill(); g.fillStyle = "#ffd93b"; star(g, x, EY + 2, r * .58); g.fill(); }
  else { g.fillStyle = INK; g.beginPath(); g.ellipse(px, py, p * .86, p * 1.1, 0, 0, 7); g.fill(); if (p > 20) { g.fillStyle = "#fff"; g.beginPath(); g.arc(px - p * .28, py - p * .45, p * .26, 0, 7); g.fill(); } }
  g.restore();
  const chord = (c: number, mm: number) => { const A = 1 + mm * mm, b = mm * c, D = r * r * A - c * c; if (D <= 0) return; const q = Math.sqrt(D), x1 = (-b - q) / A, x2 = (-b + q) / A; g.lineCap = "round"; g.beginPath(); g.moveTo(x + x1, EY + c + mm * x1); g.lineTo(x + x2, EY + c + mm * x2); g.stroke(); };
  if (e.lid || e.a) chord(h, m); if (e.low) chord(r - e.low * r, 0);
};
const mouth = (g: CanvasRenderingContext2D, m: Mouth | "talk") => {
  const x = 256, y = MY; g.lineWidth = 13; g.strokeStyle = INK; g.fillStyle = INK; g.beginPath();
  const line = () => g.stroke(), open = (tongue = true) => { g.closePath(); g.fillStyle = "#5a1420"; g.fill(); g.save(); g.clip(); if (tongue) { g.fillStyle = "#f0657a"; g.beginPath(); g.ellipse(x, y + 50, 44, 28, 0, 0, 7); g.fill(); } g.restore(); };
  switch (m) {
    case "smile": g.moveTo(x - 46, y - 10); g.quadraticCurveTo(x, y + 36, x + 46, y - 10); return line();
    case "line": g.moveTo(x - 30, y); g.lineTo(x + 30, y); return line();
    case "tiny": g.moveTo(x - 14, y); g.lineTo(x + 14, y); return line();
    case "tilt": g.moveTo(x - 30, y + 10); g.lineTo(x + 28, y - 8); return line();
    case "wave": g.moveTo(x - 52, y + 6); g.bezierCurveTo(x - 30, y - 26, x - 14, y - 16, x, y); g.bezierCurveTo(x + 16, y + 18, x + 34, y + 14, x + 52, y - 4); return line();
    case "frown": g.moveTo(x - 42, y + 18); g.quadraticCurveTo(x, y - 26, x + 42, y + 18); return line();
    case "pout": g.moveTo(x - 12, y - 20); g.quadraticCurveTo(x + 24, y - 6, x - 2, y + 2); g.quadraticCurveTo(x + 20, y + 10, x - 12, y + 24); return line();
    case "cat": g.moveTo(x - 48, y - 12); g.quadraticCurveTo(x - 24, y + 26, x, y - 6); g.quadraticCurveTo(x + 24, y + 26, x + 48, y - 12); return line();
    case "smirk": g.moveTo(x - 36, y + 6); g.quadraticCurveTo(x + 26, y + 20, x + 56, y - 24); return line();
    case "o": g.ellipse(x, y, 22, 28, 0, 0, 7); open(false); return;
    case "talk": g.ellipse(x, y, 34, 26, 0, 0, 7); open(); g.beginPath(); g.ellipse(x, y, 34, 26, 0, 0, 7); g.lineWidth = 9; return line();
    case "bigO": g.ellipse(x, y + 6, 40, 56, 0, 0, 7); open(); return;
    case "box": g.moveTo(x - 34, y - 46); g.lineTo(x + 42, y - 50); g.lineTo(x + 50, y + 74); g.lineTo(x - 48, y + 74); open(); return;
    case "bigsmile": case "laugh": { const w = m === "laugh" ? 92 : 66, d = m === "laugh" ? 84 : 66; const path = () => { g.beginPath(); g.moveTo(x - w, y - 30); g.quadraticCurveTo(x, y - 14, x + w, y - 34); g.quadraticCurveTo(x + w * .7, y + d, x, y + d); g.quadraticCurveTo(x - w * .7, y + d, x - w, y - 30); }; path(); open(); g.save(); path(); g.clip(); g.fillStyle = "#fff"; g.fillRect(x - w, y - 40, w * 2, 32); g.restore(); path(); g.lineWidth = 10; return line(); }
    case "tongue": g.moveTo(x - 54, y - 14); g.quadraticCurveTo(x, y + 18, x + 54, y - 14); line(); g.beginPath(); g.moveTo(x + 4, y + 2); g.lineTo(x + 6, y + 34); g.arc(x + 24, y + 34, 18, Math.PI, 0, true); g.lineTo(x + 42, y - 6); g.fillStyle = "#f0657a"; g.fill(); g.lineWidth = 9; return line();
    case "teeth": g.roundRect(x - 68, y - 30, 136, 62, 24); g.fillStyle = "#fff"; g.fill(); g.lineWidth = 11; line(); g.lineWidth = 7; g.beginPath(); g.moveTo(x - 64, y + 1); for (let i = 1; i < 9; i++) g.lineTo(x - 64 + i * 16, y + (i % 2 ? -8 : 8)); return line();
  }
};
const drop = (g: CanvasRenderingContext2D, x: number, y: number, s = 1) => { g.beginPath(); g.moveTo(x, y - 34 * s); g.quadraticCurveTo(x + 26 * s, y + 6 * s, x, y + 20 * s); g.quadraticCurveTo(x - 26 * s, y + 6 * s, x, y - 34 * s); g.fillStyle = "#6fd0ff"; g.fill(); g.lineWidth = 7; g.strokeStyle = INK; g.stroke(); };
const mark = (g: CanvasRenderingContext2D, m: Mark) => {
  g.strokeStyle = INK; g.lineWidth = 9;
  const soft = (x: number, y: number, rx: number, ry: number, c: string) => { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, 7); g.fill(); };
  const text = (s: string, c: string) => { g.font = "900 120px Arial"; g.textAlign = "center"; g.lineWidth = 20; g.strokeText(s, 440, 112); g.fillStyle = c; g.fillText(s, 440, 112); };
  if (m === "sweat") drop(g, 466, 120); if (m === "sweat2") { drop(g, 470, 120); drop(g, 44, 160, .8); }
  if (m === "blush") { for (const x of [78, 434]) { soft(x, 330, 44, 24, "rgba(255,92,128,.55)"); g.strokeStyle = "#e8436b"; g.lineWidth = 7; for (const d of [-16, 6]) { g.beginPath(); g.moveTo(x + d + 8, 318); g.lineTo(x + d - 4, 342); g.stroke(); } } }
  if (m === "tears") for (const [i, x] of EX.entries()) { const X = x + (i ? 34 : -34); g.fillStyle = "#6fd0ff"; g.beginPath(); g.roundRect(X - 17, EY + 44, 34, 210, 17); g.fill(); g.fillStyle = "#d9f4ff"; g.fillRect(X - 7, EY + 66, 9, 150); }
  if (m === "vein") { g.strokeStyle = "#e5252d"; g.lineWidth = 13; for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.beginPath(); g.moveTo(446 + a * 10, 84 + b * 38); g.quadraticCurveTo(446 + a * 10, 84 + b * 10, 446 + a * 38, 84 + b * 10); g.stroke(); } }
  if (m === "gloom") { g.strokeStyle = "rgba(70,60,150,.75)"; g.lineWidth = 9; for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(388 + i * 24, 26); g.lineTo(388 + i * 24, 96 + (i % 2) * 34); g.stroke(); } }
  if (m === "sick") soft(256, 300, 74, 46, "rgba(90,200,90,.6)");
  if (m === "spark") { g.fillStyle = "#ffe14a"; star(g, 446, 96, 56, 4, .3); g.fill(); g.lineWidth = 9; g.stroke(); }
  if (m === "ask") text("?", "#ffd93b"); if (m === "bang") text("!", "#ff5a4a");
  if (m === "shiver") for (const x of [22, 490]) { g.beginPath(); for (let i = 0; i < 6; i++) g.lineTo(x + (i % 2 ? 9 : -9), 280 + i * 22); g.stroke(); }
};
export const drawFace = (g: CanvasRenderingContext2D, name: Expr, talk = false, blink = false) => {
  const f = FACES[name] as Face; g.clearRect(0, 0, 512, 512); g.lineCap = "round"; g.lineJoin = "round";
  const late: Mark[] = ["tears", "vein", "sweat", "sweat2", "spark", "ask", "bang", "gloom", "shiver"];
  (f.mk ?? []).filter((m) => !late.includes(m)).forEach((m) => mark(g, m));
  eye(g, f.l, 0, blink); eye(g, f.r ?? f.l, 1, blink);
  [f.bl, f.br].forEach((b, i) => { if (!b) return; const s = i ? -1 : 1, y = EY - R - 26 - b[0]; g.lineWidth = 19; g.strokeStyle = INK; g.beginPath(); g.moveTo(EX[i] - 46 * s, y - b[1]); g.quadraticCurveTo(EX[i], y - 12, EX[i] + 46 * s, y + b[1]); g.stroke(); });
  mouth(g, talk ? "talk" : f.m); (f.mk ?? []).filter((m) => late.includes(m)).forEach((m) => mark(g, m));
};
const cache = new Map<string, THREE.Texture>();
export const faceTex = (e: Expr, talk = false, blink = false) => { const k = `${e}|${talk}|${blink}`; if (!cache.has(k)) cache.set(k, canvasTex(512, 512, (g) => drawFace(g, e, talk, blink))); return cache.get(k)!; };
