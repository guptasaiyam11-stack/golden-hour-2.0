/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        clinical: {
          950: '#042024',
          900: '#08333a',
          800: '#0e4a54',
          700: '#13616e',
        },
      },
    },
  },
  plugins: [],
};
