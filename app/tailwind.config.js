/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: ["class"],
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive) / <alpha-value>)",
          foreground: "hsl(var(--destructive-foreground) / <alpha-value>)",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
        // Custom RankAI design tokens
        'bg-void': '#0A0A0A',
        'bg-surface': '#121212',
        'bg-surface-elevated': '#1A1A1A',
        'text-primary': '#F5F5F5',
        'text-secondary': '#888888',
        'text-tertiary': '#555555',
        'accent-primary': '#C9F31D',
        'accent-gradient-start': '#00D4FF',
        'accent-gradient-end': '#C9F31D',
        'border-subtle': '#1E1E1E',
        'border-active': '#C9F31D',
        'status-success': '#4ADE80',
        'status-warning': '#FACC15',
        'status-error': '#F87171',
      },
      fontFamily: {
        display: ['"Space Grotesk"', 'sans-serif'],
        body: ['Inter', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      borderRadius: {
        xl: "calc(var(--radius) + 4px)",
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
        xs: "calc(var(--radius) - 6px)",
      },
      boxShadow: {
        xs: "0 1px 2px 0 rgb(0 0 0 / 0.05)",
        'glow-lime': '0 0 20px rgba(201, 243, 29, 0.3)',
        'glow-cyan': '0 0 20px rgba(0, 212, 255, 0.3)',
      },
      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
        "caret-blink": {
          "0%,70%,100%": { opacity: "1" },
          "20%,50%": { opacity: "0" },
        },
        "pulse-live": {
          "0%, 100%": { opacity: "1", boxShadow: "0 0 0 0 rgba(74, 222, 128, 0.4)" },
          "50%": { opacity: "0.8", boxShadow: "0 0 0 8px rgba(74, 222, 128, 0)" },
        },
        "pulse-processing": {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.5" },
        },
        "count-up": {
          from: { opacity: "0", transform: "translateY(10px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        "underline-slide": {
          from: { transform: "scaleX(0)", transformOrigin: "left" },
          to: { transform: "scaleX(1)", transformOrigin: "left" },
        },
        "stroke-draw": {
          from: { strokeDashoffset: "1000" },
          to: { strokeDashoffset: "0" },
        },
        "line-sweep": {
          from: { transform: "translateX(-100%)" },
          to: { transform: "translateX(150%)" },
        },
        "gauge-fill": {
          from: { strokeDashoffset: "100" },
          to: { strokeDashoffset: "var(--gauge-offset, 0)" },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
        "caret-blink": "caret-blink 1.25s ease-out infinite",
        "pulse-live": "pulse-live 2s ease-in-out infinite",
        "pulse-processing": "pulse-processing 1.5s ease-in-out infinite",
        "count-up": "count-up 0.5s ease-out forwards",
        "underline-slide": "underline-slide 0.3s ease-out forwards",
        "stroke-draw": "stroke-draw 2s ease-out forwards",
        "line-sweep": "line-sweep 2s ease-out forwards",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
}
