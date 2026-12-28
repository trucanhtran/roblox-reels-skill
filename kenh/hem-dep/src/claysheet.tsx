import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { CLAY, Sculpt } from "./sculpt";
const NAME: Record<string, string> = { bin: "Bin", haiBro: "Anh Hai", sau: "Cô Sáu", bay: "Chú Bảy", ma: "Má", baCho: "Bà bán rau", teo: "Tèo", na: "Bé Na" };
const Scene: React.FC<{ keys: string[]; cols: number }> = ({ keys, cols }) => {
  const { camera, gl } = useThree();
  const R = useMemo(() => {
    gl.toneMapping = THREE.NoToneMapping; gl.shadowMap.type = THREE.PCFSoftShadowMap; const R = new THREE.Group(), rows = Math.ceil(keys.length / cols);
    R.add(new THREE.HemisphereLight("#ffffff", "#8d8892", 1.35)); const k = new THREE.DirectionalLight("#fff7ee", 2.1); k.position.set(-14, 26, 24); k.castShadow = true; k.shadow.mapSize.set(4096, 4096); const c = k.shadow.camera; c.left = -16; c.right = 16; c.top = 14; c.bottom = -14; c.far = 90; k.shadow.bias = -.0006; k.shadow.normalBias = .02; k.shadow.radius = 5; R.add(k); const b = new THREE.DirectionalLight("#dfe8ff", .7); b.position.set(18, 6, 10); R.add(b);
    const clay = new THREE.MeshStandardMaterial({ color: "#b4b0b0", roughness: .62, vertexColors: true, side: THREE.DoubleSide }), skin = new THREE.MeshStandardMaterial({ color: "#efebe8", roughness: .8 }), hg = new RoundedBoxGeometry(1.25, 1.25, 1.25, 6, .3).translate(0, .625, 0);
    keys.forEach((key, i) => { const s = new Sculpt(); CLAY[key](s); const hair = s.mesh(clay); [-.0, -1.35, Math.PI].forEach((ry, v) => { const g = new THREE.Group(), h = new THREE.Mesh(hg, skin); h.castShadow = h.receiveShadow = true; g.add(h, hair.clone()); g.rotation.y = ry; g.position.set((i % cols - (cols - 1) / 2) * 9.6 + (v - 1) * 3, ((rows - 1) / 2 - Math.floor(i / cols)) * 2.95 - .8, 0); R.add(g); }); });
    return R;
  }, [gl, keys, cols]);
  const cam = camera as THREE.PerspectiveCamera; cam.position.set(0, 1.5, 60); cam.lookAt(0, 0, 0); cam.updateProjectionMatrix();
  return React.createElement("primitive", { object: R });
};
export const Clay: React.FC<{ keys: string[]; cols: number; width: number; height: number; fov: number }> = ({ keys, cols, width, height, fov }) => <AbsoluteFill style={{ background: "#e9e4e1" }}>
  <ThreeCanvas width={width} height={height} shadows gl={{ antialias: true, preserveDrawingBuffer: true }} camera={{ fov, near: 1, far: 200 }}><Scene keys={keys} cols={cols} /></ThreeCanvas>
  {keys.map((k, i) => <div key={k} style={{ position: "absolute", left: (i % cols) * width / cols + 26, top: Math.floor(i / cols) * height / Math.ceil(keys.length / cols) + 16, font: "800 34px Arial", color: "#4b4648" }}>{NAME[k]}</div>)}
</AbsoluteFill>;
