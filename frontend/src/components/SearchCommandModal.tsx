"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BookOpen,
  Building2,
  FileText,
  GraduationCap,
  HeartPulse,
  Briefcase,
  MapPin,
  MessageSquare,
  Scale,
  Search,
  ShieldCheck,
  Sprout,
  X,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

interface QuickLink {
  href: string;
  titleEn: string;
  titleHi: string;
  categoryEn: string;
  categoryHi: string;
  keywords: string;
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
}

const QUICK_DESTINATIONS: QuickLink[] = [
  {
    href: "/assistant",
    titleEn: "AI Citizen Assistant",
    titleHi: "AI नागरिक सहायक",
    categoryEn: "Guided Help",
    categoryHi: "त्वरित सहायता",
    keywords: "ai assistant chat help question hindi english",
    icon: MessageSquare,
  },
  {
    href: "/schemes",
    titleEn: "Explore Government Schemes",
    titleHi: "सरकारी योजना निर्देशिका",
    categoryEn: "Directory",
    categoryHi: "निर्देशिका",
    keywords: "schemes yojana subsidy eligibility central state",
    icon: BookOpen,
  },
  {
    href: "/problems",
    titleEn: "Problem Diagnosis Engine (9 Workflows)",
    titleHi: "समस्या निदान इंजन",
    categoryEn: "Diagnosis",
    categoryHi: "निदान",
    keywords: "pension delay pm-kisan scholarship dbt ration rejection",
    icon: ShieldCheck,
  },
  {
    href: "/documents",
    titleEn: "Application & Letter Generator",
    titleHi: "आवेदन एवं पत्र जनरेटर",
    categoryEn: "Documents",
    categoryHi: "दस्तावेज़",
    keywords: "letter application pdf grievance correction draft",
    icon: FileText,
  },
  {
    href: "/directory",
    titleEn: "State & UT Directory (28 States, 8 UTs)",
    titleHi: "राज्य व केंद्र शासित प्रदेश निर्देशिका",
    categoryEn: "Directory",
    categoryHi: "निर्देशिका",
    keywords: "state ut directory district portal",
    icon: MapPin,
  },
  {
    href: "/news",
    titleEn: "Government News & Official Notices",
    titleHi: "सरकारी समाचार एवं सूचनाएं",
    categoryEn: "Intelligence",
    categoryHi: "सूचनाएं",
    keywords: "news notice circular update pib announcement",
    icon: BookOpen,
  },
  {
    href: "/sources",
    titleEn: "Verified Sources & Citizen Helplines",
    titleHi: "सत्यापित स्रोत एवं नागरिक हेल्पलाइन",
    categoryEn: "Trust",
    categoryHi: "विश्वसनीयता",
    keywords: "sources gov.in nic.in helpline cpgrams cyber 1930 181",
    icon: ShieldCheck,
  },
  {
    href: "/modules/education",
    titleEn: "Education & Scholarship Assistance",
    titleHi: "शिक्षा एवं छात्रवृत्ति सहायता",
    categoryEn: "Module",
    categoryHi: "मॉड्यूल",
    keywords: "education nsp scholarship student otr",
    icon: GraduationCap,
  },
  {
    href: "/modules/farmers",
    titleEn: "Farmer Assistance (PM-KISAN)",
    titleHi: "किसान सहायता",
    categoryEn: "Module",
    categoryHi: "मॉड्यूल",
    keywords: "farmer kisan ekyc land seeding crop",
    icon: Sprout,
  },
  {
    href: "/modules/healthcare",
    titleEn: "Healthcare Navigation (PM-JAY)",
    titleHi: "स्वास्थ्य सहायता",
    categoryEn: "Module",
    categoryHi: "मॉड्यूल",
    keywords: "health ayushman hospital maternity",
    icon: HeartPulse,
  },
  {
    href: "/modules/employment",
    titleEn: "Employment & Worker Rights",
    titleHi: "रोजगार व श्रमिक सहायता",
    categoryEn: "Module",
    categoryHi: "मॉड्यूल",
    keywords: "employment mgnrega eshram vishwakarma wage",
    icon: Briefcase,
  },
  {
    href: "/modules/civic",
    titleEn: "Civic Issue Navigator",
    titleHi: "नागरिक समस्या निवारण",
    categoryEn: "Module",
    categoryHi: "मॉड्यूल",
    keywords: "civic water road sanitation municipal cpgrams",
    icon: Building2,
  },
  {
    href: "/modules/legal-aid",
    titleEn: "Free Legal Aid (NALSA / DLSA)",
    titleHi: "निःशुल्क विधिक सहायता",
    categoryEn: "Module",
    categoryHi: "मॉड्यूल",
    keywords: "legal aid nalsa dlsa advocate court",
    icon: Scale,
  },
];

