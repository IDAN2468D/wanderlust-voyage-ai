"use client";

import React, { useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Calendar, MapPin, Minus, Plus, Radio, Search, SlidersHorizontal, Users } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { CURRENCIES, CurrencyCode, useCurrency } from "@/context/CurrencyContext";
import MobileBottomSheet from "@/components/ui-v6/MobileBottomSheet";
import type { TripFormData } from "@/components/TripForm";

export interface EditorialSearchPreset {
  destination?: string;
  durationDays?: number;
  travelers?: number;
  budgetUsd?: number;
  kosherOnly?: boolean;
  shabbatSafeMode?: boolean;
  travelStyle?: TripFormData["travelStyle"];
  interests?: string[];
}

export interface EditorialSearchBarProps {
  onSubmit: (data: TripFormData) => void;
  isStreaming: boolean;
  initialDestination?: string;
  selectedPreset?: EditorialSearchPreset | null;
}

const QUICK_DESTS = [
  { he: "טוקיו, יפן", en: "Tokyo, Japan", emoji: "🍣" },
  { he: "רומא, איטליה", en: "Rome, Italy", emoji: "🏛️" },
  { he: "סנטוריני, יוון", en: "Santorini, Greece", emoji: "🌅" },
  { he: "חוף אמלפי, איטליה", en: "Amalfi Coast, Italy", emoji: "🍋" },
  { he: "האלפים השוויצריים, שוויץ", en: "Swiss Alps, Switzerland", emoji: "🏔️" },
  { he: "באלי, אינדונזיה", en: "Bali, Indonesia", emoji: "🏝️" },
];

const fmtIlDate = (iso: string) => (iso?.includes("-") ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : "DD/MM/YYYY");

