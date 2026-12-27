import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        serif: ["var(--font-serif)", "Georgia", "serif"],
        display: ["var(--font-serif)", "Georgia", "serif"],
        heading: ["var(--font-serif)", "Georgia", "serif"],
      },
      colors: {
        canvas: "var(--bg-canvas)",
        surface: "var(--bg-surface)",
        elevated: "var(--bg-elevated)",
        ink: "var(--text-primary)",
        "ink-muted": "var(--text-secondary)",
        "ink-subtle": "var(--text-tertiary)",
        hairline: "var(--border-hairline)",
        "hairline-strong": "var(--border-strong)",
        brand: {
          DEFAULT: "var(--accent-primary)",
          hover: "var(--accent-primary-hover)",
          soft: "var(--accent-primary-soft)",
        },
        luxury: "var(--accent-luxury)",
        mint: {
          50: "#f0fdfa",
          100: "#ccfbf1",
          200: "#99f6e4",
          300: "#5eead4",
          400: "#2dd4bf",
          500: "#14b8a6",
          600: "#0d9488",
          700: "#0f766e",
        },
        obsidian: {
          950: "#04070E",
          900: "#090E1A",
          850: "#0B1220",
          800: "#0F172A",
          700: "#162032",
        },
        champagne: {
          200: "#FDE68A",
          300: "#F5D08A",
          400: "#EAB308",
          500: "#CA8A04",
          600: "#A16207",
        },
      },
    },
  },
  plugins: [],
};

export default config;
