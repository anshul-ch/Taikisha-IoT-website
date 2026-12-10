<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import MotionVisual from '@/components/visuals/MotionVisual.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import { RESEARCH_MODULES } from '@/data/siteContent';
import { getStickyTrackScrollY, registerModuleAnchor } from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

const motionMod = RESEARCH_MODULES[1];

const motionHeadlineLines: RevealLineSpec[] = [
  { text: 'i-Motion — Autonomous', class: 'text-[#1D1D1F]' },
  { text: 'Motion & Robotics.', class: 'text-[#2678C5]' },
];

const ROADMAP_STEPS = [
  {
    phase: 'STAGE 01 · ACTIVE PROTOTYPE',
    icon: 'scale' as const,
    title: 'Self-Balancing Inverted Pendulum',
    detail:
      'Real-time Python PID & state-space control loop running on Raspberry Pi with millisecond IMU and encoder stabilization.',
  },
  {
    phase: 'STAGE 02 · NEXT HORIZON',
    icon: 'conveyor' as const,
    title: 'Vision-Guided Conveyor Robotics',
    detail:
      'Camera-calibrated robotic arms fused with i-Vision pose estimation to track, pick, and place parts on moving production conveyors.',
  },
];

const motionTrackRef = ref<HTMLElement | null>(null);
const scrollProgress = ref(0);

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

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

    // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false) across 220vh so fast scrolling never skips i-Motion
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
  <!-- Dedicated Apple White (#FFFFFF) 220vh Sticky Studio Split Stage Below XR -->
  <div
    id="i-motion"
    ref="motionTrackRef"
    class="scroll-mt-20 relative bg-white text-[#1D1D1F] border-t border-black/[0.07]"
    :class="useStickyDesktop ? 'lg:h-[220vh]' : ''"
  >
    <div
      class="relative z-10 w-full"
      :class="
        useStickyDesktop
          ? 'py-16 md:py-20 lg:py-0 lg:sticky lg:top-0 lg:h-screen lg:flex lg:items-center lg:pt-20 overflow-hidden'
          : 'py-20 md:py-24'
      "
    >
      <div class="taikisha-container relative z-10 w-full">
        <!-- Asymmetric 12-Col Studio Split: Left 7 Cols Neutral #F5F5F7 3D Studio + Right 5 Cols Kinetic Specs & Roadmap -->
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 xl:gap-14 items-center">
          <!-- Left 7 Cols: Harmonized Neutral #F5F5F7 3D Studio Scene -->
          <div class="lg:col-span-7 order-2 lg:order-1">
            <div class="rounded-[28px] border border-black/[0.07] bg-[#F5F5F7] shadow-[0_20px_50px_-28px_rgba(0,0,0,0.14)] overflow-hidden">
              <MotionVisual :scroll-progress="scrollProgress" />
            </div>
          </div>

          <!-- Right 5 Cols: Kinetic Specs & Embedded Control -> Conveyor Robotics Roadmap -->
          <div class="lg:col-span-5 order-1 lg:order-2 space-y-5">
            <div class="flex items-center gap-3">
              <span
                class="w-11 h-11 rounded-2xl bg-[#F5F5F7] border border-black/[0.07] text-[#2678C5] flex items-center justify-center shrink-0"
                aria-hidden="true"
              >
                <TechIcon name="bot" size-class="w-5 h-5" />
              </span>
              <div class="min-w-0">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
                    02 / 02 · Our Research
                  </span>
                  <span class="inline-flex items-center gap-1.5 rounded-full bg-[#F5F5F7] border border-black/[0.07] px-2.5 py-0.5 font-mono text-[10px] font-semibold text-[#1D1D1F]">
                    <span class="w-1.5 h-1.5 rounded-full bg-[#2678C5] animate-pulse" aria-hidden="true" />
                    Active Prototype
                  </span>
                </div>
                <span class="block text-xs text-[#6E6E73] font-medium mt-0.5">
                  Autonomous Motion &amp; Robotics
                </span>
              </div>
            </div>

            <RevealText
              tag="h3"
              :lines="motionHeadlineLines"
              class="font-display text-fluid-h3 font-bold"
            />

            <p class="text-base leading-[1.62] text-[#6E6E73]">
              {{ motionMod.summary }}
            </p>

            <!-- Kinetic 2-Stage Engineering Roadmap Cards -->
            <div class="space-y-3 pt-1">
              <article
                v-for="(stage, idx) in ROADMAP_STEPS"
                :key="stage.phase"
                class="rounded-2xl p-4 sm:p-5 border transition-colors"
                :class="
                  idx === 0
                    ? 'bg-[#F5F5F7] border-black/[0.07]'
                    : 'bg-white border-black/[0.07]'
                "
              >
                <div class="flex items-start gap-3.5">
                  <span
                    class="mt-0.5 w-9 h-9 rounded-xl flex items-center justify-center shrink-0 border"
                    :class="
                      idx === 0
                        ? 'bg-white border-black/[0.07] text-[#2678C5]'
                        : 'bg-[#F5F5F7] border-black/[0.07] text-[#1D1D1F]'
                    "
                    aria-hidden="true"
                  >
                    <TechIcon :name="stage.icon" size-class="w-4 h-4" />
                  </span>
                  <div class="min-w-0 space-y-1">
                    <p class="font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
                      {{ stage.phase }}
                    </p>
                    <h4 class="font-display text-base font-bold text-[#1D1D1F]">
                      {{ stage.title }}
                    </h4>
                    <p class="text-xs sm:text-[13.5px] leading-[1.58] text-[#6E6E73]">
                      {{ stage.detail }}
                    </p>
                  </div>
                </div>
              </article>
            </div>

            <div class="pt-1 flex items-center justify-between gap-4">
              <RouterLink
                :to="motionMod.routePath"
                class="group inline-flex items-center gap-2 font-display text-sm font-semibold text-[#2678C5] hover:text-[#1D62A3] transition-colors"
              >
                <span>{{ motionMod.exploreLabel }}</span>
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1.5" aria-hidden="true">→</span>
              </RouterLink>

              <!-- Subtle Sticky Track Scroll Depth Indicator -->
              <div v-if="useStickyDesktop" class="flex items-center gap-2 font-mono text-[10px] text-[#6E6E73]">
                <div class="w-16 h-[2px] rounded-full bg-black/[0.08] overflow-hidden" aria-hidden="true">
                  <div
                    class="h-full bg-[#2678C5] rounded-full"
                    :style="{ width: `${Math.max(12, scrollProgress * 100)}%` }"
                  />
                </div>
                <span class="tabular-nums">{{ Math.round(scrollProgress * 100) }}%</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
