"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import { useLocale } from "@/context/LocaleContext";
import {
  BookOpen,
  Clock,
  User,
  ArrowLeft,
  ArrowRight,
  Search,
  X,
} from "lucide-react";

interface BlogPost {
  id: string;
  heTitle: string;
  enTitle: string;
  heExcerpt: string;
  enExcerpt: string;
  heCategory: string;
  enCategory: string;
  image: string;
  heAuthor: string;
  enAuthor: string;
  heReadTime: string;
  enReadTime: string;
  heDate: string;
  enDate: string;
  heDestinationTarget: string;
  enDestinationTarget: string;
  tags: { key: string; he: string; en: string }[];
}

const BLOG_POSTS: BlogPost[] = [
  {
    id: "santorini-secrets",
    heTitle: "מדריך סנטוריני 2026: המקומות הסודיים שרוב התיירים מפספסים",
    enTitle: "Santorini 2026 Guide: Hidden Gems Most Travelers Miss",
    heExcerpt: "מעבר לכיפות הכחולות של אויה: כפרים ציוריים ללא עומס מבקרים, טברנות משפחתיות אותנטיות ושבילי הליכה המשקיפים ללוע הר הגעש.",
    enExcerpt: "Beyond Oia's blue domes: quiet cliffside villages, family-run tavernas, and panoramic caldera trails.",
    heCategory: "יעדים סודיים",
    enCategory: "Hidden Gems",
    image: "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?q=80&w=1200&auto=format&fit=crop",
    heAuthor: "צוות אדריכלי המסלול",
    enAuthor: "Itinerary Architects Team",
    heReadTime: "5 דק' קריאה",
    enReadTime: "5 min read",
    heDate: "ספטמבר 2026",
    enDate: "September 2026",
    heDestinationTarget: "סנטוריני, יוון",
    enDestinationTarget: "Santorini, Greece",
    tags: [
      { key: "greece", he: "יוון", en: "Greece" },
      { key: "sunsets", he: "שקיעות", en: "Sunsets" },
      { key: "romance", he: "רומנטיקה", en: "Romance" },
      { key: "locals", he: "סודות מקומיים", en: "Local Secrets" },
    ],
  },
  {
    id: "bali-luxury-budget",
    heTitle: "איך לחוות יוקרה עוצרת נשימה בבאלי מבלי לחרוג מהתקציב?",
    enTitle: "How to Experience Five-Star Luxury in Bali on a Smart Budget",
    heExcerpt: "סוכן התקציב שלנו חושף: וילות פרטיות עם בריכות אינפיניטי בג'ונגל, שפים פרטיים וטיפולי ספא יומיים במחיר של מלון פשוט באירופה.",
    enExcerpt: "Our budget specialist reveals private jungle infinity villas, personal chefs, and daily spa treatments for the cost of a mid-range hotel in Europe.",
    heCategory: "טיפים וחיסכון",
    enCategory: "Tips & Savings",
    image: "https://images.unsplash.com/photo-1537996194471-e657df975ab4?q=80&w=1200&auto=format&fit=crop",
    heAuthor: "מבקר התקציב הפיננסי",
    enAuthor: "Budget & Savings Advisor",
    heReadTime: "7 דק' קריאה",
    enReadTime: "7 min read",
    heDate: "אוגוסט 2026",
    enDate: "August 2026",
    heDestinationTarget: "באלי, אינדונזיה",
    enDestinationTarget: "Bali, Indonesia",
    tags: [
      { key: "bali", he: "באלי", en: "Bali" },
      { key: "villas", he: "וילות פרטיות", en: "Private Villas" },
      { key: "savings", he: "חיסכון חכם", en: "Smart Savings" },
      { key: "spa", he: "ספא", en: "Spa" },
    ],
  },
  {
    id: "swiss-trains-guide",
    heTitle: "האלפים השוויצריים: מדריך לרכבות הנוף הפנורמיות היפות בתבל",
    enTitle: "Swiss Alps: Guide to the World's Most Scenic Panoramic Trains",
    heExcerpt: "מסע ברכבת 'גליישר אקספרס' מצרמט לסנט מוריץ, חלונות תקרה פנורמיים ומעבר מעל 291 גשרים בלב הפסגות המושלגות.",
    enExcerpt: "Ride the Glacier Express from Zermatt to St. Moritz under glass-dome roofs across 291 alpine bridges.",
    heCategory: "מסלולים",
    enCategory: "Itineraries",
    image: "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop",
    heAuthor: "מומחה הטיסות והתחבורה",
    enAuthor: "Flights & Transit Specialist",
    heReadTime: "6 דק' קריאה",
    enReadTime: "6 min read",
    heDate: "יולי 2026",
    enDate: "July 2026",
    heDestinationTarget: "האלפים השוויצריים, שוויץ",
    enDestinationTarget: "Swiss Alps, Switzerland",
    tags: [
      { key: "switzerland", he: "שוויץ", en: "Switzerland" },
      { key: "trains", he: "רכבות נוף", en: "Scenic Trains" },
      { key: "nature", he: "טבע", en: "Nature" },
      { key: "alps", he: "אלפים", en: "Alps" },
    ],
  },
  {
    id: "maldives-off-season",
    heTitle: "האיים המלדיביים בעונות מעבר: איך לחסוך עד 40% על וילות מים?",
    enTitle: "Maldives Shoulder Season: How to Save up to 40% on Overwater Villas",
    heExcerpt: "מתי כדאי להזמין, איך להתנהל מול מזג האוויר הטרופי ומדוע עונות המעבר הן הסוד השמור ביותר של צוללנים וחובבי שקט.",
    enExcerpt: "When to book, how to plan around tropical showers, and why shoulder months are divers' best-kept secret.",
    heCategory: "טיפים וחיסכון",
    enCategory: "Tips & Savings",
    image: "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?q=80&w=1200&auto=format&fit=crop",
    heAuthor: "סוכן המלונות והתעופה",
    enAuthor: "Hotels & Aviation Agent",
    heReadTime: "4 דק' קריאה",
    enReadTime: "4 min read",
    heDate: "יוני 2026",
    enDate: "June 2026",
    heDestinationTarget: "האיים המלדיביים",
    enDestinationTarget: "Maldives",
    tags: [
      { key: "maldives", he: "המלדיביים", en: "Maldives" },
      { key: "water-villas", he: "וילות מים", en: "Water Villas" },
      { key: "shoulder", he: "עונות מעבר", en: "Shoulder Season" },
      { key: "diving", he: "צלילה", en: "Diving" },
    ],
  },
];

