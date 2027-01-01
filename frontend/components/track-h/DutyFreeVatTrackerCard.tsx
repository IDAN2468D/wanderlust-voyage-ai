"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, Lock, Plus, Receipt, ShieldAlert, Trash2 } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import type { ShoppingReceiptItem, SupportedCurrency, VatTrackerResponse } from "@/lib/schemas/vatTrackerSchemas";

export interface DutyFreeVatTrackerCardProps {
  tripId: string;
  travelersCount?: number;
  initialCountryCode?: string;
}

const CURRENCIES: SupportedCurrency[] = ["EUR", "USD", "ILS", "JPY", "GBP", "AED", "THB"];
const COUNTRIES = ["IT", "FR", "DE", "ES", "GR", "JP", "GB", "AE", "TH", "US", "NL", "AT", "CH", "CZ", "HU"];
const DEFAULT_DISCLAIMER_HE =
  'המידע הינו להערכה בלבד ואינו מהווה ייעוץ מס או מכס רשמי. יש לאמת חוקי החזר מע"מ ופטור מכס ($200 לאדם) מול רשות המסים הישראלית ומכס מדינת היעד.';

const STATUS_META = {
  GREEN_CHANNEL_SAFE: { he: "מסלול ירוק — בטוח", en: "Green Channel — Safe", cls: "bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border-emerald-500/30", bar: "bg-emerald-500" },
  APPROACHING_LIMIT: { he: "קרוב לסף הפטור ($200)", en: "Approaching $200 Limit", cls: "bg-amber-500/12 text-amber-800 dark:text-amber-300 border-amber-500/30", bar: "bg-amber-500" },
  RED_CHANNEL_DECLARE: { he: "מסלול אדום — נדרשת הצהרה", en: "Red Channel — Declare", cls: "bg-rose-500/12 text-rose-800 dark:text-rose-300 border-rose-500/30", bar: "bg-rose-500" },
} as const;

const todayIL = () => {
  const n = new Date();
  return `${String(n.getDate()).padStart(2, "0")}/${String(n.getMonth() + 1).padStart(2, "0")}/${n.getFullYear()}`;
};

