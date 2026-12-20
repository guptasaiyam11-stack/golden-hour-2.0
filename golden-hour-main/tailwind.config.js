/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: { 950: '#071020', 900: '#0b1830', 800: '#122447', 700: '#1b3564' },
      },
    },
  },
  plugins: [],
};
