import { z } from "zod";

export const MultiCityCurrencySchema = z.enum(["ILS", "USD", "EUR"]);
export const TransitModeSchema = z.enum(["high_speed_rail", "internal_flight"]);
export const RouteStrategySchema = z.enum([
  "open_jaw_rail",
  "open_jaw_mixed",
  "round_trip_hub",
]);

export const MultiCityRequestSchema = z.object({
  origin_iata: z.string().regex(/^[A-Za-z]{3}$/).default("TLV"),
  cities: z.array(z.string().min(1).max(60)).min(2).max(5),
  start_date: z.string().regex(/^\d{2}\/\d{2}\/\d{4}$/),
  total_days: z.number().int().min(3).max(30),
  travelers: z.number().int().min(1).max(10).default(2),
  checked_bags: z.number().int().min(0).max(10).default(1),
  currency: MultiCityCurrencySchema.default("ILS"),
  prefer_rail: z.boolean().default(true),
});

export const InterCityLegOptionSchema = z.object({
  from_city: z.string(),
  to_city: z.string(),
  mode: TransitModeSchema,
  operator: z.string(),
  transit_minutes: z.number().int().min(10),
  door_to_door_minutes: z.number().int().min(35),
  base_price_ils: z.number().nonnegative(),
  baggage_fee_ils: z.number().nonnegative(),
  total_price_ils: z.number().nonnegative(),
  co2_kg: z.number().nonnegative(),
  recommended: z.boolean(),
  rationale_he: z.string(),
  depart_date_dmy: z.string().default(""),
});

export const MultiCityOptimizationResponseSchema = z.object({
  ordered_cities: z.array(z.string()).min(2),
  open_jaw_inbound_iata: z.string(),
  open_jaw_outbound_iata: z.string(),
  open_jaw_total_ils: z.number().nonnegative(),
  round_trip_plus_backtrack_ils: z.number().nonnegative(),
  savings_ils: z.number(),
  recommended_strategy: RouteStrategySchema,
  legs: z.array(InterCityLegOptionSchema),
  suggested_nights_per_city: z.record(z.string(), z.number().int().nonnegative()),
  fallback_used: z.boolean().default(true),
  currency: MultiCityCurrencySchema.default("ILS"),
  fx_rates: z.record(z.string(), z.number().positive()).default({
    ILS: 1,
    USD: 0.2717,
    EUR: 0.25,
  }),
  start_date: z.string().default(""),
  end_date: z.string().default(""),
  total_co2_saved_kg: z.number().nonnegative().default(0),
  total_door_to_door_minutes: z.number().int().nonnegative().default(0),
});

export type MultiCityCurrency = z.infer<typeof MultiCityCurrencySchema>;
export type TransitMode = z.infer<typeof TransitModeSchema>;
export type MultiCityRequest = z.infer<typeof MultiCityRequestSchema>;
export type InterCityLegOption = z.infer<typeof InterCityLegOptionSchema>;
export type MultiCityOptimizationResponse = z.infer<
  typeof MultiCityOptimizationResponseSchema
>;

export function formatAmountFromIls(
  amountIls: number,
  currency: MultiCityCurrency,
  fxRates: Record<string, number>
): string {
  const rate = fxRates[currency] ?? (currency === "USD" ? 0.2717 : currency === "EUR" ? 0.25 : 1);
  const value = Math.round(amountIls * rate);
  const sym = currency === "USD" ? "$" : currency === "EUR" ? "€" : "₪";
  return `${sym}${value.toLocaleString("en-US")}`;
}
