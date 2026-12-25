"use client";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { AlertCircle, Calendar, Check, Copy, ThumbsDown, ThumbsUp, Users, Wallet } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { getApiBaseUrl } from "@/utils/apiConfig";
import { RoomActivityFeed } from "@/components/track-h/RoomActivityFeed";
import { SharedPackingList } from "@/components/track-h/SharedPackingList";
import {
  formatRoomMoney, RoomSnapshotResponseSchema,
  type RoomActivityEvent, type RoomCurrency, type RoomSnapshotResponse,
} from "@/lib/validators/groupRoomSchemas";

const GUEST_STORAGE_KEY = "wanderlust_room_guest_v1";
const CURRENCIES: RoomCurrency[] = ["ILS", "USD", "EUR"];
interface GuestIdentity { displayName: string; guestId: string; }

export default function LiveGroupRoomPage() {
  const token = String(useParams<{ token: string }>()?.token || "");
  const { dir, t, toggleLocale } = useLocale();
  const [guest, setGuest] = useState<GuestIdentity | null>(null);
  const [nameInput, setNameInput] = useState("");
  const [currency, setCurrency] = useState<RoomCurrency>("ILS");
  const [snapshot, setSnapshot] = useState<RoomSnapshotResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [mode, setMode] = useState<"connecting" | "live" | "polling">("connecting");
  const [pendingPackId, setPendingPackId] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const lastEventIsoRef = useRef<string | undefined>(undefined);

  useEffect(() => {
    try {
      const parsed = JSON.parse(localStorage.getItem(GUEST_STORAGE_KEY) || "null") as GuestIdentity | null;
      if (parsed?.displayName) { setGuest(parsed); setNameInput(parsed.displayName); }
    } catch {}
  }, []);

  const fetchSnapshot = useCallback(async (curr: RoomCurrency) => {
    if (!token) return;
    try {
      const res = await fetch(`${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}?currency=${curr}`);
      if (res.status === 410 || res.status === 404) {
        setErrorMsg(t("קישור השיתוף בוטל, פג תוקפו או לא קיים.", "This share link was revoked, expired, or does not exist."));
        setSnapshot(null); return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const parsed = RoomSnapshotResponseSchema.parse(await res.json());
      setSnapshot(parsed); setErrorMsg(null);
      if (parsed.activity_feed[0]) lastEventIsoRef.current = parsed.activity_feed[0].created_at_iso;
    } catch {
      setErrorMsg(t("לא ניתן לטעון את חדר הטיול כרגע.", "Unable to load the trip room right now."));
    } finally { setLoading(false); }
  }, [token, t]);

  useEffect(() => { fetchSnapshot(currency); }, [currency, fetchSnapshot]);

  const mergeEvent = useCallback((ev: RoomActivityEvent) => {
    lastEventIsoRef.current = ev.created_at_iso;
    setSnapshot((prev) => {
      if (!prev || prev.activity_feed.some((e) => e.event_id === ev.event_id)) return prev;
      return { ...prev, activity_feed: [ev, ...prev.activity_feed].slice(0, 60) };
    });
    if (ev.event_type === "vote" || ev.event_type === "packing_toggle") fetchSnapshot(currency);
    if (ev.event_type === "room_revoked") setErrorMsg(t("קישור השיתוף בוטל על ידי מארגן הטיול.", "This room link was revoked by the organizer."));
  }, [currency, fetchSnapshot, t]);

  useEffect(() => {
    if (!token || errorMsg) return;
    let pollTimer: ReturnType<typeof setInterval> | null = null;
    const startPolling = () => {
      setMode("polling");
      if (pollTimer) return;
      pollTimer = setInterval(async () => {
        try {
          const qs = lastEventIsoRef.current ? `?since=${encodeURIComponent(lastEventIsoRef.current)}` : "";
          const res = await fetch(`${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}/feed${qs}`);
          if (res.status === 410) { setErrorMsg(t("קישור השיתוף בוטל.", "Share link was revoked.")); return; }
          if (res.ok) {
            const data = await res.json();
            if (Array.isArray(data.events) && data.events.length > 0) [...data.events].reverse().forEach(mergeEvent);
          }
        } catch {}
      }, 10000);
    };
    const es = new EventSource(`${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}/events`);
    es.addEventListener("connected", () => setMode("live"));
    es.onmessage = (msg) => {
      try { const ev = JSON.parse(msg.data) as RoomActivityEvent; if (ev?.event_id) mergeEvent(ev); } catch {}
    };
    es.onerror = () => { es.close(); startPolling(); };
    return () => { es.close(); if (pollTimer) clearInterval(pollTimer); };
  }, [token, errorMsg, mergeEvent, t]);

  const handleSaveGuest = (e: React.FormEvent) => {
    e.preventDefault();
    const clean = nameInput.trim();
    if (!clean) return;
    const id: GuestIdentity = { displayName: clean, guestId: guest?.guestId || `g_${Date.now().toString(36)}` };
    setGuest(id); try { localStorage.setItem(GUEST_STORAGE_KEY, JSON.stringify(id)); } catch {}
  };

  const handleVote = async (itemId: string, itemLabel: string, vote: 1 | -1) => {
    if (!guest) return;
    const res = await fetch(`${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}/vote`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ guest_name: guest.displayName, guest_id: guest.guestId, item_type: "day", item_id: itemId, item_label: itemLabel, vote }),
    });
    if (res.ok) { const d = await res.json(); if (d.event) mergeEvent(d.event); }
  };

  const handleTogglePacking = async (itemId: string, nextChecked: boolean) => {
    if (!guest) return;
    setPendingPackId(itemId);
    try {
      const res = await fetch(`${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}/packing/${encodeURIComponent(itemId)}`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ guest_name: guest.displayName, is_checked: nextChecked }),
      });
      if (res.ok) { const d = await res.json(); if (d.event) mergeEvent(d.event); }
    } finally { setPendingPackId(null); }
  };

  if (loading) return <main dir={dir} className="min-h-screen flex items-center justify-center p-6 text-slate-200">{t("טוען חדר טיול משותף...", "Loading live group trip room...")}</main>;
  if (errorMsg || !snapshot) return (
    <main dir={dir} className="min-h-screen flex items-center justify-center p-6">
      <div className="wanderlust-glass max-w-md w-full rounded-3xl border border-rose-400/30 p-6 text-center space-y-3">
        <AlertCircle className="w-8 h-8 text-rose-300 mx-auto" /><h1 className="text-lg font-bold text-white">{t("חדר הטיול אינו זמין", "Trip Room Unavailable")}</h1><p className="text-sm text-slate-300">{errorMsg}</p>
      </div>
    </main>
  );
  if (!guest) return (
    <main dir={dir} className="min-h-screen flex items-center justify-center p-6">
      <form onSubmit={handleSaveGuest} className="wanderlust-glass max-w-md w-full rounded-3xl border border-cyan-400/30 p-6 space-y-4">
        <Users className="w-8 h-8 text-cyan-300" /><h1 className="text-xl font-bold text-white">{snapshot.title}</h1>
        <p className="text-xs text-slate-300">{t("הצטרפו ללא הרשמה או סיסמה — הזינו את השם שיוצג לקבוצה בהצבעות ובציוד.", "Join without signup — enter the display name shown to your group.")}</p>
        <input value={nameInput} onChange={(e) => setNameInput(e.target.value)} placeholder={t("השם שלך (למשל: דני)", "Your name (e.g., Alex)")} className="w-full px-4 py-2.5 rounded-xl bg-slate-900/70 border border-white/15 text-white text-sm outline-none focus:border-cyan-400" required />
        <button type="submit" className="w-full py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-sm transition">{t("כניסה לחדר המשותף", "Enter Live Room")}</button>
      </form>
    </main>
  );

  const votesFor = (id: string) => snapshot.votes.filter((v) => v.item_id === id);
  return (
    <main dir={dir} className="min-h-screen max-w-6xl mx-auto px-4 py-6 sm:py-10 space-y-6">
      <header className="wanderlust-glass rounded-3xl border border-white/15 p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-xl sm:text-2xl font-extrabold text-white">{snapshot.title}</h1>
          <div className="flex flex-wrap items-center gap-3 text-xs text-slate-300">
            <span className="inline-flex items-center gap-1"><Users className="w-3.5 h-3.5 text-cyan-300" />{snapshot.travelers_count} {t("מטיילים", "travelers")}</span>
            {snapshot.start_date_display && <span className="inline-flex items-center gap-1" dir="ltr"><Calendar className="w-3.5 h-3.5 text-sky-300" />{snapshot.start_date_display}</span>}
            <span>{t("מחובר/ת כ:", "Joined as:")} <strong className="text-white">{guest.displayName}</strong> <button type="button" onClick={() => setGuest(null)} className="underline text-cyan-300 ms-1">{t("החלף", "Change")}</button></span>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-xl bg-slate-900/70 border border-white/15 p-1">
            {CURRENCIES.map((c) => <button key={c} type="button" onClick={() => setCurrency(c)} className={`px-2.5 py-1 rounded-lg text-xs font-bold transition ${currency === c ? "bg-cyan-500 text-slate-950" : "text-slate-300 hover:text-white"}`}>{c}</button>)}
          </div>
          <button type="button" onClick={toggleLocale} className="px-3 py-1.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-xs text-white font-medium">{t("EN", "עב")}</button>
          <button type="button" onClick={() => { navigator.clipboard.writeText(window.location.href); setCopied(true); setTimeout(() => setCopied(false), 1800); }} className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-400/35 text-xs text-emerald-200 font-semibold">
            {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}{t("העתק קישור", "Copy link")}
          </button>
        </div>
      </header>

      <section className="wanderlust-glass rounded-3xl border border-emerald-400/25 p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-emerald-500/20 border border-emerald-400/30 text-emerald-300"><Wallet className="w-5 h-5" /></div>
          <div><p className="text-xs text-slate-400">{t("חלוקה משוערת למשתתף", "Estimated split per traveler")}</p><p className="text-2xl font-extrabold text-emerald-300 tabular-nums" dir="ltr">{formatRoomMoney(snapshot.split_summary.per_person_average, currency)}</p></div>
        </div>
        <div className="text-xs text-slate-300 space-y-0.5 text-end">
          <p>{t("סה״כ קבוצתי:", "Group total:")} <strong className="text-white tabular-nums" dir="ltr">{formatRoomMoney(snapshot.split_summary.group_total, currency)}</strong></p>
          <p className="text-[11px] text-slate-400">{snapshot.split_summary.rooms_needed} {t("חדרים משוערים", "est. rooms")} · {snapshot.split_summary.rates_source === "frankfurter" ? t("שער חי", "Live FX") : t("שער גיבוי", "Fallback FX")}</p>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <section className="lg:col-span-1 wanderlust-glass rounded-3xl border border-white/15 p-4 sm:p-5 space-y-3">
          <h2 className="text-sm sm:text-base font-bold text-white">{t("מסלול והצבעות קבוצה", "Itinerary & Group Votes")}</h2>
          {snapshot.itinerary_days.length === 0 ? <p className="text-xs text-slate-400 py-4">{t("המסלול יוצג כאן ברגע שיסונכרן.", "Itinerary days will appear once synced.")}</p> : snapshot.itinerary_days.map((day) => {
            const id = `day_${day.day_number}`, up = votesFor(id).filter((v) => v.vote === 1).length, down = votesFor(id).filter((v) => v.vote === -1).length;
            return (
              <div key={id} className="p-3 rounded-2xl bg-white/5 border border-white/10 space-y-2">
                <div className="flex items-center justify-between gap-2 text-[11px] text-slate-400"><span className="font-semibold text-cyan-300">{t("יום", "Day")} {day.day_number}</span><span dir="ltr" className="tabular-nums">{day.date_formatted}</span></div>
                <p className="text-xs sm:text-sm font-semibold text-white">{day.title}</p>
                <div className="flex items-center gap-2">
                  <button type="button" onClick={() => handleVote(id, day.title, 1)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-400/30 text-xs text-emerald-200"><ThumbsUp className="w-3 h-3" />{up}</button>
                  <button type="button" onClick={() => handleVote(id, day.title, -1)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 border border-rose-400/30 text-xs text-rose-200"><ThumbsDown className="w-3 h-3" />{down}</button>
                </div>
              </div>
            );
          })}
        </section>
        <div className="lg:col-span-1"><SharedPackingList items={snapshot.packing_items} pendingItemId={pendingPackId} onToggle={handleTogglePacking} /></div>
        <div className="lg:col-span-1"><RoomActivityFeed events={snapshot.activity_feed} connectionMode={mode} /></div>
      </div>
    </main>
  );
}
