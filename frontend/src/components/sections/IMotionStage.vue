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
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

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
const motionStickyRef = ref<HTMLElement | null>(null);
const motionVisualRef = ref<InstanceType<typeof MotionVisual> | null>(null);
const scrollProgress = ref(0);

const useStickyStage = ref(!prefersReducedMotionNow());
const stageWidth = ref(typeof window !== 'undefined' ? window.innerWidth : 1440);
const stageHeight = ref(typeof window !== 'undefined' ? window.innerHeight : 900);

const stageAspect = computed(() =>
  stageHeight.value > 0 ? stageWidth.value / stageHeight.value : 16 / 9,
);
const isShortLandscape = computed(
  () => stageHeight.value <= 540 && stageWidth.value > stageHeight.value,
);
const useTwoColumnLayout = computed(
  () =>
    !isShortLandscape.value &&
    (stageWidth.value >= 1024 || (stageWidth.value >= 740 && stageAspect.value >= 1.15)),
);

/**
 * Keep Physical AI heading, description, and prototype controls crisp at full opacity: 1
 * throughout the sticky track so there is never an empty white void before Modular Architecture.
 */
const motionStageOpacityStyle = computed<CSSProperties>(() => {
  if (!useStickyStage.value) return {};
  return { opacity: '1' };
});

let stickyTrigger: ScrollTrigger | null = null;
let stageResizeObserver: ResizeObserver | null = null;
const cleanups: Array<() => void> = [];

function syncStageDimensions(): void {
  const el = motionStickyRef.value;
  if (el && el.clientWidth > 0 && el.clientHeight > 0) {
    stageWidth.value = el.clientWidth;
    stageHeight.value = el.clientHeight;
  } else if (typeof window !== 'undefined') {
    stageWidth.value = window.innerWidth;
    stageHeight.value = window.innerHeight;
  }
}

onMounted(() => {
  syncStageDimensions();
  if (typeof window !== 'undefined') {
    window.addEventListener('resize', syncStageDimensions, { passive: true });
    window.addEventListener('orientationchange', syncStageDimensions, { passive: true });
    cleanups.push(() => {
      window.removeEventListener('resize', syncStageDimensions);
      window.removeEventListener('orientationchange', syncStageDimensions);
    });
  }

  if (motionStickyRef.value && typeof ResizeObserver !== 'undefined') {
    stageResizeObserver = new ResizeObserver(() => {
      syncStageDimensions();
    });
    stageResizeObserver.observe(motionStickyRef.value);
    cleanups.push(() => {
      stageResizeObserver?.disconnect();
      stageResizeObserver = null;
    });
  }

  const motionUnreg = registerModuleAnchor('physical-ai', () => {
    if (useStickyStage.value && motionTrackRef.value) {
      return getStickyTrackScrollY(motionTrackRef.value, 0.28);
    }
    return document.getElementById('physical-ai');
  });
  cleanups.push(motionUnreg);

  if (prefersReducedMotionNow() || !motionTrackRef.value) {
    useStickyStage.value = false;
    return;
  }

  useStickyStage.value = true;
  const trackEl = motionTrackRef.value;

  // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false) across all viewports
  stickyTrigger = ScrollTrigger.create({
    trigger: trackEl,
    start: 'top top',
    end: 'bottom bottom',
    scrub: 0.75,
    pin: false,
    invalidateOnRefresh: true,
    onUpdate: (self) => {
      scrollProgress.value = self.progress;
    },
  });

  void nextTick(() => {
    syncStageDimensions();
    ScrollTrigger.refresh();
  });
});

onUnmounted(() => {
  stickyTrigger?.kill();
  stickyTrigger = null;
  cleanups.forEach((fn) => fn());
  cleanups.length = 0;
});
</script>

