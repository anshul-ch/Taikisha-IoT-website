<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import gsap from 'gsap';
import HeroNetwork3D from '@/components/visuals/HeroNetwork3D.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import ScrambleText from '@/components/common/ScrambleText.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import { scrollToTarget } from '@/composables/useLenisScroll';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

const { hero } = useSiteContent();
const heroRef = ref<HTMLElement | null>(null);
const eyebrowRef = ref<HTMLElement | null>(null);
const leadRef = ref<HTMLElement | null>(null);
const actionsRef = ref<HTMLElement | null>(null);
let ctx: gsap.Context | null = null;

const heroHeadlineLines = computed<RevealLineSpec[]>(() => [
  { text: hero.value.headlinePrimary, class: 'text-[#FFFFFF]' },
  { text: hero.value.headlineAccent, class: 'text-[#38BDF8]' },
]);

function explorePlatforms(): void {
  scrollToTarget('#products', { offset: -80, duration: 1.0 });
}

function goToContact(): void {
  scrollToTarget('#contact', { offset: -80, duration: 1.05 });
}

onMounted(() => {
  if (!heroRef.value || prefersReducedMotionNow()) return;

  const isMobile = typeof window !== 'undefined' && window.innerWidth < 1024;
  const dur = isMobile ? 0.4 : 0.6;
  const dy = isMobile ? 14 : 20;

  // Strict Unified Top-to-Bottom Hero Timeline: Eyebrow+Heading (0.00s) -> Description (+0.08s) -> CTA & Visual (+0.16s)
  ctx = gsap.context(() => {
    const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

    if (eyebrowRef.value) {
      tl.fromTo(
        eyebrowRef.value,
        { y: dy * 0.7, opacity: 0 },
        { y: 0, opacity: 1, duration: dur, clearProps: 'transform' },
        0,
      );
    }
    if (leadRef.value) {
      tl.fromTo(
        leadRef.value,
        { y: dy, opacity: 0 },
        { y: 0, opacity: 1, duration: dur, clearProps: 'transform' },
        0.08,
      );
    }
    if (actionsRef.value) {
      const buttons = actionsRef.value.querySelectorAll('button');
      tl.fromTo(
        buttons,
        { y: dy, opacity: 0 },
        { y: 0, opacity: 1, duration: dur, stagger: 0.06, clearProps: 'transform' },
        0.16,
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
  <!-- Executive Graphite Dark Hero (#0B111E) — Full-Bleed 100vw x 100svh Interactive 3D Stage (Phones to 4K LED Walls) -->
  <section
    id="hero"
    ref="heroRef"
    data-showcase-chapter="hero"
    class="relative z-[10] min-h-[100svh] flex flex-col justify-start lg:flex-row lg:items-center bg-[#0B111E] text-[#FFFFFF] overflow-x-clip"
    style="padding-top: calc(4.25rem + env(safe-area-inset-top, 0px)); padding-bottom: max(1.25rem, env(safe-area-inset-bottom, 0px));"
  >
    <!-- Full-Bleed Edge-to-Edge 3D Interactive Wave Mesh + Bright Luminous 5-Pillar Network (Mobile & Desktop) -->
    <div class="absolute inset-0 w-full h-full z-[1]">
      <HeroNetwork3D />
    </div>

    <!-- Localized Upper-Text Scrim on Mobile/Tablet (Keeps Headline Razor-Sharp While Leaving Lower 3D Icons 100% Bright & Luminous) -->
    <div
      class="pointer-events-none lg:hidden absolute inset-x-0 top-0 h-[58%] z-[2]"
      style="background: linear-gradient(180deg, rgba(11, 17, 30, 0.82) 0%, rgba(11, 17, 30, 0.64) 62%, rgba(11, 17, 30, 0.16) 86%, rgba(11, 17, 30, 0) 100%);"
      aria-hidden="true"
    />

    <!-- Editorial Lockup Floating Cleanly Over Full-Bleed Interactive 3D Stage -->
    <div class="pointer-events-none relative z-10 taikisha-container px-5 sm:px-8 pt-[clamp(1.25rem,3.5svh,2.5rem)] pb-4 lg:py-[clamp(2rem,5svh,5rem)]">
      <div class="grid grid-cols-1 lg:grid-cols-12 items-center">
        <div class="lg:col-span-6 xl:col-span-6 space-y-[clamp(0.75rem,2.2svh,1.65rem)]">
          <div
            ref="eyebrowRef"
            class="inline-flex max-w-full items-center gap-2 rounded-full bg-[#101827]/90 border border-white/20 px-3 py-1.5 sm:px-4 sm:py-2 backdrop-blur-xs"
          >
            <span class="w-2 h-2 rounded-full bg-[#38BDF8]" aria-hidden="true" />
            <span class="font-sans text-xs sm:text-sm font-medium uppercase tracking-[0.14em] text-[#F1F5F9]">
              {{ hero.eyebrow }}
            </span>
          </div>

          <RevealText
            tag="h1"
            :lines="heroHeadlineLines"
            immediate
            :delay="0"
            class="font-display text-fluid-hero font-bold"
          />

          <p
            ref="leadRef"
            class="text-fluid-lead font-normal text-[#E2E8F0] max-w-xl"
          >
            {{ hero.subheadline }}
          </p>

          <div ref="actionsRef" class="pointer-events-auto pt-1 flex flex-wrap items-center gap-2.5 sm:gap-4">
            <button
              type="button"
              class="btn-taikisha min-h-[44px] text-xs sm:text-sm"
              @click="explorePlatforms"
            >
              <ScrambleText text="Explore Platforms" />
              <span class="btn-arrow" aria-hidden="true">→</span>
            </button>

            <button
              type="button"
              class="btn-taikisha-dark-outline min-h-[44px] text-xs sm:text-sm"
              @click="goToContact"
            >
              <ScrambleText text="Contact Us" />
            </button>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
