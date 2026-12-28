// Prototype of the new channel's place: a narrow Saigon alley. Rule: sandals at the door turn toward their owner.
import * as THREE from "three";
import { box, toon, sign } from "./kit";
import { CAST, Someone } from "./people";

const sandal = (color: string) => {
  const g = new THREE.Group();
  for (const s of [-1, 1]) {
    box(g, 0.62, 0.16, 1.5, color, s * 0.42, 0.08, 0, 0.035);
    const a = box(g, 0.1, 0.12, 0.62, "#fff4dc", s * 0.42 - 0.15, 0.25, 0.28, 0.02); a.rotation.y = 0.42;
    const b = box(g, 0.1, 0.12, 0.62, "#fff4dc", s * 0.42 + 0.15, 0.25, 0.28, 0.02); b.rotation.y = -0.42;
  }
  return g;
};
const door = () => {
  const g = new THREE.Group();
  box(g, 3, 5.6, 0.25, "#2f8f83", 0, 2.8, 0, 0.05);
  for (const y of [1.5, 4]) for (const x of [-0.7, 0.7]) box(g, 1, 1.8, 0.1, "#3fae9f", x, y, 0.16, 0.03);
  box(g, 0.2, 0.5, 0.2, "#ffd21f", 1.2, 2.7, 0.24, 0.03);
  return g;
};
const house = (R: THREE.Object3D, x: number, z: number, ry: number, wall: string, h: number, text?: string, hasDoor = true) => {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; R.add(g);
  box(g, 9.6, h, 8, wall, 0, h / 2, -4, 0.06);
  box(g, 3.6, 6.1, 0.12, hasDoor ? "#e9dfc6" : "#241c1a", -1.6, 3, 0.02, 0.03);
  if (hasDoor) { const d = door(); d.position.set(-1.6, 0, 0.2); g.add(d); }
  box(g, 2.6, 2.6, 0.12, "#7ec3e6", 2.5, 3.6, 0.04, 0.05);
  for (let i = -2; i <= 2; i++) box(g, 0.1, 2.6, 0.12, "#4a4f58", 2.5 + i * 0.5, 3.6, 0.2, false);
  const aw = box(g, 9.8, 0.16, 2.6, "#c9553d", 0, 6.9, 1.1, 0.05); aw.rotation.x = 0.22;
  box(g, 9.8, 0.35, 1.6, "#e9e0cc", 0, 9.2, 0.6, 0.05);
  for (let i = -8; i <= 8; i++) box(g, 0.08, 1.4, 0.08, "#3a4a5a", i * 0.57, 10, 1.3, false);
  for (const [px, c] of [[-3.5, "#e2574c"], [3.6, "#d98a3d"]] as const) { box(g, 0.9, 0.7, 0.9, c, px, 9.7, 0.7, 0.04); box(g, 1.3, 1.1, 1.3, "#5f9e3d", px, 10.5, 0.7, 0.04); }
  if (text) sign(g, text, "#f7d34a", "#a3271c", 6, 1.3, 0, 7.95, 1.2, 0, 84);
  return g;
};
export class Alley {
  root = new THREE.Group();
  hero = new Someone(CAST.bin); mom = new Someone(CAST.ma); uncle = new Someone(CAST.bay);
  red = sandal("#e2453c"); blue = sandal("#2f7de0"); green = sandal("#38a35a");
  carried = door();
  gap = new THREE.Group();
  constructor() {
    const R = this.root;
    R.add(new THREE.HemisphereLight("#e6f2ff", "#d8c4a8", 1.8));
    const s = new THREE.DirectionalLight("#fff0d2", 2.5); s.position.set(14, 50, 30); s.castShadow = true; s.shadow.mapSize.set(2048, 2048);
    const c = s.shadow.camera; c.left = -40; c.right = 40; c.top = 50; c.bottom = -40; c.far = 160; s.shadow.bias = -0.0008; s.shadow.normalBias = 0.04; R.add(s);
    box(R, 200, 0.2, 200, "#b9b4a8", 0, -0.1, 0, false);
    for (let i = -8; i < 6; i++) box(R, 13, 0.03, 0.09, "#8f8a7e", 0, 0.01, i * 5, false);
    box(R, 1, 0.04, 90, "#7d796f", 0, 0.02, -10, false);
    const walls = ["#f0d9a0", "#a8cfc0", "#e9b59a", "#c4cfe8"];
    for (let i = 0; i < 6; i++) {
      house(R, -7, 8 - i * 10, Math.PI / 2, walls[i % 4], 13 + (i % 3) * 2, i === 1 ? "TẠP HÓA" : undefined);
      house(R, 7, 8 - i * 10, -Math.PI / 2, walls[(i + 2) % 4], 14 + (i % 2) * 3, i === 1 ? "HỦ TIẾU" : undefined);
    }
    house(R, 0, -52, 0, "#f0d9a0", 17); house(R, -10, -52, 0, "#e9b59a", 15); house(R, 10, -52, 0, "#a8cfc0", 15);
    for (const y of [15, 15.6, 16.3]) for (let i = 0; i < 6; i++) { const w = box(R, 14, 0.09, 0.09, "#23262c", 0, y, 4 - i * 9, false); w.rotation.z = (i % 2 ? 1 : -1) * 0.09; w.rotation.y = 0.3; }
    for (const z of [2, -18]) { box(R, 0.6, 18, 0.6, "#9a968c", 5.6, 9, z, 0.05); box(R, 1.6, 1.2, 1, "#5a6068", 5.6, 13, z, 0.05); }
    R.add(this.hero.root, this.mom.root, this.uncle.root, this.red, this.blue, this.green, this.carried);
  }
  update(f: number, cam: THREE.PerspectiveCamera) {
    const s = Math.min(2, Math.floor(f / 30)), t = f - s * 30, h = this.hero;
    for (const c of [h, this.mom, this.uncle]) { c.rest(); c.setFace("calm"); }
    this.carried.visible = s === 2; this.uncle.root.visible = s !== 2; this.mom.root.visible = true;
    const turn = Math.min(1, t / 14), over = turn + Math.sin(turn * Math.PI) * 0.18;
    const C = (p: number[], l: number[], fov: number) => { cam.position.set(p[0], p[1], p[2]); cam.fov = fov; cam.lookAt(l[0], l[1], l[2]); cam.updateProjectionMatrix(); };
    if (s === 0) { // the rule: big sandals in front, owner behind
      this.blue.position.set(-0.7, 0, 5.4); this.blue.rotation.y = Math.PI * over + 0.05; this.blue.scale.setScalar(1.25);
      this.red.position.set(2.5, 0, 3); this.red.rotation.y = -0.9; this.red.scale.setScalar(1); this.green.position.set(-3.6, 0, 1.5); this.green.rotation.y = 2.2;
      h.root.position.set(0, 0, -3); h.setFace("shocked"); h.armL.rotation.z = -0.5; h.armR.rotation.z = 0.5;
      this.mom.root.position.set(3.8, 0, -7); this.mom.root.rotation.y = -0.4; this.uncle.root.position.set(-3.9, 0, -9); this.uncle.root.rotation.y = 0.3;
      C([0.4, 4.6, 12.4 - t * 0.02], [0, 3.1, -1], 50);
    } else if (s === 1) { // mom reads the sandals, uncle caught
      this.blue.scale.setScalar(1); this.blue.position.set(-0.9, 0, 0.8); this.blue.rotation.y = 2.62; this.red.position.set(30, 0, 0); this.green.position.set(30, 0, 0);
      this.mom.root.position.set(2.1, 0, -1.2); this.mom.root.rotation.y = -0.35; this.mom.setFace("irritated"); this.mom.armR.rotation.x = -0.2; this.mom.armL.rotation.set(-1.4, 0, -0.35);
      this.uncle.root.position.set(-2.8, 0, -5.4); this.uncle.root.rotation.y = 0.35; this.uncle.setFace("nervous"); this.uncle.legL.rotation.x = 0.6; this.uncle.legR.rotation.x = -0.6;
      h.root.position.set(30, 0, 0); C([0.2, 5.6, 9.2 - t * 0.02], [-0.2, 3.3, -2], 50);
    } else { // the loophole: carry the whole door
      h.root.position.set(0.2, 0, 1); h.root.rotation.y = 0.12; h.setFace("triumph"); h.armL.rotation.set(-2.9, 0, -0.2); h.armR.rotation.set(-2.9, 0, 0.2); h.legL.rotation.x = 0.5; h.legR.rotation.x = -0.5;
      this.carried.position.set(-2.6, 6.75, 1); this.carried.rotation.set(0, 0.12, -Math.PI / 2);
      this.blue.scale.setScalar(1.1); this.blue.position.set(-1.6, 0, 4.4); this.blue.rotation.y = 0.9; this.red.position.set(30, 0, 0); this.green.position.set(30, 0, 0);
      this.mom.root.position.set(3.9, 0, -8); this.mom.root.rotation.y = -0.3; this.mom.setFace("shocked");
      C([1, 4.4, 13.5 - t * 0.02], [0, 4.2, 0], 52);
    }
  }
}
