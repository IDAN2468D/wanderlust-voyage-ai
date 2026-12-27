import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import { OFFLINE_CAPABILITIES, TourVideoRequestSchema } from "@/lib/validators/tourVideoSchemas";

export const dynamic = "force-dynamic";

type RouteContext = { params: Promise<{ path: string[] }> };
const INVALID_SEG = (s: string) => !s || s === "." || s === ".." || /[\\/]/.test(s);

function copyVideoHeaders(upstream: Response): Headers {
  const headers = new Headers();
  headers.set("Content-Type", upstream.headers.get("content-type") || "video/mp4");
  for (const k of ["content-length", "content-range", "accept-ranges", "content-disposition", "etag"]) {
    const v = upstream.headers.get(k);
    if (v) headers.set(k, v);
  }
  headers.set("Cache-Control", upstream.headers.get("cache-control") || "private, max-age=3600");
  return headers;
}

export async function GET(req: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  if (!path.length || path.length > 4 || path.some(INVALID_SEG)) {
    return NextResponse.json({ detail: "Invalid tour-video path" }, { status: 400 });
  }
  const joined = path.join("/");
  const isFile = path[path.length - 1] === "file";
  const base = getServerApiBaseUrl(req.headers.get("host"));
  const upstream = `${base}/api/v1/tour-videos/${path.map(encodeURIComponent).join("/")}${req.nextUrl.search}`;

  const headers = new Headers();
  const auth = req.headers.get("authorization");
  const range = req.headers.get("range");
  if (auth) headers.set("Authorization", auth);
  if (range) headers.set("Range", range);

  try {
    const res = await fetch(upstream, {
      method: "GET",
      headers,
      cache: "no-store",
      signal: AbortSignal.timeout(isFile ? 120000 : 8000),
    });
    if (isFile && res.ok) {
      if (!res.body) return NextResponse.json({ detail: "Empty video stream" }, { status: 502 });
      return new Response(res.body, { status: res.status, headers: copyVideoHeaders(res) });
    }
    const data = await res.json().catch(() => ({ detail: res.statusText || "Upstream error" }));
    return NextResponse.json(data, { status: res.status });
  } catch {
    if (joined === "capabilities") return NextResponse.json(OFFLINE_CAPABILITIES, { status: 200 });
    return NextResponse.json({ detail: "Tour video service offline", reason: "worker_offline" }, { status: 503 });
  }
}

export async function POST(req: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  if (path.some(INVALID_SEG) || path.length > 2) {
    return NextResponse.json({ detail: "Invalid tour-video path" }, { status: 400 });
  }
  const rawBody = await req.json().catch(() => null);
  if (!rawBody) return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });

  const parsed = TourVideoRequestSchema.safeParse(rawBody);
  if (!parsed.success) {
    return NextResponse.json({ detail: "Validation failed", issues: parsed.error.flatten() }, { status: 422 });
  }

  const joined = path.join("/");
  const suffix = !joined || joined === "jobs" || joined === "create" ? "" : `/${path.map(encodeURIComponent).join("/")}`;
  const base = getServerApiBaseUrl(req.headers.get("host"));
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const auth = req.headers.get("authorization");
  if (auth) headers.Authorization = auth;

  try {
    const res = await fetch(`${base}/api/v1/tour-videos${suffix}`, {
      method: "POST",
      headers,
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(15000),
    });
    const data = await res.json().catch(() => ({ detail: res.statusText || "Upstream error" }));
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({ detail: "Tour video service offline", reason: "worker_offline" }, { status: 503 });
  }
}
