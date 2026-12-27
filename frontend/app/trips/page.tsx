"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import {
  Calendar,
  ArrowLeft,
  Sparkles,
  Plane,
  Building2,
  MapPin,
  ChevronDown,
  ChevronUp,
  CreditCard,
} from "lucide-react";
import { useCurrency } from "@/context/CurrencyContext";
import { BookingPaymentModal } from "@/components/BookingPaymentModal";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";

interface SampleTrip {
  id: string;
  title: string;
  destination: string;
  country: string;
  days: number;
  totalBudget: number;
  image: string;
  flightEst: number;
  hotelEst: number;
  style: string;
  itineraryDays: { day: number; title: string; desc: string }[];
}

const TRIPS_DATA: SampleTrip[] = [
  {
    id: "bali-10-days",
    title: "באלי הקסומה: ג'ונגלים, מקדשים ווילות מבודדות",
    destination: "באלי",
    country: "אינדונזיה",
    days: 10,
    totalBudget: 1450,
    image: "https://images.unsplash.com/photo-1537996194471-e657df975ab4?q=80&w=1200&auto=format&fit=crop",
    flightEst: 620,
    hotelEst: 510,
    style: "יוקרה קלה / טבע",
    itineraryDays: [
      { day: 1, title: "נחיתה בדנפסאר והעברה לאובוד", desc: "התמקמות בריזורט בוטיק בין טרסות האורז וטיפול ספא מסורתי." },
      { day: 2, title: "יער הקופים ושוק האמנים באובוד", desc: "סיור בוקר בשוק המקומי, ביקור ביער הקופים הקדוש וארוחת שף מקומית." },
      { day: 3, title: "מפלי טיבומנה ומקדש טירתה אמפול", desc: "טבילה במעיינות המרפא הקדושים ורחצה במפלים נסתרים בג'ונגל." },
      { day: 4, title: "טרק זריחה להר הגעש באטור", desc: "עלייה מודרכת לקראת הזריחה עם ארוחת בוקר חמה על הפסגה." },
      { day: 5, title: "מעבר לחופי צ'אנגו וסמיניאק", desc: "סדנת גלישת גלים ראשונה ושקיעה מול מועדוני החוף המפורסמים." },
      { day: 6, title: "שייט לאי נוסה פנידה", desc: "תצפית על מפרץ קלינגקינג (צוק הדינוזאור) ושנורקלינג בלגונת קריסטל." },
      { day: 7, title: "מקדש אולוואטו ומופע קצ'אק", desc: "מקדש עתיק על שפת צוק דרמטי מעל האוקיינוס ומופע אש מסורתי בשקיעה." },
      { day: 8, title: "יום פינוק וספא בוילה פרטית", desc: "עיסוי באלינזי בארבע ידיים, אמבט פרחים מרגיע וזמן חופשי לבריכה." },
      { day: 9, title: "קניות בוטיק וסדנת בישול מקומית", desc: "רכישת עבודות עץ ובדים אינדונזיים וסדנת הכנת נסי גורנג אותנטי." },
      { day: 10, title: "קפה אחרון מול האוקיינוס וטיסה חזרה", desc: "צ'ק אאוט נינוח, העברה לשדה התעופה וטיסה הביתה." },
    ],
  },
  {
    id: "swiss-7-days",
    title: "האלפים השוויצריים: פסגות, קרחונים ורכבות נוף",
    destination: "האלפים השוויצריים",
    country: "שוויץ",
    days: 7,
    totalBudget: 2400,
    image: "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop",
    flightEst: 430,
    hotelEst: 1180,
    style: "נופים פנורמיים / טבע",
    itineraryDays: [
      { day: 1, title: "נחיתה בציריך ונסיעה ללוצרן", desc: "שייט באגם לוצרן, גשר הקאפלה ההיסטורי ולינה במלון המשקיף למים." },
      { day: 2, title: "הר פילאטוס ברכבת השיניים התלולה בעולם", desc: "עלייה פנורמית לפסגה, תצפית אלפינית וירידה ברכבל כבלים." },
      { day: 3, title: "אינטרלאקן ועמק לאוטרברונן", desc: "עמק 72 המפלים שהיווה השראה לשר הטבעות, רכבל למירן." },
      { day: 4, title: "יונגפראויוך - 'גג אירופה'", desc: "תחנת הרכבת הגבוהה ביותר באירופה, ארמון קרח ותצפית קרחון אלטש." },
      { day: 5, title: "נסיעה ברכבת המפורסמת לצרמט", desc: "עיירה ציורית ללא מכוניות מנוע למרגלות פסגת המטרהורן האגדית." },
      { day: 6, title: "תצפית גורנרגראט וספא אלפיני", desc: "רכבת הרים לגורנרגראט מול 29 פסגות בנות 4,000 מטר ורגיעה בסאונה." },
      { day: 7, title: "טעימות שוקולד וגבינות בדרך לשדה התעופה", desc: "חזרה ברכבת נוחה לנמל התעופה בציריך וטיסה חזרה." },
    ],
  },
  {
    id: "santorini-5-days",
    title: "סנטוריני: שקיעות בלתי נשכחות ונופי קלדרה",
    destination: "סנטוריני",
    country: "יוון",
    days: 5,
    totalBudget: 1850,
    image: "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?q=80&w=1200&auto=format&fit=crop",
    flightEst: 390,
    hotelEst: 850,
    style: "רומנטיקה ובוטיק",
    itineraryDays: [
      { day: 1, title: "נחיתה והגעה לוילה באויה (Oia)", desc: "קבלת פנים עם יין מקומי, צפייה בשקיעה המפורסמת ממרפסת פרטית." },
      { day: 2, title: "שביל ההליכה בין פירה לאויה", desc: "מסלול הליכה פנורמי מרהיב לאורך שפת הקלדרה של הר הגעש." },
      { day: 3, title: "שייט קטמרן פרטי סביב הר הגעש", desc: "טבילה במעיינות חמים גופרתיים, ארוחת ברביקיו יוונית על הסיפון." },
      { day: 4, title: "הכפר פירגוס וטעימות יקבים מקומיים", desc: "סיור בכפר עתיק שקט, טעימת יינות אסירטיקו בליווי גבינות מקומיות." },
      { day: 5, title: "חוף החול האדום וטיסה חזרה", desc: "שחייה אחרונה במי הטורקיז, ארוחת צהריים בטברנה מקומית והמראה." },
    ],
  },
  {
    id: "maldives-6-days",
    title: "האיים המלדיביים: וילת מים פרטית ושלווה אבסולוטית",
    destination: "האיים המלדיביים",
    country: "האוקיינוס ההודי",
    days: 6,
    totalBudget: 3200,
    image: "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?q=80&w=1200&auto=format&fit=crop",
    flightEst: 850,
    hotelEst: 1650,
    style: "יוקרה עילאית",
    itineraryDays: [
      { day: 1, title: "נחיתה במאלה וטיסה במטוס ימי לריזורט", desc: "נוף עוצר נשימה של האטולים מהאוויר וצ'ק-אין בוילה מעל המים." },
      { day: 2, title: "שנורקלינג ישירות ממרפסת הוילה", desc: "מפגש עם צבי ים ושוניות אלמוגים צבעוניות ממש מתחת לחדר." },
      { day: 3, title: "שייט שקיעה וצפייה בלהקות דולפינים", desc: "שמפניה על הסיפון בעוד עשרות דולפינים מקפצים לצד החרטום." },
      { day: 4, title: "ארוחת ערב פרטית תחת הכוכבים על החוף", desc: "שולחן אינטימי בחול הלבן עם שף פרטי ופירות ים טריים." },
      { day: 5, title: "טיפול ספא זוגי בחדר עם רצפת זכוכית שקופה", desc: "רגיעה מוחלטת תוך כדי צפייה בדגים השוחים מתחת למיטת הטיפולים." },
      { day: 6, title: "ארוחת בוקר צפה בבריכה וטיסה חזרה", desc: "ארוחת בוקר מוגשת במגש צף בבריכת הוילה, פרידה מהאי והמראה." },
    ],
  },
];

