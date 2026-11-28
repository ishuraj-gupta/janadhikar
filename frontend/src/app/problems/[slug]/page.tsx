import ProblemDetailClient from "./ProblemDetailClient";

const PROBLEM_SLUGS = [
  "pension-payment-delays",
  "pm-kisan-payment-issues",
  "scholarship-application-rejection",
  "dbt-bank-validation-problems",
  "missing-documentation",
  "ration-card-problems",
  "government-application-rejection",
  "application-status-confusion",
  "civic-service-complaints",
];

export function generateStaticParams() {
  return PROBLEM_SLUGS.map((slug) => ({ slug }));
}

export default function ProblemDiagnosisDetailPage() {
  return <ProblemDetailClient />;
}
