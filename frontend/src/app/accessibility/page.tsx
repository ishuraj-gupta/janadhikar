import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Accessibility Statement",
  description: "JanAdhikar's commitment to WCAG 2.1 AA accessibility, mobile usability, keyboard navigation, and bilingual typography.",
};

export default function AccessibilityPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-4 text-sm sm:text-base text-ink leading-relaxed">
        <h1 className="text-3xl font-bold text-secondary">Accessibility Statement</h1>
        <p>
          JanAdhikar is designed to serve citizens across urban and rural India, including users on low-end Android devices, slow networks, and assistive technologies.
        </p>
        <ul className="list-disc pl-5 space-y-2">
          <li><strong>WCAG 2.1 AA Contrast:</strong> High-readability charcoal (`#172033`) and deep forest green (`#166534`) palettes, plus a one-click High Contrast mode in the top bar.</li>
          <li><strong>Keyboard & Screen Reader Support:</strong> Semantic HTML5 landmarks, skip-to-content navigation, ARIA live regions in AI Assistant, and visible focus rings.</li>
          <li><strong>Multilingual Typography:</strong> Paired `Inter` and `Noto Sans Devanagari` fonts for crisp rendering of English and Hindi scripts.</li>
          <li><strong>Reduced Motion & Low Bandwidth:</strong> Respects `prefers-reduced-motion` and avoids heavy media bloat.</li>
        </ul>
      </div>
    </div>
  );
}
