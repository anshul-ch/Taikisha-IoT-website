<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, type CSSProperties } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import XrInterior3D from '@/components/visuals/XrInterior3D.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import { RESEARCH_MODULES } from '@/data/siteContent';
import {
  getStickyTrackScrollY,
  registerModuleAnchor,
  scrollToTarget,
} from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';
import { useTextChoreography } from '@/composables/useTextChoreography';

gsap.registerPlugin(ScrollTrigger);

const xrMod = RESEARCH_MODULES[0];

const xrTrackRef = ref<HTMLElement | null>(null);
const xrNarrativeRef = ref<HTMLElement | null>(null);
const xrVisualRef = ref<InstanceType<typeof XrInterior3D> | null>(null);

useTextChoreography(xrNarrativeRef, { triggerRef: xrTrackRef });

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);
const xrExpansion = ref(0);
const xrCameraProgress = ref(0.08);

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

/**
 * Pure GPU-Composited XR Clip-Path + Scale Style (ZERO WebGL Resize, ZERO Outer Border, ZERO White Flash):
 *   Docked (e = 0)  : clip-path: inset(14% 4% 12% 46% round 20px), scale(0.992)
 *   Expanded (e = 1): clip-path: inset(0% 0% 0% 0% round 0px),    scale(1)
 */
const xrClipLayerStyle = computed<CSSProperties>(() => {
  if (!useStickyDesktop.value) return {};
  const e = xrExpansion.value;
  const topPct = (1 - e) * 14;
  const rightPct = (1 - e) * 4;
  const bottomPct = (1 - e) * 12;
  const leftPct = (1 - e) * 46;
  const roundPx = (1 - e) * 20;
  const scale = 0.992 + e * 0.008;

  return {
    clipPath: `inset(${topPct.toFixed(2)}% ${rightPct.toFixed(2)}% ${bottomPct.toFixed(2)}% ${leftPct.toFixed(2)}% round ${roundPx.toFixed(1)}px)`,
    transform: e >= 0.999 ? 'none' : `scale(${scale.toFixed(4)})`,
  };
});

const xrNarrativeStyle = computed<CSSProperties>(() => {
  if (!useStickyDesktop.value) return {};
  const e = xrExpansion.value;
  const opacity = 1 - Math.min(1, e * 1.75);
  const transform =
    e <= 0.005 ? 'translateY(-50%)' : `translateX(${(-e * 30).toFixed(1)}px) translateY(-50%)`;
  return {
    opacity: opacity.toFixed(3),
    transform,
    pointerEvents: opacity > 0.35 ? 'auto' : 'none',
  };
});

function jumpToXrExpanded(): void {
  if (useStickyDesktop.value && xrTrackRef.value) {
    const targetY = getStickyTrackScrollY(xrTrackRef.value, 0.44);
    scrollToTarget(targetY, { offset: 0, duration: 0.95 });
  } else {
    xrVisualRef.value?.openFullscreen();
  }
}

