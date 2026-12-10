<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon, { type TechIconName } from '@/components/common/TechIcon.vue';
import ProductsMorph3D, { type MorphProductId } from '@/components/visuals/ProductsMorph3D.vue';
import { PRODUCT_MODULES, type ModuleId } from '@/data/siteContent';
import {
  getStickyTrackScrollY,
  registerModuleAnchor,
  scrollToTarget,
} from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

interface ProductSpecRow {
  label: 'DEPLOYMENT' | 'SCOPE' | 'INTEGRATION';
  value: string;
}

interface ProductCapabilityCard {
  icon: TechIconName;
  title: string;
  detail: string;
}

interface ProductStageSpec {
  id: MorphProductId;
  index: string;
  kicker: string;
  accent: string;
  accentSoft: string;
  subtitle: string;
  metaRows: ProductSpecRow[];
  cards: [ProductCapabilityCard, ProductCapabilityCard];
}

const PRODUCT_SPECS: Record<MorphProductId, ProductStageSpec> = {
  'i-tips': {
    id: 'i-tips',
    index: '01',
    kicker: '01 · SCADA & TELEMETRY',
    accent: '#2678C5',
    accentSoft: '#EBF4FC',
    subtitle: 'Integrated Plant Suite — Industrial SCADA',
    metaRows: [
      { label: 'DEPLOYMENT', value: '100% On-Premise · Plant LAN' },
      { label: 'SCOPE', value: 'Unified SCADA, Production/Runtime, OEE, Equipment Health' },
      { label: 'INTEGRATION', value: 'OPC-UA · Modbus TCP · Native Bridge to i-Assist & XR' },
    ],
    cards: [
      {
        icon: 'gauge',
        title: 'Deterministic OEE & Runtime',
        detail: 'Live shift availability, performance, quality, and micro-stop attribution across multi-vendor PLCs.',
      },
      {
        icon: 'activity',
        title: 'Proactive Equipment Health',
        detail: 'Thermal, load, and cycle drift monitoring for ovens, motors, conveyors, and paint booths.',
      },
    ],
  },
  'i-vision': {
    id: 'i-vision',
    index: '02',
    kicker: '02 · VISUAL AI STUDIO',
    accent: '#4F46E5',
    accentSoft: '#EEF2FF',
    subtitle: 'Industrial Vision — No-Code Visual AI & AI Studio',
    metaRows: [
      { label: 'DEPLOYMENT', value: 'Local Factory GPU Server · Zero Cloud Image Upload' },
      { label: 'SCOPE', value: 'No-Code Workflow Builder, Multi-Camera Alerts & AI Studio' },
      { label: 'INTEGRATION', value: 'RTSP / GigE Vision · PLC Interlocks · i-Motion Pose Link' },
    ],
    cards: [
      {
        icon: 'workflow',
        title: 'Drag-and-Drop Vision Flows',
        detail: 'Chain camera feeds, ROI rules, multi-model inference, and automated line alerts without code.',
      },
      {
        icon: 'sparkles',
        title: 'Built-In On-Premise AI Studio',
        detail: 'Dataset annotation, versioned model training, and precision/recall evaluation completely in-house.',
      },
    ],
  },
  'i-assist': {
    id: 'i-assist',
    index: '03',
    kicker: '03 · ON-PREMISE AI',
    accent: '#0D9488',
    accentSoft: '#F0FDFA',
    subtitle: 'Industrial Assist — 100% Air-Gapped Multilingual AI',
    metaRows: [
      { label: 'DEPLOYMENT', value: '100% Air-Gapped Local LLM & Speech Stack' },
      { label: 'SCOPE', value: 'Multilingual Voice & Chat (English, Hindi, Japanese)' },
      { label: 'INTEGRATION', value: 'Standalone SOP Engine or Native Link to i-TIPS & i-Vision' },
    ],
    cards: [
      {
        icon: 'languages',
        title: 'English, Hindi & Japanese',
        detail: 'Hands-free voice and chat troubleshooting engineered for multilingual shop-floor teams.',
      },
      {
        icon: 'lock',
        title: 'Standalone or Unified Context',
        detail: 'Runs standalone on plant SOPs or pulls live i-TIPS alarms and i-Vision QA events securely.',
      },
    ],
  },
};

const TARGET_PROGRESS: Record<MorphProductId, number> = {
  'i-tips': 0.08,
  'i-vision': 0.5,
  'i-assist': 0.92,
};

const sectionHeadlineLines: RevealLineSpec[] = [
  { text: 'Three in-house platforms,', class: 'text-[#64748B]' },
  { text: 'engineered for plant reality.', class: 'text-[#0F172A]' },
];

