"use client";

import React from "react";
import {
  BedDouble, Calendar, Camera, Check, CloudSun, Command, Copy,
  CreditCard, Download, Moon, Plane, Printer, Share2, ShieldCheck, Sparkles, Users,
} from "lucide-react";
import { useCurrency } from "@/context/CurrencyContext";
import { useLocale } from "@/context/LocaleContext";
import { BentoBudgetRing, BudgetSegmentInput } from "@/components/ui-v5/BentoBudgetRing";
import { BentoSwarmPulse } from "@/components/ui-v5/BentoSwarmPulse";

export interface BentoTripOverviewProps {
  destination: string; durationDays: number; startDateFormatted?: string; travelers?: number;
  budgetStatus: string | null; totalEstimated: number | null; remainingBalance: number | null;
  flightCost: number | null; hotelCost: number | null;
  breakdown: Record<string, BudgetSegmentInput> | null;
  recommendedFlight?: { airline?: string; flight_number?: string; stops?: number } | null;
  selectedHotel?: { name?: string; rating?: number; neighborhood?: string } | null;
  safetyInfo?: { safety_level?: string; visa_requirement?: string } | null;
  weatherMetrics?: { temp_high?: number; temp_low?: number; condition?: string } | null;
  shabbatHalacha?: { walking_radius_km?: number; candle_lighting?: string } | null;
  culinaryGuide?: { kosher_options?: unknown[] } | null;
  criticAudit?: { overall_score?: number; score?: number; verdict?: string } | null;
  reasoningTrace?: { confidence_score?: number; steps?: unknown[] } | null;
  sessionId?: string;
  onBookNow?: () => void; onDownloadIcs?: () => void; onShareRoom?: () => void;
  onCopy?: () => void; onPrint?: () => void; onOpenScanner?: () => void;
  creatingRoom?: boolean; copied?: boolean; roomLink?: string | null; isStreaming?: boolean;
}

const fmtDate = (raw?: string): string => {
  if (!raw) return "—";
  const m = raw.match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : raw;
};

const btnCls = "inline-flex items-center justify-center gap-1.5 min-h-[40px] px-3 py-2 rounded-xl bg-elevated hover:bg-surface border border-hairline hover:border-hairline-strong text-[11px] font-semibold text-ink transition-colors active:scale-95 disabled:opacity-50";

