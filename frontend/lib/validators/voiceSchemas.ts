import { z } from "zod";

export const PhraseCategorySchema = z.enum([
  "taxi",
  "hotel",
  "allergy_kosher",
  "emergency",
  "shopping",
  "allergy",
  "kosher",
  "medical",
]);

export type PhraseCategory = z.infer<typeof PhraseCategorySchema>;

export const DEFAULT_PHRASE_CATEGORIES: PhraseCategory[] = [
  "taxi",
  "hotel",
  "allergy_kosher",
  "emergency",
  "shopping",
];

export const PhraseCardSchema = z.object({
  id: z.string().min(1),
  category: PhraseCategorySchema,
  meaning_he: z.string().min(1),
  meaning_en: z.string().min(1),
  local_text: z.string().min(1),
  hebrew_phonetic: z.string().min(1),
  tts_locale: z.string().regex(/^[a-z]{2}-[A-Z]{2}$/),
  lang_code: z.string().min(2).max(5),
  rtl_local: z.boolean().default(false),
  show_to_local_hint: z.string().default("הצג מסך זה למקומי"),
});

export type PhraseCard = z.infer<typeof PhraseCardSchema>;

export const PhrasebookRequestSchema = z.object({
  destination: z.string().trim().min(1).max(120),
  categories: z.array(PhraseCategorySchema).min(1).max(8).default(DEFAULT_PHRASE_CATEGORIES),
  language: z.enum(["he", "en"]).default("he"),
});

export type PhrasebookRequest = z.infer<typeof PhrasebookRequestSchema>;

export const PhrasebookResponseSchema = z.object({
  destination: z.string(),
  lang_code: z.string(),
  language_label_he: z.string(),
  tts_locale: z.string(),
  categories: z.array(PhraseCategorySchema),
  cards: z.array(PhraseCardSchema),
  fallback_used: z.boolean().default(true),
  generated_at: z.string(),
  agent_id: z.string().default("voice_concierge_agent"),
});

export type PhrasebookResponse = z.infer<typeof PhrasebookResponseSchema>;

export const VoiceQueryRequestSchema = z.object({
  query: z.string().trim().min(1).max(600),
  destination: z.string().trim().max(120).optional(),
  language: z.enum(["he", "en"]).default("he"),
  session_id: z.string().max(80).optional(),
  currency: z.enum(["ILS", "USD", "EUR"]).default("ILS"),
  audio_base64: z.string().optional(),
  mime_type: z.string().max(64).optional(),
});

export type VoiceQueryRequest = z.infer<typeof VoiceQueryRequestSchema>;

export const VoiceConciergeReplySchema = z.object({
  spoken_text: z.string().min(1),
  display_text: z.string().min(1),
  tts_locale: z.string(),
  stage: z.string().default("VOICE_CONCIERGE"),
  intent: z.string().default("general"),
  currency: z.enum(["ILS", "USD", "EUR"]).default("ILS"),
  date_formatted: z.string(),
  suggested_phrases: z.array(PhraseCardSchema).default([]),
  fallback_used: z.boolean().default(true),
  ram_only_audio_bytes: z.number().int().nonnegative().default(0),
});

export type VoiceConciergeReply = z.infer<typeof VoiceConciergeReplySchema>;

export const CATEGORY_LABELS: Record<PhraseCategory, { he: string; en: string }> = {
  taxi: { he: "מונית", en: "Taxi" },
  hotel: { he: "מלון", en: "Hotel" },
  allergy_kosher: { he: "אלרגיות וכשרות", en: "Allergy & Kosher" },
  emergency: { he: "חירום", en: "Emergency" },
  shopping: { he: "קניות ומס", en: "Shopping" },
  allergy: { he: "אלרגיות", en: "Allergy" },
  kosher: { he: "כשרות", en: "Kosher" },
  medical: { he: "רפואי", en: "Medical" },
};

export function formatIsraeliDateNow(): string {
  const now = new Date();
  const dd = String(now.getDate()).padStart(2, "0");
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  return `${dd}/${mm}/${now.getFullYear()}`;
}

export function formatCurrencyToken(amount: number, currency: "ILS" | "USD" | "EUR"): string {
  const sym = currency === "ILS" ? "₪" : currency === "EUR" ? "€" : "$";
  return `${sym}${Math.round(amount).toLocaleString("en-US")}`;
}
