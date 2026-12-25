"use client";

import React from "react";
import { Activity, CheckSquare, Radio, ShieldOff, ThumbsUp, Users, RefreshCw } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import type { RoomActivityEvent } from "@/lib/validators/groupRoomSchemas";

interface RoomActivityFeedProps {
  events: RoomActivityEvent[];
  connectionMode: "live" | "polling" | "connecting";
}

function getEventIcon(eventType: string) {
  switch (eventType) {
    case "vote":
      return <ThumbsUp className="w-3.5 h-3.5 text-cyan-300" />;
    case "packing_toggle":
      return <CheckSquare className="w-3.5 h-3.5 text-emerald-300" />;
    case "room_created":
      return <Users className="w-3.5 h-3.5 text-violet-300" />;
    case "room_revoked":
      return <ShieldOff className="w-3.5 h-3.5 text-rose-300" />;
    default:
      return <Activity className="w-3.5 h-3.5 text-sky-300" />;
  }
}

export const RoomActivityFeed: React.FC<RoomActivityFeedProps> = ({
  events,
  connectionMode,
}) => {
  const { dir, t } = useLocale();

  const statusBadge =
    connectionMode === "live"
      ? {
          cls: "bg-emerald-500/15 border-emerald-400/35 text-emerald-300",
          icon: <Radio className="w-3 h-3 animate-pulse" />,
          label: t("שידור חי (SSE)", "Live (SSE)"),
        }
      : connectionMode === "polling"
        ? {
            cls: "bg-amber-500/15 border-amber-400/35 text-amber-200",
            icon: <RefreshCw className="w-3 h-3 animate-spin" />,
            label: t("סנכרון אוטומטי", "Auto-sync"),
          }
        : {
            cls: "bg-white/10 border-white/20 text-slate-300",
            icon: <Radio className="w-3 h-3" />,
            label: t("מתחבר...", "Connecting..."),
          };

  return (
    <section
      dir={dir}
      className="wanderlust-glass rounded-3xl border border-white/15 p-4 sm:p-5 space-y-4"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <div className="p-2 rounded-xl bg-sky-500/15 border border-sky-400/30 text-sky-300">
            <Activity className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm sm:text-base font-bold text-white">
              {t("יומן פעילות חי", "Live Activity Feed")}
            </h2>
            <p className="text-[11px] text-slate-400">
              {t("מי שינה מה ומתי בחדר המשותף", "Who changed what and when")}
            </p>
          </div>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-semibold ${statusBadge.cls}`}
        >
          {statusBadge.icon}
          <span>{statusBadge.label}</span>
        </span>
      </div>

      {events.length === 0 ? (
        <p className="text-xs text-slate-400 py-6 text-center rounded-2xl bg-white/5 border border-white/10">
          {t("עדיין אין פעילות בחדר. הצביעו או סמנו פריט ציוד כדי להתחיל.", "No activity yet. Vote or check off a packing item to start.")}
        </p>
      ) : (
        <ul className="space-y-2.5 max-h-[420px] overflow-y-auto pe-1">
          {events.map((event) => (
            <li
              key={event.event_id}
              className="flex items-start gap-3 p-3 rounded-2xl bg-white/5 border border-white/10 hover:bg-white/[0.08] transition"
            >
              <div className="mt-0.5 p-1.5 rounded-lg bg-slate-900/70 border border-white/10 shrink-0">
                {getEventIcon(event.event_type)}
              </div>
              <div className="min-w-0 flex-1 space-y-1">
                <p className="text-xs sm:text-sm text-slate-100 leading-relaxed break-words">
                  {event.summary}
                </p>
                <div className="flex flex-wrap items-center gap-2 text-[10px] text-slate-400">
                  <span className="px-2 py-0.5 rounded-full bg-white/10 text-slate-200 font-medium">
                    {event.actor_name}
                  </span>
                  <span dir="ltr" className="tabular-nums">
                    {event.created_at_display}
                  </span>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
};
