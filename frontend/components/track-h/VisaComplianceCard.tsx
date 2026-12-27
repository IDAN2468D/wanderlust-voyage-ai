"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, ExternalLink, Globe, Lock, RefreshCw, ShieldAlert } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import type { CurrencyCode, DestinationComplianceItem, SupportedPassport, VisaComplianceResponse } from "@/lib/validators/visaComplianceSchemas";
import { formatIsoToDDMMYYYY } from "@/lib/validators/visaComplianceSchemas";

export interface VisaComplianceCardProps {
  destinations: string[];
  departureDate?: string;
  returnDate?: string;
  initialCurrency?: CurrencyCode;
  defaultNationalities?: SupportedPassport[];
}

const PASSPORTS: SupportedPassport[] = ["IL", "EU", "US", "UK"];
const CURRENCIES: CurrencyCode[] = ["ILS", "USD", "EUR"];
const BADGE_STYLE: Record<string, string> = {
  visa_free: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
  eta_required: "bg-sky-500/10 text-sky-700 dark:text-sky-300 border-sky-500/30",
  evisa_required: "bg-amber-500/10 text-amber-800 dark:text-amber-300 border-amber-500/30",
  visa_required: "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/30",
  passport_invalid: "bg-red-500/15 text-red-700 dark:text-red-200 border-red-500/40",
};

const normalizeDateProp = (val?: string): string | undefined =>
  val && /^\d{4}-\d{2}-\d{2}$/.test(val.slice(0, 10)) ? val.slice(0, 10) : undefined;

