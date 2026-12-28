"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import { useLocale } from "@/context/LocaleContext";
import {
  Sparkles,
  ArrowLeft,
  ArrowRight,
  Clock,
  Users,
  ShieldCheck,
  CheckCircle2,
  Flame,
  Star,
} from "lucide-react";

interface ExperienceItem {
  id: string;
  heTitle: string;
  enTitle: string;
  heSubtitle: string;
  enSubtitle: string;
  category: "nature" | "wellness" | "culinary" | "adventure" | "culture";
  image: string;
  heDuration: string;
  enDuration: string;
  heGroupType: string;
  enGroupType: string;
  rating: number;
  heHighlight: string;
  enHighlight: string;
  heFeatures: string[];
  enFeatures: string[];
  heSuggestedDestinations: string;
  enSuggestedDestinations: string;
  heDefaultInterests: string;
  enDefaultInterests: string;
}

const EXPERIENCES_DATA: ExperienceItem[] = [
  {
    id: "safari",
    heTitle: "ספארי יוקרה ושמורות טבע פראיות",
    enTitle: "Luxury Safari & Wild Reserves",
    heSubtitle: "מפגש בלתי אמצעי עם 'חמשת הגדולים' בלודג'ים מפוארים תחת כיפת השמיים",
    enSubtitle: "Up-close encounters with the Big Five from refined open-sky lodges",
    category: "nature",
    image: "https://images.unsplash.com/photo-1516426122078-c23e76319801?q=80&w=1200&auto=format&fit=crop",
    heDuration: "5 - 8 ימים",
    enDuration: "5 – 8 days",
    heGroupType: "זוגות ומשפחות",
    enGroupType: "Couples & Families",
    rating: 4.97,
    heHighlight: "כולל טיסת כדור פורח עם ארוחת שמפניה בזריחה",
    enHighlight: "Includes a sunrise hot-air balloon ride with champagne breakfast",
    heFeatures: ["מדריכי שטח פרטיים מוסמכים", "רכבי 4x4 פתוחים וממוזגים", "אירוח ברמת 5 כוכבים פראי"],
    enFeatures: ["Certified private field guides", "Open-roof 4x4 safari vehicles", "5-star wilderness lodges"],
    heSuggestedDestinations: "סרנגטי, טנזניה / קרוגר, דרום אפריקה",
    enSuggestedDestinations: "Serengeti, Tanzania / Kruger, South Africa",
    heDefaultInterests: "טבע וחיות בר, צילום, יוקרה, הרפתקאות",
    enDefaultInterests: "Wildlife, photography, luxury, adventure",
  },
  {
    id: "diving",
    heTitle: "צלילות עמוקות ולגונות בודדות",
    enTitle: "Deep Dives & Secluded Lagoons",
    heSubtitle: "שוניות אלמוגים מרהיבות, כרישי לווייתן ומים צלולים כבדולח",
    enSubtitle: "Vibrant coral reefs, whale sharks, and crystal-clear turquoise waters",
    category: "adventure",
    image: "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?q=80&w=1200&auto=format&fit=crop",
    heDuration: "6 - 10 ימים",
    enDuration: "6 – 10 days",
    heGroupType: "חובבי ים וצלילה",
    enGroupType: "Ocean & Dive Lovers",
    rating: 4.93,
    heHighlight: "שייט פרטי בסירת קטמרן בין אטולים מבודדים",
    enHighlight: "Private catamaran sail between secluded coral atolls",
    heFeatures: ["ציוד צלילה מקצועי מסופק", "אתרי צלילה בלעדיים ללא קהל", "מדריך צלילה PADI צמוד"],
    enFeatures: ["Pro dive gear included", "Crowd-free exclusive dive sites", "Dedicated PADI dive guide"],
    heSuggestedDestinations: "האיים המלדיביים / שונית המחסום הגדולה",
    enSuggestedDestinations: "Maldives / Great Barrier Reef",
    heDefaultInterests: "ספורט ימי, צלילה, חופים, שלווה",
    enDefaultInterests: "Water sports, diving, beaches, relaxation",
  },
  {
    id: "culinary",
    heTitle: "סיורי יין וגסטרונומיה עילית",
    enTitle: "Wine Trails & Fine Gastronomy",
    heSubtitle: "סדנאות שף פרטיות, יקבי בוטיק ומסעדות מכוכבות מישלן",
    enSubtitle: "Private chef workshops, boutique wineries, and Michelin-starred tables",
    category: "culinary",
    image: "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?q=80&w=1200&auto=format&fit=crop",
    heDuration: "4 - 7 ימים",
    enDuration: "4 – 7 days",
    heGroupType: "חובבי אוכל וזוגות",
    enGroupType: "Foodies & Couples",
    rating: 4.95,
    heHighlight: "טעימות חביות יין נדירות עם היינן הראשי",
    enHighlight: "Private barrel tastings of rare vintages with the head winemaker",
    heFeatures: ["הזמנות מובטחות למסעדות מישלן", "סדנאות בישול מקומיות בוטיקיות", "נסיעות נוף בכרמים"],
    enFeatures: ["Confirmed Michelin reservations", "Boutique local cooking classes", "Scenic vineyard drives"],
    heSuggestedDestinations: "טוסקנה, איטליה / בורדו, צרפת",
    enSuggestedDestinations: "Tuscany, Italy / Bordeaux, France",
    heDefaultInterests: "קולינריה, יין, סיורי שווקים, תרבות",
    enDefaultInterests: "Culinary, wine, markets, culture",
  },
  {
    id: "ski",
    heTitle: "סקי פסגות ובקתות חורף אלפיניות",
    enTitle: "Alpine Ski Peaks & Winter Chalets",
    heSubtitle: "מדרונות שלג בתוליים, סאונות מחוממות המשקיפות לרכסים לבנים ואפרה-סקי יוקרתי",
    enSubtitle: "Powder slopes, panoramic saunas facing snowy ridges, and refined après-ski",
    category: "adventure",
    image: "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop",
    heDuration: "6 - 9 ימים",
    enDuration: "6 – 9 days",
    heGroupType: "חובבי שלג וספורט חורף",
    enGroupType: "Snow & Winter Sports",
    rating: 4.91,
    heHighlight: "גישה ישירה מהבקתה אל המסלולים (Ski-in / Ski-out)",
    enHighlight: "Direct chalet access right onto the slopes (Ski-in / Ski-out)",
    heFeatures: ["כרטיס סקי פס כלול", "ציוד פרימיום מותאם אישית", "מרכזי ספא וסאונה פנורמיים"],
    enFeatures: ["Ski pass included", "Custom-fitted premium gear", "Panoramic spa & sauna suites"],
    heSuggestedDestinations: "צרמט, שוויץ / שמוני, צרפת",
    enSuggestedDestinations: "Zermatt, Switzerland / Chamonix, France",
    heDefaultInterests: "סקי, סנובורד, נופי חורף, ספא והרפיה",
    enDefaultInterests: "Ski, snowboard, winter landscapes, spa",
  },
  {
    id: "wellness",
    heTitle: "ריטריט שלווה, יוגה ו-Wellness",
    enTitle: "Serenity, Yoga & Wellness Retreats",
    heSubtitle: "התנתקות מוחלטת מהרעש העירוני, מעיינות מרפא וטיפולים הוליסטיים",
    enSubtitle: "Total reset from city noise with thermal springs and holistic rituals",
    category: "wellness",
    image: "https://images.unsplash.com/photo-1537996194471-e657df975ab4?q=80&w=1200&auto=format&fit=crop",
    heDuration: "7 - 14 ימים",
    enDuration: "7 – 14 days",
    heGroupType: "יחידים, זוגות וקבוצות קטנות",
    enGroupType: "Solo, Couples & Small Groups",
    rating: 4.98,
    heHighlight: "תפריט תזונה מותאם אישית ומפגשי מדיטציה מודרכים",
    enHighlight: "Personalized nutrition menu and guided daily meditation sessions",
    heFeatures: ["עיסויים וטיפולי ספא יומיים", "מרכזי יוגה פתוחים לטבע", "סביבה נטולת מסכים"],
    enFeatures: ["Daily massages & spa rituals", "Open-air jungle yoga shalas", "Screen-free restorative spaces"],
    heSuggestedDestinations: "אובוד, באלי / קיוטו, יפן",
    enSuggestedDestinations: "Ubud, Bali / Kyoto, Japan",
    heDefaultInterests: "וולנס, יוגה, מדיטציה, רוגע, תזונה בריאה",
    enDefaultInterests: "Wellness, yoga, meditation, calm, healthy dining",
  },
  {
    id: "culture",
    heTitle: "מסעות בעקבות תרבויות וממלכות עתיקות",
    enTitle: "Ancient Cultures & Heritage Journeys",
    heSubtitle: "חשיפת סודות הארכיטקטורה, המיתולוגיה והאוצרות ההיסטוריים בליווי היסטוריונים",
    enSubtitle: "Uncover architecture, mythology, and historical treasures with expert historians",
    category: "culture",
    image: "https://images.unsplash.com/photo-1552832230-c0197dd311b5?q=80&w=1200&auto=format&fit=crop",
    heDuration: "7 - 12 ימים",
    enDuration: "7 – 12 days",
    heGroupType: "חוקרים ושוחרי תרבות",
    enGroupType: "Culture & History Enthusiasts",
    rating: 4.92,
    heHighlight: "כניסה מוקדמת ובלעדית לאתרים היסטוריים לפני פתיחתם לציבור",
    enHighlight: "Exclusive early-access entry to landmark sites before public hours",
    heFeatures: ["מדריכים אקדמיים דוברי עברית/אנגלית", "אירוח במבנים היסטוריים משוחזרים", "קבוצות אינטימיות"],
    enFeatures: ["Academic Hebrew/English guides", "Restored heritage properties", "Intimate small groups"],
    heSuggestedDestinations: "רומא ואתונה / קיוטו ונארה, יפן",
    enSuggestedDestinations: "Rome & Athens / Kyoto & Nara, Japan",
    heDefaultInterests: "היסטוריה, אמנות, מוזיאונים, אדריכלות",
    enDefaultInterests: "History, art, museums, architecture",
  },
];