<template>
  <!-- Dedicated Crisp White (#FFFFFF) Stage (Natural Auto-Height Clearance on Portrait Phones; Sticky 100svh on Landscape/Desktop/4K) -->
  <div
    id="physical-ai"
    ref="motionTrackRef"
    :data-unified-section="!useStickyStage ? 'true' : undefined"
    class="scroll-mt-20 relative z-[45] bg-white border-t border-slate-200 text-[#0F172A] overflow-x-clip"
    :class="
      useStickyStage && (useTwoColumnLayout || isShortLandscape)
        ? 'h-[135svh] lg:h-[148vh]'
        : 'py-12 pb-16 sm:py-16'
    "
  >
    <!-- Unified Stage (Sticky 100svh on Desktop/Landscape; Natural Non-Clipping Flow on Portrait Phones) -->
    <div
      v-if="useStickyStage"
      ref="motionStickyRef"
      class="relative z-10 w-full bg-white overflow-x-clip"
      :class="
        useTwoColumnLayout || isShortLandscape
          ? 'sticky top-0 h-[100svh] min-h-[100svh] flex items-center'
          : 'relative h-auto'
      "
      :style="
        useTwoColumnLayout || isShortLandscape
          ? {
              paddingTop: isShortLandscape
                ? 'calc(3.75rem + env(safe-area-inset-top, 0px))'
                : 'calc(4.25rem + env(safe-area-inset-top, 0px))',
              paddingBottom: isShortLandscape
                ? 'max(0.5rem, env(safe-area-inset-bottom, 0px))'
                : 'max(0.75rem, env(safe-area-inset-bottom, 0px))',
            }
          : undefined
      "
    >
      <div class="taikisha-container relative z-10 w-full" :style="motionStageOpacityStyle">
        <!-- SHORT LANDSCAPE PHONES (<= 540px tall): Compact 1.1fr / 1fr Split -->
        <div
          v-if="isShortLandscape"
          class="grid grid-cols-[1.1fr_1fr] gap-3.5 items-center"
        >
          <div class="relative rounded-2xl border border-slate-200 bg-[#F4F7FB] shadow-[0_18px_44px_-24px_rgba(15,23,42,0.14)] overflow-hidden">
            <MotionVisual ref="motionVisualRef" :scroll-progress="scrollProgress" :compact-landscape="true" />
          </div>

          <div class="space-y-2 min-w-0">
            <p class="font-sans text-[10px] font-semibold uppercase tracking-[0.13em] text-[#0284C7]">
              02 · PHYSICAL AI
            </p>
            <h3 class="font-display text-fluid-h3 font-bold leading-[1.06] tracking-[-0.03em]">
              <span class="text-[#64748B]">Physical AI — </span>
              <span class="text-[#0F172A]">Embodied Control.</span>
            </h3>
            <p class="text-fluid-body text-[#334155] line-clamp-2">
              {{ motionSentence }}
            </p>
            <div class="flex flex-wrap items-center gap-1.5">
              <span
                v-for="chip in motionChips"
                :key="`land-mot-${chip}`"
                class="inline-flex items-center rounded-full bg-[#F4F7FB] border border-slate-200 px-2.5 py-1 font-sans text-[11px] font-medium text-[#0F172A]"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-[#0284C7] mr-1.5 shrink-0" aria-hidden="true" />
                {{ chip }}
              </span>
            </div>
            <div class="pt-0.5">
              <RouterLink
                :to="motionMod.routePath"
                class="group inline-flex items-center justify-center gap-2 min-h-[38px] px-3 py-1.5 rounded-xl bg-[#0284C7] text-white text-xs font-semibold shadow-sm hover:bg-[#0369A1] transition-all duration-200"
              >
                <ScrambleText text="Explore More" />
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
              </RouterLink>
            </div>
          </div>
        </div>

        <!-- PORTRAIT PHONES & NARROW TABLETS: 3D Visual Frame on Top + Crisp Non-Overlapping Text/Controls Below -->
        <div
          v-else-if="!useTwoColumnLayout"
          class="flex flex-col gap-3 sm:gap-4"
        >
          <div class="relative rounded-2xl border border-slate-200 bg-[#F4F7FB] shadow-[0_18px_44px_-24px_rgba(15,23,42,0.14)] overflow-hidden">
            <MotionVisual ref="motionVisualRef" :scroll-progress="scrollProgress" />
          </div>

          <div class="space-y-2 sm:space-y-2.5">
            <p class="font-sans text-[11px] sm:text-xs font-semibold uppercase tracking-[0.14em] text-[#0284C7]">
              02 · PHYSICAL AI
            </p>

            <h3 class="font-display text-fluid-h3 font-bold leading-[1.08] tracking-[-0.03em]">
              <span class="text-[#64748B]">Physical AI — </span>
              <span class="text-[#0F172A]">Embodied Control.</span>
            </h3>

            <p class="text-fluid-body leading-snug text-[#334155]">
              {{ motionSentence }}
            </p>

            <div class="flex flex-wrap items-center gap-2">
              <span
                v-for="chip in motionChips"
                :key="`mob-mot-${chip}`"
                class="inline-flex items-center rounded-full bg-[#F4F7FB] border border-slate-200 px-3 py-1.5 font-sans text-xs font-medium text-[#0F172A]"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-[#0284C7] mr-1.5 shrink-0" aria-hidden="true" />
                {{ chip }}
              </span>
            </div>

            <div class="pt-0.5">
              <RouterLink
                :to="motionMod.routePath"
                class="group inline-flex items-center justify-center gap-2 min-h-[44px] px-4 py-2 rounded-xl bg-[#0284C7] text-white text-xs sm:text-sm font-semibold shadow-sm hover:bg-[#0369A1] transition-all duration-200"
              >
                <ScrambleText text="Explore More" />
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
              </RouterLink>
            </div>
          </div>
        </div>

        <!-- TABLET LANDSCAPE / UNFOLDED FOLDABLES / LAPTOPS / DESKTOPS / 4K LEDS: 8 / 4 Split -->
        <div v-else class="grid grid-cols-12 gap-6 lg:gap-8 xl:gap-12 items-center">
          <!-- Left 8 Cols: Clean Light #F4F7FB 3D Studio Viewport -->
          <div class="col-span-7 lg:col-span-8">
            <div class="relative rounded-[24px] border border-slate-200 bg-[#F4F7FB] shadow-[0_22px_52px_-28px_rgba(15,23,42,0.16)] overflow-hidden">
              <MotionVisual ref="motionVisualRef" :scroll-progress="scrollProgress" />
            </div>
          </div>

          <!-- Right 4 Cols: Decluttered Eyebrow + Title + 1 Sentence + 3 Keyword Tags + Explore More CTA -->
          <div class="col-span-5 lg:col-span-4 space-y-[clamp(0.75rem,2.2svh,1.5rem)]">
            <p class="font-sans text-xs sm:text-sm font-medium uppercase tracking-[0.14em] text-[#0284C7]">
              02 · PHYSICAL AI
            </p>

            <RevealText
              tag="h3"
              sticky
              :lines="motionHeadlineLines"
              class="font-display text-fluid-h3 font-bold"
            />

            <p class="text-fluid-body text-[#334155]">
              {{ motionSentence }}
            </p>

            <!-- 3 Minimal Keyword Chips -->
            <div class="flex flex-wrap items-center gap-2 pt-0.5">
              <span
                v-for="chip in motionChips"
                :key="chip"
                class="inline-flex items-center rounded-full bg-[#F4F7FB] border border-slate-200 px-3 py-1.5 sm:px-3.5 sm:py-1.5 font-sans text-xs sm:text-sm font-medium text-[#0F172A]"
              >
                <span class="w-2 h-2 rounded-full bg-[#0284C7] mr-2 shrink-0" aria-hidden="true" />
                {{ chip }}
              </span>
            </div>

            <!-- Primary Explore More CTA -->
            <div class="pt-1">
              <RouterLink
                :to="motionMod.routePath"
                class="group inline-flex items-center justify-center gap-2 min-h-[44px] px-4 py-2 sm:px-5 rounded-xl bg-[#0284C7] text-white text-xs sm:text-sm font-semibold shadow-sm hover:bg-[#0369A1] hover:-translate-y-0.5 transition-all duration-200"
              >
                <ScrambleText text="Explore More" />
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
              </RouterLink>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Reduced-Motion Fallback Only -->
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

      <p data-anim="desc" class="text-fluid-body text-[#334155] max-w-2xl">
        {{ motionSentence }}
      </p>

      <div data-anim="stage" class="space-y-4">
        <div class="relative rounded-2xl border border-slate-200 bg-[#F4F7FB] shadow-[0_18px_44px_-24px_rgba(15,23,42,0.14)] overflow-hidden">
          <MotionVisual ref="motionVisualRef" :scroll-progress="0" />
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <span
            v-for="chip in motionChips"
            :key="`rm-mot-${chip}`"
            class="inline-flex items-center rounded-full bg-[#F4F7FB] border border-slate-200 px-3 py-1.5 sm:px-4 sm:py-2 font-sans text-xs sm:text-sm font-medium text-[#0F172A]"
          >
            <span class="w-1.5 h-1.5 rounded-full bg-[#0284C7] mr-1.5 shrink-0" aria-hidden="true" />
            {{ chip }}
          </span>
        </div>

        <div>
          <RouterLink
            :to="motionMod.routePath"
            class="group inline-flex items-center justify-center gap-2 min-h-[44px] px-4 py-2 rounded-xl bg-[#0284C7] text-white text-xs sm:text-sm font-semibold shadow-sm hover:bg-[#0369A1] transition-all duration-200"
          >
            <ScrambleText text="Explore More" />
            <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
          </RouterLink>
        </div>
      </div>
    </div>
  </div>
</template>
