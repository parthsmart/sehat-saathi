"use client";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type RefObject } from "react";
import * as THREE from "three";
import { FACTS, LIKELY, type Copy } from "./copy";

/** One miniature world. `chapter` is a float (0 = hero … 7 = end) that the page updates on scroll. */
type Props = { chapter: RefObject<number>; wake: RefObject<(() => void) | null>; world: Copy["world"]; still: boolean; lite: boolean; onReady: () => void };

const C = {
  ground: "#d9ead9", field: "#c3dfb4", crop: "#f1dc93", road: "#8f98b8", dash: "#ffffff", wall: "#fffaf0", brand: "#2a4fe0", deep: "#213fc0",
  sky: "#8aa6ff", sun: "#ffc53d", mint: "#34b98a", peach: "#ff9a6b", ink: "#111c4a", trunk: "#a67c5b", leaf: "#7dbb87", leaf2: "#5fa777", paper: "#ffffff", haze: "#eaf0fc",
};
const v3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const clamp = (n: number) => Math.min(1, Math.max(0, n));
const smooth = (a: number, b: number, n: number) => { const t = clamp((n - a) / (b - a)); return t * t * (3 - 2 * t); };
const inr = (n: number) => "₹" + n.toLocaleString("en-IN");

// Road through the six stops: home, signpost, checkpost, price board, quote, hospitals.
const STOP = { home: -40, ask: -24, check: -9, cost: 7, quote: 23, town: 41 };
const road = new THREE.CatmullRomCurve3([
  v3(-74, 0, 14), v3(-56, 0, 8), v3(STOP.home, 0, 3), v3(STOP.ask, 0, -1), v3(STOP.check, 0, 3), v3(STOP.cost, 0, 0),
  v3(STOP.quote, 0, 4), v3(STOP.town, 0, 1), v3(58, 0, -6), v3(78, 0, -10),
]);
const roadU = (x: number) => { let lo = 0, hi = 1; for (let i = 0; i < 24; i++) { const m = (lo + hi) / 2; if (road.getPointAt(m).x < x) lo = m; else hi = m; } return lo; };
const roadZ = (x: number) => road.getPointAt(roadU(x)).z;

// `w`: how many world units must fit across a phone. `dx`: phone-only sideways nudge of the target.
type Shot = { at: THREE.Vector3; from: THREE.Vector3; auto: number; w: number; dx: number };
const SHOTS: Shot[] = [
  { at: v3(-31, 1.5, -4), from: v3(-58, 14, 25), auto: -43, w: 15, dx: -2 },
  { at: v3(STOP.home + 1.6, 2.6, -3), from: v3(STOP.home - 5, 7, 18), auto: STOP.home + 1, w: 10.5, dx: 1.2 },
  { at: v3(STOP.ask + 0.4, 3, -4), from: v3(STOP.ask + 3, 6.5, 17), auto: STOP.ask - 1.4, w: 12, dx: -0.5 },
  { at: v3(STOP.check - 1, 3.6, 1), from: v3(STOP.check - 14, 8, 18), auto: STOP.check - 3.4, w: 11, dx: 0.6 },
  { at: v3(STOP.cost, 2.6, -4), from: v3(STOP.cost + 2, 7, 17), auto: STOP.cost - 2.8, w: 10, dx: 0 },
  { at: v3(STOP.quote + 2.2, 2.9, -2), from: v3(STOP.quote - 1, 7, 20), auto: STOP.quote + 0.4, w: 13, dx: 0.4 },
  { at: v3(STOP.town - 0.5, 3.4, -6), from: v3(STOP.town - 7.4, 17, 26.5), auto: STOP.town - 2, w: 23, dx: 0.6 },
  { at: v3(19, 0, -3), from: v3(-24, 30, 41), auto: STOP.town + 1, w: 27, dx: 6 },
];

