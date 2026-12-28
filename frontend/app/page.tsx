"use client";

import React, { useState, useRef, useEffect } from "react";
import Image from "next/image";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  Star,
  ShieldCheck,
  Headphones,
  CalendarCheck,
  Lock,
  Plane,
  Sparkles,
  MapPin,
  Compass,
  Users,
  Cpu,
  Umbrella,
  Calendar,
  TrendingUp,
  Zap,
  Navigation,
  Utensils,
  ShoppingBag,
  Radio,
  MessageSquare,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { VideoModal } from "@/components/VideoModal";
import { TripForm, TripFormData } from "@/components/TripForm";
import { HeroCommandStage } from "@/components/ui-v5/HeroCommandStage";
import { AgentStreamLogs, StreamLogItem } from "@/components/AgentStreamLogs";
import { TripResultView } from "@/components/TripResultView";
import { getApiBaseUrl, wakeUpBackend } from "@/utils/apiConfig";
import { useCurrency } from "@/context/CurrencyContext";
import { useLocale } from "@/context/LocaleContext";

interface DestinationItem {
  id: string;
  heName: string;
  enName: string;
  heCountry: string;
  enCountry: string;
  rating: number;
  reviewsCount: number;
  image: string;
  category: "all" | "islands" | "culture" | "nature" | "culinary";
  moments: number;
  durationDays: number;
  estCostUsd: number;
  heTagline: string;
  enTagline: string;
  heFlightHours: string;
  enFlightHours: string;
}

const FEATURED_DESTINATIONS: DestinationItem[] = [
  {
    id: "santorini",
    heName: "סנטוריני",
    enName: "Santorini",
    heCountry: "יוון",
    enCountry: "Greece",
    rating: 4.9,
    reviewsCount: 428,
    image: "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?q=80&w=1200&auto=format&fit=crop",
    category: "islands",
    moments: 24,
    durationDays: 5,
    estCostUsd: 1350,
    heTagline: "שקיעות מרהיבות באויה, וילות לבנות ובריכות אינסוף מול הלוע הגעשי",
    enTagline: "Iconic Oia sunsets, whitewashed villas, and infinity pools over the volcanic caldera",
    heFlightHours: "2 שעות ו-15 דק'",
    enFlightHours: "2h 15m",
  },
  {
    id: "tokyo",
    heName: "טוקיו",
    enName: "Tokyo",
    heCountry: "יפן",
    enCountry: "Japan",
    rating: 4.95,
    reviewsCount: 680,
    image: "https://images.unsplash.com/photo-1503899036084-c55cdd92da26?q=80&w=1200&auto=format&fit=crop",
    category: "culture",
    moments: 42,
    durationDays: 10,
    estCostUsd: 2850,
    heTagline: "שילוב חד-פעמי בין עתידנות, מקדשים עתיקים, אופנת רחוב ומטבח מישלן",
    enTagline: "Futuristic skylines, ancient temples, street fashion, and Michelin dining in one city",
    heFlightHours: "11 שעות ו-20 דק'",
    enFlightHours: "11h 20m",
  },
  {
    id: "maldives",
    heName: "האיים המלדיביים",
    enName: "Maldives",
    heCountry: "המלדיביים",
    enCountry: "Indian Ocean",
    rating: 4.92,
    reviewsCount: 310,
    image: "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?q=80&w=1200&auto=format&fit=crop",
    category: "islands",
    moments: 19,
    durationDays: 7,
    estCostUsd: 3400,
    heTagline: "בקתות עץ יוקרתיות על המים, שוניות אלמוגים פראיות ושלווה מוחלטת",
    enTagline: "Luxury overwater bungalows, vibrant coral reefs, and pure serenity",
    heFlightHours: "7 שעות ו-40 דק'",
    enFlightHours: "7h 40m",
  },
  {
    id: "swiss_alps",
    heName: "האלפים השוויצריים",
    enName: "Swiss Alps",
    heCountry: "שוויץ",
    enCountry: "Switzerland",
    rating: 4.88,
    reviewsCount: 295,
    image: "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop",
    category: "nature",
    moments: 31,
    durationDays: 6,
    estCostUsd: 2200,
    heTagline: "פסגות מושלגות, אגמים צלולים, רכבות פנורמיות ומלונות ספא יוקרתיים",
    enTagline: "Snow-capped peaks, crystal lakes, panoramic trains, and alpine spa hotels",
    heFlightHours: "4 שעות ו-10 דק'",
    enFlightHours: "4h 10m",
  },
  {
    id: "bali",
    heName: "באלי",
    enName: "Bali",
    heCountry: "אינדונזיה",
    enCountry: "Indonesia",
    rating: 4.85,
    reviewsCount: 540,
    image: "https://images.unsplash.com/photo-1537996194471-e657df975ab4?q=80&w=1200&auto=format&fit=crop",
    category: "nature",
    moments: 36,
    durationDays: 8,
    estCostUsd: 1750,
    heTagline: "טרסות אורז באובוד, מקדשים מרחפים על המים וחופים טרופיים קסומים",
    enTagline: "Emerald rice terraces in Ubud, floating water temples, and tropical beaches",
    heFlightHours: "13 שעות ו-30 דק'",
    enFlightHours: "13h 30m",
  },
  {
    id: "rome",
    heName: "רומא",
    enName: "Rome",
    heCountry: "איטליה",
    enCountry: "Italy",
    rating: 4.87,
    reviewsCount: 620,
    image: "https://images.unsplash.com/photo-1552832230-c0197dd311b5?q=80&w=1200&auto=format&fit=crop",
    category: "culinary",
    moments: 28,
    durationDays: 5,
    estCostUsd: 1420,
    heTagline: "פסטה טרייה בסמטאות טרסטוורה, קולוסיאום מואר והיסטוריה חיה בכל צעד",
    enTagline: "Fresh pasta in Trastevere lanes, the lit Colosseum, and living history on every corner",
    heFlightHours: "3 שעות ו-45 דק'",
    enFlightHours: "3h 45m",
  },
];

