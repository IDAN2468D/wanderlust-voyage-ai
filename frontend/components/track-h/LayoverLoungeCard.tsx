"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Armchair, CheckCircle2, Clock, Lock, Luggage, Moon, RefreshCw, ShieldCheck, ShowerHead, ShoppingBag } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { HUB_CODES, SUPPORTED_CARD_PROGRAMS, type CurrencyCode, type LayoverOptimizeResponse } from "@/lib/validators/layoverSchemas";

export interface LayoverLoungeCardProps {
  initialAirport?: string;
  initialLayoverHours?: number;
  travelDate?: string;
  initialCurrency?: CurrencyCode;
}

const CURRENCIES: CurrencyCode[] = ["ILS", "USD", "EUR"];

export const LayoverLoungeCard: React.FC<LayoverLoungeCardProps> = ({
  initialAirport = "TLV",
  initialLayoverHours = 3.0,
  travelDate,
  initialCurrency = "ILS",
}) => {
  const { dir, t } = useLocale();
  const isHe = dir === "rtl";
  const [airport, setAirport] = useState(initialAirport.toUpperCase());
  const [hours, setHours] = useState(initialLayoverHours);
  const [cards, setCards] = useState<string[]>(["amex_platinum", "priority_pass"]);
  const [currency, setCurrency] = useState<CurrencyCode>(initialCurrency);
  const [data, setData] = useState<LayoverOptimizeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const toggleCard = (slug: string) =>
    setCards((prev) => (prev.includes(slug) ? prev.filter((c) => c !== slug) : [...prev, slug]));

  const runOptimize = useCallback(async () => {
    setLoading(true);
    setErr(null);
    try {
      const res = await fetch("/api/layover", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          airport_code: airport, layover_hours: hours, card_programs: cards,
          travel_date: travelDate || undefined, currency, language: isHe ? "he" : "en",
        }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || "Optimization failed");
      setData(json as LayoverOptimizeResponse);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : t("שגיאה בחישוב טרקלינים וקונקשן", "Layover calculation failed"));
    } finally { setLoading(false); }
  }, [airport, hours, cards, travelDate, currency, isHe, t]);

  useEffect(() => { runOptimize(); }, [runOptimize]);

  const isGo = data?.verdict === "safe_city_excursion";
  const gaugePct = data ? Math.min(100, Math.round((data.net_city_minutes / Math.max(1, data.layover_minutes)) * 100)) : 0;

  return (
    <section className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 bg-[#FAF8F5] dark:bg-[#0B0F17]" dir={dir}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/25 shrink-0">
            <Armchair className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">{t("מחשבון קונקשן וטרקליני כרטיס אשראי", "Smart Layover & Lounge Navigator")}</h3>
            <p className="text-xs text-ink-muted flex items-center gap-1"><Lock className="w-3 h-3 shrink-0" />{t("שמות דרגת כרטיס בלבד — לא נשמרים מספרי כרטיס", "Card tier names only — never stores card numbers")}</p>
          </div>
        </div>
        <div className="flex items-center gap-1 rounded-xl bg-elevated p-1 border border-hairline">
          {CURRENCIES.map((c) => (
            <button key={c} type="button" onClick={() => setCurrency(c)} dir="ltr"
              className={`min-h-[34px] px-2.5 rounded-lg text-[11px] font-bold transition tabular-nums ${currency === c ? "bg-brand text-white dark:text-slate-950" : "text-ink-muted hover:bg-surface"}`}>
              {c === "ILS" ? "₪ ILS" : c === "USD" ? "$ USD" : "€ EUR"}
            </button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-end gap-3">
        <label className="space-y-1 text-[11px] text-ink-muted">
          <span className="block">{t("שדה תעופה (IATA)", "Airport Hub (IATA)")}</span>
          <select dir="ltr" value={airport} onChange={(e) => setAirport(e.target.value)}
            className="min-h-[38px] px-3 rounded-xl bg-elevated border border-hairline-strong text-ink text-xs font-mono font-bold">
            {HUB_CODES.map((code) => <option key={code} value={code}>{code}</option>)}
          </select>
        </label>
        <label className="space-y-1 text-[11px] text-ink-muted min-w-[160px] flex-1">
          <span className="flex justify-between">
            <span>{t("משך המתנה בקונקשן", "Layover Duration")}</span>
            <strong dir="ltr" className="text-ink font-mono tabular-nums">{hours.toFixed(1)}h</strong>
          </span>
          <input type="range" min={1} max={16} step={0.5} value={hours} onChange={(e) => setHours(parseFloat(e.target.value))} className="w-full accent-amber-600" />
        </label>
        <button type="button" onClick={runOptimize} disabled={loading}
          className="min-h-[38px] px-3.5 rounded-xl bg-elevated hover:bg-brand-soft border border-hairline-strong text-xs font-semibold text-ink flex items-center gap-1.5">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />{t("עדכן", "Update")}
        </button>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {SUPPORTED_CARD_PROGRAMS.map((p) => {
          const active = cards.includes(p.slug);
          return (
            <button key={p.slug} type="button" onClick={() => toggleCard(p.slug)}
              className={`min-h-[32px] px-2.5 py-1 rounded-full text-[11px] font-semibold border transition ${active ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-700 dark:text-emerald-300" : "bg-elevated border-hairline text-ink-muted hover:border-hairline-strong"}`}>
              {active ? "✓ " : ""}{isHe ? p.labelHe : p.labelEn}
            </button>
          );
        })}
      </div>

      {err && <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-700 dark:text-rose-300">{err}</div>}

      {data && (
        <div className="space-y-3">
          <div className={`p-3.5 rounded-2xl border space-y-2 ${isGo ? "bg-emerald-500/10 border-emerald-500/30" : "bg-amber-500/10 border-amber-500/30"}`}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className={`font-bold text-xs sm:text-sm flex items-center gap-1.5 ${isGo ? "text-emerald-700 dark:text-emerald-300" : "text-amber-800 dark:text-amber-300"}`}>
                <ShieldCheck className="w-4 h-4 shrink-0" />{isHe ? data.verdict_label_he : data.verdict_label_en}
              </span>
              <span dir="ltr" className="text-[11px] font-mono tabular-nums text-ink">
                {data.airport_code} • {data.date_formatted} • {isHe ? "חזרה:" : "Cutoff:"} <strong>{data.return_cutoff_hhmm}</strong>
              </span>
            </div>
            <div className="h-2 w-full rounded-full bg-elevated overflow-hidden border border-hairline">
              <div className={`h-full transition-all ${isGo ? "bg-emerald-500" : "bg-amber-500"}`} style={{ width: `${Math.max(12, gaugePct)}%` }} />
            </div>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-ink-muted tabular-nums">
              <span>{t("זמן נטו בעיר", "Net city time")}: <strong className="text-ink">{data.net_city_hours.toFixed(1)}h</strong></span>
              <span>{t("מעבר טרמינלים", "Transfer")}: <strong className="text-ink">{data.terminal_transfer.estimated_minutes}m</strong></span>
              <span className="flex items-center gap-1"><Luggage className="w-3 h-3" />{isHe ? data.luggage_storage_he : data.luggage_storage_en}</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {data.lounges.map((l) => (
              <div key={l.id} className={`p-3 rounded-2xl border space-y-1.5 ${l.eligible ? "bg-emerald-500/5 border-emerald-500/30" : "bg-elevated border-hairline"}`}>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-bold text-xs text-ink flex items-center gap-1">
                      {l.eligible && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />}<span>{l.name}</span>
                    </div>
                    <div className="text-[10px] text-ink-subtle" dir="ltr">{l.terminal} • {l.opening_hours} • {l.walk_minutes_from_gate}m walk</div>
                  </div>
                  <span dir="ltr" className="text-xs font-extrabold text-brand tabular-nums shrink-0">{l.guest_fee.display_formatted}</span>
                </div>
                <p className="text-[11px] text-ink-muted">{isHe ? l.entry_rule_he : l.entry_rule_en}</p>
                <div className="flex flex-wrap gap-1.5 text-[10px] text-ink-muted">
                  {l.has_showers && <span className="px-2 py-0.5 rounded-full bg-surface border border-hairline flex items-center gap-1"><ShowerHead className="w-3 h-3" />{t("מקלחות", "Showers")}</span>}
                  {l.has_sleep_pods && <span className="px-2 py-0.5 rounded-full bg-surface border border-hairline flex items-center gap-1"><Moon className="w-3 h-3" />{t("תאי שינה", "Pods")}</span>}
                  {l.kosher_friendly && <span className="px-2 py-0.5 rounded-full bg-sky-500/10 text-sky-700 dark:text-sky-300 border border-sky-500/25">{t("כשר", "Kosher")}</span>}
                </div>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-2 text-[11px]">
            {data.duty_free_tips.map((tip, i) => (
              <div key={i} className={`flex-1 min-w-[200px] p-2.5 rounded-xl border flex items-start gap-1.5 ${tip.verdict === "worthwhile" ? "bg-emerald-500/5 border-emerald-500/25" : "bg-rose-500/5 border-rose-500/25"}`}>
                <ShoppingBag className="w-3.5 h-3.5 shrink-0 mt-0.5 text-ink-muted" />
                <div><strong>{isHe ? tip.category_he : tip.category_en}:</strong> {isHe ? tip.note_he : tip.note_en}</div>
              </div>
            ))}
          </div>

          <div className="space-y-1">
            {data.micro_itinerary.slice(0, 5).map((s, i) => (
              <div key={i} className="flex items-center gap-2 text-[11px] text-ink-muted">
                <Clock className="w-3 h-3 shrink-0 text-brand" />
                <span dir="ltr" className="font-mono font-bold text-ink tabular-nums w-[88px] shrink-0">{s.start_time}-{s.end_time}</span>
                <span className="text-ink font-semibold">{isHe ? s.title_he : s.title_en}</span>
              </div>
            ))}
          </div>
          <p className="text-[10px] text-ink-subtle">{isHe ? data.disclaimer_he : data.disclaimer_en}</p>
        </div>
      )}
    </section>
  );
};
