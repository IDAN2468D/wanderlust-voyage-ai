"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  CheckCircle2, Download, Loader2, MapPin, Moon, Pause, Play, RefreshCw, Sparkles, Sun, Video,
} from "lucide-react";
import { createCityTourScene, type CityTourController, type TourMood } from "@/lib/three/cityTourScene";
import { recordCanvasClip } from "@/lib/three/cityTourHelpers";
import { resolveCityTheme } from "@/lib/three/cityThemes";

export interface Browser3DCityTourProps {
  tripTitle: string;
  destination?: string;
  stops: string[];
  onRetryBlender?: () => void;
}

const RECORD_DURATION_MS = 15000;

export const Browser3DCityTour: React.FC<Browser3DCityTourProps> = ({
  tripTitle,
  destination,
  stops,
  onRetryBlender,
}) => {
  const cleanStops = useMemo(() => {
    const raw = stops.length ? stops : destination ? [destination] : [tripTitle || "יעד הנסיעה"];
    return raw.map((s) => s.trim()).filter(Boolean).slice(0, 8);
  }, [stops, destination, tripTitle]);

  const theme = useMemo(
    () => resolveCityTheme(tripTitle, destination, cleanStops),
    [tripTitle, destination, cleanStops]
  );

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const ctrlRef = useRef<CityTourController | null>(null);
  const stopRecRef = useRef<(() => void) | null>(null);

  const [playing, setPlaying] = useState(true);
  const [mood, setMood] = useState<TourMood>("sunset");
  const [progressPct, setProgressPct] = useState(0);
  const [activeStopIdx, setActiveStopIdx] = useState(0);
  const [recording, setRecording] = useState(false);
  const [recordPct, setRecordPct] = useState(0);
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
  const [downloadExt, setDownloadExt] = useState("webm");
  const [webglError, setWebglError] = useState<string | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    try {
      const ctrl = createCityTourScene(canvas, {
        theme,
        stops: cleanStops,
        mood: "sunset",
        onProgress: (pct, idx) => { setProgressPct(pct); setActiveStopIdx(idx); },
      });
      ctrlRef.current = ctrl;
      const ro = new ResizeObserver(() => {
        if (canvasRef.current) ctrl.resize(canvasRef.current.clientWidth, canvasRef.current.clientHeight);
      });
      ro.observe(canvas);
      return () => {
        stopRecRef.current?.();
        ro.disconnect();
        ctrl.dispose();
        ctrlRef.current = null;
      };
    } catch {
      setWebglError("הדפדפן אינו תומך בהאצת WebGL כרגע.");
    }
  }, [cleanStops, theme]);

  useEffect(() => () => { if (downloadUrl) URL.revokeObjectURL(downloadUrl); }, [downloadUrl]);

  const togglePlay = () => {
    const next = !playing;
    setPlaying(next);
    ctrlRef.current?.setPlaying(next);
  };

  const toggleMood = () => {
    const next: TourMood = mood === "sunset" ? "night" : "sunset";
    setMood(next);
    ctrlRef.current?.setMood(next);
  };

  const handleRecordVideo = () => {
    const canvas = canvasRef.current;
    if (!canvas || recording || typeof canvas.captureStream !== "function" || typeof MediaRecorder === "undefined") return;
    if (downloadUrl) { URL.revokeObjectURL(downloadUrl); setDownloadUrl(null); }
    ctrlRef.current?.resetTour();
    ctrlRef.current?.setPlaying(true);
    setPlaying(true);
    setRecording(true);
    setRecordPct(0);
    stopRecRef.current = recordCanvasClip(canvas, RECORD_DURATION_MS, setRecordPct, (url, ext) => {
      setDownloadUrl(url);
      setDownloadExt(ext);
      setRecording(false);
    });
  };

  if (webglError) {
    return <div className="p-4 rounded-2xl bg-elevated border border-hairline text-xs text-ink-muted">{webglError}</div>;
  }

  return (
    <div className="space-y-3" dir="rtl">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30 font-bold">
            <Sparkles className="w-3 h-3" /> סיור 3D חי • {theme.labelHe}
          </span>
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-indigo-500/10 text-indigo-700 dark:text-indigo-300 border border-indigo-500/25 font-semibold">
            <MapPin className="w-3 h-3" /> {theme.landmarkHe}
          </span>
        </div>
        {onRetryBlender && (
          <button type="button" onClick={onRetryBlender} className="inline-flex items-center gap-1 text-ink-muted hover:text-ink transition cursor-pointer">
            <RefreshCw className="w-3 h-3" /> בדוק חיבור ל-Blender GPU
          </button>
        )}
      </div>

      <div className="relative overflow-hidden rounded-2xl border border-hairline bg-slate-950 aspect-video w-full cursor-grab active:cursor-grabbing">
        <canvas ref={canvasRef} className="w-full h-full block" />
        <div className="pointer-events-none absolute top-3 right-3 left-3 flex items-center justify-between gap-2">
          <span className="px-2.5 py-1 rounded-full bg-black/65 backdrop-blur-md text-white text-[11px] font-bold border border-white/15 truncate">
            {theme.labelHe} · {cleanStops[activeStopIdx] || tripTitle}
          </span>
          <span dir="ltr" className="px-2 py-0.5 rounded-full bg-black/65 backdrop-blur-md text-amber-300 text-[10px] font-mono border border-white/15">
            DRAG TO ORBIT • {progressPct}%
          </span>
        </div>
        <div className="pointer-events-none absolute bottom-0 inset-x-0 h-1 bg-white/10">
          <div className="h-full bg-gradient-to-l from-amber-400 to-indigo-400 transition-all duration-150" style={{ width: `${progressPct}%` }} />
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <button type="button" onClick={togglePlay} className="min-h-[36px] px-3 py-1.5 rounded-xl bg-elevated hover:bg-surface border border-hairline text-xs font-bold text-ink inline-flex items-center gap-1.5 transition">
            {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            <span>{playing ? "השהה" : "נגן"}</span>
          </button>
          <button type="button" onClick={toggleMood} className="min-h-[36px] px-3 py-1.5 rounded-xl bg-elevated hover:bg-surface border border-hairline text-xs font-bold text-ink inline-flex items-center gap-1.5 transition">
            {mood === "sunset" ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
            <span>{mood === "sunset" ? "מצב לילה" : "שקיעה זהובה"}</span>
          </button>
        </div>
        <button type="button" onClick={handleRecordVideo} disabled={recording} className="min-h-[38px] px-3.5 py-1.5 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-extrabold inline-flex items-center gap-1.5 transition disabled:opacity-60">
          {recording ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Video className="w-3.5 h-3.5" />}
          <span>{recording ? `מקליט סיור (${recordPct}%)...` : "הקלט והורד וידאו (15 שנ')"}</span>
        </button>
      </div>

      {cleanStops.length > 1 && (
        <div className="flex flex-wrap gap-1.5">
          {cleanStops.map((stop, idx) => (
            <button key={`${stop}-${idx}`} type="button" onClick={() => { setActiveStopIdx(idx); ctrlRef.current?.jumpToStop(idx); }}
              className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition ${idx === activeStopIdx ? "bg-brand/15 text-brand border-brand/40" : "bg-elevated text-ink-muted border-hairline hover:text-ink"}`}>
              {idx + 1}. {stop}
            </button>
          ))}
        </div>
      )}

      {downloadUrl && (
        <div className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-2xl bg-emerald-500/10 border border-emerald-500/25 text-xs">
          <span className="text-emerald-700 dark:text-emerald-300 font-semibold inline-flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4 shrink-0" /> סרטון הסיור ב-{theme.labelHe} הוקלט ומוכן להורדה
          </span>
          <a href={downloadUrl} download={`wanderlust-${theme.id}-3d-tour.${downloadExt}`} className="px-3.5 py-1.5 rounded-xl bg-elevated hover:bg-surface border border-hairline-strong font-bold text-ink inline-flex items-center gap-1.5 transition">
            <Download className="w-3.5 h-3.5" /> הורד {downloadExt.toUpperCase()}
          </a>
        </div>
      )}
    </div>
  );
};
