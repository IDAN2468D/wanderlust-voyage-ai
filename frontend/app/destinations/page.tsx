"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import { useLocale } from "@/context/LocaleContext";
import {
  MapPin,
  Star,
  ArrowLeft,
  ArrowRight,
  Sparkles,
  Calendar,
  DollarSign,
  Compass,
  Search,
  X,
} from "lucide-react";
import { useCurrency } from "@/context/CurrencyContext";

interface DestinationItem {
  id: string;
  heName: string;
  enName: string;
  heCountry: string;
  enCountry: string;
  category: "tropical" | "europe" | "nature" | "asia";
  rating: number;
  reviewsCount: number;
  image: string;
  priceFrom: number;
  heBestSeason: string;
  enBestSeason: string;
  heDescription: string;
  enDescription: string;
  tags: { he: string; en: string }[];
}

const DESTINATIONS_DATA: DestinationItem[] = [
  {
    id: "santorini",
    heName: "סנטוריני",
    enName: "Santorini",
    heCountry: "יוון",
    enCountry: "Greece",
    category: "europe",
    rating: 4.9,
    reviewsCount: 340,
    image: "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?q=80&w=1200&auto=format&fit=crop",
    priceFrom: 1850,
    heBestSeason: "מאי - אוקטובר",
    enBestSeason: "May – Oct",
    heDescription: "בתים לבנים בוהקים, כיפות כחולות המשקיפות אל לוע הר הגעש והשקיעות המפורסמות בעולם.",
    enDescription: "Whitewashed cliffside homes, blue domes overlooking the volcanic caldera, and iconic sunsets.",
    tags: [
      { he: "רומנטיקה", en: "Romance" },
      { he: "נופי ים", en: "Sea Views" },
      { he: "קולינריה ים-תיכונית", en: "Mediterranean Food" },
      { he: "מלונות מערה", en: "Cave Hotels" },
    ],
  },
  {
    id: "maldives",
    heName: "האיים המלדיביים",
    enName: "Maldives",
    heCountry: "האוקיינוס ההודי",
    enCountry: "Indian Ocean",
    category: "tropical",
    rating: 4.95,
    reviewsCount: 520,
    image: "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?q=80&w=1200&auto=format&fit=crop",
    priceFrom: 3200,
    heBestSeason: "נובמבר - אפריל",
    enBestSeason: "Nov – Apr",
    heDescription: "וילות יוקרה על המים, לגונות טורקיז צלולות ועולם תת-ימי עשיר בשוניות אלמוגים נדירות.",
    enDescription: "Luxury overwater villas, crystal-clear turquoise lagoons, and vibrant coral reefs.",
    tags: [
      { he: "יוקרה אולטימטיבית", en: "Ultra Luxury" },
      { he: "שנורקלינג וצלילה", en: "Snorkeling & Diving" },
      { he: "שלווה מוחלטת", en: "Pure Serenity" },
      { he: "ירח דבש", en: "Honeymoon" },
    ],
  },
  {
    id: "swiss_alps",
    heName: "האלפים השוויצריים",
    enName: "Swiss Alps",
    heCountry: "שוויץ",
    enCountry: "Switzerland",
    category: "nature",
    rating: 4.85,
    reviewsCount: 290,
    image: "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop",
    priceFrom: 2400,
    heBestSeason: "יוני - ספטמבר (או דצמבר-מרץ לסקי)",
    enBestSeason: "Jun – Sep (Ski: Dec – Mar)",
    heDescription: "פסגות דרמטיות, אגמי טורקיז אלפיניים, רכבות פנורמיות וכפרי עץ ציוריים בלב הטבע.",
    enDescription: "Dramatic peaks, turquoise alpine lakes, panoramic trains, and charming timber villages.",
    tags: [
      { he: "טרקים וטבע", en: "Hiking & Nature" },
      { he: "סקי", en: "Ski" },
      { he: "רכבות נוף", en: "Scenic Trains" },
      { he: "אוויר פסגות", en: "Alpine Air" },
    ],
  },
  {
    id: "bali",
    heName: "באלי",
    enName: "Bali",
    heCountry: "אינדונזיה",
    enCountry: "Indonesia",
    category: "asia",
    rating: 4.88,
    reviewsCount: 610,
    image: "https://images.unsplash.com/photo-1537996194471-e657df975ab4?q=80&w=1200&auto=format&fit=crop",
    priceFrom: 1450,
    heBestSeason: "אפריל - אוקטובר",
    enBestSeason: "Apr – Oct",
    heDescription: "מקדשים עתיקים, טרסות אורז ירוקות עד האופק, גלישת גלים ותרבות רוחנית מרגיעה.",
    enDescription: "Ancient temples, emerald rice terraces, surf breaks, and restorative spiritual culture.",
    tags: [
      { he: "תרבות ומקדשים", en: "Culture & Temples" },
      { he: "וילות פרטיות", en: "Private Villas" },
      { he: "ספא ויוגה", en: "Spa & Yoga" },
      { he: "גלישה", en: "Surf" },
    ],
  },
  {
    id: "amalfi",
    heName: "חוף אמאלפי וקאפרי",
    enName: "Amalfi Coast & Capri",
    heCountry: "איטליה",
    enCountry: "Italy",
    category: "europe",
    rating: 4.92,
    reviewsCount: 410,
    image: "https://images.unsplash.com/photo-1533105079780-92b9be482077?q=80&w=1200&auto=format&fit=crop",
    priceFrom: 2100,
    heBestSeason: "מאי - ספטמבר",
    enBestSeason: "May – Sep",
    heDescription: "מצוקים תלולים הנושקים לים הטירני, מטעי לימונים ריחניים ופסטה טרייה בכפרים תלויים.",
    enDescription: "Steep cliffs above the Tyrrhenian Sea, fragrant lemon groves, and fresh pasta in hilltop villages.",
    tags: [
      { he: "קולינריה עילית", en: "Fine Dining" },
      { he: "יאכטות", en: "Yachts" },
      { he: "נופים דרמטיים", en: "Dramatic Views" },
      { he: "היסטוריה", en: "History" },
    ],
  },
  {
    id: "kyoto",
    heName: "קיוטו וטוקיו",
    enName: "Kyoto & Tokyo",
    heCountry: "יפן",
    enCountry: "Japan",
    category: "asia",
    rating: 4.96,
    reviewsCount: 780,
    image: "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?q=80&w=1200&auto=format&fit=crop",
    priceFrom: 2900,
    heBestSeason: "מרץ - מאי / אוקטובר - נובמבר",
    enBestSeason: "Mar – May / Oct – Nov",
    heDescription: "שילוב מהפנט בין עתידנות טכנולוגית לבין גני זן שלווים, מקדשי שינטו ואירוח מסורתי.",
    enDescription: "A mesmerizing blend of futuristic cityscapes, serene Zen gardens, Shinto shrines, and warm hospitality.",
    tags: [
      { he: "מסורת מול קידמה", en: "Tradition & Tech" },
      { he: "גורמה יפני", en: "Japanese Dining" },
      { he: "מקדשים עתיקים", en: "Ancient Temples" },
      { he: "רכבות מהירות", en: "Bullet Trains" },
    ],
  },
];

