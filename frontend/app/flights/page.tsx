"use client";

import React, { useState, useEffect, useRef } from "react";
import {
  Plane,
  Calendar,
  AlertTriangle,
  Luggage,
  Sparkles,
  ExternalLink,
  ShieldAlert,
  ArrowLeft,
  ArrowRight,
  Users,
  Compass,
  DollarSign,
  ChevronDown,
  ChevronUp,
  Mail,
  CheckCircle2,
  Check,
  Terminal,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLocale } from "@/context/LocaleContext";
import { getApiBaseUrl } from "@/utils/apiConfig";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import MobileBottomSheet from "@/components/ui-v6/MobileBottomSheet";

interface HolidayItem {
  key: string;
  name_he: string;
  name_en: string;
  depart_window: [string, string];
  return_window: [string, string];
  school_break: string;
  peak_season: boolean;
  peak_surcharge_window: string;
  airport_arrival_recommendation: string;
}

interface CostMath {
  bag_included: boolean;
  bag_rule_note: string;
  base_fare_usd: number;
  base_fare_nis: number;
  bag_fee_roundtrip_usd: number;
  bag_fee_roundtrip_nis: number;
  fx_fee_usd: number;
  fx_fee_nis: number;
  true_total_per_person_usd: number;
  true_total_per_person_nis: number;
  passengers: number;
  infants: number;
  total_family_usd: number;
  total_family_nis: number;
  usd_ils_rate: number;
}

interface FlightOption {
  rank: number;
  airline: string;
  tier_name: string;
  flight_number: string;
  route: string;
  destination_name: string;
  destination_code: string;
  stops: number;
  stops_text: string;
  depart_time: string;
  return_time: string;
  depart_date: string;
  return_date: string;
  duration: string;
  base_fare_usd: number;
  base_fare_nis: number;
  bag_fee_nis: number;
  bag_included: boolean;
  true_total_nis: number;
  family_total_nis: number;
  cost_math: CostMath;
  source: string;
  booking_url: string;
  shabbat_compliant: boolean;
}

interface StreamLog {
  id: string;
  stage: string;
  agent: string;
  message: string;
  type: "step_start" | "thought" | "complete";
  timestamp: string;
}

interface BoardResponse {
  holiday: {
    holiday_key: string;
    name_he: string;
    name_en: string;
    depart_date: string;
    return_date: string;
    school_break: string;
    peak_season: boolean;
    peak_surcharge_window: string;
    airport_arrival_recommendation: string;
  };
  shabbat_audit: {
    has_shabbat_or_holiday_conflict: boolean;
    conflicts: Array<{
      direction: string;
      date: string;
      reason: string;
      el_al_operates: boolean;
      israir_operates: boolean;
      arkia_foreign_operates: boolean;
      alternatives: { earlier: string; later: string };
      advisory: string;
    }>;
    summary: string;
  };
  search_links: {
    google_flights: string;
    skyscanner: string;
    kayak: string;
  };
  passengers: {
    adults: number;
    children: number;
    infants: number;
    total_passengers: number;
    checked_bag_needed: boolean;
  };
  rates_disclaimer: {
    usd_ils_rate: number;
    fx_fee_percent: number;
    source: string;
  };
  top_picks: {
    best_value?: FlightOption;
    best_for_families?: FlightOption;
    cheapest_nonstop?: FlightOption;
  };
  board_flights: FlightOption[];
  holiday_warnings: string[];
}

const QUICK_DESTINATIONS = [
  { he: "לכל יעד זול (Anywhere)", en: "Anywhere cheap", value: "anywhere" },
  { he: "אתונה (ATH)", en: "Athens (ATH)", value: "אתונה" },
  { he: "לרנקה (LCA)", en: "Larnaca (LCA)", value: "לרנקה" },
  { he: "בודפשט (BUD)", en: "Budapest (BUD)", value: "בודפשט" },
  { he: "בוקרשט (OTP)", en: "Bucharest (OTP)", value: "בוקרשט" },
  { he: "פראג (PRG)", en: "Prague (PRG)", value: "פראג" },
  { he: "רומא (FCO)", en: "Rome (FCO)", value: "רומא" },
  { he: "פריז (CDG)", en: "Paris (CDG)", value: "פריז" },
];

const HOLIDAY_PRESETS = [
  { key: "pesach", he: "פסח 2026", en: "Passover 2026", dates: "01/04 - 16/04" },
  { key: "lag_baomer", he: "ל״ג בעומר", en: "Lag BaOmer", dates: "15/05 - 18/05" },
  { key: "shavuot", he: "שבועות 2026", en: "Shavuot 2026", dates: "21/05 - 24/05" },
  { key: "summer", he: "חופש גדול", en: "Summer Break", dates: "01/07 - 25/07" },
  { key: "rosh_hashana", he: "ראש השנה", en: "Rosh Hashanah", dates: "20/09 - 24/09" },
  { key: "sukkot", he: "סוכות 2026", en: "Sukkot 2026", dates: "04/10 - 13/10" },
  { key: "hanukkah", he: "חנוכה 2026", en: "Hanukkah 2026", dates: "14/12 - 23/12" },
];

function formatDisplayDate(raw: string): string {
  if (!raw) return "";
  const isoMatch = raw.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (isoMatch) return `${isoMatch[3]}/${isoMatch[2]}/${isoMatch[1]}`;
  return raw;
}

