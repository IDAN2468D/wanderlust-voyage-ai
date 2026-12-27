"use client";

import React from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import { useLocale } from "@/context/LocaleContext";
import {
  Compass,
  Plane,
  ShieldCheck,
  ArrowLeft,
  ArrowRight,
  CalendarCheck,
  CheckCircle2,
  Sparkles,
} from "lucide-react";

const AGENTS_DETAILS = [
  {
    role: "Head Travel Planner",
    heTitle: "מנהל המסלול ומתאם החופשה",
    enTitle: "Lead Planner & Trip Coordinator",
    icon: Compass,
    color: "bg-blue-500/10 text-blue-700 dark:text-blue-300 border-blue-500/20",
    heDesc: "מנתח את העדפות החופשה שלך, מפרק את המסע לשלבים ומתאם בין כל 36+ מומחי הנסיעות שלנו עד לקבלת תוכנית מדויקת.",
    enDesc: "Analyzes your travel preferences, breaks the trip into clear stages, and coordinates all 36+ AI specialists into one cohesive plan.",
    heSkills: ["התאמה אישית לפרופיל המטייל", "תזמון ולוחות זמנים נוחים", "בניית תדריך מסע מלא"],
    enSkills: ["Traveler profile personalization", "Comfortable pacing & schedules", "Full trip briefing generation"],
  },
  {
    role: "Flights & Stays Specialist",
    heTitle: "מומחה טיסות ומלונות",
    enTitle: "Flights & Stays Specialist",
    icon: Plane,
    color: "bg-brand-soft text-brand border-brand/25",
    heDesc: "סורק נתיבי טיסה מנתב\"ג, מאתר טיסות ישירות ומשתלמות ובוחר מלונות בוטיק וריזורטים במיקומים מרכזיים עם ביקורות מובילות.",
    enDesc: "Scans routes out of TLV, finds direct high-value flights, and curates top-reviewed boutique hotels and central resorts.",
    heSkills: ["איתור טיסות ישירות ומשתלמות", "סינון מלונות לפי ביקורות ומיקום", "בדיקת זמינות וטווח מחירים"],
    enSkills: ["Direct & high-value flight lookup", "Location & review hotel filtering", "Availability & price checks"],
  },
  {
    role: "Itinerary & Culinary Curator",
    heTitle: "אדריכל המסלול והחוויות",
    enTitle: "Itinerary & Culinary Curator",
    icon: CalendarCheck,
    color: "bg-amber-500/10 text-amber-800 dark:text-amber-300 border-amber-500/25",
    heDesc: "בונה מסלול יום-אחר-יום עם היגיון גיאוגרפי כדי לחסוך נסיעות מיותרות, ומשלב אטרקציות ייחודיות, מסעדות כשרות וזמני מנוחה.",
    enDesc: "Builds geographically smart day-by-day routes to minimize transit, blending standout attractions, kosher dining, and rest windows.",
    heSkills: ["קיצור זמני נסיעה בין אתרים", "התאמה לתחומי עניין אישיים", "שילוב מסעדות, כשרות וחוויות"],
    enSkills: ["Shorter transit between stops", "Interest-tailored curation", "Dining, kosher & experiences"],
  },
  {
    role: "Budget & Savings Advisor",
    heTitle: "מבקר התקציב והחיסכון",
    enTitle: "Budget & Savings Advisor",
    icon: ShieldCheck,
    color: "bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/20",
    heDesc: "מבצע בקרה מדויקת של כל סעיף עלות (טיסות, לינה, אוכל, תחבורה ואטרקציות) ומוודא עמידה במסגרת התקציב שהוגדרה מראש.",
    enDesc: "Audits every cost bucket (flights, stays, dining, transit, activities) to ensure the itinerary stays comfortably within budget.",
    heSkills: ["פירוט עלויות שקוף מראש", "מניעת חריגות תקציב", "הקצאת יתרות ביטחון למטייל"],
    enSkills: ["Upfront cost transparency", "Budget overrun prevention", "Dedicated safety buffer"],
  },
];

