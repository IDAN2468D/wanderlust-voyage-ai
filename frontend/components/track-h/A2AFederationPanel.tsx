"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Activity, Ban, Bot, CheckCircle2, Radio, RefreshCw, Send, ShieldCheck } from "lucide-react";
import {
  A2A_STATUS_LABELS, formatA2ATimestamp,
  type A2AArtifact, type A2ACurrency, type A2ATaskResponse, type A2ATaskState, type AgentCard,
} from "@/lib/validators/a2aSchemas";

export interface A2AFederationPanelProps {
  lang?: "he" | "en"; isHe?: boolean; authToken?: string; tenantId?: string; defaultDestination?: string;
}
interface TraceEntry extends A2ATaskResponse { stageLog: string[]; displayTime: string; }

type SseEvent = { id?: string; state?: A2ATaskState; stage?: string; message?: string; artifact?: A2AArtifact; timestamp?: string };

const BADGE: Record<A2ATaskState, string> = {
  submitted: "bg-elevated text-ink-muted border-hairline-strong",
  working: "bg-sky-500/10 text-sky-700 dark:text-sky-300 border-sky-500/30 animate-pulse",
  completed: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
  failed: "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/30",
  canceled: "bg-amber-500/10 text-amber-800 dark:text-amber-300 border-amber-500/30",
};
const isActive = (s: A2ATaskState) => s === "submitted" || s === "working";

