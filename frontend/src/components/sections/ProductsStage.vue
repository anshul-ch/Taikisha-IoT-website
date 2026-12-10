<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, type CSSProperties } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import TipsVisual from '@/components/visuals/TipsVisual.vue';
import VisionVisual from '@/components/visuals/VisionVisual.vue';
import AssistVisual from '@/components/visuals/AssistVisual.vue';
import ModuleWatermarkIcons from '@/components/ambient/ModuleWatermarkIcons.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import { PRODUCT_MODULES, type ModuleId } from '@/data/siteContent';
import {
  getStickyTrackScrollY,
  registerModuleAnchor,
  scrollToTarget,
} from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';
import { useTextChoreography } from '@/composables/useTextChoreography';

gsap.registerPlugin(ScrollTrigger);

type ProductId = 'i-tips' | 'i-vision' | 'i-assist';

const desktopTrackRef = ref<HTMLElement | null>(null);
const headerBlockRef = ref<HTMLElement | null>(null);
const mobileSectionRef = ref<HTMLElement | null>(null);

useTextChoreography(headerBlockRef, { triggerRef: desktopTrackRef });
useTextChoreography(mobileSectionRef);

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);
const scrubProgress = ref(0);
const mobileActiveId = ref<ProductId>('i-tips');

const TARGET_PROGRESS: Record<ProductId, number> = {
  'i-tips': 0.08,
  'i-vision': 0.54,
  'i-assist': 0.92,
};

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

function clamp01(v: number): number {
  return Math.max(0, Math.min(1, v));
}

function easeInOut(t: number): number {
  const c = clamp01(t);
  return c < 0.5 ? 2 * c * c : 1 - Math.pow(-2 * c + 2, 2) / 2;
}

/**
 * Unhurried, jitter-free sequential stage windows across 340vh pure-CSS sticky track:
 *   0.00 - 0.24 : i-TIPS dwell plateau (opacity: 1, transform: none)
 *   0.24 - 0.34 : i-TIPS smooth cross-fade out + subtle lift & scale
 *   0.34 - 0.44 : i-Vision smooth cross-fade in + settle
 *   0.44 - 0.64 : i-Vision dwell plateau (opacity: 1, transform: none)
 *   0.64 - 0.74 : i-Vision smooth cross-fade out
 *   0.74 - 0.84 : i-Assist smooth cross-fade in
 *   0.84 - 1.00 : i-Assist dwell plateau (opacity: 1, transform: none)
 */
const activeIndex = computed<number>(() => {
  if (scrubProgress.value < 0.34) return 0;
  if (scrubProgress.value < 0.74) return 1;
  return 2;
});

const activeProduct = computed(() => PRODUCT_MODULES[activeIndex.value] ?? PRODUCT_MODULES[0]);

const mobileActiveProduct = computed(
  () => PRODUCT_MODULES.find((m) => m.id === mobileActiveId.value) ?? PRODUCT_MODULES[0],
);

function layerMetrics(index: number): { opacity: number; y: number; scale: number } {
  const p = scrubProgress.value;

  if (index === 0) {
    if (p <= 0.24) return { opacity: 1, y: 0, scale: 1 };
    if (p < 0.34) {
      const t = easeInOut((p - 0.24) / 0.1);
      return { opacity: 1 - t, y: -t * 18, scale: 1 - t * 0.016 };
    }
    return { opacity: 0, y: -18, scale: 0.984 };
  }

  if (index === 1) {
    if (p <= 0.34) return { opacity: 0, y: 18, scale: 0.984 };
    if (p < 0.44) {
      const t = easeInOut((p - 0.34) / 0.1);
      return { opacity: t, y: (1 - t) * 18, scale: 0.984 + t * 0.016 };
    }
    if (p <= 0.64) return { opacity: 1, y: 0, scale: 1 };
    if (p < 0.74) {
      const t = easeInOut((p - 0.64) / 0.1);
      return { opacity: 1 - t, y: -t * 18, scale: 1 - t * 0.016 };
    }
    return { opacity: 0, y: -18, scale: 0.984 };
  }

  if (p <= 0.74) return { opacity: 0, y: 18, scale: 0.984 };
  if (p < 0.84) {
    const t = easeInOut((p - 0.74) / 0.1);
    return { opacity: t, y: (1 - t) * 18, scale: 0.984 + t * 0.016 };
  }
  return { opacity: 1, y: 0, scale: 1 };
}

