import { z } from "zod";

export const RoomCurrencySchema = z.enum(["USD", "EUR", "ILS"]);
export type RoomCurrency = z.infer<typeof RoomCurrencySchema>;

export const VoteItemTypeSchema = z.enum(["flight", "hotel", "activity", "day", "proposal"]);

export const CreateRoomResponseSchema = z.object({
  token: z.string(),
  share_path: z.string(),
  session_id: z.string(),
  title: z.string(),
  destination: z.string(),
  travelers_count: z.number().int().positive(),
  created_at_display: z.string(),
  expires_at_display: z.string().nullable().optional(),
});
export type CreateRoomResponse = z.infer<typeof CreateRoomResponseSchema>;

export const GuestVoteRequestSchema = z.object({
  guest_name: z.string().min(1).max(80),
  guest_id: z.string().max(64).optional(),
  item_type: VoteItemTypeSchema.default("activity"),
  item_id: z.string().min(1).max(128),
  item_label: z.string().max(160).optional(),
  vote: z.union([z.literal(-1), z.literal(1)]),
  comment: z.string().max(400).optional(),
});
export type GuestVoteRequest = z.infer<typeof GuestVoteRequestSchema>;

export const PackingItemToggleRequestSchema = z.object({
  guest_name: z.string().min(1).max(80),
  is_checked: z.boolean(),
  assigned_to: z.string().max(128).optional(),
});
export type PackingItemToggleRequest = z.infer<typeof PackingItemToggleRequestSchema>;

export const PackingItemSchema = z.object({
  item_id: z.string(),
  label: z.string(),
  category: z.string(),
  is_checked: z.boolean(),
  assigned_to: z.string().nullable().optional(),
  updated_by: z.string().nullable().optional(),
  updated_at_display: z.string(),
});
export type PackingItem = z.infer<typeof PackingItemSchema>;

export const RoomActivityEventSchema = z.object({
  event_id: z.string(),
  room_token: z.string(),
  event_type: z.string(),
  actor_name: z.string(),
  summary: z.string(),
  payload: z.record(z.string(), z.unknown()).default({}),
  created_at_iso: z.string(),
  created_at_display: z.string(),
});
export type RoomActivityEvent = z.infer<typeof RoomActivityEventSchema>;

export const RoomVoteSummarySchema = z.object({
  voter_name: z.string(),
  item_type: z.string(),
  item_id: z.string(),
  vote: z.number(),
  comment: z.string().nullable().optional(),
  created_at_display: z.string(),
});
export type RoomVoteSummary = z.infer<typeof RoomVoteSummarySchema>;

export const RoomItineraryDaySchema = z.object({
  day_number: z.number().int(),
  date_formatted: z.string(),
  title: z.string(),
  summary: z.string().nullable().optional(),
});
export type RoomItineraryDay = z.infer<typeof RoomItineraryDaySchema>;

export const RoomPerPersonShareSchema = z.object({
  name: z.string(),
  age_group: z.string(),
  share_pct: z.number(),
  share_amount: z.number(),
  share_usd: z.number(),
  share_ils: z.number(),
  share_eur: z.number(),
});

export const RoomSplitSummarySchema = z.object({
  travelers_count: z.number().int(),
  rooms_needed: z.number().int(),
  currency: RoomCurrencySchema,
  rates_source: z.string(),
  fx_rates: z.record(z.string(), z.number()),
  group_total: z.number(),
  per_person_average: z.number(),
  per_person: z.array(RoomPerPersonShareSchema),
});
export type RoomSplitSummary = z.infer<typeof RoomSplitSummarySchema>;

export const RoomSnapshotResponseSchema = z.object({
  token: z.string(),
  session_id: z.string(),
  title: z.string(),
  destination: z.string(),
  start_date_display: z.string().nullable().optional(),
  duration_days: z.number().int(),
  travelers_count: z.number().int(),
  is_revoked: z.boolean(),
  created_at_display: z.string(),
  currency: RoomCurrencySchema,
  fx_rates: z.record(z.string(), z.number()),
  itinerary_days: z.array(RoomItineraryDaySchema),
  votes: z.array(RoomVoteSummarySchema),
  packing_items: z.array(PackingItemSchema),
  activity_feed: z.array(RoomActivityEventSchema),
  split_summary: RoomSplitSummarySchema,
  poll_interval_seconds: z.number().int().default(10),
});
export type RoomSnapshotResponse = z.infer<typeof RoomSnapshotResponseSchema>;

export const ROOM_CURRENCY_SYMBOLS: Record<RoomCurrency, string> = {
  USD: "$",
  EUR: "€",
  ILS: "₪",
};

export function formatRoomMoney(amount: number, currency: RoomCurrency): string {
  const symbol = ROOM_CURRENCY_SYMBOLS[currency];
  return `${symbol}${Math.round(amount).toLocaleString("he-IL")}`;
}
