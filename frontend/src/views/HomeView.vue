<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import HeroSection from '@/components/sections/HeroSection.vue';
import ApproachObserverBand from '@/components/sections/ApproachObserverBand.vue';
import ProductsStage from '@/components/sections/ProductsStage.vue';
import ResearchStage from '@/components/sections/ResearchStage.vue';
// import DeliverySection from '@/components/sections/DeliverySection.vue';
import ModularArchitecture3D from '@/components/visuals/ModularArchitecture3D.vue';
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
    <!-- Crisp Cool-Ice Light Surface (#F4F7FB) Layered Curtain for Interactive 3D Modular Architecture -->
    <section
      id="architecture"
      data-curtain-section="architecture"
      class="scroll-mt-20 relative z-[50] -mt-6 bg-[#F4F7FB] text-[#0F172A] border-t border-[#E2E8F0] shadow-[0_-24px_60px_-20px_rgba(15,23,42,0.18)] py-20 md:py-28"
      aria-label="Taikisha India Modular Architecture"
    >
      <div data-recede-layer class="will-change-transform">
        <div data-focus-wipe class="taikisha-container relative z-10">
          <ModularArchitecture3D />
        </div>
      </div>
    </section>
    <ConnectSection />
  </div>
</template>
