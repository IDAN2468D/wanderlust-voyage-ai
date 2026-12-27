"use client";

import React, { useState, useEffect, useCallback } from "react";
import { Zap, CheckCircle2, Sparkles } from "lucide-react";
import { getApiBaseUrl } from "@/utils/apiConfig";
import { useAuth } from "@/context/AuthContext";
import { useLocale } from "@/context/LocaleContext";

interface PulseCard {
  action_id: string;
  skill_name: string;
  severity: string;
  title_he: string;
  summary_he: string;
  cta_label_he: string;
  estimated_savings_ils: number;
  executed?: boolean;
}

export const SidekickPulseStrip: React.FC = () => {
  const { user } = useAuth();
  const { dir, t } = useLocale();
  const userId = user?.id || "usr_demo123";

  const [cards, setCards] = useState<PulseCard[]>([]);
  const [executingId, setExecutingId] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const loadPulse = useCallback(async () => {
    try {
      const res = await fetch(`${getApiBaseUrl()}/api/v1/pulse/actions`);
      if (res.ok) {
        const json = await res.json();
        setCards(json.cards || []);
      }
    } catch {}
  }, []);

  useEffect(() => {
    loadPulse();
  }, [loadPulse]);

  const runSkill = async (actionId: string) => {
    setExecutingId(actionId);
    try {
      const res = await fetch("/api/track-h", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "pulse-execute", action_id: actionId, user_id: userId }),
      });
      if (res.ok) {
        const json = await res.json();
        setToast(json.outcome_summary_he || "בוצע");
        setCards((prev) => prev.map((c) => (c.action_id === actionId ? { ...c, executed: true } : c)));
      }
    } finally {
      setExecutingId(null);
    }
  };

  return (
    <div className="editorial-card rounded-3xl p-4 sm:p-5 space-y-3" dir={dir}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <div className="p-2 rounded-xl bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/25 shrink-0">
            <Zap className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">
              {t("המלצות חיסכון ושדרוגים לחופשה שלך", "Smart Trip Savings & Upgrades")}
            </h3>
            <p className="text-[11px] text-ink-muted">
              {t("הפעלת מעקב שער מט\"ח, הגנת ירידת מחיר ושדרוגי כשרות ושבת בלחיצה", "1-Click Currency Alerts, Price Guard & Shabbat Upgrades")}
            </p>
          </div>
        </div>
        {toast && (
          <span className="px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 text-[11px] font-bold border border-emerald-500/25">
            {toast}
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {cards.map((card) => (
          <div key={card.action_id} className="p-3.5 rounded-2xl bg-elevated border border-hairline flex flex-col justify-between gap-3">
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-800 dark:text-amber-300 border border-amber-500/25 font-bold">
                  {card.severity}
                </span>
                <span dir="ltr" className="text-[11px] font-bold text-emerald-700 dark:text-emerald-300 tabular-nums">
                  +₪{card.estimated_savings_ils.toLocaleString()}
                </span>
              </div>
              <div className="font-bold text-xs text-ink leading-snug">{card.title_he}</div>
              <p className="text-[11px] text-ink-muted leading-relaxed">{card.summary_he}</p>
            </div>
            <button
              type="button"
              onClick={() => runSkill(card.action_id)}
              disabled={executingId === card.action_id}
              className={`w-full min-h-[44px] py-2 rounded-xl text-xs font-extrabold flex items-center justify-center gap-1.5 transition ${
                card.executed
                  ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30"
                  : "bg-brand hover:bg-brand-hover text-white dark:text-slate-950"
              }`}
            >
              {card.executed ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Sparkles className="w-3.5 h-3.5" />}
              {executingId === card.action_id
                ? t("מפעיל...", "Running...")
                : card.executed
                ? t("אוטומציה פעילה", "Executed")
                : card.cta_label_he}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
