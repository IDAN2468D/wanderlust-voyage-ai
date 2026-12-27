"use client";

import React from "react";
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
} from "lucide-react";

const FEATURES = [
  {
    icon: Plane,
    title: "36 סוכני AI מתמחים",
    desc: "חיפוש טיסות ומלונות, בדיקת ויזות, תקציב וחדרי קבוצות — כל סוכן עם אחריות אחת, מתואמים על ידי מנהל מסלול.",
  },
  {
    icon: MessageCircle,
    title: "בוט טלגרם בעברית",
    desc: "חיפוש חופשה מהצ'אט, כרטיסי RTL ושליחת חבילת הנסיעה למייל בלחיצה אחת.",
  },
  {
    icon: Camera,
    title: "סורק קבלות ותפריטים",
    desc: "מצלמים קבלה — ההוצאה נכנסת אוטומטית לחדר הקבוצתי ומתחלקת בין החברים.",
  },
  {
    icon: CalendarCheck,
    title: "מסלול יום־אחר־יום",
    desc: "תכנון עם היגיון גיאוגרפי, אטרקציות, מסעדות כשרות וזמני מנוחה — בעברית RTL מלאה.",
  },
];

const SAMPLE_DAYS = [
  { day: "יום 1", title: "נחיתה בבודפשט", desc: "טיסה ישירה מנתב\"ג, מלון במרכז, סיור ערב בבניין הפרלמנט המואר." },
  { day: "יום 2", title: "מרחצאות סצ'ני", desc: "בוקר במרחצאות, צהריים בשוק המקורה, שייט שקיעה על הדנובה." },
  { day: "יום 3", title: "גבעת המצודה", desc: "טירת בודה, כנסיית מתיאש, קפה וקיורטוש מול הנוף." },
];

export default function DemoPage() {
  return (
    <div className="min-h-[100dvh] bg-canvas text-ink font-sans" dir="rtl">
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
            מצב דמו — בלי התחברות
          </span>
        </div>

        <h1 className="font-serif text-3xl sm:text-5xl font-bold leading-tight mb-4">
          36 סוכני AI. מערכת נסיעות אחת.
        </h1>
        <p className="text-sm sm:text-base text-ink-muted leading-relaxed max-w-2xl mb-10">
          מתכנן טיולים מבוסס Multi-Agent: סוכנים מתמחים בונים מסלול מלא — טיסות, מלונות,
          תקציב, ויזות וחוויות — בעברית, עם 16 כלי MCP ושער A2A בין סוכנים.
        </p>

        <div className="grid sm:grid-cols-2 gap-4 mb-10">
          {FEATURES.map((f) => (
            <div key={f.title} className="bg-surface border border-hairline rounded-3xl p-5">
              <f.icon className="w-6 h-6 text-brand mb-3" />
              <h2 className="font-bold text-base mb-1.5">{f.title}</h2>
              <p className="text-xs text-ink-muted leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>

        <div className="bg-surface border border-hairline rounded-3xl p-5 sm:p-7 mb-10">
          <h2 className="font-serif font-bold text-xl mb-1 flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-brand" />
            מסלול לדוגמה — בודפשט, 3 ימים
          </h2>
          <p className="text-xs text-ink-muted mb-5">כך נראה פלט של מערכת הסוכנים, לקריאה בלבד.</p>
          <div className="space-y-3">
            {SAMPLE_DAYS.map((d) => (
              <div key={d.day} className="flex gap-4 items-start bg-elevated border border-hairline rounded-2xl p-4">
                <span className="shrink-0 text-[11px] font-bold px-2.5 py-1 rounded-full bg-brand text-white dark:text-slate-950">
                  {d.day}
                </span>
                <span>
                  <span className="block font-bold text-sm">{d.title}</span>
                  <span className="block text-xs text-ink-muted leading-relaxed mt-0.5">{d.desc}</span>
                </span>
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-4 mt-5 text-xs text-ink-muted">
            <span className="inline-flex items-center gap-1.5"><Hotel className="w-4 h-4 text-brand" /> מלון מרכזי, ביקורות 9+</span>
            <span className="inline-flex items-center gap-1.5"><Wallet className="w-4 h-4 text-brand" /> תקציב משוער: ₪2,400 לאדם</span>
            <span className="inline-flex items-center gap-1.5"><Users className="w-4 h-4 text-brand" /> חדר קבוצתי לחלוקת הוצאות</span>
            <span className="inline-flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-brand" /> בדיקת ויזה אוטומטית</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Link
            href="/login"
            className="inline-flex items-center gap-2 min-h-[48px] px-6 py-3.5 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 font-bold text-sm transition shadow-md"
          >
            <span>צור חשבון ותכנן את הטיול שלך</span>
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <a
            href="https://github.com/IDAN2468D/wanderlust-voyage-ai"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 min-h-[48px] px-6 py-3.5 rounded-2xl border border-hairline-strong bg-surface hover:bg-elevated font-bold text-sm transition"
          >
            הקוד בגיטהאב
          </a>
        </div>

        <p className="mt-10 text-[11px] text-ink-subtle">Wanderlust Voyage AI © 2026 — נבנה בגלוי על ידי Idan Kazam</p>
      </div>
    </div>
  );
}
