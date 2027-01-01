"use client";

import React from "react";
import { CalendarDays, CarFront, Lock, PhoneCall, Ticket, Trash2 } from "lucide-react";
import type { OfflineSurvivalPack } from "@/lib/validators/offlineVaultSchemas";

interface OfflineVaultSectionsProps {
  pack: OfflineSurvivalPack;
  isHe: boolean;
  t: (he: string, en: string) => string;
  onSelectTaxi: (index: number) => void;
  onClear: () => void;
}

export const OfflineVaultSections: React.FC<OfflineVaultSectionsProps> = ({
  pack,
  isHe,
  t,
  onSelectTaxi,
  onClear,
}) => (
  <div className="space-y-4">
    {/* Local-Script Taxi Cards */}
    <section className="space-y-2">
      <h3 className="text-xs font-bold uppercase tracking-wider text-ink-muted">
        {t("כרטיסי מונית בשפה מקומית", "Local-Script Taxi Cards")}
      </h3>
      <div className="grid grid-cols-1 gap-2">
        {pack.taxi_cards.map((card, i) => (
          <button
            key={card.id}
            type="button"
            onClick={() => onSelectTaxi(i)}
            className="p-3.5 rounded-2xl bg-elevated hover:bg-brand-soft border border-hairline text-start transition flex items-center justify-between gap-3"
          >
            <div className="min-w-0">
              <div className="text-xs font-bold">{isHe ? card.title_he : card.title_en}</div>
              <div
                dir={card.language_code === "ar" ? "rtl" : "ltr"}
                lang={card.language_code}
                className="text-sm font-semibold truncate"
              >
                {card.local_instruction}
              </div>
            </div>
            <CarFront className="w-5 h-5 text-brand shrink-0" />
          </button>
        ))}
      </div>
    </section>

    {/* SOS Quick-Dial */}
    <section className="p-3.5 rounded-2xl bg-rose-500/10 border border-rose-500/25 space-y-2">
      <h3 className="text-xs font-bold flex items-center gap-1.5 text-rose-700 dark:text-rose-300">
        <PhoneCall className="w-3.5 h-3.5" />
        {t("חירום ושגרירות", "SOS & Embassy")} (
        {isHe ? pack.emergency_contacts.country_name_he : pack.emergency_contacts.country_name_en})
      </h3>
      <div className="grid grid-cols-3 gap-2 text-center">
        {[
          { label: t("משטרה", "Police"), num: pack.emergency_contacts.police },
          { label: t("אמבולנס", "Medical"), num: pack.emergency_contacts.ambulance },
          { label: t("שגרירות", "Embassy"), num: pack.emergency_contacts.israeli_embassy_phone },
        ].map((item) => (
          <a
            key={item.label}
            href={`tel:${item.num}`}
            className="p-2 rounded-xl bg-surface border border-hairline hover:border-rose-400 text-[11px] font-bold"
          >
            <div className="text-ink-muted font-normal">{item.label}</div>
            <div dir="ltr" className="tabular-nums truncate">{item.num}</div>
          </a>
        ))}
      </div>
      {pack.emergency_contacts.chabad_info && (
        <p className="text-[11px] text-ink-muted" dir="ltr">{pack.emergency_contacts.chabad_info}</p>
      )}
    </section>

    {/* Booking References */}
    {pack.booking_refs.length > 0 && (
      <section className="p-3.5 rounded-2xl bg-elevated border border-hairline space-y-2">
        <h3 className="text-xs font-bold flex items-center gap-1.5">
          <Ticket className="w-3.5 h-3.5 text-brand" />
          {t("קודי אישור הזמנה", "Booking Confirmations")}
        </h3>
        {pack.booking_refs.map((ref, i) => (
          <div key={`${ref.confirmation_code}-${i}`} className="flex items-center justify-between text-xs gap-2 border-t border-hairline/60 pt-1.5">
            <span className="text-ink-muted truncate">{isHe ? ref.label_he : ref.label_en}</span>
            <code dir="ltr" className="font-mono font-bold tabular-nums">{ref.confirmation_code}</code>
          </div>
        ))}
      </section>
    )}

    {/* Currency Cheat Sheet */}
    <section className="p-3.5 rounded-2xl bg-elevated border border-hairline space-y-2">
      <h3 className="text-xs font-bold">
        {t("טבלת המרה מהירה", "Quick Currency Sheet")} ({pack.local_currency})
      </h3>
      <div dir="ltr" className="grid grid-cols-4 text-[10px] text-ink-muted font-bold px-1">
        <span>{pack.local_currency}</span><span>₪ ILS</span><span>$ USD</span><span>€ EUR</span>
      </div>
      {pack.currency_cheat_sheet.map((row) => (
        <div key={row.local_amount} dir="ltr" className="grid grid-cols-4 text-xs tabular-nums px-1 py-1 border-t border-hairline/60">
          <span className="font-bold">{row.local_symbol}{row.local_amount.toLocaleString()}</span>
          <span>₪{row.ils_value.toFixed(0)}</span>
          <span>${row.usd_value.toFixed(0)}</span>
          <span>€{row.eur_value.toFixed(0)}</span>
        </div>
      ))}
    </section>

    {/* Compact Itinerary Days */}
    {pack.itinerary_days.length > 0 && (
      <section className="p-3.5 rounded-2xl bg-elevated border border-hairline space-y-1.5">
        <h3 className="text-xs font-bold flex items-center gap-1.5">
          <CalendarDays className="w-3.5 h-3.5 text-brand" />
          {t("תקציר ימים (אופליין)", "Offline Day Summary")}
        </h3>
        {pack.itinerary_days.slice(0, 10).map((d) => (
          <div key={d.day_number} className="text-xs flex items-start justify-between gap-2 border-t border-hairline/60 pt-1.5">
            <span className="font-medium">{d.day_number}. {d.title}</span>
            <span dir="ltr" className="text-[10px] text-ink-muted font-mono tabular-nums shrink-0">{d.date_formatted}</span>
          </div>
        ))}
      </section>
    )}

    {/* Integrity & Privacy Footer */}
    <div className="text-[11px] text-ink-muted space-y-1.5 pt-2 border-t border-hairline">
      <div className="flex items-center gap-1">
        <Lock className="w-3 h-3 shrink-0" />
        <span>{isHe ? pack.privacy_notice_he : pack.privacy_notice_en}</span>
      </div>
      <div className="flex items-center justify-between font-mono text-[10px]" dir="ltr">
        <span className="tabular-nums">
          SHA-256: {pack.sha256_checksum.slice(0, 12)}… ({(pack.payload_bytes / 1024).toFixed(1)} KB)
        </span>
        <button type="button" onClick={onClear} className="text-rose-600 inline-flex items-center gap-1 font-sans">
          <Trash2 className="w-3 h-3" />{t("מחק", "Clear")}
        </button>
      </div>
    </div>
  </div>
);
