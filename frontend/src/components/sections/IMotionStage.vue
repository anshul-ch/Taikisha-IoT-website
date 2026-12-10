<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import MotionVisual from '@/components/visuals/MotionVisual.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import { RESEARCH_MODULES } from '@/data/siteContent';
import { getStickyTrackScrollY, registerModuleAnchor } from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';
import { useTextChoreography } from '@/composables/useTextChoreography';

gsap.registerPlugin(ScrollTrigger);

const motionMod = RESEARCH_MODULES[1];

const motionTrackRef = ref<HTMLElement | null>(null);
const scrollProgress = ref(0);

useTextChoreography(motionTrackRef);

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

function handleSpotlightMove(e: MouseEvent): void {
  const el = e.currentTarget as HTMLElement | null;
  if (!el) return;
  const rect = el.getBoundingClientRect();
  el.style.setProperty('--spot-x', `${e.clientX - rect.left}px`);
  el.style.setProperty('--spot-y', `${e.clientY - rect.top}px`);
}

onMounted(() => {
  const motionUnreg = registerModuleAnchor('i-motion', () => {
    if (useStickyDesktop.value && motionTrackRef.value && isDesktopViewportNow()) {
      return getStickyTrackScrollY(motionTrackRef.value, 0.28);
    }
    return document.getElementById('i-motion');
  });
  cleanups.push(motionUnreg);

  if (prefersReducedMotionNow() || !motionTrackRef.value) {
    useStickyDesktop.value = false;
    return;
  }

  mm = gsap.matchMedia();
  mm.add('(min-width: 1024px)', () => {
    const trackEl = motionTrackRef.value;
    if (!trackEl) return;

    useStickyDesktop.value = true;
    const proxy = { progress: 0 };

    // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false) so fast scrolling never skips i-Motion
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: trackEl,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 0.75,
        pin: false,
        invalidateOnRefresh: true,
      },
      onUpdate: () => {
        scrollProgress.value = proxy.progress;
      },
    });

    tl.to(proxy, { progress: 1, duration: 1, ease: 'none' });

    void nextTick(() => {
      ScrollTrigger.refresh();
    });

    return () => {
      tl.scrollTrigger?.kill();
      tl.kill();
      useStickyDesktop.value = false;
      scrollProgress.value = 0;
    };
  });
});

onUnmounted(() => {
  mm?.revert();
  cleanups.forEach((fn) => fn());
  cleanups.length = 0;
});
</script>

<template>
  <!-- Dedicated Deep Dark Sticky Scroll Stage Below XR (min-h-[210vh], #0B1120 -> #111827) -->
  <div
    id="i-motion"
    ref="motionTrackRef"
    class="scroll-mt-20 relative bg-gradient-to-b from-[#0B1120] via-[#0F172A] to-[#111827] border-t border-white/[0.08] text-white"
    :class="useStickyDesktop ? 'lg:min-h-[210vh]' : ''"
  >
    <div
      class="relative z-10 w-full"
      :class="
        useStickyDesktop
          ? 'py-16 md:py-20 lg:py-0 lg:sticky lg:top-0 lg:h-screen lg:flex lg:items-center lg:pt-20 overflow-hidden'
          : 'py-16 md:py-20'
      "
    >
      <!-- Subtle Warm Amber & Blue Atmospheric Radial Depth -->
      <div
        class="pointer-events-none absolute right-[8%] top-[18%] w-[460px] h-[460px] rounded-full opacity-15 blur-3xl z-0"
        style="background: radial-gradient(circle, #F59E0B 0%, #2678C5 50%, transparent 72%);"
        aria-hidden="true"
      />

      <div class="taikisha-container relative z-10 w-full">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 xl:gap-16 items-center">
          <!-- Left Editorial Column (4-Beat Choreographed Text Formation) -->
          <div class="lg:col-span-5 space-y-5">
            <div data-choreo="kicker" class="flex items-center gap-3">
              <span
                class="w-11 h-11 rounded-xl bg-[#F59E0B]/15 border border-[#F59E0B]/30 text-[#FBBF24] flex items-center justify-center shrink-0"
                aria-hidden="true"
              >
                <TechIcon name="bot" size-class="w-5 h-5" />
              </span>
              <div class="min-w-0">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#FBBF24]">
                    02 / 02 · Our Research
                  </span>
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#F59E0B]/15 border border-[#F59E0B]/30 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-[#FDE68A]">
                    <span class="w-1.5 h-1.5 rounded-full bg-[#FBBF24] animate-pulse" aria-hidden="true" />
                    Active Prototype
                  </span>
                </div>
                <span class="block text-xs text-slate-400 font-medium mt-0.5">
                  Autonomous Motion &amp; Robotics
                </span>
              </div>
            </div>

            <h3 class="font-display text-fluid-h3 font-bold text-white">
              <span data-choreo="headline-primary" class="inline-block">i-Motion — Autonomous</span>
              {{ ' ' }}
              <span data-choreo="headline-accent" class="inline-block text-[#38BDF8]">Motion &amp; Robotics</span>
            </h3>

            <p data-choreo="lead" class="text-base xl:text-[17px] leading-[1.65] text-[#CBD5E1]">
              {{ motionMod.summary }}
            </p>

            <ul class="space-y-3.5 pt-1">
              <li
                v-for="item in motionMod.highlightItems"
                :key="item.text"
                data-choreo="item"
                data-choreo-dir="x"
                class="flex items-start gap-3.5 text-sm sm:text-[15px] leading-[1.6] text-slate-300"
              >
                <span
                  class="mt-0.5 w-8 h-8 rounded-xl bg-white/[0.06] text-[#FBBF24] border border-white/[0.12] flex items-center justify-center shrink-0"
                  aria-hidden="true"
                >
                  <TechIcon :name="item.icon" size-class="w-4 h-4" />
                </span>
                <span class="pt-0.5">{{ item.text }}</span>
              </li>
            </ul>

            <div data-choreo="item" class="pt-2">
              <RouterLink
                :to="motionMod.routePath"
                class="group inline-flex items-center gap-2.5 font-display text-sm font-semibold text-[#FBBF24] hover:text-white transition-colors"
              >
                <span>{{ motionMod.exploreLabel }}</span>
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1.5" aria-hidden="true">→</span>
              </RouterLink>
            </div>
          </div>

          <!-- Right: Dark Architectural Studio 3D i-Motion Lab Viewport (Zero Bright-Blue Clash) -->
          <div data-choreo="lead" class="lg:col-span-7">
            <div
              class="spotlight-frame-dark"
              @mousemove="handleSpotlightMove"
            >
              <div class="spotlight-frame-inner">
                <MotionVisual :scroll-progress="scrollProgress" />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
