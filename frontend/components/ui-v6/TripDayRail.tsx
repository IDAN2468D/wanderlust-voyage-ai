"use client";

import React from "react";
import { Calendar, Compass, Lock, Map as MapIcon, SlidersHorizontal } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";

export interface TripRailDay {
  day_number: number;
  title: string;
  date_formatted?: string;
}

export interface TripRailSection {
  id: string;
  label: string;
  badge?: string | number;
}

export interface TripDayRailProps {
  days?: TripRailDay[];
  sections: TripRailSection[];
  activeSection: string;
  activeDay?: number | null;
  lockedDays?: Record<number, boolean>;
  onSelectSection: (sectionId: string) => void;
  onSelectDay?: (dayNumber: number) => void;
  onOpenReplan?: () => void;
  onToggleMap?: () => void;
  showGeoRoute?: boolean;
  className?: string;
}

export default function TripDayRail({
  days = [], sections, activeSection, activeDay = null, lockedDays = {},
  onSelectSection, onSelectDay, onOpenReplan, onToggleMap, showGeoRoute = false, className = "",
}: TripDayRailProps) {
  const { t, dir } = useLocale();
  const hasDays = days.length > 0 && activeSection === "itinerary";

  return (
    <aside dir={dir} aria-label={t("ניווט בטיול", "Trip navigation")} className={`min-w-0 ${className}`}>
      {/* Mobile (< lg): Horizontal snap-strip pills with >= 44px touch height */}
      <div className="lg:hidden space-y-2.5 min-w-0">
        <div className="snap-strip no-scrollbar flex items-center gap-2 pb-1">
          {sections.map((sec) => {
            const active = activeSection === sec.id;
            return (
              <button
                key={sec.id}
                type="button"
                onClick={() => onSelectSection(sec.id)}
                className={`shrink-0 whitespace-nowrap min-h-[44px] px-4 rounded-full text-xs font-semibold border transition-colors inline-flex items-center gap-1.5 ${
                  active ? "bg-brand text-white dark:text-[#042F2E] border-brand shadow-sm" : "bg-elevated text-ink-muted border-hairline hover:text-ink"
                }`}
              >
                <span>{sec.label}</span>
                {sec.badge !== undefined && (
                  <span dir="ltr" className={`tabular-nums text-[10px] px-1.5 py-0.5 rounded-full font-bold ${active ? "bg-white/20 text-white dark:bg-black/15 dark:text-[#042F2E]" : "bg-surface text-ink-subtle"}`}>
                    {sec.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>
        {hasDays && onSelectDay && (
          <div className="snap-strip no-scrollbar flex items-center gap-2 pb-1">
            {days.map((d) => (
              <button
                key={d.day_number}
                type="button"
                onClick={() => onSelectDay(d.day_number)}
                className={`shrink-0 whitespace-nowrap min-h-[44px] px-3.5 rounded-2xl text-xs font-semibold border transition-colors inline-flex items-center gap-1.5 ${
                  activeDay === d.day_number ? "bg-brand-soft text-brand border-brand" : "bg-surface text-ink-muted border-hairline hover:text-ink"
                }`}
              >
                <span dir="ltr" className="tabular-nums font-bold">{t(`יום ${d.day_number}`, `D${d.day_number}`)}</span>
                {lockedDays[d.day_number] && <Lock className="w-3 h-3 text-luxury shrink-0" />}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Desktop (>= lg): Sticky vertical magazine rail */}
      <nav className="hidden lg:flex lg:flex-col lg:sticky lg:top-24 editorial-card p-4 space-y-4 max-h-[calc(100vh-7rem)] overflow-y-auto">
        <div className="space-y-1">
          <div className="flex items-center gap-1.5 px-2.5 pb-1 text-[11px] font-bold uppercase tracking-wider text-ink-subtle">
            <Compass className="w-3.5 h-3.5 text-brand shrink-0" />
            <span>{t("מדורי המסע", "Sections")}</span>
          </div>
          {sections.map((sec) => {
            const active = activeSection === sec.id;
            return (
              <button key={sec.id} type="button" onClick={() => onSelectSection(sec.id)} className={`w-full min-h-[36px] px-3 py-1.5 rounded-xl text-xs font-semibold flex items-center justify-between gap-2 text-start transition-colors border ${active ? "bg-brand-soft text-brand border-brand/25" : "text-ink-muted border-transparent hover:bg-elevated hover:text-ink"}`}>
                <span className="truncate">{sec.label}</span>
                {sec.badge !== undefined && <span dir="ltr" className="tabular-nums text-[10px] px-1.5 py-0.5 rounded-full bg-surface border border-hairline text-ink-subtle font-bold shrink-0">{sec.badge}</span>}
              </button>
            );
          })}
        </div>

        {hasDays && onSelectDay && (
          <div className="space-y-1 pt-3 border-t border-hairline">
            <div className="flex items-center gap-1.5 px-2.5 pb-1 text-[11px] font-bold uppercase tracking-wider text-ink-subtle">
              <Calendar className="w-3.5 h-3.5 text-brand shrink-0" />
              <span>{t("ימי המסלול", "Days")}</span>
            </div>
            {days.map((d) => {
              const sel = activeDay === d.day_number;
              return (
                <button key={d.day_number} type="button" onClick={() => onSelectDay(d.day_number)} className={`w-full px-2.5 py-2 rounded-xl text-start flex items-center gap-2.5 transition-colors border ${sel ? "bg-elevated border-hairline-strong text-ink" : "border-transparent text-ink-muted hover:bg-elevated/70 hover:text-ink"}`}>
                  <span dir="ltr" className={`tabular-nums w-6 h-6 rounded-lg text-[11px] font-bold flex items-center justify-center shrink-0 ${sel ? "bg-brand text-white dark:text-[#042F2E]" : "bg-elevated text-ink-subtle border border-hairline"}`}>{d.day_number}</span>
                  <div className="min-w-0 flex-1">
                    <div className="text-xs font-semibold truncate">{d.title}</div>
                    {d.date_formatted && <div dir="ltr" className="tabular-nums text-[10px] text-ink-subtle text-start truncate">{d.date_formatted}</div>}
                  </div>
                  {lockedDays[d.day_number] && <Lock className="w-3 h-3 text-luxury shrink-0" />}
                </button>
              );
            })}
          </div>
        )}

        {(onToggleMap || onOpenReplan) && (
          <div className="space-y-2 pt-3 border-t border-hairline">
            {onToggleMap && (
              <button type="button" onClick={onToggleMap} className={`w-full min-h-[40px] px-3 py-2 rounded-xl text-xs font-semibold border transition-colors flex items-center justify-center gap-1.5 ${showGeoRoute ? "bg-brand-soft text-brand border-brand/30" : "bg-elevated text-ink-muted border-hairline hover:text-ink"}`}>
                <MapIcon className="w-3.5 h-3.5 shrink-0" />
                <span>{showGeoRoute ? t("הסתר מפה", "Hide map") : t("מפת מסלול", "Route map")}</span>
              </button>
            )}
            {onOpenReplan && (
              <button type="button" onClick={onOpenReplan} className="editorial-btn-primary w-full min-h-[40px] px-3 py-2 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5">
                <SlidersHorizontal className="w-3.5 h-3.5 shrink-0" />
                <span>{t("Co-Pilot לשינוי יום", "Re-plan day")}</span>
              </button>
            )}
          </div>
        )}
      </nav>
    </aside>
  );
}
