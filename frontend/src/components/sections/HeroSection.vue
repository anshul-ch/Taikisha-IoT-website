<script setup lang="ts">
import { ref } from 'vue';
import HeroNetwork3D from '@/components/visuals/HeroNetwork3D.vue';
import { HERO_CONTENT } from '@/data/siteContent';
import { scrollToTarget } from '@/composables/useLenisScroll';
import { useTextChoreography } from '@/composables/useTextChoreography';

const heroRef = ref<HTMLElement | null>(null);
useTextChoreography(heroRef, { immediate: true, delay: 0.06 });

function exploreProducts(): void {
  scrollToTarget('#products', { offset: -80, duration: 1.0 });
}

function scheduleBriefing(): void {
  scrollToTarget('#contact', { offset: -80, duration: 1.05 });
}
</script>

<template>
  <!-- Deep Obsidian / Midnight Slate Hero (#0A0F1C -> #0F172A) with Full-Bleed Three.js Mesh -->
  <section
    id="hero"
    ref="heroRef"
    class="relative min-h-[90vh] flex items-center bg-gradient-to-br from-[#0A0F1C] via-[#0D1528] to-[#0F172A] text-[#F8FAFC] overflow-hidden"
  >
    <!-- Full-Bleed Edge-to-Edge Interactive 3D Data Mesh (No Boxed Container, No Planet & Moons) -->
    <HeroNetwork3D />

    <!-- Asymmetric Editorial Typography Overlay (4-Beat Staggered Formation) -->
    <div class="relative z-10 taikisha-container py-24 lg:py-32">
      <div class="grid grid-cols-1 lg:grid-cols-12 items-center">
        <div class="lg:col-span-8 space-y-6">
          <div
            data-choreo="kicker"
            class="inline-flex items-center gap-2.5 rounded-full bg-white/[0.06] backdrop-blur-md border border-white/[0.14] px-4 py-1.5"
          >
            <span class="w-2 h-2 rounded-full bg-[#38BDF8] shadow-[0_0_10px_#38BDF8]" aria-hidden="true" />
            <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#7DD3FC]">
              {{ HERO_CONTENT.eyebrow }}
            </span>
          </div>

          <h1 class="font-display text-fluid-hero font-bold text-white">
            <span data-choreo="headline-primary" class="block">
              {{ HERO_CONTENT.headlinePrimary }}
            </span>
            <span
              data-choreo="headline-accent"
              class="block mt-1.5 bg-gradient-to-r from-[#38BDF8] via-[#2678C5] to-[#60A5FA] bg-clip-text text-transparent"
            >
              {{ HERO_CONTENT.headlineAccent }}
            </span>
          </h1>

          <p
            data-choreo="lead"
            class="text-fluid-lead text-[#CBD5E1] font-normal max-w-2xl"
          >
            {{ HERO_CONTENT.subheadline }}
          </p>

          <div class="pt-3 flex flex-wrap items-center gap-4">
            <button
              type="button"
              data-choreo="item"
              class="btn-taikisha text-sm sm:text-base"
              @click="exploreProducts"
            >
              <span>Explore Products</span>
              <span class="btn-arrow" aria-hidden="true">→</span>
            </button>

            <button
              type="button"
              data-choreo="item"
              class="btn-taikisha-dark-outline text-sm sm:text-base"
              @click="scheduleBriefing"
            >
              <span>Schedule Briefing</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
