// Model sheets: the cast, the hair styles, the 35 expressions. Frame 0 front, frame 1 three-quarter back.
import React, { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { CAST, Someone, WEAR } from "./people";
import { FACES, Expr, drawFace } from "./faces";
import { HairStyle } from "./hair";

const lights = (R: THREE.Object3D) => { R.add(new THREE.HemisphereLight("#ffffff", "#d8c8c0", 1.5)); const s = new THREE.DirectionalLight("#fff4e0", 2.2); s.position.set(8, 16, 20); R.add(s); };
const NAMES: [string, string, Expr][] = [["bin", "Bin", "excited"], ["haiBro", "Anh Hai", "ashamed"], ["ma", "Má", "irritated"], ["bay", "Chú Bảy", "nervous"], ["sau", "Cô Sáu", "shocked"], ["baCho", "Bà bán rau", "curious"], ["teo", "Tèo", "devious"], ["na", "Bé Na", "pleased"]];
const HAIRS: [HairStyle, string, string, string][] = [["layered", "Rẽ lệch", "#f29bb0", "#ffe3e6"], ["bob", "Bob rẽ lệch", "#c9a46a", "#fff0c4"], ["bobcurl", "Bob mái cụp", "#ff5f8f", "#ffc4d6"], ["messy", "Rối", "#16b8a6", "#7df5d8"], ["curtain", "Rẽ giữa", "#7a4fe8", "#c3a6ff"], ["swept", "Vuốt chéo", "#2f7df5", "#8fd0ff"], ["slick", "Vuốt ngược", "#8e99b8", "#dfe6f7"], ["wolf", "Wolf cut", "#3a63f0", "#8fc0ff"], ["curly", "Xoăn", "#e8436b", "#ff94ae"], ["hawk", "Mào gà", "#ff4b3a", "#ffc22e"], ["long", "Dài", "#4b3b8f", "#8a74e0"], ["twin", "Hai chùm", "#ff7ab8", "#ffc6e0"], ["pony", "Đuôi ngựa", "#f7a12c", "#ffd98a"], ["braid", "Thắt bím", "#f7c52c", "#fff0a0"], ["bun", "Búi", "#7a2f4e", "#c2547e"], ["afro", "Xù", "#28b04e", "#8cf08a"]];

const Stage: React.FC<{ kind: "cast" | "hair" | "close" }> = ({ kind }) => {
  const f = useCurrentFrame(), { camera, scene, gl } = useThree();
  const o = useMemo(() => {
    gl.toneMapping = THREE.NoToneMapping; const R = new THREE.Group(); lights(R); const P: Someone[] = [];
    if (kind === "cast") NAMES.forEach(([k, , e], i) => { const c = new Someone(CAST[k]); c.root.position.set((i % 4 - 1.5) * 4.6, i < 4 ? 7.6 : 0, 0); c.setFace(e); c.armL.rotation.z = -.16; c.armR.rotation.z = i % 3 ? .16 : 2.5; P.push(c); R.add(c.root); });
    else if (kind === "close") [new Someone({ skin: "#ffe3d2", hair: "bob", color: "#c9a46a", tip: "#fff0c4", wear: WEAR.haiBro }), new Someone({ ...CAST.sau, glasses: undefined }), new Someone({ ...CAST.bin, scale: 1 }), new Someone({ ...CAST.haiBro, scale: 1 })].forEach((p, i) => { p.setFace((["confident", "excited", "irritated", "happy"] as Expr[])[i]); p.root.position.set((i % 2 - .5) * 3.5, i < 2 ? 0 : -3.4, 0); p.armL.visible = p.armR.visible = p.legL.visible = p.legR.visible = false; const q = p.hips.children[2]; q.scale.y = .3; q.position.y = 3.7; P.push(p); R.add(p.root); });
    else HAIRS.forEach(([h, , c, t], i) => { const w = Object.values(WEAR)[i % 8], p = new Someone({ skin: ["#ffcf9e", "#e3a877", "#ffd9b8", "#c98050"][i % 4], hair: h, color: c, tip: t, wear: w }); p.setFace((["happy", "calm", "confident", "pleased"] as Expr[])[i % 4]); p.root.position.set((i % 4 - 1.5) * 3.5, -Math.floor(i / 4) * 3.35 - 3.3, 0); p.armL.visible = p.armR.visible = p.legL.visible = p.legR.visible = false; const torso = p.hips.children[2]; torso.scale.y = .3; torso.position.y = 3.7; P.push(p); R.add(p.root); });
    return { R, P };
  }, [gl, scene, kind]);
  const cam = camera as THREE.PerspectiveCamera; o.P.forEach((p) => (p.root.rotation.y = f === 0 ? -.28 : 2.5));
  const c = kind === "close" ? { y: 3.05, z: 21, fov: 20 } : kind === "cast" ? { y: 6.6, z: 53, fov: 20 } : { y: -3.9, z: 40, fov: 20 }; cam.position.set(0, c.y + 1, c.z); cam.fov = c.fov; cam.lookAt(0, c.y, 0); cam.updateProjectionMatrix();
  return React.createElement("primitive", { object: o.R });
};
const Label: React.FC<{ t: string; x: number; y: number }> = ({ t, x, y }) => <div style={{ position: "absolute", left: x - 200, top: y, width: 400, textAlign: "center", font: "800 38px Arial", color: "#23262c" }}>{t}</div>;
export const Sheet: React.FC<{ kind: "cast" | "hair" | "close" }> = ({ kind }) => <AbsoluteFill style={{ background: "#eef3fb" }}>
  <ThreeCanvas width={1600} height={1500} gl={{ antialias: true, preserveDrawingBuffer: true }} camera={{ fov: 20, near: 1, far: 200 }}><Stage kind={kind} /></ThreeCanvas>
  {kind === "close" ? null : kind === "cast" ? NAMES.map(([, n], i) => <Label key={n} t={n} x={800 + (i % 4 - 1.5) * 370} y={i < 4 ? 690 : 1300} />) : HAIRS.map(([, n], i) => <Label key={n} t={n} x={800 + (i % 4 - 1.5) * 372} y={336 + Math.floor(i / 4) * 356} />)}
</AbsoluteFill>;
const VN = "Vui,Buồn,Giận,Bối rối,Hài lòng,Đau,Sợ,Nghiêm túc,Nhây,Thả thính,Lo lắng,Mệt,Sốc,Bực,Cái gì vậy trời,Nổi điên,Ghê,Tự tin,Choáng,Lo giùm,Tò mò,Dỗi,Bệnh,Cười bò,Mắc cỡ,Nghi ngờ,Chán,Chảnh,Lạnh,Bình thường,Khóc,Gian,Suy tư,Phấn khích,Chiến thắng".split(",");
const Cell: React.FC<{ e: Expr; i: number }> = ({ e, i }) => { const r = useRef<HTMLCanvasElement>(null); useLayoutEffect(() => drawFace(r.current!.getContext("2d")!, e), [e]);
  return <div style={{ width: 210, textAlign: "center", font: "700 24px Arial", color: "#23262c" }}><canvas ref={r} width={512} height={512} style={{ width: 200, height: 200, borderRadius: 34, border: "6px solid #0b0a0c", background: ["#ffcf9e", "#e3a877", "#ffd9b8", "#d99560"][i % 4], boxSizing: "border-box" }} />{VN[i]}</div>; };
export const Faces: React.FC = () => <AbsoluteFill style={{ background: "#eef3fb", flexDirection: "row", flexWrap: "wrap", gap: 14, padding: 20, alignContent: "flex-start" }}>{(Object.keys(FACES) as Expr[]).map((e, i) => <Cell key={e} e={e} i={i} />)}</AbsoluteFill>;
