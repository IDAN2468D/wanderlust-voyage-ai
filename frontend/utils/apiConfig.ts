const PRODUCTION_API_URL = "https://wanderlust-voyage-ai.onrender.com";
const LOCAL_API_URL = "http://localhost:8000";

function normalizeBaseUrl(url: string): string {
  return url.trim().replace(/\/+$/, "");
}

/**
 * Resolves the FastAPI backend base URL safely for client and SSR contexts.
 * Prevents accidentally baking "http://localhost:8000" into Render production bundles
 * when NEXT_PUBLIC_API_URL is not set during Docker build time.
 */
export function getApiBaseUrl(): string {
  const envUrl = process.env.NEXT_PUBLIC_API_URL?.trim();
  if (envUrl) {
    return normalizeBaseUrl(envUrl);
  }

  if (typeof window !== "undefined") {
    const hostname = window.location.hostname;
    if (hostname === "localhost" || hostname === "127.0.0.1") {
      return LOCAL_API_URL;
    }
    return PRODUCTION_API_URL;
  }

  const internalUrl = process.env.BACKEND_INTERNAL_URL?.trim();
  if (internalUrl) {
    return normalizeBaseUrl(internalUrl);
  }

  return process.env.NODE_ENV === "development" ? LOCAL_API_URL : PRODUCTION_API_URL;
}

/**
 * Resolves the FastAPI backend base URL inside Next.js Route Handlers / Server Components
 * using the incoming request Host header when available.
 */
export function getServerApiBaseUrl(requestHost?: string | null): string {
  const serverUrl =
    process.env.BACKEND_INTERNAL_URL?.trim() ||
    process.env.NEXT_PUBLIC_API_URL?.trim();
  if (serverUrl) {
    return normalizeBaseUrl(serverUrl);
  }

  const host = (requestHost || "").toLowerCase();
  if (
    host.startsWith("localhost") ||
    host.startsWith("127.0.0.1") ||
    process.env.NODE_ENV === "development"
  ) {
    return LOCAL_API_URL;
  }

  return PRODUCTION_API_URL;
}

export interface BackendWakeUpOptions {
  maxAttempts?: number;
  timeoutMs?: number;
  retryDelayMs?: number;
  slowThresholdMs?: number;
  onWaking?: (attempt: number, maxAttempts: number) => void;
}

export interface BackendWakeUpResult {
  awake: boolean;
  wasColdStart: boolean;
  attempts: number;
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Probes `${apiBase}/health` with automatic retries to wake up sleeping Render Free Tier
 * instances before issuing long-running SSE/POST requests.
 */
export async function wakeUpBackend(
  apiBase: string,
  options: BackendWakeUpOptions = {}
): Promise<BackendWakeUpResult> {
  const {
    maxAttempts = 4,
    timeoutMs = 20000,
    retryDelayMs = 2500,
    slowThresholdMs = 1500,
    onWaking,
  } = options;

  const healthUrl = `${normalizeBaseUrl(apiBase)}/health`;
  let wasColdStart = false;

  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    const controller = new AbortController();
    const abortTimer = setTimeout(() => controller.abort(), timeoutMs);
    const slowTimer =
      attempt === 1
        ? setTimeout(() => {
            wasColdStart = true;
            onWaking?.(attempt, maxAttempts);
          }, slowThresholdMs)
        : null;

    if (attempt > 1) {
      wasColdStart = true;
      onWaking?.(attempt, maxAttempts);
    }

    try {
      const res = await fetch(healthUrl, {
        method: "GET",
        cache: "no-store",
        signal: controller.signal,
      });
      if (res.ok) {
        return { awake: true, wasColdStart, attempts: attempt };
      }
    } catch {
      // Expected while Render Free Tier is booting (502/503 without CORS or timeout)
    } finally {
      clearTimeout(abortTimer);
      if (slowTimer) clearTimeout(slowTimer);
    }

    if (attempt < maxAttempts) {
      await sleep(retryDelayMs);
    }
  }

  return { awake: false, wasColdStart: true, attempts: maxAttempts };
}
