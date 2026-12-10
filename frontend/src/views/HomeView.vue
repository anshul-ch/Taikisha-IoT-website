<script setup lang="ts">
import { onMounted, ref } from 'vue';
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

onMounted(() => {
  window.setTimeout(() => {
    ScrollTrigger.refresh();
  }, 150);
});
</script>

<template>
  <div ref="homeRootRef" class="relative bg-[#0B111E]">
    <HeroSection />
    <ApproachObserverBand />
    <ProductsStage />
    <ResearchStage />
    <!-- <DeliverySection /> -->
    <!-- Crisp Cool-Ice Light Surface (#F4F7FB) — Clean Lower-Page Flow (Zero Curtain Overlap) -->
    <section
      id="architecture"
      data-lower-section="architecture"
      class="scroll-mt-20 relative z-[20] bg-[#F4F7FB] py-20 md:py-28 text-[#0F172A]"
      aria-label="Taikisha India Modular Architecture"
    >
      <div
        data-hairline-draw
        class="absolute top-0 inset-x-0 h-px bg-[#E2E8F0] origin-left"
        aria-hidden="true"
      />
      <div class="taikisha-container relative z-10">
        <ModularArchitecture />
      </div>
    </section>
    <ConnectSection />
  </div>
</template>
