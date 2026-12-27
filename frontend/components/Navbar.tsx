"use client";

import React, { useState, useRef, useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import {
  Mountain,
  Search,
  Globe,
  ArrowLeft,
  ArrowRight,
  Menu,
  Check,
  User as UserIcon,
  LogOut,
  Camera,
  Command,
} from "lucide-react";
import { SearchModal } from "@/components/SearchModal";
import { ReceiptMenuScannerModal } from "@/components/track-h/ReceiptMenuScannerModal";
import { ElasticVacationSearchModal } from "@/components/track-h/ElasticVacationSearchModal";
import { ReelToItineraryModal } from "@/components/track-h/ReelToItineraryModal";
import { ReservationImportModal } from "@/components/track-h/ReservationImportModal";
import { CommandPaletteModal } from "@/components/ui-v5/CommandPaletteModal";
import { CommandAction } from "@/lib/ui-v5/commandActions";
import { MobileBottomNav } from "@/components/MobileBottomNav";
import ThemeToggle from "@/components/ui-v6/ThemeToggle";
import MobileBottomSheet from "@/components/ui-v6/MobileBottomSheet";
import { useCurrency, CURRENCIES, CurrencyCode } from "@/context/CurrencyContext";
import { useAuth } from "@/context/AuthContext";
import { useLocale } from "@/context/LocaleContext";

export const Navbar: React.FC = () => {
  const pathname = usePathname();
  const router = useRouter();
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isVisionScannerOpen, setIsVisionScannerOpen] = useState(false);
  const [isCommandOpen, setIsCommandOpen] = useState(false);
  const [isElasticOpen, setIsElasticOpen] = useState(false);
  const [isReelOpen, setIsReelOpen] = useState(false);
  const [isImportOpen, setIsImportOpen] = useState(false);
  const [isCurrencyOpen, setIsCurrencyOpen] = useState(false);
  const [isUserMenuOpen, setIsUserMenuOpen] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const currencyDropdownRef = useRef<HTMLDivElement>(null);
  const userMenuRef = useRef<HTMLDivElement>(null);

  const { currency, setCurrency, currencyConfig } = useCurrency();
  const { user, isAuthenticated, logout } = useAuth();
  const { locale, dir, toggleLocale, t } = useLocale();
  const PlanArrow = locale === "en" ? ArrowRight : ArrowLeft;

  useEffect(() => {
    const onOpenScanner = () => setIsVisionScannerOpen(true);
    window.addEventListener("wanderlust:open-vision-scanner", onOpenScanner);
    return () => window.removeEventListener("wanderlust:open-vision-scanner", onOpenScanner);
  }, []);

  const handleCommandAction = (action: CommandAction) => {
    if (action.type === "route") {
      router.push(action.target);
      return;
    }
    if (action.type === "scroll") {
      if (pathname === "/") {
        document.getElementById(action.target)?.scrollIntoView({ behavior: "smooth" });
      } else {
        router.push(`/#${action.target}`);
      }
      return;
    }
    if (action.target === "vision-scanner") setIsVisionScannerOpen(true);
    else if (action.target === "elastic-search") setIsElasticOpen(true);
    else if (action.target === "reel-to-itinerary") setIsReelOpen(true);
    else if (action.target === "reservation-import") setIsImportOpen(true);
    else if (action.target === "search") setIsSearchOpen(true);
  };

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (currencyDropdownRef.current && !currencyDropdownRef.current.contains(event.target as Node)) {
        setIsCurrencyOpen(false);
      }
      if (userMenuRef.current && !userMenuRef.current.contains(event.target as Node)) {
        setIsUserMenuOpen(false);
      }
    };
    if (isCurrencyOpen || isUserMenuOpen) {
      document.addEventListener("mousedown", handleClickOutside);
    }
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [isCurrencyOpen, isUserMenuOpen]);

  const PRIMARY_LINKS = [
    { label: t("גלה", "Discover"), href: "/discover" },
    { label: t("טיסות", "Flights"), href: "/flights" },
    { label: t("הטיולים שלי", "My Trips"), href: "/trips" },
    { label: t("חוויות", "Experiences"), href: "/experiences" },
  ];

  const ALL_NAV_LINKS = [
    { label: t("דף הבית", "Home"), href: "/" },
    { label: t("גילוי ודילים", "Discover & Deals"), href: "/discover" },
    { label: t("טיסות חגים TLV", "TLV Holidays"), href: "/flights" },
    { label: t("יעדים", "Destinations"), href: "/destinations" },
    { label: t("חוויות", "Experiences"), href: "/experiences" },
    { label: t("הטיולים שלי", "My Trips"), href: "/trips" },
    { label: t("בלוג ומגזין", "Journal"), href: "/blog" },
    { label: t("אודות", "About"), href: "/about" },
  ];

  const currencyList = Object.values(CURRENCIES);
  const avatarFallback = (user?.full_name || user?.email || "W").trim().charAt(0).toUpperCase() || "W";

  const handleAvatarError = (e: React.SyntheticEvent<HTMLImageElement>) => {
    const target = e.currentTarget;
    if (!target.dataset.triedFallback && user) {
      target.dataset.triedFallback = "true";
      target.src = `https://api.dicebear.com/7.x/initials/svg?seed=${encodeURIComponent(user.email || user.full_name || "wanderlust")}`;
    }
  };

  const handlePlanScroll = () => {
    setIsMobileMenuOpen(false);
    if (pathname === "/") {
      document.getElementById("planner-form")?.scrollIntoView({ behavior: "smooth" });
    } else {
      router.push("/#planner-form");
    }
  };

  return (
    <>
      <header
        dir={dir}
        className="editorial-glass sticky top-0 z-30 w-full border-b border-hairline"
      >
        <div className="w-full max-w-7xl mx-auto px-3 sm:px-6 lg:px-10 h-14 lg:h-[72px] flex items-center justify-between gap-2 sm:gap-4 min-w-0">
          {/* Brand Wordmark */}
          <a href="/" className="flex items-center gap-2.5 group shrink-0 min-w-0">
            <div className="w-9 h-9 lg:w-10 lg:h-10 rounded-xl bg-brand-soft border border-brand/20 text-brand flex items-center justify-center group-hover:scale-105 transition-transform shrink-0">
              <Mountain className="w-4 h-4 lg:w-5 lg:h-5" />
            </div>
            <div className="min-w-0">
              <span className="font-serif font-bold text-sm sm:text-base lg:text-lg tracking-[0.04em] text-ink block leading-none truncate">
                Wanderlust
              </span>
              <span className="hidden sm:block text-[9px] tracking-[0.18em] text-ink-subtle font-medium mt-1 truncate">
                EDITORIAL TRAVEL AI
              </span>
            </div>
          </a>

          {/* Desktop Centered Search Pill + Primary Links */}
          <div className="hidden lg:flex items-center gap-4 xl:gap-6 min-w-0 flex-1 justify-center">
            <nav className="flex items-center gap-4 xl:gap-6 text-sm font-medium shrink-0">
              {PRIMARY_LINKS.map((link) => {
                const isActive = pathname === link.href || pathname.startsWith(`${link.href}/`);
                return (
                  <a
                    key={link.href}
                    href={link.href}
                    className={`relative py-2 whitespace-nowrap transition-colors ${
                      isActive
                        ? "text-brand font-bold"
                        : "text-ink-muted hover:text-ink"
                    }`}
                  >
                    {link.label}
                    {isActive && (
                      <span className="absolute bottom-0 inset-x-0 h-0.5 bg-brand rounded-full" />
                    )}
                  </a>
                );
              })}
            </nav>

            <button
              type="button"
              onClick={() => setIsCommandOpen(true)}
              aria-label={t("פתח חיפוש ופקודות AI", "Open search and AI commands")}
              className="flex items-center justify-between gap-3 h-11 px-4 rounded-full bg-surface hover:bg-elevated border border-hairline hover:border-hairline-strong shadow-[var(--shadow-card)] text-xs text-ink-muted transition-all cursor-pointer min-w-[180px] xl:min-w-[270px]"
            >
              <span className="flex items-center gap-2 min-w-0">
                <Search className="w-3.5 h-3.5 text-brand shrink-0" />
                <span className="truncate font-medium text-ink hidden xl:inline">
                  {t("יעד · תאריכים · תקציב", "Destination · Dates · Budget")}
                </span>
                <span className="truncate font-medium text-ink xl:hidden">
                  {t("חיפוש ופקודות...", "Search & AI...")}
                </span>
              </span>
              <kbd
                dir="ltr"
                className="inline-flex items-center px-1.5 py-0.5 rounded-md bg-elevated border border-hairline text-[10px] font-mono text-ink-muted tabular-nums leading-none shrink-0"
              >
                ⌘K
              </kbd>
            </button>
          </div>

          {/* Desktop Utility Cluster */}
          <div className="hidden lg:flex items-center gap-2 shrink-0">
            <ThemeToggle />

            {/* Vision Scanner Quick Action */}
            <button
              type="button"
              onClick={() => setIsVisionScannerOpen(true)}
              title={t("סורק תפריטים וקבלות AI", "AI Menu & Receipt Scanner")}
              aria-label={t("סורק תפריטים וקבלות AI", "AI Menu & Receipt Scanner")}
              className="w-[38px] h-[38px] rounded-full bg-elevated hover:bg-surface border border-hairline hover:border-hairline-strong text-brand flex items-center justify-center transition-colors cursor-pointer"
            >
              <Camera className="w-4 h-4" />
            </button>

            {/* Currency & Locale Pill */}
            <div className="relative" ref={currencyDropdownRef}>
              <button
                type="button"
                onClick={() => setIsCurrencyOpen((prev) => !prev)}
                aria-label={t("בחירת מטבע ושפה", "Select currency and language")}
                className="h-[38px] px-3 rounded-full bg-elevated hover:bg-surface border border-hairline hover:border-hairline-strong flex items-center gap-1.5 text-xs font-semibold text-ink transition-colors cursor-pointer"
              >
                <Globe className="w-3.5 h-3.5 text-brand shrink-0" />
                <span dir="ltr" className="tabular-nums uppercase">{locale}</span>
                <span className="text-ink-subtle">·</span>
                <span dir="ltr" className="tabular-nums">{currencyConfig.symbol}</span>
              </button>

              {isCurrencyOpen && (
                <div className="absolute end-0 mt-2 w-56 rounded-2xl bg-surface border border-hairline shadow-[var(--shadow-float)] p-2 space-y-2 z-50 text-start">
                  <div className="px-2 pt-1">
                    <span className="block text-[10px] font-bold uppercase tracking-wider text-ink-subtle mb-1.5">
                      {t("שפה", "Language")}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        toggleLocale();
                        setIsCurrencyOpen(false);
                      }}
                      className="w-full min-h-[38px] px-3 rounded-xl bg-elevated hover:bg-brand-soft text-ink text-xs font-semibold flex items-center justify-between transition-colors cursor-pointer"
                    >
                      <span>{locale === "he" ? "עברית (RTL)" : "English (LTR)"}</span>
                      <span dir="ltr" className="text-[11px] font-bold text-brand">
                        {locale === "he" ? "→ EN" : "→ HE"}
                      </span>
                    </button>
                  </div>

                  <div className="border-t border-hairline pt-2 px-1 space-y-1">
                    <span className="block px-1.5 text-[10px] font-bold uppercase tracking-wider text-ink-subtle">
                      {t("מטבע", "Currency")}
                    </span>
                    {currencyList.map((curr) => {
                      const isSelected = currency === curr.code;
                      return (
                        <button
                          key={curr.code}
                          type="button"
                          onClick={() => {
                            setCurrency(curr.code as CurrencyCode);
                            setIsCurrencyOpen(false);
                          }}
                          className={`w-full px-2.5 py-2 rounded-xl text-start text-xs font-medium transition-colors flex items-center justify-between cursor-pointer ${
                            isSelected
                              ? "bg-brand-soft text-brand font-bold"
                              : "hover:bg-elevated text-ink"
                          }`}
                        >
                          <div className="flex items-center gap-2">
                            <span className="text-sm leading-none">{curr.flag}</span>
                            <div>
                              <span dir="ltr" className="block text-xs tabular-nums">{curr.label}</span>
                              <span className="block text-[10px] text-ink-muted">{curr.hebrewName}</span>
                            </div>
                          </div>
                          {isSelected && <Check className="w-3.5 h-3.5 text-brand shrink-0" />}
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>

            {/* User Profile / Auth Menu */}
            <div className="relative" ref={userMenuRef}>
              {isAuthenticated && user ? (
                <>
                  <button
                    type="button"
                    onClick={() => setIsUserMenuOpen((prev) => !prev)}
                    title={user.full_name || user.email || t("פרופיל משתמש", "User profile")}
                    className="h-[38px] ps-1.5 pe-3 rounded-full bg-surface hover:bg-elevated border border-hairline hover:border-hairline-strong flex items-center gap-2 text-xs font-semibold text-ink transition-colors cursor-pointer"
                  >
                    {user.picture ? (
                      <img
                        src={user.picture}
                        alt={user.full_name || "User"}
                        className="w-7 h-7 rounded-full object-cover border border-brand/40"
                        referrerPolicy="no-referrer"
                        onError={handleAvatarError}
                      />
                    ) : (
                      <span className="w-7 h-7 rounded-full bg-brand text-white dark:text-[#042F2E] font-bold text-xs flex items-center justify-center">
                        {avatarFallback}
                      </span>
                    )}
                    <span className="max-w-[92px] truncate hidden xl:inline">
                      {user.full_name?.trim() || (user.email ? user.email.split("@")[0] : t("מטייל", "Traveler"))}
                    </span>
                  </button>

                  {isUserMenuOpen && (
                    <div className="absolute end-0 mt-2 w-64 rounded-2xl bg-surface border border-hairline shadow-[var(--shadow-float)] p-2 space-y-1 z-50 text-start">
                      <div className="px-3 py-2.5 border-b border-hairline flex items-center gap-3">
                        {user.picture ? (
                          <img
                            src={user.picture}
                            alt={user.full_name || "User"}
                            className="w-10 h-10 rounded-full object-cover border border-brand/40 shrink-0"
                            referrerPolicy="no-referrer"
                            onError={handleAvatarError}
                          />
                        ) : (
                          <div className="w-10 h-10 rounded-full bg-brand text-white dark:text-[#042F2E] font-bold text-sm flex items-center justify-center shrink-0">
                            {avatarFallback}
                          </div>
                        )}
                        <div className="overflow-hidden flex-1">
                          <span className="block text-ink text-xs font-bold truncate">
                            {user.full_name || t("מטייל רשום", "Registered Traveler")}
                          </span>
                          <span className="block text-[11px] text-ink-muted truncate font-mono" dir="ltr">
                            {user.email || ""}
                          </span>
                        </div>
                      </div>

                      <button type="button" onClick={() => { setIsUserMenuOpen(false); router.push("/profile"); }} className="w-full px-3 py-2 rounded-xl text-start text-xs font-semibold hover:bg-brand-soft text-brand transition-colors flex items-center gap-2 cursor-pointer">
                        <UserIcon className="w-3.5 h-3.5" />
                        <span>{t("הפרופיל שלי והגדרות", "Profile & Settings")}</span>
                      </button>
                      <button type="button" onClick={() => { setIsUserMenuOpen(false); router.push("/profile?tab=bookings"); }} className="w-full px-3 py-2 rounded-xl text-start text-xs font-medium hover:bg-elevated text-ink transition-colors cursor-pointer">
                        {t("ההזמנות והכרטיסים שלי", "Bookings & Tickets")}
                      </button>
                      <button type="button" onClick={() => { setIsUserMenuOpen(false); router.push("/trips"); }} className="w-full px-3 py-2 rounded-xl text-start text-xs font-medium hover:bg-elevated text-ink transition-colors cursor-pointer">
                        {t("המסלולים השמורים שלי", "Saved Itineraries")}
                      </button>

                      <div className="border-t border-hairline pt-1 flex flex-wrap gap-1 px-2 py-1">
                        <a href="/destinations" className="text-[11px] text-ink-muted hover:text-brand px-1.5 py-1">{t("יעדים", "Destinations")}</a>
                        <a href="/blog" className="text-[11px] text-ink-muted hover:text-brand px-1.5 py-1">{t("בלוג", "Journal")}</a>
                        <a href="/about" className="text-[11px] text-ink-muted hover:text-brand px-1.5 py-1">{t("אודות", "About")}</a>
                      </div>

                      <button type="button" onClick={() => { setIsUserMenuOpen(false); logout(); }} className="w-full px-3 py-2 rounded-xl text-start text-xs font-medium hover:bg-rose-500/10 text-rose-600 dark:text-rose-400 transition-colors flex items-center justify-between border-t border-hairline pt-2 cursor-pointer">
                        <span>{t("התנתק מהמערכת", "Sign out")}</span>
                        <LogOut className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  )}
                </>
              ) : (
                <a
                  href="/login"
                  className="h-[38px] px-3.5 rounded-full bg-surface hover:bg-elevated border border-hairline hover:border-hairline-strong flex items-center gap-1.5 text-xs font-semibold text-ink transition-colors whitespace-nowrap"
                >
                  <UserIcon className="w-3.5 h-3.5 text-brand" />
                  <span>{t("התחברות", "Sign in")}</span>
                </a>
              )}
            </div>
          </div>

          {/* Mobile Minimal Top Bar (56px: Logo + ⌘K + ThemeToggle + Avatar/Menu) */}
          <div className="flex lg:hidden items-center gap-1 shrink-0">
            <button
              type="button"
              onClick={() => setIsCommandOpen(true)}
              aria-label={t("פלטת פקודות וחיפוש", "Search & Commands")}
              className="w-11 h-11 rounded-full bg-elevated hover:bg-surface border border-hairline text-ink flex items-center justify-center transition-colors cursor-pointer"
            >
              <Command className="w-4 h-4 text-brand" />
            </button>

            <ThemeToggle />

            <button
              type="button"
              onClick={() => setIsMobileMenuOpen(true)}
              aria-label={t("פתח תפריט", "Open menu")}
              aria-expanded={isMobileMenuOpen}
              className="w-11 h-11 rounded-full bg-surface hover:bg-elevated border border-hairline text-ink flex items-center justify-center transition-colors cursor-pointer overflow-hidden"
            >
              {isAuthenticated && user?.picture ? (
                <img
                  src={user.picture}
                  alt={user.full_name || "User"}
                  className="w-full h-full object-cover"
                  referrerPolicy="no-referrer"
                  onError={handleAvatarError}
                />
              ) : (
                <Menu className="w-5 h-5" />
              )}
            </button>
          </div>
        </div>
      </header>

      {/* Mobile Navigation Bottom Sheet */}
      <MobileBottomSheet
        open={isMobileMenuOpen}
        onClose={() => setIsMobileMenuOpen(false)}
        title={t("תפריט Wanderlust", "Wanderlust Menu")}
        subtitle={t("ניווט, שפה, מטבע וכלי AI", "Navigation, language, currency & AI tools")}
      >
        <div className="space-y-4 text-start">
          {/* User Profile Card */}
          {isAuthenticated && user ? (
            <div className="p-3 rounded-2xl bg-elevated border border-hairline flex items-center justify-between gap-2">
              <button
                type="button"
                onClick={() => { setIsMobileMenuOpen(false); router.push("/profile"); }}
                className="flex items-center gap-2.5 flex-1 text-start min-w-0 min-h-[44px] cursor-pointer"
              >
                {user.picture ? (
                  <img src={user.picture} alt={user.full_name || "User"} className="w-10 h-10 rounded-full object-cover border border-brand/40 shrink-0" referrerPolicy="no-referrer" onError={handleAvatarError} />
                ) : (
                  <div className="w-10 h-10 rounded-full bg-brand text-white dark:text-[#042F2E] font-bold text-xs flex items-center justify-center shrink-0">
                    {avatarFallback}
                  </div>
                )}
                <div className="min-w-0">
                  <span className="block text-ink text-sm font-bold truncate">{user.full_name || user.email || t("מטייל רשום", "Traveler")}</span>
                  <span className="block text-xs text-brand font-medium">{t("צפה בפרופיל ובהזמנות", "View profile & bookings")}</span>
                </div>
              </button>
              <button
                type="button"
                onClick={() => { setIsMobileMenuOpen(false); logout(); }}
                className="min-h-[44px] px-3 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20 text-xs font-semibold flex items-center gap-1 shrink-0 cursor-pointer"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>{t("התנתק", "Sign out")}</span>
              </button>
            </div>
          ) : (
            <a
              href="/login"
              onClick={() => setIsMobileMenuOpen(false)}
              className="w-full min-h-[48px] flex items-center justify-center gap-2 rounded-2xl bg-elevated hover:bg-brand-soft border border-hairline text-ink font-bold text-sm transition-colors"
            >
              <UserIcon className="w-4 h-4 text-brand" />
              <span>{t("כניסה / הרשמה למערכת", "Sign in / Create account")}</span>
            </a>
          )}

          {/* Quick AI Actions */}
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => { setIsMobileMenuOpen(false); setIsVisionScannerOpen(true); }}
              className="min-h-[48px] px-3 rounded-2xl bg-brand-soft border border-brand/20 text-brand text-xs font-bold flex items-center justify-center gap-2 cursor-pointer"
            >
              <Camera className="w-4 h-4 shrink-0" />
              <span>{t("סורק תפריט/קבלה", "Scan Menu/Receipt")}</span>
            </button>
            <button
              type="button"
              onClick={() => { setIsMobileMenuOpen(false); setIsSearchOpen(true); }}
              className="min-h-[48px] px-3 rounded-2xl bg-elevated border border-hairline text-ink text-xs font-bold flex items-center justify-center gap-2 cursor-pointer"
            >
              <Search className="w-4 h-4 text-brand shrink-0" />
              <span>{t("חיפוש יעדים", "Search Destinations")}</span>
            </button>
          </div>

          {/* All Navigation Links */}
          <div className="grid grid-cols-2 gap-2">
            {ALL_NAV_LINKS.map((link) => {
              const isActive = pathname === link.href;
              return (
                <a
                  key={link.href}
                  href={link.href}
                  onClick={() => setIsMobileMenuOpen(false)}
                  className={`min-h-[46px] flex items-center justify-between px-3.5 rounded-xl text-xs font-bold border transition-colors ${
                    isActive
                      ? "bg-brand-soft text-brand border-brand/25"
                      : "bg-surface text-ink border-hairline hover:bg-elevated"
                  }`}
                >
                  <span>{link.label}</span>
                  {isActive && <span className="w-1.5 h-1.5 rounded-full bg-brand" />}
                </a>
              );
            })}
          </div>

          {/* Language Toggle */}
          <div className="pt-3 border-t border-hairline flex items-center justify-between gap-3">
            <span className="text-xs font-semibold text-ink-muted">{t("שפה וכיוון תצוגה", "Language & Direction")}</span>
            <button
              type="button"
              onClick={toggleLocale}
              className="min-h-[44px] px-4 rounded-full bg-elevated border border-hairline text-xs font-bold text-ink flex items-center gap-2 cursor-pointer"
            >
              <Globe className="w-3.5 h-3.5 text-brand" />
              <span dir="ltr">{locale === "he" ? "HE → EN" : "EN → HE"}</span>
            </button>
          </div>

          {/* Currency Selector */}
          <div className="pt-2 border-t border-hairline space-y-2">
            <span className="text-xs font-semibold text-ink-muted block">{t("מטבע תשלום לתצוגה", "Display currency")}</span>
            <div className="grid grid-cols-3 gap-2">
              {currencyList.map((curr) => {
                const isSelected = currency === curr.code;
                return (
                  <button
                    key={curr.code}
                    type="button"
                    onClick={() => setCurrency(curr.code as CurrencyCode)}
                    className={`min-h-[44px] p-2 rounded-xl border text-xs font-bold flex items-center justify-center gap-1.5 transition-colors cursor-pointer ${
                      isSelected
                        ? "bg-brand-soft text-brand border-brand/30"
                        : "bg-surface text-ink border-hairline hover:bg-elevated"
                    }`}
                  >
                    <span>{curr.flag}</span>
                    <span dir="ltr" className="tabular-nums">{curr.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <button
            type="button"
            onClick={handlePlanScroll}
            className="w-full editorial-btn-primary min-h-[48px] py-3 text-sm flex items-center justify-center gap-2 cursor-pointer"
          >
            <span>{t("תכנן את הטיול שלך עם AI", "Plan your trip with AI")}</span>
            <PlanArrow className="w-4 h-4" />
          </button>
        </div>
      </MobileBottomSheet>

      {/* Unified ⌘K / Ctrl+K AI Agent Command Palette */}
      <CommandPaletteModal
        isOpen={isCommandOpen}
        onOpenChange={setIsCommandOpen}
        onSelectAction={handleCommandAction}
      />

      {/* Global Quick Search Modal */}
      <SearchModal isOpen={isSearchOpen} onClose={() => setIsSearchOpen(false)} />

      {/* Global AI Menu & Receipt Vision Scanner Modal (Agent #36) */}
      <ReceiptMenuScannerModal
        isOpen={isVisionScannerOpen}
        onClose={() => setIsVisionScannerOpen(false)}
        lang={locale === "en" ? "en" : "he"}
        paidBy={user?.full_name?.trim() || (user?.email ? user.email.split("@")[0] : "")}
      />

      {/* Lazy Command Palette Modals */}
      {isElasticOpen && (
        <ElasticVacationSearchModal
          isOpen={isElasticOpen}
          onClose={() => setIsElasticOpen(false)}
          onSelectDestination={(destination) => {
            setIsElasticOpen(false);
            router.push(`/?destination=${encodeURIComponent(destination)}#planner-form`);
          }}
        />
      )}
      {isReelOpen && (
        <ReelToItineraryModal
          isOpen={isReelOpen}
          onClose={() => setIsReelOpen(false)}
          defaultCurrency={currency}
        />
      )}
      {isImportOpen && (
        <ReservationImportModal
          isOpen={isImportOpen}
          onClose={() => setIsImportOpen(false)}
          userEmail={user?.email || undefined}
        />
      )}

      {/* Mobile Floating Bottom Editorial Dock */}
      <MobileBottomNav />
    </>
  );
};
