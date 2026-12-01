import SchemeDetailClient from "./SchemeDetailClient";

const SCHEME_SLUGS = [
  "pm-kisan-samman-nidhi",
  "nsap-old-age-pension-ignoaps",
  "national-scholarship-portal-nsp",
  "ayushman-bharat-pmjay",
  "one-nation-one-ration-card-nfsa",
  "mgnrega-rural-employment",
  "pm-vishwakarma-artisans",
  "eshram-unorganised-workers",
  "pm-matru-vandana-yojana",
  "cpgrams-public-grievance",
  "nalsa-free-legal-aid",
  "up-postmatric-scholarship",
  "mahadbt-maharashtra-scholarships",
  "pm-awas-yojana-gramin",
  "jharkhand-mukhyamantri-maiya-samman-yojana",
  "mp-mukhyamantri-ladli-behna-yojana",
  "up-mukhyamantri-kanya-sumangala-yojana",
  "bihar-student-credit-card-yojana",
  "odisha-subhadra-yojana",
  "karnataka-gruha-lakshmi-scheme",
  "pm-surya-ghar-muft-bijli-yojana",
];

export function generateStaticParams() {
  return SCHEME_SLUGS.map((slug) => ({ slug }));
}

export default function SchemeDetailPage() {
  return <SchemeDetailClient />;
}
