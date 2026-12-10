<script setup lang="ts">
import { ref } from 'vue';
import ModuleWatermarkIcons from '@/components/ambient/ModuleWatermarkIcons.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import { OVERVIEW_CONTENT } from '@/data/siteContent';
import { useTextChoreography } from '@/composables/useTextChoreography';

const sectionRef = ref<HTMLElement | null>(null);
useTextChoreography(sectionRef);

const flagshipPillar = OVERVIEW_CONTENT.pillars[0];
const secondaryPillars = OVERVIEW_CONTENT.pillars.slice(1);

const SECONDARY_STYLES = [
  {
    bg: 'bg-white',
    border: 'border-[#E2E8F0]',
    accent: '#0D9488',
    soft: '#F0FDFA',
    chipBorder: 'rgba(13, 148, 136, 0.25)',
    metric: 'ZERO CLOUD EXFILTRATION',
  },
  {
    bg: 'bg-[#EEF4FB]',
    border: 'border-[#D5E3F3]',
    accent: '#4F46E5',
    soft: '#EEF2FF',
    chipBorder: 'rgba(79, 70, 229, 0.25)',
    metric: 'STANDALONE → INTEGRATED',
  },
] as const;

function handleStripPointer(e: MouseEvent): void {
  const el = e.currentTarget as HTMLElement | null;
  if (!el) return;
  const rect = el.getBoundingClientRect();
  el.style.setProperty('--spot-x', `${e.clientX - rect.left}px`);
  el.style.setProperty('--spot-y', `${e.clientY - rect.top}px`);
}
</script>

