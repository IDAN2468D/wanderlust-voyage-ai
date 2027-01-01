"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export type SpatialCueType = "listening" | "thinking" | "ready" | "error";

const MUTE_STORAGE_KEY = "wanderlust-voice-cue-muted";

interface CuePreset {
  freqStart: number;
  freqEnd: number;
  durationSec: number;
  panStart: number;
  panEnd: number;
  filterHz: number;
  gainPeak: number;
}

const CUE_PRESETS: Record<SpatialCueType, CuePreset> = {
  listening: { freqStart: 420, freqEnd: 620, durationSec: 0.16, panStart: -0.35, panEnd: 0.0, filterHz: 1800, gainPeak: 0.06 },
  thinking: { freqStart: 360, freqEnd: 460, durationSec: 0.2, panStart: -0.25, panEnd: 0.25, filterHz: 1200, gainPeak: 0.04 },
  ready: { freqStart: 523.25, freqEnd: 783.99, durationSec: 0.22, panStart: 0.0, panEnd: 0.35, filterHz: 2400, gainPeak: 0.065 },
  error: { freqStart: 300, freqEnd: 180, durationSec: 0.24, panStart: 0.0, panEnd: -0.15, filterHz: 750, gainPeak: 0.055 },
};

function getAudioCtor(): typeof AudioContext | null {
  if (typeof window === "undefined") return null;
  const win = window as unknown as {
    AudioContext?: typeof AudioContext;
    webkitAudioContext?: typeof AudioContext;
  };
  return win.AudioContext || win.webkitAudioContext || null;
}

/**
 * Decoupled Web Audio API spatial cue synthesizer (Oscillator -> BiquadFilter -> Panner -> Gain).
 * AudioContext is instantiated strictly after user gesture; SSR-safe.
 */
export function useSpatialAudioCue() {
  const ctxRef = useRef<AudioContext | null>(null);
  const [muted, setMuted] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    try {
      setMuted(window.localStorage.getItem(MUTE_STORAGE_KEY) === "1");
    } catch {
      // Ignore storage access errors in private browsing
    }
    return () => {
      if (ctxRef.current) {
        ctxRef.current.close().catch(() => {});
        ctxRef.current = null;
      }
    };
  }, []);

  const ensureContext = useCallback((): AudioContext | null => {
    const AudioCtor = getAudioCtor();
    if (!AudioCtor) return null;
    if (!ctxRef.current || ctxRef.current.state === "closed") {
      ctxRef.current = new AudioCtor();
    }
    if (ctxRef.current.state === "suspended") {
      ctxRef.current.resume().catch(() => {});
    }
    return ctxRef.current;
  }, []);

  const toggleMute = useCallback(() => {
    setMuted((prev) => {
      const next = !prev;
      if (typeof window !== "undefined") {
        try {
          window.localStorage.setItem(MUTE_STORAGE_KEY, next ? "1" : "0");
        } catch {
          // Ignore storage error
        }
      }
      return next;
    });
  }, []);

  const playCue = useCallback(
    (cue: SpatialCueType) => {
      if (muted || typeof window === "undefined") return;
      try {
        const ctx = ensureContext();
        if (!ctx) return;
        const p = CUE_PRESETS[cue];
        const now = ctx.currentTime;

        const osc = ctx.createOscillator();
        const filter = ctx.createBiquadFilter();
        const panner = ctx.createPanner();
        const gain = ctx.createGain();

        osc.type = cue === "error" ? "triangle" : "sine";
        osc.frequency.setValueAtTime(p.freqStart, now);
        osc.frequency.exponentialRampToValueAtTime(p.freqEnd, now + p.durationSec);

        filter.type = "lowpass";
        filter.frequency.setValueAtTime(p.filterHz, now);
        filter.Q.setValueAtTime(1.2, now);

        panner.panningModel = "HRTF";
        panner.positionX.setValueAtTime(p.panStart, now);
        panner.positionX.linearRampToValueAtTime(p.panEnd, now + p.durationSec);
        panner.positionY.setValueAtTime(0, now);
        panner.positionZ.setValueAtTime(-1, now);

        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.linearRampToValueAtTime(p.gainPeak, now + 0.025);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + p.durationSec);

        osc.connect(filter);
        filter.connect(panner);
        panner.connect(gain);
        gain.connect(ctx.destination);

        osc.start(now);
        osc.stop(now + p.durationSec + 0.02);
      } catch {
        // Non-blocking decorative audio failure
      }
    },
    [ensureContext, muted]
  );

  return { muted, toggleMute, playCue, unlockAudio: ensureContext };
}
