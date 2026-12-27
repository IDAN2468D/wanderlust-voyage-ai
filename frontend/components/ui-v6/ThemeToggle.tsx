"use client";

import React from "react";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { useLocale } from "@/context/LocaleContext";

interface ThemeToggleProps {
  className?: string;
}

export default function ThemeToggle({ className = "" }: ThemeToggleProps) {
  const { resolvedTheme, toggleTheme } = useTheme();
  const { t } = useLocale();

  const label =
    resolvedTheme === "dark"
      ? t("עבור למצב בהיר", "Switch to light mode")
      : t("עבור למצב כהה", "Switch to dark mode");

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={label}
      title={label}
      className={`inline-flex items-center justify-center min-w-[44px] min-h-[44px] md:min-w-[38px] md:min-h-[38px] rounded-full bg-elevated hover:bg-surface border border-hairline hover:border-hairline-strong text-ink transition-colors duration-200 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand ${className}`}
    >
      <Sun className="w-4 h-4 text-luxury hidden dark:block" aria-hidden="true" />
      <Moon className="w-4 h-4 text-ink-muted block dark:hidden" aria-hidden="true" />
    </button>
  );
}
