/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        gold: "#d4af37",
        "gold-light": "#ffd56a",
        ink: "#050509",
        velvet: "#141420",
      },
      keyframes: {
        shine: {
          "0%": { backgroundPosition: "200% center" },
          "100%": { backgroundPosition: "-200% center" },
        },
        rise: {
          from: { opacity: "0", transform: "translateY(14px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        fadeIn: {
          from: { opacity: "0" },
          to: { opacity: "1" },
        },
        clap: {
          "0%, 8%, 94%, 100%": { transform: "rotate(-26deg)" },
          "16%": { transform: "rotate(-6deg)" },
          "22%": { transform: "rotate(3deg)" },
          "27%": { transform: "rotate(-2deg)" },
          "32%, 65%": { transform: "rotate(0deg)" },
          "76%": { transform: "rotate(-10deg)" },
          "86%": { transform: "rotate(-22deg)" },
        },
      },
      animation: {
        shine: "shine 4.5s linear infinite",
        rise: "rise 0.5s cubic-bezier(0.22, 1, 0.36, 1) both",
        "fade-in": "fadeIn 0.25s ease both",
        clap: "clap 2.2s cubic-bezier(0.65, 0, 0.35, 1) infinite",
      },
    },
  },
  plugins: [],
};
