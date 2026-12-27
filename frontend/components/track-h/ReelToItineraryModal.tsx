"use client";

import React, { useState, useCallback } from "react";
import { X, Film, MapPin, Download, Trash2, CheckCircle2, AlertTriangle, ExternalLink, Sparkles, Clock } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { CurrencyCode, ExtractedStop, ReelExtractResponse, formatConvertedCost } from "@/lib/validators/reelItinerarySchemas";

interface Props { isOpen: boolean; onClose: () => void; onImportStops?: (data: ReelExtractResponse) => void; defaultCurrency?: CurrencyCode; }

const STAGES = [
  { key: "[STAGE: REEL_EXTRACT]", he: "חילוץ מקומות מהסרטון", en: "Extracting Reel POIs" },
  { key: "[STAGE: GEOCODE_PLACES]", he: "אימות מיקומים במפה", en: "Geocoding places" },
  { key: "[STAGE: ROUTE_OPTIMIZE]", he: "אופטימיזציית מסלול (2-Opt)", en: "Optimizing walking route" },
];

export const ReelToItineraryModal: React.FC<Props> = ({ isOpen, onClose, onImportStops, defaultCurrency = "ILS" }) => {
  const { dir, locale, t } = useLocale();
  const [url, setUrl] = useState("");
  const [hotelAddress, setHotelAddress] = useState("");
  const [captionHint, setCaptionHint] = useState("");
  const [currency, setCurrency] = useState<CurrencyCode>(defaultCurrency);
  const [loading, setLoading] = useState(false);
  const [activeStages, setActiveStages] = useState<string[]>([]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [data, setData] = useState<ReelExtractResponse | null>(null);

  const runExtract = useCallback(async () => {
    if (!url.trim()) {
      setErrorMsg(t("הדבק קישור ציבורי מטיקטוק, רילס או יוטיוב שורטס", "Paste a public TikTok, Reel, or Short URL"));
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    setActiveStages([]);
    setData(null);
    try {
      const res = await fetch("/api/reel-to-itinerary", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "extract",
          payload: { url: url.trim(), hotel_address: hotelAddress.trim() || undefined, caption_hint: captionHint.trim() || undefined, currency, locale, stream: true },
        }),
      });
      if (!res.ok || !res.body) throw new Error(await res.text());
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
          const evLine = block.split("\n").find((l) => l.startsWith("event:"));
          const dataLine = block.split("\n").find((l) => l.startsWith("data:"));
          if (!dataLine) continue;
          const ev = evLine ? evLine.slice(6).trim() : "message";
          const payload = JSON.parse(dataLine.slice(5).trim());
          if (ev === "stage" && payload.stage) {
            setActiveStages((prev) => (prev.includes(payload.stage) ? prev : [...prev, payload.stage]));
          } else if (ev === "result") {
            setData(payload as ReelExtractResponse);
          } else if (ev === "error") {
            throw new Error(payload.detail || "Stream failed");
          }
        }
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : t("שגיאה בניתוח הסרטון", "Failed to extract Reel"));
    } finally {
      setLoading(false);
    }
  }, [url, hotelAddress, captionHint, currency, locale, t]);

  const removeStop = (stopId: string) => {
    setData((prev) => {
      if (!prev) return prev;
      const days = prev.days.map((d) => ({ ...d, stops: d.stops.filter((s) => s.id !== stopId) }));
      return { ...prev, days, total_stops: days.reduce((sum, d) => sum + d.stops.length, 0) };
    });
  };

  const downloadKml = async () => {
    if (!data) return;
    const allStops: ExtractedStop[] = data.days.flatMap((d) => d.stops);
    const res = await fetch("/api/reel-to-itinerary", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "export-kml", payload: { title: data.title, city: data.detected_city, days: data.days, stops: allStops } }),
    });
    if (!res.ok) { setErrorMsg(t("ייצוא KML נכשל", "KML export failed")); return; }
    const blob = await res.blob();
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `${(data.detected_city || "reel-route").toLowerCase().replace(/\s+/g, "-")}.kml`;
    link.click();
    URL.revokeObjectURL(link.href);
  };

  if (!isOpen) return null;
  const activeDay = data?.days?.[0];

  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center sm:p-5 bg-black/55 dark:bg-black/80 backdrop-blur-md" dir={dir} role="dialog" aria-modal="true">
      <div className="bg-surface text-ink w-full max-w-3xl rounded-t-3xl sm:rounded-3xl border border-hairline-strong p-4 sm:p-6 pb-safe shadow-2xl max-h-[88dvh] sm:max-h-[90vh] overflow-y-auto space-y-4">
        <div className="w-10 h-1 rounded-full bg-hairline-strong mx-auto sm:hidden" />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="p-2 rounded-xl bg-brand-soft text-brand border border-brand/25 shrink-0"><Film className="w-5 h-5" /></div>
            <div className="min-w-0">
              <h3 className="font-bold text-ink text-base sm:text-lg">{t("מרילס למסלול הליכה חכם (2-Opt)", "Reel-to-Itinerary Route Optimizer")}</h3>
              <p className="text-xs text-ink-muted">{t("הדבק קישור TikTok / Instagram Reel / YouTube Short", "Paste a TikTok, Instagram Reel, or YouTube Short URL")}</p>
            </div>
          </div>
          <div className="flex items-center gap-1.5">
            {(["ILS", "USD", "EUR"] as CurrencyCode[]).map((c) => (
              <button key={c} type="button" onClick={() => setCurrency(c)} dir="ltr" className={`min-h-[36px] px-2.5 py-1 rounded-lg text-[11px] font-bold transition ${currency === c ? "bg-brand text-white dark:text-slate-950" : "bg-elevated text-ink-muted border border-hairline hover:bg-brand-soft"}`}>{c}</button>
            ))}
            <button type="button" onClick={onClose} aria-label={t("סגור", "Close")} className="min-w-[44px] min-h-[44px] flex items-center justify-center rounded-full bg-elevated hover:bg-brand-soft text-ink-muted hover:text-brand border border-hairline"><X className="w-4 h-4" /></button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
          <input type="url" dir="ltr" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://www.instagram.com/reel/..." className="md:col-span-2 min-h-[44px] px-3 py-2 rounded-xl bg-elevated border border-hairline-strong text-xs text-ink placeholder:text-ink-subtle text-start focus:outline-none focus:border-brand" />
          <button type="button" onClick={runExtract} disabled={loading} className="min-h-[44px] px-4 py-2 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-extrabold flex items-center justify-center gap-1.5 transition">
            <Sparkles className="w-3.5 h-3.5" />{loading ? t("מעבד מסלול...", "Optimizing...") : t("בנה מסלול ממופה", "Extract Route")}
          </button>
          <input type="text" value={hotelAddress} onChange={(e) => setHotelAddress(e.target.value)} placeholder={t("כתובת מלון להתחלה (אופציונלי)", "Starting hotel address (optional)")} className="md:col-span-2 min-h-[44px] px-3 py-2 rounded-xl bg-elevated border border-hairline-strong text-xs text-ink placeholder:text-ink-subtle focus:outline-none focus:border-brand" />
          <input type="text" value={captionHint} onChange={(e) => setCaptionHint(e.target.value)} placeholder={t("רמז עיר / כיתוב (למשל: רומא)", "City / caption hint (e.g. Rome)")} className="min-h-[44px] px-3 py-2 rounded-xl bg-elevated border border-hairline-strong text-xs text-ink placeholder:text-ink-subtle focus:outline-none focus:border-brand" />
        </div>

        {(loading || activeStages.length > 0) && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {STAGES.map((st) => {
              const done = activeStages.includes(st.key);
              return (
                <div key={st.key} className={`flex items-center gap-2 px-3 py-2 rounded-xl border text-[11px] font-bold transition ${done ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-700 dark:text-emerald-300" : "bg-elevated border-hairline text-ink-muted"}`}>
                  <CheckCircle2 className={`w-3.5 h-3.5 shrink-0 ${done ? "text-emerald-600 dark:text-emerald-300" : "opacity-40"}`} />
                  <span>{locale === "he" ? st.he : st.en}</span>
                </div>
              );
            })}
          </div>
        )}

        {errorMsg && <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-700 dark:text-rose-300 flex items-center gap-2"><AlertTriangle className="w-4 h-4 shrink-0" />{errorMsg}</div>}

        {data && activeDay && (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-2xl bg-elevated border border-hairline text-xs">
              <div>
                <span className="font-bold text-ink">{data.title}</span>
                <span className="block text-[11px] text-brand tabular-nums"><span dir="ltr">{activeDay.date_formatted}</span> • <span dir="ltr">{activeDay.total_distance_km} km</span> • {activeDay.estimated_walk_minutes} {t("דק׳ הליכה", "min walk")}</span>
              </div>
              <div className="flex items-center gap-2">
                {data.fallback_used && <span className="px-2 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-800 dark:text-amber-300 text-[10px] font-bold">{t("נתוני גיבוי אוצרים", "Fallback dataset")}</span>}
                <button type="button" onClick={downloadKml} className="min-h-[38px] px-3 py-1.5 rounded-xl bg-brand-soft hover:opacity-90 border border-brand/30 text-brand font-bold flex items-center gap-1.5"><Download className="w-3.5 h-3.5" />KML</button>
              </div>
            </div>
            <div className="space-y-2">
              {activeDay.stops.map((stop) => (
                <div key={stop.id} className="p-3 rounded-xl bg-elevated border border-hairline flex items-center justify-between gap-3 text-xs">
                  <div className="space-y-0.5 min-w-0">
                    <div className="font-bold text-ink flex items-center gap-1.5"><MapPin className="w-3.5 h-3.5 text-brand shrink-0" /><span className="truncate">#{stop.order_index} {locale === "he" ? stop.name_he : stop.name}</span></div>
                    <div className="text-[11px] text-ink-muted flex flex-wrap items-center gap-2 tabular-nums">
                      <span dir="ltr" className="inline-flex items-center gap-1"><Clock className="w-3 h-3" />{stop.start_time}-{stop.end_time}</span>
                      {stop.distance_from_prev_km > 0 && <span dir="ltr">{stop.distance_from_prev_km} km ({stop.walk_minutes_from_prev}m)</span>}
                      <span dir="ltr" className="text-brand font-bold">{formatConvertedCost(stop.estimated_cost_usd, currency)}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    {stop.google_maps_url && <a href={stop.google_maps_url} target="_blank" rel="noreferrer" className="min-w-[36px] min-h-[36px] flex items-center justify-center rounded-lg bg-surface hover:bg-brand-soft text-brand border border-hairline"><ExternalLink className="w-3.5 h-3.5" /></a>}
                    <button type="button" onClick={() => removeStop(stop.id)} aria-label="Remove stop" className="min-w-[36px] min-h-[36px] flex items-center justify-center rounded-lg bg-surface hover:bg-rose-500/15 text-ink-muted hover:text-rose-600 dark:hover:text-rose-300 border border-hairline"><Trash2 className="w-3.5 h-3.5" /></button>
                  </div>
                </div>
              ))}
            </div>
            {onImportStops && (
              <button type="button" onClick={() => { onImportStops(data); onClose(); }} className="w-full min-h-[44px] py-2.5 rounded-xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-extrabold transition">{t("הוסף מסלול זה לטיול שלי", "Add Walking Route to My Trip")}</button>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
