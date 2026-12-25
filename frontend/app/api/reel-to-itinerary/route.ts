import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  ReelExtractRequestSchema,
  ReelKmlExportRequestSchema,
} from "@/lib/validators/reelItinerarySchemas";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(req: NextRequest) {
  let body: Record<string, unknown>;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const action = String(body.action || "extract");
  const payload = body.payload ?? body;
  const base = getServerApiBaseUrl(req.headers.get("host"));

  if (action === "export-kml") {
    const parsed = ReelKmlExportRequestSchema.safeParse(payload);
    if (!parsed.success) {
      return NextResponse.json({ detail: "Invalid KML payload", error: parsed.error.flatten() }, { status: 422 });
    }
    try {
      const upstream = await fetch(`${base}/api/v1/reel-to-itinerary/export-kml`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed.data),
        signal: AbortSignal.timeout(10000),
      });
      if (!upstream.ok) {
        const errText = await upstream.text();
        return NextResponse.json({ detail: errText || "KML export failed" }, { status: upstream.status });
      }
      const kmlXml = await upstream.text();
      return new NextResponse(kmlXml, {
        status: 200,
        headers: {
          "Content-Type": "application/vnd.google-earth.kml+xml; charset=utf-8",
          "Content-Disposition": upstream.headers.get("content-disposition") || 'attachment; filename="reel-route.kml"',
        },
      });
    } catch {
      return NextResponse.json({ detail: "Backend unavailable for KML export" }, { status: 503 });
    }
  }

  const parsed = ReelExtractRequestSchema.safeParse(payload);
  if (!parsed.success) {
    return NextResponse.json({ detail: "Validation failed", error: parsed.error.flatten() }, { status: 422 });
  }

  const wantsStream = parsed.data.stream;
  try {
    const upstream = await fetch(`${base}/api/v1/reel-to-itinerary/extract`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: wantsStream ? "text/event-stream" : "application/json",
      },
      body: JSON.stringify(parsed.data),
      signal: AbortSignal.timeout(25000),
    });

    if (!upstream.ok) {
      const detail = await upstream.text();
      return NextResponse.json({ detail: detail || "Reel extraction failed" }, { status: upstream.status });
    }

    if (wantsStream && upstream.body) {
      return new NextResponse(upstream.body, {
        status: 200,
        headers: {
          "Content-Type": "text/event-stream; charset=utf-8",
          "Cache-Control": "no-cache, no-transform",
          Connection: "keep-alive",
          "X-Accel-Buffering": "no",
        },
      });
    }

    return NextResponse.json(await upstream.json(), { status: 200 });
  } catch {
    if (wantsStream) {
      const fallbackFrame = `event: error\ndata: ${JSON.stringify({ detail: "Backend SSE stream unavailable" })}\n\n`;
      return new NextResponse(fallbackFrame, {
        status: 503,
        headers: { "Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-cache" },
      });
    }
    return NextResponse.json({ detail: "Reel backend proxy failed" }, { status: 503 });
  }
}
