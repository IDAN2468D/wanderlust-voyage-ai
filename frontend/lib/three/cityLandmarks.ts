import * as THREE from "three";
import type { LandmarkKind } from "./cityThemes";

export interface BuiltLandmark {
  group: THREE.Group;
  animate?: (dt: number, now: number) => void;
}

function mat(color: string, emissive = "#000000", emissiveIntensity = 0): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ color, emissive, emissiveIntensity, roughness: 0.45, metalness: 0.35 });
}

export function buildCityLandmark(kind: LandmarkKind): BuiltLandmark {
  const g = new THREE.Group();

  if (kind === "paris") {
    const iron = mat("#8b6f4e", "#b45309", 0.25);
    const gold = mat("#fbbf24", "#f59e0b", 0.9);
    const legs = [[-3.4, -3.4], [3.4, -3.4], [3.4, 3.4], [-3.4, 3.4]];
    legs.forEach(([x, z]) => {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 1.15, 11, 6), iron);
      leg.position.set(x * 0.58, 5.2, z * 0.58);
      leg.rotation.z = x > 0 ? 0.22 : -0.22;
      leg.rotation.x = z > 0 ? -0.22 : 0.22;
      g.add(leg);
    });
    const d1 = new THREE.Mesh(new THREE.BoxGeometry(5.6, 0.9, 5.6), iron); d1.position.y = 10.2;
    const mid = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 2.2, 11, 4), iron); mid.position.y = 16; mid.rotation.y = Math.PI / 4;
    const d2 = new THREE.Mesh(new THREE.BoxGeometry(3.0, 0.8, 3.0), iron); d2.position.y = 21.5;
    const spire = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.9, 13, 4), iron); spire.position.y = 28; spire.rotation.y = Math.PI / 4;
    const beacon = new THREE.Mesh(new THREE.SphereGeometry(0.65, 14, 14), gold); beacon.position.y = 35;
    g.add(d1, mid, d2, spire, beacon);
    return { group: g };
  }

  if (kind === "rome") {
    const stone = mat("#d6b98c", "#78350f", 0.15);
    const glow = mat("#fbbf24", "#f59e0b", 0.7);
    const wall = new THREE.Mesh(new THREE.CylinderGeometry(9.5, 9.8, 7.5, 32, 1, true), stone);
    wall.material.side = THREE.DoubleSide;
    wall.position.y = 3.75;
    wall.scale.set(1.22, 1, 0.95);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(9.5, 0.55, 10, 36), stone);
    rim.rotation.x = Math.PI / 2; rim.position.y = 7.5; rim.scale.set(1.22, 0.95, 1);
    const arena = new THREE.Mesh(new THREE.CylinderGeometry(6.8, 6.8, 0.4, 28), mat("#c29b61"));
    arena.position.y = 0.2; arena.scale.set(1.22, 1, 0.95);
    const innerGlow = new THREE.Mesh(new THREE.TorusGeometry(7.6, 0.22, 8, 32), glow);
    innerGlow.rotation.x = Math.PI / 2; innerGlow.position.y = 4.2; innerGlow.scale.set(1.22, 0.95, 1);
    g.add(wall, rim, arena, innerGlow);
    return { group: g };
  }

  if (kind === "tokyo") {
    const red = mat("#ef4444", "#dc2626", 0.45);
    const white = mat("#f8fafc", "#e2e8f0", 0.3);
    const base = new THREE.Mesh(new THREE.CylinderGeometry(1.8, 4.6, 12, 4), red); base.position.y = 6; base.rotation.y = Math.PI / 4;
    const deck = new THREE.Mesh(new THREE.BoxGeometry(4.2, 1.3, 4.2), white); deck.position.y = 12.5;
    const upper = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 1.7, 15, 4), red); upper.position.y = 20.5; upper.rotation.y = Math.PI / 4;
    const tip = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.35, 6, 8), white); tip.position.y = 30.5;
    const tL = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.4, 6, 10), red); tL.position.set(-2.4, 3, 9);
    const tR = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.4, 6, 10), red); tR.position.set(2.4, 3, 9);
    const tTop = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.75, 0.9), red); tTop.position.set(0, 6.1, 9);
    g.add(base, deck, upper, tip, tL, tR, tTop);
    return { group: g };
  }

  if (kind === "dubai") {
    const glass = mat("#93c5fd", "#38bdf8", 0.35);
    const tiers: Array<[number, number, number]> = [[4.2, 10, 5], [3.2, 18, 9], [2.3, 25, 12.5], [1.5, 31, 15.5], [0.85, 36, 18]];
    tiers.forEach(([r, h, y], i) => {
      const m = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.78, r, h, 6), glass);
      m.position.set(Math.cos(i * 1.1) * 0.5, y, Math.sin(i * 1.1) * 0.5);
      g.add(m);
    });
    const spire = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.35, 9, 8), mat("#fef08a", "#eab308", 0.8));
    spire.position.y = 40;
    g.add(spire);
    return { group: g };
  }

  if (kind === "london") {
    const stone = mat("#cbd5e1", "#94a3b8", 0.2);
    const clock = mat("#fef08a", "#facc15", 0.9);
    const tower = new THREE.Mesh(new THREE.BoxGeometry(3.2, 22, 3.2), stone); tower.position.set(-7, 11, 0);
    const face = new THREE.Mesh(new THREE.BoxGeometry(3.45, 3.2, 3.45), clock); face.position.set(-7, 18.5, 0);
    const roof = new THREE.Mesh(new THREE.ConeGeometry(2.4, 6, 4), mat("#334155")); roof.position.set(-7, 25, 0); roof.rotation.y = Math.PI / 4;
    const wheel = new THREE.Mesh(new THREE.TorusGeometry(8.5, 0.38, 12, 36), mat("#f8fafc", "#38bdf8", 0.55));
    wheel.position.set(7.5, 10.5, 0);
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.6, 1.4, 16), stone);
    hub.rotation.x = Math.PI / 2; hub.position.set(7.5, 10.5, 0);
    const stand = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 1.6, 10.5, 6), stone); stand.position.set(7.5, 5.2, -1.5);
    g.add(tower, face, roof, wheel, hub, stand);
    return { group: g, animate: (dt) => { wheel.rotation.z += dt * 0.35; } };
  }

  if (kind === "santorini") {
    const white = mat("#f8fafc", "#e2e8f0", 0.15);
    const blue = mat("#2563eb", "#1d4ed8", 0.45);
    [[-5, 0, 0, 3.2], [0, 1.5, -2, 3.8], [5.2, 0.6, 1, 2.8]].forEach(([x, y, z, r]) => {
      const body = new THREE.Mesh(new THREE.BoxGeometry(r * 1.9, r * 1.7, r * 1.9), white);
      body.position.set(x, y + r * 0.85, z);
      const dome = new THREE.Mesh(new THREE.SphereGeometry(r * 0.9, 20, 14, 0, Math.PI * 2, 0, Math.PI / 2), blue);
      dome.position.set(x, y + r * 1.7, z);
      g.add(body, dome);
    });
    return { group: g };
  }

  if (kind === "barcelona") {
    const sand = mat("#d6a97a", "#b45309", 0.2);
    const gold = mat("#fbbf24", "#f59e0b", 0.8);
    const nave = new THREE.Mesh(new THREE.BoxGeometry(10, 9, 7), sand); nave.position.y = 4.5; g.add(nave);
    [[-3.6, -2], [-1.2, -2], [1.2, -2], [3.6, -2], [0, 1.8]].forEach(([x, z], i) => {
      const h = i === 4 ? 26 : 19 + (i % 2) * 2.5;
      const spire = new THREE.Mesh(new THREE.ConeGeometry(1.15, h, 8), sand); spire.position.set(x, h / 2, z);
      const top = new THREE.Mesh(new THREE.SphereGeometry(0.48, 10, 10), gold); top.position.set(x, h + 0.4, z);
      g.add(spire, top);
    });
    return { group: g };
  }

  if (kind === "telaviv") {
    const glass = mat("#60a5fa", "#0284c7", 0.35);
    const circle = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 2.6, 26, 24), glass); circle.position.set(-5.5, 13, 0);
    const tri = new THREE.Mesh(new THREE.CylinderGeometry(2.7, 2.7, 22, 3), glass); tri.position.set(0.5, 11, -3);
    const sq = new THREE.Mesh(new THREE.BoxGeometry(4.4, 19, 4.4), glass); sq.position.set(6, 9.5, 1.5);
    g.add(circle, tri, sq);
    return { group: g };
  }

  if (kind === "athens") {
    const marble = mat("#f5efe0", "#fef3c7", 0.15);
    const base = new THREE.Mesh(new THREE.BoxGeometry(14, 1.6, 8), marble); base.position.y = 0.8; g.add(base);
    for (let x = -5.5; x <= 5.5; x += 2.2) {
      [-3.1, 3.1].forEach((z) => {
        const col = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.45, 7, 12), marble);
        col.position.set(x, 5.1, z);
        g.add(col);
      });
    }
    const roof = new THREE.Mesh(new THREE.ConeGeometry(8.6, 2.8, 4), marble);
    roof.position.y = 9.9; roof.rotation.y = Math.PI / 4; roof.scale.set(1.25, 1, 0.72);
    g.add(roof);
    return { group: g };
  }

  // New York or Generic Empire-style landmark
  const steel = mat("#94a3b8", "#38bdf8", 0.28);
  const b1 = new THREE.Mesh(new THREE.BoxGeometry(6.5, 14, 5.5), steel); b1.position.y = 7;
  const b2 = new THREE.Mesh(new THREE.BoxGeometry(4.2, 12, 3.8), steel); b2.position.y = 20;
  const b3 = new THREE.Mesh(new THREE.BoxGeometry(2.1, 6, 2.1), steel); b3.position.y = 28;
  const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.25, 8, 8), mat("#fde047", "#f59e0b", 0.9)); ant.position.y = 35;
  g.add(b1, b2, b3, ant);
  return { group: g };
}

export function createStopLabelSprite(index: number, label: string): THREE.Sprite {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 112;
  const ctx = c.getContext("2d");
  if (ctx) {
    ctx.fillStyle = "rgba(8, 15, 32, 0.86)";
    ctx.beginPath();
    ctx.roundRect(10, 14, 492, 84, 24);
    ctx.fill();
    ctx.strokeStyle = "rgba(251, 191, 36, 0.9)";
    ctx.lineWidth = 4;
    ctx.stroke();
    ctx.fillStyle = "#fef3c7";
    ctx.font = "bold 34px system-ui, -apple-system, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const text = `${index + 1}. ${label.slice(0, 26)}`;
    ctx.fillText(text, 256, 58);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
  sprite.scale.set(13, 2.85, 1);
  return sprite;
}
