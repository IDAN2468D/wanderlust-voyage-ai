import { z } from "zod";

export const MAX_BAGGAGE_IMAGE_BYTES = 5 * 1024 * 1024;

export const TLV_AIRLINES = [
  "Wizz Air",
  "Ryanair",
  "easyJet",
  "El Al",
  "Arkia",
  "Israir",
  "Aegean",
  "Lufthansa",
  "Air France",
  "ITA",
  "Turkish",
  "FlyDubai",
  "Emirates",
  "United",
  "Delta",
] as const;

export const FareTierSchema = z.enum([
  "basic_personal",
  "cabin_priority",
  "checked_20kg",
]);

export const BaggageVerdictSchema = z.enum([
  "PASS",
  "BORDERLINE",
  "GATE_FINE_RISK",
]);

export const BagTypeEstimateSchema = z.enum([
  "underseat_backpack",
  "cabin_trolley",
  "oversized_checked",
]);

const isValidIsraeliDate = (value: string): boolean => {
  const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(value);
  if (!m) return false;
  const day = Number(m[1]);
  const month = Number(m[2]);
  const year = Number(m[3]);
  const dt = new Date(year, month - 1, day);
  return (
    dt.getFullYear() === year &&
    dt.getMonth() === month - 1 &&
    dt.getDate() === day
  );
};

export const BaggageAuditRequestSchema = z
  .object({
    airline: z.string().trim().min(2).max(60),
    fare_tier: FareTierSchema.default("basic_personal"),
    length_cm: z.number().gt(5).lte(160),
    width_cm: z.number().gt(5).lte(120),
    depth_cm: z.number().gt(5).lte(100),
    weight_kg: z.number().gt(0.1).lte(50),
    flight_date: z
      .string()
      .trim()
      .refine(isValidIsraeliDate, "תאריך חייב להיות בפורמט DD/MM/YYYY")
      .optional(),
  })
  .strict();

export const BaggageAuditResponseSchema = z.object({
  airline_normalized: z.string(),
  fare_tier: z.string(),
  allowed_dims_cm: z.string(),
  allowed_weight_kg: z.number().positive(),
  verdict: BaggageVerdictSchema,
  overflow_cm: z.array(z.number().nonnegative()),
  overweight_kg: z.number().nonnegative(),
  online_upgrade_cost_ils: z.number().nonnegative(),
  gate_penalty_cost_ils: z.number().nonnegative(),
  potential_savings_ils: z.number().nonnegative(),
  online_upgrade_cost_eur: z.number().nonnegative().default(0),
  gate_penalty_cost_eur: z.number().nonnegative().default(0),
  online_upgrade_cost_usd: z.number().nonnegative().default(0),
  gate_penalty_cost_usd: z.number().nonnegative().default(0),
  bag_type_estimate: BagTypeEstimateSchema.nullable().optional(),
  photo_warnings_he: z.array(z.string()).default([]),
  packing_tips_he: z.array(z.string()),
  disclaimer_he: z.string(),
  rules_version: z.string().default("2026-Q4"),
  stored_to_disk: z.boolean().default(false),
  fallback_used: z.boolean().default(false),
});

export type FareTier = z.infer<typeof FareTierSchema>;
export type BaggageVerdict = z.infer<typeof BaggageVerdictSchema>;
export type BagTypeEstimate = z.infer<typeof BagTypeEstimateSchema>;
export type BaggageAuditRequest = z.infer<typeof BaggageAuditRequestSchema>;
export type BaggageAuditResponse = z.infer<typeof BaggageAuditResponseSchema>;
