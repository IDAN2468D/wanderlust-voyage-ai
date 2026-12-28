import * as THREE from "three";
import {
  applyTourMood,
  createSkyTexture,
  createTourJetMesh,
  createWindowTexture,
  hashSeed,
  mulberry32,
  type TourMood,
} from "./cityTourHelpers";
import { buildCityLandmark, createStopLabelSprite } from "./cityLandmarks";
import { createCityGroundTexture, type CityTheme } from "./cityThemes";

export type { TourMood };

export interface CityTourSceneOptions {
  theme: CityTheme;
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
  const { theme } = options;
  const safeStops = options.stops.length ? options.stops : [theme.labelHe];
  const seed = hashSeed(`${theme.id}|${safeStops.join("|")}`);
  const rng = mulberry32(seed);

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(48, Math.max(1, canvas.clientWidth) / Math.max(1, canvas.clientHeight), 0.5, 480);

  // Sky dome + lighting
  const skyMat = new THREE.MeshBasicMaterial({ map: createSkyTexture(options.mood), side: THREE.BackSide, fog: false });
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(220, 24, 16), skyMat));

  const hemi = new THREE.HemisphereLight("#fdba74", "#1e1b4b", 1.25);
  const sun = new THREE.DirectionalLight("#fb923c", 2.0);
  sun.position.set(48, 72, 34);
  scene.add(hemi, sun);
  applyTourMood(scene, skyMat, hemi, sun, options.mood);

  // City ground with streets, parks, river/coast
  const groundTex = createCityGroundTexture(theme);
  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(240, 240),
    new THREE.MeshStandardMaterial({ map: groundTex, roughness: 0.85, metalness: 0.12 })
  );
  ground.rotation.x = -Math.PI / 2;
  scene.add(ground);

  // Iconic city centerpiece landmark
  const hero = buildCityLandmark(theme.id);
  scene.add(hero.group);

  // Stop coordinates around the iconic landmark
  const stopCoords: THREE.Vector3[] = safeStops.map((_, i) => {
    const angle = (i / Math.max(1, safeStops.length)) * Math.PI * 2;
    const radius = safeStops.length === 1 ? 26 : 30 + (i % 2) * 8;
    return new THREE.Vector3(Math.cos(angle) * radius, 0, Math.sin(angle) * radius);
  });

  // City-themed procedural buildings avoiding the central landmark & coastline
  const winTex = createWindowTexture(seed, theme);
  const bldgMat = new THREE.MeshStandardMaterial({
    map: winTex,
    emissive: new THREE.Color(theme.windowGlow),
    emissiveMap: winTex,
    emissiveIntensity: 0.25,
    roughness: 0.55,
    metalness: 0.25,
  });
  const count = theme.density;
  const instanced = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), bldgMat, count);
  const dummy = new THREE.Object3D();

  for (let i = 0; i < count; i++) {
    const theta = rng() * Math.PI * 2;
    const radius = 15 + rng() * 58;
    const x = Math.cos(theta) * radius;
    const z = Math.sin(theta) * radius;
    const h = 2.6 + Math.pow(rng(), 1.55) * theme.maxHeight;
    const footprint = theme.id === "santorini" ? 2.4 + rng() * 2.2 : 1.8 + rng() * 3.2;
    dummy.position.set(x, h / 2, theme.water === "coast" ? Math.min(z, 46) : z);
    dummy.scale.set(footprint, h, footprint);
    dummy.updateMatrix();
    instanced.setMatrixAt(i, dummy.matrix);
  }
  instanced.instanceMatrix.needsUpdate = true;
  scene.add(instanced);

  // Stop beacons, floating 3D Hebrew/English labels & flight route arcs
  const rings: THREE.Mesh[] = [];
  const beaconMat = new THREE.MeshBasicMaterial({ color: theme.accentColor, transparent: true, opacity: 0.8 });
  const ringGeo = new THREE.TorusGeometry(2.2, 0.14, 12, 32);
  const beamGeo = new THREE.CylinderGeometry(0.16, 0.5, 16, 12);

  stopCoords.forEach((pt, idx) => {
    const beam = new THREE.Mesh(beamGeo, beaconMat);
    beam.position.set(pt.x, 8, pt.z);
    const ring = new THREE.Mesh(ringGeo, beaconMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.set(pt.x, 2.0, pt.z);
    rings.push(ring);
    const label = createStopLabelSprite(idx, safeStops[idx]);
    label.position.set(pt.x, 14.5, pt.z);
    scene.add(beam, ring, label);
  });

  const routePoints = stopCoords.length >= 2
    ? stopCoords.map((p) => p.clone().add(new THREE.Vector3(0, 11, 0)))
    : [new THREE.Vector3(28, 12, 0), new THREE.Vector3(0, 14, 28), new THREE.Vector3(-28, 12, 0), new THREE.Vector3(0, 14, -28)];
  const jetCurve = new THREE.CatmullRomCurve3(routePoints, true, "catmullrom", 0.5);
  scene.add(new THREE.Mesh(
    new THREE.TubeGeometry(jetCurve, 80, 0.18, 8, true),
    new THREE.MeshBasicMaterial({ color: theme.accentColor, transparent: true, opacity: 0.72 })
  ));
  const tourJet = createTourJetMesh();
  scene.add(tourJet);

  // Scenic flythrough camera sweeping past the iconic landmark and every stop
  const camPoints = routePoints.map((pt, i) => {
    const ang = (i / routePoints.length) * Math.PI * 2 + 0.35;
    return new THREE.Vector3(pt.x + Math.cos(ang) * 20, 18 + (i % 2) * 6, pt.z + Math.sin(ang) * 20);
  });
  if (camPoints.length < 3) {
    camPoints.push(new THREE.Vector3(34, 22, 26), new THREE.Vector3(-32, 18, 28), new THREE.Vector3(0, 24, -36));
  }
  const camCurve = new THREE.CatmullRomCurve3(camPoints, true, "catmullrom", 0.5);
  const lookCurve = new THREE.CatmullRomCurve3(
    [new THREE.Vector3(0, 10, 0), ...stopCoords.map((p) => p.clone().add(new THREE.Vector3(0, 6, 0)))],
    true
  );

  // Interactive pointer drag orbit offset
  let dragYaw = 0;
  let dragging = false;
  let lastX = 0;
  const onDown = (e: PointerEvent) => { dragging = true; lastX = e.clientX; };
  const onMove = (e: PointerEvent) => { if (dragging) { dragYaw += (e.clientX - lastX) * 0.008; lastX = e.clientX; } };
  const onUp = () => { dragging = false; };
  canvas.addEventListener("pointerdown", onDown);
  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);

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
    if (playing) progress = (progress + dt / 15) % 1;

    hero.animate?.(dt, now);
    rings.forEach((r, idx) => { r.position.y = 2.0 + Math.sin(now * 0.003 + idx) * 0.6; r.rotation.z += dt * 0.8; });

    const jetPos = jetCurve.getPointAt(progress);
    const jetAhead = jetCurve.getPointAt((progress + 0.015) % 1);
    tourJet.position.copy(jetPos);
    tourJet.lookAt(jetAhead);

    const baseCam = camCurve.getPointAt(progress);
    const cosY = Math.cos(dragYaw);
    const sinY = Math.sin(dragYaw);
    camera.position.set(baseCam.x * cosY - baseCam.z * sinY, baseCam.y, baseCam.x * sinY + baseCam.z * cosY);
    camera.lookAt(lookCurve.getPointAt(progress));
    renderer.render(scene, camera);

    if (now - lastReport > 140) {
      lastReport = now;
      options.onProgress?.(Math.round(progress * 100), Math.min(safeStops.length - 1, Math.floor(progress * safeStops.length)));
    }
  };
  rafId = requestAnimationFrame(renderLoop);

  return {
    setPlaying: (val) => { playing = val; },
    setMood: (m) => applyTourMood(scene, skyMat, hemi, sun, m),
    jumpToStop: (idx) => { progress = (Math.max(0, Math.min(safeStops.length - 1, idx)) / Math.max(1, safeStops.length)) % 1; },
    resetTour: () => { progress = 0; dragYaw = 0; },
    resize,
    dispose: () => {
      cancelAnimationFrame(rafId);
      canvas.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      scene.traverse((obj) => {
        if (obj instanceof THREE.Mesh || obj instanceof THREE.InstancedMesh) {
          obj.geometry?.dispose();
          if (Array.isArray(obj.material)) obj.material.forEach((m) => m.dispose());
          else obj.material?.dispose();
        }
      });
      skyMat.map?.dispose();
      groundTex.dispose();
      winTex.dispose();
      renderer.dispose();
    },
  };
}
