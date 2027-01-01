"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  Mountain,
  Plane,
  Hotel,
  CalendarCheck,
  Wallet,
  Users,
  Camera,
  MessageCircle,
  ShieldCheck,
  Sparkles,
  ArrowLeft,
  ArrowRight,
} from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import { HotelTwinCard } from "@/components/track-h/HotelTwinCard";

const FEATURES = [
  {
    icon: Plane,
    heTitle: "36 סוכני AI מתמחים",
    enTitle: "36 Specialized AI Agents",
    heDesc: "חיפוש טיסות ומלונות, בדיקת ויזות, תקציב וחדרי קבוצות — כל סוכן עם אחריות אחת, מתואמים על ידי מנהל מסלול.",
    enDesc: "Flight & hotel search, visa compliance, budgeting, and group rooms — each agent with a focused role, coordinated by the lead planner.",
  },
  {
    icon: MessageCircle,
    heTitle: "בוט טלגרם רב-לשוני",
    enTitle: "Multilingual Telegram Bot",
    heDesc: "חיפוש חופשה מהצ'אט, מתרגם קולי חי ב-10 שפות ושליחת חבילת הנסיעה למייל בלחיצה אחת.",
    enDesc: "Search trips from chat, use live voice translation in 10 languages, and send trip packages to email in one tap.",
  },
  {
    icon: Camera,
    heTitle: "סורק קבלות ותפריטים",
    enTitle: "Receipt & Menu Scanner",
    heDesc: "מצלמים קבלה — ההוצאה נכנסת אוטומטית לחדר הקבוצתי ומתחלקת בין החברים.",
    enDesc: "Snap a receipt — expenses are logged automatically into the group room and split among travelers.",
  },
  {
    icon: CalendarCheck,
    heTitle: "מסלול יום־אחר־יום",
    enTitle: "Day-by-Day Itinerary",
    heDesc: "תכנון עם היגיון גיאוגרפי, אטרקציות, מסעדות כשרות וזמני מנוחה — בעברית RTL ובאנגלית LTR.",
    enDesc: "Geographically smart routes with attractions, kosher dining, and rest windows — in both Hebrew RTL and English LTR.",
  },
];

const SAMPLE_DAYS = [
  {
    heDay: "יום 1",
    enDay: "Day 1",
    heTitle: "נחיתה בבודפשט",
    enTitle: "Arrival in Budapest",
    heDesc: "טיסה ישירה מנתב\"ג, מלון במרכז, סיור ערב בבניין הפרלמנט המואר.",
    enDesc: "Direct flight from TLV, central hotel check-in, and an evening stroll past the lit Parliament.",
  },
  {
    heDay: "יום 2",
    enDay: "Day 2",
    heTitle: "מרחצאות סצ'ני",
    enTitle: "Széchenyi Thermal Baths",
    heDesc: "בוקר במרחצאות, צהריים בשוק המקורה, שייט שקיעה על הדנובה.",
    enDesc: "Morning at the thermal baths, lunch at the Great Market Hall, sunset cruise on the Danube.",
  },
  {
    heDay: "יום 3",
    enDay: "Day 3",
    heTitle: "גבעת המצודה",
    enTitle: "Castle Hill",
    heDesc: "טירת בודה, כנסיית מתיאש, קפה וקיורטוש מול הנוף.",
    enDesc: "Buda Castle, Matthias Church, coffee and chimney cake overlooking the river.",
  },
];

