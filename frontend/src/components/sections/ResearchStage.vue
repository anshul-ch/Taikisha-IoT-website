<script setup lang="ts">
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import XRStage from '@/components/sections/XRStage.vue';
import IMotionStage from '@/components/sections/IMotionStage.vue';

const researchHeadlineLines: RevealLineSpec[] = [
  { text: 'Applied R&D for Safer,', class: 'text-[#E2E8F0]' },
  { text: 'More Precise Plants.', class: 'text-[#FFFFFF]' },
];
</script>

<template>
  <!-- Executive Graphite Dark (#0B111E) Research Header + Unobstructed Sticky XR & Physical AI Tracks -->
  <section
    id="research"
    class="scroll-mt-20 relative z-[40] bg-[#0B111E] border-t border-white/[0.10] text-[#FFFFFF]"
    aria-label="Taikisha India Research Initiatives"
  >
    <div
      id="research-head"
      data-unified-section="true"
      class="bg-[#0B111E] taikisha-container relative z-10 py-10 md:py-24 pb-6 md:pb-10"
    >
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-12 items-end border-b border-white/[0.12] pb-8">
        <div data-anim="heading" class="lg:col-span-7 space-y-3.5">
          <p class="section-kicker-dark">
            OUR RESEARCH
          </p>
          <RevealText
            tag="h2"
            managed
            :lines="researchHeadlineLines"
            class="font-display text-fluid-h2 font-bold"
          />
        </div>

        <div data-anim="desc" class="lg:col-span-5 lg:pb-1">
          <p class="text-fluid-lead text-[#E2E8F0]">
            From full-scale spatial digital twins to real-time embedded robotic control prototypes
            engineered for live manufacturing floors.
          </p>
        </div>
      </div>
    </div>

    <!-- PART 1: XR (Extended Reality) — Meta Quest-Styled Binocular Dual-Lens Expansion (210vh) -->
    <XRStage />

    <!-- PART 2: Physical AI — Dedicated Light #FFFFFF Sticky Stage -->
    <IMotionStage />
  </section>
</template>
