"use client";

import React, { useRef, useEffect } from "react";
import {
  Terminal,
  Plane,
  Calendar,
  DollarSign,
  Sparkles,
  CheckCircle2,
  Wrench,
  ShieldAlert,
  Cpu,
  CloudSun,
  ShieldCheck,
  Compass,
  Navigation,
  Utensils,
  ShoppingBag,
  CalendarCheck,
  Radio,
  MessageSquare,
  Database,
  Brain,
  Wifi,
  Award,
  Users,
  Scale,
  Moon,
} from "lucide-react";
import { useLocale } from "@/context/LocaleContext";

export interface StreamLogItem {
  id: string;
  type: "step" | "tool_call" | "chunk" | "done" | "error";
  agent?: string;
  stage?: string;
  title?: string;
  message?: string;
  tool?: string;
  summary?: string;
  timestamp: string;
}

interface AgentStreamLogsProps {
  logs: StreamLogItem[];
  activeAgent: string | null;
  isStreaming: boolean;
}

export const AgentStreamLogs: React.FC<AgentStreamLogsProps> = ({ logs, activeAgent, isStreaming }) => {
  const { dir, t } = useLocale();
  const terminalBottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    terminalBottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  const agents = [
    { id: "travel_orchestrator", name: t("מנהל התכנון הראשי", "Lead Orchestrator"), role: t("תיאום ובניית המסלול", "Trip coordination"), icon: Sparkles, color: "text-purple-700 dark:text-purple-300", activeBg: "bg-purple-500/10 border-purple-500/40" },
    { id: "knowledge_rag_agent", name: t("מדריך היעדים המקומי", "Local RAG Guide"), role: t("אטרקציות ומידע לישראלים", "Destination intelligence"), icon: Database, color: "text-violet-700 dark:text-violet-300", activeBg: "bg-violet-500/10 border-violet-500/40" },
    { id: "reasoning_agent", name: t('בקרת איכות ולו"ז', "Schedule QA"), role: t("אימות מרחקים ושעות פתיחה", "Distance & hours check"), icon: Brain, color: "text-fuchsia-700 dark:text-fuchsia-300", activeBg: "bg-fuchsia-500/10 border-fuchsia-500/40" },
    { id: "flight_hotel_agent", name: t("טיסות ולינה", "Flights & Stays"), role: t("איתור כרטיסים ומלונות", "Fares & hotel lookup"), icon: Plane, color: "text-blue-700 dark:text-blue-300", activeBg: "bg-blue-500/10 border-blue-500/40" },
    { id: "itinerary_agent", name: t("מסלולים ואטרקציות", "Itinerary Builder"), role: t("תכנון יומי וקולינריה", "Daily plan & dining"), icon: Calendar, color: "text-cyan-700 dark:text-cyan-300", activeBg: "bg-cyan-500/10 border-cyan-500/40" },
    { id: "weather_packing_agent", name: t("אקלים ואריזה חכמה", "Weather & Packing"), role: t("תחזית ורשימת ציוד", "Forecast & checklist"), icon: CloudSun, color: "text-amber-700 dark:text-amber-300", activeBg: "bg-amber-500/10 border-amber-500/40" },
    { id: "safety_advisory_agent", name: t("ביטחון, ויזות ובריאות", "Safety & Visas"), role: t("פרוטוקול כניסה וחירום", "Entry & emergency rules"), icon: ShieldCheck, color: "text-rose-700 dark:text-rose-300", activeBg: "bg-rose-500/10 border-rose-500/40" },
    { id: "culture_events_agent", name: t("פנינות נסתרות ותרבות", "Culture & Events"), role: t("פסטיבלים וספוטים סודיים", "Festivals & hidden gems"), icon: Compass, color: "text-indigo-700 dark:text-indigo-300", activeBg: "bg-indigo-500/10 border-indigo-500/40" },
    { id: "budget_agent", name: t("מבקר תקציב פיננסי", "Budget Auditor"), role: t("ביקורת וכרית ביטחון 10%", "Audit & 10% buffer"), icon: DollarSign, color: "text-emerald-700 dark:text-emerald-300", activeBg: "bg-emerald-500/10 border-emerald-500/40" },
    { id: "transit_agent", name: t("ניווט ותחבורה", "Transit & Metro"), role: t("מטרו, העברות וכרטיסי עיר", "Passes & transfers"), icon: Navigation, color: "text-sky-700 dark:text-sky-300", activeBg: "bg-sky-500/10 border-sky-500/40" },
    { id: "culinary_agent", name: t("קולינריה וכשרות", "Culinary & Kosher"), role: t("מסעדות שף, כשרות וברים", "Chef tables & kosher"), icon: Utensils, color: "text-amber-700 dark:text-amber-300", activeBg: "bg-amber-500/10 border-amber-500/40" },
    { id: "shopping_taxfree_agent", name: t('שופינג והחזרי מע"מ', "Shopping & VAT"), role: t('החזרי מע"מ ואאוטלטים', "Tax-free & outlets"), icon: ShoppingBag, color: "text-pink-700 dark:text-pink-300", activeBg: "bg-pink-500/10 border-pink-500/40" },
    { id: "calendar_sync_agent", name: t("סנכרון יומנים", "Calendar Sync"), role: "Google Calendar & iCal", icon: CalendarCheck, color: "text-blue-700 dark:text-blue-300", activeBg: "bg-blue-500/10 border-blue-500/40" },
    { id: "ground_sentinel_agent", name: t("מודיעין שטח והתרעות", "Ground Sentinel"), role: t("שביתות, כייסים וחירום", "Strikes & local alerts"), icon: Radio, color: "text-red-700 dark:text-red-300", activeBg: "bg-red-500/10 border-red-500/40" },
    { id: "whatsapp_butler_agent", name: t("קונסיירז' WhatsApp", "WhatsApp Butler"), role: t("תדריכים יומיים לשיתוף", "Shareable daily briefs"), icon: MessageSquare, color: "text-emerald-700 dark:text-emerald-300", activeBg: "bg-emerald-500/10 border-emerald-500/40" },
    { id: "travel_memory_agent", name: t("העדפות מטייל אישיות", "Traveler Memory"), role: t("דרכון, כרונולוגיה והעדפות", "History & preferences"), icon: Brain, color: "text-teal-700 dark:text-teal-300", activeBg: "bg-teal-500/10 border-teal-500/40" },
    { id: "shabbat_halacha_agent", name: t("שבת והלכה", "Shabbat & Halacha"), role: t('נרות, עירוב וחב"ד במרחק הליכה', "Candles, eruv & Chabad"), icon: Moon, color: "text-indigo-700 dark:text-indigo-300", activeBg: "bg-indigo-500/10 border-indigo-500/40" },
    { id: "connectivity_mobility_agent", name: t("קישוריות ונהיגה", "eSIM & Mobility"), role: t("eSIM, רישיון בינלאומי ו-EV", "eSIM, IDP & EV charging"), icon: Wifi, color: "text-sky-700 dark:text-sky-300", activeBg: "bg-sky-500/10 border-sky-500/40" },
    { id: "protection_rerouting_agent", name: t("ביטוח וחוק טיבי", "Flight Protection"), role: t("פיצויים וביטול טיסה", "Delay rights & rerouting"), icon: Scale, color: "text-rose-700 dark:text-rose-300", activeBg: "bg-rose-500/10 border-rose-500/40" },
    { id: "loyalty_vault_agent", name: t("מועדונים וכספת", "Loyalty & Vault"), role: t("נקודות תעופה, לאונג' ומסמכים", "Points, lounges & docs"), icon: Award, color: "text-luxury", activeBg: "bg-amber-500/10 border-amber-500/40" },
    { id: "group_split_agent", name: t("פיצול קבוצה", "Group Split"), role: t("איזון הוצאות וסליקה חכמה", "Shared expense settle"), icon: Users, color: "text-lime-700 dark:text-lime-300", activeBg: "bg-lime-500/10 border-lime-500/40" },
    { id: "trip_critic_agent", name: t("בקרת איכות מסלול", "Trip Critic"), role: t("אימות עומס, זמנים ואיכות", "Pacing & quality audit"), icon: ShieldCheck, color: "text-emerald-700 dark:text-emerald-300", activeBg: "bg-emerald-500/10 border-emerald-500/40" },
    { id: "bundle_deal_negotiator_agent", name: t("מומחה הטבות והגנת מחיר", "Deal & Price Guard"), role: t("הנחות -10%, תקרת ₪ והגנת מחיר", "-10% bundles & price watch"), icon: Sparkles, color: "text-luxury", activeBg: "bg-amber-500/10 border-amber-500/40" },
  ];

  const latestStepWithStage = [...logs].reverse().find((l) => l.stage);
  const currentStage = latestStepWithStage?.stage || (isStreaming ? "PROCESSING" : "READY");

  return (
    <div className="editorial-card rounded-3xl p-4 sm:p-7 space-y-5 relative overflow-x-clip" dir={dir}>
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 relative z-10">
        <div className="flex items-start sm:items-center gap-3">
          <div className="p-2.5 rounded-2xl bg-brand-soft border border-brand/25 text-brand shrink-0">
            <Cpu className="w-5 h-5" />
          </div>
          <div className="min-w-0 text-start">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-serif text-base sm:text-lg font-bold text-ink tracking-tight">
                {t("מעקב תכנון החופשה החי — 36+ מומחי הנסיעות שלנו", "Live Trip Planning — 36+ AI Travel Specialists")}
              </h3>
              <span dir="ltr" className="text-[10px] px-2 py-0.5 rounded-full bg-elevated text-ink-muted font-mono border border-hairline shrink-0">
                STAGE: {currentStage}
              </span>
            </div>
            <p className="text-xs text-ink-muted mt-1 leading-relaxed">
              {t(
                'עדכון בזמן אמת של חיפוש טיסות מנתב"ג, מלונות בוטיק, זמני שבת וכשרות, תקציב ואטרקציות.',
                "Real-time updates for TLV flights, boutique stays, Shabbat/kosher timing, budget & attractions."
              )}
            </p>
          </div>
        </div>

        <div className="self-start sm:self-center shrink-0">
          {isStreaming ? (
            <span className="inline-flex items-center gap-2 text-xs text-brand font-bold bg-brand-soft px-3.5 py-1.5 rounded-full border border-brand/30">
              <span className="w-2.5 h-2.5 rounded-full bg-brand animate-ping motion-reduce:animate-none" />
              {t("המומחים מתכננים בזמן אמת...", "Specialists planning live...")}
            </span>
          ) : (
            <span className="inline-flex text-xs text-ink-muted bg-elevated px-3.5 py-1.5 rounded-full border border-hairline font-medium">
              {t("מוכן לתכנון החופשה", "Ready to plan")}
            </span>
          )}
        </div>
      </div>

      {/* Specialist Travel Team Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2 sm:gap-2.5 relative z-10">
        {agents.map((agent) => {
          const Icon = agent.icon;
          const isActive = activeAgent === agent.id;
          const isFinished = !isStreaming && logs.some((l) => l.agent === agent.id);

          return (
            <div
              key={agent.id}
              className={`p-3 rounded-2xl border text-start transition-all duration-300 relative flex flex-col justify-between min-h-[84px] sm:min-h-[96px] ${
                isActive
                  ? `${agent.activeBg} shadow-md scale-[1.01] ring-1 ring-brand/40`
                  : isFinished
                  ? "bg-surface border-hairline-strong text-ink"
                  : "bg-elevated/70 border-hairline text-ink-muted"
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <div className={`p-1.5 rounded-xl bg-surface border border-hairline ${agent.color}`}>
                  <Icon className="w-4 h-4" />
                </div>
                {isActive && (
                  <span className="flex h-2 w-2 relative">
                    <span className="animate-ping motion-reduce:animate-none absolute inline-flex h-full w-full rounded-full bg-brand opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-brand"></span>
                  </span>
                )}
                {isFinished && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />}
              </div>
              <div>
                <div className="font-bold text-[11px] text-ink truncate">{agent.name}</div>
                <div className="text-[9.5px] text-ink-subtle truncate mt-0.5">{agent.role}</div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Live Planning Steps Container */}
      <div className="rounded-2xl bg-canvas border border-hairline overflow-hidden shadow-inner font-mono text-xs text-start relative z-10">
        {/* Titlebar */}
        <div className="bg-elevated px-3.5 sm:px-4 py-2.5 border-b border-hairline flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <div className="flex gap-1.5 shrink-0">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-500/70 inline-block" />
              <span className="w-2.5 h-2.5 rounded-full bg-amber-500/70 inline-block" />
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/70 inline-block" />
            </div>
            <span className="text-[11px] text-ink-muted ms-1 sm:ms-2 font-sans font-medium flex items-center gap-1.5 truncate">
              <Terminal className="w-3.5 h-3.5 text-brand shrink-0" />
              <span className="truncate">{t("שלבי הכנת המסלול בזמן אמת", "Live planning log")}</span>
            </span>
          </div>
          <span className="text-[10px] text-ink-subtle font-sans shrink-0 tabular-nums">
            {logs.length} {t("עדכונים התקבלו", "events")}
          </span>
        </div>

        {/* Logs Area */}
        <div className="p-3.5 sm:p-4 max-h-72 sm:max-h-80 overflow-y-auto space-y-2.5">
          {logs.length === 0 ? (
            <div className="py-8 text-center text-ink-muted font-sans">
              <Sparkles className="w-6 h-6 mx-auto mb-2 text-brand/70" />
              <p className="text-xs font-medium text-ink">{t("ממתין לפרטי החופשה כדי להתחיל לתכנן עבורך...", "Waiting for trip details to begin planning...")}</p>
              <p className="text-[11px] text-ink-subtle mt-1">
                {t(
                  "בחרו מוצא, יעד ותקציב כדי לראות את 36+ מומחי הנסיעות שלנו בונים עבורכם את המסע.",
                  "Pick an origin, destination, and budget to watch our 36+ AI specialists build your trip."
                )}
              </p>
            </div>
          ) : (
            logs.map((log) => {
              if (log.type === "step") {
                return (
                  <div key={log.id} className="flex items-start gap-2.5 text-ink">
                    <span dir="ltr" className="tabular-nums text-ink-subtle text-[10px] whitespace-nowrap mt-0.5">{log.timestamp}</span>
                    <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-indigo-500/10 text-indigo-700 dark:text-indigo-300 border border-indigo-500/25 shrink-0">
                      {t("שלב", "STEP")}
                    </span>
                    <div className="min-w-0">
                      <span className="font-semibold text-ink font-sans text-xs">{log.title}</span>
                      {log.message && <p className="text-ink-muted font-sans text-xs mt-0.5 leading-relaxed">{log.message}</p>}
                    </div>
                  </div>
                );
              }

              if (log.type === "tool_call") {
                return (
                  <div key={log.id} className="flex items-start gap-2.5 text-brand bg-brand-soft p-2.5 rounded-xl border border-brand/20">
                    <span dir="ltr" className="tabular-nums text-brand/80 text-[10px] whitespace-nowrap mt-0.5">{log.timestamp}</span>
                    <Wrench className="w-3.5 h-3.5 text-brand mt-0.5 shrink-0" />
                    <div className="min-w-0">
                      <span dir="ltr" className="font-semibold text-xs font-mono text-brand inline-block">{log.tool}()</span>
                      {log.summary && <p className="text-ink-muted font-sans text-xs mt-0.5 leading-relaxed">{log.summary}</p>}
                    </div>
                  </div>
                );
              }

              if (log.type === "done") {
                return (
                  <div key={log.id} className="flex items-start gap-2.5 text-emerald-800 dark:text-emerald-200 bg-emerald-500/10 p-2.5 rounded-xl border border-emerald-500/25">
                    <span dir="ltr" className="tabular-nums text-emerald-700 dark:text-emerald-400 text-[10px] whitespace-nowrap mt-0.5">{log.timestamp}</span>
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 mt-0.5 shrink-0" />
                    <div className="min-w-0">
                      <span className="font-bold text-xs font-sans">{log.title || t("התוכנית הושלמה בהצלחה", "Plan completed successfully")}</span>
                      {log.message && <p className="text-emerald-700/90 dark:text-emerald-300/90 font-sans text-xs mt-0.5 leading-relaxed">{log.message}</p>}
                    </div>
                  </div>
                );
              }

              if (log.type === "error") {
                return (
                  <div key={log.id} className="flex items-start gap-2.5 text-rose-800 dark:text-rose-200 bg-rose-500/10 p-2.5 rounded-xl border border-rose-500/25">
                    <ShieldAlert className="w-4 h-4 text-rose-600 dark:text-rose-400 mt-0.5 shrink-0" />
                    <div className="min-w-0">
                      <span className="font-bold text-xs font-sans">{log.title}</span>
                      {log.message && <p className="text-rose-700/90 dark:text-rose-300/90 font-sans text-xs mt-0.5 leading-relaxed">{log.message}</p>}
                    </div>
                  </div>
                );
              }

              return null;
            })
          )}
          <div ref={terminalBottomRef} />
        </div>
      </div>
    </div>
  );
};
