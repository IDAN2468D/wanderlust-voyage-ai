"use client";

import React, { useState, useEffect, Suspense, useRef } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import {
  Mountain,
  Heart,
  Eye,
  EyeOff,
  ArrowLeft,
  ArrowRight,
  AlertCircle,
  CheckCircle2,
  Loader2,
  Sparkles,
  Compass,
  Mail,
  User as UserIcon,
  Home,
  ShieldCheck,
  Globe,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLocale } from "@/context/LocaleContext";
import { getApiBaseUrl } from "@/utils/apiConfig";
import ThemeToggle from "@/components/ui-v6/ThemeToggle";
import MobileBottomSheet from "@/components/ui-v6/MobileBottomSheet";

const SCENIC_SLIDES = [
  {
    id: 1,
    heTitle: "צאו מהשגרה, אמצו את המסע!",
    enTitle: "Step Out of Routine, Embrace the Journey!",
    heSubtitle: "תכנון מסלול אלפיני אוטונומי",
    enSubtitle: "Autonomous Alpine Route Planning",
    heCardTitle: "לטייל, לגלות, לחוות.",
    enCardTitle: "Travel, Discover, Experience.",
    heCardDesc: "גלו מקומות עוצרי נשימה, צאו להרפתקאות מסעירות וצרו זיכרונות בלתי נשכחים בכל רחבי העולם.",
    enCardDesc: "Explore breathtaking places, spark unforgettable adventures, and craft lasting memories worldwide.",
    imageUrl: "/demo_preview.jpg",
    heLocation: "פסגות האלפים המושלגות",
    enLocation: "Snowy Alpine Peaks",
  },
  {
    id: 2,
    heTitle: "שלווה עילאית אינסופית",
    enTitle: "Endless Coastal Serenity",
    heSubtitle: "איפה שהים פוגש את השמיים",
    enSubtitle: "Where the Sea Meets the Sky",
    heCardTitle: "אופקים של קסם.",
    enCardTitle: "Magic Horizons.",
    heCardDesc: "שקיעות זהב מרהיבות, סמטאות ציוריות שטופות שמש ואירוח ים-תיכוני אותנטי ומרגש.",
    enCardDesc: "Golden sunsets, sunlit cliffside alleys, and warm Mediterranean hospitality.",
    imageUrl: "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?w=1400&auto=format&fit=crop&q=85",
    heLocation: "איה, סנטוריני, יוון",
    enLocation: "Oia, Santorini, Greece",
  },
  {
    id: 3,
    heTitle: "פלאי אלפים וטבע בתולי",
    enTitle: "Alpine Wonders & Untamed Nature",
    heSubtitle: "לנשום את אוויר הפסגות הצלול",
    enSubtitle: "Breathe Crisp Mountain Air",
    heCardTitle: "מרחבים פראיים.",
    enCardTitle: "Wild Horizons.",
    heCardDesc: "מסלולי הליכה ברכסי הרים מושלגים, אגמי טורקיז קריסטליים ויערות אורן עתיקים.",
    enCardDesc: "Ridge trails across snow-covered peaks, crystal turquoise lakes, and ancient pine forests.",
    imageUrl: "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?w=1400&auto=format&fit=crop&q=85",
    heLocation: "האלפים השוויצריים, שווייץ",
    enLocation: "Swiss Alps, Switzerland",
  },
];

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const rawRedirect = searchParams.get("redirect") || "/";
  const redirectTarget =
    rawRedirect.startsWith("/") && !rawRedirect.startsWith("//") && !rawRedirect.startsWith("/login")
      ? rawRedirect
      : "/";

  const { login, register, isAuthenticated } = useAuth();
  const { locale, dir, toggleLocale, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;

  const [activeTab, setActiveTab] = useState<"login" | "register">("login");
  const [email, setEmail] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [confirmPassword, setConfirmPassword] = useState<string>("");
  const [fullName, setFullName] = useState<string>("");
  const [showPassword, setShowPassword] = useState<boolean>(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState<boolean>(false);
  const [rememberMe, setRememberMe] = useState<boolean>(true);
  const [termsAccepted, setTermsAccepted] = useState<boolean>(true);

  const [currentSlideIndex, setCurrentSlideIndex] = useState<number>(0);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [isGoogleLoading, setIsGoogleLoading] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [showForgotModal, setShowForgotModal] = useState<boolean>(false);
  const [forgotEmail, setForgotEmail] = useState<string>("");
  const [forgotSubmitted, setForgotSubmitted] = useState<boolean>(false);

  const [resetToken, setResetToken] = useState<string | null>(null);
  const [newPassword, setNewPassword] = useState<string>("");
  const [confirmNewPassword, setConfirmNewPassword] = useState<string>("");
  const [isResetting, setIsResetting] = useState<boolean>(false);

  const videoRef = useRef<HTMLVideoElement>(null);
  const [customVideoUrl, setCustomVideoUrl] = useState<string | null>(null);

  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.muted = true;
      videoRef.current.play().catch(() => {});
    }
  }, [customVideoUrl]);

  const handleDropVideo = (e: React.DragEvent) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (
      file &&
      (file.type.startsWith("video/") ||
        file.name.endsWith(".mp4") ||
        file.name.endsWith(".webm") ||
        file.name.endsWith(".mov"))
    ) {
      setCustomVideoUrl(URL.createObjectURL(file));
    }
  };

  useEffect(() => {
    const errorParam = searchParams.get("error");
    const messageParam = searchParams.get("message");
    const actionParam = searchParams.get("action");
    const tokenParam = searchParams.get("token");

    if (actionParam === "reset-password" && tokenParam) {
      setResetToken(tokenParam);
    } else if (actionParam === "forgot-password") {
      setShowForgotModal(true);
    }

    if (errorParam) {
      if (errorParam === "google_access_denied") {
        setErrorMessage(t("ההתחברות באמצעות Google בוטלה על ידי המשתמש.", "Google sign-in was cancelled."));
      } else {
        setErrorMessage(messageParam || t("אימות חשבון Google נכשל. אנא נסה שוב.", "Google authentication failed. Please try again."));
      }
    }
  }, [searchParams]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (isAuthenticated) {
      router.replace(redirectTarget);
    }
  }, [isAuthenticated, redirectTarget, router]);

  const currentSlide = SCENIC_SLIDES[currentSlideIndex];
  const handleNextSlide = () => setCurrentSlideIndex((prev) => (prev + 1) % SCENIC_SLIDES.length);
  const handlePrevSlide = () => setCurrentSlideIndex((prev) => (prev - 1 + SCENIC_SLIDES.length) % SCENIC_SLIDES.length);

  const handleGoogleSignIn = () => {
    setIsGoogleLoading(true);
    setErrorMessage(null);

    const clientId =
      (process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID && process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID.trim()) ||
      "239218305388-1uebns92vqun03dg2k60toe2iatukuqm.apps.googleusercontent.com";

    const rawOrigin = typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";
    const origin = !rawOrigin || rawOrigin.includes("0.0.0.0") ? "http://localhost:3000" : rawOrigin;
    const callbackUrl = `${origin}/api/auth/callback/google`;
    const state = encodeURIComponent(redirectTarget);

    const googleOAuthUrl = `https://accounts.google.com/o/oauth2/v2/auth?client_id=${encodeURIComponent(
      clientId
    )}&redirect_uri=${encodeURIComponent(
      callbackUrl
    )}&response_type=code&scope=openid%20email%20profile%20https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fuserinfo.profile&access_type=offline&prompt=select_account&state=${state}`;

    window.location.href = googleOAuthUrl;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setSuccessMessage(null);

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !password) {
      setErrorMessage(t("נא למלא כתובת אימייל וסיסמה", "Please enter your email and password"));
      return;
    }

    if (activeTab === "register") {
      if (!fullName.trim()) {
        setErrorMessage(t("נא להזין שם מלא", "Please enter your full name"));
        return;
      }
      if (password.length < 6) {
        setErrorMessage(t("הסיסמה חייבת להכיל לפחות 6 תווים", "Password must be at least 6 characters"));
        return;
      }
      if (password !== confirmPassword) {
        setErrorMessage(t("הסיסמאות אינן תואמות", "Passwords do not match"));
        return;
      }
      if (!termsAccepted) {
        setErrorMessage(t("יש לאשר את תנאי השימוש ומדיניות הפרטיות להמשך", "Please accept the terms and privacy policy"));
        return;
      }
    }

    setIsSubmitting(true);

    try {
      const effectiveEmail = trimmedEmail.includes("@")
        ? trimmedEmail.toLowerCase()
        : `${trimmedEmail.toLowerCase()}@travelplanner.ai`;

      if (activeTab === "login") {
        const res = await login(effectiveEmail, password);
        if (res.success) {
          setSuccessMessage(t("התחברת בהצלחה! מעביר אותך למערכת...", "Signed in! Redirecting..."));
          setTimeout(() => router.replace(redirectTarget), 350);
        } else {
          setErrorMessage(res.error || t("כתובת אימייל או סיסמה שגויים", "Invalid email or password"));
        }
      } else {
        const res = await register(effectiveEmail, password, fullName.trim());
        if (res.success) {
          setSuccessMessage(t("החשבון נוצר בהצלחה! תוכנית הנסיעה ופרטי ההרשמה נשלחו למייל...", "Account created! Your details have been emailed..."));

          try {
            const savedTripStr = localStorage.getItem("wanderlust_last_planned_trip");
            if (savedTripStr) {
              const savedTrip = JSON.parse(savedTripStr);
              if (savedTrip && savedTrip.destination) {
                const apiBase = getApiBaseUrl();
                fetch(`${apiBase}/api/v1/workspace/send-briefing`, {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    destination: savedTrip.destination,
                    duration_days: savedTrip.duration_days || 7,
                    recipient_email: effectiveEmail,
                    markdown_plan: savedTrip.markdown_plan || `# ${savedTrip.destination}`,
                    total_estimated_usd: savedTrip.total_estimated_usd || 2400,
                  }),
                }).catch(() => {});
              }
            }
          } catch {}

          setTimeout(() => router.replace(redirectTarget), 450);
        } else {
          setErrorMessage(res.error || t("שגיאה ביצירת החשבון במערכת", "Could not create account"));
        }
      }
    } catch {
      setErrorMessage(t("שגיאת תקשורת בלתי צפויה מול השרת. אנא נסה שוב.", "Unexpected connection error. Please try again."));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleForgotSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!forgotEmail || !forgotEmail.includes("@")) {
      setErrorMessage(t("נא להזין כתובת אימייל תקינה", "Please enter a valid email address"));
      return;
    }
    setForgotSubmitted(true);
    setErrorMessage(null);
    try {
      const apiBase = getApiBaseUrl();
      const res = await fetch(`${apiBase}/api/auth/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: forgotEmail.trim() }),
      });
      if (res.ok) {
        setShowForgotModal(false);
        setSuccessMessage(t(`קישור מאובטח לאיפוס סיסמה נשלח אל ${forgotEmail}`, `A secure password reset link was sent to ${forgotEmail}`));
      } else {
        const data = await res.json().catch(() => ({}));
        setErrorMessage(data.detail || t("חלה שגיאה בבקשת איפוס הסיסמה", "Password reset request failed"));
      }
    } catch {
      setShowForgotModal(false);
      setSuccessMessage(t(`קישור לאיפוס סיסמה נשלח אל ${forgotEmail}`, `A password reset link was sent to ${forgotEmail}`));
    } finally {
      setForgotSubmitted(false);
    }
  };

  const handleResetPasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPassword || newPassword.length < 6) {
      setErrorMessage(t("הסיסמה החדשה חייבת להכיל לפחות 6 תווים.", "New password must be at least 6 characters."));
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setErrorMessage(t("הסיסמאות אינן תואמות. אנא הזן אותן מחדש.", "Passwords do not match. Please re-enter."));
      return;
    }

    setIsResetting(true);
    setErrorMessage(null);
    try {
      const apiBase = getApiBaseUrl();
      const res = await fetch(`${apiBase}/api/auth/reset-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: resetToken, new_password: newPassword }),
      });

      const data = await res.json().catch(() => ({}));
      if (res.ok) {
        setSuccessMessage(data.message || t("הסיסמה עודכנה בהצלחה! כעת תוכל להתחבר.", "Password updated! You can now sign in."));
        setResetToken(null);
        setActiveTab("login");
        router.replace("/login");
      } else {
        setErrorMessage(data.detail || t("קישור איפוס הסיסמה אינו תקין או שפג תוקפו.", "Reset link is invalid or expired."));
      }
    } catch {
      setErrorMessage(t("שגיאת תקשורת מול השרת בעת איפוס הסיסמה.", "Server error while resetting password."));
    } finally {
      setIsResetting(false);
    }
  };

  return (
    <div
      className="min-h-[100dvh] bg-canvas text-ink relative flex flex-col items-center justify-center p-3 sm:p-6 md:p-8 overflow-x-clip overflow-y-auto font-sans"
      dir={dir}
      onDragOver={(e) => e.preventDefault()}
      onDrop={handleDropVideo}
    >
      {/* Subtle Ambient Background */}
      <div
        className="fixed inset-0 overflow-hidden pointer-events-none z-0 bg-cover bg-center bg-no-repeat"
        style={{ backgroundImage: "url('/demo_preview.jpg')" }}
      >
        <video
          ref={videoRef}
          key={customVideoUrl || "flow-ambient"}
          autoPlay
          loop
          muted
          playsInline
          preload="auto"
          poster="/demo_preview.jpg"
          className="w-full h-full object-cover opacity-35 dark:opacity-55"
        >
          <source src={customVideoUrl || "/videos/demo.mp4"} type="video/mp4" />
        </video>
        <div className="absolute inset-0 bg-gradient-to-b from-canvas/90 via-canvas/78 to-canvas/92 dark:from-[#0B0F17]/88 dark:via-[#0B0F17]/68 dark:to-[#0B0F17]/88 backdrop-blur-[2px]" />
      </div>

      {/* Top Navigation */}
      <div className="w-full max-w-[1060px] flex items-center justify-between mb-3 sm:mb-4 relative z-20 gap-2">
        <Link
          href="/"
          className="editorial-glass inline-flex items-center gap-2 min-h-[44px] px-4 py-2 rounded-full text-ink hover:text-brand border border-hairline transition text-xs font-semibold group"
        >
          <Home className="w-4 h-4 text-brand group-hover:scale-110 transition-transform" />
          <span>{t("חזרה לדף הבית", "Back to Home")}</span>
        </Link>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={toggleLocale}
            aria-label={t("החלף שפה לאנגלית", "Switch language to Hebrew")}
            className="editorial-glass inline-flex items-center gap-1.5 min-h-[38px] px-3 rounded-full text-ink hover:text-brand border border-hairline text-xs font-semibold cursor-pointer"
          >
            <Globe className="w-3.5 h-3.5 text-brand" />
            <span dir="ltr">{locale === "he" ? "EN" : "HE"}</span>
          </button>
          <ThemeToggle />
        </div>
      </div>

      {/* Center Master Card */}
      <div className="w-full max-w-[1060px] bg-surface border border-hairline rounded-3xl sm:rounded-[2.25rem] shadow-[var(--shadow-float)] overflow-hidden flex flex-col md:flex-row relative z-10">
        {/* Form Column */}
        <div className="w-full md:w-[48%] lg:w-[46%] p-6 sm:p-10 flex flex-col justify-between bg-surface text-ink text-start">
          <div>
            {/* Brand Header */}
            <div className="text-start mb-6">
              <Link href="/" className="inline-flex items-center gap-2.5 group mb-2">
                <div className="p-2 rounded-xl bg-brand text-white dark:text-slate-950 shadow-sm group-hover:scale-105 transition-transform">
                  <Mountain className="w-5 h-5" />
                </div>
                <div>
                  <span className="font-serif font-bold text-xl tracking-wide text-ink block leading-tight">
                    WANDERLUST{" "}
                    <span className="text-brand text-[11px] font-sans font-bold px-1.5 py-0.5 rounded-md bg-brand-soft border border-brand/20">
                      AI
                    </span>
                  </span>
                  <span dir="ltr" className="text-[9px] tracking-[0.22em] text-ink-subtle font-semibold block text-start">
                    VOYAGE &amp; TRAVEL PLANNER
                  </span>
                </div>
              </Link>
              <p className="text-xs text-ink-muted mt-1">
                {t("הפלטפורמה האוטונומית המובילה לתכנון מסעות חכמים.", "The autonomous AI platform for smarter trip planning.")}
              </p>
            </div>

            {/* Segmented Login / Register Toggle */}
            <div className="flex items-center gap-1.5 mb-6 p-1 bg-elevated rounded-2xl border border-hairline">
              <button
                type="button"
                onClick={() => { setActiveTab("login"); setErrorMessage(null); setSuccessMessage(null); }}
                className={`flex-1 min-h-[42px] py-2 px-4 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                  activeTab === "login" ? "bg-surface text-ink shadow-sm border border-hairline" : "text-ink-muted hover:text-ink"
                }`}
              >
                {t("התחברות", "Sign In")}
              </button>

              <button
                type="button"
                onClick={() => { setActiveTab("register"); setErrorMessage(null); setSuccessMessage(null); }}
                className={`flex-1 min-h-[42px] py-2 px-4 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                  activeTab === "register" ? "bg-surface text-ink shadow-sm border border-hairline" : "text-ink-muted hover:text-ink"
                }`}
              >
                {t("הרשמה", "Create Account")}
              </button>
            </div>

            {/* Title */}
            <div className="mb-5 text-start">
              <h1 className="font-serif text-2xl font-bold text-ink tracking-tight flex items-center gap-2">
                <span>{activeTab === "login" ? t("ברוכים השבים", "Welcome Back") : t("הצטרפות ל-Wanderlust", "Join Wanderlust")}</span>
                <Sparkles className="w-5 h-5 text-brand" />
              </h1>
              <p className="text-xs text-ink-muted mt-1">
                {activeTab === "login"
                  ? t("התחבר לחשבונך כדי לגשת לכל המסלולים והטיסות השמורים", "Sign in to access your saved itineraries and flights")
                  : t("צור חשבון חדש תוך שניות וצא למסע הבא שלך", "Create an account in seconds and start your next trip")}
              </p>
            </div>

            {/* Google Sign-In */}
            <div className="mb-5">
              <button
                type="button"
                onClick={handleGoogleSignIn}
                disabled={isGoogleLoading || isSubmitting}
                className="w-full min-h-[46px] py-3 px-4 rounded-2xl border border-hairline-strong hover:border-brand bg-surface hover:bg-elevated text-ink text-xs font-bold transition shadow-sm flex items-center justify-center gap-3 disabled:opacity-50 group cursor-pointer"
                title={t("התחבר באופן מיידי ומאובטח באמצעות חשבון Google", "Sign in securely with Google")}
              >
                {isGoogleLoading ? (
                  <Loader2 className="w-4 h-4 text-brand animate-spin" />
                ) : (
                  <svg className="w-4 h-4 group-hover:scale-110 transition-transform" viewBox="0 0 24 24">
                    <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                    <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                    <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
                    <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
                  </svg>
                )}
                <span>{activeTab === "login" ? t("המשך עם חשבון Google", "Continue with Google") : t("הרשמה מהירה עם Google", "Sign up with Google")}</span>
              </button>
            </div>

            {/* Demo entry */}
            <div className="mb-5">
              <Link
                href="/demo"
                className="w-full min-h-[46px] py-3 px-4 rounded-2xl bg-brand-soft hover:bg-brand/15 border border-brand/30 text-brand text-xs font-bold transition flex items-center justify-center gap-2"
              >
                <Compass className="w-4 h-4" />
                <span>{t("צפה בדמו — בלי התחברות", "View Demo — No Login")}</span>
              </Link>
            </div>

            {/* Divider */}
            <div className="relative flex items-center justify-center my-5 select-none">
              <div className="w-full h-px bg-hairline" />
              <span className="absolute px-3 py-0.5 rounded-full bg-surface text-[11px] text-ink-subtle font-medium">
                {t("או באמצעות אימייל וסיסמה", "or with email & password")}
              </span>
            </div>

            {/* Alerts */}
            {errorMessage && (
              <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-600/25 text-rose-800 dark:text-rose-200 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span className="flex-1">{errorMessage}</span>
              </div>
            )}

            {successMessage && (
              <div className="mb-4 p-3 rounded-xl bg-emerald-500/10 border border-emerald-600/25 text-emerald-800 dark:text-emerald-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span className="flex-1">{successMessage}</span>
              </div>
            )}

            {/* Form */}
            <form onSubmit={handleSubmit} className="space-y-3.5 text-start">
              {activeTab === "register" && (
                <div>
                  <label className="block text-[11px] font-bold text-ink-muted mb-1">{t("שם מלא", "Full Name")}</label>
                  <div className="relative">
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder={t("ישראל ישראלי", "Alex Cohen")}
                      className="w-full min-h-[44px] ps-3.5 pe-10 py-2.5 rounded-xl border border-hairline text-ink text-sm placeholder:text-ink-subtle focus:outline-none focus:border-brand focus:bg-surface transition bg-elevated"
                    />
                    <UserIcon className="w-4 h-4 text-ink-subtle absolute end-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                  </div>
                </div>
              )}

              <div>
                <label className="block text-[11px] font-bold text-ink-muted mb-1">{t("כתובת אימייל", "Email Address")}</label>
                <div className="relative">
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="name@example.com"
                    dir="ltr"
                    className="w-full min-h-[44px] ps-3.5 pe-10 py-2.5 rounded-xl border border-hairline text-ink text-sm placeholder:text-ink-subtle focus:outline-none focus:border-brand focus:bg-surface transition bg-elevated text-start"
                  />
                  <Mail className="w-4 h-4 text-ink-subtle absolute end-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-ink-muted mb-1">{t("סיסמה", "Password")}</label>
                <div className="relative">
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    dir="ltr"
                    className="w-full min-h-[44px] ps-3.5 pe-11 py-2.5 rounded-xl border border-hairline text-ink text-sm placeholder:text-ink-subtle focus:outline-none focus:border-brand focus:bg-surface transition bg-elevated text-start"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute end-1 top-1/2 -translate-y-1/2 min-w-[40px] min-h-[40px] flex items-center justify-center text-ink-subtle hover:text-ink transition cursor-pointer"
                    tabIndex={-1}
                    aria-label={t("הצג או הסתר סיסמה", "Show or hide password")}
                  >
                    {showPassword ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {activeTab === "register" && (
                <div>
                  <label className="block text-[11px] font-bold text-ink-muted mb-1">{t("אימות סיסמה", "Confirm Password")}</label>
                  <div className="relative">
                    <input
                      type={showConfirmPassword ? "text" : "password"}
                      required
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="••••••••"
                      dir="ltr"
                      className="w-full min-h-[44px] ps-3.5 pe-11 py-2.5 rounded-xl border border-hairline text-ink text-sm placeholder:text-ink-subtle focus:outline-none focus:border-brand focus:bg-surface transition bg-elevated text-start"
                    />
                    <button
                      type="button"
                      onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                      className="absolute end-1 top-1/2 -translate-y-1/2 min-w-[40px] min-h-[40px] flex items-center justify-center text-ink-subtle hover:text-ink transition cursor-pointer"
                      tabIndex={-1}
                      aria-label={t("הצג או הסתר סיסמה", "Show or hide password")}
                    >
                      {showConfirmPassword ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />}
                    </button>
                  </div>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-muted pt-1">
                {activeTab === "login" ? (
                  <>
                    <label className="flex items-center gap-2 cursor-pointer select-none min-h-[36px]">
                      <input
                        type="checkbox"
                        checked={rememberMe}
                        onChange={(e) => setRememberMe(e.target.checked)}
                        className="w-4 h-4 rounded border-hairline-strong accent-teal-700 dark:accent-teal-400"
                      />
                      <span>{t("זכור אותי במכשיר זה", "Remember me")}</span>
                    </label>

                    <button
                      type="button"
                      onClick={() => setShowForgotModal(true)}
                      className="text-xs text-brand hover:text-brand-hover font-semibold transition cursor-pointer min-h-[36px]"
                    >
                      {t("שכחת סיסמה?", "Forgot password?")}
                    </button>
                  </>
                ) : (
                  <label className="flex items-center gap-2 cursor-pointer select-none min-h-[36px]">
                    <input
                      type="checkbox"
                      checked={termsAccepted}
                      onChange={(e) => setTermsAccepted(e.target.checked)}
                      className="w-4 h-4 rounded border-hairline-strong accent-teal-700 dark:accent-teal-400"
                    />
                    <span className="text-[11px]">
                      {t("קראתי ואני מאשר/ת את תנאי השימוש ומדיניות הפרטיות", "I agree to the terms of use & privacy policy")}
                    </span>
                  </label>
                )}
              </div>

              <button
                type="submit"
                disabled={isSubmitting || isGoogleLoading}
                className="editorial-btn-primary w-full min-h-[48px] py-3.5 px-6 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-sm transition-all shadow-md disabled:opacity-50 mt-3 flex items-center justify-center gap-2 cursor-pointer"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>{t("מעבד נתונים...", "Signing in...")}</span>
                  </>
                ) : activeTab === "login" ? (
                  <>
                    <span>{t("התחברות למערכת", "Sign In")}</span>
                    <DirArrow className="w-4 h-4" />
                  </>
                ) : (
                  <>
                    <span>{t("יצירת חשבון והתחלת מסע", "Create Account & Start")}</span>
                    <Sparkles className="w-4 h-4" />
                  </>
                )}
              </button>
            </form>
          </div>

          <div className="mt-6 pt-4 border-t border-hairline flex items-center justify-center gap-2 text-[11px] text-ink-subtle select-none">
            <ShieldCheck className="w-3.5 h-3.5 text-brand" />
            <span>{t("התחברות מאובטחת תחת תקן SSL & TLS 256-bit", "Secured with SSL & TLS 256-bit encryption")}</span>
          </div>
        </div>

        {/* Scenic Carousel Column */}
        <div className="w-full md:w-[52%] lg:w-[54%] p-3 sm:p-4 bg-surface relative">
          <div
            className="relative rounded-3xl sm:rounded-[1.75rem] overflow-hidden min-h-[300px] sm:min-h-[420px] md:min-h-[580px] h-full flex flex-col justify-between p-5 sm:p-8 select-none transition-all duration-700 shadow-inner"
            style={{
              backgroundImage: `url(${currentSlide.imageUrl})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
            }}
          >
            <div className="absolute inset-0 bg-gradient-to-t from-black/85 via-black/25 to-black/35 pointer-events-none" />
            <div className="absolute -top-3 -start-3 w-8 h-8 rounded-full bg-surface z-20 pointer-events-none" />
            <div className="absolute -bottom-3 -end-3 w-8 h-8 rounded-full bg-surface z-20 pointer-events-none" />

            <div className="relative z-10 self-start max-w-[248px]">
              <div className="bg-surface/95 backdrop-blur-md rounded-2xl p-4 shadow-xl border border-hairline text-start relative">
                <div className="absolute top-3.5 end-3.5 w-6 h-6 rounded-full bg-rose-500 flex items-center justify-center text-white shadow-sm">
                  <Heart className="w-3.5 h-3.5 fill-current" />
                </div>
                <h3 className="font-bold text-[13px] text-ink pe-7 leading-tight">
                  {t(currentSlide.heCardTitle, currentSlide.enCardTitle)}
                </h3>
                <p className="text-[11px] text-ink-muted leading-snug mt-1 mb-2.5">
                  {t(currentSlide.heCardDesc, currentSlide.enCardDesc)}
                </p>
                <div className="flex items-center justify-start text-[11px] font-semibold text-brand gap-1">
                  <Compass className="w-3 h-3" />
                  <span>{t(currentSlide.heLocation, currentSlide.enLocation)}</span>
                </div>
              </div>
            </div>

            <div className="relative z-10 mt-auto pt-8 sm:pt-12 text-start">
              <h2 className="font-serif text-xl sm:text-3xl font-bold text-white leading-tight drop-shadow-md max-w-sm mb-2.5">
                {t(currentSlide.heTitle, currentSlide.enTitle)}
              </h2>
              <div className="flex flex-wrap items-center gap-2 mb-5">
                <span className="inline-block px-3.5 py-1 rounded-full bg-white/20 backdrop-blur-md border border-white/35 text-white text-xs font-medium">
                  {t(currentSlide.heSubtitle, currentSlide.enSubtitle)}
                </span>
                <span className="text-white/60 text-xs">•</span>
                <span className="text-white/85 text-xs">{t(currentSlide.heLocation, currentSlide.enLocation)}</span>
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5">
                  {SCENIC_SLIDES.map((slide, idx) => (
                    <button
                      key={slide.id}
                      type="button"
                      onClick={() => setCurrentSlideIndex(idx)}
                      className={`h-1.5 rounded-full transition-all duration-300 cursor-pointer ${
                        idx === currentSlideIndex ? "w-7 bg-teal-300" : "w-2 bg-white/45 hover:bg-white/75"
                      }`}
                      aria-label={t(`עבור לשקופית ${idx + 1}`, `Go to slide ${idx + 1}`)}
                    />
                  ))}
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleNextSlide}
                    className="w-10 h-10 sm:w-9 sm:h-9 rounded-full bg-white text-slate-900 flex items-center justify-center hover:bg-slate-100 transition shadow-md cursor-pointer"
                    aria-label={t("יעד הבא", "Next slide")}
                  >
                    <ArrowRight className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={handlePrevSlide}
                    className="w-10 h-10 sm:w-9 sm:h-9 rounded-full bg-white text-slate-900 flex items-center justify-center hover:bg-slate-100 transition shadow-md cursor-pointer"
                    aria-label={t("יעד קודם", "Previous slide")}
                  >
                    <ArrowLeft className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Forgot Password Modal */}
      <MobileBottomSheet
        open={showForgotModal}
        onClose={() => setShowForgotModal(false)}
        title={t("איפוס סיסמה", "Reset Password")}
        subtitle={t("נשלח אליך קישור מאובטח למייל", "We'll email you a secure reset link")}
        maxWidthClass="max-w-md"
      >
        <p className="text-xs text-ink-muted mb-4 leading-relaxed text-start">
          {t(
            "הזן את כתובת האימייל שאיתה נרשמת ל-Wanderlust ונשלח אליך קישור מאובטח לאיפוס סיסמתך.",
            "Enter the email associated with your Wanderlust account and we'll send a reset link."
          )}
        </p>
        <form onSubmit={handleForgotSubmit} className="space-y-4">
          <input
            type="email"
            required
            dir="ltr"
            value={forgotEmail}
            onChange={(e) => setForgotEmail(e.target.value)}
            placeholder="name@example.com"
            className="w-full min-h-[44px] px-4 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm focus:outline-none focus:border-brand focus:bg-surface text-start"
          />
          <div className="flex items-center gap-2.5 pt-1">
            <button
              type="submit"
              disabled={forgotSubmitted}
              className="flex-1 min-h-[44px] py-2.5 px-4 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-xs transition cursor-pointer disabled:opacity-50"
            >
              {forgotSubmitted ? t("שולח קישור...", "Sending...") : t("שלח קישור לאיפוס", "Send reset link")}
            </button>
            <button
              type="button"
              onClick={() => setShowForgotModal(false)}
              className="min-h-[44px] py-2.5 px-4 rounded-xl bg-elevated border border-hairline text-ink font-semibold text-xs hover:bg-surface transition cursor-pointer"
            >
              {t("ביטול", "Cancel")}
            </button>
          </div>
        </form>
      </MobileBottomSheet>

      {/* Set New Password Modal */}
      <MobileBottomSheet
        open={!!resetToken}
        onClose={() => setResetToken(null)}
        title={t("הגדרת סיסמה חדשה", "Set New Password")}
        subtitle={t("הגעת מקישור האיפוס המאובטח", "Opened from your secure reset link")}
        maxWidthClass="max-w-md"
      >
        <form onSubmit={handleResetPasswordSubmit} className="space-y-4 text-start">
          <div>
            <label className="text-xs font-semibold text-ink-muted block mb-1">
              {t("סיסמה חדשה (מינימום 6 תווים):", "New password (min 6 chars):")}
            </label>
            <input
              type="password"
              required
              dir="ltr"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full min-h-[44px] px-4 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm focus:outline-none focus:border-brand focus:bg-surface"
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-ink-muted block mb-1">
              {t("אימות סיסמה חדשה:", "Confirm new password:")}
            </label>
            <input
              type="password"
              required
              dir="ltr"
              value={confirmNewPassword}
              onChange={(e) => setConfirmNewPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full min-h-[44px] px-4 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm focus:outline-none focus:border-brand focus:bg-surface"
            />
          </div>
          <div className="flex items-center gap-2.5 pt-1">
            <button
              type="submit"
              disabled={isResetting}
              className="flex-1 min-h-[44px] py-2.5 px-4 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-xs transition disabled:opacity-50 cursor-pointer"
            >
              {isResetting ? t("מעדכן סיסמה...", "Updating...") : t("שמור סיסמה חדשה והתחבר", "Save & Sign In")}
            </button>
            <button
              type="button"
              onClick={() => setResetToken(null)}
              className="min-h-[44px] py-2.5 px-4 rounded-xl bg-elevated border border-hairline text-ink font-semibold text-xs hover:bg-surface transition cursor-pointer"
            >
              {t("ביטול", "Cancel")}
            </button>
          </div>
        </form>
      </MobileBottomSheet>

      {/* Bottom Watermark */}
      <div className="mt-4 sm:mt-5 relative z-10 text-center text-[11px] text-ink-subtle flex flex-wrap items-center justify-center gap-2 select-none px-4">
        <span className="flex items-center gap-1">
          <Compass className="w-3.5 h-3.5 text-brand" />
          <span>{t('תכנון חופשות ומסעות מותאם אישית — מנתב"ג לכל העולם', "AI-powered trip planning — from TLV to anywhere")}</span>
        </span>
        <span>•</span>
        <span>Wanderlust Voyage AI © 2026</span>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-[100dvh] bg-canvas flex items-center justify-center">
          <Loader2 className="w-8 h-8 text-brand animate-spin" />
        </div>
      }
    >
      <LoginForm />
    </Suspense>
  );
}
