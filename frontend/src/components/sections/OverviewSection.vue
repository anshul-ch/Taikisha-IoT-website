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
  { text: OVERVIEW_CONTENT.headlinePrimary, class: 'text-[#1D1D1F]' },
  { text: OVERVIEW_CONTENT.headlineAccent, class: 'text-[#2678C5]' },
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
  <!-- Apple Light (#F5F5F7) Band with Asymmetric 12-Col Split + Mixed-Span Carbon/White Bento -->
  <section
    id="overview"
    ref="sectionRef"
    class="scroll-mt-20 relative py-24 md:py-32 bg-[#F5F5F7] overflow-hidden border-b border-black/[0.07]"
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

          <p data-choreo="lead" class="text-fluid-lead text-[#6E6E73]">
            {{ OVERVIEW_CONTENT.subcopy }}
          </p>

          <div
            data-choreo="item"
            class="pt-2 grid grid-cols-3 gap-3 border-t border-black/[0.07]"
          >
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#1D1D1F] tabular-nums">100%</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#6E6E73]">
                In-House Code
              </p>
            </div>
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#2678C5] tabular-nums">5</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#6E6E73]">
                IoT &amp; R&amp;D Pillars
              </p>
            </div>
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#1D1D1F] tabular-nums">Air-Gap</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#6E6E73]">
                Plant LAN Ready
              </p>
            </div>
          </div>
        </div>

        <!-- Right 7 Cols: Mixed-Span Bento Grid (Carbon #121215 Anchor + Pure White Secondary Cards) -->
        <div class="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-5">
          <article
            data-choreo="item"
            class="sm:col-span-2 relative rounded-2xl p-7 sm:p-8 bg-[#121215] text-[#FAFAFA] border border-white/[0.08] shadow-[0_24px_54px_-24px_rgba(0,0,0,0.45)] overflow-hidden group"
            @mousemove="handleStripPointer"
          >
            <div
              class="pointer-events-none absolute -right-16 -top-16 w-64 h-64 rounded-full opacity-25 blur-3xl"
              style="background: radial-gradient(circle, #2678C5 0%, transparent 70%);"
              aria-hidden="true"
            />

            <div class="relative z-10 flex flex-col sm:flex-row sm:items-start justify-between gap-6">
              <div class="space-y-4 max-w-xl">
                <div class="flex items-center gap-3">
                  <span
                    class="w-12 h-12 rounded-xl bg-[#2678C5]/15 border border-[#2678C5]/35 text-[#2678C5] flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-105"
                    aria-hidden="true"
                  >
                    <TechIcon :name="flagshipPillar.icon" size-class="w-5 h-5" />
                  </span>
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#A1A1AA]">
                    {{ flagshipPillar.index }} · {{ flagshipPillar.tag }}
                  </span>
                </div>

                <h3 class="font-display text-2xl sm:text-[1.7rem] font-bold text-[#FAFAFA] leading-tight">
                  {{ flagshipPillar.title }}
                </h3>

                <p class="text-sm sm:text-base leading-relaxed text-[#A1A1AA]">
                  {{ flagshipPillar.description }}
                </p>
              </div>

              <div class="flex sm:flex-col flex-wrap gap-2 shrink-0 sm:pt-1">
                <span class="rounded-lg bg-white/[0.05] border border-white/[0.08] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#FAFAFA]">
                  PLC / OPC-UA Core
                </span>
                <span class="rounded-lg bg-white/[0.05] border border-white/[0.08] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#FAFAFA]">
                  On-Premise AI Studio
                </span>
                <span class="rounded-lg bg-white/[0.05] border border-white/[0.08] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#FAFAFA]">
                  XR &amp; Robotics R&amp;D
                </span>
              </div>
            </div>
          </article>

          <article
            v-for="(pillar, idx) in secondaryPillars"
            :key="pillar.index"
            data-choreo="item"
            class="arch-strip relative rounded-2xl p-6 sm:p-7 bg-white border border-black/[0.07] flex flex-col justify-between gap-6 group shadow-[0_12px_30px_-20px_rgba(0,0,0,0.08)]"
            @mousemove="handleStripPointer"
          >
            <div class="relative z-10 space-y-4">
              <div class="flex items-center justify-between gap-3">
                <span
                  class="w-11 h-11 rounded-xl bg-[#F5F5F7] border border-black/[0.07] text-[#2678C5] flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-105"
                  aria-hidden="true"
                >
                  <TechIcon :name="pillar.icon" size-class="w-5 h-5" />
                </span>
                <span class="font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
                  {{ pillar.index }} · {{ pillar.tag }}
                </span>
              </div>

              <h3 class="font-display text-xl font-bold text-[#1D1D1F] group-hover:text-[#2678C5] transition-colors">
                {{ pillar.title }}
              </h3>

              <p class="text-sm leading-relaxed text-[#6E6E73]">
                {{ pillar.description }}
              </p>
            </div>

            <div class="relative z-10 pt-3 border-t border-black/[0.07] flex items-center justify-between font-mono text-[10.5px] font-semibold text-[#6E6E73]">
              <span>{{ SECONDARY_METRICS[idx] }}</span>
              <span class="text-[#2678C5]" aria-hidden="true">●</span>
            </div>
          </article>
        </div>
      </div>
    </div>
  </section>
</template>
