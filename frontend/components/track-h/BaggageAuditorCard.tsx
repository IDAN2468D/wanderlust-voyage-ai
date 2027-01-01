"use client";

import React, { useState } from "react";
import { AlertTriangle, Camera, CheckCircle2, Luggage, ShieldAlert, Sparkles } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import {
  type BaggageAuditResponse,
  type FareTier,
  MAX_BAGGAGE_IMAGE_BYTES,
  TLV_AIRLINES,
} from "@/lib/schemas/baggageAuditorSchemas";

export interface BaggageAuditorCardProps {
  initialAirline?: string;
  initialDate?: string;
}

const DEFAULT_DISCLAIMER_HE =
  'מידע בלבד: מדיניות המידות, המשקל והקנסות בשער עשויה להשתנות. יש לאמת סופית באתר הרשמי של חברת התעופה לפני ההגעה לנתב"ג. תמונות מעובדות בזיכרון בלבד ואינן נשמרות.';

const VERDICT_META = {
  PASS: { he: "עובר — תקין", en: "PASS — Compliant", cls: "bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border-emerald-500/30", bar: "bg-emerald-500", pct: 25 },
  BORDERLINE: { he: "גבולי — שים לב", en: "BORDERLINE", cls: "bg-amber-500/12 text-amber-800 dark:text-amber-300 border-amber-500/30", bar: "bg-amber-500", pct: 62 },
  GATE_FINE_RISK: { he: "סיכון קנס בשער!", en: "GATE FINE RISK", cls: "bg-rose-500/12 text-rose-800 dark:text-rose-300 border-rose-500/30", bar: "bg-rose-500", pct: 95 },
} as const;

const TIER_LABELS: { id: FareTier; he: string; en: string }[] = [
  { id: "basic_personal", he: "תיק אישי (Basic)", en: "Personal Item" },
  { id: "cabin_priority", he: "טרולי / Priority", en: "Cabin Priority" },
  { id: "checked_20kg", he: "מזוודה (Checked)", en: "Checked 20kg" },
];

