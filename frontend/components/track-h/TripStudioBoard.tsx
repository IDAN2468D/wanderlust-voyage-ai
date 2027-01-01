"use client";

import React, { useState } from "react";
import { AlertTriangle, ShieldAlert, Undo2 } from "lucide-react";
import {
  formatStudioCurrency,
  formatStudioSignedDelta,
  type StudioCurrency,
  type StudioDayPlan,
} from "@/lib/schemas/tripStudioSchemas";
import { useTripStudioDnd } from "@/hooks/useTripStudioDnd";
import { TripStudioDayColumn } from "@/components/track-h/TripStudioDayColumn";

export interface TripStudioBoardProps {
  initialDays: StudioDayPlan[];
  budgetCapIls?: number;
  initialShabbatObservant?: boolean;
  tripTitle?: string;
}

const CURRENCIES: StudioCurrency[] = ["ILS", "USD", "EUR"];

export const TripStudioBoard: React.FC<TripStudioBoardProps> = ({
  initialDays,
  budgetCapIls = 10000,
  initialShabbatObservant = false,
  tripTitle = "סטודיו מסלול אינטראקטיבי",
}) => {
  const [currency, setCurrency] = useState<StudioCurrency>("ILS");
  const studio = useTripStudioDnd(initialDays, initialShabbatObservant, budgetCapIls);
  const { metrics } = studio;

  return (
    <section
      dir="rtl"
      className="rounded-3xl p-4 sm:p-6 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline shadow-sm space-y-4"
    >
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5">
          <h2 className="text-base sm:text-lg font-bold text-ink flex flex-wrap items-center gap-2">
            <span>{tripTitle}</span>
            <span className="text-[10px] px-2 py-0.5 rounded-full bg-brand-soft text-brand border border-brand/25 font-bold">
              Agent #59
            </span>
          </h2>
          <p className="text-[11px] text-ink-muted flex flex-wrap items-center gap-2">
            <span>גרור פעילויות או השתמש בחצי מקלדת וכפתורי הזזה לנייד</span>
            <span
              dir="ltr"
              className="px-1.5 py-0.5 rounded-md bg-elevated border border-hairline font-mono tabular-nums text-[10px]"
            >
              {studio.stageLabel}
              {studio.recalcMs > 0 ? ` • ${studio.recalcMs}ms` : ""}
              {studio.isSyncing ? " • ..." : ""}
            </span>
            {studio.usedFallback && (
              <span className="text-amber-700 dark:text-amber-300 font-semibold">חישוב מקומי</span>
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center rounded-xl border border-hairline bg-elevated p-0.5">
            {CURRENCIES.map((cur) => (
              <button
                key={cur}
                type="button"
                onClick={() => setCurrency(cur)}
                className={`px-2 py-1 rounded-lg text-[11px] font-bold transition ${
                  currency === cur ? "bg-brand text-white dark:text-slate-950" : "text-ink-muted"
                }`}
              >
                {cur === "ILS" ? "₪" : cur === "USD" ? "$" : "€"}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={studio.toggleShabbat}
            aria-pressed={studio.shabbatObservant}
            className={`min-h-[34px] px-3 rounded-xl text-[11px] font-bold border transition ${
              studio.shabbatObservant
                ? "bg-emerald-600/15 border-emerald-500/40 text-emerald-700 dark:text-emerald-300"
                : "bg-elevated border-hairline text-ink-muted"
            }`}
          >
            {studio.shabbatObservant ? "שומר שבת: פעיל" : "שומר שבת: כבוי"}
          </button>

          <button
            type="button"
            onClick={studio.undo}
            disabled={!studio.canUndo}
            className="min-h-[34px] px-3 rounded-xl border border-hairline bg-elevated text-ink text-[11px] font-bold flex items-center gap-1 disabled:opacity-40"
          >
            <Undo2 className="w-3.5 h-3.5" />
            <span>ביטול ({studio.historyCount})</span>
          </button>
        </div>
      </header>

      <div className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-2xl bg-elevated border border-hairline text-xs">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-ink-muted">
            סה&quot;כ טיול:{" "}
            <strong dir="ltr" className="tabular-nums font-mono text-ink">
              {formatStudioCurrency(metrics.total_cost_ils, currency)}
            </strong>
          </span>
          <span className="text-ink-muted">
            תקרה:{" "}
            <strong dir="ltr" className="tabular-nums font-mono text-ink">
              {formatStudioCurrency(budgetCapIls, currency)}
            </strong>
          </span>
          <span className={metrics.budget_delta_ils > 0 ? "text-rose-600 font-bold" : "text-emerald-600 font-bold"}>
            הפרש:{" "}
            <span dir="ltr" className="tabular-nums font-mono">
              {formatStudioSignedDelta(metrics.budget_delta_ils, currency)}
            </span>
          </span>
        </div>
        <span
          className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold ${
            metrics.is_valid
              ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
              : "bg-rose-500/15 text-rose-700 dark:text-rose-300"
          }`}
        >
          {metrics.is_valid ? 'לו"ז תקין' : "נדרש תיקון שבת"}
        </span>
      </div>

      {metrics.conflicts.length > 0 && (
        <ul className="space-y-1.5" role="alert">
          {metrics.conflicts.map((alert, idx) => (
            <li
              key={`${alert.code}-${alert.day_number}-${idx}`}
              className={`p-2.5 rounded-xl text-xs flex items-start gap-2 border ${
                alert.severity === "BLOCKER"
                  ? "bg-rose-500/10 border-rose-500/35 text-rose-700 dark:text-rose-300"
                  : "bg-amber-500/10 border-amber-500/35 text-amber-800 dark:text-amber-300"
              }`}
            >
              {alert.severity === "BLOCKER" ? (
                <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
              ) : (
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              )}
              <span>{alert.message_he}</span>
            </li>
          ))}
        </ul>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
        {studio.days.map((day, dayIdx) => (
          <TripStudioDayColumn
            key={day.day_number}
            day={day}
            dayIdx={dayIdx}
            totalDays={studio.days.length}
            dayTotalIls={metrics.daily_totals_ils[String(day.day_number)] ?? 0}
            dayTransitMinutes={metrics.daily_transit_minutes[String(day.day_number)] ?? 0}
            currency={currency}
            isDragOver={studio.dragOverDay === day.day_number}
            onDragStart={studio.onDragStart}
            onDragOver={studio.onDragOverDay}
            onDrop={studio.onDropOnDay}
            onDragEnd={studio.onDragEnd}
            onNudge={studio.nudgeActivity}
            onMoveDayOffset={studio.moveActivityByDayOffset}
            onChangeSlot={studio.changeActivitySlot}
          />
        ))}
      </div>
    </section>
  );
};
