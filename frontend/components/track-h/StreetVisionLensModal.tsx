"use client";

import React, { useRef, useState } from "react";
import { AlertTriangle, Camera, CheckCircle2, Lock, ShieldAlert, Sparkles, Upload, X } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import {
  LENS_CATEGORY_OPTIONS, MAX_LENS_IMAGE_BYTES,
  type StreetLensCategory, type StreetLensResponse, type StreetLensVerdict,
} from "@/lib/schemas/streetLensSchemas";

export interface StreetVisionLensModalProps {
  isOpen: boolean;
  onClose: () => void;
  defaultCategory?: StreetLensCategory;
}

const VERDICT_META: Record<StreetLensVerdict, { cls: string; he: string; en: string; Icon: typeof CheckCircle2 }> = {
  SAFE_CLEAR: { cls: "bg-emerald-500/10 border-emerald-500/35 text-emerald-700 dark:text-emerald-300", he: "🟢 מותר / ברור", en: "Safe / Clear", Icon: CheckCircle2 },
  CAUTION: { cls: "bg-amber-500/10 border-amber-500/35 text-amber-800 dark:text-amber-300", he: "🟡 שים לב", en: "Caution", Icon: AlertTriangle },
  RISK_WARNING: { cls: "bg-rose-500/10 border-rose-500/35 text-rose-700 dark:text-rose-300", he: "🔴 אזהרת קנס / אלרגן", en: "Risk Warning", Icon: ShieldAlert },
};

