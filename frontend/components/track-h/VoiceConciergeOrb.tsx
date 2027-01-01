"use client";

import React, { useState } from "react";
import { BookOpen, Globe2, Mic, MicOff, Send, Volume2, VolumeX } from "lucide-react";
import { useVoiceConcierge } from "@/hooks/useVoiceConcierge";
import { PhrasebookCards } from "@/components/track-h/PhrasebookCards";

export interface VoiceConciergeOrbProps {
  destination: string;
  currency?: "ILS" | "USD" | "EUR";
  sessionId?: string;
}

export const VoiceConciergeOrb: React.FC<VoiceConciergeOrbProps> = ({
  destination,
  currency = "ILS",
  sessionId,
}) => {
  const [lang, setLang] = useState<"he" | "en">("he");
  const [showPhrasebook, setShowPhrasebook] = useState(false);
  const isHe = lang === "he";
  const vc = useVoiceConcierge({ destination, currency, lang, sessionId });

  const handleTogglePhrasebook = () => {
    if (showPhrasebook) { setShowPhrasebook(false); return; }
    setShowPhrasebook(true);
    void vc.loadPhrasebook();
  };

  return (
    <section
      className="rounded-3xl p-4 sm:p-5 bg-[#FAF8F5] dark:bg-[#0B0F17] border border-hairline shadow-sm space-y-4"
      dir={isHe ? "rtl" : "ltr"}
    >
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={vc.toggleListening}
            disabled={!vc.speechSupported || vc.streaming}
            className={`w-11 h-11 rounded-2xl flex items-center justify-center transform-gpu transition-transform duration-300 border ${
              vc.listening
                ? "bg-rose-500 text-white border-rose-400 scale-105 opacity-100"
                : "bg-brand text-white dark:text-slate-950 border-brand/50 hover:scale-105 disabled:opacity-60"
            }`}
            aria-label={isHe ? "דבר עם הקונסיירז' הקולי" : "Speak to Voice Concierge"}
          >
            {vc.listening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
          </button>
          <div>
            <h3 className="text-sm sm:text-base font-bold text-ink flex items-center gap-2">
              <span>{isHe ? "קונסיירז' קולי חי ושיחון" : "Live Voice Concierge"}</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-brand-soft text-brand border border-brand/25 font-bold">Agent #37</span>
            </h3>
            <p className="text-[11px] text-ink-muted">
              {vc.speechSupported
                ? (isHe ? "לחצו על המיקרופון או הקלידו שאלה קצרה" : "Tap mic or type a quick travel question")
                : (isHe ? "זיהוי דיבור לא נתמך בדפדפן — מצב טקסט + שיחון פעיל" : "Speech API unavailable — text + phrasebook mode active")}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <button type="button" onClick={vc.toggleMute} className="p-2 rounded-xl bg-elevated border border-hairline text-ink-muted hover:text-ink" aria-label={vc.muted ? "Unmute" : "Mute"}>
            {vc.muted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </button>
          <button type="button" onClick={() => setLang((p) => (p === "he" ? "en" : "he"))} className="px-2.5 py-1.5 rounded-xl bg-elevated border border-hairline text-[11px] font-bold text-ink flex items-center gap-1">
            <Globe2 className="w-3.5 h-3.5" /><span>{isHe ? "EN" : "עב"}</span>
          </button>
          <button type="button" onClick={handleTogglePhrasebook} className="px-3 py-1.5 rounded-xl bg-brand-soft text-brand border border-brand/25 text-[11px] font-bold flex items-center gap-1.5">
            <BookOpen className="w-3.5 h-3.5" /><span>{isHe ? "שיחון" : "Phrases"}</span>
          </button>
        </div>
      </div>

      <form onSubmit={(e) => { e.preventDefault(); void vc.submitVoiceQuery(vc.inputText); }} className="flex items-center gap-2">
        <input
          type="text"
          value={vc.inputText}
          onChange={(e) => vc.setInputText(e.target.value)}
          placeholder={isHe ? `שאלו על ${destination} (כשרות, מזג אוויר, חירום)...` : `Ask about ${destination} (kosher, weather, safety)...`}
          className="flex-1 min-h-[40px] px-3.5 rounded-xl bg-elevated border border-hairline-strong text-xs text-ink placeholder:text-ink-subtle"
        />
        <button type="submit" disabled={vc.streaming || !vc.inputText.trim()} className="min-h-[40px] px-3.5 rounded-xl bg-brand text-white dark:text-slate-950 font-bold text-xs flex items-center gap-1 disabled:opacity-60">
          <Send className="w-3.5 h-3.5" /><span>{isHe ? "שלח" : "Ask"}</span>
        </button>
      </form>

      {vc.stageLogs.length > 0 && (
        <div className="p-2.5 rounded-xl bg-elevated/80 border border-hairline text-[11px] font-mono text-ink-muted space-y-0.5 tabular-nums">
          {vc.stageLogs.map((line, i) => <div key={i}>▸ {line}</div>)}
        </div>
      )}

      {vc.errorText && <p className="text-xs text-rose-700 dark:text-rose-300 font-medium">{vc.errorText}</p>}

      {vc.reply && (
        <div className="p-3.5 rounded-2xl bg-elevated border border-brand/25 space-y-2.5">
          <div className="flex items-center justify-between text-[10px] text-ink-subtle tabular-nums">
            <span>{vc.reply.date_formatted} • {vc.reply.currency}</span>
            <button type="button" onClick={() => vc.speakText(vc.reply!.spoken_text, vc.reply!.tts_locale)} className="text-brand font-bold flex items-center gap-1">
              <Volume2 className="w-3.5 h-3.5" /><span>{isHe ? "השמע שוב" : "Replay"}</span>
            </button>
          </div>
          <p className="text-xs sm:text-sm text-ink leading-relaxed">{vc.reply.display_text}</p>
          {vc.reply.suggested_phrases.length > 0 && (
            <PhrasebookCards cards={vc.reply.suggested_phrases} destination={destination} language={lang} onSpeak={vc.speakText} />
          )}
        </div>
      )}

      {showPhrasebook && vc.phrasebook && (
        <div className="pt-2 border-t border-hairline">
          <PhrasebookCards
            cards={vc.phrasebook.cards}
            destination={vc.phrasebook.destination}
            language={lang}
            generatedAt={vc.phrasebook.generated_at}
            fallbackUsed={vc.phrasebook.fallback_used}
            onSpeak={vc.speakText}
          />
        </div>
      )}
    </section>
  );
};