<template>
  <!-- Clean Light Architectural Slate (#F8FAFC) Band with Asymmetric 12-Col Split + Mixed-Span Bento Grid -->
  <section
    id="overview"
    ref="sectionRef"
    class="scroll-mt-20 relative py-24 md:py-32 bg-[#F8FAFC] overflow-hidden border-b border-[#E2E8F0]"
  >
    <ModuleWatermarkIcons variant="overview" accent="#2678C5" />

    <div class="taikisha-container relative z-10">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-12 xl:gap-16 items-start">
        <!-- Left 5 Cols: Sticky Editorial Narrative & Engineering Proof Strip -->
        <div class="lg:col-span-5 lg:sticky lg:top-28 space-y-6">
          <p data-choreo="kicker" class="section-kicker">
            {{ OVERVIEW_CONTENT.eyebrow }}
          </p>

          <h2 class="font-display text-fluid-h2 font-bold text-[#0F172A]">
            <span data-choreo="headline-primary" class="block">
              {{ OVERVIEW_CONTENT.headlinePrimary }}
            </span>
            <span data-choreo="headline-accent" class="block text-[#2678C5] mt-1">
              {{ OVERVIEW_CONTENT.headlineAccent }}
            </span>
          </h2>

          <p data-choreo="lead" class="text-fluid-lead text-[#475569]">
            {{ OVERVIEW_CONTENT.subcopy }}
          </p>

          <!-- Compact Architectural Proof Metrics (Breaks Flat Vertical Stack) -->
          <div
            data-choreo="item"
            class="pt-2 grid grid-cols-3 gap-3 border-t border-[#E2E8F0]"
          >
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#0F172A] tabular-nums">100%</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#64748B]">
                In-House Code
              </p>
            </div>
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#2678C5] tabular-nums">5</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#64748B]">
                IoT &amp; R&amp;D Pillars
              </p>
            </div>
            <div class="pt-4">
              <p class="font-display text-2xl font-bold text-[#0F172A] tabular-nums">Air-Gap</p>
              <p class="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[#64748B]">
                Plant LAN Ready
              </p>
            </div>
          </div>
        </div>

        <!-- Right 7 Cols: Mixed-Span Bento Grid (Full-Width Obsidian Anchor + Dual Asymmetric Light Cards) -->
        <div class="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-5">
          <!-- Bento Anchor Card (col-span-2): Sleek Obsidian Slate Accent Card -->
          <article
            data-choreo="item"
            class="sm:col-span-2 relative rounded-2xl p-7 sm:p-8 bg-gradient-to-br from-[#0F172A] via-[#111C33] to-[#0B1120] text-white border border-slate-700/60 shadow-[0_24px_54px_-24px_rgba(15,23,42,0.48)] overflow-hidden group"
            @mousemove="handleStripPointer"
          >
            <!-- Subtle Radial Taikisha Blue Glow -->
            <div
              class="pointer-events-none absolute -right-16 -top-16 w-64 h-64 rounded-full opacity-30 blur-3xl"
              style="background: radial-gradient(circle, #38BDF8 0%, #2678C5 45%, transparent 72%);"
              aria-hidden="true"
            />

            <div class="relative z-10 flex flex-col sm:flex-row sm:items-start justify-between gap-6">
              <div class="space-y-4 max-w-xl">
                <div class="flex items-center gap-3">
                  <span
                    class="w-12 h-12 rounded-xl bg-[#2678C5]/20 border border-[#38BDF8]/30 text-[#38BDF8] flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-105"
                    aria-hidden="true"
                  >
                    <TechIcon :name="flagshipPillar.icon" size-class="w-5 h-5" />
                  </span>
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#7DD3FC]">
                    {{ flagshipPillar.index }} · {{ flagshipPillar.tag }}
                  </span>
                </div>

                <h3 class="font-display text-2xl sm:text-[1.7rem] font-bold text-white leading-tight">
                  {{ flagshipPillar.title }}
                </h3>

                <p class="text-sm sm:text-base leading-relaxed text-[#CBD5E1]">
                  {{ flagshipPillar.description }}
                </p>
              </div>

              <!-- Structured Hardware-to-Software Stack Micro-Pills -->
              <div class="flex sm:flex-col flex-wrap gap-2 shrink-0 sm:pt-1">
                <span class="rounded-lg bg-white/[0.07] border border-white/[0.12] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#E2E8F0]">
                  PLC / OPC-UA Core
                </span>
                <span class="rounded-lg bg-white/[0.07] border border-white/[0.12] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#E2E8F0]">
                  On-Premise AI Studio
                </span>
                <span class="rounded-lg bg-white/[0.07] border border-white/[0.12] px-3 py-1.5 font-mono text-[10.5px] font-medium text-[#E2E8F0]">
                  XR &amp; Robotics R&amp;D
                </span>
              </div>
            </div>
          </article>

          <!-- Bento Secondary Cards (Side-by-Side Varied Surfaces with Distinct Category Accents) -->
          <article
            v-for="(pillar, idx) in secondaryPillars"
            :key="pillar.index"
            data-choreo="item"
            class="arch-strip relative rounded-2xl p-6 sm:p-7 border flex flex-col justify-between gap-6 group shadow-[0_12px_30px_-20px_rgba(15,23,42,0.12)]"
            :class="[SECONDARY_STYLES[idx]?.bg ?? 'bg-white', SECONDARY_STYLES[idx]?.border ?? 'border-[#E2E8F0]']"
            @mousemove="handleStripPointer"
          >
            <div class="relative z-10 space-y-4">
              <div class="flex items-center justify-between gap-3">
                <span
                  class="w-11 h-11 rounded-xl flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-105"
                  :style="{
                    backgroundColor: SECONDARY_STYLES[idx]?.soft,
                    color: SECONDARY_STYLES[idx]?.accent,
                    border: `1px solid ${SECONDARY_STYLES[idx]?.chipBorder}`,
                  }"
                  aria-hidden="true"
                >
                  <TechIcon :name="pillar.icon" size-class="w-5 h-5" />
                </span>
                <span
                  class="font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em]"
                  :style="{ color: SECONDARY_STYLES[idx]?.accent }"
                >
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

            <div class="relative z-10 pt-3 border-t border-[#E2E8F0]/80 flex items-center justify-between font-mono text-[10.5px] font-semibold text-[#64748B]">
              <span>{{ SECONDARY_STYLES[idx]?.metric }}</span>
              <span :style="{ color: SECONDARY_STYLES[idx]?.accent }" aria-hidden="true">●</span>
            </div>
          </article>
        </div>
      </div>
    </div>
  </section>
</template>
