"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, CloudOff, Download, RefreshCw, ShieldCheck, Wifi, WifiOff, X } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import type { OfflineSurvivalPack, VaultDaySummary } from "@/lib/validators/offlineVaultSchemas";
import {
  deleteOfflinePack, loadOfflinePack, registerVaultServiceWorker, saveOfflinePack,
} from "@/utils/offlineVaultStorage";
import { OfflineVaultSections } from "./OfflineVaultSections";
import { TaxiCardModal } from "./TaxiCardModal";

export interface OfflineVaultDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  destination: string;
  tripId?: string;
  startDate?: string;
  durationDays?: number;
  hotelName?: string;
  hotelAddress?: string;
  flightNumber?: string;
  daySummaries?: VaultDaySummary[];
}

export const OfflineVaultDrawer: React.FC<OfflineVaultDrawerProps> = ({
  isOpen, onClose, destination, tripId, startDate, durationDays = 5,
  hotelName, hotelAddress, flightNumber, daySummaries = [],
}) => {
  const { dir, t } = useLocale();
  const isHe = dir === "rtl";
  const [mounted, setMounted] = useState(false);
  const [isOnline, setIsOnline] = useState(true);
  const [pack, setPack] = useState<OfflineSurvivalPack | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [taxiIdx, setTaxiIdx] = useState<number | null>(null);

  useEffect(() => {
    setMounted(true);
    setIsOnline(typeof navigator !== "undefined" ? navigator.onLine : true);
    void registerVaultServiceWorker();
    const onUp = () => setIsOnline(true);
    const onDown = () => setIsOnline(false);
    window.addEventListener("online", onUp);
    window.addEventListener("offline", onDown);
    return () => {
      window.removeEventListener("online", onUp);
      window.removeEventListener("offline", onDown);
    };
  }, []);

  useEffect(() => {
    if (!mounted || !isOpen) return;
    let active = true;
    loadOfflinePack(tripId || destination).then((cached) => {
      if (active && cached) setPack(cached);
    });
    return () => { active = false; };
  }, [mounted, isOpen, tripId, destination]);

  const syncVault = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/offline-vault", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          trip_id: tripId || undefined,
          destination,
          start_date: startDate || undefined,
          duration_days: durationDays,
          hotel_name: hotelName || undefined,
          hotel_address: hotelAddress || undefined,
          flight_number: flightNumber || undefined,
          day_summaries: daySummaries.slice(0, 30),
          language: isHe ? "he" : "en",
        }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || t("שגיאה בסנכרון הכספת", "Vault sync failed"));
      const nextPack = json as OfflineSurvivalPack;
      await saveOfflinePack(nextPack);
      setPack(nextPack);
    } catch (e) {
      const cached = await loadOfflinePack(tripId || destination);
      if (cached) {
        setPack(cached);
        setError(t("אין חיבור רשת — הוצגה הכספת המקומית השמורה.", "No network — loaded saved offline vault."));
      } else {
        setError(e instanceof Error ? e.message : t("הורדת הכספת נכשלה", "Failed to download vault"));
      }
    } finally {
      setLoading(false);
    }
  }, [tripId, destination, startDate, durationDays, hotelName, hotelAddress, flightNumber, daySummaries, isHe, t]);

  const handleClear = async () => {
    if (!pack) return;
    await deleteOfflinePack(pack.pack_id);
    setPack(null);
  };

  if (!mounted || !isOpen) return null;

  return (
    <>
      <div className="fixed inset-0 z-[100] bg-black/50 backdrop-blur-sm" onClick={onClose} />
      <aside
        dir={dir}
        className="fixed inset-y-0 end-0 z-[105] w-full max-w-md bg-[#FAF8F5] dark:bg-[#0B0F17] text-ink border-s border-hairline shadow-2xl overflow-y-auto p-5 space-y-5"
        role="dialog"
        aria-modal="true"
        aria-label={t("כספת טיול אופליין", "Offline Trip Vault")}
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-serif font-bold flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
              {t("כספת טיול אופליין", "Offline Trip Vault")}
            </h2>
            <p className="text-xs text-ink-muted">{destination}</p>
          </div>
          <button type="button" onClick={onClose} className="p-2 rounded-xl bg-elevated border border-hairline" aria-label="Close">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border ${
            !isOnline
              ? "bg-amber-500/15 text-amber-800 dark:text-amber-300 border-amber-500/35"
              : pack
              ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/35"
              : "bg-elevated text-ink-muted border-hairline"
          }`}>
            {!isOnline ? <WifiOff className="w-3.5 h-3.5" /> : pack ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Wifi className="w-3.5 h-3.5" />}
            {!isOnline ? t("מצב אופליין פעיל", "Offline Mode Active") : pack ? t("זמין ללא אינטרנט", "Available Offline") : t("טרם סונכרן", "Not Synced Yet")}
          </span>
          <button type="button" onClick={syncVault} disabled={loading}
            className="min-h-[38px] px-3.5 py-1.5 rounded-xl bg-brand text-white dark:text-slate-950 text-xs font-bold inline-flex items-center gap-1.5 disabled:opacity-60">
            {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
            {pack ? t("עדכן כספת", "Refresh Vault") : t("הורד כספת Offline", "Download Offline Vault")}
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs flex items-center gap-2">
            <CloudOff className="w-4 h-4 shrink-0" /><span>{error}</span>
          </div>
        )}

        {pack ? (
          <OfflineVaultSections pack={pack} isHe={isHe} t={t} onSelectTaxi={setTaxiIdx} onClear={handleClear} />
        ) : (
          <div className="p-6 rounded-2xl bg-elevated border border-hairline text-center text-xs text-ink-muted">
            {t("שמרו כרטיסי מונית בשפה מקומית, מספרי חירום ושגרירות וטבלת מטבע לשימוש מלא ללא אינטרנט.", "Save local-script taxi cards, SOS/embassy numbers, and currency sheet for zero-network access.")}
          </div>
        )}
      </aside>

      {pack && taxiIdx !== null && (
        <TaxiCardModal cards={pack.taxi_cards} initialIndex={taxiIdx} isHe={isHe} onClose={() => setTaxiIdx(null)} />
      )}
    </>
  );
};
