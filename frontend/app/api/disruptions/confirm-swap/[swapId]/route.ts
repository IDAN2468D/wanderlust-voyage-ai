import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  SwapConfirmationRequestSchema,
  SwapConfirmationResponseSchema,
} from "@/lib/schemas/disruptionSwapSchemas";

export const dynamic = "force-dynamic";

export async function POST(
  req: NextRequest,
  context: { params: Promise<{ swapId: string }> }
) {
  const { swapId } = await context.params;
  if (!/^sw_[a-zA-Z0-9]{4,32}$/.test(swapId)) {
    return NextResponse.json({ detail: "Invalid swapId format" }, { status: 400 });
  }

  let raw: unknown;
  try {
    raw = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const parsed = SwapConfirmationRequestSchema.safeParse(raw);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }

  const base = process.env.BACKEND_URL?.trim().replace(/\/+$/, "") || getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/disruptions/confirm-swap/${encodeURIComponent(swapId)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(6000),
    });
    const data = await res.json();
    if (!res.ok) return NextResponse.json(data, { status: res.status });
    const validated = SwapConfirmationResponseSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, { status: 200 });
  } catch {
    return NextResponse.json(
      { detail: "Disruption confirmation backend unavailable", fallback_used: true },
      { status: 503 }
    );
  }
}
