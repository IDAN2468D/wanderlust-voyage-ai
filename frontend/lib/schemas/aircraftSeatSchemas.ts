import { z } from "zod";

export const DMY_DATE_RE = /^\d{2}\/\d{2}\/\d{4}$/;

export const SeatPrioritySchema = z.enum([
  "legroom",
  "quiet_sleep",
  "window_view",
  "couple_two_seater",
  "fast_exit",
]);

export const FlightDirectionSchema = z.enum([
  "westbound_europe_us",
  "eastbound_asia",
  "short_haul",
]);

export const SeatVerdictSchema = z.enum(["BEST_PICK", "AVOID"]);

export const SeatAdvisorRequestSchema = z
  .object({
    aircraft_or_flight: z.string().trim().min(2).max(60),
    priority: SeatPrioritySchema.default("quiet_sleep"),
    direction: FlightDirectionSchema.default("westbound_europe_us"),
    travel_date: z
      .string()
      .regex(DMY_DATE_RE, "תאריך חייב להיות בפורמט DD/MM/YYYY")
      .nullable()
      .optional(),
  })
  .strict();

export const SeatZoneRecommendationSchema = z.object({
  rows_label: z.string(),
  verdict: SeatVerdictSchema,
  reason_he: z.string(),
});

export const SeatAdvisorResponseSchema = z.object({
  aircraft_model: z.string(),
  cabin_layout: z.string(),
  has_wifi: z.boolean(),
  power_outlets: z.string(),
  recommended_side_he: z.string(),
  best_seats: z.array(SeatZoneRecommendationSchema),
  avoid_seats: z.array(SeatZoneRecommendationSchema),
  disclaimer_he: z.string(),
  seat_pitch_label: z.string().optional(),
  fallback_used: z.boolean().optional(),
});

export type SeatPriority = z.infer<typeof SeatPrioritySchema>;
export type FlightDirection = z.infer<typeof FlightDirectionSchema>;
export type SeatVerdict = z.infer<typeof SeatVerdictSchema>;
export type SeatAdvisorRequest = z.infer<typeof SeatAdvisorRequestSchema>;
export type SeatZoneRecommendation = z.infer<typeof SeatZoneRecommendationSchema>;
export type SeatAdvisorResponse = z.infer<typeof SeatAdvisorResponseSchema>;

export const SEAT_PRIORITY_OPTIONS: Array<{ value: SeatPriority; labelHe: string }> = [
  { value: "quiet_sleep", labelHe: "שינה שקטה" },
  { value: "legroom", labelHe: "מרווח רגליים" },
  { value: "window_view", labelHe: "נוף חלון" },
  { value: "couple_two_seater", labelHe: "זוג מושבים" },
  { value: "fast_exit", labelHe: "יציאה מהירה" },
];

export const FLIGHT_DIRECTION_OPTIONS: Array<{ value: FlightDirection; labelHe: string }> = [
  { value: "westbound_europe_us", labelHe: 'מערבה (אירופה / ארה"ב)' },
  { value: "eastbound_asia", labelHe: "מזרחה (אסיה)" },
  { value: "short_haul", labelHe: "טיסה קצרה" },
];
