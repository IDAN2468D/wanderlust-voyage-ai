"use client";
import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertCircle,
  Calendar,
  Check,
  Copy,
  Home,
  ThumbsDown,
  ThumbsUp,
  Users,
  Wallet,
} from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { getApiBaseUrl } from "@/utils/apiConfig";
import ThemeToggle from "@/components/ui-v6/ThemeToggle";
import { RoomActivityFeed } from "@/components/track-h/RoomActivityFeed";
import { SharedPackingList } from "@/components/track-h/SharedPackingList";
import {
  formatRoomMoney,
  RoomSnapshotResponseSchema,
  type RoomActivityEvent,
  type RoomCurrency,
  type RoomSnapshotResponse,
} from "@/lib/validators/groupRoomSchemas";

const GUEST_STORAGE_KEY = "wanderlust_room_guest_v1";
const CURRENCIES: RoomCurrency[] = ["ILS", "USD", "EUR"];
interface GuestIdentity {
  displayName: string;
  guestId: string;
}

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
      if (parsed?.displayName) {
        setGuest(parsed);
        setNameInput(parsed.displayName);
      }
    } catch {}
  }, []);

  const fetchSnapshot = useCallback(
    async (curr: RoomCurrency) => {
      if (!token) return;
      try {
        const res = await fetch(`${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}?currency=${curr}`);
        if (res.status === 410 || res.status === 404) {
          setErrorMsg(
            t("קישור השיתוף בוטל, פג תוקפו או לא קיים.", "This share link was revoked, expired, or does not exist.")
          );
          setSnapshot(null);
          return;
        }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const parsed = RoomSnapshotResponseSchema.parse(await res.json());
        setSnapshot(parsed);
        setErrorMsg(null);
        if (parsed.activity_feed[0]) lastEventIsoRef.current = parsed.activity_feed[0].created_at_iso;
      } catch {
        setErrorMsg(t("לא ניתן לטעון את חדר הטיול כרגע.", "Unable to load the trip room right now."));
      } finally {
        setLoading(false);
      }
    },
    [token, t]
  );

  useEffect(() => {
    fetchSnapshot(currency);
  }, [currency, fetchSnapshot]);

  const mergeEvent = useCallback(
    (ev: RoomActivityEvent) => {
      lastEventIsoRef.current = ev.created_at_iso;
      setSnapshot((prev) => {
        if (!prev || prev.activity_feed.some((e) => e.event_id === ev.event_id)) return prev;
        return { ...prev, activity_feed: [ev, ...prev.activity_feed].slice(0, 60) };
      });
      if (ev.event_type === "vote" || ev.event_type === "packing_toggle") fetchSnapshot(currency);
      if (ev.event_type === "room_revoked") {
        setErrorMsg(t("קישור השיתוף בוטל על ידי מארגן הטיול.", "This room link was revoked by the organizer."));
      }
    },
    [currency, fetchSnapshot, t]
  );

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
          if (res.status === 410) {
            setErrorMsg(t("קישור השיתוף בוטל.", "Share link was revoked."));
            return;
          }
          if (res.ok) {
            const data = await res.json();
            if (Array.isArray(data.events) && data.events.length > 0) {
              [...data.events].reverse().forEach(mergeEvent);
            }
          }
        } catch {}
      }, 10000);
    };
    const es = new EventSource(`${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}/events`);
    es.addEventListener("connected", () => setMode("live"));
    es.onmessage = (msg) => {
      try {
        const ev = JSON.parse(msg.data) as RoomActivityEvent;
        if (ev?.event_id) mergeEvent(ev);
      } catch {}
    };
    es.onerror = () => {
      es.close();
      startPolling();
    };
    return () => {
      es.close();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [token, errorMsg, mergeEvent, t]);

  const handleSaveGuest = (e: React.FormEvent) => {
    e.preventDefault();
    const clean = nameInput.trim();
    if (!clean) return;
    const id: GuestIdentity = { displayName: clean, guestId: guest?.guestId || `g_${Date.now().toString(36)}` };
    setGuest(id);
    try {
      localStorage.setItem(GUEST_STORAGE_KEY, JSON.stringify(id));
    } catch {}
  };

  const handleVote = async (itemId: string, itemLabel: string, vote: 1 | -1) => {
    if (!guest) return;
    const res = await fetch(`${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}/vote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        guest_name: guest.displayName,
        guest_id: guest.guestId,
        item_type: "day",
        item_id: itemId,
        item_label: itemLabel,
        vote,
      }),
    });
    if (res.ok) {
      const d = await res.json();
      if (d.event) mergeEvent(d.event);
    }
  };

  const handleTogglePacking = async (itemId: string, nextChecked: boolean) => {
    if (!guest) return;
    setPendingPackId(itemId);
    try {
      const res = await fetch(
        `${getApiBaseUrl()}/api/v1/rooms/${encodeURIComponent(token)}/packing/${encodeURIComponent(itemId)}`,
        {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ guest_name: guest.displayName, is_checked: nextChecked }),
        }
      );
      if (res.ok) {
        const d = await res.json();
        if (d.event) mergeEvent(d.event);
      }
    } finally {
      setPendingPackId(null);
    }
  };

  if (loading) {
    return (
      <main
        dir={dir}
        className="min-h-[100dvh] bg-canvas text-ink flex flex-col items-center justify-center p-6 gap-3"
      >
        <div className="w-8 h-8 rounded-full border-2 border-brand border-t-transparent animate-spin" />
        <p className="text-sm text-ink-muted font-medium">
          {t("טוען חדר טיול משותף...", "Loading live group trip room...")}
        </p>
      </main>
    );
  }

  if (errorMsg || !snapshot) {
    return (
      <main dir={dir} className="min-h-[100dvh] bg-canvas text-ink flex flex-col items-center justify-center p-4 sm:p-6">
        <div className="absolute top-4 end-4">
          <ThemeToggle />
        </div>
        <div className="editorial-card max-w-md w-full rounded-3xl border border-rose-500/30 p-6 sm:p-8 text-center space-y-4">
          <div className="w-12 h-12 rounded-2xl bg-rose-500/10 text-rose-700 dark:text-rose-300 flex items-center justify-center mx-auto">
            <AlertCircle className="w-6 h-6" />
          </div>
          <h1 className="font-serif text-xl font-bold text-ink">
            {t("חדר הטיול אינו זמין", "Trip Room Unavailable")}
          </h1>
          <p className="text-sm text-ink-muted leading-relaxed">{errorMsg}</p>
          <Link
            href="/"
            className="inline-flex items-center justify-center gap-2 min-h-[44px] px-5 py-2.5 rounded-full bg-elevated hover:bg-brand-soft border border-hairline text-xs font-semibold text-ink transition"
          >
            <Home className="w-4 h-4 text-brand" />
            <span>{t("חזרה לדף הבית", "Back to Home")}</span>
          </Link>
        </div>
      </main>
    );
  }

  if (!guest) {
    return (
      <main dir={dir} className="min-h-[100dvh] bg-canvas text-ink flex flex-col items-center justify-center p-4 sm:p-6 relative">
        <div className="w-full max-w-md flex items-center justify-between mb-4">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-full editorial-pill text-xs font-semibold text-ink hover:border-hairline-strong transition"
          >
            <Home className="w-3.5 h-3.5 text-brand" />
            <span>{t("דף הבית", "Home")}</span>
          </Link>
          <ThemeToggle />
        </div>
        <form
          onSubmit={handleSaveGuest}
          className="editorial-card max-w-md w-full rounded-3xl border border-hairline p-6 sm:p-8 space-y-5 text-start"
        >
          <div className="w-12 h-12 rounded-2xl bg-brand-soft text-brand flex items-center justify-center">
            <Users className="w-6 h-6" />
          </div>
          <div className="space-y-1.5">
            <h1 className="font-serif text-2xl font-bold text-ink">{snapshot.title}</h1>
            <p className="text-xs sm:text-sm text-ink-muted leading-relaxed">
              {t(
                "הצטרפו ללא הרשמה או סיסמה — הזינו את השם שיוצג לקבוצה בהצבעות ובציוד.",
                "Join without signup — enter the display name shown to your group."
              )}
            </p>
          </div>
          <div className="space-y-2">
            <label htmlFor="guest-name-input" className="block text-xs font-semibold text-ink-muted">
              {t("שם לתצוגה בקבוצה", "Display name")}
            </label>
            <input
              id="guest-name-input"
              value={nameInput}
              onChange={(e) => setNameInput(e.target.value)}
              placeholder={t("השם שלך (למשל: דני)", "Your name (e.g., Alex)")}
              className="w-full min-h-[44px] px-4 py-2.5 rounded-xl bg-elevated border border-hairline text-ink placeholder:text-ink-subtle text-sm outline-none focus:border-brand focus:bg-surface transition"
              required
            />
          </div>
          <button
            type="submit"
            className="editorial-btn-primary w-full min-h-[44px] py-3 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-sm transition cursor-pointer"
          >
            {t("כניסה לחדר המשותף", "Enter Live Room")}
          </button>
        </form>
      </main>
    );
  }

  const votesFor = (id: string) => snapshot.votes.filter((v) => v.item_id === id);

  return (
    <div dir={dir} className="min-h-[100dvh] bg-canvas text-ink pb-20 sm:pb-12 overflow-x-clip">
      <main className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-10 space-y-6">
        {/* Top utility navigation bar */}
        <div className="flex items-center justify-between gap-3">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-full editorial-pill text-xs font-semibold text-ink hover:border-hairline-strong transition"
          >
            <Home className="w-3.5 h-3.5 text-brand" />
            <span>{t("Wanderlust AI", "Wanderlust AI")}</span>
          </Link>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleLocale}
              className="min-h-[44px] min-w-[44px] px-3.5 rounded-full bg-surface hover:bg-elevated border border-hairline text-xs text-ink font-semibold transition cursor-pointer"
            >
              {t("EN", "עב")}
            </button>
            <ThemeToggle />
          </div>
        </div>

        {/* Room Editorial Header */}
        <header className="editorial-card rounded-3xl p-5 sm:p-7 flex flex-col lg:flex-row lg:items-center justify-between gap-5">
          <div className="space-y-2 text-start">
            <span className="editorial-pill inline-flex items-center gap-1.5 text-[11px] font-semibold text-brand bg-brand-soft border border-brand/20 px-3 py-1 rounded-full">
              <span
                className={`w-2 h-2 rounded-full ${
                  mode === "live" ? "bg-emerald-500 animate-pulse" : "bg-amber-500"
                }`}
              />
              <span>
                {mode === "live"
                  ? t("סנכרון חי בזמן אמת", "Live Sync Active")
                  : mode === "polling"
                  ? t("מתעדכן אוטומטית", "Auto-refreshing")
                  : t("מתחבר...", "Connecting...")}
              </span>
            </span>
            <h1 className="font-serif text-2xl sm:text-3xl font-bold text-ink tracking-tight">
              {snapshot.title}
            </h1>
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-ink-muted">
              <span className="inline-flex items-center gap-1.5">
                <Users className="w-3.5 h-3.5 text-brand" />
                <span className="tabular-nums">{snapshot.travelers_count}</span> {t("מטיילים", "travelers")}
              </span>
              {snapshot.start_date_display && (
                <span className="inline-flex items-center gap-1.5 tabular-nums" dir="ltr">
                  <Calendar className="w-3.5 h-3.5 text-brand" />
                  {snapshot.start_date_display}
                </span>
              )}
              <span>
                {t("מחובר/ת כ:", "Joined as:")}{" "}
                <strong className="text-ink font-semibold">{guest.displayName}</strong>{" "}
                <button
                  type="button"
                  onClick={() => setGuest(null)}
                  className="underline text-brand hover:text-brand-hover ms-1 font-medium cursor-pointer"
                >
                  {t("החלף", "Change")}
                </button>
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="snap-strip flex items-center rounded-2xl bg-elevated border border-hairline p-1 gap-1">
              {CURRENCIES.map((c) => (
                <button
                  key={c}
                  type="button"
                  dir="ltr"
                  onClick={() => setCurrency(c)}
                  className={`min-h-[38px] px-3.5 rounded-xl text-xs font-bold tabular-nums transition cursor-pointer ${
                    currency === c
                      ? "bg-brand text-white dark:text-slate-950 shadow-sm"
                      : "text-ink-muted hover:text-ink"
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={() => {
                navigator.clipboard.writeText(window.location.href);
                setCopied(true);
                setTimeout(() => setCopied(false), 1800);
              }}
              className="inline-flex items-center justify-center gap-1.5 min-h-[44px] px-4 rounded-2xl bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-600/25 text-xs text-emerald-800 dark:text-emerald-300 font-semibold transition cursor-pointer"
            >
              {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
              <span>{copied ? t("הקישור הועתק", "Copied!") : t("העתק קישור", "Copy link")}</span>
            </button>
          </div>
        </header>

        {/* Budget Split Summary Banner */}
        <section className="editorial-card rounded-3xl p-5 sm:p-6 border border-emerald-600/20 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="p-3 rounded-2xl bg-emerald-500/10 border border-emerald-600/25 text-emerald-700 dark:text-emerald-300 shrink-0">
              <Wallet className="w-5 h-5" />
            </div>
            <div className="text-start">
              <p className="text-xs font-medium text-ink-muted">
                {t("חלוקה משוערת למשתתף", "Estimated split per traveler")}
              </p>
              <p
                className="text-2xl sm:text-3xl font-bold text-emerald-700 dark:text-emerald-300 tabular-nums"
                dir="ltr"
              >
                {formatRoomMoney(snapshot.split_summary.per_person_average, currency)}
              </p>
            </div>
          </div>
          <div className="text-xs text-ink-muted space-y-1 text-start sm:text-end pt-3 sm:pt-0 border-t sm:border-t-0 border-hairline">
            <p>
              {t("סה״כ קבוצתי:", "Group total:")}{" "}
              <strong className="text-ink font-bold tabular-nums" dir="ltr">
                {formatRoomMoney(snapshot.split_summary.group_total, currency)}
              </strong>
            </p>
            <p className="text-[11px] text-ink-subtle">
              <span className="tabular-nums">{snapshot.split_summary.rooms_needed}</span>{" "}
              {t("חדרים משוערים", "est. rooms")} ·{" "}
              {snapshot.split_summary.rates_source === "frankfurter"
                ? t("שער חי", "Live FX")
                : t("שער גיבוי", "Fallback FX")}
            </p>
          </div>
        </section>

        {/* 3-Column Collaboration Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <section className="lg:col-span-1 editorial-card rounded-3xl p-4 sm:p-6 space-y-3.5 text-start">
            <h2 className="font-serif text-lg font-bold text-ink">
              {t("מסלול והצבעות קבוצה", "Itinerary & Group Votes")}
            </h2>
            {snapshot.itinerary_days.length === 0 ? (
              <p className="text-xs text-ink-muted py-6 text-center bg-elevated rounded-2xl border border-hairline">
                {t("המסלול יוצג כאן ברגע שיסונכרן.", "Itinerary days will appear once synced.")}
              </p>
            ) : (
              snapshot.itinerary_days.map((day) => {
                const id = `day_${day.day_number}`;
                const up = votesFor(id).filter((v) => v.vote === 1).length;
                const down = votesFor(id).filter((v) => v.vote === -1).length;
                return (
                  <div
                    key={id}
                    className="p-3.5 sm:p-4 rounded-2xl bg-elevated border border-hairline space-y-2.5"
                  >
                    <div className="flex items-center justify-between gap-2 text-[11px]">
                      <span className="font-bold text-brand">
                        {t("יום", "Day")} {day.day_number}
                      </span>
                      <span dir="ltr" className="text-ink-subtle tabular-nums">
                        {day.date_formatted}
                      </span>
                    </div>
                    <p className="text-sm font-semibold text-ink leading-snug">{day.title}</p>
                    <div className="flex items-center gap-2 pt-0.5">
                      <button
                        type="button"
                        onClick={() => handleVote(id, day.title, 1)}
                        className="inline-flex items-center justify-center gap-1.5 min-h-[40px] min-w-[56px] px-3 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-600/25 text-xs font-semibold text-emerald-800 dark:text-emerald-300 tabular-nums transition cursor-pointer"
                      >
                        <ThumbsUp className="w-3.5 h-3.5" />
                        <span>{up}</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleVote(id, day.title, -1)}
                        className="inline-flex items-center justify-center gap-1.5 min-h-[40px] min-w-[56px] px-3 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 border border-rose-600/25 text-xs font-semibold text-rose-800 dark:text-rose-300 tabular-nums transition cursor-pointer"
                      >
                        <ThumbsDown className="w-3.5 h-3.5" />
                        <span>{down}</span>
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </section>

          <div className="lg:col-span-1">
            <SharedPackingList
              items={snapshot.packing_items}
              pendingItemId={pendingPackId}
              onToggle={handleTogglePacking}
            />
          </div>

          <div className="lg:col-span-1">
            <RoomActivityFeed events={snapshot.activity_feed} connectionMode={mode} />
          </div>
        </div>
      </main>
    </div>
  );
}
