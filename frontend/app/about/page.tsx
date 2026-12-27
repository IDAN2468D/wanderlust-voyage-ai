"use client";

import React from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import {
  Compass,
  Plane,
  ShieldCheck,
  ArrowLeft,
  CalendarCheck,
  CheckCircle2,
  Sparkles,
} from "lucide-react";

const AGENTS_DETAILS = [
  {
    role: "Head Travel Planner",
    title: "מנהל המסלול ומתאם החופשה",
    icon: Compass,
    color: "bg-blue-500/10 text-blue-700 dark:text-blue-300 border-blue-500/20",
    desc: "מנתח את העדפות החופשה שלך, מפרק את המסע לשלבים ומתאם בין כל 32 מומחי הנסיעות שלנו עד לקבלת תוכנית מדויקת.",
    skills: ["התאמה אישית לפרופיל המטייל", "תזמון ולוחות זמנים נוחים", "בניית תדריך מסע מלא"],
  },
  {
    role: "Flights & Stays Specialist",
    title: "מומחה טיסות ומלונות",
    icon: Plane,
    color: "bg-brand-soft text-brand border-brand/25",
    desc: "סורק נתיבי טיסה מנתב\"ג, מאתר טיסות ישירות ומשתלמות ובוחר מלונות בוטיק וריזורטים במיקומים מרכזיים עם ביקורות מובילות.",
    skills: ["איתור טיסות ישירות ומשתלמות", "סינון מלונות לפי ביקורות ומיקום", "בדיקת זמינות וטווח מחירים"],
  },
  {
    role: "Itinerary & Culinary Curator",
    title: "אדריכל המסלול והחוויות",
    icon: CalendarCheck,
    color: "bg-amber-500/10 text-amber-800 dark:text-amber-300 border-amber-500/25",
    desc: "בונה מסלול יום-אחר-יום עם היגיון גיאוגרפי כדי לחסוך נסיעות מיותרות, ומשלב אטרקציות ייחודיות, מסעדות כשרות וזמני מנוחה.",
    skills: ["קיצור זמני נסיעה בין אתרים", "התאמה לתחומי עניין אישיים", "שילוב מסעדות, כשרות וחוויות"],
  },
  {
    role: "Budget & Savings Advisor",
    title: "מבקר התקציב והחיסכון",
    icon: ShieldCheck,
    color: "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/20",
    desc: "מבצע בקרה מדויקת של כל סעיף עלות (טיסות, לינה, אוכל, תחבורה ואטרקציות) ומוודא עמידה במסגרת התקציב שהוגדרה מראש.",
    skills: ["פירוט עלויות שקוף מראש", "מניעת חריגות תקציב", "הקצאת יתרות ביטחון למטייל"],
  },
];

