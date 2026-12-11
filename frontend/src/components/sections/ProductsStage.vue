<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import ScrambleText from '@/components/common/ScrambleText.vue';
import TipsScadaConsole from '@/components/visuals/TipsScadaConsole.vue';
import ProductsMorph3D, { type MorphProductId } from '@/components/visuals/ProductsMorph3D.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import {
  getStickyTrackScrollY,
  registerModuleAnchor,
  scrollToTarget,
} from '@/composables/useLenisScroll';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

interface ProductMinimalSpec {
  id: MorphProductId;
  index: string;
  eyebrow: string;
  name: string;
  sentence: string;
  chips: [string, string, string];
  accent: string;
  accentSoft: string;
  routePath: string;
}

const SKELETON_PRODUCTS: ProductMinimalSpec[] = [
  {
    id: 'i-tips',
    index: '01',
    eyebrow: '01 · INDUSTRIAL IOT SUITE',
    name: 'i-TIPS',
    sentence:
      'Industrial IoT suite automating, monitoring, and enhancing production workflows from shop-floor PLCs to management dashboards.',
    chips: ['Live Dashboards', 'EMS & PPMS', 'Designer & PLC Configs'],
    accent: '#2678C5',
    accentSoft: '#EBF4FC',
    routePath: '/products/i-tips',
  },
  {
    id: 'i-vision',
    index: '02',
    eyebrow: '02 · VISUAL AI STUDIO',
    name: 'i-Vision',
    sentence:
      'No-code visual AI studio to build, train, and monitor multi-camera inspection workflows.',
    chips: ['Drag & Drop', 'Multi-Cam', 'Alerts'],
    accent: '#4F46E5',
    accentSoft: '#EEF2FF',
    routePath: '/products/i-vision',
  },
  {
    id: 'i-assist',
    index: '03',
    eyebrow: '03 · ON-PREMISE AI',
    name: 'i-Assist',
    sentence:
      '100% air-gapped multilingual voice and chat AI—standalone or integrated with your plant systems.',
    chips: ['English', 'Hindi', 'Japanese'],
    accent: '#0D9488',
    accentSoft: '#F0FDFA',
    routePath: '/products/i-assist',
  },
];

const PRODUCT_IDS: MorphProductId[] = ['i-tips', 'i-vision', 'i-assist'];

const TARGET_PROGRESS: Record<MorphProductId, number> = {
  'i-tips': 0.1,
  'i-vision': 0.5,
  'i-assist': 0.9,
};

const { products } = useSiteContent();

const stageProducts = computed<ProductMinimalSpec[]>(() => {
  if (!products.value.length) return SKELETON_PRODUCTS;
  return PRODUCT_IDS.map((id, idx) => {
    const fallback = SKELETON_PRODUCTS[idx];
    const fromApi = products.value.find((m) => m.id === id);
    if (!fromApi) return fallback;
    return {
      id,
      index: fromApi.index || fallback.index,
      eyebrow: fromApi.eyebrow || fallback.eyebrow,
      name: fromApi.name || fallback.name,
      sentence: fromApi.stageSentence || fromApi.summary || fallback.sentence,
      chips: fromApi.chips && fromApi.chips.length === 3 ? fromApi.chips : fallback.chips,
      accent: fromApi.accent || fallback.accent,
      accentSoft: fromApi.accentSoft || fallback.accentSoft,
      routePath: fromApi.routePath || fallback.routePath,
    };
  });
});

const stickyTrackRef = ref<HTMLElement | null>(null);
const stickyStageRef = ref<HTMLElement | null>(null);
const activeProductId = ref<MorphProductId>('i-tips');
const scrubProgress = ref(0);
const useStickyStage = ref(!prefersReducedMotionNow());
const stageWidth = ref(typeof window !== 'undefined' ? window.innerWidth : 1440);
const stageHeight = ref(typeof window !== 'undefined' ? window.innerHeight : 900);

