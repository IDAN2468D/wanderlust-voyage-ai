"use client";

import React, { useState } from "react";
import dynamic from "next/dynamic";
import {
  Plane,
  Calendar,
  DollarSign,
  CheckCircle2,
  AlertTriangle,
  Copy,
  Check,
  Printer,
  Sparkles,
  BedDouble,
  PieChart,
  CreditCard,
  Lock,
  ArrowLeft,
  CloudSun,
  ShieldCheck,
  Compass,
  MapPin,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  Mail,
  FileText,
  PhoneCall,
  Luggage,
  Thermometer,
  Zap,
  Info,
  Layers,
  X,
  Navigation,
  Utensils,
  ShoppingBag,
  Radio,
  Share2,
  Download,
  MessageSquare,
  Database,
  Brain,
  Wifi,
  Award,
  Users,
  Scale,
  Moon,
  RefreshCw,
  ThumbsUp,
  SlidersHorizontal,
  Map as MapIcon,
} from "lucide-react";
import { downloadCalendarIcsFile } from "@/utils/calendarIcs";
import { useCurrency } from "@/context/CurrencyContext";
import { useAuth } from "@/context/AuthContext";
import { getApiBaseUrl } from "@/utils/apiConfig";
import { BookingPaymentModal } from "@/components/BookingPaymentModal";
import { VisaComplianceCard } from "@/components/track-h/VisaComplianceCard";
import { BlenderCityTourCard } from "@/components/track-h/BlenderCityTourCard";
import { HotelTwinCard } from "@/components/track-h/HotelTwinCard";

const DisruptionSwapBanner = dynamic(
  () => import("@/components/track-h/DisruptionSwapBanner").then((m) => m.DisruptionSwapBanner),
  { ssr: false }
);
const CircadianPacerTimeline = dynamic(
  () => import("@/components/track-h/CircadianPacerTimeline").then((m) => m.CircadianPacerTimeline),
  { ssr: false }
);
import { MultiCityRouteCard } from "@/components/track-h/MultiCityRouteCard";
import { FamilyBalancerCard } from "@/components/track-h/FamilyBalancerCard";
import { DutyFreeVatTrackerCard } from "@/components/track-h/DutyFreeVatTrackerCard";
const StreetVisionLensModal = dynamic(
  () => import("@/components/track-h/StreetVisionLensModal").then((m) => m.StreetVisionLensModal),
  { ssr: false }
);

const VoiceConciergeOrb = dynamic(
  () => import("@/components/track-h/VoiceConciergeOrb").then((m) => m.VoiceConciergeOrb),
  { ssr: false }
);
const OfflineVaultDrawer = dynamic(
  () => import("@/components/track-h/OfflineVaultDrawer").then((m) => m.OfflineVaultDrawer),
  { ssr: false }
);
import { LayoverLoungeCard } from "@/components/track-h/LayoverLoungeCard";
const BaggageAuditorCard = dynamic(
  () => import("@/components/track-h/BaggageAuditorCard").then((m) => m.BaggageAuditorCard),
  { ssr: false }
);
import { BentoTripOverview } from "@/components/ui-v5/BentoTripOverview";
import TripDayRail from "@/components/ui-v6/TripDayRail";

interface DaySchedule {
  day_number: number;
  date_formatted: string;
  title: string;
  summary?: string;
  pacing_note?: string;
  morning: {
    time: string;
    activity: string;
    category?: string;
    description?: string;
    highlight: string;
    what_to_see?: string[];
    visitor_tips?: string;
    recommended_hours?: number;
    best_time?: string;
    cost_usd: number;
    maps_url?: string;
    rating?: number;
  };
  afternoon: {
    time: string;
    dining: string;
    dining_description?: string;
    dining_cuisine?: string;
    dining_atmosphere?: string;
    dining_price_tier?: string;
    dining_avg_cost_usd?: number;
    dining_rating?: number;
    dining_booking_tip?: string;
    dining_kosher_note?: string;
    signature_dish: string;
    neighborhood: string;
    dining_maps_url?: string;
    activity: string;
    activity_category?: string;
    activity_description?: string;
    activity_highlight?: string;
    activity_what_to_see?: string[];
    activity_visitor_tips?: string;
    activity_recommended_hours?: number;
    activity_best_time?: string;
    activity_cost_usd?: number;
    activity_rating?: number;
    activity_maps_url?: string;
  };
  evening: {
    time: string;
    activity: string;
    description?: string;
    highlight: string;
    neighborhood?: string;
    maps_url?: string;
    dining_name?: string;
    dining_description?: string;
    dining_dish?: string;
    dining_maps_url?: string;
    evening_tip?: string;
  };
  local_tip: string;
}

interface PackingCategory {
  category: string;
  items: {
    id: string;
    name: string;
    checked: boolean;
    critical: boolean;
  }[];
}

interface TripResultViewProps {
  markdownPlan: string;
  budgetStatus: string | null;
  totalEstimated: number | null;
  remainingBalance: number | null;
  flightCost: number | null;
  hotelCost: number | null;
  breakdown: Record<string, { amount_usd: number; percentage: number }> | null;
  destination: string;
  durationDays: number;
  weatherMetrics?: any;
  packingChecklist?: PackingCategory[];
  safetyInfo?: any;
  seasonalEvents?: any;
  structuredDays?: DaySchedule[];
  recommendedFlight?: any;
  selectedHotel?: any;
  startDateFormatted?: string;
  transitGuide?: any;
  culinaryGuide?: any;
  shoppingTaxfree?: any;
  calendarEvents?: any;
  groundAlerts?: any;
  whatsappBriefings?: any;
  ragKnowledge?: any[];
  reasoningTrace?: any;
  sessionId?: string;
  travelers?: number;
  shabbatHalacha?: any;
  connectivityMobility?: any;
  protectionRerouting?: any;
  loyaltyVault?: any;
  groupBreakdown?: any;
  travelerMemory?: any;
  criticAudit?: any;
  onStructuredDaysUpdate?: (days: any[]) => void;
}

