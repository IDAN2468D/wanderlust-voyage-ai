"use client";

import React from "react";
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Clock, GripVertical } from "lucide-react";
import {
  formatStudioCurrency,
  STUDIO_SLOT_LABELS_HE,
  STUDIO_WEEKDAY_LABELS_HE,
  type StudioCurrency,
  type StudioDayPlan,
  type StudioSlot,
} from "@/lib/schemas/tripStudioSchemas";

const SLOTS: StudioSlot[] = ["morning", "afternoon", "evening"];

export interface TripStudioDayColumnProps {
  day: StudioDayPlan;
  dayIdx: number;
  totalDays: number;
  dayTotalIls: number;
  dayTransitMinutes: number;
  currency: StudioCurrency;
  isDragOver: boolean;
  onDragStart: (e: React.DragEvent, activityId: string, fromDay: number) => void;
  onDragOver: (e: React.DragEvent, dayNumber: number) => void;
  onDrop: (e: React.DragEvent, toDay: number) => void;
  onDragEnd: () => void;
  onNudge: (dayNumber: number, activityId: string, dir: "up" | "down") => void;
  onMoveDayOffset: (activityId: string, fromDay: number, delta: -1 | 1) => void;
  onChangeSlot: (dayNumber: number, activityId: string, slot: StudioSlot) => void;
}

export const TripStudioDayColumn: React.FC<TripStudioDayColumnProps> = ({
  day, dayIdx, totalDays, dayTotalIls, dayTransitMinutes, currency, isDragOver,
  onDragStart, onDragOver, onDrop, onDragEnd, onNudge, onMoveDayOffset, onChangeSlot,
}) => {
  const onKeyDown = (e: React.KeyboardEvent, activityId: string) => {
    if (e.key === "ArrowUp") { e.preventDefault(); onNudge(day.day_number, activityId, "up"); }
    else if (e.key === "ArrowDown") { e.preventDefault(); onNudge(day.day_number, activityId, "down"); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); onMoveDayOffset(activityId, day.day_number, 1); }
    else if (e.key === "ArrowRight") { e.preventDefault(); onMoveDayOffset(activityId, day.day_number, -1); }
  };

  return (
    <div
      onDragOver={(e) => onDragOver(e, day.day_number)}
      onDrop={(e) => onDrop(e, day.day_number)}
      className={`rounded-2xl p-3 border transition flex flex-col gap-2 min-h-[180px] ${
        isDragOver ? "border-brand bg-brand-soft/40 ring-2 ring-brand/30" : "border-hairline bg-elevated/70"
      }`}
    >
      <div className="flex items-start justify-between gap-2 pb-2 border-b border-hairline">
        <div>
          <div className="text-xs font-bold text-ink">
            יום {day.day_number} • {STUDIO_WEEKDAY_LABELS_HE[day.weekday]}
          </div>
          <div dir="ltr" className="text-[10px] text-ink-muted tabular-nums font-mono">{day.date_str}</div>
        </div>
        <div className="flex flex-col items-end gap-0.5 text-[10px]">
          <span dir="ltr" className="tabular-nums font-mono font-bold text-ink">
            {formatStudioCurrency(dayTotalIls, currency)}
          </span>
          <span dir="ltr" className="tabular-nums font-mono text-ink-muted flex items-center gap-0.5">
            <Clock className="w-3 h-3" />
            {dayTransitMinutes} min
          </span>
        </div>
      </div>

      {day.activities.length === 0 ? (
        <div className="flex-1 rounded-xl border border-dashed border-hairline flex items-center justify-center p-4 text-[11px] text-ink-subtle">
          גרור פעילות לכאן
        </div>
      ) : (
        <div className="space-y-2">
          {day.activities.map((act, actIdx) => (
            <article
              key={act.id}
              draggable
              tabIndex={0}
              onDragStart={(e) => onDragStart(e, act.id, day.day_number)}
              onDragEnd={onDragEnd}
              onKeyDown={(e) => onKeyDown(e, act.id)}
              aria-label={`${act.title}, יום ${day.day_number}, ${STUDIO_SLOT_LABELS_HE[act.slot]}`}
              className="rounded-xl p-2.5 bg-white dark:bg-[#111827] border border-hairline shadow-xs cursor-grab active:cursor-grabbing space-y-2 focus:outline-none focus:ring-2 focus:ring-brand/40"
            >
              <div className="flex items-start justify-between gap-1.5">
                <div className="flex items-start gap-1.5 min-w-0">
                  <GripVertical className="w-3.5 h-3.5 text-ink-subtle shrink-0 mt-0.5" />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-ink leading-snug break-words">{act.title}</p>
                    {act.requires_transport_or_ticket && (
                      <span className="text-[10px] text-amber-700 dark:text-amber-300">כרטיס / נסיעה</span>
                    )}
                  </div>
                </div>
                <span
                  dir="ltr"
                  className="shrink-0 text-[11px] font-mono tabular-nums font-bold px-1.5 py-0.5 rounded-md bg-elevated border border-hairline"
                >
                  {formatStudioCurrency(act.cost_ils, currency)}
                </span>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-1">
                <select
                  aria-label="בחירת חלון זמן"
                  value={act.slot}
                  onChange={(e) => onChangeSlot(day.day_number, act.id, e.target.value as StudioSlot)}
                  className="text-[10px] px-1.5 py-1 rounded-lg bg-elevated border border-hairline text-ink"
                >
                  {SLOTS.map((slot) => (
                    <option key={slot} value={slot}>{STUDIO_SLOT_LABELS_HE[slot]}</option>
                  ))}
                </select>
                <div className="flex items-center gap-0.5">
                  <button type="button" aria-label="העלה פעילות" disabled={actIdx === 0}
                    onClick={() => onNudge(day.day_number, act.id, "up")} className="p-1 rounded-md border border-hairline disabled:opacity-30">
                    <ArrowUp className="w-3 h-3" />
                  </button>
                  <button type="button" aria-label="הורד פעילות" disabled={actIdx === day.activities.length - 1}
                    onClick={() => onNudge(day.day_number, act.id, "down")} className="p-1 rounded-md border border-hairline disabled:opacity-30">
                    <ArrowDown className="w-3 h-3" />
                  </button>
                  <button type="button" aria-label="ליום הקודם" disabled={dayIdx === 0}
                    onClick={() => onMoveDayOffset(act.id, day.day_number, -1)} className="p-1 rounded-md border border-hairline disabled:opacity-30">
                    <ArrowRight className="w-3 h-3" />
                  </button>
                  <button type="button" aria-label="ליום הבא" disabled={dayIdx === totalDays - 1}
                    onClick={() => onMoveDayOffset(act.id, day.day_number, 1)} className="p-1 rounded-md border border-hairline disabled:opacity-30">
                    <ArrowLeft className="w-3 h-3" />
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
