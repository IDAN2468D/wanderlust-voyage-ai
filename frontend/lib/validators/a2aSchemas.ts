import { z } from "zod";

export const A2ATaskStateSchema = z.enum([
  "submitted",
  "working",
  "completed",
  "failed",
  "canceled",
]);

export const A2ACurrencySchema = z.enum(["ILS", "USD", "EUR"]);

export const TASK_ID_REGEX = /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/;
export const DDMMYYYY_REGEX = /^\d{2}\/\d{2}\/\d{4}$/;

export function isValidA2ATaskId(taskId: string): boolean {
  return TASK_ID_REGEX.test(taskId) && !taskId.includes("..");
}

export const AgentSkillSchema = z.object({
  id: z.string().min(1).max(64),
  name: z.string().min(1).max(120),
  description: z.string().min(1).max(400),
  tags: z.array(z.string()).default([]),
  examples: z.array(z.string()).default([]),
  inputModes: z.array(z.string()).default(["text/plain", "application/json"]),
  outputModes: z.array(z.string()).default(["application/json", "text/plain"]),
});

export const AgentCapabilitiesSchema = z.object({
  streaming: z.boolean().default(true),
  pushNotifications: z.boolean().default(false),
  stateTransitionHistory: z.boolean().default(true),
});

export const AgentAuthenticationSchema = z.object({
  schemes: z.array(z.string()).default(["bearer"]),
  credentials: z.string().nullable().optional(),
});

export const AgentCardSchema = z.object({
  name: z.string().min(1),
  description: z.string().default(""),
  url: z.string().min(1),
  version: z.string().default("1.0.0"),
  provider: z.record(z.string(), z.string()).default({}),
  capabilities: AgentCapabilitiesSchema.default({
    streaming: true,
    pushNotifications: false,
    stateTransitionHistory: true,
  }),
  authentication: AgentAuthenticationSchema.default({ schemes: ["bearer"], credentials: null }),
  defaultInputModes: z.array(z.string()).default(["text/plain", "application/json"]),
  defaultOutputModes: z.array(z.string()).default(["application/json", "text/plain"]),
  skills: z.array(AgentSkillSchema).default([]),
});

export const A2APartSchema = z.object({
  type: z.enum(["text", "data"]).default("text"),
  text: z.string().nullable().optional(),
  data: z.record(z.string(), z.unknown()).nullable().optional(),
});

export const A2AMessageSchema = z.object({
  role: z.enum(["user", "agent"]),
  parts: z.array(A2APartSchema).min(1),
});

export const A2AArtifactSchema = z.object({
  name: z.string().min(1).max(120),
  description: z.string().nullable().optional(),
  parts: z.array(A2APartSchema).min(1),
  index: z.number().int().nonnegative().default(0),
  lastChunk: z.boolean().default(true),
  metadata: z.record(z.string(), z.unknown()).default({}),
});

export const A2ATaskStatusSchema = z.object({
  state: A2ATaskStateSchema,
  message: A2AMessageSchema.nullable().optional(),
  timestamp: z.string().optional(),
});

export const A2ATaskRequestSchema = z.object({
  id: z.string().min(3).max(120).regex(TASK_ID_REGEX).optional(),
  sessionId: z.string().max(120).optional(),
  message: A2AMessageSchema,
  destination: z.string().max(120).optional(),
  start_date: z.string().regex(DDMMYYYY_REGEX).optional(),
  end_date: z.string().regex(DDMMYYYY_REGEX).optional(),
  currency: A2ACurrencySchema.default("ILS"),
  metadata: z.record(z.string(), z.unknown()).default({}),
});

export const A2ATaskResponseSchema = z.object({
  id: z.string().min(1),
  sessionId: z.string().nullable().optional(),
  status: A2ATaskStatusSchema,
  artifacts: z.array(A2AArtifactSchema).default([]),
  history: z.array(A2AMessageSchema).default([]),
  metadata: z.record(z.string(), z.unknown()).default({}),
});

export const A2ADelegateResultSchema = z.object({
  status: z.enum(["completed", "submitted", "working", "failed", "canceled", "blocked_untrusted_host"]),
  target_url: z.string(),
  task_id: z.string().nullable().optional(),
  source: z.enum(["remote_peer", "deterministic_fallback", "security_guard"]),
  reason: z.string().nullable().optional(),
  summary: z.string().nullable().optional(),
  artifacts: z.array(z.record(z.string(), z.unknown())).default([]),
  timestamp: z.string().optional(),
});

export type A2ATaskState = z.infer<typeof A2ATaskStateSchema>;
export type A2ACurrency = z.infer<typeof A2ACurrencySchema>;
export type AgentSkill = z.infer<typeof AgentSkillSchema>;
export type AgentCard = z.infer<typeof AgentCardSchema>;
export type A2APart = z.infer<typeof A2APartSchema>;
export type A2AMessage = z.infer<typeof A2AMessageSchema>;
export type A2AArtifact = z.infer<typeof A2AArtifactSchema>;
export type A2ATaskStatus = z.infer<typeof A2ATaskStatusSchema>;
export type A2ATaskRequest = z.infer<typeof A2ATaskRequestSchema>;
export type A2ATaskResponse = z.infer<typeof A2ATaskResponseSchema>;
export type A2ADelegateResult = z.infer<typeof A2ADelegateResultSchema>;

export const A2A_STATUS_LABELS: Record<A2ATaskState, { he: string; en: string }> = {
  submitted: { he: "ממתין", en: "Submitted" },
  working: { he: "בעיבוד", en: "Working" },
  completed: { he: "הושלם", en: "Completed" },
  failed: { he: "נכשל", en: "Failed" },
  canceled: { he: "בוטל", en: "Canceled" },
};

export function formatA2ATimestamp(input?: string | null): string {
  const dt = input ? new Date(input) : new Date();
  if (Number.isNaN(dt.getTime())) return input || "";
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(dt.getDate())}/${p(dt.getMonth() + 1)}/${dt.getFullYear()} ${p(dt.getHours())}:${p(dt.getMinutes())}`;
}
