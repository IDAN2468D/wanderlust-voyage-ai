"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle, CheckCircle2, Clock, ExternalLink, Globe, Lock, RefreshCw, ShieldAlert,
} from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import type {
  CurrencyCode, DestinationComplianceItem, SupportedPassport, VisaComplianceResponse,
} from "@/lib/validators/visaComplianceSchemas";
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
  visa_free: "bg-emerald-500/20 text-emerald-200 border-emerald-400/40",
  eta_required: "bg-sky-500/20 text-sky-200 border-sky-400/40",
  evisa_required: "bg-amber-500/20 text-amber-200 border-amber-400/40",
  visa_required: "bg-rose-500/20 text-rose-200 border-rose-400/40",
  passport_invalid: "bg-red-600/30 text-red-100 border-red-400/60",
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
          nationalities: nats,
          passport_expiry_date: expiry || undefined,
          destinations: cleanDests,
          departure_date: normalizeDateProp(departureDate),
          return_date: normalizeDateProp(returnDate),
          currency,
          language: isHe ? "he" : "en",
        }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || "Check failed");
      setData(json as VisaComplianceResponse);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : t("שגיאה בבדיקת תאימות ויזה", "Compliance check error"));
    } finally {
      setLoading(false);
    }
  }, [destinations, nats, expiry, departureDate, returnDate, currency, isHe, t]);

  useEffect(() => {
    runCheck();
  }, [runCheck]);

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
    <section className="wanderlust-glass rounded-3xl border border-sky-400/25 p-4 sm:p-6 space-y-4" dir={dir}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-sky-500/20 text-sky-300 border border-sky-400/30">
            <Globe className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-white text-sm sm:text-base">
              {t("בדיקת ויזה, ETA ותוקף דרכון (6 חודשים)", "Visa, ETA & 6-Month Passport Compliance")}
            </h3>
            <p className="text-xs text-slate-400 flex items-center gap-1">
              <Lock className="w-3 h-3" />
              {t("פרטיות תחילה: לא נדרש ולא נשמר מספר דרכון", "Privacy-first: no passport number collected or stored")}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1 rounded-xl bg-white/5 p-1 border border-white/10">
          {CURRENCIES.map((c) => (
            <button key={c} type="button" onClick={() => setCurrency(c)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition ${currency === c ? "bg-sky-500 text-slate-950" : "text-slate-300 hover:bg-white/10"}`}>
              {c === "ILS" ? "₪ ILS" : c === "USD" ? "$ USD" : "€ EUR"}
            </button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-end gap-3">
        <div className="space-y-1">
          <span className="text-[11px] text-slate-300 block">{t("דרכונים (תומך אזרחות כפולה)", "Passports (Dual-citizen aware)")}</span>
          <div className="flex gap-1.5">
            {PASSPORTS.map((p) => (
              <button key={p} type="button" onClick={() => toggleNat(p)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold border transition ${nats.includes(p) ? "bg-emerald-500/25 border-emerald-400/50 text-emerald-100" : "bg-white/5 border-white/10 text-slate-400 hover:bg-white/10"}`}>
                {p}
              </button>
            ))}
          </div>
        </div>
        <label className="space-y-1 text-[11px] text-slate-300">
          <span className="block">{t("תוקף דרכון (אופציונלי)", "Passport Expiry (Optional)")}</span>
          <input type="date" value={expiry} onChange={(e) => setExpiry(e.target.value)}
            className="px-3 py-1.5 rounded-xl bg-slate-900/70 border border-white/15 text-white text-xs focus:outline-none focus:border-sky-400" />
        </label>
        {expiry && <span className="text-[11px] text-sky-200 pb-2 font-mono">{formatIsoToDDMMYYYY(expiry)}</span>}
        <button type="button" onClick={runCheck} disabled={loading}
          className="ms-auto px-3.5 py-1.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-xs font-semibold text-white flex items-center gap-1.5">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          {loading ? t("בודק חוקי כניסה...", "Checking rules...") : t("בדוק מחדש", "Re-check")}
        </button>
      </div>

      {err && <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-400/30 text-xs text-rose-200">{err}</div>}
      {data?.has_critical_issue && (
        <div className="p-3 rounded-2xl bg-red-600/20 border border-red-400/50 text-xs text-red-100 flex items-start gap-2">
          <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-red-300" />
          <span>{t("נמצאה התראת כניסה קריטית או דרכון שאינו עומד בכלל 6/3 חודשים — בדקו את הפרטים למטה.", "Critical entry or passport validity issue detected — review details below.")}</span>
        </div>
      )}

      {data && (
        <div className="space-y-2.5">
          <div className="text-xs text-emerald-200/90 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>{isHe ? data.recommended_passport_summary_he : data.recommended_passport_summary_en}</span>
          </div>
          {data.items.map((item) => (
            <div key={`${item.input_destination}-${item.country_code}`} className="p-3.5 rounded-2xl bg-white/5 border border-white/10 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold text-white text-sm">{isHe ? item.country_name_he : item.country_name_en}</span>
                  <span className={`px-2 py-0.5 rounded-full border text-[11px] font-bold ${BADGE_STYLE[item.status] || BADGE_STYLE.eta_required}`}>
                    {badgeLabel(item)}
                  </span>
                  <span className="text-[11px] text-slate-300 bg-white/5 px-2 py-0.5 rounded-full border border-white/10">
                    {t("דרכון", "Passport")}: {item.selected_passport}
                  </span>
                </div>
                <span className="text-xs font-extrabold text-sky-200">{item.fee.display_formatted}</span>
              </div>
              <p className="text-xs text-slate-200 leading-relaxed">{isHe ? item.summary_he : item.summary_en}</p>
              {(item.alternate_passport_note_he || item.lead_time_warning) && (
                <div className="flex flex-wrap items-center gap-2 text-[11px] text-amber-200">
                  {item.alternate_passport_note_he && <span className="px-2 py-0.5 rounded-lg bg-emerald-500/15 text-emerald-200 border border-emerald-400/30">{isHe ? item.alternate_passport_note_he : item.alternate_passport_note_en}</span>}
                  {item.lead_time_warning && <span className="flex items-center gap-1"><AlertTriangle className="w-3 h-3" />{isHe ? item.lead_time_note_he : item.lead_time_note_en}</span>}
                </div>
              )}
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400 pt-1 border-t border-white/10">
                <span className="flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  {t("תוקף דרכון נדרש", "Min Expiry")}: <strong className="text-slate-200 font-mono">{item.required_min_expiry_date}</strong> • {t("זמן היערכות", "Lead time")}: {item.lead_time_days}d
                </span>
                <a href={item.official_url} target="_blank" rel="noopener noreferrer" className="text-sky-300 hover:text-sky-200 font-semibold flex items-center gap-1">
                  {t("פורטל ממשלתי רשמי", "Official Portal")} <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            </div>
          ))}
          <p className="text-[10px] text-slate-400 pt-1">
            {t("אומת לאחרונה", "Last verified")}: {data.last_verified_date} (v{data.ruleset_version}) • {isHe ? data.disclaimer_he : data.disclaimer_en}
          </p>
        </div>
      )}
    </section>
  );
};
