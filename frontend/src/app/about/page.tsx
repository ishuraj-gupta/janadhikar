import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "About JanAdhikar",
  description: "Learn how JanAdhikar empowers Indian citizens with verified public scheme discovery, problem diagnosis, and multilingual assistance.",
};

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-4">
        <span className="text-xs font-bold uppercase tracking-wider text-primary">About JanAdhikar</span>
        <h1 className="text-3xl font-bold text-secondary">Your Rights. Your Solutions.</h1>
        <p className="text-ink leading-relaxed">
          JanAdhikar is an independent social-impact technology platform built to bridge the gap between ordinary Indian citizens and public welfare systems. Across 28 States and 8 Union Territories, millions of people lose benefits or waste days visiting the wrong offices because official information is scattered across dozens of portals and written in dense administrative language.
        </p>
        <p className="text-ink leading-relaxed">
          We combine verified knowledge architecture, structured diagnostic workflows, bilingual (English and Hindi) AI assistance, and guided application drafting—while strictly maintaining transparency and independence from government departments.
        </p>
        <div className="pt-3 flex flex-wrap gap-3">
          <Link href="/mission" className="px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-emerald-800">
            Read Our Mission
          </Link>
          <Link href="/sources" className="px-5 py-2.5 rounded-xl border border-slate-300 text-secondary text-sm font-semibold hover:bg-slate-50">
            Verification Methodology
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {[
          { title: "100% Independent", body: "We are NOT an official government website. Every external application is completed directly on official .gov.in / .nic.in portals." },
          { title: "Guest-First Access", body: "Search schemes, diagnose delays, chat with our AI, and generate letters without mandatory registration or sharing Aadhaar/OTPs." },
          { title: "Source Verified", body: "Every guidance record carries an official publisher link, verification timestamp, and independent review trail." },
        ].map((card) => (
          <div key={card.title} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
            <h2 className="font-bold text-secondary">{card.title}</h2>
            <p className="text-sm text-muted mt-2 leading-relaxed">{card.body}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
