<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon, { type TechIconName } from '@/components/common/TechIcon.vue';
import { PRODUCT_MODULES, type ModuleId } from '@/data/siteContent';
import {
  getStickyTrackScrollY,
  registerModuleAnchor,
  scrollToTarget,
} from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

type ProductId = 'i-tips' | 'i-vision' | 'i-assist';

interface BentoCardSpec {
  icon: TechIconName;
  eyebrow: string;
  title: string;
  body: string;
  metric: string;
}

interface ProductBentoConfig {
  id: ProductId;
  index: string;
  subtitle: string;
  heroEyebrow: string;
  heroTitle: string;
  heroBody: string;
  heroBadges: string[];
  secondary: [BentoCardSpec, BentoCardSpec];
}

const PRODUCT_BENTOS: Record<ProductId, ProductBentoConfig> = {
  'i-tips': {
    id: 'i-tips',
    index: '01',
    subtitle: 'Integrated Plant Suite — Industrial SCADA',
    heroEyebrow: 'UNIFIED SCADA · LIVE RUNTIME',
    heroTitle: 'Real-Time Production & Equipment Telemetry',
    heroBody:
      'Consolidate multi-vendor PLCs, curing ovens, paint booths, and conveyors into one deterministic SCADA layer running entirely inside the factory network.',
    heroBadges: ['OPC-UA / Modbus TCP', '89.4% Shift OEE', '12 ms Edge Poll'],
    secondary: [
      {
        icon: 'gauge',
        eyebrow: 'OEE ANALYTICS',
        title: 'Shift Availability & Throughput',
        body: 'Track Availability, Performance, and Quality per line with automated micro-stop classification and bottleneck attribution.',
        metric: 'Avail 94.2% · Perf 96.1%',
      },
      {
        icon: 'shield-check',
        eyebrow: 'EQUIPMENT HEALTH',
        title: 'Proactive Drift Monitoring',
        body: 'Detect motor current spikes, oven thermal variance, and cycle-time drift before unplanned line stops occur.',
        metric: 'Zero Cloud Dependency',
      },
    ],
  },
  'i-vision': {
    id: 'i-vision',
    index: '02',
    subtitle: 'Industrial Vision — No-Code Visual AI & AI Studio',
    heroEyebrow: 'NO-CODE WORKFLOW BUILDER',
    heroTitle: 'Drag-and-Drop Vision Pipelines on Edge GPUs',
    heroBody:
      'Connect industrial GigE and RTSP cameras to ROI preprocessing, deep-learning inspection nodes, and PLC relay triggers without writing custom glue code.',
    heroBadges: ['GigE / RTSP Multi-Cam', '14 ms Edge Inference', 'Direct PLC I/O'],
    secondary: [
      {
        icon: 'bell-ring',
        eyebrow: 'LIVE MONITORING',
        title: 'Multi-Camera Alerts & Safety',
        body: 'Continuous real-time monitoring across inspection stations for surface defects, missing parts, PPE compliance, and zone interlocks.',
        metric: '98.4% Detection mAP',
      },
      {
        icon: 'sparkles',
        eyebrow: 'IN-HOUSE AI STUDIO',
        title: 'Annotate, Train & Evaluate Locally',
        body: 'Built-in dataset labeling, versioned model training, and precision/recall benchmarking — all executed securely on plant GPU servers.',
        metric: '100% On-Premise Training',
      },
    ],
  },
  'i-assist': {
    id: 'i-assist',
    index: '03',
    subtitle: 'Industrial Assist — 100% On-Premise Multilingual AI',
    heroEyebrow: 'AIR-GAPPED MULTILINGUAL COPILOT',
    heroTitle: 'Voice & Chat Intelligence in English, Hindi & Japanese',
    heroBody:
      'Empower operators and maintenance teams to query SOPs, troubleshooting manuals, and live plant context naturally by voice or text with zero external API calls.',
    heroBadges: ['English · हिन्दी · 日本語', 'Hands-Free Voice', '0.42s Local LLM'],
    secondary: [
      {
        icon: 'lock',
        eyebrow: 'DATA SOVEREIGNTY',
        title: 'Air-Gapped Plant LAN Core',
        body: 'All language models, speech engines, and document indexes reside strictly inside your factory firewall with role-based access control.',
        metric: 'Zero Data Exfiltration',
      },
      {
        icon: 'link',
        eyebrow: 'MODULAR DEPLOYMENT',
        title: 'Standalone or Natively Integrated',
        body: 'Deploy standalone on plant manuals on day one, or connect natively to live i-TIPS alarm logs and i-Vision quality events.',
        metric: 'i-TIPS + i-Vision Native',
      },
    ],
  },
};

