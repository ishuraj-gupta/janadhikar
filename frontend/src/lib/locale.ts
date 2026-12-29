import type { Lang } from "@/lib/i18n";

export function tx(lang: Lang, en: string, hi: string) {
  return lang === "hi" ? hi : en;
}

export function formatJaDate(value: string | null | undefined, lang: Lang) {
  if (!value) return "";
  const iso = value.length === 10 ? `${value}T00:00:00` : value;
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return value.slice(0, 10);
  return new Intl.DateTimeFormat(lang === "hi" ? "hi-IN" : "en-IN", {
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(date);
}

export function stateOptionLabel(
  state: { name_en: string; name_hi?: string; code: string },
  lang: Lang,
) {
  const name = lang === "hi" && state.name_hi ? state.name_hi : state.name_en;
  return `${name} (${state.code})`;
}