export default function AboutPage() {
  const router = useRouter();
  const { locale, dir, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;

  return (
    <EditorialPageShell
      maxWidthClass="max-w-7xl"
      heroSlot={
        <section
          dir={dir}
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
              <span>{t('חופשות מותאמות אישית מנתב"ג', "Tailored trips departing from TLV")}</span>
            </div>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-6xl font-semibold text-white tracking-tight leading-[1.1]">
              {t("אודות Wanderlust VoyageAI", "About Wanderlust VoyageAI")}
            </h1>

            <p className="text-white/90 text-sm sm:text-base max-w-2xl mx-auto leading-relaxed">
              {t(
                "אנחנו מחליפים עשרות שעות של חיפושים מתישים, השוואות מחירים ועשרות לשוניות דפדפן פתוחות — בצוות סוכני AI אוטונומיים שמתכננים את החופשה הבאה שלך תוך שניות.",
                "We replace dozens of hours of exhausting searches, price comparisons, and endless browser tabs with an autonomous team of AI travel agents that craft your next trip in seconds."
              )}
            </p>
          </div>
        </section>
      }
    >
      <div dir={dir} className="space-y-14 sm:space-y-20 min-w-0">
        {/* Story & Vision */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-center">
          <div className="lg:col-span-6 space-y-5">
            <div className="flex items-center gap-2 text-brand text-xs font-semibold uppercase tracking-wider">
              <Sparkles className="w-4 h-4 shrink-0" />
              <span>{t("החזון שלנו", "Our Vision")}</span>
            </div>
            <h2 className="font-serif text-3xl sm:text-4xl font-semibold text-ink leading-tight">
              {t(
                "תכנון טיולים כבר לא צריך להיות עבודה במשרה מלאה.",
                "Trip planning should never feel like a full-time job."
              )}
            </h2>
            <p className="text-sm sm:text-base text-ink-muted leading-relaxed">
              {t(
                'לפני Wanderlust, תכנון חופשה מורכבת דרש ימים של חיפוש טיסות, קריאת מאות ביקורות על מלונות, חישובי תקציב מייגעים באקסל וניסיונות להרכיב לו"ז שלא יתיש אותך בנסיעות.',
                "Before Wanderlust, planning a complex trip meant days of searching flights, reading hundreds of hotel reviews, crunching spreadsheets, and trying to build a schedule that doesn't wear you out."
              )}
            </p>
            <p className="text-sm sm:text-base text-ink-muted leading-relaxed">
              {t(
                "הקמנו את Wanderlust במטרה להעמיד לרשות כל מטייל ",
                "We built Wanderlust to give every traveler "
              )}
              <strong className="text-ink">
                {t("צוות תכנון חופשות אישי", "a personal travel planning team")}
              </strong>
              {t(
                '. 36+ מומחי נסיעות חכמים — מטיסות נתב"ג ושבת ועד מלונות, קולינריה ותקציב — משתפים פעולה בזמן אמת כדי להרכיב עבורך מסע מדויק, מרגש ובטוח כלכלית.',
                ". 36+ smart travel specialists — from TLV flights and Shabbat logistics to hotels, dining, and budget — collaborate in real time to assemble a tailored, exciting, budget-safe itinerary."
              )}
            </p>

            <div className="pt-2 flex flex-wrap gap-2.5 text-xs font-semibold text-ink">
              <span className="editorial-pill inline-flex items-center gap-1.5 bg-elevated px-3.5 py-2 rounded-full border border-hairline">
                <CheckCircle2 className="w-4 h-4 text-brand shrink-0" /> {t("שקיפות מלאה בזמן אמת", "Full real-time transparency")}
              </span>
              <span className="editorial-pill inline-flex items-center gap-1.5 bg-elevated px-3.5 py-2 rounded-full border border-hairline">
                <CheckCircle2 className="w-4 h-4 text-brand shrink-0" /> {t("אפס עמלות תיווך נסתרות", "Zero hidden booking fees")}
              </span>
              <span className="editorial-pill inline-flex items-center gap-1.5 bg-elevated px-3.5 py-2 rounded-full border border-hairline">
                <CheckCircle2 className="w-4 h-4 text-brand shrink-0" /> {t("עמידה קפדנית בתקציב", "Strict budget discipline")}
              </span>
            </div>
          </div>

          <div className="lg:col-span-6 relative h-80 sm:h-[420px] rounded-3xl overflow-hidden border border-hairline shadow-lg">
            <Image
              src="https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop"
              alt={t("החזון שלנו", "Our vision")}
              fill
              unoptimized
              className="object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" />
            <div className="absolute bottom-4 start-4 end-4 sm:bottom-6 sm:start-6 sm:end-6 editorial-glass bg-surface/90 p-4 sm:p-5 rounded-2xl border border-hairline shadow-md">
              <div className="text-sm font-semibold text-ink mb-1">
                {t("צוות 36+ מומחי הנסיעות שלך — בסנכרון מלא", "Your 36+ travel specialists — fully in sync")}
              </div>
              <div className="text-xs text-ink-muted leading-relaxed">
                {t(
                  "כל מומחה מתמקד בהיבט אחד של הטיול — טיסות, לינה, שבת/כשרות, אטרקציות ותקציב — עד ליצירת מסלול מושלם.",
                  "Each specialist focuses on one dimension — flights, stays, Shabbat/kosher, attractions, and budget — until every detail fits."
                )}
              </div>
            </div>
          </div>
        </section>

        {/* Core Agents Section */}
        <section className="space-y-8">
          <div className="text-center max-w-2xl mx-auto space-y-2.5">
            <span className="editorial-pill inline-flex text-xs px-3.5 py-1 rounded-full bg-brand-soft text-brand border border-brand/20 font-semibold uppercase tracking-wider">
              {t("נבחרת המומחים שלך", "Your Specialist Team")}
            </span>
            <h2 className="font-serif text-3xl sm:text-4xl font-semibold text-ink">
              {t("הכירו את ליבת המומחים שמתכננים עבורכם", "Meet the core specialists planning for you")}
            </h2>
            <p className="text-sm text-ink-muted">
              {t(
                "36+ מומחים משלימים שדואגים לכל פרט קטן בטיול כדי שתוכלו לטוס בראש שקט.",
                "36+ complementary specialists taking care of every small detail so you can fly with peace of mind."
              )}
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 lg:gap-8">
            {AGENTS_DETAILS.map((agent, idx) => {
              const IconComp = agent.icon;
              const skills = locale === "en" ? agent.enSkills : agent.heSkills;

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
                          {t(agent.heTitle, agent.enTitle)}
                        </h3>
                        <span dir="ltr" className="text-xs font-mono text-ink-subtle block text-start">
                          {agent.role}
                        </span>
                      </div>
                    </div>

                    <p className="text-sm text-ink-muted leading-relaxed">
                      {t(agent.heDesc, agent.enDesc)}
                    </p>
                  </div>

                  <div className="pt-4 border-t border-hairline space-y-2">
                    <span className="text-[11px] uppercase font-semibold text-ink-subtle block tracking-wider">
                      {t("תחומי אחריות עיקריים:", "Core responsibilities:")}
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {skills.map((skill, sIdx) => (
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
              {t("למה מטיילים מישראל בוחרים בנו", "Why travelers choose Wanderlust")}
            </h2>
            <p className="text-sm text-ink-muted">
              {t(
                'כל מה שחשוב לחופשה מושלמת — מתכנון הלו"ז ועד החזרה הביתה.',
                "Everything that matters for a seamless trip — from first draft to coming home."
              )}
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6 text-start">
            <div className="bg-elevated p-5 rounded-2xl border border-hairline space-y-2.5">
              <Plane className="w-6 h-6 text-brand" />
              <div className="font-semibold text-sm text-ink">{t('מותאם לטיסות מנתב"ג', "Built for TLV departures")}</div>
              <p className="text-xs text-ink-muted leading-relaxed">
                {t(
                  "השוואת טיסות ישירות וקונקשנים, תמחור כבודה אמיתי מראש והתחשבות בחגים ושבת.",
                  "Compares direct & connecting flights, upfront baggage pricing, and holiday/Shabbat windows."
                )}
              </p>
            </div>

            <div className="bg-elevated p-5 rounded-2xl border border-hairline space-y-2.5">
              <ShieldCheck className="w-6 h-6 text-brand" />
              <div className="font-semibold text-sm text-ink">{t("הגנת ירידת מחיר ל-30 יום", "30-day price drop guard")}</div>
              <p className="text-xs text-ink-muted leading-relaxed">
                {t(
                  "הזמנתם ומחיר הטיסה או המלון ירד? תקבלו זיכוי אוטומטי בשקלים לארנק החופשות.",
                  "Booked and the fare or hotel rate dropped? Receive an automatic ILS Travel Wallet credit."
                )}
              </p>
            </div>

            <div className="bg-elevated p-5 rounded-2xl border border-hairline space-y-2.5">
              <CalendarCheck className="w-6 h-6 text-brand" />
              <div className="font-semibold text-sm text-ink">{t("מסלול מאוזן וקל לעדכון", "Balanced & easy to adapt")}</div>
              <p className="text-xs text-ink-muted leading-relaxed">
                {t(
                  'שילוב חכם של אטרקציות, מסעדות כשרות, קרבה לחב"ד ויכולת החלפת ימים בלחיצה.',
                  "Smart mix of attractions, kosher spots, Chabad proximity, and one-tap day swapping."
                )}
              </p>
            </div>

            <div className="bg-elevated p-5 rounded-2xl border border-hairline space-y-2.5">
              <Compass className="w-6 h-6 text-brand" />
              <div className="font-semibold text-sm text-ink">{t("גישה מכל מקום וייצוא ליומן", "Access anywhere & calendar sync")}</div>
              <p className="text-xs text-ink-muted leading-relaxed">
                {t(
                  "כרטיסי עלייה למטוס זמינים גם אופליין, שיתוף לוואטסאפ וסנכרון ליומן גוגל.",
                  "Offline-ready boarding passes, WhatsApp sharing, and one-click Google Calendar export."
                )}
              </p>
            </div>
          </div>
        </section>

        {/* CTA to start planning */}
        <section className="text-center space-y-5 pt-2 sm:pt-4 pb-4">
          <h2 className="font-serif text-3xl sm:text-4xl font-semibold text-ink">
            {t("מוכנים לצאת למסע הבא שלכם?", "Ready for your next journey?")}
          </h2>
          <p className="text-sm sm:text-base text-ink-muted max-w-lg mx-auto leading-relaxed">
            {t(
              "תנו ל-36+ מומחי הנסיעות שלנו לבנות עבורכם חופשה חלומית — הזינו יעד ותקציב ותוך רגעים תקבלו מסלול מלא.",
              "Let our 36+ AI travel specialists craft your dream getaway — enter a destination and budget to get a full plan in moments."
            )}
          </p>
          <button
            type="button"
            onClick={() => router.push("/#planner-form")}
            className="editorial-btn-primary w-full sm:w-auto min-h-[48px] px-8 py-4 rounded-full text-sm font-semibold inline-flex items-center justify-center gap-2 shadow-lg"
          >
            <span>{t("התחל תכנון טיול עם AI עכשיו", "Start planning with AI now")}</span>
            <DirArrow className="w-4 h-4 shrink-0" />
          </button>
        </section>
      </div>
    </EditorialPageShell>
  );
}
