import { z } from "zod";

export const MAX_VISION_IMAGE_BYTES = 8 * 1024 * 1024;
export const ALLOWED_VISION_MIMES = ["image/jpeg", "image/png", "image/webp"] as const;

export const CurrencyCodeSchema = z.enum(["ILS", "USD", "EUR"]);
export const ScanModeSchema = z.enum(["menu", "receipt"]);
export const KosherRiskFlagSchema = z.enum([
  "kosher_friendly",
  "dairy_meat_mix",
  "non_kosher_ingredient",
  "verify_locally",
]);

export const MoneyAmountsSchema = z.object({
  ils: z.number().nonnegative(),
  usd: z.number().nonnegative(),
  eur: z.number().nonnegative(),
});

export const MenuDishItemSchema = z.object({
  original_name: z.string(),
  translated_name: z.string(),
  description: z.string().default(""),
  original_price: z.number().nonnegative().nullable().optional(),
  original_currency: z.string().default("JPY"),
  converted_prices: MoneyAmountsSchema,
  allergens: z.array(z.string()).default([]),
  kosher_flag: KosherRiskFlagSchema.default("verify_locally"),
  warning_note: z.string().nullable().optional(),
});

export const ReceiptLineItemSchema = z.object({
  description: z.string(),
  quantity: z.number().positive().default(1),
  unit_price: z.number().nonnegative(),
  line_total: z.number().nonnegative(),
  converted_prices: MoneyAmountsSchema,
});

export const VisionScanRequestSchema = z.object({
  image_base64: z.string().min(1),
  mime_type: z.string().optional(),
  mode: ScanModeSchema.default("menu"),
  target_currency: CurrencyCodeSchema.default("ILS"),
  language: z.enum(["he", "en"]).default("he"),
  room_code: z.string().max(128).optional().nullable(),
  paid_by: z.string().max(80).optional().nullable(),
  stream: z.boolean().optional(),
});

export const GroupRoomSyncResultSchema = z.object({
  synced: z.boolean().default(false),
  room_code: z.string().nullable().optional(),
  paid_by: z.string().nullable().optional(),
  amount_ils: z.number().nonnegative().nullable().optional(),
  event_id: z.string().nullable().optional(),
  status: z.string().default("skipped"),
  message: z.string().default(""),
});

export const VisionScanResponseSchema = z.object({
  mode: ScanModeSchema,
  target_currency: CurrencyCodeSchema.default("ILS"),
  language: z.enum(["he", "en"]).default("he"),
  fallback_used: z.boolean().default(false),
  disclaimer: z.string().default(""),
  notice: z.string().default(""),
  stage: z.string().default("[STAGE: RECEIPT_MENU_VISION]"),
  original_currency: z.string().default("JPY"),
  dishes: z.array(MenuDishItemSchema).default([]),
  merchant_name: z.string().nullable().optional(),
  receipt_date: z.string().nullable().optional(),
  items: z.array(ReceiptLineItemSchema).default([]),
  subtotal: z.number().nonnegative().nullable().optional(),
  tax: z.number().nonnegative().nullable().optional(),
  tip: z.number().nonnegative().nullable().optional(),
  total: z.number().nonnegative().nullable().optional(),
  converted_total: MoneyAmountsSchema.nullable().optional(),
  group_room_sync: GroupRoomSyncResultSchema.nullable().optional(),
});

export type CurrencyCode = z.infer<typeof CurrencyCodeSchema>;
export type ScanMode = z.infer<typeof ScanModeSchema>;
export type KosherRiskFlag = z.infer<typeof KosherRiskFlagSchema>;
export type MoneyAmounts = z.infer<typeof MoneyAmountsSchema>;
export type MenuDishItem = z.infer<typeof MenuDishItemSchema>;
export type ReceiptLineItem = z.infer<typeof ReceiptLineItemSchema>;
export type VisionScanRequest = z.infer<typeof VisionScanRequestSchema>;
export type GroupRoomSyncResult = z.infer<typeof GroupRoomSyncResultSchema>;
export type VisionScanResponse = z.infer<typeof VisionScanResponseSchema>;

export const CURRENCY_SYMBOLS: Record<CurrencyCode, string> = {
  ILS: "₪",
  USD: "$",
  EUR: "€",
};

export const KOSHER_FLAG_LABELS: Record<KosherRiskFlag, { he: string; en: string; cls: string }> = {
  kosher_friendly: {
    he: "מתאים לכשרות",
    en: "Kosher Friendly",
    cls: "bg-emerald-500/20 text-emerald-200 border-emerald-400/40",
  },
  dairy_meat_mix: {
    he: "חשש לבשר וחלב",
    en: "Dairy & Meat Mix",
    cls: "bg-amber-500/20 text-amber-200 border-amber-400/40",
  },
  non_kosher_ingredient: {
    he: "מרכיב לא כשר",
    en: "Non-Kosher Ingredient",
    cls: "bg-rose-500/20 text-rose-200 border-rose-400/40",
  },
  verify_locally: {
    he: "דורש בדיקה מקומית",
    en: "Verify Locally",
    cls: "bg-sky-500/20 text-sky-200 border-sky-400/40",
  },
};

export const ALLERGEN_LABELS: Record<string, { he: string; en: string }> = {
  gluten: { he: "גלוטן", en: "Gluten" },
  nuts: { he: "אגוזים", en: "Nuts" },
  peanuts: { he: "בוטנים", en: "Peanuts" },
  dairy: { he: "חלב", en: "Dairy" },
  milk: { he: "חלב", en: "Milk" },
  eggs: { he: "ביצים", en: "Eggs" },
  soy: { he: "סויה", en: "Soy" },
  sesame: { he: "שומשום", en: "Sesame" },
  shellfish: { he: "פירות ים", en: "Shellfish" },
  pork: { he: "חזיר", en: "Pork" },
  fish: { he: "דגים", en: "Fish" },
};

export function formatConvertedPrice(amounts: MoneyAmounts, currency: CurrencyCode): string {
  const val = currency === "ILS" ? amounts.ils : currency === "USD" ? amounts.usd : amounts.eur;
  return `${CURRENCY_SYMBOLS[currency]}${val.toFixed(2)}`;
}
