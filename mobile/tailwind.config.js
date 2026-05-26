/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./App.{js,ts,jsx,tsx}', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        bg:      '#0b0b0f',
        bg2:     '#111116',
        bg3:     '#17171e',
        border:  '#1e1e28',
        border2: '#2a2a38',
        bull:    '#22d07a',
        bear:    '#f04b4b',
        caution: '#f59e0b',
        teal:    '#2dd4bf',
        sky:     '#38bdf8',
        violet:  '#a78bfa',
        primary:   '#e2e8f0',
        secondary: '#94a3b8',
        muted:     '#475569',
        surface:   '#111116',
      },
    },
  },
  plugins: [],
}
