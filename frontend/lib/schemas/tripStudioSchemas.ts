import { z } from "zod";

export const StudioSlotSchema = z.enum(["morning", "afternoon", "evening"]);
export const StudioWeekdaySchema = z.enum(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]);
export const StudioConflictSeveritySchema = z.enum(["WARNING", "BLOCKER"]);
export const StudioConflictCodeSchema = z.enum([
  "SHABBAT_CUTOFF",
  "BUDGET_OVERRUN",
  "DAY_OVERLOADED",
]);
export const StudioCurrencySchema = z.enum(["ILS", "USD", "EUR"]);

export type StudioSlot = z.infer<typeof StudioSlotSchema>;
export type StudioWeekday = z.infer<typeof StudioWeekdaySchema>;
export type StudioConflictSeverity = z.infer<typeof StudioConflictSeveritySchema>;
export type StudioConflictCode = z.infer<typeof StudioConflictCodeSchema>;
export type StudioCurrency = z.infer<typeof StudioCurrencySchema>;

function isValidDdMmYyyy(value: string): boolean {
  if (!/^\d{2}\/\d{2}\/\d{4}$/.test(value)) return false;
  const [dd, mm, yyyy] = value.split("/").map(Number);
  const dt = new Date(Date.UTC(yyyy, mm - 1, dd));
  return (
    dt.getUTCFullYear() === yyyy &&
    dt.getUTCMonth() === mm - 1 &&
    dt.getUTCDate() === dd
  );
}

export const StudioActivityItemSchema = z
  .object({
    id: z.string().min(1).max(64),
    title: z.string().min(1).max(140),
    slot: StudioSlotSchema.default("morning"),
    cost_ils: z.number().min(0).default(0),
    requires_transport_or_ticket: z.boolean().default(false),
    lat: z.number().min(-90).max(90).nullable().optional(),
    lon: z.number().min(-180).max(180).nullable().optional(),
  })
  .strict();

export const StudioDayPlanSchema = z
  .object({
    day_number: z.number().int().min(1).max(30),
    date_str: z.string().refine(isValidDdMmYyyy, {
      message: "תאריך חייב להיות תקין בפורמט DD/MM/YYYY",
    }),
    weekday: StudioWeekdaySchema,
    activities: z.array(StudioActivityItemSchema).max(12).default([]),
  })
  .strict();

export const TripStudioRecalcRequestSchema = z
  .object({
    shabbat_observant: z.boolean().default(false),
    budget_cap_ils: z.number().positive().default(10000),
    days: z.array(StudioDayPlanSchema).min(1).max(30),
  })
  .strict();

export const StudioConflictAlertSchema = z
  .object({
    day_number: z.number().int().min(0).max(30),
    severity: StudioConflictSeveritySchema,
    code: StudioConflictCodeSchema,
    message_he: z.string().min(1).max(300),
  })
  .strict();

export const TripStudioRecalcResponseSchema = z
  .object({
    total_cost_ils: z.number().min(0),
    budget_delta_ils: z.number(),
    daily_totals_ils: z.record(z.string(), z.number()),
    daily_transit_minutes: z.record(z.string(), z.number().int()),
    conflicts: z.array(StudioConflictAlertSchema),
    is_valid: z.boolean(),
  })
  .strict();

export type StudioActivityItem = z.infer<typeof StudioActivityItemSchema>;
export type StudioDayPlan = z.infer<typeof StudioDayPlanSchema>;
export type TripStudioRecalcRequest = z.infer<typeof TripStudioRecalcRequestSchema>;
export type StudioConflictAlert = z.infer<typeof StudioConflictAlertSchema>;
export type TripStudioRecalcResponse = z.infer<typeof TripStudioRecalcResponseSchema>;

export const STUDIO_SLOT_LABELS_HE: Record<StudioSlot, string> = {
  morning: "בוקר",
  afternoon: "צהריים",
  evening: "ערב",
};

export const STUDIO_WEEKDAY_LABELS_HE: Record<StudioWeekday, string> = {
  Sun: "ראשון",
  Mon: "שני",
  Tue: "שלישי",
  Wed: "רביעי",
  Thu: "חמישי",
  Fri: "שישי",
  Sat: "שבת",
};

const CURRENCY_FROM_ILS: Record<StudioCurrency, { rate: number; symbol: string }> = {
  ILS: { rate: 1, symbol: "₪" },
  USD: { rate: 1 / 3.7, symbol: "$" },
  EUR: { rate: 0.92 / 3.7, symbol: "€" },
};

export function formatStudioCurrency(amountIls: number, currency: StudioCurrency = "ILS"): string {
  const { rate, symbol } = CURRENCY_FROM_ILS[currency];
  const converted = Math.round(amountIls * rate);
  const abs = Math.abs(converted).toLocaleString("en-US");
  return converted < 0 ? `-${symbol}${abs}` : `${symbol}${abs}`;
}

export function formatStudioSignedDelta(deltaIls: number, currency: StudioCurrency = "ILS"): string {
  if (Math.abs(deltaIls) < 0.5) return formatStudioCurrency(0, currency);
  const prefix = deltaIls > 0 ? "+" : "";
  return `${prefix}${formatStudioCurrency(deltaIls, currency)}`;
}
