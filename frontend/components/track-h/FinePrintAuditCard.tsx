"use client";

import React, { useState } from "react";
import { AlertTriangle, Bell, FileSearch, Lock, ShieldAlert, ShieldCheck } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import type { BookingType, FeeSeverity, FinePrintAuditResponse, FinePrintCurrency } from "@/lib/schemas/finePrintSchemas";

export interface FinePrintAuditCardProps {
  defaultNights?: number;
  defaultTravelers?: number;
  initialCurrency?: FinePrintCurrency;
  initialResult?: FinePrintAuditResponse | null;
}

const DEFAULT_DISCLAIMER_HE =
  "מידע אינפורמטיבי בלבד ואינו מהווה ייעוץ משפטי, צרכני או חוזי. יש לאמת את תנאי הביטול והעמלות מול אישור ההזמנה הרשמי.";

const SEVERITY_BADGE: Record<FeeSeverity, { he: string; en: string; cls: string }> = {
  HIGH: { he: "גבוה", en: "HIGH", cls: "bg-rose-500/12 text-rose-800 dark:text-rose-300 border-rose-500/30" },
  MEDIUM: { he: "בינוני", en: "MEDIUM", cls: "bg-amber-500/12 text-amber-800 dark:text-amber-300 border-amber-500/30" },
  LOW: { he: "נמוך", en: "LOW", cls: "bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border-emerald-500/30" },
};

const PAID_AT_HE: Record<string, string> = {
  property_desk: "בקבלה",
  rental_counter: "בדלפק הרכב",
  card_hold: "חסימת מסגרת",
  prepaid: "שולם מראש",
};
const CUR_SYMBOL: Record<string, string> = { EUR: "€", USD: "$", ILS: "₪" };

