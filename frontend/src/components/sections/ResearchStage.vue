<script setup lang="ts">
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import XRStage from '@/components/sections/XRStage.vue';
import IMotionStage from '@/components/sections/IMotionStage.vue';

const researchHeadlineLines: RevealLineSpec[] = [
  { text: 'Applied R&D for Safer,', class: 'text-[#FAFAFA]' },
  { text: 'More Precise Plants.', class: 'text-[#2678C5]' },
];
</script>

<template>
  <!-- Pure Neutral Carbon Dark (#09090B) Research Header + XR Stage Flowing into Apple White i-Motion Stage -->
  <section
    id="research"
    class="scroll-mt-20 relative z-20 bg-[#09090B] text-[#FAFAFA]"
    aria-label="Taikisha India Research Initiatives"
  >
    <!-- Asymmetric 12-Col Editorial Research Header on True Carbon #09090B -->
    <div class="taikisha-container relative z-10 pt-20 md:pt-28 pb-6">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-12 items-end border-b border-white/[0.08] pb-8">
        <div class="lg:col-span-7 space-y-3.5">
          <p class="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-[#2678C5]">
            OUR RESEARCH
          </p>
          <RevealText
            tag="h2"
            :lines="researchHeadlineLines"
            class="font-display text-fluid-h2 font-bold"
          />
        </div>

        <div class="lg:col-span-5 lg:pb-1">
          <p class="text-fluid-lead text-[#A1A1AA]">
            From full-scale spatial digital twins to real-time embedded robotic control prototypes
            engineered for live manufacturing floors.
          </p>
        </div>
      </div>
    </div>

    <!-- PART 1: XR (Extended Reality) — True Carbon #09090B 300vh GPU Clip-Path Fullscreen Expansion -->
    <XRStage />

    <!-- PART 2: i-Motion — Dedicated Apple White #FFFFFF 220vh Studio Split Stage Below XR -->
    <IMotionStage />
  </section>
</template>
