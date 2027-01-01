import { z } from "zod";

export const ChronotypeSchema = z.enum(["early_bird", "balanced", "night_owl"]);
export const ShiftDirectionSchema = z.enum(["eastward", "westward", "minimal"]);

export const DMY_DATE_RE = /^\d{2}\/\d{2}\/\d{4}$/;

export const CircadianPlanRequestSchema = z.object({
  origin_tz: z.string().min(2).max(64).default("Asia/Jerusalem"),
  destination_city: z.string().min(2).max(80),
  destination_tz: z.string().max(64).nullable().optional(),
  departure_date: z.string().regex(DMY_DATE_RE, "תאריך חייב להיות בפורמט DD/MM/YYYY"),
  arrival_local_hour: z.number().int().min(0).max(23).default(10),
  chronotype: ChronotypeSchema.default("balanced"),
});

export const CircadianWindowSchema = z.object({
  day_label_he: z.string(),
  date_str: z.string().regex(DMY_DATE_RE),
  seek_light_window: z.string(),
  avoid_light_window: z.string(),
  caffeine_cutoff_local: z.string(),
  target_sleep_local: z.string(),
  itinerary_pacing_tip_he: z.string(),
});

export const CircadianPlanResponseSchema = z.object({
  destination_city: z.string(),
  origin_tz: z.string(),
  destination_tz: z.string(),
  chronotype: ChronotypeSchema,
  tz_delta_hours: z.number(),
  direction: ShiftDirectionSchema,
  estimated_adaptation_days: z.number().int().min(0).max(14),
  windows: z.array(CircadianWindowSchema),
  day1_day2_rules_he: z.array(z.string()),
  wellness_disclaimer_he: z.string(),
  fallback_used: z.boolean().default(false),
});

export type Chronotype = z.infer<typeof ChronotypeSchema>;
export type ShiftDirection = z.infer<typeof ShiftDirectionSchema>;
export type CircadianPlanRequest = z.infer<typeof CircadianPlanRequestSchema>;
export type CircadianWindow = z.infer<typeof CircadianWindowSchema>;
export type CircadianPlanResponse = z.infer<typeof CircadianPlanResponseSchema>;

export function toDDMMYYYY(raw?: string | null): string {
  if (raw) {
    const trimmed = raw.trim();
    if (DMY_DATE_RE.test(trimmed)) return trimmed;
    const iso = /^(\d{4})-(\d{2})-(\d{2})/.exec(trimmed);
    if (iso) return `${iso[3]}/${iso[2]}/${iso[1]}`;
  }
  const d = new Date(Date.now() + 14 * 86_400_000);
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  return `${dd}/${mm}/${d.getFullYear()}`;
}

export const CHRONOTYPE_OPTIONS: Array<{ value: Chronotype; labelHe: string }> = [
  { value: "early_bird", labelHe: "משכים קום" },
  { value: "balanced", labelHe: "מאוזן" },
  { value: "night_owl", labelHe: "ציפור לילה" },
];

export const DIRECTION_LABELS_HE: Record<ShiftDirection, string> = {
  eastward: "טיסה מזרחה (הקדמת שעון)",
  westward: "טיסה מערבה (דחיית שעון)",
  minimal: "פער זמנים מזערי",
};
