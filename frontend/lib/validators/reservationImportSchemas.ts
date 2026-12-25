import { z } from "zod";

export const ReservationTypeSchema = z.enum(["flight", "hotel", "activity", "transfer"]);
export const CurrencyCodeSchema = z.enum(["USD", "EUR", "ILS"]);
export const ConflictSeveritySchema = z.enum(["warning", "critical"]);
export const ConflictTypeSchema = z.enum([
  "overlap",
  "tight_transfer",
  "missing_night",
  "arrival_after_checkin",
]);
export const ImportSourceSchema = z.enum(["pdf", "text", "gmail", "fallback"]);

export const ImportedReservationSchema = z.object({
  id: z.string().min(2).max(64),
  type: ReservationTypeSchema,
  title: z.string().min(1).max(200),
  provider: z.string().max(120).nullable().optional(),
  confirmation_code: z.string().min(2).max(64),
  start_datetime: z.string(),
  end_datetime: z.string().nullable().optional(),
  start_date_dmy: z.string(),
  end_date_dmy: z.string().nullable().optional(),
  location: z.string().max(200).default(""),
  origin: z.string().max(16).nullable().optional(),
  destination: z.string().max(64).nullable().optional(),
  amount: z.number().nonnegative().default(0),
  currency: CurrencyCodeSchema.default("USD"),
  amount_ils: z.number().nonnegative().default(0),
  source: ImportSourceSchema.default("text"),
  verified: z.boolean().default(true),
  notes: z.string().max(400).nullable().optional(),
});

export const ScheduleConflictSchema = z.object({
  conflict_id: z.string().min(2).max(64),
  conflict_type: ConflictTypeSchema,
  severity: ConflictSeveritySchema,
  related_reservation_ids: z.array(z.string()).default([]),
  date_dmy: z.string(),
  message_he: z.string(),
  message_en: z.string(),
});

export const ReservationImportResponseSchema = z.object({
  status: z.string().default("OK"),
  source: ImportSourceSchema,
  parser_engine: z.string(),
  filename: z.string().nullable().optional(),
  stages: z.array(z.string()).default([]),
  reservations: z.array(ImportedReservationSchema).default([]),
  conflicts: z.array(ScheduleConflictSchema).default([]),
  total_amount_ils: z.number().nonnegative().default(0),
  warnings: z.array(z.string()).default([]),
});

export const GmailImportRequestSchema = z.object({
  destination: z.string().max(120).optional(),
  start_date: z.string().max(32).optional(),
  end_date: z.string().max(32).optional(),
  query: z.string().max(200).optional(),
  user_email: z.string().max(255).optional(),
  max_results: z.number().int().min(1).max(20).default(5),
  trip_id: z.string().max(128).optional(),
});

export const ConfirmImportRequestSchema = z.object({
  trip_id: z.string().min(2).max(128),
  recipient_email: z.string().max(255).default("imported@wanderlust.ai"),
  user_id: z.string().max(64).nullable().optional(),
  reservations: z.array(ImportedReservationSchema).min(1).max(50),
});

export const ConfirmImportResponseSchema = z.object({
  status: z.string(),
  trip_id: z.string(),
  persisted_count: z.number().int().nonnegative(),
  skipped_count: z.number().int().nonnegative(),
  booking_refs: z.array(z.string()).default([]),
  merged_into_trip: z.boolean().default(false),
  trip_imported_total: z.number().int().nonnegative().default(0),
  message_he: z.string(),
  message_en: z.string(),
});

export type ReservationType = z.infer<typeof ReservationTypeSchema>;
export type CurrencyCode = z.infer<typeof CurrencyCodeSchema>;
export type ImportedReservation = z.infer<typeof ImportedReservationSchema>;
export type ScheduleConflict = z.infer<typeof ScheduleConflictSchema>;
export type ReservationImportResponse = z.infer<typeof ReservationImportResponseSchema>;
export type GmailImportRequest = z.infer<typeof GmailImportRequestSchema>;
export type ConfirmImportRequest = z.infer<typeof ConfirmImportRequestSchema>;
export type ConfirmImportResponse = z.infer<typeof ConfirmImportResponseSchema>;
