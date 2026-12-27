"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import {
  BookOpen,
  Clock,
  User,
  ArrowLeft,
  Search,
  X,
} from "lucide-react";

interface BlogPost {
  id: string;
  title: string;
  excerpt: string;
  category: string;
  image: string;
  author: string;
  readTime: string;
  date: string;
  destinationTarget: string;
  tags: string[];
}

const BLOG_POSTS: BlogPost[] = [
  {
    id: "santorini-secrets",
    title: "מדריך סנטוריני 2026: המקומות הסודיים שרוב התיירים מפספסים",
    excerpt: "מעבר לכיפות הכחולות של אויה: כפרים ציוריים ללא עומס מבקרים, טברנות משפחתיות אותנטיות ושבילי הליכה המשקיפים ללוע הר הגעש.",
    category: "יעדים סודיים",
    image: "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?q=80&w=1200&auto=format&fit=crop",
    author: "צוות אדריכלי המסלול",
    readTime: "5 דק' קריאה",
    date: "ספטמבר 2026",
    destinationTarget: "סנטוריני, יוון",
    tags: ["יוון", "שקיעות", "רומנטיקה", "סודות מקומיים"],
  },
  {
    id: "bali-luxury-budget",
    title: "איך לחוות יוקרה עוצרת נשימה בבאלי מבלי לחרוג מהתקציב?",
    excerpt: "סוכן התקציב שלנו חושף: וילות פרטיות עם בריכות אינפיניטי בג'ונגל, שפים פרטיים וטיפולי ספא יומיים במחיר של מלון פשוט באירופה.",
    category: "טיפים וחיסכון",
    image: "https://images.unsplash.com/photo-1537996194471-e657df975ab4?q=80&w=1200&auto=format&fit=crop",
    author: "מבקר התקציב הפיננסי",
    readTime: "7 דק' קריאה",
    date: "אוגוסט 2026",
    destinationTarget: "באלי, אינדונזיה",
    tags: ["באלי", "וילות פרטיות", "חיסכון חכם", "ספא"],
  },
  {
    id: "swiss-trains-guide",
    title: "האלפים השוויצריים: מדריך לרכבות הנוף הפנורמיות היפות בתבל",
    excerpt: "מסע ברכבת 'גליישר אקספרס' מצרמט לסנט מוריץ, חלונות תקרה פנורמיים ומעבר מעל 291 גשרים בלב הפסגות המושלגות.",
    category: "מסלולים",
    image: "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop",
    author: "מומחה הטיסות והתחבורה",
    readTime: "6 דק' קריאה",
    date: "יולי 2026",
    destinationTarget: "האלפים השוויצריים, שוויץ",
    tags: ["שוויץ", "רכבות נוף", "טבע", "אלפים"],
  },
  {
    id: "maldives-off-season",
    title: "האיים המלדיביים בעונות מעבר: איך לחסוך עד 40% על וילות מים?",
    excerpt: "מתי כדאי להזמין, איך להתנהל מול מזג האוויר הטרופי ומדוע עונות המעבר הן הסוד השמור ביותר של צוללנים וחובבי שקט.",
    category: "טיפים וחיסכון",
    image: "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?q=80&w=1200&auto=format&fit=crop",
    author: "סוכן המלונות והתעופה",
    readTime: "4 דק' קריאה",
    date: "יוני 2026",
    destinationTarget: "האיים המלדיביים",
    tags: ["המלדיביים", "וילות מים", "עונות מעבר", "צלילה"],
  },
];

const BLOG_TAGS = ["all", "יוון", "באלי", "שוויץ", "המלדיביים", "חיסכון חכם", "שקיעות"];

