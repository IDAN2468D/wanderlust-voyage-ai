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
      className="md:hidden fixed bottom-0 inset-x-0 z-40 px-2.5 pt-1 pb-[max(0.65rem,env(safe-area-inset-bottom))] pointer-events-none overflow-x-clip"
    >
      <div className="glass-capsule pointer-events-auto mx-auto w-full max-w-md rounded-2xl px-1.5 py-1.5 grid grid-cols-5 items-center gap-1">
        {items.map((item) => {
          const Icon = item.icon;
          if (item.isPrimary) {
            return (
              <button
                key={item.id}
                type="button"
                onClick={item.onClick}
                aria-label={item.ariaLabel}
                className="group min-w-0 min-h-[48px] flex flex-col items-center justify-center -mt-3.5 rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-mint-300/80"
              >
                <span className="transform-gpu w-12 h-12 rounded-2xl bg-gradient-to-br from-[#5eead4] via-[#2dd4bf] to-[#14b8a6] text-[#032624] flex items-center justify-center border border-white/35 shadow-[inset_0_1px_0_rgba(255,255,255,0.5),0_10px_24px_-4px_rgba(45,212,191,0.55)] transition-[transform,opacity] duration-200 ease-[cubic-bezier(0.16,1,0.3,1)] group-hover:opacity-95 group-active:scale-95 motion-reduce:transition-none motion-reduce:transform-none">
                  <Icon className="w-5 h-5" />
                </span>
                <span className="mt-1 max-w-full truncate text-[10px] font-extrabold leading-none text-mint-300">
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
              className={`transform-gpu min-w-0 min-h-[48px] rounded-xl px-0.5 flex flex-col items-center justify-center gap-1 border transition-[transform,opacity] duration-200 ease-[cubic-bezier(0.16,1,0.3,1)] active:scale-95 motion-reduce:transition-none motion-reduce:transform-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-mint-300/80 ${
                item.isActive
                  ? "bg-mint-500/15 text-mint-300 border-mint-400/30 shadow-[inset_0_1px_0_rgba(94,234,212,0.18)]"
                  : "bg-transparent text-slate-300 border-transparent hover:text-white active:opacity-80"
              }`}
            >
              <Icon className={`w-[18px] h-[18px] shrink-0 ${item.isActive ? "text-mint-300" : "text-slate-300"}`} />
              <span
                dir={item.isLtrLabel ? "ltr" : undefined}
                className={`max-w-full truncate text-[10px] font-bold leading-none ${
                  item.isLtrLabel ? "tabular-nums-bidi tracking-tight" : ""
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
