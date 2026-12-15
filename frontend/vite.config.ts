import { copyFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath, URL } from 'node:url';
import { defineConfig, loadEnv, type Plugin } from 'vite';
import vue from '@vitejs/plugin-vue';

function copyIndexTo404Plugin(): Plugin {
  let outDir = 'dist';
  return {
    name: 'copy-index-to-404',
    configResolved(config) {
      outDir = config.build.outDir;
    },
    closeBundle() {
      const indexHtml = resolve(process.cwd(), outDir, 'index.html');
      const fallback404 = resolve(process.cwd(), outDir, '404.html');
      if (existsSync(indexHtml)) {
        copyFileSync(indexHtml, fallback404);
      }
    },
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const basePath = process.env.VITE_BASE_PATH || env.VITE_BASE_PATH || '/';
  const hmrClientPort = Number(process.env.VITE_HMR_CLIENT_PORT || env.VITE_HMR_CLIENT_PORT || 5180);

  return {
    base: basePath,
    plugins: [vue(), copyIndexTo404Plugin()],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    // Bound to internal loopback 5181; Caddy terminates HTTPS on https://localhost:5180 & https://localhost
    server: {
      host: '127.0.0.1',
      port: 5181,
      strictPort: true,
      hmr: {
        host: 'localhost',
        protocol: 'wss',
        clientPort: hmrClientPort,
      },
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8001',
          changeOrigin: true,
        },
      },
    },
    preview: {
      host: '127.0.0.1',
      port: 5181,
      strictPort: true,
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8001',
          changeOrigin: true,
        },
      },
    },
    build: {
      target: 'es2020',
      sourcemap: false,
      chunkSizeWarningLimit: 700,
      rollupOptions: {
        output: {
          manualChunks(id: string) {
            if (id.includes('node_modules/three')) {
              return 'three';
            }
            if (id.includes('node_modules/gsap')) {
              return 'gsap';
            }
            if (
              id.includes('node_modules/vue') ||
              id.includes('node_modules/@vue') ||
              id.includes('node_modules/vue-router') ||
              id.includes('node_modules/lenis')
            ) {
              return 'vue-vendor';
            }
            return undefined;
          },
        },
      },
    },
  };
});
