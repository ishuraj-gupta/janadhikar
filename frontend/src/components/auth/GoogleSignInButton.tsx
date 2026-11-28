"use client";

import React, { useState } from "react";
import { Loader2 } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface GoogleSignInButtonProps {
  rememberMe?: boolean;
  onError?: (message: string) => void;
}

export function GoogleSignInButton({ rememberMe = false, onError }: GoogleSignInButtonProps) {
  const [loading, setLoading] = useState(false);

  const handleGoogleSignIn = async () => {
    setLoading(true);
    try {
      if (typeof window !== "undefined") {
        sessionStorage.setItem("ja_google_rm", rememberMe ? "1" : "0");
      }
      const redirectUri =
        typeof window !== "undefined" ? `${window.location.origin}/auth/google/callback` : undefined;
      const url = `/auth/google/url${redirectUri ? `?redirect_uri=${encodeURIComponent(redirectUri)}` : ""}`;
      const res = await apiFetch(url, { method: "POST" });
      if (res?.auth_url) {
        window.location.href = res.auth_url;
      } else {
        throw new Error("Unable to initiate Google Sign-In.");
      }
    } catch (err: any) {
      setLoading(false);
      onError?.(err.message || "Google Sign-In is currently unavailable.");
    }
  };

  return (
    <button
      type="button"
      onClick={handleGoogleSignIn}
      disabled={loading}
      className="w-full py-2.5 px-4 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-secondary font-semibold text-sm min-h-[44px] inline-flex items-center justify-center gap-2.5 transition"
    >
      {loading ? (
        <Loader2 className="w-4 h-4 animate-spin" />
      ) : (
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
          <path
            fill="#4285F4"
            d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17Z"
          />
          <path
            fill="#34A853"
            d="M12 24c3.3 0 6.08-1.09 8.1-2.96l-3.88-3.05c-1.08.72-2.45 1.16-4.22 1.16-3.24 0-5.99-2.19-6.97-5.13H1.03v3.14C3.05 21.18 7.22 24 12 24Z"
          />
          <path
            fill="#FBBC05"
            d="M5.03 14.02c-.25-.72-.39-1.49-.39-2.29s.14-1.57.39-2.29V6.3H1.03A11.97 11.97 0 0 0 0 11.73c0 1.93.46 3.76 1.03 5.43l4-3.14Z"
          />
          <path
            fill="#EA4335"
            d="M12 4.66c1.8 0 3.41.62 4.68 1.83l3.5-3.5C18.07 1.02 15.3 0 12 0 7.22 0 3.05 2.82 1.03 6.86l4 3.14c.98-2.94 3.73-5.34 6.97-5.34Z"
          />
        </svg>
      )}
      <span>{loading ? "Connecting to Google..." : "Continue with Google"}</span>
    </button>
  );
}
