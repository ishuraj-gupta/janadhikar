import type { Metadata } from "next";
import { AboutBody } from "@/components/pages/AboutBody";

export const metadata: Metadata = {
  title: "About JanAdhikar — Founded by Ishuraj Gupta",
  description:
    "Learn about JanAdhikar, founded and created by Ishuraj Gupta to make government welfare information, eligibility guidance, and citizen assistance accessible across India.",
  authors: [{ name: "Ishuraj Gupta" }],
  openGraph: {
    title: "About JanAdhikar — Founded by Ishuraj Gupta",
    description:
      "Independent citizen assistance platform founded by Ishuraj Gupta to simplify welfare information and document preparation across India in English and Hindi.",
  },
};

export default function AboutPage() {
  return <AboutBody />;
}
