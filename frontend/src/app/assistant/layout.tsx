import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "AI Citizen Assistant",
  description:
    "Ask JanAdhikar's bilingual (English & Hindi) RAG AI assistant about delayed pensions, PM-KISAN, scholarships, DBT issues, and official grievance channels.",
  alternates: { canonical: "/assistant" },
};

export default function AssistantLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
