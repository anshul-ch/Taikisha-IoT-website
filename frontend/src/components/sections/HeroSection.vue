<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import gsap from 'gsap';
import HeroNetwork3D from '@/components/visuals/HeroNetwork3D.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import ScrambleText from '@/components/common/ScrambleText.vue';
import { HERO_CONTENT } from '@/data/siteContent';
import { scrollToTarget } from '@/composables/useLenisScroll';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

const heroRef = ref<HTMLElement | null>(null);
const eyebrowRef = ref<HTMLElement | null>(null);
const hudRef = ref<HTMLElement | null>(null);
const actionsRef = ref<HTMLElement | null>(null);
const scrollTelemetry = ref(0);
let ctx: gsap.Context | null = null;

const heroHeadlineLines: RevealLineSpec[] = [
  { text: HERO_CONTENT.headlinePrimary, class: 'text-[#F8FAFC]' },
  { text: HERO_CONTENT.headlineAccent, class: 'text-[#38BDF8]' },
];

const heroSubLines: RevealLineSpec[] = [
  { text: HERO_CONTENT.subheadline, class: 'text-[#94A3B8]' },
];

function explorePlatforms(): void {
  scrollToTarget('#products', { offset: -80, duration: 1.0 });
}

function goToContact(): void {
  scrollToTarget('#contact', { offset: -80, duration: 1.05 });
}

function handleHeroScroll(): void {
  if (!heroRef.value) return;
  const h = Math.max(1, heroRef.value.offsetHeight);
  scrollTelemetry.value = Math.max(0, Math.min(100, Math.round((window.scrollY / h) * 100)));
}

onMounted(() => {
  handleHeroScroll();
  window.addEventListener('scroll', handleHeroScroll, { passive: true });

  if (!heroRef.value || prefersReducedMotionNow()) return;

  ctx = gsap.context(() => {
    if (eyebrowRef.value) {
      gsap.fromTo(
        eyebrowRef.value,
        { y: 12, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.55, ease: 'power3.out', clearProps: 'transform' },
      );
    }
    if (hudRef.value) {
      gsap.fromTo(
        hudRef.value,
        { y: -10, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.7, delay: 0.22, ease: 'power3.out', clearProps: 'transform' },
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
  window.removeEventListener('scroll', handleHeroScroll);
  ctx?.revert();
  ctx = null;
});
</script>

<template>
  <!-- Executive Graphite Dark Hero (#0B111E, 100svh) with Full-Bleed Three.js Data Mesh + Live Top-Right HUD -->
  <section
    id="hero"
    ref="heroRef"
    class="relative min-h-[100svh] flex items-center bg-[#0B111E] text-[#F8FAFC] overflow-hidden pt-20"
  >
    <!-- Full-Bleed Edge-to-Edge Interactive 3D Smart Plant IoT Core & Data Mesh -->
    <div data-parallax-bg="26" class="absolute inset-0 w-full h-full pointer-events-none">
      <HeroNetwork3D />
    </div>

    <!-- Live Top-Right Monospace HUD Telemetry (Updates Smoothly on Scroll) -->
    <aside
      ref="hudRef"
      aria-label="System telemetry readout"
      class="hidden md:flex flex-col items-end gap-1.5 absolute top-28 right-6 md:right-12 lg:right-16 z-20 pointer-events-none select-none font-mono text-[11px] uppercase tracking-[0.14em]"
    >
      <div class="inline-flex items-center gap-2 rounded-lg bg-[#101827]/75 backdrop-blur-md border border-white/[0.10] px-3 py-1.5 text-[#F8FAFC]">
        <span class="w-1.5 h-1.5 rounded-full bg-[#38BDF8] shadow-[0_0_8px_#38BDF8]" aria-hidden="true" />
        <span>TAIKISHA INDIA · IOT DEPT</span>
      </div>
      <div class="flex items-center gap-3 text-[10.5px] text-[#94A3B8] pr-1">
        <span>SYSTEMS: <strong class="text-[#F8FAFC] font-semibold">05</strong></span>
        <span class="text-white/25" aria-hidden="true">/</span>
        <span>MODE: <strong class="text-[#38BDF8] font-semibold">ON-PREMISE</strong></span>
      </div>
      <div class="flex items-center gap-2 text-[10px] text-[#94A3B8]/85 pr-1 tabular-nums">
        <span>SCROLL TELEMETRY</span>
        <span class="w-12 h-[2px] rounded-full bg-white/15 overflow-hidden inline-block" aria-hidden="true">
          <span
            class="block h-full bg-[#38BDF8] transition-all duration-150"
            :style="{ width: `${Math.max(10, scrollTelemetry)}%` }"
          />
        </span>
        <span class="text-[#F8FAFC]">{{ String(scrollTelemetry).padStart(3, '0') }}%</span>
      </div>
    </aside>

    <!-- Editorial Kinetic Lockup (Blur-to-Focus Masked Line-Rise + Subtle Foreground Parallax) -->
    <div data-parallax-fg="18" class="relative z-10 taikisha-container py-20 lg:py-28">
      <div class="grid grid-cols-1 lg:grid-cols-12 items-center">
        <div class="lg:col-span-9 space-y-6">
          <div
            ref="eyebrowRef"
            class="inline-flex items-center gap-2.5 rounded-full bg-[#101827]/85 backdrop-blur-md border border-white/[0.10] px-4 py-1.5"
          >
            <span class="w-2 h-2 rounded-full bg-[#2678C5] shadow-[0_0_10px_#38BDF8]" aria-hidden="true" />
            <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#94A3B8]">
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
            :duration="0.8"
            class="text-fluid-lead font-normal max-w-2xl"
          />

          <div ref="actionsRef" class="pt-3 flex flex-wrap items-center gap-4">
            <button
              type="button"
              class="btn-taikisha text-sm sm:text-base"
              @click="explorePlatforms"
            >
              <ScrambleText text="Explore Platforms" />
              <span class="btn-arrow" aria-hidden="true">→</span>
            </button>

            <button
              type="button"
              class="btn-taikisha-dark-outline text-sm sm:text-base"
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
