"use client";

import React, { useEffect, useState } from "react";
import { Calendar, Camera, CheckCircle2, Compass, ShieldAlert, Users, WifiOff } from "lucide-react";
import { getApiBaseUrl } from "@/utils/apiConfig";
import {
  CURRENCY_META, MINI_APP_VIEWS, TelegramThemeParamsSchema,
  TelegramWebAppVerifyRequestSchema, TelegramWebAppVerifyResponseSchema,
  formatCurrencyFromIls, formatDateDDMMYYYY,
  type MiniAppView, type TelegramCurrency, type TelegramThemeParams,
  type TelegramVerifyStatus, type TelegramWebAppUser,
} from "@/lib/validators/telegramWebAppSchemas";

interface TelegramWindowWebApp {
  initData?: string;
  themeParams?: Record<string, unknown>;
  ready?: () => void;
  expand?: () => void;
}
type TelegramHostWindow = Window & { Telegram?: { WebApp?: TelegramWindowWebApp } };

export interface TelegramMiniAppShellProps {
  initialView?: MiniAppView;
  destination?: string;
  tripDate?: string;
  budgetIls?: number;
  verifyEndpoint?: string;
  lang?: "he" | "en";
  onViewChange?: (view: MiniAppView) => void;
  children?: React.ReactNode;
}

const CURRENCIES: TelegramCurrency[] = ["ILS", "USD", "EUR"];
const safeHex = (v?: string) => (v && /^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/.test(v.trim()) ? v.trim() : undefined);

const VIEW_META: Record<MiniAppView, { he: string; en: string; descHe: string; descEn: string; icon: React.ComponentType<{ className?: string }> }> = {
  dashboard: { he: "לוח טיול", en: "Dashboard", descHe: "מסלול יומי, תקציב והתראות בזמן אמת.", descEn: "Daily itinerary, budget, and live alerts.", icon: Compass },
  scanner: { he: "סורק חכם", en: "Scanner", descHe: "סריקת תפריטים וקבלות עם כשרות והמרת מטבע.", descEn: "Menu/receipt scan with kosher and FX checks.", icon: Camera },
  "group-room": { he: "חדר קבוצתי", en: "Group Room", descHe: "סקרי קבוצה ופיצול הוצאות ב-₪ / $ / €.", descEn: "Group polls and split balances in ₪ / $ / €.", icon: Users },
  sos: { he: "חירום SOS", en: "SOS", descHe: "חירום מקומי (112/118), שגרירות ישראל וחב״ד.", descEn: "Local emergency numbers, Embassy, and Chabad.", icon: ShieldAlert },
};

