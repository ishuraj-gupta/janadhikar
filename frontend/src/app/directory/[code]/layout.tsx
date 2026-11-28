import type { Metadata } from "next";

const STATE_NAMES: Record<string, string> = {
  AP: "Andhra Pradesh", AR: "Arunachal Pradesh", AS: "Assam", BR: "Bihar",
  CG: "Chhattisgarh", GA: "Goa", GJ: "Gujarat", HR: "Haryana",
  HP: "Himachal Pradesh", JH: "Jharkhand", KA: "Karnataka", KL: "Kerala",
  MP: "Madhya Pradesh", MH: "Maharashtra", MN: "Manipur", ML: "Meghalaya",
  MZ: "Mizoram", NL: "Nagaland", OD: "Odisha", PB: "Punjab",
  RJ: "Rajasthan", SK: "Sikkim", TN: "Tamil Nadu", TS: "Telangana",
  TR: "Tripura", UP: "Uttar Pradesh", UK: "Uttarakhand", WB: "West Bengal",
  AN: "Andaman and Nicobar Islands", CH: "Chandigarh",
  DN: "Dadra and Nagar Haveli and Daman and Diu", DL: "Delhi (NCT)",
  JK: "Jammu and Kashmir", LA: "Ladakh", LD: "Lakshadweep", PY: "Puducherry",
};

export async function generateMetadata({
  params,
}: {
  params: Promise<{ code: string }>;
}): Promise<Metadata> {
  const { code } = await params;
  const upper = code.toUpperCase();
  const stateName = STATE_NAMES[upper] || upper;

  return {
    title: `${stateName} (${upper}) — Citizen Portals, Districts & Schemes`,
    description: `Verified official portals, grievance links, districts, and applicable welfare schemes for ${stateName} (${upper}) on JanAdhikar.`,
    alternates: { canonical: `/directory/${upper}` },
  };
}

export default function StateCodeLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
