import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Privacy Policy (DPDP Act 2023)",
  description: "JanAdhikar Privacy Policy aligned with India's Digital Personal Data Protection Act, 2023.",
};

export default function PrivacyPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-5 text-sm sm:text-base text-ink leading-relaxed">
        <h1 className="text-3xl font-bold text-secondary">Privacy Policy (DPDP Act, 2023 Aligned)</h1>
        <p className="text-xs text-muted">Effective Date: November 28, 2026 · Policy Version: 2026.1</p>
        <p>
          JanAdhikar treats citizen privacy as fundamental. We design our services around the principles of India’s Digital Personal Data Protection (DPDP) Act, 2023: data minimization, purpose limitation, explicit consent, and user control.
        </p>
        <h2 className="text-lg font-bold text-secondary">1. Data Minimization & Prohibited Data</h2>
        <p>
          Core services (scheme search, problem diagnosis, AI guidance, document templates) work without registration. We NEVER request or store Aadhaar numbers, bank passwords, OTPs, CVVs, or UPI PINs, and automatically block them if entered.
        </p>
        <h2 className="text-lg font-bold text-secondary">2. Optional Account Data & Consent</h2>
        <p>
          If you optionally register, we store only your name, email, hashed password, language/state preferences, and the cases or drafts you explicitly choose to save. Consent records are logged with versioned timestamps.
        </p>
        <h2 className="text-lg font-bold text-secondary">3. Your Rights (Access, Export & Erasure)</h2>
        <p>
          Signed-in users can export all stored data in JSON format or permanently erase their account and associated records directly from the User Dashboard (`/dashboard`) via `/api/v1/users/me/export` and `DELETE /api/v1/users/me`.
        </p>
        <h2 className="text-lg font-bold text-secondary">4. Legal Review Notice</h2>
        <p className="text-xs text-muted">
          Operators deploying JanAdhikar publicly should obtain formal Indian legal review prior to commercial or high-volume operation.
        </p>
      </div>
    </div>
  );
}