const STATUS_BADGE: Record<TelegramVerifyStatus, { he: string; en: string; cls: string }> = {
  idle: { he: "טוען...", en: "Loading...", cls: "bg-elevated text-ink-muted border-hairline" },
  verifying: { he: "מאמת Telegram...", en: "Verifying Telegram...", cls: "bg-sky-500/10 text-sky-700 dark:text-sky-300 border-sky-500/25" },
  verified: { he: "מאומת בטלגרם", en: "Telegram Verified", cls: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30" },
  preview: { he: "מצב תצוגה מחוץ לטלגרם", en: "Browser Preview Mode", cls: "bg-amber-500/10 text-amber-800 dark:text-amber-300 border-amber-500/30" },
  unauthorized: { he: "אימות נכשל (401)", en: "Invalid Signature (401)", cls: "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/30" },
  offline: { he: "מצב לא מקוון", en: "Offline Fallback", cls: "bg-elevated text-ink-muted border-hairline-strong" },
};

export const TelegramMiniAppShell: React.FC<TelegramMiniAppShellProps> = ({
  initialView = "dashboard", destination = "טוקיו", tripDate = "2026-10-15",
  budgetIls = 12500, verifyEndpoint, lang = "he", onViewChange, children,
}) => {
  const isHe = lang !== "en";
  const tr = (he: string, en: string) => (isHe ? he : en);
  const [view, setView] = useState<MiniAppView>(initialView);
  const [currency, setCurrency] = useState<TelegramCurrency>("ILS");
  const [status, setStatus] = useState<TelegramVerifyStatus>("preview");
  const [user, setUser] = useState<TelegramWebAppUser | null>(null);
  const [authDateLabel, setAuthDateLabel] = useState("");
  const [theme, setTheme] = useState<TelegramThemeParams>({});
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const tg = (window as TelegramHostWindow).Telegram?.WebApp;
    if (!tg) return setStatus("preview");
    tg.ready?.();
    tg.expand?.();
    const parsedTheme = TelegramThemeParamsSchema.safeParse(tg.themeParams ?? {});
    if (parsedTheme.success) setTheme(parsedTheme.data);
    const reqParsed = TelegramWebAppVerifyRequestSchema.safeParse({
      init_data: typeof tg.initData === "string" ? tg.initData.trim() : "",
    });
    if (!reqParsed.success) return setStatus("preview");

    const controller = new AbortController();
    const url = verifyEndpoint || `${getApiBaseUrl()}/api/v1/telegram/webapp/verify`;
    setStatus("verifying");
    setErrorMsg(null);
    fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reqParsed.data),
      signal: controller.signal,
    })
      .then(async (res) => {
        if (res.status === 401 || res.status === 403) {
          setStatus("unauthorized");
          return setErrorMsg(isHe ? "חתימת Telegram initData לא תקינה או פגה." : "Telegram initData signature invalid or expired.");
        }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const parsed = TelegramWebAppVerifyResponseSchema.safeParse(await res.json());
        if (!parsed.success) throw new Error("Invalid verify response");
        setUser(parsed.data.user ?? null);
        setAuthDateLabel(formatDateDDMMYYYY(parsed.data.auth_date));
        setStatus("verified");
      })
      .catch((err: unknown) => {
        if (err instanceof Error && err.name === "AbortError") return;
        setStatus("offline");
        setErrorMsg(isHe ? "שרת האימות לא זמין — ממשיכים במצב מקומי." : "Verification server unavailable — continuing offline.");
      });
    return () => controller.abort();
  }, [verifyEndpoint, isHe]);

  const badge = STATUS_BADGE[status];
  const activeMeta = VIEW_META[view];
  const ActiveIcon = activeMeta.icon;
  const formattedTripDate = formatDateDDMMYYYY(tripDate);
  const bgOverride = safeHex(theme.bg_color);
  const textOverride = safeHex(theme.text_color);
  const accentOverride = safeHex(theme.button_color);
  const style: React.CSSProperties = {
    ...(bgOverride ? { backgroundColor: bgOverride } : {}),
    ...(textOverride ? { color: textOverride } : {}),
    ...(accentOverride ? ({ "--tg-accent": accentOverride } as React.CSSProperties) : {}),
  };

  return (
    <section dir={isHe ? "rtl" : "ltr"} style={style} className="editorial-card text-ink rounded-3xl p-4 sm:p-6 space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="font-bold text-ink text-base sm:text-lg tracking-tight">{tr("וואנדרלאסט · מיני־אפ טלגרם", "Wanderlust · Telegram Mini App")}</h2>
            <span className={`px-2.5 py-0.5 rounded-full border text-[11px] font-bold flex items-center gap-1 ${badge.cls}`}>
              {status === "verified" ? <CheckCircle2 className="w-3 h-3" /> : status === "offline" ? <WifiOff className="w-3 h-3" /> : null}
              {tr(badge.he, badge.en)}
            </span>
          </div>
          <p className="text-xs text-ink-muted flex flex-wrap items-center gap-2">
            <span>{destination}</span>
            {formattedTripDate && <span className="inline-flex items-center gap-1 text-brand"><Calendar className="w-3 h-3" /><span dir="ltr" className="font-mono tabular-nums">{formattedTripDate}</span></span>}
            {user && <span className="text-emerald-700 dark:text-emerald-300">{user.first_name}{user.username ? <span dir="ltr" className="font-mono ms-1">@{user.username}</span> : null}</span>}
          </p>
        </div>
        <div className="flex items-center gap-1 rounded-xl bg-elevated p-1 border border-hairline">
          {CURRENCIES.map((c) => (
            <button key={c} type="button" onClick={() => setCurrency(c)} className={`min-h-[36px] px-2.5 py-1 rounded-lg text-[11px] font-bold transition ${currency === c ? "bg-brand text-white dark:text-slate-950" : "text-ink-muted hover:bg-surface"}`}>
              <span dir="ltr">{CURRENCY_META[c].symbol} {c}</span>
            </button>
          ))}
        </div>
      </header>

      {errorMsg && <div className={`p-2.5 rounded-xl border text-xs ${status === "unauthorized" ? "bg-rose-500/10 border-rose-500/30 text-rose-700 dark:text-rose-300" : "bg-amber-500/10 border-amber-500/30 text-amber-800 dark:text-amber-300"}`}>{errorMsg}</div>}

      <nav className="grid grid-cols-2 sm:grid-cols-4 gap-2" aria-label={tr("ניווט מיני־אפ", "Mini App Navigation")}>
        {MINI_APP_VIEWS.map((key) => {
          const item = VIEW_META[key];
          const Icon = item.icon;
          const active = view === key;
          return (
            <button key={key} type="button" onClick={() => { setView(key); onViewChange?.(key); }} aria-pressed={active}
              className={`min-h-[44px] flex items-center justify-center gap-1.5 rounded-2xl border px-3 py-2.5 text-xs font-bold transition ${active ? "bg-brand-soft border-brand/40 text-brand" : "bg-elevated border-hairline text-ink-muted hover:border-hairline-strong"}`}>
              <Icon className="w-4 h-4 shrink-0" /><span>{tr(item.he, item.en)}</span>
            </button>
          );
        })}
      </nav>

      <div className="rounded-2xl bg-elevated border border-hairline p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2"><ActiveIcon className="w-4 h-4 text-brand shrink-0" /><span className="font-bold text-ink text-sm">{tr(activeMeta.he, activeMeta.en)}</span></div>
          <div className="text-xs text-emerald-700 dark:text-emerald-300 font-bold">{tr("תקציב:", "Budget:")} <span dir="ltr" className="font-mono tabular-nums">{formatCurrencyFromIls(budgetIls, currency)}</span></div>
        </div>
        <p className="text-xs text-ink-muted">{tr(activeMeta.descHe, activeMeta.descEn)}</p>
        {authDateLabel && <p className="text-[11px] text-ink-subtle">{tr("אימות אחרון:", "Last verified:")} <span dir="ltr" className="font-mono tabular-nums">{authDateLabel}</span></p>}
        {children}
      </div>
    </section>
  );
};
