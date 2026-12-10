import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        taikisha: {
          blue: '#2678C5',
          hover: '#1D62A3',
          cyan: '#0EA5E9',
          tint: '#EBF4FC',
        },
        surface: {
          white: '#FFFFFF',
          canvas: '#F4F7FB',
          light: '#EEF3F9',
          subtle: '#F8FAFC',
        },
        ink: {
          primary: '#0F172A',
          secondary: '#334155',
          body: '#475569',
          muted: '#64748B',
        },
        hairline: '#E2E8F0',
      },
      fontFamily: {
        display: ['"Space Grotesk"', '"Plus Jakarta Sans"', 'system-ui', '-apple-system', 'sans-serif'],
        sans: ['"Plus Jakarta Sans"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        hairline: '0 1px 2px rgba(15, 23, 42, 0.05)',
        card: '0 14px 36px -18px rgba(15, 23, 42, 0.12)',
        elevated: '0 24px 56px -20px rgba(15, 23, 42, 0.18)',
      },
    },
  },
  plugins: [],
};

export default config;
