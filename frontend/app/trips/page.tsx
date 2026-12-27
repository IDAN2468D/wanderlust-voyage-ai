"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import {
  Calendar,
  ArrowLeft,
  ArrowRight,
  Sparkles,
  Plane,
  Building2,
  MapPin,
  ChevronDown,
  ChevronUp,
  CreditCard,
} from "lucide-react";
import { useCurrency } from "@/context/CurrencyContext";
import { useLocale } from "@/context/LocaleContext";
import { BookingPaymentModal } from "@/components/BookingPaymentModal";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";

interface ItineraryDayText {
  day: number;
  heTitle: string;
  enTitle: string;
  heDesc: string;
  enDesc: string;
}

interface SampleTrip {
  id: string;
  heTitle: string;
  enTitle: string;
  heDestination: string;
  enDestination: string;
  heCountry: string;
  enCountry: string;
  days: number;
  totalBudget: number;
  image: string;
  flightEst: number;
  hotelEst: number;
  heStyle: string;
  enStyle: string;
  itineraryDays: ItineraryDayText[];
}

const TRIPS_DATA: SampleTrip[] = [
  {
    id: "bali-10-days",
    heTitle: "באלי הקסומה: ג'ונגלים, מקדשים ווילות מבודדות",
    enTitle: "Enchanted Bali: Jungles, Temples & Secluded Villas",
    heDestination: "באלי",
    enDestination: "Bali",
    heCountry: "אינדונזיה",
    enCountry: "Indonesia",
    days: 10,
    totalBudget: 1450,
    image: "https://images.unsplash.com/photo-1537996194471-e657df975ab4?q=80&w=1200&auto=format&fit=crop",
    flightEst: 620,
    hotelEst: 510,
    heStyle: "יוקרה קלה / טבע",
    enStyle: "Accessible Luxury / Nature",
    itineraryDays: [
      { day: 1, heTitle: "נחיתה בדנפסאר והעברה לאובוד", enTitle: "Arrive in Denpasar & transfer to Ubud", heDesc: "התמקמות בריזורט בוטיק בין טרסות האורז וטיפול ספא מסורתי.", enDesc: "Check in to a boutique rice-terrace resort and unwind with a traditional Balinese spa ritual." },
      { day: 2, heTitle: "יער הקופים ושוק האמנים באובוד", enTitle: "Monkey Forest & Ubud Art Market", heDesc: "סיור בוקר בשוק המקומי, ביקור ביער הקופים הקדוש וארוחת שף מקומית.", enDesc: "Morning browse through the local market, sacred Monkey Forest, and a chef-led dinner." },
      { day: 3, heTitle: "מפלי טיבומנה ומקדש טירתה אמפול", enTitle: "Tibumana Falls & Tirta Empul Temple", heDesc: "טבילה במעיינות המרפא הקדושים ורחצה במפלים נסתרים בג'ונגל.", enDesc: "Visit the sacred spring temple and cool off beneath hidden jungle waterfalls." },
      { day: 4, heTitle: "טרק זריחה להר הגעש באטור", enTitle: "Mount Batur Sunrise Trek", heDesc: "עלייה מודרכת לקראת הזריחה עם ארוחת בוקר חמה על הפסגה.", enDesc: "Guided predawn hike rewarded with warm volcanic breakfast at the summit." },
      { day: 5, heTitle: "מעבר לחופי צ'אנגו וסמיניאק", enTitle: "Transfer to Canggu & Seminyak", heDesc: "סדנת גלישת גלים ראשונה ושקיעה מול מועדוני החוף המפורסמים.", enDesc: "Beginner surf lesson and sunset drinks along Bali's iconic beach clubs." },
      { day: 6, heTitle: "שייט לאי נוסה פנידה", enTitle: "Nusa Penida Island Boat Trip", heDesc: "תצפית על מפרץ קלינגקינג (צוק הדינוזאור) ושנורקלינג בלגונת קריסטל.", enDesc: "Kelingking cliff viewpoint and snorkeling in Crystal Bay's clear lagoon." },
      { day: 7, heTitle: "מקדש אולוואטו ומופע קצ'אק", enTitle: "Uluwatu Temple & Kecak Fire Dance", heDesc: "מקדש עתיק על שפת צוק דרמטי מעל האוקיינוס ומופע אש מסורתי בשקיעה.", enDesc: "Cliffside temple perched above the surf followed by a traditional sunset fire dance." },
      { day: 8, heTitle: "יום פינוק וספא בוילה פרטית", enTitle: "Private Villa Spa Day", heDesc: "עיסוי באלינזי בארבע ידיים, אמבט פרחים מרגיע וזמן חופשי לבריכה.", enDesc: "Four-hand Balinese massage, floral bath, and relaxed hours by your infinity pool." },
      { day: 9, heTitle: "קניות בוטיק וסדנת בישול מקומית", enTitle: "Boutique Shopping & Cooking Class", heDesc: "רכישת עבודות עץ ובדים אינדונזיים וסדנת הכנת נסי גורנג אותנטי.", enDesc: "Handcrafted textiles and woodworks plus a hands-on authentic Nasi Goreng class." },
      { day: 10, heTitle: "קפה אחרון מול האוקיינוס וטיסה חזרה", enTitle: "Oceanfront Coffee & Departure", heDesc: "צ'ק אאוט נינוח, העברה לשדה התעופה וטיסה הביתה.", enDesc: "Unrushed checkout, private airport transfer, and flight home." },
    ],
  },
  {
    id: "swiss-7-days",
    heTitle: "האלפים השוויצריים: פסגות, קרחונים ורכבות נוף",
    enTitle: "Swiss Alps: Peaks, Glaciers & Panoramic Trains",
    heDestination: "האלפים השוויצריים",
    enDestination: "Swiss Alps",
    heCountry: "שוויץ",
    enCountry: "Switzerland",
    days: 7,
    totalBudget: 2400,
    image: "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?q=80&w=1200&auto=format&fit=crop",
    flightEst: 430,
    hotelEst: 1180,
    heStyle: "נופים פנורמיים / טבע",
    enStyle: "Panoramic / Nature",
    itineraryDays: [
      { day: 1, heTitle: "נחיתה בציריך ונסיעה ללוצרן", enTitle: "Arrive in Zurich & Train to Lucerne", heDesc: "שייט באגם לוצרן, גשר הקאפלה ההיסטורי ולינה במלון המשקיף למים.", enDesc: "Lake Lucerne cruise, historic Chapel Bridge, and a lakeside hotel stay." },
      { day: 2, heTitle: "הר פילאטוס ברכבת השיניים התלולה בעולם", enTitle: "Mount Pilatus Cogwheel Railway", heDesc: "עלייה פנורמית לפסגה, תצפית אלפינית וירידה ברכבל כבלים.", enDesc: "Panoramic ascent on the world's steepest cogwheel train and cable car descent." },
      { day: 3, heTitle: "אינטרלאקן ועמק לאוטרברונן", enTitle: "Interlaken & Lauterbrunnen Valley", heDesc: "עמק 72 המפלים שהיווה השראה לשר הטבעות, רכבל למירן.", enDesc: "Valley of 72 waterfalls and scenic cable car up to car-free Mürren." },
      { day: 4, heTitle: "יונגפראויוך - 'גג אירופה'", enTitle: "Jungfraujoch — Top of Europe", heDesc: "תחנת הרכבת הגבוהה ביותר באירופה, ארמון קרח ותצפית קרחון אלטש.", enDesc: "Europe's highest railway station, Ice Palace, and Aletsch Glacier views." },
      { day: 5, heTitle: "נסיעה ברכבת המפורסמת לצרמט", enTitle: "Scenic Rail to Zermatt", heDesc: "עיירה ציורית ללא מכוניות מנוע למרגלות פסגת המטרהורן האגדית.", enDesc: "Car-free alpine village nestled beneath the iconic Matterhorn." },
      { day: 6, heTitle: "תצפית גורנרגראט וספא אלפיני", enTitle: "Gornergrat Viewpoint & Alpine Spa", heDesc: "רכבת הרים לגורנרגראט מול 29 פסגות בנות 4,000 מטר ורגיעה בסאונה.", enDesc: "Mountain rail facing 29 four-thousand-meter peaks followed by a sauna evening." },
      { day: 7, heTitle: "טעימות שוקולד וגבינות בדרך לשדה התעופה", enTitle: "Chocolate Tasting & Departure", heDesc: "חזרה ברכבת נוחה לנמל התעופה בציריך וטיסה חזרה.", enDesc: "Comfortable train back to Zurich Airport and flight home." },
    ],
  },
  {
    id: "santorini-5-days",
    heTitle: "סנטוריני: שקיעות בלתי נשכחות ונופי קלדרה",
    enTitle: "Santorini: Unforgettable Sunsets & Caldera Views",
    heDestination: "סנטוריני",
    enDestination: "Santorini",
    heCountry: "יוון",
    enCountry: "Greece",
    days: 5,
    totalBudget: 1850,
    image: "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?q=80&w=1200&auto=format&fit=crop",
    flightEst: 390,
    hotelEst: 850,
    heStyle: "רומנטיקה ובוטיק",
    enStyle: "Romance & Boutique",
    itineraryDays: [
      { day: 1, heTitle: "נחיתה והגעה לוילה באויה (Oia)", enTitle: "Arrival & Oia Cliffside Villa", heDesc: "קבלת פנים עם יין מקומי, צפייה בשקיעה המפורסמת ממרפסת פרטית.", enDesc: "Welcome local wine and Oia's famous sunset from your private terrace." },
      { day: 2, heTitle: "שביל ההליכה בין פירה לאויה", enTitle: "Fira to Oia Caldera Trail", heDesc: "מסלול הליכה פנורמי מרהיב לאורך שפת הקלדרה של הר הגעש.", enDesc: "Scenic coastal walk tracing the rim of the volcanic caldera." },
      { day: 3, heTitle: "שייט קטמרן פרטי סביב הר הגעש", enTitle: "Private Catamaran Volcano Cruise", heDesc: "טבילה במעיינות חמים גופרתיים, ארוחת ברביקיו יוונית על הסיפון.", enDesc: "Thermal hot springs swim and fresh Greek BBQ served onboard." },
      { day: 4, heTitle: "הכפר פירגוס וטעימות יקבים מקומיים", enTitle: "Pyrgos Village & Local Wineries", heDesc: "סיור בכפר עתיק שקט, טעימת יינות אסירטיקו בליווי גבינות מקומיות.", enDesc: "Quiet medieval lanes and Assyrtiko wine tastings paired with local cheeses." },
      { day: 5, heTitle: "חוף החול האדום וטיסה חזרה", enTitle: "Red Beach & Flight Home", heDesc: "שחייה אחרונה במי הטורקיז, ארוחת צהריים בטברנה מקומית והמראה.", enDesc: "Final dip in turquoise waters, seaside taverna lunch, and departure." },
    ],
  },
  {
    id: "maldives-6-days",
    heTitle: "האיים המלדיביים: וילת מים פרטית ושלווה אבסולוטית",
    enTitle: "Maldives: Private Overwater Villa & Pure Serenity",
    heDestination: "האיים המלדיביים",
    enDestination: "Maldives",
    heCountry: "האוקיינוס ההודי",
    enCountry: "Indian Ocean",
    days: 6,
    totalBudget: 3200,
    image: "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?q=80&w=1200&auto=format&fit=crop",
    flightEst: 850,
    hotelEst: 1650,
    heStyle: "יוקרה עילאית",
    enStyle: "Ultra Luxury",
    itineraryDays: [
      { day: 1, heTitle: "נחיתה במאלה וטיסה במטוס ימי לריזורט", enTitle: "Malé Arrival & Seaplane Transfer", heDesc: "נוף עוצר נשימה של האטולים מהאוויר וצ'ק-אין בוילה מעל המים.", enDesc: "Aerial atoll views and check-in to your private overwater villa." },
      { day: 2, heTitle: "שנורקלינג ישירות ממרפסת הוילה", enTitle: "Reef Snorkeling from Your Deck", heDesc: "מפגש עם צבי ים ושוניות אלמוגים צבעוניות ממש מתחת לחדר.", enDesc: "Spot sea turtles and vibrant coral gardens directly below your terrace." },
      { day: 3, heTitle: "שייט שקיעה וצפייה בלהקות דולפינים", enTitle: "Sunset Dolphin Cruise", heDesc: "שמפניה על הסיפון בעוד עשרות דולפינים מקפצים לצד החרטום.", enDesc: "Champagne on deck while spinner dolphins leap beside the bow." },
      { day: 4, heTitle: "ארוחת ערב פרטית תחת הכוכבים על החוף", enTitle: "Starlit Private Beach Dinner", heDesc: "שולחן אינטימי בחול הלבן עם שף פרטי ופירות ים טריים.", enDesc: "Candlelit table on white sand with a dedicated chef and fresh seafood." },
      { day: 5, heTitle: "טיפול ספא זוגי בחדר עם רצפת זכוכית שקופה", enTitle: "Glass-Floor Couples Spa Ritual", heDesc: "רגיעה מוחלטת תוך כדי צפייה בדגים השוחים מתחת למיטת הטיפולים.", enDesc: "Unwind watching reef fish glide beneath the glass-bottomed suite." },
      { day: 6, heTitle: "ארוחת בוקר צפה בבריכה וטיסה חזרה", enTitle: "Floating Breakfast & Departure", heDesc: "ארוחת בוקר מוגשת במגש צף בבריכת הוילה, פרידה מהאי והמראה.", enDesc: "Floating tray breakfast in your plunge pool before your return flight." },
    ],
  },
];

