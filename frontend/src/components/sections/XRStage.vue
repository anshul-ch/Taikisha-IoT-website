<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, type CSSProperties } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import XrInterior3D from '@/components/visuals/XrInterior3D.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import ScrambleText from '@/components/common/ScrambleText.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import { RESEARCH_MODULES } from '@/data/siteContent';
import {
  getStickyTrackScrollY,
  registerModuleAnchor,
  scrollToTarget,
  setXrFullScreenActive,
} from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

const xrMod = RESEARCH_MODULES[0];

const xrHeadlineLines: RevealLineSpec[] = [
  { text: 'XR — Spatial', class: 'text-[#F8FAFC]' },
  { text: 'Plant Walkthrough.', class: 'text-[#38BDF8]' },
];

const xrTrackRef = ref<HTMLElement | null>(null);
const xrVisualRef = ref<InstanceType<typeof XrInterior3D> | null>(null);

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);
const xrExpansion = ref(0);
const xrCameraProgress = ref(0.08);

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

/**
 * Pure GPU-Composited XR Circular Portal -> Fullscreen Clip-Path Expansion
 * (ZERO WebGL Resize, ZERO Outer Border, ZERO White Flash):
 *   Docked (e = 0)  : clip-path: circle(21vmax at 71% 50%), scale(0.986)
 *   Expanded (e = 1): clip-path: none (true edge-to-edge 100vw x 100vh), scale(1)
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

const xrNarrativeStyle = computed<CSSProperties>(() => {
  if (!useStickyDesktop.value) return {};
  const e = xrExpansion.value;
  const opacity = 1 - Math.min(1, e * 1.85);
  const transform =
    e <= 0.005 ? 'translateY(-50%)' : `translateX(${(-e * 32).toFixed(1)}px) translateY(-50%)`;
  return {
    opacity: opacity.toFixed(3),
    transform,
    pointerEvents: opacity > 0.35 ? 'auto' : 'none',
  };
});

function jumpToXrExpanded(): void {
  if (useStickyDesktop.value && xrTrackRef.value) {
    const targetY = getStickyTrackScrollY(xrTrackRef.value, 0.48);
    scrollToTarget(targetY, { offset: 0, duration: 1.0 });
  } else {
    xrVisualRef.value?.openFullscreen();
  }
}

onMounted(() => {
  const xrUnreg = registerModuleAnchor('xr', () => {
    if (useStickyDesktop.value && xrTrackRef.value && isDesktopViewportNow()) {
      return getStickyTrackScrollY(xrTrackRef.value, 0.48);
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

    // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false) -> zero jitter with Lenis
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: trackEl,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 0.65,
        pin: false,
        invalidateOnRefresh: true,
        onLeave: () => setXrFullScreenActive(false),
        onLeaveBack: () => setXrFullScreenActive(false),
      },
      onUpdate: () => {
        xrExpansion.value = proxy.expansion;
        xrCameraProgress.value = proxy.camera;
        setXrFullScreenActive(proxy.expansion >= 0.68);
      },
    });

    tl.to(proxy, { expansion: 1, camera: 0.48, duration: 0.24, ease: 'power2.inOut' }, 0);
    tl.to(proxy, { camera: 0.88, duration: 0.52, ease: 'none' }, 0.24);
    tl.to(proxy, { expansion: 0, camera: 0.16, duration: 0.24, ease: 'power2.inOut' }, 0.76);

    void nextTick(() => {
      ScrollTrigger.refresh();
      xrVisualRef.value?.syncViewportSize();
    });

    return () => {
      tl.scrollTrigger?.kill();
      tl.kill();
      useStickyDesktop.value = false;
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
      class="relative w-full"
      :class="useStickyDesktop ? 'lg:sticky lg:top-0 lg:h-screen lg:overflow-hidden z-20' : 'z-10'"
    >
      <div data-recede-layer class="relative w-full h-full will-change-transform">
      <!-- Left Editorial Copy (Fades Smoothly Out as Circular Portal Expands Fullscreen) -->
      <div
        class="taikisha-container relative"
        :class="useStickyDesktop ? 'h-full pt-20 pointer-events-none z-20' : 'pb-8'"
      >
        <div
          class="space-y-5"
          :class="
            useStickyDesktop
              ? 'absolute left-12 xl:left-16 top-[calc(50%+20px)] w-[38%] max-w-[520px]'
              : 'max-w-2xl'
          "
          :style="xrNarrativeStyle"
        >
          <div class="flex items-center gap-3">
            <span
              class="w-11 h-11 rounded-2xl bg-[#101827] border border-white/[0.10] text-[#0284C7] flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <TechIcon name="box-3d" size-class="w-5 h-5" />
            </span>
            <div class="min-w-0">
              <span class="block font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#38BDF8]">
                01 / 02 · Extended Reality
              </span>
              <span class="block text-xs text-[#94A3B8] font-medium">
                Spatial Digital Twin &amp; Guided VR
              </span>
            </div>
          </div>

          <RevealText
            tag="h3"
            :lines="xrHeadlineLines"
            class="font-display text-fluid-h3 font-bold"
          />

          <p class="text-base xl:text-[17px] leading-[1.65] text-[#94A3B8]">
            {{ xrMod.summary }}
          </p>

          <ul class="space-y-3 pt-1">
            <li
              v-for="item in xrMod.highlightItems"
              :key="item.text"
              class="flex items-start gap-3 text-sm sm:text-[15px] leading-[1.6] text-[#F8FAFC]/88"
            >
              <span
                class="mt-0.5 w-8 h-8 rounded-xl bg-[#101827] text-[#38BDF8] border border-white/[0.10] flex items-center justify-center shrink-0"
                aria-hidden="true"
              >
                <TechIcon :name="item.icon" size-class="w-4 h-4" />
              </span>
              <span class="pt-0.5">{{ item.text }}</span>
            </li>
          </ul>

          <div class="pt-2 flex flex-wrap items-center gap-4">
            <button
              type="button"
              class="inline-flex items-center gap-2 min-h-[44px] px-4.5 rounded-xl bg-[#2678C5] text-white text-sm font-semibold shadow-sm hover:bg-[#1D62A3] transition-colors"
              @click="jumpToXrExpanded"
            >
              <TechIcon name="maximize" size-class="w-4 h-4" />
              <ScrambleText text="Enter Walkthrough" />
            </button>

            <RouterLink
              :to="xrMod.routePath"
              class="group inline-flex items-center gap-2 font-display text-sm font-semibold text-[#F8FAFC] hover:text-[#38BDF8] transition-colors"
            >
              <span>{{ xrMod.exploreLabel }}</span>
              <span class="inline-block transition-transform duration-200 group-hover:translate-x-1.5" aria-hidden="true">→</span>
            </RouterLink>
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
