<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, type CSSProperties } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import XrInterior3D from '@/components/visuals/XrInterior3D.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import ScrambleText from '@/components/common/ScrambleText.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import {
  animateScrollTo,
  getStickyTrackScrollY,
  registerModuleAnchor,
  scrollToTarget,
  setXrFullScreenActive,
} from '@/composables/useLenisScroll';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

const { research } = useSiteContent();

const xrMod = computed(
  () =>
    research.value.find((m) => m.id === 'xr') ?? {
      id: 'xr' as const,
      routePath: '/research/xr',
      stageSentence:
        'Full-scale 1:1 CAD plant walkthroughs for commissioning reviews, LOTO safety training, and maintenance rehearsal.',
      chips: ['1:1 CAD Twin', 'LOTO Safety', 'On-Premise VR'] as [string, string, string],
    },
);

const xrSentence = computed(
  () =>
    xrMod.value.stageSentence ||
    'Full-scale 1:1 CAD plant walkthroughs for commissioning reviews, LOTO safety training, and maintenance rehearsal.',
);

const xrChips = computed<string[]>(() =>
  xrMod.value.chips && xrMod.value.chips.length === 3
    ? xrMod.value.chips
    : ['1:1 CAD Twin', 'LOTO Safety', 'On-Premise VR'],
);

const xrHeadlineLines: RevealLineSpec[] = [
  { text: 'XR — Spatial', class: 'text-[#FFFFFF]' },
  { text: 'Plant Walkthrough.', class: 'text-[#38BDF8]' },
];

const xrTrackRef = ref<HTMLElement | null>(null);
const xrStickyRef = ref<HTMLElement | null>(null);
const xrVisualRef = ref<InstanceType<typeof XrInterior3D> | null>(null);

const useStickyExperience = ref(!prefersReducedMotionNow());
const stageW = ref(typeof window !== 'undefined' ? window.innerWidth : 1440);
const stageH = ref(typeof window !== 'undefined' ? window.innerHeight : 900);
const viewportAspect = computed(() =>
  stageH.value > 0 ? Math.max(0.42, Math.min(2.8, stageW.value / stageH.value)) : 16 / 9,
);
const isShortLandscape = computed(
  () => stageH.value <= 540 && stageW.value > stageH.value,
);
const isPortraitViewport = computed(
  () => !isShortLandscape.value && viewportAspect.value < 1.05,
);

const xrScrollProgress = ref(0);
const xrExpansion = ref(0);
const xrHudOpacity = ref(0);
const xrCameraProgress = ref(0.08);
const restHoverY = ref(0);

let stickyTrigger: ScrollTrigger | null = null;
let tickerFn: ((time: number, deltaTime: number) => void) | null = null;
let stageResizeObserver: ResizeObserver | null = null;
let exitingViaButton = false;
let exitResetTimer: number | null = null;
let cancelExitScroll: (() => void) | null = null;
const cleanups: Array<() => void> = [];

// Realistic Meta Quest 3 Interior Visor Vector Geometry (800 x 500 CAD design space, optical center at 400, 242)
const QUEST_OUTER_SHELL_PATH =
  'M 118 118 C 166 64, 634 64, 682 118 C 724 166, 728 326, 680 378 C 636 426, 540 434, 466 408 C 430 395, 370 395, 334 408 C 260 434, 164 426, 120 378 C 72 326, 76 166, 118 118 Z';
const QUEST_CUSHION_OUTER_PATH =
  'M 134 128 C 180 78, 620 78, 666 128 C 706 172, 708 320, 664 368 C 624 412, 534 422, 468 388 C 436 372, 418 338, 400 338 C 382 338, 364 372, 332 388 C 266 422, 176 412, 136 368 C 92 320, 94 172, 134 128 Z';
const QUEST_CHAMBER_PATH =
  'M 156 144 C 196 102, 604 102, 644 144 C 678 180, 680 306, 642 346 C 608 382, 532 390, 474 362 C 444 348, 422 318, 400 318 C 378 318, 356 348, 326 362 C 268 390, 192 382, 158 346 C 120 306, 122 180, 156 144 Z';
const QUEST_LEFT_LENS_PATH =
  'M 268 152 C 330 152, 368 178, 372 232 C 375 278, 354 316, 314 326 C 276 335, 214 334, 184 302 C 160 276, 160 212, 188 180 C 210 156, 236 152, 268 152 Z';
const QUEST_RIGHT_LENS_PATH =
  'M 532 152 C 470 152, 432 178, 428 232 C 425 278, 446 316, 486 326 C 524 335, 586 334, 616 302 C 640 276, 640 212, 612 180 C 590 156, 564 152, 532 152 Z';

