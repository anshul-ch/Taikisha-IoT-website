<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import HeroSection from '@/components/sections/HeroSection.vue';
import ApproachObserverBand from '@/components/sections/ApproachObserverBand.vue';
import ProductsStage from '@/components/sections/ProductsStage.vue';
import ResearchStage from '@/components/sections/ResearchStage.vue';
// import DeliverySection from '@/components/sections/DeliverySection.vue';
import ModularArchitecture from '@/components/sections/ModularArchitecture.vue';
import ConnectSection from '@/components/sections/ConnectSection.vue';
import { useSectionChoreography } from '@/composables/useSectionChoreography';

const homeRootRef = ref<HTMLElement | null>(null);
useSectionChoreography(homeRootRef);

let initTimer: number | null = null;
let resizeTimer: number | null = null;

function scheduleRefresh(): void {
  if (resizeTimer !== null) window.clearTimeout(resizeTimer);
  resizeTimer = window.setTimeout(() => {
    ScrollTrigger.refresh();
  }, 180);
}

onMounted(() => {
  initTimer = window.setTimeout(() => {
    ScrollTrigger.refresh();
  }, 150);

  if (typeof document !== 'undefined' && 'fonts' in document) {
    void document.fonts.ready.then(() => {
      ScrollTrigger.refresh();
    });
  }

  window.addEventListener('resize', scheduleRefresh, { passive: true });
  window.addEventListener('orientationchange', scheduleRefresh, { passive: true });
});

onUnmounted(() => {
  if (initTimer !== null) window.clearTimeout(initTimer);
  if (resizeTimer !== null) window.clearTimeout(resizeTimer);
  window.removeEventListener('resize', scheduleRefresh);
  window.removeEventListener('orientationchange', scheduleRefresh);
});
</script>

<template>
  <div ref="homeRootRef" class="relative bg-[#0B111E]">
    <HeroSection />
    <ApproachObserverBand />
    <ProductsStage />
    <ResearchStage />
    <!-- <DeliverySection /> -->
    <!-- Unobstructed 190vh Sticky Light Architectural Stage (~92vw x 82vh Expansion + CSS preserve-3d Layers) -->
    <ModularArchitecture />
    <ConnectSection />
  </div>
</template>
