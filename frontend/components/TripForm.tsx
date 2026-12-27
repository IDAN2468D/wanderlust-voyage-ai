"use client";

import React, { useState, useEffect } from "react";
import {
  Plane,
  Calendar,
  DollarSign,
  Clock,
  MapPin,
  ArrowLeft,
  ArrowRight,
  ArrowRightLeft,
  Sparkles,
  Hotel,
  Compass,
  Users,
  Minus,
  Plus,
  ChevronDown,
  ChevronUp,
} from "lucide-react";
import { useCurrency, CurrencyCode } from "@/context/CurrencyContext";
import { useLocale } from "@/context/LocaleContext";

export interface TripFormData {
  origin: string;
  destination: string;
  startDate: string;
  durationDays: number;
  totalBudget: number;
  interests: string[];
  travelStyle: "budget" | "balanced" | "luxury";
  travelers?: number;
  nonstopOnly?: boolean;
  checkedBagNeeded?: boolean;
  kosherOnly?: boolean;
  shoppingPriority?: boolean;
  shabbatSafeMode?: boolean;
  accessibilityMode?: boolean;
  plannerMode?: "all_in_one" | "flights" | "hotels";
}

interface TripFormProps {
  onSubmit: (data: TripFormData) => void;
  isLoading: boolean;
  selectedDestination?: string;
}

const POPULAR_DESTINATIONS = [
  { heName: "רומא, איטליה", enName: "Rome, Italy", heShort: "רומא", enShort: "Rome", emoji: "🏛️" },
  { heName: "פריז, צרפת", enName: "Paris, France", heShort: "פריז", enShort: "Paris", emoji: "🗼" },
  { heName: "סנטוריני, יוון", enName: "Santorini, Greece", heShort: "סנטוריני", enShort: "Santorini", emoji: "🏖️" },
  { heName: "טוקיו, יפן", enName: "Tokyo, Japan", heShort: "טוקיו", enShort: "Tokyo", emoji: "🍣" },
  { heName: "באלי, אינדונזיה", enName: "Bali, Indonesia", heShort: "באלי", enShort: "Bali", emoji: "🏝️" },
  { heName: "ברצלונה, ספרד", enName: "Barcelona, Spain", heShort: "ברצלונה", enShort: "Barcelona", emoji: "🇪🇸" },
  { heName: "לונדון, אנגליה", enName: "London, UK", heShort: "לונדון", enShort: "London", emoji: "🇬🇧" },
  { heName: 'ניו יורק, ארה"ב', enName: "New York, USA", heShort: "ניו יורק", enShort: "New York", emoji: "🗽" },
  { heName: "דובאי, איחוד האמירויות", enName: "Dubai, UAE", heShort: "דובאי", enShort: "Dubai", emoji: "🕌" },
];

const AVAILABLE_INTERESTS = [
  { he: "🏛️ היסטוריה ותרבות", en: "🏛️ History & Culture" },
  { he: "🍷 קולינריה ויין", en: "🍷 Food & Wine" },
  { he: "🎨 אמנות ומוזיאונים", en: "🎨 Art & Museums" },
  { he: "🌲 טבע ונופים", en: "🌲 Nature & Views" },
  { he: "🏖️ חופים ורוגע", en: "🏖️ Beaches & Calm" },
  { he: "🍸 חיי לילה ומועדונים", en: "🍸 Nightlife" },
  { he: "🛍️ קניות ושווקים", en: "🛍️ Shopping & Markets" },
  { he: "🗺️ מקומות סודיים", en: "🗺️ Hidden Gems" },
];

