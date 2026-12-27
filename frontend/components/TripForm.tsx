"use client";

import React, { useState, useEffect } from "react";
import {
  Plane,
  Calendar,
  DollarSign,
  Clock,
  MapPin,
  ArrowLeft,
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
  { name: "רומא, איטליה", short: "רומא", emoji: "🏛️" },
  { name: "פריז, צרפת", short: "פריז", emoji: "🗼" },
  { name: "סנטוריני, יוון", short: "סנטוריני", emoji: "🏖️" },
  { name: "טוקיו, יפן", short: "טוקיו", emoji: "🍣" },
  { name: "באלי, אינדונזיה", short: "באלי", emoji: "🏝️" },
  { name: "ברצלונה, ספרד", short: "ברצלונה", emoji: "🇪🇸" },
  { name: "לונדון, אנגליה", short: "לונדון", emoji: "🇬🇧" },
  { name: 'ניו יורק, ארה"ב', short: "ניו יורק", emoji: "🗽" },
  { name: "דובאי, איחוד האמירויות", short: "דובאי", emoji: "🕌" },
];

const AVAILABLE_INTERESTS = [
  "🏛️ היסטוריה ותרבות",
  "🍷 קולינריה ויין",
  "🎨 אמנות ומוזיאונים",
  "🌲 טבע ונופים",
  "🏖️ חופים ורוגע",
  "🍸 חיי לילה ומועדונים",
  "🛍️ קניות ושווקים",
  "🗺️ מקומות סודיים",
];

