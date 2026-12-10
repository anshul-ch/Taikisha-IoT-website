<script setup lang="ts">
import { onMounted, onUnmounted, provide, ref } from 'vue';
import { RouterView } from 'vue-router';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import AppHeader from '@/components/layout/AppHeader.vue';
import AppFooter from '@/components/layout/AppFooter.vue';
import ScrollRuler from '@/components/layout/ScrollRuler.vue';
import ErrorBoundary from '@/components/common/ErrorBoundary.vue';
import ToastNotice, { type ToastPayload } from '@/components/common/ToastNotice.vue';
import { loadSiteContent } from '@/composables/useSiteContent';
import {
  destroyLenisScroll,
  initLenisScroll,
  scrollToTarget,
  syncLenisWithViewport,
} from '@/composables/useLenisScroll';

const activeToast = ref<ToastPayload | null>(null);
let toastTimer: number | null = null;

function showToast(payload: ToastPayload): void {
  activeToast.value = payload;
  if (toastTimer !== null) {
    window.clearTimeout(toastTimer);
  }
  toastTimer = window.setTimeout(() => {
    activeToast.value = null;
  }, 5500);
}

function dismissToast(): void {
  activeToast.value = null;
  if (toastTimer !== null) {
    window.clearTimeout(toastTimer);
    toastTimer = null;
  }
}

provide('showToast', showToast);

onMounted(() => {
  if ('scrollRestoration' in window.history) {
    window.history.scrollRestoration = 'manual';
  }
  window.scrollTo(0, 0);
  initLenisScroll();
  scrollToTarget(0, { offset: 0, immediate: true });
  void loadSiteContent();
  window.addEventListener('resize', syncLenisWithViewport, { passive: true });

  if (typeof document !== 'undefined' && document.fonts?.ready) {
    void document.fonts.ready.then(() => {
      ScrollTrigger.refresh();
    });
  }
});

onUnmounted(() => {
  window.removeEventListener('resize', syncLenisWithViewport);
  destroyLenisScroll();
  if (toastTimer !== null) {
    window.clearTimeout(toastTimer);
  }
});
</script>

<template>
  <div class="relative min-h-screen flex flex-col bg-white text-[#0F172A]">
    <a href="#main-content" class="skip-to-content">Skip to main content</a>

    <AppHeader />

    <!-- Right-Edge Vertical Scroll Ruler (xl+) -->
    <ScrollRuler />

    <main id="main-content" class="relative flex-1" tabindex="-1">
      <ErrorBoundary>
        <RouterView />
      </ErrorBoundary>
    </main>

    <AppFooter />

    <ToastNotice :toast="activeToast" @dismiss="dismissToast" />
  </div>
</template>
