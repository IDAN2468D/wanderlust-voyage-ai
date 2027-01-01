import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import { CircadianPlanRequestSchema } from "@/lib/schemas/circadianSchemas";

export async function POST(req: NextRequest) {
  let rawBody: unknown;
  try {
    rawBody = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const parsed = CircadianPlanRequestSchema.safeParse(rawBody);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }

  const base = getServerApiBaseUrl(req.headers.get("host"));
  try {
    const res = await fetch(`${base}/api/v1/wellness/jet-lag-plan/ics`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) {
      return NextResponse.json({ detail: "Failed to generate .ics file" }, { status: res.status });
    }
    const icsText = await res.text();
    const disp = res.headers.get("content-disposition") || 'attachment; filename="jet-lag-plan.ics"';
    return new NextResponse(icsText, {
      status: 200,
      headers: {
        "Content-Type": "text/calendar; charset=utf-8",
        "Content-Disposition": disp,
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "Circadian .ics export temporarily unavailable." },
      { status: 503 }
    );
  }
}
