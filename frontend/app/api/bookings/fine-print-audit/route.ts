import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  FinePrintAuditRequestSchema,
  FinePrintAuditResponseSchema,
} from "@/lib/schemas/finePrintSchemas";

export async function POST(req: NextRequest) {
  let rawBody: unknown;
  try {
    rawBody = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const parsed = FinePrintAuditRequestSchema.safeParse(rawBody);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }

  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/bookings/fine-print-audit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    const data = await res.json();
    if (!res.ok) {
      return NextResponse.json(data, { status: res.status });
    }
    const validated = FinePrintAuditResponseSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, {
      status: 200,
    });
  } catch {
    return NextResponse.json(
      {
        detail:
          "Fine-print guardian backend unavailable. Verify cancellation terms directly with the provider.",
        fallback: true,
      },
      { status: 503 }
    );
  }
}
