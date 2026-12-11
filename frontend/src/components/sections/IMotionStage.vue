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
    research.value.find((m) => m.id === 'physical-ai') ?? {
      id: 'physical-ai' as const,
      routePath: '/research/physical-ai',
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
  { text: 'Physical AI —', class: 'text-[#64748B]' },
  { text: 'Embodied Control.', class: 'text-[#0F172A]' },
];

const motionTrackRef = ref<HTMLElement | null>(null);
const motionVisualRef = ref<InstanceType<typeof MotionVisual> | null>(null);
const scrollProgress = ref(0);

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);

/**
 * Keep Physical AI heading, description, and prototype controls crisp at full opacity: 1
 * throughout the sticky track so there is never an empty white void before Modular Architecture.
 */
const motionStageOpacityStyle = computed<CSSProperties>(() => {
  if (!useStickyDesktop.value) return {};
  return { opacity: '1' };
});

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

onMounted(() => {
  const motionUnreg = registerModuleAnchor('physical-ai', () => {
    if (useStickyDesktop.value && motionTrackRef.value && isDesktopViewportNow()) {
      return getStickyTrackScrollY(motionTrackRef.value, 0.28);
    }
    return document.getElementById('physical-ai');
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
    id="physical-ai"
    ref="motionTrackRef"
    :data-unified-section="!useStickyDesktop ? 'true' : undefined"
    class="scroll-mt-20 relative z-[45] bg-white border-t border-slate-200 text-[#0F172A]"
    :class="useStickyDesktop ? 'lg:h-[148vh]' : 'py-10 md:py-24'"
  >
    <!-- Desktop (>= 1024px): Sticky 8/4 Split Stage -->
    <div
      v-if="useStickyDesktop"
      class="relative z-10 w-full bg-white lg:sticky lg:top-0 lg:min-h-screen lg:h-screen lg:flex lg:items-center lg:pt-16 lg:pb-4"
    >
      <div class="taikisha-container relative z-10 w-full" :style="motionStageOpacityStyle">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 xl:gap-12 items-center">
          <!-- Left 8 Cols: Clean Light #F4F7FB 3D Studio Viewport -->
          <div class="lg:col-span-8">
            <div class="relative rounded-[24px] border border-slate-200 bg-[#F4F7FB] shadow-[0_22px_52px_-28px_rgba(15,23,42,0.16)] overflow-hidden">
              <MotionVisual ref="motionVisualRef" :scroll-progress="scrollProgress" />
            </div>
          </div>

          <!-- Right 4 Cols: Decluttered Eyebrow + Title + 1 Sentence + 3 Keyword Tags + Explore More CTA -->
          <div class="lg:col-span-4 space-y-6">
            <p class="font-sans text-sm font-medium uppercase tracking-[0.14em] text-[#0284C7]">
              02 · PHYSICAL AI
            </p>

            <RevealText
              tag="h3"
              sticky
              :lines="motionHeadlineLines"
              class="font-display text-fluid-h3 font-bold"
            />

            <p class="text-sm sm:text-base lg:text-lg leading-[1.6] text-[#334155]">
              {{ motionSentence }}
            </p>

            <!-- 3 Minimal Keyword Chips -->
            <div class="flex flex-wrap items-center gap-2.5 pt-1">
              <span
                v-for="chip in motionChips"
                :key="chip"
                class="inline-flex items-center rounded-full bg-[#F4F7FB] border border-slate-200 px-3 py-1.5 sm:px-4 sm:py-2 font-sans text-xs sm:text-sm font-medium text-[#0F172A]"
              >
                <span class="w-2 h-2 rounded-full bg-[#0284C7] mr-2 shrink-0" aria-hidden="true" />
                {{ chip }}
              </span>
            </div>

            <!-- Primary Explore More CTA -->
            <div class="pt-2">
              <RouterLink
                :to="motionMod.routePath"
                class="group inline-flex items-center justify-center gap-2 min-h-[40px] sm:min-h-[46px] px-3 py-1.5 sm:px-5 sm:py-2 rounded-xl bg-[#0284C7] text-white text-xs sm:text-sm font-semibold shadow-sm hover:bg-[#0369A1] hover:-translate-y-0.5 transition-all duration-200"
              >
                <ScrambleText text="Explore More" />
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
              </RouterLink>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Mobile / Tablet (< 1024px): Compact Viewport-Fitted Top-to-Bottom Order -->
    <div v-else class="taikisha-container relative z-10 w-full space-y-4 sm:space-y-6">
      <div data-anim="heading" class="space-y-1.5 sm:space-y-2.5 max-w-2xl">
        <p class="font-sans text-xs sm:text-sm font-semibold uppercase tracking-[0.14em] text-[#0284C7]">
          02 · PHYSICAL AI
        </p>

        <h3 class="font-display text-fluid-h3 font-bold leading-[1.08] tracking-[-0.03em]">
          <span class="text-[#64748B]">Physical AI — </span>
          <span class="text-[#0F172A]">Embodied Control.</span>
        </h3>
      </div>

      <p data-anim="desc" class="text-sm sm:text-base lg:text-lg leading-[1.55] text-[#334155] max-w-2xl">
        {{ motionSentence }}
      </p>

      <div data-anim="stage" class="space-y-4">
        <div class="relative rounded-2xl border border-slate-200 bg-[#F4F7FB] shadow-[0_18px_44px_-24px_rgba(15,23,42,0.14)] overflow-hidden">
          <MotionVisual ref="motionVisualRef" :scroll-progress="0" />
        </div>

        <div class="flex items-center gap-2 overflow-x-auto no-scrollbar">
          <span
            v-for="chip in motionChips"
            :key="`mob-mot-${chip}`"
            class="shrink-0 inline-flex items-center rounded-full bg-[#F4F7FB] border border-slate-200 px-3 py-1.5 sm:px-4 sm:py-2 font-sans text-xs sm:text-sm font-medium text-[#0F172A] whitespace-nowrap"
          >
            <span class="w-1.5 h-1.5 rounded-full bg-[#0284C7] mr-1.5 shrink-0" aria-hidden="true" />
            {{ chip }}
          </span>
        </div>

        <div>
          <RouterLink
            :to="motionMod.routePath"
            class="group inline-flex items-center justify-center gap-2 min-h-[40px] sm:min-h-[44px] px-3 py-1.5 sm:px-4 sm:py-2 rounded-xl bg-[#0284C7] text-white text-xs sm:text-sm font-semibold shadow-sm hover:bg-[#0369A1] transition-all duration-200"
          >
            <ScrambleText text="Explore More" />
            <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
          </RouterLink>
        </div>
      </div>
    </div>
  </div>
</template>
