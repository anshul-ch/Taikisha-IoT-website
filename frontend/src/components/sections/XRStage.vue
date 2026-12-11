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
const xrVisualRef = ref<InstanceType<typeof XrInterior3D> | null>(null);

const useStickyExperience = ref(!prefersReducedMotionNow());
const viewportAspect = ref(
  typeof window !== 'undefined' && window.innerHeight > 0
    ? window.innerWidth / window.innerHeight
    : 16 / 9,
);
const isPortraitViewport = computed(() => viewportAspect.value < 1.12);

const xrScrollProgress = ref(0);
const xrExpansion = ref(0);
const xrCameraProgress = ref(0.08);

// Subtle gaze/cursor parallax tilt for the floating Meta Quest Horizon OS spatial glass panel
const panelTiltX = ref(0);
const panelTiltY = ref(0);
let targetPanelTiltX = 0;
let targetPanelTiltY = 0;

let stickyTrigger: ScrollTrigger | null = null;
let tickerFn: ((time: number, deltaTime: number) => void) | null = null;
const cleanups: Array<() => void> = [];

function updateViewportAspect(): void {
  if (typeof window !== 'undefined' && window.innerHeight > 0) {
    viewportAspect.value = Math.max(0.42, Math.min(2.8, window.innerWidth / window.innerHeight));
  }
}

function handleStagePointerMove(e: PointerEvent): void {
  if (isPortraitViewport.value || prefersReducedMotionNow()) return;
  const nx = (e.clientX / Math.max(1, window.innerWidth)) * 2 - 1;
  const ny = (e.clientY / Math.max(1, window.innerHeight)) * 2 - 1;
  targetPanelTiltY = nx * 4.5;
  targetPanelTiltX = -ny * 3.2;
}

function handleStagePointerLeave(): void {
  targetPanelTiltX = 0;
  targetPanelTiltY = 0;
}

function easeInOutCubic(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
}

/**
 * Authentic Meta Quest Binocular Dual-Lens Geometry in Normalized ObjectBoundingBox Coordinates [0..1]
 * - Desktop: Side-by-side optical lenses on right half -> glides to center & merges into 100vw x 100vh
 * - Mobile Portrait: Side-by-side optical lenses in lower half below spatial glass panel -> zooms into 100vw x 100svh
 */
const binocularGeometry = computed(() => {
  const raw = Math.max(0, Math.min(1, xrExpansion.value));
  const e = easeInOutCubic(raw);
  const aspect = viewportAspect.value;
  const portrait = isPortraitViewport.value;

  const mergeT = easeInOutCubic(Math.min(1, raw * 1.42));

  const centerX = portrait ? 0.5 : 0.71 - e * 0.21;
  const centerY = portrait ? 0.74 - e * 0.24 : 0.52 - e * 0.02;

  const baseRx = portrait
    ? 0.215
    : Math.min(0.114, 0.198 / Math.max(1.2, aspect * 0.92));
  const rx = baseRx + e * (0.58 - baseRx);

  const baseRy = portrait
    ? Math.min(0.165, Math.max(0.105, baseRx * aspect * 1.06))
    : Math.min(0.24, baseRx * aspect * 1.04);
  const ry = baseRy + e * (0.58 - baseRy);

  const baseSep = baseRx * (portrait ? 1.07 : 1.12);
  const sep = baseSep * (1 - mergeT);

  const roundFactor = Math.max(0, 1 - Math.pow(e, 1.32));
  const cornerRx = rx * 0.86 * roundFactor;
  const cornerRy = ry * 0.86 * roundFactor;

  const leftX = centerX - sep - rx;
  const rightX = centerX + sep - rx;
  const topY = centerY - ry;
  const w = rx * 2;
  const h = ry * 2;

  return {
    leftX,
    rightX,
    topY,
    w,
    h,
    cornerRx,
    cornerRy,
    centerX,
    centerY,
    sep,
    bezelOpacity: Math.max(0, 1 - e * 2.05),
  };
});