export function SearchCommandModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const { lang } = useApp();
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [schemeResults, setSchemeResults] = useState<any[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (!open) {
      setQuery("");
      setSchemeResults([]);
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  useEffect(() => {
    if (!open) return;
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setSchemeResults([]);
      return;
    }
    const timer = setTimeout(() => {
      setSearching(true);
      apiFetch(`/schemes?q=${encodeURIComponent(trimmed)}&limit=5`)
        .then((res) => setSchemeResults(res.items || []))
        .catch(() => setSchemeResults([]))
        .finally(() => setSearching(false));
    }, 200);
    return () => clearTimeout(timer);
  }, [query, open]);

  const filteredLinks = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return QUICK_DESTINATIONS.slice(0, 6);
    return QUICK_DESTINATIONS.filter(
      (item) =>
        item.titleEn.toLowerCase().includes(q) ||
        item.titleHi.toLowerCase().includes(q) ||
        item.keywords.includes(q)
    ).slice(0, 6);
  }, [query]);

  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    onClose();
    router.push(`/schemes?q=${encodeURIComponent(query.trim())}`);
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-[1px] flex items-start justify-center pt-16 sm:pt-24 px-4"
      role="dialog"
      aria-modal="true"
      aria-label={lang === "hi" ? "त्वरित खोज" : "Quick Search"}
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl bg-white rounded-xl border border-slate-200 shadow-xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <form onSubmit={handleSubmit} className="flex items-center gap-3 px-4 py-3 border-b border-slate-200">
          <Search className="w-4 h-4 text-muted shrink-0" strokeWidth={1.5} aria-hidden="true" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={
              lang === "hi"
                ? "योजना, समस्या, दस्तावेज़ या मॉड्यूल खोजें..."
                : "Search schemes, problem workflows, documents, or modules..."
            }
            className="flex-1 text-sm sm:text-base text-ink placeholder:text-slate-400 focus:outline-none bg-transparent"
          />
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-muted hover:text-secondary hover:bg-slate-100"
            aria-label="Close search"
          >
            <X className="w-4 h-4" strokeWidth={1.5} />
          </button>
        </form>

        <div className="max-h-[65vh] overflow-y-auto p-3 space-y-4">
          {query.trim().length >= 2 && (
            <div>
              <div className="px-2 pb-1.5 text-xs font-semibold uppercase tracking-wider text-muted flex items-center justify-between">
                <span>{lang === "hi" ? "सत्यापित योजनाएं" : "Verified Schemes"}</span>
                {searching && <span className="font-normal">{lang === "hi" ? "खोज जारी..." : "Searching..."}</span>}
              </div>
              {schemeResults.length > 0 ? (
                <div className="space-y-1">
                  {schemeResults.map((s) => (
                    <Link
                      key={s.slug}
                      href={`/schemes/${s.slug}`}
                      onClick={onClose}
                      className="flex items-center justify-between gap-3 px-3 py-2.5 rounded-lg hover:bg-emerald-50/70 transition-colors group"
                    >
                      <div className="min-w-0">
                        <div className="text-sm font-medium text-secondary group-hover:text-primary truncate">
                          {lang === "hi" ? s.title_hi : s.title_en}
                        </div>
                        <div className="text-xs text-muted truncate">
                          {s.ministry_or_department}
                        </div>
                      </div>
                      <ArrowRight className="w-4 h-4 text-muted group-hover:text-primary shrink-0" strokeWidth={1.5} />
                    </Link>
                  ))}
                </div>
              ) : (
                !searching && (
                  <p className="px-3 py-2 text-xs text-muted">
                    {lang === "hi"
                      ? "कोई सीधी योजना नहीं मिली — AI सहायक से पूछने के लिए Enter दबाएं।"
                      : "No exact scheme title match — press Enter to search full directory."}
                  </p>
                )
              )}
            </div>
          )}

          <div>
            <div className="px-2 pb-1.5 text-xs font-semibold uppercase tracking-wider text-muted">
              {lang === "hi" ? "त्वरित पृष्ठ व सेवाएं" : "Quick Destinations"}
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1">
              {filteredLinks.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={onClose}
                    className="flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-slate-100 transition-colors group"
                  >
                    <div className="w-8 h-8 rounded-lg bg-emerald-50 text-primary flex items-center justify-center shrink-0">
                      <Icon className="w-4 h-4" strokeWidth={1.5} aria-hidden="true" />
                    </div>
                    <div className="min-w-0">
                      <div className="text-sm font-medium text-secondary group-hover:text-primary truncate">
                        {lang === "hi" ? item.titleHi : item.titleEn}
                      </div>
                      <div className="text-xs text-muted truncate">
                        {lang === "hi" ? item.categoryHi : item.categoryEn}
                      </div>
                    </div>
                  </Link>
                );
              })}
            </div>
          </div>
        </div>

        <div className="px-4 py-2.5 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-xs text-muted">
          <span>{lang === "hi" ? "योजनाएं खोजने के लिए Enter दबाएं" : "Press Enter to search all schemes"}</span>
          <span className="font-mono">ESC</span>
        </div>
      </div>
    </div>
  );
}
