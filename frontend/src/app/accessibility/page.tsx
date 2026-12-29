import type { Metadata } from "next";
import { AccessibilityBody } from "@/components/pages/LegalBodies";

export const metadata: Metadata = {
  title: "Accessibility Statement",
  description: "JanAdhikar's commitment to readable contrast, keyboard navigation, and Hindi and English typography.",
};

export default function AccessibilityPage() {
  return <AccessibilityBody />;
}