const ASSIST_SAMPLES = {
  en: {
    label: 'English',
    q: 'Why did Paint Booth Line 01 pressure dip?',
    a: 'i-TIPS logged a 6.2% AHU-02 damper drop. SOP-PB-14 recommends inspecting pre-filter bank B.',
  },
  hi: {
    label: 'हिन्दी',
    q: 'पेंट बूथ लाइन 01 में एयर प्रेशर कम क्यों हुआ?',
    a: 'i-TIPS में AHU-02 डैम्पर 6.2% गिरावट दर्ज हुई; SOP-PB-14 अनुसार प्री-फ़िल्टर B जांचें।',
  },
  ja: {
    label: '日本語',
    q: '塗装ブースライン01の気圧低下の原因は？',
    a: 'AHU-02ダンパーが6.2%低下。SOP-PB-14に基づきプレフィルタBの点検を推奨します。',
  },
} as const;

const sectionHeadlineLines: RevealLineSpec[] = [
  { text: 'Proprietary Industrial', class: 'text-[#1D1D1F]' },
  { text: 'IoT Platforms.', class: 'text-[#2678C5]' },
];

const desktopTrackRef = ref<HTMLElement | null>(null);
const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);
const scrubProgress = ref(0);
const activeProductId = ref<ProductId>('i-tips');
const assistLang = ref<'en' | 'hi' | 'ja'>('en');

const TARGET_PROGRESS: Record<ProductId, number> = {
  'i-tips': 0.08,
  'i-vision': 0.5,
  'i-assist': 0.9,
};

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

const activeIndex = computed(() =>
  Math.max(
    0,
    PRODUCT_MODULES.findIndex((m) => m.id === activeProductId.value),
  ),
);

const activeModule = computed(() => PRODUCT_MODULES[activeIndex.value] ?? PRODUCT_MODULES[0]);
const activeBento = computed(() => PRODUCT_BENTOS[activeProductId.value] ?? PRODUCT_BENTOS['i-tips']);

function productIdForProgress(p: number): ProductId {
  if (p < 0.34) return 'i-tips';
  if (p < 0.68) return 'i-vision';
  return 'i-assist';
}

