"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, ChevronDown, Plane, Play, Radio, Search, Sparkles } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { CURRENCIES, CurrencyCode, useCurrency } from "@/context/CurrencyContext";
import { EditorialSearchBar, EditorialSearchPreset } from "@/components/ui-v6/EditorialSearchBar";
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
  { id: "tokyo-kosher", labelHe: "🍣 טוקיו כשרה", labelEn: "🍣 Tokyo Kosher", destHe: "טוקיו, יפן", destEn: "Tokyo, Japan", promptHe: "5 ימים בטוקיו עם אוכל כשר ושבת ותקציב ₪12,000", promptEn: "5 days in Tokyo with kosher food and $3,200 budget", days: 5, travelers: 2, budgetUsd: 3200, kosher: true, shabbat: true, style: "balanced" as const },
  { id: "amalfi-luxury", labelHe: "🍋 אמלפי יוקרתית", labelEn: "🍋 Amalfi Luxury", destHe: "חוף אמלפי, איטליה", destEn: "Amalfi Coast, Italy", promptHe: "5 ימים יוקרתיים בחוף אמלפי לזוג ותקציב $4,800", promptEn: "5 luxury days on the Amalfi Coast for a couple, $4,800", days: 5, travelers: 2, budgetUsd: 4800, kosher: false, shabbat: false, style: "luxury" as const },
  { id: "swiss-family", labelHe: "🏔️ שוויץ למשפחה", labelEn: "🏔️ Swiss Alps Family", destHe: "האלפים השוויצריים, שוויץ", destEn: "Swiss Alps, Switzerland", promptHe: "6 ימים באלפים השוויצריים למשפחה עם אוכל כשר ותקציב €3,900", promptEn: "6 days in Swiss Alps for family with kosher food, €3,900", days: 6, travelers: 4, budgetUsd: 4200, kosher: true, shabbat: false, style: "balanced" as const },
  { id: "santorini-romance", labelHe: "🌅 סנטוריני רומנטית", labelEn: "🌅 Santorini Romantic", destHe: "סנטוריני, יוון", destEn: "Santorini, Greece", promptHe: "4 ימים רומנטיים בסנטוריני לזוג ותקציב ₪7,800", promptEn: "4 romantic days in Santorini for a couple, $2,100 budget", days: 4, travelers: 2, budgetUsd: 2100, kosher: false, shabbat: false, style: "balanced" as const },
];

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

