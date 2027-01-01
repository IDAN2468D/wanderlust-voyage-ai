import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  DisruptionCheckRequestSchema,
  SwapProposalSchema,
} from "@/lib/schemas/disruptionSwapSchemas";

export const dynamic = "force-dynamic";

export async function POST(req: NextRequest) {
  let raw: unknown;
  try {
    raw = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const parsed = DisruptionCheckRequestSchema.safeParse(raw);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }

  const base = process.env.BACKEND_URL?.trim().replace(/\/+$/, "") || getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/disruptions/evaluate-swap`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(6000),
    });
    const data = await res.json();
    if (!res.ok) return NextResponse.json(data, { status: res.status });
    const validated = SwapProposalSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, { status: 200 });
  } catch {
    return NextResponse.json(
      { detail: "Disruption scanner unavailable", fallback_used: true },
      { status: 503 }
    );
  }
}