const xrClipLayerStyle = computed<CSSProperties>(() => {
  if (!useStickyExperience.value) return {};
  if (xrExpansion.value >= 0.985) {
    return {
      clipPath: 'none',
      transform: 'none',
    };
  }
  const scale = 0.988 + xrExpansion.value * 0.012;
  return {
    clipPath: 'url(#xr-quest-binocular-clip)',
    transform: `scale(${scale.toFixed(4)})`,
  };
});

/**
 * Meta Quest Put-On -> Inside Headset -> Take-Off Choreography (Damped 0.065 at 60fps):
 *   0.00 -> 0.16 : Floating curved Horizon OS spatial glass panel visible with Quest binocular visor
 *   0.16 -> 0.26 : Spatial panel gently fades out cleanly
 *   0.26 -> 0.52 : Dual Quest lenses smoothly zoom in & merge into 100vw x 100svh VR immersion
 *   0.52 -> 0.72 : Inside headset hold with live head-tracking look-around & floating spatial dock pill
 *   0.72 -> 0.94 : Smooth take-off — pulls back into dual Quest lenses & brings floating panel back
 */
const xrNarrativeStyle = computed<CSSProperties>(() => {
  if (!useStickyExperience.value) return {};
  const p = xrScrollProgress.value;
  const portrait = isPortraitViewport.value;

  let opacity = 1;
  let shift = 0;
  let scale = 1;

  if (p <= 0.16) {
    opacity = 1;
    shift = 0;
    scale = 1;
  } else if (p < 0.26) {
    const t = easeInOutCubic((p - 0.16) / 0.1);
    opacity = 1 - t;
    shift = -t * 22;
    scale = 1 - t * 0.04;
  } else if (p < 0.82) {
    opacity = 0;
    shift = -22;
    scale = 0.96;
  } else {
    const t = easeInOutCubic(Math.min(1, (p - 0.82) / 0.12));
    opacity = t;
    shift = -(1 - t) * 22;
    scale = 0.96 + t * 0.04;
  }

  const baseTransform = portrait
    ? `translateY(${shift.toFixed(1)}px) scale(${scale.toFixed(3)})`
    : `perspective(1100px) translateX(${shift.toFixed(1)}px) translateY(-50%) scale(${scale.toFixed(3)}) rotateX(${panelTiltX.value.toFixed(2)}deg) rotateY(${panelTiltY.value.toFixed(2)}deg)`;

  return {
    opacity: opacity.toFixed(3),
    transform: baseTransform,
    pointerEvents: opacity > 0.35 ? 'auto' : 'none',
  };
});

function jumpToXrExpanded(): void {
  if (useStickyExperience.value && xrTrackRef.value) {
    const targetY = getStickyTrackScrollY(xrTrackRef.value, 0.62);
    scrollToTarget(targetY, { offset: 0, duration: 0.95 });
  } else {
    xrVisualRef.value?.openFullscreen();
  }
}

