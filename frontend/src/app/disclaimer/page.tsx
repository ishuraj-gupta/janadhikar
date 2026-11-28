import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Disclaimer",
  description: "Important independence, non-government affiliation, and informational disclaimer for JanAdhikar.",
};

export default function DisclaimerPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-4 text-sm sm:text-base text-ink leading-relaxed">
        <h1 className="text-3xl font-bold text-secondary">Official Disclaimer</h1>
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 font-medium">
          JanAdhikar is an independent citizen-assistance platform. It is NOT an official government website, government department, or government grievance-resolution authority.
        </div>
        <p>
          <strong>No Live Government Integration:</strong> JanAdhikar cannot access government databases, verify your personal Aadhaar/bank records, or retrieve live application status.
        </p>
        <p>
          <strong>No Professional Legal or Medical Advice:</strong> Information under Legal Aid Navigator, Healthcare Navigation, or Document Generator is strictly educational and organizational; it does not constitute legal representation or medical advice.
        </p>
        <p>
          <strong>Jurisdiction Clarity:</strong> National Central schemes are verified across India; state-specific coverage is explicitly labeled only where verified state portals and rules have been documented.
        </p>
      </div>
    </div>
  );
}
