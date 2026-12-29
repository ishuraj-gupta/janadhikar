import type { Metadata } from "next";
import { PrivacyBody } from "@/components/pages/LegalBodies";

export const metadata: Metadata = {
  title: "Privacy Policy (DPDP Act 2023)",
  description: "JanAdhikar Privacy Policy aligned with India's Digital Personal Data Protection Act, 2023.",
};

export default function PrivacyPage() {
  return <PrivacyBody />;
}
