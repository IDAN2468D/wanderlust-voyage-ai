import type {
  StudioActivityItem,
  StudioConflictAlert,
  StudioDayPlan,
  StudioSlot,
  TripStudioRecalcRequest,
  TripStudioRecalcResponse,
} from "@/lib/schemas/tripStudioSchemas";
import { STUDIO_SLOT_LABELS_HE } from "@/lib/schemas/tripStudioSchemas";

const EARTH_RADIUS_KM = 6371;
const MAX_ACTIVITIES_PER_DAY = 4;
const SLOT_ORDER: Record<StudioSlot, number> = { morning: 0, afternoon: 1, evening: 2 };

function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * EARTH_RADIUS_KM * Math.asin(Math.min(1, Math.sqrt(a)));
}

function estimateLegMinutes(distKm: number): number {
  if (distKm < 0.05) return 0;
  if (distKm <= 2) return Math.max(5, Math.round((distKm / 4.5) * 60));
  return Math.max(5, Math.round((distKm / 18) * 60) + 8);
}

function estimateDayTransitMinutes(activities: StudioActivityItem[]): number {
  const ordered = activities
    .map((item, idx) => ({ item, idx }))
    .filter(({ item }) => item.lat != null && item.lon != null)
    .sort((a, b) => SLOT_ORDER[a.item.slot] - SLOT_ORDER[b.item.slot] || a.idx - b.idx);
  let total = 0;
  for (let i = 0; i < ordered.length - 1; i += 1) {
    const p = ordered[i].item;
    const n = ordered[i + 1].item;
    total += estimateLegMinutes(haversineKm(p.lat!, p.lon!, n.lat!, n.lon!));
  }
  return total;
}

export function recalculateTripStudioLocal(req: TripStudioRecalcRequest): TripStudioRecalcResponse {
  const dailyTotals: Record<string, number> = {};
  const dailyTransit: Record<string, number> = {};
  const conflicts: StudioConflictAlert[] = [];
  let totalCost = 0;

  for (const day of req.days) {
    const key = String(day.day_number);
    const daySum = Math.round(day.activities.reduce((acc, a) => acc + a.cost_ils, 0) * 100) / 100;
    dailyTotals[key] = daySum;
    dailyTransit[key] = estimateDayTransitMinutes(day.activities);
    totalCost += daySum;

    if (req.shabbat_observant) {
      for (const item of day.activities) {
        if (!item.requires_transport_or_ticket) continue;
        const friCut = day.weekday === "Fri" && (item.slot === "afternoon" || item.slot === "evening");
        const satDay = day.weekday === "Sat" && (item.slot === "morning" || item.slot === "afternoon");
        if (friCut || satDay) {
          const dayHe = day.weekday === "Fri" ? "יום שישי" : "שבת";
          conflicts.push({
            day_number: day.day_number,
            severity: "BLOCKER",
            code: "SHABBAT_CUTOFF",
            message_he: `התראה בשבת (${dayHe} ${STUDIO_SLOT_LABELS_HE[item.slot]}, ${day.date_str}): הפעילות '${item.title}' דורשת תחבורה או כרטיס בתשלום.`,
          });
        }
      }
    }

    if (day.activities.length > MAX_ACTIVITIES_PER_DAY) {
      conflicts.push({
        day_number: day.day_number,
        severity: "WARNING",
        code: "DAY_OVERLOADED",
        message_he: `יום ${day.day_number} (${day.date_str}) עמוס מדי: ${day.activities.length} פעילויות (מומלץ עד ${MAX_ACTIVITIES_PER_DAY}).`,
      });
    }
  }

  totalCost = Math.round(totalCost * 100) / 100;
  const budgetDelta = Math.round((totalCost - req.budget_cap_ils) * 100) / 100;
  if (budgetDelta > 0) {
    conflicts.push({
      day_number: 0,
      severity: "WARNING",
      code: "BUDGET_OVERRUN",
      message_he: `חריגה מהתקציב: עלות הטיול ₪${Math.round(totalCost).toLocaleString("en-US")} גבוהה מתקרת ₪${Math.round(req.budget_cap_ils).toLocaleString("en-US")}.`,
    });
  }

  return {
    total_cost_ils: totalCost,
    budget_delta_ils: budgetDelta,
    daily_totals_ils: dailyTotals,
    daily_transit_minutes: dailyTransit,
    conflicts,
    is_valid: !conflicts.some((c) => c.severity === "BLOCKER"),
  };
}

export function cloneStudioDays(days: StudioDayPlan[]): StudioDayPlan[] {
  return days.map((d) => ({ ...d, activities: d.activities.map((a) => ({ ...a })) }));
}

export function moveActivityInDays(
  days: StudioDayPlan[],
  activityId: string,
  fromDay: number,
  toDay: number,
  toSlot?: StudioSlot,
  toIndex?: number
): StudioDayPlan[] | null {
  const draft = cloneStudioDays(days);
  const src = draft.find((d) => d.day_number === fromDay);
  const dst = draft.find((d) => d.day_number === toDay);
  if (!src || !dst) return null;
  const idx = src.activities.findIndex((a) => a.id === activityId);
  if (idx === -1) return null;
  const [moved] = src.activities.splice(idx, 1);
  if (toSlot) moved.slot = toSlot;
  const pos = toIndex != null ? Math.max(0, Math.min(toIndex, dst.activities.length)) : dst.activities.length;
  dst.activities.splice(pos, 0, moved);
  return draft;
}

export function nudgeActivityInDays(
  days: StudioDayPlan[],
  dayNumber: number,
  activityId: string,
  dir: "up" | "down"
): StudioDayPlan[] | null {
  const draft = cloneStudioDays(days);
  const day = draft.find((d) => d.day_number === dayNumber);
  if (!day) return null;
  const idx = day.activities.findIndex((a) => a.id === activityId);
  const next = dir === "up" ? idx - 1 : idx + 1;
  if (idx === -1 || next < 0 || next >= day.activities.length) return null;
  const [item] = day.activities.splice(idx, 1);
  day.activities.splice(next, 0, item);
  return draft;
}

export function changeActivitySlotInDays(
  days: StudioDayPlan[],
  dayNumber: number,
  activityId: string,
  slot: StudioSlot
): StudioDayPlan[] | null {
  const draft = cloneStudioDays(days);
  const item = draft.find((d) => d.day_number === dayNumber)?.activities.find((a) => a.id === activityId);
  if (!item || item.slot === slot) return null;
  item.slot = slot;
  return draft;
}
