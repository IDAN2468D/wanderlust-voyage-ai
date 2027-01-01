"use client";

import React, { useState } from "react";
import { Accessibility, Baby, CheckCircle2, Clock, Footprints, Info, ShieldAlert, Users } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import {
  AGE_GROUP_OPTIONS,
  FamilyBalanceResponseSchema,
  type AgeGroup,
  type FamilyBalanceResponse,
  type FrictionLevel,
} from "@/lib/schemas/familyBalancerSchemas";

export interface FamilyBalancerCardProps {
  initialCity?: string;
  initialActivities?: string[];
}

const FRICTION_STYLE: Record<FrictionLevel, { cls: string; he: string; en: string }> = {
  EASY: { cls: "bg-emerald-500/10 border-emerald-500/30 text-emerald-800 dark:text-emerald-300", he: "נוח ונגיש", en: "Easy" },
  MODERATE: { cls: "bg-amber-500/10 border-amber-500/30 text-amber-800 dark:text-amber-300", he: "בינוני", en: "Moderate" },
  HIGH_FRICTION: { cls: "bg-rose-500/10 border-rose-500/30 text-rose-800 dark:text-rose-300", he: "מאמץ גבוה", en: "High friction" },
};
const DEFAULT_ACTIVITIES = ["Acropolis Hill", "Acropolis Museum", "Plaka Market"];

