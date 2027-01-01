import { z } from "zod";

export const ExpenseCategorySchema = z.enum([
  "flight",
  "hotel",
  "meal",
  "ground_transit",
  "leisure",
]);

export const PolicyStatusSchema = z.enum([
  "COMPLIANT",
  "CAPPED_PARTIAL",
  "PERSONAL_ONLY",
]);

const isValidIlDate = (value: string): boolean => {
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(value);
  if (!match) return false;
  const day = Number(match[1]);
  const month = Number(match[2]);
  const year = Number(match[3]);
  const dt = new Date(Date.UTC(year, month - 1, day));
  return (
    dt.getUTCFullYear() === year &&
    dt.getUTCMonth() === month - 1 &&
    dt.getUTCDate() === day
  );
};

export const BleisureExpenseItemSchema = z
  .object({
    date_str: z
      .string()
      .regex(/^\d{2}\/\d{2}\/\d{4}$/, "Date must use DD/MM/YYYY format")
      .refine(isValidIlDate, "Invalid calendar date"),
    category: ExpenseCategorySchema,
    description: z.string().trim().min(2).max(120),
    amount_ils: z.number().positive(),
    is_work_day: z.boolean().default(true),
  })
  .strict();

export const BleisureSplitRequestSchema = z
  .object({
    trip_name: z.string().trim().min(2).max(100),
    daily_per_diem_ils: z.number().positive().default(320),
    max_hotel_night_ils: z.number().positive().default(900),
    items: z.array(BleisureExpenseItemSchema).min(1).max(80),
  })
  .strict();

export const BleisureSplitItemResultSchema = z
  .object({
    date_str: z.string(),
    category: z.string(),
    description: z.string(),
    reimbursable_ils: z.number().nonnegative(),
    personal_ils: z.number().nonnegative(),
    policy_status: PolicyStatusSchema,
    note_he: z.string(),
  })
  .strict();

export const BleisureSplitResponseSchema = z
  .object({
    trip_name: z.string(),
    total_trip_ils: z.number().nonnegative(),
    total_reimbursable_ils: z.number().nonnegative(),
    total_personal_ils: z.number().nonnegative(),
    policy_violations_count: z.number().int().nonnegative(),
    items: z.array(BleisureSplitItemResultSchema),
    disclaimer_he: z.string(),
  })
  .strict();

export type ExpenseCategory = z.infer<typeof ExpenseCategorySchema>;
export type PolicyStatus = z.infer<typeof PolicyStatusSchema>;
export type BleisureExpenseItem = z.infer<typeof BleisureExpenseItemSchema>;
export type BleisureSplitRequest = z.infer<typeof BleisureSplitRequestSchema>;
export type BleisureSplitItemResult = z.infer<typeof BleisureSplitItemResultSchema>;
export type BleisureSplitResponse = z.infer<typeof BleisureSplitResponseSchema>;
