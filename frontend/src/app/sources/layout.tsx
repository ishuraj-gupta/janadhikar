import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Knowledge & Official Sources Registry",
  description:
    "Inspect JanAdhikar's official .gov.in/.nic.in source publishers, verification dates, and submit accuracy reports.",
  alternates: { canonical: "/sources" },
};

export default function SourcesLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
