"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Briefcase, CheckCircle2, Download, Plus, Trash2, Umbrella } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import type { BleisureExpenseItem, BleisureSplitResponse, ExpenseCategory } from "@/lib/schemas/bleisureSchemas";

export interface BleisureExpenseCardProps {
  tripName?: string;
  initialPerDiemIls?: number;
  initialHotelCapIls?: number;
}

const CATEGORIES: { value: ExpenseCategory; he: string; en: string }[] = [
  { value: "flight", he: "טיסה", en: "Flight" },
  { value: "hotel", he: "מלון", en: "Hotel" },
  { value: "meal", he: "ארוחה", en: "Meal" },
  { value: "ground_transit", he: "תחבורה", en: "Transit" },
  { value: "leisure", he: "פנאי", en: "Leisure" },
];
const DEFAULT_DISCLAIMER_HE =
  "המידע והדוח הינם לצורך ארגון פנימי ומידע כללי בלבד, ואינם מהווים ייעוץ מס, ייעוץ חשבונאי או חוות דעת של רואה חשבון (CPA). יש לאמת תקרות החזר מול מחלקת הכספים.";
const FX_USD = 3.7;
const FX_EUR = 4.0;
const STATUS_BADGE = {
  COMPLIANT: { he: "תואם מדיניות", en: "Compliant", cls: "bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border-emerald-500/30" },
  CAPPED_PARTIAL: { he: "פיצול תקרה", en: "Capped Split", cls: "bg-amber-500/12 text-amber-800 dark:text-amber-300 border-amber-500/30" },
  PERSONAL_ONLY: { he: "אישי בלבד", en: "Personal Only", cls: "bg-sky-500/12 text-sky-800 dark:text-sky-300 border-sky-500/30" },
} as const;
const INITIAL_ITEMS: BleisureExpenseItem[] = [
  { date_str: "15/06/2027", category: "hotel", description: "Conference Hotel (Work Night)", amount_ils: 1100, is_work_day: true },
  { date_str: "16/06/2027", category: "meal", description: "Client Dinner", amount_ils: 380, is_work_day: true },
  { date_str: "18/06/2027", category: "hotel", description: "Weekend Personal Stay", amount_ils: 700, is_work_day: false },
];

