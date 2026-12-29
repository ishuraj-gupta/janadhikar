import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: "#166534",
        secondary: "#10243A",
        accent: "#16A34A",
        background: "#F8FAFC",
        surface: "#FFFFFF",
        "surface-raised": "#F1F5F9",
        ink: "#172033",
        "ink-secondary": "#334155",
        muted: "#526075",
        border: "#E2E8F0",
        "border-strong": "#CBD5E1",
        success: "#166534",
        warning: "#B45309",
        danger: "#B91C1C",
        info: "#1D4ED8",
      },
      fontFamily: {
        sans: ['"Inter"', '"Noto Sans Devanagari"', '"Nirmala UI"', "system-ui", "-apple-system", '"Segoe UI"', "Roboto", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
