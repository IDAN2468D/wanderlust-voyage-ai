"use client";

import React from "react";
import { usePathname, useRouter } from "next/navigation";
import { Compass, Home, Map, Sparkles, User } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLocale } from "@/context/LocaleContext";

interface DockTab {
  id: string;
  label: string;
  ariaLabel: string;
  icon: React.ComponentType<{ className?: string }>;
  isActive: boolean;
  isPrimary?: boolean;
  onClick: () => void;
}

export default function MobileEditorialDock() {
  const pathname = usePathname();
  const router = useRouter();
  const { isAuthenticated } = useAuth();
  const { dir, t } = useLocale();

  const handlePlan = () => {
    const formEl = pathname === "/" ? document.getElementById("planner-form") : null;
    if (formEl) {
      formEl.scrollIntoView({ behavior: "smooth" });
      return;
    }
    router.push("/#planner-form");
  };

  const tabs: DockTab[] = [
    {
      id: "home",
      label: t("בית", "Home"),
      ariaLabel: t("דף הבית", "Home"),
      icon: Home,
      isActive: pathname === "/",
      onClick: () => router.push("/"),
    },
    {
      id: "discover",
      label: t("גלה", "Discover"),
      ariaLabel: t("גילוי יעדים ודילים", "Discover destinations and deals"),
      icon: Compass,
      isActive: pathname.startsWith("/discover") || pathname.startsWith("/destinations"),
      onClick: () => router.push("/discover"),
    },
    {
      id: "plan",
      label: t("תכנן", "Plan"),
      ariaLabel: t("תכנון טיול חדש עם AI", "Plan a new trip with AI"),
      icon: Sparkles,
      isActive: false,
      isPrimary: true,
      onClick: handlePlan,
    },
    {
      id: "trips",
      label: t("הטיולים", "Trips"),
      ariaLabel: t("הטיולים והמסלולים שלי", "My trips and itineraries"),
      icon: Map,
      isActive: pathname.startsWith("/trips") || pathname.startsWith("/flights"),
      onClick: () => router.push("/trips"),
    },
    {
      id: "profile",
      label: t("פרופיל", "Profile"),
      ariaLabel: isAuthenticated ? t("הפרופיל שלי", "My profile") : t("התחברות לחשבון", "Sign in"),
      icon: User,
      isActive: pathname.startsWith("/profile") || pathname.startsWith("/login"),
      onClick: () => router.push(isAuthenticated ? "/profile" : "/login"),
    },
  ];

  return (
    <nav
      aria-label={t("ניווט ראשי במובייל", "Mobile primary navigation")}
      dir={dir}
      className="md:hidden fixed bottom-0 inset-x-0 z-40 px-3 pt-1 pb-safe pointer-events-none"
    >
      <div className="editorial-glass pointer-events-auto mx-auto w-full max-w-md rounded-2xl border shadow-[var(--shadow-float)] px-1.5 py-1.5 grid grid-cols-5 items-center gap-1">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          if (tab.isPrimary) {
            return (
              <button
                key={tab.id}
                type="button"
                onClick={tab.onClick}
                aria-label={tab.ariaLabel}
                className="editorial-btn-primary min-w-[44px] min-h-[48px] flex flex-col items-center justify-center gap-0.5 rounded-xl px-1 cursor-pointer"
              >
                <Icon className="w-[18px] h-[18px] shrink-0" />
                <span className="max-w-full truncate text-[10px] font-bold leading-none">
                  {tab.label}
                </span>
              </button>
            );
          }

          return (
            <button
              key={tab.id}
              type="button"
              onClick={tab.onClick}
              aria-label={tab.ariaLabel}
              aria-current={tab.isActive ? "page" : undefined}
              className={`min-w-[44px] min-h-[48px] rounded-xl px-1 flex flex-col items-center justify-center gap-1 transition-colors duration-200 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand ${
                tab.isActive
                  ? "bg-brand-soft text-brand"
                  : "text-ink-muted hover:text-ink"
              }`}
            >
              <Icon className="w-[18px] h-[18px] shrink-0" />
              <span className="max-w-full truncate text-[10px] font-semibold leading-none">
                {tab.label}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}