onMounted(() => {
  updateViewportAspect();
  window.addEventListener('resize', updateViewportAspect, { passive: true });
  cleanups.push(() => window.removeEventListener('resize', updateViewportAspect));

  const xrUnreg = registerModuleAnchor('xr', () => {
    if (useStickyExperience.value && xrTrackRef.value) {
      return getStickyTrackScrollY(xrTrackRef.value, 0.06);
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
  updateViewportAspect();

  // Frame-damped scroll interpolation (0.065 per 60fps frame) for silky Meta Quest immersion on desktop & mobile
  let targetProgress = 0;
  let smoothedProgress = 0;

  const computeExpansionFromProgress = (p: number): number => {
    if (p <= 0.26) return 0;
    if (p < 0.52) return easeInOutCubic((p - 0.26) / 0.26);
    if (p <= 0.72) return 1;
    if (p < 0.94) return 1 - easeInOutCubic((p - 0.72) / 0.22);
    return 0;
  };

  const computeCameraFromProgress = (p: number): number => {
    if (p <= 0.26) return 0.08 + (p / 0.26) * 0.12;
    if (p < 0.52) return 0.2 + easeInOutCubic((p - 0.26) / 0.26) * 0.32;
    if (p <= 0.72) return 0.52 + ((p - 0.52) / 0.2) * 0.36;
    if (p < 0.94) return 0.88 - easeInOutCubic((p - 0.72) / 0.22) * 0.7;
    return 0.18 - ((p - 0.94) / 0.06) * 0.04;
  };

  tickerFn = (_time: number, deltaTime: number) => {
    const frames = Math.min(2.5, Math.max(0.25, deltaTime / 16.6667));
    const alpha = 1 - Math.pow(1 - 0.065, frames);
    const diff = targetProgress - smoothedProgress;

    if (Math.abs(diff) > 0.00025) {
      smoothedProgress += diff * alpha;
    } else {
      smoothedProgress = targetProgress;
    }

    // Damp floating Horizon OS spatial glass gaze tilt
    panelTiltX.value += (targetPanelTiltX - panelTiltX.value) * 0.08;
    panelTiltY.value += (targetPanelTiltY - panelTiltY.value) * 0.08;

    const exp = computeExpansionFromProgress(smoothedProgress);
    xrScrollProgress.value = smoothedProgress;
    xrExpansion.value = exp;
    xrCameraProgress.value = computeCameraFromProgress(smoothedProgress);
    setXrFullScreenActive(exp >= 0.72);
  };

  gsap.ticker.add(tickerFn);

  stickyTrigger = ScrollTrigger.create({
    trigger: trackEl,
    start: 'top top',
    end: 'bottom bottom',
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
    ScrollTrigger.refresh();
    xrVisualRef.value?.syncViewportSize();
  });
});

onUnmounted(() => {
  setXrFullScreenActive(false);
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
  <!-- XR (Extended Reality) — Authentic Meta Quest Dual-Lens Immersion (Desktop 260vh + Mobile 180svh) -->
  <div
    id="xr"
    ref="xrTrackRef"
    class="scroll-mt-20 relative bg-[#0B111E] overflow-x-clip"
    :class="useStickyExperience ? 'h-[180svh] lg:h-[260vh]' : 'py-10 md:py-20'"
  >
    <!-- Hidden SVG ClipPath Definition Driving GPU-Composited Dual-Lens Merge & Split -->
    <svg
      v-if="useStickyExperience"
      width="0"
      height="0"
      class="absolute pointer-events-none"
      aria-hidden="true"
    >
      <defs>
        <clipPath id="xr-quest-binocular-clip" clipPathUnits="objectBoundingBox">
          <rect
            :x="binocularGeometry.leftX"
            :y="binocularGeometry.topY"
            :width="binocularGeometry.w"
            :height="binocularGeometry.h"
            :rx="binocularGeometry.cornerRx"
            :ry="binocularGeometry.cornerRy"
          />
          <rect
            :x="binocularGeometry.rightX"
            :y="binocularGeometry.topY"
            :width="binocularGeometry.w"
            :height="binocularGeometry.h"
            :rx="binocularGeometry.cornerRx"
            :ry="binocularGeometry.cornerRy"
          />
        </clipPath>
      </defs>
    </svg>

    <!-- Unified Sticky Meta Quest Dual-Lens -> Full-Screen Immersion (Desktop & Mobile) -->
    <div
      v-if="useStickyExperience"
      class="relative w-full bg-[#0B111E] sticky top-0 h-[100svh] lg:h-screen overflow-clip z-20"
      @pointermove="handleStagePointerMove"
      @pointerleave="handleStagePointerLeave"
    >
      <div class="relative w-full h-full bg-[#0B111E]">
        <!-- Subtle Ambient Horizon OS Radial Vignette Behind Visor -->
        <div
          class="pointer-events-none absolute inset-0 z-0"
          style="background: radial-gradient(circle at 68% 52%, rgba(38, 120, 197, 0.16) 0%, rgba(11, 17, 30, 0) 62%);"
          aria-hidden="true"
        />

        <!-- Floating Curved Meta Quest Horizon OS Spatial Glass Panel -->
        <div class="taikisha-container relative h-full pointer-events-none z-30">
          <div
            class="absolute rounded-[26px] bg-[#0F172A]/48 backdrop-blur-xl border border-white/25 shadow-[0_24px_60px_-16px_rgba(2,6,23,0.68),inset_0_1px_0_rgba(255,255,255,0.28)] transition-[border-color] duration-300"
            :class="
              isPortraitViewport
                ? 'top-[76px] inset-x-4 sm:inset-x-8 p-4 sm:p-5 space-y-3'
                : 'left-8 xl:left-16 top-[calc(50%+18px)] w-[39%] max-w-[490px] p-6 xl:p-7 space-y-5'
            "
            :style="xrNarrativeStyle"
          >
            <div class="flex items-center justify-between gap-2">
              <p class="font-sans text-[11px] sm:text-xs font-semibold uppercase tracking-[0.14em] text-[#38BDF8]">
                01 · EXTENDED REALITY
              </p>
              <span class="inline-flex items-center gap-1.5 rounded-full bg-white/10 border border-white/15 px-2.5 py-0.5 text-[10px] font-medium text-sky-200">
                <span class="w-1.5 h-1.5 rounded-full bg-[#38BDF8]" />
                Spatial Headset Mode
              </span>
            </div>

            <RevealText
              tag="h3"
              sticky
              :lines="xrHeadlineLines"
              class="font-display font-bold leading-[1.06] tracking-[-0.03em]"
              :class="isPortraitViewport ? 'text-2xl sm:text-3xl' : 'text-fluid-h2'"
            />

            <p
              class="text-[#E2E8F0] leading-[1.55]"
              :class="isPortraitViewport ? 'text-xs sm:text-sm line-clamp-2' : 'text-base lg:text-[17px]'"
            >
              {{ xrSentence }}
            </p>

            <!-- 3 Minimal Spatial Glass Keyword Chips -->
            <div class="flex items-center gap-2 overflow-x-auto no-scrollbar sm:flex-wrap">
              <span
                v-for="chip in xrChips"
                :key="chip"
                class="shrink-0 inline-flex items-center rounded-full bg-white/[0.08] border border-white/20 px-3 py-1 sm:px-3.5 sm:py-1.5 font-sans text-xs sm:text-sm font-medium text-white whitespace-nowrap"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-[#38BDF8] mr-1.5 sm:mr-2 shrink-0" aria-hidden="true" />
                {{ chip }}
              </span>
            </div>

            <!-- Primary Explore More CTA + Put On Headset Jump -->
            <div class="pt-0.5 flex flex-wrap items-center gap-2.5 sm:gap-3.5">
              <RouterLink
                :to="xrMod.routePath"
                class="group inline-flex items-center justify-center gap-2 min-h-[42px] sm:min-h-[46px] px-4 sm:px-5 rounded-xl bg-[#2678C5] text-white text-xs sm:text-sm lg:text-base font-semibold shadow-sm hover:bg-[#1D62A3] hover:-translate-y-0.5 transition-all duration-200"
              >
                <ScrambleText text="Explore More" />
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
              </RouterLink>

              <button
                type="button"
                class="inline-flex items-center gap-2 min-h-[42px] sm:min-h-[46px] px-4 sm:px-5 rounded-xl bg-white/10 backdrop-blur-md border border-white/25 text-white text-xs sm:text-sm lg:text-base font-semibold hover:bg-white/18 hover:border-[#38BDF8] transition-colors"
                @click="jumpToXrExpanded"
              >
                <span>Enter Walkthrough</span>
              </button>
            </div>
          </div>
        </div>

        <!-- ONE Persistent Borderless 100vw x 100svh XrInterior3D Canvas Scrubbed Via Binocular Dual-Lens ClipPath -->
        <div
          class="absolute inset-0 w-full h-full z-10"
          :style="xrClipLayerStyle"
        >
          <div class="w-full h-full">
            <XrInterior3D
              ref="xrVisualRef"
              :scroll-progress="xrCameraProgress"
              :expansion="xrExpansion"
              :clip-mode="true"
              :portrait-mode="isPortraitViewport"
            />
          </div>
        </div>

        <!-- Authentic Meta Quest Optical Dual-Lens Visor Bezel + Faint Glass-Edge Sheen Overlay -->
        <svg
          v-if="binocularGeometry.bezelOpacity > 0.01"
          viewBox="0 0 1 1"
          preserveAspectRatio="none"
          class="pointer-events-none absolute inset-0 w-full h-full z-20"
          :style="{ opacity: binocularGeometry.bezelOpacity.toFixed(3) }"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="xr-lens-sheen" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.16" />
              <stop offset="28%" stop-color="#BAE6FD" stop-opacity="0.05" />
              <stop offset="55%" stop-color="#FFFFFF" stop-opacity="0" />
              <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.10" />
            </linearGradient>
          </defs>
          <!-- Outer Matte Quest Visor Contour -->
          <rect
            :x="binocularGeometry.leftX - 0.012"
            :y="binocularGeometry.topY - 0.018"
            :width="(binocularGeometry.rightX + binocularGeometry.w) - binocularGeometry.leftX + 0.024"
            :height="binocularGeometry.h + 0.036"
            :rx="binocularGeometry.cornerRx * 0.78"
            :ry="binocularGeometry.cornerRy * 0.78"
            fill="none"
            stroke="rgba(226, 232, 240, 0.24)"
            stroke-width="0.0024"
            vector-effect="non-scaling-stroke"
          />
          <!-- Left Optical Lens Sheen & Crisp Glass Rim -->
          <rect
            :x="binocularGeometry.leftX"
            :y="binocularGeometry.topY"
            :width="binocularGeometry.w"
            :height="binocularGeometry.h"
            :rx="binocularGeometry.cornerRx"
            :ry="binocularGeometry.cornerRy"
            fill="url(#xr-lens-sheen)"
            stroke="rgba(224, 242, 254, 0.72)"
            stroke-width="0.0028"
            vector-effect="non-scaling-stroke"
          />
          <!-- Right Optical Lens Sheen & Crisp Glass Rim -->
          <rect
            :x="binocularGeometry.rightX"
            :y="binocularGeometry.topY"
            :width="binocularGeometry.w"
            :height="binocularGeometry.h"
            :rx="binocularGeometry.cornerRx"
            :ry="binocularGeometry.cornerRy"
            fill="url(#xr-lens-sheen)"
            stroke="rgba(224, 242, 254, 0.72)"
            stroke-width="0.0028"
            vector-effect="non-scaling-stroke"
          />
        </svg>
      </div>
    </div>

    <!-- Reduced-Motion Fallback Only -->
    <div v-else class="taikisha-container space-y-6">
      <div data-anim="heading" class="space-y-3 max-w-2xl">
        <p class="font-sans text-xs sm:text-sm font-semibold uppercase tracking-[0.14em] text-[#38BDF8]">
          01 · EXTENDED REALITY
        </p>

        <h3 class="font-display text-fluid-h2 font-bold leading-[1.1]">
          <span class="block text-white">XR — Spatial</span>
          <span class="block text-[#38BDF8]">Plant Walkthrough.</span>
        </h3>
      </div>

      <p data-anim="desc" class="text-base sm:text-lg leading-[1.6] text-[#E2E8F0] max-w-2xl">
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
            class="group inline-flex items-center justify-center gap-2.5 min-h-[46px] px-6 rounded-xl bg-[#2678C5] text-white text-sm sm:text-base font-semibold shadow-sm hover:bg-[#1D62A3] transition-all duration-200"
          >
            <ScrambleText text="Explore More" />
            <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
          </RouterLink>

          <button
            type="button"
            class="inline-flex items-center gap-2 min-h-[46px] px-5 rounded-xl bg-[#101827] border border-white/25 text-white text-sm sm:text-base font-semibold hover:border-[#38BDF8] hover:text-[#38BDF8] transition-colors"
            @click="jumpToXrExpanded"
          >
            <span>Enter Walkthrough</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
