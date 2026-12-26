import { z } from "zod";

export const MiniAppViewSchema = z.enum(["dashboard", "scanner", "group-room", "sos"]);
export const TelegramCurrencySchema = z.enum(["ILS", "USD", "EUR"]);
export const TelegramVerifyStatusSchema = z.enum([
  "idle",
  "verifying",
  "verified",
  "preview",
  "unauthorized",
  "offline",
]);

export const TelegramThemeParamsSchema = z.object({
  bg_color: z.string().optional(),
  text_color: z.string().optional(),
  hint_color: z.string().optional(),
  link_color: z.string().optional(),
  button_color: z.string().optional(),
  button_text_color: z.string().optional(),
  secondary_bg_color: z.string().optional(),
});

export const TelegramWebAppUserSchema = z.object({
  id: z.number().int(),
  first_name: z.string().default("Traveler"),
  last_name: z.string().optional(),
  username: z.string().optional(),
  language_code: z.string().optional(),
  is_premium: z.boolean().optional(),
});

export const TelegramWebAppVerifyRequestSchema = z.object({
  init_data: z.string().min(1),
});

export const TelegramWebAppVerifyResponseSchema = z.object({
  status: z.string().default("ok"),
  verified: z.boolean().optional(),
  user: TelegramWebAppUserSchema.nullable().optional(),
  auth_date: z.union([z.number(), z.string()]).nullable().optional(),
  query_id: z.string().nullable().optional(),
  chat_type: z.string().nullable().optional(),
  start_param: z.string().nullable().optional(),
  error: z.string().nullable().optional(),
  detail: z.string().nullable().optional(),
});

export type MiniAppView = z.infer<typeof MiniAppViewSchema>;
export type TelegramCurrency = z.infer<typeof TelegramCurrencySchema>;
export type TelegramVerifyStatus = z.infer<typeof TelegramVerifyStatusSchema>;
export type TelegramThemeParams = z.infer<typeof TelegramThemeParamsSchema>;
export type TelegramWebAppUser = z.infer<typeof TelegramWebAppUserSchema>;
export type TelegramWebAppVerifyRequest = z.infer<typeof TelegramWebAppVerifyRequestSchema>;
export type TelegramWebAppVerifyResponse = z.infer<typeof TelegramWebAppVerifyResponseSchema>;

export const CURRENCY_META: Record<TelegramCurrency, { symbol: string; rateFromIls: number }> = {
  ILS: { symbol: "₪", rateFromIls: 1 },
  USD: { symbol: "$", rateFromIls: 0.27 },
  EUR: { symbol: "€", rateFromIls: 0.25 },
};

export const MINI_APP_VIEWS: MiniAppView[] = ["dashboard", "scanner", "group-room", "sos"];

export function formatCurrencyFromIls(amountIls: number, currency: TelegramCurrency): string {
  const { symbol, rateFromIls } = CURRENCY_META[currency];
  return `${symbol}${(amountIls * rateFromIls).toLocaleString("en-US", { maximumFractionDigits: 0 })}`;
}

export function formatDateDDMMYYYY(input?: string | number | Date | null): string {
  if (input === null || input === undefined || input === "") return "";
  if (typeof input === "string") {
    const trimmed = input.trim();
    if (/^\d{2}\/\d{2}\/\d{4}$/.test(trimmed)) return trimmed;
    const iso = trimmed.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (iso) return `${iso[3]}/${iso[2]}/${iso[1]}`;
  }
  const date = input instanceof Date
    ? input
    : new Date(typeof input === "number" && input < 1e12 ? input * 1000 : input);
  if (Number.isNaN(date.getTime())) return "";
  const dd = String(date.getDate()).padStart(2, "0");
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  return `${dd}/${mm}/${date.getFullYear()}`;
}
