import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  VatTrackerRequestSchema,
  VatTrackerResponseSchema,
} from "@/lib/schemas/vatTrackerSchemas";

export async function POST(req: NextRequest) {
  let rawBody: unknown;
  try {
    rawBody = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const parsed = VatTrackerRequestSchema.safeParse(rawBody);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }

  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/shopping/vat-tracker/calculate`, {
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
    const validated = VatTrackerResponseSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, {
      status: 200,
    });
  } catch {
    return NextResponse.json(
      {
        detail: "VAT tracker backend unavailable. Verify customs rules officially.",
        fallback: true,
      },
      { status: 503 }
    );
  }
}

export async function GET(req: NextRequest) {
  const tripId = req.nextUrl.searchParams.get("trip_id")?.trim();
  if (!tripId) {
    return NextResponse.json({ detail: "trip_id query param is required" }, { status: 400 });
  }
  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(
      `${base}/api/v1/shopping/vat-tracker/${encodeURIComponent(tripId)}`,
      { cache: "no-store", signal: AbortSignal.timeout(5000) }
    );
    const data = await res.json();
    if (!res.ok) {
      return NextResponse.json(data, { status: res.status });
    }
    const validated = VatTrackerResponseSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, {
      status: 200,
    });
  } catch {
    return NextResponse.json(
      { detail: "VAT tracker backend unavailable", fallback: true },
      { status: 503 }
    );
  }
}
