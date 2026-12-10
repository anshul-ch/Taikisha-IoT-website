<script setup lang="ts">
import { onMounted, onUnmounted, provide, ref } from 'vue';
import { RouterView } from 'vue-router';
import AppHeader from '@/components/layout/AppHeader.vue';
import AppFooter from '@/components/layout/AppFooter.vue';
import ScrollRuler from '@/components/layout/ScrollRuler.vue';
import SubtleBackgroundCanvas from '@/components/ambient/SubtleBackgroundCanvas.vue';
import ErrorBoundary from '@/components/common/ErrorBoundary.vue';
import ToastNotice, { type ToastPayload } from '@/components/common/ToastNotice.vue';
import {
  destroyLenisScroll,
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

onMounted(() => {
  initLenisScroll();
  window.addEventListener('resize', syncLenisWithViewport, { passive: true });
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

    <!-- Subtle Ambient Cursor-Reactive IoT Micro-Field Behind Light Sections -->
    <SubtleBackgroundCanvas />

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
