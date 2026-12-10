<script setup lang="ts">
import { ref } from 'vue';
import XRStage from '@/components/sections/XRStage.vue';
import IMotionStage from '@/components/sections/IMotionStage.vue';
import { useTextChoreography } from '@/composables/useTextChoreography';

const researchHeaderRef = ref<HTMLElement | null>(null);
useTextChoreography(researchHeaderRef);
</script>

<template>
  <!-- Deep Dark Architectural Stage (#0B1120 / #111827) Unifying XR & i-Motion -->
  <section
    id="research"
    class="scroll-mt-20 relative z-20 bg-[#0B1120] text-[#F8FAFC]"
    aria-label="Taikisha India Research Initiatives"
  >
    <!-- Asymmetric 12-Col Editorial Research Header -->
    <div
      ref="researchHeaderRef"
      class="taikisha-container relative z-10 pt-20 md:pt-28 pb-6"
    >
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-12 items-end border-b border-white/[0.08] pb-8">
        <div class="lg:col-span-7 space-y-3.5">
          <p data-choreo="kicker" class="section-kicker-dark">
            OUR RESEARCH
          </p>
          <h2 class="font-display text-fluid-h2 font-bold text-white">
            <span data-choreo="headline-primary" class="block">Applied R&amp;D for Safer,</span>
            <span data-choreo="headline-accent" class="block text-[#38BDF8] mt-1">More Precise Plants</span>
          </h2>
        </div>

        <div class="lg:col-span-5 lg:pb-1">
          <p data-choreo="lead" class="text-fluid-lead text-[#94A3B8]">
            From full-scale spatial digital twins to real-time embedded robotic control prototypes
            engineered for live manufacturing floors.
          </p>
        </div>
      </div>
    </div>

    <!-- PART 1: XR (Extended Reality) — Borderless Sticky Clip-Path Fullscreen Expansion -->
    <XRStage />

    <!-- PART 2: i-Motion — Dedicated Sticky Stage Below XR with Harmonized Dark Studio 3D Scene -->
    <IMotionStage />
  </section>
</template>