export const A2AFederationPanel: React.FC<A2AFederationPanelProps> = ({
  lang, isHe: isHeProp, authToken, tenantId = "wanderlust-ui", defaultDestination = "Athens",
}) => {
  const isHe = isHeProp ?? (lang ? lang !== "en" : true);
  const tr = (he: string, en: string) => (isHe ? he : en);

  const [card, setCard] = useState<AgentCard | null>(null);
  const [cardErr, setCardErr] = useState<string | null>(null);
  const [loadingCard, setLoadingCard] = useState(false);
  const [destination, setDestination] = useState(defaultDestination);
  const [prompt, setPrompt] = useState(isHe ? "תכנן חופשה של 4 ימים כולל תקציב" : "Plan a 4-day getaway with budget");
  const [currency, setCurrency] = useState<A2ACurrency>("ILS");
  const [token, setToken] = useState(authToken || "");
  const [streaming, setStreaming] = useState(false);
  const [streamStage, setStreamStage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tasks, setTasks] = useState<TraceEntry[]>([]);

  const reqHeaders = useCallback((): HeadersInit => {
    const h: Record<string, string> = { "Content-Type": "application/json", "X-A2A-Tenant": tenantId };
    if (token.trim()) h.Authorization = `Bearer ${token.trim()}`;
    return h;
  }, [tenantId, token]);

  const fetchCard = useCallback(async () => {
    if (typeof window === "undefined") return;
    setLoadingCard(true);
    setCardErr(null);
    try {
      const res = await fetch("/api/a2a?action=card", { cache: "no-store" });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.detail || `HTTP ${res.status}`);
      setCard(data as AgentCard);
    } catch (e: unknown) {
      setCardErr(e instanceof Error ? e.message : isHe ? "שגיאה בטעינת Agent Card" : "Failed to load Agent Card");
    } finally { setLoadingCard(false); }
  }, [isHe]);

  useEffect(() => { if (typeof window !== "undefined") void fetchCard(); }, [fetchCard]);

  const applyUpdate = (id: string, state?: A2ATaskState, stage?: string, artifact?: A2AArtifact, ts?: string) => {
    if (stage) setStreamStage(stage);
    setTasks((prev) => {
      const idx = prev.findIndex((x) => x.id === id);
      const displayTime = formatA2ATimestamp(ts);
      if (idx === -1) {
        return [{ id, status: { state: state || "submitted", timestamp: ts }, artifacts: artifact ? [artifact] : [], history: [], metadata: {}, stageLog: stage ? [stage] : [], displayTime }, ...prev].slice(0, 8);
      }
      const cur = prev[idx];
      const stageLog = stage && !cur.stageLog.includes(stage) ? [...cur.stageLog, stage] : cur.stageLog;
      const artifacts = artifact ? [...cur.artifacts, artifact] : cur.artifacts;
      const next: TraceEntry = { ...cur, status: { ...cur.status, state: state || cur.status.state, timestamp: ts || cur.status.timestamp }, artifacts, stageLog, displayTime };
      return [...prev.slice(0, idx), next, ...prev.slice(idx + 1)];
    });
  };

  const submitStreamTask = async () => {
    if (!prompt.trim() || streaming) return;
    setStreaming(true);
    setError(null);
    setStreamStage("[STAGE: A2A_FEDERATION] submitting");
    try {
      const res = await fetch("/api/a2a", {
        method: "POST", headers: reqHeaders(),
        body: JSON.stringify({
          action: "sendSubscribe",
          payload: { message: { role: "user", parts: [{ type: "text", text: prompt.trim() }] }, destination: destination.trim() || undefined, currency, metadata: { source: "A2AFederationPanel" } },
        }),
      });
      if (!res.ok) { const errData = await res.json().catch(() => ({ detail: `HTTP ${res.status}` })); throw new Error(errData.detail || `HTTP ${res.status}`); }
      if (!res.body) throw new Error(tr("זרם SSE ריק", "Empty SSE stream"));
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
        const chunks = buf.split("\n\n");
        buf = chunks.pop() || "";
        for (const chunk of chunks) {
          const line = chunk.split("\n").find((l) => l.startsWith("data:"));
          if (!line) continue;
          const raw = line.slice(5).trim();
          if (!raw || raw === "[DONE]") continue;
          try {
            const ev = JSON.parse(raw) as SseEvent;
            const stage = ev.stage ? (ev.message ? `${ev.stage} ${ev.message}` : ev.stage) : ev.message;
            if (ev.id) applyUpdate(ev.id, ev.state, stage, ev.artifact, ev.timestamp);
            else if (stage) setStreamStage(stage);
          } catch { setStreamStage(raw); }
        }
      }
    } catch (e: unknown) { setError(e instanceof Error ? e.message : tr("שגיאה בהזרמת A2A", "A2A streaming error")); }
    finally { setStreaming(false); }
  };

  const cancelTask = async (taskId: string) => {
    setError(null);
    try {
      const res = await fetch("/api/a2a", { method: "POST", headers: reqHeaders(), body: JSON.stringify({ action: "cancel", taskId }) });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.detail || `HTTP ${res.status}`);
      const t = data as A2ATaskResponse;
      applyUpdate(t.id, t.status.state, "[STAGE: A2A_FEDERATION] canceled", undefined, t.status.timestamp);
    } catch (e: unknown) { setError(e instanceof Error ? e.message : tr("ביטול המשימה נכשל", "Cancel failed")); }
  };

  return (
    <section dir={isHe ? "rtl" : "ltr"} className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 transition-all duration-300">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-700 dark:text-indigo-300 border border-indigo-500/25 shrink-0"><Bot className="w-5 h-5" /></div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base">{tr("שער פדרציית A2A (סוכן #35)", "A2A Federation Gateway (Agent #35)")}</h3>
            <p className="text-xs text-ink-muted">{tr("גילוי Agent Card והזרמת משימות בין-סוכנים בשידור חי", "Live Agent Card discovery and SSE task delegation")}</p>
          </div>
        </div>
        <button type="button" onClick={fetchCard} disabled={loadingCard} className="min-h-[44px] px-3.5 py-2 rounded-xl bg-elevated hover:bg-brand-soft border border-hairline text-xs font-semibold text-ink flex items-center gap-1.5 transition">
          <RefreshCw className={`w-3.5 h-3.5 ${loadingCard ? "animate-spin" : ""}`} />{tr("רענן כרטיס", "Refresh Card")}
        </button>
      </div>
      {cardErr && <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/25 text-xs text-rose-700 dark:text-rose-300">{cardErr}</div>}
      {card && (
        <div className="p-3.5 rounded-2xl bg-elevated border border-hairline space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-ink flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-300 shrink-0" />{card.name} <span className="font-mono text-indigo-700 dark:text-indigo-300 tabular-nums" dir="ltr">v{card.version}</span></span>
            <div className="flex items-center gap-1.5 text-[11px]">
              <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25">{card.capabilities.streaming ? tr("SSE פעיל", "SSE On") : tr("ללא SSE", "SSE Off")}</span>
              <span className="px-2 py-0.5 rounded-full bg-surface text-ink-muted border border-hairline">{card.capabilities.pushNotifications ? tr("Push פעיל", "Push On") : tr("ללא Push", "No Push")}</span>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5">{card.skills.map((s) => <span key={s.id} className="px-2.5 py-0.5 rounded-lg bg-indigo-500/10 border border-indigo-500/25 text-[11px] text-indigo-700 dark:text-indigo-200 font-mono" dir="ltr">{s.id}</span>)}</div>
        </div>
      )}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-2">
        <input value={destination} onChange={(e) => setDestination(e.target.value)} placeholder={tr("יעד", "Destination")} className="min-h-[44px] px-3 py-2 rounded-xl bg-elevated border border-hairline-strong text-xs text-ink placeholder:text-ink-subtle focus:outline-none focus:border-brand" />
        <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder={tr("תיאור משימת A2A", "A2A task message")} className="sm:col-span-2 min-h-[44px] px-3 py-2 rounded-xl bg-elevated border border-hairline-strong text-xs text-ink placeholder:text-ink-subtle focus:outline-none focus:border-brand" />
        <select value={currency} onChange={(e) => setCurrency(e.target.value as A2ACurrency)} className="min-h-[44px] px-3 py-2 rounded-xl bg-elevated border border-hairline-strong text-xs text-ink"><option value="ILS">₪ ILS</option><option value="USD">$ USD</option><option value="EUR">€ EUR</option></select>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <input type="password" value={token} onChange={(e) => setToken(e.target.value)} placeholder={tr("טוקן Bearer (אופציונלי)", "Bearer token (optional)")} dir="ltr" className="flex-1 min-w-[180px] min-h-[44px] px-3 py-2 rounded-xl bg-elevated border border-hairline-strong text-xs text-ink placeholder:text-ink-subtle font-mono focus:outline-none focus:border-brand" />
        <button type="button" onClick={submitStreamTask} disabled={streaming} className="min-h-[44px] px-4 py-2 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center gap-1.5 transition">
          {streaming ? <Radio className="w-3.5 h-3.5 animate-pulse" /> : <Send className="w-3.5 h-3.5" />}{streaming ? tr("מזרים שלבי ביצוע...", "Streaming stages...") : tr("שלח משימת A2A (SSE)", "Send A2A Task (SSE)")}
        </button>
      </div>
      {streamStage && <div dir="ltr" className="p-2.5 rounded-xl bg-sky-500/10 border border-sky-500/25 text-[11px] text-sky-800 dark:text-sky-200 font-mono flex items-center gap-2"><Activity className="w-3.5 h-3.5 shrink-0" /><span className="break-all">{streamStage}</span></div>}
      {error && <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/25 text-xs text-rose-700 dark:text-rose-300">{error}</div>}
      <div className="space-y-2.5">
        {tasks.map((t) => (
          <div key={t.id} className="p-3.5 rounded-2xl bg-elevated border border-hairline space-y-2 transition-all duration-300">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2"><span className={`px-2 py-0.5 rounded-full border text-[11px] font-bold ${BADGE[t.status.state]}`}>{isHe ? A2A_STATUS_LABELS[t.status.state].he : A2A_STATUS_LABELS[t.status.state].en}</span><code dir="ltr" className="text-[11px] font-mono text-indigo-700 dark:text-indigo-200 bg-surface border border-hairline px-2 py-0.5 rounded-lg tabular-nums">{t.id}</code></div>
              <div className="flex items-center gap-2 text-[11px] text-ink-muted"><span dir="ltr" className="font-mono tabular-nums">{t.displayTime}</span>{isActive(t.status.state) && <button type="button" onClick={() => cancelTask(t.id)} className="min-h-[32px] px-2.5 py-1 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 text-rose-700 dark:text-rose-300 flex items-center gap-1"><Ban className="w-3 h-3" />{tr("בטל", "Cancel")}</button>}{t.status.state === "completed" && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-300" />}</div>
            </div>
            {t.stageLog.length > 0 && <div dir="ltr" className="text-[10px] font-mono text-sky-800 dark:text-sky-200 space-y-0.5">{t.stageLog.map((l, i) => <div key={`${t.id}-l-${i}`}>› {l}</div>)}</div>}
            {t.artifacts.length > 0 && <pre dir="ltr" className="text-[10px] font-mono text-ink bg-surface border border-hairline rounded-xl p-2.5 overflow-x-auto max-h-40">{JSON.stringify(t.artifacts, null, 2)}</pre>}
          </div>
        ))}
      </div>
    </section>
  );
};