function layerStyle(index: number): CSSProperties {
  const { opacity, y, scale } = layerMetrics(index);
  // Clear transform completely once settled so fonts stay crystal sharp
  const isSettled = opacity >= 0.999 && Math.abs(y) < 0.05 && Math.abs(scale - 1) < 0.001;
  return {
    opacity: opacity.toFixed(3),
    transform: isSettled ? 'none' : `translateY(${y.toFixed(1)}px) scale(${scale.toFixed(4)})`,
    pointerEvents: opacity > 0.5 ? 'auto' : 'none',
    visibility: opacity <= 0.005 ? 'hidden' : 'visible',
  };
}

function jumpToProduct(id: ProductId): void {
  if (useStickyDesktop.value && desktopTrackRef.value && isDesktopViewportNow()) {
    const targetY = getStickyTrackScrollY(desktopTrackRef.value, TARGET_PROGRESS[id]);
    scrollToTarget(targetY, { offset: 0, duration: 0.9 });
  } else {
    mobileActiveId.value = id;
    scrollToTarget('#products', { offset: -80, duration: 0.75 });
  }
}

function handleSpotlightMove(e: MouseEvent): void {
  const el = e.currentTarget as HTMLElement | null;
  if (!el) return;
  const rect = el.getBoundingClientRect();
  el.style.setProperty('--spot-x', `${e.clientX - rect.left}px`);
  el.style.setProperty('--spot-y', `${e.clientY - rect.top}px`);
}