export const FamilyBalancerCard: React.FC<FamilyBalancerCardProps> = ({
  initialCity = "Athens",
  initialActivities = DEFAULT_ACTIVITIES,
}) => {
  const { dir, t } = useLocale();
  const isHe = dir === "rtl";
  const [city, setCity] = useState(initialCity);
  const [ageGroups, setAgeGroups] = useState<AgeGroup[]>(["toddler_0_3", "adult", "senior_65_plus"]);
  const [stepFree, setStepFree] = useState(true);
  const [activitiesText, setActivitiesText] = useState(
    (initialActivities.length > 0 ? initialActivities : DEFAULT_ACTIVITIES).slice(0, 8).join(", ")
  );
  const [stageNote, setStageNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<FamilyBalanceResponse | null>(null);

  const toggleGroup = (grp: AgeGroup) =>
    setAgeGroups((prev) => (prev.includes(grp) ? (prev.length > 1 ? prev.filter((g) => g !== grp) : prev) : [...prev, grp]));

  const runBalance = async () => {
    const acts = activitiesText.split(/[,;\n]/).map((s) => s.trim()).filter(Boolean).slice(0, 12);
    if (city.trim().length < 2 || acts.length === 0) {
      setError(t("נא להזין עיר ולפחות פעילות אחת.", "Please enter a city and at least one activity."));
      return;
    }
    setError(null);
    setStageNote("[STAGE: FAMILY_BALANCER] מחשב תקרת הליכה, חלון מנוחה ודגלי נגישות...");
    try {
      const res = await fetch("/api/trips/family-balance", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city: city.trim(), age_groups: ageGroups, needs_stroller_or_step_free: stepFree, planned_activities: acts,
        }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || t("חישוב האיזון נכשל", "Balancing failed"));
      const parsed = FamilyBalanceResponseSchema.safeParse(json);
      setResult(parsed.success ? parsed.data : (json as FamilyBalanceResponse));
    } catch (e) {
      setError(e instanceof Error ? e.message : t("השירות אינו זמין כרגע", "Service unavailable"));
    } finally {
      setStageNote(null);
    }
  };

  const walkPct = result ? Math.min(100, Math.round((result.recommended_max_walk_km / 10) * 100)) : 0;

  return (
    <section dir={dir} className="rounded-3xl p-4 sm:p-6 bg-[#FAF8F5] dark:bg-[#0B0F17] text-ink border border-hairline shadow-sm space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-brand-soft text-brand border border-brand/25"><Users className="w-5 h-5" /></div>
          <div>
            <h3 className="font-serif font-bold text-sm sm:text-base">{t("איזון משפחה, עגלות ונגישות רב-דורית", "Family, Stroller & Multi-Gen Balancer")}</h3>
            <p className="text-[11px] text-ink-muted">{t("תקרת הליכה בטוחה, חלונות מנוחה אחה״צ ודגלי מדרגות/מעליות", "Safe walking caps, afternoon nap windows & step-free flags")}</p>
          </div>
        </div>
        <button type="button" onClick={() => setStepFree((v) => !v)}
          className={`min-h-[36px] px-3 rounded-full border text-xs font-semibold inline-flex items-center gap-1.5 transition ${stepFree ? "bg-emerald-500/15 border-emerald-500/35 text-emerald-800 dark:text-emerald-300" : "bg-surface border-hairline text-ink-muted"}`}>
          <Baby className="w-3.5 h-3.5" /><Accessibility className="w-3.5 h-3.5" />{t("עגלה / ללא מדרגות", "Stroller / Step-Free")}
        </button>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {AGE_GROUP_OPTIONS.map((opt) => {
          const active = ageGroups.includes(opt.value);
          return (
            <button key={opt.value} type="button" onClick={() => toggleGroup(opt.value)}
              className={`min-h-[32px] px-3 py-1 rounded-full text-xs font-semibold border transition ${active ? "bg-brand text-white dark:text-slate-950 border-brand" : "bg-surface border-hairline text-ink-muted"}`}>
              {active ? "✓ " : ""}{isHe ? opt.labelHe : opt.labelEn}
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-12 gap-2.5 items-end">
        <label className="sm:col-span-3 space-y-1 text-[11px] text-ink-muted">
          <span>{t("יעד", "City")}</span>
          <input type="text" value={city} onChange={(e) => setCity(e.target.value)}
            className="w-full min-h-[40px] px-3 rounded-xl bg-surface border border-hairline-strong text-xs text-ink" />
        </label>
        <label className="sm:col-span-7 space-y-1 text-[11px] text-ink-muted">
          <span>{t("פעילויות מתוכננות (מופרדות בפסיק)", "Planned activities (comma-separated)")}</span>
          <input type="text" value={activitiesText} onChange={(e) => setActivitiesText(e.target.value)}
            className="w-full min-h-[40px] px-3 rounded-xl bg-surface border border-hairline-strong text-xs text-ink" />
        </label>
        <button type="button" onClick={runBalance} disabled={Boolean(stageNote)}
          className="sm:col-span-2 min-h-[40px] px-3 rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold disabled:opacity-60">
          {t("אזן יום", "Balance")}
        </button>
      </div>

      {stageNote && <div role="status" className="p-2.5 rounded-xl bg-brand-soft border border-brand/25 text-[11px] font-mono text-brand">{stageNote}</div>}
      {error && <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-700 dark:text-rose-300">{error}</div>}

      {result && (
        <div className="space-y-3 pt-1">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
            <div className="p-3 rounded-2xl bg-surface border border-hairline space-y-1.5">
              <div className="flex items-center gap-1.5 text-ink-muted text-[11px]"><Footprints className="w-3.5 h-3.5" />{t("תקרת הליכה יומית", "Daily Walk Cap")}</div>
              <div dir="ltr" className="text-lg font-black tabular-nums text-ink">{result.recommended_max_walk_km.toFixed(1)} km</div>
              <div className="h-1.5 w-full rounded-full bg-elevated overflow-hidden"><div className="h-full bg-brand rounded-full transition-all" style={{ width: `${Math.max(15, walkPct)}%` }} /></div>
            </div>
            <div className="p-3 rounded-2xl bg-surface border border-hairline space-y-1">
              <div className="flex items-center gap-1.5 text-ink-muted text-[11px]"><Clock className="w-3.5 h-3.5" />{t("חלון מנוחה חובה", "Mandatory Rest Window")}</div>
              <div dir="ltr" className="text-lg font-black tabular-nums text-ink">{result.mandatory_rest_window}</div>
            </div>
            <div className="p-3 rounded-2xl bg-surface border border-hairline space-y-1">
              <div className="flex items-center gap-1.5 text-ink-muted text-[11px]"><CheckCircle2 className="w-3.5 h-3.5" />{t("ציון קצב משפחתי", "Pacing Score")}</div>
              <div dir="ltr" className="text-lg font-black tabular-nums text-brand">{result.pacing_score}/100</div>
            </div>
          </div>

          <div className="space-y-2">
            {result.activity_flags.map((flag, idx) => {
              const st = FRICTION_STYLE[flag.friction_level];
              return (
                <div key={`${flag.activity}-${idx}`} className={`p-3 rounded-2xl border space-y-1 text-xs ${st.cls}`}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold">{flag.activity}</span>
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-white/60 dark:bg-black/30 text-[10px] font-bold">
                      {flag.friction_level === "HIGH_FRICTION" && <ShieldAlert className="w-3 h-3" />}{isHe ? st.he : st.en}
                    </span>
                  </div>
                  <p className="text-[11px] opacity-90">{flag.note_he}</p>
                  {flag.step_free_alternative_he && <p className="text-[11px] font-semibold">↳ {flag.step_free_alternative_he}</p>}
                </div>
              );
            })}
          </div>
          <ul className="space-y-1 text-[11px] text-ink-muted list-disc list-inside">
            {result.family_checklist_he.map((item, idx) => <li key={idx}>{item}</li>)}
          </ul>
          <p className="text-[10px] text-ink-subtle flex items-start gap-1">
            <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" /><span>{result.disclaimer_he}</span>
          </p>
        </div>
      )}
    </section>
  );
};
