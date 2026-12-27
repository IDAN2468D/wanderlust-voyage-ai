"use client";

import React, { useEffect, useState } from "react";

function resetSessionAndReload() {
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

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const [locale, setLocale] = useState<"he" | "en">("he");

  useEffect(() => {
    console.error("Wanderlust global error boundary caught:", error);
    try {
      const saved = localStorage.getItem("wanderlust_preferred_locale");
      if (saved === "en" || saved === "he") setLocale(saved);
    } catch {
      // Ignore storage access errors
    }
  }, [error]);

  const isEn = locale === "en";

  return (
    <html lang={locale} dir={isEn ? "ltr" : "rtl"}>
      <body className="min-h-screen bg-[#FAF8F5] dark:bg-[#0B0F17] text-[#1C1917] dark:text-[#F8FAFC] flex items-center justify-center p-6 font-sans antialiased">
        <div className="max-w-md w-full rounded-3xl bg-white dark:bg-[#131A26] border border-[#1C1917]/10 dark:border-white/15 p-8 text-center shadow-lg space-y-5">
          <div className="text-xs font-bold tracking-[0.2em] text-[#0F766E] dark:text-[#2DD4BF]">
            WANDERLUST VOYAGE AI
          </div>
          <h2 className="text-xl font-bold text-[#1C1917] dark:text-white">
            {isEn ? "A system error occurred while loading the app" : "אירעה שגיאה מערכתית בטעינת האפליקציה"}
          </h2>
          <p className="text-xs text-[#57534E] dark:text-slate-300 leading-relaxed">
            {isEn
              ? "Stale browser session data may have caused the issue. Try again or clear your sign-in cache."
              : "ייתכן שנתוני הפעלה ישנים בדפדפן גרמו לתקלה. ניתן לנסות שוב או לנקות את מטמון ההתחברות."}
          </p>

          <div className="flex flex-col sm:flex-row gap-3 pt-2">
            <button
              type="button"
              onClick={() => reset()}
              className="flex-1 min-h-[44px] py-3 px-4 rounded-full bg-[#0F766E] hover:bg-[#115E59] dark:bg-[#2DD4BF] dark:text-[#042F2E] text-white text-xs font-bold transition cursor-pointer"
            >
              {isEn ? "Try again" : "נסה שוב"}
            </button>
            <button
              type="button"
              onClick={resetSessionAndReload}
              className="flex-1 min-h-[44px] py-3 px-4 rounded-full bg-[#F3EFE9] dark:bg-white/10 hover:opacity-90 border border-[#1C1917]/15 dark:border-white/15 text-[#1C1917] dark:text-white text-xs font-semibold transition cursor-pointer"
            >
              {isEn ? "Clear cache & sign in" : "נקה מטמון והתחבר מחדש"}
            </button>
          </div>
        </div>
      </body>
    </html>
  );
}
