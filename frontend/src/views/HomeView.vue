<script setup lang="ts">
import { onMounted } from 'vue';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import HeroSection from '@/components/sections/HeroSection.vue';
import ManifestoBand from '@/components/sections/ManifestoBand.vue';
import OverviewSection from '@/components/sections/OverviewSection.vue';
import ProductsStage from '@/components/sections/ProductsStage.vue';
import ResearchStage from '@/components/sections/ResearchStage.vue';
// import DeliverySection from '@/components/sections/DeliverySection.vue';
import ModularArchitecture3D from '@/components/visuals/ModularArchitecture3D.vue';
import ConnectSection from '@/components/sections/ConnectSection.vue';

onMounted(() => {
  window.setTimeout(() => {
    ScrollTrigger.refresh();
  }, 150);
});
</script>

<template>
  <div>
    <div class="relative z-20">
      <HeroSection />
    </div>
    <ManifestoBand />
    <OverviewSection />
    <ProductsStage />
    <ResearchStage />
    <!-- <DeliverySection /> -->
    <!-- Clean Light Architectural Theme (#F4F7FB) for Modular Architecture -->
    <section
      id="architecture"
      class="scroll-mt-20 relative bg-[#F4F7FB] text-[#0F172A] border-y border-[#DCE4EE] py-20 md:py-28"
      aria-label="Taikisha India Modular Architecture"
    >
      <div class="taikisha-container relative z-10">
        <ModularArchitecture3D />
      </div>
    </section>
    <ConnectSection />
  </div>
</template>
