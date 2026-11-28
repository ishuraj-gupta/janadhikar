import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Our Mission",
  description: "JanAdhikar's mission to make public services, government benefits, and problem-resolution pathways accessible to every Indian citizen.",
};

export default function MissionPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-5">
        <span className="text-xs font-bold uppercase tracking-wider text-primary">Our Mission</span>
        <h1 className="text-3xl font-bold text-secondary">
          Public information should never require a middleman.
        </h1>
        <blockquote className="border-l-4 border-primary pl-4 text-lg font-medium text-secondary italic">
          “To make public services, government benefits, essential information and problem-resolution pathways easier to understand and access for every Indian citizen, regardless of their location, language or digital literacy.”
        </blockquote>
        <div className="space-y-3 text-sm sm:text-base text-ink leading-relaxed">
          <p>
            <strong>1. Zero Fabrication:</strong> If reliable official evidence does not exist in our verified knowledge base, JanAdhikar explicitly abstains instead of guessing eligibility or fabricating procedures.
          </p>
          <p>
            <strong>2. Respecting Citizen Time & Money:</strong> Our diagnostic rules separate citizen-fixable steps from bank/departmental actions and normal government processing queues—explicitly advising citizens when no physical office visit is needed.
          </p>
          <p>
            <strong>3. Privacy by Design (DPDP Act 2023):</strong> We minimize data collection, never request Aadhaar numbers, OTPs, or banking PINs, and empower citizens to export or erase their optional account data anytime.
          </p>
        </div>
        <div className="pt-2">
          <Link href="/assistant" className="inline-block px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-emerald-800">
            Try the AI Citizen Assistant
          </Link>
        </div>
      </div>
    </div>
  );
}
