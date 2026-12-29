import type { Metadata } from "next";
import { FaqBody } from "@/components/pages/FaqBody";
import { FAQ_JSON_LD } from "@/lib/faqData";

export const metadata: Metadata = {
  title: "Help & FAQ",
  description:
    "Answers to common questions about using JanAdhikar, source verification, privacy protection, and official government portals.",
};

export default function FaqPage() {
  const faqJsonLd = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: FAQ_JSON_LD.map((f) => ({
      "@type": "Question",
      name: f.q,
      acceptedAnswer: { "@type": "Answer", text: f.a },
    })),
  };

  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd) }} />
      <FaqBody />
    </>
  );
}