const BLOG_TAGS = [
  { key: "all", he: "כל הנושאים", en: "All Topics" },
  { key: "greece", he: "#יוון", en: "#Greece" },
  { key: "bali", he: "#באלי", en: "#Bali" },
  { key: "switzerland", he: "#שוויץ", en: "#Switzerland" },
  { key: "maldives", he: "#המלדיביים", en: "#Maldives" },
  { key: "savings", he: "#חיסכון חכם", en: "#SmartSavings" },
  { key: "sunsets", he: "#שקיעות", en: "#Sunsets" },
];

export default function BlogPage() {
  const router = useRouter();
  const { locale, dir, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;
  const [selectedTag, setSelectedTag] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const q = searchQuery.toLowerCase();
  const filteredPosts = BLOG_POSTS.filter((post) => {
    const matchesTag = selectedTag === "all" || post.tags.some((tag) => tag.key === selectedTag);
    const matchesSearch =
      post.heTitle.toLowerCase().includes(q) ||
      post.enTitle.toLowerCase().includes(q) ||
      post.heExcerpt.toLowerCase().includes(q) ||
      post.enExcerpt.toLowerCase().includes(q) ||
      post.tags.some((tag) => tag.he.toLowerCase().includes(q) || tag.en.toLowerCase().includes(q));
    return matchesTag && matchesSearch;
  });

  const handlePlanForArticle = (dest: string) => {
    router.push(`/?destination=${encodeURIComponent(dest)}#planner-form`);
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
            alt="Blog Background"
            fill
            unoptimized
            priority
            className="object-cover object-center"
          />
          <div className="absolute inset-0 bg-gradient-to-b from-black/75 via-black/50 to-black/80" />

          <div className="relative z-10 max-w-4xl mx-auto text-center space-y-5">
            <div className="inline-flex items-center gap-2 text-white text-xs font-semibold tracking-wider bg-white/15 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/25">
              <BookOpen className="w-4 h-4 shrink-0" />
              <span>{t("מגזין המטיילים של Wanderlust", "Wanderlust Travel Journal")}</span>
            </div>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-6xl font-semibold text-white tracking-tight leading-[1.1]">
              {t("סיפורים, טיפים והשראה מהעולם", "Stories, Tips & Global Inspiration")}
            </h1>

            <p className="text-white/90 text-sm sm:text-base max-w-2xl mx-auto leading-relaxed">
              {t(
                "מאמרים מעמיקים, המלצות סודיות ותובנות ייחודיות מתוך מיליוני נתוני טיסות, מלונות ומסלולים שנותחו על ידי סוכני ה-AI שלנו.",
                "In-depth guides, insider recommendations, and insights drawn from millions of flight, hotel, and itinerary data points analyzed by our AI agents."
              )}
            </p>

            {/* Search bar inside header */}
            <div className="max-w-xl mx-auto pt-3">
              <div className="bg-surface/95 backdrop-blur-md rounded-full p-1.5 ps-4 flex items-center gap-2 border border-hairline-strong shadow-lg">
                <Search className="w-4 h-4 text-ink-subtle shrink-0" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder={t("חפש כתבות לפי מילות מפתח, יעד או נושא...", "Search articles by keyword, destination, or topic...")}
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
      <div dir={dir} className="space-y-8 sm:space-y-12 min-w-0">
        {/* Tag Filters */}
        <div className="snap-strip no-scrollbar sm:flex sm:flex-wrap sm:overflow-visible items-center sm:justify-center gap-2.5 pb-1">
          {BLOG_TAGS.map((tagItem) => (
            <button
              key={tagItem.key}
              type="button"
              onClick={() => setSelectedTag(tagItem.key)}
              className={`shrink-0 whitespace-nowrap min-h-[44px] px-5 py-2.5 rounded-full text-xs sm:text-sm font-semibold transition-all ${
                selectedTag === tagItem.key
                  ? "editorial-btn-primary shadow-sm"
                  : "bg-surface hover:bg-elevated text-ink-muted border border-hairline"
              }`}
            >
              {t(tagItem.he, tagItem.en)}
            </button>
          ))}
        </div>

        {/* Blog Posts Grid */}
        {filteredPosts.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 lg:gap-8">
            {filteredPosts.map((post) => {
              const title = t(post.heTitle, post.enTitle);
              const targetDest = t(post.heDestinationTarget, post.enDestinationTarget);
              return (
                <article
                  key={post.id}
                  className="editorial-card rounded-3xl overflow-hidden transition-all duration-300 flex flex-col justify-between group min-w-0"
                >
                  {/* Cover Image */}
                  <div className="relative h-60 sm:h-64 w-full overflow-hidden">
                    <Image
                      src={post.image}
                      alt={title}
                      fill
                      unoptimized
                      className="object-cover group-hover:scale-105 transition-transform duration-700"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/20 to-transparent" />

                    {/* Category Badge */}
                    <div className="absolute top-4 start-4 bg-black/60 backdrop-blur-md px-3.5 py-1 rounded-full border border-white/20 text-xs font-semibold text-white">
                      {t(post.heCategory, post.enCategory)}
                    </div>

                    {/* Date & Read time */}
                    <div className="absolute bottom-4 start-4 flex items-center gap-2.5 text-xs text-white bg-black/60 px-3 py-1.5 rounded-full border border-white/15 backdrop-blur-md tabular-nums">
                      <span className="flex items-center gap-1.5">
                        <Clock className="w-3.5 h-3.5 text-emerald-300 shrink-0" />
                        {t(post.heReadTime, post.enReadTime)}
                      </span>
                      <span className="opacity-60">·</span>
                      <span>{t(post.heDate, post.enDate)}</span>
                    </div>
                  </div>

                  {/* Content Body */}
                  <div className="p-5 sm:p-8 space-y-5 flex-1 flex flex-col justify-between">
                    <div className="space-y-3">
                      <div className="flex items-center gap-2 text-xs text-ink-subtle font-medium">
                        <User className="w-3.5 h-3.5 text-brand shrink-0" />
                        <span>{t(post.heAuthor, post.enAuthor)}</span>
                      </div>

                      <h2 className="font-serif text-2xl font-semibold text-ink group-hover:text-brand transition-colors leading-snug">
                        {title}
                      </h2>

                      <p className="text-sm text-ink-muted leading-relaxed">
                        {t(post.heExcerpt, post.enExcerpt)}
                      </p>

                      {/* Tags */}
                      <div className="flex flex-wrap gap-1.5 pt-2">
                        {post.tags.map((tag) => (
                          <span
                            key={tag.key}
                            className="editorial-pill text-[11px] px-2.5 py-1 rounded-full bg-elevated text-ink-muted border border-hairline"
                          >
                            #{t(tag.he, tag.en)}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Plan Trip based on this article button */}
                    <div className="pt-5 border-t border-hairline flex flex-wrap items-center justify-between gap-3">
                      <button
                        type="button"
                        onClick={() => handlePlanForArticle(targetDest)}
                        className="editorial-btn-primary w-full sm:w-auto min-h-[44px] px-5 py-2.5 rounded-full text-xs sm:text-sm font-semibold flex items-center justify-center gap-2 group/btn"
                      >
                        <span>{t("תכנן מסלול ליעד זה עם AI", "Plan this destination with AI")}</span>
                        <DirArrow className={`w-3.5 h-3.5 transition-transform shrink-0 ${locale === "en" ? "group-hover/btn:translate-x-1" : "group-hover/btn:-translate-x-1"}`} />
                      </button>

                      <button
                        type="button"
                        onClick={() => handlePlanForArticle(targetDest)}
                        className="min-h-[44px] text-xs sm:text-sm text-ink-muted font-medium hover:text-brand transition mx-auto sm:mx-0 inline-flex items-center"
                      >
                        {t("קרא את המאמר המלא ◂", "Read full article ▸")}
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        ) : (
          <div className="editorial-card rounded-3xl p-10 text-center space-y-4">
            <p className="text-ink-muted text-sm">{t("לא נמצאו כתבות התואמות לחיפוש שלך.", "No articles match your search.")}</p>
            <button
              type="button"
              onClick={() => {
                setSelectedTag("all");
                setSearchQuery("");
              }}
              className="editorial-btn-primary min-h-[44px] px-6 py-2.5 rounded-full text-sm font-semibold"
            >
              {t("הצג את כל הכתבות", "Show all articles")}
            </button>
          </div>
        )}
      </div>
    </EditorialPageShell>
  );
}