export const HeroCommandStage: React.FC<HeroCommandStageProps> = ({
  onSubmit,
  isStreaming,
  onOpenVideo,
  onOpenClassicForm,
  initialDestination,
}) => {
  const { locale, dir, t } = useLocale();
  const { currency } = useCurrency();
  const [mode, setMode] = useState<"segmented" | "prompt">("segmented");
  const [prompt, setPrompt] = useState("");
  const [startDate, setStartDate] = useState("");
  const [activeChip, setActiveChip] = useState<string | null>(null);
  const [preset, setPreset] = useState<EditorialSearchPreset | null>(null);

  useEffect(() => {
    setStartDate(new Date(Date.now() + 14 * 86400000).toISOString().split("T")[0]);
  }, []);

  const applyChip = (chip: (typeof CURATED_CHIPS)[number]) => {
    setActiveChip(chip.id);
    setPrompt(locale === "he" ? chip.promptHe : chip.promptEn);
    setPreset({
      destination: locale === "he" ? chip.destHe : chip.destEn,
      durationDays: chip.days,
      travelers: chip.travelers,
      budgetUsd: chip.budgetUsd,
      kosherOnly: chip.kosher,
      shabbatSafeMode: chip.shabbat,
      travelStyle: chip.style,
    });
  };

  const handlePromptSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const safeDate = startDate || new Date(Date.now() + 14 * 86400000).toISOString().split("T")[0];
    const parsed = parseNaturalPrompt(
      prompt.trim(),
      {
        destination: initialDestination || "טוקיו, יפן",
        durationDays: preset?.durationDays || 5,
        travelers: preset?.travelers || 2,
        budgetUsd: preset?.budgetUsd || 3200,
        kosherOnly: Boolean(preset?.kosherOnly),
        shabbatSafeMode: Boolean(preset?.shabbatSafeMode),
      },
      currency
    );
    onSubmit({
      origin: "תל אביב (TLV)",
      destination: parsed.destination,
      startDate: safeDate,
      durationDays: parsed.durationDays,
      totalBudget: parsed.totalBudget,
      interests: parsed.interests,
      travelStyle: parsed.travelStyle,
      travelers: parsed.travelers,
      kosherOnly: parsed.kosherOnly,
      shabbatSafeMode: parsed.shabbatSafeMode,
      plannerMode: "all_in_one",
    });
  };

  const SubmitArrow = dir === "rtl" ? ArrowLeft : ArrowRight;

  return (
    <div className="max-w-5xl mx-auto text-center space-y-5 sm:space-y-6 py-4 sm:py-8">
      <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/15 backdrop-blur-md border border-white/25 text-white text-xs font-semibold tracking-wide max-w-full shadow-sm">
        <span className="relative flex h-2 w-2 shrink-0">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#5EEAD4] opacity-75" />
          <span className="relative inline-flex rounded-full h-2 w-2 bg-[#2DD4BF]" />
        </span>
        <span className="truncate">{t("Editorial Luxury V6 · 36+ מומחי חופשות בסנכרון חי", "Editorial Luxury V6 · 36+ AI Travel Specialists Live")}</span>
      </div>

      <h1 className="font-serif text-4xl sm:text-6xl lg:text-[4.25rem] font-bold text-white tracking-[-0.02em] leading-[1.08] drop-shadow-sm">
        {t("מסע יוקרה אישי", "Curated journeys,")}
        <span className="block italic font-normal text-[#F5E1B9] mt-1">
          {t("מתוכנן עבורך בזמן אמת", "orchestrated live")}
        </span>
      </h1>

      <p className="font-sans text-white/90 text-sm sm:text-base lg:text-lg max-w-2xl mx-auto leading-relaxed px-2">
        {t(
          'טיסות מנתב"ג, מלונות בוטיק, כשרות ושבת, ויזות ותקציב מדויק ב-₪/$/€ — בחוויה עריכתית שקטה ומדויקת.',
          "Live TLV flights, boutique hotels, kosher & Shabbat filters, visas, and multi-currency budgeting — crafted effortlessly."
        )}
      </p>

      {/* Mode Switcher: Segmented Search Bar vs Free AI Prompt */}
      <div className="inline-flex items-center gap-1 p-1 rounded-full bg-black/35 backdrop-blur-md border border-white/20">
        <button
          type="button"
          onClick={() => setMode("segmented")}
          className={`min-h-[38px] px-4 rounded-full text-xs font-bold flex items-center gap-1.5 transition cursor-pointer ${
            mode === "segmented" ? "bg-white text-[#1C1917] shadow-sm" : "text-white/85 hover:text-white"
          }`}
        >
          <Search className="w-3.5 h-3.5" />
          <span>{t("חיפוש מובנה", "Segmented Search")}</span>
        </button>
        <button
          type="button"
          onClick={() => setMode("prompt")}
          className={`min-h-[38px] px-4 rounded-full text-xs font-bold flex items-center gap-1.5 transition cursor-pointer ${
            mode === "prompt" ? "bg-white text-[#1C1917] shadow-sm" : "text-white/85 hover:text-white"
          }`}
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>{t("פרומפט AI חופשי", "AI Prompt")}</span>
        </button>
      </div>

      {/* Primary Search Surface */}
      <div className="pt-1">
        {mode === "segmented" ? (
          <EditorialSearchBar
            onSubmit={onSubmit}
            isStreaming={isStreaming}
            initialDestination={initialDestination}
            selectedPreset={preset}
          />
        ) : (
          <form
            onSubmit={handlePromptSubmit}
            className="w-full max-w-4xl mx-auto bg-surface text-ink rounded-3xl sm:rounded-full border border-hairline-strong shadow-[var(--shadow-float)] p-2 flex flex-col sm:flex-row items-stretch sm:items-center gap-2 text-start"
          >
            <div className="flex-1 flex items-center min-w-0 px-3">
              <Sparkles className="w-4 h-4 text-brand shrink-0 me-2.5" />
              <input
                type="search"
                value={prompt}
                onChange={(e) => { setPrompt(e.target.value); setActiveChip(null); }}
                placeholder={t("תכנן לי 5 ימים בטוקיו עם אוכל כשר ותקציב ₪12,000", "Plan 5 days in Tokyo with kosher food and $3,200 budget")}
                aria-label={t("תיאור החופשה בשפה טבעית", "Natural language trip prompt")}
                className="w-full appearance-none bg-transparent border-0 outline-none py-3 text-sm sm:text-base text-ink placeholder:text-ink-subtle"
              />
            </div>
            <button
              type="submit"
              disabled={isStreaming}
              className="editorial-btn-primary min-h-[50px] px-6 rounded-2xl sm:rounded-full text-sm font-bold flex items-center justify-center gap-2 shrink-0 disabled:opacity-75 cursor-pointer"
            >
              {isStreaming ? (
                <><Radio className="w-4 h-4 animate-pulse" /><span>{t("מתכנן בחי...", "Streaming...")}</span></>
              ) : (
                <><span>{t("תכנן עכשיו", "Plan Now")}</span><SubmitArrow className="w-4 h-4" /></>
              )}
            </button>
          </form>
        )}
      </div>

      {/* Curated Inspiration Chips */}
      <div className="snap-strip no-scrollbar items-center gap-2 justify-start sm:justify-center pb-0.5 pt-1">
        {CURATED_CHIPS.map((chip) => (
          <button
            key={chip.id}
            type="button"
            onClick={() => applyChip(chip)}
            className={`min-h-[40px] px-4 py-1.5 rounded-full text-xs font-semibold border backdrop-blur-md transition active:scale-95 shrink-0 cursor-pointer ${
              activeChip === chip.id
                ? "bg-white text-[#1C1917] border-white shadow-md"
                : "bg-black/30 border-white/25 text-white hover:bg-white/20"
            }`}
          >
            {locale === "he" ? chip.labelHe : chip.labelEn}
          </button>
        ))}
      </div>

      {/* Secondary Hero Actions */}
      <div className="flex flex-wrap items-center justify-center gap-2.5 pt-1 text-xs">
        {onOpenVideo && (
          <button
            type="button"
            onClick={onOpenVideo}
            className="min-h-[44px] flex items-center gap-2 px-4 rounded-full bg-white/15 hover:bg-white/25 backdrop-blur-md border border-white/25 text-white font-semibold transition active:scale-95 cursor-pointer"
          >
            <Play className="w-3.5 h-3.5 text-[#5EEAD4] fill-current" />
            <span>{t("צפה בהדגמה", "Watch Demo")}</span>
          </button>
        )}
        <Link
          href="/flights"
          className="min-h-[44px] flex items-center gap-2 px-4 rounded-full bg-white/15 hover:bg-white/25 backdrop-blur-md border border-white/25 text-white font-semibold transition active:scale-95"
        >
          <Plane className="w-3.5 h-3.5 text-[#F5E1B9]" />
          <span>{t('לוח טיסות חגים מנתב"ג', "TLV Holiday Flights")}</span>
        </Link>
        <a
          href="#planner-form"
          onClick={() => onOpenClassicForm?.()}
          className="min-h-[44px] flex items-center gap-1.5 px-4 rounded-full bg-transparent hover:bg-white/15 border border-white/25 text-white/90 hover:text-white font-medium transition"
        >
          <span>{t("לטופס התכנון המלא", "Open Full Classic Planner")}</span>
          <ChevronDown className="w-3.5 h-3.5" />
        </a>
      </div>
    </div>
  );
};
