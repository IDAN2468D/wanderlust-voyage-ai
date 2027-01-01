"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { Sun } from "lucide-react";
import type { AcousticRing, NearbyAnchorMetric, SolarKeyframe } from "@/lib/schemas/hotelTwinSchemas";

export interface HotelTwinWebGLCanvasProps {
  hotelName: string;
  solarKeyframes: SolarKeyframe[];
  acousticRings: AcousticRing[];
  anchors: NearbyAnchorMetric[];
}

const RING_HEX: Record<string, number> = {
  QUIET: 0x22c55e,
  MODERATE: 0xf59e0b,
  HIGH_NIGHTLIFE: 0xef4444,
};

const PIN_HEX: Record<string, number> = {
  metro: 0x3b82f6,
  chabad_kosher: 0xeab308,
  landmark: 0xa855f7,
  nightlife: 0xef4444,
};

export default function HotelTwinWebGLCanvas({
  hotelName,
  solarKeyframes,
  acousticRings,
  anchors,
}: HotelTwinWebGLCanvasProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const sunLightRef = useRef<THREE.DirectionalLight | null>(null);
  const [sunHour, setSunHour] = useState(12);
  const [webglError, setWebglError] = useState<string | null>(null);

  const activeSun = useMemo(() => {
    if (!solarKeyframes.length) return { hour: sunHour, azimuth_deg: 180, elevation_deg: 48 };
    return solarKeyframes.reduce((best, cur) =>
      Math.abs(cur.hour - sunHour) < Math.abs(best.hour - sunHour) ? cur : best
    );
  }, [solarKeyframes, sunHour]);

  useEffect(() => {
    const sun = sunLightRef.current;
    if (!sun) return;
    const elRad = (Math.max(6, activeSun.elevation_deg) * Math.PI) / 180;
    const azRad = (activeSun.azimuth_deg * Math.PI) / 180;
    const r = 18;
    sun.position.set(Math.sin(azRad) * Math.cos(elRad) * r, Math.sin(elRad) * r, Math.cos(azRad) * Math.cos(elRad) * r);
    sun.intensity = activeSun.elevation_deg > 10 ? 2.4 : 0.8;
  }, [activeSun]);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    let raf = 0;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      setWebglError("WebGL אינו נתמך בדפדפן זה.");
      return;
    }

    const w = Math.max(260, host.clientWidth);
    const h = 220;
    renderer.setSize(w, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    host.innerHTML = "";
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b0f17);

    const camera = new THREE.PerspectiveCamera(42, w / h, 0.5, 200);
    camera.position.set(0, 12, 18);

    const hemi = new THREE.HemisphereLight(0xfff4e0, 0x1e293b, 0.9);
    scene.add(hemi);

    const sun = new THREE.DirectionalLight(0xffe0a8, 2.4);
    sun.castShadow = true;
    sun.position.set(6, 14, 10);
    scene.add(sun);
    sunLightRef.current = sun;

    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(42, 42),
      new THREE.MeshStandardMaterial({ color: 0x182131, roughness: 0.9 })
    );
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    // Hero hotel block
    const hotel = new THREE.Mesh(
      new THREE.BoxGeometry(3.2, 4.6, 2.4),
      new THREE.MeshStandardMaterial({ color: 0xfaf8f5, roughness: 0.35 })
    );
    hotel.position.set(0, 2.3, 0);
    hotel.castShadow = true;
    scene.add(hotel);

    // Surrounding blocks
    const blkMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.78 });
    [[-6, -4, 2.4, 2.8, 2.0], [6, -5, 2.6, 3.4, 2.2], [-7, 4, 2.8, 2.2, 2.6], [6, 4.5, 2.5, 3.1, 2.1]].forEach(
      ([x, z, sx, sy, sz]) => {
        const m = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), blkMat);
        m.position.set(x, sy / 2, z);
        m.castShadow = true;
        m.receiveShadow = true;
        scene.add(m);
      }
    );

    // Acoustic heat rings
    (acousticRings.length ? acousticRings : [{ label: "Quiet", radius_m: 60, risk_level: "QUIET", offset_x_m: 0, offset_y_m: 0 }]).forEach(
      (ring, idx) => {
        const rScaled = Math.max(2.6, Math.min(11.5, ring.radius_m * 0.055));
        const torus = new THREE.Mesh(
          new THREE.TorusGeometry(rScaled, 0.09, 8, 48),
          new THREE.MeshBasicMaterial({ color: RING_HEX[ring.risk_level] ?? 0x22c55e, transparent: true, opacity: 0.85 })
        );
        torus.rotation.x = Math.PI / 2;
        torus.position.set(ring.offset_x_m * 0.04, 0.06 + idx * 0.02, ring.offset_y_m * 0.04);
        scene.add(torus);
      }
    );

    // Anchor pins & walking arcs
    anchors.slice(0, 4).forEach((anc, idx) => {
      const angle = (idx / Math.max(1, anchors.length)) * Math.PI * 2 + 0.5;
      const dist = 5.5 + (idx % 2) * 2.5;
      const px = Math.cos(angle) * dist;
      const pz = Math.sin(angle) * dist;
      const color = PIN_HEX[anc.category] ?? 0xa855f7;
      const pin = new THREE.Mesh(new THREE.SphereGeometry(0.42, 12, 10), new THREE.MeshBasicMaterial({ color }));
      pin.position.set(px, 1.4, pz);
      scene.add(pin);
      const curve = new THREE.QuadraticBezierCurve3(
        new THREE.Vector3(0, 0.4, 0),
        new THREE.Vector3(px * 0.5, 3.2, pz * 0.5),
        new THREE.Vector3(px, 1.2, pz)
      );
      const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 18, 0.07, 6, false), new THREE.MeshBasicMaterial({ color }));
      scene.add(tube);
    });

    let t = 0;
    const animate = () => {
      t += 0.0045;
      camera.position.set(Math.sin(t) * 18.5, 11.2, Math.cos(t) * 18.5);
      camera.lookAt(0, 1.6, 0);
      renderer.render(scene, camera);
      raf = requestAnimationFrame(animate);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      renderer.dispose();
      host.innerHTML = "";
    };
  }, [acousticRings, anchors]);

  if (webglError) {
    return <div className="p-4 rounded-2xl bg-[#0B0F17] text-[#FAF8F5] text-xs">{webglError}</div>;
  }

  return (
    <div className="space-y-2.5 rounded-2xl overflow-hidden border border-[#0B0F17]/15 dark:border-[#FAF8F5]/15 bg-[#0B0F17] p-3">
      <div className="flex items-center justify-between gap-2 text-[11px] text-[#FAF8F5]/85">
        <span className="font-semibold truncate">תצוגת WebGL אינטראקטיבית • {hotelName}</span>
        <span className="inline-flex items-center gap-1 tabular-nums text-amber-300 shrink-0">
          <Sun className="w-3.5 h-3.5" /> {String(sunHour).padStart(2, "0")}:00 ({Math.round(activeSun.elevation_deg)}°)
        </span>
      </div>
      <div ref={hostRef} className="w-full h-[220px] rounded-xl overflow-hidden" />
      <label className="flex items-center gap-3 text-[11px] text-[#FAF8F5]/75">
        <span className="shrink-0">זווית שמש</span>
        <input
          type="range"
          min={8}
          max={19}
          step={1}
          value={sunHour}
          onChange={(e) => setSunHour(Number(e.target.value))}
          className="w-full accent-amber-400"
        />
        <span className="tabular-nums shrink-0">08:00–19:00</span>
      </label>
    </div>
  );
}
