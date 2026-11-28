"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { Lang, UI_TEXT } from "@/lib/i18n";

export interface AuthUser {
  id: string;
  email: string;
  email_verified?: boolean;
  phone_number?: string | null;
  phone_verified?: boolean;
  full_name: string;
  role: string;
  authentication_provider?: string;
  account_status?: string;
  assigned_state_code?: string | null;
  last_login?: string | null;
}

interface AppContextValue {
  lang: Lang;
  setLang: (l: Lang) => void;
  stateCode: string;
  setStateCode: (code: string) => void;
  highContrast: boolean;
  setHighContrast: (v: boolean) => void;
  user: AuthUser | null;
  accessToken: string | null;
  authReady: boolean;
  apiWaking: boolean;
  setAuthSession: (user: AuthUser | null, accessToken?: string | null, refreshToken?: string | null) => void;
  logout: () => Promise<void>;
  t: (typeof UI_TEXT)["en"] | (typeof UI_TEXT)["hi"];
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  const [stateCode, setStateCodeState] = useState<string>("");
  const [highContrast, setHighContrastState] = useState(false);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [apiWaking, setApiWaking] = useState(false);

  useEffect(() => {
    const onApiStatus = (ev: Event) => {
      const detail = (ev as CustomEvent<{ status: "waking" | "ready" }>).detail;
      if (detail?.status === "waking") setApiWaking(true);
      if (detail?.status === "ready") setApiWaking(false);
    };
    window.addEventListener("ja:api-status", onApiStatus);

    try {
      const savedLang = localStorage.getItem("ja_lang") as Lang | null;
      if (savedLang === "en" || savedLang === "hi") setLangState(savedLang);
      const savedState = localStorage.getItem("ja_state");
      if (savedState) setStateCodeState(savedState);
      const savedContrast = localStorage.getItem("ja_contrast") === "1";
      setHighContrastState(savedContrast);
      localStorage.removeItem("ja_access_token");
      localStorage.removeItem("ja_refresh_token");
      localStorage.removeItem("ja_user");
    } catch {
      // ignore storage errors
    }

    // Silent background backend warm-up on initial load so API is awake before user submits forms
    apiFetch("/auth/google/config", { maxRetries: 4 }).catch(() => {});

    const hasCsrf = typeof document !== "undefined" && document.cookie.includes("ja_csrf_token=");
    if (!hasCsrf) {
      setAuthReady(true);
      return () => window.removeEventListener("ja:api-status", onApiStatus);
    }

    apiFetch("/users/me")
      .then((me) => {
        if (me?.user) setUser(me.user);
      })
      .catch(async () => {
        try {
          const refreshed = await apiFetch("/auth/refresh", { method: "POST", body: JSON.stringify({}) });
          if (refreshed?.user) {
            setUser(refreshed.user);
            setAccessToken(refreshed.access_token || null);
          }
        } catch {
          setUser(null);
          setAccessToken(null);
        }
      })
      .finally(() => setAuthReady(true));

    return () => window.removeEventListener("ja:api-status", onApiStatus);
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
    if (highContrast) {
      document.documentElement.classList.add("high-contrast");
    } else {
      document.documentElement.classList.remove("high-contrast");
    }
  }, [lang, highContrast]);

  const setLang = (l: Lang) => {
    setLangState(l);
    try {
      localStorage.setItem("ja_lang", l);
    } catch {}
  };

  const setStateCode = (code: string) => {
    setStateCodeState(code);
    try {
      localStorage.setItem("ja_state", code);
    } catch {}
  };

  const setHighContrast = (v: boolean) => {
    setHighContrastState(v);
    try {
      localStorage.setItem("ja_contrast", v ? "1" : "0");
    } catch {}
  };

  const setAuthSession = (u: AuthUser | null, token: string | null = null) => {
    setUser(u);
    setAccessToken(token);
  };

  const logout = async () => {
    const token = accessToken;
    setAuthSession(null, null);
    try {
      await apiFetch("/auth/logout", { method: "POST", token });
    } catch {
      // best-effort server revocation
    }
  };

  return (
    <AppContext.Provider
      value={{
        lang,
        setLang,
        stateCode,
        setStateCode,
        highContrast,
        setHighContrast,
        user,
        accessToken,
        authReady,
        apiWaking,
        setAuthSession,
        logout,
        t: UI_TEXT[lang],
      }}
    >
      {apiWaking && (
        <div
          role="status"
          aria-live="polite"
          className="bg-amber-50 border-b border-amber-200 text-amber-900 text-xs py-1.5 px-4 text-center font-medium"
        >
          Connecting to secure JanAdhikar data service — automatic retry in progress...
        </div>
      )}
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