export const TripForm: React.FC<TripFormProps> = ({ onSubmit, isLoading, selectedDestination }) => {
  const { currency, currencyConfig, setCurrency, convert, convertToUsd } = useCurrency();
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
    <div className="bg-surface text-ink rounded-3xl sm:rounded-[32px] p-5 sm:p-7 lg:p-8 shadow-[var(--shadow-float)] relative border border-hairline text-start font-sans w-full">
      {/* Header & Tabs Row */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-5 pb-4 border-b border-hairline">
        <div>
          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            <h3 className="text-xl sm:text-2xl font-serif font-bold text-ink tracking-tight">
              לאן היעד הבא שלך?
            </h3>
            <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-soft border border-brand/25 text-brand text-[11px] sm:text-xs font-semibold shrink-0">
              <span className="w-1.5 h-1.5 rounded-full bg-brand animate-pulse" />
              <span>36+ מומחי חופשות זמינים</span>
            </div>
          </div>
          <p className="text-xs sm:text-sm text-ink-muted mt-1.5 leading-relaxed">
            תכנון חופשה אישי, השוואת טיסות מנתב&quot;ג, מלונות בוטיק, ניווט, כשרות, שופינג ללא מע&quot;מ וסנכרון ליומן
          </p>
        </div>

        {/* Mode selector tabs */}
        <div className="grid grid-cols-3 sm:flex items-center gap-1.5 bg-elevated p-1.5 rounded-2xl border border-hairline text-[11px] sm:text-xs font-semibold shrink-0">
          {([
            { id: "all_in_one" as const, icon: Sparkles, label: "חבילה מלאה" },
            { id: "flights" as const, icon: Plane, label: 'טיסות ונתב"ג' },
            { id: "hotels" as const, icon: Hotel, label: "מלונות ואוכל" },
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
            יעדים מבוקשים:
          </span>
          {POPULAR_DESTINATIONS.map((dest) => (
            <button
              key={dest.name}
              type="button"
              onClick={() => setFormData({ ...formData, destination: dest.name })}
              className={`px-3.5 py-1.5 min-h-[38px] rounded-full shrink-0 transition border flex items-center gap-1.5 font-medium cursor-pointer ${
                formData.destination === dest.name
                  ? "bg-brand text-white dark:text-slate-950 border-brand font-bold shadow-sm"
                  : "bg-surface hover:bg-brand-soft text-ink border-hairline hover:border-brand/40"
              }`}
            >
              <span>{dest.emoji}</span>
              <span>{dest.short}</span>
            </button>
          ))}
        </div>

        {/* PRIMARY SEARCH ROW 1 */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 relative">
          {/* Origin */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <Plane className="w-3.5 h-3.5 text-brand" />
                מאיפה (מוצא)
              </span>
              <button
                type="button"
                onClick={handleSwap}
                title="החלף מוצא ויעד"
                aria-label="החלף מוצא ויעד"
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
                placeholder="תל אביב (TLV)"
                className="bg-transparent border-none text-ink text-base sm:text-sm font-semibold focus:outline-none w-full placeholder:text-ink-subtle"
              />
            </div>
            <div className="flex items-center gap-2 mt-2.5 pt-2 border-t border-hairline text-[11px] text-ink-muted">
              <span>קיצור:</span>
              <button
                type="button"
                onClick={() => setFormData({ ...formData, origin: "תל אביב (TLV)" })}
                className="hover:text-brand transition underline font-medium py-0.5 cursor-pointer"
              >
                נתב&quot;ג (TLV)
              </button>
              <span>•</span>
              <button
                type="button"
                onClick={() => setFormData({ ...formData, origin: "רמון אילת (ETM)" })}
                className="hover:text-brand transition underline font-medium py-0.5 cursor-pointer"
              >
                רמון (ETM)
              </button>
            </div>
          </div>

          {/* Destination */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-brand" />
                אל (יעד החופשה)
              </span>
              <span className="text-[10px] text-brand font-mono font-semibold">כל העולם</span>
            </div>
            <div className="flex items-center gap-2 mt-2">
              <span className="w-2 h-2 rounded-full bg-luxury shrink-0" />
              <input
                type="text"
                required
                disabled={isLoading}
                value={formData.destination}
                onChange={(e) => setFormData({ ...formData, destination: e.target.value })}
                placeholder="באלי, רומא, פריז, טוקיו..."
                className="bg-transparent border-none text-ink text-base sm:text-sm font-semibold focus:outline-none w-full placeholder:text-ink-subtle"
              />
            </div>
            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline truncate">
              {formData.destination ? `יעד נבחר: ${formData.destination}` : "הקלד עיר, אי, חוף או מדינה"}
            </div>
          </div>

          {/* Departure Date */}
          <div className={fieldCardCls}>
            <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5 text-brand" />
              תאריך המראה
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
              <span>חזרה משוערת:</span>
              <span dir="ltr" className="text-ink font-semibold tabular-nums">{getReturnDateFormatted()}</span>
            </div>
          </div>

          {/* Duration Stepper */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-brand" />
                משך החופשה
              </span>
              <div className="flex items-center gap-1">
                {[
                  { d: 4, lbl: 'סופ"ש' },
                  { d: 7, lbl: "שבוע" },
                  { d: 14, lbl: "14" },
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
              <button type="button" onClick={() => adjustDays(-1)} aria-label="הפחת ימים" className={stepperBtnCls}>
                <Minus className="w-4 h-4" />
              </button>
              <div className="text-base sm:text-sm font-bold text-ink tabular-nums">
                <span dir="ltr">{formData.durationDays}</span> <span className="text-xs font-normal text-ink-muted">ימים</span>
              </div>
              <button type="button" onClick={() => adjustDays(1)} aria-label="הוסף ימים" className={stepperBtnCls}>
                <Plus className="w-4 h-4" />
              </button>
            </div>
            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline">
              {formData.durationDays <= 4 ? "גיחה קצרה" : formData.durationDays <= 9 ? "חופשה שבועית קלאסית" : "מסע עומק מקיף"}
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
                הרכב נוסעים
              </span>
              <div className="flex items-center gap-1">
                {[
                  { n: 1, lbl: "יחיד" },
                  { n: 2, lbl: "זוג" },
                  { n: 4, lbl: "משפחה" },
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
              <button type="button" onClick={() => adjustTravelers(-1)} aria-label="הפחת נוסעים" className={stepperBtnCls}>
                <Minus className="w-4 h-4" />
              </button>
              <div className="text-base sm:text-sm font-bold text-ink">
                <span dir="ltr" className="tabular-nums">{travelers}</span> {travelers === 1 ? "נוסע יחיד" : "נוסעים"}
              </div>
              <button type="button" onClick={() => adjustTravelers(1)} aria-label="הוסף נוסעים" className={stepperBtnCls}>
                <Plus className="w-4 h-4" />
              </button>
            </div>
            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline">
              חישוב עלות טיסה ומלונות לכל הנוסעים
            </div>
          </div>

          {/* Travel Style */}
          <div className={fieldCardCls}>
            <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
              <Compass className="w-3.5 h-3.5 text-brand" />
              סגנון נסיעה ולינה
            </span>
            <select
              value={formData.travelStyle}
              onChange={(e) => setFormData({ ...formData, travelStyle: e.target.value as TripFormData["travelStyle"] })}
              disabled={isLoading}
              className="bg-surface border border-hairline rounded-xl px-2.5 py-2.5 text-ink text-base sm:text-xs font-semibold focus:outline-none focus:border-brand w-full mt-2 cursor-pointer"
            >
              <option value="balanced" className="bg-surface text-ink">מאוזן (מלונות 3-4 כוכבים, מרכזי)</option>
              <option value="budget" className="bg-surface text-ink">חסכוני (הוסטלים, דירות, תחבורה ציבורית)</option>
              <option value="luxury" className="bg-surface text-ink">יוקרתי (ריזורטים ומלונות 5 כוכבים, פרימיום)</option>
            </select>
            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline">
              התאמת מלונות ודירוג כוכבים
            </div>
          </div>

          {/* Budget & Currency */}
          <div className={fieldCardCls}>
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <span className="text-[11px] text-ink-muted font-semibold flex items-center gap-1.5">
                <DollarSign className="w-3.5 h-3.5 text-brand" />
                תקציב כולל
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
                  חסכוני
                </button>
                <button
                  type="button"
                  onClick={() => selectBudgetPreset("balanced")}
                  className="px-2 py-1.5 rounded-lg bg-brand-soft border border-brand/25 text-brand font-bold transition cursor-pointer"
                >
                  מאוזן
                </button>
                <button
                  type="button"
                  onClick={() => selectBudgetPreset("luxury")}
                  className="px-2 py-1.5 rounded-lg bg-amber-500/12 border border-amber-500/30 text-luxury font-semibold transition cursor-pointer"
                >
                  יוקרה
                </button>
              </div>
            </div>

            <div className="text-[11px] text-ink-muted mt-2.5 pt-2 border-t border-hairline truncate">
              {currency !== "USD" ? (
                <span dir="ltr" className="tabular-nums">~${Math.round(convertToUsd(enteredBudget)).toLocaleString()} USD (כולל 10% בלת&quot;ם)</span>
              ) : (
                'כולל הקצאת 10% כרית בלת"ם'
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
                  <span className="text-xs font-bold">הסוכנים מתכננים עבורך...</span>
                </div>
              ) : (
                <>
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-4 h-4 fill-current" />
                    <span className="text-sm font-bold">הפעל 36+ מומחים ותכנן חופשה</span>
                    <ArrowLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
                  </div>
                  <div className="text-[11px] opacity-90 font-medium bg-black/15 px-2.5 py-0.5 rounded-full max-w-full truncate">
                    {formData.origin.split(" ")[0]} ➔ {formData.destination ? formData.destination.split(",")[0] : "היעד"} ·{" "}
                    <span dir="ltr" className="tabular-nums">{formData.durationDays}</span> ימים ·{" "}
                    <span dir="ltr" className="tabular-nums">{travelers}</span> נוסעים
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
              <span>העדפות מהירות לתכנון המסע:</span>
            </div>

            <button
              type="button"
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="self-start sm:self-auto text-xs text-brand hover:underline transition flex items-center gap-1 font-semibold py-1 cursor-pointer"
            >
              <span>{showAdvanced ? "הסתר תחומי עניין אישיים" : "+ התאם תחומי עניין אישיים"}</span>
              <span className="text-ink-subtle font-normal tabular-nums">({formData.interests.length})</span>
              {showAdvanced ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
            {([
              { active: kosherOnly, toggle: () => setKosherOnly(!kosherOnly), emoji: "✡️", title: "כשרות וגלאט", sub: 'מסעדות וחב"ד', activeCls: "bg-blue-500/12 border-blue-500/40 text-blue-800 dark:text-blue-200" },
              { active: shabbatSafeMode, toggle: () => setShabbatSafeMode(!shabbatSafeMode), emoji: "🕯️", title: "מצב שומר שבת", sub: "הדלקת נרות ורדיוס הליכה", activeCls: "bg-amber-500/15 border-amber-500/45 text-amber-800 dark:text-amber-200" },
              { active: accessibilityMode, toggle: () => setAccessibilityMode(!accessibilityMode), emoji: "♿", title: "נגישות / עגלות", sub: "מסלול Step-Free למשפחות", activeCls: "bg-brand-soft border-brand/50 text-brand" },
              { active: nonstopOnly, toggle: () => setNonstopOnly(!nonstopOnly), emoji: "✈️", title: "טיסות ישירות", sub: 'ללא קונקשן מנתב"ג', activeCls: "bg-cyan-500/12 border-cyan-500/40 text-cyan-800 dark:text-cyan-200" },
              { active: checkedBagNeeded, toggle: () => setCheckedBagNeeded(!checkedBagNeeded), emoji: "🧳", title: "כולל כבודה 23kg", sub: "תמחור שקוף מראש", activeCls: "bg-emerald-500/12 border-emerald-500/40 text-emerald-800 dark:text-emerald-200" },
              { active: shoppingPriority, toggle: () => setShoppingPriority(!shoppingPriority), emoji: "🛍️", title: "שופינג ו-Tax-Free", sub: 'אאוטלטים והחזרי מע"מ', activeCls: "bg-rose-500/12 border-rose-500/40 text-rose-800 dark:text-rose-200" },
            ]).map((item) => (
              <button
                key={item.title}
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
                const isSelected = formData.interests.includes(interest);
                return (
                  <button
                    key={interest}
                    type="button"
                    disabled={isLoading}
                    onClick={() => toggleInterest(interest)}
                    className={`min-h-[40px] text-xs px-3.5 py-1.5 rounded-full border transition font-medium cursor-pointer ${
                      isSelected
                        ? "bg-brand-soft text-brand border-brand/50 font-semibold"
                        : "bg-surface text-ink-muted border-hairline hover:text-ink"
                    }`}
                  >
                    {interest}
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