onMounted(() => {
  for (const mod of PRODUCT_MODULES) {
    const id = mod.id as ModuleId;
    const unregister = registerModuleAnchor(id, () => {
      if (useStickyDesktop.value && desktopTrackRef.value && isDesktopViewportNow()) {
        return getStickyTrackScrollY(desktopTrackRef.value, TARGET_PROGRESS[id as ProductId]);
      }
      mobileActiveId.value = id as ProductId;
      return document.getElementById('products');
    });
    cleanups.push(unregister);
  }

  if (prefersReducedMotionNow() || !desktopTrackRef.value) {
    useStickyDesktop.value = false;
    return;
  }

  mm = gsap.matchMedia();
  mm.add('(min-width: 1024px)', () => {
    const trackEl = desktopTrackRef.value;
    if (!trackEl) return;

    useStickyDesktop.value = true;
    const proxy = { progress: 0 };

    // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false) -> silky smooth with Lenis
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: trackEl,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 1.0,
        pin: false,
        invalidateOnRefresh: true,
      },
    });

    tl.to(proxy, {
      progress: 1,
      duration: 1,
      ease: 'none',
      onUpdate: () => {
        scrubProgress.value = proxy.progress;
      },
    });

    void nextTick(() => {
      ScrollTrigger.refresh();
    });

    return () => {
      tl.scrollTrigger?.kill();
      tl.kill();
      useStickyDesktop.value = false;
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
  <!-- Crisp White (#FFFFFF) Light Architectural Products Stage with Dark-Accented Consoles -->
  <section
    id="products"
    class="scroll-mt-20 relative bg-white border-b border-[#E2E8F0]"
    aria-label="Taikisha India IoT Products"
  >
    <!-- Desktop Pure CSS Sticky Track (340vh) + Smooth Scroll-Driven Cross-Fade + Vertical Step Rail -->
    <div
      ref="desktopTrackRef"
      class="relative h-[340vh]"
      :class="useStickyDesktop ? 'hidden lg:block' : 'hidden'"
    >
      <div class="sticky top-0 z-10 h-screen overflow-hidden flex items-center pt-20">
        <ModuleWatermarkIcons variant="products" :accent="activeProduct.accent" />

        <div class="taikisha-container w-full relative z-10">
          <!-- Asymmetric Editorial Top Header Row -->
          <div
            ref="headerBlockRef"
            class="flex items-end justify-between gap-8 pb-7 border-b border-[#E2E8F0]"
          >
            <div class="space-y-2.5 max-w-2xl">
              <p data-choreo="kicker" class="section-kicker">
                OUR PRODUCTS
              </p>
              <h2 class="font-display text-fluid-h2 font-bold text-[#0F172A]">
                <span data-choreo="headline-primary" class="inline-block">Proprietary Industrial</span>
                {{ ' ' }}
                <span data-choreo="headline-accent" class="inline-block text-[#2678C5]">IoT Platforms</span>
              </h2>
            </div>

            <div data-choreo="lead" class="text-right space-y-1 shrink-0 pb-1">
              <p class="font-mono text-xs font-semibold uppercase tracking-[0.14em]" :style="{ color: activeProduct.accent }">
                0{{ activeIndex + 1 }} / 03 · {{ activeProduct.name }}
              </p>
              <p class="text-xs text-[#64748B]">
                Scroll or select along the rail to explore
              </p>
            </div>
          </div>

          <!-- Asymmetric 12-Column Stage: Left Vertical Step Rail (2 cols) + In-Place Stage (10 cols) -->
          <div class="grid grid-cols-12 gap-8 xl:gap-10 items-center pt-7">
            <!-- Modern Vertical Step Rail & Click-to-Scroll Progress Track (NOT an Oval Pill Bar) -->
            <nav
              aria-label="Product stage steps"
              class="col-span-2 relative pl-5 space-y-4"
            >
              <!-- Vertical Track Rail -->
              <div
                class="absolute left-1.5 top-2 bottom-2 w-[2px] rounded-full bg-[#E2E8F0] overflow-hidden"
                aria-hidden="true"
              >
                <div
                  class="w-full rounded-full transition-colors duration-300"
                  :style="{
                    height: `${Math.max(14, scrubProgress * 100)}%`,
                    backgroundColor: activeProduct.accent,
                  }"
                />
              </div>

              <button
                v-for="(mod, idx) in PRODUCT_MODULES"
                :key="`rail-${mod.id}`"
                type="button"
                class="group relative w-full text-left py-2.5 px-3 rounded-xl transition-all duration-200"
                :class="
                  activeIndex === idx
                    ? 'bg-[#F8FAFC] shadow-[0_8px_20px_-14px_rgba(15,23,42,0.18)] border border-[#E2E8F0]'
                    : 'hover:bg-[#F8FAFC]/80 border border-transparent opacity-65 hover:opacity-100'
                "
                :aria-current="activeIndex === idx ? 'step' : undefined"
                @click="jumpToProduct(mod.id as ProductId)"
              >
                <!-- Rail Node Dot -->
                <span
                  class="absolute -left-[19px] top-1/2 -translate-y-1/2 w-2.5 h-2.5 rounded-full border-2 border-white transition-all duration-200"
                  :style="{
                    backgroundColor: activeIndex === idx ? mod.accent : '#CBD5E1',
                    transform: activeIndex === idx ? 'translateY(-50%) scale(1.2)' : 'translateY(-50%) scale(1)',
                  }"
                  aria-hidden="true"
                />
                <span
                  class="block font-mono text-[10px] font-semibold uppercase tracking-[0.14em]"
                  :style="{ color: activeIndex === idx ? mod.accent : '#64748B' }"
                >
                  0{{ idx + 1 }}
                </span>
                <span class="block font-display text-sm font-bold text-[#0F172A] mt-0.5">
                  {{ mod.name }}
                </span>
                <span class="block text-[11px] text-[#64748B] truncate">
                  {{ mod.shortTitle }}
                </span>
              </button>
            </nav>

            <!-- Strictly In-Place Smooth Cross-Fade Viewport (10 cols) -->
            <div class="col-span-10 relative min-h-[500px] xl:min-h-[525px]">
              <div
                v-for="(mod, idx) in PRODUCT_MODULES"
                :key="mod.id"
                class="absolute inset-0 grid grid-cols-12 gap-8 xl:gap-12 items-center"
                :style="layerStyle(idx)"
                :aria-hidden="activeIndex !== idx"
              >
                <!-- Editorial Copy Column (5 cols) -->
                <div class="col-span-5 space-y-4 xl:space-y-5">
                  <div class="flex items-center gap-3">
                    <span
                      class="w-11 h-11 rounded-xl flex items-center justify-center shrink-0"
                      :style="{
                        backgroundColor: mod.accentSoft,
                        color: mod.accent,
                        border: `1px solid ${mod.accent}2E`,
                      }"
                      aria-hidden="true"
                    >
                      <TechIcon :name="mod.icon" size-class="w-5 h-5" />
                    </span>

                    <div class="min-w-0">
                      <span
                        class="block font-mono text-[11px] font-semibold uppercase tracking-[0.14em]"
                        :style="{ color: mod.accent }"
                      >
                        {{ mod.shortTitle }}
                      </span>
                      <span class="block text-xs text-[#64748B] font-medium">
                        {{ mod.tagline }}
                      </span>
                    </div>
                  </div>

                  <h3 class="font-display text-fluid-h3 font-bold text-[#0F172A]">
                    {{ mod.name }}
                  </h3>

                  <p class="text-sm sm:text-base xl:text-[16.5px] leading-[1.65] text-[#475569]">
                    {{ mod.summary }}
                  </p>

                  <ul class="space-y-3 pt-1">
                    <li
                      v-for="item in mod.highlightItems"
                      :key="item.text"
                      class="flex items-start gap-3 text-sm leading-[1.58] text-[#334155]"
                    >
                      <span
                        class="mt-0.5 w-7 h-7 rounded-lg flex items-center justify-center shrink-0"
                        :style="{
                          backgroundColor: mod.accentSoft,
                          color: mod.accent,
                          border: `1px solid ${mod.accent}24`,
                        }"
                        aria-hidden="true"
                      >
                        <TechIcon :name="item.icon" size-class="w-3.5 h-3.5" />
                      </span>
                      <span class="pt-0.5">{{ item.text }}</span>
                    </li>
                  </ul>

                  <div class="pt-1.5">
                    <RouterLink
                      :to="mod.routePath"
                      :tabindex="activeIndex === idx ? 0 : -1"
                      class="group inline-flex items-center gap-2.5 font-display text-sm font-semibold hover:opacity-80 transition-opacity"
                      :style="{ color: mod.accent }"
                    >
                      <span>{{ mod.exploreLabel }}</span>
                      <span class="inline-block transition-transform duration-200 group-hover:translate-x-1.5" aria-hidden="true">→</span>
                    </RouterLink>
                  </div>
                </div>

                <!-- Dark-Accented Interactive Telemetry Console (7 cols) -->
                <div class="col-span-7">
                  <div
                    class="spotlight-frame"
                    @mousemove="handleSpotlightMove"
                  >
                    <div class="spotlight-frame-inner">
                      <TipsVisual v-if="mod.id === 'i-tips'" />
                      <VisionVisual v-else-if="mod.id === 'i-vision'" />
                      <AssistVisual v-else />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Mobile, Tablet & Reduced-Motion In-Place Cross-Fade Stage (< 1024px) -->
    <div
      ref="mobileSectionRef"
      :class="useStickyDesktop ? 'lg:hidden' : 'block'"
      class="relative z-10 py-20 md:py-24"
    >
      <div class="taikisha-container space-y-8">
        <div class="max-w-2xl space-y-3">
          <p data-choreo="kicker" class="section-kicker">OUR PRODUCTS</p>
          <h2 class="font-display text-fluid-h2 font-bold text-[#0F172A]">
            <span data-choreo="headline-primary" class="inline-block">Proprietary Industrial</span>
            {{ ' ' }}
            <span data-choreo="headline-accent" class="inline-block text-[#2678C5]">IoT Platforms</span>
          </h2>
          <p data-choreo="lead" class="text-fluid-lead text-[#475569]">
            Select a platform below to preview its live architecture and on-premise workflow.
          </p>
        </div>

        <!-- Soft-Rounded Interactive Step Cards for Mobile/Tablet -->
        <div class="grid grid-cols-3 gap-2.5" role="tablist" aria-label="Select product">
          <button
            v-for="(mod, idx) in PRODUCT_MODULES"
            :key="`mob-${mod.id}`"
            type="button"
            role="tab"
            :aria-selected="mobileActiveId === mod.id"
            class="rounded-2xl p-3 text-left transition-all border"
            :class="
              mobileActiveId === mod.id
                ? 'bg-[#0F172A] text-white border-[#0F172A] shadow-md'
                : 'bg-[#F8FAFC] text-[#0F172A] border-[#E2E8F0]'
            "
            @click="mobileActiveId = mod.id as ProductId"
          >
            <span
              class="block font-mono text-[10px] font-semibold"
              :style="{ color: mobileActiveId === mod.id ? '#7DD3FC' : mod.accent }"
            >
              0{{ idx + 1 }}
            </span>
            <span class="block font-display text-sm font-bold mt-0.5 truncate">{{ mod.name }}</span>
          </button>
        </div>

        <Transition name="product-stage" mode="out-in">
          <div :key="mobileActiveProduct.id" class="space-y-6">
            <div class="space-y-4">
              <div class="flex items-center gap-3">
                <span
                  class="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
                  :style="{
                    backgroundColor: mobileActiveProduct.accentSoft,
                    color: mobileActiveProduct.accent,
                    border: `1px solid ${mobileActiveProduct.accent}28`,
                  }"
                  aria-hidden="true"
                >
                  <TechIcon :name="mobileActiveProduct.icon" size-class="w-5 h-5" />
                </span>
                <div>
                  <span class="block font-mono text-[11px] font-semibold uppercase tracking-wider" :style="{ color: mobileActiveProduct.accent }">
                    {{ mobileActiveProduct.shortTitle }}
                  </span>
                  <h3 class="font-display text-2xl font-bold text-[#0F172A]">
                    {{ mobileActiveProduct.name }}
                  </h3>
                </div>
              </div>

              <p class="text-sm sm:text-base text-[#475569] leading-relaxed">
                {{ mobileActiveProduct.summary }}
              </p>

              <ul class="space-y-2.5">
                <li
                  v-for="item in mobileActiveProduct.highlightItems"
                  :key="item.text"
                  class="flex items-start gap-3 text-sm text-[#334155]"
                >
                  <span
                    class="mt-0.5 w-7 h-7 rounded-lg flex items-center justify-center shrink-0"
                    :style="{
                      backgroundColor: mobileActiveProduct.accentSoft,
                      color: mobileActiveProduct.accent,
                    }"
                    aria-hidden="true"
                  >
                    <TechIcon :name="item.icon" size-class="w-3.5 h-3.5" />
                  </span>
                  <span class="pt-0.5">{{ item.text }}</span>
                </li>
              </ul>

              <RouterLink
                :to="mobileActiveProduct.routePath"
                class="inline-flex items-center gap-2 font-display text-sm font-semibold"
                :style="{ color: mobileActiveProduct.accent }"
              >
                <span>{{ mobileActiveProduct.exploreLabel }}</span>
                <span aria-hidden="true">→</span>
              </RouterLink>
            </div>

            <div class="spotlight-frame">
              <div class="spotlight-frame-inner">
                <TipsVisual v-if="mobileActiveProduct.id === 'i-tips'" />
                <VisionVisual v-else-if="mobileActiveProduct.id === 'i-vision'" />
                <AssistVisual v-else />
              </div>
            </div>
          </div>
        </Transition>
      </div>
    </div>
  </section>
</template>
