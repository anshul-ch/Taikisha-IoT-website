<script setup lang="ts">
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import XRStage from '@/components/sections/XRStage.vue';
import IMotionStage from '@/components/sections/IMotionStage.vue';

const researchHeadlineLines: RevealLineSpec[] = [
  { text: 'Applied R&D for Safer,', class: 'text-[#94A3B8]' },
  { text: 'More Precise Plants.', class: 'text-[#F8FAFC]' },
];
</script>

<template>
  <!-- Executive Graphite Dark (#0B111E) Research Header + XR Circular Portal Flowing into Layered White i-Motion Curtain -->
  <section
    id="research"
    class="scroll-mt-20 relative z-[40] -mt-6 bg-[#0B111E] text-[#F8FAFC] shadow-[0_-24px_60px_-20px_rgba(2,6,23,0.45)]"
    aria-label="Taikisha India Research Initiatives"
  >
    <div data-curtain-section="xr" class="relative z-[40] bg-[#0B111E]">
      <!-- Asymmetric 12-Col Editorial Research Header on Executive Graphite #0B111E -->
      <div id="research-head" data-focus-wipe class="taikisha-container relative z-10 pt-24 md:pt-28 pb-6">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-12 items-end border-b border-white/[0.10] pb-8">
          <div class="lg:col-span-7 space-y-3.5">
            <p class="section-kicker-dark">
              OUR RESEARCH
            </p>
            <RevealText
              tag="h2"
              :lines="researchHeadlineLines"
              class="font-display text-fluid-h2 font-bold"
            />
          </div>

          <div class="lg:col-span-5 lg:pb-1">
            <p class="text-fluid-lead text-[#94A3B8]">
              From full-scale spatial digital twins to real-time embedded robotic control prototypes
              engineered for live manufacturing floors.
            </p>
          </div>
        </div>
      </div>

      <!-- PART 1: XR (Extended Reality) — Executive Graphite #0B111E 300vh Circular Portal Fullscreen Expansion -->
      <XRStage />
    </div>

    <!-- PART 2: i-Motion — Dedicated Light #FFFFFF 220vh Specimen Stage Rising Cleanly Over XR -->
    <IMotionStage />
  </section>
</template>
