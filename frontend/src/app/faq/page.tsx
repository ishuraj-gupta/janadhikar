import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Help & FAQ",
  description: "Answers to common questions about using JanAdhikar, source verification, privacy protection, and official government portals.",
};

const FAQ_LIST = [
  {
    q: "Is JanAdhikar affiliated with the Government of India or any State Government?",
    a: "No. JanAdhikar is an independent citizen-assistance platform. We provide verified guidance and direct links to official .gov.in / .nic.in portals, but we are not a government department or grievance authority.",
  },
  {
    q: "Can JanAdhikar check the live status of my pension, PM-KISAN, or scholarship?",
    a: "No. Without authorized government API integration, JanAdhikar never pretends to know your personal live status. We guide you to the exact official portal (e.g., nsap.nic.in, pmkisan.gov.in, scholarships.gov.in) where you can check securely.",
  },
  {
    q: "Why does JanAdhikar block messages containing Aadhaar numbers or OTPs?",
    a: "To protect citizens under the Digital Personal Data Protection Act, 2023 and prevent accidental credential exposure, our security guard automatically rejects Aadhaar numbers, OTPs, UPI PINs, and bank passwords.",
  },
  {
    q: "Do I have to pay or register to use JanAdhikar?",
    a: "No. Core informational services—AI Assistant, Scheme Discovery, Problem Diagnosis, State Directory, and Document Generator—are free and accessible without registration.",
  },
  {
    q: "How do I know if information applies to my State?",
    a: "Every scheme and knowledge article distinguishes National (All-India) applicability from State-specific verified coverage. States without deep state-specific rules are clearly marked as National Baseline Verified.",
  },
  {
    q: "How can I report outdated or incorrect information?",
    a: "Visit the Knowledge & Sources page (/sources) and submit the 'Report Outdated or Incorrect Information' form. Independent reviewers investigate and update verified records.",
  },
];

export default function FaqPage() {
  const faqJsonLd = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: FAQ_LIST.map((f) => ({
      "@type": "Question",
      name: f.q,
      acceptedAnswer: { "@type": "Answer", text: f.a },
    })),
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd) }} />
      <div>
        <h1 className="text-3xl font-bold text-secondary">Help & Frequently Asked Questions</h1>
        <p className="text-muted mt-2">Everything you need to know about safely using JanAdhikar.</p>
      </div>

      <div className="space-y-4">
        {FAQ_LIST.map((item, idx) => (
          <div key={idx} className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
            <h2 className="font-bold text-lg text-secondary">{item.q}</h2>
            <p className="text-sm text-ink mt-2 leading-relaxed">{item.a}</p>
          </div>
        ))}
      </div>

      <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-bold text-secondary">Still need guidance?</h2>
          <p className="text-sm text-muted">Ask our AI Citizen Assistant or send us a message.</p>
        </div>
        <div className="flex gap-3">
          <Link href="/assistant" className="px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold">
            Ask AI Assistant
          </Link>
          <Link href="/contact" className="px-4 py-2.5 rounded-xl border border-slate-300 bg-white text-secondary text-sm font-semibold">
            Contact Team
          </Link>
        </div>
      </div>
    </div>
  );
}