const QUEST_SHELL_CUTOUT_PATH = `${QUEST_OUTER_SHELL_PATH} ${QUEST_LEFT_LENS_PATH} ${QUEST_RIGHT_LENS_PATH}`;
const QUEST_CUSHION_CUTOUT_PATH = `${QUEST_CUSHION_OUTER_PATH} ${QUEST_LEFT_LENS_PATH} ${QUEST_RIGHT_LENS_PATH}`;
const QUEST_CHAMBER_CUTOUT_PATH = `${QUEST_CHAMBER_PATH} ${QUEST_LEFT_LENS_PATH} ${QUEST_RIGHT_LENS_PATH}`;

function updateViewportDimensions(): void {
  const stickyEl = xrStickyRef.value;
  if (stickyEl && stickyEl.clientWidth > 0 && stickyEl.clientHeight > 0) {
    stageW.value = stickyEl.clientWidth;
    stageH.value = stickyEl.clientHeight;
  } else if (typeof window !== 'undefined' && window.innerHeight > 0) {
    stageW.value = window.innerWidth;
    stageH.value = window.innerHeight;
  }
}

function easeOutPower1(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return 1 - (1 - x) * (1 - x);
}

function easeInOutSine(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return -(Math.cos(Math.PI * x) - 1) / 2;
}

function easeInOutPower2(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2;
}

function easeInOutCubic(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
}

/**
 * Pixel-Locked Meta Quest Interior Visor Transform (Shared Identically by ClipPath & Layered Visor SVG):
 * - Desktop / Tablet Landscape / 4K LED: Resting cleanly on right half -> glides to center & zooms onto eyes -> full 100vw x 100svh
 * - Short Landscape Phone: Compact side-by-side split inside 100svh
 * - Portrait Phone: Visual-on-top resting cleanly in upper zone (below safe-area header), copy cleanly below
 */
const visorLayout = computed(() => {
  // xrExpansion is already eased once via easeInOutPower2 — keep single easing so midpoint never spikes
  const raw = Math.max(0, Math.min(1, xrExpansion.value));
  const e = raw;
  const w = Math.max(320, stageW.value);
  const h = Math.max(320, stageH.value);
  const portrait = isPortraitViewport.value;
  const shortLand = isShortLandscape.value;

  // True aspect-preserving base scale so the Meta Quest silhouette never stretches or distorts
  const baseWidth = portrait
    ? Math.min(w * 0.92, h * 0.52)
    : shortLand
      ? Math.min(w * 0.44, h * 0.78)
      : Math.min(w * 0.46, h * 0.84, 920);
  const baseScale = baseWidth / 800;

  // Gradual "Put-On / Take-Off" zoom curve (1.0x -> 3.4x toward viewer)
  const zoomFactor = 1 + Math.pow(e, 1.18) * 2.4;
  const scale = baseScale * zoomFactor;

  const restCx = portrait ? w * 0.5 : shortLand ? w * 0.73 : w * 0.72;
  const restCy = portrait ? Math.max(150, h * 0.32) : shortLand ? h * 0.54 : h * 0.52;
  const centerT = easeInOutSine(Math.min(1, raw * 1.12));

  const cx = restCx + (w * 0.5 - restCx) * centerT;
  const cy = restCy + (h * 0.5 - restCy) * centerT + restHoverY.value * (1 - e);

  // Align optical center (400, 242) of the 800x500 design space to (cx, cy)
  const tx = cx - 400 * scale;
  const ty = cy - 242 * scale;

  // Seamless panoramic stereo lens merge across nose bridge (initiates strictly inside opaque optical chamber as frame dissolves)
  const mergeT = easeInOutCubic(Math.max(0, Math.min(1, (raw - 0.42) / 0.52)));
  const startMergeW = 64 * scale;
  const startMergeH = 120 * scale;
  const mergeW = mergeT > 0.001 ? startMergeW + (w * 1.16 - startMergeW) * mergeT : 0;
  const mergeH = mergeT > 0.001 ? startMergeH + (h * 1.16 - startMergeH) * mergeT : 0;
  const mergeR = Math.max(0, Math.min(mergeW, mergeH) * 0.44 * (1 - Math.pow(mergeT, 1.35)));

  // Fade the headset frame gradually around peripheral vision (raw: 0.42 -> 0.88)
  const frameOpacity = raw < 0.42 ? 1 : Math.max(0, 1 - easeInOutSine((raw - 0.42) / 0.46));

  return {
    tx,
    ty,
    scale,
    svgTransform: `translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${scale.toFixed(4)})`,
    cssTransform: `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0) scale(${scale.toFixed(4)})`,
    mergeActive: mergeT > 0.001,
    mergeX: cx - mergeW * 0.5,
    mergeY: cy - mergeH * 0.5,
    mergeW,
    mergeH,
    mergeR,
    frameOpacity,
  };
});

const xrClipLayerStyle = computed<CSSProperties>(() => {
  if (!useStickyExperience.value) return {};
  if (xrExpansion.value >= 0.95) {
    return {
      clipPath: 'none',
    };
  }
  return {
    clipPath: 'url(#xr-quest-lens-clip)',
  };
});

