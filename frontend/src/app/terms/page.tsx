import type { Metadata } from "next";
import { TermsBody } from "@/components/pages/LegalBodies";

export const metadata: Metadata = {
  title: "Terms and Conditions",
  description: "Terms of use for JanAdhikar independent citizen assistance platform.",
};

export default function TermsPage() {
  return <TermsBody />;
}
