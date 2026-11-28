import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Contact JanAdhikar",
  description:
    "Send feedback, accessibility requests, or DPDP privacy inquiries to the JanAdhikar team.",
  alternates: { canonical: "/contact" },
};

export default function ContactLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
