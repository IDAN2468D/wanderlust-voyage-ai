"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { Footprints, Loader2, MapPin, Sun, Volume2, VolumeX } from "lucide-react";
import {
  HotelTwinAnalysisSchema,
  normalizeCheckInDate,
  type HotelTwinAnalysis,
} from "@/lib/schemas/hotelTwinSchemas";

const HotelTwinWebGLCanvas = dynamic(() => import("./HotelTwinWebGLCanvas"), {
  ssr: false,
  loading: () => (
    <div className="h-[240px] rounded-2xl bg-[#0B0F17] flex items-center justify-center text-[#FAF8F5]/70 text-xs">
      טוען תצוגת 3D אינטראקטיבית...
    </div>
  ),
});

export interface HotelTwinCardProps {
  hotelName: string;
  city: string;
  checkInDate?: string;
  lat?: number;
  lon?: number;
  dir?: "rtl" | "ltr";
}

const RISK_STYLE: Record<string, { labelHe: string; labelEn: string; cls: string }> = {
  QUIET: { labelHe: "שקט מאוד", labelEn: "Very Quiet", cls: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30" },
  MODERATE: { labelHe: "רעש בינוני", labelEn: "Moderate", cls: "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30" },
  HIGH_NIGHTLIFE: { labelHe: "חיי לילה רועשים", labelEn: "High Nightlife", cls: "bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/30" },
};

export const HotelTwinCard: React.FC<HotelTwinCardProps> = ({
  hotelName, city, checkInDate, lat, lon, dir = "rtl",
}) => {
  const safeDate = normalizeCheckInDate(checkInDate);
  const [analysis, setAnalysis] = useState<HotelTwinAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState<number | null>(null);

  useEffect(() => {
    const jobId = analysis?.job_id;
    if (!jobId || (analysis.render_status !== "rendering" && analysis.render_status !== "queued")) return;
    let cancelled = false;
    let attempts = 0;
    const timer = setInterval(async () => {
      attempts += 1;
      if (attempts > 40) { clearInterval(timer); return; }
      try {
        const res = await fetch(`/api/hotels/3d-twin?job_id=${encodeURIComponent(jobId)}`, { cache: "no-store" });
        const job = await res.json().catch(() => null);
        if (cancelled || !job) return;
        if (typeof job.progress_pct === "number") setProgress(job.progress_pct);
        if (job.render_status === "completed" || job.render_status === "webgl_fallback") {
          clearInterval(timer);
          setAnalysis((prev) => prev ? { ...prev, render_status: job.render_status, video_url: job.video_url ?? prev.video_url, render_engine: job.render_engine ?? prev.render_engine, fallback_used: job.fallback_used ?? prev.fallback_used } : prev);
        }
      } catch { /* keep polling */ }
    }, 3000);
    return () => { cancelled = true; clearInterval(timer); };
  }, [analysis?.job_id, analysis?.render_status]);
  const isRtl = dir === "rtl";

  const handleAnalyze = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/hotels/3d-twin", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ hotel_name: hotelName, city, lat, lon, check_in_date: safeDate, render_mode: "auto_gpu" }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json?.detail || "שגיאה בניתוח סביבת המלון");
      const parsed = HotelTwinAnalysisSchema.safeParse(json);
      if (!parsed.success) throw new Error("תגובת שרת לא תקינה");
      setAnalysis(parsed.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "שגיאה בלתי צפויה");
    } finally {
      setLoading(false);
    }
  };

  const risk = analysis ? RISK_STYLE[analysis.noise_risk_level] ?? RISK_STYLE.QUIET : null;

  return (
    <section
      dir={dir}
      className="rounded-3xl p-4 sm:p-6 space-y-4 border border-[#0B0F17]/12 dark:border-[#FAF8F5]/12 bg-[#FAF8F5] dark:bg-[#0B0F17] text-[#0B0F17] dark:text-[#FAF8F5] shadow-sm"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <h3 className="font-serif font-bold text-sm sm:text-base flex flex-wrap items-center gap-2">
            <span>{isRtl ? "תאום 3D למלון — שמש, רעש ונגישות" : "Hotel 3D Sun, Noise & Walkability Twin"}</span>
            <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-800 dark:text-amber-300 border border-amber-500/30 font-bold">
              Agent #48 • Blender 5.3
            </span>
          </h3>
          <p className="text-xs opacity-70 truncate tabular-nums">
            {hotelName} • {city} • {safeDate}
          </p>
        </div>
        <button
          type="button"
          onClick={handleAnalyze}
          disabled={loading}
          className="px-3.5 py-2 rounded-xl bg-[#0B0F17] text-[#FAF8F5] dark:bg-[#FAF8F5] dark:text-[#0B0F17] text-xs font-bold flex items-center gap-1.5 transition hover:opacity-90 disabled:opacity-50"
        >
          {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sun className="w-3.5 h-3.5" />}
          <span>{isRtl ? (analysis ? "רענן ניתוח 3D" : "נתח סביבת מלון") : analysis ? "Refresh 3D" : "Analyze Twin"}</span>
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/25 text-xs text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}

      {analysis && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="p-3.5 rounded-2xl border border-[#0B0F17]/10 dark:border-[#FAF8F5]/10 bg-white/60 dark:bg-white/5 space-y-1">
              <div className="flex items-center justify-between text-xs opacity-75">
                <span className="flex items-center gap-1">
                  {analysis.noise_risk_level === "QUIET" ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />}
                  {isRtl ? "ציון שקט אקוסטי" : "Quietness"}
                </span>
                {risk && (
                  <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold ${risk.cls}`}>
                    {isRtl ? risk.labelHe : risk.labelEn}
                  </span>
                )}
              </div>
              <div className="text-2xl font-black tabular-nums">{analysis.quietness_score}/100</div>
            </div>
            <div className="p-3.5 rounded-2xl border border-[#0B0F17]/10 dark:border-[#FAF8F5]/10 bg-white/60 dark:bg-white/5 space-y-1">
              <div className="flex items-center gap-1 text-xs opacity-75">
                <Footprints className="w-3.5 h-3.5" />
                {isRtl ? "נגישות רגלית ושיפוע" : "Walkability & Slope"}
              </div>
              <div className="text-2xl font-black tabular-nums">
                {analysis.walkability_score}/100
                <span className="text-xs font-semibold opacity-70 ms-2">{analysis.max_slope_percent}%</span>
              </div>
            </div>
            <div className="p-3.5 rounded-2xl border border-[#0B0F17]/10 dark:border-[#FAF8F5]/10 bg-white/60 dark:bg-white/5 space-y-1">
              <div className="flex items-center gap-1 text-xs opacity-75">
                <Sun className="w-3.5 h-3.5 text-amber-500" />
                {isRtl ? "שעות שמש ישירה" : "Direct Sun Hours"}
              </div>
              <div className="text-2xl font-black tabular-nums">{analysis.estimated_direct_sun_hours}h</div>
            </div>
          </div>

          {(analysis.render_status === "rendering" || analysis.render_status === "queued") && (
            <div className="flex items-center gap-2 text-xs opacity-80">
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>{isRtl ? "מרנדר סרטון 3D בענן…" : "Rendering 3D video…"} {progress !== null ? `${progress}%` : ""}</span>
            </div>
          )}
          {analysis.render_status === "completed" && analysis.video_url ? (
            <video controls playsInline src={analysis.video_url} className="w-full rounded-2xl border border-[#0B0F17]/15 dark:border-[#FAF8F5]/15 bg-[#0B0F17]" />
          ) : (
            <HotelTwinWebGLCanvas
              hotelName={analysis.hotel_name}
              solarKeyframes={analysis.solar_keyframes}
              acousticRings={analysis.acoustic_rings}
              anchors={analysis.anchors}
            />
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {analysis.anchors.map((a, idx) => (
              <div key={`${a.category}-${idx}`} className="flex items-center justify-between gap-2 px-3 py-2 rounded-xl border border-[#0B0F17]/10 dark:border-[#FAF8F5]/10 text-xs">
                <span className="flex items-center gap-1.5 font-medium truncate">
                  <MapPin className="w-3.5 h-3.5 opacity-60 shrink-0" />
                  {a.name}
                </span>
                <span className="tabular-nums opacity-75 shrink-0">{a.distance_m}m • {a.walk_minutes}m • +{a.elevation_gain_m}m</span>
              </div>
            ))}
          </div>
          <p className="text-xs opacity-75">{analysis.summary_he}</p>
        </div>
      )}
    </section>
  );
};