export const BaggageAuditorCard: React.FC<BaggageAuditorCardProps> = ({
  initialAirline = "Wizz Air",
  initialDate,
}) => {
  const { dir, t } = useLocale();
  const [airline, setAirline] = useState(
    (TLV_AIRLINES as readonly string[]).includes(initialAirline) ? initialAirline : "Wizz Air"
  );
  const [fareTier, setFareTier] = useState<FareTier>("basic_personal");
  const [lengthCm, setLengthCm] = useState("55");
  const [widthCm, setWidthCm] = useState("40");
  const [depthCm, setDepthCm] = useState("20");
  const [weightKg, setWeightKg] = useState("9.5");
  const [photo, setPhoto] = useState<File | null>(null);
  const [stageMsg, setStageMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BaggageAuditResponse | null>(null);

  const runAudit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setStageMsg("[STAGE: BAGGAGE_AUDITOR] מאמת מידות מול מדיניות החברה...");
    try {
      const form = new FormData();
      form.append("airline", airline);
      form.append("fare_tier", fareTier);
      form.append("length_cm", lengthCm);
      form.append("width_cm", widthCm);
      form.append("depth_cm", depthCm);
      form.append("weight_kg", weightKg);
      if (initialDate && /^\d{2}\/\d{2}\/\d{4}$/.test(initialDate)) {
        form.append("flight_date", initialDate);
      }
      if (photo) form.append("file", photo, photo.name);

      const res = await fetch("/api/baggage/audit?stream=true", { method: "POST", body: form });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || "Audit failed");
      }
      const ctype = res.headers.get("content-type") || "";
      if (ctype.includes("text/event-stream")) {
        const text = await res.text();
        const dataLine = text.split("\n").find((l) => l.startsWith("data: "));
        if (dataLine) {
          const parsed = JSON.parse(dataLine.slice(6));
          setStageMsg(parsed.tag || "[STAGE: BAGGAGE_AUDITOR]");
          setResult(parsed.result as BaggageAuditResponse);
        }
      } else {
        setResult((await res.json()) as BaggageAuditResponse);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("שגיאה בבדיקת הכבודה", "Baggage audit error"));
    } finally {
      setBusy(false);
    }
  };

  const meta = VERDICT_META[result?.verdict ?? "PASS"];
  const handleFile = (file: File | null) => {
    if (file && file.size > MAX_BAGGAGE_IMAGE_BYTES) {
      setError(t("תמונה גדולה מ-5MB", "Image exceeds 5MB limit"));
      return;
    }
    setError(null);
    setPhoto(file);
  };

  return (
    <section dir={dir} className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-indigo-500/12 text-indigo-800 dark:text-indigo-300 border border-indigo-500/25">
            <Luggage className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-ink text-sm sm:text-base">{t("בודק כבודה וחיסכון קנס שער (15 חברות נתב\"ג)", "Airline Baggage Vision Auditor (15 TLV Carriers)")}</h3>
            <p className="text-xs text-ink-muted">{t("השוואת צירים ממוינת + צילום מזוודה בזיכרון בלבד", "Sorted-axis rule check + RAM-only photo audit")}</p>
          </div>
        </div>
        {result && <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold border ${meta.cls}`}>{dir === "rtl" ? meta.he : meta.en}</span>}
      </div>

      <form onSubmit={runAudit} className="grid grid-cols-2 sm:grid-cols-12 gap-2.5">
        <select value={airline} onChange={(e) => setAirline(e.target.value)} className="col-span-2 sm:col-span-4 px-3 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink">
          {TLV_AIRLINES.map((a) => <option key={a} value={a}>{a}</option>)}
        </select>
        <select value={fareTier} onChange={(e) => setFareTier(e.target.value as FareTier)} className="col-span-2 sm:col-span-4 px-3 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink">
          {TIER_LABELS.map((tl) => <option key={tl.id} value={tl.id}>{dir === "rtl" ? tl.he : tl.en}</option>)}
        </select>
        <label className="col-span-2 sm:col-span-4 px-3 py-2 rounded-xl bg-elevated border border-dashed border-hairline text-xs text-ink-muted flex items-center justify-center gap-1.5 cursor-pointer hover:text-ink">
          <Camera className="w-3.5 h-3.5 shrink-0" />
          <span className="truncate">{photo ? photo.name : t("תמונה אופציונלית (≤5MB)", "Optional photo (≤5MB)")}</span>
          <input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => handleFile(e.target.files?.[0] ?? null)} />
        </label>
        {[
          { val: lengthCm, set: setLengthCm, lbl: "L (cm)" },
          { val: widthCm, set: setWidthCm, lbl: "W (cm)" },
          { val: depthCm, set: setDepthCm, lbl: "D (cm)" },
          { val: weightKg, set: setWeightKg, lbl: "kg" },
        ].map((f) => (
          <label key={f.lbl} className="col-span-1 sm:col-span-2 text-[10px] text-ink-muted space-y-1">
            <span dir="ltr" className="block">{f.lbl}</span>
            <input type="number" step="0.1" value={f.val} onChange={(e) => f.set(e.target.value)} dir="ltr" className="w-full px-2.5 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink tabular-nums" />
          </label>
        ))}
        <button type="submit" disabled={busy} className="col-span-2 sm:col-span-4 self-end min-h-[36px] inline-flex items-center justify-center gap-1.5 rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold hover:opacity-90">
          <Sparkles className="w-3.5 h-3.5" />{busy ? t("בודק...", "Auditing...") : t("בדוק כבודה", "Audit Bag")}
        </button>
      </form>

      {busy && stageMsg && <p className="text-[11px] font-mono text-indigo-700 dark:text-indigo-300" dir="ltr">{stageMsg}</p>}
      {error && <p className="text-xs text-rose-700 dark:text-rose-300 flex items-center gap-1.5"><AlertTriangle className="w-4 h-4" />{error}</p>}

      {result && (
        <div className="space-y-3 p-3.5 rounded-2xl bg-elevated/80 border border-hairline">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="text-ink font-semibold flex items-center gap-1.5">
              {result.verdict === "PASS" ? <CheckCircle2 className="w-4 h-4 text-emerald-600" /> : <ShieldAlert className="w-4 h-4 text-rose-600" />}
              {result.airline_normalized}
            </span>
            <span className="font-mono text-ink-muted tabular-nums" dir="ltr">{result.allowed_dims_cm} cm · {result.allowed_weight_kg} kg</span>
          </div>
          <div className="h-2.5 rounded-full bg-surface border border-hairline overflow-hidden" dir="ltr">
            <div className={`h-full transition-all duration-300 ${meta.bar}`} style={{ width: `${meta.pct}%` }} />
          </div>
          {(result.gate_penalty_cost_ils > 0 || result.potential_savings_ils > 0) && (
            <div className="grid grid-cols-3 gap-2 text-center text-xs">
              <div className="p-2 rounded-xl bg-surface border border-hairline">
                <div className="text-[10px] text-ink-muted">{t("שדרוג אונליין", "Online")}</div>
                <div className="font-bold text-ink tabular-nums" dir="ltr">₪{result.online_upgrade_cost_ils.toFixed(0)}</div>
              </div>
              <div className="p-2 rounded-xl bg-surface border border-hairline">
                <div className="text-[10px] text-ink-muted">{t("קנס בשער", "Gate Fine")}</div>
                <div className="font-bold text-rose-700 dark:text-rose-300 tabular-nums" dir="ltr">₪{result.gate_penalty_cost_ils.toFixed(0)}</div>
              </div>
              <div className="p-2 rounded-xl bg-emerald-500/10 border border-emerald-500/25">
                <div className="text-[10px] text-emerald-800 dark:text-emerald-300">{t("חיסכון", "Savings")}</div>
                <div className="font-extrabold text-emerald-700 dark:text-emerald-300 tabular-nums" dir="ltr">₪{result.potential_savings_ils.toFixed(0)}</div>
              </div>
            </div>
          )}
          {result.photo_warnings_he.length > 0 && (
            <ul className="space-y-1 text-xs text-amber-800 dark:text-amber-300">
              {result.photo_warnings_he.map((w, i) => <li key={i}>📷 {w}</li>)}
            </ul>
          )}
          <ul className="space-y-1 text-xs text-ink-muted list-disc list-inside">
            {result.packing_tips_he.map((tip, i) => <li key={i}>{tip}</li>)}
          </ul>
        </div>
      )}

      <p className="text-[11px] leading-relaxed text-ink-muted bg-amber-500/8 border border-amber-500/20 rounded-xl p-2.5">
        ⚠️ {result?.disclaimer_he || DEFAULT_DISCLAIMER_HE}
      </p>
    </section>
  );
};
