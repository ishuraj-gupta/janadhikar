"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X, Globe, Eye, ShieldAlert, User, LogOut } from "lucide-react";
import { useApp } from "@/context/AppContext";

export function Navbar() {
  const { lang, setLang, highContrast, setHighContrast, user, logout, t } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = usePathname();

  const navItems = [
    { href: "/", label: t.nav.home },
    { href: "/assistant", label: t.nav.assistant },
    { href: "/schemes", label: t.nav.schemes },
    { href: "/problems", label: t.nav.problems },
    { href: "/documents", label: t.nav.documents },
    { href: "/directory", label: t.nav.directory },
    { href: "/sources", label: t.nav.sources },
  ];

  const isAdmin = user && user.role !== "citizen";

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
      {/* Persistent Non-Government Independence Strip */}
      <div className="bg-secondary text-white text-xs py-1.5 px-4">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-3.5 h-3.5 text-emerald-400 shrink-0" aria-hidden="true" />
            <span>{t.independentNotice}</span>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setHighContrast(!highContrast)}
              className="inline-flex items-center gap-1 hover:text-emerald-300 focus:outline-none focus:ring-2 focus:ring-emerald-400 rounded px-1.5 py-0.5"
              aria-pressed={highContrast}
              title="Toggle high contrast mode"
            >
              <Eye className="w-3.5 h-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">{highContrast ? "Standard Contrast" : "High Contrast"}</span>
            </button>
            <div className="inline-flex items-center rounded bg-slate-800 p-0.5" role="group" aria-label="Language switcher">
              <button
                type="button"
                onClick={() => setLang("en")}
                className={`px-2 py-0.5 rounded text-xs font-medium transition ${
                  lang === "en" ? "bg-accent text-white" : "text-slate-300 hover:text-white"
                }`}
              >
                EN
              </button>
              <button
                type="button"
                onClick={() => setLang("hi")}
                className={`px-2 py-0.5 rounded text-xs font-medium transition ${
                  lang === "hi" ? "bg-accent text-white" : "text-slate-300 hover:text-white"
                }`}
              >
                हिन्दी
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Navigation Bar */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5 group focus:outline-none focus:ring-2 focus:ring-primary rounded-lg p-1">
          <svg
            width="36"
            height="36"
            viewBox="0 0 36 36"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
            className="shrink-0"
          >
            <rect width="36" height="36" rx="9" fill="#166534" />
            <path
              d="M18 6L28 10.5V17.5C28 23.6 23.7 28.9 18 30.5C12.3 28.9 8 23.6 8 17.5V10.5L18 6Z"
              stroke="#FFFFFF"
              strokeWidth="2"
              fill="#10243A"
            />
            <path
              d="M13.5 18L16.5 21L22.5 15"
              stroke="#16A34A"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          <div>
            <span className="block font-bold text-lg tracking-tight text-secondary leading-none">
              {t.brand}
            </span>
            <span className="block text-[11px] font-medium text-primary mt-0.5">{t.tagline}</span>
          </div>
        </Link>

        <nav className="hidden lg:flex items-center gap-1" aria-label="Main Navigation">
          {navItems.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname?.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-2 rounded-lg text-sm font-medium transition min-h-[40px] inline-flex items-center ${
                  active
                    ? "bg-emerald-50 text-primary font-semibold"
                    : "text-ink hover:bg-slate-100"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden lg:flex items-center gap-2">
          {user ? (
            <>
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border border-slate-200 hover:bg-slate-50 text-secondary min-h-[40px]"
              >
                <User className="w-4 h-4 text-primary" aria-hidden="true" />
                <span>{t.nav.dashboard}</span>
              </Link>
              {isAdmin && (
                <Link
                  href="/admin"
                  className="inline-flex items-center px-3 py-2 rounded-lg text-sm font-semibold bg-secondary text-white hover:bg-slate-800 min-h-[40px]"
                >
                  {t.nav.admin}
                </Link>
              )}
              <button
                type="button"
                onClick={logout}
                className="p-2 rounded-lg text-muted hover:text-red-600 hover:bg-red-50 min-h-[40px] min-w-[40px] inline-flex items-center justify-center"
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </>
          ) : (
            <Link
              href="/login"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-semibold bg-primary text-white hover:bg-emerald-800 transition min-h-[40px]"
            >
              <Globe className="w-4 h-4" aria-hidden="true" />
              <span>{t.nav.login}</span>
            </Link>
          )}
        </div>

        <button
          type="button"
          className="lg:hidden p-2.5 rounded-lg border border-slate-200 text-secondary min-h-[44px] min-w-[44px] inline-flex items-center justify-center"
          onClick={() => setMobileOpen(!mobileOpen)}
          aria-expanded={mobileOpen}
          aria-label="Toggle navigation menu"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="lg:hidden border-t border-slate-200 bg-white px-4 py-4 space-y-1.5">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className="block px-3 py-2.5 rounded-lg text-base font-medium text-ink hover:bg-emerald-50 hover:text-primary"
            >
              {item.label}
            </Link>
          ))}
          <div className="pt-2 border-t border-slate-200 flex flex-wrap gap-2">
            {user ? (
              <>
                <Link
                  href="/dashboard"
                  onClick={() => setMobileOpen(false)}
                  className="flex-1 text-center px-3 py-2.5 rounded-lg border border-slate-300 font-medium text-sm"
                >
                  {t.nav.dashboard}
                </Link>
                {isAdmin && (
                  <Link
                    href="/admin"
                    onClick={() => setMobileOpen(false)}
                    className="flex-1 text-center px-3 py-2.5 rounded-lg bg-secondary text-white font-medium text-sm"
                  >
                    {t.nav.admin}
                  </Link>
                )}
                <button
                  type="button"
                  onClick={() => {
                    logout();
                    setMobileOpen(false);
                  }}
                  className="px-4 py-2.5 rounded-lg bg-red-50 text-red-700 font-medium text-sm"
                >
                  Sign out
                </button>
              </>
            ) : (
              <Link
                href="/login"
                onClick={() => setMobileOpen(false)}
                className="w-full text-center px-4 py-2.5 rounded-lg bg-primary text-white font-semibold text-sm"
              >
                {t.nav.login} (Optional)
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
