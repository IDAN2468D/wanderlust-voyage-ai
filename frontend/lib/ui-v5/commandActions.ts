export type CommandCategory =
  | "planner" | "vision" | "compliance" | "flights" | "search" | "social" | "account";

export interface CommandAction {
  id: string;
  category: CommandCategory;
  titleHe: string;
  titleEn: string;
  descHe: string;
  descEn: string;
  keywords: string[];
  shortcut?: string;
  badgeHe?: string;
  badgeEn?: string;
  type: "route" | "modal" | "scroll";
  target: string;
  iconName: string;
}

export const COMMAND_CATEGORY_LABELS: Record<CommandCategory, { he: string; en: string }> = {
  planner: { he: "תכנון ומסלול AI", en: "AI Trip Planner" },
  vision: { he: "ראייה ומסמכים", en: "Vision & Docs" },
  compliance: { he: "ויזות וציות", en: "Visa & Entry" },
  flights: { he: "טיסות ונתב״ג", en: "Flights & TLV" },
  search: { he: "חיפוש וגילוי", en: "Search & Discover" },
  social: { he: "קבוצה ושיתוף", en: "Group & Share" },
  account: { he: "חשבון והזמנות", en: "Account & Bookings" },
};

export const COMMAND_ACTIONS: CommandAction[] = [
  {
    id: "trip-planner", category: "planner", type: "scroll", target: "planner-form", iconName: "sparkles",
    titleHe: "תכנן טיול חדש עם AI", titleEn: "Plan a New AI Trip",
    descHe: "פתח את מתכנן המסלולים הרב-סוכני עם סטרימינג חי", descEn: "Open the multi-agent itinerary planner with live SSE",
    keywords: ["תכנון", "טיול", "מסלול", "מתכנן", "planner", "trip", "itinerary", "ai", "plan"],
    shortcut: "G P", badgeHe: "ליבה", badgeEn: "Core",
  },
  {
    id: "vision-scanner", category: "vision", type: "modal", target: "vision-scanner", iconName: "camera",
    titleHe: "סורק תפריטים וקבלות AI", titleEn: "AI Menu & Receipt Scanner",
    descHe: "תרגום תפריטים, דגלי כשרות ואלרגנים וסנכרון הוצאות", descEn: "Translate menus, kosher/allergen flags & split receipts",
    keywords: ["קבלה", "תפריט", "receipt", "menu", "scanner", "vision", "סורק", "מצלמה", "כשר", "אלרגנים", "scan"],
    shortcut: "S V", badgeHe: "חדש", badgeEn: "New",
  },
  {
    id: "visa-compliance", category: "compliance", type: "route", target: "/trips", iconName: "shield",
    titleHe: "בדיקת ויזות ודרישות כניסה", titleEn: "Visa & Entry Compliance",
    descHe: "בדיקת ETA/ESTA/ETIAS, תוקף דרכון ודרכון כפול", descEn: "Verify ETA/ESTA/ETIAS rules & passport validity",
    keywords: ["ויזה", "visa", "דרכון", "eta", "esta", "etias", "כניסה", "compliance", "passport"],
  },
  {
    id: "reel-to-itinerary", category: "vision", type: "modal", target: "reel-to-itinerary", iconName: "film",
    titleHe: "המרת רילס/טיקטוק למסלול", titleEn: "Reel-to-Itinerary Converter",
    descHe: "חילוץ נקודות עניין מטיקטוק, רילס או יוטיוב למפה", descEn: "Extract stops from TikTok, Reels & Shorts to a route",
    keywords: ["רילס", "reel", "tiktok", "טיקטוק", "יוטיוב", "סרטון", "youtube", "shorts", "video"],
    badgeHe: "AI", badgeEn: "AI",
  },
  {
    id: "reservation-import", category: "vision", type: "modal", target: "reservation-import", iconName: "file",
    titleHe: "ייבוא הזמנות אוטומטי (PDF/Gmail)", titleEn: "Auto Reservation Import",
    descHe: "פענוח אישורי טיסה ומלון מ-PDF, טקסט או Gmail", descEn: "Parse flight & hotel confirmations from PDF or Gmail",
    keywords: ["הזמנה", "reservation", "import", "pdf", "כרטיס", "ייבוא", "gmail", "אישור", "booking"],
  },
  {
    id: "live-group-room", category: "social", type: "route", target: "/trips", iconName: "users",
    titleHe: "חדר טיול קבוצתי חי", titleEn: "Live Group Trip Room",
    descHe: "תכנון משותף, הצבעות ופיצול הוצאות בזמן אמת", descEn: "Collaborate, vote & split group expenses live",
    keywords: ["קבוצה", "room", "חדר", "שיתוף", "group", "משותף", "הוצאות", "split"],
  },
  {
    id: "tlv-holiday-flights", category: "flights", type: "route", target: "/flights", iconName: "plane",
    titleHe: "לוח טיסות חגים מנתב״ג (TLV)", titleEn: "TLV Holiday Flight Board",
    descHe: "השוואת אל על, ישראייר, ארקיע וחברות זרות לחגים", descEn: "Compare El Al, Israir, Arkia & foreign carriers",
    keywords: ["טיסות", "נתבג", "נתב״ג", "tlv", "flights", "חגים", "holiday", "אל על", "el al"],
  },
  {
    id: "elastic-search", category: "search", type: "modal", target: "elastic-search", iconName: "search",
    titleHe: "חיפוש חופשות היברידי (Elastic)", titleEn: "Hybrid Vacation Search",
    descHe: "חיפוש סמנטי + BM25, השלמה מהירה וסינון לפי שבת", descEn: "Hybrid BM25 + vector search with radius & Shabbat filters",
    keywords: ["חיפוש", "search", "hybrid", "elastic", "דילים", "autocomplete", "סמנטי", "חופשה"],
    badgeHe: "מהיר", badgeEn: "Fast",
  },
  {
    id: "a2a-discover", category: "search", type: "route", target: "/discover", iconName: "globe",
    titleHe: "פדרציית סוכנים A2A וגילוי דילים", titleEn: "A2A Federation & Discover",
    descHe: "גילוי יעדים חמים, סוכנים חיצוניים ודילים חיים", descEn: "Explore trending deals & federated A2A travel agents",
    keywords: ["a2a", "סוכנים", "דילים", "discover", "גילוי", "deals", "federation", "agents"],
  },
  {
    id: "profile-bookings", category: "account", type: "route", target: "/profile", iconName: "user",
    titleHe: "הפרופיל שלי והזמנות", titleEn: "My Profile & Bookings",
    descHe: "ניהול כרטיסים שמורים, הגדרות משתמש וארנק נסיעות", descEn: "Manage saved trips, bookings & travel wallet settings",
    keywords: ["פרופיל", "profile", "הזמנות", "bookings", "חשבון", "ארנק", "account", "wallet"],
  },
];

const isSubsequence = (needle: string, haystack: string): boolean => {
  let ni = 0;
  for (let hi = 0; hi < haystack.length && ni < needle.length; hi += 1) {
    if (haystack[hi] === needle[ni]) ni += 1;
  }
  return ni === needle.length;
};

export function filterCommandActions(actions: CommandAction[], query: string): CommandAction[] {
  const normalized = query.trim().toLowerCase();
  if (!normalized) return actions;
  const tokens = normalized.split(/\s+/).filter(Boolean);
  return actions.filter((action) => {
    const cat = COMMAND_CATEGORY_LABELS[action.category];
    const haystack = [
      action.titleHe, action.titleEn, action.descHe, action.descEn,
      action.category, cat.he, cat.en, ...action.keywords,
    ].join(" ").toLowerCase();
    return tokens.every((tok) => haystack.includes(tok) || (tok.length >= 2 && isSubsequence(tok, haystack)));
  });
}