const stageAspect = computed(() =>
  stageHeight.value > 0 ? stageWidth.value / stageHeight.value : 16 / 9,
);
// Short landscape phones (<= 540px tall in landscape) get a compact 1.1fr / 1fr split inside 100svh
const isShortLandscape = computed(
  () => stageHeight.value <= 540 && stageWidth.value > stageHeight.value,
);
// Desktop & landscape/unfolded tablets/foldables switch live via ResizeObserver without reload
const useTwoColumnLayout = computed(
  () =>
    !isShortLandscape.value &&
    (stageWidth.value >= 1024 || (stageWidth.value >= 740 && stageAspect.value >= 1.15)),
);

let stickyTrigger: ScrollTrigger | null = null;
let stageResizeObserver: ResizeObserver | null = null;
const cleanups: Array<() => void> = [];

function syncStageDimensions(): void {
  const el = stickyStageRef.value;
  if (el && el.clientWidth > 0 && el.clientHeight > 0) {
    stageWidth.value = el.clientWidth;
    stageHeight.value = el.clientHeight;
  } else if (typeof window !== 'undefined') {
    stageWidth.value = window.innerWidth;
    stageHeight.value = window.innerHeight;
  }
}

const activeSpec = computed<ProductMinimalSpec>(
  () => stageProducts.value.find((p) => p.id === activeProductId.value) ?? stageProducts.value[0],
);

/**
 * Clean 3-band scroll mapping across the unobstructed sticky track (240svh mobile / 380vh desktop):
 *   0.00 – 0.33 -> i-TIPS
 *   0.33 – 0.66 -> i-Vision
 *   0.66 – 1.00 -> i-Assist
 */
function productIdForProgress(progress: number): MorphProductId {
  if (progress < 0.33) return 'i-tips';
  if (progress < 0.66) return 'i-vision';
  return 'i-assist';
}

function jumpToProduct(id: MorphProductId): void {
  activeProductId.value = id;
  if (useStickyStage.value && stickyTrackRef.value) {
    const targetY = getStickyTrackScrollY(stickyTrackRef.value, TARGET_PROGRESS[id]);
    scrollToTarget(targetY, { offset: 0, duration: 0.75 });
  }
}

