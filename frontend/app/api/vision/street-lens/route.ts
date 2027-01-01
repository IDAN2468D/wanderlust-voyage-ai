import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  MAX_LENS_IMAGE_BYTES,
  StreetLensResponseSchema,
} from "@/lib/schemas/streetLensSchemas";

export async function POST(req: NextRequest) {
  const base = getServerApiBaseUrl(req.headers.get("host"));
  const ctype = (req.headers.get("content-type") || "").toLowerCase();

  try {
    let body: BodyInit;
    const headers: Record<string, string> = {};

    if (ctype.includes("multipart/form-data")) {
      const incoming = await req.formData();
      const file = incoming.get("file");
      if (!(file instanceof File)) {
        return NextResponse.json({ detail: "Missing image file" }, { status: 400 });
      }
      if (file.size > MAX_LENS_IMAGE_BYTES) {
        return NextResponse.json({ detail: "Image exceeds 5 MB limit" }, { status: 413 });
      }
      const out = new FormData();
      out.append("file", file, file.name);
      const cat = incoming.get("category_hint");
      if (typeof cat === "string" && cat) out.append("category_hint", cat);
      body = out;
    } else {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(await req.json());
    }

    const res = await fetch(`${base}/api/v1/vision/street-lens`, {
      method: "POST",
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    const data = await res.json();
    if (!res.ok) return NextResponse.json(data, { status: res.status });
    const parsed = StreetLensResponseSchema.safeParse(data);
    return NextResponse.json(parsed.success ? parsed.data : data, { status: 200 });
  } catch {
    return NextResponse.json(
      { detail: "Street Vision Lens backend temporarily unavailable.", fallback_used: true },
      { status: 503 }
    );
  }
}
