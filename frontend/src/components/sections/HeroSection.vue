<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import gsap from 'gsap';
import HeroNetwork3D from '@/components/visuals/HeroNetwork3D.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import { HERO_CONTENT } from '@/data/siteContent';
import { scrollToTarget } from '@/composables/useLenisScroll';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

const heroRef = ref<HTMLElement | null>(null);
const eyebrowRef = ref<HTMLElement | null>(null);
const actionsRef = ref<HTMLElement | null>(null);
let ctx: gsap.Context | null = null;

const heroHeadlineLines: RevealLineSpec[] = [
  { text: HERO_CONTENT.headlinePrimary, class: 'text-[#FAFAFA]' },
  { text: HERO_CONTENT.headlineAccent, class: 'text-[#2678C5]' },
];

const heroSubLines: RevealLineSpec[] = [
  { text: HERO_CONTENT.subheadline, class: 'text-[#A1A1AA]' },
];

function exploreProducts(): void {
  scrollToTarget('#products', { offset: -80, duration: 1.0 });
}

function scheduleBriefing(): void {
  scrollToTarget('#contact', { offset: -80, duration: 1.05 });
}

onMounted(() => {
  if (!heroRef.value || prefersReducedMotionNow()) return;

  ctx = gsap.context(() => {
    if (eyebrowRef.value) {
      gsap.fromTo(
        eyebrowRef.value,
        { y: 12, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.55, ease: 'power3.out', clearProps: 'transform' },
      );
    }
    if (actionsRef.value) {
      const buttons = actionsRef.value.querySelectorAll('button');
      gsap.fromTo(
        buttons,
        { y: 18, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.65,
          delay: 0.36,
          stagger: 0.08,
          ease: 'power3.out',
          clearProps: 'transform',
        },
      );
    }
  }, heroRef.value);
});

onUnmounted(() => {
  ctx?.revert();
  ctx = null;
});
</script>

<template>
  <!-- Pure Neutral Carbon Dark Hero (#09090B) with Full-Bleed Three.js Blue Data Mesh -->
  <section
    id="hero"
    ref="heroRef"
    class="relative min-h-[90vh] flex items-center bg-[#09090B] text-[#FAFAFA] overflow-hidden"
  >
    <!-- Full-Bleed Edge-to-Edge Interactive 3D Data Mesh (No Boxed Canvas, No Planet/Moons, No Bottom Bar) -->
    <HeroNetwork3D />

    <!-- Editorial Kinetic Typography Overlay -->
    <div class="relative z-10 taikisha-container py-24 lg:py-32">
      <div class="grid grid-cols-1 lg:grid-cols-12 items-center">
        <div class="lg:col-span-9 space-y-6">
          <div
            ref="eyebrowRef"
            class="inline-flex items-center gap-2.5 rounded-full bg-[#121215]/85 backdrop-blur-md border border-white/[0.08] px-4 py-1.5"
          >
            <span class="w-2 h-2 rounded-full bg-[#2678C5] shadow-[0_0_10px_#2678C5]" aria-hidden="true" />
            <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#A1A1AA]">
              {{ HERO_CONTENT.eyebrow }}
            </span>
          </div>

          <RevealText
            tag="h1"
            :lines="heroHeadlineLines"
            immediate
            :delay="0.08"
            class="font-display text-fluid-hero font-bold"
          />

          <RevealText
            tag="p"
            :lines="heroSubLines"
            immediate
            :delay="0.24"
            :duration="0.75"
            class="text-fluid-lead font-normal max-w-2xl"
          />

          <div ref="actionsRef" class="pt-3 flex flex-wrap items-center gap-4">
            <button
              type="button"
              class="btn-taikisha text-sm sm:text-base"
              @click="exploreProducts"
            >
              <span>Explore Products</span>
              <span class="btn-arrow" aria-hidden="true">→</span>
            </button>

            <button
              type="button"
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
