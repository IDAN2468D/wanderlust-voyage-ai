"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useSpatialAudioCue } from "@/hooks/useSpatialAudioCue";
import {
  DEFAULT_PHRASE_CATEGORIES,
  PhrasebookResponseSchema,
  VoiceConciergeReplySchema,
  type PhrasebookResponse,
  type VoiceConciergeReply,
} from "@/lib/validators/voiceSchemas";

type SpeechRecognitionLike = {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  start: () => void;
  stop: () => void;
  onresult: ((ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
};

interface UseVoiceConciergeOpts {
  destination: string;
  currency: "ILS" | "USD" | "EUR";
  lang: "he" | "en";
  sessionId?: string;
}

export function useVoiceConcierge({ destination, currency, lang, sessionId }: UseVoiceConciergeOpts) {
  const [speechSupported, setSpeechSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [inputText, setInputText] = useState("");
  const [stageLogs, setStageLogs] = useState<string[]>([]);
  const [reply, setReply] = useState<VoiceConciergeReply | null>(null);
  const [phrasebook, setPhrasebook] = useState<PhrasebookResponse | null>(null);
  const [errorText, setErrorText] = useState<string | null>(null);
  const recRef = useRef<SpeechRecognitionLike | null>(null);
  const { muted, toggleMute, playCue, unlockAudio } = useSpatialAudioCue();
  const isHe = lang === "he";

  useEffect(() => {
    if (typeof window === "undefined") return;
    const win = window as unknown as Record<string, unknown>;
    setSpeechSupported(Boolean(win.SpeechRecognition || win.webkitSpeechRecognition));
    return () => { try { recRef.current?.stop(); } catch { /* noop */ } };
  }, []);

  const speakText = useCallback((text: string, locale: string) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window) || !text) return;
    try {
      window.speechSynthesis.cancel();
      const utt = new SpeechSynthesisUtterance(text);
      utt.lang = locale;
      utt.rate = 0.95;
      window.speechSynthesis.speak(utt);
    } catch { /* noop */ }
  }, []);

  const loadPhrasebook = useCallback(async () => {
    try {
      const res = await fetch("/api/voice", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "phrasebook",
          payload: { destination, categories: DEFAULT_PHRASE_CATEGORIES, language: lang },
        }),
      });
      if (!res.ok) return;
      const parsed = PhrasebookResponseSchema.safeParse(await res.json());
      if (parsed.success) setPhrasebook(parsed.data);
    } catch {
      setErrorText(isHe ? "לא ניתן לטעון שיחון כרגע." : "Phrasebook unavailable right now.");
    }
  }, [destination, isHe, lang]);

  const submitVoiceQuery = useCallback(async (queryText: string) => {
    const trimmed = queryText.trim();
    if (!trimmed || streaming) return;
    unlockAudio();
    playCue("thinking");
    setStreaming(true);
    setErrorText(null);
    setReply(null);
    setStageLogs([isHe ? "[STAGE: VOICE_CONCIERGE] מתחבר לזרם הקולי..." : "[STAGE: VOICE_CONCIERGE] Connecting stream..."]);
    try {
      const res = await fetch("/api/voice", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
        body: JSON.stringify({
          action: "concierge-stream",
          payload: { query: trimmed, destination, language: lang, session_id: sessionId, currency },
        }),
      });
      if (!res.ok || !res.body) throw new Error("stream_failed");
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";
        for (const block of blocks) {
          const evt = block.split("\n").find((l) => l.startsWith("event:"))?.slice(6).trim() || "stage";
          const rawData = block.split("\n").find((l) => l.startsWith("data:"))?.slice(5).trim();
          if (!rawData) continue;
          const json = JSON.parse(rawData);
          if (evt === "stage" && json.title) setStageLogs((prev) => [...prev.slice(-3), String(json.title)]);
          if (evt === "speech") {
            const valid = VoiceConciergeReplySchema.safeParse(json);
            if (valid.success) {
              setReply(valid.data);
              playCue("ready");
              if (!muted) speakText(valid.data.spoken_text, valid.data.tts_locale);
            }
          }
        }
      }
    } catch {
      playCue("error");
      setErrorText(isHe ? "החיבור לקונסיירז' הקולי נקטע. נסו שוב." : "Voice stream disconnected. Please retry.");
    } finally {
      setStreaming(false);
    }
  }, [currency, destination, isHe, lang, muted, playCue, sessionId, speakText, streaming, unlockAudio]);

  const toggleListening = useCallback(() => {
    unlockAudio();
    if (!speechSupported) return;
    if (listening) { recRef.current?.stop(); setListening(false); return; }
    const win = window as unknown as { SpeechRecognition?: new () => SpeechRecognitionLike; webkitSpeechRecognition?: new () => SpeechRecognitionLike };
    const Ctor = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!Ctor) return;
    try {
      const rec = new Ctor();
      rec.lang = isHe ? "he-IL" : "en-US";
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      rec.onresult = (ev) => {
        const transcript = ev.results?.[0]?.[0]?.transcript || "";
        setInputText(transcript);
        if (transcript) void submitVoiceQuery(transcript);
      };
      rec.onerror = () => { playCue("error"); setListening(false); setErrorText(isHe ? "לא ניתן לגשת למיקרופון — עברו להקלדה." : "Microphone unavailable — use text input."); };
      rec.onend = () => setListening(false);
      recRef.current = rec;
      setListening(true);
      playCue("listening");
      rec.start();
    } catch {
      playCue("error");
      setListening(false);
    }
  }, [isHe, listening, playCue, speechSupported, submitVoiceQuery, unlockAudio]);

  return {
    speechSupported, listening, streaming, inputText, setInputText,
    stageLogs, reply, phrasebook, errorText, muted, toggleMute,
    speakText, loadPhrasebook, submitVoiceQuery, toggleListening,
  };
}
