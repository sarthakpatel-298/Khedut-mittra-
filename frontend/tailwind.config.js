/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#EEF6EE",
          100: "#D8ECD8",
          200: "#B2D9B3",
          500: "#2E7D32",
          600: "#256B29",
          700: "#1B5E20",
          800: "#144718",
          900: "#0D3110",
        },
        earth: {
          50: "#F7F4F1",
          100: "#EBE3DB",
          300: "#C4B1A0",
          500: "#8D6E63",
          700: "#5D4037",
        },
        harvest: {
          100: "#FBEEDB",
          500: "#C97A2B",
          600: "#AD651F",
        },
        canvas: "#F5F7F3",
      },
      fontFamily: {
        sans: [
          '"Plus Jakarta Sans"',
          '"Noto Sans Gujarati"',
          '"Noto Sans Devanagari"',
          "system-ui",
          "sans-serif",
        ],
      },
      boxShadow: {
        card: "0 1px 3px rgba(20, 45, 22, 0.06), 0 1px 2px rgba(20, 45, 22, 0.04)",
        elevated: "0 8px 24px rgba(20, 45, 22, 0.08)",
      },
    },
  },
  plugins: [],
};

