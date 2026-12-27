"use client";

import React, { useState } from "react";
import {
  Mountain,
  ArrowLeft,
  ArrowRight,
  Sparkles,
  Check,
  Heart,
  Loader2,
  AlertCircle,
  Newspaper,
  Eye,
  X,
} from "lucide-react";
import { getApiBaseUrl } from "@/utils/apiConfig";
import { useLocale } from "@/context/LocaleContext";

interface NewsletterResponse {
  status: string;
  message: string;
  email: string;
  edition_number: number;
  edition_id: string;
  edition_badge: string;
  edition_title: string;
  dispatch_date: string;
  email_delivery_status: string;
  headlines: string[];
  preview_html?: string;
}

export const Footer: React.FC = () => {
  const { dir, locale, t } = useLocale();
  const ArrowIcon = locale === "en" ? ArrowRight : ArrowLeft;
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [subscriptionResult, setSubscriptionResult] = useState<NewsletterResponse | null>(null);
  const [showEmailPreviewModal, setShowEmailPreviewModal] = useState(false);

  const handleSubscribe = async (e: React.FormEvent) => {
    e.preventDefault();
    const targetEmail = email.trim();
    if (!targetEmail) return;

    setIsSubmitting(true);
    setErrorMsg(null);

    try {
      const apiBase = getApiBaseUrl();
      const res = await fetch(`${apiBase}/api/v1/newsletter/subscribe`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: targetEmail }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.detail || t("שגיאה בהרשמה לניוזלטר", "Error subscribing to newsletter"));
      }

      setSubscriptionResult(data as NewsletterResponse);
    } catch (err: any) {
      setErrorMsg(err?.message || t("לא ניתן היה לשלוח את הניוזלטר כרגע. נסה שוב בעוד רגע.", "Could not send newsletter right now. Please try again shortly."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <footer className="w-full bg-elevated/70 dark:bg-canvas border-t border-hairline text-start font-sans text-ink-muted pt-12 sm:pt-16 pb-28 md:pb-12" dir={dir}>
      <div className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 space-y-10 sm:space-y-12">
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-8 sm:gap-10">
          <div className="col-span-2 md:col-span-3 lg:col-span-2 space-y-4">
            <a href="/" className="inline-flex items-center gap-3 group">
              <div className="p-2.5 rounded-2xl bg-brand-soft border border-brand/20 text-brand">
                <Mountain className="w-5 h-5" />
              </div>
              <div>
                <span className="font-serif font-bold text-lg sm:text-xl tracking-[0.06em] text-ink block leading-none">
                  WANDERLUST VOYAGES
                </span>
                <span className="text-[9px] tracking-[0.2em] text-ink-subtle font-medium block mt-1">
                  AUTONOMOUS AI VOYAGES
                </span>
              </div>
            </a>
            <p className="text-xs sm:text-sm text-ink-muted leading-relaxed max-w-sm">
              {t(
                "הפלטפורמה המתקדמת בעולם לתכנון חופשות ומסעות אוטונומיים — מופעלת על ידי 36+ מומחי AI הדואגים לטיסות, מלונות, מסלול יומי וביקורת תקציב מדויקת.",
                "Autonomous luxury travel planning powered by 36+ specialized AI travel agents covering flights, stays, daily itineraries, and budget accuracy."
              )}
            </p>

            <div className="pt-2">
              <span className="text-xs font-bold text-ink flex items-center gap-1.5 mb-2.5">
                <Newspaper className="w-3.5 h-3.5 text-brand shrink-0" />
                <span>{t("קבל מייל מעוצב עם חדשות תעופה, יעדים סודיים ודילים:", "Receive curated aviation alerts, hidden gems, and deals:")}</span>
              </span>
              <form onSubmit={handleSubscribe} className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5 max-w-md">
                <div className="relative flex-1">
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder={t("הזן את כתובת המייל שלך...", "Enter your email address...")}
                    aria-label={t("כתובת מייל לניוזלטר", "Newsletter email address")}
                    className="w-full px-3.5 py-3 sm:py-2.5 rounded-full bg-surface border border-hairline-strong text-ink placeholder:text-ink-subtle text-sm sm:text-xs text-start"
                  />
                </div>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="editorial-btn-primary px-5 py-3 sm:py-2.5 text-xs shrink-0 flex items-center justify-center gap-1.5 min-h-[44px] cursor-pointer"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      <span>{t("שולח...", "Sending...")}</span>
                    </>
                  ) : (
                    <>
                      <span>{subscriptionResult ? t("מהדורה הבאה", "Next Edition") : t("הרשם לניוזלטר", "Subscribe")}</span>
                      <ArrowIcon className="w-3.5 h-3.5" />
                    </>
                  )}
                </button>
              </form>

              {errorMsg && (
                <div className="text-[11px] text-rose-700 dark:text-rose-300 mt-2.5 flex items-center gap-1.5 bg-rose-500/10 border border-rose-500/25 rounded-xl px-3 py-2 max-w-md">
                  <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                  <span>{errorMsg}</span>
                </div>
              )}

              {subscriptionResult && (
                <div className="mt-3 p-3.5 rounded-2xl bg-surface border border-brand/25 shadow-[var(--shadow-card)] max-w-md space-y-2 text-start">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <span className="text-[11px] font-bold text-brand flex items-center gap-1.5">
                      <Check className="w-3.5 h-3.5 shrink-0" />
                      <span>
                        {t("מהדורה", "Edition")} #{subscriptionResult.edition_number} • {subscriptionResult.edition_badge}
                      </span>
                    </span>
                    <span dir="ltr" className="text-[10px] px-2 py-0.5 rounded-full bg-elevated text-ink-muted font-mono tabular-nums">
                      {subscriptionResult.dispatch_date}
                    </span>
                  </div>
                  <p className="text-xs font-bold text-ink leading-snug">
                    {subscriptionResult.edition_title}
                  </p>
                  <p className="text-[11px] text-ink-muted leading-relaxed">
                    {subscriptionResult.message}
                  </p>
                  {subscriptionResult.headlines?.length > 0 && (
                    <ul className="space-y-1 pt-1.5 border-t border-hairline text-[11px] text-ink-muted">
                      {subscriptionResult.headlines.slice(0, 3).map((hl, idx) => (
                        <li key={idx} className="flex items-start gap-1.5">
                          <Sparkles className="w-3 h-3 text-brand shrink-0 mt-0.5" />
                          <span>{hl}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    {subscriptionResult.preview_html && (
                      <button
                        type="button"
                        onClick={() => setShowEmailPreviewModal(true)}
                        className="text-[11px] font-bold text-brand hover:text-brand-hover flex items-center gap-1 transition py-1 cursor-pointer"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        <span>{t("צפה בעיצוב המייל", "Preview email")}</span>
                      </button>
                    )}
                    <span className="text-[10px] text-ink-subtle">
                      {t("לחיצה נוספת תשלח את המהדורה הבאה", "Click again for next edition")}
                    </span>
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="space-y-3">
            <h4 className="text-sm font-bold text-ink font-serif">{t("יעדים מובילים", "Top Destinations")}</h4>
            <ul className="space-y-2 text-xs text-ink-muted">
              <li><a href="/destinations" className="hover:text-brand transition-colors inline-block py-0.5">{t("באלי, אינדונזיה", "Bali, Indonesia")}</a></li>
              <li><a href="/destinations" className="hover:text-brand transition-colors inline-block py-0.5">{t("סנטוריני, יוון", "Santorini, Greece")}</a></li>
              <li><a href="/destinations" className="hover:text-brand transition-colors inline-block py-0.5">{t("האלפים השוויצריים", "Swiss Alps")}</a></li>
              <li><a href="/destinations" className="hover:text-brand transition-colors inline-block py-0.5">{t("האיים המלדיביים", "Maldives")}</a></li>
              <li><a href="/destinations" className="hover:text-brand transition-colors inline-block py-0.5">{t("טוקיו וקיוטו, יפן", "Tokyo & Kyoto, Japan")}</a></li>
              <li><a href="/destinations" className="hover:text-brand transition-colors inline-block py-0.5">{t("רומא וחוף אמלפי", "Rome & Amalfi Coast")}</a></li>
            </ul>
          </div>

          <div className="space-y-3">
            <h4 className="text-sm font-bold text-ink font-serif">{t("חוויות ומסלולים", "Experiences & Trips")}</h4>
            <ul className="space-y-2 text-xs text-ink-muted">
              <li><a href="/experiences" className="hover:text-brand transition-colors inline-block py-0.5">{t("ספארי וחיות בר", "Safari & Wildlife")}</a></li>
              <li><a href="/experiences" className="hover:text-brand transition-colors inline-block py-0.5">{t("צלילה ולגונות כחולות", "Diving & Lagoons")}</a></li>
              <li><a href="/experiences" className="hover:text-brand transition-colors inline-block py-0.5">{t("סיורי יין וקולינריה", "Wine & Culinary")}</a></li>
              <li><a href="/experiences" className="hover:text-brand transition-colors inline-block py-0.5">{t("סקי ופסגות מושלגות", "Ski & Alpine Peaks")}</a></li>
              <li><a href="/trips" className="hover:text-brand transition-colors inline-block py-0.5">{t("מסלולי 7 ימים מומלצים", "7-Day Itineraries")}</a></li>
              <li><a href="/discover" className="hover:text-brand transition-colors inline-block py-0.5">{t("גילוי ודילים חמים", "Discover & Deals")}</a></li>
            </ul>
          </div>

          <div className="col-span-2 md:col-span-1 space-y-3">
            <h4 className="text-sm font-bold text-ink font-serif">AgentTravelPlanner</h4>
            <ul className="grid grid-cols-2 md:grid-cols-1 gap-x-4 gap-y-2 text-xs text-ink-muted">
              <li><a href="/about" className="hover:text-brand transition-colors inline-block py-0.5">{t("אודות המיזם והחזון", "About & Vision")}</a></li>
              <li><a href="/about" className="hover:text-brand transition-colors inline-block py-0.5">{t("צוות 36+ מומחי הנסיעות", "36+ AI Specialists")}</a></li>
              <li><a href="/blog" className="hover:text-brand transition-colors inline-block py-0.5">{t("מגזין ובלוג המטיילים", "Travel Journal")}</a></li>
              <li><a href="/flights" className="hover:text-brand transition-colors inline-block py-0.5">{t("טיסות חגים מנתב״ג", "TLV Holiday Flights")}</a></li>
              <li><a href="/about" className="hover:text-brand transition-colors inline-block py-0.5">{t("תמיכה וסיוע 24/7", "24/7 Concierge")}</a></li>
            </ul>
          </div>
        </div>

        <div className="pt-8 border-t border-hairline flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-ink-subtle text-center sm:text-start">
          <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
            <span dir="ltr" className="tabular-nums">© {new Date().getFullYear()} AgentTravelPlanner.</span>
            <span>{t("כל הזכויות שמורות.", "All rights reserved.")}</span>
            <span className="hidden sm:inline">·</span>
            <span className="inline-flex items-center gap-1 text-ink-muted">
              {t("נבנה עבור מטיילים ברחבי תבל", "Crafted for global travelers")}
              <Heart className="w-3.5 h-3.5 text-rose-500 fill-rose-500 inline" />
            </span>
          </div>

          <div className="flex items-center gap-4 text-xs text-ink-muted">
            <span className="hover:text-brand transition-colors cursor-pointer">{t("תנאי שימוש", "Terms")}</span>
            <span>·</span>
            <span className="hover:text-brand transition-colors cursor-pointer">{t("פרטיות", "Privacy")}</span>
            <span>·</span>
            <span className="hover:text-brand transition-colors cursor-pointer">{t("אבטחה", "Security")}</span>
          </div>
        </div>
      </div>

      {showEmailPreviewModal && subscriptionResult?.preview_html && (
        <div
          className="fixed inset-0 z-50 flex items-end sm:items-center justify-center sm:p-4 bg-ink/40 dark:bg-black/80 backdrop-blur-sm"
          dir={dir}
        >
          <div className="relative w-full max-w-3xl rounded-t-3xl sm:rounded-3xl border border-hairline bg-surface shadow-[var(--shadow-float)] overflow-hidden flex flex-col max-h-[90dvh]">
            <div className="flex items-center justify-between px-4 sm:px-5 py-3.5 border-b border-hairline bg-elevated/60 gap-2">
              <div className="flex items-center gap-2 text-xs font-bold text-ink truncate">
                <Newspaper className="w-4 h-4 text-brand shrink-0" />
                <span className="truncate">
                  {t("תצוגה מקדימה", "Preview")} • #{subscriptionResult.edition_number}: {subscriptionResult.edition_badge}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setShowEmailPreviewModal(false)}
                className="min-w-[40px] min-h-[40px] rounded-full bg-surface hover:bg-elevated text-ink-muted hover:text-ink border border-hairline flex items-center justify-center transition-colors shrink-0 cursor-pointer"
                aria-label={t("סגור תצוגה מקדימה", "Close preview")}
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <iframe
              title={t("תצוגת מייל ניוזלטר", "Newsletter email preview")}
              srcDoc={subscriptionResult.preview_html}
              className="w-full h-[76dvh] sm:h-[72vh] border-0 bg-canvas"
              sandbox="allow-popups allow-popups-to-escape-sandbox"
            />
          </div>
        </div>
      )}
    </footer>
  );
};
