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
  submitted: "bg-slate-500/20 text-slate-200 border-slate-400/40",
  working: "bg-sky-500/20 text-sky-200 border-sky-400/40 animate-pulse",
  completed: "bg-emerald-500/20 text-emerald-200 border-emerald-400/40",
  failed: "bg-rose-500/20 text-rose-200 border-rose-400/40",
  canceled: "bg-amber-500/20 text-amber-200 border-amber-400/40",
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
    <section dir={isHe ? "rtl" : "ltr"} className="wanderlust-glass rounded-3xl border border-indigo-400/25 p-4 sm:p-6 space-y-4 transition-all duration-300">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-indigo-500/20 text-indigo-300 border border-indigo-400/30"><Bot className="w-5 h-5" /></div>
          <div>
            <h3 className="font-bold text-white text-sm sm:text-base">{tr("שער פדרציית A2A (סוכן #35)", "A2A Federation Gateway (Agent #35)")}</h3>
            <p className="text-xs text-slate-400">{tr("גילוי Agent Card והזרמת משימות בין-סוכנים בשידור חי", "Live Agent Card discovery and SSE task delegation")}</p>
          </div>
        </div>
        <button type="button" onClick={fetchCard} disabled={loadingCard} className="px-3 py-1.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-xs font-semibold text-white flex items-center gap-1.5 transition">
          <RefreshCw className={`w-3.5 h-3.5 ${loadingCard ? "animate-spin" : ""}`} />{tr("רענן כרטיס", "Refresh Card")}
        </button>
      </div>
      {cardErr && <div className="p-2.5 rounded-xl bg-rose-500/15 border border-rose-400/30 text-xs text-rose-200">{cardErr}</div>}
      {card && (
        <div className="p-3.5 rounded-2xl bg-white/5 border border-white/10 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-white flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-emerald-300" />{card.name} <span className="font-mono text-indigo-300" dir="ltr">v{card.version}</span></span>
            <div className="flex items-center gap-1.5 text-[11px]">
              <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-200 border border-emerald-400/30">{card.capabilities.streaming ? tr("SSE פעיל", "SSE On") : tr("ללא SSE", "SSE Off")}</span>
              <span className="px-2 py-0.5 rounded-full bg-white/5 text-slate-300 border border-white/10">{card.capabilities.pushNotifications ? tr("Push פעיל", "Push On") : tr("ללא Push", "No Push")}</span>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5">{card.skills.map((s) => <span key={s.id} className="px-2.5 py-0.5 rounded-lg bg-indigo-500/15 border border-indigo-400/30 text-[11px] text-indigo-100 font-mono" dir="ltr">{s.id}</span>)}</div>
        </div>
      )}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-2">
        <input value={destination} onChange={(e) => setDestination(e.target.value)} placeholder={tr("יעד", "Destination")} className="px-3 py-2 rounded-xl bg-white/5 border border-white/15 text-xs text-white focus:outline-none focus:border-indigo-400" />
        <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder={tr("תיאור משימת A2A", "A2A task message")} className="sm:col-span-2 px-3 py-2 rounded-xl bg-white/5 border border-white/15 text-xs text-white focus:outline-none focus:border-indigo-400" />
        <select value={currency} onChange={(e) => setCurrency(e.target.value as A2ACurrency)} className="px-3 py-2 rounded-xl bg-slate-900 border border-white/15 text-xs text-white"><option value="ILS">₪ ILS</option><option value="USD">$ USD</option><option value="EUR">€ EUR</option></select>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <input type="password" value={token} onChange={(e) => setToken(e.target.value)} placeholder={tr("טוקן Bearer (אופציונלי)", "Bearer token (optional)")} dir="ltr" className="flex-1 min-w-[180px] px-3 py-2 rounded-xl bg-white/5 border border-white/15 text-xs text-white font-mono focus:outline-none focus:border-indigo-400" />
        <button type="button" onClick={submitStreamTask} disabled={streaming} className="px-4 py-2 rounded-xl bg-indigo-500/30 hover:bg-indigo-500/45 border border-indigo-400/40 text-xs font-bold text-white flex items-center gap-1.5 transition">
          {streaming ? <Radio className="w-3.5 h-3.5 text-sky-300 animate-pulse" /> : <Send className="w-3.5 h-3.5" />}{streaming ? tr("מזרים שלבי ביצוע...", "Streaming stages...") : tr("שלח משימת A2A (SSE)", "Send A2A Task (SSE)")}
        </button>
      </div>
      {streamStage && <div dir="ltr" className="p-2.5 rounded-xl bg-sky-500/10 border border-sky-400/30 text-[11px] text-sky-200 font-mono flex items-center gap-2"><Activity className="w-3.5 h-3.5 shrink-0" /><span>{streamStage}</span></div>}
      {error && <div className="p-2.5 rounded-xl bg-rose-500/15 border border-rose-400/30 text-xs text-rose-200">{error}</div>}
      <div className="space-y-2.5">
        {tasks.map((t) => (
          <div key={t.id} className="p-3.5 rounded-2xl bg-white/5 border border-white/10 space-y-2 transition-all duration-300">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2"><span className={`px-2 py-0.5 rounded-full border text-[11px] font-bold ${BADGE[t.status.state]}`}>{isHe ? A2A_STATUS_LABELS[t.status.state].he : A2A_STATUS_LABELS[t.status.state].en}</span><code dir="ltr" className="text-[11px] font-mono text-indigo-200 bg-black/30 px-2 py-0.5 rounded-lg">{t.id}</code></div>
              <div className="flex items-center gap-2 text-[11px] text-slate-400"><span dir="ltr" className="font-mono">{t.displayTime}</span>{isActive(t.status.state) && <button type="button" onClick={() => cancelTask(t.id)} className="px-2 py-0.5 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 border border-rose-400/40 text-rose-200 flex items-center gap-1"><Ban className="w-3 h-3" />{tr("בטל", "Cancel")}</button>}{t.status.state === "completed" && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-300" />}</div>
            </div>
            {t.stageLog.length > 0 && <div dir="ltr" className="text-[10px] font-mono text-sky-200/90 space-y-0.5">{t.stageLog.map((l, i) => <div key={`${t.id}-l-${i}`}>› {l}</div>)}</div>}
            {t.artifacts.length > 0 && <pre dir="ltr" className="text-[10px] font-mono text-slate-200 bg-slate-950/70 border border-white/10 rounded-xl p-2.5 overflow-x-auto max-h-40">{JSON.stringify(t.artifacts, null, 2)}</pre>}
          </div>
        ))}
      </div>
    </section>
  );
};
