"use client";

import React, { useMemo, useState } from "react";
import { ArrowRight, Leaf, Plane, RefreshCw, Route, TrainFront } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import {
  formatAmountFromIls,
  type InterCityLegOption,
  type MultiCityCurrency,
  type MultiCityOptimizationResponse,
  type TransitMode,
} from "@/lib/schemas/multiCitySchemas";

export interface MultiCityRouteCardProps {
  initialCities?: string[];
  startDate?: string;
  totalDays?: number;
  travelers?: number;
}

const CURRENCIES: MultiCityCurrency[] = ["ILS", "USD", "EUR"];
const DEFAULT_START = "15/06/2027";
const STRATEGY_LABEL: Record<string, { he: string; en: string }> = {
  open_jaw_rail: { he: "Open-Jaw + רכבת מהירה", en: "Open-Jaw + High-Speed Rail" },
  open_jaw_mixed: { he: "Open-Jaw משולב", en: "Open-Jaw Mixed" },
  round_trip_hub: { he: "הלוך-חזור מיעד מרכזי", en: "Round-Trip Hub" },
};

export const MultiCityRouteCard: React.FC<MultiCityRouteCardProps> = ({
  initialCities = ["Rome", "Florence", "Venice"],
  startDate = DEFAULT_START,
  totalDays = 9,
  travelers = 2,
}) => {
  const { dir, t } = useLocale();
  const isHe = dir === "rtl";
  const normalizedDate = /^\d{2}\/\d{2}\/\d{4}$/.test(startDate) ? startDate : DEFAULT_START;

  const [citiesText, setCitiesText] = useState(
    initialCities.length >= 2 ? initialCities.join(", ") : "Rome, Florence, Venice"
  );
  const [checkedBags, setCheckedBags] = useState(1);
  const [currency, setCurrency] = useState<MultiCityCurrency>("ILS");
  const [preferRail, setPreferRail] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<MultiCityOptimizationResponse | null>(null);
  const [selectedModes, setSelectedModes] = useState<Record<string, TransitMode>>({});

  const segments = useMemo(() => {
    if (!data) return [];
    const grouped = new Map<string, InterCityLegOption[]>();
    for (const leg of data.legs) {
      const key = `${leg.from_city}->${leg.to_city}`;
      grouped.set(key, [...(grouped.get(key) || []), leg]);
    }
    return Array.from(grouped.entries());
  }, [data]);

  const optimize = async () => {
    const cities = citiesText.split(/[,;/]|->|→/).map((c) => c.trim()).filter(Boolean).slice(0, 5);
    if (cities.length < 2) {
      setError(t("הזינו לפחות 2 ערים מופרדות בפסיק.", "Enter at least 2 comma-separated cities."));
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/routes/multi-city/optimize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          origin_iata: "TLV", cities, start_date: normalizedDate,
          total_days: Math.max(3, Math.min(30, totalDays)), travelers: Math.max(1, Math.min(10, travelers)),
          checked_bags: checkedBags, currency, prefer_rail: preferRail,
        }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || t("שגיאה בחישוב מסלול", "Optimization failed"));
      setData(json as MultiCityOptimizationResponse);
      setSelectedModes({});
    } catch (e) {
      setError(e instanceof Error ? e.message : t("השירות אינו זמין כרגע", "Service unavailable"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section
      dir={dir}
      className="rounded-3xl p-4 sm:p-6 bg-[#FAF8F5] dark:bg-[#0B0F17] text-ink border border-hairline shadow-sm space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-brand-soft text-brand border border-brand/25">
            <Route className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-serif font-bold text-sm sm:text-base">
              {t("אופטימיזציית Open-Jaw ורכבת מהירה מול טיסה", "Open-Jaw & Rail-vs-Flight Optimizer")}
            </h3>
            <p className="text-[11px] text-ink-muted">
              {t("השוואת זמן דלת-לדלת (+150 דק׳ טיסה / +25 דק׳ רכבת) ועמלות כבודה", "Door-to-door (+150m flight / +25m rail) & baggage math")}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1 rounded-xl bg-elevated p-1 border border-hairline" dir="ltr">
          {CURRENCIES.map((c) => (
            <button key={c} type="button" onClick={() => setCurrency(c)}
              className={`min-h-[34px] px-2.5 rounded-lg text-[11px] font-bold transition ${currency === c ? "bg-brand text-white dark:text-slate-950" : "text-ink-muted"}`}>
              {c === "ILS" ? "₪ ILS" : c === "USD" ? "$ USD" : "€ EUR"}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-12 gap-2.5 items-end">
        <label className="sm:col-span-6 space-y-1 text-[11px] text-ink-muted">
          <span>{t("ערים (2–5, מופרדות בפסיק)", "Cities (2–5, comma-separated)")}</span>
          <input type="text" value={citiesText} onChange={(e) => setCitiesText(e.target.value)}
            className="w-full min-h-[40px] px-3 rounded-xl bg-surface border border-hairline-strong text-xs text-ink" />
        </label>
        <label className="sm:col-span-2 space-y-1 text-[11px] text-ink-muted">
          <span>{t("מזוודות בטן", "Checked bags")}</span>
          <input type="number" min={0} max={10} dir="ltr" value={checkedBags}
            onChange={(e) => setCheckedBags(Math.max(0, Math.min(10, Number(e.target.value) || 0)))}
            className="w-full min-h-[40px] px-3 rounded-xl bg-surface border border-hairline-strong text-xs text-ink tabular-nums" />
        </label>
        <button type="button" onClick={() => setPreferRail((v) => !v)}
          className={`sm:col-span-2 min-h-[40px] px-2.5 rounded-xl border text-xs font-semibold flex items-center justify-center gap-1 ${preferRail ? "bg-emerald-500/15 border-emerald-500/35 text-emerald-700 dark:text-emerald-300" : "bg-surface border-hairline text-ink-muted"}`}>
          <TrainFront className="w-3.5 h-3.5" />{t("עדיפות לרכבת", "Prefer Rail")}
        </button>
        <button type="button" onClick={optimize} disabled={loading}
          className="sm:col-span-2 min-h-[40px] px-3 rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold flex items-center justify-center gap-1.5 disabled:opacity-60">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          {t("חשב מסלול", "Optimize")}
        </button>
      </div>

      {error && <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-700 dark:text-rose-300">{error}</div>}

      {data && (
        <div className="space-y-3 pt-1">
          <div className="p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-500/30 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="space-y-0.5">
              <div className="font-bold text-emerald-800 dark:text-emerald-200">
                {isHe ? STRATEGY_LABEL[data.recommended_strategy]?.he : STRATEGY_LABEL[data.recommended_strategy]?.en}
              </div>
              <div dir="ltr" className="font-mono text-[11px] tabular-nums flex flex-wrap items-center gap-1 text-ink">
                <span>TLV</span><ArrowRight className="w-3 h-3" />
                <span>{data.open_jaw_inbound_iata}</span>
                <span className="text-ink-muted">({data.ordered_cities.join(" → ")})</span>
                <span>{data.open_jaw_outbound_iata}</span><ArrowRight className="w-3 h-3" /><span>TLV</span>
              </div>
            </div>
            <div className="text-end" dir="ltr">
              <div className="text-sm font-black text-emerald-700 dark:text-emerald-300 tabular-nums">
                {data.savings_ils >= 0 ? "+" : ""}{formatAmountFromIls(data.savings_ils, currency, data.fx_rates)} {t("חיסכון", "saved")}
              </div>
              <div className="text-[10px] text-ink-muted inline-flex items-center gap-1 tabular-nums">
                <Leaf className="w-3 h-3" />{data.total_co2_saved_kg.toFixed(1)} kg CO₂ | {data.start_date} – {data.end_date}
              </div>
            </div>
          </div>

          <div className="space-y-2">
            {segments.map(([key, options]) => {
              const chosenMode = selectedModes[key] || options.find((o) => o.recommended)?.mode || options[0].mode;
              const active = options.find((o) => o.mode === chosenMode) || options[0];
              return (
                <div key={key} className="p-3 rounded-2xl bg-surface border border-hairline space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div dir="ltr" className="text-xs font-bold flex items-center gap-1.5">
                      <span>{active.from_city}</span><ArrowRight className="w-3.5 h-3.5 text-brand" /><span>{active.to_city}</span>
                      {active.depart_date_dmy && <span className="text-[10px] font-mono text-ink-muted tabular-nums">({active.depart_date_dmy})</span>}
                    </div>
                    <div className="flex items-center gap-1" dir="ltr">
                      {options.map((opt) => (
                        <button key={opt.mode} type="button"
                          onClick={() => setSelectedModes((prev) => ({ ...prev, [key]: opt.mode }))}
                          className={`min-h-[30px] px-2.5 rounded-lg border text-[11px] font-semibold inline-flex items-center gap-1 tabular-nums ${opt.mode === active.mode ? "bg-brand text-white dark:text-slate-950 border-brand" : "bg-elevated border-hairline text-ink-muted"}`}>
                          {opt.mode === "high_speed_rail" ? <TrainFront className="w-3 h-3" /> : <Plane className="w-3 h-3" />}
                          {opt.door_to_door_minutes}m · {formatAmountFromIls(opt.total_price_ils, currency, data.fx_rates)}
                        </button>
                      ))}
                    </div>
                  </div>
                  <p className="text-[11px] text-ink-muted">{active.operator} — {active.rationale_he}</p>
                </div>
              );
            })}
          </div>
          <p className="text-[10px] text-ink-muted">{t("הערכה אינפורמטיבית בלבד (ללא שמירת PII). מחירי רכבת וטיסה משתנים בזמן אמת.", "Informational estimate only (zero PII stored). Rail and flight fares fluctuate live.")}</p>
        </div>
      )}
    </section>
  );
};
