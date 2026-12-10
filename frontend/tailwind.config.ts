import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        taikisha: {
          blue: '#2678C5',
          hover: '#1D62A3',
          cyan: '#38BDF8',
          tint: '#EBF4FC',
        },
        carbon: {
          canvas: '#09090B',
          card: '#121215',
          primary: '#FAFAFA',
          secondary: '#A1A1AA',
        },
        apple: {
          white: '#FFFFFF',
          surface: '#F5F5F7',
          primary: '#1D1D1F',
          secondary: '#6E6E73',
        },
        surface: {
          white: '#FFFFFF',
          canvas: '#F5F5F7',
          light: '#F5F5F7',
          subtle: '#FAFAFA',
        },
        ink: {
          primary: '#1D1D1F',
          secondary: '#6E6E73',
          body: '#6E6E73',
          muted: '#86868B',
        },
        hairline: 'rgba(0, 0, 0, 0.07)',
      },
      fontFamily: {
        display: ['"Space Grotesk"', '"Plus Jakarta Sans"', 'system-ui', '-apple-system', 'sans-serif'],
        sans: ['"Plus Jakarta Sans"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      },
      boxShadow: {
        hairline: '0 1px 2px rgba(0, 0, 0, 0.05)',
        card: '0 14px 36px -18px rgba(0, 0, 0, 0.1)',
        elevated: '0 24px 56px -20px rgba(0, 0, 0, 0.16)',
      },
    },
  },
  plugins: [],
};

export default config;
