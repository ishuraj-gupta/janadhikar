import Link from "next/link";
import type { Metadata } from "next";
import { ArrowRight, ExternalLink, Mail, ShieldCheck } from "lucide-react";
import { Breadcrumbs } from "@/components/Breadcrumbs";

export const metadata: Metadata = {
  title: "About JanAdhikar — Founded by Ishuraj Gupta",
  description:
    "Learn about JanAdhikar, founded and created by Ishuraj Gupta to make government welfare information, eligibility guidance, and citizen assistance accessible across India.",
  authors: [{ name: "Ishuraj Gupta" }],
  openGraph: {
    title: "About JanAdhikar — Founded by Ishuraj Gupta",
    description:
      "Independent AI-powered citizen assistance platform founded by Ishuraj Gupta to simplify welfare information and document preparation across India.",
  },
};

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <Breadcrumbs items={[{ labelEn: "About JanAdhikar", labelHi: "जनअधिकार के बारे में" }]} />
      {/* 1. About the Platform */}
      <section className="ja-card p-6 sm:p-8 space-y-4">
        <span className="ja-eyebrow uppercase tracking-wider">
          About the Platform
        </span>
        <h1 className="ja-page-title">
          JanAdhikar — Your Rights. Your Solutions.
        </h1>
        <p className="text-ink leading-relaxed">
          JanAdhikar is an independent citizen assistance platform built to make public welfare
          services across India clearer and easier to navigate. Across 28 States and 8 Union
          Territories, citizens frequently struggle with scattered portals, technical eligibility
          rules, rejected or delayed benefit payments, and formal application paperwork.
        </p>
        <p className="text-ink leading-relaxed">
          JanAdhikar brings together structured scheme discovery, guided problem diagnosis,
          bilingual (English and Hindi) AI assistance, and editable document drafting—helping
          citizens understand what may have gone wrong and what official steps to take next.
        </p>
        <div className="pt-2 flex flex-wrap gap-3">
          <Link
            href="/schemes"
            className="px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-emerald-800 transition inline-flex items-center gap-1.5"
          >
            Explore Schemes <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
          <Link
            href="/sources"
            className="px-5 py-2.5 rounded-xl border border-slate-300 text-secondary text-sm font-semibold hover:bg-slate-50 transition"
          >
            Verification Methodology
          </Link>
        </div>
      </section>

      {/* 2. About the Founder (Strictly Text & Typography — No Photographs or Avatars) */}
      <section className="bg-secondary text-white rounded-2xl p-6 sm:p-8 shadow-sm space-y-5">
        <div className="border-b border-slate-700 pb-4">
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
            About the Founder
          </span>
          <h2 className="text-2xl font-bold text-white mt-1">Ishuraj Gupta</h2>
          <p className="text-sm font-medium text-emerald-300 mt-0.5">
            Founder &amp; Creator of JanAdhikar
          </p>
        </div>

        <p className="text-slate-200 leading-relaxed text-sm sm:text-base">
          JanAdhikar was founded and created by <strong className="text-white">Ishuraj Gupta</strong>{" "}
          to bridge the everyday information gap between citizens and public welfare systems.
          Recognizing how difficult it is for ordinary households to interpret administrative rules
          or prepare formal grievance letters, he initiated and developed JanAdhikar as an
          accessible, transparent digital platform focused on clarity, bilingual support, and
          citizen empowerment.
        </p>

        {/* Founder's Message */}
        <blockquote className="bg-slate-900/70 border-l-4 border-emerald-400 rounded-r-xl p-5 space-y-3 text-sm sm:text-base text-slate-200 leading-relaxed">
          <p>
            &ldquo;JanAdhikar was created with a simple vision: every citizen should be able to
            understand the welfare services and benefits available to them without struggling
            through complicated procedures.&rdquo;
          </p>
          <p>
            &ldquo;I believe access to reliable information should not depend on technical
            knowledge or familiarity with government systems.&rdquo;
          </p>
          <p>
            &ldquo;Through JanAdhikar, my goal is to make welfare information easier to understand,
            help citizens identify possible problems, and simplify the process of preparing the
            documents they need.&rdquo;
          </p>
          <p>
            &ldquo;This is an independent initiative built around accessibility, transparency, and
            citizen empowerment.&rdquo;
          </p>
          <cite className="block not-italic pt-2 text-xs font-semibold text-emerald-300">
            — Ishuraj Gupta, Founder &amp; Creator, JanAdhikar
          </cite>
        </blockquote>
      </section>

      {/* 3. Founder's Vision & Our Mission */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <section className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-2.5">
          <span className="text-xs font-bold uppercase tracking-wider text-primary">
            Founder&apos;s Vision
          </span>
          <h2 className="text-xl font-bold text-secondary">
            Clarity Over Complexity
          </h2>
          <p className="text-sm text-ink leading-relaxed">
            Our vision is to make government welfare rules easier to understand, help citizens
            diagnose common payment or application issues early, and ensure reliable public
            guidance is accessible across India regardless of technical background.
          </p>
        </section>

        <section className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-2.5">
          <span className="text-xs font-bold uppercase tracking-wider text-primary">
            Our Mission
          </span>
          <h2 className="text-xl font-bold text-secondary">
            Accessible, Multilingual &amp; Privacy-Conscious
          </h2>
          <p className="text-sm text-ink leading-relaxed">
            JanAdhikar is committed to delivering accurate, source-cited welfare information in
            English and Hindi, prioritizing guest-first access and strict respect for citizen
            privacy under the Digital Personal Data Protection (DPDP) Act, 2023.
          </p>
        </section>
      </div>

      {/* 4. Our Approach: SELECT -> VERIFY -> DRAFT -> PRINT */}
      <section className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-5">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-primary">
            Our Approach
          </span>
          <h2 className="text-2xl font-bold text-secondary mt-1">
            SELECT &rarr; VERIFY &rarr; DRAFT &rarr; PRINT
          </h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              step: "1. SELECT",
              desc: "Search welfare schemes or choose a specific citizen problem such as delayed pension, scholarship rejection, or DBT failure.",
            },
            {
              step: "2. VERIFY",
              desc: "Answer guided diagnostic questions to identify possible causes, required documents, and verified official portal steps.",
            },
            {
              step: "3. DRAFT",
              desc: "Prepare structured application, grievance, or correction letters in English or Hindi with zero fabricated details.",
            },
            {
              step: "4. PRINT",
              desc: "Edit, download, or print clean letters ready for submission through official government portals or offices.",
            },
          ].map((item) => (
            <div key={item.step} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-1.5">
              <div className="text-xs font-bold text-primary tracking-wide">{item.step}</div>
              <p className="text-xs text-ink leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 5. Our Independence & Official Links */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <section className="bg-emerald-50/70 border border-emerald-200 rounded-2xl p-6 space-y-2.5">
          <div className="flex items-center gap-2 text-primary font-bold text-sm">
            <ShieldCheck className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>Our Independence</span>
          </div>
          <p className="text-sm text-ink leading-relaxed">
            JanAdhikar is an independent public-interest initiative and is{" "}
            <strong>not</strong> an official government website or government authority. We never
            claim government affiliation, guaranteed benefit approval, or automatic submission to
            government portals—all official applications are completed by citizens on official{" "}
            <code className="text-xs font-mono bg-white px-1.5 py-0.5 rounded border border-emerald-200">
              .gov.in
            </code>{" "}
            and{" "}
            <code className="text-xs font-mono bg-white px-1.5 py-0.5 rounded border border-emerald-200">
              .nic.in
            </code>{" "}
            portals.
          </p>
        </section>

        <section className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3">
          <span className="text-xs font-bold uppercase tracking-wider text-primary">
            Official Project Links
          </span>
          <h2 className="text-lg font-bold text-secondary">Connect &amp; Verify</h2>
          <div className="flex flex-col gap-2.5 text-sm">
            <a
              href="https://github.com/ishuraj-gupta/janadhikar"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-between px-4 py-2.5 rounded-xl border border-slate-200 hover:border-primary hover:bg-slate-50 text-secondary font-medium transition"
            >
              <span>GitHub Repository (ishuraj-gupta/janadhikar)</span>
              <ExternalLink className="w-4 h-4 text-muted shrink-0" aria-hidden="true" />
            </a>
            <Link
              href="/contact"
              className="inline-flex items-center justify-between px-4 py-2.5 rounded-xl border border-slate-200 hover:border-primary hover:bg-slate-50 text-secondary font-medium transition"
            >
              <span>Official Contact &amp; Inquiries</span>
              <Mail className="w-4 h-4 text-muted shrink-0" aria-hidden="true" />
            </Link>
          </div>
        </section>
      </div>
    </div>
  );
}
