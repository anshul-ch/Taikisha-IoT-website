<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import ModularArchitecture3D from '@/components/visuals/ModularArchitecture3D.vue';

const sectionRef = ref<HTMLElement | null>(null);
const revealed = ref(false);
let observer: IntersectionObserver | null = null;

const TIMELINE_STEPS = [
  {
    step: '01',
    title: 'Research & Prototype',
    summary:
      'Hardware-in-the-loop validation of PLC telemetry, optical QA setups, spatial twins, and edge motion controllers.',
    deliverable: 'Bench-Verified PoC',
  },
  {
    step: '02',
    title: 'In-House Engineering',
    summary:
      'Production architecture built end-to-end by Taikisha India engineers with full code ownership and factory protocol drivers.',
    deliverable: 'Hardened Software Build',
  },
  {
    step: '03',
    title: 'On-Premise Deployment',
    summary:
      'Zero-downtime commissioning directly inside isolated plant LANs with local GPU/edge appliances and operator handoff.',
    deliverable: 'Commissioned Plant Stack',
  },
  {
    step: '04',
    title: 'Scale & Support',
    summary:
      'Multi-line and multi-plant replication backed by continuous monitoring, model updates, and lifecycle engineering SLA.',
    deliverable: 'Global Multi-Plant Scale',
  },
];

function handleStripPointer(e: MouseEvent): void {
  const el = e.currentTarget as HTMLElement | null;
  if (!el) return;
  const rect = el.getBoundingClientRect();
  el.style.setProperty('--spot-x', `${e.clientX - rect.left}px`);
  el.style.setProperty('--spot-y', `${e.clientY - rect.top}px`);
}

onMounted(() => {
  if (!sectionRef.value || typeof IntersectionObserver === 'undefined') {
    revealed.value = true;
    return;
  }
  observer = new IntersectionObserver(
    (entries) => {
      if (entries[0]?.isIntersecting) {
        revealed.value = true;
        observer?.disconnect();
      }
    },
    { threshold: 0.08 },
  );
  observer.observe(sectionRef.value);
});

onUnmounted(() => {
  observer?.disconnect();
});
</script>

<template>
  <!-- Band 5: Deep Executive Navy (#061326) Architectural Delivery Strips + 3D Modular Architecture -->
  <section
    id="delivery"
    ref="sectionRef"
    class="scroll-mt-24 relative bg-[#061326] text-[#F8FAFC] border-b border-slate-800 overflow-hidden"
  >
    <!-- Top Half: Centered Delivery Lifecycle Heading + Soft-Rounded 4-Stage Cards -->
    <div class="taikisha-container py-24 md:py-28 border-b border-slate-800/90">
      <div
        class="max-w-3xl mx-auto text-center space-y-3"
        :class="{ 'is-visible': revealed }"
      >
        <p class="font-mono text-xs font-medium uppercase tracking-[0.16em] text-[#38BDF8]">
          Delivery Lifecycle
        </p>
        <h2
          class="font-display text-3xl/[1.18] sm:text-4xl/[1.18] lg:text-[2.75rem]/[1.18] font-bold text-[#F8FAFC] reveal-block"
          :class="{ 'is-visible': revealed }"
        >
          From Lab Prototype to <span class="text-[#38BDF8]">Live Plant Rollout</span>
        </h2>
        <p
          class="text-base/[1.6] text-[#94A3B8] reveal-block"
          :class="{ 'is-visible': revealed }"
          style="transition-delay: 60ms;"
        >
          A disciplined four-stage engineering cadence engineered for zero-downtime commissioning across international manufacturing facilities.
        </p>
      </div>

      <!-- Animated Taikisha Blue Progress Rail -->
      <div class="mt-12 mb-8 h-[2px] rounded-full w-full bg-slate-800 overflow-hidden" aria-hidden="true">
        <div
          class="draw-rule h-full w-full bg-gradient-to-r from-[#2678C5] via-[#38BDF8] to-[#2678C5]"
          :class="{ 'is-visible': revealed }"
        />
      </div>

      <!-- 4 Cohesive Deep-Navy Soft-Rounded Stage Cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <article
          v-for="(item, idx) in TIMELINE_STEPS"
          :key="item.step"
          class="arch-strip-dark p-6 md:p-7 flex flex-col justify-between reveal-block"
          :class="{ 'is-visible': revealed }"
          :style="{ transitionDelay: `${(idx + 1) * 60}ms` }"
          @mousemove="handleStripPointer"
        >
          <div class="relative z-10">
            <div class="flex items-center justify-between gap-3 font-mono">
              <span class="w-9 h-9 rounded-full bg-[#38BDF8]/15 text-[#38BDF8] text-xs font-semibold flex items-center justify-center tabular-nums">
                {{ item.step }}
              </span>
              <span class="text-[10.5px] uppercase tracking-[0.14em] text-[#94A3B8]">
                Stage {{ item.step }}
              </span>
            </div>

            <h3 class="mt-5 font-display text-lg/[1.18] font-bold text-[#F8FAFC]">
              {{ item.title }}
            </h3>

            <p class="mt-2.5 text-sm/[1.6] text-[#94A3B8]">
              {{ item.summary }}
            </p>
          </div>

          <div class="relative z-10 mt-6 pt-4 border-t border-slate-800 font-mono text-[11px] flex items-center justify-between gap-2">
            <span class="uppercase tracking-wider text-slate-500">Output</span>
            <span class="font-medium text-[#38BDF8] text-right">{{ item.deliverable }}</span>
          </div>
        </article>
      </div>
    </div>

    <!-- Bottom Half: Interactive 2D/SVG Modular Architecture Flow Diagram -->
    <div id="architecture" class="scroll-mt-24 taikisha-container py-24 md:py-28">
      <ModularArchitecture3D />
    </div>
  </section>
</template>