export default function TripsPage() {
  const router = useRouter();
  const { formatPrice } = useCurrency();
  const { locale, t } = useLocale();
  const DirArrow = locale === "en" ? ArrowRight : ArrowLeft;
  const [expandedTripId, setExpandedTripId] = useState<string | null>("bali-10-days");
  const [bookingTrip, setBookingTrip] = useState<SampleTrip | null>(null);

  const toggleExpand = (id: string) => {
    setExpandedTripId((prev) => (prev === id ? null : id));
  };

  const handleCustomizeTrip = (trip: SampleTrip) => {
    const query = new URLSearchParams({
      destination: `${t(trip.heDestination, trip.enDestination)}, ${t(trip.heCountry, trip.enCountry)}`,
      duration: trip.days.toString(),
      budget: trip.totalBudget.toString(),
    }).toString();

    router.push(`/?${query}#planner-form`);
  };

  return (
    <EditorialPageShell
      eyebrow={t("תוכניות מסע בדוקות", "Vetted Travel Plans")}
      title={t("מסלולי דוגמה מומלצים למטיילים", "Curated Sample Itineraries")}
      subtitle={t(
        "קבלו השראה מתוכניות חופשה מושלמות שנבנו, תומחרו ואומתו בזמן אמת על ידי צוות 36+ מומחי הנסיעות שלנו. בלחיצה אחת תוכלו להתאים כל מסלול בדיוק לצרכיכם.",
        "Get inspired by complete trips crafted, priced, and verified by our 36+ AI travel specialists. Customize any itinerary in one click."
      )}
      maxWidthClass="max-w-7xl"
      backHref="/"
      backLabel={t("חזרה לדף הבית", "Back to Home")}
    >
      <div className="space-y-6 sm:space-y-8">
        {TRIPS_DATA.map((trip) => {
          const isExpanded = expandedTripId === trip.id;
          const title = t(trip.heTitle, trip.enTitle);
          const destLabel = `${t(trip.heDestination, trip.enDestination)}, ${t(trip.heCountry, trip.enCountry)}`;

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
                    alt={title}
                    fill
                    unoptimized
                    className="object-cover"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/15 to-transparent" />
                  <div className="absolute bottom-3 start-3 flex items-center gap-1.5 text-xs font-semibold text-white bg-black/55 px-3 py-1.5 rounded-full backdrop-blur-md">
                    <MapPin className="w-3.5 h-3.5 text-teal-300 shrink-0" />
                    <span>{destLabel}</span>
                  </div>
                </div>

                {/* Trip Summary Details */}
                <div className="lg:col-span-5 space-y-3.5 text-start">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className="editorial-pill px-3 py-1 rounded-full bg-brand-soft text-brand border border-brand/20 text-[11px] font-bold">
                      {t(trip.heStyle, trip.enStyle)}
                    </span>
                    <span className="text-xs text-ink-muted flex items-center gap-1.5 tabular-nums">
                      <Calendar className="w-3.5 h-3.5 text-ink-subtle shrink-0" />
                      <span>{t(`${trip.days} ימים מלאים`, `${trip.days} full days`)}</span>
                    </span>
                  </div>

                  <h2 className="font-serif text-xl sm:text-2xl font-bold text-ink leading-snug">
                    {title}
                  </h2>

                  {/* Financial Estimations Strip */}
                  <div className="grid grid-cols-3 gap-2 sm:gap-2.5 pt-1 text-xs">
                    <div className="bg-elevated p-2.5 sm:p-3 rounded-2xl border border-hairline">
                      <span className="text-[10px] text-ink-subtle block mb-0.5">{t("תקציב כולל", "Total Budget")}</span>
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
                        <span>{t("טיסות", "Flights")}</span>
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
                        <span>{t("מלונות", "Hotels")}</span>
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
                      {t("הזמן עכשיו", "Book now")} (<span dir="ltr" className="tabular-nums">{formatPrice(trip.totalBudget)}</span>)
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleCustomizeTrip(trip)}
                    className="w-full min-h-[44px] py-2.5 px-4 rounded-2xl bg-elevated hover:bg-brand-soft border border-hairline hover:border-brand/30 text-xs font-bold text-ink flex items-center justify-center gap-2 transition group cursor-pointer"
                  >
                    <span>{t("התאם מסלול זה עבורי", "Customize this trip")}</span>
                    <DirArrow className={`w-3.5 h-3.5 text-brand transition-transform ${locale === "en" ? "group-hover:translate-x-1" : "group-hover:-translate-x-1"}`} />
                  </button>

                  <button
                    type="button"
                    onClick={() => toggleExpand(trip.id)}
                    className="w-full min-h-[44px] py-2.5 px-4 rounded-2xl bg-transparent hover:bg-elevated border border-hairline text-xs font-semibold text-ink-muted hover:text-ink flex items-center justify-center gap-1.5 transition cursor-pointer"
                  >
                    <span>{isExpanded ? t("הסתר פירוט יומי", "Hide daily breakdown") : t("צפה בתוכנית יום-אחר-יום", "View day-by-day plan")}</span>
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
                    <span>{t("תוכנית יומית מפורטת", "Detailed Daily Itinerary")}</span>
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
                          <h4 className="font-bold text-sm text-ink leading-snug">{t(item.heTitle, item.enTitle)}</h4>
                          <p className="text-xs text-ink-muted leading-relaxed">{t(item.heDesc, item.enDesc)}</p>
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
                destination: `${t(bookingTrip.heDestination, bookingTrip.enDestination)}, ${t(bookingTrip.heCountry, bookingTrip.enCountry)}`,
                durationDays: bookingTrip.days,
                totalUsd: bookingTrip.totalBudget,
                flightCostUsd: bookingTrip.flightEst,
                hotelCostUsd: bookingTrip.hotelEst,
                title: t(bookingTrip.heTitle, bookingTrip.enTitle),
              }
            : null
        }
      />
    </EditorialPageShell>
  );
}
