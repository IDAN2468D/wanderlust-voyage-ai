"use client";

import React, { useCallback, useState } from "react";
import {
  AlertTriangle, Armchair, CheckCircle2, Loader2, PlugZap, Ruler, Search, Sun, Wifi, WifiOff,
} from "lucide-react";
import {
  FLIGHT_DIRECTION_OPTIONS, SEAT_PRIORITY_OPTIONS, SeatAdvisorResponseSchema,
  type FlightDirection, type SeatAdvisorResponse, type SeatPriority,
} from "@/lib/schemas/aircraftSeatSchemas";

export interface AircraftSeatCardProps {
  defaultFlight?: string;
  defaultPriority?: SeatPriority;
  defaultDirection?: FlightDirection;
}

export const AircraftSeatCard: React.FC<AircraftSeatCardProps> = ({
  defaultFlight = "LY001",
  defaultPriority = "quiet_sleep",
  defaultDirection = "westbound_europe_us",
}) => {
  const [query, setQuery] = useState(defaultFlight);
  const [priority, setPriority] = useState<SeatPriority>(defaultPriority);
  const [direction, setDirection] = useState<FlightDirection>(defaultDirection);
  const [result, setResult] = useState<SeatAdvisorResponse | null>(null);
  const [stageLog, setStageLog] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const runAdvisor = useCallback(
    async (flight: string, prio: SeatPriority, dir: FlightDirection) => {
      const cleaned = flight.trim();
      if (cleaned.length < 2) {
        setErrorMsg("יש להזין מספר טיסה או דגם מטוס (לפחות 2 תווים)");
        return;
      }
      setLoading(true);
      setErrorMsg(null);
      setStageLog(`[STAGE: AIRCRAFT_SEATS] מנתח צי עבור ${cleaned}...`);
      try {
        const res = await fetch("/api/flights/seat-advisor", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ aircraft_or_flight: cleaned, priority: prio, direction: dir }),
        });
        const json = await res.json();
        if (!res.ok) throw new Error(json.detail || "לא ניתן לנתח מושבים כרגע");
        const parsed = SeatAdvisorResponseSchema.safeParse(json);
        if (!parsed.success) throw new Error("תגובת שרת לא תקינה");
        setResult(parsed.data);
        setStageLog(`[STAGE: AIRCRAFT_SEATS] ${parsed.data.aircraft_model}`);
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : "שגיאה בניתוח מושבים");
        setStageLog(null);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void runAdvisor(query, priority, direction);
  };

  return (
    <section dir="rtl" className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 border border-hairline bg-[#FAF8F5] dark:bg-[#0B0F17] text-[#0B0F17] dark:text-[#FAF8F5]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25 shrink-0">
            <Armchair className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-serif font-bold text-sm sm:text-base flex flex-wrap items-center gap-2">
              <span>יועץ מושבים ומטוסים חכם</span>
              <span dir="ltr" className="tabular-nums text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-800 dark:text-emerald-200 border border-emerald-500/25 font-sans font-semibold">Agent #58</span>
            </h3>
            <p className="text-xs text-ink-muted">המלצות שורות לבחירה/הימנעות, צד שמש, Wi-Fi ושקעי טעינה</p>
          </div>
        </div>
        {stageLog && (
          <span dir="ltr" className="tabular-nums text-[11px] font-mono px-2.5 py-1 rounded-lg bg-elevated/80 border border-hairline text-ink-muted">{stageLog}</span>
        )}
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        <div className="flex flex-wrap gap-2">
          <input
            type="text" value={query} onChange={(e) => setQuery(e.target.value)}
            placeholder="LY001 / W6 / FR / 787-9 / A321neo" dir="ltr"
            className="flex-1 min-w-[180px] px-3 py-2 rounded-xl border border-hairline bg-white/80 dark:bg-white/5 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
          />
          <select value={direction} onChange={(e) => setDirection(e.target.value as FlightDirection)} className="px-3 py-2 rounded-xl border border-hairline bg-white/80 dark:bg-[#111827] text-xs font-medium">
            {FLIGHT_DIRECTION_OPTIONS.map((opt) => (<option key={opt.value} value={opt.value}>{opt.labelHe}</option>))}
          </select>
          <button
            type="submit" disabled={loading}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold bg-[#0B0F17] text-[#FAF8F5] dark:bg-[#FAF8F5] dark:text-[#0B0F17] disabled:opacity-60 transition"
          >
            {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
            <span>נתח מושבים</span>
          </button>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {SEAT_PRIORITY_OPTIONS.map((opt) => (
            <button
              key={opt.value} type="button"
              onClick={() => { setPriority(opt.value); if (result) void runAdvisor(query, opt.value, direction); }}
              className={`px-3 py-1 rounded-full text-[11px] font-semibold border transition ${
                priority === opt.value ? "bg-emerald-600 text-white border-emerald-600" : "border-hairline text-ink-muted hover:text-ink"
              }`}
            >
              {opt.labelHe}
            </button>
          ))}
        </div>
      </form>

      {errorMsg && (
        <div className="flex items-center gap-2 text-xs text-rose-700 dark:text-rose-300 bg-rose-500/10 border border-rose-500/25 rounded-xl px-3 py-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span dir="ltr" className="tabular-nums font-bold px-2.5 py-1 rounded-lg bg-elevated border border-hairline">{result.aircraft_model}</span>
            <span dir="ltr" className="tabular-nums px-2.5 py-1 rounded-lg bg-elevated border border-hairline">Layout {result.cabin_layout}</span>
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-elevated border border-hairline">
              {result.has_wifi ? <Wifi className="w-3.5 h-3.5 text-emerald-600" /> : <WifiOff className="w-3.5 h-3.5 text-ink-muted" />}
              {result.has_wifi ? "Wi-Fi זמין" : "ללא Wi-Fi"}
            </span>
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-elevated border border-hairline">
              <PlugZap className="w-3.5 h-3.5 text-amber-600" />{result.power_outlets}
            </span>
            {result.seat_pitch_label && (
              <span dir="ltr" className="tabular-nums inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-elevated border border-hairline">
                <Ruler className="w-3.5 h-3.5" />{result.seat_pitch_label}
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="space-y-2">
              <h4 className="text-xs font-bold text-emerald-700 dark:text-emerald-300 flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" /> מומלץ לבחירה (BEST_PICK)
              </h4>
              {result.best_seats.map((s) => (
                <div key={s.rows_label} className="rounded-xl p-2.5 border border-emerald-500/30 bg-emerald-500/10 text-xs space-y-0.5">
                  <div dir="ltr" className="tabular-nums font-bold text-emerald-900 dark:text-emerald-200">{s.rows_label}</div>
                  <p className="text-ink-muted leading-relaxed">{s.reason_he}</p>
                </div>
              ))}
            </div>
            <div className="space-y-2">
              <h4 className="text-xs font-bold text-rose-700 dark:text-rose-300 flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" /> שורות להימנע מהן (AVOID)
              </h4>
              {result.avoid_seats.map((s) => (
                <div key={s.rows_label} className="rounded-xl p-2.5 border border-rose-500/30 bg-rose-500/10 text-xs space-y-0.5">
                  <div dir="ltr" className="tabular-nums font-bold text-rose-900 dark:text-rose-200">{s.rows_label}</div>
                  <p className="text-ink-muted leading-relaxed">{s.reason_he}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="flex items-start gap-2 rounded-xl p-3 bg-amber-500/10 border border-amber-500/25 text-xs">
            <Sun className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <span>{result.recommended_side_he}</span>
          </div>
          <p className="text-[11px] text-ink-subtle border-t border-hairline pt-2.5">{result.disclaimer_he}</p>
        </div>
      )}
    </section>
  );
};
