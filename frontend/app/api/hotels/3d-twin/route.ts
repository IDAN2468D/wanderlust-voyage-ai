import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  HotelTwinAnalysisSchema,
  HotelTwinJobResponseSchema,
  HotelTwinRequestSchema,
} from "@/lib/schemas/hotelTwinSchemas";

export const dynamic = "force-dynamic";

function absolutizeVideoUrl<T extends { video_url?: string | null }>(data: T, base: string): T {
  if (data.video_url && data.video_url.startsWith("/")) {
    return { ...data, video_url: `${base}${data.video_url}` };
  }
  return data;
}

export async function POST(req: NextRequest) {
  const rawBody = await req.json().catch(() => null);
  if (!rawBody) {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }
  const parsed = HotelTwinRequestSchema.safeParse(rawBody);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }
  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/hotels/3d-twin`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(60000),
    });
    const data = await res.json().catch(() => null);
    if (!res.ok || !data) {
      return NextResponse.json(data ?? { detail: "Upstream error" }, { status: res.status || 502 });
    }
    const validated = HotelTwinAnalysisSchema.safeParse(data);
    return NextResponse.json(absolutizeVideoUrl(validated.success ? validated.data : data, base), { status: 200 });
  } catch {
    return NextResponse.json(
      {
        hotel_name: parsed.data.hotel_name,
        city: parsed.data.city,
        lat: parsed.data.lat ?? 41.9028,
        lon: parsed.data.lon ?? 12.4964,
        quietness_score: 76,
        noise_risk_level: "QUIET",
        walkability_score: 88,
        max_slope_percent: 3.4,
        estimated_direct_sun_hours: 7.2,
        anchors: [
          { category: "metro", name: "Central Metro", distance_m: 260, walk_minutes: 4, elevation_gain_m: 4 },
          { category: "chabad_kosher", name: "Chabad & Kosher", distance_m: 420, walk_minutes: 6, elevation_gain_m: 8 },
          { category: "landmark", name: "Old Town Square", distance_m: 510, walk_minutes: 7, elevation_gain_m: 11 },
        ],
        summary_he: `תצוגת WebGL מקומית עבור ${parsed.data.hotel_name} (${parsed.data.city}) — השרת זמנית לא זמין.`,
        render_status: "webgl_fallback",
        video_url: null,
        fallback_used: true,
        check_in_date: parsed.data.check_in_date,
        solar_keyframes: [
          { hour: 8, azimuth_deg: 100, elevation_deg: 18 },
          { hour: 12, azimuth_deg: 180, elevation_deg: 58 },
          { hour: 16, azimuth_deg: 245, elevation_deg: 32 },
          { hour: 19, azimuth_deg: 278, elevation_deg: 8 },
        ],
        acoustic_rings: [
          { label: "Hotel Courtyard", radius_m: 55, risk_level: "QUIET", offset_x_m: 0, offset_y_m: 0 },
          { label: "Street Buffer", radius_m: 125, risk_level: "MODERATE", offset_x_m: 10, offset_y_m: -8 },
        ],
      },
      { status: 200 }
    );
  }
}

export async function GET(req: NextRequest) {
  const jobId = req.nextUrl.searchParams.get("job_id")?.trim();
  if (!jobId) {
    return NextResponse.json({ detail: "Missing job_id" }, { status: 400 });
  }
  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/hotels/3d-twin/${encodeURIComponent(jobId)}`, {
      cache: "no-store",
      signal: AbortSignal.timeout(15000),
    });
    const data = await res.json().catch(() => null);
    if (!res.ok || !data) {
      return NextResponse.json(data ?? { detail: "Job not found" }, { status: res.status || 404 });
    }
    const validated = HotelTwinJobResponseSchema.safeParse(data);
    return NextResponse.json(absolutizeVideoUrl(validated.success ? validated.data : data, base), { status: 200 });
  } catch {
    return NextResponse.json(
      { job_id: jobId, render_status: "webgl_fallback", progress_pct: 0, fallback_used: true },
      { status: 200 }
    );
  }
}
