"use client";

import React, { useRef, useState } from "react";
import { Activity, AlertTriangle, Camera, CheckCircle2, Receipt, ShieldAlert, Upload, Users, Utensils, X } from "lucide-react";
import {
  ALLERGEN_LABELS, ALLOWED_VISION_MIMES, KOSHER_FLAG_LABELS, MAX_VISION_IMAGE_BYTES, formatConvertedPrice,
  type CurrencyCode, type GroupRoomSyncResult, type ScanMode, type VisionScanResponse,
} from "@/lib/validators/visionScanSchemas";

export interface ReceiptMenuScannerModalProps {
  isOpen: boolean; onClose: () => void; roomCode?: string; paidBy?: string;
  lang?: "he" | "en"; isHe?: boolean; authToken?: string; onSynced?: (result: GroupRoomSyncResult) => void;
}

const CURRENCIES: CurrencyCode[] = ["ILS", "USD", "EUR"];
const sym = (c: CurrencyCode) => (c === "ILS" ? "₪ ILS" : c === "USD" ? "$ USD" : "€ EUR");

export const ReceiptMenuScannerModal: React.FC<ReceiptMenuScannerModalProps> = ({
  isOpen, onClose, roomCode: roomProp = "", paidBy: paidProp = "", lang, isHe: isHeProp, authToken, onSynced,
}) => {
  const isHe = isHeProp ?? (lang ? lang !== "en" : true);
  const tr = (he: string, en: string) => (isHe ? he : en);
  const fileRef = useRef<HTMLInputElement>(null);

  const [mode, setMode] = useState<ScanMode>("menu");
  const [currency, setCurrency] = useState<CurrencyCode>("ILS");
  const [file, setFile] = useState<File | null>(null);
  const [roomCode, setRoomCode] = useState(roomProp);
  const [paidBy, setPaidBy] = useState(paidProp);
  const [stage, setStage] = useState<string | null>(null);
  const [busy, setBusy] = useState<"" | "scan" | "sync">("");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<VisionScanResponse | null>(null);

  if (!isOpen) return null;

  const pickFile = (f?: File | null) => {
    if (!f) return;
    if (!(ALLOWED_VISION_MIMES as readonly string[]).includes(f.type)) {
      return setError(tr("סוג קובץ לא נתמך. העלו JPEG, PNG או WebP בלבד.", "Unsupported file type. Upload JPEG, PNG, or WebP only."));
    }
    if (f.size > MAX_VISION_IMAGE_BYTES) {
      return setError(tr("גודל התמונה חורג מ-8MB. בחרו קובץ קטן יותר.", "Image exceeds 8 MB limit. Choose a smaller file."));
    }
    setError(null);
    setFile(f);
  };

  const runScan = async (pushRoom = false) => {
    if (!file) return setError(tr("בחרו או צלמו תמונה לפני הסריקה.", "Select or capture an image first."));
    setBusy(pushRoom ? "sync" : "scan");
    setError(null);
    setStage("[STAGE: RECEIPT_MENU_VISION] uploading");
    const fd = new FormData();
    fd.append("file", file); fd.append("mode", pushRoom ? "receipt" : mode);
    fd.append("target_currency", currency); fd.append("language", isHe ? "he" : "en");
    fd.append("stream", pushRoom ? "false" : "true");
    if (pushRoom && roomCode.trim()) fd.append("room_code", roomCode.trim());
    if (pushRoom && paidBy.trim()) fd.append("paid_by", paidBy.trim());
    const headers: Record<string, string> = { Accept: pushRoom ? "application/json" : "text/event-stream" };
    if (authToken?.trim()) headers.Authorization = `Bearer ${authToken.trim()}`;
    try {
      const res = await fetch("/api/vision/scan", { method: "POST", headers, body: fd });
      if (!res.ok) {
        const j = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
        throw new Error(j.detail || `HTTP ${res.status}`);
      }
      if (pushRoom || !res.headers.get("content-type")?.includes("text/event-stream")) {
        const data = (await res.json()) as VisionScanResponse;
        setResult(data);
        setStage(data.stage || "[STAGE: RECEIPT_MENU_VISION] done");
        if (data.group_room_sync?.synced && onSynced) onSynced(data.group_room_sync);
        return;
      }
      if (!res.body) throw new Error(tr("זרם SSE ריק", "Empty SSE stream"));
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true }).replace(/\r\n/g, "\n");
        const chunks = buf.split("\n\n");
        buf = chunks.pop() || "";
        for (const c of chunks) {
          const ln = c.split("\n").find((l) => l.startsWith("data:"));
          if (!ln) continue;
          const raw = ln.slice(5).trim();
          if (!raw || raw === "[DONE]") continue;
          try {
            const p = JSON.parse(raw) as Record<string, unknown>;
            if (typeof p.stage === "string") setStage(p.message ? `${p.stage} ${p.message}` : p.stage);
            if (p.event === "done") setStage("[STAGE: RECEIPT_MENU_VISION] completed");
            const payload = (p.data as VisionScanResponse | undefined) ?? (p.result as VisionScanResponse | undefined) ?? (p.dishes || p.items || p.mode ? (p as unknown as VisionScanResponse) : undefined);
            if (payload && (Array.isArray(payload.dishes) || Array.isArray(payload.items))) setResult(payload);
          } catch { setStage(raw); }
        }
      }
    } catch (e: unknown) { setError(e instanceof Error ? e.message : tr("שגיאה בסריקת התמונה", "Scan error")); }
    finally { setBusy(""); }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 backdrop-blur-md p-3 sm:p-6" role="dialog" aria-modal="true" dir={isHe ? "rtl" : "ltr"}>
      <div className="wanderlust-glass w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-3xl border border-indigo-400/30 p-4 sm:p-6 space-y-4 transition-all duration-300">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-indigo-500/20 text-indigo-300 border border-indigo-400/30"><Camera className="w-5 h-5" /></div>
            <div>
              <h3 className="font-bold text-white text-sm sm:text-base">{tr("סורק תפריטים וקבלות AI (סוכן #36)", "AI Menu & Receipt Scanner (Agent #36)")}</h3>
              <p className="text-xs text-slate-400">{tr("תרגום, כשרות, אלרגנים, המרת מטבע ופיצול הוצאות בזיכרון בלבד", "In-memory translation, kosher/allergen flags, FX & group split")}</p>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label={tr("סגור", "Close")} className="p-1.5 rounded-xl bg-white/5 hover:bg-white/15 border border-white/10 text-slate-300"><X className="w-4 h-4" /></button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1 rounded-xl bg-white/5 p-1 border border-white/10">
            <button type="button" onClick={() => setMode("menu")} className={`px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition ${mode === "menu" ? "bg-indigo-500 text-white" : "text-slate-300 hover:bg-white/10"}`}><Utensils className="w-3.5 h-3.5" />{tr("תפריט", "Menu")}</button>
            <button type="button" onClick={() => setMode("receipt")} className={`px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition ${mode === "receipt" ? "bg-emerald-500 text-slate-950" : "text-slate-300 hover:bg-white/10"}`}><Receipt className="w-3.5 h-3.5" />{tr("קבלה", "Receipt")}</button>
          </div>
          <div className="flex items-center gap-1 rounded-xl bg-white/5 p-1 border border-white/10">
            {CURRENCIES.map((c) => <button key={c} type="button" onClick={() => setCurrency(c)} className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition ${currency === c ? "bg-sky-500 text-slate-950" : "text-slate-300 hover:bg-white/10"}`}>{sym(c)}</button>)}
          </div>
        </div>

        <div onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); pickFile(e.dataTransfer.files?.[0]); }} onClick={() => fileRef.current?.click()} className="cursor-pointer rounded-2xl border border-dashed border-sky-400/40 bg-white/5 hover:bg-white/10 p-5 text-center space-y-1.5 transition">
          <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => pickFile(e.target.files?.[0])} />
          <Upload className="w-6 h-6 mx-auto text-sky-300" />
          <p className="text-xs font-semibold text-white">{file ? file.name : tr("גררו תמונה לכאן או לחצו לצילום / העלאה", "Drag an image here or click to upload / capture")}</p>
          <p className="text-[11px] text-slate-400">{tr("JPEG / PNG / WebP • עד 8MB • לא נשמר בדיסק", "JPEG / PNG / WebP • Max 8 MB • Zero disk storage")}</p>
        </div>

        <button type="button" onClick={() => runScan(false)} disabled={busy === "scan" || !file} className="w-full py-2.5 rounded-xl bg-indigo-500/35 hover:bg-indigo-500/50 disabled:opacity-50 border border-indigo-400/40 text-xs font-bold text-white transition">
          {busy === "scan" ? tr("מנתח באמצעות Vision AI...", "Analyzing with Vision AI...") : mode === "menu" ? tr("סרוק ותרגם תפריט", "Scan & Translate Menu") : tr("חלץ פריטים מהקבלה", "Extract Receipt Items")}
        </button>

        {stage && <div dir="ltr" className="p-2.5 rounded-xl bg-sky-500/10 border border-sky-400/30 text-[11px] text-sky-200 font-mono flex items-center gap-2"><Activity className="w-3.5 h-3.5 shrink-0" /><span>{stage}</span></div>}
        {error && <div className="p-2.5 rounded-xl bg-rose-500/15 border border-rose-400/30 text-xs text-rose-200 flex items-center gap-2"><AlertTriangle className="w-4 h-4 shrink-0" /><span>{error}</span></div>}

        {result && (
          <div className="space-y-3">
            {result.fallback_used && <div className="p-2 rounded-xl bg-amber-500/15 border border-amber-400/30 text-[11px] text-amber-200">{result.notice || tr("מצב הדגמה דטרמיניסטי (מפתח Vision לא מוגדר)", "Deterministic fallback mode active (Vision key unset)")}</div>}
            {result.mode === "menu" ? (
              <div className="space-y-2">
                {result.dishes.map((d, i) => {
                  const kf = KOSHER_FLAG_LABELS[d.kosher_flag] || KOSHER_FLAG_LABELS.verify_locally;
                  return (
                    <div key={`${d.original_name}-${i}`} className="p-3 rounded-2xl bg-white/5 border border-white/10 space-y-1.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div><div className="font-bold text-white text-xs sm:text-sm">{d.translated_name}</div><span dir="ltr" className="text-[11px] text-slate-400 font-mono inline-block">{d.original_name}</span></div>
                        <span className="text-xs font-extrabold text-sky-200" dir="ltr">{formatConvertedPrice(d.converted_prices, currency)}</span>
                      </div>
                      {d.description && <p className="text-[11px] text-slate-300">{d.description}</p>}
                      <div className="flex flex-wrap gap-1.5">
                        <span className={`px-2 py-0.5 rounded-full border text-[10px] font-bold ${kf.cls}`}>{isHe ? kf.he : kf.en}</span>
                        {d.allergens.map((a) => <span key={a} className="px-2 py-0.5 rounded-full bg-white/10 border border-white/15 text-[10px] text-slate-200">{ALLERGEN_LABELS[a.toLowerCase()] ? (isHe ? ALLERGEN_LABELS[a.toLowerCase()].he : ALLERGEN_LABELS[a.toLowerCase()].en) : a}</span>)}
                      </div>
                      {d.warning_note && <p className="text-[10px] text-rose-200 flex items-center gap-1"><ShieldAlert className="w-3 h-3 shrink-0" />{d.warning_note}</p>}
                    </div>
                  );
                })}
                <p className="text-[10px] text-slate-400">{result.disclaimer || tr("מידע אינפורמטיבי בלבד ואינו מהווה תעודת כשרות רשמית.", "Informational only — not an official kosher certification.")}</p>
              </div>
            ) : (
              <div className="p-3.5 rounded-2xl bg-white/5 border border-white/10 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-bold text-white" dir="ltr">{result.merchant_name || tr("בית עסק", "Merchant")}</span>
                  <span dir="ltr" className="font-mono text-slate-300">{result.receipt_date || ""}</span>
                </div>
                <div className="divide-y divide-white/10 text-[11px]">
                  {result.items.map((it, i) => (
                    <div key={`${it.description}-${i}`} className="py-1.5 flex items-center justify-between gap-2">
                      <span className="text-slate-200"><span dir="ltr" className="font-mono text-slate-400">{it.quantity}×</span> {it.description}</span>
                      <span dir="ltr" className="font-mono text-sky-200">{formatConvertedPrice(it.converted_prices, currency)}</span>
                    </div>
                  ))}
                </div>
                <div className="pt-2 border-t border-white/15 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="text-slate-400">{tr("ביניים / מס / טיפ", "Subtotal / Tax / Tip")}: <span dir="ltr" className="font-mono">{result.subtotal ?? 0} / {result.tax ?? 0} / {result.tip ?? 0} {result.original_currency || ""}</span></span>
                  {result.converted_total && <span className="font-extrabold text-emerald-200" dir="ltr">{tr("סה״כ", "Total")}: {formatConvertedPrice(result.converted_total, currency)}</span>}
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                  <input value={roomCode} onChange={(e) => setRoomCode(e.target.value)} placeholder={tr("קוד חדר קבוצתי (room_code)", "Group Room Code")} dir="ltr" className="px-3 py-1.5 rounded-xl bg-slate-900/70 border border-white/15 text-xs text-white font-mono focus:outline-none focus:border-emerald-400" />
                  <input value={paidBy} onChange={(e) => setPaidBy(e.target.value)} placeholder={tr("שולם על ידי (paid_by)", "Paid By")} className="px-3 py-1.5 rounded-xl bg-slate-900/70 border border-white/15 text-xs text-white focus:outline-none focus:border-emerald-400" />
                </div>
                <button type="button" onClick={() => runScan(true)} disabled={busy === "sync" || !roomCode.trim()} className="w-full py-2 rounded-xl bg-emerald-500/25 hover:bg-emerald-500/40 disabled:opacity-50 border border-emerald-400/40 text-xs font-bold text-emerald-100 flex items-center justify-center gap-1.5 transition">
                  <Users className="w-3.5 h-3.5" />{busy === "sync" ? tr("מוסיף לחדר...", "Pushing...") : tr("הוסף לפיצול הקבוצתי", "Push to Group Room Split")}
                </button>
                {result.group_room_sync && <div className={`p-2 rounded-xl border text-[11px] flex items-center gap-1.5 ${result.group_room_sync.synced ? "bg-emerald-500/15 border-emerald-400/35 text-emerald-200" : "bg-amber-500/15 border-amber-400/35 text-amber-200"}`}><CheckCircle2 className="w-3.5 h-3.5 shrink-0" /><span>{result.group_room_sync.message}</span></div>}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