/* ---------- Text drawn into textures, so labels live inside the world ---------- */
type Line = { text: string; size: number; weight?: number; color?: string };
function fontOf(kind: "--font-head" | "--font-body") { return getComputedStyle(document.body).getPropertyValue(kind).trim() || "sans-serif"; }
function makeLabel(lines: Line[], bg: string, dot?: string) {
  const s = 3, c = document.createElement("canvas"), g = c.getContext("2d")!;
  const font = (l: Line) => `${l.weight ?? 600} ${l.size * s}px ${fontOf("--font-head")}`;
  const pad = 16 * s, dw = dot ? 20 * s : 0;
  let w = 0, h = 14 * s;
  for (const l of lines) { g.font = font(l); w = Math.max(w, g.measureText(l.text).width); h += l.size * 1.32 * s; }
  c.width = Math.ceil(w + pad * 2 + dw); c.height = Math.ceil(h);
  g.fillStyle = bg; g.beginPath(); g.roundRect(0, 0, c.width, c.height, 14 * s); g.fill();
  if (dot) { g.fillStyle = dot; g.beginPath(); g.arc(pad + 5 * s, c.height / 2, 6 * s, 0, 7); g.fill(); }
  let y = 7 * s;
  for (const l of lines) { g.font = font(l); g.fillStyle = l.color ?? C.ink; g.textBaseline = "middle"; y += l.size * 0.66 * s; g.fillText(l.text, pad + dw, y + s); y += l.size * 0.66 * s; }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return { t, w: c.width / s, h: c.height / s };
}
const BOTTOM = new THREE.Vector2(0.5, 0);
function Label({ lines, bg = "#fff", dot, position, k = 0.016 }: { lines: Line[]; bg?: string; dot?: string; position: [number, number, number]; k?: number }) {
  const boost = useThree((st) => (st.size.width < 640 ? 1.28 : 1));
  const key = JSON.stringify([lines, bg, dot]);
  // eslint-disable-next-line react-hooks/exhaustive-deps -- key captures the content
  const l = useMemo(() => makeLabel(lines, bg, dot), [key]);
  useEffect(() => () => l.t.dispose(), [l]);
  return (
    <group position={position}>
      <sprite scale={[l.w * k * boost, l.h * k * boost, 1]} center={BOTTOM} renderOrder={5}>
        <spriteMaterial key={key} map={l.t} transparent depthWrite={false} toneMapped={false} fog={false} />
      </sprite>
    </group>
  );
}
function usePaper(w: Copy["world"]) {
  const tex = useMemo(() => {
    const c = document.createElement("canvas"); c.width = 640; c.height = 840;
    const g = c.getContext("2d")!, head = fontOf("--font-head"), body = fontOf("--font-body");
    g.fillStyle = "#fff"; g.fillRect(0, 0, 640, 840);
    g.fillStyle = C.deep; g.fillRect(0, 0, 640, 118);
    g.fillStyle = "#fff"; g.font = `600 44px ${head}`; g.textBaseline = "middle"; g.fillText(w.quoteTitle, 44, 62);
    g.fillStyle = C.ink; g.font = `600 42px ${head}`; g.fillText(w.quoteLines[0], 44, 190);
    g.font = `700 108px ${head}`; g.fillText(inr(FACTS.quoted), 40, 304);
    g.strokeStyle = "#d5dbeb"; g.lineWidth = 3;
    g.font = `500 37px ${body}`; g.fillStyle = "#2c3555";
    [1, 2, 3].forEach((i) => { const y = 420 + (i - 1) * 124; g.beginPath(); g.moveTo(44, y); g.lineTo(596, y); g.stroke(); g.fillText(w.quoteLines[i], 58, y + 64); });
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    return t;
  }, [w]);
  useEffect(() => () => tex.dispose(), [tex]);
  return tex;
}

