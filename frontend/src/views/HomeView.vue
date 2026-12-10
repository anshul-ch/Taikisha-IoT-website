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
  <div ref="homeRootRef">
    <div class="relative z-20">
      <HeroSection />
    </div>
    <ApproachObserverBand />
    <ProductsStage />
    <ResearchStage />
    <!-- <DeliverySection /> -->
    <!-- Crisp Cool-Ice Light Surface (#F4F7FB) for Interactive 3D Modular Architecture -->
    <section
      id="architecture"
      class="scroll-mt-20 relative bg-[#F4F7FB] text-[#0F172A] border-y border-[#E2E8F0] py-20 md:py-28"
      aria-label="Taikisha India Modular Architecture"
    >
      <div data-section-reveal class="taikisha-container relative z-10">
        <ModularArchitecture3D />
      </div>
    </section>
    <ConnectSection />
  </div>
</template>
