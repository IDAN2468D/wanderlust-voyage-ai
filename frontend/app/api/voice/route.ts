import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  PhrasebookRequestSchema,
  PhrasebookResponseSchema,
  VoiceQueryRequestSchema,
} from "@/lib/validators/voiceSchemas";

export const dynamic = "force-dynamic";

function resolveBackendUrl(req: NextRequest): string {
  const envOverride = process.env.BACKEND_URL?.trim();
  if (envOverride) return envOverride.replace(/\/+$/, "");
  return getServerApiBaseUrl(req.headers.get("host"));
}

async function safeJson(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return { detail: res.statusText || "Empty upstream response" };
  try {
    return JSON.parse(text);
  } catch {
    return { detail: text };
  }
}

export async function POST(req: NextRequest) {
  let body: Record<string, unknown>;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const action = String(body.action || "phrasebook");
  const base = resolveBackendUrl(req);

  if (action === "phrasebook") {
    const parsed = PhrasebookRequestSchema.safeParse(body.payload ?? body);
    if (!parsed.success) {
      return NextResponse.json(
        { detail: "Validation failed", issues: parsed.error.flatten() },
        { status: 422 }
      );
    }
    try {
      const res = await fetch(`${base}/api/v1/voice/phrasebook`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed.data),
        cache: "no-store",
        signal: AbortSignal.timeout(6000),
      });
      const data = await safeJson(res);
      if (!res.ok) return NextResponse.json(data, { status: res.status });
      const validated = PhrasebookResponseSchema.safeParse(data);
      return NextResponse.json(validated.success ? validated.data : data, { status: 200 });
    } catch {
      return NextResponse.json(
        { detail: "Voice phrasebook backend unavailable", fallback_used: true },
        { status: 503 }
      );
    }
  }

  if (action === "concierge-stream") {
    const parsed = VoiceQueryRequestSchema.safeParse(body.payload ?? body);
    if (!parsed.success) {
      return NextResponse.json(
        { detail: "Validation failed", issues: parsed.error.flatten() },
        { status: 422 }
      );
    }
    try {
      const res = await fetch(`${base}/api/v1/voice/concierge-stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "text/event-stream",
        },
        body: JSON.stringify(parsed.data),
        cache: "no-store",
        signal: AbortSignal.timeout(20000),
      });
      if (!res.ok) {
        const errData = await safeJson(res);
        return NextResponse.json(errData, { status: res.status });
      }
      if (!res.body) {
        return NextResponse.json({ detail: "Empty SSE stream" }, { status: 502 });
      }
      return new Response(res.body, {
        status: 200,
        headers: {
          "Content-Type": "text/event-stream; charset=utf-8",
          "Cache-Control": "no-cache, no-transform",
          Connection: "keep-alive",
          "X-Accel-Buffering": "no",
        },
      });
    } catch {
      return NextResponse.json(
        { detail: "Voice concierge stream unavailable", fallback_used: true },
        { status: 503 }
      );
    }
  }

  return NextResponse.json({ detail: "Unsupported voice action" }, { status: 400 });
}