const desktopTrackRef = ref<HTMLElement | null>(null);
const activeProductId = ref<MorphProductId>('i-tips');
const scrubProgress = ref(0);
const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

const activeModule = computed(
  () => PRODUCT_MODULES.find((m) => m.id === activeProductId.value) ?? PRODUCT_MODULES[0],
);

const activeSpec = computed(() => PRODUCT_SPECS[activeProductId.value]);

function productIdForProgress(progress: number): MorphProductId {
  if (progress < 0.335) return 'i-tips';
  if (progress < 0.675) return 'i-vision';
  return 'i-assist';
}

function jumpToProduct(id: MorphProductId): void {
  activeProductId.value = id;
  if (useStickyDesktop.value && desktopTrackRef.value && isDesktopViewportNow()) {
    const targetY = getStickyTrackScrollY(desktopTrackRef.value, TARGET_PROGRESS[id]);
    scrollToTarget(targetY, { offset: 0, duration: 0.9 });
  }
}

function handleCardSpotlight(e: MouseEvent): void {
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
        return getStickyTrackScrollY(desktopTrackRef.value, TARGET_PROGRESS[id as MorphProductId]);
      }
      activeProductId.value = id as MorphProductId;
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
  <!-- Cool-Ice Light (#F4F7FB) Sticky 380vh Products Stage: Layered Curtain Overlap + Outgoing Depth-Recede Inside Sticky Viewport -->
  <section
    id="products"
    data-curtain-section="products"
    class="scroll-mt-20 relative z-[30] -mt-6 bg-[#F4F7FB] text-[#0F172A] border-t border-[#E2E8F0] shadow-[0_-24px_60px_-20px_rgba(11,17,30,0.28)]"
    aria-label="Taikisha India IoT Products"
  >
    <div
      ref="desktopTrackRef"
      class="relative"
      :class="useStickyDesktop ? 'lg:h-[380vh]' : 'py-20 md:py-24'"
    >
      <div
        class="w-full"
        :class="
          useStickyDesktop
            ? 'lg:sticky lg:top-0 lg:h-screen lg:flex lg:items-center lg:pt-20 overflow-hidden'
            : ''
        "
      >
        <div data-recede-layer class="w-full will-change-transform">
          <div data-focus-wipe class="taikisha-container w-full relative z-10">
          <!-- Asymmetric 12-Col Split: Left 6 Cols Numbered Hairline Rows & Specs + Right 6 Cols Live Morphing 3D -->
          <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 xl:gap-12 items-center">
            <!-- LEFT 6 COLS -->
            <div class="lg:col-span-6 flex flex-col gap-5">
              <div class="space-y-2.5">
                <p class="section-kicker">OUR PRODUCTS</p>
                <RevealText
                  tag="h2"
                  :lines="sectionHeadlineLines"
                  class="font-display text-fluid-h2 font-bold"
                />
              </div>

              <!-- Numbered 01 / 02 / 03 Hairline Selector Rows (NO Oval Pill Switcher Bar) -->
              <nav
                aria-label="Product selector"
                class="border-y border-[#E2E8F0] divide-y divide-[#E2E8F0]"
              >
                <button
                  v-for="mod in PRODUCT_MODULES"
                  :key="`row-${mod.id}`"
                  type="button"
                  class="group w-full py-2.5 px-3 flex items-center justify-between gap-3 text-left transition-all duration-200"
                  :class="
                    activeProductId === mod.id
                      ? 'bg-white shadow-[0_6px_18px_-12px_rgba(15,23,42,0.16)]'
                      : 'hover:bg-white/60 opacity-65 hover:opacity-100'
                  "
                  :aria-current="activeProductId === mod.id ? 'step' : undefined"
                  @click="jumpToProduct(mod.id as MorphProductId)"
                >
                  <div class="flex items-center gap-3 min-w-0">
                    <span
                      class="w-1.5 h-5 rounded-full shrink-0 transition-all duration-200"
                      :style="{
                        backgroundColor:
                          activeProductId === mod.id
                            ? PRODUCT_SPECS[mod.id as MorphProductId].accent
                            : '#CBD5E1',
                      }"
                      aria-hidden="true"
                    />
                    <span
                      class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] shrink-0"
                      :style="{
                        color:
                          activeProductId === mod.id
                            ? PRODUCT_SPECS[mod.id as MorphProductId].accent
                            : '#64748B',
                      }"
                    >
                      {{ PRODUCT_SPECS[mod.id as MorphProductId].kicker }}
                    </span>
                  </div>

                  <div class="flex items-center gap-2 shrink-0">
                    <span class="font-display text-sm sm:text-base font-bold text-[#0F172A]">
                      {{ mod.name }}
                    </span>
                    <span
                      class="text-xs font-semibold transition-transform duration-200"
                      :class="activeProductId === mod.id ? 'translate-x-0.5' : 'opacity-0 group-hover:opacity-60'"
                      :style="{ color: PRODUCT_SPECS[mod.id as MorphProductId].accent }"
                      aria-hidden="true"
                    >
                      →
                    </span>
                  </div>
                </button>
              </nav>

              <!-- Active Product In-Place 0.45s Cross-Fade + y: 16px Specs, Metadata Rows & Capability Cards -->
              <div class="min-h-[305px] xl:min-h-[320px]">
                <Transition name="product-morph" mode="out-in">
                  <div :key="activeModule.id" class="space-y-4">
                    <div class="flex flex-wrap items-baseline justify-between gap-2">
                      <h3 class="font-display text-2xl sm:text-[1.75rem] font-bold text-[#0F172A] tracking-tight">
                        {{ activeModule.name }}
                        <span class="text-sm sm:text-base font-medium text-[#475569] ml-1.5">
                          — {{ activeModule.shortTitle }}
                        </span>
                      </h3>
                      <RouterLink
                        :to="activeModule.routePath"
                        class="group inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-[0.12em] transition-colors"
                        :style="{ color: activeSpec.accent }"
                      >
                        <span>Full Brief</span>
                        <span class="inline-block transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true">→</span>
                      </RouterLink>
                    </div>

                    <p class="text-sm sm:text-[15px] leading-[1.6] text-[#475569]">
                      {{ activeModule.summary }}
                    </p>

                    <!-- Crisp 1px Hairline-Divided Metadata Rows (DEPLOYMENT / SCOPE / INTEGRATION) -->
                    <dl class="border-y border-[#E2E8F0] divide-y divide-[#E2E8F0] bg-white/60 rounded-xl px-3.5">
                      <div
                        v-for="row in activeSpec.metaRows"
                        :key="row.label"
                        class="py-2 grid grid-cols-12 gap-2 items-baseline text-xs"
                      >
                        <dt class="col-span-4 sm:col-span-3 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-[#64748B]">
                          {{ row.label }}
                        </dt>
                        <dd class="col-span-8 sm:col-span-9 font-medium text-[#0F172A]">
                          {{ row.value }}
                        </dd>
                      </div>
                    </dl>

                    <!-- Two Clean #FFFFFF Rounded-2xl Capability Cards with Pillar Accents -->
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                      <article
                        v-for="card in activeSpec.cards"
                        :key="card.title"
                        class="product-card-spot relative rounded-2xl bg-white border border-[#E2E8F0] p-4 shadow-[0_10px_28px_-20px_rgba(15,23,42,0.14)] overflow-hidden"
                        @mousemove="handleCardSpotlight"
                      >
                        <div class="relative z-10 flex items-start gap-3">
                          <span
                            class="w-9 h-9 rounded-xl border flex items-center justify-center shrink-0"
                            :style="{
                              backgroundColor: activeSpec.accentSoft,
                              borderColor: `${activeSpec.accent}33`,
                              color: activeSpec.accent,
                            }"
                            aria-hidden="true"
                          >
                            <TechIcon :name="card.icon" size-class="w-4 h-4" />
                          </span>
                          <div class="min-w-0 space-y-1">
                            <h4 class="font-display text-[14px] font-bold text-[#0F172A] leading-snug">
                              {{ card.title }}
                            </h4>
                            <p class="text-xs leading-[1.52] text-[#475569]">
                              {{ card.detail }}
                            </p>
                          </div>
                        </div>
                      </article>
                    </div>
                  </div>
                </Transition>
              </div>
            </div>

            <!-- RIGHT 6 COLS: Live Product-Specific 3D Three.js Models + Monospace HUD -->
            <div data-panel-wipe class="lg:col-span-6">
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
/* Smooth 0.45s In-Place Cross-Fade + y: 16px Motion */
.product-morph-enter-active,
.product-morph-leave-active {
  transition:
    opacity 0.45s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}

.product-morph-enter-from {
  opacity: 0;
  transform: translateY(16px);
}

.product-morph-leave-to {
  opacity: 0;
  transform: translateY(-12px);
}

.product-card-spot::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0;
  transition: opacity 240ms ease;
  background: radial-gradient(
    260px circle at var(--spot-x, 50%) var(--spot-y, 50%),
    rgba(38, 120, 197, 0.08),
    transparent 70%
  );
}

.product-card-spot:hover::before {
  opacity: 1;
}
</style>