/* ---------- Props ---------- */
const Mat = ({ c, r = 0.85 }: { c: string; r?: number }) => <meshStandardMaterial color={c} roughness={r} />;
function Box({ s, p, c, r = 0.06, rot }: { s: [number, number, number]; p: [number, number, number]; c: string; r?: number; rot?: [number, number, number] }) {
  return <RoundedBox args={s} radius={Math.min(r, ...s.map((n) => n / 2.1))} smoothness={2} position={p} rotation={rot} castShadow receiveShadow><Mat c={c} /></RoundedBox>;
}
function House({ position, roof = C.peach, scale = 1, turn = 0 }: { position: [number, number, number]; roof?: string; scale?: number; turn?: number }) {
  return (
    <group position={position} scale={scale} rotation-y={turn}>
      <Box s={[4, 2.4, 3.2]} p={[0, 1.2, 0]} c={C.wall} />
      <mesh position={[0, 3.15, 0]} rotation-y={Math.PI / 4} scale={[1, 1, 0.84]} castShadow><coneGeometry args={[3.3, 1.6, 4]} /><Mat c={roof} /></mesh>
      <Box s={[0.9, 1.6, 0.12]} p={[-0.9, 0.8, 1.62]} c={C.brand} />
      <Box s={[1, 0.8, 0.12]} p={[0.9, 1.35, 1.62]} c="#bfe3f7" />
      <Box s={[4.4, 0.16, 1.1]} p={[0, 0.08, 2.1]} c="#efe3cf" />
    </group>
  );
}
function Hospital({ position, scale = 1, floors = 3, turn = 0, tone = C.brand }: { position: [number, number, number]; scale?: number; floors?: number; turn?: number; tone?: string }) {
  const h = floors * 1.25 + 0.5;
  return (
    <group position={position} scale={scale} rotation-y={turn}>
      <Box s={[5, h, 3.6]} p={[0, h / 2, 0]} c="#fbfcff" r={0.12} />
      {Array.from({ length: floors }, (_, i) => <Box key={i} s={[4.3, 0.5, 0.1]} p={[0, 1.7 + i * 1.2 - (i === floors - 1 ? 0.05 : 0), 1.82]} c="#a9c9f5" />).slice(0, floors - 1)}
      <Box s={[5.2, 0.22, 3.8]} p={[0, h, 0]} c={tone} />
      <Box s={[1.5, 1, 0.12]} p={[0, 0.5, 1.84]} c={tone} />
      <Box s={[2.3, 0.14, 1.1]} p={[0, 1.12, 2.3]} c={tone} />
      <group position={[0, h + 0.95, 1]}>
        <Box s={[0.42, 1.3, 0.3]} p={[0, 0, 0]} c={tone} /><Box s={[1.3, 0.42, 0.3]} p={[0, 0, 0]} c={tone} />
      </group>
    </group>
  );
}
function Auto() {
  const wheel = (x: number, z: number) => (
    <mesh key={`${x}${z}`} position={[x, 0.24, z]} rotation-x={Math.PI / 2} castShadow><cylinderGeometry args={[0.24, 0.24, 0.16, 14]} /><Mat c="#28304f" /></mesh>
  );
  return (
    <group scale={1.15}>
      <Box s={[2, 0.62, 1.12]} p={[0, 0.6, 0]} c="#1f8a63" r={0.2} />
      <Box s={[1.5, 0.16, 1.16]} p={[-0.18, 1.72, 0]} c={C.sun} r={0.08} />
      <Box s={[0.14, 0.95, 1.1]} p={[-0.86, 1.3, 0]} c={C.sun} />
      <Box s={[0.07, 0.86, 1]} p={[0.62, 1.26, 0]} c="#cfe6f7" rot={[0, 0, 0.18]} />
      <Box s={[0.5, 0.6, 0.9]} p={[-0.45, 1.05, 0]} c="#3a4468" />
      <mesh position={[0.06, 1.3, 0]} castShadow><sphereGeometry args={[0.2, 14, 12]} /><Mat c="#b57f5b" /></mesh>
      <mesh position={[1.02, 0.66, 0]}><sphereGeometry args={[0.12, 10, 10]} /><meshBasicMaterial color="#fff6d8" /></mesh>
      {wheel(0.82, 0)}{wheel(-0.6, 0.5)}{wheel(-0.6, -0.5)}
    </group>
  );
}

