"use client";

import React, { useState } from "react";
import { Check, Copy, Dna, Download, ShieldAlert, ShieldCheck } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import {
  toJsonLdPassport,
  type DnaCurrency,
  type KosherLevel,
  type TravelerDnaInput,
  type TravelerDnaPassport,
  type TravelerDnaVerifyResponse,
} from "@/lib/schemas/travelerDnaSchemas";

export interface TravelerDnaCardProps {
  initialPreferences?: Partial<TravelerDnaInput>;
}

const DEFAULT_PREFS: TravelerDnaInput = {
  pace_score: 60, luxury_score: 55, culinary_score: 70, quiet_sleep_priority: 75,
  max_daily_walk_km: 8, kosher_level: "none", shabbat_observant: false,
  preferred_currency: "ILS", allergies_tags: [],
};

const SLIDERS = [
  { key: "pace_score", he: "קצב טיול", en: "Trip Pace", hintHe: "רגוע ↔ אינטנסיבי" },
  { key: "luxury_score", he: "רמת יוקרה", en: "Luxury Tier", hintHe: "פרקטי ↔ בוטיק" },
  { key: "culinary_score", he: "מיקוד קולינרי", en: "Culinary Focus", hintHe: "פשוט ↔ גורמה" },
  { key: "quiet_sleep_priority", he: "שקט לשינה", en: "Quiet Sleep", hintHe: "מרכז חי ↔ שקט מוחלט" },
] as const;