function jumpToProduct(id: ProductId): void {
  if (useStickyDesktop.value && desktopTrackRef.value && isDesktopViewportNow()) {
    const targetY = getStickyTrackScrollY(desktopTrackRef.value, TARGET_PROGRESS[id]);
    scrollToTarget(targetY, { offset: 0, duration: 1.0 });
  } else {
    activeProductId.value = id;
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
        return getStickyTrackScrollY(desktopTrackRef.value, TARGET_PROGRESS[id as ProductId]);
      }
      activeProductId.value = id as ProductId;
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
  <!-- Apple Light (#F5F5F7) Sticky Scroll-Driven Products Bento Stage -->
  <section
    id="products"
    class="scroll-mt-20 relative bg-[#F5F5F7] text-[#1D1D1F] border-b border-black/[0.07]"
    aria-label="Taikisha India IoT Products"
  >
    <!-- Desktop Generous 380vh Pure CSS Sticky Track (>= 1024px) -->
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
        <div class="taikisha-container w-full relative z-10">
          <!-- Asymmetric 12-Column Editorial Split: Left 5 Cols + Right 7 Cols Apple/Google Bento -->
          <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 xl:gap-14 items-center">
            <!-- LEFT 5 COLS: Minimal Vertical Step Rail + Eyebrow + RevealText Headline + Concise Copy -->
            <div class="lg:col-span-5 flex flex-col gap-7">
              <div class="space-y-3.5">
                <p class="section-kicker">OUR PRODUCTS</p>

                <RevealText
                  tag="h2"
                  :lines="sectionHeadlineLines"
                  class="font-display text-fluid-h2 font-bold"
                />
              </div>

              <!-- Minimal Clickable Vertical Step Rail (01 / 02 / 03 — NO Oval Pill Bar) -->
              <nav
                aria-label="Product showcase steps"
                class="relative pl-5 space-y-2"
              >
                <div
                  class="absolute left-1.5 top-2 bottom-2 w-[2px] rounded-full bg-black/[0.08] overflow-hidden"
                  aria-hidden="true"
                >
                  <div
                    class="w-full rounded-full bg-[#2678C5] transition-all duration-300"
                    :style="{
                      height: useStickyDesktop
                        ? `${Math.max(16, scrubProgress * 100)}%`
                        : `${((activeIndex + 1) / 3) * 100}%`,
                    }"
                  />
                </div>

                <button
                  v-for="(mod, idx) in PRODUCT_MODULES"
                  :key="`step-${mod.id}`"
                  type="button"
                  class="group relative w-full text-left px-3.5 py-2.5 rounded-2xl transition-all duration-200 flex items-center justify-between gap-3"
                  :class="
                    activeProductId === mod.id
                      ? 'bg-white border border-black/[0.06] shadow-[0_8px_24px_-14px_rgba(0,0,0,0.12)]'
                      : 'border border-transparent hover:bg-white/60 opacity-60 hover:opacity-100'
                  "
                  :aria-current="activeProductId === mod.id ? 'step' : undefined"
                  @click="jumpToProduct(mod.id as ProductId)"
                >
                  <span
                    class="absolute -left-[19px] top-1/2 -translate-y-1/2 w-2.5 h-2.5 rounded-full border-2 border-[#F5F5F7] transition-transform duration-200"
                    :class="activeProductId === mod.id ? 'bg-[#2678C5] scale-125' : 'bg-black/20'"
                    aria-hidden="true"
                  />
                  <div class="flex items-center gap-3 min-w-0">
                    <span
                      class="font-mono text-xs font-semibold tabular-nums"
                      :class="activeProductId === mod.id ? 'text-[#2678C5]' : 'text-[#6E6E73]'"
                    >
                      0{{ idx + 1 }}
                    </span>
                    <span class="font-display text-sm sm:text-base font-bold text-[#1D1D1F] truncate">
                      {{ mod.name }}
                    </span>
                  </div>
                  <span class="text-xs text-[#6E6E73] truncate hidden sm:inline">
                    {{ mod.shortTitle }}
                  </span>
                </button>
              </nav>

              <!-- Active Product Editorial Narrative (Smooth 0.45s In-Place Cross-Fade) -->
              <div class="min-h-[146px]">
                <Transition name="product-bento" mode="out-in">
                  <div :key="activeModule.id" class="space-y-3.5">
                    <p class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
                      {{ activeBento.index }} / 03 · {{ activeBento.subtitle }}
                    </p>
                    <p class="text-base leading-[1.62] text-[#6E6E73]">
                      {{ activeModule.summary }}
                    </p>
                    <RouterLink
                      :to="activeModule.routePath"
                      class="group inline-flex items-center gap-2 font-display text-sm font-semibold text-[#2678C5] hover:text-[#1D62A3] transition-colors"
                    >
                      <span>{{ activeModule.exploreLabel }}</span>
                      <span class="inline-block transition-transform duration-200 group-hover:translate-x-1.5" aria-hidden="true">→</span>
                    </RouterLink>
                  </div>
                </Transition>
              </div>
            </div>

            <!-- RIGHT 7 COLS: Apple / Google Bento Grid (1 Wide Hero Card + 2 Secondary Cards) -->
            <div class="lg:col-span-7 min-h-[490px] xl:min-h-[520px] flex items-center">
              <Transition name="product-bento" mode="out-in">
                <div
                  :key="activeBento.id"
                  class="w-full grid grid-cols-1 md:grid-cols-2 gap-4"
                >
                  <!-- Wide Hero Bento Card (col-span-2) -->
                  <article
                    class="bento-spotlight md:col-span-2 relative rounded-[28px] bg-white border border-black/[0.06] p-7 shadow-[0_14px_38px_-24px_rgba(0,0,0,0.12)] overflow-hidden"
                    @mousemove="handleCardSpotlight"
                  >
                    <div class="relative z-10 space-y-5">
                      <div class="flex flex-wrap items-center justify-between gap-3">
                        <div class="flex items-center gap-3">
                          <span class="w-11 h-11 rounded-2xl bg-[#F5F5F7] border border-black/[0.06] text-[#2678C5] flex items-center justify-center shrink-0">
                            <TechIcon :name="activeModule.icon" size-class="w-5 h-5" />
                          </span>
                          <div>
                            <p class="font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
                              {{ activeBento.heroEyebrow }}
                            </p>
                            <h3 class="font-display text-xl sm:text-2xl font-bold text-[#1D1D1F] leading-tight mt-0.5">
                              {{ activeBento.heroTitle }}
                            </h3>
                          </div>
                        </div>
                      </div>

                      <p class="text-sm sm:text-[15px] leading-[1.62] text-[#6E6E73] max-w-2xl">
                        {{ activeBento.heroBody }}
                      </p>

                      <!-- Product-Specific Micro-Visual Inside Hero Bento Card -->
                      <div
                        v-if="activeBento.id === 'i-tips'"
                        class="rounded-2xl bg-[#F5F5F7] border border-black/[0.05] p-4 grid grid-cols-3 gap-3 font-mono"
                      >
                        <div>
                          <p class="text-[10px] uppercase tracking-wider text-[#6E6E73]">Line OEE</p>
                          <p class="mt-0.5 text-lg font-bold text-[#1D1D1F] tabular-nums">89.4%</p>
                        </div>
                        <div>
                          <p class="text-[10px] uppercase tracking-wider text-[#6E6E73]">Throughput</p>
                          <p class="mt-0.5 text-lg font-bold text-[#2678C5] tabular-nums">54 JPH</p>
                        </div>
                        <div>
                          <p class="text-[10px] uppercase tracking-wider text-[#6E6E73]">OPC-UA Poll</p>
                          <p class="mt-0.5 text-lg font-bold text-[#1D1D1F] tabular-nums">12 ms</p>
                        </div>
                      </div>

                      <div
                        v-else-if="activeBento.id === 'i-vision'"
                        class="rounded-2xl bg-[#F5F5F7] border border-black/[0.05] p-4 flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]"
                      >
                        <span class="rounded-xl bg-white border border-black/[0.06] px-3 py-1.5 font-semibold text-[#1D1D1F]">
                          01 GigE Cam
                        </span>
                        <span class="text-[#2678C5]" aria-hidden="true">→</span>
                        <span class="rounded-xl bg-white border border-black/[0.06] px-3 py-1.5 font-semibold text-[#1D1D1F]">
                          02 ROI Crop
                        </span>
                        <span class="text-[#2678C5]" aria-hidden="true">→</span>
                        <span class="rounded-xl bg-[#2678C5]/10 border border-[#2678C5]/25 px-3 py-1.5 font-semibold text-[#2678C5]">
                          03 AI Studio Model
                        </span>
                        <span class="text-[#2678C5]" aria-hidden="true">→</span>
                        <span class="rounded-xl bg-white border border-black/[0.06] px-3 py-1.5 font-semibold text-[#1D1D1F]">
                          04 PLC Alert
                        </span>
                      </div>

                      <div
                        v-else
                        class="rounded-2xl bg-[#F5F5F7] border border-black/[0.05] p-4 space-y-2.5"
                      >
                        <div class="flex items-center justify-between gap-2">
                          <span class="font-mono text-[10px] uppercase tracking-wider font-semibold text-[#6E6E73]">
                            Live Multilingual Preview
                          </span>
                          <div class="inline-flex rounded-lg bg-white border border-black/[0.06] p-0.5 text-[11px] font-semibold">
                            <button
                              v-for="code in (['en', 'hi', 'ja'] as const)"
                              :key="code"
                              type="button"
                              class="px-2.5 py-0.5 rounded-md transition-colors"
                              :class="assistLang === code ? 'bg-[#2678C5] text-white' : 'text-[#6E6E73] hover:text-[#1D1D1F]'"
                              @click="assistLang = code"
                            >
                              {{ ASSIST_SAMPLES[code].label }}
                            </button>
                          </div>
                        </div>
                        <p class="text-xs font-semibold text-[#1D1D1F]">
                          “{{ ASSIST_SAMPLES[assistLang].q }}”
                        </p>
                        <p class="text-xs text-[#6E6E73] leading-relaxed">
                          {{ ASSIST_SAMPLES[assistLang].a }}
                        </p>
                      </div>

                      <!-- Spec Micro-Badges -->
                      <div class="flex flex-wrap items-center gap-2 pt-0.5">
                        <span
                          v-for="badge in activeBento.heroBadges"
                          :key="badge"
                          class="rounded-full bg-[#F5F5F7] border border-black/[0.06] px-3 py-1 font-mono text-[10.5px] font-medium text-[#1D1D1F]"
                        >
                          {{ badge }}
                        </span>
                      </div>
                    </div>
                  </article>

                  <!-- 2 Secondary Capability Bento Cards (col-span-1 each) -->
                  <article
                    v-for="card in activeBento.secondary"
                    :key="card.title"
                    class="bento-spotlight relative rounded-[28px] bg-white border border-black/[0.06] p-7 shadow-[0_14px_38px_-24px_rgba(0,0,0,0.1)] flex flex-col justify-between gap-5 overflow-hidden"
                    @mousemove="handleCardSpotlight"
                  >
                    <div class="relative z-10 space-y-3.5">
                      <div class="flex items-center justify-between gap-3">
                        <span class="w-10 h-10 rounded-2xl bg-[#F5F5F7] border border-black/[0.06] text-[#2678C5] flex items-center justify-center shrink-0">
                          <TechIcon :name="card.icon" size-class="w-4 h-4" />
                        </span>
                        <span class="font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-[#6E6E73]">
                          {{ card.eyebrow }}
                        </span>
                      </div>

                      <h4 class="font-display text-lg font-bold text-[#1D1D1F] leading-snug">
                        {{ card.title }}
                      </h4>

                      <p class="text-sm leading-[1.6] text-[#6E6E73]">
                        {{ card.body }}
                      </p>
                    </div>

                    <div class="relative z-10 pt-3 border-t border-black/[0.06] font-mono text-[11px] font-semibold text-[#2678C5]">
                      {{ card.metric }}
                    </div>
                  </article>
                </div>
              </Transition>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* Smooth 0.45s In-Place Cross-Fade + y: 20px Motion (Zero Snap, Zero Resting Transform) */
.product-bento-enter-active,
.product-bento-leave-active {
  transition:
    opacity 0.45s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}

.product-bento-enter-from {
  opacity: 0;
  transform: translateY(20px);
}

.product-bento-leave-to {
  opacity: 0;
  transform: translateY(-14px);
}

.bento-spotlight::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0;
  transition: opacity 280ms ease;
  background: radial-gradient(
    360px circle at var(--spot-x, 50%) var(--spot-y, 50%),
    rgba(38, 120, 197, 0.08),
    transparent 70%
  );
}

.bento-spotlight:hover::before {
  opacity: 1;
}
</style>
