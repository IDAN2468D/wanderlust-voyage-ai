import { NextRequest, NextResponse } from "next/server";
import { getServerApiBaseUrl } from "@/utils/apiConfig";
import {
  A2ATaskRequestSchema,
  AgentCardSchema,
  isValidA2ATaskId,
} from "@/lib/validators/a2aSchemas";

export const dynamic = "force-dynamic";

function resolveBackendUrl(req: NextRequest): string {
  const envOverride = process.env.BACKEND_URL?.trim();
  if (envOverride) return envOverride.replace(/\/+$/, "");
  return getServerApiBaseUrl(req.headers.get("host"));
}

function buildForwardHeaders(req: NextRequest, includeJson = false): Headers {
  const headers = new Headers();
  if (includeJson) headers.set("Content-Type", "application/json");
  const auth = req.headers.get("authorization");
  if (auth) headers.set("Authorization", auth);
  const tenant = req.headers.get("x-a2a-tenant");
  if (tenant) headers.set("X-A2A-Tenant", tenant);
  return headers;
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

export async function GET(req: NextRequest) {
  const action = req.nextUrl.searchParams.get("action") || "card";
  const base = resolveBackendUrl(req);
  const headers = buildForwardHeaders(req);

  if (action === "card") {
    try {
      const res = await fetch(`${base}/.well-known/agent.json`, {
        headers,
        cache: "no-store",
        signal: AbortSignal.timeout(6000),
      });
      const data = await parseUpstreamJson(res);
      if (!res.ok) return NextResponse.json(data, { status: res.status });
      const parsed = AgentCardSchema.safeParse(data);
      return NextResponse.json(parsed.success ? parsed.data : data, { status: 200 });
    } catch {
      return NextResponse.json({ detail: "A2A Agent Card backend unreachable" }, { status: 503 });
    }
  }

  if (action === "task") {
    const taskId = req.nextUrl.searchParams.get("taskId") || "";
    if (!isValidA2ATaskId(taskId)) {
      return NextResponse.json({ detail: "Invalid taskId format" }, { status: 400 });
    }
    try {
      const res = await fetch(`${base}/api/v1/a2a/tasks/${encodeURIComponent(taskId)}`, {
        headers,
        cache: "no-store",
        signal: AbortSignal.timeout(6000),
      });
      const data = await parseUpstreamJson(res);
      return NextResponse.json(data, { status: res.status });
    } catch {
      return NextResponse.json({ detail: "A2A task lookup backend unreachable" }, { status: 503 });
    }
  }

  return NextResponse.json({ detail: "Unsupported A2A GET action" }, { status: 400 });
}

export async function POST(req: NextRequest) {
  let body: Record<string, unknown>;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON body" }, { status: 400 });
  }

  const action = String(body.action || "");
  const base = resolveBackendUrl(req);
  const headers = buildForwardHeaders(req, true);

  if (action === "cancel") {
    const taskId = String(body.taskId || "");
    if (!isValidA2ATaskId(taskId)) {
      return NextResponse.json({ detail: "Invalid taskId format" }, { status: 400 });
    }
    try {
      const res = await fetch(`${base}/api/v1/a2a/tasks/${encodeURIComponent(taskId)}/cancel`, {
        method: "POST",
        headers,
        cache: "no-store",
        signal: AbortSignal.timeout(6000),
      });
      const data = await parseUpstreamJson(res);
      return NextResponse.json(data, { status: res.status });
    } catch {
      return NextResponse.json({ detail: "A2A cancel backend unreachable" }, { status: 503 });
    }
  }

  if (action !== "send" && action !== "sendSubscribe") {
    return NextResponse.json({ detail: "Unsupported A2A POST action" }, { status: 400 });
  }

  const parsed = A2ATaskRequestSchema.safeParse(body.payload ?? body);
  if (!parsed.success) {
    return NextResponse.json(
      { detail: "Validation failed", issues: parsed.error.flatten() },
      { status: 422 }
    );
  }

  const endpoint = action === "send" ? "/api/v1/a2a/tasks/send" : "/api/v1/a2a/tasks/sendSubscribe";
  if (action === "sendSubscribe") headers.set("Accept", "text/event-stream");

  try {
    const res = await fetch(`${base}${endpoint}`, {
      method: "POST",
      headers,
      body: JSON.stringify(parsed.data),
      cache: "no-store",
      signal: AbortSignal.timeout(action === "sendSubscribe" ? 45000 : 10000),
    });

    if (!res.ok) {
      const data = await parseUpstreamJson(res);
      return NextResponse.json(data, { status: res.status });
    }

    if (action === "sendSubscribe") {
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
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({ detail: "A2A backend proxy unavailable" }, { status: 503 });
  }
}
