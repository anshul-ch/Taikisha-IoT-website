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
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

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
    eyebrow: '01 · INDUSTRIAL SCADA',
    name: 'i-TIPS',
    sentence:
      'Unified plant-floor SCADA for real-time production visibility, OEE analytics, and equipment health.',
    chips: ['OPC-UA', 'OEE', 'Real-Time'],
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

const desktopTrackRef = ref<HTMLElement | null>(null);
const activeProductId = ref<MorphProductId>('i-tips');
const scrubProgress = ref(0);
const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

const activeSpec = computed<ProductMinimalSpec>(
  () => stageProducts.value.find((p) => p.id === activeProductId.value) ?? stageProducts.value[0],
);

/**
 * Clean 3-band scroll mapping across the unobstructed 380vh sticky track:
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
  if (useStickyDesktop.value && desktopTrackRef.value && isDesktopViewportNow()) {
    const targetY = getStickyTrackScrollY(desktopTrackRef.value, TARGET_PROGRESS[id]);
    scrollToTarget(targetY, { offset: 0, duration: 0.9 });
  }
}

onMounted(() => {
  for (const id of PRODUCT_IDS) {
    const unregister = registerModuleAnchor(id, () => {
      if (useStickyDesktop.value && desktopTrackRef.value && isDesktopViewportNow()) {
        return getStickyTrackScrollY(desktopTrackRef.value, TARGET_PROGRESS[id]);
      }
      activeProductId.value = id;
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

    // Pure CSS position:sticky + scrubbed GSAP ScrollTrigger (pin: false, snap: false)
    const st = ScrollTrigger.create({
      trigger: trackEl,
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

    return () => {
      st.kill();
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
  <!-- Unobstructed 380vh Sticky Products Track (#F4F7FB) — Zero ancestor clip-path / transform / filter / overflow:hidden -->
  <section
    id="products"
    class="scroll-mt-20 relative z-[30] bg-[#F4F7FB] border-t border-[#E2E8F0] text-[#0F172A]"
    aria-label="Taikisha India IoT Products"
  >
    <div
      ref="desktopTrackRef"
      class="relative bg-[#F4F7FB]"
      :class="useStickyDesktop ? 'lg:h-[380vh]' : ''"
    >
      <div
        class="w-full bg-[#F4F7FB]"
        :class="
          useStickyDesktop
            ? 'lg:sticky lg:top-0 lg:h-screen lg:flex lg:items-center lg:pt-20'
            : 'py-20 md:py-24'
        "
      >
        <div class="taikisha-container w-full relative z-10">
          <!-- Visual-First 4 / 8 Split: Minimal Left Copy (4 cols) + Expansive 3D Interactive Stage (8 cols) -->
          <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 xl:gap-12 items-center">
            <!-- LEFT 4 COLS: Minimal Step Index + Active Product Eyebrow, Title, 1 Sentence, 3 Chips, Explore More CTA -->
            <div class="lg:col-span-4 flex flex-col gap-7">
              <!-- Minimal Clickable 01 / 02 / 03 Index Strip -->
              <nav
                aria-label="Product showcase index"
                class="flex items-center gap-5 border-b border-[#E2E8F0] pb-4"
              >
                <button
                  v-for="prod in stageProducts"
                  :key="`idx-${prod.id}`"
                  type="button"
                  class="group inline-flex items-center gap-2 font-mono text-sm font-semibold tracking-[0.08em] transition-colors duration-200 pb-1.5 border-b-2"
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

              <!-- Active Product Minimal Editorial Lockup (0.45s In-Place Cross-Fade) -->
              <div class="min-h-[300px] sm:min-h-[320px] flex flex-col justify-center">
                <Transition name="product-morph" mode="out-in">
                  <div :key="activeSpec.id" class="space-y-6">
                    <p
                      class="font-mono text-sm font-semibold uppercase tracking-[0.14em]"
                      :style="{ color: activeSpec.accent }"
                    >
                      {{ activeSpec.eyebrow }}
                    </p>

                    <h2
                      class="font-display font-bold tracking-[-0.035em] leading-[1.02] text-[#0F172A]"
                      style="font-size: clamp(2.6rem, 4.4vw, 4.1rem);"
                    >
                      {{ activeSpec.name }}
                    </h2>

                    <p class="text-base sm:text-lg leading-[1.6] text-[#334155] max-w-md">
                      {{ activeSpec.sentence }}
                    </p>

                    <!-- 3 Minimal Keyword Chips (>= 13px-14px) -->
                    <div class="flex flex-wrap items-center gap-2.5 pt-1">
                      <span
                        v-for="chip in activeSpec.chips"
                        :key="chip"
                        class="inline-flex items-center rounded-full bg-white border border-[#CBD5E1] px-4 py-1.5 font-mono text-sm font-semibold text-[#0F172A] shadow-xs"
                      >
                        <span
                          class="w-2 h-2 rounded-full mr-2 shrink-0"
                          :style="{ backgroundColor: activeSpec.accent }"
                          aria-hidden="true"
                        />
                        {{ chip }}
                      </span>
                    </div>

                    <!-- Primary Explore More CTA (Glyph-Scramble Hover -> Dedicated Product Detail View) -->
                    <div class="pt-2 flex items-center justify-between gap-4">
                      <RouterLink
                        :to="activeSpec.routePath"
                        class="group inline-flex items-center justify-center gap-2.5 min-h-[48px] px-6 rounded-xl text-white text-base font-semibold shadow-sm hover:-translate-y-0.5 hover:shadow-md transition-all duration-200"
                        :style="{ backgroundColor: activeSpec.accent }"
                      >
                        <ScrambleText text="Explore More" />
                        <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
                      </RouterLink>

                      <div
                        v-if="useStickyDesktop"
                        class="hidden sm:flex items-center gap-2.5 font-mono text-sm font-semibold text-[#334155] tabular-nums"
                      >
                        <span class="w-14 h-[3px] rounded-full bg-[#CBD5E1] overflow-hidden inline-block" aria-hidden="true">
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
            <div class="lg:col-span-8 relative">
              <!-- Live Vector-Sharp 3D-Tilted SCADA HMI Console for 01 · i-TIPS -->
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

              <!-- Persistent WebGL Interactive 3D Stage for 02 · i-Vision & 03 · i-Assist (Zero Re-Init Flicker) -->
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
