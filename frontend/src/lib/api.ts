export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

export interface ApiOptions extends RequestInit {
  token?: string | null;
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

export async function apiFetch<T = any>(path: string, options: ApiOptions = {}): Promise<T> {
  const { token, headers, ...rest } = options;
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

  const res = await fetch(`${resolveBaseUrl()}${path}`, {
    ...rest,
    headers: mergedHeaders,
    credentials: "include",
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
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
      // ignore non-JSON body
    }
    throw new Error(detail);
  }
  return res.json();
}