export default function DemoPage() {
  const { locale, dir, t } = useLocale();
  const [hotelName, setHotelName] = useState("Hotel Eden");
  const [city, setCity] = useState("Rome");
  const [checkIn, setCheckIn] = useState("2027-07-15");
  const checkInDdMmYyyy = (() => { const [y, m, d] = checkIn.split("-"); return d && m && y ? `${d}/${m}/${y}` : undefined; })();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;

  return (
    <div className="min-h-[100dvh] bg-canvas text-ink font-sans" dir={dir}>
      <div className="max-w-[960px] mx-auto px-4 sm:px-6 py-8 sm:py-12">
        <div className="flex items-center justify-between mb-10">
          <span className="inline-flex items-center gap-2.5">
            <span className="p-2 rounded-xl bg-brand text-white dark:text-slate-950">
              <Mountain className="w-5 h-5" />
            </span>
            <span className="font-serif font-bold text-xl tracking-wide">
              WANDERLUST <span className="text-brand text-[11px] font-sans font-bold px-1.5 py-0.5 rounded-md bg-brand-soft border border-brand/20">AI</span>
            </span>
          </span>
          <span className="text-[11px] font-bold px-3 py-1.5 rounded-full bg-brand-soft border border-brand/25 text-brand">
            {t("מצב דמו — בלי התחברות", "Demo mode — no login required")}
          </span>
        </div>

        <h1 className="font-serif text-3xl sm:text-5xl font-bold leading-tight mb-4">
          {t("36 סוכני AI. מערכת נסיעות אחת.", "36 AI Agents. One Travel System.")}
        </h1>
        <p className="text-sm sm:text-base text-ink-muted leading-relaxed max-w-2xl mb-10">
          {t(
            "מתכנן טיולים מבוסס Multi-Agent: סוכנים מתמחים בונים מסלול מלא — טיסות, מלונות, תקציב, ויזות וחוויות — בעברית ובאנגלית, עם 16 כלי MCP ושער A2A בין סוכנים.",
            "Multi-agent travel planner: specialized agents build a complete itinerary — flights, hotels, budget, visas, and experiences — with 16 MCP tools and an A2A gateway."
          )}
        </p>

        <div className="grid sm:grid-cols-2 gap-4 mb-10">
          {FEATURES.map((f) => (
            <div key={f.enTitle} className="bg-surface border border-hairline rounded-3xl p-5">
              <f.icon className="w-6 h-6 text-brand mb-3" />
              <h2 className="font-bold text-base mb-1.5">{t(f.heTitle, f.enTitle)}</h2>
              <p className="text-xs text-ink-muted leading-relaxed">{t(f.heDesc, f.enDesc)}</p>
            </div>
          ))}
        </div>

        <div className="bg-surface border border-hairline rounded-3xl p-5 sm:p-7 mb-10">
          <h2 className="font-serif font-bold text-xl mb-1 flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-brand" />
            {t("מסלול לדוגמה — בודפשט, 3 ימים", "Sample Itinerary — Budapest, 3 Days")}
          </h2>
          <p className="text-xs text-ink-muted mb-5">
            {t("כך נראה פלט של מערכת הסוכנים, לקריאה בלבד.", "A read-only preview of the multi-agent planner output.")}
          </p>
          <div className="space-y-3">
            {SAMPLE_DAYS.map((d) => (
              <div key={d.enDay} className="flex gap-4 items-start bg-elevated border border-hairline rounded-2xl p-4">
                <span className="shrink-0 text-[11px] font-bold px-2.5 py-1 rounded-full bg-brand text-white dark:text-slate-950">
                  {t(d.heDay, d.enDay)}
                </span>
                <span>
                  <span className="block font-bold text-sm">{t(d.heTitle, d.enTitle)}</span>
                  <span className="block text-xs text-ink-muted leading-relaxed mt-0.5">{t(d.heDesc, d.enDesc)}</span>
                </span>
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-4 mt-5 text-xs text-ink-muted">
            <span className="inline-flex items-center gap-1.5"><Hotel className="w-4 h-4 text-brand" /> {t("מלון מרכזי, ביקורות 9+", "Central hotel, 9+ reviews")}</span>
            <span className="inline-flex items-center gap-1.5"><Wallet className="w-4 h-4 text-brand" /> {t("תקציב משוער: ₪2,400 לאדם", "Est. budget: ₪2,400 / person")}</span>
            <span className="inline-flex items-center gap-1.5"><Users className="w-4 h-4 text-brand" /> {t("חדר קבוצתי לחלוקת הוצאות", "Group room expense split")}</span>
            <span className="inline-flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-brand" /> {t("בדיקת ויזה אוטומטית", "Automated visa check")}</span>
          </div>
        </div>

        <div className="mb-10 space-y-4">
          <div>
            <h2 className="font-serif font-bold text-xl mb-1">{t("תאום 3D למלון — נסו עכשיו", "Hotel 3D Twin — Try It Now")}</h2>
            <p className="text-xs text-ink-muted">{t("הזינו מלון, עיר ותאריך, ולחצו נתח סביבת מלון. תקבלו שמש, רעש, נגישות וסרטון 3D.", "Enter a hotel, city and date, then analyze to get sun, noise, walkability and a 3D video.")}</p>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            <label className="text-xs font-bold space-y-1 block">{t("שם המלון", "Hotel name")}
              <input value={hotelName} onChange={(e) => setHotelName(e.target.value)} className="w-full min-h-[44px] px-3 rounded-xl border border-hairline bg-surface text-sm font-normal" />
            </label>
            <label className="text-xs font-bold space-y-1 block">{t("עיר", "City")}
              <input value={city} onChange={(e) => setCity(e.target.value)} className="w-full min-h-[44px] px-3 rounded-xl border border-hairline bg-surface text-sm font-normal" />
            </label>
            <label className="text-xs font-bold space-y-1 block">{t("תאריך צ׳ק־אין", "Check-in date")}
              <input type="date" value={checkIn} onChange={(e) => setCheckIn(e.target.value)} className="w-full min-h-[44px] px-3 rounded-xl border border-hairline bg-surface text-sm font-normal" />
            </label>
          </div>
          <HotelTwinCard key={`${hotelName}|${city}|${checkInDdMmYyyy}`} hotelName={hotelName.trim() || "Hotel Eden"} city={city.trim() || "Rome"} checkInDate={checkInDdMmYyyy} dir={dir} />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Link
            href="/login"
            className="inline-flex items-center gap-2 min-h-[48px] px-6 py-3.5 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-sm transition shadow-md"
          >
            <span>{t("צור חשבון ותכנן את הטיול שלך", "Create an account & plan your trip")}</span>
            <DirArrow className="w-4 h-4" />
          </Link>
          <a
            href="https://github.com/IDAN2468D/wanderlust-voyage-ai"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 min-h-[48px] px-6 py-3.5 rounded-2xl border border-hairline-strong bg-surface hover:bg-elevated font-bold text-sm transition"
          >
            {t("הקוד בגיטהאב", "View on GitHub")}
          </a>
        </div>

        <p className="mt-10 text-[11px] text-ink-subtle">
          {t("Wanderlust Voyage AI © 2026 — נבנה בגלוי על ידי Idan Kazam", "Wanderlust Voyage AI © 2026 — built in the open by Idan Kazam")}
        </p>
      </div>
    </div>
  );
}