export const BentoTripOverview: React.FC<BentoTripOverviewProps> = ({
  destination, durationDays, startDateFormatted, travelers = 2,
  budgetStatus, totalEstimated, remainingBalance, flightCost, hotelCost, breakdown,
  recommendedFlight, selectedHotel, safetyInfo, weatherMetrics, shabbatHalacha,
  culinaryGuide, criticAudit, reasoningTrace, sessionId,
  onBookNow, onDownloadIcs, onShareRoom, onCopy, onPrint, onOpenScanner,
  creatingRoom = false, copied = false, roomLink = null, isStreaming = false,
}) => {
  const { formatPrice } = useCurrency();
  const { t, dir } = useLocale();
  const openScanner = () => onOpenScanner ? onOpenScanner() : window.dispatchEvent(new CustomEvent("wanderlust:open-vision-scanner"));
  const openPalette = () => window.dispatchEvent(new CustomEvent("wanderlust:open-command-palette"));
  const hasKosher = Boolean(shabbatHalacha?.candle_lighting || (culinaryGuide?.kosher_options?.length ?? 0) > 0);
  const destLabel = (destination || "DST").slice(0, 12).toUpperCase();

  return (
    <section dir={dir} aria-label={t("סקירת מסע בנטו", "Trip Bento Overview")} className="w-full min-w-0">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-12 gap-3.5 sm:gap-4 w-full min-w-0">
        {/* Destination Hero & Route Summary */}
        <div className="editorial-card p-5 sm:p-6 md:col-span-2 lg:col-span-5 flex flex-col justify-between gap-4 min-w-0">
          <div className="min-w-0 text-start">
            <div className="flex flex-wrap items-center gap-2 mb-3">
              <span className="inline-flex items-center gap-1.5 text-[10px] font-bold px-2.5 py-1 rounded-full bg-brand-soft text-brand border border-brand/25">
                <Sparkles className="w-3 h-3" />
                <span>{t("תוכנית AI עריכתית מוכנה", "Editorial AI Plan Ready")}</span>
              </span>
              <span dir="ltr" className="inline-flex items-center gap-1 text-[10px] font-mono font-bold px-2.5 py-1 rounded-full bg-elevated border border-hairline text-ink-muted">
                <Plane className="w-3 h-3 text-brand" />
                <span>TLV ⇄ {destLabel}</span>
              </span>
            </div>
            <h2 className="font-serif text-2xl sm:text-3xl font-bold text-ink tracking-tight truncate">
              {t(`חופשת החלומות ב${destination}`, `Dream Escape to ${destination}`)}
            </h2>
            <div className="flex flex-wrap items-center gap-2 mt-3 text-[11px] text-ink-muted">
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-elevated border border-hairline">
                <Calendar className="w-3 h-3 text-brand" />
                <span dir="ltr" className="tabular-nums font-medium">{fmtDate(startDateFormatted)}</span>
              </span>
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-elevated border border-hairline">
                <span dir="ltr" className="tabular-nums font-semibold text-ink">{durationDays}</span>
                <span>{t("ימים", "days")}</span>
              </span>
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-elevated border border-hairline">
                <Users className="w-3 h-3 text-luxury" />
                <span dir="ltr" className="tabular-nums font-semibold text-ink">{travelers}</span>
                <span>{t("נוסעים", "travelers")}</span>
              </span>
            </div>
          </div>
          {onBookNow && (
            <button
              type="button"
              onClick={onBookNow}
              className="editorial-btn-primary w-full sm:w-auto min-h-[44px] inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl text-xs font-bold active:scale-[0.98]"
            >
              <CreditCard className="w-4 h-4 shrink-0" />
              <span>{t("הזמן חבילה עכשיו", "Book Bundle Now")}</span>
              {totalEstimated !== null && <span dir="ltr" className="tabular-nums font-black">({formatPrice(totalEstimated)})</span>}
            </button>
          )}
        </div>
        <div className="md:col-span-1 lg:col-span-4 min-w-0">
          <BentoBudgetRing budgetStatus={budgetStatus} totalEstimated={totalEstimated} remainingBalance={remainingBalance} flightCost={flightCost} hotelCost={hotelCost} breakdown={breakdown} />
        </div>
        <div className="md:col-span-1 lg:col-span-3 min-w-0">
          <BentoSwarmPulse sessionId={sessionId} travelers={travelers} criticAudit={criticAudit} reasoningTrace={reasoningTrace} isStreaming={isStreaming} />
        </div>

        {/* Compliance & Flight Quick-Status Strip */}
        <div className="editorial-card p-3.5 sm:p-4 md:col-span-2 lg:col-span-7 flex flex-wrap items-center gap-2 min-w-0">
          {recommendedFlight && (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-elevated border border-hairline text-[11px] text-ink max-w-full">
              <Plane className="w-3.5 h-3.5 text-brand shrink-0" />
              <span className="truncate font-medium">{recommendedFlight.airline || t("טיסה", "Flight")}</span>
              {recommendedFlight.flight_number && <span dir="ltr" className="font-mono text-[10px] text-brand font-bold shrink-0">{recommendedFlight.flight_number}</span>}
            </span>
          )}
          {selectedHotel && (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-elevated border border-hairline text-[11px] text-ink max-w-full">
              <BedDouble className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400 shrink-0" />
              <span className="truncate font-medium">{selectedHotel.name || t("מלון מומלץ", "Stay")}</span>
              {selectedHotel.rating && <span dir="ltr" className="tabular-nums text-luxury text-[10px] font-bold shrink-0">★ {selectedHotel.rating}</span>}
            </span>
          )}
          {safetyInfo && (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-[11px] text-emerald-800 dark:text-emerald-200 max-w-full font-medium">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
              <span className="truncate">{safetyInfo.safety_level || t("בדיקת ויזה מוכנה", "Visa Checked")}</span>
            </span>
          )}
          {weatherMetrics && (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-amber-500/10 border border-amber-500/25 text-[11px] text-amber-800 dark:text-amber-200 font-medium">
              <CloudSun className="w-3.5 h-3.5 text-luxury shrink-0" />
              <span dir="ltr" className="tabular-nums font-semibold">{weatherMetrics.temp_high ?? "—"}° / {weatherMetrics.temp_low ?? "—"}°C</span>
            </span>
          )}
          {hasKosher && (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-purple-500/10 border border-purple-500/25 text-[11px] text-purple-800 dark:text-purple-200 font-medium">
              <Moon className="w-3.5 h-3.5 text-purple-600 dark:text-purple-300 shrink-0" />
              <span>{t("כשרות ושבת", "Kosher & Shabbat")}</span>
            </span>
          )}
          {!recommendedFlight && !selectedHotel && !safetyInfo && !weatherMetrics && !hasKosher && (
            <span className="text-[11px] text-ink-subtle">{t("נתוני טיסה, מלון וציות יופיעו עם השלמת התדריך.", "Flight, stay & compliance badges appear when ready.")}</span>
          )}
        </div>

        {/* 1-Click Action Dock */}
        <div className="editorial-card p-3 sm:p-3.5 md:col-span-2 lg:col-span-5 flex flex-wrap items-center justify-start lg:justify-end gap-2 min-w-0">
          <button
            type="button"
            onClick={openScanner}
            className="inline-flex items-center gap-1.5 min-h-[40px] px-3 py-2 rounded-xl bg-brand-soft hover:bg-brand/15 border border-brand/25 text-[11px] font-bold text-brand transition-colors active:scale-95"
          >
            <Camera className="w-3.5 h-3.5 shrink-0" />
            <span>{t("סורק", "Scan")}</span>
          </button>
          {onDownloadIcs && (
            <button type="button" onClick={onDownloadIcs} className={btnCls}>
              <Download className="w-3.5 h-3.5 text-brand shrink-0" />
              <span dir="ltr">.ics</span>
            </button>
          )}
          {sessionId && onShareRoom && (
            <button type="button" disabled={creatingRoom} onClick={onShareRoom} className={btnCls}>
              {roomLink ? <Check className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" /> : <Share2 className="w-3.5 h-3.5 text-sky-600 dark:text-sky-300 shrink-0" />}
              <span>{roomLink ? t("הועתק", "Copied") : t("חדר חי", "Room")}</span>
            </button>
          )}
          {onCopy && (
            <button type="button" onClick={onCopy} className={btnCls} title={t("העתק תוכנית", "Copy plan")}>
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" /> : <Copy className="w-3.5 h-3.5 text-ink-muted shrink-0" />}
              <span className="sr-only sm:not-sr-only">{copied ? t("הועתק", "Copied") : t("העתק", "Copy")}</span>
            </button>
          )}
          {onPrint && (
            <button type="button" onClick={onPrint} className={btnCls} title={t("הדפס / PDF", "Print / PDF")}>
              <Printer className="w-3.5 h-3.5 text-ink-muted shrink-0" />
            </button>
          )}
          <button type="button" onClick={openPalette} className={btnCls} title={t("פלטת פקודות", "Command Palette")}>
            <Command className="w-3.5 h-3.5 text-luxury shrink-0" />
            <kbd dir="ltr" className="text-[10px] font-mono text-ink-muted">⌘K</kbd>
          </button>
        </div>
      </div>
    </section>
  );
};
