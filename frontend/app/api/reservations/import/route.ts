import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  ConfirmImportRequestSchema,
  GmailImportRequestSchema,
} from "@/lib/validators/reservationImportSchemas";

const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;

export async function POST(req: NextRequest) {
  const base = getServerApiBaseUrl(req.headers.get("host"));
  const contentType = req.headers.get("content-type") || "";

  if (contentType.includes("multipart/form-data")) {
    try {
      const formData = await req.formData();
      const uploaded = formData.get("file");
      if (uploaded instanceof File && uploaded.size > MAX_UPLOAD_BYTES) {
        return NextResponse.json(
          { detail: "הקובץ גדול מדי (מקסימום 5MB)." },
          { status: 413 }
        );
      }
      const wantsSse =
        String(formData.get("stream") || "") === "true" ||
        (req.headers.get("accept") || "").includes("text/event-stream");

      const upstream = await fetch(`${base}/api/v1/reservations/import-file`, {
        method: "POST",
        headers: wantsSse ? { Accept: "text/event-stream" } : undefined,
        body: formData,
        signal: AbortSignal.timeout(25000),
      });

      if (
        wantsSse &&
        upstream.ok &&
        upstream.body &&
        (upstream.headers.get("content-type") || "").includes("text/event-stream")
      ) {
        return new Response(upstream.body, {
          status: upstream.status,
          headers: {
            "Content-Type": "text/event-stream",
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
          },
        });
      }

      const data = await upstream.json();
      return NextResponse.json(data, { status: upstream.status });
    } catch {
      return NextResponse.json(
        { detail: "שגיאה בחיבור לשירות פענוח ההזמנות." },
        { status: 503 }
      );
    }
  }

  let body: Record<string, unknown>;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const action = String(body.action || "import-gmail");
  const payload = body.payload ?? body;

  if (action === "import-gmail") {
    const parsed = GmailImportRequestSchema.safeParse(payload);
    if (!parsed.success) {
      return NextResponse.json(
        { detail: "Validation failed", error: parsed.error.flatten() },
        { status: 422 }
      );
    }
    try {
      const upstream = await fetch(`${base}/api/v1/reservations/import-gmail`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed.data),
        signal: AbortSignal.timeout(12000),
      });
      return NextResponse.json(await upstream.json(), { status: upstream.status });
    } catch {
      return NextResponse.json(
        { detail: "שגיאה בחיבור ל-Gmail MCP." },
        { status: 503 }
      );
    }
  }

  if (action === "confirm") {
    const parsed = ConfirmImportRequestSchema.safeParse(payload);
    if (!parsed.success) {
      return NextResponse.json(
        { detail: "Validation failed", error: parsed.error.flatten() },
        { status: 422 }
      );
    }
    try {
      const upstream = await fetch(`${base}/api/v1/reservations/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed.data),
        signal: AbortSignal.timeout(10000),
      });
      return NextResponse.json(await upstream.json(), { status: upstream.status });
    } catch {
      return NextResponse.json(
        { detail: "שגיאה בשמירת ההזמנות לטיול." },
        { status: 503 }
      );
    }
  }

  return NextResponse.json({ detail: "Unsupported reservation import action" }, { status: 400 });
}