/**
 * Meta Quest "Put-On / Take-Off" Scroll Choreography with Dedicated 35% Slow Exit Phase:
 *   0.00 -> 0.20 : Smooth zoom from Meta Quest dual-lens visor into full-screen 100vw x 100svh
 *                  (copy fades out 0.03 -> 0.11; visor zooms in 0.04 -> 0.20; dock fades in 0.16 -> 0.23)
 *   0.20 -> 0.65 : Comfortable dwell inside full-screen experience (Walkthrough / Maintenance / Safety)
 *   0.65 -> 1.00 : Dedicated 35% Slow, Gentle Exit Transition:
 *                  (1) 0.65 -> 0.74: Gently fade out high-contrast bottom mode dock FIRST (power1.out)
 *                  (2) 0.74 -> 0.95: Slowly pull 3D plant back into Meta Quest dual-lens bezel (power2.inOut)
 *                  (3) 0.86 -> 0.95: Borderless XR copy fades calmly back in
 *                  (4) 0.95 -> 1.00: Calm settle in resting visor view before sticky container releases
 */
const xrNarrativeStyle = computed<CSSProperties>(() => {
  if (!useStickyExperience.value) return {};
  const p = xrScrollProgress.value;
  const portrait = isPortraitViewport.value;

  let opacity = 1;
  let shift = 0;

  if (p <= 0.03) {
    opacity = 1;
    shift = 0;
  } else if (p < 0.11) {
    const t = easeInOutSine((p - 0.03) / 0.08);
    opacity = 1 - t;
    shift = -t * 16;
  } else if (p < 0.85) {
    opacity = 0;
    shift = -16;
  } else if (p < 0.92) {
    const t = easeInOutSine((p - 0.85) / 0.07);
    opacity = t;
    shift = -(1 - t) * 16;
  } else if (p < 0.96) {
    opacity = 1;
    shift = 0;
  } else {
    // Cleanly fade out XR narrative right before sticky releases so dark pills never ride behind Navbar into Physical AI
    const t = easeInOutSine((p - 0.96) / 0.038);
    opacity = Math.max(0, 1 - t);
    shift = -t * 14;
  }

  const transform = portrait
    ? `translate3d(0, ${shift.toFixed(1)}px, 0)`
    : `translate3d(${shift.toFixed(1)}px, -50%, 0)`;

  return {
    opacity: opacity.toFixed(3),
    transform,
    pointerEvents: opacity > 0.35 ? 'auto' : 'none',
  };
});

function jumpToXrExpanded(): void {
  if (useStickyExperience.value && xrTrackRef.value) {
    const targetY = getStickyTrackScrollY(xrTrackRef.value, 0.42);
    scrollToTarget(targetY, { offset: 0, duration: 0.95 });
  } else {
    xrVisualRef.value?.openFullscreen();
  }
}

function exitXrWalkthrough(): void {
  if (cancelExitScroll) {
    cancelExitScroll();
    cancelExitScroll = null;
  }
  if (exitResetTimer !== null) {
    window.clearTimeout(exitResetTimer);
    exitResetTimer = null;
  }

  const physEl = document.getElementById('physical-ai');
  const trackEndY = xrTrackRef.value ? getStickyTrackScrollY(xrTrackRef.value, 1.0) : null;
  const physTopY = physEl
    ? Math.max(0, Math.round(physEl.getBoundingClientRect().top + window.scrollY - 64))
    : null;

  // Ensure the scroll travels smoothly through the full 65%->100% XRStage exit scrub range
  // and settles cleanly at the top of Physical AI (never snapping past the Meta Quest pull-out)
  const targetY =
    physTopY !== null && trackEndY !== null
      ? Math.max(trackEndY, physTopY)
      : (physTopY ?? trackEndY);

  if (targetY === null) {
    return;
  }

  if (!useStickyExperience.value || prefersReducedMotionNow()) {
    scrollToTarget(targetY, { offset: 0, immediate: true });
    return;
  }

  const exitDuration =
    typeof window !== 'undefined' && window.innerWidth >= 1024 ? 1.7 : 1.65;

  exitingViaButton = true;
  const finishExit = () => {
    if (exitResetTimer !== null) {
      window.clearTimeout(exitResetTimer);
      exitResetTimer = null;
    }
    cancelExitScroll = null;
    // Allow 140ms settle after scroll completes before restoring ultra-gentle idle scrub damping
    exitResetTimer = window.setTimeout(() => {
      exitingViaButton = false;
      exitResetTimer = null;
    }, 140);
  };

  cancelExitScroll = animateScrollTo(targetY, {
    offset: 0,
    duration: exitDuration,
    easing: easeInOutPower2,
    gsapEase: 'power2.inOut',
    onComplete: finishExit,
  });

  // Safety fallback in case Lenis scroll is interrupted mid-flight by wheel/trackpad
  exitResetTimer = window.setTimeout(() => {
    exitingViaButton = false;
    cancelExitScroll = null;
    exitResetTimer = null;
  }, Math.round(exitDuration * 1000) + 320);
}