export const VisaComplianceCard: React.FC<VisaComplianceCardProps> = ({
  destinations, departureDate, returnDate, initialCurrency = "ILS", defaultNationalities = ["IL"],
}) => {
  const { dir, t } = useLocale();
  const isHe = dir === "rtl";
  const [nats, setNats] = useState<SupportedPassport[]>(defaultNationalities.length ? defaultNationalities : ["IL"]);
  const [expiry, setExpiry] = useState("");
  const [currency, setCurrency] = useState<CurrencyCode>(initialCurrency);
  const [data, setData] = useState<VisaComplianceResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const toggleNat = (code: SupportedPassport) => {
    setNats((prev) => (prev.includes(code) ? (prev.length > 1 ? prev.filter((x) => x !== code) : prev) : [...prev, code]));
  };

  const runCheck = useCallback(async () => {
    const cleanDests = destinations.filter((d) => d && d.trim().length > 0);
    if (!cleanDests.length) return;
    setLoading(true);
    setErr(null);
    try {
      const res = await fetch("/api/compliance/visa", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          nationalities: nats, passport_expiry_date: expiry || undefined, destinations: cleanDests,
          departure_date: normalizeDateProp(departureDate), return_date: normalizeDateProp(returnDate),
          currency, language: isHe ? "he" : "en",
        }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || "Check failed");
      setData(json as VisaComplianceResponse);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : t("שגיאה בבדיקת תאימות ויזה", "Compliance check error"));
    } finally { setLoading(false); }
  }, [destinations, nats, expiry, departureDate, returnDate, currency, isHe, t]);

  useEffect(() => { runCheck(); }, [runCheck]);

  const badgeLabel = (item: DestinationComplianceItem) => {
    const map: Record<string, string> = {
      visa_free: t("פטור מוויזה", "Visa Free"),
      eta_required: t("נדרש ETA / ESTA / ETIAS", "ETA Required"),
      evisa_required: t("נדרש e-Visa", "e-Visa Required"),
      visa_required: t("נדרשת ויזה מראש", "Visa Required"),
      passport_invalid: t("תוקף דרכון לא תקין", "Passport Invalid"),
    };
    return map[item.status] || item.status;
  };

  return (
    <section className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4" dir={dir}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-sky-500/10 text-sky-700 dark:text-sky-300 border border-sky-500/25 shrink-0">
            <Globe className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">
              {t("בדיקת ויזה, ETA ותוקף דרכון (6 חודשים)", "Visa, ETA & 6-Month Passport Compliance")}
            </h3>
            <p className="text-xs text-ink-muted flex items-center gap-1">
              <Lock className="w-3 h-3 shrink-0" />
              {t("פרטיות תחילה: לא נדרש ולא נשמר מספר דרכון", "Privacy-first: no passport number collected or stored")}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1 rounded-xl bg-elevated p-1 border border-hairline">
          {CURRENCIES.map((c) => (
            <button key={c} type="button" onClick={() => setCurrency(c)} dir="ltr"
              className={`min-h-[36px] px-2.5 py-1 rounded-lg text-[11px] font-bold transition ${currency === c ? "bg-brand text-white dark:text-slate-950" : "text-ink-muted hover:bg-surface"}`}>
              {c === "ILS" ? "₪ ILS" : c === "USD" ? "$ USD" : "€ EUR"}
            </button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-end gap-3">
        <div className="space-y-1">
          <span className="text-[11px] text-ink-muted block">{t("דרכונים (תומך אזרחות כפולה)", "Passports (Dual-citizen aware)")}</span>
          <div className="flex gap-1.5">
            {PASSPORTS.map((p) => (
              <button key={p} type="button" onClick={() => toggleNat(p)}
                className={`min-h-[40px] px-3 py-1.5 rounded-xl text-xs font-bold border transition ${nats.includes(p) ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-700 dark:text-emerald-300" : "bg-elevated border-hairline text-ink-muted hover:border-hairline-strong"}`}>
                {p}
              </button>
            ))}
          </div>
        </div>
        <label className="space-y-1 text-[11px] text-ink-muted">
          <span className="block">{t("תוקף דרכון (אופציונלי)", "Passport Expiry (Optional)")}</span>
          <input type="date" dir="ltr" value={expiry} onChange={(e) => setExpiry(e.target.value)}
            className="min-h-[40px] px-3 py-1.5 rounded-xl bg-elevated border border-hairline-strong text-ink text-xs tabular-nums focus:outline-none focus:border-brand" />
        </label>
        {expiry && <span dir="ltr" className="text-[11px] text-brand pb-2.5 font-mono tabular-nums">{formatIsoToDDMMYYYY(expiry)}</span>}
        <button type="button" onClick={runCheck} disabled={loading}
          className="ms-auto min-h-[40px] px-3.5 py-1.5 rounded-xl bg-elevated hover:bg-brand-soft border border-hairline-strong text-xs font-semibold text-ink flex items-center gap-1.5 transition">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          {loading ? t("בודק חוקי כניסה...", "Checking rules...") : t("בדוק מחדש", "Re-check")}
        </button>
      </div>

      {err && <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-700 dark:text-rose-300">{err}</div>}
      {data?.has_critical_issue && (
        <div className="p-3 rounded-2xl bg-red-500/10 border border-red-500/35 text-xs text-red-700 dark:text-red-200 flex items-start gap-2">
          <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{t("נמצאה התראת כניסה קריטית או דרכון שאינו עומד בכלל 6/3 חודשים — בדקו את הפרטים למטה.", "Critical entry or passport validity issue detected — review details below.")}</span>
        </div>
      )}

      {data && (
        <div className="space-y-2.5">
          <div className="text-xs text-emerald-700 dark:text-emerald-300 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
            <span>{isHe ? data.recommended_passport_summary_he : data.recommended_passport_summary_en}</span>
          </div>
          {data.items.map((item) => (
            <div key={`${item.input_destination}-${item.country_code}`} className="p-3.5 rounded-2xl bg-elevated border border-hairline space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold text-ink text-sm">{isHe ? item.country_name_he : item.country_name_en}</span>
                  <span className={`px-2 py-0.5 rounded-full border text-[11px] font-bold ${BADGE_STYLE[item.status] || BADGE_STYLE.eta_required}`}>
                    {badgeLabel(item)}
                  </span>
                  <span className="text-[11px] text-ink-muted bg-surface px-2 py-0.5 rounded-full border border-hairline">
                    {t("דרכון", "Passport")}: {item.selected_passport}
                  </span>
                </div>
                <span dir="ltr" className="text-xs font-extrabold text-brand tabular-nums">{item.fee.display_formatted}</span>
              </div>
              <p className="text-xs text-ink-muted leading-relaxed">{isHe ? item.summary_he : item.summary_en}</p>
              {(item.alternate_passport_note_he || item.lead_time_warning) && (
                <div className="flex flex-wrap items-center gap-2 text-[11px] text-amber-800 dark:text-amber-300">
                  {item.alternate_passport_note_he && <span className="px-2 py-0.5 rounded-lg bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25">{isHe ? item.alternate_passport_note_he : item.alternate_passport_note_en}</span>}
                  {item.lead_time_warning && <span className="flex items-center gap-1"><AlertTriangle className="w-3 h-3 shrink-0" />{isHe ? item.lead_time_note_he : item.lead_time_note_en}</span>}
                </div>
              )}
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-ink-subtle pt-1 border-t border-hairline">
                <span className="flex flex-wrap items-center gap-1">
                  <Clock className="w-3 h-3 shrink-0" />
                  {t("תוקף דרכון נדרש", "Min Expiry")}: <strong dir="ltr" className="text-ink font-mono tabular-nums">{item.required_min_expiry_date}</strong> • {t("זמן היערכות", "Lead time")}: <span dir="ltr" className="tabular-nums">{item.lead_time_days}d</span>
                </span>
                <a href={item.official_url} target="_blank" rel="noopener noreferrer" className="text-brand hover:underline font-semibold flex items-center gap-1">
                  {t("פורטל ממשלתי רשמי", "Official Portal")} <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            </div>
          ))}
          <p className="text-[10px] text-ink-subtle pt-1">
            {t("אומת לאחרונה", "Last verified")}: <span dir="ltr" className="tabular-nums">{data.last_verified_date}</span> (<span dir="ltr">v{data.ruleset_version}</span>) • {isHe ? data.disclaimer_he : data.disclaimer_en}
          </p>
        </div>
      )}
    </section>
  );
};
