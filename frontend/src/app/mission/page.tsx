import type { Metadata } from "next";
import { MissionBody } from "@/components/pages/MissionBody";

export const metadata: Metadata = {
  title: "Our Mission",
  description:
    "JanAdhikar's mission to make public services, government benefits, and problem-resolution pathways accessible to every Indian citizen.",
};

export default function MissionPage() {
  return <MissionBody />;
}