export const FinePrintAuditCard: React.FC<FinePrintAuditCardProps> = ({
  defaultNights = 3, defaultTravelers = 2, initialCurrency = "EUR", initialResult = null,
}) => {
  const { dir, t } = useLocale();
  const [bookingType, setBookingType] = useState<BookingType>("hotel");
  const [rawText, setRawText] = useState("");
  const [nights, setNights] = useState(Math.max(1, Math.min(60, defaultNights)));
  const [travelers, setTravelers] = useState(Math.max(1, Math.min(12, defaultTravelers)));
  const [currency, setCurrency] = useState<FinePrintCurrency>(initialCurrency);
  const [result, setResult] = useState<FinePrintAuditResponse | null>(initialResult);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const handleAudit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (rawText.trim().length < 10) {
      setErr(t("נא להדביק לפחות 10 תווים מתוך אישור ההזמנה.", "Please paste at least 10 characters of booking terms."));
      return;
    }
    setLoading(true);
    setErr(null);
    try {
      const res = await fetch("/api/bookings/fine-print-audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ booking_type: bookingType, raw_text: rawText.trim(), nights_or_days: nights, travelers, currency }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Audit failed");
      setResult(data as FinePrintAuditResponse);
    } catch (error: unknown) {
      setErr(error instanceof Error ? error.message : t("שגיאה בבדיקת האותיות הקטנות", "Fine-print audit error"));
    } finally { setLoading(false); }
  };

  const riskScore = result?.risk_score ?? 0;
  const riskTone = riskScore >= 60 ? "bg-rose-500" : riskScore >= 30 ? "bg-amber-500" : "bg-emerald-500";
  const riskText = riskScore >= 60 ? t("סיכון גבוה", "High Risk") : riskScore >= 30 ? t("סיכון בינוני", "Medium Risk") : t("סיכון נמוך", "Low Risk");

  return (
    <section dir={dir} className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-amber-500/12 text-amber-800 dark:text-amber-300 border border-amber-500/25 shrink-0">
            <FileSearch className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">{t("שומר האותיות הקטנות וביטול חינם", "Booking Fine-Print & Free-Cancellation Guardian")}</h3>
            <p className="text-xs text-ink-muted flex items-center gap-1">
              <Lock className="w-3 h-3 shrink-0" />
              {t("עיבוד בזיכרון בלבד — מספרי אשראי, דרכון וטלפונים נמחקים אוטומטית", "RAM-only — card, passport, email & phone PII auto-redacted")}
            </p>
          </div>
        </div>
        {result && (
          <span className="px-2.5 py-1 rounded-full text-[11px] font-bold border border-hairline bg-elevated text-ink inline-flex items-center gap-1.5">
            {riskScore >= 60 ? <ShieldAlert className="w-3.5 h-3.5 text-rose-600" /> : <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />}
            <span>{riskText}</span>
            <span className="tabular-nums" dir="ltr">{riskScore}/100</span>
          </span>
        )}
      </div>

      <form onSubmit={handleAudit} className="space-y-3">
        <textarea
          rows={3}
          value={rawText}
          onChange={(e) => setRawText(e.target.value)}
          placeholder={t("הדביקו כאן תנאי ביטול, מס תיירות או פיקדון מאישור ההזמנה...", "Paste cancellation policy, city tax, resort fee, or deposit terms...")}
          className="w-full rounded-2xl p-3 bg-elevated border border-hairline text-xs text-ink placeholder:text-ink-muted focus:outline-none focus:ring-2 focus:ring-brand/40"
        />
        <div className="grid grid-cols-2 sm:grid-cols-12 gap-2">
          <select value={bookingType} onChange={(e) => setBookingType(e.target.value as BookingType)} className="col-span-1 sm:col-span-3 px-2.5 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink">
            <option value="hotel">{t("מלון", "Hotel")}</option>
            <option value="car_rental">{t("רכב שכור", "Car Rental")}</option>
            <option value="activity">{t("אטרקציה", "Activity")}</option>
            <option value="flight">{t("טיסה", "Flight")}</option>
          </select>
          <input type="number" min={1} max={60} value={nights} onChange={(e) => setNights(Math.max(1, Math.min(60, Number(e.target.value) || 1)))} aria-label="Nights or days" dir="ltr" className="col-span-1 sm:col-span-2 px-2.5 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink tabular-nums" />
          <input type="number" min={1} max={12} value={travelers} onChange={(e) => setTravelers(Math.max(1, Math.min(12, Number(e.target.value) || 1)))} aria-label="Travelers" dir="ltr" className="col-span-1 sm:col-span-2 px-2.5 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink tabular-nums" />
          <select value={currency} onChange={(e) => setCurrency(e.target.value as FinePrintCurrency)} dir="ltr" className="col-span-1 sm:col-span-2 px-2.5 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink">
            <option value="EUR">EUR (€)</option>
            <option value="USD">USD ($)</option>
            <option value="ILS">ILS (₪)</option>
          </select>
          <button type="submit" disabled={loading} className="col-span-2 sm:col-span-3 min-h-[38px] rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold hover:opacity-90 disabled:opacity-60">
            {loading ? t("מנתח [FINE_PRINT_GUARDIAN]...", "Auditing...") : t("בדוק אותיות קטנות", "Audit Fine Print")}
          </button>
        </div>
      </form>

      {err && <p className="text-xs text-rose-700 dark:text-rose-300 flex items-center gap-1.5"><AlertTriangle className="w-4 h-4 shrink-0" />{err}</p>}

      {result && (
        <div className="space-y-3">
          <div className="p-3.5 rounded-2xl bg-elevated/80 border border-hairline space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="text-ink-muted">{t('סה"כ עמלות/פיקדונות נסתרים', "Total Hidden Fees / Holds")}</span>
              <span className="font-extrabold text-ink tabular-nums" dir="ltr">₪{result.total_hidden_fees_ils.toFixed(2)}</span>
            </div>
            <div className="h-2 rounded-full bg-surface border border-hairline overflow-hidden" dir="ltr">
              <div className={`h-full transition-all duration-300 ${riskTone}`} style={{ width: `${riskScore}%` }} />
            </div>
            {result.is_non_refundable ? (
              <p className="text-xs font-bold text-rose-700 dark:text-rose-300">{t("ללא החזר (Non-Refundable)", "Non-Refundable Booking")}</p>
            ) : result.free_cancellation_deadline ? (
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs pt-0.5">
                <span className="text-ink">{t("ביטול חינם עד:", "Free cancellation until:")} <strong className="tabular-nums" dir="ltr">{result.free_cancellation_deadline}</strong></span>
                {result.reminder_t48_date && (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-brand/10 text-brand text-[11px] font-bold">
                    <Bell className="w-3 h-3" /> T-48h: <span className="tabular-nums" dir="ltr">{result.reminder_t48_date}</span>
                  </span>
                )}
              </div>
            ) : null}
          </div>

          {result.hidden_fees.length > 0 && (
            <ul className="space-y-1.5">
              {result.hidden_fees.map((fee, idx) => {
                const badge = SEVERITY_BADGE[fee.severity];
                return (
                  <li key={`${fee.label_he}-${idx}`} className="flex flex-wrap items-center justify-between gap-2 p-2.5 rounded-xl bg-surface/70 border border-hairline text-xs">
                    <div className="min-w-0">
                      <p className="font-semibold text-ink">{fee.label_he}</p>
                      <p className="text-[11px] text-ink-muted">{PAID_AT_HE[fee.paid_at] ?? fee.paid_at}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-ink tabular-nums" dir="ltr">{CUR_SYMBOL[fee.currency] ?? ""}{fee.amount_local.toFixed(0)} · ₪{fee.amount_ils.toFixed(0)}</span>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${badge.cls}`}>{dir === "rtl" ? badge.he : badge.en}</span>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}

          {result.traps_he.length > 0 && (
            <ul className="space-y-1 text-xs text-ink-muted list-disc list-inside bg-elevated/50 border border-hairline rounded-2xl p-3">
              {result.traps_he.map((trap, i) => <li key={i}>{trap}</li>)}
            </ul>
          )}
        </div>
      )}

      <p className="text-[11px] leading-relaxed text-ink-muted bg-amber-500/8 border border-amber-500/20 rounded-xl p-2.5">
        ⚠️ {result?.disclaimer_he || DEFAULT_DISCLAIMER_HE}
      </p>
    </section>
  );
};
