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
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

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

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);
const xrScrollProgress = ref(0);
const xrExpansion = ref(0);
const xrCameraProgress = ref(0.08);

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

/**
 * Pure GPU-Composited XR Circular Portal -> Fullscreen Clip-Path Expansion
 * (ZERO WebGL Resize, ZERO Outer Border, ZERO White Flash)
 */
const xrClipLayerStyle = computed<CSSProperties>(() => {
  if (!useStickyDesktop.value) return {};
  const e = xrExpansion.value;
  if (e >= 0.992) {
    return {
      clipPath: 'none',
      transform: 'none',
    };
  }
  const radiusVmax = 21 + e * 68;
  const centerX = 71 - e * 21;
  const scale = 0.986 + e * 0.014;

  return {
    clipPath: `circle(${radiusVmax.toFixed(2)}vmax at ${centerX.toFixed(2)}% 50%)`,
    transform: `scale(${scale.toFixed(4)})`,
  };
});

/**
 * Keep XR heading & description crisp at full opacity: 1 during entry (progress 0.00 -> 0.40),
 * fade smoothly out ONLY as the 3D factory walkthrough expands full-screen (0.40 -> 0.58),
 * and smoothly fade back in when scrolling back up.
 */
const xrNarrativeStyle = computed<CSSProperties>(() => {
  if (!useStickyDesktop.value) return {};
  const p = xrScrollProgress.value;
  if (p <= 0.4) {
    return {
      opacity: '1',
      transform: 'translateY(-50%)',
      pointerEvents: 'auto',
    };
  }
  const fade = Math.min(1, Math.max(0, (p - 0.4) / 0.18));
  const opacity = 1 - fade;
  return {
    opacity: opacity.toFixed(3),
    transform: `translateX(${(-fade * 28).toFixed(1)}px) translateY(-50%)`,
    pointerEvents: opacity > 0.35 ? 'auto' : 'none',
  };
});

function jumpToXrExpanded(): void {
  if (useStickyDesktop.value && xrTrackRef.value) {
    const targetY = getStickyTrackScrollY(xrTrackRef.value, 0.62);
    scrollToTarget(targetY, { offset: 0, duration: 1.0 });
  } else {
    xrVisualRef.value?.openFullscreen();
  }
}

onMounted(() => {
  const xrUnreg = registerModuleAnchor('xr', () => {
    if (useStickyDesktop.value && xrTrackRef.value && isDesktopViewportNow()) {
      return getStickyTrackScrollY(xrTrackRef.value, 0.14);
    }
    return document.getElementById('xr');
  });
  cleanups.push(xrUnreg);

  if (prefersReducedMotionNow() || !xrTrackRef.value) {
    useStickyDesktop.value = false;
    return;
  }

  mm = gsap.matchMedia();
  mm.add('(min-width: 1024px)', () => {
    const trackEl = xrTrackRef.value;
    if (!trackEl) return;

    useStickyDesktop.value = true;
    const proxy = { expansion: 0, camera: 0.08 };

    // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false)
    // 0.00 -> 0.40: Narrative crisp at opacity 1, docked circular portal previews hall
    // 0.40 -> 0.58: Portal smoothly expands full-screen as narrative fades out
    // 0.58 -> 0.86: Full-screen walkthrough glides through factory hall
    // 0.86 -> 1.00: Smooth contract before handing off to i-Motion
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: trackEl,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 0.65,
        pin: false,
        invalidateOnRefresh: true,
        onUpdate: (self) => {
          xrScrollProgress.value = self.progress;
        },
        onLeave: () => setXrFullScreenActive(false),
        onLeaveBack: () => setXrFullScreenActive(false),
      },
      onUpdate: () => {
        xrExpansion.value = proxy.expansion;
        xrCameraProgress.value = proxy.camera;
        setXrFullScreenActive(proxy.expansion >= 0.68);
      },
    });

    tl.to(proxy, { camera: 0.2, duration: 0.4, ease: 'none' }, 0);
    tl.to(proxy, { expansion: 1, camera: 0.48, duration: 0.18, ease: 'power2.inOut' }, 0.4);
    tl.to(proxy, { camera: 0.9, duration: 0.28, ease: 'none' }, 0.58);
    tl.to(proxy, { expansion: 0, camera: 0.18, duration: 0.14, ease: 'power2.inOut' }, 0.86);

    void nextTick(() => {
      ScrollTrigger.refresh();
      xrVisualRef.value?.syncViewportSize();
    });

    return () => {
      tl.scrollTrigger?.kill();
      tl.kill();
      useStickyDesktop.value = false;
      xrScrollProgress.value = 0;
      xrExpansion.value = 0;
      setXrFullScreenActive(false);
    };
  });
});

