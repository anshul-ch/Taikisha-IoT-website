<script setup lang="ts">
import { onBeforeMount, onMounted, onUnmounted, provide, ref } from 'vue';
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
  forceScrollToTopImmediate,
  initLenisScroll,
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

const handleBeforeLeaveReset = (): void => {
  if ('scrollRestoration' in window.history) {
    window.history.scrollRestoration = 'manual';
  }
  window.scrollTo(0, 0);
};

const handlePageShow = (event: PageTransitionEvent): void => {
  if (event.persisted) {
    forceScrollToTopImmediate();
    ScrollTrigger.refresh();
  }
};

onBeforeMount(() => {
  if (typeof window !== 'undefined') {
    if ('scrollRestoration' in window.history) {
      window.history.scrollRestoration = 'manual';
    }
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' as ScrollBehavior });
  }
});

onMounted(() => {
  forceScrollToTopImmediate();
  initLenisScroll();
  // Ensure Lenis starts at 0 before running ScrollTrigger.refresh()
  forceScrollToTopImmediate();
  ScrollTrigger.refresh();
  void loadSiteContent();

  window.addEventListener('resize', syncLenisWithViewport, { passive: true });
  window.addEventListener('orientationchange', syncLenisWithViewport, { passive: true });
  window.addEventListener('pagehide', handleBeforeLeaveReset);
  window.addEventListener('beforeunload', handleBeforeLeaveReset);
  window.addEventListener('pageshow', handlePageShow);

  if (typeof document !== 'undefined' && document.fonts?.ready) {
    void document.fonts.ready.then(() => {
      ScrollTrigger.refresh();
    });
  }
});

onUnmounted(() => {
  window.removeEventListener('resize', syncLenisWithViewport);
  window.removeEventListener('orientationchange', syncLenisWithViewport);
  window.removeEventListener('pagehide', handleBeforeLeaveReset);
  window.removeEventListener('beforeunload', handleBeforeLeaveReset);
  window.removeEventListener('pageshow', handlePageShow);
  destroyLenisScroll();
  if (toastTimer !== null) {
    window.clearTimeout(toastTimer);
  }
});
</script>

<template>
  <div class="relative min-h-[100svh] flex flex-col bg-white text-[#0F172A] overflow-x-clip">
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