export const TripForm: React.FC<TripFormProps> = ({ onSubmit, isLoading, selectedDestination }) => {
  const { currency, currencyConfig, setCurrency, convert, convertToUsd } = useCurrency();
  const { locale, dir, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;
  const [activeTab, setActiveTab] = useState<"all_in_one" | "flights" | "hotels">("all_in_one");
  const [showAdvanced, setShowAdvanced] = useState(false);

  const [nonstopOnly, setNonstopOnly] = useState(false);
  const [checkedBagNeeded, setCheckedBagNeeded] = useState(true);
  const [kosherOnly, setKosherOnly] = useState(false);
  const [shoppingPriority, setShoppingPriority] = useState(false);
  const [shabbatSafeMode, setShabbatSafeMode] = useState(false);
  const [accessibilityMode, setAccessibilityMode] = useState(false);

  const [travelers, setTravelers] = useState<number>(2);

  const getDefaultBudget = () => {
    if (currency === "ILS") return 8800;
    if (currency === "EUR") return 2200;
    return 2400;
  };

  const [enteredBudget, setEnteredBudget] = useState<number>(getDefaultBudget());

  useEffect(() => {
    setEnteredBudget((prev) => convert(convertToUsd(prev)) || getDefaultBudget());
  }, [currency]); // eslint-disable-line react-hooks/exhaustive-deps

  const [formData, setFormData] = useState<TripFormData>({
    origin: "תל אביב (TLV)",
    destination: selectedDestination || "באלי, אינדונזיה",
    startDate: new Date(Date.now() + 14 * 86400000).toISOString().split("T")[0],
    durationDays: 7,
    totalBudget: 2400,
    interests: ["🌲 טבע ונופים", "🏖️ חופים ורוגע", "🍷 קולינריה ויין"],
    travelStyle: "balanced",
    travelers: 2,
  });

  useEffect(() => {
    if (selectedDestination) {
      setFormData((prev) => ({ ...prev, destination: selectedDestination }));
    }
  }, [selectedDestination]);

  const getReturnDateFormatted = () => {
    try {
      const dt = new Date(formData.startDate);
      dt.setDate(dt.getDate() + formData.durationDays);
      const dd = String(dt.getDate()).padStart(2, "0");
      const mm = String(dt.getMonth() + 1).padStart(2, "0");
      const yyyy = dt.getFullYear();
      return `${dd}/${mm}/${yyyy}`;
    } catch {
      return "";
    }
  };

  const handleSwap = () => {
    setFormData((prev) => ({
      ...prev,
      origin: prev.destination,
      destination: prev.origin,
    }));
  };

  const toggleInterest = (interest: string) => {
    if (isLoading) return;
    setFormData((prev) => {
      const exists = prev.interests.includes(interest);
      return {
        ...prev,
        interests: exists ? prev.interests.filter((i) => i !== interest) : [...prev.interests, interest],
      };
    });
  };

  const adjustDays = (delta: number) => {
    setFormData((prev) => ({
      ...prev,
      durationDays: Math.min(30, Math.max(1, prev.durationDays + delta)),
    }));
  };

  const adjustTravelers = (delta: number) => {
    const next = Math.min(10, Math.max(1, travelers + delta));
    setTravelers(next);
    setFormData((prev) => ({ ...prev, travelers: next }));
  };

  const selectBudgetPreset = (tier: "budget" | "balanced" | "luxury") => {
    let amount = 2400;
    if (tier === "budget") {
      amount = currency === "ILS" ? 4500 : currency === "EUR" ? 1100 : 1200;
    } else if (tier === "balanced") {
      amount = currency === "ILS" ? 9000 : currency === "EUR" ? 2200 : 2400;
    } else {
      amount = currency === "ILS" ? 18000 : currency === "EUR" ? 4500 : 5000;
    }
    setEnteredBudget(amount);
    setFormData((prev) => ({ ...prev, travelStyle: tier }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.destination.trim()) return;

    const activeInterests = [...formData.interests];
    if (kosherOnly && !activeInterests.includes('כשרות וחב"ד')) {
      activeInterests.push('כשרות וחב"ד');
    }
    if (shoppingPriority && !activeInterests.includes("🛍️ קניות ושווקים")) {
      activeInterests.push("🛍️ קניות ושווקים");
    }

    const budgetInUsd = convertToUsd(enteredBudget);
    onSubmit({
      ...formData,
      totalBudget: budgetInUsd,
      interests: activeInterests,
      travelers,
      nonstopOnly,
      checkedBagNeeded,
      kosherOnly,
      shoppingPriority,
      shabbatSafeMode,
      accessibilityMode,
      plannerMode: activeTab,
    });
  };

  const fieldCardCls = "p-4 rounded-2xl bg-elevated/65 hover:bg-elevated border border-hairline hover:border-hairline-strong transition flex flex-col justify-between";
  const stepperBtnCls = "w-10 h-10 sm:w-9 sm:h-9 rounded-xl bg-surface hover:bg-brand-soft border border-hairline text-ink flex items-center justify-center transition cursor-pointer";

  return (
    <div dir={dir} className="bg-surface text-ink rounded-3xl sm:rounded-[32px] p-5 sm:p-7 lg:p-8 shadow-[var(--shadow-float)] relative border border-hairline text-start font-sans w-full">
      {/* Header & Tabs Row */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-5 pb-4 border-b border-hairline">
        <div>
          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            <h3 className="text-xl sm:text-2xl font-serif font-bold text-ink tracking-tight">
              {t("לאן היעד הבא שלך?", "Where are you heading next?")}
            </h3>
            <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-soft border border-brand/25 text-brand text-[11px] sm:text-xs font-semibold shrink-0">
              <span className="w-1.5 h-1.5 rounded-full bg-brand animate-pulse" />
              <span>{t("36+ מומחי חופשות זמינים", "36+ travel specialists online")}</span>
            </div>
          </div>
          <p className="text-xs sm:text-sm text-ink-muted mt-1.5 leading-relaxed">
            {t(
              'תכנון חופשה אישי, השוואת טיסות מנתב"ג, מלונות בוטיק, ניווט, כשרות, שופינג ללא מע"מ וסנכרון ליומן',
              "Tailored planning, TLV flight comparison, boutique hotels, transit, kosher dining, tax-free shopping & calendar sync"
            )}
          </p>
        </div>

        {/* Mode selector tabs */}
        <div className="grid grid-cols-3 sm:flex items-center gap-1.5 bg-elevated p-1.5 rounded-2xl border border-hairline text-[11px] sm:text-xs font-semibold shrink-0">
          {([
            { id: "all_in_one" as const, icon: Sparkles, label: t("חבילה מלאה", "Full Package") },
            { id: "flights" as const, icon: Plane, label: t('טיסות ונתב"ג', "TLV Flights") },
            { id: "hotels" as const, icon: Hotel, label: t("מלונות ואוכל", "Stays & Dining") },
          ]).map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`min-h-[44px] sm:min-h-[40px] py-2 px-2.5 sm:px-3.5 rounded-xl flex items-center justify-center gap-1.5 transition text-center cursor-pointer ${
                  activeTab === tab.id
                    ? "bg-brand text-white dark:text-slate-950 shadow-sm font-bold"
                    : "text-ink-muted hover:text-ink"
                }`}
              >
                <Icon className="w-3.5 h-3.5 shrink-0" />
                <span className="truncate">{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Trending Destination Chips Strip */}
        <div className="snap-strip no-scrollbar items-center gap-2 py-2.5 px-3 rounded-2xl bg-elevated/60 border border-hairline text-xs">
          <span className="text-ink-muted text-[11px] sm:text-xs shrink-0 font-semibold me-1 flex items-center gap-1">
            <Compass className="w-3.5 h-3.5 text-brand" />
            {t("יעדים מבוקשים:", "Trending:")}
          </span>
          {POPULAR_DESTINATIONS.map((dest) => {
            const fullName = t(dest.heName, dest.enName);
            return (
              <button
                key={dest.enName}
                type="button"
                onClick={() => setFormData({ ...formData, destination: fullName })}
                className={`px-3.5 py-1.5 min-h-[38px] rounded-full shrink-0 transition border flex items-center gap-1.5 font-medium cursor-pointer ${
                  formData.destination === dest.heName || formData.destination === dest.enName
                    ? "bg-brand text-white dark:text-slate-950 border-brand font-bold shadow-sm"
                    : "bg-surface hover:bg-brand-soft text-ink border-hairline hover:border-brand/40"
                }`}
              >
                <span>{dest.emoji}</span>
                <span>{t(dest.heShort, dest.enShort)}</span>
              </button>
            );
          })}
        </div>

        {/* PRIMARY SEARCH ROW 1 */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 relative">
          {/* Origin */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <Plane className="w-3.5 h-3.5 text-brand" />
                {t("מאיפה (מוצא)", "From (Origin)")}
              </span>
              <button
                type="button"
                onClick={handleSwap}
                title={t("החלף מוצא ויעד", "Swap origin and destination")}
                aria-label={t("החלף מוצא ויעד", "Swap origin and destination")}
                className="w-9 h-9 rounded-xl bg-surface hover:bg-brand-soft border border-hairline text-brand hover:rotate-180 transition-all duration-300 flex items-center justify-center cursor-pointer"
              >
                <ArrowRightLeft className="w-3.5 h-3.5" />
              </button>
            </div>
            <div className="flex items-center gap-2 mt-2">
              <span className="w-2 h-2 rounded-full bg-brand shrink-0" />
              <input
                type="text"
                required
                disabled={isLoading}
                value={formData.origin}
                onChange={(e) => setFormData({ ...formData, origin: e.target.value })}
                placeholder={t("תל אביב (TLV)", "Tel Aviv (TLV)")}
                className="bg-transparent border-none text-ink text-base sm:text-sm font-semibold focus:outline-none w-full placeholder:text-ink-subtle"
              />
            </div>
            <div className="flex items-center gap-2 mt-2.5 pt-2 border-t border-hairline text-[11px] text-ink-muted">
              <span>{t("קיצור:", "Quick:")}</span>
              <button
                type="button"
                onClick={() => setFormData({ ...formData, origin: t("תל אביב (TLV)", "Tel Aviv (TLV)") })}
                className="hover:text-brand transition underline font-medium py-0.5 cursor-pointer"
              >
                {t('נתב"ג (TLV)', "TLV")}
              </button>
              <span>•</span>
              <button
                type="button"
                onClick={() => setFormData({ ...formData, origin: t("רמון אילת (ETM)", "Eilat Ramon (ETM)") })}
                className="hover:text-brand transition underline font-medium py-0.5 cursor-pointer"
              >
                {t("רמון (ETM)", "Ramon (ETM)")}
              </button>
            </div>
          </div>

          {/* Destination */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-brand" />
                {t("אל (יעד החופשה)", "To (Destination)")}
              </span>
              <span className="text-[10px] text-brand font-mono font-semibold">{t("כל העולם", "Worldwide")}</span>
            </div>
            <div className="flex items-center gap-2 mt-2">
              <span className="w-2 h-2 rounded-full bg-luxury shrink-0" />
              <input
                type="text"
                required
                disabled={isLoading}
                value={formData.destination}
                onChange={(e) => setFormData({ ...formData, destination: e.target.value })}
                placeholder={t("באלי, רומא, פריז, טוקיו...", "Bali, Rome, Paris, Tokyo...")}
                className="bg-transparent border-none text-ink text-base sm:text-sm font-semibold focus:outline-none w-full placeholder:text-ink-subtle"
              />
            </div>
            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline truncate">
              {formData.destination
                ? t(`יעד נבחר: ${formData.destination}`, `Selected: ${formData.destination}`)
                : t("הקלד עיר, אי, חוף או מדינה", "Enter a city, island, or country")}
            </div>
          </div>

          {/* Departure Date */}
          <div className={fieldCardCls}>
            <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5 text-brand" />
              {t("תאריך המראה", "Departure Date")}
            </span>
            <input
              type="date"
              dir="ltr"
              required
              disabled={isLoading}
              value={formData.startDate}
              onChange={(e) => setFormData({ ...formData, startDate: e.target.value })}
              className="bg-transparent border-none text-ink text-base sm:text-xs font-semibold tabular-nums focus:outline-none w-full mt-2 py-1"
            />
            <div className="text-[11px] text-ink-muted mt-2 pt-2 border-t border-hairline flex items-center justify-between">
              <span>{t("חזרה משוערת:", "Est. return:")}</span>
              <span dir="ltr" className="text-ink font-semibold tabular-nums">{getReturnDateFormatted()}</span>
            </div>
          </div>

          {/* Duration Stepper */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-brand" />
                {t("משך החופשה", "Duration")}
              </span>
              <div className="flex items-center gap-1">
                {[
                  { d: 4, lbl: t('סופ"ש', "4d") },
                  { d: 7, lbl: t("שבוע", "7d") },
                  { d: 14, lbl: "14d" },
                ].map((q) => (
                  <button
                    key={q.d}
                    type="button"
                    onClick={() => setFormData({ ...formData, durationDays: q.d })}
                    className={`text-[10px] px-2 py-1 rounded-lg border transition cursor-pointer ${
                      formData.durationDays === q.d
                        ? "bg-brand-soft border-brand/30 text-brand font-bold"
                        : "bg-surface border-hairline text-ink-muted hover:text-ink"
                    }`}
                  >
                    {q.lbl}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between mt-2.5">
              <button type="button" onClick={() => adjustDays(-1)} aria-label={t("הפחת ימים", "Decrease days")} className={stepperBtnCls}>
                <Minus className="w-4 h-4" />
              </button>
              <div className="text-base sm:text-sm font-bold text-ink tabular-nums">
                <span dir="ltr">{formData.durationDays}</span> <span className="text-xs font-normal text-ink-muted">{t("ימים", "days")}</span>
              </div>
              <button type="button" onClick={() => adjustDays(1)} aria-label={t("הוסף ימים", "Increase days")} className={stepperBtnCls}>
                <Plus className="w-4 h-4" />
              </button>
            </div>
            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline">
              {formData.durationDays <= 4
                ? t("גיחה קצרה", "Short getaway")
                : formData.durationDays <= 9
                ? t("חופשה שבועית קלאסית", "Classic week-long trip")
                : t("מסע עומק מקיף", "Deep exploration")}
            </div>
          </div>
        </div>

        {/* PRIMARY SEARCH ROW 2 */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Travelers */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <Users className="w-3.5 h-3.5 text-brand" />
                {t("הרכב נוסעים", "Travelers")}
              </span>
              <div className="flex items-center gap-1">
                {[
                  { n: 1, lbl: t("יחיד", "Solo") },
                  { n: 2, lbl: t("זוג", "Couple") },
                  { n: 4, lbl: t("משפחה", "Family") },
                ].map((q) => (
                  <button
                    key={q.n}
                    type="button"
                    onClick={() => { setTravelers(q.n); setFormData((p) => ({ ...p, travelers: q.n })); }}
                    className={`text-[10px] px-2 py-1 rounded-lg border transition cursor-pointer ${
                      travelers === q.n
                        ? "bg-brand-soft border-brand/30 text-brand font-bold"
                        : "bg-surface border-hairline text-ink-muted hover:text-ink"
                    }`}
                  >
                    {q.lbl}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between mt-2.5">
              <button type="button" onClick={() => adjustTravelers(-1)} aria-label={t("הפחת נוסעים", "Decrease travelers")} className={stepperBtnCls}>
                <Minus className="w-4 h-4" />
              </button>
              <div className="text-base sm:text-sm font-bold text-ink">
                <span dir="ltr" className="tabular-nums">{travelers}</span> {travelers === 1 ? t("נוסע יחיד", "traveler") : t("נוסעים", "travelers")}
              </div>
              <button type="button" onClick={() => adjustTravelers(1)} aria-label={t("הוסף נוסעים", "Increase travelers")} className={stepperBtnCls}>
                <Plus className="w-4 h-4" />
              </button>
            </div>
            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline">
              {t("חישוב עלות טיסה ומלונות לכל הנוסעים", "Totals flights & hotels for all travelers")}
            </div>
          </div>

          {/* Travel Style */}
          <div className={fieldCardCls}>
            <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
              <Compass className="w-3.5 h-3.5 text-brand" />
              {t("סגנון נסיעה ולינה", "Travel Style")}
            </span>
            <select
              value={formData.travelStyle}
              onChange={(e) => setFormData({ ...formData, travelStyle: e.target.value as TripFormData["travelStyle"] })}
              disabled={isLoading}
              className="bg-surface border border-hairline rounded-xl px-2.5 py-2.5 text-ink text-base sm:text-xs font-semibold focus:outline-none focus:border-brand w-full mt-2 cursor-pointer"
            >
              <option value="balanced" className="bg-surface text-ink">{t("מאוזן (מלונות 3-4 כוכבים, מרכזי)", "Balanced (3–4★ central hotels)")}</option>
              <option value="budget" className="bg-surface text-ink">{t("חסכוני (הוסטלים, דירות, תחבורה ציבורית)", "Budget (apartments, public transit)")}</option>
              <option value="luxury" className="bg-surface text-ink">{t("יוקרתי (ריזורטים ומלונות 5 כוכבים, פרימיום)", "Luxury (5★ resorts & boutique stays)")}</option>
            </select>
            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline">
              {t("התאמת מלונות ודירוג כוכבים", "Matches hotel tier & star rating")}
            </div>
          </div>

          {/* Budget & Currency */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <DollarSign className="w-3.5 h-3.5 text-brand" />
                {t("תקציב כולל", "Total Budget")}
              </span>

              <div dir="ltr" className="flex items-center gap-1 bg-surface p-0.5 rounded-xl border border-hairline text-[10px]">
                {(["ILS", "USD", "EUR"] as CurrencyCode[]).map((cur) => (
                  <button
                    key={cur}
                    type="button"
                    onClick={() => setCurrency(cur)}
                    className={`px-2 py-1 rounded-lg font-bold transition cursor-pointer ${
                      currency === cur ? "bg-brand text-white dark:text-slate-950 shadow-sm" : "text-ink-muted hover:text-ink"
                    }`}
                  >
                    {cur === "ILS" ? "₪" : cur === "USD" ? "$" : "€"} {cur}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-2 mt-2.5">
              <div className="flex-1 flex items-center gap-1.5 bg-surface px-3 py-1.5 rounded-xl border border-hairline min-w-0">
                <input
                  type="number"
                  dir="ltr"
                  min={currency === "ILS" ? 1000 : 200}
                  step={currency === "ILS" ? 250 : 50}
                  required
                  disabled={isLoading}
                  value={enteredBudget}
                  onChange={(e) => setEnteredBudget(parseInt(e.target.value, 10) || 0)}
                  className="bg-transparent border-none text-ink text-base sm:text-sm font-bold tabular-nums focus:outline-none w-full min-w-0"
                />
                <span dir="ltr" className="text-xs font-bold text-brand shrink-0">{currencyConfig.symbol}</span>
              </div>

              <div className="flex items-center gap-1 shrink-0 text-[10px]">
                <button
                  type="button"
                  onClick={() => selectBudgetPreset("budget")}
                  className="px-2 py-1.5 rounded-lg bg-surface hover:bg-elevated border border-hairline text-ink-muted hover:text-ink transition cursor-pointer"
                >
                  {t("חסכוני", "Budget")}
                </button>
                <button
                  type="button"
                  onClick={() => selectBudgetPreset("balanced")}
                  className="px-2 py-1.5 rounded-lg bg-brand-soft border border-brand/25 text-brand font-bold transition cursor-pointer"
                >
                  {t("מאוזן", "Balanced")}
                </button>
                <button
                  type="button"
                  onClick={() => selectBudgetPreset("luxury")}
                  className="px-2 py-1.5 rounded-lg bg-amber-500/12 border border-amber-500/30 text-luxury font-semibold transition cursor-pointer"
                >
                  {t("יוקרה", "Luxury")}
                </button>
              </div>
            </div>

            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline truncate">
              {currency !== "USD" ? (
                <span dir="ltr" className="tabular-nums">
                  ~${Math.round(convertToUsd(enteredBudget)).toLocaleString()} USD {t('(כולל 10% בלת"ם)', "(incl. 10% buffer)")}
                </span>
              ) : (
                t('כולל הקצאת 10% כרית בלת"ם', "Includes 10% contingency buffer")
              )}
            </div>
          </div>

          {/* Primary Submit CTA */}
          <div className="flex flex-col justify-end sm:col-span-2 lg:col-span-1">
            <button
              type="submit"
              disabled={isLoading}
              className="editorial-btn-primary w-full h-full min-h-[84px] sm:min-h-[96px] p-4 rounded-2xl font-bold text-sm flex flex-col items-center justify-center gap-1.5 disabled:opacity-60 disabled:cursor-not-allowed group transition-all cursor-pointer"
            >
              {isLoading ? (
                <div className="flex items-center gap-2">
                  <div className="w-5 h-5 border-2 border-current/30 border-t-current rounded-full animate-spin" />
                  <span className="text-xs font-bold">{t("הסוכנים מתכננים עבורך...", "Agents are planning...")}</span>
                </div>
              ) : (
                <>
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-4 h-4 fill-current" />
                    <span className="text-sm font-bold">{t("הפעל 36+ מומחים ותכנן חופשה", "Plan with 36+ AI Specialists")}</span>
                    <DirArrow className={`w-4 h-4 transition-transform ${locale === "en" ? "group-hover:translate-x-1" : "group-hover:-translate-x-1"}`} />
                  </div>
                  <div className="text-[11px] opacity-90 font-medium bg-black/15 px-2.5 py-0.5 rounded-full max-w-full truncate">
                    {formData.origin.split(" ")[0]} ➔ {formData.destination ? formData.destination.split(",")[0] : t("היעד", "Destination")} ·{" "}
                    <span dir="ltr" className="tabular-nums">{formData.durationDays}</span> {t("ימים", "days")} ·{" "}
                    <span dir="ltr" className="tabular-nums">{travelers}</span> {t("נוסעים", "pax")}
                  </div>
                </>
              )}
            </button>
          </div>
        </div>

        {/* BOTTOM ROW: Specialist Toggles + Interests Accordion */}
        <div className="p-4 rounded-2xl bg-elevated/55 border border-hairline space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="text-[11px] font-bold text-ink-muted tracking-wide flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-brand shrink-0" />
              <span>{t("העדפות מהירות לתכנון המסע:", "Quick trip preferences:")}</span>
            </div>

            <button
              type="button"
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="self-start sm:self-auto text-xs text-brand hover:underline transition flex items-center gap-1 font-semibold py-1 cursor-pointer"
            >
              <span>{showAdvanced ? t("הסתר תחומי עניין אישיים", "Hide personal interests") : t("+ התאם תחומי עניין אישיים", "+ Customize personal interests")}</span>
              <span className="text-ink-subtle font-normal tabular-nums">({formData.interests.length})</span>
              {showAdvanced ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
            {([
              { active: kosherOnly, toggle: () => setKosherOnly(!kosherOnly), emoji: "✡️", title: t("כשרות וגלאט", "Kosher"), sub: t('מסעדות וחב"ד', "Dining & Chabad"), activeCls: "bg-blue-500/12 border-blue-500/40 text-blue-800 dark:text-blue-200" },
              { active: shabbatSafeMode, toggle: () => setShabbatSafeMode(!shabbatSafeMode), emoji: "🕯️", title: t("מצב שומר שבת", "Shabbat-Safe"), sub: t("הדלקת נרות ורדיוס הליכה", "Candles & walking zone"), activeCls: "bg-amber-500/15 border-amber-500/45 text-amber-800 dark:text-amber-200" },
              { active: accessibilityMode, toggle: () => setAccessibilityMode(!accessibilityMode), emoji: "♿", title: t("נגישות / עגלות", "Accessible"), sub: t("מסלול Step-Free למשפחות", "Step-free routes"), activeCls: "bg-brand-soft border-brand/50 text-brand" },
              { active: nonstopOnly, toggle: () => setNonstopOnly(!nonstopOnly), emoji: "✈️", title: t("טיסות ישירות", "Direct Flights"), sub: t('ללא קונקשן מנתב"ג', "Nonstop from TLV"), activeCls: "bg-cyan-500/12 border-cyan-500/40 text-cyan-800 dark:text-cyan-200" },
              { active: checkedBagNeeded, toggle: () => setCheckedBagNeeded(!checkedBagNeeded), emoji: "🧳", title: t("כולל כבודה 23kg", "23kg Bag Included"), sub: t("תמחור שקוף מראש", "Upfront pricing"), activeCls: "bg-emerald-500/12 border-emerald-500/40 text-emerald-800 dark:text-emerald-200" },
              { active: shoppingPriority, toggle: () => setShoppingPriority(!shoppingPriority), emoji: "🛍️", title: t("שופינג ו-Tax-Free", "Shopping & VAT"), sub: t('אאוטלטים והחזרי מע"מ', "Outlets & refunds"), activeCls: "bg-rose-500/12 border-rose-500/40 text-rose-800 dark:text-rose-200" },
            ]).map((item) => (
              <button
                key={item.emoji}
                type="button"
                onClick={item.toggle}
                className={`min-h-[54px] p-2.5 rounded-xl border text-start transition flex items-center gap-2 cursor-pointer ${
                  item.active ? `${item.activeCls} font-semibold shadow-sm` : "bg-surface border-hairline text-ink-muted hover:text-ink hover:border-hairline-strong"
                }`}
              >
                <span className="text-base shrink-0">{item.emoji}</span>
                <div className="flex flex-col min-w-0">
                  <span className="text-xs font-bold truncate">{item.title}</span>
                  <span className="text-[10px] opacity-80 truncate">{item.sub}</span>
                </div>
              </button>
            ))}
          </div>

          {showAdvanced && (
            <div className="flex flex-wrap gap-2 pt-3 border-t border-hairline">
              {AVAILABLE_INTERESTS.map((interest) => {
                const value = interest.he;
                const isSelected = formData.interests.includes(value) || formData.interests.includes(interest.en);
                return (
                  <button
                    key={interest.en}
                    type="button"
                    disabled={isLoading}
                    onClick={() => toggleInterest(value)}
                    className={`min-h-[40px] text-xs px-3.5 py-1.5 rounded-full border transition font-medium cursor-pointer ${
                      isSelected
                        ? "bg-brand-soft text-brand border-brand/50 font-semibold"
                        : "bg-surface text-ink-muted border-hairline hover:text-ink"
                    }`}
                  >
                    {t(interest.he, interest.en)}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </form>
    </div>
  );
};