onMounted(() => {
  for (const id of PRODUCT_IDS) {
    const unregister = registerModuleAnchor(id, () => {
      if (useStickyStage.value && stickyTrackRef.value) {
        return getStickyTrackScrollY(stickyTrackRef.value, TARGET_PROGRESS[id]);
      }
      activeProductId.value = id;
      return document.getElementById(id) ?? document.getElementById('products');
    });
    cleanups.push(unregister);
  }

  syncStageDimensions();
  if (typeof window !== 'undefined') {
    window.addEventListener('resize', syncStageDimensions, { passive: true });
    window.addEventListener('orientationchange', syncStageDimensions, { passive: true });
    cleanups.push(() => {
      window.removeEventListener('resize', syncStageDimensions);
      window.removeEventListener('orientationchange', syncStageDimensions);
    });
  }

  if (stickyStageRef.value && typeof ResizeObserver !== 'undefined') {
    stageResizeObserver = new ResizeObserver(() => {
      syncStageDimensions();
    });
    stageResizeObserver.observe(stickyStageRef.value);
    cleanups.push(() => {
      stageResizeObserver?.disconnect();
      stageResizeObserver = null;
    });
  }

  if (prefersReducedMotionNow() || !stickyTrackRef.value) {
    useStickyStage.value = false;
    return;
  }

  useStickyStage.value = true;

  // Pure CSS position:sticky + native scroll-driven GSAP ScrollTrigger (pin: false, snap: false) on BOTH mobile & desktop
  stickyTrigger = ScrollTrigger.create({
    trigger: stickyTrackRef.value,
    start: 'top top',
    end: 'bottom bottom',
    scrub: true,
    pin: false,
    invalidateOnRefresh: true,
    onUpdate: (self) => {
      scrubProgress.value = self.progress;
      const nextId = productIdForProgress(self.progress);
      if (activeProductId.value !== nextId) {
        activeProductId.value = nextId;
      }
    },
  });

  void nextTick(() => {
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
  <!-- Unobstructed Sticky Products Track (#F4F7FB) — 240svh Mobile / 380vh Desktop, zero ancestor overflow:hidden -->
  <section
    id="products"
    class="scroll-mt-20 relative z-[30] bg-[#F4F7FB] border-t border-[#E2E8F0] text-[#0F172A] overflow-x-clip"
    aria-label="Taikisha India IoT Products"
  >
    <div
      ref="stickyTrackRef"
      class="relative bg-[#F4F7FB]"
      :class="useStickyStage ? 'h-[240svh] lg:h-[380vh]' : ''"
    >
      <!-- Unified In-Place Sticky Single-Viewport Switcher (100svh across Phones, Foldables, Tablets, Laptops & 4K LEDs) -->
      <div
        v-if="useStickyStage"
        ref="stickyStageRef"
        class="w-full bg-[#F4F7FB] sticky top-0 h-[100svh] flex items-center overflow-x-clip"
        :style="{
          paddingTop: isShortLandscape
            ? 'calc(3.75rem + env(safe-area-inset-top, 0px))'
            : 'calc(4.25rem + env(safe-area-inset-top, 0px))',
          paddingBottom: isShortLandscape
            ? 'max(0.5rem, env(safe-area-inset-bottom, 0px))'
            : 'max(0.75rem, env(safe-area-inset-bottom, 0px))',
        }"
      >
        <div class="taikisha-container w-full relative z-10">
          <!-- SHORT LANDSCAPE PHONES (<= 540px height, landscape): Compact 1.1fr / 1fr Split Inside 100svh -->
          <div
            v-if="isShortLandscape"
            class="grid grid-cols-[1.1fr_1fr] gap-3.5 items-center"
          >
            <!-- Left 1.1fr: Compact Visual Viewport -->
            <div class="relative w-full h-[clamp(210px,68svh,360px)]">
              <div
                class="h-full transition-all duration-400"
                :class="
                  activeProductId === 'i-tips'
                    ? 'relative z-20 opacity-100 scale-100 pointer-events-auto'
                    : 'absolute inset-0 z-10 opacity-0 scale-[0.985] pointer-events-none'
                "
                :aria-hidden="activeProductId !== 'i-tips'"
              >
                <TipsScadaConsole />
              </div>

              <div
                class="h-full transition-all duration-400"
                :class="
                  activeProductId !== 'i-tips'
                    ? 'relative z-20 opacity-100 scale-100 pointer-events-auto'
                    : 'absolute inset-0 z-10 opacity-0 scale-[0.985] pointer-events-none'
                "
                :aria-hidden="activeProductId === 'i-tips'"
              >
                <ProductsMorph3D
                  :active-product="activeProductId"
                  :scrub-progress="scrubProgress"
                />
              </div>
            </div>

            <!-- Right 1fr: Compact Tabs + Copy + CTA -->
            <div class="flex flex-col gap-2 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <nav
                  aria-label="Product showcase tabs"
                  class="inline-flex items-center rounded-xl bg-white border border-slate-200 p-0.5 shadow-2xs gap-0.5"
                >
                  <button
                    v-for="prod in stageProducts"
                    :key="`land-tab-${prod.id}`"
                    type="button"
                    class="min-h-[34px] px-2.5 py-1 rounded-lg font-display text-[11px] font-bold transition-all duration-200 whitespace-nowrap"
                    :style="
                      activeProductId === prod.id
                        ? { backgroundColor: prod.accent, color: '#FFFFFF' }
                        : { color: '#475569' }
                    "
                    :aria-current="activeProductId === prod.id ? 'step' : undefined"
                    @click="jumpToProduct(prod.id)"
                  >
                    {{ prod.name }}
                  </button>
                </nav>
                <span class="font-sans text-[11px] font-semibold text-[#475569] tabular-nums shrink-0">
                  {{ activeSpec.index }}/03
                </span>
              </div>

              <Transition name="product-morph" mode="out-in">
                <div :key="`land-head-${activeSpec.id}`" class="space-y-1">
                  <p
                    class="font-sans text-[10px] font-semibold uppercase tracking-[0.12em]"
                    :style="{ color: activeSpec.accent }"
                  >
                    {{ activeSpec.eyebrow }}
                  </p>
                  <h2 class="font-display text-fluid-h3 font-bold tracking-[-0.03em] leading-[1.06] text-[#0F172A]">
                    {{ activeSpec.name }}
                  </h2>
                  <p class="text-fluid-body text-[#334155] line-clamp-2">
                    {{ activeSpec.sentence }}
                  </p>
                </div>
              </Transition>

              <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
                <span
                  v-for="chip in activeSpec.chips"
                  :key="`land-chip-${activeSpec.id}-${chip}`"
                  class="shrink-0 inline-flex items-center rounded-full bg-white border border-[#CBD5E1] px-2.5 py-1 font-sans text-[11px] font-medium text-[#0F172A] whitespace-nowrap"
                >
                  <span
                    class="w-1.5 h-1.5 rounded-full mr-1.5 shrink-0"
                    :style="{ backgroundColor: activeSpec.accent }"
                    aria-hidden="true"
                  />
                  {{ chip }}
                </span>
              </div>

              <div class="pt-0.5">
                <RouterLink
                  :to="activeSpec.routePath"
                  class="group inline-flex items-center justify-center gap-2 min-h-[38px] px-3 py-1.5 rounded-xl text-white text-xs font-semibold shadow-sm transition-all duration-200"
                  :style="{ backgroundColor: activeSpec.accent }"
                >
                  <ScrambleText text="Explore More" />
                  <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
                </RouterLink>
              </div>
            </div>
          </div>

          <!-- PORTRAIT PHONES & NARROW TABLETS: 3D/Visual Frame on Top (clamp(230px, 38svh, 430px)) + Crisp Text/Controls Below -->
          <div v-else-if="!useTwoColumnLayout" class="flex flex-col gap-2.5 sm:gap-3.5">
            <!-- Top Clickable Compact Segmented Tabs (44px tap targets) -->
            <div class="flex items-center justify-between gap-2">
              <nav
                aria-label="Product showcase tabs"
                class="inline-flex items-center rounded-xl bg-white border border-slate-200 p-1 shadow-2xs gap-1"
              >
                <button
                  v-for="prod in stageProducts"
                  :key="`mob-tab-${prod.id}`"
                  type="button"
                  class="min-h-[38px] px-3 py-1.5 rounded-lg font-display text-xs font-bold transition-all duration-200 whitespace-nowrap"
                  :style="
                    activeProductId === prod.id
                      ? { backgroundColor: prod.accent, color: '#FFFFFF' }
                      : { color: '#475569' }
                  "
                  :aria-current="activeProductId === prod.id ? 'step' : undefined"
                  @click="jumpToProduct(prod.id)"
                >
                  {{ prod.name }}
                </button>
              </nav>

              <div class="flex items-center gap-1.5 font-sans text-xs font-semibold text-[#475569] tabular-nums shrink-0">
                <span class="w-10 h-1 rounded-full bg-[#CBD5E1] overflow-hidden inline-block" aria-hidden="true">
                  <span
                    class="block h-full transition-all duration-150"
                    :style="{
                      width: `${Math.max(10, Math.round(scrubProgress * 100))}%`,
                      backgroundColor: activeSpec.accent,
                    }"
                  />
                </span>
                <span>{{ activeSpec.index }}/03</span>
              </div>
            </div>

            <!-- Dedicated Visual / 3D Viewport on Top (clamp(230px, 38svh, 430px)) -->
            <div class="relative w-full">
              <div
                class="transition-all duration-400"
                :class="
                  activeProductId === 'i-tips'
                    ? 'relative z-20 opacity-100 scale-100 pointer-events-auto'
                    : 'absolute inset-0 z-10 opacity-0 scale-[0.985] pointer-events-none'
                "
                :aria-hidden="activeProductId !== 'i-tips'"
              >
                <TipsScadaConsole />
              </div>

              <div
                class="transition-all duration-400"
                :class="
                  activeProductId !== 'i-tips'
                    ? 'relative z-20 opacity-100 scale-100 pointer-events-auto'
                    : 'absolute inset-0 z-10 opacity-0 scale-[0.985] pointer-events-none'
                "
                :aria-hidden="activeProductId === 'i-tips'"
              >
                <ProductsMorph3D
                  :active-product="activeProductId"
                  :scrub-progress="scrubProgress"
                />
              </div>
            </div>

            <!-- Crisp Non-Overlapping Text, Chips & CTA Cleanly Below Visual -->
            <div class="space-y-2 sm:space-y-2.5 pt-0.5">
              <Transition name="product-morph" mode="out-in">
                <div :key="`mob-head-${activeSpec.id}`" class="space-y-1">
                  <p
                    class="font-sans text-[11px] font-semibold uppercase tracking-[0.13em]"
                    :style="{ color: activeSpec.accent }"
                  >
                    {{ activeSpec.eyebrow }}
                  </p>
                  <h2 class="font-display text-fluid-h3 font-bold tracking-[-0.03em] leading-[1.08] text-[#0F172A]">
                    {{ activeSpec.name }}
                  </h2>
                  <p class="text-fluid-body leading-snug text-[#334155] line-clamp-2">
                    {{ activeSpec.sentence }}
                  </p>
                </div>
              </Transition>

              <div class="flex items-center gap-2 overflow-x-auto no-scrollbar">
                <span
                  v-for="chip in activeSpec.chips"
                  :key="`mob-chip-${activeSpec.id}-${chip}`"
                  class="shrink-0 inline-flex items-center rounded-full bg-white border border-[#CBD5E1] px-3 py-1.5 font-sans text-xs font-medium text-[#0F172A] shadow-2xs whitespace-nowrap"
                >
                  <span
                    class="w-1.5 h-1.5 rounded-full mr-1.5 shrink-0"
                    :style="{ backgroundColor: activeSpec.accent }"
                    aria-hidden="true"
                  />
                  {{ chip }}
                </span>
              </div>

              <div class="flex items-center justify-between gap-3">
                <RouterLink
                  :to="activeSpec.routePath"
                  class="group inline-flex items-center justify-center gap-2 min-h-[44px] px-4 py-2 rounded-xl text-white text-xs sm:text-sm font-semibold shadow-sm transition-all duration-200"
                  :style="{ backgroundColor: activeSpec.accent }"
                >
                  <ScrambleText text="Explore More" />
                  <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
                </RouterLink>
                <span class="text-[11px] font-medium text-[#64748B]">
                  Scroll or tap tabs
                </span>
              </div>
            </div>
          </div>

          <!-- TABLET LANDSCAPE / UNFOLDED FOLDABLES / LAPTOPS / DESKTOPS / 4K LEDS: Visual-First 4 / 8 Split -->
          <div v-else class="grid grid-cols-12 gap-6 lg:gap-8 xl:gap-12 items-center">
            <!-- LEFT 4 COLS: Minimal Step Index + Active Product Eyebrow, Title, 1 Sentence, 3 Chips, Explore More CTA -->
            <div class="col-span-5 lg:col-span-4 flex flex-col gap-[clamp(0.85rem,2.4svh,1.75rem)]">
              <!-- Minimal Clickable 01 / 02 / 03 Index Strip -->
              <nav
                aria-label="Product showcase index"
                class="flex flex-wrap items-center gap-4 lg:gap-5 border-b border-[#E2E8F0] pb-3"
              >
                <button
                  v-for="prod in stageProducts"
                  :key="`idx-${prod.id}`"
                  type="button"
                  class="group inline-flex items-center gap-2 min-h-[44px] font-sans text-sm font-medium tracking-[0.04em] transition-colors duration-200 pb-1 border-b-2 cursor-pointer"
                  :style="{
                    color: activeProductId === prod.id ? prod.accent : '#475569',
                    borderBottomColor: activeProductId === prod.id ? prod.accent : 'transparent',
                  }"
                  :aria-current="activeProductId === prod.id ? 'step' : undefined"
                  @click="jumpToProduct(prod.id)"
                >
                  <span class="tabular-nums">{{ prod.index }}</span>
                  <span class="font-display font-bold tracking-normal">{{ prod.name }}</span>
                </button>
              </nav>

              <!-- Active Product Minimal Editorial Lockup (0.45s In-Place Cross-Fade, DPI-safe vertical rhythm) -->
              <div class="flex flex-col justify-center">
                <Transition name="product-morph" mode="out-in">
                  <div :key="activeSpec.id" class="space-y-[clamp(0.75rem,2svh,1.5rem)]">
                    <p
                      class="font-sans text-xs sm:text-sm font-medium uppercase tracking-[0.14em]"
                      :style="{ color: activeSpec.accent }"
                    >
                      {{ activeSpec.eyebrow }}
                    </p>

                    <h2
                      class="font-display text-fluid-h3 font-bold tracking-[-0.032em] leading-[1.06] text-[#0F172A]"
                    >
                      {{ activeSpec.name }}
                    </h2>

                    <p class="text-fluid-body text-[#334155] max-w-md">
                      {{ activeSpec.sentence }}
                    </p>

                    <!-- 3 Minimal Keyword Chips -->
                    <div class="flex flex-wrap items-center gap-2 pt-0.5">
                      <span
                        v-for="chip in activeSpec.chips"
                        :key="chip"
                        class="inline-flex items-center rounded-full bg-white border border-[#CBD5E1] px-3 py-1.5 sm:px-3.5 sm:py-1.5 font-sans text-xs sm:text-sm font-medium text-[#0F172A] shadow-xs"
                      >
                        <span
                          class="w-2 h-2 rounded-full mr-2 shrink-0"
                          :style="{ backgroundColor: activeSpec.accent }"
                          aria-hidden="true"
                        />
                        {{ chip }}
                      </span>
                    </div>

                    <!-- Primary Explore More CTA -->
                    <div class="pt-1 flex items-center justify-between gap-4">
                      <RouterLink
                        :to="activeSpec.routePath"
                        class="group inline-flex items-center justify-center gap-2 min-h-[44px] px-4 py-2 sm:px-5 rounded-xl text-white text-xs sm:text-sm font-semibold shadow-sm hover:-translate-y-0.5 hover:shadow-md transition-all duration-200"
                        :style="{ backgroundColor: activeSpec.accent }"
                      >
                        <ScrambleText text="Explore More" />
                        <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
                      </RouterLink>

                      <div class="flex items-center gap-2.5 font-sans text-xs sm:text-sm font-medium text-[#334155] tabular-nums">
                        <span class="w-12 sm:w-14 h-[3px] rounded-full bg-[#CBD5E1] overflow-hidden inline-block" aria-hidden="true">
                          <span
                            class="block h-full transition-all duration-150"
                            :style="{
                              width: `${Math.max(8, Math.round(scrubProgress * 100))}%`,
                              backgroundColor: activeSpec.accent,
                            }"
                          />
                        </span>
                        <span>{{ activeSpec.index }} / 03</span>
                      </div>
                    </div>
                  </div>
                </Transition>
              </div>
            </div>

            <!-- RIGHT 8 COLS: Razor-Sharp 3D-Tilted Live SCADA Console (i-TIPS) & Clean Interactive 3D Models (i-Vision / i-Assist) -->
            <div class="col-span-7 lg:col-span-8 relative">
              <div
                class="transition-all duration-500"
                :class="
                  activeProductId === 'i-tips'
                    ? 'relative z-20 opacity-100 scale-100 pointer-events-auto'
                    : 'absolute inset-0 z-10 opacity-0 scale-[0.985] pointer-events-none'
                "
                :aria-hidden="activeProductId !== 'i-tips'"
              >
                <TipsScadaConsole />
              </div>

              <div
                class="transition-all duration-500"
                :class="
                  activeProductId !== 'i-tips'
                    ? 'relative z-20 opacity-100 scale-100 pointer-events-auto'
                    : 'absolute inset-0 z-10 opacity-0 scale-[0.985] pointer-events-none'
                "
                :aria-hidden="activeProductId === 'i-tips'"
              >
                <ProductsMorph3D
                  :active-product="activeProductId"
                  :scrub-progress="scrubProgress"
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Reduced-Motion Fallback Only -->
      <div v-else class="w-full bg-[#F4F7FB] divide-y divide-[#E2E8F0]">
        <article
          v-for="prod in stageProducts"
          :key="`mob-prod-${prod.id}`"
          :id="prod.id"
          class="scroll-mt-20 py-10 md:py-20"
        >
          <div class="taikisha-container space-y-6">
            <!-- 1. Eyebrow + 2. Heading FIRST -->
            <div data-anim="heading" class="space-y-2.5 max-w-2xl">
              <p
                class="font-sans text-xs sm:text-sm font-semibold uppercase tracking-[0.14em]"
                :style="{ color: prod.accent }"
              >
                {{ prod.eyebrow }}
              </p>
              <h2
                class="font-display text-fluid-h3 font-bold tracking-[-0.03em] leading-[1.08] text-[#0F172A]"
              >
                {{ prod.name }}
              </h2>
            </div>

            <!-- 3. Short 1-sentence description -->
            <p data-anim="desc" class="text-sm sm:text-base lg:text-lg leading-[1.6] text-[#334155] max-w-2xl">
              {{ prod.sentence }}
            </p>

            <!-- 4. Dedicated Unobstructed Visual / 3D Viewport (Zero overlapping text/pills over 3D models) -->
            <div data-anim="stage" class="space-y-5">
              <div v-if="prod.id === 'i-tips'" class="w-full rounded-2xl overflow-hidden">
                <TipsScadaConsole />
              </div>
              <ProductsMorph3D
                v-else
                :active-product="prod.id"
                :mobile-standalone="true"
              />

              <!-- 5. Keyword Chips + Primary Explore More CTA Cleanly Below the Visual -->
              <div class="flex flex-wrap items-center gap-2.5 pt-1">
                <span
                  v-for="chip in prod.chips"
                  :key="`mob-chip-${prod.id}-${chip}`"
                  class="inline-flex items-center rounded-full bg-white border border-[#CBD5E1] px-3 py-1.5 sm:px-4 sm:py-2 font-sans text-xs sm:text-sm font-medium text-[#0F172A] shadow-xs"
                >
                  <span
                    class="w-2 h-2 rounded-full mr-2 shrink-0"
                    :style="{ backgroundColor: prod.accent }"
                    aria-hidden="true"
                  />
                  {{ chip }}
                </span>
              </div>

              <div>
                <RouterLink
                  :to="prod.routePath"
                  class="group inline-flex items-center justify-center gap-2 min-h-[40px] sm:min-h-[44px] px-3 py-1.5 sm:px-4 sm:py-2 rounded-xl text-white text-xs sm:text-sm font-semibold shadow-sm transition-all duration-200"
                  :style="{ backgroundColor: prod.accent }"
                >
                  <ScrambleText text="Explore More" />
                  <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
                </RouterLink>
              </div>
            </div>
          </div>
        </article>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* Smooth 0.45s In-Place Cross-Fade + y: 16px Motion (Zero residual transform at rest) */
.product-morph-enter-active,
.product-morph-leave-active {
  transition:
    opacity 0.42s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.42s cubic-bezier(0.22, 1, 0.36, 1);
}

.product-morph-enter-from {
  opacity: 0;
  transform: translateY(16px);
}

.product-morph-leave-to {
  opacity: 0;
  transform: translateY(-12px);
}
</style>
