/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: { 50:'#f6f7f9',100:'#eceef2',200:'#d5dae2',300:'#b1bac9',400:'#8593ab',500:'#64748b',600:'#4b5a70',700:'#3d4a5c',800:'#2b3542',900:'#1b2230',950:'#0f141d' },
        accent: { 50:'#eef4ff',100:'#dfe9ff',200:'#c5d6ff',300:'#a1bcff',400:'#7b98ff',500:'#5b73fc',600:'#4550f0',700:'#3a3ede',800:'#3234b8',900:'#2d3293' },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
    },
  },
  plugins: [],
}
