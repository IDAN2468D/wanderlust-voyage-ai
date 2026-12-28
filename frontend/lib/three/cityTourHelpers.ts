import * as THREE from "three";
import type { CityTheme } from "./cityThemes";

export type TourMood = "sunset" | "night";

export function hashSeed(text: string): number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function createWindowTexture(seed: number, theme: CityTheme): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 256;
  const ctx = c.getContext("2d");
  const rng = mulberry32(seed ^ 0x9e3779b9);
  if (ctx) {
    ctx.fillStyle = theme.wallColor;
    ctx.fillRect(0, 0, c.width, c.height);
    // Subtle roof trim band at top
    ctx.fillStyle = theme.roofColor;
    ctx.fillRect(0, 0, c.width, 14);
    for (let y = 22; y < c.height - 10; y += 18) {
      for (let x = 10; x < c.width - 10; x += 16) {
        const lit = rng();
        ctx.fillStyle = lit > 0.56 ? theme.windowGlow : lit > 0.32 ? "rgba(15,23,42,0.75)" : "rgba(15,23,42,0.45)";
        ctx.fillRect(x, y, 9, 10);
      }
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function createSkyTexture(mood: TourMood): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 256;
  const ctx = c.getContext("2d");
  if (ctx) {
    const grad = ctx.createLinearGradient(0, 0, 0, 256);
    if (mood === "sunset") {
      grad.addColorStop(0, "#1e1b4b");
      grad.addColorStop(0.42, "#7c2d12");
      grad.addColorStop(0.75, "#f97316");
      grad.addColorStop(1, "#fde68a");
    } else {
      grad.addColorStop(0, "#020617");
      grad.addColorStop(0.55, "#0f172a");
      grad.addColorStop(1, "#1e293b");
    }
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 512, 256);
    if (mood === "night") {
      ctx.fillStyle = "#ffffff";
      for (let i = 0; i < 120; i++) {
        ctx.globalAlpha = 0.35 + (i % 6) * 0.1;
        ctx.fillRect((i * 73) % 512, (i * 29) % 130, 2, 2);
      }
      ctx.globalAlpha = 1;
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function createTourJetMesh(): THREE.Group {
  const jet = new THREE.Group();
  const bodyMat = new THREE.MeshStandardMaterial({ color: "#f8fafc", emissive: "#fbbf24", emissiveIntensity: 0.45, roughness: 0.3, metalness: 0.5 });
  const body = new THREE.Mesh(new THREE.ConeGeometry(0.45, 2.8, 8), bodyMat);
  body.rotation.x = Math.PI / 2;
  const wings = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.1, 0.8), bodyMat);
  wings.position.z = 0.2;
  const tail = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.85, 0.6), bodyMat);
  tail.position.set(0, 0.4, -1.1);
  jet.add(body, wings, tail);
  return jet;
}

export function applyTourMood(
  scene: THREE.Scene,
  skyMat: THREE.MeshBasicMaterial,
  hemi: THREE.HemisphereLight,
  sun: THREE.DirectionalLight,
  mood: TourMood
): void {
  skyMat.map?.dispose();
  skyMat.map = createSkyTexture(mood);
  skyMat.needsUpdate = true;
  if (mood === "sunset") {
    scene.fog = new THREE.FogExp2("#3b2238", 0.0068);
    hemi.color.set("#fdba74");
    hemi.groundColor.set("#1e1b4b");
    hemi.intensity = 1.25;
    sun.color.set("#fb923c");
    sun.intensity = 2.0;
  } else {
    scene.fog = new THREE.FogExp2("#091126", 0.0082);
    hemi.color.set("#60a5fa");
    hemi.groundColor.set("#020617");
    hemi.intensity = 0.9;
    sun.color.set("#38bdf8");
    sun.intensity = 1.35;
  }
}

export function pickSupportedVideoMime(): { mimeType: string; ext: string } {
  if (typeof MediaRecorder === "undefined") return { mimeType: "", ext: "webm" };
  const candidates = [
    { mimeType: "video/mp4;codecs=avc1", ext: "mp4" },
    { mimeType: "video/mp4", ext: "mp4" },
    { mimeType: "video/webm;codecs=vp9", ext: "webm" },
    { mimeType: "video/webm;codecs=vp8", ext: "webm" },
    { mimeType: "video/webm", ext: "webm" },
  ];
  return candidates.find((c) => MediaRecorder.isTypeSupported(c.mimeType)) ?? { mimeType: "", ext: "webm" };
}

export function recordCanvasClip(
  canvas: HTMLCanvasElement,
  durationMs: number,
  onProgress: (pct: number) => void,
  onComplete: (url: string, ext: string) => void
): () => void {
  const { mimeType, ext } = pickSupportedVideoMime();
  const stream = canvas.captureStream(30);
  const chunks: BlobPart[] = [];
  const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);

  recorder.ondataavailable = (e) => {
    if (e.data && e.data.size > 0) chunks.push(e.data);
  };
  recorder.onstop = () => {
    const blob = new Blob(chunks, { type: mimeType || "video/webm" });
    onProgress(100);
    onComplete(URL.createObjectURL(blob), ext);
  };

  recorder.start(250);
  const startedAt = Date.now();
  const tick = setInterval(() => {
    const elapsed = Date.now() - startedAt;
    onProgress(Math.min(99, Math.round((elapsed / durationMs) * 100)));
    if (elapsed >= durationMs) {
      clearInterval(tick);
      if (recorder.state !== "inactive") recorder.stop();
    }
  }, 200);

  return () => {
    clearInterval(tick);
    if (recorder.state !== "inactive") recorder.stop();
  };
}