export default function BlogPage() {
  const router = useRouter();
  const [selectedTag, setSelectedTag] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const filteredPosts = BLOG_POSTS.filter((post) => {
    const matchesTag = selectedTag === "all" || post.tags.includes(selectedTag);
    const matchesSearch =
      post.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      post.excerpt.toLowerCase().includes(searchQuery.toLowerCase()) ||
      post.tags.some((t) => t.toLowerCase().includes(searchQuery.toLowerCase()));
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
          dir="rtl"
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
              <span>מגזין המטיילים של Wanderlust</span>
            </div>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-6xl font-semibold text-white tracking-tight leading-[1.1]">
              סיפורים, טיפים והשראה מהעולם
            </h1>

            <p className="text-white/90 text-sm sm:text-base max-w-2xl mx-auto leading-relaxed">
              מאמרים מעמיקים, המלצות סודיות ותובנות ייחודיות מתוך מיליוני נתוני טיסות, מלונות ומסלולים שנותחו על ידי סוכני ה-AI שלנו.
            </p>

            {/* Search bar inside header */}
            <div className="max-w-xl mx-auto pt-3">
              <div className="bg-surface/95 backdrop-blur-md rounded-full p-1.5 ps-4 flex items-center gap-2 border border-hairline-strong shadow-lg">
                <Search className="w-4 h-4 text-ink-subtle shrink-0" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="חפש כתבות לפי מילות מפתח, יעד או נושא..."
                  className="w-full min-h-[44px] bg-transparent px-2 py-2 text-sm text-ink placeholder:text-ink-subtle focus:outline-none text-start"
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => setSearchQuery("")}
                    aria-label="נקה חיפוש"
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
      <div dir="rtl" className="space-y-8 sm:space-y-12 min-w-0">
        {/* Tag Filters */}
        <div className="snap-strip no-scrollbar sm:flex sm:flex-wrap sm:overflow-visible items-center sm:justify-center gap-2.5 pb-1">
          {BLOG_TAGS.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setSelectedTag(t)}
              className={`shrink-0 whitespace-nowrap min-h-[44px] px-5 py-2.5 rounded-full text-xs sm:text-sm font-semibold transition-all ${
                selectedTag === t
                  ? "editorial-btn-primary shadow-sm"
                  : "bg-surface hover:bg-elevated text-ink-muted border border-hairline"
              }`}
            >
              {t === "all" ? "כל הנושאים" : `#${t}`}
            </button>
          ))}
        </div>

        {/* Blog Posts Grid */}
        {filteredPosts.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 lg:gap-8">
            {filteredPosts.map((post) => (
              <article
                key={post.id}
                className="editorial-card rounded-3xl overflow-hidden transition-all duration-300 flex flex-col justify-between group min-w-0"
              >
                {/* Cover Image */}
                <div className="relative h-60 sm:h-64 w-full overflow-hidden">
                  <Image
                    src={post.image}
                    alt={post.title}
                    fill
                    unoptimized
                    className="object-cover group-hover:scale-105 transition-transform duration-700"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/20 to-transparent" />

                  {/* Category Badge */}
                  <div className="absolute top-4 start-4 bg-black/60 backdrop-blur-md px-3.5 py-1 rounded-full border border-white/20 text-xs font-semibold text-white">
                    {post.category}
                  </div>

                  {/* Date & Read time */}
                  <div className="absolute bottom-4 start-4 flex items-center gap-2.5 text-xs text-white bg-black/60 px-3 py-1.5 rounded-full border border-white/15 backdrop-blur-md tabular-nums">
                    <span className="flex items-center gap-1.5">
                      <Clock className="w-3.5 h-3.5 text-emerald-300 shrink-0" />
                      {post.readTime}
                    </span>
                    <span className="opacity-60">·</span>
                    <span>{post.date}</span>
                  </div>
                </div>

                {/* Content Body */}
                <div className="p-5 sm:p-8 space-y-5 flex-1 flex flex-col justify-between">
                  <div className="space-y-3">
                    <div className="flex items-center gap-2 text-xs text-ink-subtle font-medium">
                      <User className="w-3.5 h-3.5 text-brand shrink-0" />
                      <span>{post.author}</span>
                    </div>

                    <h2 className="font-serif text-2xl font-semibold text-ink group-hover:text-brand transition-colors leading-snug">
                      {post.title}
                    </h2>

                    <p className="text-sm text-ink-muted leading-relaxed">
                      {post.excerpt}
                    </p>

                    {/* Tags */}
                    <div className="flex flex-wrap gap-1.5 pt-2">
                      {post.tags.map((tag, idx) => (
                        <span
                          key={idx}
                          className="editorial-pill text-[11px] px-2.5 py-1 rounded-full bg-elevated text-ink-muted border border-hairline"
                        >
                          #{tag}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Plan Trip based on this article button */}
                  <div className="pt-5 border-t border-hairline flex flex-wrap items-center justify-between gap-3">
                    <button
                      type="button"
                      onClick={() => handlePlanForArticle(post.destinationTarget)}
                      className="editorial-btn-primary w-full sm:w-auto min-h-[44px] px-5 py-2.5 rounded-full text-xs sm:text-sm font-semibold flex items-center justify-center gap-2 group/btn"
                    >
                      <span>תכנן מסלול ליעד זה עם AI</span>
                      <ArrowLeft className="w-3.5 h-3.5 group-hover/btn:-translate-x-1 transition-transform shrink-0" />
                    </button>

                    <button
                      type="button"
                      onClick={() => handlePlanForArticle(post.destinationTarget)}
                      className="min-h-[44px] text-xs sm:text-sm text-ink-muted font-medium hover:text-brand transition mx-auto sm:mx-0 inline-flex items-center"
                    >
                      קרא את המאמר המלא ◂
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="editorial-card rounded-3xl p-10 text-center space-y-4">
            <p className="text-ink-muted text-sm">לא נמצאו כתבות התואמות לחיפוש שלך.</p>
            <button
              type="button"
              onClick={() => {
                setSelectedTag("all");
                setSearchQuery("");
              }}
              className="editorial-btn-primary min-h-[44px] px-6 py-2.5 rounded-full text-sm font-semibold"
            >
              הצג את כל הכתבות
            </button>
          </div>
        )}
      </div>
    </EditorialPageShell>
  );
}
