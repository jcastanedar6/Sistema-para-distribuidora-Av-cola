/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          red:    '#CC0000',
          yellow: '#FFD700',
        },
      },
    },
  },
  plugins: [],
}
