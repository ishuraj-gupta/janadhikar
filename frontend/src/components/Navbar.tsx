"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X, Globe, Eye, ShieldAlert, User, LogOut, Search } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { JanAdhikarLogoMark } from "@/components/JanAdhikarLogo";
import { SearchCommandModal } from "@/components/SearchCommandModal";

export function Navbar() {
  const { lang, setLang, highContrast, setHighContrast, user, logout, t } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const pathname = usePathname();

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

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
      <div className="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-2 sm:gap-4">
        <Link href="/" className="flex items-center gap-2 min-w-0 focus:outline-none focus:ring-2 focus:ring-primary rounded-lg p-1">
          <JanAdhikarLogoMark
            size={34}
            className="shrink-0"
          />
          <div className="min-w-0">
            <span className="block font-semibold text-sm sm:text-lg tracking-tight text-secondary leading-none whitespace-nowrap">
              {t.brand}
            </span>
            <span className="hidden sm:block text-xs font-normal text-primary mt-1 leading-none truncate">{t.tagline}</span>
          </div>
        </Link>

        <nav className="hidden lg:flex items-center gap-1" aria-label="Main Navigation">
          {navItems.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname?.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-2 rounded-lg text-sm font-medium transition-colors duration-150 h-9 inline-flex items-center ${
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
          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            className="inline-flex items-center gap-2 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 text-xs text-muted h-9 transition-colors duration-150"
            aria-label={lang === "hi" ? "त्वरित खोज खोलें" : "Open quick search"}
          >
            <Search className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
            <span>{lang === "hi" ? "खोजें" : "Search"}</span>
            <kbd className="hidden xl:inline-block px-1.5 py-0.5 text-[10px] font-mono bg-white border border-slate-200 rounded text-slate-500">
              Ctrl K
            </kbd>
          </button>
          {user ? (
            <>
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border border-slate-200 hover:bg-slate-50 text-secondary h-9 transition-colors duration-150"
              >
                <User className="w-4 h-4 text-primary" strokeWidth={1.5} aria-hidden="true" />
                <span>{t.nav.dashboard}</span>
              </Link>
              {isAdmin && (
                <Link
                  href="/admin"
                  className="inline-flex items-center px-3 py-2 rounded-lg text-sm font-semibold bg-secondary text-white hover:bg-slate-800 h-9 transition-colors duration-150"
                >
                  {t.nav.admin}
                </Link>
              )}
              <button
                type="button"
                onClick={logout}
                className="p-2 rounded-lg text-muted hover:text-red-600 hover:bg-red-50 h-9 w-9 inline-flex items-center justify-center transition-colors duration-150"
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="w-4 h-4" strokeWidth={1.5} />
              </button>
            </>
          ) : (
            <Link
              href="/login"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-semibold bg-primary text-white hover:bg-emerald-800 transition-colors duration-150 h-9"
            >
              <Globe className="w-4 h-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{t.nav.login}</span>
            </Link>
          )}
        </div>

        <div className="lg:hidden flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            className="p-2 rounded-lg border border-slate-200 text-secondary h-10 w-10 inline-flex items-center justify-center shrink-0 transition-colors duration-150 hover:bg-slate-50"
            aria-label={lang === "hi" ? "त्वरित खोज खोलें" : "Open quick search"}
          >
            <Search className="w-4 h-4" strokeWidth={1.5} />
          </button>
          {!user && (
            <Link
              href="/login"
              className="inline-flex items-center justify-center px-3 py-2 rounded-lg text-xs sm:text-sm font-semibold bg-primary text-white hover:bg-emerald-800 transition-colors duration-150 h-9 whitespace-nowrap shrink-0"
            >
              {t.nav.login}
            </Link>
          )}
          <button
            type="button"
            className="p-2 rounded-lg border border-slate-200 text-secondary h-10 w-10 inline-flex items-center justify-center shrink-0 transition-colors duration-150 hover:bg-slate-50"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-expanded={mobileOpen}
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="w-5 h-5" strokeWidth={1.5} /> : <Menu className="w-5 h-5" strokeWidth={1.5} />}
          </button>
        </div>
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
          {user && (
            <div className="pt-2 border-t border-slate-200 flex flex-wrap gap-2">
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
            </div>
          )}
        </div>
      )}
      <SearchCommandModal open={searchOpen} onClose={() => setSearchOpen(false)} />
    </header>
  );
}
