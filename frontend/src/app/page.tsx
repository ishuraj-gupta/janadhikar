"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BookOpen,
  Building2,
  CheckCircle2,
  ChevronDown,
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
  ExternalLink,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

const FAQS = [
  {
    q_en: "Is JanAdhikar an official Government of India website?",
    q_hi: "क्या जनअधिकार भारत सरकार की आधिकारिक वेबसाइट है?",
    a_en: "No. JanAdhikar is an independent citizen-assistance platform. We help you understand verified government procedures, check scheme eligibility, and prepare drafts, while always linking you to official .gov.in and .nic.in portals.",
    a_hi: "नहीं। जनअधिकार एक स्वतंत्र नागरिक सहायता मंच है। हम आपको सत्यापित सरकारी प्रक्रियाओं को समझने, पात्रता जांचने और आवेदन तैयार करने में मदद करते हैं, और हमेशा आधिकारिक .gov.in / .nic.in पोर्टल से जोड़ते हैं।",
  },
  {
    q_en: "Do I need to create an account or share my Aadhaar number?",
    q_hi: "क्या मुझे खाता बनाना या आधार नंबर साझा करना आवश्यक है?",
    a_en: "No registration is required to search schemes, diagnose problems, browse state directories, or try the AI Assistant (3 free preview questions) and Document Generator (1 free sample draft). A free JanAdhikar account (Google or Email) unlocks unlimited AI assistance, unlimited formal letters, and saved case tracking. JanAdhikar strictly prohibits collecting Aadhaar numbers, OTPs, bank passwords, or UPI PINs.",
    a_hi: "योजनाएं खोजने, समस्या जांचने या AI सहायक (3 मुफ़्त प्रश्न) व पत्र जनरेटर (1 मुफ़्त नमूना) आज़माने के लिए पंजीकरण आवश्यक नहीं है। असीमित सहायता और केस ट्रैकिंग के लिए मुफ़्त खाता बनाएं। जनअधिकार कभी भी आधार नंबर, OTP या बैंक पिन नहीं मांगता।",
  },
  {
    q_en: "Can JanAdhikar tell me my exact live pension or scholarship status?",
    q_hi: "क्या जनअधिकार मेरे आवेदन की लाइव स्थिति बता सकता है?",
    a_en: "No. Without authorized government API access, JanAdhikar never pretends to read your personal application status. Instead, we guide you to the exact official portal where you can verify it securely.",
    a_hi: "नहीं। बिना अधिकृत सरकारी एकीकरण के जनअधिकार कभी भी लाइव स्थिति जानने का दावा नहीं करता। हम आपको सही आधिकारिक पोर्टल तक मार्गदर्शन करते हैं।",
  },
  {
    q_en: "How does JanAdhikar verify scheme and procedure information?",
    q_hi: "जनअधिकार योजना और प्रक्रिया संबंधी जानकारी को कैसे सत्यापित करता है?",
    a_en: "Every published guide and scheme record undergoes a multi-stage editorial workflow (Researcher/Editor → Independent Reviewer → Approver), carries an official .gov.in/.nic.in citation, and displays its last verification date.",
    a_hi: "प्रत्येक प्रकाशित मार्गदर्शिका बहु-स्तरीय सत्यापन (संपादक → समीक्षक → अनुमोदक) से गुजरती है और आधिकारिक स्रोत लिंक व सत्यापन तिथि के साथ प्रकाशित होती है।",
  },
];

