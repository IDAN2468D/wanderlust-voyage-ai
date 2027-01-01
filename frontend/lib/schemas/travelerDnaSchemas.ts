import { z } from "zod";

export const DNA_CONTEXT_URN = "urn:wanderlust:traveler-dna:v1" as const;
export const DNA_SCHEMA_VERSION = "1.0.0" as const;

export const KosherLevelSchema = z.enum(["none", "kosher_style", "strict_glatt"]);
export const DnaCurrencySchema = z.enum(["ILS", "USD", "EUR"]);

export const TravelerDnaInputSchema = z
  .object({
    pace_score: z.number().int().min(0).max(100).default(60),
    luxury_score: z.number().int().min(0).max(100).default(55),
    culinary_score: z.number().int().min(0).max(100).default(70),
    quiet_sleep_priority: z.number().int().min(0).max(100).default(75),
    max_daily_walk_km: z.number().min(1).max(30).default(8),
    kosher_level: KosherLevelSchema.default("none"),
    shabbat_observant: z.boolean().default(false),
    preferred_currency: DnaCurrencySchema.default("ILS"),
    allergies_tags: z.array(z.string().max(40)).max(10).default([]),
  })
  .strict();

export const TravelerDnaPassportSchema = z
  .object({
    context_urn: z.string().min(1),
    schema_version: z.string().min(1),
    issued_at_date: z.string().regex(/^\d{2}\/\d{2}\/\d{4}$/),
    persona_label_he: z.string().min(2).max(80),
    preferences: TravelerDnaInputSchema,
    pii_stripped: z.boolean(),
    signature_sha256: z.string().length(64),
  })
  .strict();

export const TravelerDnaVerifyResponseSchema = z
  .object({
    valid: z.boolean(),
    reason: z.string().nullable().default(null),
    context_urn: z.string().default(DNA_CONTEXT_URN),
    issued_at_date: z.string().nullable().default(null),
    pii_clean: z.boolean().default(true),
  })
  .strict();

export type KosherLevel = z.infer<typeof KosherLevelSchema>;
export type DnaCurrency = z.infer<typeof DnaCurrencySchema>;
export type TravelerDnaInput = z.infer<typeof TravelerDnaInputSchema>;
export type TravelerDnaPassport = z.infer<typeof TravelerDnaPassportSchema>;
export type TravelerDnaVerifyResponse = z.infer<typeof TravelerDnaVerifyResponseSchema>;

export function toJsonLdPassport(passport: TravelerDnaPassport): Record<string, unknown> {
  return {
    "@context": {
      "@vocab": `${DNA_CONTEXT_URN}#`,
      schema: "https://schema.org/",
    },
    "@type": "TravelerDnaPassport",
    ...passport,
  };
}
