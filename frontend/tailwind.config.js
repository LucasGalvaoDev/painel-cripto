/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#0b0b0f',
        bg2: '#111116',
        bg3: '#17171e',
        border: '#1e1e28',
        border2: '#2a2a38',
        bull: '#22d07a',
        bear: '#f04b4b',
        caution: '#f59e0b',
        teal: '#2dd4bf',
        sky: '#38bdf8',
        violet: '#a78bfa',
      },
      fontFamily: {
        sans: ['Inter', 'Segoe UI', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      },
      animation: {
        pulse: 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      },
    },
  },
  plugins: [],
}
