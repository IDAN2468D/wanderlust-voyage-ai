"use client";

import React, { useState, useRef } from "react";
import { X, Play, Pause, Volume2, VolumeX, Sparkles, CheckCircle2, Bot, ArrowLeft, ArrowRight } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";

interface VideoModalProps {
  isOpen: boolean;
  onClose: () => void;
  onStartPlanning: () => void;
}

export const VideoModal: React.FC<VideoModalProps> = ({ isOpen, onClose, onStartPlanning }) => {
  const [isPlaying, setIsPlaying] = useState<boolean>(true);
  const [isMuted, setIsMuted] = useState<boolean>(true);
  const videoRef = useRef<HTMLVideoElement>(null);
  const { locale, dir, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;

  if (!isOpen) return null;

  const togglePlay = () => {
    if (!videoRef.current) return;
    if (videoRef.current.paused) {
      videoRef.current.play();
      setIsPlaying(true);
    } else {
      videoRef.current.pause();
      setIsPlaying(false);
    }
  };

  const toggleMute = () => {
    if (!videoRef.current) return;
    videoRef.current.muted = !videoRef.current.muted;
    setIsMuted(videoRef.current.muted);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-center sm:p-4 bg-black/55 dark:bg-black/80 backdrop-blur-md animate-fade-in"
      dir={dir}
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-4xl bg-surface text-ink rounded-t-3xl sm:rounded-3xl p-4 sm:p-8 pb-safe border border-hairline-strong shadow-2xl relative text-start max-h-[88dvh] sm:max-h-[90vh] overflow-y-auto">
        <div className="w-10 h-1 rounded-full bg-hairline-strong mx-auto mb-3 sm:hidden" />

        {/* Header Row with accessible >= 44px Close Button */}
        <div className="flex items-start justify-between gap-3 mb-2">
          <div className="space-y-1.5 min-w-0">
            <div className="flex items-center gap-2 text-brand text-[11px] sm:text-xs font-bold uppercase tracking-wider">
              <Sparkles className="w-4 h-4 shrink-0" />
              <span>{t("סיור מוצר קצר • תכנון חופשה מקצה לקצה", "Quick Product Tour • End-to-End Trip Planning")}</span>
            </div>
            <h3 className="text-xl sm:text-3xl font-serif font-bold text-ink leading-tight">
              {t("איך מתכננים חופשה עם Wanderlust?", "How do you plan a trip with Wanderlust?")}
            </h3>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="min-w-[44px] min-h-[44px] flex items-center justify-center rounded-full bg-elevated hover:bg-brand-soft text-ink-muted hover:text-brand border border-hairline transition shrink-0"
            aria-label={t("סגור חלון", "Close modal")}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <p className="text-xs sm:text-sm text-ink-muted mb-4 sm:mb-5 max-w-xl leading-relaxed">
          {t(
            "צפה בהדגמה ויזואלית חיה: תיאום טיסות, מלונות בוטיק ומסלול אינטראקטיבי באלפים השוויצריים בזמן אמת.",
            "Watch a live visual demo: coordinating flights, boutique hotels, and an interactive Swiss Alps itinerary in real time."
          )}
        </p>

        {/* Interactive Video Player (dark scrim container so white overlay controls stay crisp in both themes) */}
        <div className="relative aspect-video rounded-2xl overflow-hidden bg-slate-950 border border-hairline-strong shadow-xl group">
          <video
            ref={videoRef}
            src="/videos/demo.mp4"
            autoPlay
            loop
            muted={isMuted}
            playsInline
            onPlay={() => setIsPlaying(true)}
            onPause={() => setIsPlaying(false)}
            className="w-full h-full object-cover cursor-pointer"
            onClick={togglePlay}
          />

          {/* Top Badge Overlay on Video Scrim */}
          <div className="absolute top-2.5 start-2.5 sm:top-3 sm:start-3 z-10 flex items-center gap-1.5 sm:gap-2 bg-black/65 backdrop-blur-md px-2.5 sm:px-3 py-1 sm:py-1.5 rounded-full border border-white/15 text-[10px] sm:text-[11px] text-emerald-200 font-medium">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>{t("הצצה לתכנון חופשה חכם", "Smart trip planning preview")}</span>
          </div>

          {/* Center Play/Pause Overlay Button when paused */}
          {!isPlaying && (
            <div
              onClick={togglePlay}
              className="absolute inset-0 flex items-center justify-center bg-black/40 backdrop-blur-sm cursor-pointer transition-all"
            >
              <div className="w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-brand text-white dark:text-slate-950 flex items-center justify-center shadow-2xl hover:scale-105 transition-transform">
                <Play className="w-6 h-6 sm:w-7 sm:h-7 fill-current ms-0.5" />
              </div>
            </div>
          )}

          {/* Bottom Video Controls Bar on Dark Gradient Scrim */}
          <div className="absolute bottom-0 inset-x-0 bg-gradient-to-t from-black/85 via-black/45 to-transparent p-2.5 sm:p-4 flex items-center justify-between gap-2 opacity-95 group-hover:opacity-100 transition-opacity">
            <div className="flex items-center gap-2 sm:gap-3 min-w-0">
              <button
                type="button"
                onClick={togglePlay}
                className="min-w-[44px] min-h-[44px] flex items-center justify-center rounded-full bg-white/15 hover:bg-white/25 text-white transition shrink-0"
                aria-label={isPlaying ? t("השהה", "Pause") : t("נגן", "Play")}
              >
                {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 fill-current" />}
              </button>

              <button
                type="button"
                onClick={toggleMute}
                className="min-w-[44px] min-h-[44px] flex items-center justify-center rounded-full bg-white/15 hover:bg-white/25 text-white transition shrink-0"
                aria-label={isMuted ? t("הפעל שמע", "Unmute") : t("השתק", "Mute")}
              >
                {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
              </button>

              <span className="hidden sm:inline text-[11px] text-white/90 font-medium bg-black/45 px-2.5 py-1 rounded-md truncate">
                {t("סימולציה: 7 ימים באלפים השוויצריים", "Simulation: 7 Days in the Swiss Alps")}
              </span>
            </div>

            <div className="flex items-center gap-2 text-[10px] sm:text-[11px] text-white/90 shrink-0 tabular-nums">
              <span dir="ltr" className="bg-emerald-500/25 text-emerald-200 border border-emerald-400/35 px-2 py-0.5 rounded text-[10px] font-bold">
                HD 720p
              </span>
              <span>{t("8 שניות", "8 sec")}</span>
            </div>
          </div>
        </div>

        {/* Feature Badges below video */}
        <div className="flex flex-wrap items-center justify-center gap-2 sm:gap-4 mt-4 py-2 text-[11px] text-ink-muted">
          <span className="flex items-center gap-1.5 bg-elevated px-3 py-1.5 rounded-full border border-hairline">
            <CheckCircle2 className="w-3.5 h-3.5 text-brand shrink-0" /> {t("סריקת טיסות ישירות", "Direct flight scanning")}
          </span>
          <span className="flex items-center gap-1.5 bg-elevated px-3 py-1.5 rounded-full border border-hairline">
            <CheckCircle2 className="w-3.5 h-3.5 text-brand shrink-0" /> {t("סינון מלונות בוטיק", "Boutique hotel curation")}
          </span>
          <span className="flex items-center gap-1.5 bg-elevated px-3 py-1.5 rounded-full border border-hairline">
            <CheckCircle2 className="w-3.5 h-3.5 text-brand shrink-0" /> {t("ביקורת תקציב פיננסית", "Budget & savings audit")}
          </span>
        </div>

        {/* Modal Footer CTA */}
        <div className="mt-4 pt-3 border-t border-hairline flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
          <div className="flex items-center justify-center sm:justify-start gap-2 text-xs text-ink-muted">
            <Bot className="w-4 h-4 text-brand shrink-0" />
            <span>{t("36+ מומחי חופשות מסונכרנים בטיסה, לינה ותקציב", "36+ travel specialists synced on flights, stays & budget")}</span>
          </div>

          <button
            type="button"
            onClick={() => {
              onClose();
              onStartPlanning();
            }}
            className="w-full sm:w-auto min-h-[44px] px-5 py-2.5 rounded-full bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center justify-center gap-2 shadow-sm transition"
          >
            <span>{t("נסה עכשיו בעצמך", "Try it yourself")}</span>
            <DirArrow className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
};
