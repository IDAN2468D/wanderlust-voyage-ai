import { z } from "zod";

export const TriggerTypeSchema = z.enum([
  "HEAVY_RAIN",
  "EXTREME_HEAT",
  "TRANSIT_STRIKE",
  "NONE",
]);

export const SeverityLevelSchema = z.enum(["LOW", "MEDIUM", "HIGH"]);

export const SwapStatusSchema = z.enum([
  "pending_hitl",
  "approved",
  "dismissed",
  "no_action_needed",
]);

export const DisruptionCheckRequestSchema = z.object({
  trip_id: z.string().min(1).max(80),
  city: z.string().min(2).max(80),
  target_date: z.string().regex(/^\d{2}\/\d{2}\/\d{4}$/), // DD/MM/YYYY
  planned_activity: z.string().min(2).max(160),
  is_outdoor: z.boolean().default(true),
  shabbat_observant: z.boolean().default(false),
  max_delta_ils: z.number().min(0).default(150),
  owner_id: z.string().max(64).optional(),
  rain_probability_override: z.number().min(0).max(100).optional(),
  temp_c_override: z.number().min(-30).max(60).optional(),
  strike_override: z.boolean().optional(),
});

export type DisruptionCheckRequest = z.infer<typeof DisruptionCheckRequestSchema>;

export const SwapProposalSchema = z.object({
  swap_id: z.string(),
  trip_id: z.string(),
  city: z.string(),
  target_date: z.string(),
  trigger_type: TriggerTypeSchema,
  severity: SeverityLevelSchema,
  reason_he: z.string(),
  original_activity: z.string(),
  proposed_activity: z.string(),
  proposed_indoor: z.boolean(),
  cost_delta_ils: z.number(),
  shabbat_safe: z.boolean().default(true),
  status: SwapStatusSchema,
  fallback_used: z.boolean().default(false),
  owner_id: z.string().nullable().optional(),
  idempotent_replay: z.boolean().default(false),
  disclaimer_he: z.string(),
});

export type SwapProposal = z.infer<typeof SwapProposalSchema>;

export const SwapConfirmationRequestSchema = z.object({
  decision: z.enum(["approve", "dismiss"]).default("approve"),
  actor_id: z.string().max(64).optional(),
});

export const SwapConfirmationResponseSchema = z.object({
  swap_id: z.string(),
  trip_id: z.string(),
  status: SwapStatusSchema,
  applied_to_itinerary: z.boolean(),
  idempotent_replay: z.boolean(),
  message_he: z.string(),
  proposal: SwapProposalSchema,
});

export type SwapConfirmationResponse = z.infer<typeof SwapConfirmationResponseSchema>;

export function formatIlsDelta(deltaIls: number): string {
  const rounded = Math.round(deltaIls);
  return rounded > 0 ? `+₪${rounded.toLocaleString("en-US")}` : "₪0";
}
