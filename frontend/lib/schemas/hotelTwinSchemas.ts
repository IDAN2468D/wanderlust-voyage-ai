import { z } from "zod";

export const NoiseRiskLevelSchema = z.enum(["QUIET", "MODERATE", "HIGH_NIGHTLIFE"]);
export const RenderModeSchema = z.enum(["auto_gpu", "webgl_only"]);
export const RenderEngineSchema = z.enum(["blender_gpu", "cpu_fallback", "webgl"]);
export const RenderStatusSchema = z.enum(["queued", "rendering", "completed", "webgl_fallback"]);
export const AnchorCategorySchema = z.enum(["metro", "chabad_kosher", "landmark", "nightlife"]);

export const DDMMYYYY_REGEX = /^\d{2}\/\d{2}\/\d{4}$/;

export const HotelTwinRequestSchema = z.object({
  hotel_name: z.string().trim().min(2).max(120),
  city: z.string().trim().min(2).max(80),
  lat: z.number().min(-90).max(90).optional(),
  lon: z.number().min(-180).max(180).optional(),
  check_in_date: z.string().regex(DDMMYYYY_REGEX, "Date must be DD/MM/YYYY"),
  render_mode: RenderModeSchema.default("auto_gpu"),
});

export const NearbyAnchorMetricSchema = z.object({
  category: AnchorCategorySchema,
  name: z.string().min(1).max(100),
  distance_m: z.number().int().min(0).max(20000),
  walk_minutes: z.number().int().min(0).max(240),
  elevation_gain_m: z.number().int().min(-500).max(500),
});

export const AcousticRingSchema = z.object({
  label: z.string().min(1).max(60),
  radius_m: z.number().min(10).max(350),
  risk_level: NoiseRiskLevelSchema,
  offset_x_m: z.number().min(-300).max(300).default(0),
  offset_y_m: z.number().min(-300).max(300).default(0),
});

export const SolarKeyframeSchema = z.object({
  hour: z.number().int().min(5).max(22),
  azimuth_deg: z.number().min(0).max(360),
  elevation_deg: z.number().min(-90).max(90),
});

export const HotelTwinAnalysisSchema = z.object({
  hotel_name: z.string(),
  city: z.string(),
  lat: z.number(),
  lon: z.number(),
  quietness_score: z.number().int().min(0).max(100),
  noise_risk_level: NoiseRiskLevelSchema,
  walkability_score: z.number().int().min(0).max(100),
  max_slope_percent: z.number(),
  estimated_direct_sun_hours: z.number(),
  anchors: z.array(NearbyAnchorMetricSchema),
  summary_he: z.string(),
  render_status: RenderStatusSchema,
  video_url: z.string().nullable().optional(),
  fallback_used: z.boolean().default(false),
  render_engine: RenderEngineSchema.default("webgl"),
  job_id: z.string().nullable().optional(),
  check_in_date: z.string().nullable().optional(),
  solar_keyframes: z.array(SolarKeyframeSchema).default([]),
  acoustic_rings: z.array(AcousticRingSchema).default([]),
});

export const HotelTwinJobResponseSchema = z.object({
  job_id: z.string(),
  render_status: RenderStatusSchema,
  progress_pct: z.number().int().min(0).max(100).default(0),
  video_url: z.string().nullable().optional(),
  error: z.string().nullable().optional(),
  fallback_used: z.boolean().default(false),
  render_engine: RenderEngineSchema.default("webgl"),
});

export type NoiseRiskLevel = z.infer<typeof NoiseRiskLevelSchema>;
export type RenderStatus = z.infer<typeof RenderStatusSchema>;
export type NearbyAnchorMetric = z.infer<typeof NearbyAnchorMetricSchema>;
export type AcousticRing = z.infer<typeof AcousticRingSchema>;
export type SolarKeyframe = z.infer<typeof SolarKeyframeSchema>;
export type HotelTwinRequest = z.infer<typeof HotelTwinRequestSchema>;
export type HotelTwinAnalysis = z.infer<typeof HotelTwinAnalysisSchema>;
export type HotelTwinJobResponse = z.infer<typeof HotelTwinJobResponseSchema>;

export function normalizeCheckInDate(raw?: string): string {
  if (raw && DDMMYYYY_REGEX.test(raw.trim())) return raw.trim();
  const d = new Date(Date.now() + 30 * 86400_000);
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  return `${dd}/${mm}/${d.getFullYear()}`;
}
