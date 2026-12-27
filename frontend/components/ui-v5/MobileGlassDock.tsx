"use client";

import React from "react";
import { usePathname, useRouter } from "next/navigation";
import { Home, ScanLine, Sparkles, Command, User } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLocale } from "@/context/LocaleContext";

const CMD_EVENT = "wanderlust:open-command-palette";
const SCAN_EVENT = "wanderlust:open-vision-scanner";

interface DockItem {
  id: string;
  label: string;
  ariaLabel: string;
  icon: React.ComponentType<{ className?: string }>;
  isActive?: boolean;
  isPrimary?: boolean;
  isLtrLabel?: boolean;
  onClick: () => void;
}

export const MobileGlassDock: React.FC = () => {
  const pathname = usePathname();
  const router = useRouter();
  const { isAuthenticated } = useAuth();
  const { dir, t } = useLocale();

  const handlePlanClick = () => {
    const formEl = pathname === "/" ? document.getElementById("planner-form") : null;
    if (formEl) {
      formEl.scrollIntoView({ behavior: "smooth" });
      return;
    }
    router.push("/#planner-form");
  };

  const dispatchDockEvent = (name: string) => {
    window.dispatchEvent(new CustomEvent(name));
  };

  const isProfileActive = pathname === "/profile" || pathname === "/login";

  const items: DockItem[] = [
    {
      id: "home",
      label: t("בית", "Home"),
      ariaLabel: t("דף הבית", "Home"),
      icon: Home,
      isActive: pathname === "/",
      onClick: () => router.push("/"),
    },
    {
      id: "scanner",
      label: t("סורק", "Scan"),
      ariaLabel: t("סורק תפריטים וקבלות חכם", "Smart menu and receipt scanner"),
      icon: ScanLine,
      onClick: () => dispatchDockEvent(SCAN_EVENT),
    },
    {
      id: "plan",
      label: t("תכנן AI", "Plan AI"),
      ariaLabel: t("תכנון טיול חדש עם בינה מלאכותית", "Plan a new trip with AI"),
      icon: Sparkles,
      isPrimary: true,
      onClick: handlePlanClick,
    },
    {
      id: "command",
      label: "⌘K",
      ariaLabel: t("פתיחת לוח הפקודות והכלים (⌘K)", "Open command palette and tools (⌘K)"),
      icon: Command,
      isLtrLabel: true,
      onClick: () => dispatchDockEvent(CMD_EVENT),
    },
    {
      id: "account",
      label: isAuthenticated ? t("פרופיל", "Profile") : t("התחבר", "Sign in"),
      ariaLabel: isAuthenticated ? t("אזור אישי ופרופיל", "Account and profile") : t("התחברות לחשבון", "Sign in to account"),
      icon: User,
      isActive: isProfileActive,
      onClick: () => router.push(isAuthenticated ? "/profile" : "/login"),
    },
  ];

  return (
    <nav
      aria-label={t("ניווט מהיר במובייל", "Mobile quick navigation")}
      dir={dir}
      className="md:hidden fixed bottom-0 inset-x-0 z-40 px-2.5 pt-1 pb-safe pointer-events-none overflow-x-clip"
    >
      <div className="editorial-glass pointer-events-auto mx-auto w-full max-w-md rounded-2xl border shadow-[var(--shadow-float)] px-1.5 py-1.5 grid grid-cols-5 items-center gap-1">
        {items.map((item) => {
          const Icon = item.icon;
          if (item.isPrimary) {
            return (
              <button
                key={item.id}
                type="button"
                onClick={item.onClick}
                aria-label={item.ariaLabel}
                className="editorial-btn-primary min-w-0 min-h-[48px] flex flex-col items-center justify-center gap-0.5 rounded-xl cursor-pointer"
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="max-w-full truncate text-[10px] font-bold leading-none">
                  {item.label}
                </span>
              </button>
            );
          }

          return (
            <button
              key={item.id}
              type="button"
              onClick={item.onClick}
              aria-label={item.ariaLabel}
              aria-current={item.isActive ? "page" : undefined}
              className={`min-w-0 min-h-[48px] rounded-xl px-0.5 flex flex-col items-center justify-center gap-1 transition-colors duration-200 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand ${
                item.isActive
                  ? "bg-brand-soft text-brand"
                  : "bg-transparent text-ink-muted hover:text-ink"
              }`}
            >
              <Icon className="w-[18px] h-[18px] shrink-0" />
              <span
                dir={item.isLtrLabel ? "ltr" : undefined}
                className={`max-w-full truncate text-[10px] font-bold leading-none ${
                  item.isLtrLabel ? "tabular-nums tracking-tight" : ""
                }`}
              >
                {item.label}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
};