export const DutyFreeVatTrackerCard: React.FC<DutyFreeVatTrackerCardProps> = ({
  tripId, travelersCount = 1, initialCountryCode = "IT",
}) => {
  const { dir, t } = useLocale();
  const safeCC = COUNTRIES.includes(initialCountryCode.toUpperCase()) ? initialCountryCode.toUpperCase() : "IT";
  const [travelers, setTravelers] = useState(Math.max(1, Math.min(10, travelersCount)));
  const [receipts, setReceipts] = useState<ShoppingReceiptItem[]>([
    { merchant: "Rinascente", country_code: safeCC, amount_local: 160, currency: "EUR", purchase_date: todayIL(), category: "fashion" },
  ]);
  const [merchant, setMerchant] = useState("");
  const [country, setCountry] = useState(safeCC);
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState<SupportedCurrency>("EUR");
  const [result, setResult] = useState<VatTrackerResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [showChecklist, setShowChecklist] = useState(false);

  const calculate = useCallback(async () => {
    if (!receipts.length) { setResult(null); return; }
    setLoading(true);
    setErr(null);
    try {
      const res = await fetch("/api/shopping/vat-tracker", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ trip_id: tripId || "trip-vat", travelers_count: travelers, receipts }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Calculation failed");
      setResult(data as VatTrackerResponse);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : t('שגיאה בחישוב מע"מ ומכס', "VAT calculation error"));
    } finally { setLoading(false); }
  }, [receipts, travelers, tripId, t]);

  useEffect(() => { calculate(); }, [calculate]);

  const addReceipt = (e: React.FormEvent) => {
    e.preventDefault();
    const numeric = Number(amount);
    if (!merchant.trim() || !Number.isFinite(numeric) || numeric <= 0) return;
    setReceipts((p) => [...p.slice(-49), { merchant: merchant.trim(), country_code: country, amount_local: numeric, currency, purchase_date: todayIL(), category: "fashion" }]);
    setMerchant("");
    setAmount("");
  };

  const allowance = result?.customs_allowance_usd ?? travelers * 200;
  const spendUsd = result?.total_spend_usd ?? 0;
  const pct = allowance > 0 ? Math.min(100, Math.round((spendUsd / allowance) * 100)) : 0;
  const meta = STATUS_META[result?.customs_status ?? "GREEN_CHANNEL_SAFE"];

  return (
    <section dir={dir} className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-amber-500/12 text-amber-800 dark:text-amber-300 border border-amber-500/25 shrink-0">
            <Receipt className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">{t('מעקב החזר מע"מ וסף מכס ($200 לאדם)', "Duty-Free VAT Refund & $200 Customs Tracker")}</h3>
            <p className="text-xs text-ink-muted flex items-center gap-1"><Lock className="w-3 h-3 shrink-0" />{t("ללא מספרי כרטיס או דרכון — סכומי קבלה בלבד", "Zero card numbers or passport IDs stored")}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-[11px] text-ink-muted flex items-center gap-1.5">
            {t("נוסעים", "Travelers")}
            <input type="number" min={1} max={10} value={travelers} onChange={(e) => setTravelers(Math.max(1, Math.min(10, Number(e.target.value) || 1)))} className="w-14 px-2 py-1 rounded-lg bg-elevated border border-hairline text-xs text-ink tabular-nums" dir="ltr" />
          </label>
          {result && <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold border ${meta.cls}`}>{dir === "rtl" ? meta.he : meta.en}</span>}
        </div>
      </div>

      <div className="p-3.5 rounded-2xl bg-elevated/80 border border-hairline space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="text-ink-muted">{t('תקרת פטור מכס נתב"ג', "TLV Customs Allowance")}</span>
          <span className="font-bold text-ink tabular-nums" dir="ltr">${spendUsd.toFixed(2)} / ${allowance.toFixed(0)} ({pct}%)</span>
        </div>
        <div className="h-2.5 rounded-full bg-surface border border-hairline overflow-hidden" dir="ltr">
          <div className={`h-full transition-all duration-300 ${meta.bar}`} style={{ width: `${pct}%` }} />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs pt-1">
          <span className="text-ink-muted">{t('סה"כ החזר מע"מ נטו משוער', "Est. Net VAT Refund")}</span>
          <span className="font-extrabold text-emerald-700 dark:text-emerald-300 tabular-nums" dir="ltr">₪{(result?.total_estimated_vat_refund_ils ?? 0).toFixed(2)}</span>
        </div>
      </div>

      <form onSubmit={addReceipt} className="grid grid-cols-2 sm:grid-cols-12 gap-2">
        <input value={merchant} onChange={(e) => setMerchant(e.target.value)} placeholder={t("חנות", "Merchant")} className="col-span-2 sm:col-span-4 px-3 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink" />
        <select value={country} onChange={(e) => setCountry(e.target.value)} dir="ltr" className="col-span-1 sm:col-span-2 px-2 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink">
          {COUNTRIES.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <input type="number" step="0.01" min="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder={t("סכום", "Amount")} dir="ltr" className="col-span-1 sm:col-span-2 px-2 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink tabular-nums" />
        <select value={currency} onChange={(e) => setCurrency(e.target.value as SupportedCurrency)} dir="ltr" className="col-span-1 sm:col-span-2 px-2 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink">
          {CURRENCIES.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <button type="submit" disabled={loading} className="col-span-1 sm:col-span-2 min-h-[36px] inline-flex items-center justify-center gap-1 rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold hover:opacity-90">
          <Plus className="w-3.5 h-3.5" /> {t("הוסף", "Add")}
        </button>
      </form>

      {err && <p className="text-xs text-rose-700 dark:text-rose-300 flex items-center gap-1.5"><AlertTriangle className="w-4 h-4" />{err}</p>}

      {result && result.receipt_results.length > 0 && (
        <div className="overflow-x-auto rounded-2xl border border-hairline">
          <table className="w-full text-xs">
            <thead className="bg-elevated text-ink-muted">
              <tr>
                <th className="p-2.5 text-start">{t("חנות", "Merchant")}</th>
                <th className="p-2.5 text-center" dir="ltr">USD / ILS</th>
                <th className="p-2.5 text-center" dir="ltr">{t("החזר ₪", "Refund ₪")}</th>
                <th className="p-2.5 text-center">{t("זכאות", "VAT")}</th>
                <th className="p-2.5 w-8" />
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {result.receipt_results.map((r, idx) => (
                <tr key={`${r.merchant}-${idx}`} className="bg-surface/60">
                  <td className="p-2.5 text-ink font-medium">{r.merchant} <span className="text-ink-muted" dir="ltr">({r.country_code})</span></td>
                  <td className="p-2.5 text-center tabular-nums text-ink-muted" dir="ltr">${r.amount_usd.toFixed(2)} · ₪{r.amount_ils.toFixed(0)}</td>
                  <td className="p-2.5 text-center tabular-nums font-bold text-emerald-700 dark:text-emerald-300" dir="ltr">₪{r.estimated_net_refund_ils.toFixed(2)}</td>
                  <td className="p-2.5 text-center">{r.vat_eligible ? <CheckCircle2 className="w-4 h-4 inline text-emerald-600" /> : <ShieldAlert className="w-4 h-4 inline text-ink-muted" />}</td>
                  <td className="p-2.5 text-center"><button type="button" onClick={() => setReceipts((p) => p.filter((_, i) => i !== idx))} aria-label="Remove receipt" className="text-ink-muted hover:text-rose-600"><Trash2 className="w-3.5 h-3.5" /></button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {result && result.airport_checklist_he.length > 0 && (
        <div className="rounded-2xl border border-hairline bg-elevated/60 overflow-hidden">
          <button type="button" onClick={() => setShowChecklist((v) => !v)} className="w-full px-3.5 py-2.5 flex items-center justify-between text-xs font-bold text-ink">
            <span>{t("צ'ק-ליסט Tax-Free ומכס לשדה התעופה (+45 דק')", "Airport Tax-Free & Customs Checklist (+45m)")}</span>
            {showChecklist ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
          {showChecklist && (
            <ul className="px-4 pb-3 space-y-1.5 text-xs text-ink-muted list-disc list-inside">
              {result.airport_checklist_he.map((item, i) => <li key={i}>{item}</li>)}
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
