<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, type CSSProperties } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import MotionVisual from '@/components/visuals/MotionVisual.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import ScrambleText from '@/components/common/ScrambleText.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import { getStickyTrackScrollY, registerModuleAnchor } from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

const { research } = useSiteContent();

const motionMod = computed(
  () =>
    research.value.find((m) => m.id === 'i-motion') ?? {
      id: 'i-motion' as const,
      routePath: '/research/i-motion',
      stageSentence:
        'Vision-guided robotic arms for moving factory conveyors, backed by deterministic Raspberry Pi motion control.',
      chips: ['Conveyor Robotics', 'i-Vision Pose Sync', 'Inverted Pendulum'] as [
        string,
        string,
        string,
      ],
    },
);

const motionSentence = computed(
  () =>
    motionMod.value.stageSentence ||
    'Vision-guided robotic arms for moving factory conveyors, backed by deterministic Raspberry Pi motion control.',
);

const motionChips = computed<string[]>(() =>
  motionMod.value.chips && motionMod.value.chips.length === 3
    ? motionMod.value.chips
    : ['Conveyor Robotics', 'i-Vision Pose Sync', 'Inverted Pendulum'],
);

const motionHeadlineLines: RevealLineSpec[] = [
  { text: 'i-Motion — Autonomous', class: 'text-[#64748B]' },
  { text: 'Motion & Robotics.', class: 'text-[#0F172A]' },
];

const motionTrackRef = ref<HTMLElement | null>(null);
const motionVisualRef = ref<InstanceType<typeof MotionVisual> | null>(null);
const scrollProgress = ref(0);

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);

/**
 * Keep i-Motion heading, description, and prototype controls crisp at full opacity: 1
 * throughout the sticky track so there is never an empty white void before Modular Architecture.
 */
const motionStageOpacityStyle = computed<CSSProperties>(() => {
  if (!useStickyDesktop.value) return {};
  return { opacity: '1' };
});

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

    // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false) across 220vh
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
  <!-- Dedicated Crisp White (#FFFFFF) Tightened 148vh Unobstructed Sticky Stage (Zero Blank Exit Void) -->
  <div
    id="i-motion"
    ref="motionTrackRef"
    class="scroll-mt-20 relative z-[45] bg-white border-t border-slate-200 text-[#0F172A]"
    :class="useStickyDesktop ? 'lg:h-[148vh]' : ''"
  >
    <div
      class="relative z-10 w-full bg-white"
      :class="
        useStickyDesktop
          ? 'lg:sticky lg:top-0 lg:h-screen lg:flex lg:items-center lg:pt-20'
          : 'py-20 md:py-24'
      "
    >
      <div class="taikisha-container relative z-10 w-full" :style="motionStageOpacityStyle">
        <!-- Visual-First 8 / 4 Split: Expansive 3D Studio Viewport (8 cols) + Minimal Editorial Copy (4 cols) -->
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 xl:gap-12 items-center">
          <!-- Left 8 Cols: Clean Light #F4F7FB 3D Studio Viewport -->
          <div class="lg:col-span-8 order-2 lg:order-1">
            <div class="relative rounded-[24px] border border-slate-200 bg-[#F4F7FB] shadow-[0_22px_52px_-28px_rgba(15,23,42,0.16)] overflow-hidden">
              <MotionVisual ref="motionVisualRef" :scroll-progress="scrollProgress" />
            </div>
          </div>

          <!-- Right 4 Cols: Decluttered Eyebrow + Title + 1 Sentence + 3 Keyword Tags + Explore More CTA -->
          <div class="lg:col-span-4 order-1 lg:order-2 space-y-6">
            <p class="font-mono text-sm font-semibold uppercase tracking-[0.14em] text-[#0284C7]">
              02 · AUTONOMOUS MOTION &amp; ROBOTICS
            </p>

            <RevealText
              tag="h3"
              sticky
              :lines="motionHeadlineLines"
              class="font-display text-fluid-h2 font-bold"
            />

            <p class="text-base sm:text-lg leading-[1.6] text-[#334155]">
              {{ motionSentence }}
            </p>

            <!-- 3 Minimal Keyword Chips (>= 13px-14px) -->
            <div class="flex flex-wrap items-center gap-2.5 pt-1">
              <span
                v-for="chip in motionChips"
                :key="chip"
                class="inline-flex items-center rounded-full bg-[#F4F7FB] border border-slate-200 px-4 py-1.5 font-mono text-sm font-semibold text-[#0F172A]"
              >
                <span class="w-2 h-2 rounded-full bg-[#0284C7] mr-2 shrink-0" aria-hidden="true" />
                {{ chip }}
              </span>
            </div>

            <!-- Primary Explore More CTA -->
            <div class="pt-2">
              <RouterLink
                :to="motionMod.routePath"
                class="group inline-flex items-center justify-center gap-2.5 min-h-[48px] px-6 rounded-xl bg-[#0284C7] text-white text-base font-semibold shadow-sm hover:bg-[#0369A1] hover:-translate-y-0.5 transition-all duration-200"
              >
                <ScrambleText text="Explore More" />
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
              </RouterLink>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