const EXPERIENCE_TABS = [
  { id: "all", he: "כל החוויות", en: "All Experiences" },
  { id: "adventure", he: "🏄 אקסטרים והרפתקאות", en: "🏄 Adventure" },
  { id: "wellness", he: "🧘 ספא, יוגה ושלווה", en: "🧘 Wellness" },
  { id: "culinary", he: "🍷 גסטרונומיה ויין", en: "🍷 Culinary & Wine" },
  { id: "nature", he: "🦁 טבע וספארי", en: "🦁 Nature & Safari" },
  { id: "culture", he: "🏛️ מורשת והיסטוריה", en: "🏛️ Heritage & Culture" },
];

export default function ExperiencesPage() {
  const router = useRouter();
  const { locale, dir, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;
  const [selectedCategory, setSelectedCategory] = useState<string>("all");

  const filtered = EXPERIENCES_DATA.filter(
    (exp) => selectedCategory === "all" || exp.category === selectedCategory
  );

  const handlePlanExperience = (item: ExperienceItem) => {
    const dest = t(item.heSuggestedDestinations, item.enSuggestedDestinations).split("/")[0].trim();
    const query = new URLSearchParams({
      destination: dest,
      interests: t(item.heDefaultInterests, item.enDefaultInterests),
    }).toString();

    router.push(`/?${query}#planner-form`);
  };

  return (
    <EditorialPageShell
      maxWidthClass="max-w-7xl"
      heroSlot={
        <section
          dir={dir}
          className="relative py-14 sm:py-20 lg:py-24 px-4 sm:px-6 lg:px-10 overflow-hidden border-b border-hairline"
        >
          <Image
            src="/images/bali.jpg"
            alt="Experiences Background"
            fill
            unoptimized
            priority
            className="object-cover object-center"
          />
          <div className="absolute inset-0 bg-gradient-to-b from-black/75 via-black/50 to-black/80" />

          <div className="relative z-10 max-w-5xl mx-auto text-center space-y-5">
            <div className="inline-flex items-center gap-2 text-white text-xs font-semibold tracking-wider bg-white/15 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/25">
              <Flame className="w-4 h-4 shrink-0" />
              <span>{t("חוויות יוצאות דופן", "Extraordinary Experiences")}</span>
            </div>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-6xl font-semibold text-white tracking-tight leading-[1.1]">
              {t("מסעות שנבנים סביב התשוקות שלך", "Journeys Built Around Your Passions")}
            </h1>

            <p className="text-white/90 text-sm sm:text-base max-w-2xl mx-auto leading-relaxed">
              {t(
                "אנחנו לא מוכרים חבילות תיירות גנריות. כל חוויה מתוכננת על ידי סוכני ה-AI שלנו בדיוק לפי תחומי העניין שלך — מקולינריה ועד אקסטרים.",
                "We never sell cookie-cutter packages. Every experience is crafted by our AI agents around your exact interests — from fine dining to alpine adventure."
              )}
            </p>

            {/* Category Pills */}
            <div className="snap-strip no-scrollbar sm:flex sm:flex-wrap sm:overflow-visible items-center sm:justify-center gap-2.5 pt-3 pb-1">
              {EXPERIENCE_TABS.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setSelectedCategory(tab.id)}
                  className={`shrink-0 whitespace-nowrap min-h-[44px] px-5 py-2.5 rounded-full text-xs sm:text-sm font-semibold transition-all ${
                    selectedCategory === tab.id
                      ? "bg-white text-[#1C1917] shadow-lg"
                      : "bg-white/15 hover:bg-white/25 text-white border border-white/25 backdrop-blur-md"
                  }`}
                >
                  {t(tab.he, tab.en)}
                </button>
              ))}
            </div>
          </div>
        </section>
      }
    >
      <div dir={dir} className="space-y-10 sm:space-y-14 min-w-0">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 lg:gap-8">
          {filtered.map((item) => {
            const title = t(item.heTitle, item.enTitle);
            const features = locale === "en" ? item.enFeatures : item.heFeatures;
            return (
              <article
                key={item.id}
                className="editorial-card rounded-3xl overflow-hidden transition-all duration-300 flex flex-col justify-between group min-w-0"
              >
                {/* Image with overlay */}
                <div className="relative h-60 sm:h-72 w-full overflow-hidden">
                  <Image
                    src={item.image}
                    alt={title}
                    fill
                    unoptimized
                    className="object-cover group-hover:scale-105 transition-transform duration-700"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/25 to-transparent" />

                  {/* Rating Badge */}
                  <div
                    dir="ltr"
                    className="absolute top-4 end-4 bg-black/60 backdrop-blur-md px-3 py-1 rounded-full border border-white/20 flex items-center gap-1.5 text-xs font-semibold text-white tabular-nums"
                  >
                    <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400 shrink-0" />
                    <span>{item.rating}</span>
                  </div>

                  {/* Duration & Group size badges */}
                  <div className="absolute bottom-4 start-4 end-4 flex flex-wrap gap-2 text-xs">
                    <div className="bg-black/60 backdrop-blur-md px-3 py-1.5 rounded-full border border-white/20 flex items-center gap-1.5 text-white tabular-nums">
                      <Clock className="w-3.5 h-3.5 text-emerald-300 shrink-0" />
                      <span>{t(item.heDuration, item.enDuration)}</span>
                    </div>
                    <div className="bg-black/60 backdrop-blur-md px-3 py-1.5 rounded-full border border-white/20 flex items-center gap-1.5 text-white">
                      <Users className="w-3.5 h-3.5 text-emerald-300 shrink-0" />
                      <span>{t(item.heGroupType, item.enGroupType)}</span>
                    </div>
                  </div>
                </div>

                {/* Content Body */}
                <div className="p-5 sm:p-8 space-y-5 flex-1 flex flex-col justify-between">
                  <div className="space-y-4">
                    <div>
                      <h2 className="font-serif text-2xl font-semibold text-ink group-hover:text-brand transition-colors">
                        {title}
                      </h2>
                      <p className="text-sm text-ink-muted mt-1.5 leading-relaxed">
                        {t(item.heSubtitle, item.enSubtitle)}
                      </p>
                    </div>

                    {/* Warm Luxury Highlight Box */}
                    <div className="bg-amber-500/10 dark:bg-amber-400/10 border border-amber-600/20 dark:border-amber-400/25 rounded-2xl p-3.5 flex items-start gap-2.5 text-luxury text-xs sm:text-sm font-semibold">
                      <Sparkles className="w-4 h-4 shrink-0 mt-0.5" />
                      <span>{t(item.heHighlight, item.enHighlight)}</span>
                    </div>

                    {/* Bullet points */}
                    <div className="space-y-2 pt-1">
                      {features.map((feat, idx) => (
                        <div key={idx} className="flex items-center gap-2 text-xs sm:text-sm text-ink-muted">
                          <CheckCircle2 className="w-4 h-4 text-brand shrink-0" />
                          <span>{feat}</span>
                        </div>
                      ))}
                    </div>

                    {/* Suggested Destinations */}
                    <div className="pt-2 text-xs sm:text-sm text-ink-muted">
                      <span className="font-semibold text-ink">{t("יעדים מומלצים לחוויה זו: ", "Recommended destinations: ")}</span>
                      <span>{t(item.heSuggestedDestinations, item.enSuggestedDestinations)}</span>
                    </div>
                  </div>

                  {/* Plan Button */}
                  <div className="pt-5 border-t border-hairline">
                    <button
                      type="button"
                      onClick={() => handlePlanExperience(item)}
                      className="editorial-btn-primary w-full min-h-[44px] py-3.5 px-4 rounded-2xl text-sm font-semibold flex items-center justify-center gap-2 group/btn"
                    >
                      <span>{t("תכנן חופשה בסגנון זה עם AI", "Plan this style with AI")}</span>
                      <DirArrow className={`w-4 h-4 transition-transform shrink-0 ${locale === "en" ? "group-hover/btn:translate-x-1" : "group-hover/btn:-translate-x-1"}`} />
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>

        {/* Quality Guarantee Strip */}
        <section className="editorial-card rounded-3xl p-7 sm:p-10 text-center">
          <div className="max-w-3xl mx-auto space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-brand-soft text-brand border border-brand/20 flex items-center justify-center mx-auto">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <h3 className="font-serif text-2xl sm:text-3xl font-semibold text-ink">
              {t("הבטחת החוויה המושלמת של Wanderlust", "The Wanderlust Experience Guarantee")}
            </h3>
            <p className="text-sm text-ink-muted leading-relaxed">
              {t(
                "כל חוויה שסוכני ה-AI שלנו ממליצים עליה נבדקת מול מאגרי דירוגים מאומתים, ביקורות בזמן אמת וקריטריוני בטיחות בינלאומיים מחמירים.",
                "Every experience recommended by our AI agents is checked against verified rating databases, live reviews, and strict international safety standards."
              )}
            </p>
          </div>
        </section>
      </div>
    </EditorialPageShell>
  );
}
