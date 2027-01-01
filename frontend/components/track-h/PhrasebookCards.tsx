"use client";

import React, { useMemo, useState } from "react";
import { Maximize2, Volume2, X } from "lucide-react";
import { CATEGORY_LABELS, type PhraseCard, type PhraseCategory } from "@/lib/validators/voiceSchemas";

export interface PhrasebookCardsProps {
  cards: PhraseCard[];
  destination: string;
  language?: "he" | "en";
  generatedAt?: string;
  fallbackUsed?: boolean;
  onSpeak?: (text: string, locale: string) => void;
}

const FILTER_ORDER: PhraseCategory[] = ["taxi", "hotel", "allergy_kosher", "emergency", "shopping"];

export const PhrasebookCards: React.FC<PhrasebookCardsProps> = ({
  cards,
  destination,
  language = "he",
  generatedAt,
  fallbackUsed = false,
  onSpeak,
}) => {
  const [selectedCat, setSelectedCat] = useState<PhraseCategory | "all">("all");
  const [expandedCard, setExpandedCard] = useState<PhraseCard | null>(null);
  const isHe = language === "he";

  const visibleCards = useMemo(
    () => (selectedCat === "all" ? cards : cards.filter((c) => c.category === selectedCat)),
    [cards, selectedCat]
  );

  const speakCard = (card: PhraseCard) => {
    if (onSpeak) { onSpeak(card.local_text, card.tts_locale); return; }
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      const utt = new SpeechSynthesisUtterance(card.local_text);
      utt.lang = card.tts_locale;
      utt.rate = 0.92;
      window.speechSynthesis.speak(utt);
    } catch { /* Safe no-op */ }
  };

  return (
    <div className="space-y-3" dir={isHe ? "rtl" : "ltr"}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setSelectedCat("all")}
            className={`px-2.5 py-1 rounded-full text-[11px] font-bold border transition ${
              selectedCat === "all" ? "bg-brand text-white dark:text-slate-950 border-brand" : "bg-elevated text-ink-muted border-hairline hover:text-ink"
            }`}
          >
            {isHe ? "הכל" : "All"} ({cards.length})
          </button>
          {FILTER_ORDER.filter((cat) => cards.some((c) => c.category === cat)).map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setSelectedCat(cat)}
              className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition ${
                selectedCat === cat ? "bg-brand text-white dark:text-slate-950 border-brand" : "bg-elevated text-ink-muted border-hairline hover:text-ink"
              }`}
            >
              {isHe ? CATEGORY_LABELS[cat].he : CATEGORY_LABELS[cat].en}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 text-[10px] text-ink-subtle tabular-nums">
          {generatedAt && <span>{generatedAt}</span>}
          {fallbackUsed && (
            <span className="px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/25 font-semibold">
              {isHe ? "מוכן אופליין" : "Offline ready"}
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
        {visibleCards.map((card) => (
          <article key={card.id} className="rounded-2xl p-3.5 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline space-y-2 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-brand-soft text-brand border border-brand/20 font-bold">
                {isHe ? CATEGORY_LABELS[card.category].he : CATEGORY_LABELS[card.category].en}
              </span>
              <span dir="ltr" className="text-[10px] font-mono text-ink-subtle tabular-nums">{card.tts_locale}</span>
            </div>
            <p className="text-xs font-semibold text-ink">{isHe ? card.meaning_he : card.meaning_en}</p>
            <div dir={card.rtl_local ? "rtl" : "ltr"} className="p-2.5 rounded-xl bg-elevated border border-hairline text-base font-bold text-ink leading-snug">
              {card.local_text}
            </div>
            <div className="text-[11px] text-ink-muted italic" dir="rtl">🔊 {card.hebrew_phonetic}</div>
            <div className="flex items-center gap-2 pt-1">
              <button
                type="button"
                onClick={() => speakCard(card)}
                className="flex-1 min-h-[34px] px-3 py-1.5 rounded-xl bg-brand/15 hover:bg-brand/25 text-brand border border-brand/30 text-[11px] font-bold flex items-center justify-center gap-1.5 transition"
              >
                <Volume2 className="w-3.5 h-3.5" /><span>{isHe ? "השמע" : "Listen"}</span>
              </button>
              <button
                type="button"
                onClick={() => setExpandedCard(card)}
                className="min-h-[34px] px-3 py-1.5 rounded-xl bg-elevated hover:bg-surface text-ink border border-hairline text-[11px] font-semibold flex items-center gap-1 transition"
                title={card.show_to_local_hint}
              >
                <Maximize2 className="w-3.5 h-3.5" /><span>{isHe ? "הצג למקומי" : "Show"}</span>
              </button>
            </div>
          </article>
        ))}
      </div>

      {expandedCard && (
        <div className="fixed inset-0 z-50 bg-[#0B0F17]/90 backdrop-blur-md flex items-center justify-center p-4" role="dialog" aria-modal="true" onClick={() => setExpandedCard(null)}>
          <div className="w-full max-w-xl rounded-3xl p-6 sm:p-8 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline-strong shadow-2xl space-y-5 text-center" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between text-xs text-ink-subtle">
              <span>{destination} • {expandedCard.tts_locale}</span>
              <button type="button" onClick={() => setExpandedCard(null)} className="p-2 rounded-full bg-elevated border border-hairline hover:bg-surface text-ink" aria-label={isHe ? "סגור" : "Close"}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <p dir={expandedCard.rtl_local ? "rtl" : "ltr"} className="text-3xl sm:text-4xl font-black text-ink leading-tight py-4">{expandedCard.local_text}</p>
            <p className="text-sm text-ink-muted" dir="rtl">{expandedCard.hebrew_phonetic}</p>
            <p className="text-xs text-ink-subtle">{isHe ? expandedCard.meaning_he : expandedCard.meaning_en}</p>
            <button type="button" onClick={() => speakCard(expandedCard)} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-2xl bg-brand text-white dark:text-slate-950 font-bold text-xs shadow-lg">
              <Volume2 className="w-4 h-4" /><span>{isHe ? "השמע בקול רם" : "Speak Aloud"}</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