export default function HomePage() {
  const { t, lang, stateCode, setStateCode } = useApp();
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [featuredSchemes, setFeaturedSchemes] = useState<any[]>([]);
  const [states, setStates] = useState<any[]>([]);
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  useEffect(() => {
    apiFetch("/schemes?featured=true&limit=6")
      .then((res) => setFeaturedSchemes(res.items || []))
      .catch(() => {});
    apiFetch("/states")
      .then((res) => setStates(res.items || []))
      .catch(() => {});
  }, []);

  const handleHeroSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      router.push("/assistant");
      return;
    }
    router.push(`/assistant?q=${encodeURIComponent(query.trim())}`);
  };

  const modules = [
    {
      href: "/problems",
      icon: ShieldCheck,
      titleEn: "Problem Diagnosis Engine",
      titleHi: "समस्या निदान इंजन",
      descEn: "Pension delays, PM-KISAN holds, DBT failures, ration & rejection workflows.",
      descHi: "पेंशन देरी, पीएम-किसान, DBT विफलता, राशन और आवेदन अस्वीकृति की जांच।",
    },
    {
      href: "/modules/education",
      icon: GraduationCap,
      titleEn: "Education Assistance",
      titleHi: "शिक्षा एवं छात्रवृत्ति",
      descEn: "NSP, State scholarships, OTR guidance, and defect resolution.",
      descHi: "NSP, राज्य छात्रवृत्ति और आवेदन सुधार मार्गदर्शन।",
    },
    {
      href: "/modules/farmers",
      icon: Sprout,
      titleEn: "Farmer Assistance",
      titleHi: "किसान सहायता",
      descEn: "PM-KISAN e-KYC, land seeding, and crop support pathways.",
      descHi: "PM-KISAN e-KYC, भूमि सत्यापन और कृषि सहायता।",
    },
    {
      href: "/modules/healthcare",
      icon: HeartPulse,
      titleEn: "Healthcare Navigation",
      titleHi: "स्वास्थ्य सहायता",
      descEn: "Ayushman Bharat PM-JAY, maternity benefits & hospital helpdesks.",
      descHi: "आयुष्मान भारत PM-JAY, मातृत्व सहायता और अस्पताल नेविगेशन।",
    },
    {
      href: "/modules/employment",
      icon: Briefcase,
      titleEn: "Employment Assistance",
      titleHi: "रोजगार व श्रमिक सहायता",
      descEn: "MGNREGA 100-day guarantee, e-Shram UAN, and PM Vishwakarma.",
      descHi: "मनरेगा मजदूरी अधिकार, ई-श्रम और पीएम विश्वकर्मा।",
    },
    {
      href: "/modules/civic",
      icon: Building2,
      titleEn: "Civic Issue Navigator",
      titleHi: "नागरिक समस्या निवारण",
      descEn: "Water, roads, sanitation, municipal portals & CPGRAMS.",
      descHi: "जल, सड़क, स्वच्छता शिकायत और CPGRAMS मार्गदर्शन।",
    },
    {
      href: "/modules/legal-aid",
      icon: Scale,
      titleEn: "Legal Aid Navigator",
      titleHi: "निःशुल्क विधिक सहायता",
      descEn: "NALSA Section 12 free advocate eligibility & DLSA helplines.",
      descHi: "NALSA निःशुल्क वकील पात्रता और जिला विधिक सेवा सहायता।",
    },
    {
      href: "/documents",
      icon: FileText,
      titleEn: "Document Generator",
      titleHi: "दस्तावेज़ व पत्र जनरेटर",
      descEn: "Bilingual application, correction & grievance letters with PDF export.",
      descHi: "हिंदी और अंग्रेजी में आवेदन व शिकायत पत्र तैयार करें और PDF डाउनलोड करें।",
    },
  ];

  return (
    <div>
      {/* 1. Hero Section */}
      <section className="bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 sm:py-20">
          <div className="max-w-3xl mx-auto text-center">
            <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-50 border border-emerald-200 text-primary text-xs font-semibold">
              <CheckCircle2 className="w-3.5 h-3.5 text-accent" aria-hidden="true" />
              {t.hero.badge}
            </span>
            <h1 className="mt-5 text-3xl sm:text-5xl font-bold tracking-tight text-secondary leading-tight">
              {t.hero.title}
            </h1>
            <p className="mt-5 text-base sm:text-lg text-muted leading-relaxed">
              {t.hero.subtitle}
            </p>
          </div>

          {/* Search Box: "What problem are you facing today?" */}
          <form onSubmit={handleHeroSearch} className="mt-9 max-w-3xl mx-auto">
            <label htmlFor="hero-problem-search" className="sr-only">
              {t.hero.searchPlaceholder}
            </label>
            <div className="flex flex-col sm:flex-row gap-2.5 p-2 rounded-2xl bg-slate-50 border-2 border-slate-200 focus-within:border-primary shadow-sm">
              <div className="flex items-center flex-1 px-3 gap-2.5">
                <Search className="w-5 h-5 text-muted shrink-0" aria-hidden="true" />
                <input
                  id="hero-problem-search"
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={t.hero.searchPlaceholder}
                  className="w-full bg-transparent py-2.5 text-sm sm:text-base text-ink placeholder:text-slate-400 focus:outline-none"
                />
              </div>
              <button
                type="submit"
                className="px-6 py-3 rounded-xl bg-primary text-white font-semibold text-sm sm:text-base hover:bg-emerald-800 transition min-h-[44px] inline-flex items-center justify-center gap-2 shrink-0"
              >
                <span>{t.hero.searchCta}</span>
                <ArrowRight className="w-4 h-4" aria-hidden="true" />
              </button>
            </div>
          </form>

          {/* Search Suggestions */}
          <div className="mt-4 max-w-3xl mx-auto flex flex-wrap items-center justify-center gap-2">
            {t.quickSuggestions.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => router.push(`/assistant?q=${encodeURIComponent(s)}`)}
                className="text-xs px-3 py-1.5 rounded-full bg-white border border-slate-200 hover:border-primary hover:text-primary text-slate-600 transition"
              >
                {s}
              </button>
            ))}
          </div>

          {/* Dual CTA */}
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/assistant"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-secondary text-white font-semibold hover:bg-slate-800 transition min-h-[44px]"
            >
              <MessageSquare className="w-4 h-4 text-emerald-400" aria-hidden="true" />
              {t.hero.askAiCta}
            </Link>
            <Link
              href="/schemes"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl border border-slate-300 bg-white text-secondary font-semibold hover:bg-slate-50 transition min-h-[44px]"
            >
              <BookOpen className="w-4 h-4 text-primary" aria-hidden="true" />
              {t.hero.browseSchemesCta}
            </Link>
          </div>
        </div>
      </section>

      {/* 2. Service Category Cards */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <h2 className="text-2xl sm:text-3xl font-bold text-secondary">
              {t.sections.categoriesTitle}
            </h2>
            <p className="text-muted mt-1">{t.sections.categoriesSub}</p>
          </div>
          <Link href="/problems" className="text-sm font-semibold text-primary hover:underline inline-flex items-center gap-1">
            {lang === "hi" ? "सभी समस्या श्रेणियां देखें" : "Explore all 9 problem workflows"}
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {modules.map((m) => {
            const Icon = m.icon;
            return (
              <Link
                key={m.href}
                href={m.href}
                className="group bg-white border border-slate-200 rounded-2xl p-5 shadow-sm hover:border-primary hover:shadow-md transition flex flex-col justify-between"
              >
                <div>
                  <div className="w-11 h-11 rounded-xl bg-emerald-50 text-primary flex items-center justify-center group-hover:bg-primary group-hover:text-white transition">
                    <Icon className="w-5 h-5" aria-hidden="true" />
                  </div>
                  <h3 className="mt-4 font-bold text-base text-secondary group-hover:text-primary transition">
                    {lang === "hi" ? m.titleHi : m.titleEn}
                  </h3>
                  <p className="mt-1.5 text-sm text-muted leading-relaxed">
                    {lang === "hi" ? m.descHi : m.descEn}
                  </p>
                </div>
                <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-primary">
                  {lang === "hi" ? "मॉड्यूल खोलें" : "Open module"}
                  <ArrowRight className="w-3.5 h-3.5" />
                </span>
              </Link>
            );
          })}
        </div>
      </section>

      {/* 3. Popular Government Schemes */}
      <section className="bg-white border-y border-slate-200 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
            <div>
              <h2 className="text-2xl sm:text-3xl font-bold text-secondary">
                {t.sections.schemesTitle}
              </h2>
              <p className="text-muted mt-1">{t.sections.schemesSub}</p>
            </div>
            <Link href="/schemes" className="text-sm font-semibold text-primary hover:underline inline-flex items-center gap-1">
              {lang === "hi" ? "पूर्ण योजना निर्देशिका" : "Browse full directory"}
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {featuredSchemes.map((s) => (
              <div key={s.id} className="border border-slate-200 rounded-2xl p-5 bg-slate-50/40 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 text-primary font-semibold uppercase">
                      {s.scheme_type}
                    </span>
                    <span className="text-muted">Verified {s.last_verified_at?.slice(0, 10)}</span>
                  </div>
                  <h3 className="mt-3 font-bold text-lg text-secondary">
                    {lang === "hi" ? s.title_hi : s.title_en}
                  </h3>
                  <p className="mt-2 text-sm text-muted line-clamp-3">
                    {lang === "hi" ? s.summary_hi : s.summary_en}
                  </p>
                </div>
                <div className="mt-5 pt-3 border-t border-slate-200 flex items-center justify-between">
                  <Link href={`/schemes/${s.slug}`} className="text-sm font-semibold text-primary hover:underline">
                    {lang === "hi" ? "पात्रता व दस्तावेज़" : "Eligibility & Docs →"}
                  </Link>
                  <a
                    href={s.official_application_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-medium text-secondary hover:text-primary"
                  >
                    Official <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 4. How JanAdhikar Works */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <h2 className="text-2xl sm:text-3xl font-bold text-secondary text-center mb-10">
          {t.sections.howItWorksTitle}
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[
            {
              step: "01",
              titleEn: "Explain Your Problem Simply",
              titleHi: "अपनी समस्या सरल भाषा में बताएं",
              descEn: "Type in English or Hindi—no bureaucratic terms needed. Select your State/UT for accurate jurisdiction context.",
              descHi: "हिंदी या अंग्रेजी में लिखें। सटीक क्षेत्रीय मार्गदर्शन के लिए अपना राज्य/UT चुनें।",
            },
            {
              step: "02",
              titleEn: "Separate Fixable vs. Govt Delays",
              titleHi: "सही कारण और कार्रवाई पहचानें",
              descEn: "Our rules engine separates what you can fix online from bank/department steps or treasury queues—saving wasted office visits.",
              descHi: "जानें कि समस्या आपके स्तर पर ठीक होगी, बैंक से या सरकारी प्रक्रिया में है—ताकि अनावश्यक चक्कर न लगें।",
            },
            {
              step: "03",
              titleEn: "Draft & Navigate Official Channels",
              titleHi: "पत्र तैयार करें और आधिकारिक पोर्टल पर जाएं",
              descEn: "Generate bilingual application/grievance PDFs with required document checklists and open verified .gov.in portals directly.",
              descHi: "आवश्यक दस्तावेज़ सूची के साथ हिंदी/अंग्रेजी आवेदन PDF बनाएं और सीधे आधिकारिक पोर्टल खोलें।",
            },
          ].map((item) => (
            <div key={item.step} className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
              <span className="text-xs font-bold text-accent tracking-widest">STEP {item.step}</span>
              <h3 className="mt-2 font-bold text-lg text-secondary">
                {lang === "hi" ? item.titleHi : item.titleEn}
              </h3>
              <p className="mt-2 text-sm text-muted leading-relaxed">
                {lang === "hi" ? item.descHi : item.descEn}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* 5. Verified Info & State/District Navigation */}
      <section className="bg-secondary text-white py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-2 gap-10 items-center">
          <div>
            <span className="text-emerald-400 text-xs font-semibold uppercase tracking-wider">
              {t.sections.trustTitle}
            </span>
            <h2 className="mt-2 text-2xl sm:text-3xl font-bold">
              {lang === "hi"
                ? "हर उत्तर आधिकारिक स्रोतों और सत्यापन तिथि से प्रमाणित"
                : "Source-backed answers with zero fabrication"}
            </h2>
            <p className="mt-3 text-slate-300 text-sm sm:text-base leading-relaxed">
              {lang === "hi"
                ? "जनअधिकार केवल सत्यापित सरकारी पोर्टल (nsap.nic.in, pmkisan.gov.in, scholarships.gov.in, pgportal.gov.in) पर आधारित जानकारी देता है और प्रमाण न होने पर स्पष्ट अस्वीकरण करता है।"
                : "JanAdhikar retrieves answers strictly from verified government documentation, displays source verification dates, and abstains rather than guessing when official evidence is unavailable."}
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link
                href="/sources"
                className="px-5 py-2.5 rounded-xl bg-accent text-white font-semibold text-sm hover:bg-emerald-600 transition"
              >
                {lang === "hi" ? "सत्यापन रजिस्ट्री देखें" : "Inspect Sources & Registry"}
              </Link>
              <Link
                href="/mission"
                className="px-5 py-2.5 rounded-xl border border-slate-600 text-slate-200 font-semibold text-sm hover:bg-slate-800 transition"
              >
                {lang === "hi" ? "हमारा मिशन" : "Read Our Mission"}
              </Link>
            </div>
          </div>

          <div className="bg-slate-900/80 border border-slate-700 rounded-2xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-lg flex items-center gap-2">
                <MapPin className="w-5 h-5 text-emerald-400" aria-hidden="true" />
                {t.sections.directoryTitle}
              </h3>
              <Link href="/directory" className="text-xs font-semibold text-emerald-400 hover:underline">
                View All 36 →
              </Link>
            </div>
            <label htmlFor="home-state-select" className="block text-xs text-slate-300 mb-2">
              {lang === "hi" ? "त्वरित राज्य/केंद्र शासित प्रदेश चुनें:" : "Select your State / Union Territory:"}
            </label>
            <select
              id="home-state-select"
              value={stateCode}
              onChange={(e) => {
                setStateCode(e.target.value);
                if (e.target.value) router.push(`/directory/${e.target.value}`);
              }}
              className="w-full rounded-xl bg-slate-800 border border-slate-600 text-white px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
            >
              <option value="">All India (National Baseline)</option>
              {states.map((st) => (
                <option key={st.code} value={st.code}>
                  {st.name_en} ({st.code})
                </option>
              ))}
            </select>
            <div className="mt-4 flex flex-wrap gap-2">
              {["UP", "MH", "BR", "RJ", "TN", "KA", "DL", "WB"].map((code) => (
                <Link
                  key={code}
                  href={`/directory/${code}`}
                  className="text-xs px-2.5 py-1 rounded bg-slate-800 hover:bg-primary text-slate-200 transition"
                >
                  {code}
                </Link>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* 6. FAQ Section */}
      <section className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <h2 className="text-2xl sm:text-3xl font-bold text-secondary text-center mb-8">
          {t.sections.faqTitle}
        </h2>
        <div className="space-y-3">
          {FAQS.map((f, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div key={idx} className="bg-white border border-slate-200 rounded-xl overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenFaq(isOpen ? null : idx)}
                  aria-expanded={isOpen}
                  className="w-full px-5 py-4 text-left flex items-center justify-between gap-4 font-semibold text-secondary hover:bg-slate-50"
                >
                  <span>{lang === "hi" ? f.q_hi : f.q_en}</span>
                  <ChevronDown
                    className={`w-5 h-5 text-muted shrink-0 transition-transform ${isOpen ? "rotate-180" : ""}`}
                  />
                </button>
                {isOpen && (
                  <div className="px-5 pb-4 text-sm text-muted leading-relaxed border-t border-slate-100 pt-3">
                    {lang === "hi" ? f.a_hi : f.a_en}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* 7. Subtle Founder Attribution */}
      <section className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 pb-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-7 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="space-y-1.5 max-w-2xl">
            <span className="text-[11px] font-bold uppercase tracking-wider text-primary">
              {lang === "hi" ? "संस्थापक दृष्टिकोण" : "Founder's Initiative"}
            </span>
            <h2 className="text-lg sm:text-xl font-bold text-secondary">
              {lang === "hi"
                ? "नागरिकों को सशक्त बनाने के उद्देश्य से निर्मित"
                : "Built with a Vision to Empower Citizens"}
            </h2>
            <p className="text-sm text-muted leading-relaxed">
              {lang === "hi"
                ? "जनअधिकार की स्थापना ईशुराज गुप्ता द्वारा सरकारी कल्याण योजनाओं की जानकारी को सरल बनाने और पूरे भारत में नागरिक सहायता को सुलभ बनाने के उद्देश्य से की गई है।"
                : "JanAdhikar was founded by Ishuraj Gupta with the vision of making government welfare information easier to understand and citizen assistance more accessible across India."}
            </p>
          </div>
          <Link
            href="/about"
            className="shrink-0 inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl border border-primary text-primary font-semibold text-sm hover:bg-emerald-50 transition"
          >
            <span>{lang === "hi" ? "हमारी कहानी जानें" : "Discover Our Story"}</span>
            <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
        </div>
      </section>
    </div>
  );
}
