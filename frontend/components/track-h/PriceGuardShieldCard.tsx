"use client";

import React, { useState, useEffect, useCallback } from "react";
import { ShieldCheck, Wallet, RefreshCw, TrendingDown } from "lucide-react";
import { getApiBaseUrl } from "@/utils/apiConfig";
import { useAuth } from "@/context/AuthContext";
import { useLocale } from "@/context/LocaleContext";

interface PolicyItem {
  policy_id: string;
  booking_ref: string;
  destination: string;
  paid_amount_ils: number;
  lowest_observed_ils: number;
  refunded_total_ils: number;
  coverage_days: number;
  status: string;
}

interface WalletEntry {
  entry_id: string;
  amount_ils: number;
  description_he: string;
}

export const PriceGuardShieldCard: React.FC = () => {
  const { user } = useAuth();
  const { dir, t } = useLocale();
  const userId = user?.id || "usr_demo123";

  const [walletIls, setWalletIls] = useState(0);
  const [policies, setPolicies] = useState<PolicyItem[]>([]);
  const [entries, setEntries] = useState<WalletEntry[]>([]);
  const [scanning, setScanning] = useState(false);
  const [lastMsg, setLastMsg] = useState<string | null>(null);

  const loadOverview = useCallback(async () => {
    try {
      const res = await fetch(`${getApiBaseUrl()}/api/v1/price-guard?user_id=${encodeURIComponent(userId)}`);
      if (res.ok) {
        const json = await res.json();
        setWalletIls(json.wallet_balance_ils || 0);
        setPolicies(json.policies || []);
        setEntries(json.wallet_entries || []);
      }
    } catch {}
  }, [userId]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const handleScanDrop = async (target?: PolicyItem) => {
    setScanning(true);
    try {
      const res = await fetch("/api/track-h", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "price-guard-scan",
          payload: {
            user_id: userId,
            booking_ref: target?.booking_ref || "WL-DEMO-30D",
            destination: target?.destination || "Santorini",
            paid_amount_ils: target?.paid_amount_ils || 4480,
            sku_code: "PKG-TLV-JTR-5D",
            vip_tier: "PLATINUM",
            simulated_market_drop_pct: 9.5,
          },
        }),
      });
      if (res.ok) {
        const json = await res.json();
        setLastMsg(json.message_he || "הסריקה הושלמה");
        await loadOverview();
      }
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4" dir={dir}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25 shrink-0">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">
              {t("הגנת ירידת מחיר ל-30 יום", "30-Day Post-Booking Price Drop Guard")}
            </h3>
            <p className="text-xs text-ink-muted">
              {t("זיכוי הפרשי מחיר אוטומטי ישירות לארנק הנסיעות בשקלים (₪)", "Auto-credits flight & hotel fare drops directly to your ₪ Travel Wallet")}
            </p>
          </div>
        </div>
        <div className="px-3.5 py-2 rounded-2xl bg-emerald-500/10 border border-emerald-500/25 flex items-center gap-2 shrink-0">
          <Wallet className="w-4 h-4 text-emerald-700 dark:text-emerald-300 shrink-0" />
          <div className="text-xs">
            <span className="text-ink-muted block text-[10px]">{t("יתרת ארנק שנצברה", "Wallet Credits")}</span>
            <span dir="ltr" className="text-emerald-700 dark:text-emerald-300 font-extrabold text-sm tabular-nums">₪{walletIls.toLocaleString()}</span>
          </div>
        </div>
      </div>

      {lastMsg && (
        <div className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-xs text-emerald-700 dark:text-emerald-300 flex items-center gap-2">
          <TrendingDown className="w-4 h-4 shrink-0" />
          <span>{lastMsg}</span>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs text-ink-muted tabular-nums">
          {policies.length} {t("פוליסות הגנת מחיר פעילות", "Active Protection Policies")}
        </span>
        <button
          type="button"
          onClick={() => handleScanDrop(policies[0])}
          disabled={scanning}
          className="min-h-[44px] px-4 py-2 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-extrabold flex items-center gap-1.5 transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${scanning ? "animate-spin" : ""}`} />
          {scanning ? t("סורק ירידות מחיר...", "Scanning Drops...") : t("בדוק ירידת מחיר וזכה ארנק", "Scan Drops & Credit Wallet")}
        </button>
      </div>

      {policies.length > 0 && (
        <div className="space-y-2">
          {policies.slice(0, 3).map((p) => (
            <div key={p.policy_id} className="p-3 rounded-xl bg-elevated border border-hairline flex flex-wrap items-center justify-between gap-2 text-xs">
              <div>
                <span className="font-bold text-ink">{p.destination}</span>
                <span className="text-ink-subtle mx-1.5">•</span>
                <span dir="ltr" className="font-mono text-[11px] text-brand tabular-nums">{p.booking_ref}</span>
              </div>
              <div className="text-ink-muted tabular-nums">
                שולם <span dir="ltr">₪{p.paid_amount_ils.toLocaleString()}</span> • זוכה <span dir="ltr" className="text-emerald-700 dark:text-emerald-300 font-bold">₪{p.refunded_total_ils.toLocaleString()}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {entries.length > 0 && (
        <div className="pt-2 border-t border-hairline space-y-1">
          {entries.slice(0, 2).map((e) => (
            <div key={e.entry_id} className="text-[11px] text-emerald-700 dark:text-emerald-300 flex justify-between gap-2">
              <span className="truncate">{e.description_he}</span>
              <span dir="ltr" className="font-bold tabular-nums shrink-0">+₪{e.amount_ils.toLocaleString()}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