function seeded(n: number) { let s = n; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
/** Trees and houses scattered away from the road and from the stops, as instanced meshes. */
function Scatter({ lite }: { lite: boolean }) {
  const trunks = useRef<THREE.InstancedMesh>(null), leaves = useRef<THREE.InstancedMesh>(null), blocks = useRef<THREE.InstancedMesh>(null), caps = useRef<THREE.InstancedMesh>(null);
  const { trees, homes } = useMemo(() => {
    const r = seeded(42), trees: number[][] = [], homes: number[][] = [];
    const stops = Object.values(STOP);
    for (let i = 0; i < 900 && trees.length < (lite ? 90 : 170); i++) {
      const x = -72 + r() * 146, z = -34 + r() * 48, d = z - roadZ(Math.min(76, x));
      if (Math.abs(d) < 3.6 || (d > 0 && d < 15 && x > -52 && x < 50) || (d < 0 && d > -13 && stops.some((s) => Math.abs(s - x) < 7.2))) continue;
      trees.push([x, z, 0.7 + r() * 0.75, r()]);
    }
    for (let i = 0; i < 700 && homes.length < 46; i++) {
      const x = 28 + r() * 38, z = -34 + r() * 26, d = z - roadZ(x);
      if (d > -12 || homes.some((h) => Math.hypot(h[0] - x, h[1] - z) < 3.6)) continue;
      homes.push([x, z, 1.5 + r() * 3, r()]);
    }
    return { trees: trees.filter((t) => !homes.some((h) => Math.hypot(h[0] - t[0], h[1] - t[1]) < 2.6)), homes };
  }, [lite]);
  useLayoutEffect(() => {
    const o = new THREE.Object3D(), col = new THREE.Color();
    trees.forEach(([x, z, s, q], i) => {
      o.rotation.set(0, q * 6, 0);
      o.position.set(x, 0.6 * s, z); o.scale.set(s, s, s); o.updateMatrix(); trunks.current!.setMatrixAt(i, o.matrix);
      o.position.set(x, 2 * s, z); o.scale.set(s, s * (1 + q * 0.4), s); o.updateMatrix(); leaves.current!.setMatrixAt(i, o.matrix);
      leaves.current!.setColorAt(i, col.set(q > 0.5 ? C.leaf : C.leaf2));
    });
    const walls = ["#fff6e6", "#f6e7dc", "#e8eefc", "#fdf1d2"], roofs = [C.peach, "#9db6f7", "#e9c46a", "#d7dcec"];
    homes.forEach(([x, z, h, q], i) => {
      o.rotation.set(0, 0, 0);
      o.position.set(x, h / 2, z); o.scale.set(2.5, h, 2.3); o.updateMatrix(); blocks.current!.setMatrixAt(i, o.matrix); blocks.current!.setColorAt(i, col.set(walls[Math.floor(q * 4)]));
      o.position.set(x, h + 0.1, z); o.scale.set(2.7, 0.22, 2.5); o.updateMatrix(); caps.current!.setMatrixAt(i, o.matrix); caps.current!.setColorAt(i, col.set(roofs[Math.floor(q * 40) % 4]));
    });
    [trunks, leaves, blocks, caps].forEach((m) => { m.current!.instanceMatrix.needsUpdate = true; if (m.current!.instanceColor) m.current!.instanceColor.needsUpdate = true; m.current!.computeBoundingSphere(); });
  }, [trees, homes]);
  return (
    <>
      <instancedMesh ref={trunks} args={[undefined, undefined, trees.length]} castShadow><cylinderGeometry args={[0.13, 0.18, 1.3, 6]} /><Mat c={C.trunk} /></instancedMesh>
      <instancedMesh ref={leaves} args={[undefined, undefined, trees.length]} castShadow><icosahedronGeometry args={[1.05, 1]} /><meshStandardMaterial roughness={0.95} flatShading /></instancedMesh>
      <instancedMesh ref={blocks} args={[undefined, undefined, homes.length]} castShadow receiveShadow><boxGeometry /><meshStandardMaterial roughness={0.9} /></instancedMesh>
      <instancedMesh ref={caps} args={[undefined, undefined, homes.length]} castShadow><boxGeometry /><meshStandardMaterial roughness={0.9} /></instancedMesh>
    </>
  );
}
function Land() {
  const [ribbon, dashes] = useMemo(() => {
    const strip = (half: number, y: number, from = 0, to = 1, n = 220) => {
      const p: number[] = [], idx: number[] = [];
      for (let i = 0; i <= n; i++) {
        const u = from + ((to - from) * i) / n, a = road.getPointAt(u), t = road.getTangentAt(u);
        p.push(a.x + t.z * half, y, a.z - t.x * half, a.x - t.z * half, y, a.z + t.x * half);
        if (i < n) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
      }
      return { p, idx };
    };
    const geo = (parts: { p: number[]; idx: number[] }[]) => {
      const p: number[] = [], idx: number[] = [];
      parts.forEach((s) => { const o = p.length / 3; p.push(...s.p); idx.push(...s.idx.map((i) => i + o)); });
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
    };
    return [geo([strip(1.75, 0.03)]), geo(Array.from({ length: 56 }, (_, i) => strip(0.07, 0.05, i / 56, i / 56 + 0.008, 4)))];
  }, []);
  const fields: [number, number, number, number, string][] = [[-58, -10, 13, 9, C.crop], [-54, -21, 16, 9, C.field], [-22, -20, 14, 9, C.crop], [-4, -22, 15, 10, C.field], [14, -20, 12, 8, C.crop], [-62, 24, 16, 9, C.field], [-20, 24, 18, 8, C.field], [12, 24, 16, 8, C.crop]];
  return (
    <>
      <mesh rotation-x={-Math.PI / 2} receiveShadow><planeGeometry args={[420, 320]} /><Mat c={C.ground} r={1} /></mesh>
      <mesh geometry={ribbon} receiveShadow><meshStandardMaterial color={C.road} roughness={1} side={THREE.DoubleSide} /></mesh>
      <mesh geometry={dashes}><meshBasicMaterial color={C.dash} side={THREE.DoubleSide} /></mesh>
      {fields.map(([x, z, w, d, c]) => (
        <group key={`${x}${z}`} position={[x, 0, z]}>
          {Array.from({ length: 6 }, (_, i) => <mesh key={i} position={[0, 0.06, -d / 2 + (i + 0.5) * (d / 6)]} receiveShadow><boxGeometry args={[w, 0.14, d / 6 - 0.45]} /><Mat c={c} r={1} /></mesh>)}
        </group>
      ))}
      {[[-70, -62, 34, 9], [-24, -70, 44, 12], [30, -66, 38, 9], [78, -58, 32, 11]].map(([x, z, r, h]) => (
        <mesh key={x} position={[x, -1, z]} scale={[r, h, 16]}><sphereGeometry args={[1, 28, 14]} /><Mat c="#c4dcd2" r={1} /></mesh>
      ))}
    </>
  );
}

const BLOCK = 0.155; // world units per ₹1,000, the same scale for the price pillars and the bill
function World({ chapter, wake, world: w, still, lite, onReady }: Props) {
  const { camera, size, invalidate } = useThree();
  const auto = useRef<THREE.Group>(null), sun = useRef<THREE.DirectionalLight>(null), now = useRef(chapter.current);
  const bubble = useRef<THREE.Group>(null), sign = useRef<THREE.Group>(null), bars = useRef<THREE.Group>(null), marks = useRef<THREE.Group>(null), extra = useRef<THREE.Group>(null), pins = useRef<THREE.Group>(null), lamps = useRef<THREE.Group>(null), barrier = useRef<THREE.Group>(null), gate = useRef<THREE.Group>(null), quotedTag = useRef<THREE.Group>(null);
  const paper = usePaper(w);
  const at = useMemo(() => new THREE.Vector3(), []), from = useMemo(() => new THREE.Vector3(), []);
  const us = useMemo(() => SHOTS.map((s) => roadU(s.auto)), []);
  const told = useRef(false), moving = useRef(false);

  useEffect(() => { wake.current = () => invalidate(); invalidate(); return () => { wake.current = null; }; }, [invalidate, wake]);
  useLayoutEffect(() => {
    // Keep the subject clear of the text: right of it on wide screens, above it on phones.
    const cam = camera as THREE.PerspectiveCamera, wide = size.width >= 1024;
    cam.fov = 34; cam.near = 1; cam.far = 260;
    // A phone on its side: the text sits low on the left, so the subject goes right and a little down.
    const side = !wide && size.width > size.height * 1.4;
    cam.setViewOffset(size.width, size.height, wide ? -size.width * 0.215 : side ? -size.width * 0.2 : 0, wide ? size.height * 0.02 : side ? -size.height * 0.06 : size.height * (size.width > size.height * 0.85 ? 0.21 : 0.175), size.width, size.height);
    cam.updateProjectionMatrix(); invalidate();
  }, [camera, size, invalidate]);

  useFrame((_, dt) => {
    const goal = still ? Math.round(chapter.current) : chapter.current;
    const c = (now.current = still ? goal : THREE.MathUtils.damp(now.current, goal, 5.5, moving.current ? Math.min(dt, 0.5) : 1 / 60));
    const i = Math.min(SHOTS.length - 2, Math.floor(c)), f = smooth(0, 1, c - i), a = SHOTS[i], b = SHOTS[i + 1];
    at.lerpVectors(a.at, b.at, f); from.lerpVectors(a.from, b.from, f);
    if (size.width < 1024) {
      // Phones and tablets: back off until the chapter's subject fits the width.
      const w = a.w + (b.w - a.w) * f, dx = a.dx + (b.dx - a.dx) * f, aspect = Math.min(0.7 - 0.2 * Math.max(0, 1 - now.current), size.width / size.height);
      from.sub(at).setLength(w / (0.611 * aspect)); at.x += dx; camera.position.copy(at).add(from);
    } else {
      camera.position.copy(at).addScaledVector(from.sub(at), Math.max(1, 1.5 - (size.width / size.height) * 0.3));
    }
    camera.lookAt(at);
    sun.current!.position.set(at.x - 14, 30, at.z + 16); sun.current!.target.position.copy(at); sun.current!.target.updateMatrixWorld();

    const u = us[i] + (us[i + 1] - us[i]) * f, p = road.getPointAt(u), t = road.getTangentAt(u);
    auto.current!.position.set(p.x + t.z * -0.7, 0.05, p.z + t.x * 0.7); auto.current!.rotation.y = Math.atan2(-t.z, t.x);

    const pop = (g: THREE.Object3D, s: number) => { g.visible = s > 0.01; g.scale.setScalar(Math.max(0.001, s)); };
    const during = (n: number) => smooth(n - 0.5, n - 0.2, c) * (1 - smooth(n + 0.5, n + 0.75, c));
    pop(bubble.current!, during(2));
    gate.current!.children.forEach((l) => pop(l, during(3)));
    pop(quotedTag.current!, during(5));
    sign.current!.children.forEach((arm, n) => pop(arm, smooth(1.6 + n * 0.08, 1.95 + n * 0.02, c) * (1 - smooth(2.5, 2.75, c))));
    lamps.current!.children.forEach((l, n) => ((l as THREE.Mesh).material as THREE.MeshStandardMaterial).color.set(c > 2.72 + n * 0.12 ? C.mint : "#c9cfe0"));
    barrier.current!.rotation.x = -1.25 * smooth(3, 3.3, c);
    bars.current!.children.forEach((g, n) => { const s = smooth(3.4 + n * 0.1, 3.8 + n * 0.09, c); g.children[0].scale.y = Math.max(0.001, s); g.children[1].position.y = g.userData.h * s + 0.35; pop(g.children[1], smooth(0.5, 1, s) * (1 - smooth(4.5, 4.75, c))); });
    marks.current!.children.forEach((m, n) => { const s = smooth(4.45 + n * 0.12, 4.6 + n * 0.12, c); m.visible = s > 0; m.scale.x = Math.max(0.001, s); });
    extra.current!.children.forEach((g, n) => { const s = smooth(4.5 + n * 0.12, 4.7 + n * 0.1, c); g.visible = s > 0.01; g.position.y = g.userData.y + (1 - s) * 5; const tag = g.children[g.children.length - 1]; pop(tag, 1 - smooth(5.5, 5.75, c)); });
    pins.current!.children.forEach((g, n) => { const s = smooth(5.5 + n * 0.1, 5.8 + n * 0.08, c) * (1 - smooth(6.35, 6.7, c)); pop(g, s); });

    moving.current = Math.abs(goal - now.current) > 0.0004; // the clock keeps running while idle, so the first step after a rest is a normal one
    if (moving.current) invalidate();
    if (!told.current) { told.current = true; onReady(); }
  });

  const big = (text: string, color = C.ink): Line => ({ text, size: 30, weight: 700, color });
  const small = (text: string, color = "#4f5a7a"): Line => ({ text, size: 19, weight: 500, color });
  const levels = [[w.low, FACTS.low, C.sky], [w.typical, FACTS.typical, C.brand], [w.high, FACTS.high, C.sky]] as const;
  const base = FACTS.quoted / 1000 * BLOCK;
  const adds = [[w.lens, FACTS.lens, C.sun], [w.medicines, FACTS.medicines, C.peach], [w.tests, FACTS.tests, C.mint]] as const;
  const zAsk = roadZ(STOP.ask), zCheck = roadZ(STOP.check), zCost = roadZ(STOP.cost), zQ = roadZ(STOP.quote), zT = roadZ(STOP.town);
  // Real hospital names and distances from our Gorakhpur data. Positions here are illustrative.
  const near = [["Netra Nidan Eye Hospital", 0.5, -6, -6.6, 3, C.brand], ["Sanjeevani Hospital", 0.9, 0.4, -9.5, 4, "#1f8a63"], ["Nav Jyoti Eye Hospital", 1.2, 6.6, -6.6, 3, "#d9772f"]] as const;

  return (
    <>
      <fog attach="fog" args={[C.haze, 80, 210]} />
      <hemisphereLight args={["#ffffff", "#cfe0d2", 1.75]} />
      <directionalLight ref={sun} intensity={2.1} color="#fff3dd" castShadow={!lite} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0006} shadow-normalBias={0.05}>
        <orthographicCamera attach="shadow-camera" args={[-38, 38, 34, -34, 1, 90]} />
      </directionalLight>
      <Land /><Scatter lite={lite} />
      <group ref={auto}><Auto /></group>

      {/* 1 Home and the quote */}
      <House position={[STOP.home - 1.6, 0, roadZ(STOP.home) - 7.4]} turn={0.12} scale={1.25} />
      <House position={[STOP.home - 9, 0, roadZ(STOP.home) - 9]} roof="#9db6f7" turn={0.35} />
      <group position={[STOP.home + 5, 2.65, roadZ(STOP.home) - 4.4]} rotation={[-0.05, -0.2, 0]}>
        <Box s={[3.7, 4.86, 0.12]} p={[0, 0, -0.07]} c="#dfe5f3" /><mesh castShadow><planeGeometry args={[3.55, 4.66]} /><meshBasicMaterial map={paper} toneMapped={false} /></mesh>
      </group>

      {/* 2 Signpost */}
      <group position={[STOP.ask + 2.6, 0, zAsk - 4]}>
        <mesh position={[0, 2.7, 0]} castShadow><cylinderGeometry args={[0.13, 0.16, 5.4, 10]} /><Mat c="#5a668f" /></mesh>
        <group ref={sign}>
          <group position={[0, 4.5, 0.2]}><Label lines={[{ text: w.eye, size: 34, weight: 700, color: "#fff" }]} bg={C.brand} position={[0.4, 0, 0]} /></group>
          <group position={[0, 3.45, 0.2]}><Label lines={[small(w.other[0])]} bg="#e6eaf6" position={[-0.7, 0, 0]} /></group>
          <group position={[0, 2.65, 0.2]}><Label lines={[small(w.other[1])]} bg="#e6eaf6" position={[0.7, 0, 0]} /></group>
        </group>
      </group>
      <group ref={bubble} position={[STOP.ask - 2, 3, roadZ(STOP.ask - 2)]}><Label lines={[{ text: `“${w.bubble}”`, size: 24, weight: 600 }]} bg={C.sun} position={[0.6, 0, 0]} /></group>

      {/* 3 Checkpost */}
      <group position={[STOP.check, 0, zCheck]} rotation-y={0.05}>
        <Box s={[0.5, 5, 0.5]} p={[0, 2.5, -2.9]} c={C.deep} /><Box s={[0.5, 5, 0.5]} p={[0, 2.5, 2.9]} c={C.deep} />
        <Box s={[0.8, 1, 7]} p={[0, 5.1, 0]} c={C.brand} r={0.15} />
        <group ref={lamps}>{[-2, 0, 2].map((z) => <mesh key={z} position={[-0.45, 5.1, z]}><sphereGeometry args={[0.36, 18, 16]} /><meshStandardMaterial roughness={0.4} /></mesh>)}</group>
        <group ref={barrier} position={[0, 1.1, -2.6]}><Box s={[0.14, 0.2, 4.9]} p={[0, 0, 2.5]} c="#fff" />{[0.8, 2.2, 3.6].map((z) => <Box key={z} s={[0.16, 0.22, 0.6]} p={[0, 0, z]} c={C.peach} />)}</group>
        <group ref={gate}>{[w.rules, ...w.ai].map((n, k) => <Label key={k} lines={[{ text: n, size: 22, weight: 600 }]} position={[0, 5.95 + (k % 2) * 1.05, -2.6 + k * 2.6]} dot={C.mint} />)}</group>
      </group>

      {/* 4 Likely price */}
      <group ref={bars} position={[STOP.cost, 0, zCost - 4.6]}>
        {levels.map(([n, v, col], k) => (
          <group key={k} position={[(k - 1) * 3.1, 0, 0]} userData={{ h: (v / 1000) * BLOCK }}>
            <group><Box s={[2, (v / 1000) * BLOCK, 2]} p={[0, (v / 2000) * BLOCK, 0]} c={col} r={0.12} /></group>
            <Label lines={[small(n), big(inr(v), k === 1 ? C.deep : C.ink)]} position={[0, 4, 0]} k={0.018} />
          </group>
        ))}
      </group>

      {/* 5 What the quote left out */}
      <group position={[STOP.quote - 1.6, 2.65, zQ - 4.6]} rotation={[-0.05, 0.12, 0]}>
        <Box s={[3.7, 4.86, 0.12]} p={[0, 0, -0.07]} c="#dfe5f3" /><mesh castShadow><planeGeometry args={[3.55, 4.66]} /><meshBasicMaterial map={paper} toneMapped={false} /></mesh>
        <group ref={marks} position={[-1.6, 0, 0.02]}>
          {[C.sun, C.mint, C.peach].map((col, k) => <group key={k} position={[0, -0.355 - k * 0.688, 0]}><mesh position-x={1.6}><planeGeometry args={[3.2, 0.52]} /><meshBasicMaterial color={col} transparent opacity={0.55} blending={THREE.MultiplyBlending} premultipliedAlpha toneMapped={false} fog={false} /></mesh></group>)}
        </group>
      </group>
      <group position={[STOP.quote + 3.2, 0, zQ - 4.4]}>
        <Box s={[2.4, base, 2.4]} p={[0, base / 2, 0]} c={C.sky} r={0.1} />
        <group ref={quotedTag} position={[-0.1, 1.55, 2.4]}><Label lines={[{ text: `${w.quoted} ${inr(FACTS.quoted)}`, size: 22, weight: 700 }]} position={[0, 0, 0]} k={0.0125} /></group>
        <group ref={extra}>
          {adds.map(([n, v, col], k) => {
            const y = base + adds.slice(0, k).reduce((s, x) => s + (x[1] / 1000) * BLOCK, 0), h = (v / 1000) * BLOCK;
            return (
              <group key={k} userData={{ y }}>
                <mesh position-y={h / 2} castShadow><boxGeometry args={[2.4, h, 2.4]} /><Mat c={col} /></mesh>
                <Label lines={[{ text: `${n} +${inr(v)}`, size: 20, weight: 600 }]} dot={col} position={[2.9, [-0.5, -0.1, 0.35][k], 1]} k={0.0145} />
              </group>
            );
          })}
          <group userData={{ y: base + ((LIKELY - FACTS.quoted) / 1000) * BLOCK }}><Label lines={[small(w.likely, "#dbe4ff"), big(inr(LIKELY), "#fff")]} bg={C.deep} position={[0, 1.15, 0]} k={0.018} /></group>
        </group>
      </group>

      {/* 6 The town */}
      {near.map(([n, , x, z, fl, col], k) => <Hospital key={n} position={[STOP.town + x, 0, zT + z]} floors={fl} tone={col} turn={[0.2, 0, -0.2][k]} />)}
      <group ref={pins}>
        {near.map(([n, km, x, z, fl]) => <group key={n} position={[STOP.town + x, fl * 1.25 + 2.7, zT + z]}><Label lines={[{ text: n, size: 24, weight: 600 }, small(`${km} ${w.km}`)]} position={[0, 0, 0]} k={0.0205} /></group>)}
      </group>
      <group position={[STOP.town + 15, 0, -15]}>
        {[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([x, z]) => <mesh key={`${x}${z}`} position={[x, 2.6, z]} castShadow><cylinderGeometry args={[0.13, 0.13, 5.2, 6]} /><Mat c="#aeb8d6" /></mesh>)}
        <mesh position-y={6} castShadow><cylinderGeometry args={[1.9, 1.7, 2, 18]} /><Mat c="#cfd9f3" /></mesh>
        <mesh position-y={7.3} castShadow><coneGeometry args={[2, 0.8, 18]} /><Mat c={C.brand} /></mesh>
      </group>
    </>
  );
}

export default function Scene(props: Omit<Props, "onReady"> & { onReady: () => void; onLost: () => void }) {
  const [fonts, setFonts] = useState(false);
  const { onLost } = props;
  useEffect(() => {
    let live = true;
    const h = fontOf("--font-head"), b = fontOf("--font-body"), txt = "₹ABC कखग";
    Promise.race([Promise.all([`600 30px ${h}`, `700 30px ${h}`, `500 30px ${h}`, `500 30px ${b}`].map((f) => document.fonts.load(f, txt))), new Promise((r) => setTimeout(r, 2500))])
      .catch(() => {}).then(() => { if (live) setFonts(true); });
    return () => { live = false; };
  }, []);
  if (!fonts) return null;
  return (
    <Canvas aria-hidden shadows={!props.lite} frameloop="demand" dpr={[1, props.lite ? 1.25 : 1.75]} gl={{ antialias: true, alpha: true, preserveDrawingBuffer: false }}
      onCreated={({ gl }) => { gl.toneMapping = THREE.NoToneMapping; gl.domElement.addEventListener("webglcontextlost", onLost, { once: true }); }}>
      <World {...props} />
    </Canvas>
  );
}