export default function AboutPage() {
  const router = useRouter();

  return (
    <EditorialPageShell
      maxWidthClass="max-w-7xl"
      heroSlot={
        <section
          dir="rtl"
          className="relative py-14 sm:py-20 lg:py-24 px-4 sm:px-6 lg:px-10 overflow-hidden border-b border-hairline"
        >
          <Image
            src="/images/hero-bg.jpg"
            alt="About Background"
            fill
            unoptimized
            priority
            className="object-cover object-center"
          />
          <div className="absolute inset-0 bg-gradient-to-b from-black/75 via-black/50 to-black/80" />

          <div className="relative z-10 max-w-4xl mx-auto text-center space-y-5">
            <div className="inline-flex items-center gap-2 text-white text-xs font-semibold tracking-wider bg-white/15 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/25">
              <Compass className="w-4 h-4 shrink-0" />
              <span>חופשות מותאמות אישית מנתב&quot;ג</span>
            </div>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-6xl font-semibold text-white tracking-tight leading-[1.1]">
              אודות Wanderlust VoyageAI
            </h1>

            <p className="text-white/90 text-sm sm:text-base max-w-2xl mx-auto leading-relaxed">
              אנחנו מחליפים עשרות שעות של חיפושים מתישים, השוואות מחירים ועשרות לשוניות דפדפן פתוחות — בצוות סוכני AI אוטונומיים שמתכננים את החופשה הבאה שלך תוך שניות.
            </p>
          </div>
        </section>
      }
    >
      <div dir="rtl" className="space-y-14 sm:space-y-20 min-w-0">
        {/* Story & Vision */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-center">
          <div className="lg:col-span-6 space-y-5">
            <div className="flex items-center gap-2 text-brand text-xs font-semibold uppercase tracking-wider">
              <Sparkles className="w-4 h-4 shrink-0" />
              <span>החזון שלנו</span>
            </div>
            <h2 className="font-serif text-3xl sm:text-4xl font-semibold text-ink leading-tight">
              תכנון טיולים כבר לא צריך להיות עבודה במשרה מלאה.
            </h2>
            <p className="text-sm sm:text-base text-ink-muted leading-relaxed">
              לפני Wanderlust, תכנון חופשה מורכבת דרש ימים של חיפוש טיסות, קריאת מאות ביקורות על מלונות, חישובי תקציב מייגעים באקסל וניסיונות להרכיב לו&quot;ז שלא יתיש אותך בנסיעות.
            </p>
            <p className="text-sm sm:text-base text-ink-muted leading-relaxed">
              הקמנו את Wanderlust במטרה להעמיד לרשות כל מטייל <strong className="text-ink">צוות תכנון חופשות אישי</strong>. 32 מומחי נסיעות חכמים — מטיסות נתב&quot;ג ושבת ועד מלונות, קולינריה ותקציב — משתפים פעולה בזמן אמת כדי להרכיב עבורך מסע מדויק, מרגש ובטוח כלכלית.
            </p>

            <div className="pt-2 flex flex-wrap gap-2.5 text-xs font-semibold text-ink">
              <span className="editorial-pill inline-flex items-center gap-1.5 bg-elevated px-3.5 py-2 rounded-full border border-hairline">
                <CheckCircle2 className="w-4 h-4 text-brand shrink-0" /> שקיפות מלאה בזמן אמת
              </span>
              <span className="editorial-pill inline-flex items-center gap-1.5 bg-elevated px-3.5 py-2 rounded-full border border-hairline">
                <CheckCircle2 className="w-4 h-4 text-brand shrink-0" /> אפס עמלות תיווך נסתרות
              </span>
              <span className="editorial-pill inline-flex items-center gap-1.5 bg-elevated px-3.5 py-2 rounded-full border border-hairline">
                <CheckCircle2 className="w-4 h-4 text-brand shrink-0" /> עמידה קפדנית בתקציב
              </span>
            </div>
          </div>

          <div className="lg:col-span-6 relative h-80 sm:h-[420px] rounded-3xl overflow-hidden border border-hairline shadow-lg">
            <Image
              src="https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop"
              alt="Our vision"
              fill
              unoptimized
              className="object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" />
            <div className="absolute bottom-4 start-4 end-4 sm:bottom-6 sm:start-6 sm:end-6 editorial-glass bg-surface/90 p-4 sm:p-5 rounded-2xl border border-hairline shadow-md">
              <div className="text-sm font-semibold text-ink mb-1">
                צוות 32 מומחי הנסיעות שלך — בסנכרון מלא
              </div>
              <div className="text-xs text-ink-muted leading-relaxed">
                כל מומחה מתמקד בהיבט אחד של הטיול — טיסות, לינה, שבת/כשרות, אטרקציות ותקציב — עד ליצירת מסלול מושלם.
              </div>
            </div>
          </div>
        </section>

        {/* Core Agents Section */}
        <section className="space-y-8">
          <div className="text-center max-w-2xl mx-auto space-y-2.5">
            <span className="editorial-pill inline-flex text-xs px-3.5 py-1 rounded-full bg-brand-soft text-brand border border-brand/20 font-semibold uppercase tracking-wider">
              נבחרת המומחים שלך
            </span>
            <h2 className="font-serif text-3xl sm:text-4xl font-semibold text-ink">
              הכירו את ליבת המומחים שמתכננים עבורכם
            </h2>
            <p className="text-sm text-ink-muted">
              32 מומחים משלימים שדואגים לכל פרט קטן בטיול כדי שתוכלו לטוס בראש שקט.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 lg:gap-8">
            {AGENTS_DETAILS.map((agent, idx) => {
              const IconComp = agent.icon;

              return (
                <article
                  key={idx}
                  className="editorial-card rounded-3xl p-6 sm:p-8 space-y-5 transition-all duration-300 flex flex-col justify-between min-w-0"
                >
                  <div className="space-y-4">
                    <div className="flex items-center gap-3.5">
                      <div className={`p-3 rounded-2xl border ${agent.color} shrink-0`}>
                        <IconComp className="w-6 h-6" />
                      </div>
                      <div className="min-w-0">
                        <h3 className="font-serif text-xl font-semibold text-ink truncate">
                          {agent.title}
                        </h3>
                        <span dir="ltr" className="text-xs font-mono text-ink-subtle block text-start">
                          {agent.role}
                        </span>
                      </div>
                    </div>

                    <p className="text-sm text-ink-muted leading-relaxed">
                      {agent.desc}
                    </p>
                  </div>

                  <div className="pt-4 border-t border-hairline space-y-2">
                    <span className="text-[11px] uppercase font-semibold text-ink-subtle block tracking-wider">
                      תחומי אחריות עיקריים:
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {agent.skills.map((skill, sIdx) => (
                        <span
                          key={sIdx}
                          className="editorial-pill text-xs px-3 py-1 rounded-full bg-elevated text-ink-muted border border-hairline"
                        >
                          ✓ {skill}
                        </span>
                      ))}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        {/* Traveler Benefits & Promises */}
        <section className="editorial-card rounded-3xl p-6 sm:p-10 lg:p-12 space-y-8">
          <div className="text-center max-w-xl mx-auto space-y-2">
            <h2 className="font-serif text-2xl sm:text-4xl font-semibold text-ink">
              למה מטיילים מישראל בוחרים בנו
            </h2>
            <p className="text-sm text-ink-muted">
              כל מה שחשוב לחופשה מושלמת — מתכנון הלו&quot;ז ועד החזרה הביתה.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6 text-start">
            <div className="bg-elevated p-5 rounded-2xl border border-hairline space-y-2.5">
              <Plane className="w-6 h-6 text-brand" />
              <div className="font-semibold text-sm text-ink">מותאם לטיסות מנתב&quot;ג</div>
              <p className="text-xs text-ink-muted leading-relaxed">
                השוואת טיסות ישירות וקונקשנים, תמחור כבודה אמיתי מראש והתחשבות בחגים ושבת.
              </p>
            </div>

            <div className="bg-elevated p-5 rounded-2xl border border-hairline space-y-2.5">
              <ShieldCheck className="w-6 h-6 text-brand" />
              <div className="font-semibold text-sm text-ink">הגנת ירידת מחיר ל-30 יום</div>
              <p className="text-xs text-ink-muted leading-relaxed">
                הזמנתם ומחיר הטיסה או המלון ירד? תקבלו זיכוי אוטומטי בשקלים לארנק החופשות.
              </p>
            </div>

            <div className="bg-elevated p-5 rounded-2xl border border-hairline space-y-2.5">
              <CalendarCheck className="w-6 h-6 text-brand" />
              <div className="font-semibold text-sm text-ink">מסלול מאוזן וקל לעדכון</div>
              <p className="text-xs text-ink-muted leading-relaxed">
                שילוב חכם של אטרקציות, מסעדות כשרות, קרבה לחב&quot;ד ויכולת החלפת ימים בלחיצה.
              </p>
            </div>

            <div className="bg-elevated p-5 rounded-2xl border border-hairline space-y-2.5">
              <Compass className="w-6 h-6 text-brand" />
              <div className="font-semibold text-sm text-ink">גישה מכל מקום וייצוא ליומן</div>
              <p className="text-xs text-ink-muted leading-relaxed">
                כרטיסי עלייה למטוס זמינים גם אופליין, שיתוף לוואטסאפ וסנכרון ליומן גוגל.
              </p>
            </div>
          </div>
        </section>

        {/* CTA to start planning */}
        <section className="text-center space-y-5 pt-2 sm:pt-4 pb-4">
          <h2 className="font-serif text-3xl sm:text-4xl font-semibold text-ink">
            מוכנים לצאת למסע הבא שלכם?
          </h2>
          <p className="text-sm sm:text-base text-ink-muted max-w-lg mx-auto leading-relaxed">
            תנו ל-32 מומחי הנסיעות שלנו לבנות עבורכם חופשה חלומית — הזינו יעד ותקציב ותוך רגעים תקבלו מסלול מלא.
          </p>
          <button
            type="button"
            onClick={() => router.push("/#planner-form")}
            className="editorial-btn-primary w-full sm:w-auto min-h-[48px] px-8 py-4 rounded-full text-sm font-semibold inline-flex items-center justify-center gap-2 shadow-lg"
          >
            <span>התחל תכנון טיול עם AI עכשיו</span>
            <ArrowLeft className="w-4 h-4 shrink-0" />
          </button>
        </section>
      </div>
    </EditorialPageShell>
  );
}
