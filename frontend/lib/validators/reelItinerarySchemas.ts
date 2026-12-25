import { z } from "zod";

export const CurrencyCodeSchema = z.enum(["USD", "EUR", "ILS"]);
export const LocaleCodeSchema = z.enum(["he", "en"]);
export const SocialPlatformSchema = z.enum(["tiktok", "instagram_reel", "youtube_short", "unknown"]);
export const StopCategorySchema = z.enum([
  "sight",
  "restaurant",
  "cafe",
  "viewpoint",
  "shopping",
  "nightlife",
  "hotel",
]);

export const ReelExtractRequestSchema = z.object({
  url: z
    .string()
    .trim()
    .min(4, "URL is required")
    .max(2048)
    .refine(
      (val) => {
        try {
          const parsed = new URL(val);
          return parsed.protocol === "http:" || parsed.protocol === "https:";
        } catch {
          return false;
        }
      },
      { message: "Must be a valid http:// or https:// URL" }
    ),
  hotel_address: z.string().max(280).optional(),
  hotel_lat: z.number().min(-90).max(90).optional(),
  hotel_lng: z.number().min(-180).max(180).optional(),
  caption_hint: z.string().max(2000).optional(),
  transcript_hint: z.string().max(4000).optional(),
  trip_date: z.string().max(32).optional(),
  currency: CurrencyCodeSchema.default("ILS"),
  locale: LocaleCodeSchema.default("he"),
  stream: z.boolean().default(true),
});

export const ExtractedStopSchema = z.object({
  id: z.string().min(1).max(64),
  name: z.string().min(1).max(160),
  name_he: z.string().min(1).max(160),
  city: z.string().min(1).max(100),
  category: StopCategorySchema.default("sight"),
  lat: z.number().min(-90).max(90),
  lng: z.number().min(-180).max(180),
  duration_minutes: z.number().int().min(15).max(360).default(60),
  estimated_cost_usd: z.number().min(0).default(0),
  estimated_cost: z.number().min(0).default(0),
  currency: CurrencyCodeSchema.default("ILS"),
  order_index: z.number().int().min(0).default(0),
  start_time: z.string().max(10).nullable().optional(),
  end_time: z.string().max(10).nullable().optional(),
  day_header: z.string().max(16).nullable().optional(),
  distance_from_prev_km: z.number().min(0).default(0),
  walk_minutes_from_prev: z.number().int().min(0).default(0),
  google_maps_url: z.string().default(""),
  notes: z.string().max(400).default(""),
});

export const OptimizedWalkingDaySchema = z.object({
  city: z.string().min(1).max(100),
  date_formatted: z.string(),
  start_address: z.string().max(280).nullable().optional(),
  total_distance_km: z.number().min(0),
  estimated_walk_minutes: z.number().int().min(0),
  distance_saved_km: z.number().min(0).default(0),
  currency: CurrencyCodeSchema.default("ILS"),
  total_estimated_cost: z.number().min(0).default(0),
  stops: z.array(ExtractedStopSchema).default([]),
});

export const ReelExtractResponseSchema = z.object({
  source_url: z.string(),
  platform: SocialPlatformSchema,
  detected_city: z.string(),
  title: z.string(),
  currency: CurrencyCodeSchema,
  locale: LocaleCodeSchema,
  cities: z.record(z.string(), z.array(ExtractedStopSchema)).default({}),
  days: z.array(OptimizedWalkingDaySchema).default([]),
  total_stops: z.number().int().min(0),
  total_distance_km: z.number().min(0),
  fallback_used: z.boolean().default(false),
  fallback_reason: z.string().nullable().optional(),
  warnings: z.array(z.string()).default([]),
});

export const ReelKmlExportRequestSchema = z.object({
  title: z.string().min(1).max(180).default("Wanderlust Reel Walking Route"),
  city: z.string().max(100).default(""),
  days: z.array(OptimizedWalkingDaySchema).default([]),
  stops: z.array(ExtractedStopSchema).default([]),
});

export const ReelSseStageEventSchema = z.object({
  stage: z.string(),
  title: z.string().optional(),
  message: z.string().optional(),
});

export type CurrencyCode = z.infer<typeof CurrencyCodeSchema>;
export type LocaleCode = z.infer<typeof LocaleCodeSchema>;
export type SocialPlatform = z.infer<typeof SocialPlatformSchema>;
export type StopCategory = z.infer<typeof StopCategorySchema>;
export type ReelExtractRequest = z.infer<typeof ReelExtractRequestSchema>;
export type ExtractedStop = z.infer<typeof ExtractedStopSchema>;
export type OptimizedWalkingDay = z.infer<typeof OptimizedWalkingDaySchema>;
export type ReelExtractResponse = z.infer<typeof ReelExtractResponseSchema>;
export type ReelKmlExportRequest = z.infer<typeof ReelKmlExportRequestSchema>;
export type ReelSseStageEvent = z.infer<typeof ReelSseStageEventSchema>;

export const CURRENCY_SYMBOLS: Record<CurrencyCode, string> = {
  USD: "$",
  EUR: "€",
  ILS: "₪",
};

export const CURRENCY_RATES_FROM_USD: Record<CurrencyCode, number> = {
  USD: 1.0,
  EUR: 0.92,
  ILS: 3.7,
};

export function formatConvertedCost(costUsd: number, currency: CurrencyCode): string {
  const val = Math.round(Math.max(0, costUsd) * CURRENCY_RATES_FROM_USD[currency]);
  return `${CURRENCY_SYMBOLS[currency]}${val.toLocaleString()}`;
}
