import * as THREE from "three";

export type LandmarkKind =
  | "paris"
  | "rome"
  | "tokyo"
  | "dubai"
  | "newyork"
  | "london"
  | "santorini"
  | "athens"
  | "barcelona"
  | "telaviv"
  | "generic";

export interface CityTheme {
  id: LandmarkKind;
  labelHe: string;
  landmarkHe: string;
  water: "river" | "coast" | "none";
  waterColor: string;
  wallColor: string;
  roofColor: string;
  windowGlow: string;
  accentColor: string;
  groundColor: string;
  parkColor: string;
  maxHeight: number;
  density: number;
}

const CITY_CATALOG: Array<{ pattern: RegExp; theme: CityTheme }> = [
  {
    pattern: /paris|פריז|פאריז|eiffel|אייפל/i,
    theme: { id: "paris", labelHe: "פריז", landmarkHe: "מגדל אייפל ונהר הסן", water: "river", waterColor: "#1d4ed8", wallColor: "#e7dec8", roofColor: "#475569", windowGlow: "#fde68a", accentColor: "#f59e0b", groundColor: "#1e293b", parkColor: "#15803d", maxHeight: 11, density: 230 },
  },
  {
    pattern: /rome|roma|רומא|רומה|colosseum|קולוסיאום/i,
    theme: { id: "rome", labelHe: "רומא", landmarkHe: "הקולוסיאום ורומא העתיקה", water: "river", waterColor: "#0e7490", wallColor: "#d9a066", roofColor: "#9a3412", windowGlow: "#fed7aa", accentColor: "#fb923c", groundColor: "#292524", parkColor: "#3f6212", maxHeight: 9, density: 220 },
  },
  {
    pattern: /tokyo|טוקיו|japan|יפן|shibuya|שיבויה|kyoto|קיוטו/i,
    theme: { id: "tokyo", labelHe: "טוקיו", landmarkHe: "מגדל טוקיו ושער טורי", water: "coast", waterColor: "#0f3d5e", wallColor: "#1e293b", roofColor: "#334155", windowGlow: "#38bdf8", accentColor: "#f43f5e", groundColor: "#0f172a", parkColor: "#166534", maxHeight: 24, density: 260 },
  },
  {
    pattern: /dubai|דובאי|אבו דאבי|uae|אמירויות|burj|בורג/i,
    theme: { id: "dubai", labelHe: "דובאי", landmarkHe: "בורג' ח'ליפה וקו החוף", water: "coast", waterColor: "#0284c7", wallColor: "#cbd5e1", roofColor: "#38bdf8", windowGlow: "#fef08a", accentColor: "#eab308", groundColor: "#2e261d", parkColor: "#15803d", maxHeight: 28, density: 230 },
  },
  {
    pattern: /new york|nyc|ניו יורק|manhattan|מנהטן/i,
    theme: { id: "newyork", labelHe: "ניו יורק", landmarkHe: "אמפייר סטייט וסנטרל פארק", water: "coast", waterColor: "#1e3a5f", wallColor: "#334155", roofColor: "#64748b", windowGlow: "#fde047", accentColor: "#38bdf8", groundColor: "#111827", parkColor: "#16a34a", maxHeight: 28, density: 260 },
  },
  {
    pattern: /london|לונדון|thames|תמזה|big ben|ביג בן/i,
    theme: { id: "london", labelHe: "לונדון", landmarkHe: "ביג בן, לונדון איי והתמזה", water: "river", waterColor: "#1e40af", wallColor: "#94a3b8", roofColor: "#334155", windowGlow: "#fde68a", accentColor: "#ef4444", groundColor: "#1e293b", parkColor: "#15803d", maxHeight: 16, density: 240 },
  },
  {
    pattern: /santorini|סנטוריני|mykonos|מיקונוס|oia|אויה/i,
    theme: { id: "santorini", labelHe: "סנטוריני", landmarkHe: "כיפות כחולות וצוק הקלדרה", water: "coast", waterColor: "#0284c7", wallColor: "#f8fafc", roofColor: "#2563eb", windowGlow: "#fef9c3", accentColor: "#38bdf8", groundColor: "#334155", parkColor: "#15803d", maxHeight: 7, density: 190 },
  },
  {
    pattern: /athens|אתונה|greece|יוון|acropolis|אקרופוליס/i,
    theme: { id: "athens", labelHe: "אתונה", landmarkHe: "האקרופוליס והפרתנון", lat: 37.9715, water: "coast", waterColor: "#0369a1", wallColor: "#f1e9d2", roofColor: "#c2410c", windowGlow: "#fef08a", accentColor: "#f59e0b", groundColor: "#292524", parkColor: "#3f6212", maxHeight: 9, density: 210 } as CityTheme,
  },
  {
    pattern: /barcelona|ברצלונה|spain|ספרד|gaudi|גאודי/i,
    theme: { id: "barcelona", labelHe: "ברצלונה", landmarkHe: "סגרדה פמיליה וחוף הים", water: "coast", waterColor: "#0284c7", wallColor: "#e6ccb2", roofColor: "#b45309", windowGlow: "#fde68a", accentColor: "#f97316", groundColor: "#27272a", parkColor: "#16a34a", maxHeight: 12, density: 230 },
  },
  {
    pattern: /tel aviv|תל אביב|eilat|אילת|israel|ישראל|jaffa|יפו/i,
    theme: { id: "telaviv", labelHe: "תל אביב", landmarkHe: "מגדלי עזריאלי וקו החוף", water: "coast", waterColor: "#0284c7", wallColor: "#e2e8f0", roofColor: "#0ea5e9", windowGlow: "#fef08a", accentColor: "#38bdf8", groundColor: "#1e293b", parkColor: "#16a34a", maxHeight: 20, density: 230 },
  },
];

