import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#070b11",
          900: "#0d131c",
          800: "#141c28",
          700: "#1e2837",
          600: "#2b384b",
          400: "#7d8ca3",
          300: "#a3b0c3",
          100: "#e4eaf2",
        },
        gain: "#2dd4a0",
        loss: "#ff6b6b",
        warn: "#f5b942",
      },
      fontFamily: {
        sans: ["ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto", "Helvetica Neue", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
