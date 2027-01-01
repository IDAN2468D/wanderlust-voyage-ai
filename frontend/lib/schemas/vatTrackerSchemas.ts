import { z } from "zod";

export const SupportedCurrencySchema = z.enum([
  "EUR",
  "USD",
  "ILS",
  "JPY",
  "GBP",
  "AED",
  "THB",
]);

export const ReceiptCategorySchema = z.enum([
  "fashion",
  "electronics",
  "cosmetics",
  "souvenirs",
  "other",
]);

export const CustomsStatusSchema = z.enum([
  "GREEN_CHANNEL_SAFE",
  "APPROACHING_LIMIT",
  "RED_CHANNEL_DECLARE",
]);

export const ShoppingReceiptItemSchema = z
  .object({
    merchant: z.string().trim().min(1).max(100),
    country_code: z
      .string()
      .trim()
      .length(2)
      .transform((v) => v.toUpperCase()),
    amount_local: z.number().positive().max(1_000_000),
    currency: SupportedCurrencySchema,
    purchase_date: z.string().regex(/^\d{2}\/\d{2}\/\d{4}$/),
    category: ReceiptCategorySchema.default("fashion"),
  })
  .strict();

export const VatTrackerRequestSchema = z
  .object({
    trip_id: z.string().trim().min(1).max(80),
    travelers_count: z.number().int().min(1).max(10).default(1),
    receipts: z.array(ShoppingReceiptItemSchema).min(1).max(50),
  })
  .strict();

export const ReceiptVatResultSchema = z.object({
  merchant: z.string(),
  country_code: z.string(),
  amount_usd: z.number().nonnegative(),
  amount_ils: z.number().nonnegative(),
  vat_eligible: z.boolean(),
  min_threshold_local: z.number().nonnegative(),
  estimated_net_refund_ils: z.number().nonnegative(),
  operator_note_he: z.string(),
});

export const VatTrackerResponseSchema = z.object({
  trip_id: z.string(),
  total_spend_usd: z.number().nonnegative(),
  total_spend_ils: z.number().nonnegative(),
  customs_allowance_usd: z.number().nonnegative(),
  customs_status: CustomsStatusSchema,
  total_estimated_vat_refund_ils: z.number().nonnegative(),
  receipt_results: z.array(ReceiptVatResultSchema),
  airport_checklist_he: z.array(z.string()),
  disclaimer_he: z.string(),
  fallback_used: z.boolean().default(false),
});

export type SupportedCurrency = z.infer<typeof SupportedCurrencySchema>;
export type ReceiptCategory = z.infer<typeof ReceiptCategorySchema>;
export type CustomsStatus = z.infer<typeof CustomsStatusSchema>;
export type ShoppingReceiptItem = z.infer<typeof ShoppingReceiptItemSchema>;
export type VatTrackerRequest = z.infer<typeof VatTrackerRequestSchema>;
export type ReceiptVatResult = z.infer<typeof ReceiptVatResultSchema>;
export type VatTrackerResponse = z.infer<typeof VatTrackerResponseSchema>;
