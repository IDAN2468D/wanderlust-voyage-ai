"use client";

import React, { useEffect, useState } from "react";
import { CarFront, Moon, Sun, X } from "lucide-react";
import type { TaxiCard } from "@/lib/validators/offlineVaultSchemas";

interface TaxiCardModalProps {
  cards: TaxiCard[];
  initialIndex?: number;
  isHe: boolean;
  onClose: () => void;
}

export const TaxiCardModal: React.FC<TaxiCardModalProps> = ({
  cards,
  initialIndex = 0,
  isHe,
  onClose,
}) => {
  const [activeIdx, setActiveIdx] = useState(
    Math.min(Math.max(initialIndex, 0), Math.max(cards.length - 1, 0))
  );
  const [highContrastNight, setHighContrastNight] = useState(false);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const card = cards[activeIdx];
  if (!card) return null;

  const surfaceClass = highContrastNight
    ? "bg-[#0B0F17] text-[#FAF8F5]"
    : "bg-white text-slate-950";
  const mutedClass = highContrastNight ? "text-slate-300" : "text-slate-600";
  const chipBg = highContrastNight
    ? "bg-white/10 border-white/20 text-[#FAF8F5]"
    : "bg-slate-100 border-slate-300 text-slate-800";

  return (
    <div
      className={`fixed inset-0 z-[120] flex flex-col justify-between p-5 sm:p-10 transition-colors ${surfaceClass}`}
      role="dialog"
      aria-modal="true"
      aria-label={isHe ? card.title_he : card.title_en}
    >
      {/* Header controls */}
      <div className="flex items-center justify-between gap-3" dir={isHe ? "rtl" : "ltr"}>
        <div className="flex items-center gap-2 text-sm font-bold">
          <CarFront className="w-5 h-5" />
          <span>{isHe ? card.title_he : card.title_en}</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setHighContrastNight((v) => !v)}
            className={`min-h-[40px] px-3 rounded-xl border text-xs font-semibold flex items-center gap-1.5 ${chipBg}`}
          >
            {highContrastNight ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            <span>{highContrastNight ? (isHe ? "יום" : "Day") : (isHe ? "לילה" : "Night")}</span>
          </button>
          <button
            type="button"
            onClick={onClose}
            aria-label={isHe ? "סגור כרטיס מונית" : "Close taxi card"}
            className={`min-h-[40px] min-w-[40px] rounded-xl border flex items-center justify-center ${chipBg}`}
          >
            <X className="w-5 h-5" />
          </button>
        </div>
      </div>

      {/* Giant driver-facing local-script instruction */}
      <main className="my-auto py-8 text-center space-y-6 max-w-3xl mx-auto w-full">
        <p
          dir={card.language_code === "ar" ? "rtl" : "ltr"}
          lang={card.language_code}
          className="text-3xl sm:text-5xl font-black leading-tight tracking-tight break-words"
        >
          {card.local_instruction}
        </p>
        <div
          dir={card.language_code === "ar" ? "rtl" : "ltr"}
          lang={card.language_code}
          className={`p-5 sm:p-7 rounded-3xl border-2 space-y-2 ${
            highContrastNight ? "border-amber-400/60 bg-white/5" : "border-slate-900 bg-amber-50"
          }`}
        >
          <div className="text-2xl sm:text-4xl font-extrabold break-words">
            {card.local_destination_name}
          </div>
          <div className="text-lg sm:text-2xl font-medium break-words">
            {card.local_address}
          </div>
        </div>
        {card.phonetic_guide && (
          <p dir="ltr" className={`text-xs sm:text-sm font-mono ${mutedClass}`}>
            {card.phonetic_guide}
          </p>
        )}
        <div className={`space-y-1 text-sm ${mutedClass}`} dir={isHe ? "rtl" : "ltr"}>
          <p className="font-semibold">{isHe ? card.hebrew_translation : card.english_translation}</p>
          {card.estimated_fare_note && <p className="text-xs">{card.estimated_fare_note}</p>}
        </div>
      </main>

      {/* Card switcher */}
      <div className="flex flex-wrap items-center justify-center gap-2" dir={isHe ? "rtl" : "ltr"}>
        {cards.map((item, idx) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setActiveIdx(idx)}
            className={`min-h-[40px] px-4 py-2 rounded-xl border text-xs font-bold transition ${
              idx === activeIdx
                ? highContrastNight
                  ? "bg-amber-400 text-slate-950 border-amber-400"
                  : "bg-slate-950 text-white border-slate-950"
                : chipBg
            }`}
          >
            {isHe ? item.title_he : item.title_en}
          </button>
        ))}
      </div>
    </div>
  );
};