onMounted(() => {
  updateViewportDimensions();
  window.addEventListener('resize', updateViewportDimensions, { passive: true });
  cleanups.push(() => window.removeEventListener('resize', updateViewportDimensions));

  if (xrStickyRef.value && typeof ResizeObserver !== 'undefined') {
    stageResizeObserver = new ResizeObserver(() => {
      updateViewportDimensions();
    });
    stageResizeObserver.observe(xrStickyRef.value);
    cleanups.push(() => {
      stageResizeObserver?.disconnect();
      stageResizeObserver = null;
    });
  }

  const xrUnreg = registerModuleAnchor('xr', () => {
    if (useStickyExperience.value && xrTrackRef.value) {
      return getStickyTrackScrollY(xrTrackRef.value, 0.015);
    }
    return document.getElementById('xr');
  });
  cleanups.push(xrUnreg);

  if (prefersReducedMotionNow() || !xrTrackRef.value) {
    useStickyExperience.value = false;
    return;
  }

  const trackEl = xrTrackRef.value;
  useStickyExperience.value = true;
  updateViewportDimensions();

  // Scrubbed smooth scroll interpolation (GSAP scrub: 1.5 + gentler exit frame damping)
  let targetProgress = 0;
  let smoothedProgress = 0;

  // Entry 0.04 -> 0.20 (power2.inOut) | Dwell 0.20 -> 0.74 | Slow Exit Pull-Out 0.74 -> 0.95 (power2.inOut) | Settle 0.95 -> 1.00
  const computeExpansionFromProgress = (p: number): number => {
    if (p <= 0.04) return 0;
    if (p < 0.2) return easeInOutPower2((p - 0.04) / 0.16);
    if (p <= 0.74) return 1;
    if (p < 0.95) return 1 - easeInOutPower2((p - 0.74) / 0.21);
    return 0;
  };

  // Stage 1 of Exit (0.65 -> 0.74): Gently fade out bottom mode dock FIRST (power1.out) before lens pull-out begins
  const computeHudOpacityFromProgress = (p: number): number => {
    if (p <= 0.16) return 0;
    if (p < 0.23) return easeInOutSine((p - 0.16) / 0.07);
    if (p <= 0.65) return 1;
    if (p < 0.74) return 1 - easeOutPower1((p - 0.65) / 0.09);
    return 0;
  };

  const computeCameraFromProgress = (p: number): number => {
    if (p <= 0.04) return 0.08 + (p / 0.04) * 0.04;
    if (p < 0.2) return 0.12 + easeInOutSine((p - 0.04) / 0.16) * 0.36;
    if (p <= 0.74) return 0.48 + ((p - 0.2) / 0.54) * 0.42;
    if (p < 0.95) return 0.9 - easeInOutSine((p - 0.74) / 0.21) * 0.76;
    return 0.14 - ((p - 0.95) / 0.05) * 0.04;
  };

  tickerFn = (time: number, deltaTime: number) => {
    const frames = Math.min(2.5, Math.max(0.25, deltaTime / 16.6667));
    // Extra-gentle damping across manual scroll exit; tight real-time tracking during eased Exit XR tween
    const inExitWindow = smoothedProgress >= 0.63 || targetProgress >= 0.65;
    const baseDamp = exitingViaButton ? 0.24 : inExitWindow ? 0.036 : 0.052;
    const alpha = 1 - Math.pow(1 - baseDamp, frames);
    const diff = targetProgress - smoothedProgress;

    if (Math.abs(diff) > 0.0002) {
      smoothedProgress += diff * alpha;
    } else {
      smoothedProgress = targetProgress;
    }

    // Gentle weightless headset float while resting (damps cleanly to 0 during put-on zoom)
    restHoverY.value = Math.sin(time * 1.45) * 3.2;

    const exp = computeExpansionFromProgress(smoothedProgress);
    xrScrollProgress.value = smoothedProgress;
    xrExpansion.value = exp;
    xrHudOpacity.value = computeHudOpacityFromProgress(smoothedProgress);
    xrCameraProgress.value = computeCameraFromProgress(smoothedProgress);
    setXrFullScreenActive(exp >= 0.72);
  };

  gsap.ticker.add(tickerFn);

  stickyTrigger = ScrollTrigger.create({
    trigger: trackEl,
    start: 'top top',
    end: 'bottom bottom',
    scrub: 1.5,
    pin: false,
    invalidateOnRefresh: true,
    onUpdate: (self) => {
      targetProgress = self.progress;
    },
    onLeave: () => {
      targetProgress = 1;
    },
    onLeaveBack: () => {
      targetProgress = 0;
    },
  });

  void nextTick(() => {
    updateViewportDimensions();
    ScrollTrigger.refresh();
    xrVisualRef.value?.syncViewportSize();
  });
});

