import * as THREE from "three";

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

export function createWindowTexture(seed: number): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 256;
  const ctx = c.getContext("2d");
  const rng = mulberry32(seed ^ 0x9e3779b9);
  if (ctx) {
    ctx.fillStyle = "#182235";
    ctx.fillRect(0, 0, c.width, c.height);
    for (let y = 8; y < c.height - 8; y += 16) {
      for (let x = 8; x < c.width - 8; x += 14) {
        const lit = rng();
        ctx.fillStyle = lit > 0.62 ? "#fde68a" : lit > 0.42 ? "#93c5fd" : "#0f172a";
        ctx.fillRect(x, y, 8, 9);
      }
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function applyTourMood(
  scene: THREE.Scene,
  hemi: THREE.HemisphereLight,
  sun: THREE.DirectionalLight,
  mood: TourMood
): void {
  if (mood === "sunset") {
    scene.background = new THREE.Color("#1f1635");
    scene.fog = new THREE.FogExp2("#2a1c42", 0.0115);
    hemi.color.set("#fdba74");
    hemi.groundColor.set("#1e1b4b");
    hemi.intensity = 1.15;
    sun.color.set("#fb923c");
    sun.intensity = 1.9;
  } else {
    scene.background = new THREE.Color("#070d1f");
    scene.fog = new THREE.FogExp2("#091126", 0.013);
    hemi.color.set("#60a5fa");
    hemi.groundColor.set("#020617");
    hemi.intensity = 0.85;
    sun.color.set("#38bdf8");
    sun.intensity = 1.3;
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
