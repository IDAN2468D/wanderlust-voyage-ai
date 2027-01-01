import { z } from "zod";

export const BookingTypeSchema = z.enum([
  "hotel",
  "car_rental",
  "activity",
  "flight",
]);

export const FinePrintCurrencySchema = z.enum(["ILS", "USD", "EUR"]);

export const PaidAtLocationSchema = z.enum([
  "property_desk",
  "rental_counter",
  "card_hold",
  "prepaid",
]);

export const FeeSeveritySchema = z.enum(["LOW", "MEDIUM", "HIGH"]);

export const FinePrintAuditRequestSchema = z
  .object({
    booking_type: BookingTypeSchema.default("hotel"),
    raw_text: z.string().min(10).max(15000),
    nights_or_days: z.number().int().min(1).max(60).default(3),
    travelers: z.number().int().min(1).max(12).default(2),
    currency: FinePrintCurrencySchema.default("EUR"),
  })
  .strict();

export const HiddenFeeItemSchema = z.object({
  label_he: z.string(),
  amount_local: z.number().nonnegative(),
  currency: z.string(),
  amount_ils: z.number().nonnegative(),
  paid_at: PaidAtLocationSchema,
  severity: FeeSeveritySchema,
});

export const FinePrintAuditResponseSchema = z.object({
  booking_type: z.string(),
  risk_score: z.number().int().min(0).max(100),
  free_cancellation_deadline: z.string().nullable().optional(),
  reminder_t48_date: z.string().nullable().optional(),
  is_non_refundable: z.boolean().default(false),
  hidden_fees: z.array(HiddenFeeItemSchema),
  total_hidden_fees_ils: z.number().nonnegative(),
  traps_he: z.array(z.string()),
  disclaimer_he: z.string(),
  fallback_used: z.boolean().default(false),
});

export type BookingType = z.infer<typeof BookingTypeSchema>;
export type FinePrintCurrency = z.infer<typeof FinePrintCurrencySchema>;
export type PaidAtLocation = z.infer<typeof PaidAtLocationSchema>;
export type FeeSeverity = z.infer<typeof FeeSeveritySchema>;
export type FinePrintAuditRequest = z.infer<typeof FinePrintAuditRequestSchema>;
export type HiddenFeeItem = z.infer<typeof HiddenFeeItemSchema>;
export type FinePrintAuditResponse = z.infer<typeof FinePrintAuditResponseSchema>;