export default function TLVHolidayFlightBoardPage() {
  const { locale, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;
  const [holidays, setHolidays] = useState<HolidayItem[]>([]);
  const [selectedHolidayKey, setSelectedHolidayKey] = useState<string>("sukkot");
  const [destination, setDestination] = useState<string>("anywhere");
  const [departDate, setDepartDate] = useState<string>("2026-10-04");
  const [returnDate, setReturnDate] = useState<string>("2026-10-13");
  const [adults, setAdults] = useState<number>(2);
  const [children, setChildren] = useState<number>(2);
  const [infants, setInfants] = useState<number>(0);
  const [checkedBagNeeded, setCheckedBagNeeded] = useState<boolean>(true);
  const [nonstopOnly, setNonstopOnly] = useState<boolean>(false);
  const [budgetCeilingNis, setBudgetCeilingNis] = useState<string>("");

  const [filterAirline, setFilterAirline] = useState<string>("all");
  const [expandedDetailsId, setExpandedDetailsId] = useState<string | null>(null);

  const [isStreaming, setIsStreaming] = useState<boolean>(false);
  const [logs, setLogs] = useState<StreamLog[]>([]);
  const [boardData, setBoardData] = useState<BoardResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { user } = useAuth();
  const [isEmailModalOpen, setIsEmailModalOpen] = useState<boolean>(false);
  const [emailInput, setEmailInput] = useState<string>("");
  const [emailStatus, setEmailStatus] = useState<"idle" | "loading" | "sent" | "error">("idle");
  const [emailFeedback, setEmailFeedback] = useState<string>("");

  const consoleEndRef = useRef<HTMLDivElement>(null);
  const boardResultsRef = useRef<HTMLDivElement>(null);
  const apiBase = getApiBaseUrl();

  useEffect(() => {
    if (user?.email && !emailInput) setEmailInput(user.email);
  }, [user?.email, emailInput]);

  const handleSendFlightBoardEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailInput || !emailInput.includes("@")) {
      setEmailFeedback(t("נא להזין כתובת אימייל תקינה.", "Please enter a valid email address."));
      setEmailStatus("error");
      return;
    }
    setEmailStatus("loading");
    setEmailFeedback("");
    try {
      const res = await fetch(`${apiBase}/api/v1/flights/send-board`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipient_email: emailInput.trim(),
          holiday_name: (locale === "en" ? boardData?.holiday.name_en : boardData?.holiday.name_he) || t("חופשה", "Holiday"),
          flights: boardData?.board_flights || [],
          search_links: boardData?.search_links,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data.status === "SUCCESS") {
        setEmailStatus("sent");
        setEmailFeedback(data.message || t("לוח הטיסות נשלח בהצלחה לכתובת המייל שלך!", "Flight board emailed successfully!"));
        setTimeout(() => { setIsEmailModalOpen(false); setEmailStatus("idle"); }, 3000);
      } else {
        setEmailStatus("error");
        setEmailFeedback(data.message || t("שגיאה בשליחת לוח הטיסות למייל.", "Failed to send flight board email."));
      }
    } catch {
      setEmailStatus("error");
      setEmailFeedback(t("שגיאת תקשורת מול שרתי המערכת.", "Connection error reaching the server."));
    }
  };

  useEffect(() => {
    async function loadHolidays() {
      try {
        const res = await fetch(`${apiBase}/api/v1/flights/holidays`);
        if (res.ok) {
          const data = await res.json();
          if (data.holidays && Array.isArray(data.holidays)) {
            setHolidays(data.holidays);
            const defaultH = data.holidays.find((h: HolidayItem) => h.key === "sukkot") || data.holidays[0];
            if (defaultH) {
              setSelectedHolidayKey(defaultH.key);
              setDepartDate(defaultH.depart_window[0]);
              setReturnDate(defaultH.return_window[1]);
            }
          }
        }
      } catch (err) {
        console.warn("Could not load holidays, using built-in presets", err);
      }
    }
    loadHolidays();
  }, [apiBase]);

  const handleHolidaySelect = (hKey: string) => {
    setSelectedHolidayKey(hKey);
    const found = holidays.find((h) => h.key === hKey);
    if (found) {
      setDepartDate(found.depart_window[0]);
      setReturnDate(found.return_window[1]);
    }
  };

  useEffect(() => {
    consoleEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  const handleRunSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsStreaming(true);
    setLogs([]);
    setErrorMessage(null);
    setBoardData(null);

    const payload = {
      holiday_name_or_key: selectedHolidayKey,
      destination: destination.trim() || "anywhere",
      depart_date: departDate,
      return_date: returnDate,
      adults: Number(adults),
      children: Number(children),
      infants: Number(infants),
      checked_bag_needed: checkedBagNeeded,
      nonstop_only: nonstopOnly,
      budget_ceiling_nis: budgetCeilingNis ? parseFloat(budgetCeilingNis) : null,
      session_id: `tlv_board_${Date.now()}`,
    };

    try {
      const response = await fetch(`${apiBase}/api/v1/flights/tlv-holiday-board/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) throw new Error(t(`שרת הטיסות החזיר שגיאה: ${response.status}`, `Flights server returned ${response.status}`));
      if (!response.body) throw new Error(t("לא התקבל זרם נתונים מהשרת.", "Empty stream from server."));

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith("data: ")) {
            try {
              const parsed = JSON.parse(trimmed.replace("data: ", ""));
              if (parsed.type === "complete" && parsed.data) {
                setBoardData(parsed.data);
                setTimeout(() => boardResultsRef.current?.scrollIntoView({ behavior: "smooth" }), 400);
              } else {
                setLogs((prev) => [
                  ...prev,
                  {
                    id: Math.random().toString(36).substring(2, 9),
                    stage: parsed.stage || "planning",
                    agent: parsed.agent || t("סוכן נתב״ג", "TLV Agent"),
                    message: parsed.message || "",
                    type: parsed.type || "thought",
                    timestamp: new Date().toLocaleTimeString("he-IL", { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
                  },
                ]);
              }
            } catch (jsonErr) {
              console.error("Error parsing SSE event:", jsonErr, trimmed);
            }
          }
        }
      }
    } catch (err: any) {
      console.error("Failed to stream TLV flight board:", err);
      setErrorMessage(err.message || t("אירעה שגיאה בבניית לוח ההמראות. נסה שנית.", "Error building flight board. Please retry."));
    } finally {
      setIsStreaming(false);
    }
  };

  const filteredFlights = (boardData?.board_flights || []).filter((flight) => {
    if (filterAirline === "all") return true;
    if (filterAirline === "elal") return flight.airline.includes("אל על") || flight.airline.toLowerCase().includes("el al");
    if (filterAirline === "israeli") {
      return flight.airline.includes("אל על") || flight.airline.includes("ישראייר") || flight.airline.includes("ארקיע") || /el al|israir|arkia/i.test(flight.airline);
    }
    if (filterAirline === "direct") return flight.stops === 0;
    if (filterAirline === "shabbat") return flight.shabbat_compliant;
    return true;
  });

  const holidayDisplayName = boardData ? (locale === "en" ? boardData.holiday.name_en : boardData.holiday.name_he) : "";

  return (
    <EditorialPageShell
      eyebrow={t("סוכן נתב״ג החכם • TLV Live Holiday Board", "Smart TLV Agent • Live Holiday Board")}
      title={t("לוח טיסות חגים מנתב״ג", "TLV Holiday Flight Board")}
      subtitle={t(
        "חישוב עלות אמת מדויק לחגים: השוואת אל על, ישראייר, ארקיע וחברות זרות, בדיקת מגבלות שבת וחג, נרמול דמי כבודה מלאים וקישורים חיים להזמנה.",
        "True all-in holiday flight pricing: compare El Al, Israir, Arkia, and foreign carriers with Shabbat/holiday checks, normalized baggage fees, and live booking links."
      )}
      maxWidthClass="max-w-7xl"
      backHref="/"
      backLabel={t("חזרה לדף הבית", "Back to Home")}
    >
      {/* Holiday Selection Tabs */}
      <section className="mb-6 sm:mb-8">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3 px-1">
          <span className="text-xs font-semibold text-ink-muted flex items-center gap-1.5">
            <Calendar className="w-3.5 h-3.5 text-brand" />
            <span>{t("בחר חופשה או חג ישראלי (2026):", "Select an Israeli holiday window (2026):")}</span>
          </span>
          <span className="text-xs font-medium text-brand">{t("תאריכים קנוניים רשמיים", "Official canonical windows")}</span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2.5">
          {HOLIDAY_PRESETS.map((h) => {
            const isSelected = selectedHolidayKey === h.key;
            return (
              <button
                key={h.key}
                type="button"
                onClick={() => handleHolidaySelect(h.key)}
                className={`min-h-[56px] flex flex-col items-center justify-center py-3 px-2 rounded-2xl transition-all border text-center cursor-pointer ${
                  isSelected ? "bg-brand-soft border-brand text-brand shadow-sm" : "bg-surface hover:bg-elevated border-hairline text-ink-muted hover:text-ink"
                }`}
              >
                <span className="text-xs font-bold block mb-0.5 text-ink">{t(h.he, h.en)}</span>
                <span dir="ltr" className="text-[11px] text-ink-subtle tabular-nums block">{h.dates}</span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Main Interactive Filter Card */}
      <section className="editorial-card p-5 sm:p-8 rounded-3xl mb-8 sm:mb-10">
        <form onSubmit={handleRunSearch} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5 sm:gap-6">
            {/* Destination Input */}
            <div className="md:col-span-1 space-y-2.5 text-start">
              <label className="text-xs font-semibold text-ink flex items-center gap-1.5">
                <Compass className="w-3.5 h-3.5 text-brand" />
                <span>{t("יעד מבוקש (עיר, קוד או Anywhere):", "Destination (city, IATA, or Anywhere):")}</span>
              </label>
              <input
                type="text"
                value={destination}
                onChange={(e) => setDestination(e.target.value)}
                placeholder={t("למשל: אתונה, לרנקה או anywhere", "e.g. Athens, Larnaca, or anywhere")}
                className="w-full min-h-[44px] bg-elevated border border-hairline rounded-xl px-4 py-2.5 text-sm text-ink placeholder:text-ink-subtle focus:outline-none focus:border-brand focus:bg-surface transition"
              />
              <div className="snap-strip no-scrollbar sm:flex sm:flex-wrap sm:overflow-visible gap-1.5 pt-1">
                {QUICK_DESTINATIONS.map((qd) => (
                  <button
                    key={qd.value}
                    type="button"
                    onClick={() => setDestination(qd.value)}
                    className={`shrink-0 whitespace-nowrap min-h-[36px] text-[11px] font-medium px-3 py-1.5 rounded-full border transition cursor-pointer ${
                      destination === qd.value
                        ? "bg-brand-soft border-brand/40 text-brand font-semibold"
                        : "bg-elevated hover:bg-surface border-hairline text-ink-muted hover:text-ink"
                    }`}
                  >
                    {t(qd.he, qd.en)}
                  </button>
                ))}
              </div>
            </div>

            {/* Departure & Return Dates */}
            <div className="space-y-2.5 text-start">
              <label className="text-xs font-semibold text-ink flex items-center gap-1.5">
                <Calendar className="w-3.5 h-3.5 text-brand" />
                <span>{t("תאריכי יציאה וחזרה מנתב״ג:", "Departure & return dates from TLV:")}</span>
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <span className="text-[11px] text-ink-subtle block mb-1">{t("המראה:", "Depart:")}</span>
                  <input
                    type="date"
                    dir="ltr"
                    value={departDate}
                    onChange={(e) => setDepartDate(e.target.value)}
                    className="w-full min-h-[44px] bg-elevated border border-hairline rounded-xl px-3 py-2 text-xs text-ink tabular-nums focus:outline-none focus:border-brand focus:bg-surface transition"
                  />
                </div>
                <div>
                  <span className="text-[11px] text-ink-subtle block mb-1">{t("חזרה:", "Return:")}</span>
                  <input
                    type="date"
                    dir="ltr"
                    value={returnDate}
                    onChange={(e) => setReturnDate(e.target.value)}
                    className="w-full min-h-[44px] bg-elevated border border-hairline rounded-xl px-3 py-2 text-xs text-ink tabular-nums focus:outline-none focus:border-brand focus:bg-surface transition"
                  />
                </div>
              </div>
            </div>

            {/* Passengers Count */}
            <div className="space-y-2.5 text-start">
              <label className="text-xs font-semibold text-ink flex items-center gap-1.5">
                <Users className="w-3.5 h-3.5 text-brand" />
                <span>{t("הרכב נוסעים:", "Passengers:")}</span>
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {[
                  { label: t("מבוגרים", "Adults"), value: adults, min: 1, max: 9, setter: setAdults },
                  { label: t("ילדים", "Children"), value: children, min: 0, max: 9, setter: setChildren },
                  { label: t("תינוקות", "Infants"), value: infants, min: 0, max: 4, setter: setInfants },
                ].map((group) => (
                  <div
                    key={group.label}
                    className="bg-elevated border border-hairline rounded-2xl px-3 py-2 sm:p-2 flex sm:flex-col items-center justify-between gap-2 text-center"
                  >
                    <span className="text-xs sm:text-[11px] font-medium text-ink-muted sm:text-ink-subtle sm:mb-1">{group.label}</span>
                    <div className="flex items-center justify-center gap-1.5 sm:gap-1">
                      <button
                        type="button"
                        aria-label={t(`הפחת ${group.label}`, `Decrease ${group.label}`)}
                        onClick={() => group.setter(Math.max(group.min, group.value - 1))}
                        className="min-w-[44px] min-h-[44px] sm:min-w-[32px] sm:min-h-[32px] rounded-xl bg-surface hover:bg-brand-soft border border-hairline text-ink text-sm sm:text-xs font-bold flex items-center justify-center transition cursor-pointer"
                      >
                        -
                      </button>
                      <span className="text-sm font-bold text-brand min-w-[20px] tabular-nums">{group.value}</span>
                      <button
                        type="button"
                        aria-label={t(`הוסף ${group.label}`, `Increase ${group.label}`)}
                        onClick={() => group.setter(Math.min(group.max, group.value + 1))}
                        className="min-w-[44px] min-h-[44px] sm:min-w-[32px] sm:min-h-[32px] rounded-xl bg-surface hover:bg-brand-soft border border-hairline text-ink text-sm sm:text-xs font-bold flex items-center justify-center transition cursor-pointer"
                      >
                        +
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Luggage, Direct Flight, and Budget Ceiling */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-5 border-t border-hairline">
            <button
              type="button"
              onClick={() => setCheckedBagNeeded(!checkedBagNeeded)}
              className={`min-h-[60px] p-3.5 rounded-2xl border transition flex items-center justify-between text-start cursor-pointer ${
                checkedBagNeeded ? "bg-brand-soft border-brand/40 text-ink" : "bg-elevated border-hairline text-ink-muted hover:text-ink"
              }`}
            >
              <div className="flex items-center gap-2.5">
                <Luggage className={`w-4 h-4 shrink-0 ${checkedBagNeeded ? "text-brand" : "text-ink-subtle"}`} />
                <div>
                  <span className="text-xs font-bold block text-ink">{t("דרושה מזוודה (20-23 ק״ג)", "Checked bag (20–23kg)")}</span>
                  <span className="text-[11px] text-ink-subtle block">{t("חישוב תוספת עלות מלאה לכל נוסע", "Includes full bag fee per passenger")}</span>
                </div>
              </div>
              <div className={`w-5 h-5 rounded-md flex items-center justify-center border shrink-0 transition ${checkedBagNeeded ? "bg-brand border-brand text-white dark:text-slate-950" : "border-hairline-strong bg-surface"}`}>
                {checkedBagNeeded && <Check className="w-3.5 h-3.5 stroke-[3]" />}
              </div>
            </button>

            <button
              type="button"
              onClick={() => setNonstopOnly(!nonstopOnly)}
              className={`min-h-[60px] p-3.5 rounded-2xl border transition flex items-center justify-between text-start cursor-pointer ${
                nonstopOnly ? "bg-brand-soft border-brand/40 text-ink" : "bg-elevated border-hairline text-ink-muted hover:text-ink"
              }`}
            >
              <div className="flex items-center gap-2.5">
                <Plane className={`w-4 h-4 shrink-0 ${nonstopOnly ? "text-brand" : "text-ink-subtle"}`} />
                <div>
                  <span className="text-xs font-bold block text-ink">{t("טיסות ישירות בלבד (Nonstop)", "Nonstop flights only")}</span>
                  <span className="text-[11px] text-ink-subtle block">{t("סינון טיסות ללא עצירת ביניים", "Exclude flights with layovers")}</span>
                </div>
              </div>
              <div className={`w-5 h-5 rounded-md flex items-center justify-center border shrink-0 transition ${nonstopOnly ? "bg-brand border-brand text-white dark:text-slate-950" : "border-hairline-strong bg-surface"}`}>
                {nonstopOnly && <Check className="w-3.5 h-3.5 stroke-[3]" />}
              </div>
            </button>

            <div className="space-y-1.5 text-start">
              <label className="text-[11px] font-semibold text-ink-muted flex items-center gap-1">
                <DollarSign className="w-3.5 h-3.5 text-brand" />
                <span>{t("תקרת תקציב בשקלים לאדם (אופציונלי):", "Max ILS per passenger (optional):")}</span>
              </label>
              <input
                type="number"
                dir="ltr"
                value={budgetCeilingNis}
                onChange={(e) => setBudgetCeilingNis(e.target.value)}
                placeholder={t("ללא הגבלה (₪)", "No limit (₪)")}
                className="w-full min-h-[44px] bg-elevated border border-hairline rounded-xl px-3.5 py-2.5 text-xs text-ink placeholder:text-ink-subtle tabular-nums focus:outline-none focus:border-brand focus:bg-surface transition"
              />
            </div>
          </div>

          <div className="pt-2 flex justify-center">
            <button
              type="submit"
              disabled={isStreaming}
              className="editorial-btn-primary w-full sm:w-auto min-h-[48px] px-8 py-3.5 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-sm tracking-wide shadow-md transition disabled:opacity-60 flex items-center justify-center gap-3 cursor-pointer"
            >
              {isStreaming ? (
                <>
                  <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                  <span>{t("סוכן נתב״ג מנתח טיסות, שבתות וכבודה...", "Analyzing flights, Shabbat windows & baggage...")}</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  <span>{t("הפעל סוכן נתב״ג ובנה לוח המראות חי", "Build Live TLV Flight Board")}</span>
                </>
              )}
            </button>
          </div>
        </form>
      </section>

      {/* Real-time Agent Thought Stream Console */}
      {(isStreaming || logs.length > 0) && (
        <section className="mb-8 sm:mb-10 p-4 sm:p-6 rounded-3xl bg-surface border border-hairline shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-hairline pb-3 mb-4">
            <div className="flex items-center gap-2">
              <Terminal className="w-4 h-4 text-brand shrink-0" />
              <span className="text-xs font-bold text-ink">{t("קונסולת הזרמת מחשבות סוכן (7-Step Thought Stream)", "Live Agent Thought Stream (7 Steps)")}</span>
            </div>
            <span className={`text-[11px] font-semibold px-2.5 py-1 rounded-full ${isStreaming ? "bg-brand-soft text-brand" : "bg-emerald-500/10 text-emerald-800 dark:text-emerald-300"}`}>
              {isStreaming ? t("חישוב רציף בזמן אמת...", "Streaming live...") : t("החישוב הושלם בהצלחה", "Completed")}
            </span>
          </div>

          <div className="max-h-60 overflow-y-auto space-y-2 text-xs font-mono bg-elevated p-3.5 rounded-2xl border border-hairline text-start">
            {logs.map((log) => (
              <div key={log.id} className="flex flex-wrap items-start gap-2 py-1 border-b border-hairline last:border-b-0 text-ink-muted">
                <span dir="ltr" className="text-ink-subtle text-[10px] shrink-0 tabular-nums">{log.timestamp}</span>
                <span className="px-1.5 py-0.5 rounded bg-brand-soft text-brand font-semibold shrink-0">[{log.agent}]</span>
                <span className="text-ink break-words font-sans">{log.message}</span>
              </div>
            ))}
            <div ref={consoleEndRef} />
          </div>
        </section>
      )}

      {errorMessage && (
        <div className="mb-8 p-4 rounded-2xl bg-rose-500/10 border border-rose-600/25 text-rose-800 dark:text-rose-200 text-sm flex items-center gap-3">
          <AlertTriangle className="w-5 h-5 text-rose-600 dark:text-rose-400 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {boardData && (
        <div ref={boardResultsRef} className="space-y-8 sm:space-y-10">
          <div className="editorial-card flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-5 sm:p-6 rounded-3xl border border-brand/25">
            <div className="text-start">
              <h2 className="font-serif text-lg font-bold text-ink">
                {t(
                  `לוח טיסות מנותח עבור חופשת ${holidayDisplayName} (${boardData.board_flights.length} טיסות)`,
                  `Analyzed flights for ${holidayDisplayName} (${boardData.board_flights.length} options)`
                )}
              </h2>
              <p className="text-xs text-ink-muted mt-1">{t("כולל בדיקת כבודה, שקלול המרת מט״ח ושמירת שבת", "Includes checked baggage math, FX conversion & Shabbat check")}</p>
            </div>
            <button
              type="button"
              onClick={() => { if (!emailInput && user?.email) setEmailInput(user.email); setIsEmailModalOpen(true); }}
              className="editorial-btn-primary w-full sm:w-auto min-h-[44px] px-5 py-2.5 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-xs flex items-center justify-center gap-2 transition whitespace-nowrap cursor-pointer"
            >
              <Mail className="w-4 h-4" />
              <span>{t("שלח לוח טיסות למייל שלי", "Email this flight board")}</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 sm:gap-5">
            {boardData.top_picks.best_value && (
              <div className="editorial-card p-5 sm:p-6 rounded-3xl border border-brand/30 relative overflow-hidden text-start flex flex-col">
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span className="text-xs font-bold text-brand">{t("הבחירה המשתלמת ביותר", "Best Overall Value")}</span>
                  <span dir="ltr" className="px-2.5 py-0.5 rounded-full bg-brand-soft text-brand text-[10px] font-bold uppercase tracking-wider">Best Value</span>
                </div>
                <h3 className="font-serif text-xl font-bold text-ink mb-1">{boardData.top_picks.best_value.airline}</h3>
                <p className="text-xs text-ink-muted mb-4">{boardData.top_picks.best_value.route} ({boardData.top_picks.best_value.duration})</p>
                <div className="flex items-baseline gap-2 mb-3">
                  <span dir="ltr" className="text-2xl font-bold text-brand tabular-nums">₪{boardData.top_picks.best_value.true_total_nis.toLocaleString()}</span>
                  <span className="text-xs text-ink-subtle">{t("לאדם (עלות סופית)", "per person (all-in)")}</span>
                </div>
                <p className="text-xs text-ink-muted leading-relaxed mb-4 flex-1">{boardData.top_picks.best_value.cost_math.bag_rule_note}</p>
                <a href={boardData.top_picks.best_value.booking_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 min-h-[40px] text-xs font-bold text-brand hover:text-brand-hover transition">
                  <span>{t("הזמן ב-Google Flights", "Book on Google Flights")}</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            )}

            {boardData.top_picks.best_for_families && (
              <div className="editorial-card p-5 sm:p-6 rounded-3xl border border-emerald-600/25 relative overflow-hidden text-start flex flex-col">
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span className="text-xs font-bold text-emerald-800 dark:text-emerald-300">{t("הכי מומלץ למשפחה עם כבודה", "Best for Families with Bags")}</span>
                  <span dir="ltr" className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 text-[10px] font-bold uppercase tracking-wider">Family Choice</span>
                </div>
                <h3 className="font-serif text-xl font-bold text-ink mb-1">{boardData.top_picks.best_for_families.airline}</h3>
                <p className="text-xs text-ink-muted mb-4">{boardData.top_picks.best_for_families.tier_name}</p>
                <div className="flex items-baseline gap-2 mb-3">
                  <span dir="ltr" className="text-2xl font-bold text-emerald-700 dark:text-emerald-300 tabular-nums">₪{boardData.top_picks.best_for_families.family_total_nis.toLocaleString()}</span>
                  <span className="text-xs text-ink-subtle">{t(`ל-${boardData.passengers.total_passengers} נפשות`, `for ${boardData.passengers.total_passengers} pax`)}</span>
                </div>
                <p className="text-xs text-ink-muted leading-relaxed mb-4 flex-1">
                  {boardData.top_picks.best_for_families.cost_math.bag_included
                    ? t("כבודה מלאה 23 ק״ג כלולה בכל כרטיס — מנצח את הלואו-קוסט לאחר הוספת מזוודות.", "Full 23kg baggage included on every ticket — beats low-cost after bag fees.")
                    : boardData.top_picks.best_for_families.cost_math.bag_rule_note}
                </p>
                <a href={boardData.top_picks.best_for_families.booking_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 min-h-[40px] text-xs font-bold text-emerald-700 dark:text-emerald-300 hover:underline transition">
                  <span>{t("השווה ב-Skyscanner", "Compare on Skyscanner")}</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            )}

            {boardData.top_picks.cheapest_nonstop && (
              <div className="editorial-card p-5 sm:p-6 rounded-3xl border border-amber-600/25 relative overflow-hidden text-start flex flex-col">
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span className="text-xs font-bold text-luxury">{t("הטיסה הישירה הזולה ביותר", "Cheapest Nonstop")}</span>
                  <span dir="ltr" className="px-2.5 py-0.5 rounded-full bg-amber-500/10 text-amber-800 dark:text-amber-300 text-[10px] font-bold uppercase tracking-wider">Nonstop</span>
                </div>
                <h3 className="font-serif text-xl font-bold text-ink mb-1">{boardData.top_picks.cheapest_nonstop.airline}</h3>
                <p className="text-xs text-ink-muted mb-4">{boardData.top_picks.cheapest_nonstop.route} ({t("ללא עצירות", "direct")})</p>
                <div className="flex items-baseline gap-2 mb-3">
                  <span dir="ltr" className="text-2xl font-bold text-luxury tabular-nums">₪{boardData.top_picks.cheapest_nonstop.true_total_nis.toLocaleString()}</span>
                  <span className="text-xs text-ink-subtle">{t("לאדם", "per person")}</span>
                </div>
                <p className="text-xs text-ink-muted leading-relaxed mb-4 flex-1">{t("זמן טיסה מינימלי ללא קונקשן — אידיאלי לנסיעות קצרות עם ילדים.", "Minimum flight time with no layover — ideal for family trips.")}</p>
                <a href={boardData.top_picks.cheapest_nonstop.booking_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 min-h-[40px] text-xs font-bold text-luxury hover:underline transition">
                  <span>{t("בדוק ב-KAYAK", "Check on KAYAK")}</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            )}
          </div>

          {boardData.shabbat_audit.has_shabbat_or_holiday_conflict && (
            <div className="p-5 sm:p-6 rounded-3xl bg-amber-500/10 border border-amber-600/30 text-ink text-start">
              <div className="flex items-center gap-2 mb-3 font-bold text-sm text-amber-900 dark:text-amber-300">
                <AlertTriangle className="w-5 h-5 text-amber-700 dark:text-amber-400 shrink-0" />
                <span>{t("אזהרת מגבלת שבת / חג (אי-טיסה של אל על וישראייר)", "Shabbat / Holiday Notice (El Al & Israir do not operate)")}</span>
              </div>
              <div className="space-y-3 text-xs leading-relaxed">
                {boardData.shabbat_audit.conflicts.map((c, idx) => (
                  <div key={idx} className="p-3.5 rounded-2xl bg-surface border border-amber-600/20 space-y-2">
                    <p className="font-bold text-amber-900 dark:text-amber-300">
                      {c.direction} {t("בתאריך", "on")} <span dir="ltr" className="tabular-nums">{formatDisplayDate(c.date)}</span> ({c.reason}):
                    </p>
                    <p className="text-ink-muted">{c.advisory}</p>
                    <div className="flex flex-wrap items-center gap-2 text-[11px] text-ink-muted">
                      <span>{t("תאריך חלופי מומלץ לאל על/ישראייר:", "Suggested alternative dates:")}</span>
                      <span dir="ltr" className="font-bold text-ink px-2.5 py-0.5 rounded-full bg-amber-500/15 tabular-nums">{formatDisplayDate(c.alternatives.earlier)}</span>
                      <span>{t("או", "or")}</span>
                      <span dir="ltr" className="font-bold text-ink px-2.5 py-0.5 rounded-full bg-amber-500/15 tabular-nums">{formatDisplayDate(c.alternatives.later)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Departure Board Ranked List */}
          <section className="editorial-card rounded-3xl overflow-hidden">
            <div className="p-4 sm:p-6 border-b border-hairline flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div className="text-start">
                <h2 className="font-serif text-lg sm:text-xl font-bold text-ink flex items-center gap-2">
                  <Plane className="w-5 h-5 text-brand shrink-0" />
                  <span>{t(`לוח המראות מדורג לחג: ${holidayDisplayName}`, `Ranked Holiday Departures: ${holidayDisplayName}`)}</span>
                </h2>
                <p className="text-xs text-ink-muted mt-1">{t("ממוין לפי העלות האמיתית הכוללת לאדם (כולל כבודה והמרת מט״ח)", "Sorted by true all-in price per person (incl. baggage & FX)")}</p>
              </div>

              <div className="snap-strip no-scrollbar sm:flex sm:flex-wrap sm:overflow-visible gap-1.5">
                {[
                  { key: "all", label: t("כל הטיסות", "All") },
                  { key: "israeli", label: t("חברות ישראליות", "Israeli") },
                  { key: "elal", label: t("אל על בלבד", "El Al") },
                  { key: "direct", label: t("ישיר בלבד", "Nonstop") },
                  { key: "shabbat", label: t("טסות בשבת", "Shabbat OK") },
                ].map((tab) => (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setFilterAirline(tab.key)}
                    className={`shrink-0 whitespace-nowrap min-h-[40px] text-xs px-3.5 py-2 rounded-full border transition cursor-pointer ${
                      filterAirline === tab.key ? "bg-brand-soft border-brand/40 text-brand font-bold" : "bg-elevated hover:bg-surface border-hairline text-ink-muted hover:text-ink"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="divide-y divide-hairline">
              {filteredFlights.length === 0 ? (
                <div className="p-8 text-center text-sm text-ink-muted">{t("לא נמצאו טיסות התואמות לסינון הנוכחי. נסו לבחור כרטיסייה אחרת.", "No flights match this filter. Try another tab.")}</div>
              ) : (
                filteredFlights.map((flight) => {
                  const rowId = `${flight.flight_number}_${flight.rank}`;
                  const isExpanded = expandedDetailsId === rowId;
                  return (
                    <div key={rowId} className="p-4 sm:p-6 hover:bg-elevated/50 transition text-start">
                      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                        <div className="flex items-start gap-3 sm:gap-4 min-w-0">
                          <div className="w-9 h-9 rounded-2xl bg-brand-soft border border-brand/20 text-brand font-bold text-sm flex items-center justify-center shrink-0 tabular-nums">#{flight.rank}</div>
                          <div className="min-w-0">
                            <div className="flex items-center gap-2 flex-wrap">
                              <span className="font-bold text-ink text-base">{flight.airline}</span>
                              <span dir="ltr" className="text-xs px-2 py-0.5 rounded-lg bg-elevated border border-hairline text-ink-muted font-mono tabular-nums">{flight.flight_number}</span>
                              <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-brand-soft text-brand font-medium">{flight.stops_text}</span>
                              {flight.bag_included && (
                                <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 font-medium">{t("מזוודה כלולה", "Bag included")}</span>
                              )}
                            </div>
                            <p className="text-xs text-ink-muted mt-1">{flight.route} • {flight.tier_name} • {t("משך טיסה:", "Duration:")} {flight.duration}</p>
                            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-subtle mt-2">
                              <span>{t("המראה:", "Depart:")} <span dir="ltr" className="tabular-nums text-ink-muted font-medium">{formatDisplayDate(flight.depart_date)} {flight.depart_time}</span></span>
                              <span>{t("חזרה:", "Return:")} <span dir="ltr" className="tabular-nums text-ink-muted font-medium">{formatDisplayDate(flight.return_date)} {flight.return_time}</span></span>
                            </div>
                          </div>
                        </div>

                        <div className="flex flex-col sm:flex-row sm:items-center justify-between sm:justify-end gap-3 lg:gap-6 pt-3 lg:pt-0 border-t lg:border-t-0 border-hairline">
                          <div className="text-start sm:text-end">
                            <div className="text-[11px] text-ink-subtle">{t("עלות אמיתית לאדם:", "All-in per person:")}</div>
                            <div dir="ltr" className="text-xl font-bold text-brand tabular-nums">₪{flight.true_total_nis.toLocaleString()}</div>
                            <div className="text-[11px] text-ink-muted">
                              {t("סה״כ למשפחה:", "Family total:")}{" "}
                              <span dir="ltr" className="text-ink font-bold tabular-nums">₪{flight.family_total_nis.toLocaleString()}</span>
                            </div>
                          </div>

                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              onClick={() => setExpandedDetailsId(isExpanded ? null : rowId)}
                              className="flex-1 sm:flex-initial min-h-[44px] px-3.5 rounded-xl bg-elevated hover:bg-surface text-ink text-xs font-semibold border border-hairline transition flex items-center justify-center gap-1 cursor-pointer"
                            >
                              <span>{t("פירוט כבודה", "Bag breakdown")}</span>
                              {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                            </button>

                            <a
                              href={flight.booking_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="flex-1 sm:flex-initial min-h-[44px] px-4 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-xs tracking-wide transition flex items-center justify-center gap-1.5 shadow-sm cursor-pointer"
                            >
                              <span>{t("הזמן עכשיו", "Book now")}</span>
                              <ExternalLink className="w-3.5 h-3.5" />
                            </a>
                          </div>
                        </div>
                      </div>

                      {isExpanded && (
                        <div className="mt-4 p-4 rounded-2xl bg-elevated border border-hairline text-xs text-ink-muted space-y-2">
                          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                            <div>
                              <span className="text-ink-subtle block mb-0.5">{t("מחיר בסיס:", "Base fare:")}</span>
                              <span dir="ltr" className="font-bold text-ink tabular-nums inline-block">₪{flight.base_fare_nis.toLocaleString()} (${flight.base_fare_usd})</span>
                            </div>
                            <div>
                              <span className="text-ink-subtle block mb-0.5">{t("תוספת כבודה (20-23 ק״ג):", "Checked bag fee:")}</span>
                              <span className="font-bold text-ink">
                                {flight.bag_included ? t("0 ₪ (כלול בכרטיס)", "₪0 (included)") : <span dir="ltr" className="tabular-nums inline-block">₪{flight.bag_fee_nis.toLocaleString()} (${flight.cost_math.bag_fee_roundtrip_usd})</span>}
                              </span>
                            </div>
                            <div>
                              <span className="text-ink-subtle block mb-0.5">{t("עמלת המרת מט״ח (~3%):", "FX fee (~3%):")}</span>
                              <span dir="ltr" className="font-bold text-ink tabular-nums inline-block">₪{flight.cost_math.fx_fee_nis} (${flight.cost_math.fx_fee_usd})</span>
                            </div>
                          </div>
                          <p className="text-brand text-[11px] font-medium pt-1">{flight.cost_math.bag_rule_note}</p>
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </section>

          <section className="editorial-card p-5 sm:p-6 rounded-3xl text-start">
            <h3 className="text-sm font-bold text-ink mb-2 flex items-center gap-2">
              <ExternalLink className="w-4 h-4 text-brand" />
              <span>{t("קישורי חיפוש ישירים להשוואת מחירים:", "Direct price comparison links:")}</span>
            </h3>
            <p className="text-xs text-ink-muted mb-4">{t("כל הקישורים מוגדרים מראש בשקלים (curr=ILS) ומובילים להשוואת תעריפים חיים באתרי ההזמנות הגלובליים:", "All links default to ILS and open live fares on global booking engines:")}</p>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {[
                { label: t("Google Flights (ישיר)", "Google Flights (Direct)"), url: boardData.search_links.google_flights },
                { label: t("Skyscanner ישראל", "Skyscanner Israel"), url: boardData.search_links.skyscanner },
                { label: t("KAYAK ישראל (il.kayak.com)", "KAYAK Israel"), url: boardData.search_links.kayak },
              ].map((link) => (
                <a
                  key={link.label}
                  href={link.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="min-h-[48px] p-3.5 rounded-2xl bg-elevated hover:bg-brand-soft border border-hairline hover:border-brand/30 text-ink text-xs font-bold flex items-center justify-between transition group"
                >
                  <span>{link.label}</span>
                  <DirArrow className={`w-4 h-4 text-brand transition-transform ${locale === "en" ? "group-hover:translate-x-1" : "group-hover:-translate-x-1"}`} />
                </a>
              ))}
            </div>
          </section>

          <section className="editorial-card p-5 sm:p-6 rounded-3xl text-xs space-y-3 text-start">
            <h3 className="font-bold text-ink text-sm flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-brand" />
              <span>{t("הנחיות התייצבות בנתב״ג והתראות חגים רשמיות:", "Official TLV arrival guidance & holiday alerts:")}</span>
            </h3>
            <ul className="space-y-2 text-ink-muted">
              {boardData.holiday_warnings.map((w, idx) => (
                <li key={idx} className="flex items-start gap-2 leading-relaxed">
                  <span className="text-brand font-bold shrink-0">•</span>
                  <span>{w}</span>
                </li>
              ))}
            </ul>
            <div className="pt-3 text-[11px] text-ink-subtle border-t border-hairline flex flex-wrap items-center justify-between gap-2">
              <span>{t("שער חליפין בסיסי:", "Reference FX rate:")} <span dir="ltr" className="tabular-nums font-semibold">₪3.70 / USD</span> ({t("בנק ישראל", "BOI")})</span>
              <span>{t("כולל ~3% עמלת המרת מט״ח בכרטיסי אשראי ישראליים", "Includes ~3% foreign card conversion fee")}</span>
            </div>
          </section>
        </div>
      )}

      <MobileBottomSheet
        open={isEmailModalOpen}
        onClose={() => setIsEmailModalOpen(false)}
        title={t("שליחת לוח הטיסות למייל", "Email Flight Board")}
        subtitle={t("מופעל באמצעות Resend Delivery", "Powered by Resend Delivery")}
        maxWidthClass="max-w-md"
      >
        {emailStatus === "sent" ? (
          <div className="py-6 text-center space-y-2">
            <CheckCircle2 className="w-10 h-10 text-emerald-600 dark:text-emerald-400 mx-auto" />
            <div className="font-bold text-ink text-sm">{t("לוח הטיסות נשלח בהצלחה!", "Flight board sent!")}</div>
            <p className="text-xs text-ink-muted">
              {t("בדוק את תיבת הדואר הנכנס שלך ב-", "Check your inbox at ")}
              <span dir="ltr" className="font-mono">{emailInput}</span>.
            </p>
          </div>
        ) : (
          <form onSubmit={handleSendFlightBoardEmail} className="space-y-4 text-start">
            {emailStatus === "error" && emailFeedback && (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-600/25 text-rose-800 dark:text-rose-200 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{emailFeedback}</span>
              </div>
            )}
            <div>
              <label className="text-xs text-ink-muted block mb-1.5 font-semibold">{t("כתובת מייל לקבלת הלוח המלא:", "Recipient email address:")}</label>
              <input
                type="email"
                required
                dir="ltr"
                value={emailInput}
                onChange={(e) => setEmailInput(e.target.value)}
                placeholder="traveler@example.com"
                className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm focus:outline-none focus:border-brand focus:bg-surface transition"
              />
            </div>
            <div className="flex items-center gap-2.5 pt-1">
              <button
                type="submit"
                disabled={emailStatus === "loading"}
                className="flex-1 min-h-[44px] py-2.5 px-4 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-xs transition disabled:opacity-50 cursor-pointer"
              >
                {emailStatus === "loading" ? t("שולח למייל...", "Sending...") : t("שלח כעת", "Send now")}
              </button>
              <button
                type="button"
                onClick={() => setIsEmailModalOpen(false)}
                className="min-h-[44px] py-2.5 px-4 rounded-xl bg-elevated hover:bg-surface border border-hairline text-ink font-semibold text-xs transition cursor-pointer"
              >
                {t("ביטול", "Cancel")}
              </button>
            </div>
          </form>
        )}
      </MobileBottomSheet>
    </EditorialPageShell>
  );
}
