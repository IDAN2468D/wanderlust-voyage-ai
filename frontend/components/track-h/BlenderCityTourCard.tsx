"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, Download, Film, Loader2, Play, Sparkles, WifiOff, Zap } from "lucide-react";
import {
  formatBytesCompact, OFFLINE_CAPABILITIES, resolveProxyVideoUrl,
  TourVideoCapabilitiesSchema, TourVideoJobStatusSchema,
  type RenderProfile, type TourVideoCapabilities, type TourVideoJobStatus,
} from "@/lib/validators/tourVideoSchemas";

export interface BlenderCityTourCardProps { tripTitle: string; tripId?: string; destination?: string; stops: string[]; }
const PROFILE_META: Record<RenderProfile, { label: string; hint: string }> = {
  preview: { label: "Preview 720p", hint: "מהיר • ~15–25 שניות" },
  cinematic: { label: "Cinematic 1080p", hint: "איכות קולנועית • ~30–55 שניות" },
  ultra_cycles: { label: "Ultra Cycles", hint: "OptiX RTX • ~60–120 שניות" },
};

export const BlenderCityTourCard: React.FC<BlenderCityTourCardProps> = ({ tripTitle, tripId, destination, stops }) => {
  const [caps, setCaps] = useState<TourVideoCapabilities | null>(null);
  const [checking, setChecking] = useState(true);
  const [profile, setProfile] = useState<RenderProfile>("preview");
  const [job, setJob] = useState<TourVideoJobStatus | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = useCallback(() => {
    if (pollRef.current) { clearInterval(pollRef.current); pollRef.current = null; }
  }, []);

  useEffect(() => {
    let alive = true;
    fetch("/api/tour-videos/capabilities", { cache: "no-store" })
      .then((r) => r.json())
      .then((json) => {
        const parsed = TourVideoCapabilitiesSchema.safeParse(json);
        if (alive) setCaps(parsed.success ? parsed.data : OFFLINE_CAPABILITIES);
      })
      .catch(() => { if (alive) setCaps(OFFLINE_CAPABILITIES); })
      .finally(() => { if (alive) setChecking(false); });
    return () => { alive = false; stopPolling(); };
  }, [stopPolling]);

  const startPolling = useCallback((jobId: string) => {
    stopPolling();
    pollRef.current = setInterval(async () => {
      try {
        const res = await fetch(`/api/tour-videos/${encodeURIComponent(jobId)}`, { cache: "no-store" });
        const json = await res.json();
        if (!res.ok) throw new Error(json.detail || "שגיאה בקבלת סטטוס הרינדור");
        const parsed = TourVideoJobStatusSchema.safeParse(json);
        if (!parsed.success) return;
        setJob(parsed.data);
        if (parsed.data.status === "completed" || parsed.data.status === "failed") {
          stopPolling();
          if (parsed.data.status === "failed") setErrorMsg(parsed.data.error || "הפקת הסרטון נכשלה. נסו שוב.");
        }
      } catch (err) {
        stopPolling();
        setErrorMsg(err instanceof Error ? err.message : "שגיאה בתקשורת עם מנוע התלת-ממד");
      }
    }, 2000);
  }, [stopPolling]);

  const handleGenerate = async () => {
    if (!caps?.available || submitting) return;
    setSubmitting(true);
    setErrorMsg(null);
    stopPolling();
    try {
      const reqStops = (stops.length ? stops : destination ? [destination] : []).map((s) => s.trim().slice(0, 120)).filter(Boolean).slice(0, 8);
      if (!reqStops.length) throw new Error("לא נמצאו עצירות ליצירת סיור 3D.");
      const res = await fetch("/api/tour-videos/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ trip_id: tripId || undefined, title: tripTitle.slice(0, 120), profile, stops: reqStops }),
      });
      const json = await res.json();
      if (!res.ok) {
        if (res.status === 503) setCaps(OFFLINE_CAPABILITIES);
        throw new Error(res.status === 503 ? "מנוע Blender 3D אינו זמין כרגע (מצב אופליין)." : json.detail || "לא ניתן להתחיל רינדור כרגע");
      }
      const parsed = TourVideoJobStatusSchema.safeParse(json);
      if (!parsed.success) throw new Error("תגובת שרת לא תקינה");
      setJob(parsed.data);
      if (parsed.data.status === "queued" || parsed.data.status === "rendering") startPolling(parsed.data.job_id);
      else if (parsed.data.status === "failed") setErrorMsg(parsed.data.error || "הפקת הסרטון נכשלה");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "שגיאה ביצירת סרטון התלת-ממד");
    } finally {
      setSubmitting(false);
    }
  };

  const profiles: RenderProfile[] = caps?.profiles?.includes("ultra_cycles")
    ? ["preview", "cinematic", "ultra_cycles"]
    : ["preview", "cinematic"];
  const isActive = job?.status === "queued" || job?.status === "rendering";
  const isCompleted = job?.status === "completed";
  const pct = Math.round(Math.min(100, Math.max(0, job?.progress_pct ?? 0)));
  const videoSrc = isCompleted && job ? resolveProxyVideoUrl(job) : "";

  return (
    <section className="editorial-card rounded-3xl p-4 sm:p-6 space-y-4 border border-hairline" dir="rtl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 border border-indigo-500/25 shrink-0">
            <Film className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-ink text-sm sm:text-base flex flex-wrap items-center gap-2">
              <span>סיור 3D קולנועי ב-Blender</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-700 dark:text-indigo-300 border border-indigo-500/25 font-bold">Agent #40 • לפי דרישה</span>
            </h3>
            <p className="text-xs text-ink-muted truncate">{stops.length ? `מסלול: ${stops.slice(0, 4).join(" • ")}` : `יעד: ${tripTitle}`}</p>
          </div>
        </div>
        {job?.cached && isCompleted && (
          <span className="px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30 text-[11px] font-bold flex items-center gap-1">
            <Zap className="w-3 h-3" /> נשלף מהמטמון (0ms)
          </span>
        )}
      </div>

      {checking && (
        <div className="flex items-center gap-2 text-xs text-ink-muted p-3 rounded-2xl bg-elevated border border-hairline">
          <Loader2 className="w-4 h-4 animate-spin text-brand" /> בודק זמינות מנוע Blender 3D...
        </div>
      )}
      {!checking && caps && !caps.available && (
        <div className="p-3.5 rounded-2xl bg-elevated border border-hairline flex items-start gap-2.5 text-xs text-ink-muted">
          <WifiOff className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
          <div>
            <div className="font-bold text-ink">מנוע התלת-ממד לא מקוון כרגע</div>
            <div>להפקת סרטון סיור 3D, הפעילו את Blender Local Worker במחשב המקומי ורעננו את העמוד.</div>
          </div>
        </div>
      )}
      {!checking && caps?.available && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2.5">
            <div className="flex flex-wrap items-center gap-1.5 rounded-xl bg-elevated p-1 border border-hairline">
              {profiles.map((p) => (
                <button key={p} type="button" disabled={isActive || submitting} onClick={() => setProfile(p)} title={PROFILE_META[p].hint}
                  className={`min-h-[36px] px-3 py-1 rounded-lg text-xs font-bold transition ${profile === p ? "bg-brand text-white dark:text-slate-950" : "text-ink-muted hover:bg-surface"} disabled:opacity-60`}>
                  <span dir="ltr">{PROFILE_META[p].label}</span>
                </button>
              ))}
            </div>
            <button type="button" onClick={handleGenerate} disabled={isActive || submitting || (!stops.length && !destination)}
              className="min-h-[40px] px-4 py-2 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-extrabold flex items-center gap-1.5 transition disabled:opacity-60">
              {isActive || submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              <span>{isActive ? "מפיק סרטון..." : isCompleted ? "צור סרטון מחדש" : "הפק סיור 3D"}</span>
            </button>
          </div>
          <p className="text-[11px] text-ink-subtle flex items-center gap-1"><Sparkles className="w-3 h-3 shrink-0" /><span>{PROFILE_META[profile].hint} • לא מורץ אוטומטית בעריכת המסלול.</span></p>
        </div>
      )}
      {isActive && (
        <div className="p-3.5 rounded-2xl bg-elevated border border-hairline space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold text-ink">
            <span>{job?.status === "queued" ? "ממתין בתור הרינדור..." : "מרנדר סצנת תלת-ממד..."}</span>
            <span dir="ltr" className="tabular-nums text-brand font-bold">{pct}%</span>
          </div>
          <div className="h-2 rounded-full bg-surface overflow-hidden border border-hairline"><div className="h-full bg-gradient-to-l from-indigo-500 to-brand transition-all duration-500" style={{ width: `${Math.max(4, pct)}%` }} /></div>
        </div>
      )}
      {errorMsg && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-700 dark:text-rose-300 flex items-center gap-2"><AlertCircle className="w-4 h-4 shrink-0" /><span>{errorMsg}</span></div>
      )}
      {isCompleted && videoSrc && (
        <div className="space-y-2.5 pt-1">
          <div className="overflow-hidden rounded-2xl border border-hairline bg-black"><video src={videoSrc} controls playsInline preload="metadata" className="w-full max-h-[380px] block" /></div>
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="text-emerald-700 dark:text-emerald-300 font-semibold flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 shrink-0" />הסרטון מוכן {job?.file_size_bytes ? `(${formatBytesCompact(job.file_size_bytes)})` : ""}</span>
            <a href={videoSrc} download={`wanderlust-tour-${job?.job_id || "video"}.mp4`} className="px-3.5 py-2 rounded-xl bg-elevated hover:bg-surface border border-hairline-strong font-bold text-ink flex items-center gap-1.5 transition"><Download className="w-3.5 h-3.5" /> הורד MP4</a>
          </div>
        </div>
      )}
    </section>
  );
};