const AGENTS_TEAM = [
  { id: "orchestrator", name: "Travel Orchestrator", heRole: "מתאם ראשי", enRole: "Lead Coordinator", heDesc: "מנתח את העדפות המטייל, מסנכרן את כל 36+ מומחי הטיולים ומחבר ליומן ולמסמכים.", enDesc: "Analyzes preferences, coordinates all 36+ specialists, and syncs calendar & docs.", icon: Compass, iconBg: "bg-amber-500/15 text-luxury", badgeCls: "bg-amber-500/12 text-amber-800 dark:text-amber-300 border-amber-500/25", heMetrics: "סנכרון תוכנית-על", enMetrics: "Master sync" },
  { id: "flights", name: "Flight Search Engine", heRole: 'סוכן טיסות ונתב"ג', enRole: "Flights & TLV Agent", heDesc: 'סורק לוחות טיסות מנתב"ג, בודק מועדי כניסת חג ושבת ומחשב כבודה מלאה ללא הפתעות.', enDesc: "Scans TLV flight boards, checks Shabbat/holiday windows, and calculates full baggage pricing.", icon: Plane, iconBg: "bg-cyan-500/15 text-cyan-700 dark:text-cyan-300", badgeCls: "bg-cyan-500/12 text-cyan-800 dark:text-cyan-300 border-cyan-500/25", heMetrics: "השוואה ישירה וקונקשנים", enMetrics: "Direct & connections" },
  { id: "hotels", name: "Places & Hotel Curator", heRole: "סוכן לינה וקולינריה", enRole: "Stays & Dining Curator", heDesc: "מאתר מלונות בוטיק וריזורטים עם דירוג 8.8+, לצד מסעדות שף וחוויות קולינריה אותנטיות.", enDesc: "Curates 8.8+ boutique hotels and resorts alongside chef tables and local dining.", icon: MapPin, iconBg: "bg-brand-soft text-brand", badgeCls: "bg-brand-soft text-brand border-brand/25", heMetrics: "אימות מיקומים וקרבה", enMetrics: "Location verified" },
  { id: "budget", name: "Budget & Currency Optimizer", heRole: "סוכן תקציב ופיננסים", enRole: "Budget & FX Optimizer", heDesc: 'מחשב שערי המרה רציפים (₪/$/€), מקצה 10% בלת"ם אוטומטי ומונע חריגות תקציב.', enDesc: "Tracks live FX (₪/$/€), reserves a 10% safety buffer, and prevents overruns.", icon: TrendingUp, iconBg: "bg-purple-500/15 text-purple-700 dark:text-purple-300", badgeCls: "bg-purple-500/12 text-purple-800 dark:text-purple-300 border-purple-500/25", heMetrics: "ניהול רב-מטבעי מדויק", enMetrics: "Multi-currency math" },
  { id: "weather", name: "Weather & Packing Optimizer", heRole: "סוכן אקלים ומזוודה", enRole: "Weather & Packing", heDesc: "בודק טמפרטורות יום/לילה, עומסי חום או גשם ומפיק צ'ק ליסט מותאם למזוודה.", enDesc: "Checks day/night temps and rain outlook to build a custom packing checklist.", icon: Umbrella, iconBg: "bg-sky-500/15 text-sky-700 dark:text-sky-300", badgeCls: "bg-sky-500/12 text-sky-800 dark:text-sky-300 border-sky-500/25", heMetrics: "חיזוי עונתי מותאם", enMetrics: "Seasonal forecast" },
  { id: "culture", name: "Culture & Events Specialist", heRole: "סוכן תרבות ואירועים", enRole: "Culture & Events", heDesc: "מוצא פסטיבלים עונתיים, נקודות תצפית לשקיעה ואוצרות תרבות הרחק ממלכודות התיירים.", enDesc: "Finds seasonal festivals, sunset viewpoints, and hidden cultural gems.", icon: Sparkles, iconBg: "bg-orange-500/15 text-orange-700 dark:text-orange-300", badgeCls: "bg-orange-500/12 text-orange-800 dark:text-orange-300 border-orange-500/25", heMetrics: "חוויות מקומיות נסתרות", enMetrics: "Hidden local gems" },
  { id: "safety", name: "Safety & Health Advisor", heRole: "סוכן בטיחות ורפואה", enRole: "Safety & Health", heDesc: "מוודא דרישות אשרת כניסה (ויזה), תוקף דרכון, אזהרות מסע עדכניות ומספרי חירום מקומיים.", enDesc: "Verifies visa rules, passport validity, advisories, and local emergency numbers.", icon: ShieldCheck, iconBg: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300", badgeCls: "bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border-emerald-500/25", heMetrics: "הגנה ובדיקת דרישות", enMetrics: "Compliance checks" },
  { id: "transit", name: "Transit & Navigation Specialist", heRole: "סוכן ניווט ותחבורה", enRole: "Transit & Metro", heDesc: "מתכנן חיבורי שדות תעופה, קווי מטרו, כרטיסי עיר יומיים (Pass) וציון נגישות רגלית.", enDesc: "Plans airport transfers, metro routes, city passes, and walkability scores.", icon: Navigation, iconBg: "bg-sky-500/15 text-sky-700 dark:text-sky-300", badgeCls: "bg-sky-500/12 text-sky-800 dark:text-sky-300 border-sky-500/25", heMetrics: "מטרו והתניידות אופטימלית", enMetrics: "Smart transit" },
  { id: "culinary", name: "Gourmet & Kosher Concierge", heRole: "סוכן קולינריה וכשרות", enRole: "Culinary & Kosher", heDesc: 'ממפה מנות דגל, מסעדות שף, מוקדי כשרות וחב"ד, וספיק-איזי מחתרתיים לשעות הלילה.', enDesc: "Maps signature dishes, chef tables, kosher/Chabad hubs, and evening speakeasies.", icon: Utensils, iconBg: "bg-amber-500/15 text-luxury", badgeCls: "bg-amber-500/12 text-amber-800 dark:text-amber-300 border-amber-500/25", heMetrics: "כשרות וחוויות שף", enMetrics: "Kosher & gourmet" },
  { id: "shopping", name: "Shopping & VAT Refund Guide", heRole: "סוכן שופינג ו-Tax-Free", enRole: "Shopping & Tax-Free", heDesc: 'מחשב פטור ממע"מ (VAT Refund), ספי מינימום לחשבונית, אאוטלטים ושדרות יוקרה.', enDesc: "Calculates VAT refund thresholds, outlets, and luxury shopping boulevards.", icon: ShoppingBag, iconBg: "bg-rose-500/15 text-rose-700 dark:text-rose-300", badgeCls: "bg-rose-500/12 text-rose-800 dark:text-rose-300 border-rose-500/25", heMetrics: 'חיסכון של 10-15% במע"מ', enMetrics: "10–15% VAT refund" },
  { id: "calendar", name: "Calendar & iCal Sync Specialist", heRole: "סוכן סנכרון יומנים", enRole: "Calendar Sync", heDesc: "מייצר קובץ iCal (.ics) תקני וסנכרון בלחיצה ל-Google Calendar עם התראות שעה לפני.", enDesc: "Generates standard .ics files and one-click Google Calendar reminders.", icon: CalendarCheck, iconBg: "bg-indigo-500/15 text-indigo-700 dark:text-indigo-300", badgeCls: "bg-indigo-500/12 text-indigo-800 dark:text-indigo-300 border-indigo-500/25", heMetrics: "סנכרון ישיר לטלפון", enMetrics: "Direct phone sync" },
  { id: "sentinel", name: "Live Ground Sentinel", heRole: "סוכן מודיעין שטח והתרעות", enRole: "Ground Sentinel", heDesc: "מנטר שביתות תעופה, תקלות תחבורה, אזהרות כייסים והונאות שכיחות ומוקדי חירום.", enDesc: "Monitors flight strikes, transit disruptions, scam warnings, and emergencies.", icon: Radio, iconBg: "bg-red-500/15 text-red-700 dark:text-red-300", badgeCls: "bg-red-500/12 text-red-800 dark:text-red-300 border-red-500/25", heMetrics: "הגנת שטח רציפה", enMetrics: "Live field watch" },
  { id: "whatsapp", name: "WhatsApp Daily Trip Butler", heRole: "סוכן קונסיירז' לוואטסאפ", enRole: "WhatsApp Butler", heDesc: "מפיק תדריכים יומיים מלוטשים בבוקר, צהריים וערב עם כפתור שיתוף מיידי לוואטסאפ.", enDesc: "Generates crisp morning, midday, and evening briefings with instant WhatsApp sharing.", icon: MessageSquare, iconBg: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300", badgeCls: "bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border-emerald-500/25", heMetrics: "שיתוף יומי בלחיצה", enMetrics: "1-tap daily share" },
];

const TESTIMONIALS = [
  {
    heName: "רוני ואלון שפירא",
    enName: "Roni & Alon Shapira",
    heFrom: "תל אביב",
    enFrom: "Tel Aviv",
    heDest: "טוקיו וקיוטו • 12 ימים",
    enDest: "Tokyo & Kyoto • 12 days",
    avatar: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?q=80&w=200&auto=format&fit=crop",
    heQuote: "סוכני ה-AI הרכיבו לנו טיול מושלם ליפן ב-40 שניות! המלונות היו בדיוק דקה מתחנות השינקנסן, המסלול הסתנכרן לנו אוטומטית ל-Google Calendar, וחסכנו כמעט ₪3,000 בהשוואת הטיסות.",
    enQuote: "The AI agents built our dream Japan trip in 40 seconds! Hotels were a minute from Shinkansen stations, the itinerary synced straight to Google Calendar, and we saved nearly ₪3,000 on flights.",
    stars: 5,
  },
  {
    heName: "מיכל דוידוביץ'",
    enName: "Michal Davidovich",
    heFrom: "הרצליה",
    enFrom: "Herzliya",
    heDest: "האלפים השוויצריים • 6 ימים",
    enDest: "Swiss Alps • 6 days",
    avatar: "https://images.unsplash.com/photo-1544005313-94ddf0286df2?q=80&w=200&auto=format&fit=crop",
    heQuote: "הפיצ'ר של בדיקת מזג האוויר והמזוודה היה גאוני. ידענו בדיוק מה לארוז, קיבלנו שובר הזמנה מעוצב ישר למייל דרך Resend והשירות היה ללא דופי.",
    enQuote: "The weather & packing feature was brilliant. We knew exactly what to pack, got a gorgeous booking voucher straight to email, and the whole flow felt effortless.",
    stars: 5,
  },
  {
    heName: "דניאל גרינברג",
    enName: "Daniel Greenberg",
    heFrom: "ירושלים",
    enFrom: "Jerusalem",
    heDest: "סנטוריני וכרתים • 7 ימים",
    enDest: "Santorini & Crete • 7 days",
    avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?q=80&w=200&auto=format&fit=crop",
    heQuote: 'השילוב של פריסה לתשלומים ללא ריבית והעובדה שכל הטיסות מנתב"ג נבדקו כולל כבודה אמיתית נתן לנו שקט נפשי מלא. מומלץ בחום לכל מי שמתכנן חופשה!',
    enQuote: "Interest-free installments combined with upfront baggage checks on every TLV flight gave us complete peace of mind. Highly recommended!",
    stars: 5,
  },
];

export default function Home() {
  const { formatPrice } = useCurrency();
  const { locale, dir, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;
  const [isStreaming, setIsStreaming] = useState(false);
  const [activeAgent, setActiveAgent] = useState<string | null>(null);
  const [logs, setLogs] = useState<StreamLogItem[]>([]);
  const [markdownPlan, setMarkdownPlan] = useState<string>("");
  const [budgetStatus, setBudgetStatus] = useState<string | null>(null);
  const [totalEstimated, setTotalEstimated] = useState<number | null>(null);
  const [remainingBalance, setRemainingBalance] = useState<number | null>(null);
  const [flightCost, setFlightCost] = useState<number | null>(null);
  const [hotelCost, setHotelCost] = useState<number | null>(null);
  const [breakdown, setBreakdown] = useState<Record<string, { amount_usd: number; percentage: number }> | null>(null);
  const [currentDestination, setCurrentDestination] = useState<string>("באלי, אינדונזיה");
  const [currentDuration, setCurrentDuration] = useState<number>(7);
  const [isVideoModalOpen, setIsVideoModalOpen] = useState<boolean>(false);
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [activeAgentCard, setActiveAgentCard] = useState<number>(0);

  const [weatherMetrics, setWeatherMetrics] = useState<any>(null);
  const [packingChecklist, setPackingChecklist] = useState<any[]>([]);
  const [safetyInfo, setSafetyInfo] = useState<any>(null);
  const [seasonalEvents, setSeasonalEvents] = useState<any>(null);
  const [structuredDays, setStructuredDays] = useState<any[]>([]);
  const [recommendedFlight, setRecommendedFlight] = useState<any>(null);
  const [selectedHotel, setSelectedHotel] = useState<any>(null);
  const [startDateFormatted, setStartDateFormatted] = useState<string>("");
  const [transitGuide, setTransitGuide] = useState<any>(null);
  const [culinaryGuide, setCulinaryGuide] = useState<any>(null);
  const [shoppingTaxfree, setShoppingTaxfree] = useState<any>(null);
  const [calendarEvents, setCalendarEvents] = useState<any>(null);
  const [groundAlerts, setGroundAlerts] = useState<any>(null);
  const [whatsappBriefings, setWhatsappBriefings] = useState<any>(null);
  const [ragKnowledge, setRagKnowledge] = useState<any[]>([]);
  const [reasoningTrace, setReasoningTrace] = useState<any>(null);
  const [sessionId, setSessionId] = useState<string>("");
  const [currentTravelers, setCurrentTravelers] = useState<number>(2);
  const [shabbatHalacha, setShabbatHalacha] = useState<any>(null);
  const [connectivityMobility, setConnectivityMobility] = useState<any>(null);
  const [protectionRerouting, setProtectionRerouting] = useState<any>(null);
  const [loyaltyVault, setLoyaltyVault] = useState<any>(null);
  const [groupBreakdown, setGroupBreakdown] = useState<any>(null);
  const [travelerMemory, setTravelerMemory] = useState<any>(null);
  const [criticAudit, setCriticAudit] = useState<any>(null);
  const [livePulse, setLivePulse] = useState<any>(null);
  const [isLivePulseOpen, setIsLivePulseOpen] = useState<boolean>(false);
  const [isClassicFormOpen, setIsClassicFormOpen] = useState<boolean>(false);

  const agentSectionRef = useRef<HTMLDivElement>(null);
  const formRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const apiBase = getApiBaseUrl();
    fetch(`${apiBase}/api/v1/ops/live-pulse`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => { if (data) setLivePulse(data); })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const params = new URLSearchParams(window.location.search);
      const destParam = params.get("destination");
      const durationParam = params.get("duration");
      if (destParam) setCurrentDestination(destParam);
      if (durationParam) {
        const d = parseInt(durationParam, 10);
        if (!isNaN(d) && d > 0) setCurrentDuration(d);
      }
      if (window.location.hash === "#planner-form") {
        setIsClassicFormOpen(true);
        setTimeout(() => formRef.current?.scrollIntoView({ behavior: "smooth" }), 300);
      }
    }
  }, []);

  const handleSelectQuickInspiration = (dest: string, duration: number) => {
    setCurrentDestination(dest);
    setCurrentDuration(duration);
    setIsClassicFormOpen(true);
    setTimeout(() => formRef.current?.scrollIntoView({ behavior: "smooth" }), 80);
  };

  const filteredDestinations =
    selectedCategory === "all"
      ? FEATURED_DESTINATIONS
      : FEATURED_DESTINATIONS.filter((d) => d.category === selectedCategory);

  const handleTripSubmit = async (formData: TripFormData) => {
    setIsStreaming(true);
    setActiveAgent("travel_orchestrator");
    setLogs([]);
    setMarkdownPlan("");
    setBudgetStatus(null);
    setTotalEstimated(null);
    setRemainingBalance(null);
    setFlightCost(null);
    setHotelCost(null);
    setBreakdown(null);
    setWeatherMetrics(null);
    setPackingChecklist([]);
    setSafetyInfo(null);
    setSeasonalEvents(null);
    setStructuredDays([]);
    setRecommendedFlight(null);
    setSelectedHotel(null);
    setStartDateFormatted("");
    setTransitGuide(null);
    setCulinaryGuide(null);
    setShoppingTaxfree(null);
    setCalendarEvents(null);
    setGroundAlerts(null);
    setWhatsappBriefings(null);
    setRagKnowledge([]);
    setReasoningTrace(null);
    setSessionId("");
    setShabbatHalacha(null);
    setConnectivityMobility(null);
    setProtectionRerouting(null);
    setLoyaltyVault(null);
    setGroupBreakdown(null);
    setTravelerMemory(null);
    setCriticAudit(null);
    setCurrentDestination(formData.destination);
    setCurrentDuration(formData.durationDays);
    setCurrentTravelers(formData.travelers || 2);

    setTimeout(() => agentSectionRef.current?.scrollIntoView({ behavior: "smooth" }), 150);

    const apiBase = getApiBaseUrl();
    const streamUrl = `${apiBase}/api/v1/trips/plan/stream`;
    const requestPayload = {
      origin: formData.origin,
      destination: formData.destination,
      start_date: formData.startDate,
      duration_days: formData.durationDays,
      total_budget: formData.totalBudget,
      interests: formData.interests,
      travel_style: formData.travelStyle,
      travelers: formData.travelers || 2,
      shabbat_safe_mode: Boolean(formData.shabbatSafeMode),
      kosher_only: Boolean(formData.kosherOnly),
      accessibility_mode: Boolean(formData.accessibilityMode),
      planner_mode: formData.plannerMode || "all_in_one",
    };

    let authToken: string | null = null;
    try { authToken = localStorage.getItem("wanderlust_auth_token"); } catch {}

    const streamHeaders: Record<string, string> = { "Content-Type": "application/json", Accept: "text/event-stream" };
    if (authToken) streamHeaders.Authorization = `Bearer ${authToken}`;

    const wakeup = await wakeUpBackend(apiBase, {
      onWaking: (attempt, maxAttempts) => {
        const wakeMsg =
          attempt === 1
            ? "שרת ה-Backend מתעורר ממצב שינה (עשוי לקחת 30–60 שניות)..."
            : `ממתין להתעוררות השרת (ניסיון ${attempt}/${maxAttempts})...`;
        setActiveAgent("server_wakeup");
        setLogs((prev) => {
          const nextEntry: StreamLogItem = {
            id: "backend-wakeup",
            type: "step",
            agent: "server_wakeup",
            stage: "WAKEUP",
            title: "מעיר את השרת...",
            message: wakeMsg,
            timestamp: new Date().toLocaleTimeString("he-IL"),
          };
          const exists = prev.some((item) => item.id === "backend-wakeup");
          return exists
            ? prev.map((item) => (item.id === "backend-wakeup" ? nextEntry : item))
            : [...prev, nextEntry];
        });
      },
    });

    if (!wakeup.awake) {
      setLogs((prev) => [
        ...prev,
        {
          id: Math.random().toString(),
          type: "error",
          title: "שגיאת תקשורת",
          message: `לא ניתן להעיר או להתחבר לשרת בכתובת ${apiBase} לאחר ${wakeup.attempts} ניסיונות. ודא ששרת ה-Backend פעיל.`,
          timestamp: new Date().toLocaleTimeString("he-IL"),
        },
      ]);
      setIsStreaming(false);
      setActiveAgent(null);
      return;
    }

    if (wakeup.wasColdStart) {
      setLogs((prev) => [
        ...prev,
        {
          id: "backend-wakeup-ready",
          type: "step",
          agent: "travel_orchestrator",
          stage: "READY",
          title: "השרת התעורר ופעיל",
          message: "החיבור ל-Backend הושלם בהצלחה — מתחיל בתכנון הטיול...",
          timestamp: new Date().toLocaleTimeString("he-IL"),
        },
      ]);
    }

    try {
      let response = await fetch(streamUrl, { method: "POST", headers: streamHeaders, body: JSON.stringify(requestPayload) });
      if (!response.ok && response.status === 404) {
        response = await fetch(`${apiBase}/api/v1/plan-trip/stream`, { method: "POST", headers: streamHeaders, body: JSON.stringify(requestPayload) });
      }
      if (!response.ok || !response.body) throw new Error(`API error: ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop() || "";

        for (const block of lines) {
          if (!block.trim()) continue;
          let eventType = "message";
          let eventDataRaw = "";
          for (const line of block.split("\n")) {
            if (line.startsWith("event:")) eventType = line.replace("event:", "").trim();
            else if (line.startsWith("data:")) eventDataRaw = line.replace("data:", "").trim();
          }
          if (!eventDataRaw) continue;

          try {
            const data = JSON.parse(eventDataRaw);
            const nowTime = new Date().toLocaleTimeString("he-IL");
            if (eventType === "step") {
              setActiveAgent(data.agent || null);
              setLogs((prev) => [...prev, { id: Math.random().toString(), type: "step", agent: data.agent, stage: data.stage, title: data.title, message: data.message, timestamp: nowTime }]);
            } else if (eventType === "tool_call") {
              setLogs((prev) => [...prev, { id: Math.random().toString(), type: "tool_call", agent: data.agent, tool: data.tool, summary: data.summary, timestamp: nowTime }]);
            } else if (eventType === "chunk") {
              setMarkdownPlan((prev) => prev + (data.text || ""));
            } else if (eventType === "done") {
              setBudgetStatus(data.budget_status);
              setTotalEstimated(data.total_estimated);
              setRemainingBalance(data.remaining_balance);
              setFlightCost(data.flight_cost);
              setHotelCost(data.hotel_cost);
              setBreakdown(data.breakdown);
              setWeatherMetrics(data.weather_metrics || null);
              setPackingChecklist(data.packing_checklist || []);
              setSafetyInfo(data.safety_info || null);
              setSeasonalEvents(data.seasonal_events || null);
              setStructuredDays(data.structured_days || []);
              setRecommendedFlight(data.recommended_flight || null);
              setSelectedHotel(data.selected_hotel || null);
              setStartDateFormatted(data.start_date_formatted || "");
              setTransitGuide(data.transit_guide || null);
              setCulinaryGuide(data.culinary_guide || null);
              setShoppingTaxfree(data.shopping_taxfree || null);
              setCalendarEvents(data.calendar_events || null);
              setGroundAlerts(data.ground_alerts || null);
              setWhatsappBriefings(data.whatsapp_briefings || null);
              setRagKnowledge(data.rag_knowledge || []);
              setReasoningTrace(data.reasoning_trace || null);
              setSessionId(data.session_id || "");
              setShabbatHalacha(data.shabbat_halacha || null);
              setConnectivityMobility(data.connectivity_mobility || null);
              setProtectionRerouting(data.protection_rerouting || null);
              setLoyaltyVault(data.loyalty_vault || null);
              setGroupBreakdown(data.group_breakdown || null);
              setTravelerMemory(data.traveler_memory || null);
              setCriticAudit(data.critic_audit || null);
              setActiveAgent(null);
              setLogs((prev) => [
                ...prev,
                {
                  id: Math.random().toString(),
                  type: "done",
                  agent: "travel_orchestrator",
                  stage: "COMPLETE",
                  title: t('התוכנית הושלמה בהצלחה ע"י צוות 36+ מומחי הנסיעות', "Plan completed by our 36+ AI travel specialists"),
                  message: t(
                    `הטיסות, המלונות, הכשרות, מזג האוויר והתקציב נבדקו וסוכמו. סטטוס תקציב: ${data.budget_status === "APPROVED" ? 'מאושר (כולל 10% בלת"ם)' : "חריגה"}`,
                    `Flights, hotels, kosher, weather, and budget verified. Status: ${data.budget_status === "APPROVED" ? "APPROVED (incl. 10% buffer)" : "OVER BUDGET"}`
                  ),
                  timestamp: nowTime,
                },
              ]);
              try {
                localStorage.setItem("wanderlust_last_planned_trip", JSON.stringify({ destination: formData.destination, duration_days: formData.durationDays, total_estimated_usd: data.total_estimated || 2400, markdown_plan: data.markdown_plan || "" }));
              } catch {}
            }
          } catch (err) {
            console.error("SSE parse error:", err);
          }
        }
      }
    } catch (error) {
      console.warn("SSE stream failed, falling back to sync endpoint:", error);
      try {
        const syncHeaders: Record<string, string> = { "Content-Type": "application/json" };
        if (authToken) syncHeaders.Authorization = `Bearer ${authToken}`;
        let res = await fetch(`${apiBase}/api/v1/trips/plan`, { method: "POST", headers: syncHeaders, body: JSON.stringify(requestPayload) });
        if (!res.ok && res.status === 404) {
          res = await fetch(`${apiBase}/api/v1/plan-trip`, { method: "POST", headers: syncHeaders, body: JSON.stringify(requestPayload) });
        }
        if (res.ok) {
          const syncData = await res.json();
          setMarkdownPlan(syncData.markdown_plan);
          setBudgetStatus(syncData.budget_status);
          setTotalEstimated(syncData.total_estimated);
          setRemainingBalance(syncData.remaining_balance);
          setFlightCost(syncData.flight_cost);
          setHotelCost(syncData.hotel_cost);
          setBreakdown(syncData.itemized_breakdown);
          setWeatherMetrics(syncData.weather_metrics || null);
          setPackingChecklist(syncData.packing_checklist || []);
          setSafetyInfo(syncData.safety_info || null);
          setSeasonalEvents(syncData.seasonal_events || null);
          setStructuredDays(syncData.structured_days || []);
          setRecommendedFlight(syncData.recommended_flight || null);
          setSelectedHotel(syncData.selected_hotel || null);
          setStartDateFormatted(syncData.start_date_formatted || "");
          setTransitGuide(syncData.transit_guide || null);
          setCulinaryGuide(syncData.culinary_guide || null);
          setShoppingTaxfree(syncData.shopping_taxfree || null);
          setCalendarEvents(syncData.calendar_events || null);
          setGroundAlerts(syncData.ground_alerts || null);
          setWhatsappBriefings(syncData.whatsapp_briefings || null);
          setRagKnowledge(syncData.rag_knowledge || []);
          setReasoningTrace(syncData.reasoning_trace || null);
          setSessionId(syncData.session_id || "");
          setShabbatHalacha(syncData.shabbat_halacha || null);
          setConnectivityMobility(syncData.connectivity_mobility || null);
          setProtectionRerouting(syncData.protection_rerouting || null);
          setLoyaltyVault(syncData.loyalty_vault || null);
          setGroupBreakdown(syncData.group_breakdown || null);
          setTravelerMemory(syncData.traveler_memory || null);
          setCriticAudit(syncData.critic_audit || null);
          try {
            localStorage.setItem("wanderlust_last_planned_trip", JSON.stringify({ destination: formData.destination, duration_days: formData.durationDays, total_estimated_usd: syncData.total_estimated || 2400, markdown_plan: syncData.markdown_plan || "" }));
          } catch {}
        } else {
          setLogs((prev) => [
            ...prev,
            {
              id: Math.random().toString(),
              type: "error",
              title: "שגיאת שרת",
              message: `השרת בכתובת ${apiBase} החזיר שגיאה (${res.status}). נסה שוב בעוד מספר שניות.`,
              timestamp: new Date().toLocaleTimeString("he-IL"),
            },
          ]);
        }
      } catch {
        setLogs((prev) => [
          ...prev,
          {
            id: Math.random().toString(),
            type: "error",
            title: t("שגיאת תקשורת", "Connection Error"),
            message: t(`לא ניתן להתחבר לשרת בכתובת ${apiBase}. ודא ששרת ה-Backend פעיל.`, `Unable to reach backend at ${apiBase}. Ensure the server is running.`),
            timestamp: new Date().toLocaleTimeString("he-IL"),
          },
        ]);
      }
    } finally {
      setIsStreaming(false);
      setActiveAgent(null);
    }
  };

  return (
    <main className="min-h-screen bg-canvas text-ink selection:bg-brand selection:text-white font-sans relative overflow-x-hidden" dir={dir}>
      <Navbar />

      {/* Live Airport & FX Telemetry Strip */}
      <div className="relative z-20 border-y border-hairline bg-surface/90 backdrop-blur-md py-2 px-4 sm:px-6 lg:px-10 text-[11px] select-none">
        <div className="w-full max-w-7xl mx-auto flex items-center justify-between gap-6 whitespace-nowrap overflow-x-auto no-scrollbar">
          <button
            type="button"
            onClick={() => setIsLivePulseOpen((prev) => !prev)}
            className="flex items-center gap-2 font-bold text-brand shrink-0 hover:underline transition cursor-pointer"
          >
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-brand opacity-70" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-brand" />
            </span>
            <span>{t('טלמטריה חיה נתב"ג (TLV)', "Live TLV Telemetry")}</span>
            <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-brand-soft border border-brand/25">LIVE FX ▾</span>
          </button>

          <div className="flex items-center gap-5 text-ink-muted py-0.5 overflow-x-auto no-scrollbar">
            <span className="flex items-center gap-1.5 shrink-0">
              <Plane className="w-3 h-3 text-brand" />
              <span>
                TLV {livePulse?.tlv_status?.terminal_3_load || t("עומס רגיל", "Normal load")} · {t("תור ביטחון", "Security")} ~
                <span dir="ltr" className="tabular-nums">{livePulse?.tlv_status?.security_wait_minutes ?? 22}</span> {t("דק'", "min")}
              </span>
            </span>
            <span className="text-hairline-strong shrink-0">|</span>
            <span className="shrink-0">🏛️ FCO {t("רומא", "Rome")}: <span dir="ltr" className="tabular-nums">21°C</span></span>
            <span className="text-hairline-strong shrink-0">|</span>
            <span className="shrink-0">🏝️ JTR {t("סנטוריני", "Santorini")}: <span dir="ltr" className="tabular-nums">23°C</span></span>
            <span className="text-hairline-strong shrink-0">|</span>
            <span className="flex items-center gap-1.5 shrink-0">
              <TrendingUp className="w-3 h-3 text-brand" />
              <span dir="ltr" className="tabular-nums font-medium text-ink">
                1 USD = ₪{(livePulse?.fx?.USD_ILS ?? 3.7).toFixed(2)} · 1 EUR = ₪{(livePulse?.fx?.EUR_ILS ?? 4.02).toFixed(2)}
              </span>
            </span>
            <span className="text-hairline-strong shrink-0">|</span>
            <span className="text-luxury font-semibold flex items-center gap-1 shrink-0">
              <Zap className="w-3 h-3" />
              <span dir="ltr" className="tabular-nums">{livePulse?.agents_registered ?? 36}</span> {t("מומחים פעילים", "active agents")}
            </span>
          </div>
        </div>

        {isLivePulseOpen && (
          <div className="max-w-3xl mx-auto mt-2.5 p-4 rounded-2xl border border-hairline-strong bg-surface shadow-[var(--shadow-float)] text-start space-y-2.5 z-50">
            <div className="flex items-center justify-between border-b border-hairline pb-2">
              <span className="font-bold text-xs text-brand">{t('נתונים חיים לטיסות נתב"ג ושערי מט"ח', "Live TLV Flights & FX Rates")}</span>
              <button
                type="button"
                onClick={() => setIsLivePulseOpen(false)}
                className="text-[11px] text-ink-muted hover:text-ink px-2.5 py-1 rounded-lg bg-elevated cursor-pointer"
              >
                {t("סגור ✕", "Close ✕")}
              </button>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-[11px]">
              <div className="p-2.5 rounded-xl bg-elevated border border-hairline">
                <div className="text-ink-subtle">USD ➔ ILS</div>
                <div dir="ltr" className="font-bold text-ink text-sm tabular-nums">₪{(livePulse?.fx?.USD_ILS ?? 3.7).toFixed(3)}</div>
              </div>
              <div className="p-2.5 rounded-xl bg-elevated border border-hairline">
                <div className="text-ink-subtle">EUR ➔ ILS</div>
                <div dir="ltr" className="font-bold text-ink text-sm tabular-nums">₪{(livePulse?.fx?.EUR_ILS ?? 4.02).toFixed(3)}</div>
              </div>
              <div className="p-2.5 rounded-xl bg-elevated border border-hairline">
                <div className="text-ink-subtle">{t("TLV טרמינל 3", "TLV Terminal 3")}</div>
                <div className="font-bold text-brand">{livePulse?.tlv_status?.terminal_3_load || t("רגיל", "Normal")}</div>
              </div>
              <div className="p-2.5 rounded-xl bg-elevated border border-hairline">
                <div className="text-ink-subtle">{t("מומחי תכנון זמינים", "Specialists Online")}</div>
                <div dir="ltr" className="font-bold text-brand tabular-nums">{livePulse?.agents_registered ?? 36} / 36+</div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* EDITORIAL PHOTOGRAPHY HERO */}
      <section className="max-w-7xl mx-auto px-3 sm:px-6 lg:px-10 pt-4 sm:pt-6">
        <div className="relative min-h-[560px] sm:min-h-[620px] lg:min-h-[660px] w-full rounded-3xl lg:rounded-[36px] overflow-hidden shadow-[var(--shadow-float)] border border-hairline flex flex-col justify-center">
          <Image
            src="/images/hero-bg.jpg"
            alt="Wanderlust Luxury Coastline"
            fill
            priority
            unoptimized
            className="object-cover object-center"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-[#1C1917]/80 via-[#1C1917]/45 to-[#1C1917]/40" />

          <div className="relative z-10 w-full px-4 sm:px-8 lg:px-12 py-10 md:py-14">
            <HeroCommandStage
              onSubmit={handleTripSubmit}
              isStreaming={isStreaming}
              onOpenVideo={() => setIsVideoModalOpen(true)}
              onOpenClassicForm={() => setIsClassicFormOpen(true)}
              initialDestination={currentDestination}
            />
          </div>
        </div>
      </section>

      {/* EXPANDABLE CLASSIC PLANNER FORM */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 pt-6 pb-4" id="planner-form" ref={formRef}>
        {isClassicFormOpen ? (
          <div className="space-y-3">
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setIsClassicFormOpen(false)}
                className="min-h-[40px] px-4 rounded-full bg-surface hover:bg-elevated border border-hairline text-xs font-semibold text-ink-muted hover:text-ink transition cursor-pointer"
              >
                {t("הסתר טופס מתקדם ✕", "Hide advanced planner ✕")}
              </button>
            </div>
            <TripForm onSubmit={handleTripSubmit} isLoading={isStreaming} selectedDestination={currentDestination} />
          </div>
        ) : (
          <div className="flex justify-center">
            <button
              type="button"
              onClick={() => setIsClassicFormOpen(true)}
              className="min-h-[46px] px-6 py-2.5 rounded-full bg-surface hover:bg-elevated border border-hairline-strong shadow-[var(--shadow-card)] text-xs sm:text-sm font-semibold text-ink flex items-center gap-2 transition active:scale-95 cursor-pointer"
            >
              <Sparkles className="w-4 h-4 text-brand" />
              <span>{t("פתח את לוח התכנון המלא (טיסות, מלונות, עניין ושבת)", "Open full planner (flights, stays, interests & Shabbat)")}</span>
              <DirArrow className="w-4 h-4 text-ink-muted" />
            </button>
          </div>
        )}
      </section>

      {/* SOCIAL PROOF & GUARANTEES */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 py-8 md:py-10 space-y-6">
        <div className="bg-surface rounded-3xl p-4 sm:p-6 border border-hairline shadow-[var(--shadow-card)]">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 text-start">
            {([
              { icon: ShieldCheck, title: t("הבטחת מחיר מלאה", "Price Guarantee"), sub: t("כולל כבודה מראש וללא עמלות", "Upfront baggage, zero hidden fees"), cls: "bg-brand-soft text-brand" },
              { icon: Headphones, title: t("מענה ועדכונים 24/7", "24/7 Live Updates"), sub: t("סוכני AI זמינים לכל שינוי", "AI agents ready for any change"), cls: "bg-cyan-500/12 text-cyan-700 dark:text-cyan-300" },
              { icon: CalendarCheck, title: t("סנכרון Google Workspace", "Google Workspace Sync"), sub: t("יומן Calendar, מייל ומסמכים", "Calendar, Gmail & Docs"), cls: "bg-amber-500/12 text-luxury" },
              { icon: Lock, title: t("סליקה בתקן PCI-DSS", "PCI-DSS Checkout"), sub: t("פריסה לתשלומים, Apple Pay ו-bit", "Installments, Apple Pay & bit"), cls: "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300" },
            ]).map((g) => {
              const Icon = g.icon;
              return (
                <div key={g.title} className="flex flex-col sm:flex-row items-start sm:items-center gap-3 p-3 rounded-2xl bg-elevated/55 border border-hairline">
                  <div className={`p-2.5 rounded-xl shrink-0 ${g.cls}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="font-bold text-xs sm:text-sm text-ink">{g.title}</div>
                    <div className="text-[11px] text-ink-muted leading-snug mt-0.5">{g.sub}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="pt-2 grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
          <div>
            <div dir="ltr" className="font-serif text-2xl sm:text-3xl font-bold text-ink tabular-nums">500+</div>
            <div className="text-xs text-ink-muted mt-0.5">{t("יעדים ברחבי תבל", "Global destinations")}</div>
          </div>
          <div>
            <div dir="ltr" className="font-serif text-2xl sm:text-3xl font-bold text-ink tabular-nums">12,450+</div>
            <div className="text-xs text-ink-muted mt-0.5">{t("מסלולי טיול שנבנו", "Trips generated")}</div>
          </div>
          <div>
            <div className="font-serif text-2xl sm:text-3xl font-bold text-ink">{t("36+ מומחים", "36+ Agents")}</div>
            <div className="text-xs text-ink-muted mt-0.5">{t("סוכני AI אוטונומיים בסנכרון", "Autonomous AI specialists")}</div>
          </div>
          <div className="flex flex-col items-center">
            <div className="flex items-center gap-1.5">
              <span dir="ltr" className="font-serif text-2xl sm:text-3xl font-bold text-ink tabular-nums">4.96</span>
              <div className="flex text-luxury">
                {[...Array(5)].map((_, i) => <Star key={i} className="w-3.5 h-3.5 fill-current" />)}
              </div>
            </div>
            <div className="text-xs text-ink-muted mt-0.5">{t("דירוג שביעות רצון ממוצע", "Average traveler rating")}</div>
          </div>
        </div>
      </section>

      {/* MULTI-AGENT STREAM SECTION (When Active) */}
      {(isStreaming || logs.length > 0 || markdownPlan) && (
        <section ref={agentSectionRef} className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 py-10 md:py-14 space-y-8 relative z-20">
          <div className="text-center max-w-2xl mx-auto space-y-2">
            <span className="inline-block text-xs px-3.5 py-1 rounded-full bg-brand-soft text-brand border border-brand/25 font-bold tracking-wider">
              {t("תכנון המסע בזמן אמת", "Live Trip Planning")}
            </span>
            <h2 className="text-2xl sm:text-4xl font-serif font-bold text-ink">
              {t("צוות 36+ מומחי הנסיעות מרכיב את החופשה שלך", "Our 36+ AI specialists are crafting your trip")}
            </h2>
            <p className="text-xs sm:text-sm text-ink-muted">
              {t(
                'בדיקת טיסות מנתב"ג, בחירת מלונות מומלצים, חישובי תקציב ומט"ח, התאמות כשרות והכנת לו"ז יומי מלא.',
                "Checking TLV flights, top-rated hotels, FX budgets, kosher spots, and your full day-by-day schedule."
              )}
            </p>
          </div>

          <AgentStreamLogs logs={logs} activeAgent={activeAgent} isStreaming={isStreaming} />

          {markdownPlan && (
            <TripResultView
              markdownPlan={markdownPlan}
              budgetStatus={budgetStatus}
              totalEstimated={totalEstimated}
              remainingBalance={remainingBalance}
              flightCost={flightCost}
              hotelCost={hotelCost}
              breakdown={breakdown}
              destination={currentDestination}
              durationDays={currentDuration}
              weatherMetrics={weatherMetrics}
              packingChecklist={packingChecklist}
              safetyInfo={safetyInfo}
              seasonalEvents={seasonalEvents}
              structuredDays={structuredDays}
              recommendedFlight={recommendedFlight}
              selectedHotel={selectedHotel}
              startDateFormatted={startDateFormatted}
              transitGuide={transitGuide}
              culinaryGuide={culinaryGuide}
              shoppingTaxfree={shoppingTaxfree}
              calendarEvents={calendarEvents}
              groundAlerts={groundAlerts}
              whatsappBriefings={whatsappBriefings}
              ragKnowledge={ragKnowledge}
              reasoningTrace={reasoningTrace}
              sessionId={sessionId}
              travelers={currentTravelers}
              shabbatHalacha={shabbatHalacha}
              connectivityMobility={connectivityMobility}
              protectionRerouting={protectionRerouting}
              loyaltyVault={loyaltyVault}
              groupBreakdown={groupBreakdown}
              travelerMemory={travelerMemory}
              criticAudit={criticAudit}
              onStructuredDaysUpdate={setStructuredDays}
            />
          )}
        </section>
      )}

      {/* EXPLORE DESTINATIONS LOOKBOOK */}
      <section id="destinations" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 py-10 md:py-16 space-y-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-hairline pb-6">
          <div className="space-y-2 text-start">
            <div className="flex items-center gap-2 text-xs font-bold text-brand uppercase tracking-wider">
              <Compass className="w-3.5 h-3.5" />
              <span>{t("אוסף מסעות עולמי", "Global Curated Collection")}</span>
            </div>
            <h2 className="text-3xl sm:text-4xl font-serif font-bold text-ink tracking-tight">
              {t("יעדים מובילים ומסלולים מבוקשים", "Top Destinations & Popular Routes")}
            </h2>
            <p className="text-sm text-ink-muted max-w-xl">
              {t(
                "בחר יעד מתוך האוסף הנבחר. לחיצה על כרטיס תטען אוטומטית את היעד ללוח התכנון.",
                "Pick any destination below to preload it straight into the AI planner."
              )}
            </p>
          </div>

          <div className="snap-strip no-scrollbar items-center gap-2 pb-1">
            {[
              { id: "all", label: t("כל היעדים", "All") },
              { id: "islands", label: t("🏝️ איים ונופש", "🏝️ Islands") },
              { id: "culture", label: t("🏛️ תרבות והיסטוריה", "🏛️ Culture") },
              { id: "nature", label: t("🏔️ טבע ונופים", "🏔️ Nature") },
              { id: "culinary", label: t("🍷 קולינריה", "🍷 Culinary") },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setSelectedCategory(tab.id)}
                className={`px-4 py-2 rounded-full text-xs font-bold whitespace-nowrap transition-all min-h-[44px] cursor-pointer ${
                  selectedCategory === tab.id
                    ? "bg-ink text-canvas shadow-sm"
                    : "bg-surface text-ink-muted border border-hairline hover:border-hairline-strong hover:text-ink"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredDestinations.map((dest) => {
            const name = t(dest.heName, dest.enName);
            const country = t(dest.heCountry, dest.enCountry);
            return (
              <div
                key={dest.id}
                onClick={() => handleSelectQuickInspiration(`${name}, ${country}`, dest.durationDays)}
                className="group bg-surface rounded-3xl overflow-hidden border border-hairline hover:border-hairline-strong shadow-[var(--shadow-card)] hover:shadow-[var(--shadow-float)] transition-all duration-300 hover:-translate-y-1 cursor-pointer flex flex-col justify-between"
              >
                <div className="relative h-56 sm:h-64 w-full overflow-hidden">
                  <Image
                    src={dest.image}
                    alt={name}
                    fill
                    unoptimized
                    sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
                    className="object-cover group-hover:scale-105 transition-transform duration-700 ease-out"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/65 via-black/15 to-transparent" />

                  <div className="absolute top-3.5 start-3.5 end-3.5 flex items-center justify-between gap-2">
                    <span className="px-3 py-1 rounded-full bg-white/90 text-[#1C1917] backdrop-blur-md text-[11px] font-bold flex items-center gap-1.5 shadow-sm">
                      <Sparkles className="w-3 h-3 text-[#0F766E]" />
                      <span>{dest.moments} {t("רגעי מפתח", "highlights")}</span>
                    </span>
                    <span className="px-2.5 py-1 rounded-full bg-white/90 text-[#1C1917] backdrop-blur-md text-[11px] font-bold flex items-center gap-1 shadow-sm">
                      <Star className="w-3 h-3 text-amber-600 fill-amber-500" />
                      <span dir="ltr" className="tabular-nums">{dest.rating}</span>
                    </span>
                  </div>

                  <div className="absolute bottom-3 start-3.5 end-3.5 flex items-center justify-between gap-2 text-[11px] text-white">
                    <span className="bg-black/45 px-2.5 py-1 rounded-full backdrop-blur-sm flex items-center gap-1 truncate">
                      <Plane className="w-3 h-3 shrink-0" />
                      <span className="truncate">{t('מנתב"ג:', "From TLV:")} {t(dest.heFlightHours, dest.enFlightHours)}</span>
                    </span>
                    <span className="bg-black/45 backdrop-blur-sm font-semibold px-2.5 py-1 rounded-full text-[10px] shrink-0">
                      {dest.durationDays} {t("ימים", "days")}
                    </span>
                  </div>
                </div>

                <div className="p-5 sm:p-6 space-y-4 text-start flex-1 flex flex-col justify-between">
                  <div>
                    <div className="flex items-baseline justify-between gap-2">
                      <h3 className="text-2xl font-bold text-ink font-serif group-hover:text-brand transition-colors">
                        {name}
                      </h3>
                      <span className="text-xs font-medium text-ink-subtle shrink-0">{country}</span>
                    </div>
                    <p className="text-xs sm:text-sm text-ink-muted leading-relaxed mt-1.5">{t(dest.heTagline, dest.enTagline)}</p>
                  </div>

                  <div className="pt-3.5 border-t border-hairline flex items-center justify-between">
                    <div>
                      <span className="text-[11px] text-ink-subtle block">{t("עלות משוערת למסלול", "Estimated trip cost")}</span>
                      <span dir="ltr" className="font-bold text-ink text-lg tabular-nums">
                        {formatPrice(dest.estCostUsd)}
                      </span>
                    </div>
                    <div className="min-h-[42px] px-4 py-2 rounded-full bg-brand-soft text-brand text-xs font-bold group-hover:bg-brand group-hover:text-white dark:group-hover:text-slate-950 transition-all flex items-center gap-1.5">
                      <span>{t("בחר ותכנן", "Select & plan")}</span>
                      <DirArrow className={`w-3.5 h-3.5 transition-transform ${locale === "en" ? "group-hover:translate-x-0.5" : "group-hover:-translate-x-0.5"}`} />
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* MULTI-AGENT ORCHESTRATION COCKPIT */}
      <section className="bg-elevated/50 border-y border-hairline py-10 md:py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 space-y-10">
          <div className="text-center max-w-2xl mx-auto space-y-2.5">
            <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-surface border border-hairline text-brand text-xs font-bold">
              <Cpu className="w-3.5 h-3.5" />
              <span>{t("מומחים לכל שלב בטיול", "Specialists for every step")}</span>
            </div>
            <h2 className="text-3xl sm:text-4xl font-serif font-bold text-ink">
              {t("צוות של 36+ מומחי טיולים לשירותך", "A team of 36+ travel specialists")}
            </h2>
            <p className="text-sm text-ink-muted">
              {t(
                'במקום המלצה כללית אחת, כל היבט של החופשה נבדק ע"י מומחה ייעודי — טיסות, לינה, כשרות, מזג אוויר ותקציב — כדי למנוע הפתעות בדרך.',
                "Instead of one generic answer, every aspect — flights, stays, kosher, weather & budget — is checked by a dedicated agent."
              )}
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {AGENTS_TEAM.map((agent, idx) => {
              const Icon = agent.icon;
              return (
                <div
                  key={agent.id}
                  onMouseEnter={() => setActiveAgentCard(idx)}
                  className={`p-5 rounded-2xl border transition-all duration-300 flex flex-col justify-between text-start space-y-3 bg-surface ${
                    activeAgentCard === idx
                      ? "border-brand/50 shadow-[var(--shadow-float)] sm:-translate-y-0.5"
                      : "border-hairline shadow-[var(--shadow-card)] hover:border-hairline-strong"
                  }`}
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className={`p-2.5 rounded-xl ${agent.iconBg}`}>
                        <Icon className="w-5 h-5" />
                      </div>
                      <span className={`text-[10px] px-2.5 py-0.5 rounded-full border font-bold ${agent.badgeCls}`}>
                        {t(agent.heMetrics, agent.enMetrics)}
                      </span>
                    </div>
                    <div>
                      <h4 className="font-bold text-ink text-sm font-serif">{agent.name}</h4>
                      <span className="text-[11px] text-brand font-semibold">{t(agent.heRole, agent.enRole)}</span>
                    </div>
                    <p className="text-xs text-ink-muted leading-relaxed">{t(agent.heDesc, agent.enDesc)}</p>
                  </div>

                  <div className="pt-2.5 border-t border-hairline flex items-center justify-between text-[10px] text-ink-subtle">
                    <span className="flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-brand" />
                      {t("מוכן לשירותך", "Ready")}
                    </span>
                    <span>{t("מעודכן בזמן אמת", "Live")}</span>
                  </div>
                </div>
              );
            })}

            <div className="p-5 rounded-2xl border border-dashed border-brand/45 bg-brand-soft/60 flex flex-col justify-between text-start space-y-3">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="p-2.5 rounded-xl bg-brand text-white dark:text-slate-950">
                    <Calendar className="w-5 h-5" />
                  </div>
                  <span className="text-[10px] px-2.5 py-0.5 rounded-full border border-brand/30 bg-surface text-brand font-bold">
                    Google Workspace
                  </span>
                </div>
                <div>
                  <h4 className="font-bold text-ink text-sm font-serif">{t("סנכרון מלא לפלטפורמה שלך", "Full platform sync")}</h4>
                  <span className="text-[11px] text-brand font-semibold">Calendar · Docs · Resend</span>
                </div>
                <p className="text-xs text-ink-muted leading-relaxed">
                  {t(
                    "קבל את כל לוחות הזמנים ישירות ליומן Google שלך, מסמך תכנון משותף ושובר כרטיסים רשמי במייל.",
                    "Push your entire schedule to Google Calendar, get a shared planning doc, and receive formatted email vouchers."
                  )}
                </p>
              </div>
              <div className="pt-2.5 border-t border-brand/20 flex items-center justify-between text-[11px] text-brand font-bold">
                <span>{t("סנכרון בלחיצת כפתור", "One-click sync")}</span>
                <DirArrow className="w-3.5 h-3.5" />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* TLV HOLIDAY FLIGHT BOARD SPOTLIGHT */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 py-10 md:py-12">
        <div className="p-6 sm:p-10 rounded-3xl bg-gradient-to-l from-brand-soft via-surface to-amber-500/5 dark:to-amber-500/10 border border-hairline-strong shadow-[var(--shadow-card)] flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div className="space-y-3 max-w-2xl text-start">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-surface border border-hairline text-brand text-xs font-bold">
              <Sparkles className="w-3.5 h-3.5" />
              <span>{t('בלעדי: סוכן טיסות חגים מנתב"ג', "Exclusive: TLV Holiday Flight Board")}</span>
            </div>
            <h3 className="text-2xl sm:text-3xl font-serif font-bold text-ink tracking-tight">
              {t("מתכננים חופשה בפסח, שבועות, קיץ או סוכות?", "Planning Passover, Shavuot, Summer, or Sukkot travel?")}
            </h3>
            <p className="text-sm text-ink-muted leading-relaxed">
              {t(
                'סוכן נתב"ג החכם משווה את כל הטיסות מכל חברות התעופה הישראליות והזרות, בודק מועדי כניסת שבת וחג שבהם אל על וישראייר אינן טסות, מנרמל את עלויות הכבודה המלאות ובונה לוח המראות חי.',
                "Our TLV agent compares Israeli and foreign carriers, flags Shabbat/holiday no-fly windows, normalizes full baggage fees, and renders a live departure board."
              )}
            </p>
          </div>

          <Link
            href="/flights"
            className="editorial-btn-primary w-full md:w-auto shrink-0 min-h-[50px] px-7 rounded-full font-bold text-sm flex items-center justify-center gap-2.5"
          >
            <Plane className="w-4 h-4" />
            <span>{t("פתח את לוח המראות החגים", "Open Holiday Flight Board")}</span>
          </Link>
        </div>
      </section>

      {/* TRAVELER REVIEWS */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 py-10 md:py-16 space-y-10">
        <div className="text-center max-w-2xl mx-auto space-y-2.5">
          <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-brand-soft text-brand text-xs font-bold">
            <Users className="w-3.5 h-3.5" />
            <span>{t("חוויות מטיילים", "Traveler Stories")}</span>
          </div>
          <h2 className="text-3xl sm:text-4xl font-serif font-bold text-ink">
            {t("מה אומרים המטיילים שלנו?", "What our travelers say")}
          </h2>
          <p className="text-sm text-ink-muted">
            {t(
              'מעל 12,000 מסלולים שנבנו ע"י סוכני ה-AI ועזרו למטיילים ישראלים לחסוך זמן וכסף.',
              "Over 12,000 AI-planned trips helping travelers save hours and stay on budget."
            )}
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {TESTIMONIALS.map((review, idx) => {
            const name = t(review.heName, review.enName);
            return (
              <div
                key={idx}
                className="bg-surface rounded-3xl p-6 border border-hairline shadow-[var(--shadow-card)] flex flex-col justify-between space-y-5 text-start"
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-0.5 text-luxury">
                      {[...Array(review.stars)].map((_, i) => <Star key={i} className="w-3.5 h-3.5 fill-current" />)}
                    </div>
                    <span className="text-[10px] font-bold text-brand bg-brand-soft px-2.5 py-0.5 rounded-full">
                      {t("מטייל מאומת", "Verified")}
                    </span>
                  </div>
                  <p className="text-sm text-ink-muted leading-relaxed italic">&ldquo;{t(review.heQuote, review.enQuote)}&rdquo;</p>
                </div>

                <div className="pt-4 border-t border-hairline flex items-center gap-3">
                  <div className="relative w-11 h-11 rounded-full overflow-hidden border border-hairline shrink-0">
                    <Image src={review.avatar} alt={name} fill unoptimized className="object-cover" />
                  </div>
                  <div className="leading-tight">
                    <div className="font-bold text-sm text-ink">{name}</div>
                    <div className="text-xs text-ink-subtle">{t(review.heFrom, review.enFrom)} · {t(review.heDest, review.enDest)}</div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <VideoModal
        isOpen={isVideoModalOpen}
        onClose={() => setIsVideoModalOpen(false)}
        onStartPlanning={() => formRef.current?.scrollIntoView({ behavior: "smooth" })}
      />

      <Footer />
    </main>
  );
}