export const BleisureExpenseCard: React.FC<BleisureExpenseCardProps> = ({
  tripName = "Madrid Summit + Weekend", initialPerDiemIls = 320, initialHotelCapIls = 900,
}) => {
  const { dir, t } = useLocale();
  const [name, setName] = useState(tripName);
  const [perDiem, setPerDiem] = useState(initialPerDiemIls);
  const [hotelCap, setHotelCap] = useState(initialHotelCapIls);
  const [items, setItems] = useState<BleisureExpenseItem[]>(INITIAL_ITEMS);
  const [dateStr, setDateStr] = useState("15/06/2027");
  const [category, setCategory] = useState<ExpenseCategory>("meal");
  const [desc, setDesc] = useState("");
  const [amount, setAmount] = useState("");
  const [isWorkDay, setIsWorkDay] = useState(true);
  const [result, setResult] = useState<BleisureSplitResponse | null>(null);
  const [stageNote, setStageNote] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);

  const payload = { trip_name: name || "Bleisure Trip", daily_per_diem_ils: perDiem, max_hotel_night_ils: hotelCap, items };

  const calculate = useCallback(async () => {
    if (!items.length) { setResult(null); return; }
    setStageNote("[STAGE: BLEISURE_SPLIT]");
    setErr(null);
    try {
      const res = await fetch("/api/business/bleisure-split", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ trip_name: name || "Bleisure Trip", daily_per_diem_ils: perDiem, max_hotel_night_ils: hotelCap, items }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Split calculation failed");
      setResult(data as BleisureSplitResponse);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : t("שגיאה בחישוב פיצול הוצאות", "Split error"));
    } finally { setStageNote(null); }
  }, [items, name, perDiem, hotelCap, t]);

  useEffect(() => { calculate(); }, [calculate]);

  const addItem = (e: React.FormEvent) => {
    e.preventDefault();
    const numeric = Number(amount);
    if (desc.trim().length < 2 || !Number.isFinite(numeric) || numeric <= 0) return;
    setItems((p) => [...p.slice(-79), { date_str: dateStr.trim(), category, description: desc.trim(), amount_ils: numeric, is_work_day: isWorkDay }]);
    setDesc(""); setAmount("");
  };

  const downloadCsv = async () => {
    if (!items.length) return;
    setExporting(true); setErr(null);
    try {
      const res = await fetch("/api/business/bleisure-split/csv", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      if (!res.ok) throw new Error(t("ייצוא CSV נכשל", "CSV export failed"));
      const url = URL.createObjectURL(await res.blob());
      const a = document.createElement("a");
      a.href = url; a.download = "bleisure-expense-split.csv"; a.click();
      URL.revokeObjectURL(url);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : t("שגיאה בייצוא CSV", "CSV export error"));
    } finally { setExporting(false); }
  };

  const totalIls = result?.total_trip_ils ?? 0;
  const reimbIls = result?.total_reimbursable_ils ?? 0;
  const personalIls = result?.total_personal_ils ?? 0;
  const workPct = totalIls > 0 ? Math.round((reimbIls / totalIls) * 100) : 0;

  return (
    <section dir={dir} className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border border-emerald-500/25 shrink-0"><Briefcase className="w-5 h-5" /></div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">{t("פיצול הוצאות עבודה מול פנאי (Bleisure)", "Bleisure Work vs. Personal Splitter")}</h3>
            <p className="text-xs text-ink-muted">{stageNote ? <span dir="ltr" className="font-mono text-emerald-700 dark:text-emerald-300">{stageNote}</span> : t("אכיפת תקרות מלון ואש״ל וייצוא CSV מאובטח", "Hotel/per-diem caps & formula-safe CSV")}</p>
          </div>
        </div>
        <button type="button" onClick={downloadCsv} disabled={exporting || !items.length} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-emerald-700 text-white text-xs font-bold hover:opacity-90 disabled:opacity-50">
          <Download className="w-3.5 h-3.5" /> {exporting ? t("מייצא...", "Exporting...") : t("ייצוא CSV (Excel)", "Export CSV")}
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
        <input value={name} onChange={(e) => setName(e.target.value)} aria-label="Trip name" className="px-3 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink" />
        <label className="flex items-center justify-between gap-2 px-3 py-1.5 rounded-xl bg-elevated border border-hairline text-xs text-ink-muted">
          <span>{t("תקרת אש״ל", "Per-diem")}</span>
          <input type="number" min={1} value={perDiem} onChange={(e) => setPerDiem(Math.max(1, Number(e.target.value) || 320))} dir="ltr" className="w-20 px-2 py-1 rounded-lg bg-surface border border-hairline text-ink tabular-nums" />
        </label>
        <label className="flex items-center justify-between gap-2 px-3 py-1.5 rounded-xl bg-elevated border border-hairline text-xs text-ink-muted">
          <span>{t("תקרת מלון", "Hotel cap")}</span>
          <input type="number" min={1} value={hotelCap} onChange={(e) => setHotelCap(Math.max(1, Number(e.target.value) || 900))} dir="ltr" className="w-20 px-2 py-1 rounded-lg bg-surface border border-hairline text-ink tabular-nums" />
        </label>
      </div>

      <div className="p-3.5 rounded-2xl bg-elevated/80 border border-hairline space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="inline-flex items-center gap-1 text-emerald-800 dark:text-emerald-300 font-bold"><CheckCircle2 className="w-3.5 h-3.5" />{t("עבודה", "Work")}: <span dir="ltr" className="tabular-nums">₪{reimbIls.toFixed(2)} (${(reimbIls / FX_USD).toFixed(0)} · €{(reimbIls / FX_EUR).toFixed(0)})</span></span>
          <span className="inline-flex items-center gap-1 text-sky-800 dark:text-sky-300 font-bold"><Umbrella className="w-3.5 h-3.5" />{t("אישי", "Personal")}: <span dir="ltr" className="tabular-nums">₪{personalIls.toFixed(2)} (${(personalIls / FX_USD).toFixed(0)} · €{(personalIls / FX_EUR).toFixed(0)})</span></span>
        </div>
        <div className="h-3 rounded-full bg-sky-500/30 border border-hairline overflow-hidden flex" dir="ltr">
          <div className="h-full bg-emerald-600 transition-all duration-300" style={{ width: `${workPct}%` }} />
        </div>
      </div>

      <form onSubmit={addItem} className="grid grid-cols-2 sm:grid-cols-12 gap-2">
        <input value={dateStr} onChange={(e) => setDateStr(e.target.value)} placeholder="DD/MM/YYYY" dir="ltr" className="col-span-1 sm:col-span-2 px-2 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink tabular-nums" />
        <select value={category} onChange={(e) => setCategory(e.target.value as ExpenseCategory)} className="col-span-1 sm:col-span-2 px-2 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink">
          {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{dir === "rtl" ? c.he : c.en}</option>)}
        </select>
        <input value={desc} onChange={(e) => setDesc(e.target.value)} placeholder={t("תיאור הוצאה", "Description")} className="col-span-2 sm:col-span-3 px-3 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink" />
        <input type="number" step="0.01" min="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="₪" dir="ltr" className="col-span-1 sm:col-span-2 px-2 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink tabular-nums" />
        <label className="col-span-1 sm:col-span-1 flex items-center justify-center gap-1 text-[11px] text-ink-muted bg-elevated border border-hairline rounded-xl px-1">
          <input type="checkbox" checked={isWorkDay} onChange={(e) => setIsWorkDay(e.target.checked)} /> {t("עב׳", "W")}
        </label>
        <button type="submit" disabled={Boolean(stageNote)} className="col-span-2 sm:col-span-2 min-h-[36px] inline-flex items-center justify-center gap-1 rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold hover:opacity-90">
          <Plus className="w-3.5 h-3.5" /> {t("הוסף", "Add")}
        </button>
      </form>

      {err && <p className="text-xs text-rose-700 dark:text-rose-300 flex items-center gap-1.5"><AlertTriangle className="w-4 h-4" />{err}</p>}

      {result && result.items.length > 0 && (
        <div className="overflow-x-auto rounded-2xl border border-hairline">
          <table className="w-full text-xs">
            <thead className="bg-elevated text-ink-muted">
              <tr>
                <th className="p-2.5 text-start">{t("תיאור", "Item")}</th>
                <th className="p-2.5 text-center" dir="ltr">{t("תאריך", "Date")}</th>
                <th className="p-2.5 text-center" dir="ltr">{t("חברה ₪", "Work ₪")}</th>
                <th className="p-2.5 text-center" dir="ltr">{t("אישי ₪", "Pers ₪")}</th>
                <th className="p-2.5 text-center">{t("סטטוס", "Status")}</th>
                <th className="p-2.5 w-8" />
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {result.items.map((r, idx) => (
                <tr key={`${r.date_str}-${r.description}-${idx}`} className="bg-surface/60">
                  <td className="p-2.5 text-ink font-medium">{r.description}</td>
                  <td className="p-2.5 text-center text-ink-muted tabular-nums" dir="ltr">{r.date_str}</td>
                  <td className="p-2.5 text-center tabular-nums font-bold text-emerald-700 dark:text-emerald-300" dir="ltr">₪{r.reimbursable_ils.toFixed(2)}</td>
                  <td className="p-2.5 text-center tabular-nums text-sky-700 dark:text-sky-300" dir="ltr">₪{r.personal_ils.toFixed(2)}</td>
                  <td className="p-2.5 text-center"><span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${STATUS_BADGE[r.policy_status].cls}`}>{dir === "rtl" ? STATUS_BADGE[r.policy_status].he : STATUS_BADGE[r.policy_status].en}</span></td>
                  <td className="p-2.5 text-center"><button type="button" onClick={() => setItems((p) => p.filter((_, i) => i !== idx))} aria-label="Remove item" className="text-ink-muted hover:text-rose-600"><Trash2 className="w-3.5 h-3.5" /></button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className="text-[11px] leading-relaxed text-ink-muted bg-amber-500/8 border border-amber-500/20 rounded-xl p-2.5">
        ⚠️ {result?.disclaimer_he || DEFAULT_DISCLAIMER_HE}
      </p>
    </section>
  );
};