const GENERIC_THEME: CityTheme = {
  id: "generic",
  labelHe: "סיור עיר",
  landmarkHe: "קו רקיע ומרכז העיר",
  water: "river",
  waterColor: "#1d4ed8",
  wallColor: "#cbd5e1",
  roofColor: "#475569",
  windowGlow: "#fde68a",
  accentColor: "#f59e0b",
  groundColor: "#1e293b",
  parkColor: "#15803d",
  maxHeight: 16,
  density: 220,
};

export function resolveCityTheme(tripTitle: string, destination?: string, stops: string[] = []): CityTheme {
  const haystack = [destination || "", tripTitle || "", ...stops].join(" ");
  const matched = CITY_CATALOG.find((entry) => entry.pattern.test(haystack));
  if (matched) return matched.theme;
  const fallbackName = (destination || tripTitle || "יעד החופשה").trim().slice(0, 28);
  return { ...GENERIC_THEME, labelHe: fallbackName };
}

/**
 * Generates a crisp, CORS-safe 1024x1024 city street map texture with avenues,
 * parks, central plaza, and either a winding river or golden beachfront coast.
 */
export function createCityGroundTexture(theme: CityTheme): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 1024;
  c.height = 1024;
  const ctx = c.getContext("2d");
  if (ctx) {
    ctx.fillStyle = theme.groundColor;
    ctx.fillRect(0, 0, 1024, 1024);

    // City avenue grid
    ctx.strokeStyle = "rgba(255,255,255,0.12)";
    ctx.lineWidth = 4;
    for (let i = 64; i < 1024; i += 64) {
      ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, 1024); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(1024, i); ctx.stroke();
    }

    // Radial boulevards from central landmark plaza
    ctx.strokeStyle = "rgba(251,191,36,0.22)";
    ctx.lineWidth = 8;
    for (let a = 0; a < 8; a++) {
      const ang = (a * Math.PI) / 4;
      ctx.beginPath();
      ctx.moveTo(512, 512);
      ctx.lineTo(512 + Math.cos(ang) * 512, 512 + Math.sin(ang) * 512);
      ctx.stroke();
    }

    // Green parks
    ctx.fillStyle = theme.parkColor;
    ctx.globalAlpha = 0.55;
    ctx.fillRect(190, 190, 140, 110);
    ctx.fillRect(680, 660, 150, 120);
    ctx.beginPath(); ctx.arc(512, 512, 95, 0, Math.PI * 2); ctx.fill();
    ctx.globalAlpha = 1;

    // Central marble landmark plaza
    ctx.fillStyle = "rgba(241,245,249,0.2)";
    ctx.beginPath(); ctx.arc(512, 512, 68, 0, Math.PI * 2); ctx.fill();

    // River or coastline water feature
    if (theme.water === "river") {
      ctx.strokeStyle = theme.waterColor;
      ctx.lineWidth = 96;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(0, 290);
      ctx.bezierCurveTo(320, 210, 680, 420, 1024, 310);
      ctx.stroke();
    } else if (theme.water === "coast") {
      ctx.fillStyle = "#d6b98c";
      ctx.fillRect(0, 770, 1024, 34);
      ctx.fillStyle = theme.waterColor;
      ctx.fillRect(0, 804, 1024, 220);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}
