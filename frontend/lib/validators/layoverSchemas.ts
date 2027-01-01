import { z } from "zod";

export const CurrencyCodeSchema = z.enum(["ILS", "USD", "EUR"]);
export const LanguageCodeSchema = z.enum(["he", "en"]);
export const LayoverVerdictSchema = z.enum(["stay_in_airport", "safe_city_excursion"]);
export const DutyFreeVerdictSchema = z.enum(["worthwhile", "overpriced", "neutral"]);
export const SourceModeSchema = z.enum(["versioned_ruleset", "fallback_default"]);

export const SUPPORTED_CARD_PROGRAMS = [
  { slug: "amex_platinum", labelHe: "אמקס פלטינום", labelEn: "Amex Platinum" },
  { slug: "priority_pass", labelHe: "Priority Pass", labelEn: "Priority Pass" },
  { slug: "max_executive", labelHe: "מקס אקזקיוטיב", labelEn: "MAX Executive" },
  { slug: "isracard_top", labelHe: "ישראכרט טופ", labelEn: "Isracard Top" },
  { slug: "diners_club", labelHe: "דיינרס קלאב", labelEn: "Diners Club" },
  { slug: "cal_fix", labelHe: "כאל פיקס", labelEn: "CAL Fix" },
  { slug: "mastercard_world_elite", labelHe: "Mastercard Elite", labelEn: "Mastercard Elite" },
  { slug: "dragonpass", labelHe: "DragonPass", labelEn: "DragonPass" },
  { slug: "fly_card_premium", labelHe: "Fly Card פרימיום", labelEn: "Fly Card Premium" },
] as const;

export const HUB_CODES = [
  "TLV", "DXB", "ATH", "FCO", "FRA", "LHR", "CDG", "AMS", "IST", "MAD",
  "ZRH", "VIE", "MUC", "JFK", "EWR", "BKK", "HND", "NRT", "SIN", "AUH", "LCA",
] as const;

const PAN_LIKE_RE = /\d[\d\s-]{11,}\d/;

export const MoneyAmountSchema = z.object({
  ils: z.number().nonnegative(),
  usd: z.number().nonnegative(),
  eur: z.number().nonnegative(),
  display_currency: CurrencyCodeSchema,
  display_amount: z.number().nonnegative(),
  display_formatted: z.string(),
});

export const LoungeMatchSchema = z.object({
  id: z.string(),
  name: z.string(),
  terminal: z.string(),
  airside: z.boolean(),
  eligible: z.boolean(),
  matched_cards: z.array(z.string()),
  accepted_cards: z.array(z.string()),
  entry_rule_he: z.string(),
  entry_rule_en: z.string(),
  guest_fee: MoneyAmountSchema,
  has_showers: z.boolean(),
  has_sleep_pods: z.boolean(),
  has_wifi: z.boolean(),
  kosher_friendly: z.boolean(),
  kosher_note_he: z.string(),
  kosher_note_en: z.string(),
  opening_hours: z.string(),
  walk_minutes_from_gate: z.number().int().positive(),
});

export const LayoverStepSchema = z.object({
  start_time: z.string(),
  end_time: z.string(),
  duration_minutes: z.number().int().positive(),
  title_he: z.string(),
  title_en: z.string(),
  detail_he: z.string(),
  detail_en: z.string(),
  category: z.enum(["immigration", "luggage", "transit", "city", "security", "lounge", "gate"]),
});

export const DutyFreeTipSchema = z.object({
  category_he: z.string(),
  category_en: z.string(),
  verdict: DutyFreeVerdictSchema,
  note_he: z.string(),
  note_en: z.string(),
});

export const TerminalTransferInfoSchema = z.object({
  from_terminal: z.string(),
  to_terminal: z.string(),
  estimated_minutes: z.number().int().positive(),
  mode_he: z.string(),
  mode_en: z.string(),
  tip_he: z.string(),
  tip_en: z.string(),
});

export const LayoverOptimizeRequestSchema = z.object({
  airport_code: z.string().min(2).max(60),
  layover_hours: z.number().gt(0.25).max(48).default(3.0),
  card_programs: z
    .array(z.string().refine((s) => !PAN_LIKE_RE.test(s), "Card tier names only"))
    .max(12)
    .default([]),
  arrival_time_hhmm: z.string().regex(/^(?:[01]\d|2[0-3]):[0-5]\d$/).default("10:00"),
  travel_date: z.string().optional().nullable(),
  from_terminal: z.string().max(12).optional().nullable(),
  to_terminal: z.string().max(12).optional().nullable(),
  currency: CurrencyCodeSchema.default("ILS"),
  language: LanguageCodeSchema.default("he"),
});

export const LayoverOptimizeResponseSchema = z.object({
  status: z.string(),
  airport_code: z.string(),
  airport_name_he: z.string(),
  airport_name_en: z.string(),
  city_he: z.string(),
  city_en: z.string(),
  layover_hours: z.number().positive(),
  layover_minutes: z.number().int().positive(),
  verdict: LayoverVerdictSchema,
  verdict_label_he: z.string(),
  verdict_label_en: z.string(),
  net_city_minutes: z.number().int(),
  net_city_hours: z.number(),
  immigration_buffer_minutes: z.number().int().nonnegative(),
  transit_roundtrip_minutes: z.number().int().nonnegative(),
  security_reentry_buffer_minutes: z.number().int().nonnegative(),
  luggage_storage_he: z.string(),
  luggage_storage_en: z.string(),
  return_cutoff_hhmm: z.string(),
  date_formatted: z.string(),
  lounges: z.array(LoungeMatchSchema),
  eligible_lounges_count: z.number().int().nonnegative(),
  micro_itinerary: z.array(LayoverStepSchema),
  terminal_transfer: TerminalTransferInfoSchema,
  duty_free_tips: z.array(DutyFreeTipSchema),
  disclaimer_he: z.string(),
  disclaimer_en: z.string(),
  privacy_notice_he: z.string(),
  privacy_notice_en: z.string(),
  fallback_used: z.boolean(),
  source_mode: SourceModeSchema,
  ruleset_version: z.string(),
  last_verified_date: z.string(),
  fx_rates: z.record(z.string(), z.number()),
});

export type CurrencyCode = z.infer<typeof CurrencyCodeSchema>;
export type LoungeMatch = z.infer<typeof LoungeMatchSchema>;
export type LayoverOptimizeRequest = z.infer<typeof LayoverOptimizeRequestSchema>;
export type LayoverOptimizeResponse = z.infer<typeof LayoverOptimizeResponseSchema>;
