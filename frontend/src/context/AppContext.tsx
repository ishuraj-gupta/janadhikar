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
  // Keep accessToken in React memory only (never persist JWTs in localStorage!)
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [authReady, setAuthReady] = useState(false);

  useEffect(() => {
    try {
      const savedLang = localStorage.getItem("ja_lang") as Lang | null;
      if (savedLang === "en" || savedLang === "hi") setLangState(savedLang);
      const savedState = localStorage.getItem("ja_state");
      if (savedState) setStateCodeState(savedState);
      const savedContrast = localStorage.getItem("ja_contrast") === "1";
      setHighContrastState(savedContrast);
      // Clean up any legacy token storage keys
      localStorage.removeItem("ja_access_token");
      localStorage.removeItem("ja_refresh_token");
      localStorage.removeItem("ja_user");
    } catch {
      // ignore storage errors
    }

    // Hydrate authenticated session silently via HttpOnly cookie + CSRF cookie
    const hasCsrf = typeof document !== "undefined" && document.cookie.includes("ja_csrf_token=");
    if (!hasCsrf) {
      setAuthReady(true);
      return;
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
        setAuthSession,
        logout,
        t: UI_TEXT[lang],
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
