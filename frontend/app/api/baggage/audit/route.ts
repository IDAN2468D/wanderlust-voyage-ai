import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  BaggageAuditRequestSchema,
  BaggageAuditResponseSchema,
  MAX_BAGGAGE_IMAGE_BYTES,
  TLV_AIRLINES,
} from "@/lib/schemas/baggageAuditorSchemas";

export async function GET(req: NextRequest) {
  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/baggage/airlines`, {
      cache: "no-store",
      signal: AbortSignal.timeout(4000),
    });
    if (res.ok) return NextResponse.json(await res.json(), { status: 200 });
  } catch {
    // Graceful offline fallback list
  }
  return NextResponse.json(
    { rules_version: "2026-Q4", airlines: [...TLV_AIRLINES], fallback: true },
    { status: 200 }
  );
}

export async function POST(req: NextRequest) {
  const base = getServerApiBaseUrl(req.headers.get("host"));
  const stream = req.nextUrl.searchParams.get("stream") === "true";
  const ctype = (req.headers.get("content-type") || "").toLowerCase();
  const target = `${base}/api/v1/baggage/audit${stream ? "?stream=true" : ""}`;

  try {
    let body: BodyInit;
    const headers: Record<string, string> = {};

    if (ctype.includes("multipart/form-data")) {
      const incoming = await req.formData();
      const file = incoming.get("file");
      if (file instanceof File && file.size > MAX_BAGGAGE_IMAGE_BYTES) {
        return NextResponse.json({ detail: "Image exceeds 5 MB limit" }, { status: 413 });
      }
      body = incoming;
    } else {
      let rawBody: unknown;
      try {
        rawBody = await req.json();
      } catch {
        return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
      }
      const parsed = BaggageAuditRequestSchema.safeParse(rawBody);
      if (!parsed.success) {
        return NextResponse.json(
          { detail: "Validation failed", issues: parsed.error.flatten() },
          { status: 422 }
        );
      }
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(parsed.data);
    }

    const res = await fetch(target, {
      method: "POST",
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });

    if (stream && res.ok && res.body) {
      return new NextResponse(res.body, {
        status: 200,
        headers: {
          "Content-Type": "text/event-stream",
          "Cache-Control": "no-cache",
        },
      });
    }

    const data = await res.json();
    if (!res.ok) return NextResponse.json(data, { status: res.status });
    const validated = BaggageAuditResponseSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, { status: 200 });
  } catch {
    return NextResponse.json(
      { detail: "Baggage auditor backend unavailable. Verify on airline portal.", fallback_used: true },
      { status: 503 }
    );
  }
}
