import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  TravelerDnaInputSchema,
  TravelerDnaPassportSchema,
  TravelerDnaVerifyResponseSchema,
} from "@/lib/schemas/travelerDnaSchemas";

export const dynamic = "force-dynamic";

export async function POST(req: NextRequest) {
  const rawBody = await req.json().catch(() => null);
  if (!rawBody) {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const action = req.nextUrl.searchParams.get("action") === "verify" ? "verify" : "export";
  const schema = action === "verify" ? TravelerDnaPassportSchema : TravelerDnaInputSchema;
  const parsed = schema.safeParse(rawBody);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }

  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/profile/traveler-dna/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    const data = await res.json().catch(() => null);
    if (!res.ok || !data) {
      return NextResponse.json(
        data ?? { detail: "Traveler DNA upstream error" },
        { status: res.status || 502 }
      );
    }
    const respSchema =
      action === "verify" ? TravelerDnaVerifyResponseSchema : TravelerDnaPassportSchema;
    const validated = respSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, {
      status: 200,
      headers: {
        "X-Agent-Stage": "[STAGE: TRAVELER_DNA]",
        "X-PII-Stripped": "true",
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "Traveler DNA service unavailable" },
      { status: 503 }
    );
  }
}