onUnmounted(() => {
  setXrFullScreenActive(false);
  if (cancelExitScroll) {
    cancelExitScroll();
    cancelExitScroll = null;
  }
  if (exitResetTimer !== null) {
    window.clearTimeout(exitResetTimer);
    exitResetTimer = null;
  }
  if (tickerFn) {
    gsap.ticker.remove(tickerFn);
    tickerFn = null;
  }
  stickyTrigger?.kill();
  stickyTrigger = null;
  cleanups.forEach((fn) => fn());
  cleanups.length = 0;
});
</script>

<template>
  <!-- XR (Extended Reality) — Authentic Meta Quest Dual-Lens Immersion (Mobile 260svh / Desktop 440vh) -->
  <div
    id="xr"
    ref="xrTrackRef"
    class="scroll-mt-20 relative z-[10] isolate bg-[#0B111E] overflow-x-clip"
    :class="useStickyExperience ? 'h-[260svh] lg:h-[440vh]' : 'py-10 md:py-20'"
  >
    <!-- Hidden Pixel-Exact SVG ClipPath Driving Realistic Curved Pancake Lenses + Seamless Full-Screen Merge -->
    <svg
      v-if="useStickyExperience"
      width="0"
      height="0"
      class="absolute pointer-events-none"
      aria-hidden="true"
    >
      <defs>
        <clipPath id="xr-quest-lens-clip" clipPathUnits="userSpaceOnUse">
          <path :d="QUEST_LEFT_LENS_PATH" :transform="visorLayout.svgTransform" />
          <path :d="QUEST_RIGHT_LENS_PATH" :transform="visorLayout.svgTransform" />
          <rect
            v-if="visorLayout.mergeActive"
            :x="visorLayout.mergeX"
            :y="visorLayout.mergeY"
            :width="visorLayout.mergeW"
            :height="visorLayout.mergeH"
            :rx="visorLayout.mergeR"
            :ry="visorLayout.mergeR"
          />
        </clipPath>
      </defs>
    </svg>

    <!-- Unified Sticky Meta Quest Interior Visor "Put-On / Take-Off" Immersion (100svh Full-Bleed Everywhere) -->
    <div
      v-if="useStickyExperience"
      ref="xrStickyRef"
      class="relative w-full bg-[#0B111E] sticky top-0 h-[100svh] min-h-[100svh] overflow-clip z-20"
    >
      <div class="relative w-full h-full bg-[#0B111E]">
        <!-- Subtle Ambient Radial Depth Glow Behind Visor -->
        <div
          class="pointer-events-none absolute inset-0 z-0"
          :style="{
            background: isPortraitViewport
              ? 'radial-gradient(circle at 50% 32%, rgba(38, 120, 197, 0.24) 0%, rgba(11, 17, 30, 0) 58%)'
              : 'radial-gradient(circle at 72% 52%, rgba(38, 120, 197, 0.2) 0%, rgba(11, 17, 30, 0) 58%)',
          }"
          aria-hidden="true"
        />

        <!-- Completely Borderless XR Editorial Copy Directly on #0B111E (Visual-on-Top on Portrait Phones, Side-by-Side on Landscape/Desktop) -->
        <div class="taikisha-container relative h-full pointer-events-none z-30">
          <div
            class="absolute"
            :class="
              isPortraitViewport
                ? 'inset-x-5 sm:inset-x-8 space-y-2.5 sm:space-y-3.5'
                : isShortLandscape
                  ? 'left-5 top-1/2 w-[45%] max-w-[440px] space-y-2'
                  : 'left-8 xl:left-16 top-1/2 w-[42%] max-w-[540px] space-y-5'
            "
            :style="[
              xrNarrativeStyle,
              isPortraitViewport
                ? { bottom: 'calc(1.25rem + env(safe-area-inset-bottom, 0px))' }
                : {},
            ]"
          >
            <p class="font-sans text-xs sm:text-sm font-semibold uppercase tracking-[0.14em] text-[#38BDF8]">
              01 · EXTENDED REALITY
            </p>

            <RevealText
              tag="h3"
              sticky
              :lines="xrHeadlineLines"
              class="font-display font-bold leading-[1.06] tracking-[-0.03em] text-fluid-h3"
            />

            <p class="text-[#E2E8F0] leading-[1.58] text-fluid-body">
              {{ xrSentence }}
            </p>

            <!-- 3 Minimal Keyword Chips (Always Flex-Wrap — Zero Right-Edge Clipping) -->
            <div
              v-if="!isShortLandscape"
              class="flex flex-wrap items-center gap-2 pt-0.5"
            >
              <span
                v-for="chip in xrChips"
                :key="chip"
                class="inline-flex items-center rounded-full bg-white/[0.07] border border-white/18 px-3 py-1.5 sm:px-4 sm:py-2 font-sans text-xs sm:text-sm font-medium text-white"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-[#38BDF8] mr-1.5 sm:mr-2 shrink-0" aria-hidden="true" />
                {{ chip }}
              </span>
            </div>

            <!-- Primary Explore More CTA + Put On Headset Jump -->
            <div class="pt-1 flex flex-wrap items-center gap-2.5 sm:gap-3.5">
              <RouterLink
                :to="xrMod.routePath"
                class="group inline-flex items-center justify-center gap-2 min-h-[44px] px-3.5 py-2 sm:px-5 sm:py-2.5 rounded-xl bg-[#2678C5] text-white text-xs sm:text-sm font-semibold shadow-sm hover:bg-[#1D62A3] hover:-translate-y-0.5 transition-all duration-200"
              >
                <ScrambleText text="Explore More" />
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
              </RouterLink>

              <button
                type="button"
                class="inline-flex items-center gap-2 min-h-[44px] px-3.5 py-2 sm:px-5 sm:py-2.5 rounded-xl bg-white/[0.08] border border-white/25 text-white text-xs sm:text-sm font-semibold hover:bg-white/[0.15] hover:border-[#38BDF8] transition-colors cursor-pointer"
                @click="jumpToXrExpanded"
              >
                <span>Enter Walkthrough</span>
              </button>
            </div>
          </div>
        </div>

        <!-- ONE Persistent 100vw x 100svh XrInterior3D Canvas Masked Precisely Through Curved Pancake Lenses -->
        <div
          class="absolute inset-0 w-full h-full z-10"
          :style="xrClipLayerStyle"
        >
          <div class="w-full h-full">
            <XrInterior3D
              ref="xrVisualRef"
              :scroll-progress="xrCameraProgress"
              :expansion="xrExpansion"
              :hud-opacity="xrHudOpacity"
              :clip-mode="true"
              :portrait-mode="isPortraitViewport"
              @exit-xr="exitXrWalkthrough"
            />
          </div>
        </div>

        <!-- Realistic Layered Meta Quest Interior Visor Frame (Matte-White Shell, Side/Top Straps, Cushioned Facial Interface & Nose Bridge, Curved Pancake Optics) -->
        <div
          v-if="visorLayout.frameOpacity > 0.008"
          class="pointer-events-none absolute left-0 top-0 w-[800px] h-[500px] origin-top-left z-20 will-change-transform"
          :style="{
            transform: visorLayout.cssTransform,
            opacity: visorLayout.frameOpacity.toFixed(3),
          }"
          aria-hidden="true"
        >
          <svg
            viewBox="0 0 800 500"
            width="800"
            height="500"
            class="w-full h-full overflow-visible"
          >
            <defs>
              <!-- Matte-White Outer Quest Housing Rim Gradient -->
              <linearGradient id="quest-shell-grad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#F8FAFC" />
                <stop offset="28%" stop-color="#E2E8F0" />
                <stop offset="72%" stop-color="#94A3B8" />
                <stop offset="100%" stop-color="#475569" />
              </linearGradient>

              <!-- Side Rigid Polymer Strap Gradients -->
              <linearGradient id="quest-strap-left" x1="1" y1="0" x2="0" y2="0">
                <stop offset="0%" stop-color="#CBD5E1" />
                <stop offset="55%" stop-color="#94A3B8" />
                <stop offset="100%" stop-color="#1E293B" stop-opacity="0.15" />
              </linearGradient>
              <linearGradient id="quest-strap-right" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stop-color="#CBD5E1" />
                <stop offset="55%" stop-color="#94A3B8" />
                <stop offset="100%" stop-color="#1E293B" stop-opacity="0.15" />
              </linearGradient>
              <linearGradient id="quest-strap-top" x1="0" y1="1" x2="0" y2="0">
                <stop offset="0%" stop-color="#334155" stop-opacity="0.92" />
                <stop offset="55%" stop-color="#1E293B" stop-opacity="0.55" />
                <stop offset="100%" stop-color="#0B111E" stop-opacity="0" />
              </linearGradient>

              <!-- Ergonomic Matte-Black Cushioned Facial Interface Shading -->
              <linearGradient id="quest-cushion-grad" x1="0.18" y1="0" x2="0.82" y2="1">
                <stop offset="0%" stop-color="#272D3B" />
                <stop offset="24%" stop-color="#191E2A" />
                <stop offset="68%" stop-color="#11151F" />
                <stop offset="100%" stop-color="#080B12" />
              </linearGradient>
              <linearGradient id="quest-cushion-crest" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.22" />
                <stop offset="35%" stop-color="#CBD5E1" stop-opacity="0.06" />
                <stop offset="100%" stop-color="#000000" stop-opacity="0.35" />
              </linearGradient>

              <!-- Deep Recessed Optical Chamber Well -->
              <radialGradient id="quest-chamber-grad" cx="50%" cy="46%" r="55%">
                <stop offset="0%" stop-color="#141925" />
                <stop offset="70%" stop-color="#090C13" />
                <stop offset="100%" stop-color="#04060A" />
              </radialGradient>

              <!-- Pancake Optical Lens Anti-Reflective Glass Sheen -->
              <linearGradient id="quest-lens-sheen-l" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.22" />
                <stop offset="22%" stop-color="#BAE6FD" stop-opacity="0.08" />
                <stop offset="48%" stop-color="#FFFFFF" stop-opacity="0" />
                <stop offset="82%" stop-color="#38BDF8" stop-opacity="0.04" />
                <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.14" />
              </linearGradient>
              <linearGradient id="quest-lens-sheen-r" x1="0.1" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.2" />
                <stop offset="24%" stop-color="#BAE6FD" stop-opacity="0.07" />
                <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0" />
                <stop offset="84%" stop-color="#38BDF8" stop-opacity="0.04" />
                <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.14" />
              </linearGradient>

              <!-- Soft Drop Shadow Behind Visor Silhouette -->
              <filter id="quest-drop-shadow" x="-15%" y="-15%" width="130%" height="135%">
                <feDropShadow dx="0" dy="18" stdDeviation="20" flood-color="#020617" flood-opacity="0.72" />
              </filter>
            </defs>

            <!-- 1. Subtle Top Fabric Head-Strap Receding Upward -->
            <path d="M 356 8 L 444 8 L 458 84 L 342 84 Z" fill="url(#quest-strap-top)" />
            <path d="M 366 12 L 366 78 M 434 12 L 434 78" stroke="rgba(148,163,184,0.18)" stroke-width="1.5" />

            <!-- 2. Left & Right Matte-White Rigid Side Strap Arms + Dark Hinge Anchors -->
            <path
              d="M 104 182 L 26 196 C 14 199, 8 208, 8 220 L 8 280 C 8 292, 14 301, 26 304 L 104 316 Z"
              fill="url(#quest-strap-left)"
            />
            <path
              d="M 696 182 L 774 196 C 786 199, 792 208, 792 220 L 792 280 C 792 292, 786 301, 774 304 L 696 316 Z"
              fill="url(#quest-strap-right)"
            />
            <!-- Strap Audio Port / Hinge Accents -->
            <rect x="76" y="216" width="18" height="68" rx="6" fill="#1E293B" opacity="0.85" />
            <rect x="706" y="216" width="18" height="68" rx="6" fill="#1E293B" opacity="0.85" />

            <!-- 3. Matte-White Outer Meta Quest Visor Shell Edge (Punched Cleanly at Lenses) -->
            <path
              :d="QUEST_SHELL_CUTOUT_PATH"
              fill="url(#quest-shell-grad)"
              fill-rule="evenodd"
              filter="url(#quest-drop-shadow)"
            />
            <!-- Crisp Outer Specular Rim Highlight along Top Housing Edge -->
            <path
              :d="QUEST_OUTER_SHELL_PATH"
              fill="none"
              stroke="rgba(255, 255, 255, 0.55)"
              stroke-width="2"
            />

            <!-- 4. Ergonomic Matte-Black Cushioned Facial Interface Contoured Around Nose Bridge -->
            <path
              :d="QUEST_CUSHION_CUTOUT_PATH"
              fill="url(#quest-cushion-grad)"
              fill-rule="evenodd"
            />
            <!-- Sculpted Foam Cushion Specular Crest Ring -->
            <path
              :d="QUEST_CUSHION_OUTER_PATH"
              fill="none"
              stroke="url(#quest-cushion-crest)"
              stroke-width="7"
            />

            <!-- 5. Deep Matte Recessed Interior Optical Chamber -->
            <path
              :d="QUEST_CHAMBER_CUTOUT_PATH"
              fill="url(#quest-chamber-grad)"
              fill-rule="evenodd"
            />
            <!-- Inner Chamber Subtle Step Rim -->
            <path
              :d="QUEST_CHAMBER_PATH"
              fill="none"
              stroke="rgba(148, 163, 184, 0.16)"
              stroke-width="1.5"
            />

            <!-- Soft Silicone Nose-Bridge Light-Blocker Wings -->
            <path
              d="M 358 358 C 374 340, 386 326, 400 326 C 414 326, 426 340, 442 358 C 428 346, 414 340, 400 340 C 386 340, 372 346, 358 358 Z"
              fill="#07090F"
              stroke="rgba(148, 163, 184, 0.18)"
              stroke-width="1.2"
            />

            <!-- Center Brow Proximity Sensor Pill & Subtle IPD Dial Detail -->
            <rect x="386" y="130" width="28" height="14" rx="7" fill="#05070C" stroke="rgba(148,163,184,0.28)" stroke-width="1.2" />
            <circle cx="400" cy="137" r="3.6" fill="#1E293B" stroke="#38BDF8" stroke-opacity="0.45" stroke-width="1" />

            <!-- 6. Left Curved Optical Pancake Lens Barrel, Inner Vignette & Anti-Reflective Sheen -->
            <path
              :d="QUEST_LEFT_LENS_PATH"
              fill="none"
              stroke="#05070B"
              stroke-width="16"
            />
            <path
              :d="QUEST_LEFT_LENS_PATH"
              fill="none"
              stroke="#283548"
              stroke-width="5.5"
            />
            <path
              :d="QUEST_LEFT_LENS_PATH"
              fill="url(#quest-lens-sheen-l)"
              stroke="rgba(186, 230, 253, 0.62)"
              stroke-width="1.8"
            />
            <!-- Subtle Curved Specular Optical Arc (Upper-Left Glass Reflection) -->
            <path
              d="M 196 196 C 214 170, 254 162, 294 166"
              fill="none"
              stroke="rgba(255, 255, 255, 0.42)"
              stroke-width="2.4"
              stroke-linecap="round"
            />

            <!-- 7. Right Curved Optical Pancake Lens Barrel, Inner Vignette & Anti-Reflective Sheen -->
            <path
              :d="QUEST_RIGHT_LENS_PATH"
              fill="none"
              stroke="#05070B"
              stroke-width="16"
            />
            <path
              :d="QUEST_RIGHT_LENS_PATH"
              fill="none"
              stroke="#283548"
              stroke-width="5.5"
            />
            <path
              :d="QUEST_RIGHT_LENS_PATH"
              fill="url(#quest-lens-sheen-r)"
              stroke="rgba(186, 230, 253, 0.62)"
              stroke-width="1.8"
            />
            <!-- Subtle Curved Specular Optical Arc (Upper-Left Glass Reflection) -->
            <path
              d="M 456 192 C 476 168, 514 162, 556 168"
              fill="none"
              stroke="rgba(255, 255, 255, 0.42)"
              stroke-width="2.4"
              stroke-linecap="round"
            />
          </svg>
        </div>
      </div>
    </div>

    <!-- Reduced-Motion Fallback Only -->
    <div v-else class="taikisha-container space-y-6">
      <div data-anim="heading" class="space-y-3 max-w-2xl">
        <p class="font-sans text-xs sm:text-sm font-semibold uppercase tracking-[0.14em] text-[#38BDF8]">
          01 · EXTENDED REALITY
        </p>

        <h3 class="font-display text-fluid-h3 font-bold leading-[1.1]">
          <span class="block text-white">XR — Spatial</span>
          <span class="block text-[#38BDF8]">Plant Walkthrough.</span>
        </h3>
      </div>

      <p data-anim="desc" class="text-sm sm:text-base lg:text-lg leading-[1.6] text-[#E2E8F0] max-w-2xl">
        {{ xrSentence }}
      </p>

      <!-- Dedicated Unobstructed 3D Viewport + Controls Cleanly Below -->
      <div data-anim="stage" class="space-y-5">
        <XrInterior3D
          ref="xrVisualRef"
          :scroll-progress="xrCameraProgress"
          :expansion="0"
          :clip-mode="false"
        />

        <!-- Keyword Chips + Primary Explore More CTA Cleanly Below the Visual -->
        <div class="flex flex-wrap items-center gap-2.5">
          <span
            v-for="chip in xrChips"
            :key="chip"
            class="inline-flex items-center rounded-full bg-[#162238] border border-white/20 px-3.5 py-1.5 font-sans text-xs sm:text-sm font-medium text-white"
          >
            <span class="w-2 h-2 rounded-full bg-[#38BDF8] mr-2 shrink-0" aria-hidden="true" />
            {{ chip }}
          </span>
        </div>

        <div class="flex flex-wrap items-center gap-3">
          <RouterLink
            :to="xrMod.routePath"
            class="group inline-flex items-center justify-center gap-2 min-h-[40px] sm:min-h-[46px] px-3 py-1.5 sm:px-4 sm:py-2 rounded-xl bg-[#2678C5] text-white text-xs sm:text-sm font-semibold shadow-sm hover:bg-[#1D62A3] transition-all duration-200"
          >
            <ScrambleText text="Explore More" />
            <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
          </RouterLink>

          <button
            type="button"
            class="inline-flex items-center gap-2 min-h-[40px] sm:min-h-[46px] px-3 py-1.5 sm:px-4 sm:py-2 rounded-xl bg-[#101827] border border-white/25 text-white text-xs sm:text-sm font-semibold hover:border-[#38BDF8] hover:text-[#38BDF8] transition-colors"
            @click="jumpToXrExpanded"
          >
            <span>Enter Walkthrough</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