export const EditorialSearchBar: React.FC<EditorialSearchBarProps> = ({ onSubmit, isStreaming, initialDestination, selectedPreset }) => {
  const { locale, dir, t } = useLocale();
  const { currency, currencyConfig, setCurrency, convert, convertToUsd } = useCurrency();
  const [sheetOpen, setSheetOpen] = useState(false);
  const [destination, setDestination] = useState(initialDestination || "טוקיו, יפן");
  const [startDate, setStartDate] = useState("");
  const [durationDays, setDurationDays] = useState(5);
  const [travelers, setTravelers] = useState(2);
  const [budgetLocal, setBudgetLocal] = useState(3200);
  const [kosherOnly, setKosherOnly] = useState(false);
  const [shabbatSafeMode, setShabbatSafeMode] = useState(false);
  const [travelStyle, setTravelStyle] = useState<TripFormData["travelStyle"]>("balanced");
  const [interests, setInterests] = useState<string[]>(["🍷 קולינריה ויין", "🏛️ היסטוריה ותרבות"]);

  useEffect(() => { setStartDate(new Date(Date.now() + 14 * 86400000).toISOString().split("T")[0]); }, []);
  useEffect(() => { setBudgetLocal(convert(3200) || 3200); }, [currency]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (initialDestination) setDestination(initialDestination); }, [initialDestination]);
  useEffect(() => {
    if (!selectedPreset) return;
    if (selectedPreset.destination) setDestination(selectedPreset.destination);
    if (selectedPreset.durationDays) setDurationDays(selectedPreset.durationDays);
    if (selectedPreset.travelers) setTravelers(selectedPreset.travelers);
    if (selectedPreset.budgetUsd) setBudgetLocal(convert(selectedPreset.budgetUsd) || selectedPreset.budgetUsd);
    if (typeof selectedPreset.kosherOnly === "boolean") setKosherOnly(selectedPreset.kosherOnly);
    if (typeof selectedPreset.shabbatSafeMode === "boolean") setShabbatSafeMode(selectedPreset.shabbatSafeMode);
    if (selectedPreset.travelStyle) setTravelStyle(selectedPreset.travelStyle);
    if (selectedPreset.interests?.length) setInterests(selectedPreset.interests);
  }, [selectedPreset]); // eslint-disable-line react-hooks/exhaustive-deps

  const submitTrip = (e?: React.FormEvent) => {
    e?.preventDefault();
    const safeDate = startDate || new Date(Date.now() + 14 * 86400000).toISOString().split("T")[0];
    setSheetOpen(false);
    onSubmit({
      origin: "תל אביב (TLV)", destination: destination.trim() || "טוקיו, יפן", startDate: safeDate,
      durationDays, totalBudget: Math.max(500, convertToUsd(budgetLocal)), interests, travelStyle,
      travelers, kosherOnly, shabbatSafeMode, plannerMode: "all_in_one",
    });
  };

  const SubmitArrow = dir === "rtl" ? ArrowLeft : ArrowRight;
  const formattedDate = fmtIlDate(startDate);
  const budgetLabel = `${currencyConfig.symbol}${Math.round(budgetLocal).toLocaleString("he-IL")}`;

  const renderStepper = (label: string, val: number, onDec: () => void, onInc: () => void, decAria: string, incAria: string) => (
    <div className="space-y-1.5">
      <span className="text-xs font-bold text-ink-muted block">{label}</span>
      <div className="min-h-[46px] px-2 rounded-2xl bg-elevated border border-hairline flex items-center justify-between">
        <button type="button" onClick={onDec} aria-label={decAria} className="w-10 h-10 rounded-xl bg-surface border border-hairline flex items-center justify-center text-ink"><Minus className="w-4 h-4" /></button>
        <span dir="ltr" className="tabular-nums font-bold text-ink text-sm">{val}</span>
        <button type="button" onClick={onInc} aria-label={incAria} className="w-10 h-10 rounded-xl bg-surface border border-hairline flex items-center justify-center text-ink"><Plus className="w-4 h-4" /></button>
      </div>
    </div>
  );

  return (
    <>
      <form onSubmit={submitTrip} className="hidden md:flex items-center w-full max-w-4xl mx-auto bg-surface text-ink rounded-full border border-hairline-strong shadow-[var(--shadow-float)] p-2 gap-1 text-start">
        <label className="flex-1 min-w-0 px-4 py-2 rounded-full hover:bg-elevated/80 transition cursor-text flex flex-col">
          <span className="text-[10px] font-bold text-ink-subtle tracking-wide flex items-center gap-1"><MapPin className="w-3 h-3 text-brand shrink-0" />{t("יעד", "Destination")}</span>
          <input type="text" value={destination} onChange={(e) => setDestination(e.target.value)} placeholder={t("לאן תרצו לטוס?", "Where to?")} aria-label={t("יעד החופשה", "Destination")} className="w-full bg-transparent border-0 outline-none text-sm font-semibold text-ink placeholder:text-ink-subtle truncate pt-0.5" />
        </label>
        <div className="h-9 w-px bg-hairline shrink-0" />
        <label className="w-[185px] shrink-0 px-4 py-2 rounded-full hover:bg-elevated/80 transition cursor-pointer flex flex-col">
          <span className="text-[10px] font-bold text-ink-subtle tracking-wide flex items-center justify-between gap-1">
            <span className="flex items-center gap-1"><Calendar className="w-3 h-3 text-brand shrink-0" />{t("תאריך יציאה", "Departure")}</span>
            <span dir="ltr" className="tabular-nums text-brand font-bold">{durationDays}{t(" ימ'", "d")}</span>
          </span>
          <input type="date" dir="ltr" value={startDate} onChange={(e) => setStartDate(e.target.value)} aria-label={t("תאריך יציאה", "Departure date")} className="w-full bg-transparent border-0 outline-none text-xs font-semibold text-ink tabular-nums pt-1 cursor-pointer" />
        </label>
        <div className="h-9 w-px bg-hairline shrink-0" />
        <button type="button" onClick={() => setSheetOpen(true)} className="w-[215px] shrink-0 px-4 py-2 rounded-full hover:bg-elevated/80 transition text-start flex flex-col justify-center">
          <span className="text-[10px] font-bold text-ink-subtle tracking-wide flex items-center gap-1"><Users className="w-3 h-3 text-brand shrink-0" />{t("נוסעים ותקציב", "Travelers & Budget")}</span>
          <span className="text-xs font-semibold text-ink pt-1 truncate flex items-center gap-1.5">
            <span dir="ltr" className="tabular-nums">{travelers}</span><span>{t("נוסעים", "guests")}</span>
            <span className="text-ink-subtle">·</span>
            <span dir="ltr" className="tabular-nums text-brand font-bold">{budgetLabel}</span>
            {(kosherOnly || shabbatSafeMode) && <span className="text-luxury font-bold">✦</span>}
          </span>
        </button>
        <button type="submit" disabled={isStreaming} className="editorial-btn-primary min-h-[52px] px-6 rounded-full text-sm font-bold flex items-center gap-2 shrink-0 disabled:opacity-75 cursor-pointer">
          {isStreaming ? (<><Radio className="w-4 h-4 animate-pulse" /><span>{t("מתכנן...", "Planning...")}</span></>) : (<><span>{t("תכנן עכשיו", "Plan Trip")}</span><SubmitArrow className="w-4 h-4" /></>)}
        </button>
      </form>

      <div className="md:hidden w-full">
        <button type="button" onClick={() => setSheetOpen(true)} className="w-full min-h-[60px] px-4 py-3 rounded-full bg-surface text-ink border border-hairline-strong shadow-[var(--shadow-float)] flex items-center justify-between gap-3 text-start active:scale-[0.99] transition">
          <span className="w-10 h-10 rounded-full bg-brand-soft text-brand flex items-center justify-center shrink-0"><Search className="w-4 h-4" /></span>
          <div className="flex-1 min-w-0">
            <div className="text-sm font-bold text-ink truncate">{destination || t("לאן נוסעים?", "Where to?")}</div>
            <div className="text-[11px] text-ink-muted truncate flex items-center gap-1.5">
              <span dir="ltr" className="tabular-nums">{formattedDate}</span><span>·</span>
              <span dir="ltr" className="tabular-nums">{travelers}</span><span>{t("נוסעים", "guests")}</span><span>·</span>
              <span dir="ltr" className="tabular-nums font-semibold text-brand">{budgetLabel}</span>
            </div>
          </div>
          <span className="w-10 h-10 rounded-full border border-hairline bg-elevated text-ink flex items-center justify-center shrink-0"><SlidersHorizontal className="w-4 h-4" /></span>
        </button>
      </div>

      <MobileBottomSheet open={sheetOpen} onClose={() => setSheetOpen(false)} title={t("פרטי החופשה והסינון", "Trip Details & Filters")} subtitle={t("התאם יעד, תאריכים, הרכב נוסעים, תקציב וכשרות", "Set destination, dates, guests, budget, and kosher options")} maxWidthClass="max-w-lg">
        <form onSubmit={submitTrip} className="space-y-4 text-start pb-2">
          <div className="space-y-1.5">
            <label className="text-xs font-bold text-ink-muted flex items-center gap-1.5"><MapPin className="w-3.5 h-3.5 text-brand" />{t("יעד החופשה", "Destination")}</label>
            <input type="text" value={destination} onChange={(e) => setDestination(e.target.value)} placeholder={t("טוקיו, רומא, סנטוריני...", "Tokyo, Rome, Santorini...")} className="w-full min-h-[46px] px-3.5 rounded-2xl bg-elevated border border-hairline text-ink text-sm font-semibold outline-none focus:border-brand" />
            <div className="snap-strip no-scrollbar gap-1.5 pt-1">
              {QUICK_DESTS.map((d) => (
                <button key={d.en} type="button" onClick={() => setDestination(locale === "he" ? d.he : d.en)} className="min-h-[36px] px-3 rounded-full border border-hairline bg-surface text-ink text-xs font-medium shrink-0 hover:border-brand">
                  {d.emoji} {locale === "he" ? d.he.split(",")[0] : d.en.split(",")[0]}
                </button>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="space-y-1.5">
              <span className="flex items-center justify-between text-xs font-bold text-ink-muted"><span>{t("תאריך יציאה", "Departure")}</span><span dir="ltr" className="tabular-nums text-brand">{formattedDate}</span></span>
              <input type="date" dir="ltr" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="w-full min-h-[46px] px-3 rounded-2xl bg-elevated border border-hairline text-ink text-sm tabular-nums" />
            </label>
            {renderStepper(t("ימים (2–21)", "Days (2–21)"), durationDays, () => setDurationDays((d) => Math.max(2, d - 1)), () => setDurationDays((d) => Math.min(21, d + 1)), t("הפחת יום", "Decrease days"), t("הוסף יום", "Increase days"))}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {renderStepper(t("נוסעים", "Travelers"), travelers, () => setTravelers((n) => Math.max(1, n - 1)), () => setTravelers((n) => Math.min(12, n + 1)), t("הפחת נוסע", "Decrease travelers"), t("הוסף נוסע", "Increase travelers"))}
            <label className="space-y-1.5">
              <span className="flex items-center justify-between text-xs font-bold text-ink-muted">
                <span>{t("תקציב", "Budget")}</span>
                <span dir="ltr" className="flex gap-1">{(["ILS", "USD", "EUR"] as CurrencyCode[]).map((c) => (<button key={c} type="button" onClick={() => setCurrency(c)} className={`px-2 py-0.5 rounded-md text-[10px] font-bold ${currency === c ? "bg-brand text-white dark:text-slate-950" : "bg-surface border border-hairline text-ink-muted"}`}>{CURRENCIES[c].symbol}</button>))}</span>
              </span>
              <div className="relative">
                <span dir="ltr" className="absolute start-3 top-1/2 -translate-y-1/2 text-brand font-bold text-sm pointer-events-none">{currencyConfig.symbol}</span>
                <input type="number" dir="ltr" min={300} step={100} value={budgetLocal} onChange={(e) => setBudgetLocal(Number(e.target.value) || 0)} className="w-full min-h-[46px] ps-8 pe-3 rounded-2xl bg-elevated border border-hairline text-ink text-sm font-bold tabular-nums" />
              </div>
            </label>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => setKosherOnly((v) => !v)} className={`min-h-[44px] px-4 rounded-full text-xs font-semibold border transition ${kosherOnly ? "bg-brand-soft border-brand text-brand" : "bg-elevated border-hairline text-ink-muted"}`}>{t("🍽️ כשרות וחב\"ד", "🍽️ Kosher")}</button>
            <button type="button" onClick={() => setShabbatSafeMode((v) => !v)} className={`min-h-[44px] px-4 rounded-full text-xs font-semibold border transition ${shabbatSafeMode ? "bg-amber-500/15 border-amber-500/50 text-luxury" : "bg-elevated border-hairline text-ink-muted"}`}>{t("🕯️ שומר שבת", "🕯️ Shabbat Safe")}</button>
          </div>
          <button type="submit" disabled={isStreaming} className="editorial-btn-primary w-full min-h-[50px] rounded-2xl text-sm font-bold flex items-center justify-center gap-2 disabled:opacity-75">
            {isStreaming ? (<><Radio className="w-4 h-4 animate-pulse" /><span>{t("מתכנן בחי...", "Streaming...")}</span></>) : (<><span>{t("בנה מסלול חופשה", "Build My Itinerary")}</span><SubmitArrow className="w-4 h-4" /></>)}
          </button>
        </form>
      </MobileBottomSheet>
    </>
  );
};

export default EditorialSearchBar;
