"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Calendar, ChevronDown, ChevronUp, Minus, Plane, Play, Plus, Radio, SlidersHorizontal, Sparkles } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { CURRENCIES, CurrencyCode, useCurrency } from "@/context/CurrencyContext";
import type { TripFormData } from "@/components/TripForm";

export interface HeroCommandStageProps {
  onSubmit: (data: TripFormData) => void;
  isStreaming: boolean;
  onOpenVideo?: () => void;
  onOpenClassicForm?: () => void;
  initialDestination?: string;
}

const DEST_MAP: Array<[string[], string]> = [
  [["טוקיו", "tokyo"], "טוקיו, יפן"], [["אמלפי", "amalfi"], "חוף אמלפי, איטליה"],
  [["שוויץ", "אלפים", "swiss", "alps"], "האלפים השוויצריים, שוויץ"], [["סנטוריני", "santorini"], "סנטוריני, יוון"],
  [["רומא", "rome"], "רומא, איטליה"], [["פריז", "paris"], "פריז, צרפת"],
  [["דובאי", "dubai"], "דובאי, איחוד האמירויות"], [["לונדון", "london"], "לונדון, אנגליה"],
  [["ברצלונה", "barcelona"], "ברצלונה, ספרד"], [["באלי", "bali"], "באלי, אינדונזיה"],
  [["מלדיביים", "maldives"], "האיים המלדיביים"], [["ניו יורק", "new york"], 'ניו יורק, ארה"ב'],
];

const CURATED_CHIPS = [
  { id: "tokyo-kosher", labelHe: "🍣 טוקיו כשרה", labelEn: "🍣 Tokyo Kosher", promptHe: "5 ימים בטוקיו עם אוכל כשר ושבת ותקציב ₪12,000", promptEn: "5 days in Tokyo with kosher food and $3,200 budget", days: 5, travelers: 2, budgetUsd: 3200, kosher: true, shabbat: true },
  { id: "amalfi-luxury", labelHe: "🍋 אמלפי יוקרתית", labelEn: "🍋 Amalfi Luxury", promptHe: "5 ימים יוקרתיים בחוף אמלפי לזוג ותקציב $4,800", promptEn: "5 luxury days on the Amalfi Coast for a couple, $4,800", days: 5, travelers: 2, budgetUsd: 4800, kosher: false, shabbat: false },
  { id: "swiss-family", labelHe: "🏔️ שוויץ למשפחה", labelEn: "🏔️ Swiss Alps Family", promptHe: "6 ימים באלפים השוויצריים למשפחה עם אוכל כשר ותקציב €3,900", promptEn: "6 days in Swiss Alps for family with kosher food, €3,900", days: 6, travelers: 4, budgetUsd: 4200, kosher: true, shabbat: false },
  { id: "santorini-romance", labelHe: "🌅 סנטוריני רומנטית", labelEn: "🌅 Santorini Romantic", promptHe: "4 ימים רומנטיים בסנטוריני לזוג ותקציב ₪7,800", promptEn: "4 romantic days in Santorini for a couple, $2,100 budget", days: 4, travelers: 2, budgetUsd: 2100, kosher: false, shabbat: false },
];

const formatIsoToIl = (iso: string) => (iso.includes("-") ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : "DD/MM/YYYY");

