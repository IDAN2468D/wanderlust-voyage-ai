"use client";

import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, CloudRain, ShieldCheck, XCircle } from "lucide-react";
import {
  formatIlsDelta, SwapConfirmationResponseSchema, SwapProposalSchema, type SwapProposal,
} from "@/lib/schemas/disruptionSwapSchemas";

export interface DisruptionSwapBannerProps {
  tripId: string;
  city: string;
  targetDate: string; // DD/MM/YYYY
  plannedActivity: string;
  shabbatObservant?: boolean;
  ownerId?: string;
}

export const DisruptionSwapBanner: React.FC<DisruptionSwapBannerProps> = ({
  tripId, city, targetDate, plannedActivity, shabbatObservant = false, ownerId,
}) => {
  const [proposal, setProposal] = useState<SwapProposal | null>(null);
  const [loading, setLoading] = useState(false);
  const [resolving, setResolving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleScan = async () => {
    setLoading(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await fetch("/api/disruptions/evaluate-swap", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          trip_id: tripId, city, target_date: targetDate, planned_activity: plannedActivity,
          is_outdoor: true, shabbat_observant: shabbatObservant, max_delta_ils: 150, owner_id: ownerId,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "שגיאה בסריקת הפרעות");
      const parsed = SwapProposalSchema.safeParse(data);
      if (!parsed.success) throw new Error("תגובה לא תקינה משרת ההתראות");
      setProposal(parsed.data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "לא ניתן לסרוק הפרעות כרגע");
    } finally {
      setLoading(false);
    }
  };

  const handleDecision = async (decision: "approve" | "dismiss") => {
    if (!proposal || resolving) return;
    setResolving(true);
    setErrorMsg(null);
    try {
      const res = await fetch(`/api/disruptions/confirm-swap/${encodeURIComponent(proposal.swap_id)}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ decision, actor_id: ownerId }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "אישור ההחלפה נכשל");
      const parsed = SwapConfirmationResponseSchema.safeParse(data);
      if (!parsed.success) throw new Error("תגובת אישור לא תקינה");
      setProposal(parsed.data.proposal);
      setStatusMsg(parsed.data.message_he);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "שגיאה בשליחת האישור");
    } finally {
      setResolving(false);
    }
  };

  const isPending = proposal?.status === "pending_hitl";

  return (
    <section className="rounded-3xl p-4 sm:p-5 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline shadow-sm space-y-3" dir="rtl">
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/25">
            <CloudRain className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-ink flex items-center gap-2">
              <span>מנטר שיבושי מזג אוויר ושביתות (HITL)</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-brand-soft text-brand border border-brand/25 font-bold">Agent #51</span>
            </h3>
            <p className="text-[11px] text-ink-muted tabular-nums">{city} • {targetDate} • המסלול אינו משתנה ללא אישורכם</p>
          </div>
        </div>
        <button
          type="button" onClick={() => void handleScan()} disabled={loading}
          className="min-h-[38px] px-3.5 py-1.5 rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold disabled:opacity-60"
        >
          {loading ? "סורק..." : proposal ? "סרוק מחדש" : "בדוק הפרעות"}
        </button>
      </div>

      {errorMsg && (
        <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-700 dark:text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" /><span>{errorMsg}</span>
        </div>
      )}

      {proposal && (
        <div className="space-y-3 pt-1">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
            <span className="font-semibold text-ink">{proposal.reason_he}</span>
            <div className="flex items-center gap-1.5 tabular-nums">
              {proposal.fallback_used && (
                <span className="px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/25 font-bold">מצב אופליין</span>
              )}
              <span className="px-2 py-0.5 rounded-full bg-elevated border border-hairline font-mono" dir="ltr">{formatIlsDelta(proposal.cost_delta_ils)}</span>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div className="p-3 rounded-2xl bg-elevated border border-hairline space-y-1">
              <div className="text-[10px] font-bold text-ink-subtle">מקורי (בחוץ)</div>
              <div className={`text-xs font-medium text-ink ${isPending || proposal.status === "approved" ? "line-through opacity-75" : ""}`}>{proposal.original_activity}</div>
            </div>
            <div className="p-3 rounded-2xl bg-emerald-500/10 border border-emerald-500/25 space-y-1">
              <div className="text-[10px] font-bold text-emerald-700 dark:text-emerald-300">חלופה מקורה מוצעת</div>
              <div className="text-xs font-bold text-ink">{proposal.proposed_activity}</div>
            </div>
          </div>
          {isPending && (
            <div className="flex flex-wrap items-center gap-2">
              <button type="button" disabled={resolving} onClick={() => void handleDecision("approve")}
                className="flex-1 min-h-[38px] px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold flex items-center justify-center gap-1.5 disabled:opacity-60">
                <CheckCircle2 className="w-4 h-4" /><span>אשר החלפה בלו&quot;ז</span>
              </button>
              <button type="button" disabled={resolving} onClick={() => void handleDecision("dismiss")}
                className="min-h-[38px] px-4 py-2 rounded-xl bg-elevated hover:bg-surface border border-hairline text-ink text-xs font-bold flex items-center justify-center gap-1.5 disabled:opacity-60">
                <XCircle className="w-4 h-4" /><span>השאר מקורי</span>
              </button>
            </div>
          )}
          {statusMsg && (
            <p className="text-xs font-semibold text-emerald-700 dark:text-emerald-300 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 shrink-0" /><span>{statusMsg}</span>
            </p>
          )}
          <p className="text-[10px] text-ink-subtle">{proposal.disclaimer_he}</p>
        </div>
      )}
    </section>
  );
};
