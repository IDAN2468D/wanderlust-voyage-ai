import { z } from "zod";

export const CardTypeSchema = z.enum(["hotel", "airport", "custom"]);
export const LanguageChoiceSchema = z.enum(["he", "en"]);
export const PreferredCurrencySchema = z.enum(["ILS", "USD", "EUR"]);

export const CurrencyQuickRowSchema = z.object({
  local_amount: z.number().nonnegative(),
  local_currency: z.string().min(3).max(6),
  local_symbol: z.string().min(1).max(8),
  ils_value: z.number().nonnegative(),
  usd_value: z.number().nonnegative(),
  eur_value: z.number().nonnegative(),
});

export const TaxiCardSchema = z.object({
  id: z.string().min(1).max(64),
  card_type: CardTypeSchema,
  title_he: z.string().min(1).max(120),
  title_en: z.string().min(1).max(120),
  language_code: z.string().min(2).max(12),
  local_instruction: z.string().min(1).max(240),
  local_destination_name: z.string().min(1).max(180),
  local_address: z.string().min(1).max(320),
  phonetic_guide: z.string().max(240).default(""),
  hebrew_translation: z.string().min(1).max(240),
  english_translation: z.string().min(1).max(240),
  estimated_fare_note: z.string().max(160).default(""),
});

export const EmergencyContactsSchema = z.object({
  country_name_he: z.string().min(1).max(100),
  country_name_en: z.string().min(1).max(100),
  police: z.string().min(1).max(32),
  ambulance: z.string().min(1).max(32),
  fire: z.string().min(1).max(32),
  general_sos: z.string().min(1).max(32),
  israeli_embassy_name: z.string().min(1).max(160),
  israeli_embassy_phone: z.string().min(1).max(48),
  israeli_embassy_address: z.string().min(1).max(260),
  chabad_info: z.string().max(220).default(""),
  israeli_foreign_ministry_24_7: z.string().max(32).default("+972-2-5303155"),
});

export const VaultDaySummarySchema = z.object({
  day_number: z.number().int().min(1).max(60),
  date_formatted: z.string().min(1).max(24),
  title: z.string().min(1).max(160),
  highlights: z.array(z.string()).max(8).default([]),
});

export const VaultBookingRefSchema = z.object({
  label_he: z.string().min(1).max(80),
  label_en: z.string().min(1).max(80),
  provider: z.string().max(120).default(""),
  confirmation_code: z.string().min(1).max(64),
  date_formatted: z.string().max(24).default(""),
  notes: z.string().max(200).default(""),
});

export const CustomTaxiStopSchema = z.object({
  title_he: z.string().min(1).max(100),
  title_en: z.string().max(100).default(""),
  name: z.string().min(1).max(160),
  address: z.string().min(1).max(280),
});

export const OfflinePackRequestSchema = z.object({
  trip_id: z.string().max(80).optional().nullable(),
  destination: z.string().min(1).max(120),
  country_code: z.string().max(8).optional().nullable(),
  start_date: z.string().max(32).optional().nullable(),
  end_date: z.string().max(32).optional().nullable(),
  duration_days: z.number().int().min(1).max(45).default(5),
  travelers_count: z.number().int().min(1).max(20).default(2),
  hotel_name: z.string().max(180).optional().nullable(),
  hotel_address: z.string().max(320).optional().nullable(),
  hotel_confirmation_code: z.string().max(64).optional().nullable(),
  flight_number: z.string().max(32).optional().nullable(),
  flight_confirmation_code: z.string().max(64).optional().nullable(),
  airport_code: z.string().max(10).optional().nullable(),
  airport_name: z.string().max(160).optional().nullable(),
  day_summaries: z.array(VaultDaySummarySchema).max(45).default([]),
  booking_refs: z.array(VaultBookingRefSchema).max(20).default([]),
  custom_taxi_stops: z.array(CustomTaxiStopSchema).max(8).default([]),
  language: LanguageChoiceSchema.default("he"),
  preferred_currency: PreferredCurrencySchema.default("ILS"),
});

export const OfflineSurvivalPackSchema = z.object({
  schema_version: z.literal("1.0"),
  pack_id: z.string().min(1).max(80),
  generated_at: z.string().min(1).max(40),
  generated_date_formatted: z.string().min(1).max(24),
  destination: z.string().min(1).max(120),
  destination_he: z.string().min(1).max(120),
  country_code: z.string().min(2).max(8),
  date_range_formatted: z.string().min(1).max(64),
  duration_days: z.number().int().min(1).max(45),
  travelers_count: z.number().int().min(1).max(20),
  local_currency: z.string().min(3).max(6),
  local_currency_symbol: z.string().min(1).max(8),
  fx_rate_per_ils: z.number().positive(),
  fx_rate_per_usd: z.number().positive(),
  fx_rate_per_eur: z.number().positive(),
  emergency_contacts: EmergencyContactsSchema,
  currency_cheat_sheet: z.array(CurrencyQuickRowSchema).min(1),
  taxi_cards: z.array(TaxiCardSchema).min(1),
  booking_refs: z.array(VaultBookingRefSchema).default([]),
  itinerary_days: z.array(VaultDaySummarySchema).default([]),
  offline_tips_he: z.array(z.string()).default([]),
  offline_tips_en: z.array(z.string()).default([]),
  privacy_notice_he: z.string().default(""),
  privacy_notice_en: z.string().default(""),
  fallback_used: z.boolean().default(true),
  payload_bytes: z.number().int().min(1).max(262144),
  sha256_checksum: z.string().regex(/^[0-9a-f]{64}$/i),
});

export type TaxiCard = z.infer<typeof TaxiCardSchema>;
export type EmergencyContacts = z.infer<typeof EmergencyContactsSchema>;
export type CurrencyQuickRow = z.infer<typeof CurrencyQuickRowSchema>;
export type VaultDaySummary = z.infer<typeof VaultDaySummarySchema>;
export type VaultBookingRef = z.infer<typeof VaultBookingRefSchema>;
export type OfflinePackRequest = z.infer<typeof OfflinePackRequestSchema>;
export type OfflineSurvivalPack = z.infer<typeof OfflineSurvivalPackSchema>;

export const MAX_OFFLINE_PACK_BYTES = 262144;
