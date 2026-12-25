import { z } from "zod";

export const VisaStatusSchema = z.enum([
  "visa_free",
  "eta_required",
  "evisa_required",
  "visa_required",
  "passport_invalid",
]);

export const ComplianceSeveritySchema = z.enum(["ok", "info", "warning", "critical"]);
export const CurrencyCodeSchema = z.enum(["USD", "EUR", "ILS"]);
export const SupportedPassportSchema = z.enum(["IL", "EU", "US", "UK"]);

export const FeeBreakdownSchema = z.object({
  usd: z.number().nonnegative(),
  eur: z.number().nonnegative(),
  ils: z.number().nonnegative(),
  display_currency: CurrencyCodeSchema,
  display_amount: z.number().nonnegative(),
  display_formatted: z.string(),
});

export const VisaCheckRequestSchema = z.object({
  nationalities: z.array(z.string().min(2).max(20)).min(1).max(5).default(["IL"]),
  passport_expiry_date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional().nullable(),
  passport_expiries: z.record(z.string(), z.string().regex(/^\d{4}-\d{2}-\d{2}$/)).optional().nullable(),
  destinations: z.array(z.string().min(1).max(120)).min(1).max(12),
  departure_date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional().nullable(),
  return_date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional().nullable(),
  currency: CurrencyCodeSchema.default("ILS"),
  language: z.enum(["he", "en"]).default("he"),
});

export const DestinationComplianceItemSchema = z.object({
  input_destination: z.string(),
  country_code: z.string(),
  country_name_en: z.string(),
  country_name_he: z.string(),
  selected_passport: z.string(),
  alternate_passport_note_en: z.string().nullable().optional(),
  alternate_passport_note_he: z.string().nullable().optional(),
  status: VisaStatusSchema,
  visa_category: VisaStatusSchema,
  severity: ComplianceSeveritySchema,
  program_name: z.string(),
  program_name_he: z.string(),
  max_stay_days: z.number().int().nonnegative(),
  passport_validity_months: z.number().int().nonnegative(),
  validity_anchor: z.enum(["return_date", "departure_date", "entry_date"]),
  passport_valid: z.boolean().nullable().optional(),
  provided_expiry_date: z.string().nullable().optional(),
  required_min_expiry_date: z.string().nullable().optional(),
  lead_time_days: z.number().int().nonnegative(),
  lead_time_warning: z.boolean(),
  lead_time_note_en: z.string(),
  lead_time_note_he: z.string(),
  fee: FeeBreakdownSchema,
  official_url: z.string().url(),
  is_schengen: z.boolean(),
  digital_arrival_card: z.string().nullable().optional(),
  summary_en: z.string(),
  summary_he: z.string(),
  last_verified_date: z.string(),
  source_mode: z.enum(["versioned_ruleset", "fallback_default"]),
});

export const VisaComplianceResponseSchema = z.object({
  status: z.string(),
  overall_status: VisaStatusSchema,
  overall_severity: ComplianceSeveritySchema,
  nationalities: z.array(z.string()),
  currency: CurrencyCodeSchema,
  departure_date: z.string().nullable().optional(),
  return_date: z.string().nullable().optional(),
  has_critical_issue: z.boolean(),
  recommended_passport_summary_en: z.string(),
  recommended_passport_summary_he: z.string(),
  items: z.array(DestinationComplianceItemSchema),
  fx_rates: z.record(z.string(), z.number()),
  last_verified_date: z.string(),
  ruleset_version: z.string(),
  fallback_used: z.boolean(),
  disclaimer_en: z.string(),
  disclaimer_he: z.string(),
  privacy_notice_en: z.string(),
  privacy_notice_he: z.string(),
});

export type VisaStatus = z.infer<typeof VisaStatusSchema>;
export type ComplianceSeverity = z.infer<typeof ComplianceSeveritySchema>;
export type CurrencyCode = z.infer<typeof CurrencyCodeSchema>;
export type SupportedPassport = z.infer<typeof SupportedPassportSchema>;
export type VisaCheckRequest = z.infer<typeof VisaCheckRequestSchema>;
export type DestinationComplianceItem = z.infer<typeof DestinationComplianceItemSchema>;
export type VisaComplianceResponse = z.infer<typeof VisaComplianceResponseSchema>;

export function formatIsoToDDMMYYYY(iso?: string | null): string {
  if (!iso || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return "";
  const [y, m, d] = iso.split("-");
  return `${d}/${m}/${y}`;
}