export default function TripsPage() {
  const router = useRouter();
  const { formatPrice } = useCurrency();
  const [expandedTripId, setExpandedTripId] = useState<string | null>("bali-10-days");
  const [bookingTrip, setBookingTrip] = useState<SampleTrip | null>(null);

  const toggleExpand = (id: string) => {
    setExpandedTripId((prev) => (prev === id ? null : id));
  };

  const handleCustomizeTrip = (trip: SampleTrip) => {
    const query = new URLSearchParams({
      destination: `${trip.destination}, ${trip.country}`,
      duration: trip.days.toString(),
      budget: trip.totalBudget.toString(),
    }).toString();

    router.push(`/?${query}#planner-form`);
  };

  return (
    <EditorialPageShell
      eyebrow="תוכניות מסע בדוקות"
      title="מסלולי דוגמה מומלצים למטיילים"
      subtitle="קבלו השראה מתוכניות חופשה מושלמות שנבנו, תומחרו ואומתו בזמן אמת על ידי צוות 36+ מומחי הנסיעות שלנו. בלחיצה אחת תוכלו להתאים כל מסלול בדיוק לצרכיכם."
      maxWidthClass="max-w-7xl"
      backHref="/"
      backLabel="חזרה לדף הבית"
    >
      <div className="space-y-6 sm:space-y-8">
        {TRIPS_DATA.map((trip) => {
          const isExpanded = expandedTripId === trip.id;

          return (
            <article
              key={trip.id}
              className="editorial-card rounded-3xl overflow-hidden transition-all"
            >
              {/* Trip Header Row */}
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 sm:gap-7 p-4 sm:p-7 items-center">
                {/* Thumbnail Image */}
                <div className="lg:col-span-4 relative h-52 sm:h-60 rounded-2xl overflow-hidden border border-hairline">
                  <Image
                    src={trip.image}
                    alt={trip.title}
                    fill
                    unoptimized
                    className="object-cover"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/15 to-transparent" />
                  <div className="absolute bottom-3 start-3 flex items-center gap-1.5 text-xs font-semibold text-white bg-black/55 px-3 py-1.5 rounded-full backdrop-blur-md">
                    <MapPin className="w-3.5 h-3.5 text-teal-300 shrink-0" />
                    <span>
                      {trip.destination}, {trip.country}
                    </span>
                  </div>
                </div>

                {/* Trip Summary Details */}
                <div className="lg:col-span-5 space-y-3.5 text-start">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className="editorial-pill px-3 py-1 rounded-full bg-brand-soft text-brand border border-brand/20 text-[11px] font-bold">
                      {trip.style}
                    </span>
                    <span className="text-xs text-ink-muted flex items-center gap-1.5 tabular-nums">
                      <Calendar className="w-3.5 h-3.5 text-ink-subtle shrink-0" />
                      <span>{trip.days} ימים מלאים</span>
                    </span>
                  </div>

                  <h2 className="font-serif text-xl sm:text-2xl font-bold text-ink leading-snug">
                    {trip.title}
                  </h2>

                  {/* Financial Estimations Strip */}
                  <div className="grid grid-cols-3 gap-2 sm:gap-2.5 pt-1 text-xs">
                    <div className="bg-elevated p-2.5 sm:p-3 rounded-2xl border border-hairline">
                      <span className="text-[10px] text-ink-subtle block mb-0.5">תקציב כולל</span>
                      <span
                        className="font-bold text-brand text-xs sm:text-sm tabular-nums inline-block"
                        dir="ltr"
                      >
                        {formatPrice(trip.totalBudget)}
                      </span>
                    </div>
                    <div className="bg-elevated p-2.5 sm:p-3 rounded-2xl border border-hairline">
                      <span className="text-[10px] text-ink-subtle flex items-center gap-1 mb-0.5">
                        <Plane className="w-3 h-3 text-ink-subtle shrink-0" />
                        <span>טיסות</span>
                      </span>
                      <span
                        className="font-semibold text-ink text-xs sm:text-sm tabular-nums inline-block"
                        dir="ltr"
                      >
                        {formatPrice(trip.flightEst)}
                      </span>
                    </div>
                    <div className="bg-elevated p-2.5 sm:p-3 rounded-2xl border border-hairline">
                      <span className="text-[10px] text-ink-subtle flex items-center gap-1 mb-0.5">
                        <Building2 className="w-3 h-3 text-ink-subtle shrink-0" />
                        <span>מלונות</span>
                      </span>
                      <span
                        className="font-semibold text-ink text-xs sm:text-sm tabular-nums inline-block"
                        dir="ltr"
                      >
                        {formatPrice(trip.hotelEst)}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Actions Column */}
                <div className="lg:col-span-3 flex flex-col gap-2.5 justify-center">
                  <button
                    type="button"
                    onClick={() => setBookingTrip(trip)}
                    className="editorial-btn-primary w-full min-h-[44px] py-3 px-4 rounded-2xl bg-brand hover:bg-brand-hover text-white dark:text-slate-950 text-xs font-bold flex items-center justify-center gap-2 transition cursor-pointer"
                  >
                    <CreditCard className="w-4 h-4 shrink-0" />
                    <span>
                      הזמן עכשיו (<span dir="ltr" className="tabular-nums">{formatPrice(trip.totalBudget)}</span>)
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleCustomizeTrip(trip)}
                    className="w-full min-h-[44px] py-2.5 px-4 rounded-2xl bg-elevated hover:bg-brand-soft border border-hairline hover:border-brand/30 text-xs font-bold text-ink flex items-center justify-center gap-2 transition group cursor-pointer"
                  >
                    <span>התאם מסלול זה עבורי</span>
                    <ArrowLeft className="w-3.5 h-3.5 text-brand group-hover:-translate-x-1 transition-transform rtl:rotate-0 ltr:rotate-180" />
                  </button>

                  <button
                    type="button"
                    onClick={() => toggleExpand(trip.id)}
                    className="w-full min-h-[44px] py-2.5 px-4 rounded-2xl bg-transparent hover:bg-elevated border border-hairline text-xs font-semibold text-ink-muted hover:text-ink flex items-center justify-center gap-1.5 transition cursor-pointer"
                  >
                    <span>{isExpanded ? "הסתר פירוט יומי" : "צפה בתוכנית יום-אחר-יום"}</span>
                    {isExpanded ? (
                      <ChevronUp className="w-4 h-4 shrink-0" />
                    ) : (
                      <ChevronDown className="w-4 h-4 shrink-0" />
                    )}
                  </button>
                </div>
              </div>

              {/* Day by Day Accordion / Itinerary expansion */}
              {isExpanded && (
                <div className="border-t border-hairline bg-elevated/60 p-5 sm:p-7 animate-fade-in space-y-4 text-start">
                  <h3 className="font-serif text-lg font-bold text-ink flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-brand shrink-0" />
                    <span>תוכנית יומית מפורטת</span>
                  </h3>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 sm:gap-4 pt-1">
                    {trip.itineraryDays.map((item) => (
                      <div
                        key={item.day}
                        className="bg-surface p-3.5 sm:p-4 rounded-2xl border border-hairline flex items-start gap-3"
                      >
                        <div className="w-8 h-8 rounded-xl bg-brand-soft border border-brand/20 text-brand flex items-center justify-center text-xs font-bold shrink-0 tabular-nums">
                          {item.day}
                        </div>
                        <div className="space-y-1 min-w-0">
                          <h4 className="font-bold text-sm text-ink leading-snug">{item.title}</h4>
                          <p className="text-xs text-ink-muted leading-relaxed">{item.desc}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </article>
          );
        })}
      </div>

      {/* Booking and Secure Payment Modal */}
      <BookingPaymentModal
        isOpen={!!bookingTrip}
        onClose={() => setBookingTrip(null)}
        tripDetails={
          bookingTrip
            ? {
                destination: `${bookingTrip.destination}, ${bookingTrip.country}`,
                durationDays: bookingTrip.days,
                totalUsd: bookingTrip.totalBudget,
                flightCostUsd: bookingTrip.flightEst,
                hotelCostUsd: bookingTrip.hotelEst,
                title: bookingTrip.title,
              }
            : null
        }
      />
    </EditorialPageShell>
  );
}