const CATEGORIES = [
  { id: "all", he: "כל היעדים", en: "All Destinations" },
  { id: "tropical", he: "🏝️ איים טרופיים וחופים", en: "🏝️ Tropical Islands" },
  { id: "europe", he: "🏛️ אירופה קלאסית", en: "🏛️ Classic Europe" },
  { id: "nature", he: "🏔️ הרים וטבע פראי", en: "🏔️ Mountains & Nature" },
  { id: "asia", he: "⛩️ אסיה והמזרח", en: "⛩️ Asia & East" },
];

export default function DestinationsPage() {
  const router = useRouter();
  const { formatPrice } = useCurrency();
  const { locale, dir, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;
  const [activeCategory, setActiveCategory] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const q = searchQuery.toLowerCase();
  const filteredDestinations = DESTINATIONS_DATA.filter((dest) => {
    const matchesCategory = activeCategory === "all" || dest.category === activeCategory;
    const matchesQuery =
      dest.heName.toLowerCase().includes(q) ||
      dest.enName.toLowerCase().includes(q) ||
      dest.heCountry.toLowerCase().includes(q) ||
      dest.enCountry.toLowerCase().includes(q) ||
      dest.tags.some((tag) => tag.he.toLowerCase().includes(q) || tag.en.toLowerCase().includes(q));
    return matchesCategory && matchesQuery;
  });

  const handlePlanWithAI = (destName: string, country: string) => {
    const fullDest = `${destName}, ${country}`;
    router.push(`/?destination=${encodeURIComponent(fullDest)}#planner-form`);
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
            src="/images/hero-bg.jpg"
            alt="Destinations background"
            fill
            unoptimized
            priority
            className="object-cover object-center"
          />
          <div className="absolute inset-0 bg-gradient-to-b from-black/70 via-black/50 to-black/75" />

          <div className="relative z-10 max-w-4xl mx-auto text-center space-y-5">
            <div className="inline-flex items-center gap-2 text-white text-xs font-semibold tracking-wider bg-white/15 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/25">
              <Compass className="w-4 h-4 shrink-0" />
              <span>{t("העולם בכף ידך", "The world at your fingertips")}</span>
            </div>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-6xl font-semibold text-white tracking-tight leading-[1.1]">
              {t("יעדים נבחרים בעולם", "Curated Global Destinations")}
            </h1>

            <p className="text-white/90 text-sm sm:text-base max-w-2xl mx-auto leading-relaxed">
              {t(
                "מאיי טורקיז בודדים ועד פסגות אלפיניות מושלגות. בחר את היעד המושלם עבורך, וסוכני ה-AI שלנו ירכיבו תוכנית מפורטת המותאמת לתקציב ולהעדפות שלך.",
                "From secluded turquoise islands to snowy alpine peaks. Pick your dream destination and our AI agents will craft a tailored plan matching your budget and style."
              )}
            </p>

            {/* Search bar inside hero */}
            <div className="max-w-xl mx-auto pt-3">
              <div className="bg-surface/95 backdrop-blur-md rounded-full p-1.5 ps-4 flex items-center gap-2 border border-hairline-strong shadow-lg">
                <Search className="w-4 h-4 text-ink-subtle shrink-0" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder={t("חפש לפי יעד, מדינה, או עניין (סקי, רומנטיקה, צלילה)...", "Search by destination, country, or interest (ski, romance, diving)...")}
                  className="w-full min-h-[44px] bg-transparent px-2 py-2 text-sm text-ink placeholder:text-ink-subtle focus:outline-none text-start"
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => setSearchQuery("")}
                    aria-label={t("נקה חיפוש", "Clear search")}
                    className="min-h-[44px] min-w-[44px] rounded-full flex items-center justify-center text-ink-muted hover:text-ink hover:bg-elevated transition shrink-0"
                  >
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>
            </div>
          </div>
        </section>
      }
    >
      <div dir={dir} className="space-y-8 sm:space-y-10 min-w-0">
        {/* Category Filters */}
        <div className="snap-strip no-scrollbar sm:flex sm:flex-wrap sm:overflow-visible items-center sm:justify-center gap-2.5 sm:gap-3 pb-1">
          {CATEGORIES.map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => setActiveCategory(cat.id)}
              className={`shrink-0 whitespace-nowrap min-h-[44px] px-5 py-2.5 rounded-full text-xs sm:text-sm font-semibold transition-all ${
                activeCategory === cat.id
                  ? "editorial-btn-primary shadow-sm"
                  : "bg-surface hover:bg-elevated text-ink-muted border border-hairline"
              }`}
            >
              {t(cat.he, cat.en)}
            </button>
          ))}
        </div>

        {/* Results Counter */}
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs sm:text-sm text-ink-muted border-b border-hairline pb-4">
          <span>
            {t("נמצאו ", "Showing ")}
            <strong className="text-ink tabular-nums">{filteredDestinations.length}</strong>
            {t(" יעדים מובילים", " top destinations")}
          </span>
          <span className="flex items-center gap-1.5 text-brand font-medium">
            <Sparkles className="w-4 h-4 shrink-0" />
            {t('מחושב ומותאם אישית ע"י בינה מלאכותית', "Personalized and priced by AI")}
          </span>
        </div>

        {/* Destinations Grid */}
        {filteredDestinations.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 lg:gap-8">
            {filteredDestinations.map((dest) => {
              const name = t(dest.heName, dest.enName);
              const country = t(dest.heCountry, dest.enCountry);
              return (
                <article
                  key={dest.id}
                  className="editorial-card rounded-3xl overflow-hidden group transition-all duration-300 flex flex-col justify-between min-w-0"
                >
                  {/* Image Container */}
                  <div className="relative h-60 sm:h-64 w-full overflow-hidden">
                    <Image
                      src={dest.image}
                      alt={name}
                      fill
                      unoptimized
                      className="object-cover group-hover:scale-105 transition-transform duration-700"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/20 to-transparent" />

                    {/* Rating Badge */}
                    <div
                      dir="ltr"
                      className="absolute top-4 end-4 bg-black/60 backdrop-blur-md px-3 py-1 rounded-full border border-white/20 flex items-center gap-1.5 text-xs font-semibold text-white tabular-nums"
                    >
                      <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400 shrink-0" />
                      <span>{dest.rating}</span>
                      <span className="text-[11px] text-white/75">({dest.reviewsCount})</span>
                    </div>

                    {/* Country Badge */}
                    <div className="absolute bottom-4 start-4 flex items-center gap-1.5 text-white">
                      <MapPin className="w-4 h-4 text-emerald-300 shrink-0" />
                      <span className="text-sm font-semibold">{country}</span>
                    </div>
                  </div>

                  {/* Card Body */}
                  <div className="p-5 sm:p-6 space-y-4 flex-1 flex flex-col justify-between">
                    <div className="space-y-3">
                      <h2 className="font-serif text-2xl font-semibold text-ink group-hover:text-brand transition-colors">
                        {name}
                      </h2>
                      <p className="text-sm text-ink-muted leading-relaxed">
                        {t(dest.heDescription, dest.enDescription)}
                      </p>

                      {/* Metadata Chips */}
                      <div className="grid grid-cols-2 gap-2.5 pt-2 text-xs">
                        <div className="bg-elevated p-2.5 rounded-xl border border-hairline flex items-center gap-1.5 text-ink-muted min-w-0">
                          <DollarSign className="w-3.5 h-3.5 text-brand shrink-0" />
                          <span className="truncate">
                            {t("החל מ-", "From ")}
                            <strong dir="ltr" className="text-ink tabular-nums ms-1">
                              {formatPrice(dest.priceFrom)}
                            </strong>
                          </span>
                        </div>
                        <div className="bg-elevated p-2.5 rounded-xl border border-hairline flex items-center gap-1.5 text-ink-muted min-w-0">
                          <Calendar className="w-3.5 h-3.5 text-brand shrink-0" />
                          <span className="truncate">{t(dest.heBestSeason, dest.enBestSeason)}</span>
                        </div>
                      </div>

                      {/* Tags */}
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {dest.tags.map((tag, idx) => (
                          <span
                            key={idx}
                            className="editorial-pill text-[11px] px-2.5 py-1 rounded-full bg-elevated text-ink-muted border border-hairline"
                          >
                            #{t(tag.he, tag.en)}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Plan Trip CTA */}
                    <div className="pt-5 border-t border-hairline">
                      <button
                        type="button"
                        onClick={() => handlePlanWithAI(name, country)}
                        className="editorial-btn-primary w-full min-h-[44px] py-3 px-4 rounded-2xl text-sm font-semibold flex items-center justify-center gap-2 group/btn"
                      >
                        <span>{t("תכנן טיול ליעד זה עם AI", "Plan this destination with AI")}</span>
                        <DirArrow className={`w-4 h-4 transition-transform shrink-0 ${locale === "en" ? "group-hover/btn:translate-x-1" : "group-hover/btn:-translate-x-1"}`} />
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        ) : (
          <div className="editorial-card rounded-3xl p-10 text-center space-y-4">
            <p className="text-ink-muted text-sm">{t("לא נמצאו יעדים התואמים לחיפוש שלך.", "No destinations match your search.")}</p>
            <button
              type="button"
              onClick={() => {
                setActiveCategory("all");
                setSearchQuery("");
              }}
              className="editorial-btn-primary min-h-[44px] px-6 py-2.5 rounded-full text-sm font-semibold"
            >
              {t("הצג את כל היעדים", "Show all destinations")}
            </button>
          </div>
        )}

        {/* Custom Destination Banner */}
        <section className="editorial-card rounded-3xl p-7 sm:p-12 text-center relative overflow-hidden my-6 sm:my-10">
          <div className="absolute inset-0 bg-gradient-to-l from-brand-soft via-transparent to-brand-soft/60 pointer-events-none" />
          <div className="relative z-10 max-w-2xl mx-auto space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-brand-soft text-brand border border-brand/20 flex items-center justify-center mx-auto">
              <Sparkles className="w-6 h-6" />
            </div>
            <h2 className="font-serif text-2xl sm:text-4xl font-semibold text-ink">
              {t("לא מצאת את היעד שחלמת עליו?", "Didn't see your dream destination?")}
            </h2>
            <p className="text-sm text-ink-muted leading-relaxed">
              {t(
                "סוכני ה-AI שלנו מסוגלים לחקור, לתכנן ולמצוא טיסות ומלונות עבור כל עיר, כפר או שמורת טבע בכל רחבי הגלובוס.",
                "Our AI agents can research, plan, and price flights and stays for any city, village, or national park worldwide."
              )}
            </p>
            <div className="pt-2">
              <button
                type="button"
                onClick={() => router.push("/#planner-form")}
                className="editorial-btn-primary w-full sm:w-auto min-h-[48px] px-8 py-3.5 rounded-full text-sm font-semibold inline-flex items-center justify-center gap-2"
              >
                <span>{t("הזן יעד אישי במערכת", "Enter a custom destination")}</span>
                <DirArrow className="w-4 h-4 shrink-0" />
              </button>
            </div>
          </div>
        </section>
      </div>
    </EditorialPageShell>
  );
}
