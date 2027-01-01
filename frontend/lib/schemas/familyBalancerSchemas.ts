import { z } from "zod";

export const AgeGroupSchema = z.enum([
  "toddler_0_3",
  "kid_4_11",
  "teen_12_17",
  "adult",
  "senior_65_plus",
]);

export const FrictionLevelSchema = z.enum(["EASY", "MODERATE", "HIGH_FRICTION"]);

export const DMY_DATE_RE = /^\d{2}\/\d{2}\/\d{4}$/;

export function isValidDmyDate(value: string): boolean {
  if (!DMY_DATE_RE.test(value)) return false;
  const [dd, mm, yyyy] = value.split("/").map(Number);
  const dt = new Date(Date.UTC(yyyy, mm - 1, dd));
  return (
    dt.getUTCFullYear() === yyyy &&
    dt.getUTCMonth() === mm - 1 &&
    dt.getUTCDate() === dd
  );
}

export const FamilyBalanceRequestSchema = z
  .object({
    city: z.string().trim().min(2).max(80),
    age_groups: z.array(AgeGroupSchema).min(1).max(12),
    needs_stroller_or_step_free: z.boolean().default(false),
    planned_activities: z.array(z.string().trim().min(1)).min(1).max(12),
    trip_date: z
      .string()
      .trim()
      .refine(isValidDmyDate, "תאריך חייב להיות בפורמט DD/MM/YYYY")
      .nullable()
      .optional(),
  })
  .strict();

export const ActivityAccessibilityFlagSchema = z
  .object({
    activity: z.string(),
    friction_level: FrictionLevelSchema,
    note_he: z.string(),
    step_free_alternative_he: z.string().nullable().optional(),
  })
  .strict();

export const FamilyBalanceResponseSchema = z
  .object({
    city: z.string(),
    recommended_max_walk_km: z.number().min(1).max(15),
    mandatory_rest_window: z.string(),
    pacing_score: z.number().int().min(0).max(100),
    activity_flags: z.array(ActivityAccessibilityFlagSchema),
    family_checklist_he: z.array(z.string()),
    disclaimer_he: z.string(),
  })
  .strict();

export type AgeGroup = z.infer<typeof AgeGroupSchema>;
export type FrictionLevel = z.infer<typeof FrictionLevelSchema>;
export type FamilyBalanceRequest = z.infer<typeof FamilyBalanceRequestSchema>;
export type ActivityAccessibilityFlag = z.infer<typeof ActivityAccessibilityFlagSchema>;
export type FamilyBalanceResponse = z.infer<typeof FamilyBalanceResponseSchema>;

export const AGE_GROUP_OPTIONS: Array<{
  value: AgeGroup;
  labelHe: string;
  labelEn: string;
}> = [
  { value: "toddler_0_3", labelHe: "פעוט (0–3)", labelEn: "Toddler (0–3)" },
  { value: "kid_4_11", labelHe: "ילד (4–11)", labelEn: "Kid (4–11)" },
  { value: "teen_12_17", labelHe: "נער (12–17)", labelEn: "Teen (12–17)" },
  { value: "adult", labelHe: "מבוגר", labelEn: "Adult" },
  { value: "senior_65_plus", labelHe: "גיל שלישי (65+)", labelEn: "Senior (65+)" },
];