function parseNaturalPrompt(raw: string, fb: { destination: string; durationDays: number; travelers: number; budgetUsd: number; kosherOnly: boolean; shabbatSafeMode: boolean }, currency: CurrencyCode) {
  const lower = raw.toLowerCase();
  const destination = DEST_MAP.find(([keys]) => keys.some((k) => lower.includes(k)))?.[1] || fb.destination;
  const daysM = raw.match(/(\d{1,2})\s*(?:ימים|יום|לילות|days?|nights?)/i);
  const durationDays = daysM ? Math.min(21, Math.max(2, Number(daysM[1]))) : fb.durationDays;
  const num = (m: RegExpMatchArray) => Number((m[1] || m[2] || "0").replace(/,/g, ""));
  const ilsM = raw.match(/(?:₪|ils)\s*([\d,]+)|([\d,]+)\s*(?:₪|שח|ש"ח|ils)/i);
  const usdM = raw.match(/(?:\$|usd)\s*([\d,]+)|([\d,]+)\s*(?:\$|usd)/i);
  const eurM = raw.match(/(?:€|eur)\s*([\d,]+)|([\d,]+)\s*(?:€|eur|יורו|אירו)/i);
  const plainM = raw.match(/(?<!\d)(\d{1,2},\d{3}|\d{3,6})(?!\d)/);
  const budgetUsd = ilsM ? Math.round(num(ilsM) / CURRENCIES.ILS.rateAgainstUSD)
    : usdM ? Math.round(num(usdM))
    : eurM ? Math.round(num(eurM) / CURRENCIES.EUR.rateAgainstUSD)
    : plainM && Number(plainM[1].replace(/,/g, "")) >= 400 ? Math.round(Number(plainM[1].replace(/,/g, "")) / CURRENCIES[currency].rateAgainstUSD)
    : fb.budgetUsd;
  const kosherOnly = fb.kosherOnly || /כשר|kosher/i.test(lower);
  const shabbatSafeMode = fb.shabbatSafeMode || /שבת|shabbat/i.test(lower);
  const travelers = /משפחה|family/i.test(lower) ? Math.max(fb.travelers, 4) : /זוג|couple|רומנט/i.test(lower) ? 2 : fb.travelers;
  const travelStyle: TripFormData["travelStyle"] = /יוקרה|יוקרתי|luxury|בוטיק/i.test(lower) ? "luxury" : /זול|חסכונ|budget/i.test(lower) ? "budget" : "balanced";
  const interests = ["🍷 קולינריה ויין", "🏛️ היסטוריה ותרבות"];
  if (/משפחה|family|שוויץ|אלפים/i.test(lower)) interests.push("🌲 טבע ונופים");
  if (/סנטוריני|אמלפי|רומנט|חוף|באלי|מלדיביים/i.test(lower)) interests.push("🏖️ חופים ורוגע");
  return { destination, durationDays, totalBudget: Math.max(500, budgetUsd), travelers, kosherOnly, shabbatSafeMode, travelStyle, interests };
}

export const HeroCommandStage: React.FC<HeroCommandStageProps> = ({ onSubmit, isStreaming, onOpenVideo, onOpenClassicForm, initialDestination }) => {
  const { locale, dir, t } = useLocale();
  const { currency, currencyConfig, setCurrency, convert, convertToUsd } = useCurrency();
  const [prompt, setPrompt] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [startDate, setStartDate] = useState("");
  const [durationDays, setDurationDays] = useState(5);
  const [travelers, setTravelers] = useState(2);
  const [budgetLocal, setBudgetLocal] = useState(3200);
  const [kosherOnly, setKosherOnly] = useState(false);
  const [shabbatSafeMode, setShabbatSafeMode] = useState(false);
  const [activeChip, setActiveChip] = useState<string | null>(null);

  useEffect(() => { setStartDate(new Date(Date.now() + 14 * 86400000).toISOString().split("T")[0]); }, []);
  useEffect(() => { setBudgetLocal(convert(3200) || 3200); }, [currency]); // eslint-disable-line react-hooks/exhaustive-deps

  const applyChip = (chip: (typeof CURATED_CHIPS)[number]) => {
    setActiveChip(chip.id); setPrompt(locale === "he" ? chip.promptHe : chip.promptEn);
    setDurationDays(chip.days); setTravelers(chip.travelers); setBudgetLocal(convert(chip.budgetUsd));
    setKosherOnly(chip.kosher); setShabbatSafeMode(chip.shabbat);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const safeDate = startDate || new Date(Date.now() + 14 * 86400000).toISOString().split("T")[0];
    const parsed = parseNaturalPrompt(prompt.trim(), { destination: initialDestination || "טוקיו, יפן", durationDays, travelers, budgetUsd: Math.max(500, convertToUsd(budgetLocal)), kosherOnly, shabbatSafeMode }, currency);
    onSubmit({ origin: "תל אביב (TLV)", destination: parsed.destination, startDate: safeDate, durationDays: parsed.durationDays, totalBudget: parsed.totalBudget, interests: parsed.interests, travelStyle: parsed.travelStyle, travelers: parsed.travelers, kosherOnly: parsed.kosherOnly, shabbatSafeMode: parsed.shabbatSafeMode, plannerMode: "all_in_one" });
  };

  const SubmitArrow = dir === "rtl" ? ArrowLeft : ArrowRight;

  return (
    <div className="max-w-4xl mx-auto text-center space-y-5 sm:space-y-6 mb-7 sm:mb-9">
      <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/[0.06] border border-white/10 text-mint-300 text-[11px] sm:text-xs font-semibold tracking-wide max-w-full">
        <span className="relative flex h-2 w-2 shrink-0"><span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#2DD4BF] opacity-75" /><span className="relative inline-flex rounded-full h-2 w-2 bg-[#2DD4BF]" /></span>
        <span className="truncate">{t("Liquid Glass 5.0 · 32 מומחי חופשות בסנכרון חי", "Liquid Glass 5.0 · 32 AI Travel Specialists Live")}</span>
      </div>
      <h1 className="font-serif font-display text-3xl sm:text-5xl lg:text-[3.75rem] font-bold text-white tracking-tight leading-[1.12]">
        {t("תאר את החופשה שלך", "Describe your dream trip")}{" "}
        <span className="block italic font-normal bg-gradient-to-r from-[#2DD4BF] via-[#5EEAD4] to-[#F5D08A] bg-clip-text text-transparent">{t("ואנחנו נבנה אותה בזמן אמת", "we orchestrate it live")}</span>
      </h1>
      <p className="font-sans text-slate-300 text-xs sm:text-base max-w-2xl mx-auto leading-relaxed px-1">
        {t('טיסות מנתב"ג, מלונות בוטיק, כשרות ושבת, ויזות ותקציב מדויק ב-₪/$/€ — במשפט אחד טבעי.', "Live TLV flights, boutique hotels, kosher & Shabbat filters, visas, and multi-currency budgeting — in one prompt.")}
      </p>
      <form onSubmit={handleSubmit} className="bento-tile rounded-2xl sm:rounded-3xl p-2 sm:p-2.5 text-start shadow-2xl focus-within:border-[#2DD4BF]/50">
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
          <div className="relative flex-1 flex items-center min-w-0">
            <Sparkles className="w-4 h-4 text-[#2DD4BF] shrink-0 ms-3 me-2" />
            <input type="search" value={prompt} onChange={(e) => { setPrompt(e.target.value); setActiveChip(null); }} placeholder={t("תכנן לי 5 ימים בטוקיו עם אוכל כשר ותקציב ₪12,000", "Plan 5 days in Tokyo with kosher food and $3,200 budget")} aria-label={t("תיאור החופשה בשפה טבעית", "Natural language trip prompt")} className="w-full appearance-none bg-transparent border-0 outline-none focus:outline-none py-3 pe-2 text-base text-white placeholder:text-slate-400" />
          </div>
          <div className="flex items-center gap-1.5 justify-end shrink-0">
            <button type="button" onClick={() => setShowFilters((v) => !v)} aria-expanded={showFilters} className="min-h-[44px] px-3 rounded-xl bg-white/[0.06] hover:bg-white/[0.12] border border-white/10 text-slate-200 text-xs font-semibold flex items-center gap-1.5 transition-transform transform-gpu active:scale-95">
              <SlidersHorizontal className="w-3.5 h-3.5 text-[#2DD4BF]" />
              <span>{t("סינון", "Filters")}</span>
              {showFilters ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
            <button type="submit" disabled={isStreaming} className="btn-champagne min-h-[44px] px-4 sm:px-5 rounded-xl text-xs sm:text-sm font-bold flex items-center gap-2 transition-transform transform-gpu active:scale-95 disabled:opacity-80 shrink-0">
              {isStreaming ? (<><Radio className="w-4 h-4 animate-pulse" /><span>{t("מתכנן בחי...", "Streaming...")}</span></>) : (<><span>{t("תכנן עכשיו", "Plan Now")}</span><SubmitArrow className="w-4 h-4" /></>)}
            </button>
          </div>
        </div>
        {showFilters && (
          <div className="mt-2.5 pt-3 px-1.5 pb-1 border-t border-white/10 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-2.5 items-end text-xs transform-gpu transition-opacity duration-200">
            <label className="space-y-1 lg:col-span-2">
              <span className="flex items-center justify-between text-[11px] text-slate-400">
                <span className="flex items-center gap-1"><Calendar className="w-3 h-3 text-[#2DD4BF]" />{t("תאריך יציאה", "Departure")}</span>
                <span dir="ltr" className="tabular-nums text-mint-300 font-semibold">{formatIsoToIl(startDate)}</span>
              </span>
              <input type="date" dir="ltr" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="w-full px-2.5 py-2 text-xs tabular-nums" />
            </label>
            <div className="space-y-1">
              <span className="text-[11px] text-slate-400 block">{t("נוסעים", "Travelers")}</span>
              <div className="flex items-center justify-between bg-white/[0.05] border border-white/10 rounded-xl px-1.5 py-1.5">
                <button type="button" onClick={() => setTravelers((n) => Math.max(1, n - 1))} className="p-1 rounded-lg hover:bg-white/10 text-slate-200" aria-label={t("הפחת נוסע", "Decrease travelers")}><Minus className="w-3.5 h-3.5" /></button>
                <span dir="ltr" className="tabular-nums font-bold text-white">{travelers}</span>
                <button type="button" onClick={() => setTravelers((n) => Math.min(12, n + 1))} className="p-1 rounded-lg hover:bg-white/10 text-slate-200" aria-label={t("הוסף נוסע", "Increase travelers")}><Plus className="w-3.5 h-3.5" /></button>
              </div>
            </div>
            <div className="space-y-1">
              <span className="text-[11px] text-slate-400 block">{t("ימים (2–21)", "Days (2–21)")}</span>
              <div className="flex items-center justify-between bg-white/[0.05] border border-white/10 rounded-xl px-1.5 py-1.5">
                <button type="button" onClick={() => setDurationDays((d) => Math.max(2, d - 1))} className="p-1 rounded-lg hover:bg-white/10 text-slate-200" aria-label={t("הפחת יום", "Decrease days")}><Minus className="w-3.5 h-3.5" /></button>
                <span dir="ltr" className="tabular-nums font-bold text-white">{durationDays}</span>
                <button type="button" onClick={() => setDurationDays((d) => Math.min(21, d + 1))} className="p-1 rounded-lg hover:bg-white/10 text-slate-200" aria-label={t("הוסף יום", "Increase days")}><Plus className="w-3.5 h-3.5" /></button>
              </div>
            </div>
            <label className="space-y-1 lg:col-span-2">
              <span className="flex items-center justify-between text-[11px] text-slate-400">
                <span>{t("תקציב ומטבע", "Budget & Currency")}</span>
                <span dir="ltr" className="flex gap-1">
                  {(["ILS", "USD", "EUR"] as CurrencyCode[]).map((code) => (
                    <button key={code} type="button" onClick={() => setCurrency(code)} className={`px-1.5 py-0.5 rounded text-[10px] font-bold transition-opacity ${currency === code ? "bg-[#2DD4BF] text-[#04070E]" : "bg-white/10 text-slate-300 hover:bg-white/20"}`}>{CURRENCIES[code].symbol} {code}</button>
                  ))}
                </span>
              </span>
              <div className="relative">
                <span dir="ltr" className="absolute start-2.5 top-1/2 -translate-y-1/2 text-[#F5D08A] font-bold pointer-events-none">{currencyConfig.symbol}</span>
                <input type="number" dir="ltr" min={300} step={100} value={budgetLocal} onChange={(e) => setBudgetLocal(Number(e.target.value) || 0)} className="w-full ps-7 pe-2.5 py-2 text-xs tabular-nums" />
              </div>
            </label>
            <div className="sm:col-span-2 lg:col-span-6 flex flex-wrap items-center gap-2 pt-1">
              <button type="button" onClick={() => setKosherOnly((v) => !v)} className={`px-3 py-1.5 rounded-full text-[11px] font-semibold border transition-transform transform-gpu active:scale-95 ${kosherOnly ? "bg-emerald-500/20 border-emerald-400/50 text-emerald-200" : "bg-white/[0.04] border-white/10 text-slate-300 hover:bg-white/10"}`}>{t("🍽️ כשרות", "🍽️ Kosher")}</button>
              <button type="button" onClick={() => setShabbatSafeMode((v) => !v)} className={`px-3 py-1.5 rounded-full text-[11px] font-semibold border transition-transform transform-gpu active:scale-95 ${shabbatSafeMode ? "bg-[#EAB308]/20 border-[#EAB308]/50 text-[#F5D08A]" : "bg-white/[0.04] border-white/10 text-slate-300 hover:bg-white/10"}`}>{t("🕯️ שומר שבת", "🕯️ Shabbat Safe")}</button>
            </div>
          </div>
        )}
      </form>
      <div className="snap-strip no-scrollbar items-center gap-2 justify-start sm:justify-center pb-0.5">
        {CURATED_CHIPS.map((chip) => (
          <button key={chip.id} type="button" onClick={() => applyChip(chip)} className={`px-3.5 py-1.5 rounded-full text-xs font-medium border transition-transform transform-gpu active:scale-95 shrink-0 ${activeChip === chip.id ? "bg-[#2DD4BF]/20 border-[#2DD4BF]/50 text-[#5EEAD4]" : "bg-white/[0.06] border-white/10 text-slate-200 hover:bg-white/[0.12] hover:border-white/25"}`}>
            {locale === "he" ? chip.labelHe : chip.labelEn}
          </button>
        ))}
      </div>
      <div className="flex flex-wrap items-center justify-center gap-2.5 pt-1 text-xs">
        {onOpenVideo && (
          <button type="button" onClick={onOpenVideo} className="min-h-[38px] flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/[0.07] hover:bg-white/[0.14] border border-white/10 text-white font-semibold transition-transform transform-gpu active:scale-95">
            <Play className="w-3.5 h-3.5 text-[#2DD4BF] fill-current" /><span>{t("צפה בהדגמה", "Watch Demo")}</span>
          </button>
        )}
        <Link href="/flights" className="min-h-[38px] flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-cyan-500/10 hover:bg-cyan-500/20 border border-cyan-400/25 text-cyan-200 font-semibold transition-transform transform-gpu active:scale-95">
          <Plane className="w-3.5 h-3.5 text-cyan-300" /><span>{t('לוח טיסות חגים מנתב"ג', "TLV Holiday Flights")}</span>
        </Link>
        <a href="#planner-form" onClick={() => onOpenClassicForm?.()} className="min-h-[38px] flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-transparent hover:bg-white/[0.06] border border-white/10 text-slate-300 hover:text-white font-medium transition-opacity">
          <span>{t("לטופס התכנון המלא", "Open Full Classic Planner")}</span><ChevronDown className="w-3.5 h-3.5" />
        </a>
      </div>
    </div>
  );
};
