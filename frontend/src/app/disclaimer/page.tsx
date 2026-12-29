import type { Metadata } from "next";
import { DisclaimerBody } from "@/components/pages/LegalBodies";

export const metadata: Metadata = {
  title: "Disclaimer",
  description: "Important independence, non-government affiliation, and informational disclaimer for JanAdhikar.",
};

export default function DisclaimerPage() {
  return <DisclaimerBody />;
}