export const StreetVisionLensModal: React.FC<StreetVisionLensModalProps> = ({
  isOpen, onClose, defaultCategory = "transit_kiosk",
}) => {
  const { dir, t } = useLocale();
  const isHe = dir === "rtl";
  const inputRef = useRef<HTMLInputElement>(null);
  const [category, setCategory] = useState<StreetLensCategory>(defaultCategory);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [result, setResult] = useState<StreetLensResponse | null>(null);

  if (!isOpen) return null;

  const analyzeFile = async (file: File) => {
    setErr(null);
    setResult(null);
    if (file.size > MAX_LENS_IMAGE_BYTES) {
      setErr(t("גודל התמונה חורג ממגבלת 5MB.", "Image exceeds the 5 MB limit."));
      return;
    }
    setLoading(true);
    try {
      const form = new FormData();
      form.append("file", file, file.name);
      form.append("category_hint", category);
      const res = await fetch("/api/vision/street-lens", { method: "POST", body: form });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || t("הפענוח נכשל.", "Analysis failed."));
      setResult(json as StreetLensResponse);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : t("שגיאה בפענוח התמונה.", "Image decoding error."));
    } finally { setLoading(false); }
  };

  const vm = result ? VERDICT_META[result.verdict] : null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-3 sm:p-4" role="dialog" aria-modal="true" dir={dir}>
      <div className="w-full max-w-xl max-h-[90vh] overflow-y-auto rounded-3xl border border-hairline bg-[#FAF8F5] dark:bg-[#0B0F17] p-5 sm:p-6 shadow-2xl space-y-4">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-sky-500/10 text-sky-700 dark:text-sky-300 border border-sky-500/25">
              <Camera className="w-5 h-5" />
            </div>
            <div>
              <h2 className="font-bold text-ink text-base">{t("עדשת רחוב AR — כרטיסים, שלטים ותרופות", "Street Vision Lens (AR)")}</h2>
              <p className="text-[11px] text-ink-muted flex items-center gap-1">
                <Lock className="w-3 h-3 shrink-0" />
                {t("עיבוד בזיכרון בלבד (עד 5MB) — אפס שמירה לדיסק או ל-DB", "RAM-only (<=5MB) — zero disk or DB persistence")}
              </p>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Close" className="p-1.5 rounded-xl bg-elevated hover:bg-surface border border-hairline text-ink-muted">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {LENS_CATEGORY_OPTIONS.map((opt) => (
            <button key={opt.value} type="button" onClick={() => setCategory(opt.value)}
              className={`min-h-[32px] px-3 py-1 rounded-full text-[11px] font-semibold border transition ${category === opt.value ? "bg-brand text-white dark:text-slate-950 border-brand" : "bg-elevated border-hairline text-ink-muted hover:border-hairline-strong"}`}>
              {isHe ? opt.labelHe : opt.labelEn}
            </button>
          ))}
        </div>

        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => { e.preventDefault(); const f = e.dataTransfer.files?.[0]; if (f) analyzeFile(f); }}
          onClick={() => inputRef.current?.click()}
          className="cursor-pointer rounded-2xl border-2 border-dashed border-hairline-strong hover:border-brand bg-elevated/60 p-5 text-center space-y-2 transition"
        >
          <input ref={inputRef} type="file" accept="image/*" capture="environment" className="hidden"
            onChange={(e) => { const f = e.target.files?.[0]; if (f) analyzeFile(f); e.target.value = ""; }} />
          <Upload className="w-6 h-6 mx-auto text-brand" />
          <div className="text-xs font-semibold text-ink">
            {loading ? t("מפענח תמונה בזיכרון...", "Analyzing image in RAM...") : t("צלמו במצלמה אחורית או גררו JPEG/PNG/WEBP (עד 5MB)", "Capture with rear camera or drop JPEG/PNG/WEBP (<=5MB)")}
          </div>
          <div className="text-[10px] text-ink-subtle flex items-center justify-center gap-1">
            <Sparkles className="w-3 h-3" />{t("תומך ZTL, קיוסקי מטרו, מרכיבי סופר ותוויות OTC", "Supports ZTL, transit kiosks, kosher/allergens & OTC")}
          </div>
        </div>

        {err && <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-700 dark:text-rose-300">{err}</div>}

        {result && vm && (
          <div className="space-y-3">
            <div className={`p-3.5 rounded-2xl border space-y-1.5 ${vm.cls}`}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-bold text-xs flex items-center gap-1.5"><vm.Icon className="w-4 h-4 shrink-0" />{isHe ? vm.he : vm.en}</span>
                {result.date_formatted && <span dir="ltr" className="text-[10px] font-mono tabular-nums opacity-80">{result.date_formatted}</span>}
              </div>
              <div className="font-bold text-sm text-ink">{isHe ? result.headline_he : (result.headline_en || result.headline_he)}</div>
              <div dir="ltr" className="text-[11px] font-mono bg-surface/60 rounded-lg px-2 py-1 border border-hairline text-ink-muted">{result.detected_original_text}</div>
            </div>

            {result.estimated_fine_or_price_ils != null && (
              <div dir="ltr" className="flex flex-wrap items-center gap-3 text-xs font-bold tabular-nums px-3 py-2 rounded-xl bg-elevated border border-hairline text-ink">
                <span>₪{result.estimated_fine_or_price_ils.toLocaleString("en-US", { maximumFractionDigits: 0 })}</span>
                {result.estimated_fine_or_price_usd != null && <span className="text-ink-muted">${result.estimated_fine_or_price_usd.toFixed(0)}</span>}
                {result.estimated_fine_or_price_eur != null && <span className="text-ink-muted">€{result.estimated_fine_or_price_eur.toFixed(0)}</span>}
              </div>
            )}

            <ol className="space-y-1.5 text-xs text-ink bg-elevated rounded-2xl p-3.5 border border-hairline">
              {(isHe ? result.step_by_step_he : (result.step_by_step_en.length ? result.step_by_step_en : result.step_by_step_he)).map((step, i) => (
                <li key={i} className="leading-relaxed">{step}</li>
              ))}
            </ol>

            {result.risk_flags_he.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {result.risk_flags_he.map((flag, i) => (
                  <span key={i} className="px-2.5 py-1 rounded-full bg-rose-500/10 border border-rose-500/25 text-[11px] font-semibold text-rose-700 dark:text-rose-300">{flag}</span>
                ))}
              </div>
            )}

            {result.disclaimer_he && (
              <p className="text-[11px] p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-900 dark:text-amber-200 leading-relaxed">
                ⚠️ {isHe ? result.disclaimer_he : (result.disclaimer_en || result.disclaimer_he)}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
