"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, Clock, Coffee, Download, Loader2, Moon, Sun } from "lucide-react";
import {
  CHRONOTYPE_OPTIONS, CircadianPlanResponseSchema, DIRECTION_LABELS_HE, toDDMMYYYY,
  type Chronotype, type CircadianPlanResponse,
} from "@/lib/schemas/circadianSchemas";

export interface CircadianPacerTimelineProps {
  destinationCity: string;
  departureDate?: string | null;
  arrivalLocalHour?: number;
  originTz?: string;
}

export const CircadianPacerTimeline: React.FC<CircadianPacerTimelineProps> = ({
  destinationCity, departureDate, arrivalLocalHour = 10, originTz = "Asia/Jerusalem",
}) => {
  const [chronotype, setChronotype] = useState<Chronotype>("balanced");
  const [plan, setPlan] = useState<CircadianPlanResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const dateDmy = toDDMMYYYY(departureDate);

  const buildPayload = useCallback((selected: Chronotype) => ({
    origin_tz: originTz,
    destination_city: destinationCity.trim().slice(0, 80),
    departure_date: dateDmy,
    arrival_local_hour: arrivalLocalHour,
    chronotype: selected,
  }), [arrivalLocalHour, dateDmy, destinationCity, originTz]);

  const fetchPlan = useCallback(async (selected: Chronotype) => {
    if (!destinationCity || destinationCity.trim().length < 2) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch("/api/wellness/jet-lag-plan", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload(selected)),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || "לא ניתן לחשב לוח זמנים כרגע");
      const parsed = CircadianPlanResponseSchema.safeParse(json);
      if (!parsed.success) throw new Error("תגובת שרת לא תקינה");
      setPlan(parsed.data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "שגיאה בחישוב שעון ביולוגי");
    } finally {
      setLoading(false);
    }
  }, [buildPayload, destinationCity]);

  useEffect(() => { void fetchPlan(chronotype); }, [chronotype, fetchPlan]);

  const handleDownloadIcs = async () => {
    if (!plan || exporting) return;
    setExporting(true);
    setErrorMsg(null);
    try {
      const res = await fetch("/api/wellness/jet-lag-plan/ics", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload(chronotype)),
      });
      if (!res.ok) throw new Error("ייצוא קובץ היומן (.ics) נכשל");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `jet-lag-${destinationCity.toLowerCase().replace(/[^a-z0-9_-]+/g, "-") || "trip"}.ics`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "שגיאה בהורדת קובץ היומן");
    } finally {
      setExporting(false);
    }
  };

  const sign = plan && plan.tz_delta_hours > 0 ? "+" : "";

  return (
    <section
      dir="rtl"
      className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 border border-hairline bg-[#FAF8F5] dark:bg-[#0B0F17] text-[#0B0F17] dark:text-[#FAF8F5]"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/25 shrink-0">
            <Clock className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-serif font-bold text-sm sm:text-base flex flex-wrap items-center gap-2">
              <span>קצבן ג&apos;ט-לג ושעון ביולוגי</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-800 dark:text-amber-200 border border-amber-500/25 font-sans font-semibold">
                Agent #50
              </span>
            </h3>
            {plan && (
              <p className="text-xs text-ink-muted">
                {DIRECTION_LABELS_HE[plan.direction]} • פער{" "}
                <span dir="ltr" className="tabular-nums font-semibold">{sign}{plan.tz_delta_hours.toFixed(1)}h</span>{" "}
                • הסתגלות משוערת:{" "}
                <span className="tabular-nums font-semibold">{plan.estimated_adaptation_days}</span> ימים
              </p>
            )}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-xl border border-hairline p-0.5 bg-elevated/60">
            {CHRONOTYPE_OPTIONS.map((opt) => (
              <button
                key={opt.value} type="button" onClick={() => setChronotype(opt.value)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition ${
                  chronotype === opt.value
                    ? "bg-[#0B0F17] text-[#FAF8F5] dark:bg-[#FAF8F5] dark:text-[#0B0F17]"
                    : "text-ink-muted hover:text-ink"
                }`}
              >
                {opt.labelHe}
              </button>
            ))}
          </div>
          <button
            type="button" disabled={!plan || exporting} onClick={handleDownloadIcs}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border border-amber-500/35 bg-amber-500/10 text-amber-800 dark:text-amber-200 hover:bg-amber-500/20 disabled:opacity-50 transition"
          >
            {exporting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
            <span>ייצוא ליומן (.ics)</span>
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="flex items-center gap-2 text-xs text-rose-700 dark:text-rose-300 bg-rose-500/10 border border-rose-500/25 rounded-xl px-3 py-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {loading && !plan ? (
        <div className="flex items-center justify-center gap-2 py-8 text-xs text-ink-muted">
          <Loader2 className="w-4 h-4 animate-spin" />
          <span>מחשב חלונות אור, קפאין ושינה...</span>
        </div>
      ) : plan ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {plan.windows.map((win) => (
              <div key={win.date_str} className="rounded-2xl border border-hairline bg-elevated/40 p-3 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold">{win.day_label_he}</span>
                  <span dir="ltr" className="text-[11px] text-ink-muted tabular-nums">{win.date_str}</span>
                </div>
                <div className="space-y-1.5 text-[11px]">
                  <div className="flex items-center justify-between rounded-lg px-2 py-1 bg-amber-500/15 text-amber-900 dark:text-amber-200">
                    <span className="inline-flex items-center gap-1"><Sun className="w-3.5 h-3.5" /> אור יום</span>
                    <span dir="ltr" className="tabular-nums font-semibold">{win.seek_light_window}</span>
                  </div>
                  <div className="flex items-center justify-between rounded-lg px-2 py-1 bg-orange-500/15 text-orange-900 dark:text-orange-200">
                    <span className="inline-flex items-center gap-1"><Coffee className="w-3.5 h-3.5" /> עצירת קפאין</span>
                    <span dir="ltr" className="tabular-nums font-semibold">{win.caffeine_cutoff_local}</span>
                  </div>
                  <div className="flex items-center justify-between rounded-lg px-2 py-1 bg-indigo-500/15 text-indigo-900 dark:text-indigo-200">
                    <span className="inline-flex items-center gap-1"><Moon className="w-3.5 h-3.5" /> יעד שינה</span>
                    <span dir="ltr" className="tabular-nums font-semibold">{win.target_sleep_local}</span>
                  </div>
                </div>
                <p className="text-[11px] leading-relaxed text-ink-muted">{win.itinerary_pacing_tip_he}</p>
              </div>
            ))}
          </div>
          <ul className="space-y-1 text-xs text-ink-muted list-disc list-inside">
            {plan.day1_day2_rules_he.map((rule, i) => (<li key={i}>{rule}</li>))}
          </ul>
          <p className="text-[11px] text-ink-subtle border-t border-hairline pt-2.5">{plan.wellness_disclaimer_he}</p>
        </>
      ) : null}
    </section>
  );
};