onUnmounted(() => {
  setXrFullScreenActive(false);
  mm?.revert();
  cleanups.forEach((fn) => fn());
  cleanups.length = 0;
});
</script>

<template>
  <!-- XR (Extended Reality) — Executive Graphite #0B111E 300vh Sticky Circular Portal Track -->
  <div
    id="xr"
    ref="xrTrackRef"
    class="scroll-mt-20 relative bg-[#0B111E]"
    :class="useStickyDesktop ? 'lg:h-[300vh]' : 'py-10 md:py-14'"
  >
    <div
      class="relative w-full bg-[#0B111E]"
      :class="useStickyDesktop ? 'lg:sticky lg:top-0 lg:h-screen lg:overflow-clip z-20' : 'z-10'"
    >
      <div class="relative w-full h-full bg-[#0B111E]">
        <!-- Decluttered Visual-First Left Copy: Eyebrow + Title + 1 Sentence + 3 Keyword Tags + Explore More CTA -->
        <div
          class="taikisha-container relative"
          :class="useStickyDesktop ? 'h-full pt-20 pointer-events-none z-20' : 'pb-8'"
        >
          <div
            class="space-y-6"
            :class="
              useStickyDesktop
                ? 'absolute left-12 xl:left-16 top-[calc(50%+20px)] w-[36%] max-w-[480px]'
                : 'max-w-xl'
            "
            :style="xrNarrativeStyle"
          >
            <p class="font-mono text-sm font-semibold uppercase tracking-[0.14em] text-[#38BDF8]">
              01 · EXTENDED REALITY
            </p>

            <RevealText
              tag="h3"
              sticky
              :lines="xrHeadlineLines"
              class="font-display text-fluid-h2 font-bold"
            />

            <p class="text-base sm:text-lg leading-[1.6] text-[#E2E8F0]">
              {{ xrSentence }}
            </p>

            <!-- 3 Minimal High-Contrast Keyword Tags -->
            <div class="flex flex-wrap items-center gap-2.5 pt-1">
              <span
                v-for="chip in xrChips"
                :key="chip"
                class="inline-flex items-center rounded-full bg-[#162238] border border-white/20 px-4 py-1.5 font-mono text-sm font-semibold text-white"
              >
                <span class="w-2 h-2 rounded-full bg-[#38BDF8] mr-2 shrink-0" aria-hidden="true" />
                {{ chip }}
              </span>
            </div>

            <!-- Primary Explore More CTA -->
            <div class="pt-2 flex flex-wrap items-center gap-4">
              <RouterLink
                :to="xrMod.routePath"
                class="group inline-flex items-center justify-center gap-2.5 min-h-[48px] px-6 rounded-xl bg-[#2678C5] text-white text-base font-semibold shadow-sm hover:bg-[#1D62A3] hover:-translate-y-0.5 transition-all duration-200"
              >
                <ScrambleText text="Explore More" />
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
              </RouterLink>

              <button
                type="button"
                class="inline-flex items-center gap-2 min-h-[48px] px-5 rounded-xl bg-[#101827] border border-white/25 text-white text-base font-semibold hover:border-[#38BDF8] hover:text-[#38BDF8] transition-colors"
                @click="jumpToXrExpanded"
              >
                <span>Enter Walkthrough</span>
              </button>
            </div>
          </div>
        </div>

        <!-- ONE Persistent Borderless 100vw x 100vh XrInterior3D Canvas Scrubbed Purely Via GPU Circular Portal clip-path -->
        <div
          :class="useStickyDesktop ? 'absolute inset-0 w-full h-full z-10' : 'taikisha-container'"
          :style="xrClipLayerStyle"
        >
          <div :class="useStickyDesktop ? 'w-full h-full' : 'w-full h-[420px] sm:h-[460px]'">
            <XrInterior3D
              ref="xrVisualRef"
              :scroll-progress="xrCameraProgress"
              :expansion="xrExpansion"
              :clip-mode="useStickyDesktop"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
