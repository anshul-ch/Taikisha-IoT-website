<script setup lang="ts">
import { ref } from 'vue';
import ModuleWatermarkIcons from '@/components/ambient/ModuleWatermarkIcons.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import { OVERVIEW_CONTENT } from '@/data/siteContent';
import { useTextChoreography } from '@/composables/useTextChoreography';

const sectionRef = ref<HTMLElement | null>(null);
useTextChoreography(sectionRef);

const headlineLines: RevealLineSpec[] = [
  { text: OVERVIEW_CONTENT.headlinePrimary, class: 'text-[#64748B]' },
  { text: OVERVIEW_CONTENT.headlineAccent, class: 'text-[#0F172A]' },
];

const flagshipPillar = OVERVIEW_CONTENT.pillars[0];
const secondaryPillars = OVERVIEW_CONTENT.pillars.slice(1);

const SECONDARY_METRICS = ['ZERO CLOUD EXFILTRATION', 'STANDALONE → INTEGRATED'] as const;

function handleStripPointer(e: MouseEvent): void {
  const el = e.currentTarget as HTMLElement | null;
  if (!el) return;
  const rect = el.getBoundingClientRect();
  el.style.setProperty('--spot-x', `${e.clientX - rect.left}px`);
  el.style.setProperty('--spot-y', `${e.clientY - rect.top}px`);
}
</script>

<template>
  <!-- Crisp MNC Light (#FFFFFF) Overview Band with Sticky Editorial Split + Executive Graphite Anchor Card -->
  <section
    id="overview"
    ref="sectionRef"
    class="scroll-mt-20 relative py-24 md:py-32 bg-white overflow-x-clip border-b border-[#E2E8F0]"
  >
    <ModuleWatermarkIcons variant="overview" accent="#2678C5" />

    <div class="taikisha-container relative z-10">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 xl:gap-16 items-start">
        <!-- Left 5 Cols: Sticky Editorial Narrative & Engineering Proof Strip -->
        <div class="lg:col-span-5 lg:sticky lg:top-28 space-y-6">
          <p data-choreo="kicker" class="section-kicker">
            {{ OVERVIEW_CONTENT.eyebrow }}
          </p>

          <RevealText
            tag="h2"
            :lines="headlineLines"
            class="font-display text-fluid-h2 font-bold"
          />

          <p data-choreo="lead" class="text-fluid-lead text-[#475569]">
            {{ OVERVIEW_CONTENT.subcopy }}
          </p>

          <div
            data-choreo="item"
            class="pt-2 grid grid-cols-3 gap-3 border-t border-[#E2E8F0]"
          >
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#0F172A] tabular-nums">100%</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#475569]">
                In-House Code
              </p>
            </div>
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#2678C5] tabular-nums">05</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#475569]">
                IoT &amp; R&amp;D Pillars
              </p>
            </div>
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#0F172A] tabular-nums">Air-Gap</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#475569]">
                Plant LAN Ready
              </p>
            </div>
          </div>
        </div>

        <!-- Right 7 Cols: Mixed-Span Bento Grid (Executive Graphite #0B111E Anchor + Cool-Ice #F4F7FB Secondary Cards) -->
        <div class="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-5">
          <article
            data-choreo="item"
            class="sm:col-span-2 relative rounded-2xl p-7 sm:p-8 bg-[#0B111E] text-[#F8FAFC] border border-white/[0.10] shadow-[0_24px_54px_-24px_rgba(11,17,30,0.52)] overflow-hidden group"
            @mousemove="handleStripPointer"
          >
            <div
              class="pointer-events-none absolute -right-16 -top-16 w-64 h-64 rounded-full opacity-25 blur-3xl"
              style="background: radial-gradient(circle, #38BDF8 0%, #2678C5 45%, transparent 72%);"
              aria-hidden="true"
            />

            <div class="relative z-10 flex flex-col sm:flex-row sm:items-start justify-between gap-6">
              <div class="space-y-4 max-w-xl">
                <div class="flex items-center gap-3">
                  <span
                    class="w-12 h-12 rounded-xl bg-[#2678C5]/18 border border-[#38BDF8]/30 text-[#38BDF8] flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-105"
                    aria-hidden="true"
                  >
                    <TechIcon :name="flagshipPillar.icon" size-class="w-5 h-5" />
                  </span>
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#94A3B8]">
                    {{ flagshipPillar.index }} · {{ flagshipPillar.tag }}
                  </span>
                </div>

                <h3 class="font-display text-2xl sm:text-[1.7rem] font-bold text-[#F8FAFC] leading-tight">
                  {{ flagshipPillar.title }}
                </h3>

                <p class="text-sm sm:text-base leading-relaxed text-[#94A3B8]">
                  {{ flagshipPillar.description }}
                </p>
              </div>

              <div class="flex sm:flex-col flex-wrap gap-2 shrink-0 sm:pt-1">
                <span class="rounded-lg bg-[#101827] border border-white/[0.10] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#F8FAFC]">
                  PLC / OPC-UA Core
                </span>
                <span class="rounded-lg bg-[#101827] border border-white/[0.10] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#F8FAFC]">
                  On-Premise AI Studio
                </span>
                <span class="rounded-lg bg-[#101827] border border-white/[0.10] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#F8FAFC]">
                  XR &amp; Robotics R&amp;D
                </span>
              </div>
            </div>
          </article>

          <article
            v-for="(pillar, idx) in secondaryPillars"
            :key="pillar.index"
            data-choreo="item"
            class="arch-strip relative rounded-2xl p-6 sm:p-7 bg-[#F4F7FB] border border-[#E2E8F0] flex flex-col justify-between gap-6 group shadow-[0_12px_30px_-20px_rgba(15,23,42,0.08)]"
            @mousemove="handleStripPointer"
          >
            <div class="relative z-10 space-y-4">
              <div class="flex items-center justify-between gap-3">
                <span
                  class="w-11 h-11 rounded-xl bg-white border border-[#E2E8F0] text-[#2678C5] flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-105"
                  aria-hidden="true"
                >
                  <TechIcon :name="pillar.icon" size-class="w-5 h-5" />
                </span>
                <span class="font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
                  {{ pillar.index }} · {{ pillar.tag }}
                </span>
              </div>

              <h3 class="font-display text-xl font-bold text-[#0F172A] group-hover:text-[#2678C5] transition-colors">
                {{ pillar.title }}
              </h3>

              <p class="text-sm leading-relaxed text-[#475569]">
                {{ pillar.description }}
              </p>
            </div>

            <div class="relative z-10 pt-3 border-t border-[#E2E8F0] flex items-center justify-between font-mono text-[10.5px] font-semibold text-[#475569]">
              <span>{{ SECONDARY_METRICS[idx] }}</span>
              <span class="text-[#2678C5]" aria-hidden="true">●</span>
            </div>
          </article>
        </div>
      </div>
    </div>
  </section>
</template>
