"use client";

import React, { useEffect } from "react";
import { AlertTriangle, RotateCcw, Trash2, Mountain } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";

function clearLocalSessionAndRedirect() {
  try {
    const keysToClear = [
      "wanderlust_auth_token",
      "wanderlust_user",
      "wanderlust_user_bookings",
      "wanderlust_last_planned_trip",
    ];
    for (const key of keysToClear) {
      localStorage.removeItem(key);
    }
    document.cookie = "wanderlust_auth_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT";
    document.cookie = "wanderlust_user=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT";
  } catch {
    // Ignore storage access errors
  }
  window.location.href = "/login";
}

export default function RouteError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const { dir, t } = useLocale();

  useEffect(() => {
    console.error("Wanderlust route error caught by error boundary:", error);
  }, [error]);

  return (
    <div
      className="min-h-screen bg-canvas text-ink flex items-center justify-center p-6 font-sans"
      dir={dir}
    >
      <div className="editorial-card max-w-md w-full rounded-3xl p-8 text-center space-y-5">
        <div className="w-14 h-14 rounded-2xl bg-rose-500/10 border border-rose-500/25 text-rose-600 dark:text-rose-400 flex items-center justify-center mx-auto">
          <AlertTriangle className="w-7 h-7" />
        </div>

        <div className="space-y-2">
          <div className="inline-flex items-center gap-1.5 text-[11px] font-bold text-brand tracking-wider uppercase">
            <Mountain className="w-3.5 h-3.5" />
            <span>WANDERLUST VOYAGE AI</span>
          </div>
          <h2 className="text-xl font-bold font-serif text-ink">
            {t("אופס! אירעה שגיאה בטעינת הדף", "Oops! Something went wrong loading this page")}
          </h2>
          <p className="text-xs text-ink-muted leading-relaxed">
            {t(
              "נתקלנו בשגיאה בלתי צפויה בדפדפן. ניתן לנסות לרענן את התצוגה או לאפס את נתוני ההתחברות המקומיים.",
              "An unexpected browser error occurred. Try refreshing the view or resetting local sign-in data."
            )}
          </p>
        </div>

        <div className="flex flex-col sm:flex-row gap-3 pt-2">
          <button
            type="button"
            onClick={() => reset()}
            className="flex-1 editorial-btn-primary min-h-[44px] py-3 px-4 text-xs flex items-center justify-center gap-2 cursor-pointer"
          >
            <RotateCcw className="w-4 h-4" />
            <span>{t("נסה שוב", "Try again")}</span>
          </button>

          <button
            type="button"
            onClick={clearLocalSessionAndRedirect}
            className="flex-1 min-h-[44px] py-3 px-4 rounded-full bg-elevated hover:bg-surface border border-hairline-strong text-ink text-xs font-semibold flex items-center justify-center gap-2 transition cursor-pointer"
          >
            <Trash2 className="w-4 h-4 text-rose-600 dark:text-rose-400" />
            <span>{t("אפס סשן והתחבר מחדש", "Reset session & sign in")}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
