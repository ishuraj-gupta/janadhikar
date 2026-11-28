import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Terms and Conditions",
  description: "Terms of use for JanAdhikar independent citizen assistance platform.",
};

export default function TermsPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-4 text-sm sm:text-base text-ink leading-relaxed">
        <h1 className="text-3xl font-bold text-secondary">Terms and Conditions</h1>
        <p>
          By accessing JanAdhikar, you acknowledge that JanAdhikar is an independent informational and citizen-drafting tool, not a government department or authorized filing agent.
        </p>
        <h2 className="text-lg font-bold text-secondary">1. Permitted Use</h2>
        <p>
          You may use JanAdhikar to explore verified public welfare information, diagnose common service issues, and draft personal representations. Automated scraping, prompt injection attempts, or submission of third-party sensitive credentials are prohibited.
        </p>
        <h2 className="text-lg font-bold text-secondary">2. Verification Responsibility</h2>
        <p>
          Government circulars and state rules evolve periodically. Users must confirm final eligibility, deadlines, and document checklists on the linked official `.gov.in` / `.nic.in` portal before submission.
        </p>
      </div>
    </div>
  );
}
