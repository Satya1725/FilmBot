/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        gold: "#D4AF37",
        ink: "#0B0B10",
        velvet: "#141420",
      },
    },
  },
  plugins: [],
};
