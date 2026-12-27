"use client";

import React, { useState, useEffect, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import {
  User,
  Plane,
  ShieldCheck,
  CheckCircle2,
  Mail,
  FileText,
  Clock,
  Sparkles,
  LogOut,
  Send,
  Lock,
  Compass,
  Star,
  Settings,
  Check,
  TrendingUp,
  Eye,
  EyeOff,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useCurrency, CURRENCIES, CurrencyCode } from "@/context/CurrencyContext";
import { useLocale } from "@/context/LocaleContext";
import { getApiBaseUrl } from "@/utils/apiConfig";
import { loadOfflineVault, OfflineVaultEntry } from "@/utils/offlineVault";
import { PriceGuardShieldCard } from "@/components/track-h/PriceGuardShieldCard";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import MobileBottomSheet from "@/components/ui-v6/MobileBottomSheet";

interface BookingRecord {
  booking_ref: string;
  destination: string;
  duration_days: number;
  total_amount: number;
  currency: string;
  recipient_email: string;
  customer_name: string;
  payment_method: string;
  installments?: number;
  booking_date: string;
  status: string;
  flight_portion?: number;
  hotel_portion?: number;
}

function formatDateDdMmYyyy(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const day = String(d.getDate()).padStart(2, "0");
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const year = d.getFullYear();
  return `${day}/${month}/${year}`;
}

function ProfileContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, logout } = useAuth();
  const { currency, setCurrency, formatRaw } = useCurrency();
  const { t } = useLocale();

  const tabParam = searchParams.get("tab") || "bookings";
  const [activeTab, setActiveTab] = useState<
    "bookings" | "personal" | "saved" | "preferences" | "security"
  >((tabParam as any) || "bookings");

  const [bookings, setBookings] = useState<BookingRecord[]>([]);
  const [resendingRef, setResendingRef] = useState<string | null>(null);
  const [resendSuccess, setResendSuccess] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [passportNumber, setPassportNumber] = useState("");
  const [passportExpiry, setPassportExpiry] = useState("");
  const [birthDate, setBirthDate] = useState("");
  const [nationality, setNationality] = useState("ישראל (ישראלית)");
  const [showPassport, setShowPassport] = useState(false);
  const [personalSaveStatus, setPersonalSaveStatus] = useState<"idle" | "saved">("idle");

  const [seatingPreference, setSeatingPreference] = useState("window");
  const [dietary, setDietary] = useState("standard");
  const [autoBuffer, setAutoBuffer] = useState(true);
  const [emailNotifications, setEmailNotifications] = useState(true);
  const [prefSaveStatus, setPrefSaveStatus] = useState<"idle" | "saved">("idle");

  const [savedTrip, setSavedTrip] = useState<any>(null);
  const [savedTrips, setSavedTrips] = useState<any[]>([]);

  const [activeVoucher, setActiveVoucher] = useState<BookingRecord | null>(null);

  const [offlineVaultItems, setOfflineVaultItems] = useState<OfflineVaultEntry[]>([]);
  const [readinessMap, setReadinessMap] = useState<Record<string, any>>({});
  const [ragDocTitle, setRagDocTitle] = useState("");
  const [ragDocContent, setRagDocContent] = useState("");
  const [ragUploadStatus, setRagUploadStatus] = useState<"idle" | "uploading" | "done" | "error">("idle");

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || "");
      setEmail(user.email || "");
    }

    try {
      const storedPersonal = localStorage.getItem("wanderlust_user_profile_details");
      if (storedPersonal) {
        const parsed = JSON.parse(storedPersonal);
        if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
          if (typeof parsed.phone === "string") setPhone(parsed.phone);
          if (typeof parsed.passportNumber === "string") setPassportNumber(parsed.passportNumber);
          if (typeof parsed.passportExpiry === "string") setPassportExpiry(parsed.passportExpiry);
          if (typeof parsed.birthDate === "string") setBirthDate(parsed.birthDate);
          if (typeof parsed.nationality === "string") setNationality(parsed.nationality);
        }
      }
    } catch {}

    try {
      const storedPref = localStorage.getItem("wanderlust_user_preferences");
      if (storedPref) {
        const parsed = JSON.parse(storedPref);
        if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
          if (typeof parsed.seatingPreference === "string") setSeatingPreference(parsed.seatingPreference);
          if (typeof parsed.dietary === "string") setDietary(parsed.dietary);
          if (typeof parsed.autoBuffer === "boolean") setAutoBuffer(parsed.autoBuffer);
          if (typeof parsed.emailNotifications === "boolean") setEmailNotifications(parsed.emailNotifications);
        }
      }
    } catch {}

    let localBookings: BookingRecord[] = [];
    try {
      const storedBookings = localStorage.getItem("wanderlust_user_bookings");
      if (storedBookings) {
        const parsed = JSON.parse(storedBookings);
        if (Array.isArray(parsed)) {
          localBookings = parsed.filter((item) => item && typeof item === "object");
          setBookings(localBookings);
        }
      }
    } catch {}

    let localTrip: any = null;
    try {
      const lastTrip = localStorage.getItem("wanderlust_last_planned_trip");
      if (lastTrip) {
        const parsedTrip = JSON.parse(lastTrip);
        if (parsedTrip && typeof parsedTrip === "object" && typeof parsedTrip.destination === "string") {
          localTrip = parsedTrip;
          setSavedTrip(parsedTrip);
          setSavedTrips([parsedTrip]);
        }
      }
    } catch {}

    const syncFromBackend = async () => {
      try {
        const apiBase = getApiBaseUrl();
        const token = localStorage.getItem("wanderlust_auth_token");
        const headers: Record<string, string> = {};
        if (token) headers.Authorization = `Bearer ${token}`;
        const emailQuery = user?.email ? `?email=${encodeURIComponent(user.email)}` : "";

        const [bookingsRes, tripsRes, prefsRes] = await Promise.allSettled([
          fetch(`${apiBase}/api/v1/bookings${emailQuery}`, { headers }),
          fetch(`${apiBase}/api/v1/trips/history${emailQuery}`, { headers }),
          fetch(`${apiBase}/api/v1/profile/preferences`, { headers }),
        ]);

        loadOfflineVault().then(setOfflineVaultItems).catch(() => {});

        if (prefsRes.status === "fulfilled" && prefsRes.value.ok) {
          const pJson = await prefsRes.value.json();
          if (pJson?.seating_preference) setSeatingPreference(pJson.seating_preference);
          if (pJson?.dietary) setDietary(pJson.dietary);
          if (pJson?.passport_expiry) setPassportExpiry(pJson.passport_expiry);
        }

        if (bookingsRes.status === "fulfilled" && bookingsRes.value.ok) {
          const bJson = await bookingsRes.value.json();
          const dbBookings: BookingRecord[] = Array.isArray(bJson?.bookings) ? bJson.bookings : [];
          if (dbBookings.length > 0 || localBookings.length > 0) {
            const mergedMap = new Map<string, BookingRecord>();
            for (const item of dbBookings) {
              if (item?.booking_ref) mergedMap.set(item.booking_ref, item);
            }
            for (const item of localBookings) {
              if (item?.booking_ref && !mergedMap.has(item.booking_ref)) {
                mergedMap.set(item.booking_ref, item);
              }
            }
            const merged = Array.from(mergedMap.values());
            setBookings(merged);
            try {
              localStorage.setItem("wanderlust_user_bookings", JSON.stringify(merged));
            } catch {}
          } else if (dbBookings.length === 0 && localBookings.length === 0) {
            setBookings([
              {
                booking_ref: "WNDR-782914",
                destination: "באלי, אינדונזיה",
                duration_days: 8,
                total_amount: 1750,
                currency: "USD",
                recipient_email: user?.email || "traveler@example.com",
                customer_name: user?.full_name || "ישראל ישראלי",
                payment_method: "card",
                installments: 1,
                booking_date: new Date(Date.now() - 1000 * 60 * 60 * 24 * 3).toISOString(),
                status: "CONFIRMED",
                flight_portion: 665,
                hotel_portion: 735,
              },
            ]);
          }
        }

        if (tripsRes.status === "fulfilled" && tripsRes.value.ok) {
          const tJson = await tripsRes.value.json();
          const dbTrips = Array.isArray(tJson?.trips) ? tJson.trips : [];
          if (dbTrips.length > 0) {
            const mapped = dbTrips.map((t: any) => ({
              session_id: t.session_id,
              destination: t.destination,
              duration_days: t.duration_days,
              total_estimated_usd: t.total_estimated,
              markdown_plan: t.markdown_plan || "",
              budget_status: t.budget_status,
              created_at: t.created_at,
            }));
            setSavedTrips(mapped);
            setSavedTrip(mapped[0]);
          } else if (localTrip) {
            setSavedTrips([localTrip]);
          }
        }
      } catch {}
    };

    if (user?.email || localStorage.getItem("wanderlust_auth_token")) {
      syncFromBackend();
    } else if (localBookings.length === 0) {
      setBookings([
        {
          booking_ref: "WNDR-782914",
          destination: "באלי, אינדונזיה",
          duration_days: 8,
          total_amount: 1750,
          currency: "USD",
          recipient_email: "traveler@example.com",
          customer_name: "ישראל ישראלי",
          payment_method: "card",
          installments: 1,
          booking_date: new Date(Date.now() - 1000 * 60 * 60 * 24 * 3).toISOString(),
          status: "CONFIRMED",
          flight_portion: 665,
          hotel_portion: 735,
        },
      ]);
    }
  }, [user]);

  const handleSavePersonal = (e: React.FormEvent) => {
    e.preventDefault();
    try {
      localStorage.setItem(
        "wanderlust_user_profile_details",
        JSON.stringify({ phone, passportNumber, passportExpiry, birthDate, nationality })
      );
      setPersonalSaveStatus("saved");
      setTimeout(() => setPersonalSaveStatus("idle"), 3000);
    } catch {}
  };

  const handleSavePreferences = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      localStorage.setItem(
        "wanderlust_user_preferences",
        JSON.stringify({ seatingPreference, dietary, autoBuffer, emailNotifications })
      );
    } catch {}

    try {
      const apiBase = getApiBaseUrl();
      const token = localStorage.getItem("wanderlust_auth_token");
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (token) headers.Authorization = `Bearer ${token}`;
      await fetch(`${apiBase}/api/v1/profile/preferences`, {
        method: "PUT",
        headers,
        body: JSON.stringify({
          seating_preference: seatingPreference,
          dietary,
          passport_expiry: passportExpiry || undefined,
          auto_buffer_10pct: autoBuffer,
          email_notifications: emailNotifications,
        }),
      });
    } catch {}

    setPrefSaveStatus("saved");
    setTimeout(() => setPrefSaveStatus("idle"), 3000);
  };

  const handleLoadReadiness = async (bookingRef: string) => {
    const apiBase = getApiBaseUrl();
    try {
      const res = await fetch(`${apiBase}/api/v1/bookings/${encodeURIComponent(bookingRef)}/readiness`);
      if (res.ok) {
        const data = await res.json();
        setReadinessMap((prev) => ({ ...prev, [bookingRef]: data }));
      }
    } catch {}
  };

  const handleUploadPersonalRag = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ragDocTitle.trim() || !ragDocContent.trim()) return;
    setRagUploadStatus("uploading");
    const apiBase = getApiBaseUrl();
    try {
      const token = localStorage.getItem("wanderlust_auth_token");
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (token) headers.Authorization = `Bearer ${token}`;
      const res = await fetch(`${apiBase}/api/v1/knowledge/ingest-personal`, {
        method: "POST",
        headers,
        body: JSON.stringify({ title: ragDocTitle, content: ragDocContent }),
      });
      if (res.ok) {
        setRagUploadStatus("done");
        setRagDocTitle("");
        setRagDocContent("");
      } else {
        setRagUploadStatus("error");
      }
    } catch {
      setRagUploadStatus("error");
    }
  };

  const handleResendVoucher = async (booking: BookingRecord) => {
    setResendingRef(booking.booking_ref);
    try {
      const apiBase = getApiBaseUrl();
      await fetch(`${apiBase}/api/v1/workspace/booking-confirmation`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          booking_ref: booking.booking_ref,
          destination: booking.destination,
          duration_days: booking.duration_days,
          total_amount: booking.total_amount,
          currency: booking.currency,
          recipient_email: booking.recipient_email,
          customer_name: booking.customer_name,
          flight_portion: booking.flight_portion,
          hotel_portion: booking.hotel_portion,
          payment_method: booking.payment_method,
          installments: booking.installments,
        }),
      });
      setResendSuccess(booking.booking_ref);
      setTimeout(() => setResendSuccess(null), 4000);
    } catch (err) {
      console.warn("Could not resend voucher:", err);
    } finally {
      setResendingRef(null);
    }
  };

  const savedCount = savedTrips.length > 0 ? savedTrips.length : savedTrip ? 1 : 0;

  return (
    <EditorialPageShell maxWidthClass="max-w-7xl">
      <div className="pt-6 sm:pt-8 space-y-6 sm:space-y-8">
        {/* Profile Header Banner */}
        <section className="editorial-card rounded-3xl p-5 sm:p-8">
          <div className="flex flex-col md:flex-row items-center md:items-start justify-between gap-5 sm:gap-6">
            <div className="flex flex-col sm:flex-row items-center gap-4 sm:gap-5 text-center sm:text-start">
              <div className="relative shrink-0">
                {user?.picture ? (
                  <img
                    src={user.picture}
                    alt={user.full_name || "User"}
                    className="w-20 h-20 sm:w-24 sm:h-24 rounded-3xl object-cover border-2 border-brand shadow-md"
                    referrerPolicy="no-referrer"
                  />
                ) : (
                  <div className="w-20 h-20 sm:w-24 sm:h-24 rounded-3xl bg-brand text-white dark:text-slate-950 font-serif font-bold text-3xl sm:text-4xl flex items-center justify-center shadow-md">
                    {(user?.full_name || user?.email || "W")[0].toUpperCase()}
                  </div>
                )}
                <span className="absolute -bottom-1.5 -end-1.5 p-1.5 rounded-xl bg-emerald-600 text-white shadow-sm border-2 border-surface">
                  <Check className="w-3 h-3 stroke-[3]" />
                </span>
              </div>

              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
                  <h1 className="text-2xl sm:text-3xl font-serif font-bold text-ink tracking-tight">
                    {user?.full_name || t("מטייל Wanderlust", "Wanderlust Traveler")}
                  </h1>
                  <span className="editorial-pill px-3 py-0.5 rounded-full bg-brand-soft border border-brand/25 text-brand text-[11px] font-bold">
                    {t("חבר VIP מועדון נוסעים", "VIP Club Member")}
                  </span>
                </div>

                {user?.email && (
                  <p className="text-xs sm:text-sm text-ink-muted font-mono break-all" dir="ltr">
                    {user.email}
                  </p>
                )}

                <div className="flex flex-wrap items-center justify-center sm:justify-start gap-x-3 gap-y-1 pt-0.5 text-xs text-ink-subtle">
                  <span className="flex items-center gap-1.5">
                    <ShieldCheck className="w-3.5 h-3.5 text-brand" />
                    <span>
                      {user?.auth_provider === "google" ? t("אימות מלא מול Google", "Verified via Google") : t("חשבון מאומת", "Verified Account")}
                    </span>
                  </span>
                  <span>•</span>
                  <span>{t("הצטרף ב-2026", "Member since 2026")}</span>
                </div>
              </div>
            </div>

            <div className="flex items-center justify-center w-full md:w-auto gap-2.5">
              <button
                type="button"
                onClick={() => router.push("/#planner-form")}
                className="editorial-btn-primary flex-1 md:flex-initial min-h-[44px] px-5 py-2.5 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center justify-center gap-2 transition cursor-pointer"
              >
                <Compass className="w-4 h-4" />
                <span>{t("תכנן טיול חדש", "Plan new trip")}</span>
              </button>

              <button
                type="button"
                onClick={logout}
                className="min-h-[44px] px-4 py-2.5 rounded-2xl bg-rose-500/10 hover:bg-rose-500/20 text-rose-800 dark:text-rose-300 border border-rose-600/25 text-xs font-semibold flex items-center gap-2 transition cursor-pointer"
                title={t("התנתק מהחשבון", "Sign out")}
              >
                <LogOut className="w-4 h-4" />
                <span>{t("התנתק", "Sign out")}</span>
              </button>
            </div>
          </div>

          {/* Stats Strip */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-6 mt-6 border-t border-hairline text-start">
            <div className="p-3.5 rounded-2xl bg-elevated border border-hairline">
              <div className="flex items-center justify-between text-ink-subtle text-[11px] mb-1">
                <span>{t("הזמנות מאושרות", "Confirmed Bookings")}</span>
                <Plane className="w-3.5 h-3.5 text-brand" />
              </div>
              <div dir="ltr" className="text-xl font-bold text-ink tabular-nums text-start">
                {bookings.length}
              </div>
            </div>

            <div className="p-3.5 rounded-2xl bg-elevated border border-hairline">
              <div className="flex items-center justify-between text-ink-subtle text-[11px] mb-1">
                <span>{t("מסלולים שמורים", "Saved Itineraries")}</span>
                <FileText className="w-3.5 h-3.5 text-brand" />
              </div>
              <div dir="ltr" className="text-xl font-bold text-ink tabular-nums text-start">
                {savedCount}
              </div>
            </div>

            <div className="p-3.5 rounded-2xl bg-elevated border border-hairline">
              <div className="flex items-center justify-between text-ink-subtle text-[11px] mb-1">
                <span>{t("חיסכון מוערך ב-AI", "Est. AI Savings")}</span>
                <TrendingUp className="w-3.5 h-3.5 text-emerald-700 dark:text-emerald-400" />
              </div>
              <div
                dir="ltr"
                className="text-xl font-bold text-emerald-700 dark:text-emerald-300 tabular-nums text-start"
              >
                ₪4,850
              </div>
            </div>

            <div className="p-3.5 rounded-2xl bg-elevated border border-hairline">
              <div className="flex items-center justify-between text-ink-subtle text-[11px] mb-1">
                <span>{t("נקודות מועדון", "Club Points")}</span>
                <Star className="w-3.5 h-3.5 text-luxury" />
              </div>
              <div className="text-xl font-bold text-luxury tabular-nums">{t("1,250 מייל", "1,250 mi")}</div>
            </div>
          </div>
        </section>

        {/* Navigation Tabs */}
        <nav className="snap-strip no-scrollbar gap-2 pb-2 border-b border-hairline">
          {[
            { id: "bookings", label: t("ההזמנות והכרטיסים שלי", "Bookings & Tickets"), icon: Plane, count: bookings.length },
            { id: "personal", label: t("פרטים אישיים ודרכון", "Personal & Passport"), icon: User },
            { id: "saved", label: t("מסלולים שמורים", "Saved Trips"), icon: FileText, count: savedCount },
            { id: "preferences", label: t("העדפות נסיעה וסוכנים", "Preferences & AI"), icon: Settings },
            { id: "security", label: t("אבטחה והתחברות", "Security & Auth"), icon: Lock },
          ].map((tab) => {
            const Icon = tab.icon;
            const isCurrent = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id as any)}
                className={`shrink-0 min-h-[44px] px-4 py-2.5 rounded-2xl text-xs font-bold transition flex items-center gap-2 whitespace-nowrap border cursor-pointer ${
                  isCurrent
                    ? "bg-brand-soft text-brand border-brand/40 shadow-sm"
                    : "bg-surface text-ink-muted border-hairline hover:bg-elevated hover:text-ink"
                }`}
              >
                <Icon className={`w-4 h-4 ${isCurrent ? "text-brand" : "text-ink-subtle"}`} />
                <span>{tab.label}</span>
                {tab.count !== undefined && tab.count > 0 && (
                  <span className="px-2 py-0.5 rounded-full bg-surface text-ink border border-hairline text-[10px] tabular-nums">
                    {tab.count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* TAB 1: MY BOOKINGS & TICKETS */}
        {activeTab === "bookings" && (
          <div className="space-y-5 text-start">
            <div>
              <h2 className="text-xl sm:text-2xl font-serif font-bold text-ink">
                {t("ההזמנות ושוברי הנסיעה שלך", "Your Bookings & Travel Vouchers")}
              </h2>
              <p className="text-xs sm:text-sm text-ink-muted mt-0.5">
                {t(
                  "כל ההזמנות שבוצעו באתר כולל שובר כרטוס, סימוכין בינלאומי ואפשרות שיגור מחודש למייל.",
                  "All confirmed bookings with voucher details, international reference, and one-tap email resend."
                )}
              </p>
            </div>

            {resendSuccess && (
              <div className="p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-600/25 text-emerald-800 dark:text-emerald-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>
                  {t("שובר ההזמנה (סימוכין ", "Voucher (ref ")}
                  <span dir="ltr" className="font-mono font-bold">{resendSuccess}</span>
                  {t(") שוגר בהצלחה מחדש לתיבת הדואר שלך!", ") was re-sent to your inbox!")}
                </span>
              </div>
            )}

            {bookings.length === 0 ? (
              <div className="editorial-card rounded-3xl p-8 sm:p-12 text-center space-y-4">
                <div className="w-16 h-16 rounded-full bg-elevated flex items-center justify-center mx-auto text-ink-subtle">
                  <Plane className="w-8 h-8" />
                </div>
                <h3 className="font-serif text-lg font-bold text-ink">{t("עדיין אין לך הזמנות פעילות", "No active bookings yet")}</h3>
                <p className="text-xs sm:text-sm text-ink-muted max-w-sm mx-auto">
                  {t(
                    "מתכננים חופשה? תנו ל-36+ מומחי הנסיעות שלנו לבנות עבורכם את המסלול המושלם עם טיסות מאומתות ומלונות מובילים.",
                    "Planning a getaway? Let our 36+ AI travel specialists craft your perfect itinerary."
                  )}
                </p>
                <button
                  type="button"
                  onClick={() => router.push("/#planner-form")}
                  className="editorial-btn-primary min-h-[44px] px-6 py-2.5 rounded-full bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold transition cursor-pointer"
                >
                  {t("התחל תכנון טיול עכשיו", "Start planning now")}
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-4">
                {bookings.map((b, idx) => (
                  <article
                    key={idx}
                    className="editorial-card rounded-3xl p-5 sm:p-6 hover:border-brand/40 transition flex flex-col gap-4 text-start"
                  >
                    <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                      <div className="space-y-2.5 min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            dir="ltr"
                            className="font-mono text-xs font-bold text-brand bg-brand-soft border border-brand/25 px-3 py-1 rounded-full tabular-nums"
                          >
                            {b.booking_ref}
                          </span>
                          <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border border-emerald-600/25 text-[11px] font-bold flex items-center gap-1">
                            <CheckCircle2 className="w-3 h-3" />
                            <span>{t("כרטיסים ושובר הונפקו", "Confirmed & ticketed")}</span>
                          </span>
                          <span className="text-xs text-ink-subtle">
                            {t("הוזמן ב-", "Booked on ")}
                            <span dir="ltr" className="tabular-nums font-medium">
                              {formatDateDdMmYyyy(b.booking_date)}
                            </span>
                          </span>
                        </div>

                        <div>
                          <h3 className="text-lg sm:text-xl font-serif font-bold text-ink">
                            {t(`חופשת נופש ב-${b.destination} (${b.duration_days} ימים)`, `Trip to ${b.destination} (${b.duration_days} days)`)}
                          </h3>
                          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-muted mt-1.5">
                            <span>
                              {t("נוסע ראשי:", "Lead traveler:")} <strong className="text-ink">{b.customer_name}</strong>
                            </span>
                            <span className="hidden sm:inline text-hairline-strong">•</span>
                            <span>
                              {t("אימייל:", "Email:")}{" "}
                              <strong className="text-brand font-mono break-all" dir="ltr">
                                {b.recipient_email}
                              </strong>
                            </span>
                            <span className="hidden sm:inline text-hairline-strong">•</span>
                            <span>
                              {t("תשלום:", "Payment:")}{" "}
                              {b.payment_method === "card"
                                ? t("כרטיס אשראי", "Card")
                                : b.payment_method === "apple_pay"
                                ? "Apple Pay"
                                : b.payment_method === "google_pay"
                                ? "Google Pay"
                                : t("ביט bit", "bit")}
                              {b.installments && b.installments > 1 ? ` (${b.installments} ${t("תשלומים", "installments")})` : ""}
                            </span>
                          </div>
                        </div>
                      </div>

                      <div className="flex flex-col sm:flex-row sm:items-center justify-between lg:justify-end gap-3 pt-3 lg:pt-0 border-t lg:border-t-0 border-hairline shrink-0">
                        <div className="text-start sm:text-end">
                          <span className="text-[11px] text-ink-subtle block">{t("סכום שחויב:", "Amount charged:")}</span>
                          <span
                            dir="ltr"
                            className="text-xl font-bold text-brand tabular-nums inline-block"
                          >
                            {formatRaw(b.total_amount, true)}
                          </span>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            type="button"
                            onClick={() => handleLoadReadiness(b.booking_ref)}
                            className="min-h-[44px] px-3.5 rounded-xl bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-600/25 text-indigo-800 dark:text-indigo-200 text-xs font-bold transition flex items-center gap-1.5 cursor-pointer"
                          >
                            <Clock className="w-3.5 h-3.5" />
                            <span>{t("ציר מוכנות", "Readiness")}</span>
                          </button>

                          <button
                            type="button"
                            onClick={() => setActiveVoucher(b)}
                            className="min-h-[44px] px-3.5 rounded-xl bg-elevated hover:bg-surface border border-hairline text-ink text-xs font-bold transition flex items-center gap-1.5 cursor-pointer"
                          >
                            <FileText className="w-3.5 h-3.5 text-brand" />
                            <span>{t("צפה בשובר", "View voucher")}</span>
                          </button>

                          <button
                            type="button"
                            disabled={resendingRef === b.booking_ref}
                            onClick={() => handleResendVoucher(b)}
                            className="editorial-btn-primary min-h-[44px] px-4 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center gap-1.5 transition disabled:opacity-50 cursor-pointer"
                          >
                            {resendingRef === b.booking_ref ? (
                              <span>{t("שולח...", "Sending...")}</span>
                            ) : (
                              <>
                                <Send className="w-3.5 h-3.5" />
                                <span>{t("שלח למייל", "Resend email")}</span>
                              </>
                            )}
                          </button>
                        </div>
                      </div>
                    </div>

                    {readinessMap[b.booking_ref]?.milestones && (
                      <div className="pt-4 border-t border-hairline grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 text-xs">
                        {readinessMap[b.booking_ref].milestones.map((step: any, sIdx: number) => (
                          <div
                            key={sIdx}
                            className="p-3 rounded-2xl bg-indigo-500/10 border border-indigo-600/20"
                          >
                            <div className="font-bold text-indigo-900 dark:text-indigo-200">
                              {step.window} — {step.title}
                            </div>
                            <div className="text-ink-muted mt-1">{step.details}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </article>
                ))}
              </div>
            )}

            {/* Offline Travel Vault */}
            <div className="editorial-card rounded-3xl p-5 sm:p-6 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-ink flex items-center gap-2">
                  <Lock className="w-4 h-4 text-brand" />
                  <span>{t("כספת נסיעות אופליין (IndexedDB Offline Vault)", "Offline Travel Vault (IndexedDB)")}</span>
                </h3>
                <span className="text-xs text-ink-subtle tabular-nums">
                  {offlineVaultItems.length} {t("פריטים שמורים מקומית", "saved locally")}
                </span>
              </div>
              {offlineVaultItems.length > 0 ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {offlineVaultItems.map((item) => (
                    <div
                      key={item.id}
                      className="p-3.5 rounded-2xl bg-elevated border border-hairline text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-ink">{item.destination}</span>
                        <span dir="ltr" className="font-mono text-brand tabular-nums">
                          {item.bookingRef || item.id}
                        </span>
                      </div>
                      <div className="text-ink-muted">{item.summaryText || item.savedAt}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-ink-muted">
                  {t(
                    "ניתן לשמור כל הזמנה מאושרת לכספת האופליין לצפייה גם ללא חיבור לאינטרנט בטיסה.",
                    "Save any confirmed booking to your offline vault to view it in flight with no signal."
                  )}
                </p>
              )}
            </div>

            <PriceGuardShieldCard />
          </div>
        )}

        {/* TAB 2: PERSONAL & PASSPORT DETAILS */}
        {activeTab === "personal" && (
          <form
            onSubmit={handleSavePersonal}
            className="editorial-card rounded-3xl p-5 sm:p-8 space-y-6 text-start"
          >
            <div className="border-b border-hairline pb-4">
              <h2 className="text-xl font-serif font-bold text-ink">{t("פרטי נוסע ראשי ודרכון", "Lead Traveler & Passport")}</h2>
              <p className="text-xs sm:text-sm text-ink-muted mt-0.5">
                {t("פרטים אלו נשמרים בדפדפן שלך ומאכלסים אוטומטית את שלב הסליקה וההזמנה.", "Stored locally in your browser to autofill checkout.")}
              </p>
            </div>

            {personalSaveStatus === "saved" && (
              <div className="p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-600/25 text-emerald-800 dark:text-emerald-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{t("פרטי הנוסע והדרכון נשמרו בהצלחה!", "Traveler & passport details saved!")}</span>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 sm:gap-5">
              <div>
                <label className="block text-xs text-ink-muted mb-1.5 font-semibold">
                  {t("שם מלא (באנגלית ובעברית):", "Full name (as on passport):")}
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder={t("ישראל ישראלי / ISRAEL ISRAELI", "ALEX COHEN")}
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm focus:outline-none focus:border-brand focus:bg-surface transition"
                />
              </div>

              <div>
                <label className="block text-xs text-ink-muted mb-1.5 font-semibold">{t("כתובת אימייל:", "Email address:")}</label>
                <input
                  type="email"
                  required
                  value={email}
                  disabled
                  dir="ltr"
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated/60 border border-hairline text-ink-subtle text-sm font-mono cursor-not-allowed"
                />
              </div>

              <div>
                <label className="block text-xs text-ink-muted mb-1.5 font-semibold">
                  {t("טלפון נייד לקבלת הודעות חופשה:", "Mobile phone for trip alerts:")}
                </label>
                <input
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="050-1234567"
                  dir="ltr"
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm font-mono tabular-nums focus:outline-none focus:border-brand focus:bg-surface transition"
                />
              </div>

              <div>
                <label className="block text-xs text-ink-muted mb-1.5 font-semibold">{t("אזרחות:", "Nationality:")}</label>
                <input
                  type="text"
                  value={nationality}
                  onChange={(e) => setNationality(e.target.value)}
                  placeholder={t("ישראלית", "Israeli")}
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm focus:outline-none focus:border-brand focus:bg-surface transition"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="text-xs text-ink-muted font-semibold">{t("מספר דרכון:", "Passport number:")}</label>
                  <button
                    type="button"
                    onClick={() => setShowPassport(!showPassport)}
                    className="text-[11px] font-semibold text-brand flex items-center gap-1 hover:underline cursor-pointer"
                  >
                    {showPassport ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                    <span>{showPassport ? t("הסתר", "Hide") : t("הצג", "Show")}</span>
                  </button>
                </div>
                <input
                  type={showPassport ? "text" : "password"}
                  value={passportNumber}
                  onChange={(e) => setPassportNumber(e.target.value)}
                  placeholder="A12345678"
                  dir="ltr"
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm font-mono focus:outline-none focus:border-brand focus:bg-surface transition"
                />
              </div>

              <div>
                <label className="block text-xs text-ink-muted mb-1.5 font-semibold">
                  {t("תוקף דרכון (חייב 6 חודשים ממועד הטיול):", "Passport expiry (6+ months rule):")}
                </label>
                <input
                  type="date"
                  value={passportExpiry}
                  onChange={(e) => setPassportExpiry(e.target.value)}
                  dir="ltr"
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink text-sm tabular-nums focus:outline-none focus:border-brand focus:bg-surface transition"
                />
              </div>
            </div>

            <div className="pt-4 border-t border-hairline flex justify-end">
              <button
                type="submit"
                className="editorial-btn-primary w-full sm:w-auto min-h-[44px] px-6 py-3 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center justify-center gap-2 transition cursor-pointer"
              >
                <Check className="w-4 h-4" />
                <span>{t("שמור פרטים לשימוש בהזמנות עתידיות", "Save details for future bookings")}</span>
              </button>
            </div>
          </form>
        )}

        {/* TAB 3: SAVED ITINERARIES */}
        {activeTab === "saved" && (
          <div className="space-y-4 text-start">
            <div>
              <h2 className="text-xl font-serif font-bold text-ink">{t("מסלולים שתוכננו ונשמרו", "Planned & Saved Itineraries")}</h2>
              <p className="text-xs sm:text-sm text-ink-muted mt-0.5">
                {t("המסלולים האחרונים שיוצרו עבורך על ידי סוכני ה-AI של Wanderlust.", "Your recent itineraries generated by Wanderlust AI.")}
              </p>
            </div>

            {savedTrips.length > 0 ? (
              <div className="space-y-4">
                {savedTrips.map((trip, idx) => (
                  <article key={trip.session_id || idx} className="editorial-card rounded-3xl p-5 sm:p-6 space-y-4">
                    <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                      <div>
                        <span className="editorial-pill text-[11px] px-3 py-0.5 rounded-full bg-brand-soft text-brand border border-brand/25 font-bold">
                          {t("מסלול AI מוכן", "AI Plan Ready")}
                        </span>
                        <h3 className="text-xl font-serif font-bold text-ink mt-2">
                          {trip.destination} • {trip.duration_days} {t("ימים", "days")}
                        </h3>
                        <p className="text-xs text-ink-muted mt-0.5">
                          {t("תקציב משוער:", "Est. budget:")}{" "}
                          <span dir="ltr" className="tabular-nums font-semibold text-ink">
                            ${trip.total_estimated_usd?.toLocaleString() || "2,400"}
                          </span>
                        </p>
                      </div>

                      <button
                        type="button"
                        onClick={() =>
                          router.push(
                            `/?destination=${encodeURIComponent(trip.destination)}&duration=${trip.duration_days}`
                          )
                        }
                        className="editorial-btn-primary w-full sm:w-auto min-h-[44px] px-5 py-2.5 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center justify-center gap-2 transition cursor-pointer"
                      >
                        <Compass className="w-4 h-4" />
                        <span>{t("פתח והמשך תכנון", "Open & continue")}</span>
                      </button>
                    </div>

                    {trip.markdown_plan && (
                      <div className="p-4 rounded-2xl bg-elevated border border-hairline text-xs text-ink-muted max-h-48 overflow-y-auto leading-relaxed">
                        <pre className="whitespace-pre-wrap font-sans text-xs">
                          {trip.markdown_plan.slice(0, 500)}...
                        </pre>
                      </div>
                    )}
                  </article>
                ))}
              </div>
            ) : (
              <div className="editorial-card rounded-3xl p-10 text-center space-y-3">
                <FileText className="w-10 h-10 text-ink-subtle mx-auto" />
                <h3 className="font-serif text-base font-bold text-ink">{t("אין מסלולים שמורים כרגע", "No saved itineraries yet")}</h3>
                <p className="text-xs text-ink-muted">
                  {t("השתמשו במנוע החיפוש בדף הבית כדי לתכנן מסלול ראשון.", "Use the planner on the home page to generate your first trip.")}
                </p>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: TRAVEL PREFERENCES & AI AGENTS */}
        {activeTab === "preferences" && (
          <div className="space-y-6">
            <form
              onSubmit={handleSavePreferences}
              className="editorial-card rounded-3xl p-5 sm:p-8 space-y-6 text-start"
            >
              <div className="border-b border-hairline pb-4">
                <h2 className="text-xl font-serif font-bold text-ink">
                  {t("העדפות מסע וסוכני בינה מלאכותית", "Travel & AI Agent Preferences")}
                </h2>
                <p className="text-xs sm:text-sm text-ink-muted mt-0.5">
                  {t("הגדרות אלו ינחו את 36+ הסוכנים בכל תכנון עתידי שתבצע באתר.", "These defaults guide all 36+ agents on future trip plans.")}
                </p>
              </div>

              {prefSaveStatus === "saved" && (
                <div className="p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-600/25 text-emerald-800 dark:text-emerald-300 text-xs flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>{t("העדפות המסע עודכנו בהצלחה!", "Preferences updated!")}</span>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
                <div>
                  <label className="block text-xs text-ink-muted mb-2 font-semibold">
                    {t("העדפת הושבה בטיסות:", "Seat preference:")}
                  </label>
                  <div className="grid grid-cols-2 gap-2">
                    {[
                      { id: "window", label: t("חלון (Window)", "Window") },
                      { id: "aisle", label: t("מעבר (Aisle)", "Aisle") },
                    ].map((s) => (
                      <button
                        key={s.id}
                        type="button"
                        onClick={() => setSeatingPreference(s.id)}
                        className={`min-h-[44px] py-2.5 px-3 rounded-xl border text-xs font-bold transition cursor-pointer ${
                          seatingPreference === s.id
                            ? "bg-brand-soft text-brand border-brand/50"
                            : "bg-elevated text-ink-muted border-hairline hover:bg-surface hover:text-ink"
                        }`}
                      >
                        {s.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-xs text-ink-muted mb-2 font-semibold">
                    {t("העדפות תזונה וקולינריה:", "Dietary preference:")}
                  </label>
                  <select
                    value={dietary}
                    onChange={(e) => setDietary(e.target.value)}
                    className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink text-sm focus:outline-none focus:border-brand focus:bg-surface transition"
                  >
                    <option value="standard" className="bg-surface text-ink">{t("הכל / ללא הגבלות", "No restrictions")}</option>
                    <option value="kosher" className="bg-surface text-ink">{t("כשר (Kosher-Friendly)", "Kosher-Friendly")}</option>
                    <option value="vegetarian" className="bg-surface text-ink">{t("צמחוני (Vegetarian)", "Vegetarian")}</option>
                    <option value="vegan" className="bg-surface text-ink">{t("טבעוני (Vegan)", "Vegan")}</option>
                    <option value="gluten_free" className="bg-surface text-ink">{t("ללא גלוטן (Gluten-Free)", "Gluten-Free")}</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs text-ink-muted mb-2 font-semibold">
                    {t("מטבע תצוגה מועדף:", "Preferred display currency:")}
                  </label>
                  <div className="grid grid-cols-3 gap-2">
                    {(["ILS", "USD", "EUR"] as CurrencyCode[]).map((code) => {
                      const item = CURRENCIES[code];
                      const isSelected = currency === code;
                      return (
                        <button
                          key={code}
                          type="button"
                          onClick={() => setCurrency(code)}
                          className={`min-h-[44px] p-2.5 rounded-xl border text-xs font-bold transition flex items-center justify-center gap-1.5 cursor-pointer ${
                            isSelected
                              ? "bg-brand-soft text-brand border-brand/50 shadow-sm"
                              : "bg-elevated text-ink-muted border-hairline hover:bg-surface hover:text-ink"
                          }`}
                        >
                          <span>{item.flag}</span>
                          <span>{item.label}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="space-y-3 pt-2">
                  <label className="flex items-start gap-3 cursor-pointer min-h-[36px]">
                    <input
                      type="checkbox"
                      checked={autoBuffer}
                      onChange={(e) => setAutoBuffer(e.target.checked)}
                      className="w-4 h-4 mt-0.5 rounded accent-teal-700 dark:accent-teal-400"
                    />
                    <span className="text-xs text-ink leading-relaxed">
                      {t("הקצאת 10% בלת״ם קבועה ע״י סוכן התקציב (למניעת חריגות)", "Auto-reserve a 10% budget contingency buffer")}
                    </span>
                  </label>

                  <label className="flex items-start gap-3 cursor-pointer min-h-[36px]">
                    <input
                      type="checkbox"
                      checked={emailNotifications}
                      onChange={(e) => setEmailNotifications(e.target.checked)}
                      className="w-4 h-4 mt-0.5 rounded accent-teal-700 dark:accent-teal-400"
                    />
                    <span className="text-xs text-ink leading-relaxed">
                      {t("קבלת התראות על ירידת מחירי טיסות ואישורי שובר במייל", "Receive email alerts for fare drops & vouchers")}
                    </span>
                  </label>
                </div>
              </div>

              <div className="pt-4 border-t border-hairline flex justify-end">
                <button
                  type="submit"
                  className="editorial-btn-primary w-full sm:w-auto min-h-[44px] px-6 py-3 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center justify-center gap-2 transition cursor-pointer"
                >
                  <Check className="w-4 h-4" />
                  <span>{t("שמור העדפות מסע", "Save preferences")}</span>
                </button>
              </div>
            </form>

            {/* Personal RAG Document Upload Card */}
            <form
              onSubmit={handleUploadPersonalRag}
              className="editorial-card rounded-3xl p-5 sm:p-8 border border-brand/25 space-y-4 text-start"
            >
              <div className="border-b border-hairline pb-3">
                <h3 className="text-lg font-serif font-bold text-ink flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-brand" />
                  <span>{t("פנקס העדפות ואישורי הנסיעה שלך", "Personal Travel Notes & Docs")}</span>
                </h3>
                <p className="text-xs text-ink-muted mt-1">
                  {t(
                    "העלה הערות, אישורי מלון או רשימות פרטיות — המידע נשמר בפרטיות בחשבון שלך ועוזר לנו להתאים לך את הטיול הבא.",
                    "Add private notes, hotel confirmations, or preferences to personalize future trip plans."
                  )}
                </p>
              </div>
              <div className="space-y-3 text-xs">
                <input
                  type="text"
                  required
                  value={ragDocTitle}
                  onChange={(e) => setRagDocTitle(e.target.value)}
                  placeholder={t("כותרת המסמך (למשל: הזמנת מלון רומא / פוליסת ביטוח)", "Document title (e.g. Rome Hotel / Insurance Policy)")}
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm focus:outline-none focus:border-brand focus:bg-surface transition"
                />
                <textarea
                  rows={3}
                  required
                  value={ragDocContent}
                  onChange={(e) => setRagDocContent(e.target.value)}
                  placeholder={t("הדבק כאן טקסט או פרטים חשובים שהסוכנים יזכרו עבורך...", "Paste details or notes for the agents to remember...")}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm focus:outline-none focus:border-brand focus:bg-surface transition"
                />
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <button
                    type="submit"
                    disabled={ragUploadStatus === "uploading"}
                    className="editorial-btn-primary min-h-[44px] px-5 py-2.5 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold flex items-center gap-2 disabled:opacity-60 transition cursor-pointer"
                  >
                    <Send className="w-3.5 h-3.5" />
                    <span>
                      {ragUploadStatus === "uploading" ? t("שומר את ההעדפות...", "Saving...") : t("שמור בפנקס הנסיעות האישי", "Save to personal vault")}
                    </span>
                  </button>
                  {ragUploadStatus === "done" && (
                    <span className="text-emerald-700 dark:text-emerald-300 font-semibold">
                      {t("המסמך אונדקס בהצלחה למאגר האישי שלך!", "Saved and indexed to your personal knowledge base!")}
                    </span>
                  )}
                  {ragUploadStatus === "error" && (
                    <span className="text-rose-700 dark:text-rose-300 font-semibold">
                      {t("שגיאה בשמירת המסמך (וודא התחברות).", "Error saving note (ensure you're signed in).")}
                    </span>
                  )}
                </div>
              </div>
            </form>
          </div>
        )}

        {/* TAB 5: SECURITY & AUTH */}
        {activeTab === "security" && (
          <section className="editorial-card rounded-3xl p-5 sm:p-8 space-y-6 text-start">
            <div className="border-b border-hairline pb-4">
              <h2 className="text-xl font-serif font-bold text-ink">
                {t("אבטחה, אימות והפעלת סשנים", "Security, Auth & Sessions")}
              </h2>
              <p className="text-xs sm:text-sm text-ink-muted mt-0.5">
                {t("פרטי ההתחברות שלך מאובטחים בהצפנה מקצה לקצה בתקן SSL/TLS 256-Bit.", "Your login details are protected with SSL/TLS 256-bit encryption.")}
              </p>
            </div>

            <div className="space-y-4">
              <div className="p-4 rounded-2xl bg-elevated border border-hairline flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-brand-soft flex items-center justify-center text-brand shrink-0">
                    <Lock className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-ink">{t("חיבור מאומת לחשבון", "Verified Account Connection")}</h3>
                    <span className="text-xs text-ink-muted">
                      {user?.auth_provider === "google"
                        ? t("מחובר באמצעות Google OAuth 2.0 מאובטח", "Signed in via Google OAuth 2.0")
                        : t("משתמש רשום מקומי", "Registered email account")}
                    </span>
                  </div>
                </div>
                <span className="px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border border-emerald-600/25 text-xs font-bold">
                  {t("פעיל ומאומת", "Active & Verified")}
                </span>
              </div>

              <div className="p-4 rounded-2xl bg-elevated border border-hairline flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-brand-soft flex items-center justify-center text-brand shrink-0">
                    <Mail className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-ink">{t("איפוס סיסמה למייל", "Password Reset Link")}</h3>
                    <span className="text-xs text-ink-muted">
                      {t("קבלת קישור איפוס מאובטח ל-60 דקות באמצעות Resend", "Receive a secure 60-minute reset link via Resend")}
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => router.push("/login?action=forgot-password")}
                  className="w-full sm:w-auto min-h-[44px] px-4 py-2.5 rounded-xl bg-surface hover:bg-brand-soft border border-hairline text-ink text-xs font-semibold transition cursor-pointer"
                >
                  {t("שלח קישור איפוס", "Send reset link")}
                </button>
              </div>
            </div>
          </section>
        )}
      </div>

      {/* Voucher Preview Modal (Bottom Sheet on mobile) */}
      <MobileBottomSheet
        open={!!activeVoucher}
        onClose={() => setActiveVoucher(null)}
        title={t("שובר הזמנה רשמי", "Official Booking Voucher")}
        subtitle="Official Booking Voucher"
        maxWidthClass="max-w-lg"
      >
        {activeVoucher && (
          <div className="space-y-5 text-start">
            <div className="bg-elevated rounded-2xl p-4 sm:p-5 border border-hairline space-y-3">
              <div className="flex justify-between items-center gap-2 pb-2.5 border-b border-hairline">
                <span className="text-xs text-ink-subtle">{t("סימוכין בינלאומי:", "Reference:")}</span>
                <span
                  dir="ltr"
                  className="font-mono font-bold text-brand text-sm bg-brand-soft px-2.5 py-1 rounded-lg border border-brand/25 tabular-nums"
                >
                  {activeVoucher.booking_ref}
                </span>
              </div>
              <div className="flex justify-between gap-2 text-xs pb-2.5 border-b border-hairline">
                <span className="text-ink-subtle shrink-0">{t("יעד ומסלול:", "Destination:")}</span>
                <span className="font-bold text-ink text-end">
                  {activeVoucher.destination} ({activeVoucher.duration_days} {t("ימים", "days")})
                </span>
              </div>
              <div className="flex justify-between gap-2 text-xs pb-2.5 border-b border-hairline">
                <span className="text-ink-subtle shrink-0">{t("נוסע ראשי:", "Lead traveler:")}</span>
                <span className="font-bold text-ink text-end">{activeVoucher.customer_name}</span>
              </div>
              <div className="flex justify-between gap-2 text-xs pb-2.5 border-b border-hairline">
                <span className="text-ink-subtle shrink-0">{t("אימייל לקבלת כרטיסים:", "Ticket email:")}</span>
                <span className="font-mono text-brand break-all text-end" dir="ltr">
                  {activeVoucher.recipient_email}
                </span>
              </div>
              <div className="flex justify-between items-center gap-2 text-xs pt-1">
                <span className="text-ink-subtle">{t("סכום שחויב:", "Amount charged:")}</span>
                <span
                  dir="ltr"
                  className="font-bold text-emerald-700 dark:text-emerald-300 text-lg tabular-nums"
                >
                  {formatRaw(activeVoucher.total_amount, true)}
                </span>
              </div>
            </div>

            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5">
              <button
                type="button"
                onClick={() => handleResendVoucher(activeVoucher)}
                className="editorial-btn-primary flex-1 min-h-[44px] py-3 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center justify-center gap-2 transition cursor-pointer"
              >
                <Send className="w-4 h-4" />
                <span>{t("שגר שוב למייל המזמין", "Resend voucher email")}</span>
              </button>
              <button
                type="button"
                onClick={() => setActiveVoucher(null)}
                className="min-h-[44px] px-5 py-3 rounded-2xl bg-elevated hover:bg-surface border border-hairline text-ink text-xs font-semibold transition cursor-pointer"
              >
                {t("סגור", "Close")}
              </button>
            </div>
          </div>
        )}
      </MobileBottomSheet>
    </EditorialPageShell>
  );
}

export default function ProfilePage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-[100dvh] bg-canvas flex items-center justify-center text-ink">
          <div className="animate-spin w-8 h-8 border-2 border-brand border-t-transparent rounded-full" />
        </div>
      }
    >
      <ProfileContent />
    </Suspense>
  );
}
