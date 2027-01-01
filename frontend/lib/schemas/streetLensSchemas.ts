import { z } from "zod";

export const StreetLensCategorySchema = z.enum([
  "transit_kiosk",
  "parking_ztl_sign",
  "supermarket_product",
  "pharmacy_label",
  "general_sign",
]);

export const StreetLensVerdictSchema = z.enum(["SAFE_CLEAR", "CAUTION", "RISK_WARNING"]);

export const MAX_LENS_IMAGE_BYTES = 5 * 1024 * 1024;

export const StreetLensResponseSchema = z.object({
  category: StreetLensCategorySchema,
  verdict: StreetLensVerdictSchema,
  headline_he: z.string(),
  headline_en: z.string().default(""),
  detected_original_text: z.string(),
  step_by_step_he: z.array(z.string()).default([]),
  step_by_step_en: z.array(z.string()).default([]),
  risk_flags_he: z.array(z.string()).default([]),
  estimated_fine_or_price_ils: z.number().nonnegative().nullable().optional(),
  estimated_fine_or_price_usd: z.number().nonnegative().nullable().optional(),
  estimated_fine_or_price_eur: z.number().nonnegative().nullable().optional(),
  disclaimer_he: z.string().nullable().optional(),
  disclaimer_en: z.string().nullable().optional(),
  mime_type: z.string().default("image/jpeg"),
  size_bytes: z.number().int().nonnegative().max(MAX_LENS_IMAGE_BYTES).default(0),
  date_formatted: z.string().default(""),
  pii_redacted: z.boolean().default(true),
  stored_to_disk: z.boolean().default(false),
  fallback_used: z.boolean().default(false),
});

export type StreetLensCategory = z.infer<typeof StreetLensCategorySchema>;
export type StreetLensVerdict = z.infer<typeof StreetLensVerdictSchema>;
export type StreetLensResponse = z.infer<typeof StreetLensResponseSchema>;

export const LENS_CATEGORY_OPTIONS: { value: StreetLensCategory; labelHe: string; labelEn: string }[] = [
  { value: "transit_kiosk", labelHe: "מכונת כרטיסים", labelEn: "Transit Kiosk" },
  { value: "parking_ztl_sign", labelHe: "תמרור / ZTL", labelEn: "Parking / ZTL" },
  { value: "supermarket_product", labelHe: "סופר / כשרות", labelEn: "Supermarket" },
  { value: "pharmacy_label", labelHe: "בית מרקחת (OTC)", labelEn: "Pharmacy OTC" },
  { value: "general_sign", labelHe: "שלט כללי", labelEn: "General Sign" },
];
