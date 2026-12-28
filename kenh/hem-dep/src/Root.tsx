import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill, Composition, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { Alley } from "./alley";
import { Clay } from "./claysheet";
import { Sheet, Faces } from "./sheets";

const Inner: React.FC = () => {
  const f = useCurrentFrame();
  const { camera, scene, gl } = useThree();
  const w = useMemo(() => {
    gl.toneMapping = THREE.NeutralToneMapping; gl.shadowMap.type = THREE.PCFSoftShadowMap;
    scene.fog = new THREE.Fog("#cfe3f2", 50, 170);
    return new Alley();
  }, [gl, scene]);
  w.update(f, camera as THREE.PerspectiveCamera);
  return React.createElement("primitive", { object: w.root, dispose: null });
};
const Film: React.FC = () => {
  const f = useCurrentFrame();
  const cap = ["Ở con hẻm này", "nhìn dép là biết", "vác luôn cái cửa"][Math.min(2, Math.floor(f / 30))];
  return <AbsoluteFill style={{ background: "#cfe3f2" }}>
    <ThreeCanvas width={1080} height={1920} shadows gl={{ antialias: true, preserveDrawingBuffer: true }} camera={{ fov: 50, near: 0.2, far: 600 }}><Inner /></ThreeCanvas>
    <div style={{ position: "absolute", top: 1230, width: "100%", textAlign: "center", fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 84, color: "#fff", WebkitTextStroke: "16px #0b0a0c", paintOrder: "stroke fill" }}>{cap}</div>
  </AbsoluteFill>;
};
export const Root: React.FC = () => <>
  <Composition id="HemDep" component={Film} durationInFrames={90} fps={30} width={1080} height={1920} />
  <Composition id="Cast" component={Sheet} defaultProps={{ kind: "cast" as const }} durationInFrames={2} fps={30} width={1600} height={1500} />
  <Composition id="Hair" component={Sheet} defaultProps={{ kind: "hair" as const }} durationInFrames={2} fps={30} width={1600} height={1500} />
  <Composition id="Close" component={Sheet} defaultProps={{ kind: "close" as const }} durationInFrames={2} fps={30} width={1600} height={1500} />
  <Composition id="Clay1" component={Clay} defaultProps={{ keys: ["bin", "haiBro", "sau", "na"], cols: 1, width: 1300, height: 1620, fov: 11.4 }} durationInFrames={1} fps={30} width={1300} height={1620} />
  <Composition id="Clay2" component={Clay} defaultProps={{ keys: ["bay", "ma", "teo", "baCho"], cols: 1, width: 1300, height: 1620, fov: 11.4 }} durationInFrames={1} fps={30} width={1300} height={1620} />
  <Composition id="Faces" component={Faces} durationInFrames={1} fps={30} width={1600} height={1290} />
</>;
