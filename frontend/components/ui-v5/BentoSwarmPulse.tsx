"use client";

import React from "react";
import { Activity, Check, ShieldCheck, Users } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";

export interface BentoSwarmPulseProps {
  sessionId?: string;
  travelers?: number;
  criticAudit?: { overall_score?: number; score?: number; verdict?: string } | null;
  reasoningTrace?: { confidence_score?: number; steps?: unknown[] } | null;
  isStreaming?: boolean;
  activeAgents?: string[];
  className?: string;
}

interface AgentPillDef {
  id: string;
  he: string;
  en: string;
}

const SWARM_AGENTS: AgentPillDef[] = [
  { id: "orchestrator", he: "מתזמר", en: "Orchestrator" },
  { id: "flights", he: "טיסות", en: "Flights" },
  { id: "hotels", he: "מלונות", en: "Hotels" },
  { id: "budget", he: "תקציב", en: "Budget" },
  { id: "weather", he: "אקלים", en: "Weather" },
  { id: "safety", he: "ויזה", en: "Visa" },
  { id: "culinary", he: "כשרות", en: "Culinary" },
  { id: "critic", he: "ביקורת", en: "Critic" },
];

export const BentoSwarmPulse: React.FC<BentoSwarmPulseProps> = ({
  sessionId,
  travelers = 2,
  criticAudit,
  reasoningTrace,
  isStreaming = false,
  activeAgents = [],
  className = "",
}) => {
  const { t, dir } = useLocale();

  const rawScore = criticAudit?.overall_score ?? criticAudit?.score;
  const fallbackConfidence =
    typeof reasoningTrace?.confidence_score === "number"
      ? Math.round(reasoningTrace.confidence_score * 100)
      : null;
  const qualityScore = typeof rawScore === "number" ? rawScore : fallbackConfidence;

  const activeSet = new Set(activeAgents.map((a) => a.toLowerCase()));
  const completedCount = isStreaming
    ? Math.max(0, SWARM_AGENTS.length - Math.max(activeSet.size, 1))
    : SWARM_AGENTS.length;

  const shortSession = sessionId ? sessionId.slice(0, 8) : null;

  return (
    <div dir={dir} className={`editorial-card p-4 flex flex-col justify-between min-w-0 h-full ${className}`}>
      <div className="flex items-center justify-between gap-2 mb-2.5">
        <div className="flex items-center gap-1.5 text-xs font-bold text-ink min-w-0">
          <span
            className={`w-2 h-2 rounded-full shrink-0 ${
              isStreaming
                ? "bg-brand animate-pulse motion-reduce:animate-none"
                : "bg-emerald-600 dark:bg-emerald-400"
            }`}
          />
          <span className="truncate">{t("דופק סוכני AI", "AI Swarm Pulse")}</span>
        </div>
        <span
          dir="ltr"
          className="tabular-nums text-[10px] font-bold px-2 py-0.5 rounded-full bg-brand-soft border border-brand/25 text-brand shrink-0"
        >
          {completedCount}/{SWARM_AGENTS.length}
        </span>
      </div>

      <div className="flex flex-wrap gap-1.5 mb-3">
        {SWARM_AGENTS.map((agent) => {
          const isAgentActive = isStreaming && (activeSet.size === 0 ? agent.id === "orchestrator" : activeSet.has(agent.id));
          return (
            <span
              key={agent.id}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[10px] font-semibold border transition-colors ${
                isAgentActive
                  ? "bg-brand-soft border-brand/40 text-brand"
                  : "bg-emerald-500/10 border-emerald-500/25 text-emerald-800 dark:text-emerald-200"
              }`}
            >
              {isAgentActive ? (
                <span className="w-1.5 h-1.5 rounded-full bg-brand animate-pulse motion-reduce:animate-none" />
              ) : (
                <Check className="w-2.5 h-2.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
              )}
              <span>{t(agent.he, agent.en)}</span>
            </span>
          );
        })}
      </div>

      <div className="flex flex-wrap items-center gap-1.5 pt-2 border-t border-hairline text-[10px]">
        {qualityScore !== null && (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/10 border border-amber-500/25 text-luxury font-bold">
            <ShieldCheck className="w-3 h-3 shrink-0" />
            <span dir="ltr" className="tabular-nums">{qualityScore}/100</span>
          </span>
        )}
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-elevated border border-hairline text-ink-muted font-medium">
          <Users className="w-3 h-3 text-ink-subtle shrink-0" />
          <span dir="ltr" className="tabular-nums">{travelers}</span>
        </span>
        {shortSession && (
          <span
            dir="ltr"
            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-elevated border border-hairline text-ink-subtle font-mono ms-auto"
            title={sessionId}
          >
            <Activity className="w-2.5 h-2.5 text-brand" />
            <span>{shortSession}</span>
          </span>
        )}
      </div>
    </div>
  );
};
