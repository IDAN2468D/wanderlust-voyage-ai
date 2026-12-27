"use client";

import React, { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, PieChart } from "lucide-react";
import { useCurrency } from "@/context/CurrencyContext";
import { useLocale } from "@/context/LocaleContext";

export interface BudgetSegmentInput {
  amount_usd: number;
  percentage: number;
}

export interface BentoBudgetRingProps {
  budgetStatus: string | null;
  totalEstimated: number | null;
  remainingBalance: number | null;
  flightCost: number | null;
  hotelCost: number | null;
  breakdown: Record<string, BudgetSegmentInput> | null;
  className?: string;
}

interface Seg { key: string; he: string; en: string; color: string; amount: number; pct: number; }

const R = 44;
const C = 2 * Math.PI * R;
const pick = (m: Record<string, BudgetSegmentInput>, ks: string[]) => ks.map((k) => m[k]).find(Boolean);

export const BentoBudgetRing: React.FC<BentoBudgetRingProps> = ({
  budgetStatus, totalEstimated, remainingBalance, flightCost, hotelCost, breakdown, className = "",
}) => {
  const { formatPrice, currencyConfig } = useCurrency();
  const { t, dir } = useLocale();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    const id = requestAnimationFrame(() => setMounted(true));
    return () => cancelAnimationFrame(id);
  }, []);

  const { segments, displayTotal } = useMemo(() => {
    const map = breakdown || {};
    const fl = pick(map, ["flights", "flight"]);
    const ho = pick(map, ["accommodation", "hotels", "hotel"]);
    const fo = pick(map, ["food_and_dining", "food", "dining"]);
    const ac = pick(map, ["activities_and_tours", "activities", "tours"]);
    const bu = pick(map, ["contingency_buffer", "buffer", "reserve"]);
    const base = totalEstimated && totalEstimated > 0 ? totalEstimated : (flightCost || 0) + (hotelCost || 0);
    let raw: Seg[] = [];

    if (fl || ho || fo || ac || bu) {
      raw = [
        { key: "flights", he: "טיסות", en: "Flights", color: "var(--accent-primary)", amount: fl?.amount_usd || 0, pct: fl?.percentage || 0 },
        { key: "hotels", he: "לינה", en: "Stays", color: "#0284C7", amount: ho?.amount_usd || 0, pct: ho?.percentage || 0 },
        { key: "food", he: "קולינריה", en: "Dining", color: "var(--accent-luxury)", amount: fo?.amount_usd || 0, pct: fo?.percentage || 0 },
        { key: "activities", he: "חוויות", en: "Activities", color: "#7C3AED", amount: ac?.amount_usd || 0, pct: ac?.percentage || 0 },
        { key: "buffer", he: "בלת״ם", en: "Buffer", color: "#059669", amount: bu?.amount_usd || 0, pct: bu?.percentage || 0 },
      ].filter((s) => s.pct > 0 || s.amount > 0);
    } else if (base > 0) {
      const f = Math.max(0, flightCost || 0), h = Math.max(0, hotelCost || 0), b = Math.max(0, remainingBalance || 0);
      const rest = Math.max(0, base - f - h - b), foodAmt = Math.round(rest * 0.6), actAmt = Math.max(0, rest - foodAmt);
      const d = f + h + foodAmt + actAmt + b || base;
      raw = [
        { key: "flights", he: "טיסות", en: "Flights", color: "var(--accent-primary)", amount: f, pct: Math.round((f / d) * 100) },
        { key: "hotels", he: "לינה", en: "Stays", color: "#0284C7", amount: h, pct: Math.round((h / d) * 100) },
        { key: "food", he: "קולינריה", en: "Dining", color: "var(--accent-luxury)", amount: foodAmt, pct: Math.round((foodAmt / d) * 100) },
        { key: "activities", he: "חוויות", en: "Activities", color: "#7C3AED", amount: actAmt, pct: Math.round((actAmt / d) * 100) },
        { key: "buffer", he: "בלת״ם", en: "Buffer", color: "#059669", amount: b, pct: Math.round((b / d) * 100) },
      ].filter((s) => s.amount > 0);
    }

    const totalPct = raw.reduce((acc, s) => acc + s.pct, 0) || 1;
    return {
      segments: raw.map((s) => ({ ...s, pct: Math.round((s.pct / totalPct) * 100) })),
      displayTotal: base > 0 ? base : null,
    };
  }, [breakdown, flightCost, hotelCost, remainingBalance, totalEstimated]);

  const isApproved = budgetStatus === "APPROVED" || (budgetStatus === null && (remainingBalance ?? 0) >= 0);
  let cursor = 0;

  return (
    <div dir={dir} className={`editorial-card p-4 flex flex-col justify-between min-w-0 h-full ${className}`}>
      <div className="flex items-center justify-between gap-2 mb-2.5">
        <div className="flex items-center gap-1.5 text-xs font-bold text-ink min-w-0">
          <PieChart className="w-3.5 h-3.5 text-brand shrink-0" />
          <span className="truncate">{t("פיצול תקציב", "Budget Ring")}</span>
        </div>
        {budgetStatus && (
          <span className={`inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full border shrink-0 ${
            isApproved
              ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/25"
              : "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/25"
          }`}>
            {isApproved ? <CheckCircle2 className="w-3 h-3" /> : <AlertTriangle className="w-3 h-3" />}
            <span>{isApproved ? t("מאושר", "Approved") : t("חריגה", "Over budget")}</span>
          </span>
        )}
      </div>

      <div className="flex items-center gap-3.5 min-w-0">
        <div className="relative w-24 h-24 sm:w-[106px] sm:h-[106px] shrink-0">
          <svg viewBox="0 0 112 112" className="w-full h-full -rotate-90" aria-label={t("גרף תקציב", "Budget chart")}>
            <circle cx="56" cy="56" r={R} fill="none" stroke="var(--border-strong)" strokeWidth="10" />
            {segments.map((seg) => {
              const len = (seg.pct / 100) * C;
              const deg = (cursor / C) * 360;
              cursor += len;
              return (
                <g key={seg.key} transform={`rotate(${deg} 56 56)`}>
                  <circle
                    cx="56" cy="56" r={R} fill="none" stroke={seg.color} strokeWidth="10"
                    strokeDasharray={`${C} ${C}`} strokeDashoffset={mounted ? C - len : C}
                    className="transition-[stroke-dashoffset,opacity] duration-700 ease-out motion-reduce:transition-none"
                  />
                </g>
              );
            })}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center px-1">
            <span className="text-[9px] text-ink-subtle leading-tight">{t("סה״כ", "Total")}</span>
            <span dir="ltr" className="tabular-nums text-xs sm:text-sm font-black text-ink leading-tight mt-0.5">
              {displayTotal !== null ? formatPrice(displayTotal) : "—"}
            </span>
            <span dir="ltr" className="text-[9px] font-semibold text-ink-subtle">{currencyConfig.code}</span>
          </div>
        </div>

        <ul className="flex-1 space-y-1.5 min-w-0 text-[11px]">
          {segments.length === 0 ? (
            <li className="text-ink-subtle">{t("ממתין לנתוני עלות", "Awaiting costs")}</li>
          ) : segments.map((seg) => (
            <li key={seg.key} className="flex items-center justify-between gap-2 min-w-0">
              <span className="flex items-center gap-1.5 min-w-0">
                <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: seg.color }} />
                <span className="text-ink-muted truncate">{t(seg.he, seg.en)}</span>
              </span>
              <span dir="ltr" className="tabular-nums text-[10px] text-ink font-semibold shrink-0 whitespace-nowrap">
                {seg.pct}% · {formatPrice(seg.amount)}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};
