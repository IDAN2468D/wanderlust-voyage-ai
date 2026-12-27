"use client";

import React, { useRef, useState } from "react";
import { Activity, AlertTriangle, Camera, CheckCircle2, Receipt, ShieldAlert, Upload, Users, Utensils, X } from "lucide-react";
import {
  ALLERGEN_LABELS, ALLOWED_VISION_MIMES, KOSHER_FLAG_LABELS, MAX_VISION_IMAGE_BYTES, formatConvertedPrice,
  type CurrencyCode, type GroupRoomSyncResult, type KosherRiskFlag, type ScanMode, type VisionScanResponse,
} from "@/lib/validators/visionScanSchemas";

export interface ReceiptMenuScannerModalProps {
  isOpen: boolean; onClose: () => void; roomCode?: string; paidBy?: string;
  lang?: "he" | "en"; isHe?: boolean; authToken?: string; onSynced?: (result: GroupRoomSyncResult) => void;
}

const CURRENCIES: CurrencyCode[] = ["ILS", "USD", "EUR"];
const sym = (c: CurrencyCode) => (c === "ILS" ? "₪ ILS" : c === "USD" ? "$ USD" : "€ EUR");
const KOSHER_CLS: Record<KosherRiskFlag, string> = {
  kosher_friendly: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
  dairy_meat_mix: "bg-amber-500/10 text-amber-800 dark:text-amber-300 border-amber-500/30",
  non_kosher_ingredient: "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/30",
  verify_locally: "bg-sky-500/10 text-sky-700 dark:text-sky-300 border-sky-500/30",
};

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
    if (!(ALLOWED_VISION_MIMES as readonly string[]).includes(f.type)) return setError(tr("סוג קובץ לא נתמך. העלו JPEG, PNG או WebP בלבד.", "Unsupported file type. Upload JPEG, PNG, or WebP only."));
    if (f.size > MAX_VISION_IMAGE_BYTES) return setError(tr("גודל התמונה חורג מ-8MB. בחרו קובץ קטן יותר.", "Image exceeds 8 MB limit. Choose a smaller file."));
    setError(null); setFile(f);
  };

  const runScan = async (pushRoom = false) => {
    if (!file) return setError(tr("בחרו או צלמו תמונה לפני הסריקה.", "Select or capture an image first."));
    setBusy(pushRoom ? "sync" : "scan"); setError(null);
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
      if (!res.ok) { const j = await res.json().catch(() => ({ detail: `HTTP ${res.status}` })); throw new Error(j.detail || `HTTP ${res.status}`); }
      if (pushRoom || !res.headers.get("content-type")?.includes("text/event-stream")) {
        const data = (await res.json()) as VisionScanResponse;
        setResult(data); setStage(data.stage || "[STAGE: RECEIPT_MENU_VISION] done");
        if (data.group_room_sync?.synced && onSynced) onSynced(data.group_room_sync);
        return;
      }
      if (!res.body) throw new Error(tr("זרם SSE ריק", "Empty SSE stream"));
      const reader = res.body.getReader(); const dec = new TextDecoder(); let buf = "";
      while (true) {
        const { done, value } = await reader.read(); if (done) break;
        buf += dec.decode(value, { stream: true }).replace(/\r\n/g, "\n");
        const chunks = buf.split("\n\n"); buf = chunks.pop() || "";
        for (const c of chunks) {
          const ln = c.split("\n").find((l) => l.startsWith("data:")); if (!ln) continue;
          const raw = ln.slice(5).trim(); if (!raw || raw === "[DONE]") continue;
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
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-black/55 dark:bg-black/75 backdrop-blur-md sm:p-6" role="dialog" aria-modal="true" dir={isHe ? "rtl" : "ltr"}>
      <div className="w-full max-w-2xl max-h-[88dvh] sm:max-h-[90vh] overflow-y-auto bg-surface text-ink rounded-t-3xl sm:rounded-3xl border border-hairline-strong shadow-2xl p-4 sm:p-6 pb-safe space-y-4">
        <div className="w-10 h-1 rounded-full bg-hairline-strong mx-auto sm:hidden" />
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-700 dark:text-indigo-300 border border-indigo-500/25 shrink-0"><Camera className="w-5 h-5" /></div>
            <div className="min-w-0">
              <h3 className="font-bold text-ink text-sm sm:text-base">{tr("סורק תפריטים וקבלות AI (סוכן #36)", "AI Menu & Receipt Scanner (Agent #36)")}</h3>
              <p className="text-xs text-ink-muted">{tr("תרגום, כשרות, אלרגנים, המרת מטבע ופיצול הוצאות בזיכרון בלבד", "In-memory translation, kosher/allergen flags, FX & group split")}</p>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label={tr("סגור", "Close")} className="min-w-[44px] min-h-[44px] flex items-center justify-center rounded-full bg-elevated hover:bg-brand-soft border border-hairline text-ink-muted hover:text-brand shrink-0"><X className="w-4 h-4" /></button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1 rounded-xl bg-elevated p-1 border border-hairline">
            <button type="button" onClick={() => setMode("menu")} className={`min-h-[38px] px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition ${mode === "menu" ? "bg-indigo-600 text-white" : "text-ink-muted hover:bg-surface"}`}><Utensils className="w-3.5 h-3.5" />{tr("תפריט", "Menu")}</button>
            <button type="button" onClick={() => setMode("receipt")} className={`min-h-[38px] px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition ${mode === "receipt" ? "bg-brand text-white dark:text-slate-950" : "text-ink-muted hover:bg-surface"}`}><Receipt className="w-3.5 h-3.5" />{tr("קבלה", "Receipt")}</button>
          </div>
          <div className="flex items-center gap-1 rounded-xl bg-elevated p-1 border border-hairline">
            {CURRENCIES.map((c) => <button key={c} type="button" onClick={() => setCurrency(c)} dir="ltr" className={`min-h-[38px] px-2.5 py-1 rounded-lg text-[11px] font-bold transition ${currency === c ? "bg-brand text-white dark:text-slate-950" : "text-ink-muted hover:bg-surface"}`}>{sym(c)}</button>)}
          </div>
        </div>

        <div onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); pickFile(e.dataTransfer.files?.[0]); }} onClick={() => fileRef.current?.click()} className="cursor-pointer rounded-2xl border border-dashed border-brand/40 bg-elevated hover:bg-brand-soft/50 p-5 text-center space-y-1.5 transition">
          <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => pickFile(e.target.files?.[0])} />
          <Upload className="w-6 h-6 mx-auto text-brand" />
          <p className="text-xs font-semibold text-ink">{file ? file.name : tr("גררו תמונה לכאן או לחצו לצילום / העלאה", "Drag an image here or click to upload / capture")}</p>
          <p className="text-[11px] text-ink-subtle">{tr("JPEG / PNG / WebP • עד 8MB • לא נשמר בדיסק", "JPEG / PNG / WebP • Max 8 MB • Zero disk storage")}</p>
        </div>

        <button type="button" onClick={() => runScan(false)} disabled={busy === "scan" || !file} className="w-full min-h-[44px] py-2.5 rounded-xl bg-brand hover:bg-brand-hover disabled:opacity-50 text-white dark:text-slate-950 text-xs font-bold transition">
          {busy === "scan" ? tr("מנתח באמצעות Vision AI...", "Analyzing with Vision AI...") : mode === "menu" ? tr("סרוק ותרגם תפריט", "Scan & Translate Menu") : tr("חלץ פריטים מהקבלה", "Extract Receipt Items")}
        </button>

        {stage && <div dir="ltr" className="p-2.5 rounded-xl bg-sky-500/10 border border-sky-500/25 text-[11px] text-sky-800 dark:text-sky-200 font-mono flex items-center gap-2"><Activity className="w-3.5 h-3.5 shrink-0" /><span className="break-all">{stage}</span></div>}
        {error && <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/25 text-xs text-rose-700 dark:text-rose-300 flex items-center gap-2"><AlertTriangle className="w-4 h-4 shrink-0" /><span>{error}</span></div>}

        {result && (
          <div className="space-y-3">
            {result.fallback_used && <div className="p-2 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-800 dark:text-amber-300">{result.notice || tr("מצב הדגמה דטרמיניסטי (מפתח Vision לא מוגדר)", "Deterministic fallback mode active (Vision key unset)")}</div>}
            {result.mode === "menu" ? (
              <div className="space-y-2">
                {result.dishes.map((d, i) => {
                  const kf = KOSHER_FLAG_LABELS[d.kosher_flag] || KOSHER_FLAG_LABELS.verify_locally;
                  return (
                    <div key={`${d.original_name}-${i}`} className="p-3 rounded-2xl bg-elevated border border-hairline space-y-1.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div><div className="font-bold text-ink text-xs sm:text-sm">{d.translated_name}</div><span dir="ltr" className="text-[11px] text-ink-subtle font-mono inline-block">{d.original_name}</span></div>
                        <span className="text-xs font-extrabold text-brand tabular-nums" dir="ltr">{formatConvertedPrice(d.converted_prices, currency)}</span>
                      </div>
                      {d.description && <p className="text-[11px] text-ink-muted">{d.description}</p>}
                      <div className="flex flex-wrap gap-1.5">
                        <span className={`px-2 py-0.5 rounded-full border text-[10px] font-bold ${KOSHER_CLS[d.kosher_flag] || KOSHER_CLS.verify_locally}`}>{isHe ? kf.he : kf.en}</span>
                        {d.allergens.map((a) => <span key={a} className="px-2 py-0.5 rounded-full bg-surface border border-hairline text-[10px] text-ink-muted">{ALLERGEN_LABELS[a.toLowerCase()] ? (isHe ? ALLERGEN_LABELS[a.toLowerCase()].he : ALLERGEN_LABELS[a.toLowerCase()].en) : a}</span>)}
                      </div>
                      {d.warning_note && <p className="text-[10px] text-rose-700 dark:text-rose-300 flex items-center gap-1"><ShieldAlert className="w-3 h-3 shrink-0" />{d.warning_note}</p>}
                    </div>
                  );
                })}
                <p className="text-[10px] text-ink-subtle">{result.disclaimer || tr("מידע אינפורמטיבי בלבד ואינו מהווה תעודת כשרות רשמית.", "Informational only — not an official kosher certification.")}</p>
              </div>
            ) : (
              <div className="p-3.5 rounded-2xl bg-elevated border border-hairline space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-bold text-ink" dir="ltr">{result.merchant_name || tr("בית עסק", "Merchant")}</span>
                  <span dir="ltr" className="font-mono text-ink-muted tabular-nums">{result.receipt_date || ""}</span>
                </div>
                <div className="divide-y divide-hairline text-[11px]">
                  {result.items.map((it, i) => (
                    <div key={`${it.description}-${i}`} className="py-1.5 flex items-center justify-between gap-2">
                      <span className="text-ink"><span dir="ltr" className="font-mono text-ink-subtle tabular-nums">{it.quantity}×</span> {it.description}</span>
                      <span dir="ltr" className="font-mono text-brand tabular-nums">{formatConvertedPrice(it.converted_prices, currency)}</span>
                    </div>
                  ))}
                </div>
                <div className="pt-2 border-t border-hairline-strong flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="text-ink-muted">{tr("ביניים / מס / טיפ", "Subtotal / Tax / Tip")}: <span dir="ltr" className="font-mono tabular-nums">{result.subtotal ?? 0} / {result.tax ?? 0} / {result.tip ?? 0} {result.original_currency || ""}</span></span>
                  {result.converted_total && <span className="font-extrabold text-emerald-700 dark:text-emerald-300 tabular-nums" dir="ltr">{tr("סה״כ", "Total")}: {formatConvertedPrice(result.converted_total, currency)}</span>}
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                  <input value={roomCode} onChange={(e) => setRoomCode(e.target.value)} placeholder={tr("קוד חדר קבוצתי (room_code)", "Group Room Code")} dir="ltr" className="min-h-[44px] px-3 py-1.5 rounded-xl bg-surface border border-hairline-strong text-xs text-ink font-mono focus:outline-none focus:border-brand" />
                  <input value={paidBy} onChange={(e) => setPaidBy(e.target.value)} placeholder={tr("שולם על ידי (paid_by)", "Paid By")} className="min-h-[44px] px-3 py-1.5 rounded-xl bg-surface border border-hairline-strong text-xs text-ink focus:outline-none focus:border-brand" />
                </div>
                <button type="button" onClick={() => runScan(true)} disabled={busy === "sync" || !roomCode.trim()} className="w-full min-h-[44px] py-2 rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 disabled:opacity-50 border border-emerald-500/35 text-xs font-bold text-emerald-700 dark:text-emerald-300 flex items-center justify-center gap-1.5 transition">
                  <Users className="w-3.5 h-3.5" />{busy === "sync" ? tr("מוסיף לחדר...", "Pushing...") : tr("הוסף לפיצול הקבוצתי", "Push to Group Room Split")}
                </button>
                {result.group_room_sync && <div className={`p-2 rounded-xl border text-[11px] flex items-center gap-1.5 ${result.group_room_sync.synced ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-700 dark:text-emerald-300" : "bg-amber-500/10 border-amber-500/30 text-amber-800 dark:text-amber-300"}`}><CheckCircle2 className="w-3.5 h-3.5 shrink-0" /><span>{result.group_room_sync.message}</span></div>}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
