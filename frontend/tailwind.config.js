/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        hud: {
          main: '#0F1115',
          primary: '#15181A',
          secondary: '#1D2126',
          component: '#2C3239',
          border: '#3A434D',
          borderAlt: '#4F5964',
          highlight: '#627383',
          highlightMuted: '#8C939C',
          text: '#E8F0F5',
          ice: '#BFD5E8',
          steel: '#5B84B1',
          gold: '#C69C53',
          green: '#4F9A76',
          red: '#B85C5C',
        },
      },
      fontFamily: {
        sans: ['"Inter"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        hud: '0 8px 32px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(191, 213, 232, 0.06)',
        panel: '0 4px 18px rgba(0, 0, 0, 0.35)',
      },
    },
  },
  plugins: [],
}
