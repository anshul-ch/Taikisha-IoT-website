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
    <!-- Unobstructed 190vh Sticky Light Architectural Stage (~92vw x 82vh Expansion + CSS preserve-3d Layers) -->
    <ModularArchitecture />
    <ConnectSection />
  </div>
</template>