onMounted(() => {
  const xrUnreg = registerModuleAnchor('xr', () => {
    if (useStickyDesktop.value && xrTrackRef.value && isDesktopViewportNow()) {
      return getStickyTrackScrollY(xrTrackRef.value, 0.44);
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

    // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false) -> silky 60fps with Lenis
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: trackEl,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 0.65,
        pin: false,
        invalidateOnRefresh: true,
      },
      onUpdate: () => {
        xrExpansion.value = proxy.expansion;
        xrCameraProgress.value = proxy.camera;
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
  <!-- XR (Extended Reality) — Borderless GPU-Composited Clip-Path 280vh Sticky Track on #0B1120 -->
  <div
    id="xr"
    ref="xrTrackRef"
    class="scroll-mt-20 relative bg-[#0B1120]"
    :class="useStickyDesktop ? 'lg:h-[280vh]' : 'py-10 md:py-14'"
  >
    <div
      class="relative w-full"
      :class="useStickyDesktop ? 'lg:sticky lg:top-0 lg:h-screen lg:overflow-hidden z-20' : 'z-10'"
    >
      <!-- Subtle Atmospheric Radial Depth Behind Docked Narrative -->
      <div
        v-if="!useStickyDesktop || xrExpansion < 0.4"
        class="pointer-events-none absolute -left-24 top-1/4 w-[420px] h-[420px] rounded-full opacity-20 blur-3xl z-0"
        style="background: radial-gradient(circle, #38BDF8 0%, #2678C5 45%, transparent 72%);"
        aria-hidden="true"
      />

      <!-- Left Editorial Copy (Fades Smoothly Out as XR Expands Fullscreen) -->
      <div
        class="taikisha-container relative"
        :class="useStickyDesktop ? 'h-full pt-20 pointer-events-none z-20' : 'pb-8'"
      >
        <div
          ref="xrNarrativeRef"
          class="space-y-5"
          :class="
            useStickyDesktop
              ? 'absolute left-12 xl:left-16 top-[calc(50%+24px)] w-[37%] max-w-[520px]'
              : 'max-w-2xl'
          "
          :style="xrNarrativeStyle"
        >
          <div data-choreo="kicker" class="flex items-center gap-3">
            <span
              class="w-11 h-11 rounded-xl bg-[#38BDF8]/15 border border-[#38BDF8]/30 text-[#38BDF8] flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <TechIcon name="box-3d" size-class="w-5 h-5" />
            </span>
            <div class="min-w-0">
              <span class="block font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#38BDF8]">
                01 / 02 · Extended Reality
              </span>
              <span class="block text-xs text-slate-400 font-medium">
                Spatial Digital Twin &amp; Guided VR
              </span>
            </div>
          </div>

          <h3 class="font-display text-fluid-h3 font-bold text-white">
            <span data-choreo="headline-primary" class="inline-block">XR —</span>
            {{ ' ' }}
            <span data-choreo="headline-accent" class="inline-block text-[#38BDF8]">Spatial Twin</span>
          </h3>

          <p data-choreo="lead" class="text-base xl:text-[17px] leading-[1.65] text-[#CBD5E1]">
            {{ xrMod.summary }}
          </p>

          <ul class="space-y-3 pt-1">
            <li
              v-for="item in xrMod.highlightItems"
              :key="item.text"
              data-choreo="item"
              data-choreo-dir="x"
              class="flex items-start gap-3 text-sm sm:text-[15px] leading-[1.6] text-slate-300"
            >
              <span
                class="mt-0.5 w-8 h-8 rounded-xl bg-white/[0.06] text-[#38BDF8] border border-white/[0.12] flex items-center justify-center shrink-0"
                aria-hidden="true"
              >
                <TechIcon :name="item.icon" size-class="w-4 h-4" />
              </span>
              <span class="pt-0.5">{{ item.text }}</span>
            </li>
          </ul>

          <div data-choreo="item" class="pt-2 flex flex-wrap items-center gap-4">
            <button
              type="button"
              class="inline-flex items-center gap-2 min-h-[42px] px-4 rounded-xl bg-[#2678C5] text-white text-sm font-semibold shadow-sm hover:bg-[#38BDF8] hover:text-[#0A0F1C] transition-colors"
              @click="jumpToXrExpanded"
            >
              <TechIcon name="maximize" size-class="w-4 h-4" />
              <span>Expand Fullscreen</span>
            </button>

            <RouterLink
              :to="xrMod.routePath"
              class="group inline-flex items-center gap-2 font-display text-sm font-semibold text-[#7DD3FC] hover:text-white transition-colors"
            >
              <span>{{ xrMod.exploreLabel }}</span>
              <span class="inline-block transition-transform duration-200 group-hover:translate-x-1.5" aria-hidden="true">→</span>
            </RouterLink>
          </div>
        </div>
      </div>

      <!-- ONE Persistent Borderless 100vw x 100vh XrInterior3D Canvas Scrubbed Purely Via GPU clip-path + scale -->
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
</template>