export const TravelerDnaCard: React.FC<TravelerDnaCardProps> = ({ initialPreferences }) => {
  const { dir, t } = useLocale();
  const [prefs, setPrefs] = useState<TravelerDnaInput>({ ...DEFAULT_PREFS, ...initialPreferences });
  const [allergiesText, setAllergiesText] = useState((initialPreferences?.allergies_tags ?? []).join(", "));
  const [passport, setPassport] = useState<TravelerDnaPassport | null>(null);
  const [verifyRes, setVerifyRes] = useState<TravelerDnaVerifyResponse | null>(null);
  const [stageMsg, setStageMsg] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const buildPayload = (): TravelerDnaInput => ({
    ...prefs,
    allergies_tags: allergiesText.split(",").map((s) => s.trim()).filter(Boolean).slice(0, 10),
  });

  const exportPassport = async (): Promise<TravelerDnaPassport | null> => {
    setBusy(true); setError(null); setVerifyRes(null);
    setStageMsg("[STAGE: TRAVELER_DNA] מסנן PII וחותם HMAC-SHA256...");
    try {
      const res = await fetch("/api/profile/traveler-dna", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload()),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Export failed");
      const signed = data as TravelerDnaPassport;
      setPassport(signed);
      setStageMsg(`[STAGE: TRAVELER_DNA] ${signed.persona_label_he}`);
      return signed;
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t("שגיאה בייצוא הדרכון", "Export failed"));
      setStageMsg(null);
      return null;
    } finally { setBusy(false); }
  };

  const handleCopyJsonLd = async () => {
    const signed = await exportPassport();
    if (!signed || typeof navigator === "undefined" || !navigator.clipboard) return;
    await navigator.clipboard.writeText(JSON.stringify(toJsonLdPassport(signed), null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadJsonLd = async () => {
    const signed = passport ?? (await exportPassport());
    if (!signed) return;
    const blob = new Blob([JSON.stringify(toJsonLdPassport(signed), null, 2)], { type: "application/ld+json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "traveler-dna-passport.jsonld"; a.click();
    URL.revokeObjectURL(url);
  };

  const handleVerify = async () => {
    if (!passport) return;
    setBusy(true); setStageMsg("[STAGE: TRAVELER_DNA] מאמת חתימת HMAC-SHA256...");
    try {
      const res = await fetch("/api/profile/traveler-dna?action=verify", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(passport),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Verify failed");
      setVerifyRes(data as TravelerDnaVerifyResponse);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t("אימות נכשל", "Verification failed"));
    } finally { setBusy(false); }
  };

  return (
    <section dir={dir} className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-amber-500/12 text-amber-800 dark:text-amber-300 border border-amber-500/25 shrink-0">
            <Dna className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">{t("דרכון Traveler DNA נייד (A2A)", "Portable Traveler DNA Passport")}</h3>
            <p className="text-xs text-ink-muted">{t("פרופיל טעם חתום ללא PII לשיתוף בין סוכני AI", "Zero-PII HMAC-signed JSON-LD taste vector")}</p>
          </div>
        </div>
        <span className="px-2.5 py-1 rounded-full text-[11px] font-bold border bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border-emerald-500/30 tabular-nums" dir="ltr">Zero-PII · v1.0.0</span>
      </header>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {SLIDERS.map(({ key, he, en, hintHe }) => (
          <label key={key} className="p-3 rounded-2xl bg-elevated/80 border border-hairline space-y-1.5 block">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-ink">{t(he, en)}</span>
              <span className="font-bold text-amber-700 dark:text-amber-300 tabular-nums" dir="ltr">{prefs[key]}/100</span>
            </div>
            <input type="range" min={0} max={100} value={prefs[key]} onChange={(e) => setPrefs((p) => ({ ...p, [key]: Number(e.target.value) }))} className="w-full accent-amber-600" />
            <span className="block text-[10px] text-ink-muted">{t(hintHe, "0 ↔ 100")}</span>
          </label>
        ))}
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
        <label className="space-y-1">
          <span className="text-ink-muted">{t("הליכה (ק״מ)", "Max Walk (km)")}</span>
          <input type="number" min={1} max={30} step={0.5} value={prefs.max_daily_walk_km} onChange={(e) => setPrefs((p) => ({ ...p, max_daily_walk_km: Math.max(1, Math.min(30, Number(e.target.value) || 8)) }))} dir="ltr" className="w-full px-2.5 py-2 rounded-xl bg-elevated border border-hairline text-ink tabular-nums" />
        </label>
        <label className="space-y-1">
          <span className="text-ink-muted">{t("כשרות", "Kosher")}</span>
          <select value={prefs.kosher_level} onChange={(e) => setPrefs((p) => ({ ...p, kosher_level: e.target.value as KosherLevel }))} className="w-full px-2 py-2 rounded-xl bg-elevated border border-hairline text-ink">
            <option value="none">{t("ללא", "None")}</option>
            <option value="kosher_style">{t("סגנון כשר", "Kosher Style")}</option>
            <option value="strict_glatt">{t("גלאט", "Strict Glatt")}</option>
          </select>
        </label>
        <label className="space-y-1">
          <span className="text-ink-muted">{t("מטבע", "Currency")}</span>
          <select value={prefs.preferred_currency} onChange={(e) => setPrefs((p) => ({ ...p, preferred_currency: e.target.value as DnaCurrency }))} dir="ltr" className="w-full px-2 py-2 rounded-xl bg-elevated border border-hairline text-ink tabular-nums">
            <option value="ILS">ILS (₪)</option>
            <option value="USD">USD ($)</option>
            <option value="EUR">EUR (€)</option>
          </select>
        </label>
        <label className="flex items-end pb-2 gap-2 cursor-pointer">
          <input type="checkbox" checked={prefs.shabbat_observant} onChange={(e) => setPrefs((p) => ({ ...p, shabbat_observant: e.target.checked }))} className="accent-amber-600 w-4 h-4" />
          <span className="font-medium text-ink">{t("שומר שבת", "Shabbat")}</span>
        </label>
      </div>

      <input value={allergiesText} onChange={(e) => setAllergiesText(e.target.value)} placeholder={t("אלרגיות/תגיות מופרדות בפסיק (מיילים, טלפונים וכרטיסים נמחקים אוטומטית)", "Allergy tags, comma-separated (PII auto-scrubbed)")} className="w-full px-3 py-2 rounded-xl bg-elevated border border-hairline text-xs text-ink" />

      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={busy} onClick={handleCopyJsonLd} className="min-h-[40px] flex-1 inline-flex items-center justify-center gap-1.5 px-4 rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold hover:opacity-90 disabled:opacity-60">
          {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
          {copied ? t("הועתק JSON-LD!", "JSON-LD Copied!") : t("ייצא דרכון A2A (ללא PII)", "Export A2A Passport (Zero-PII)")}
        </button>
        <button type="button" disabled={busy} onClick={handleDownloadJsonLd} className="min-h-[40px] inline-flex items-center gap-1.5 px-3 rounded-xl bg-elevated border border-hairline text-xs font-semibold text-ink hover:border-amber-500/40">
          <Download className="w-4 h-4" /> <span dir="ltr">.jsonld</span>
        </button>
        {passport && (
          <button type="button" disabled={busy} onClick={handleVerify} className="min-h-[40px] inline-flex items-center gap-1.5 px-3 rounded-xl bg-elevated border border-hairline text-xs font-semibold text-ink">
            <ShieldCheck className="w-4 h-4" /> {t("אמת חתימה", "Verify")}
          </button>
        )}
      </div>

      {stageMsg && <p className="text-[11px] font-mono text-amber-800 dark:text-amber-300 bg-amber-500/8 border border-amber-500/20 rounded-xl px-3 py-2" dir="ltr">{stageMsg}</p>}
      {error && <p className="text-xs text-rose-700 dark:text-rose-300 flex items-center gap-1.5"><ShieldAlert className="w-4 h-4" />{error}</p>}
      {passport && (
        <div className="p-3 rounded-2xl bg-elevated/70 border border-hairline text-xs flex flex-wrap items-center justify-between gap-2">
          <div><span className="text-ink-muted">{t("פרסונה: ", "Persona: ")}</span><strong className="text-ink">{passport.persona_label_he}</strong> · <span className="tabular-nums text-ink-muted" dir="ltr">{passport.issued_at_date}</span></div>
          <code className="text-[11px] text-ink-muted tabular-nums" dir="ltr">sha256:{passport.signature_sha256.slice(0, 14)}…</code>
        </div>
      )}
      {verifyRes && (
        <p className={`text-xs font-semibold flex items-center gap-1.5 ${verifyRes.valid ? "text-emerald-700 dark:text-emerald-300" : "text-rose-700 dark:text-rose-300"}`}>
          {verifyRes.valid ? <ShieldCheck className="w-4 h-4" /> : <ShieldAlert className="w-4 h-4" />}
          {verifyRes.valid ? t("חתימה תקינה — הדרכון נקי מ-PII ולא שונה.", "Signature valid — Zero-PII verified.") : `${t("אימות נכשל: ", "Invalid: ")}${verifyRes.reason}`}
        </p>
      )}
    </section>
  );
};
