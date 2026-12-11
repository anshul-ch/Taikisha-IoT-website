import { createApp } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

// 100% Self-Hosted Global Corporate-Tech Typography (Zero External CDNs)
import '@fontsource/space-grotesk/400.css';
import '@fontsource/space-grotesk/500.css';
import '@fontsource/space-grotesk/600.css';
import '@fontsource/space-grotesk/700.css';
import '@fontsource/plus-jakarta-sans/400.css';
import '@fontsource/plus-jakarta-sans/500.css';
import '@fontsource/plus-jakarta-sans/600.css';
import '@fontsource/plus-jakarta-sans/700.css';
import '@fontsource/plus-jakarta-sans/800.css';

import './assets/main.css';
import App from './App.vue';
import router from './router';

gsap.registerPlugin(ScrollTrigger);
ScrollTrigger.config({ ignoreMobileResize: true });

if (typeof window !== 'undefined') {
  if ('scrollRestoration' in window.history) {
    window.history.scrollRestoration = 'manual';
  }
  // Never auto-scroll to a stale section #hash fragment on full page reload
  if (window.location.hash && !window.location.hash.startsWith('#/')) {
    window.history.replaceState(
      null,
      '',
      `${window.location.pathname}${window.location.search}`,
    );
  }
  window.scrollTo({ top: 0, left: 0, behavior: 'instant' as ScrollBehavior });
}

const app = createApp(App);

app.config.errorHandler = (err, _instance, info) => {
  if (import.meta.env.DEV) {
    console.error('[Taikisha IoT UI Error]', info, err);
  }
};

app.use(router);
app.mount('#app');
