import StateDetailClient from "./StateDetailClient";

const STATE_CODES = [
  "AP", "AR", "AS", "BR", "CG", "GA", "GJ", "HR", "HP", "JH", "KA", "KL", "MP", "MH",
  "MN", "ML", "MZ", "NL", "OD", "PB", "RJ", "SK", "TN", "TS", "TR", "UP", "UK", "WB",
  "AN", "CH", "DN", "DL", "JK", "LA", "LD", "PY",
];

export function generateStaticParams() {
  return STATE_CODES.map((code) => ({ code }));
}

export default function StateDetailPage() {
  return <StateDetailClient />;
}
