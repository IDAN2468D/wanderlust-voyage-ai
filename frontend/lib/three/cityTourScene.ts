import * as THREE from "three";
import {
  applyTourMood,
  createWindowTexture,
  hashSeed,
  mulberry32,
  type TourMood,
} from "./cityTourHelpers";

export type { TourMood };

export interface CityTourSceneOptions {
  stops: string[];
  mood: TourMood;
  onProgress?: (progressPct: number, activeStopIndex: number) => void;
}

export interface CityTourController {
  setPlaying: (playing: boolean) => void;
  setMood: (mood: TourMood) => void;
  jumpToStop: (index: number) => void;
  resetTour: () => void;
  resize: (width: number, height: number) => void;
  dispose: () => void;
}

export function createCityTourScene(
  canvas: HTMLCanvasElement,
  options: CityTourSceneOptions
): CityTourController {
  const safeStops = options.stops.length ? options.stops : ["City Center"];
  const seed = hashSeed(safeStops.join("|"));
  const rng = mulberry32(seed);

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(
    50,
    Math.max(1, canvas.clientWidth) / Math.max(1, canvas.clientHeight),
    0.5,
    400
  );

  const hemi = new THREE.HemisphereLight("#fdba74", "#1e1b4b", 1.15);
  const sun = new THREE.DirectionalLight("#fb923c", 1.9);
  sun.position.set(42, 60, 28);
  scene.add(hemi, sun);
  applyTourMood(scene, hemi, sun, options.mood);

  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(260, 260),
    new THREE.MeshStandardMaterial({ color: "#0b1224", roughness: 0.9, metalness: 0.15 })
  );
  ground.rotation.x = -Math.PI / 2;
  scene.add(ground);
  const grid = new THREE.GridHelper(220, 44, "#38bdf8", "#1e293b");
  grid.position.y = 0.05;
  scene.add(grid);

  const stopCoords: THREE.Vector3[] = safeStops.map((_, i) => {
    const angle = (i / Math.max(1, safeStops.length)) * Math.PI * 2;
    const radius = safeStops.length === 1 ? 0 : 24 + (i % 2) * 8;
    return new THREE.Vector3(Math.cos(angle) * radius, 0, Math.sin(angle) * radius);
  });

  const winTex = createWindowTexture(seed);
  const bldgMat = new THREE.MeshStandardMaterial({
    map: winTex,
    emissive: new THREE.Color("#f59e0b"),
    emissiveMap: winTex,
    emissiveIntensity: 0.42,
    roughness: 0.55,
    metalness: 0.35,
  });
  const instanced = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), bldgMat, 240);
  const dummy = new THREE.Object3D();

  for (let i = 0; i < 240; i++) {
    const anchor = stopCoords[i % stopCoords.length];
    const dist = 4 + rng() * 28;
    const theta = rng() * Math.PI * 2;
    const h = 3.5 + Math.pow(rng(), 1.6) * 20;
    dummy.position.set(anchor.x + Math.cos(theta) * dist, h / 2, anchor.z + Math.sin(theta) * dist);
    dummy.scale.set(1.6 + rng() * 3.0, h, 1.6 + rng() * 3.0);
    dummy.updateMatrix();
    instanced.setMatrixAt(i, dummy.matrix);
  }
  instanced.instanceMatrix.needsUpdate = true;
  scene.add(instanced);

  const rings: THREE.Mesh[] = [];
  const beaconMat = new THREE.MeshBasicMaterial({ color: "#fbbf24", transparent: true, opacity: 0.72 });
  const ringGeo = new THREE.TorusGeometry(2.4, 0.14, 12, 32);
  const beamGeo = new THREE.CylinderGeometry(0.18, 0.55, 22, 12);

  stopCoords.forEach((pt) => {
    const beam = new THREE.Mesh(beamGeo, beaconMat);
    beam.position.set(pt.x, 11, pt.z);
    const ring = new THREE.Mesh(ringGeo, beaconMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.set(pt.x, 2.2, pt.z);
    rings.push(ring);
    scene.add(beam, ring);
  });

  if (stopCoords.length > 1) {
    const arcMat = new THREE.MeshBasicMaterial({ color: "#38bdf8", transparent: true, opacity: 0.85 });
    for (let i = 0; i < stopCoords.length; i++) {
      const a = stopCoords[i];
      const b = stopCoords[(i + 1) % stopCoords.length];
      const mid = a.clone().lerp(b, 0.5).add(new THREE.Vector3(0, 14, 0));
      const curve = new THREE.QuadraticBezierCurve3(
        a.clone().add(new THREE.Vector3(0, 3, 0)),
        mid,
        b.clone().add(new THREE.Vector3(0, 3, 0))
      );
      scene.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 28, 0.18, 8, false), arcMat));
    }
  }

  const camPoints = stopCoords.map((pt, i) => {
    const ang = (i / Math.max(1, stopCoords.length)) * Math.PI * 2 + 0.45;
    return new THREE.Vector3(pt.x + Math.cos(ang) * 20, 16 + (i % 2) * 5, pt.z + Math.sin(ang) * 20);
  });
  if (camPoints.length < 3) {
    camPoints.push(new THREE.Vector3(24, 18, 24), new THREE.Vector3(-24, 16, 20), new THREE.Vector3(0, 22, -26));
  }
  const camCurve = new THREE.CatmullRomCurve3(camPoints, true, "catmullrom", 0.5);
  const lookCurve = new THREE.CatmullRomCurve3(
    stopCoords.length >= 3
      ? stopCoords.map((p) => p.clone().add(new THREE.Vector3(0, 5, 0)))
      : [new THREE.Vector3(0, 6, 0), new THREE.Vector3(6, 5, 4), new THREE.Vector3(-6, 5, -4)],
    true
  );

  let playing = true;
  let progress = 0;
  let rafId = 0;
  let lastTime = performance.now();
  let lastReport = 0;

  const resize = (w: number, h: number) => {
    const width = Math.max(320, Math.floor(w));
    const height = Math.max(180, Math.floor(h));
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  };
  resize(canvas.clientWidth || 800, canvas.clientHeight || 450);

  const renderLoop = (now: number) => {
    rafId = requestAnimationFrame(renderLoop);
    const dt = Math.min(0.1, (now - lastTime) / 1000);
    lastTime = now;
    if (playing) progress = (progress + dt / 12) % 1;

    rings.forEach((r, idx) => {
      r.position.y = 2.2 + Math.sin(now * 0.003 + idx) * 0.7;
      r.rotation.z += dt * 0.8;
    });
    camera.position.copy(camCurve.getPointAt(progress));
    camera.lookAt(lookCurve.getPointAt(progress));
    renderer.render(scene, camera);

    if (now - lastReport > 140) {
      lastReport = now;
      const stopIdx = Math.min(safeStops.length - 1, Math.floor(progress * safeStops.length));
      options.onProgress?.(Math.round(progress * 100), stopIdx);
    }
  };
  rafId = requestAnimationFrame(renderLoop);

  return {
    setPlaying: (val) => { playing = val; },
    setMood: (m) => applyTourMood(scene, hemi, sun, m),
    jumpToStop: (idx) => {
      progress = (Math.max(0, Math.min(safeStops.length - 1, idx)) / Math.max(1, safeStops.length)) % 1;
    },
    resetTour: () => { progress = 0; },
    resize,
    dispose: () => {
      cancelAnimationFrame(rafId);
      scene.traverse((obj) => {
        if (obj instanceof THREE.Mesh || obj instanceof THREE.InstancedMesh) {
          obj.geometry?.dispose();
          if (Array.isArray(obj.material)) obj.material.forEach((m) => m.dispose());
          else obj.material?.dispose();
        }
      });
      winTex.dispose();
      renderer.dispose();
    },
  };
}
