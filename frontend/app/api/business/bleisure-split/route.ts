import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  BleisureSplitRequestSchema,
  BleisureSplitResponseSchema,
} from "@/lib/schemas/bleisureSchemas";

export async function POST(req: NextRequest) {
  let rawBody: unknown;
  try {
    rawBody = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const parsed = BleisureSplitRequestSchema.safeParse(rawBody);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }

  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/business/bleisure-split`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    const data = await res.json();
    if (!res.ok) {
      return NextResponse.json(data, { status: res.status });
    }
    const validated = BleisureSplitResponseSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, {
      status: 200,
    });
  } catch {
    return NextResponse.json(
      {
        detail: "Bleisure split backend unavailable. Retry shortly.",
        fallback: true,
      },
      { status: 503 }
    );
  }
}
