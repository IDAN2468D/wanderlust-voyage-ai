"use client";

import React, { useRef, useState } from "react";
import { X, Upload, Mail, AlertTriangle, CheckCircle2, FileText, Loader2 } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { CurrencyCode, ImportedReservation, ReservationImportResponse } from "@/lib/validators/reservationImportSchemas";

interface Props {
  isOpen: boolean;
  tripId?: string;
  destination?: string;
  userEmail?: string;
  onClose: () => void;
  onMerged?: (reservations: ImportedReservation[]) => void;
}

const RATE: Record<CurrencyCode, number> = { ILS: 1, USD: 3.7, EUR: 4.0 };
const SYM: Record<CurrencyCode, string> = { ILS: "₪", USD: "$", EUR: "€" };

export const ReservationImportModal: React.FC<Props> = ({
  isOpen, tripId = "trip_demo_001", destination = "Rome", userEmail = "traveler@wanderlust.ai", onClose, onMerged,
}) => {
  const { dir, t, locale } = useLocale();
  const isHe = locale !== "en";
  const fileRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [rawText, setRawText] = useState("");
  const [cur, setCur] = useState<CurrencyCode>("ILS");
  const [stages, setStages] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [result, setResult] = useState<ReservationImportResponse | null>(null);
  const [mergedMsg, setMergedMsg] = useState<string | null>(null);

  if (!isOpen) return null;
  const fmt = (ils: number) => `${SYM[cur]}${Math.round(ils / RATE[cur]).toLocaleString()}`;

  const runImport = async (file?: File) => {
    setBusy(true); setErr(null); setMergedMsg(null); setStages([]); setResult(null);
    try {
      const form = new FormData();
      if (file) {
        if (file.size > 5 * 1024 * 1024) { setErr(t("הקובץ גדול מדי (מקסימום 5MB).", "File exceeds 5MB limit.")); return; }
        form.append("file", file);
      } else if (rawText.trim()) {
        form.append("raw_text", rawText);
      } else {
        setErr(t("העלה קובץ PDF/טקסט או הדבק תוכן הזמנה.", "Upload a PDF/text file or paste confirmation text.")); return;
      }
      form.append("trip_id", tripId); form.append("stream", "true");
      const res = await fetch("/api/reservations/import", { method: "POST", headers: { Accept: "text/event-stream" }, body: form });
      if (!res.ok) { const e = await res.json().catch(() => ({})); setErr(String(e.detail || "Import failed")); return; }
      if (res.body && (res.headers.get("content-type") || "").includes("text/event-stream")) {
        const reader = res.body.getReader();
        const dec = new TextDecoder();
        let buf = "";
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          const frames = buf.split("\n\n"); buf = frames.pop() || "";
          for (const f of frames) {
            const ev = f.match(/event:\s*(\w+)/)?.[1];
            const raw = f.match(/data:\s*(.+)/s)?.[1];
            if (!ev || !raw) continue;
            const p = JSON.parse(raw);
            if (ev === "stage") setStages((prev) => [...prev, `${p.stage} ${isHe ? p.message_he : p.message_en}`.trim()]);
            if (ev === "done") setResult(p as ReservationImportResponse);
          }
        }
      } else {
        setResult((await res.json()) as ReservationImportResponse);
      }
    } catch { setErr(t("שגיאה בפענוח קובץ ההזמנה.", "Failed to parse reservation.")); }
    finally { setBusy(false); }
  };

  const runGmail = async () => {
    setBusy(true); setErr(null); setMergedMsg(null); setStages(["[STAGE: PARSE_DOC] Gmail MCP"]);
    try {
      const res = await fetch("/api/reservations/import", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "import-gmail", payload: { destination, trip_id: tripId, max_results: 5 } }),
      });
      const data = await res.json();
      if (!res.ok) { setErr(String(data.detail || "Gmail import failed")); return; }
      setResult(data as ReservationImportResponse);
      setStages(["[STAGE: PARSE_DOC]", "[STAGE: CONFLICT_CHECK]", "[STAGE: TIMELINE_MERGE]"]);
    } catch { setErr(t("ייבוא מ-Gmail נכשל.", "Gmail import failed.")); }
    finally { setBusy(false); }
  };

  const confirmMerge = async () => {
    if (!result?.reservations.length) return;
    setBusy(true); setErr(null);
    try {
      const res = await fetch("/api/reservations/import", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "confirm", payload: { trip_id: tripId, recipient_email: userEmail, reservations: result.reservations } }),
      });
      const data = await res.json();
      if (!res.ok) { setErr(String(data.detail || "Merge failed")); return; }
      setMergedMsg(isHe ? data.message_he : data.message_en);
      onMerged?.(result.reservations);
    } catch { setErr(t("שמירת ההזמנות נכשלה.", "Failed to save reservations.")); }
    finally { setBusy(false); }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 backdrop-blur-md p-4" dir={dir}>
      <div className="wanderlust-glass w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-3xl border border-white/15 p-5 sm:p-6 space-y-4">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-white">{t("ייבוא אישורי הזמנה (PDF / Gmail)", "Import Reservations (PDF / Gmail)")}</h2>
            <p className="text-xs text-slate-400">{t("זיהוי חכם, בדיקת חפיפות ולילות חסרים, ומיזוג לציר הזמן", "Smart parsing, conflict/missing-night checks, timeline merge")}</p>
          </div>
          <div className="flex items-center gap-1.5">
            {(["ILS", "USD", "EUR"] as CurrencyCode[]).map((c) => (
              <button key={c} type="button" onClick={() => setCur(c)} className={`px-2 py-1 rounded-lg text-[11px] font-bold border ${cur === c ? "bg-indigo-500/30 border-indigo-400/50 text-white" : "bg-white/5 border-white/10 text-slate-400"}`}>{SYM[c]} {c}</button>
            ))}
            <button type="button" onClick={onClose} className="p-2 rounded-xl bg-white/5 hover:bg-white/15 text-slate-300"><X className="w-4 h-4" /></button>
          </div>
        </div>

        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => { e.preventDefault(); setDragOver(false); const f = e.dataTransfer.files?.[0]; if (f) runImport(f); }}
          onClick={() => fileRef.current?.click()}
          className={`cursor-pointer rounded-2xl border-2 border-dashed p-5 text-center transition ${dragOver ? "border-indigo-400 bg-indigo-500/15" : "border-white/20 bg-white/5 hover:border-white/35"}`}
        >
          <input ref={fileRef} type="file" accept=".pdf,.txt,.eml,.html" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) runImport(f); }} />
          <Upload className="w-6 h-6 mx-auto text-indigo-300 mb-2" />
          <p className="text-xs text-white font-semibold">{t("גרור לכאן קובץ PDF / EML / TXT (עד 5MB)", "Drop PDF / EML / TXT confirmation here (max 5MB)")}</p>
        </div>

        <div className="space-y-2">
          <textarea value={rawText} onChange={(e) => setRawText(e.target.value)} rows={3} placeholder={t("או הדבק כאן תוכן אימייל הזמנה...", "Or paste booking email text here...")} className="w-full rounded-xl bg-slate-900/70 border border-white/15 p-3 text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-indigo-400/60" />
          <div className="flex flex-wrap gap-2">
            <button type="button" disabled={busy} onClick={() => runImport()} className="btn-mint px-4 py-2 rounded-xl text-xs font-extrabold text-slate-950 flex items-center gap-1.5">
              {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <FileText className="w-3.5 h-3.5" />} {t("פענח אישור", "Parse Confirmation")}
            </button>
            <button type="button" disabled={busy} onClick={runGmail} className="px-4 py-2 rounded-xl bg-indigo-500/25 hover:bg-indigo-500/35 border border-indigo-400/40 text-xs font-bold text-indigo-100 flex items-center gap-1.5">
              <Mail className="w-3.5 h-3.5" /> {t("ייבא מ-Gmail (MCP)", "Import from Gmail (MCP)")}
            </button>
          </div>
        </div>

        {stages.length > 0 && <div className="rounded-xl bg-slate-900/70 border border-indigo-400/25 p-3 space-y-1 text-[11px] font-mono text-indigo-200">{stages.map((s, i) => <div key={i}>• {s}</div>)}</div>}
        {err && <div className="rounded-xl bg-rose-500/15 border border-rose-400/35 p-3 text-xs text-rose-200 flex items-center gap-2"><AlertTriangle className="w-4 h-4 shrink-0" /> {err}</div>}
        {mergedMsg && <div className="rounded-xl bg-emerald-500/15 border border-emerald-400/35 p-3 text-xs text-emerald-200 flex items-center gap-2"><CheckCircle2 className="w-4 h-4 shrink-0" /> {mergedMsg}</div>}

        {result && (
          <div className="space-y-3">
            {result.conflicts.map((c) => (
              <div key={c.conflict_id} className={`rounded-xl border p-3 text-xs flex items-start gap-2 ${c.severity === "critical" ? "bg-rose-500/15 border-rose-400/40 text-rose-100" : "bg-amber-500/15 border-amber-400/40 text-amber-100"}`}>
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <div>
                  <div className="font-bold">{c.date_dmy} • {c.severity === "critical" ? t("התנגשות קריטית", "Critical Conflict") : t("אזהרת לו\"ז", "Schedule Warning")}</div>
                  <div>{isHe ? c.message_he : c.message_en}</div>
                </div>
              </div>
            ))}
            <div className="space-y-2">
              {result.reservations.map((r) => (
                <div key={r.id} className="rounded-xl bg-white/5 border border-white/10 p-3 flex items-center justify-between gap-3 text-xs">
                  <div>
                    <div className="font-bold text-white">{r.title} <span className="text-indigo-300 font-mono">#{r.confirmation_code}</span></div>
                    <div className="text-slate-400">{r.start_date_dmy}{r.end_date_dmy ? ` → ${r.end_date_dmy}` : ""} • {r.location}</div>
                  </div>
                  <div className="font-bold text-emerald-300 shrink-0">{fmt(r.amount_ils)}</div>
                </div>
              ))}
            </div>
            <div className="flex items-center justify-between pt-1">
              <div className="text-xs text-slate-300">{t("סה\"כ הזמנות:", "Total:")} <b className="text-white">{fmt(result.total_amount_ils)}</b></div>
              <button type="button" disabled={busy || !result.reservations.length} onClick={confirmMerge} className="btn-mint px-4 py-2 rounded-xl text-xs font-extrabold text-slate-950 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5" /> {t("אשר ומזג לציר הזמן", "Confirm & Merge Timeline")}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
