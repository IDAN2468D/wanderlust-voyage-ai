import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  VisionScanRequestSchema,
  VisionScanResponseSchema,
} from "@/lib/validators/visionScanSchemas";

export const dynamic = "force-dynamic";

function resolveBackendUrl(req: NextRequest): string {
  const envOverride = process.env.BACKEND_URL?.trim();
  if (envOverride) return envOverride.replace(/\/+$/, "");
  return getServerApiBaseUrl(req.headers.get("host"));
}

async function parseUpstreamJson(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return { detail: res.statusText || "Empty upstream response" };
  try {
    return JSON.parse(text);
  } catch {
    return { detail: text };
  }
}

export async function POST(req: NextRequest) {
  const base = resolveBackendUrl(req);
  const contentType = (req.headers.get("content-type") || "").toLowerCase();
  const auth = req.headers.get("authorization");
  let wantStream = (req.headers.get("accept") || "").includes("text/event-stream");

  const headers = new Headers();
  if (auth) headers.set("Authorization", auth);

  let body: BodyInit;

  if (contentType.includes("multipart/form-data")) {
    let form: FormData;
    try {
      form = await req.formData();
    } catch {
      return NextResponse.json({ detail: "Invalid multipart form data" }, { status: 400 });
    }
    if (String(form.get("stream") || "").toLowerCase() === "true") {
      wantStream = true;
    }
    body = form;
  } else {
    let rawJson: unknown;
    try {
      rawJson = await req.json();
    } catch {
      return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
    }
    const parsed = VisionScanRequestSchema.safeParse(rawJson);
    if (!parsed.success) {
      return NextResponse.json(
        { detail: "Validation failed", issues: parsed.error.flatten() },
        { status: 422 }
      );
    }
    if (parsed.data.stream) wantStream = true;
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(parsed.data);
  }

  if (wantStream) headers.set("Accept", "text/event-stream");

  try {
    const res = await fetch(`${base}/api/v1/vision/scan-menu-receipt`, {
      method: "POST",
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(wantStream ? 45000 : 25000),
    });

    if (!res.ok) {
      const data = await parseUpstreamJson(res);
      return NextResponse.json(data, { status: res.status });
    }

    if (wantStream) {
      if (!res.body) {
        return NextResponse.json({ detail: "Upstream SSE stream empty" }, { status: 502 });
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
    }

    const data = await parseUpstreamJson(res);
    const validated = VisionScanResponseSchema.safeParse(data);
    return NextResponse.json(validated.success ? validated.data : data, { status: res.status });
  } catch {
    return NextResponse.json(
      { detail: "Vision scan backend temporarily unavailable" },
      { status: 503 }
    );
  }
}
