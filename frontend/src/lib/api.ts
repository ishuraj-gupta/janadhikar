export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

export interface ApiOptions extends RequestInit {
  token?: string | null;
  maxRetries?: number;
}

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = document.cookie.match(new RegExp(`(?:^|; )${escaped}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

function resolveBaseUrl(): string {
  if (typeof window !== "undefined") {
    return "/api/v1";
  }
  return (process.env.INTERNAL_API_URL || API_BASE).replace(/\/+$/, "");
}

function emitApiStatus(status: "waking" | "ready") {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("ja:api-status", { detail: { status } }));
  }
}

const SLEEP_SCHEDULE_MS = [2500, 4000, 6000, 8000, 10000];

export async function apiFetch<T = any>(path: string, options: ApiOptions = {}): Promise<T> {
  const { token, headers, maxRetries = 4, ...rest } = options;
  const mergedHeaders: Record<string, string> = {
    "Content-Type": "application/json",
    ...(headers as Record<string, string> | undefined),
  };
  if (token) {
    mergedHeaders["Authorization"] = `Bearer ${token}`;
  }
  const method = (rest.method || "GET").toUpperCase();
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = getCookie("ja_csrf_token");
    if (csrf && !mergedHeaders["X-CSRF-Token"]) {
      mergedHeaders["X-CSRF-Token"] = csrf;
    }
  }

  const target = `${resolveBaseUrl()}${path}`;
  let lastError: Error | null = null;

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      const res = await fetch(target, {
        ...rest,
        headers: mergedHeaders,
        credentials: "include",
        cache: "no-store",
      });

      const contentType = res.headers.get("content-type") || "";
      const isJson = contentType.includes("application/json");

      // Transient cold-start gateway 502/504 or non-JSON 503 waking HTML -> retry automatically
      if (
        (res.status === 502 || res.status === 504 || (res.status === 503 && !isJson)) &&
        attempt < maxRetries &&
        typeof window !== "undefined"
      ) {
        emitApiStatus("waking");
        await new Promise((r) => setTimeout(r, SLEEP_SCHEDULE_MS[attempt] || 6000));
        continue;
      }

      if (!res.ok) {
        let detail =
          res.status === 502 || res.status === 504
            ? "Our secure backend service is waking up. Please wait a few seconds and try again."
            : `Request failed (${res.status})`;
        if (isJson) {
          try {
            const errData = await res.json();
            if (errData?.detail) {
              if (typeof errData.detail === "string") {
                detail = errData.detail;
              } else if (Array.isArray(errData.detail) && errData.detail.length > 0) {
                detail = errData.detail.map((d: any) => d.msg || JSON.stringify(d)).join("; ");
              } else {
                detail = JSON.stringify(errData.detail);
              }
            }
          } catch {
            // ignore malformed JSON
          }
        }
        emitApiStatus("ready");
        const apiErr = new Error(detail) as Error & { status?: number };
        apiErr.status = res.status;
        throw apiErr;
      }

      emitApiStatus("ready");
      return res.json();
    } catch (err: any) {
      lastError = err instanceof Error ? err : new Error("Network error");
      const isNetworkFailure =
        err?.name === "TypeError" || err?.message?.includes("fetch") || err?.message?.includes("network");
      if (isNetworkFailure && attempt < maxRetries && typeof window !== "undefined") {
        emitApiStatus("waking");
        await new Promise((r) => setTimeout(r, SLEEP_SCHEDULE_MS[attempt] || 6000));
        continue;
      }
      emitApiStatus("ready");
      throw lastError;
    }
  }

  emitApiStatus("ready");
  throw lastError || new Error("Unable to reach server.");
}
