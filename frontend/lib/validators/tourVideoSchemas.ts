import { z } from "zod";

export const RenderProfileSchema = z.enum([
  "preview",
  "cinematic",
  "ultra_cycles",
]);

export const TourVideoModeSchema = z.enum(["local", "worker", "offline"]);

export const TourVideoJobStateSchema = z.enum([
  "queued",
  "rendering",
  "completed",
  "failed",
]);

export const TourVideoCapabilitiesSchema = z.object({
  available: z.boolean(),
  mode: TourVideoModeSchema.default("offline"),
  reason: z.string().nullable().optional(),
  profiles: z.array(z.string()).default(["preview", "cinematic"]),
  blender_path: z.string().nullable().optional(),
});

export const TourVideoStopInputSchema = z.object({
  name: z.string().min(1).max(120),
  city: z.string().min(1).max(120).optional(),
  lat: z.number().min(-90).max(90).optional(),
  lon: z.number().min(-180).max(180).optional(),
  day_number: z.number().int().positive().optional(),
});

export const TourVideoRequestSchema = z.object({
  trip_id: z.string().min(1).max(128).nullable().optional(),
  title: z.string().min(1).max(120).nullable().optional(),
  profile: RenderProfileSchema.default("preview"),
  lighting: z.string().min(1).max(32).default("golden_hour"),
  stops: z.array(z.union([z.string().min(1).max(120), TourVideoStopInputSchema])).min(1).max(12),
});

export const TourVideoJobStatusSchema = z.object({
  job_id: z.string().min(1),
  status: TourVideoJobStateSchema,
  profile: RenderProfileSchema.or(z.string()).default("preview"),
  progress_pct: z.number().min(0).max(100).default(0),
  cached: z.boolean().default(false),
  video_url: z.string().nullable().optional(),
  file_size_bytes: z.number().nonnegative().nullable().optional(),
  error: z.string().nullable().optional(),
  plan_hash: z.string().nullable().optional(),
});

export type RenderProfile = z.infer<typeof RenderProfileSchema>;
export type TourVideoCapabilities = z.infer<typeof TourVideoCapabilitiesSchema>;
export type TourVideoRequest = z.infer<typeof TourVideoRequestSchema>;
export type TourVideoJobStatus = z.infer<typeof TourVideoJobStatusSchema>;

export const OFFLINE_CAPABILITIES: TourVideoCapabilities = {
  available: false,
  mode: "offline",
  reason: "worker_offline",
  profiles: ["preview", "cinematic"],
  blender_path: null,
};

export function formatBytesCompact(bytes?: number | null): string {
  if (!bytes || bytes <= 0) return "";
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function resolveProxyVideoUrl(job: TourVideoJobStatus): string {
  const safeId = encodeURIComponent(job.job_id);
  if (job.video_url && job.video_url.startsWith("/api/tour-videos/")) {
    return job.video_url;
  }
  return `/api/tour-videos/${safeId}/file`;
}