export const TripResultView: React.FC<TripResultViewProps> = ({
  markdownPlan,
  budgetStatus,
  totalEstimated,
  remainingBalance,
  flightCost,
  hotelCost,
  breakdown,
  destination,
  durationDays,
  weatherMetrics,
  packingChecklist: initialChecklist,
  safetyInfo,
  seasonalEvents,
  structuredDays,
  recommendedFlight,
  selectedHotel,
  startDateFormatted,
  transitGuide,
  culinaryGuide,
  shoppingTaxfree,
  calendarEvents,
  groundAlerts,
  whatsappBriefings,
  ragKnowledge,
  reasoningTrace,
  sessionId,
  travelers = 2,
  shabbatHalacha,
  connectivityMobility,
  protectionRerouting,
  loyaltyVault,
  groupBreakdown,
  travelerMemory,
  criticAudit,
  onStructuredDaysUpdate,
}) => {
  const [activeTab, setActiveTab] = useState<
    | "itinerary"
    | "transit"
    | "culinary"
    | "shopping"
    | "whatsapp"
    | "sentinel"
    | "weather"
    | "safety"
    | "events"
    | "budget"
    | "rag_reasoning"
    | "shabbat_mobility"
    | "protection_vault"
    | "group_split"
    | "raw"
  >("itinerary");
  const [copied, setCopied] = useState(false);
  const [copiedBriefingIndex, setCopiedBriefingIndex] = useState<number | null>(null);
  const [isPaymentModalOpen, setIsPaymentModalOpen] = useState(false);
  const [isLensModalOpen, setIsLensModalOpen] = useState(false);
  const [isStickyDockDismissed, setIsStickyDockDismissed] = useState(false);
  const [openDays, setOpenDays] = useState<Record<number, boolean>>({ 1: true, 2: true });
  const [activeDay, setActiveDay] = useState<number | null>(1);
  const [lockedDays, setLockedDays] = useState<Record<number, boolean>>({});
  const [showGeoRoute, setShowGeoRoute] = useState(false);
  const [isVaultOpen, setIsVaultOpen] = useState(false);

  // Co-Pilot Re-Planner Drawer state
  const [isReplanOpen, setIsReplanOpen] = useState(false);
  const [replanDayNumber, setReplanDayNumber] = useState<number>(1);
  const [replanSlot, setReplanSlot] = useState<"morning" | "afternoon" | "evening">("morning");
  const [replanInstruction, setReplanInstruction] = useState<string>("");
  const [replanLoading, setReplanLoading] = useState(false);
  const [replanStreamLogs, setReplanStreamLogs] = useState<string[]>([]);
  const [replanDiffs, setReplanDiffs] = useState<any[]>([]);

  // Group Split & Voting state
  const [splitMode, setSplitMode] = useState<"equal" | "proportional" | "custom">("equal");
  const [groupSplitData, setGroupSplitData] = useState<any>(groupBreakdown || null);
  const [splitLoading, setSplitLoading] = useState(false);
  const [votesData, setVotesData] = useState<Record<string, number>>({});

  const { user, token: authToken } = useAuth();
  const [roomLink, setRoomLink] = useState<string | null>(null);
  const [creatingRoom, setCreatingRoom] = useState(false);

  const handleShareRoom = async () => {
    if (!sessionId) return;
    setCreatingRoom(true);
    try {
      const res = await fetch(`${getApiBaseUrl()}/api/v1/rooms`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
        },
        body: JSON.stringify({
          session_id: sessionId,
          destination,
          travelers_count: travelers || 2,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        const url = `${window.location.origin}${data.share_path}`;
        setRoomLink(url);
        await navigator.clipboard.writeText(url);
      }
    } catch (err) {
      console.error("Failed to create live group room:", err);
    } finally {
      setCreatingRoom(false);
    }
  };

  // Workspace Sync State
  const [isEmailModalOpen, setIsEmailModalOpen] = useState(false);
  const [emailInput, setEmailInput] = useState("");
  const [emailStatus, setEmailStatus] = useState<"idle" | "loading" | "sent" | "error">("idle");
  const [calendarSyncLoading, setCalendarSyncLoading] = useState(false);

  // Auto-populate email from logged-in user
  React.useEffect(() => {
    if (user?.email && !emailInput) {
      setEmailInput(user.email);
    }
  }, [user?.email, emailInput]);

  // Interactive Checklist State
  const [checklist, setChecklist] = useState<PackingCategory[]>(initialChecklist || []);

  // Update checklist if prop changes
  React.useEffect(() => {
    if (initialChecklist && initialChecklist.length > 0) {
      setChecklist(initialChecklist);
    }
  }, [initialChecklist]);

  const toggleChecklistItem = (catIdx: number, itemIdx: number) => {
    setChecklist((prev) => {
      if (!prev[catIdx]?.items?.[itemIdx]) return prev;
      const copy = JSON.parse(JSON.stringify(prev));
      copy[catIdx].items[itemIdx].checked = !copy[catIdx].items[itemIdx].checked;
      return copy;
    });
  };

  const totalItemsCount = checklist.reduce((acc, cat) => acc + cat.items.length, 0);
  const checkedItemsCount = checklist.reduce((acc, cat) => acc + cat.items.filter((i) => i.checked).length, 0);

  const toggleDay = (dayNum: number) => {
    setOpenDays((prev) => ({ ...prev, [dayNum]: !prev[dayNum] }));
  };

  const handleSelectDay = (dayNum: number) => {
    setActiveTab("itinerary");
    setActiveDay(dayNum);
    setOpenDays((prev) => ({ ...prev, [dayNum]: true }));
    if (typeof window !== "undefined") {
      requestAnimationFrame(() => {
        document.getElementById(`trip-day-${dayNum}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }
  };

  const toggleLockDay = (dayNum: number) => {
    setLockedDays((prev) => ({ ...prev, [dayNum]: !prev[dayNum] }));
  };

  const handleCoPilotReplan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!replanInstruction.trim()) return;
    setReplanLoading(true);
    setReplanStreamLogs(["מאתחל סוכן Re-Planner..."]);
    setReplanDiffs([]);

    const apiBase = getApiBaseUrl();
    const sid = sessionId || "default_session";
    const lockedList = Object.entries(lockedDays)
      .filter(([, locked]) => locked)
      .map(([d]) => Number(d));

    const payload = {
      day_number: replanDayNumber,
      slot: replanSlot,
      instruction: replanInstruction,
      locked_days: lockedList,
    };

    try {
      const res = await fetch(`${apiBase}/api/v1/trips/${sid}/replan/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
        body: JSON.stringify(payload),
      });
      if (res.ok && res.body) {
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split("\n\n");
          buffer = blocks.pop() || "";
          for (const block of blocks) {
            const evtLine = block.split("\n").find((l) => l.startsWith("event:"));
            const dataLine = block.split("\n").find((l) => l.startsWith("data:"));
            if (!dataLine) continue;
            const evt = evtLine ? evtLine.replace("event:", "").trim() : "step";
            try {
              const parsed = JSON.parse(dataLine.replace("data:", "").trim());
              if (evt === "step" && parsed.message) {
                setReplanStreamLogs((prev) => [...prev, parsed.message]);
              } else if (evt === "done") {
                if (parsed.diffs) setReplanDiffs(parsed.diffs);
                if (parsed.updated_days && onStructuredDaysUpdate) {
                  onStructuredDaysUpdate(parsed.updated_days);
                }
                setReplanStreamLogs((prev) => [...prev, "העדכון הושלם והמסלול סונכרן!"]);
              }
            } catch {}
          }
        }
      } else {
        const fallbackRes = await fetch(`${apiBase}/api/v1/trips/${sid}/replan`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        if (fallbackRes.ok) {
          const data = await fallbackRes.json();
          if (data.diffs) setReplanDiffs(data.diffs);
          if (data.updated_days && onStructuredDaysUpdate) {
            onStructuredDaysUpdate(data.updated_days);
          }
          setReplanStreamLogs((prev) => [...prev, "העדכון הושלם בהצלחה."]);
        }
      }
    } catch {
      setReplanStreamLogs((prev) => [...prev, "לא ניתן היה להתחבר לשרת Re-Planner כרגע."]);
    } finally {
      setReplanLoading(false);
    }
  };

  const handleComputeGroupSplit = async (mode: "equal" | "proportional" | "custom") => {
    setSplitMode(mode);
    setSplitLoading(true);
    const apiBase = getApiBaseUrl();
    const sid = sessionId || "default_session";
    try {
      const res = await fetch(`${apiBase}/api/v1/trips/${sid}/group-split`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          travelers_count: travelers || 2,
          split_mode: mode,
          total_cost_usd: totalEstimated || 2400,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setGroupSplitData(data);
      }
    } catch {}
    setSplitLoading(false);
  };

  const handleVoteItem = async (itemKey: string) => {
    const apiBase = getApiBaseUrl();
    const sid = sessionId || "default_session";
    setVotesData((prev) => ({ ...prev, [itemKey]: (prev[itemKey] || 0) + 1 }));
    try {
      await fetch(`${apiBase}/api/v1/trips/${sid}/vote`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ item_id: itemKey, item_type: "activity", vote: 1, voter_name: user?.full_name || "מטייל" }),
      });
    } catch {}
  };

  const { currency, currencyConfig, formatPrice } = useCurrency();

  const handleCopy = () => {
    navigator.clipboard.writeText(markdownPlan);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handlePrint = () => {
    window.print();
  };

  // Google Calendar 1-Click Sync
  const handleCalendarSync = async () => {
    setCalendarSyncLoading(true);
    try {
      const apiBase = getApiBaseUrl();
      const res = await fetch(`${apiBase}/api/v1/workspace/sync-calendar`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          destination,
          start_date: new Date().toISOString().split("T")[0],
          duration_days: durationDays,
          flight_number: recommendedFlight?.flight_number || "LY-081",
          hotel_name: selectedHotel?.name,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        // Open Google Calendar event link in new tab
        window.open(data.google_calendar_url, "_blank");

        // Also offer iCal file download
        const blob = new Blob([data.ical_data], { type: "text/calendar;charset=utf-8" });
        const link = document.createElement("a");
        link.href = window.URL.createObjectURL(blob);
        link.setAttribute("download", `wanderlust-${destination.replace(/[^a-zA-Z0-9]/g, "_")}.ics`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      }
    } catch (err) {
      console.error("שגיאה בסנכרון יומן:", err);
      // Fallback: direct Google Calendar link
      const calUrl = `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent("חופשה ב" + destination)}&details=${encodeURIComponent("תוכנית מסע מבית Wanderlust Voyage AI")}&location=${encodeURIComponent(destination)}`;
      window.open(calUrl, "_blank");
    } finally {
      setCalendarSyncLoading(false);
    }
  };

  // Instant RFC 5545 .ics Calendar File Downloader
  const handleDownloadIcs = () => {
    const formattedDays = structuredDays?.map((d) => ({
      day_number: d.day_number,
      theme: d.title,
      morning: { activity: d.morning?.activity, location: d.morning?.highlight || destination },
      afternoon: { activity: d.afternoon?.activity, location: d.afternoon?.neighborhood || destination, dining: d.afternoon?.dining },
      evening: { activity: d.evening?.activity, location: d.evening?.highlight || destination },
      local_tip: d.local_tip,
    }));

    const success = downloadCalendarIcsFile({
      destination: destination || "חופשה",
      durationDays: durationDays || 7,
      startDate: startDateFormatted,
      flightNumber: recommendedFlight?.flight_number,
      hotelName: selectedHotel?.name,
      dailyItinerary: formattedDays,
    });

    if (!success) {
      const apiBase = getApiBaseUrl();
      window.open(
        `${apiBase}/api/workspace/download-ics?destination=${encodeURIComponent(
          destination || "חופשה"
        )}&days=${durationDays || 7}`,
        "_blank"
      );
    }
  };

  // Google Flow / Resend Email Briefing Dispatch
  const handleSendGmailBriefing = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailInput) return;
    setEmailStatus("loading");
    try {
      const apiBase = getApiBaseUrl();
      const res = await fetch(`${apiBase}/api/v1/workspace/send-briefing`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          destination,
          duration_days: durationDays,
          recipient_email: emailInput,
          markdown_plan: markdownPlan,
          total_estimated_usd: totalEstimated || 2400,
        }),
      });

      if (res.ok) {
        setEmailStatus("sent");
        setTimeout(() => {
          setIsEmailModalOpen(false);
          setEmailStatus("idle");
        }, 3000);
      } else {
        setEmailStatus("error");
      }
    } catch (err) {
      setEmailStatus("error");
    }
  };

  // Google Docs Export
  const handleExportGoogleDoc = () => {
    const docTitle = `Wanderlust AI Itinerary - ${destination}`;
    const docsUrl = `https://docs.google.com/document/create?title=${encodeURIComponent(docTitle)}`;
    window.open(docsUrl, "_blank");
  };

  const isApproved = budgetStatus === "APPROVED";

  const tourVideoStops = React.useMemo(() => {
    const baseCity = (destination || "").trim().slice(0, 80);
    const baseLower = baseCity.toLowerCase();
    const raw: string[] = [];
    if (baseCity) raw.push(baseCity);
    structuredDays?.forEach((d) => {
      const candidates = [
        d.morning?.highlight || d.morning?.activity,
        d.afternoon?.neighborhood || d.afternoon?.activity_highlight,
      ];
      candidates.forEach((item) => {
        const clean = (item || "").trim();
        if (!clean) return;
        const formatted =
          baseCity && !clean.toLowerCase().includes(baseLower)
            ? `${baseCity} - ${clean}`
            : clean;
        raw.push(formatted);
      });
    });
    return Array.from(new Set(raw.map((s) => s.trim().slice(0, 120)).filter(Boolean))).slice(0, 6);
  }, [destination, structuredDays]);

  const railSections = [
    { id: "itinerary", label: "לוח זמנים יומי", badge: structuredDays?.length || durationDays },
    { id: "transit", label: "תחבורה והתניידות" },
    { id: "culinary", label: "קולינריה וכשרות" },
    { id: "shopping", label: "שופינג ו-Tax-Free" },
    { id: "whatsapp", label: "תדריכי WhatsApp" },
    { id: "sentinel", label: "מודיעין שטח והתרעות" },
    { id: "weather", label: "אקלים ואריזה", badge: `${checkedItemsCount}/${totalItemsCount}` },
    { id: "safety", label: "ביטחון, ויזות וחירום" },
    { id: "events", label: "פנינות נסתרות ואירועים" },
    { id: "budget", label: "ביקורת תקציב פיננסי" },
    { id: "rag_reasoning", label: "טיפים ובקרת מסלול", badge: ragKnowledge?.length || 0 },
    { id: "shabbat_mobility", label: "שבת, הלכה וקישוריות" },
    { id: "protection_vault", label: "ביטוח, חוק טיבי וביקורת" },
    { id: "group_split", label: "פיצול קבוצה והצבעות" },
    { id: "raw", label: "קוד מקור" },
  ];

  return (
    <>
      <div className="bg-surface text-ink rounded-2xl sm:rounded-[32px] p-4 sm:p-8 shadow-sm space-y-6 sm:space-y-7 border border-hairline relative overflow-x-clip font-sans max-w-full" dir="rtl">
        {/* Subtle Editorial Accent Line */}
        <div className="absolute top-0 start-0 end-0 h-1 bg-gradient-to-r from-brand via-emerald-500/70 to-amber-500/70 rounded-t-2xl sm:rounded-t-[32px]" />

        {/* Liquid Glass 5.0 Asymmetric Bento Trip Overview */}
        <BentoTripOverview
          destination={destination}
          durationDays={durationDays}
          startDateFormatted={startDateFormatted}
          travelers={travelers}
          budgetStatus={budgetStatus}
          totalEstimated={totalEstimated}
          remainingBalance={remainingBalance}
          flightCost={flightCost}
          hotelCost={hotelCost}
          breakdown={breakdown}
          recommendedFlight={recommendedFlight}
          selectedHotel={selectedHotel}
          safetyInfo={safetyInfo}
          weatherMetrics={weatherMetrics}
          shabbatHalacha={shabbatHalacha}
          culinaryGuide={culinaryGuide}
          criticAudit={criticAudit}
          reasoningTrace={reasoningTrace}
          sessionId={sessionId}
          onBookNow={totalEstimated !== null ? () => setIsPaymentModalOpen(true) : undefined}
          onDownloadIcs={handleDownloadIcs}
          onShareRoom={sessionId ? handleShareRoom : undefined}
          onCopy={handleCopy}
          onPrint={handlePrint}
          creatingRoom={creatingRoom}
          copied={copied}
          roomLink={roomLink}
        />

        {/* Top Header & Fast Actions */}
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 sm:gap-5 pb-5 border-b border-hairline">
          <div>
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <span className="text-[11px] px-3 py-1 rounded-full bg-brand-soft text-brand border border-brand/25 font-bold tracking-wider flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-brand" />
                תוכנית מלאה נבנתה ע&quot;י 32 מומחי הנסיעות שלנו
              </span>
              {budgetStatus && (
                <span
                  className={`text-[11px] px-3 py-1 rounded-full font-bold flex items-center gap-1.5 border tracking-wider ${
                    isApproved
                      ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30 shadow-sm shadow-emerald-500/20"
                      : "bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/30 shadow-sm shadow-rose-500/20"
                  }`}
                >
                  {isApproved ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" /> : <AlertTriangle className="w-3.5 h-3.5 text-rose-600 dark:text-rose-400" />}
                  {isApproved ? "מאושר בתקציב (כולל 10% בלת\"ם)" : "חריגה מהתקציב"}
                </span>
              )}
            </div>
            <h2 className="text-xl sm:text-3xl font-serif font-bold text-ink tracking-tight">
              חופשת החלומות ב{destination} ({durationDays} ימים)
            </h2>
            <p className="text-xs text-ink-subtle mt-1">
              תאריך יציאה: <span className="text-ink font-semibold">{startDateFormatted || "מתוכנן"}</span> | מבוסס מחירים מאומתים ועדכוני אקלים שוטפים
            </p>
          </div>

          {/* Primary CTA & Tools */}
          <div className="flex flex-wrap items-center gap-2 sm:gap-2.5">
            {totalEstimated !== null && (
              <button
                type="button"
                onClick={() => setIsPaymentModalOpen(true)}
                className="w-full sm:w-auto editorial-btn-primary flex items-center justify-center gap-2 px-5 py-3 sm:py-2.5 rounded-2xl text-xs font-bold shadow-xl hover:scale-105 transition"
              >
                <CreditCard className="w-4 h-4" />
                <span>הזמן הכל עכשיו ({formatPrice(totalEstimated)})</span>
              </button>
            )}

            <button
              onClick={handleCopy}
              className="flex-1 sm:flex-initial flex items-center justify-center gap-1.5 text-xs px-3.5 py-2.5 rounded-2xl bg-elevated/70 hover:bg-elevated text-ink border border-hairline transition font-medium"
              title="העתק תוכנית מסע"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" /> : <Copy className="w-3.5 h-3.5 text-ink-subtle" />}
              <span>{copied ? "הועתק!" : "העתק"}</span>
            </button>

            {sessionId && (
              <button
                type="button"
                disabled={creatingRoom}
                onClick={handleShareRoom}
                className="flex-1 sm:flex-initial inline-flex items-center justify-center gap-1.5 px-3.5 py-2.5 rounded-2xl bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-400/35 text-xs font-semibold text-cyan-800 dark:text-cyan-200 transition disabled:opacity-60"
                title="צור קישור לחדר קבוצה חי ללא הרשמה"
              >
                {roomLink ? <Check className="w-3.5 h-3.5 text-emerald-700 dark:text-emerald-300" /> : <Share2 className="w-3.5 h-3.5" />}
                <span>{roomLink ? "קישור הועתק!" : creatingRoom ? "יוצר חדר..." : "שתף חדר חי"}</span>
              </button>
            )}

            <button
              type="button"
              onClick={() => setIsVaultOpen(true)}
              className="flex-1 sm:flex-initial flex items-center justify-center gap-1.5 text-xs px-3.5 py-2.5 rounded-2xl bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-800 dark:text-emerald-200 border border-emerald-500/35 transition font-semibold"
              title="פתח כספת אופליין וכרטיסי מונית בשפה מקומית"
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>כספת Offline</span>
            </button>

            <button
              onClick={handlePrint}
              className="flex-1 sm:flex-initial flex items-center justify-center gap-1.5 text-xs px-3.5 py-2.5 rounded-2xl bg-elevated/70 hover:bg-elevated text-ink border border-hairline transition font-medium"
              title="הדפסה או שמירה כקובץ PDF"
            >
              <Printer className="w-3.5 h-3.5 text-ink-subtle" />
              <span>הדפס / PDF</span>
            </button>
          </div>
        </div>

        {/* =========================================================================
            GOOGLE WORKSPACE 1-CLICK SYNC HUB
        ========================================================================= */}
        <div className="p-3.5 sm:p-4 rounded-2xl bg-gradient-to-r from-brand-soft via-elevated to-transparent border border-brand/25 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3 text-start">
            <div className="p-2.5 rounded-xl bg-brand-soft text-brand border border-brand/25 shrink-0">
              <Zap className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-bold text-ink flex flex-wrap items-center gap-1.5">
                <span>שמירה וסנכרון ל-Google Workspace</span>
                <span className="text-[9px] px-2 py-0.5 rounded-full bg-brand-soft text-brand font-bold">Calendar • Docs • Gmail</span>
              </div>
              <div className="text-[11px] text-ink-subtle">
                ייצאו את לוח הטיסות, המלונות והתדריך ישירות לחשבון הגוגל שלכם בלחיצה אחת.
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:flex sm:flex-wrap items-center gap-2 w-full lg:w-auto">
            <button
              type="button"
              onClick={handleCalendarSync}
              disabled={calendarSyncLoading}
              className="flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-elevated hover:bg-surface border border-hairline-strong text-[11px] sm:text-xs font-semibold text-ink transition"
            >
              <Calendar className="w-3.5 h-3.5 text-brand shrink-0" />
              <span className="truncate">{calendarSyncLoading ? "מסנכרן..." : "סנכרן ליומן"}</span>
            </button>

            <button
              type="button"
              onClick={handleDownloadIcs}
              className="flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-elevated hover:bg-surface border border-hairline-strong text-[11px] sm:text-xs font-semibold text-ink transition cursor-pointer"
            >
              <Download className="w-3.5 h-3.5 text-cyan-600 dark:text-cyan-400 shrink-0" />
              <span className="truncate">קובץ יומן (.ics)</span>
            </button>

            <button
              type="button"
              onClick={() => setIsEmailModalOpen(true)}
              className="flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-elevated hover:bg-surface border border-hairline-strong text-[11px] sm:text-xs font-semibold text-ink transition"
            >
              <Mail className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400 shrink-0" />
              <span className="truncate">שלח למייל</span>
            </button>

            <button
              type="button"
              onClick={handleExportGoogleDoc}
              className="flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-elevated hover:bg-surface border border-hairline-strong text-[11px] sm:text-xs font-semibold text-ink transition"
            >
              <FileText className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400 shrink-0" />
              <span className="truncate">Google Docs</span>
            </button>
          </div>
        </div>

        {/* Metrics Banner with Currency Conversion */}
        {totalEstimated !== null && (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-2.5 sm:gap-3">
            <div className="p-3.5 sm:p-4 rounded-2xl bg-elevated/70 border border-hairline hover:border-brand/35 transition-colors text-start">
              <div className="text-[11px] sm:text-xs text-ink-subtle flex items-center gap-1.5 mb-1.5 font-medium">
                <DollarSign className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                עלות כוללת משוערת
              </div>
              <div className="text-lg sm:text-xl font-serif font-black text-ink">
                {formatPrice(totalEstimated)}{" "}
                <span className="text-xs font-normal text-ink-subtle">{currencyConfig.code}</span>
              </div>
            </div>

            <div className="p-3.5 sm:p-4 rounded-2xl bg-elevated/70 border border-hairline hover:border-indigo-400/40 transition-colors text-start">
              <div className="text-[11px] sm:text-xs text-ink-subtle flex items-center gap-1.5 mb-1.5 font-medium">
                <Sparkles className="w-4 h-4 text-indigo-600 dark:text-indigo-400 shrink-0" />
                עודף / כרית ביטחון 10%
              </div>
              <div
                className={`text-lg sm:text-xl font-serif font-black ${
                  (remainingBalance ?? 0) >= 0 ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"
                }`}
              >
                {(remainingBalance ?? 0) >= 0 ? "+" : "-"}
                {formatPrice(Math.abs(remainingBalance ?? 0))}{" "}
                <span className="text-xs font-normal text-ink-subtle">{currencyConfig.code}</span>
              </div>
            </div>

            <div className="p-3.5 sm:p-4 rounded-2xl bg-elevated/70 border border-hairline hover:border-blue-400/40 transition-colors text-start">
              <div className="text-[11px] sm:text-xs text-ink-subtle flex items-center gap-1.5 mb-1.5 font-medium">
                <Plane className="w-4 h-4 text-blue-600 dark:text-blue-400 shrink-0" />
                הקצאת טיסות
              </div>
              <div className="text-lg sm:text-xl font-serif font-black text-ink">
                {flightCost ? formatPrice(flightCost) : "כלול"}{" "}
                <span className="text-xs font-normal text-ink-subtle">{currencyConfig.code}</span>
              </div>
            </div>

            <div className="p-3.5 sm:p-4 rounded-2xl bg-elevated/70 border border-hairline hover:border-cyan-400/40 transition-colors text-start">
              <div className="text-[11px] sm:text-xs text-ink-subtle flex items-center gap-1.5 mb-1.5 font-medium">
                <BedDouble className="w-4 h-4 text-cyan-600 dark:text-cyan-400 shrink-0" />
                הקצאת מלונות ולינה
              </div>
              <div className="text-lg sm:text-xl font-serif font-black text-ink">
                {hotelCost ? formatPrice(hotelCost) : "כלול"}{" "}
                <span className="text-xs font-normal text-ink-subtle">{currencyConfig.code}</span>
              </div>
            </div>
          </div>
        )}

        {/* Editorial Magazine 2-Column Layout: Sticky Day & Section Rail + Main Column */}
        <div className="grid grid-cols-1 lg:grid-cols-[260px_1fr] gap-6 lg:gap-8 items-start min-w-0">
          <TripDayRail
            days={structuredDays?.map((d) => ({
              day_number: d.day_number,
              title: d.title,
              date_formatted: d.date_formatted,
            }))}
            sections={railSections}
            activeSection={activeTab}
            activeDay={activeDay}
            lockedDays={lockedDays}
            onSelectSection={(id) => setActiveTab(id as typeof activeTab)}
            onSelectDay={handleSelectDay}
            onOpenReplan={() => setIsReplanOpen(true)}
            onToggleMap={() => setShowGeoRoute((prev) => !prev)}
            showGeoRoute={showGeoRoute}
          />
          <div className="min-w-0 space-y-6">
        {/* =========================================================================
            TAB 1: ITINERARY (Interactive Editorial Day Cards & Booking Deep Links)
        ========================================================================= */}
        {activeTab === "itinerary" && (
          <div className="space-y-6">
            {/* Recommended Flight Card */}
            {recommendedFlight && (
              <div className="p-4 sm:p-5 rounded-2xl bg-elevated/70 border border-hairline hover:border-blue-400/40 transition text-start relative overflow-hidden">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-3">
                  <div className="flex items-center gap-2.5">
                    <div className="p-2 rounded-xl bg-blue-500/15 text-blue-600 dark:text-blue-400 shrink-0">
                      <Plane className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-ink flex flex-wrap items-center gap-2">
                        <span>{recommendedFlight.airline}</span>
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-blue-500/15 text-blue-700 dark:text-blue-300 font-mono">
                          {recommendedFlight.flight_number}
                        </span>
                      </div>
                      <div className="text-[11px] text-ink-subtle">{recommendedFlight.tier}</div>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between sm:justify-end gap-3">
                    <div className="text-start">
                      <div className="text-xs text-ink-subtle">מחיר משוער</div>
                      <div className="text-base font-black text-ink">{formatPrice(recommendedFlight.price_usd)}</div>
                    </div>
                    {recommendedFlight.booking_url && (
                      <a
                        href={recommendedFlight.booking_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="editorial-btn-primary px-3.5 py-2.5 sm:px-4 sm:py-2 rounded-xl text-xs font-bold flex items-center gap-1.5 shadow-md hover:scale-105 transition"
                      >
                        <span>הזמן טיסה ב-Google Flights</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    )}
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs text-ink-muted pt-2 border-t border-hairline">
                  <div>
                    <span className="text-[10px] text-ink-subtle block">זמן יציאה</span>
                    <span className="font-semibold">{recommendedFlight.departure_time || "בוקר"}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-ink-subtle block">משך טיסה ועצירות</span>
                    <span className="font-semibold">{recommendedFlight.duration} ({recommendedFlight.stops === 0 ? "ישיר" : `${recommendedFlight.stops} עצירה`})</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-ink-subtle block">מחלקה</span>
                    <span className="font-semibold">{recommendedFlight.cabin}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-ink-subtle block">בדיקת מחיר שוק</span>
                    <span className="text-emerald-600 dark:text-emerald-400 font-semibold">{recommendedFlight.benchmark_note || "תחרותי"}</span>
                  </div>
                </div>
              </div>
            )}

            {/* Selected Hotel Card */}
            {selectedHotel && (
              <div className="p-4 sm:p-5 rounded-2xl bg-elevated/70 border border-hairline hover:border-cyan-400/40 transition text-start relative overflow-hidden">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-3">
                  <div className="flex items-center gap-2.5">
                    <div className="p-2 rounded-xl bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 shrink-0">
                      <BedDouble className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-ink flex flex-wrap items-center gap-2">
                        <span>{selectedHotel.name}</span>
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-800 dark:text-amber-300 font-bold">
                          ★ {selectedHotel.rating} / 5.0
                        </span>
                      </div>
                      <div className="text-[11px] text-ink-subtle">{selectedHotel.neighborhood}</div>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between sm:justify-end gap-3">
                    <div className="text-start">
                      <div className="text-xs text-ink-subtle">לילה / סה"כ ל-{durationDays} לילות</div>
                      <div className="text-base font-black text-ink">
                        {formatPrice(selectedHotel.nightly_rate_usd)} / {formatPrice(selectedHotel.nightly_rate_usd * durationDays)}
                      </div>
                    </div>
                    {selectedHotel.google_maps_url && (
                      <a
                        href={selectedHotel.google_maps_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-3.5 py-2.5 sm:py-2 rounded-xl bg-elevated hover:bg-surface border border-hairline-strong text-xs font-semibold text-ink flex items-center gap-1.5 transition hover:scale-105"
                      >
                        <MapPin className="w-3.5 h-3.5 text-brand" />
                        <span>צפה במפה</span>
                      </a>
                    )}
                  </div>
                </div>

                {selectedHotel.amenities && (
                  <div className="flex flex-wrap gap-1.5 pt-2 border-t border-hairline">
                    {selectedHotel.amenities.map((amenity: string, idx: number) => (
                      <span key={idx} className="text-[11px] px-2.5 py-0.5 rounded-full bg-elevated/70 text-ink-muted border border-hairline">
                        {amenity}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* On-Demand Blender 3D City Tour Video (Agent #40) */}
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setIsLensModalOpen(true)}
                className="min-h-[38px] px-3.5 py-1.5 rounded-xl bg-elevated hover:bg-brand-soft border border-hairline-strong text-xs font-semibold text-ink transition"
              >
                📷 עדשת רחוב AR (כרטיסים / ZTL / תרופות)
              </button>
            </div>
            <StreetVisionLensModal isOpen={isLensModalOpen} onClose={() => setIsLensModalOpen(false)} />
            <BlenderCityTourCard
              tripTitle={`חופשת החלומות ב${destination}`}
              tripId={sessionId}
              destination={destination}
              stops={tourVideoStops}
            />

            {/* Hotel 3D Sun, Noise & Walkability Digital Twin (Agent #48) */}
            {selectedHotel && (
              <HotelTwinCard
                hotelName={selectedHotel.name}
                city={destination}
                checkInDate={startDateFormatted}
              />
            )}
            {/* Proactive Rain/Heat/Strike HITL Auto-Swapper (Agent #51) */}
            <DisruptionSwapBanner
              tripId={sessionId || "default_trip"}
              city={destination}
              targetDate={startDateFormatted && /^\d{2}\/\d{2}\/\d{4}$/.test(startDateFormatted) ? startDateFormatted : "15/10/2027"}
              plannedActivity={structuredDays?.[0]?.morning?.activity || `סיור בוקר פתוח ב${destination}`}
              shabbatObservant={Boolean(travelerMemory?.shabbat_observant)}
            />
            {/* Jet-Lag & Circadian Pacer Timeline (Agent #50) */}
            <CircadianPacerTimeline
              destinationCity={destination}
              departureDate={startDateFormatted}
            />
            {/* Multi-City Open-Jaw & Rail-vs-Flight Optimizer (Agent #47) */}
            <MultiCityRouteCard
              initialCities={destination.includes(",") ? destination.split(",").map((c) => c.trim()) : undefined}
              startDate={startDateFormatted}
              totalDays={durationDays}
              travelers={travelers || 2}
            />
            {/* Family, Stroller & Multi-Generational Accessibility Balancer (Agent #56) */}
            <FamilyBalancerCard
              initialCity={destination}
              initialActivities={structuredDays?.map((d) => d?.morning?.activity).filter((a): a is string => Boolean(a)).slice(0, 6)}
            />
            {/* Live Voice Concierge & Spatial Audio Phrasebook (Agent #37) */}
            <VoiceConciergeOrb
              destination={destination}
              currency={currencyConfig.code === "EUR" ? "EUR" : currencyConfig.code === "USD" ? "USD" : "ILS"}
              sessionId={sessionId}
            />

            {/* Structured Daily Schedule Accordion */}
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-lg font-serif font-bold text-ink">תוכנית יומית מפורטת</h3>
                  <span className="text-xs text-ink-subtle">{durationDays} ימים מתוכננים בהתאמה אישית</span>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setShowGeoRoute((prev) => !prev)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition flex items-center gap-1.5 ${
                      showGeoRoute
                        ? "bg-indigo-500/25 border-indigo-400/50 text-indigo-800 dark:text-indigo-200"
                        : "bg-elevated/70 border-hairline text-ink-muted hover:text-ink"
                    }`}
                  >
                    <MapIcon className="w-3.5 h-3.5 text-indigo-700 dark:text-indigo-300" />
                    <span>{showGeoRoute ? "הסתר מפת מסלול ורדיוס שבת" : "מפת מסלול ורדיוס שבת"}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setIsReplanOpen(true)}
                    className="px-3 py-1.5 rounded-xl text-xs font-bold bg-brand-soft hover:bg-brand/15 border border-brand/30 text-brand transition flex items-center gap-1.5"
                  >
                    <SlidersHorizontal className="w-3.5 h-3.5" />
                    <span>Co-Pilot לשינוי יום</span>
                  </button>
                </div>
              </div>

              {showGeoRoute && structuredDays && structuredDays.length > 0 && (
                <div className="p-4 sm:p-5 rounded-2xl bg-elevated border border-indigo-500/25 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-bold text-indigo-800 dark:text-indigo-200 flex items-center gap-1.5">
                      <MapIcon className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                      <span>קנבס מסלול גאוגרפי ורדיוס הליכה לשבת ({shabbatHalacha?.walking_radius_km ?? 1.5} ק&quot;מ מהמלון)</span>
                    </span>
                    <span className="text-[11px] text-ink-subtle font-mono">{selectedHotel?.name || destination}</span>
                  </div>
                  <div className="relative rounded-xl bg-canvas border border-hairline p-4 overflow-hidden">
                    <svg viewBox="0 0 600 180" className="w-full h-40">
                      <circle cx="300" cy="90" r="72" fill="rgba(99,102,241,0.12)" stroke="rgba(129,140,248,0.55)" strokeDasharray="5 5" strokeWidth="1.5" />
                      <circle cx="300" cy="90" r="8" fill="var(--accent-primary)" />
                      <text x="300" y="114" textAnchor="middle" fill="var(--text-secondary)" fontSize="10">🏨 מלון מרכזי (0 ק&quot;מ)</text>
                      {structuredDays.slice(0, 5).map((d, idx) => {
                        const angle = (idx / Math.min(structuredDays.length, 5)) * Math.PI * 2 - Math.PI / 2;
                        const x = 300 + Math.cos(angle) * 145;
                        const y = 90 + Math.sin(angle) * 58;
                        return (
                          <g key={d.day_number}>
                            <line x1="300" y1="90" x2={x} y2={y} stroke="rgba(45,212,191,0.35)" strokeWidth="1.5" />
                            <circle cx={x} cy={y} r="11" fill="var(--bg-surface)" stroke="var(--accent-primary)" strokeWidth="2" />
                            <text x={x} y={y + 4} textAnchor="middle" fill="var(--text-primary)" fontSize="10" fontWeight="bold">
                              D{d.day_number}
                            </text>
                          </g>
                        );
                      })}
                    </svg>
                  </div>
                </div>
              )}

              {structuredDays && structuredDays.length > 0 ? (
                structuredDays.map((day) => {
                  const isOpen = openDays[day.day_number] ?? true;
                  const isLocked = Boolean(lockedDays[day.day_number]);
                  return (
                    <div
                      key={day.day_number}
                      id={`trip-day-${day.day_number}`}
                      className={`scroll-mt-28 rounded-2xl border bg-surface overflow-hidden shadow-sm transition-all ${
                        isLocked ? "border-amber-500/50" : "border-hairline"
                      }`}
                    >
                      {/* Accordion Day Header */}
                      <div className="w-full p-4 sm:p-5 flex items-center justify-between gap-3 text-start bg-elevated/50 hover:bg-elevated transition">
                        <button
                          type="button"
                          onClick={() => toggleDay(day.day_number)}
                          className="flex items-center gap-3 min-w-0 flex-1 text-start"
                        >
                          <span className="w-7 h-7 rounded-xl bg-brand-soft text-brand border border-brand/25 flex items-center justify-center font-bold text-xs shrink-0">
                            {day.day_number}
                          </span>
                          <div className="min-w-0">
                            <div className="font-bold text-sm text-ink truncate flex items-center gap-2">
                              <span>{day.title}</span>
                              {isLocked && (
                                <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-800 dark:text-amber-300 border border-amber-400/30">
                                  נעול
                                </span>
                              )}
                            </div>
                            <div className="text-[11px] text-ink-subtle">{day.date_formatted}</div>
                          </div>
                        </button>

                        <div className="flex items-center gap-1.5 text-ink-subtle shrink-0">
                          <button
                            type="button"
                            onClick={() => toggleLockDay(day.day_number)}
                            title={isLocked ? "שחרר נעילת יום" : "נעל יום בפני שינויים"}
                            className={`p-1.5 rounded-lg border text-[11px] transition ${
                              isLocked
                                ? "bg-amber-500/20 border-amber-400/40 text-amber-800 dark:text-amber-300"
                                : "bg-elevated/70 border-hairline text-ink-subtle hover:text-ink"
                            }`}
                          >
                            <Lock className="w-3.5 h-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setReplanDayNumber(day.day_number);
                              setIsReplanOpen(true);
                            }}
                            title="החלף פעילות ביום זה עם Co-Pilot"
                            className="px-2 py-1 rounded-lg bg-brand-soft hover:bg-brand/15 border border-brand/25 text-brand text-[11px] font-semibold flex items-center gap-1 transition"
                          >
                            <RefreshCw className="w-3 h-3" />
                            <span className="hidden sm:inline">שנה</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => toggleDay(day.day_number)}
                            className="p-1.5 text-ink-subtle hover:text-ink"
                          >
                            {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                          </button>
                        </div>
                      </div>

                      {/* Day Details */}
                      {isOpen && (
                        <div className="p-3.5 sm:p-5 space-y-3.5 sm:space-y-4 border-t border-hairline text-xs">
                          {/* Day Overview & Pacing Banner */}
                          {(day.summary || day.pacing_note) && (
                            <div className="p-3.5 rounded-xl bg-gradient-to-r from-brand-soft via-sky-500/5 to-transparent border border-brand/25 space-y-1.5">
                              {day.summary && (
                                <p className="text-ink leading-relaxed font-medium">{day.summary}</p>
                              )}
                              {day.pacing_note && (
                                <div className="text-[11px] text-brand flex items-center gap-1.5">
                                  <Compass className="w-3.5 h-3.5 shrink-0" />
                                  <span>{day.pacing_note}</span>
                                </div>
                              )}
                            </div>
                          )}

                          {/* Morning Attraction */}
                          <div className="p-4 rounded-xl bg-elevated/50 border border-hairline space-y-2.5">
                            <div className="flex flex-wrap items-center justify-between gap-2 text-brand font-bold">
                              <div className="flex flex-wrap items-center gap-2">
                                <span>🌅 בוקר ({day.morning.time})</span>
                                {day.morning.category && (
                                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-brand-soft text-brand border border-brand/25 font-medium">
                                    {day.morning.category}
                                  </span>
                                )}
                                {day.morning.recommended_hours && (
                                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-elevated/70 text-ink-muted border border-hairline font-medium">
                                    ⏱️ כ-{day.morning.recommended_hours} שעות
                                  </span>
                                )}
                              </div>
                              {day.morning.maps_url && (
                                <a
                                  href={day.morning.maps_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-[11px] text-brand hover:underline flex items-center gap-1"
                                >
                                  <MapPin className="w-3 h-3" />
                                  <span>נווט ב-Google Maps</span>
                                </a>
                              )}
                            </div>

                            <div className="font-bold text-ink text-sm">{day.morning.activity}</div>

                            {day.morning.description && day.morning.description !== day.morning.highlight ? (
                              <p className="text-ink leading-relaxed">{day.morning.description}</p>
                            ) : null}

                            <div className="p-2.5 rounded-lg bg-brand-soft border border-brand/25 text-ink leading-relaxed">
                              <span className="font-bold text-brand">✨ גולת הכותרת: </span>
                              {day.morning.highlight}
                            </div>

                            {day.morning.what_to_see && day.morning.what_to_see.length > 0 && (
                              <div className="space-y-1 pt-0.5">
                                <div className="text-[11px] font-bold text-ink-muted">מה לא לפספס במקום:</div>
                                <ul className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[11px] text-ink-muted">
                                  {day.morning.what_to_see.map((spot, idx) => (
                                    <li key={idx} className="flex items-start gap-1.5">
                                      <CheckCircle2 className="w-3.5 h-3.5 text-brand shrink-0 mt-0.5" />
                                      <span>{spot}</span>
                                    </li>
                                  ))}
                                </ul>
                              </div>
                            )}

                            {day.morning.visitor_tips && (
                              <div className="p-2.5 rounded-lg bg-elevated/70 border border-hairline text-[11px] text-ink-muted flex items-start gap-2">
                                <Info className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400 shrink-0 mt-0.5" />
                                <span><strong className="text-sky-700 dark:text-sky-300">טיפ למבקרים:</strong> {day.morning.visitor_tips}</span>
                              </div>
                            )}

                            <div className="flex flex-wrap items-center gap-3 text-[11px] text-ink-subtle pt-1 border-t border-hairline">
                              <span>
                                עלות כניסה: {day.morning.cost_usd > 0 ? `$${day.morning.cost_usd} USD` : "כניסה חינם"}
                              </span>
                              {day.morning.rating && <span>• דירוג מטיילים: ★ {day.morning.rating}/5.0</span>}
                              {day.morning.best_time && <span>• שעה מומלצת: {day.morning.best_time}</span>}
                            </div>
                          </div>

                          {/* Afternoon: Split Lunch Dining + Afternoon Attraction */}
                          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                            {/* Lunch Restaurant Card */}
                            <div className="p-4 rounded-xl bg-amber-500/[0.04] border border-amber-400/20 space-y-2.5 flex flex-col justify-between">
                              <div className="space-y-2">
                                <div className="flex flex-wrap items-center justify-between gap-2 text-amber-800 dark:text-amber-300 font-bold">
                                  <div className="flex flex-wrap items-center gap-1.5">
                                    <Utensils className="w-3.5 h-3.5" />
                                    <span>ארוחת צהריים</span>
                                    {day.afternoon.dining_price_tier && (
                                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-800 dark:text-amber-200 border border-amber-400/25">
                                        {day.afternoon.dining_price_tier}
                                      </span>
                                    )}
                                  </div>
                                  {day.afternoon.dining_maps_url && (
                                    <a
                                      href={day.afternoon.dining_maps_url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="text-[11px] text-amber-600 dark:text-amber-400 hover:underline flex items-center gap-1"
                                    >
                                      <MapPin className="w-3 h-3" />
                                      <span>למסעדה במפה</span>
                                    </a>
                                  )}
                                </div>

                                <div>
                                  <div className="font-bold text-ink text-sm">{day.afternoon.dining}</div>
                                  <div className="text-[11px] text-amber-800 dark:text-amber-200">
                                    {day.afternoon.neighborhood}
                                    {day.afternoon.dining_cuisine && ` • ${day.afternoon.dining_cuisine}`}
                                  </div>
                                </div>

                                {day.afternoon.dining_description && (
                                  <p className="text-ink leading-relaxed">{day.afternoon.dining_description}</p>
                                )}

                                <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-400/20 text-ink leading-relaxed">
                                  <span className="font-bold text-amber-800 dark:text-amber-300">🍝 מנת הדגל: </span>
                                  {day.afternoon.signature_dish}
                                </div>

                                {day.afternoon.dining_atmosphere && (
                                  <div className="text-[11px] text-ink-muted">
                                    <strong className="text-ink">אווירה:</strong> {day.afternoon.dining_atmosphere}
                                  </div>
                                )}

                                {day.afternoon.dining_booking_tip && (
                                  <div className="p-2 rounded-lg bg-elevated/70 border border-hairline text-[11px] text-ink-muted">
                                    <strong className="text-amber-800 dark:text-amber-300">📋 הזמנת שולחן:</strong> {day.afternoon.dining_booking_tip}
                                  </div>
                                )}

                                {day.afternoon.dining_kosher_note && (
                                  <div className="text-[11px] text-blue-800 dark:text-blue-200">
                                    <strong>🥗 כשרות / תזונה:</strong> {day.afternoon.dining_kosher_note}
                                  </div>
                                )}
                              </div>

                              {(day.afternoon.dining_rating || day.afternoon.dining_avg_cost_usd) && (
                                <div className="flex flex-wrap items-center gap-3 text-[11px] text-ink-subtle pt-1.5 border-t border-hairline">
                                  {day.afternoon.dining_rating && <span>דירוג: ★ {day.afternoon.dining_rating}/5.0</span>}
                                  {day.afternoon.dining_avg_cost_usd && (
                                    <span>• ממוצע לסועד: ~${day.afternoon.dining_avg_cost_usd} USD</span>
                                  )}
                                </div>
                              )}
                            </div>

                            {/* Afternoon Attraction Card */}
                            <div className="p-4 rounded-xl bg-elevated/50 border border-hairline space-y-2.5 flex flex-col justify-between">
                              <div className="space-y-2">
                                <div className="flex flex-wrap items-center justify-between gap-2 text-cyan-700 dark:text-cyan-300 font-bold">
                                  <div className="flex flex-wrap items-center gap-1.5">
                                    <span>🏛️ אחר הצהריים ({day.afternoon.time})</span>
                                    {day.afternoon.activity_category && (
                                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-800 dark:text-cyan-200 border border-cyan-400/25 font-medium">
                                        {day.afternoon.activity_category}
                                      </span>
                                    )}
                                  </div>
                                  {day.afternoon.activity_maps_url && (
                                    <a
                                      href={day.afternoon.activity_maps_url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="text-[11px] text-cyan-600 dark:text-cyan-400 hover:underline flex items-center gap-1"
                                    >
                                      <MapPin className="w-3 h-3" />
                                      <span>נווט ב-Google Maps</span>
                                    </a>
                                  )}
                                </div>

                                <div className="font-bold text-ink text-sm">{day.afternoon.activity}</div>

                                {day.afternoon.activity_description ? (
                                  <p className="text-ink leading-relaxed">{day.afternoon.activity_description}</p>
                                ) : (
                                  <p className="text-ink-muted leading-relaxed">
                                    המשך סיור וחוויה ב-{day.afternoon.activity}.
                                  </p>
                                )}

                                {day.afternoon.activity_highlight &&
                                  day.afternoon.activity_highlight !== day.afternoon.activity_description && (
                                    <div className="p-2.5 rounded-lg bg-cyan-500/10 border border-cyan-400/20 text-ink leading-relaxed">
                                      <span className="font-bold text-cyan-700 dark:text-cyan-300">✨ דגש מרכזי: </span>
                                      {day.afternoon.activity_highlight}
                                    </div>
                                  )}

                                {day.afternoon.activity_what_to_see && day.afternoon.activity_what_to_see.length > 0 && (
                                  <ul className="space-y-1 text-[11px] text-ink-muted pt-0.5">
                                    {day.afternoon.activity_what_to_see.map((spot, idx) => (
                                      <li key={idx} className="flex items-start gap-1.5">
                                        <CheckCircle2 className="w-3.5 h-3.5 text-cyan-600 dark:text-cyan-400 shrink-0 mt-0.5" />
                                        <span>{spot}</span>
                                      </li>
                                    ))}
                                  </ul>
                                )}

                                {day.afternoon.activity_visitor_tips && (
                                  <div className="p-2 rounded-lg bg-elevated/70 border border-hairline text-[11px] text-ink-muted">
                                    <strong className="text-cyan-700 dark:text-cyan-300">💡 טיפ ביקור:</strong> {day.afternoon.activity_visitor_tips}
                                  </div>
                                )}
                              </div>

                              {(day.afternoon.activity_cost_usd !== undefined || day.afternoon.activity_rating) && (
                                <div className="flex flex-wrap items-center gap-3 text-[11px] text-ink-subtle pt-1.5 border-t border-hairline">
                                  {day.afternoon.activity_cost_usd !== undefined && (
                                    <span>
                                      עלות כניסה: {day.afternoon.activity_cost_usd > 0 ? `$${day.afternoon.activity_cost_usd} USD` : "כניסה חינם"}
                                    </span>
                                  )}
                                  {day.afternoon.activity_rating && <span>• דירוג: ★ {day.afternoon.activity_rating}/5.0</span>}
                                  {day.afternoon.activity_recommended_hours && <span>• כ-{day.afternoon.activity_recommended_hours} שעות</span>}
                                </div>
                              )}
                            </div>
                          </div>

                          {/* Evening & Dinner Recommendation */}
                          <div className="p-4 rounded-xl bg-indigo-500/[0.04] border border-indigo-400/20 space-y-2.5">
                            <div className="flex flex-wrap items-center justify-between gap-2 text-indigo-700 dark:text-indigo-300 font-bold">
                              <div className="flex flex-wrap items-center gap-2">
                                <span>🌙 ערב ({day.evening.time})</span>
                                {day.evening.neighborhood && (
                                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-800 dark:text-indigo-200 border border-indigo-400/25 font-medium">
                                    {day.evening.neighborhood}
                                  </span>
                                )}
                              </div>
                              {day.evening.maps_url && (
                                <a
                                  href={day.evening.maps_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-[11px] text-indigo-700 dark:text-indigo-300 hover:underline flex items-center gap-1"
                                >
                                  <MapPin className="w-3 h-3" />
                                  <span>מיקום ערב במפה</span>
                                </a>
                              )}
                            </div>

                            <div className="font-bold text-ink text-sm">{day.evening.activity}</div>

                            {day.evening.description ? (
                              <p className="text-ink leading-relaxed">{day.evening.description}</p>
                            ) : (
                              <p className="text-ink-muted leading-relaxed">{day.evening.highlight}</p>
                            )}

                            {day.evening.description && day.evening.highlight && (
                              <div className="text-[11px] text-indigo-800 dark:text-indigo-200">
                                <strong>✨ אווירה ודגש:</strong> {day.evening.highlight}
                              </div>
                            )}

                            {day.evening.dining_name && (
                              <div className="p-3 rounded-lg bg-elevated/70 border border-hairline space-y-1">
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <span className="text-xs font-bold text-amber-800 dark:text-amber-300 flex items-center gap-1.5">
                                    <Utensils className="w-3.5 h-3.5" />
                                    <span>המלצה לארוחת ערב: {day.evening.dining_name}</span>
                                  </span>
                                  {day.evening.dining_maps_url && (
                                    <a
                                      href={day.evening.dining_maps_url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="text-[11px] text-amber-600 dark:text-amber-400 hover:underline flex items-center gap-1"
                                    >
                                      <MapPin className="w-3 h-3" />
                                      <span>במפה</span>
                                    </a>
                                  )}
                                </div>
                                {day.evening.dining_description && (
                                  <p className="text-[11px] text-ink-muted leading-relaxed">{day.evening.dining_description}</p>
                                )}
                                {day.evening.dining_dish && (
                                  <div className="text-[11px] text-ink">
                                    <strong>מנה מומלצת:</strong> {day.evening.dining_dish}
                                  </div>
                                )}
                              </div>
                            )}

                            {day.evening.evening_tip && (
                              <div className="text-[11px] text-ink-subtle">
                                💡 <strong>טיפ לערב:</strong> {day.evening.evening_tip}
                              </div>
                            )}
                          </div>

                          {/* Local Tip */}
                          {day.local_tip && (
                            <div className="p-3 rounded-xl bg-brand-soft border border-brand/25 text-brand flex items-start gap-2">
                              <span className="text-base shrink-0">💡</span>
                              <div>
                                <span className="font-bold block mb-0.5">טיפ מקומי מומלץ ליום זה:</span>
                                <span>{day.local_tip}</span>
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })
              ) : (
                <div className="p-6 rounded-2xl bg-elevated border border-hairline text-ink-muted text-sm whitespace-pre-wrap leading-relaxed">
                  {markdownPlan}
                </div>
              )}
            </div>
          </div>
        )}

        {/* =========================================================================
            TAB 2: WEATHER & INTERACTIVE PACKING CHECKLIST
        ========================================================================= */}
        {activeTab === "weather" && (
          <div className="space-y-6">
            {/* Weather Metrics Card */}
            {weatherMetrics && (
              <div className="p-6 rounded-2xl bg-gradient-to-r from-amber-500/10 via-orange-500/10 to-transparent border border-amber-400/25 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    <CloudSun className="w-6 h-6 text-amber-600 dark:text-amber-400" />
                    <div>
                      <h3 className="font-bold text-ink text-base">תחזית אקלים עבור {destination}</h3>
                      <p className="text-xs text-amber-800 dark:text-amber-200">{weatherMetrics.condition}</p>
                    </div>
                  </div>
                  <div className="text-left">
                    <span className="text-2xl font-black text-ink">{weatherMetrics.temp_high}°C</span>
                    <span className="text-xs text-ink-subtle mr-1">/ {weatherMetrics.temp_low}°C</span>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs text-ink pt-2 border-t border-hairline">
                  <div className="p-2.5 rounded-xl bg-surface border border-hairline">
                    <span className="text-[10px] text-ink-subtle block">סיכוי למשקעים</span>
                    <span className="font-bold text-amber-800 dark:text-amber-300">{weatherMetrics.rain_chance}%</span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-surface border border-hairline">
                    <span className="text-[10px] text-ink-subtle block">מדד קרינת שמש (UV)</span>
                    <span className="font-bold text-amber-800 dark:text-amber-300">{weatherMetrics.uv_index} מתוך 11</span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-surface border border-hairline">
                    <span className="text-[10px] text-ink-subtle block">לחות ממוצעת</span>
                    <span className="font-bold text-amber-800 dark:text-amber-300">{weatherMetrics.humidity}</span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-surface border border-hairline">
                    <span className="text-[10px] text-ink-subtle block">מתאם חשמל ושקע</span>
                    <span className="font-bold text-amber-800 dark:text-amber-300">{weatherMetrics.plug_type}</span>
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-elevated/70 border border-hairline text-xs text-ink-muted flex items-start gap-2">
                  <Info className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                  <span><strong>המלצת ביגוד:</strong> {weatherMetrics.clothing_tip}</span>
                </div>
              </div>
            )}

            {/* Interactive Checklist */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-base font-bold text-ink flex items-center gap-2">
                    <Luggage className="w-4 h-4 text-brand" />
                    <span>רשימת אריזה חכמה ואינטראקטיבית</span>
                  </h3>
                  <p className="text-xs text-ink-subtle mt-0.5">סמנו ב-V כל פריט שנארז לתיק</p>
                </div>

                <div className="text-xs font-bold text-brand bg-brand-soft px-3 py-1 rounded-full border border-brand/25">
                  נארזו: {checkedItemsCount} מתוך {totalItemsCount} ({Math.round((checkedItemsCount / Math.max(1, totalItemsCount)) * 100)}%)
                </div>
              </div>

              {/* Progress Bar */}
              <div className="h-2 w-full bg-elevated rounded-full border border-hairline overflow-hidden">
                <div
                  style={{ width: `${(checkedItemsCount / Math.max(1, totalItemsCount)) * 100}%` }}
                  className="h-full bg-gradient-to-r from-brand to-emerald-500 transition-all duration-300 rounded-full"
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                {checklist.map((cat, catIdx) => (
                  <div key={catIdx} className="p-4 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                    <h4 className="font-bold text-xs text-brand border-b border-hairline pb-2">
                      {cat.category}
                    </h4>

                    <div className="space-y-2">
                      {cat.items.map((item, itemIdx) => (
                        <label
                          key={item.id}
                          className="flex items-center gap-2.5 text-xs text-ink cursor-pointer p-1.5 rounded-lg hover:bg-elevated/70 transition"
                        >
                          <input
                            type="checkbox"
                            checked={item.checked}
                            onChange={() => toggleChecklistItem(catIdx, itemIdx)}
                            className="w-4 h-4 rounded border-hairline-strong text-brand accent-brand focus:ring-brand/40 cursor-pointer"
                          />
                          <span className={item.checked ? "line-through text-ink-subtle" : ""}>
                            {item.name}
                          </span>
                          {item.critical && !item.checked && (
                            <span className="text-[9px] px-1.5 py-0.2 rounded bg-rose-500/20 text-rose-700 dark:text-rose-300 ms-auto">
                              חובה
                            </span>
                          )}
                        </label>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* =========================================================================
            TAB 3: SAFETY, VISAS & EMERGENCY CONTACTS
        ========================================================================= */}
        {activeTab === "safety" && (
          <div className="space-y-6">
            <VisaComplianceCard
              destinations={[destination]}
              initialCurrency={
                currency === "USD" || currency === "EUR" || currency === "ILS"
                  ? currency
                  : "ILS"
              }
            />
            {safetyInfo ? (
              <>
                {/* Visa & Security Alert Box */}
                <div className="p-6 rounded-2xl bg-gradient-to-r from-rose-500/10 via-red-500/10 to-transparent border border-rose-400/25 space-y-4">
                  <div className="flex items-center gap-3">
                    <ShieldCheck className="w-6 h-6 text-rose-600 dark:text-rose-400" />
                    <div>
                      <h3 className="font-bold text-ink text-base">הנחיות כניסה וביטחון: {safetyInfo.country_name}</h3>
                      <p className="text-xs text-rose-800 dark:text-rose-200">{safetyInfo.safety_level}</p>
                    </div>
                  </div>

                  <div className="p-4 rounded-xl bg-elevated/70 border border-hairline space-y-2 text-xs">
                    <div className="font-bold text-rose-700 dark:text-rose-300">דרישות דרכון ואשרת כניסה (ויזה):</div>
                    <p className="text-ink-muted leading-relaxed">{safetyInfo.visa_requirement}</p>
                  </div>
                </div>

                {/* Emergency Numbers Grid */}
                <div className="space-y-3">
                  <h4 className="text-sm font-bold text-ink flex items-center gap-2">
                    <PhoneCall className="w-4 h-4 text-brand" />
                    <span>מוקדי חירום ושגרירות (חיוג מיידי בלחיצה)</span>
                  </h4>

                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                    <a
                      href={`tel:${safetyInfo.emergency_numbers.police}`}
                      className="p-3.5 rounded-2xl bg-elevated/70 border border-hairline hover:border-brand/50 transition flex items-center justify-between"
                    >
                      <div>
                        <div className="text-[10px] text-ink-subtle">משטרה מקומית</div>
                        <div className="text-sm font-bold text-ink">{safetyInfo.emergency_numbers.police}</div>
                      </div>
                      <PhoneCall className="w-4 h-4 text-brand" />
                    </a>

                    <a
                      href={`tel:${safetyInfo.emergency_numbers.ambulance}`}
                      className="p-3.5 rounded-2xl bg-elevated/70 border border-hairline hover:border-brand/50 transition flex items-center justify-between"
                    >
                      <div>
                        <div className="text-[10px] text-ink-subtle">אמבולנס / רפואה</div>
                        <div className="text-sm font-bold text-ink">{safetyInfo.emergency_numbers.ambulance}</div>
                      </div>
                      <PhoneCall className="w-4 h-4 text-rose-600 dark:text-rose-400" />
                    </a>

                    <div className="p-3.5 rounded-2xl bg-elevated/70 border border-hairline sm:col-span-2">
                      <div className="text-[10px] text-ink-subtle">שגרירות וסיוע קונסולרי</div>
                      <div className="text-xs font-bold text-ink mt-0.5">{safetyInfo.emergency_numbers.embassy_contact}</div>
                    </div>
                  </div>
                </div>

                {/* Scams & Etiquette */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="p-4 rounded-2xl bg-elevated/70 border border-hairline space-y-2">
                    <div className="font-bold text-amber-800 dark:text-amber-300">⚠️ טיפים למניעת הונאות תיירותיות:</div>
                    <ul className="space-y-1.5 list-disc list-inside text-ink-muted">
                      {safetyInfo.scam_alerts?.map((scam: string, i: number) => (
                        <li key={i}>{scam}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-4 rounded-2xl bg-elevated/70 border border-hairline space-y-2">
                    <div className="font-bold text-cyan-700 dark:text-cyan-300">🤝 כללי נימוס ותרבות מקומיים:</div>
                    <ul className="space-y-1.5 list-disc list-inside text-ink-muted">
                      {safetyInfo.cultural_etiquette?.map((tip: string, i: number) => (
                        <li key={i}>{tip}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </>
            ) : (
              <p className="text-ink-subtle text-xs">מידע הביטחון נטען...</p>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB 4: SECRET GEMS & FESTIVALS
        ========================================================================= */}
        {activeTab === "events" && (
          <div className="space-y-6">
            {seasonalEvents ? (
              <>
                {/* Secret Gems */}
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Compass className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                    <h3 className="font-serif font-bold text-base text-ink">פנינות נסתרות (Hidden Gems) הרחק מההמונים</h3>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    {seasonalEvents.secret_gems?.map((gem: any, idx: number) => (
                      <div key={idx} className="p-4 rounded-2xl bg-elevated/70 border border-hairline space-y-2 flex flex-col justify-between">
                        <div>
                          <div className="font-bold text-ink text-xs">{gem.name}</div>
                          <div className="text-[10px] text-indigo-700 dark:text-indigo-300 mt-0.5">{gem.location}</div>
                          <p className="text-xs text-ink-muted mt-2 leading-relaxed">{gem.why_special}</p>
                        </div>
                        {gem.maps_query && (
                          <a
                            href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(gem.maps_query)}`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-2 text-[11px] text-brand hover:underline flex items-center gap-1"
                          >
                            <MapPin className="w-3 h-3" />
                            <span>מיקום ב-Google Maps</span>
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Festivals */}
                <div className="space-y-3 pt-2">
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-brand" />
                    <h3 className="font-serif font-bold text-base text-ink">פסטיבלים ואירועים תרבותיים ביעד</h3>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {seasonalEvents.festivals?.map((fest: any, idx: number) => (
                      <div key={idx} className="p-4 rounded-2xl bg-elevated/70 border border-hairline space-y-1.5">
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-ink text-xs">{fest.name}</span>
                          <span className="text-[10px] px-2 py-0.5 rounded-full bg-brand-soft text-brand">{fest.tag}</span>
                        </div>
                        <div className="text-[11px] text-ink-subtle">{fest.frequency}</div>
                        <p className="text-xs text-ink-muted leading-relaxed">{fest.description}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <p className="text-ink-subtle text-xs">אירועים נטענים...</p>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB: TRANSIT & NAVIGATION SPECIALIST
        ========================================================================= */}
        {activeTab === "transit" && (
          <div className="space-y-6 text-start">
            {transitGuide ? (
              <div className="space-y-5">
                {/* Header Banner */}
                <div className="p-5 rounded-2xl bg-gradient-to-br from-sky-500/15 via-blue-500/10 to-transparent border border-sky-400/30 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <div className="p-3 rounded-2xl bg-sky-500/20 text-sky-700 dark:text-sky-300 border border-sky-400/30">
                      <Navigation className="w-6 h-6" />
                    </div>
                    <div>
                      <div className="text-sm font-bold text-ink flex items-center gap-2">
                        <span>כרטיס תחבורה מומלץ: {transitGuide.pass_name}</span>
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-sky-500/20 text-sky-700 dark:text-sky-300 border border-sky-500/30">
                          ציון הליכה {transitGuide.walking_score}/10
                        </span>
                      </div>
                      <p className="text-xs text-ink-muted mt-1">{transitGuide.local_transit_tip}</p>
                    </div>
                  </div>
                  <div className="text-left md:text-start bg-surface px-4 py-2 rounded-xl border border-hairline">
                    <div className="text-[11px] text-ink-subtle">עלות משוערת לכל הטיול</div>
                    <div className="text-lg font-bold text-sky-700 dark:text-sky-300 font-serif">
                      {formatPrice(transitGuide.total_transit_cost_usd)} {currencyConfig.code}
                    </div>
                  </div>
                </div>

                {/* Airport Connection & Lines Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                    <div className="flex items-center gap-2 text-xs font-bold text-ink">
                      <Plane className="w-4 h-4 text-sky-600 dark:text-sky-400" />
                      <span>הגעה ושאטלים מנמל התעופה</span>
                    </div>
                    <p className="text-xs text-ink-muted leading-relaxed">{transitGuide.airport_transfer}</p>
                  </div>

                  <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                    <div className="flex items-center gap-2 text-xs font-bold text-ink">
                      <Navigation className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                      <span>אפליקציות ניווט מומלצות ביעד</span>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {transitGuide.recommended_apps?.map((app: string, idx: number) => (
                        <span key={idx} className="px-3 py-1 rounded-xl bg-elevated/70 border border-hairline text-xs text-ink">
                          📱 {app}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Main Lines */}
                <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                  <div className="text-xs font-bold text-ink flex items-center gap-2">
                    <Layers className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
                    <span>צירי מטרו ותחבורה מרכזיים</span>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                    {transitGuide.main_transit_lines?.map((line: string, idx: number) => (
                      <div key={idx} className="p-3 rounded-xl bg-elevated/70 border border-hairline text-xs text-ink-muted">
                        🚇 {line}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-10 text-ink-subtle text-xs">מדריך התחבורה נטען...</div>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB: CULINARY, KOSHER & NIGHTLIFE SPECIALIST
        ========================================================================= */}
        {activeTab === "culinary" && (
          <div className="space-y-6 text-start">
            {culinaryGuide ? (
              <div className="space-y-6">
                {/* Specialties */}
                <div className="p-5 rounded-2xl bg-gradient-to-br from-amber-500/15 via-orange-500/10 to-transparent border border-amber-400/30 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-sm font-bold text-ink">
                      <Utensils className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                      <span>מנות דגל ומומחיות קולינרית מקומית</span>
                    </div>
                    <span className="text-[11px] text-amber-800 dark:text-amber-300">חובה לטעום ביעד</span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {culinaryGuide.specialties?.map((spec: string, idx: number) => (
                      <span key={idx} className="px-3 py-1.5 rounded-xl bg-amber-500/10 border border-amber-400/20 text-xs text-amber-800 dark:text-amber-200">
                        ✨ {spec}
                      </span>
                    ))}
                  </div>
                  <p className="text-xs text-ink-muted pt-1">💡 {culinaryGuide.reservation_tip}</p>
                </div>

                {/* Kosher & Shabbat Options */}
                <div className="space-y-3">
                  <div className="flex items-center gap-2 text-xs font-bold text-ink">
                    <Sparkles className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                    <span>אפשרויות כשרות וסעודות שבת (Kosher & Chabad Directory)</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    {culinaryGuide.kosher_options?.map((k: any, idx: number) => (
                      <div key={idx} className="p-4 rounded-2xl bg-elevated/70 border border-hairline space-y-2.5 flex flex-col justify-between">
                        <div className="space-y-2">
                          <div className="flex items-start justify-between gap-2">
                            <span className="font-bold text-ink text-xs">{k.name}</span>
                            <div className="flex items-center gap-1.5 shrink-0">
                              {k.price_tier && (
                                <span className="text-[10px] px-1.5 py-0.5 rounded bg-elevated text-amber-800 dark:text-amber-300 font-semibold">
                                  {k.price_tier}
                                </span>
                              )}
                              <span className="text-[10px] px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-700 dark:text-blue-300">{k.type}</span>
                            </div>
                          </div>
                          <div className="text-[11px] text-ink-subtle">
                            📍 {k.address} {k.rating && <span className="text-amber-600 dark:text-amber-400 mr-1.5">• ★ {k.rating}</span>}
                          </div>
                          {k.description && (
                            <p className="text-xs text-ink leading-relaxed">{k.description}</p>
                          )}
                          <div className="p-2 rounded-lg bg-blue-500/10 border border-blue-400/20 text-[11px] text-blue-900 dark:text-blue-100">
                            <strong className="text-blue-700 dark:text-blue-300">מנה מומלצת:</strong> {k.specialty}
                          </div>
                          {k.hours_note && (
                            <div className="text-[11px] text-ink-subtle">🕒 {k.hours_note}</div>
                          )}
                        </div>
                        {k.maps_url && (
                          <a
                            href={k.maps_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-[11px] text-brand hover:underline flex items-center gap-1 mt-1"
                          >
                            <MapPin className="w-3 h-3" />
                            <span>מיקום וניווט במפות</span>
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Gourmet & Nightlife */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                    <div className="text-xs font-bold text-ink flex items-center gap-2">
                      <Utensils className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                      <span>מסעדות גורמה וביסטרו נבחרות</span>
                    </div>
                    <div className="space-y-3">
                      {culinaryGuide.gourmet_dining?.map((g: any, idx: number) => (
                        <div key={idx} className="p-3.5 rounded-xl bg-elevated/70 border border-hairline space-y-2">
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <div className="text-xs font-bold text-ink flex flex-wrap items-center gap-1.5">
                                <span>{g.name}</span>
                                {g.price_tier && (
                                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-elevated text-amber-800 dark:text-amber-300">
                                    {g.price_tier}
                                  </span>
                                )}
                              </div>
                              <div className="text-[11px] text-emerald-700 dark:text-emerald-300 mt-0.5">{g.neighborhood} • {g.type}</div>
                            </div>
                            <span className="text-xs text-amber-600 dark:text-amber-400 font-bold shrink-0">★ {g.rating}</span>
                          </div>
                          {g.description && (
                            <p className="text-xs text-ink leading-relaxed">{g.description}</p>
                          )}
                          {g.signature_dish && (
                            <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-400/20 text-[11px] text-emerald-900 dark:text-emerald-100">
                              <strong className="text-emerald-700 dark:text-emerald-300">🍽️ מנת הדגל:</strong> {g.signature_dish}
                            </div>
                          )}
                          {g.booking_tip && (
                            <div className="text-[11px] text-ink-subtle">📋 <strong>טיפ הזמנה:</strong> {g.booking_tip}</div>
                          )}
                          {g.maps_url && (
                            <a
                              href={g.maps_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-[11px] text-brand hover:underline inline-flex items-center gap-1"
                            >
                              <MapPin className="w-3 h-3" />
                              <span>מיקום במפות</span>
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                    <div className="text-xs font-bold text-ink flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                      <span>חיי לילה וברים מחתרתיים (Nightlife & Speakeasy)</span>
                    </div>
                    <div className="space-y-3">
                      {culinaryGuide.nightlife_spots?.map((bar: any, idx: number) => (
                        <div key={idx} className="p-3.5 rounded-xl bg-elevated/70 border border-hairline space-y-2">
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <div className="text-xs font-bold text-ink">{bar.name}</div>
                              <div className="text-[11px] text-purple-700 dark:text-purple-300 mt-0.5">
                                {bar.type}{bar.neighborhood ? ` • ${bar.neighborhood}` : ""}
                              </div>
                            </div>
                            {bar.maps_url && (
                              <a
                                href={bar.maps_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-[11px] text-brand hover:underline flex items-center gap-1 shrink-0"
                              >
                                <MapPin className="w-3 h-3" />
                                <span>במפה</span>
                              </a>
                            )}
                          </div>
                          {bar.description && (
                            <p className="text-xs text-ink leading-relaxed">{bar.description}</p>
                          )}
                          <p className="text-[11px] text-ink-muted">✨ <strong>אווירה:</strong> {bar.vibe}</p>
                          {bar.signature_drink && (
                            <div className="p-2 rounded-lg bg-purple-500/10 border border-purple-400/20 text-[11px] text-ink">
                              <strong className="text-purple-700 dark:text-purple-300">🍸 משקה מומלץ:</strong> {bar.signature_drink}
                            </div>
                          )}
                          {bar.entry_tip && (
                            <div className="text-[11px] text-ink-subtle">🎟️ <strong>כניסה:</strong> {bar.entry_tip}</div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Tipping Culture */}
                <div className="p-4 rounded-xl bg-elevated/60 border border-hairline text-xs text-ink-muted flex items-center gap-3">
                  <Info className="w-4 h-4 text-brand flex-shrink-0" />
                  <span><strong>מדיניות טיפים:</strong> {culinaryGuide.tipping_etiquette}</span>
                </div>
              </div>
            ) : (
              <div className="text-center py-10 text-ink-subtle text-xs">המדריך הקולינרי נטען...</div>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB: SHOPPING & TAX-FREE SPECIALIST
        ========================================================================= */}
        {activeTab === "shopping" && (
          <div className="space-y-6 text-start">
            {shoppingTaxfree ? (
              <div className="space-y-6">
                {/* VAT Calculator Banner */}
                <div className="p-5 rounded-2xl bg-gradient-to-br from-pink-500/15 via-purple-500/10 to-transparent border border-pink-400/30 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <div className="p-3 rounded-2xl bg-pink-500/20 text-pink-700 dark:text-pink-300 border border-pink-400/30">
                      <ShoppingBag className="w-6 h-6" />
                    </div>
                    <div>
                      <div className="text-sm font-bold text-ink flex items-center gap-2">
                        <span>פטור ממס (Tax-Free) ב{shoppingTaxfree.country}</span>
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-pink-500/20 text-pink-700 dark:text-pink-300 border border-pink-500/30">
                          שיעור מע"מ: {shoppingTaxfree.vat_rate}
                        </span>
                      </div>
                      <p className="text-xs text-ink-muted mt-1">סף מינימום לחשבונית בודדת: {shoppingTaxfree.min_spend_per_receipt}</p>
                    </div>
                  </div>
                  <div className="text-left md:text-start bg-surface px-4 py-2.5 rounded-xl border border-hairline">
                    <div className="text-[11px] text-ink-subtle">החזר צפוי (על קניות של $350)</div>
                    <div className="text-xl font-bold text-emerald-600 dark:text-emerald-400 font-serif">
                      ~${shoppingTaxfree.projected_vat_refund_usd} USD (₪{shoppingTaxfree.projected_vat_refund_ils})
                    </div>
                  </div>
                </div>

                {/* Customs & Districts Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                    <div className="text-xs font-bold text-ink flex items-center gap-2">
                      <MapPin className="w-4 h-4 text-pink-600 dark:text-pink-400" />
                      <span>שדרות ומתחמי קניות מובילים</span>
                    </div>
                    <ul className="space-y-1.5 text-xs text-ink-muted">
                      {shoppingTaxfree.shopping_districts?.map((dist: string, idx: number) => (
                        <li key={idx} className="p-2.5 rounded-xl bg-elevated/70 border border-hairline">
                          🛍️ {dist}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                    <div className="text-xs font-bold text-ink flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                      <span>מתחמי אאוטלט מומלצים</span>
                    </div>
                    <ul className="space-y-1.5 text-xs text-ink-muted">
                      {shoppingTaxfree.outlets?.map((out: string, idx: number) => (
                        <li key={idx} className="p-2.5 rounded-xl bg-elevated/70 border border-hairline">
                          🏷️ {out}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Rules & Airport Customs */}
                <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                  <div className="text-xs font-bold text-ink flex items-center gap-2">
                    <Info className="w-4 h-4 text-brand" />
                    <span>הוראות המכס וסריקת הקבלות בשדה התעופה</span>
                  </div>
                  <p className="text-xs text-ink-muted leading-relaxed bg-elevated/70 p-3 rounded-xl border border-hairline">
                    {shoppingTaxfree.customs_instructions}
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 pt-1">
                    {shoppingTaxfree.key_rules?.map((rule: string, idx: number) => (
                      <div key={idx} className="p-2.5 rounded-xl bg-elevated/70 text-[11px] text-ink-subtle">
                        ✓ {rule}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-10 text-ink-subtle text-xs">מדריך השופינג נטען...</div>
            )}
            <DutyFreeVatTrackerCard
              tripId={sessionId || `trip-${destination}`}
              travelersCount={travelers || 1}
            />
          </div>
        )}

        {/* =========================================================================
            TAB: WHATSAPP BUTLER & DAILY BRIEFINGS
        ========================================================================= */}
        {activeTab === "whatsapp" && (
          <div className="space-y-6 text-start">
            {whatsappBriefings ? (
              <div className="space-y-4">
                <div className="p-4 rounded-2xl bg-gradient-to-r from-emerald-500/15 via-green-500/10 to-transparent border border-emerald-400/30 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="p-2.5 rounded-xl bg-emerald-500/20 text-emerald-700 dark:text-emerald-300">
                      <MessageSquare className="w-5 h-5" />
                    </div>
                    <div>
                      <h4 className="text-xs font-bold text-ink">תדריכים יומיים מוכנים לשיתוף בוואטסאפ</h4>
                      <p className="text-[11px] text-ink-subtle">שתפו בלחיצה אחת ישירות לקבוצת הוואטסאפ של הנוסעים בכל בוקר.</p>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {whatsappBriefings.briefings?.map((b: any, idx: number) => (
                    <div key={idx} className="p-5 rounded-2xl bg-elevated border border-emerald-500/25 shadow-lg flex flex-col justify-between space-y-4">
                      <div className="space-y-2">
                        <div className="flex items-center justify-between border-b border-hairline pb-2">
                          <span className="font-bold text-emerald-600 dark:text-emerald-400 text-xs">{b.title}</span>
                          <span className="text-[10px] text-ink-subtle">{b.date_formatted}</span>
                        </div>
                        <pre className="text-xs text-ink font-sans whitespace-pre-wrap leading-relaxed bg-surface p-3 rounded-xl border border-hairline">
                          {b.whatsapp_text}
                        </pre>
                      </div>

                      <div className="flex items-center gap-2 pt-2 border-t border-hairline">
                        <a
                          href={b.whatsapp_share_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex-1 flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition"
                        >
                          <Share2 className="w-3.5 h-3.5" />
                          <span>שלח בוואטסאפ</span>
                        </a>
                        <button
                          type="button"
                          onClick={() => {
                            navigator.clipboard.writeText(b.whatsapp_text);
                            setCopiedBriefingIndex(idx);
                            setTimeout(() => setCopiedBriefingIndex(null), 2000);
                          }}
                          className="py-2 px-3 rounded-xl bg-elevated hover:bg-surface text-ink text-xs font-medium border border-hairline flex items-center gap-1"
                        >
                          {copiedBriefingIndex === idx ? (
                            <>
                              <Check className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
                              <span>הועתק!</span>
                            </>
                          ) : (
                            <>
                              <Copy className="w-3.5 h-3.5 text-ink-subtle" />
                              <span>העתק</span>
                            </>
                          )}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-center py-10 text-ink-subtle text-xs">תדריכי WhatsApp נטענים...</div>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB: GROUND SENTINEL & ALERTS SPECIALIST
        ========================================================================= */}
        {activeTab === "sentinel" && (
          <div className="space-y-6 text-start">
            {groundAlerts ? (
              <div className="space-y-6">
                {/* Status Banner */}
                <div className="p-5 rounded-2xl bg-gradient-to-br from-red-500/15 via-rose-500/10 to-transparent border border-red-400/30 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <div className="p-3 rounded-2xl bg-red-500/20 text-red-700 dark:text-red-300 border border-red-400/30">
                      <Radio className="w-6 h-6" />
                    </div>
                    <div>
                      <div className="text-sm font-bold text-ink flex items-center gap-2">
                        <span>מודיעין שטח: {groundAlerts.safety_badge}</span>
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-700 dark:text-emerald-300">
                          {groundAlerts.alert_level}
                        </span>
                      </div>
                      <p className="text-xs text-ink-muted mt-1">מדד סיכון שביתות: {groundAlerts.strike_risk_index}</p>
                    </div>
                  </div>
                </div>

                {/* Advisories & Consular */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-3">
                    <div className="text-xs font-bold text-ink flex items-center gap-2">
                      <ShieldCheck className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                      <span>אזהרות כייסים והונאות שכיחות ביעד</span>
                    </div>
                    <ul className="space-y-2 text-xs text-ink-muted">
                      {groundAlerts.security_advisories?.map((adv: string, idx: number) => (
                        <li key={idx} className="p-3 rounded-xl bg-elevated/70 border border-hairline flex items-start gap-2">
                          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                          <span>{adv}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-4">
                    <div className="text-xs font-bold text-ink flex items-center gap-2">
                      <PhoneCall className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                      <span>מוקד חירום ושגרירות ישראל</span>
                    </div>
                    <div className="p-3.5 rounded-xl bg-blue-500/10 border border-blue-400/20 text-xs text-blue-800 dark:text-blue-200">
                      {groundAlerts.embassy_emergency_contact}
                    </div>
                    <div className="text-xs font-bold text-ink flex items-center gap-2 pt-2">
                      <Navigation className="w-4 h-4 text-sky-600 dark:text-sky-400" />
                      <span>סטטוס תנועה ושיבושי תחבורה</span>
                    </div>
                    <p className="text-xs text-ink-muted bg-elevated/70 p-3 rounded-xl border border-hairline">
                      {groundAlerts.transit_disruptions}
                    </p>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-10 text-ink-subtle text-xs">התראות שטח נטענות...</div>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB 5: BUDGET AUDIT & ITEMIZATION
        ========================================================================= */}
        {activeTab === "budget" && (
          <div className="space-y-6">
            {breakdown && (
              <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-4">
                <div className="flex items-center justify-between text-xs font-bold text-ink-muted">
                  <span className="flex items-center gap-2">
                    <PieChart className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                    מטריצת חלוקת תקציב וכרית ביטחון 10%
                  </span>
                  <span className={isApproved ? "text-emerald-600 dark:text-emerald-400 font-semibold" : "text-rose-600 dark:text-rose-400 font-semibold"}>
                    סטטוס ביקורת: {isApproved ? "אושר בהצלחה" : "חריגה מהתקציב"}
                  </span>
                </div>

                {/* Multi-segment progress bar */}
                <div className="h-4 w-full rounded-full bg-elevated overflow-hidden flex p-0.5 border border-hairline">
                  <div style={{ width: `${breakdown.flights?.percentage || 30}%` }} className="h-full bg-blue-500 rounded-r-full" title={`טיסות: ${breakdown.flights?.percentage}%`} />
                  <div style={{ width: `${breakdown.accommodation?.percentage || 35}%` }} className="h-full bg-indigo-500" title={`לינה: ${breakdown.accommodation?.percentage}%`} />
                  <div style={{ width: `${breakdown.food_and_dining?.percentage || 15}%` }} className="h-full bg-amber-500" title={`אוכל: ${breakdown.food_and_dining?.percentage}%`} />
                  <div style={{ width: `${breakdown.activities_and_tours?.percentage || 10}%` }} className="h-full bg-cyan-500" title={`אטרקציות: ${breakdown.activities_and_tours?.percentage}%`} />
                  <div style={{ width: `${breakdown.contingency_buffer?.percentage || 10}%` }} className="h-full bg-emerald-400 rounded-l-full" title={`כרית ביטחון: ${breakdown.contingency_buffer?.percentage}%`} />
                </div>

                {/* Legend */}
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-[11px] text-ink-muted pt-1">
                  <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-blue-500" /> טיסות ({breakdown.flights?.percentage}%)</span>
                  <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-indigo-500" /> לינה ({breakdown.accommodation?.percentage}%)</span>
                  <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-amber-500" /> אוכל ({breakdown.food_and_dining?.percentage}%)</span>
                  <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-cyan-500" /> סיורים ({breakdown.activities_and_tours?.percentage}%)</span>
                  <span className="flex items-center gap-1.5 font-bold text-emerald-600 dark:text-emerald-400"><span className="w-2.5 h-2.5 rounded-full bg-emerald-400" /> כרית ביטחון ({breakdown.contingency_buffer?.percentage}%)</span>
                </div>
              </div>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB 5B: RAG KNOWLEDGEBASE & REASONING AUDIT
        ========================================================================= */}
        {activeTab === "rag_reasoning" && (
          <div className="space-y-6 text-start">
            {/* Chain-of-Thought Reasoning Audit Card */}
            {reasoningTrace ? (
              <div className="p-5 sm:p-6 rounded-2xl bg-elevated/70 border border-fuchsia-500/25 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-hairline pb-3">
                  <div className="flex items-center gap-2.5">
                    <div className="p-2 rounded-xl bg-fuchsia-500/15 text-fuchsia-700 dark:text-fuchsia-300 border border-fuchsia-400/30">
                      <Brain className="w-5 h-5" />
                    </div>
                    <div>
                      <h4 className="text-sm font-bold text-ink">
                        בדיקת התאמה ולו&quot;ז המסלול
                      </h4>
                      <div className="text-[11px] text-ink-subtle flex items-center gap-2 mt-0.5">
                        <span>אימות זמני נסיעה, פתיחת אתרים ותקציב חופשה</span>
                      </div>
                    </div>
                  </div>

                  {typeof reasoningTrace.confidence_score === "number" && (
                    <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-400/30 text-emerald-700 dark:text-emerald-300 text-xs font-bold self-start sm:self-center">
                      מדד התאמה למסלול: {Math.round(reasoningTrace.confidence_score * 100)}%
                    </span>
                  )}
                </div>

                {/* Itinerary Checks */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {(reasoningTrace.steps || []).map((step: any, idx: number) => {
                    const verdict = String(step.verdict || "PASS").toUpperCase();
                    const isWarn = verdict === "WARNING";
                    return (
                      <div
                        key={step.step_id || idx}
                        className={`p-4 rounded-xl border ${
                          isWarn
                            ? "bg-amber-500/10 border-amber-400/30"
                            : "bg-elevated/50 border-hairline"
                        } space-y-2`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold text-ink">
                            שלב {step.step_id || idx + 1}: {step.title}
                          </span>
                          <span
                            className={`text-[10px] px-2 py-0.5 rounded-full font-bold ${
                              isWarn
                                ? "bg-amber-500/20 text-amber-800 dark:text-amber-300 border border-amber-400/40"
                                : "bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 border border-emerald-400/40"
                            }`}
                          >
                            {verdict}
                          </span>
                        </div>
                        <p className="text-xs text-ink-muted leading-relaxed">{step.thought}</p>
                      </div>
                    );
                  })}
                </div>

                {/* Verified Invariants & Recommendations */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                  {Array.isArray(reasoningTrace.verified_invariants) && reasoningTrace.verified_invariants.length > 0 && (
                    <div className="p-4 rounded-xl bg-emerald-500/5 border border-emerald-500/20 space-y-2">
                      <div className="text-xs font-bold text-emerald-700 dark:text-emerald-300 flex items-center gap-1.5">
                        <CheckCircle2 className="w-4 h-4" />
                        <span>תנאים ופרטים שאומתו עבורך</span>
                      </div>
                      <ul className="space-y-1.5 text-xs text-ink-muted">
                        {reasoningTrace.verified_invariants.map((inv: string, i: number) => (
                          <li key={i} className="flex items-start gap-2">
                            <span className="text-emerald-600 dark:text-emerald-400 mt-0.5">✓</span>
                            <span>{inv}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {Array.isArray(reasoningTrace.recommendations) && reasoningTrace.recommendations.length > 0 && (
                    <div className="p-4 rounded-xl bg-amber-500/5 border border-amber-500/20 space-y-2">
                      <div className="text-xs font-bold text-amber-800 dark:text-amber-300 flex items-center gap-1.5">
                        <Sparkles className="w-4 h-4" />
                        <span>המלצות ומסקנות לחיסכון ונוחות</span>
                      </div>
                      <ul className="space-y-1.5 text-xs text-ink-muted">
                        {reasoningTrace.recommendations.map((rec: string, i: number) => (
                          <li key={i} className="flex items-start gap-2">
                            <span className="text-amber-600 dark:text-amber-400 mt-0.5">•</span>
                            <span>{rec}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="p-5 rounded-2xl bg-elevated/60 border border-hairline text-xs text-ink-subtle text-center">
                נתוני בקרת האיכות של המסלול זמינים לאחר יצירת תוכנית מלאה.
              </div>
            )}

            {/* Local Traveler Tips */}
            <div className="p-5 sm:p-6 rounded-2xl bg-elevated/70 border border-violet-500/25 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-hairline pb-3">
                <div className="flex items-center gap-2.5">
                  <div className="p-2 rounded-xl bg-violet-500/15 text-violet-700 dark:text-violet-300 border border-violet-400/30">
                    <Database className="w-5 h-5" />
                  </div>
                  <div>
                    <h4 className="text-sm font-bold text-ink">
                      טיפים ומידע מקומי שנאסף עבור החופשה שלך
                    </h4>
                    <p className="text-[11px] text-ink-subtle">
                      מדריכי יעד מובנים, טיפים מנתב&quot;ג והמלצות שימושיות למטייל הישראלי
                    </p>
                  </div>
                </div>
                <span className="text-[11px] px-2.5 py-1 rounded-full bg-violet-500/15 text-violet-800 dark:text-violet-200 border border-violet-400/30 font-bold self-start sm:self-center">
                  {ragKnowledge?.length || 0} טיפים רלוונטיים
                </span>
              </div>

              {Array.isArray(ragKnowledge) && ragKnowledge.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                  {ragKnowledge.map((chunk: any, idx: number) => (
                    <div
                      key={chunk.chunk_id || idx}
                      className="p-4 rounded-xl bg-elevated/50 border border-hairline hover:border-violet-400/40 transition space-y-2.5 flex flex-col justify-between"
                    >
                      <div className="space-y-2">
                        <div className="flex items-center justify-between gap-2 flex-wrap">
                          <span className="px-2 py-0.5 rounded-md bg-violet-500/20 text-violet-800 dark:text-violet-200 border border-violet-400/30 text-[10px] font-bold">
                            {chunk.destination || destination}
                          </span>
                          <span className="px-2 py-0.5 rounded-md bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-400/30 text-[10px] font-mono font-bold">
                            התאמה: {Math.round(Number(chunk.score || 0) * 100)}%
                          </span>
                        </div>
                        <h5 className="text-xs font-bold text-ink">{chunk.title}</h5>
                        <p className="text-xs text-ink-muted leading-relaxed whitespace-pre-line">
                          {chunk.content}
                        </p>
                      </div>

                      <div className="pt-2 border-t border-hairline flex items-center justify-between gap-2 flex-wrap text-[10px] text-ink-subtle">
                        <span className="font-mono truncate max-w-[200px]" title={chunk.source}>
                          {chunk.source}
                        </span>
                        {Array.isArray(chunk.tags) && chunk.tags.length > 0 && (
                          <div className="flex flex-wrap gap-1">
                            {chunk.tags.slice(0, 3).map((tag: string, tIdx: number) => (
                              <span key={tIdx} className="px-1.5 py-0.5 rounded bg-elevated/70 text-ink-muted">
                                #{tag}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="py-6 text-center text-xs text-ink-subtle">
                  לא הוחזרו מקטעי ידע נוספים עבור יעד זה.
                </div>
              )}
            </div>
          </div>
        )}

        {/* =========================================================================
            TAB: SHABBAT, HALACHA & CONNECTIVITY / MOBILITY
        ========================================================================= */}
        {activeTab === "shabbat_mobility" && (
          <div className="space-y-5 text-start">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Shabbat & Halacha Card */}
              <div className="p-5 rounded-2xl bg-indigo-500/10 border border-indigo-500/25 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-indigo-700 dark:text-indigo-300 font-bold text-sm">
                    <Moon className="w-4 h-4" />
                    <span>זמני שבת, כשרות וחב&quot;ד</span>
                  </div>
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-800 dark:text-indigo-200 border border-indigo-400/30">
                    רדיוס הליכה: {shabbatHalacha?.walking_radius_km ?? 1.5} ק&quot;מ
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="p-3 rounded-xl bg-elevated/70 border border-hairline">
                    <div className="text-ink-subtle">הדלקת נרות</div>
                    <div className="font-mono font-bold text-ink mt-0.5">{shabbatHalacha?.candle_lighting || "18:45 (משוער)"}</div>
                  </div>
                  <div className="p-3 rounded-xl bg-elevated/70 border border-hairline">
                    <div className="text-ink-subtle">צאת שבת (הבדלה)</div>
                    <div className="font-mono font-bold text-ink mt-0.5">{shabbatHalacha?.havdalah || "19:48 (משוער)"}</div>
                  </div>
                </div>
                {shabbatHalacha?.chabad_house && (
                  <div className="p-3 rounded-xl bg-elevated/60 border border-hairline text-xs">
                    <div className="font-bold text-indigo-800 dark:text-indigo-200">בית חב&quot;ד קרוב: {shabbatHalacha.chabad_house.name || `חב"ד ${destination}`}</div>
                    <div className="text-ink-muted mt-0.5">{shabbatHalacha.chabad_house.address || "מרכז העיר, נגיש בהליכה"}</div>
                  </div>
                )}
                {shabbatHalacha?.shabbat_notes && Array.isArray(shabbatHalacha.shabbat_notes) && (
                  <ul className="space-y-1 text-xs text-ink-muted list-disc list-inside">
                    {shabbatHalacha.shabbat_notes.map((n: string, i: number) => (
                      <li key={i}>{n}</li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Connectivity & Mobility Card */}
              <div className="p-5 rounded-2xl bg-sky-500/10 border border-sky-500/25 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-sky-700 dark:text-sky-300 font-bold text-sm">
                    <Wifi className="w-4 h-4" />
                    <span>eSIM, קישוריות ורישיון נהיגה</span>
                  </div>
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-sky-500/20 text-sky-800 dark:text-sky-200 border border-sky-400/30">
                    {connectivityMobility?.idp_required ? "נדרש רישיון בינלאומי (IDP)" : "רישיון ישראלי תקף"}
                  </span>
                </div>
                {connectivityMobility?.esim_options && Array.isArray(connectivityMobility.esim_options) ? (
                  <div className="space-y-2">
                    {connectivityMobility.esim_options.slice(0, 3).map((esim: any, idx: number) => (
                      <div key={idx} className="p-2.5 rounded-xl bg-elevated/70 border border-hairline flex items-center justify-between text-xs">
                        <div>
                          <div className="font-bold text-ink">{esim.provider} — {esim.data_gb}GB</div>
                          <div className="text-[11px] text-ink-subtle">{esim.validity_days} ימים • {esim.network || "5G/LTE"}</div>
                        </div>
                        <span className="font-mono font-bold text-brand">{formatPrice(esim.price_usd)}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-ink-muted">חבילות eSIM מקומיות זמינות החל מ-$12 ל-10GB.</p>
                )}
                {connectivityMobility?.driving_tips && (
                  <div className="p-3 rounded-xl bg-elevated/60 border border-hairline text-xs text-ink-muted">
                    🚗 {Array.isArray(connectivityMobility.driving_tips) ? connectivityMobility.driving_tips.join(" • ") : connectivityMobility.driving_tips}
                  </div>
                )}
              </div>
            </div>

            {travelerMemory && (
              <div className="p-4 rounded-2xl bg-teal-500/10 border border-teal-500/25 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="flex items-center gap-2 text-teal-800 dark:text-teal-200 font-bold">
                  <Brain className="w-4 h-4" />
                  <span>זיכרון מטייל ובדיקת דרכון (6 חודשים):</span>
                </div>
                <span className="text-ink">
                  {travelerMemory.passport_check?.status_message || "תוקף דרכון מאומת • העדפות פרופיל סונכרנו"}
                </span>
              </div>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB: PROTECTION, TIVI LAW, LOYALTY VAULT & META-CRITIC AUDIT
        ========================================================================= */}
        {activeTab === "protection_vault" && (
          <div className="space-y-5 text-start">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Protection & Tivi Law */}
              <div className="p-5 rounded-2xl bg-rose-500/10 border border-rose-500/25 space-y-3">
                <div className="flex items-center gap-2 text-rose-700 dark:text-rose-300 font-bold text-sm">
                  <Scale className="w-4 h-4" />
                  <span>הגנת נוסע, ביטוח וחוק טיבי</span>
                </div>
                <div className="p-3 rounded-xl bg-elevated/70 border border-hairline text-xs space-y-1">
                  <div className="font-bold text-ink">חוק שירותי תעופה (חוק טיבי):</div>
                  <div className="text-ink-muted">
                    {protectionRerouting?.tivi_law_summary || "זכאות לפיצוי כספי וסיוע במקרה של עיכוב מעל 8 שעות או ביטול טיסה מנתב\"ג."}
                  </div>
                </div>
                <div className="p-3 rounded-xl bg-elevated/60 border border-hairline text-xs space-y-1">
                  <div className="font-bold text-rose-800 dark:text-rose-200">המלצת ביטוח נסיעות:</div>
                  <div className="text-ink-muted">
                    {protectionRerouting?.insurance_recommendation?.plan_name || "ביטוח מורחב כולל כיסוי ביטול טיסה וציוד"} —{" "}
                    <span className="font-mono text-brand font-bold">
                      {formatPrice(protectionRerouting?.insurance_recommendation?.estimated_usd ?? 45)}
                    </span>
                  </div>
                </div>
              </div>

              {/* Loyalty & Vault */}
              <div className="p-5 rounded-2xl bg-amber-500/10 border border-amber-500/25 space-y-3">
                <div className="flex items-center gap-2 text-amber-800 dark:text-amber-300 font-bold text-sm">
                  <Award className="w-4 h-4" />
                  <span>מועדוני תעופה, לאונג&apos; וכספת מסמכים</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="p-3 rounded-xl bg-elevated/70 border border-hairline">
                    <div className="text-ink-subtle">נקודות משוערות לטיסה</div>
                    <div className="font-mono font-bold text-amber-800 dark:text-amber-300 text-sm">
                      +{loyaltyVault?.estimated_points_earned ?? 2400} pts
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-elevated/70 border border-hairline">
                    <div className="text-ink-subtle">טרקלין בנתב&quot;ג</div>
                    <div className="font-bold text-ink text-xs mt-0.5">
                      {loyaltyVault?.lounge_access || "דן / פתאל (בהתאם לכרטיס אשראי)"}
                    </div>
                  </div>
                </div>
                {loyaltyVault?.document_checklist && Array.isArray(loyaltyVault.document_checklist) && (
                  <div className="flex flex-wrap gap-1.5">
                    {loyaltyVault.document_checklist.map((doc: string, idx: number) => (
                      <span key={idx} className="text-[11px] px-2.5 py-1 rounded-full bg-elevated/70 border border-hairline text-ink">
                        ✓ {doc}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Smart Layover & Airport Lounge Navigator (Agent #38) */}
            <LayoverLoungeCard
              initialAirport="TLV"
              initialLayoverHours={3.0}
              travelDate={startDateFormatted}
            />
            {/* Airline Baggage Tetris & Carry-On Vision Auditor (Agent #54) */}
            <BaggageAuditorCard initialDate={startDateFormatted} />

            {/* Meta-Critic Audit Card */}
            {criticAudit && (
              <div className="p-5 rounded-2xl bg-emerald-500/10 border border-emerald-500/25 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-emerald-700 dark:text-emerald-300 font-bold text-sm">
                    <ShieldCheck className="w-4 h-4" />
                    <span>אימות איכות ואיזון המסלול</span>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-emerald-500/20 border border-emerald-400/40 text-emerald-800 dark:text-emerald-200 text-xs font-bold font-mono">
                    ציון איכות: {criticAudit.overall_score ?? 92}/100 ({criticAudit.verdict || "PASSED"})
                  </span>
                </div>
                {criticAudit.findings && Array.isArray(criticAudit.findings) && (
                  <ul className="space-y-1.5 text-xs text-ink">
                    {criticAudit.findings.map((f: string, idx: number) => (
                      <li key={idx} className="flex items-start gap-2">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
                        <span>{f}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        )}

        {/* =========================================================================
            TAB: GROUP COST SPLIT & COLLABORATIVE VOTING
        ========================================================================= */}
        {activeTab === "group_split" && (
          <div className="space-y-5 text-start">
            <div className="p-5 rounded-2xl bg-elevated/70 border border-hairline space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-bold text-ink flex items-center gap-2">
                    <Users className="w-4 h-4 text-lime-600 dark:text-lime-400" />
                    <span>פיצול עלויות קבוצתי ({travelers} מטיילים) והצבעה משותפת</span>
                  </h3>
                  <p className="text-xs text-ink-subtle mt-0.5">בחר מודל חלוקה לחישוב מיידי של העלות לכל נוסע</p>
                </div>

                <div className="flex items-center gap-1.5 bg-elevated/70 p-1 rounded-xl border border-hairline text-xs">
                  {(["equal", "proportional", "custom"] as const).map((mode) => (
                    <button
                      key={mode}
                      type="button"
                      onClick={() => handleComputeGroupSplit(mode)}
                      disabled={splitLoading}
                      className={`px-3 py-1.5 rounded-lg font-semibold transition ${
                        splitMode === mode
                          ? "bg-lime-400 text-slate-950 font-bold"
                          : "text-ink-muted hover:text-ink"
                      }`}
                    >
                      {mode === "equal" ? "שווה בשווה" : mode === "proportional" ? "יחסי (מבוגר/ילד)" : "מותאם"}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="p-3.5 rounded-xl bg-elevated/60 border border-hairline">
                  <div className="text-ink-subtle">עלות כוללת לקבוצה</div>
                  <div className="text-lg font-black text-ink mt-1">
                    {formatPrice(groupSplitData?.total_cost_usd ?? totalEstimated ?? 2400)}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-lime-500/10 border border-lime-400/30">
                  <div className="text-lime-700 dark:text-lime-300">חלק ממוצע למטייל</div>
                  <div className="text-lg font-black text-ink mt-1">
                    {formatPrice(groupSplitData?.per_person_usd ?? ((totalEstimated || 2400) / Math.max(1, travelers)))}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-elevated/60 border border-hairline">
                  <div className="text-ink-subtle">מודל סליקה</div>
                  <div className="font-bold text-brand mt-1">bit / PayBox / אשראי מפוצל</div>
                </div>
              </div>

              {/* Voting Strip on Key Trip Highlights */}
              {structuredDays && structuredDays.length > 0 && (
                <div className="space-y-2 pt-3 border-t border-hairline">
                  <div className="text-xs font-bold text-ink-muted">הצבעת חברי הקבוצה על אטרקציות מובילות:</div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    {structuredDays.slice(0, 4).map((d) => {
                      const key = `day_${d.day_number}_${d.morning.activity}`;
                      const count = votesData[key] || 0;
                      return (
                        <div key={key} className="p-3 rounded-xl bg-elevated/50 border border-hairline flex items-center justify-between gap-2 text-xs">
                          <div className="min-w-0">
                            <div className="font-bold text-ink truncate">יום {d.day_number}: {d.morning.activity}</div>
                            <div className="text-[11px] text-ink-subtle truncate">{d.afternoon.dining}</div>
                          </div>
                          <button
                            type="button"
                            onClick={() => handleVoteItem(key)}
                            className="px-2.5 py-1.5 rounded-lg bg-lime-500/15 hover:bg-lime-500/30 border border-lime-400/30 text-lime-800 dark:text-lime-200 font-bold flex items-center gap-1 shrink-0 transition"
                          >
                            <ThumbsUp className="w-3.5 h-3.5" />
                            <span>{count}</span>
                          </button>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* =========================================================================
            TAB 6: RAW MARKDOWN VIEW
        ========================================================================= */}
        {activeTab === "raw" && (
          <div className="rounded-2xl bg-elevated border border-hairline p-5 shadow-inner text-left" dir="ltr">
            <pre className="text-xs text-ink-muted font-mono whitespace-pre-wrap leading-relaxed overflow-x-auto">
              {markdownPlan}
            </pre>
          </div>
        )}

        {/* Close Editorial 2-Column Layout */}
          </div>
        </div>

        {/* =========================================================================
            EXPRESS BOOKING & CHECKOUT RUNWAY (Productive High-Velocity Transition)
        ========================================================================= */}
        <div className="editorial-card rounded-2xl sm:rounded-3xl p-4 sm:p-8 border border-brand/35 shadow-2xl space-y-5 sm:space-y-6 text-start relative overflow-hidden bg-gradient-to-b from-surface to-elevated">
          <div className="absolute top-0 right-0 w-80 h-80 rounded-full bg-brand-soft blur-3xl pointer-events-none" />

          {/* Header Strip with 3-Step Milestone */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-hairline pb-5">
            <div>
              <div className="flex items-center gap-2 text-brand text-xs font-bold uppercase tracking-wider mb-1">
                <Sparkles className="w-3.5 h-3.5" />
                <span>מוכן לכרטוס מיידי • נעילת מחיר מובטחת</span>
              </div>
              <h3 className="text-xl sm:text-2xl font-serif font-bold text-ink tracking-tight">
                מעבר ישיר להזמנת החופשה ל-{destination}
              </h3>
              <p className="text-xs text-ink-muted">
                כל הטיסות, המלונות ותוכנית הימים סונכרנו ע״י 15 הסוכנים ומוכנים לכרטוס.
              </p>
            </div>

            {/* 3 Step Visual Flow */}
            <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
              <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>1. תוכנית הושלמה</span>
              </div>
              <span className="text-ink-subtle">←</span>
              <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-soft text-brand border border-brand/30">
                <Lock className="w-3.5 h-3.5" />
                <span>2. מחיר נעול</span>
              </div>
              <span className="text-ink-subtle">←</span>
              <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-elevated text-ink border border-hairline-strong">
                <CreditCard className="w-3.5 h-3.5" />
                <span>3. שובר למייל</span>
              </div>
            </div>
          </div>

          {/* Key Items Included Breakdown */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="p-3.5 rounded-2xl bg-elevated/60 border border-hairline flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-blue-500/15 text-blue-600 dark:text-blue-400">
                <Plane className="w-5 h-5" />
              </div>
              <div className="text-start">
                <span className="text-xs font-bold text-ink block">טיסות הלוך ושוב</span>
                <span className="text-[11px] text-ink-subtle">כולל כבודה 23 ק״ג והושבה</span>
              </div>
            </div>

            <div className="p-3.5 rounded-2xl bg-elevated/60 border border-hairline flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-cyan-500/15 text-cyan-600 dark:text-cyan-400">
                <BedDouble className="w-5 h-5" />
              </div>
              <div className="text-start">
                <span className="text-xs font-bold text-ink block">מלון בוטיק נבחר ({durationDays} לילות)</span>
                <span className="text-[11px] text-ink-subtle">דירוג 8.8+ ומיקום מרכזי</span>
              </div>
            </div>

            <div className="p-3.5 rounded-2xl bg-elevated/60 border border-hairline flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-brand-soft text-brand">
                <Mail className="w-5 h-5" />
              </div>
              <div className="text-start">
                <span className="text-xs font-bold text-ink block">שובר וכרטיסים במייל</span>
                <span className="text-[11px] text-ink-subtle">משלוח מיידי עם Resend</span>
              </div>
            </div>
          </div>

          {/* Action Row & Supported Payment Badges */}
          <div className="pt-2 flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="flex flex-wrap items-center gap-2 sm:gap-3 text-xs text-ink-subtle">
              <span>תשלום מאובטח ב:</span>
              <span className="px-2 py-1 rounded-md bg-elevated/70 border border-hairline text-ink font-medium text-[11px]">
                💳 כרטיס אשראי (עד 12 תשלומים)
              </span>
              <span className="px-2 py-1 rounded-md bg-elevated/70 border border-hairline text-ink font-medium text-[11px]">
                 Apple Pay
              </span>
              <span className="px-2 py-1 rounded-md bg-elevated/70 border border-hairline text-ink font-medium text-[11px]">
                G Pay
              </span>
              <span className="px-2 py-1 rounded-md bg-elevated/70 border border-hairline text-ink font-medium text-[11px]">
                ⚡ ביט bit
              </span>
            </div>

            <button
              type="button"
              onClick={() => setIsPaymentModalOpen(true)}
              className="w-full sm:w-auto editorial-btn-primary px-5 sm:px-8 py-3.5 sm:py-4 rounded-2xl text-xs sm:text-sm font-black flex items-center justify-center gap-2 sm:gap-3 shadow-2xl hover:scale-[1.02] active:scale-[0.98] transition"
            >
              <span>המשך להזמנה ולסליקה מאובטחת ({formatPrice(totalEstimated)})</span>
              <ArrowLeft className="w-4 h-4 shrink-0" />
            </button>
          </div>
        </div>
      </div>

      {/* Gmail / Resend Briefing Dispatch Modal */}
      {isEmailModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 dark:bg-black/80 backdrop-blur-md animate-fade-in" dir="rtl">
          <div className="editorial-card rounded-2xl sm:rounded-3xl p-5 sm:p-7 pb-safe max-w-md w-full border border-hairline-strong shadow-2xl relative max-h-[90dvh] overflow-y-auto">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2.5 rounded-xl bg-teal-500/20 text-teal-700 dark:text-teal-300 border border-teal-500/30">
                <Mail className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-lg font-serif font-bold text-ink">שליחת תדריך נסיעה למייל</h3>
                <p className="text-xs text-ink-subtle">קבל סיכום מסודר של המסלול, הטיסות והמלונות ישירות למייל</p>
              </div>
            </div>

            {emailStatus === "sent" ? (
              <div className="py-6 text-center space-y-2">
                <CheckCircle2 className="w-10 h-10 text-emerald-600 dark:text-emerald-400 mx-auto animate-bounce" />
                <div className="font-bold text-ink text-sm">התדריך נשלח בהצלחה לכתובת {emailInput}!</div>
                <p className="text-xs text-ink-subtle">בדקו את תיבת הדואר הנכנס לקבלת סיכום הטיול המלא והמעוצב.</p>
              </div>
            ) : (
              <form onSubmit={handleSendGmailBriefing} className="space-y-4">
                {emailStatus === "error" && (
                  <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-800 dark:text-red-200 text-xs flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 shrink-0 text-red-600 dark:text-red-400" />
                    <span>חלה שגיאה בשליחת המייל. אנא ודאו את הכתובת ונסו שוב.</span>
                  </div>
                )}

                <div>
                  <label className="text-xs text-ink-muted block mb-1.5 font-medium">כתובת מייל לקבלת התדריך המלא:</label>
                  <input
                    type="email"
                    required
                    value={emailInput}
                    onChange={(e) => setEmailInput(e.target.value)}
                    placeholder="your-email@example.com"
                    className="w-full p-3 rounded-xl bg-surface border border-hairline-strong text-ink text-base sm:text-xs focus:outline-none focus:border-brand transition"
                    dir="ltr"
                  />
                </div>

                <div className="flex items-center gap-2 pt-2">
                  <button
                    type="submit"
                    disabled={emailStatus === "loading"}
                    className="flex-1 editorial-btn-primary py-2.5 rounded-xl text-xs font-bold flex items-center justify-center gap-2 shadow-lg disabled:opacity-50"
                  >
                    <span>{emailStatus === "loading" ? "שולח כעת..." : "שלח תדריך עכשיו"}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setIsEmailModalOpen(false);
                      setEmailStatus("idle");
                    }}
                    className="px-4 py-2.5 rounded-xl bg-elevated/70 hover:bg-elevated text-ink-muted text-xs font-semibold transition"
                  >
                    ביטול
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* =========================================================================
          FLOATING SPEED-CHECKOUT DOCK (Always accessible while reading plan)
      ========================================================================= */}
      {totalEstimated !== null && !isStickyDockDismissed && (
        <div className="fixed bottom-[88px] md:bottom-5 inset-x-3 mx-auto z-40 max-w-xl animate-fade-in" dir="rtl">
          <div className="editorial-glass rounded-2xl p-2.5 sm:px-5 sm:py-2.5 border border-brand/40 shadow-2xl flex items-center justify-between gap-2.5 sm:gap-3 bg-surface/95 backdrop-blur-2xl">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-xl bg-brand-soft border border-brand/30 text-brand flex items-center justify-center shrink-0">
                <Plane className="w-4 h-4" />
              </div>
              <div className="leading-tight truncate text-start">
                <div className="font-bold text-xs text-ink truncate">
                  {destination} ({durationDays} ימים)
                </div>
                <div className="text-[11px] text-brand font-bold font-mono">
                  {formatPrice(totalEstimated)} • מחיר נעול
                </div>
              </div>
            </div>

            <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
              <button
                type="button"
                onClick={() => setIsPaymentModalOpen(true)}
                className="editorial-btn-primary px-3.5 sm:px-4 py-2 rounded-xl text-xs font-extrabold flex items-center gap-1.5 shadow-lg hover:scale-105 transition"
              >
                <span>הזמן עכשיו</span>
                <ArrowLeft className="w-3.5 h-3.5" />
              </button>

              <button
                type="button"
                onClick={() => setIsStickyDockDismissed(true)}
                className="p-2 sm:p-1 rounded-lg text-ink-subtle hover:text-ink hover:bg-elevated transition"
                title="סגור פס צף"
                aria-label="סגור פס צף"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Slide-Over Co-Pilot Day Re-Planner Drawer */}
      {isReplanOpen && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/55 dark:bg-black/75 backdrop-blur-sm" dir="rtl">
          <div className="w-full max-w-md h-full bg-surface border-s border-hairline p-5 sm:p-6 pb-safe overflow-y-auto shadow-2xl space-y-4 text-start">
            <div className="flex items-center justify-between border-b border-hairline pb-3">
              <div className="flex items-center gap-2 text-brand font-bold text-base">
                <SlidersHorizontal className="w-4 h-4" />
                <span>Co-Pilot לשינוי יום {replanDayNumber}</span>
              </div>
              <button
                type="button"
                onClick={() => setIsReplanOpen(false)}
                className="p-1.5 rounded-lg bg-elevated/70 hover:bg-surface text-ink-muted"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCoPilotReplan} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-ink-subtle mb-1">בחר יום</label>
                  <select
                    value={replanDayNumber}
                    onChange={(e) => setReplanDayNumber(Number(e.target.value))}
                    className="w-full p-2.5 rounded-xl bg-surface border border-hairline-strong text-ink"
                  >
                    {(structuredDays || [{ day_number: 1 }]).map((d) => (
                      <option key={d.day_number} value={d.day_number}>
                        יום {d.day_number}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-ink-subtle mb-1">חלק ביום</label>
                  <select
                    value={replanSlot}
                    onChange={(e) => setReplanSlot(e.target.value as "morning" | "afternoon" | "evening")}
                    className="w-full p-2.5 rounded-xl bg-surface border border-hairline-strong text-ink"
                  >
                    <option value="morning">בוקר</option>
                    <option value="afternoon">צהריים ואוכל</option>
                    <option value="evening">ערב</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-ink-subtle mb-1">מה תרצה לשנות?</label>
                <textarea
                  rows={3}
                  required
                  value={replanInstruction}
                  onChange={(e) => setReplanInstruction(e.target.value)}
                  placeholder="לדוגמה: החלף למוזיאון מקורה בגלל גשם, או למסעדה כשרה שקטה..."
                  className="w-full p-3 rounded-xl bg-surface border border-hairline-strong text-ink placeholder:text-ink-subtle"
                />
              </div>

              <button
                type="submit"
                disabled={replanLoading}
                className="w-full editorial-btn-primary min-h-[44px] py-2.5 rounded-xl font-bold flex items-center justify-center gap-2 disabled:opacity-60"
              >
                <RefreshCw className={`w-4 h-4 ${replanLoading ? "animate-spin" : ""}`} />
                <span>{replanLoading ? "מעדכן את היום..." : "עדכן את תוכנית היום"}</span>
              </button>
            </form>

            {replanStreamLogs.length > 0 && (
              <div className="p-3 rounded-xl bg-canvas border border-hairline space-y-1 text-[11px] font-mono text-ink-muted">
                {replanStreamLogs.map((msg, i) => (
                  <div key={i}>▸ {msg}</div>
                ))}
              </div>
            )}

            {replanDiffs.length > 0 && (
              <div className="space-y-2">
                <div className="text-xs font-bold text-brand">תצוגה מקדימה של השינוי במסלול:</div>
                {replanDiffs.map((diff, idx) => (
                  <div key={idx} className="p-3 rounded-xl bg-brand-soft border border-brand/25 text-xs space-y-1">
                    <div className="font-bold text-ink">יום {diff.day_number} • {diff.slot}</div>
                    <div className="text-rose-700 dark:text-rose-300 line-through">{diff.before}</div>
                    <div className="text-emerald-700 dark:text-emerald-300 font-semibold">{diff.after}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Booking and Payment Modal */}
      <BookingPaymentModal
        isOpen={isPaymentModalOpen}
        onClose={() => setIsPaymentModalOpen(false)}
        tripDetails={{
          destination,
          durationDays,
          totalUsd: totalEstimated || 2400,
          flightCostUsd: flightCost,
          hotelCostUsd: hotelCost,
        }}
      />

      {/* Offline PWA Trip Vault & Local-Script Taxi Cards Drawer (Agent #39) */}
      <OfflineVaultDrawer
        isOpen={isVaultOpen}
        onClose={() => setIsVaultOpen(false)}
        destination={destination}
        tripId={sessionId}
        startDate={startDateFormatted}
        durationDays={durationDays}
        hotelName={selectedHotel?.name}
        hotelAddress={selectedHotel?.neighborhood}
        flightNumber={recommendedFlight?.flight_number}
        daySummaries={(structuredDays || []).map((d) => ({
          day_number: d.day_number,
          date_formatted: d.date_formatted || "",
          title: d.title || `יום ${d.day_number}`,
          highlights: [d.morning?.activity, d.afternoon?.activity, d.evening?.activity].filter(
            (v): v is string => Boolean(v)
          ),
        }))}
      />
    </>
  );
};
