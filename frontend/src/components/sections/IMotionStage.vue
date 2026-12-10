<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import MotionVisual from '@/components/visuals/MotionVisual.vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon, { type TechIconName } from '@/components/common/TechIcon.vue';
import { RESEARCH_MODULES } from '@/data/siteContent';
import { getStickyTrackScrollY, registerModuleAnchor } from '@/composables/useLenisScroll';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

const motionMod = RESEARCH_MODULES[1];

const motionHeadlineLines: RevealLineSpec[] = [
  { text: 'i-Motion — Autonomous', class: 'text-[#64748B]' },
  { text: 'Motion & Robotics.', class: 'text-[#0F172A]' },
];

interface SpecimenPlate {
  id: 'rig' | 'conveyor';
  plateCode: string;
  calloutLine: string;
  icon: TechIconName;
  title: string;
  summary: string;
  specs: Array<{ label: string; value: string }>;
}

const SPECIMEN_PLATES: SpecimenPlate[] = [
  {
    id: 'rig',
    plateCode: 'PL. 01',
    calloutLine: 'PL. 01 · INVERTED PENDULUM · PYTHON / RASPBERRY PI',
    icon: 'scale',
    title: 'Self-Balancing Inverted Pendulum',
    summary:
      'Deterministic real-time Python PID and state-space stabilization loop validating edge disturbance rejection on Raspberry Pi.',
    specs: [
      { label: 'CONTROL LOOP', value: 'Python PID / LQR · 250 Hz Sampling' },
      { label: 'COMPUTE EDGE', value: 'Raspberry Pi + IMU + Quadrature Encoder' },
      { label: 'STATUS', value: 'Active Hardware Prototype' },
    ],
  },
  {
    id: 'conveyor',
    plateCode: 'PL. 02',
    calloutLine: 'PL. 02 · VISION-GUIDED ROBOTICS · CONVEYOR PICK & PLACE',
    icon: 'conveyor',
    title: 'Vision-Guided Conveyor Robotics',
    summary:
      'Camera-calibrated robotic arms fused with i-Vision pose estimation to track, grasp, and place components on moving plant conveyors.',
    specs: [
      { label: 'GUIDANCE', value: 'i-Vision Live 6-DoF Pose + Line Encoder Sync' },
      { label: 'PRECISION', value: '±0.4 mm Closed-Loop Conveyor Tracking' },
      { label: 'STATUS', value: 'Next-Horizon Line Integration' },
    ],
  },
];

const motionTrackRef = ref<HTMLElement | null>(null);
const motionVisualRef = ref<InstanceType<typeof MotionVisual> | null>(null);
const scrollProgress = ref(0);
const expandedPlateId = ref<'rig' | 'conveyor'>('rig');

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);

let mm: gsap.MatchMedia | null = null;
const cleanups: Array<() => void> = [];

function selectSpecimenPlate(plateId: 'rig' | 'conveyor'): void {
  expandedPlateId.value = plateId;
  motionVisualRef.value?.setTab(plateId);
}

onMounted(() => {
  const motionUnreg = registerModuleAnchor('i-motion', () => {
    if (useStickyDesktop.value && motionTrackRef.value && isDesktopViewportNow()) {
      return getStickyTrackScrollY(motionTrackRef.value, 0.28);
    }
    return document.getElementById('i-motion');
  });
  cleanups.push(motionUnreg);

  if (prefersReducedMotionNow() || !motionTrackRef.value) {
    useStickyDesktop.value = false;
    return;
  }

  mm = gsap.matchMedia();
  mm.add('(min-width: 1024px)', () => {
    const trackEl = motionTrackRef.value;
    if (!trackEl) return;

    useStickyDesktop.value = true;
    const proxy = { progress: 0 };

    // Pure CSS position:sticky + scrubbed GSAP (pin: false, snap: false) across 220vh so fast trackpad scrolling never skips i-Motion
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: trackEl,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 0.75,
        pin: false,
        invalidateOnRefresh: true,
      },
      onUpdate: () => {
        scrollProgress.value = proxy.progress;
      },
    });

    tl.to(proxy, { progress: 1, duration: 1, ease: 'none' });

    void nextTick(() => {
      ScrollTrigger.refresh();
    });

    return () => {
      tl.scrollTrigger?.kill();
      tl.kill();
      useStickyDesktop.value = false;
      scrollProgress.value = 0;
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
  <!-- Dedicated Crisp White (#FFFFFF) 220vh Sticky Specimen Curtain Rising Cleanly Over XR -->
  <div
    id="i-motion"
    ref="motionTrackRef"
    data-curtain-section="i-motion"
    class="scroll-mt-20 relative z-[45] -mt-6 bg-white text-[#0F172A] border-t border-[#E2E8F0] shadow-[0_-24px_60px_-20px_rgba(2,6,23,0.42)]"
    :class="useStickyDesktop ? 'lg:h-[220vh]' : ''"
  >
    <div
      class="relative z-10 w-full"
      :class="
        useStickyDesktop
          ? 'py-16 md:py-20 lg:py-0 lg:sticky lg:top-0 lg:h-screen lg:flex lg:items-center lg:pt-20 overflow-hidden'
          : 'py-20 md:py-24'
      "
    >
      <div data-recede-layer class="w-full will-change-transform">
        <div data-focus-wipe class="taikisha-container relative z-10 w-full">
        <!-- Asymmetric 12-Col Specimen Split: Left 7 Cols #F4F7FB 3D Studio + Right 5 Cols Plate Callouts & Expandable + Rows -->
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 xl:gap-14 items-center">
          <!-- Left 7 Cols: Clean Light #F4F7FB 3D Studio Viewport with Clip-Path Wipe Reveal -->
          <div data-panel-wipe class="lg:col-span-7 order-2 lg:order-1">
            <div class="relative rounded-[24px] border border-[#E2E8F0] bg-[#F4F7FB] shadow-[0_22px_52px_-28px_rgba(15,23,42,0.16)] overflow-hidden">
              <MotionVisual ref="motionVisualRef" :scroll-progress="scrollProgress" />
            </div>
          </div>

          <!-- Right 5 Cols: Engineering Plate Callout Lines & Expandable + Technical Detail Rows -->
          <div class="lg:col-span-5 order-1 lg:order-2 space-y-5">
            <div class="flex items-center gap-3">
              <span
                class="w-11 h-11 rounded-2xl bg-[#E0F2FE] border border-[#0284C7]/25 text-[#0284C7] flex items-center justify-center shrink-0"
                aria-hidden="true"
              >
                <TechIcon name="bot" size-class="w-5 h-5" />
              </span>
              <div class="min-w-0">
                <span class="block font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#0284C7]">
                  02 / 02 · Autonomous Motion &amp; Robotics
                </span>
                <span class="inline-flex items-center gap-1.5 text-xs text-[#475569] font-medium">
                  <span class="w-1.5 h-1.5 rounded-full bg-[#0284C7]" aria-hidden="true" />
                  <span>Active Prototype</span>
                </span>
              </div>
            </div>

            <RevealText
              tag="h3"
              :lines="motionHeadlineLines"
              class="font-display text-fluid-h3 font-bold"
            />

            <p class="text-sm sm:text-[15.5px] leading-[1.64] text-[#475569]">
              {{ motionMod.summary }}
            </p>

            <!-- temrysh.com-Style Engineering Plate Callout Lines & Expandable + Detail Rows -->
            <div class="border-y border-[#E2E8F0] divide-y divide-[#E2E8F0]">
              <article
                v-for="plate in SPECIMEN_PLATES"
                :key="plate.id"
                class="transition-colors duration-200"
                :class="expandedPlateId === plate.id ? 'bg-[#F4F7FB]/80' : 'bg-white hover:bg-[#F4F7FB]/40'"
              >
                <button
                  type="button"
                  class="w-full py-3.5 px-3 text-left flex items-center justify-between gap-3"
                  :aria-expanded="expandedPlateId === plate.id"
                  @click="selectSpecimenPlate(plate.id)"
                >
                  <div class="min-w-0 space-y-1">
                    <!-- Engineering Plate Callout Leader Line -->
                    <div class="flex items-center gap-2">
                      <span
                        class="w-5 h-px shrink-0"
                        :class="expandedPlateId === plate.id ? 'bg-[#0284C7]' : 'bg-[#CBD5E1]'"
                        aria-hidden="true"
                      />
                      <span
                        class="font-mono text-[10px] font-semibold uppercase tracking-[0.13em] truncate"
                        :class="expandedPlateId === plate.id ? 'text-[#0284C7]' : 'text-[#64748B]'"
                      >
                        {{ plate.calloutLine }}
                      </span>
                    </div>
                    <h4 class="font-display text-[15px] font-bold text-[#0F172A] pl-7">
                      {{ plate.title }}
                    </h4>
                  </div>

                  <span
                    class="w-7 h-7 rounded-lg border flex items-center justify-center shrink-0 transition-colors"
                    :class="
                      expandedPlateId === plate.id
                        ? 'bg-[#0284C7] border-[#0284C7] text-white'
                        : 'bg-white border-[#E2E8F0] text-[#475569]'
                    "
                    aria-hidden="true"
                  >
                    <TechIcon :name="expandedPlateId === plate.id ? 'minus' : 'plus'" size-class="w-3.5 h-3.5" />
                  </span>
                </button>

                <!-- Expandable Technical Detail Drawer -->
                <div
                  v-if="expandedPlateId === plate.id"
                  class="px-3 pb-4 pt-1 pl-10 space-y-3"
                >
                  <p class="text-xs sm:text-[13px] leading-[1.58] text-[#475569]">
                    {{ plate.summary }}
                  </p>
                  <dl class="rounded-xl bg-white border border-[#E2E8F0] divide-y divide-[#E2E8F0] px-3">
                    <div
                      v-for="spec in plate.specs"
                      :key="spec.label"
                      class="py-1.5 flex items-baseline justify-between gap-3 text-[11px]"
                    >
                      <dt class="font-mono font-semibold uppercase tracking-[0.12em] text-[#64748B] shrink-0">
                        {{ spec.label }}
                      </dt>
                      <dd class="font-medium text-[#0F172A] text-right">
                        {{ spec.value }}
                      </dd>
                    </div>
                  </dl>
                </div>
              </article>
            </div>

            <div class="pt-1 flex items-center justify-between gap-4">
              <RouterLink
                :to="motionMod.routePath"
                class="group inline-flex items-center gap-2 font-display text-sm font-semibold text-[#0284C7] hover:text-[#2678C5] transition-colors"
              >
                <span>{{ motionMod.exploreLabel }}</span>
                <span class="inline-block transition-transform duration-200 group-hover:translate-x-1.5" aria-hidden="true">→</span>
              </RouterLink>

              <div v-if="useStickyDesktop" class="flex items-center gap-2 font-mono text-[10px] text-[#64748B]">
                <div class="w-16 h-[2px] rounded-full bg-[#E2E8F0] overflow-hidden" aria-hidden="true">
                  <div
                    class="h-full bg-[#0284C7] rounded-full"
                    :style="{ width: `${Math.max(12, scrollProgress * 100)}%` }"
                  />
                </div>
                <span class="tabular-nums">{{ Math.round(scrollProgress * 100) }}%</span>
              </div>
            </div>
          </div>
        </div>
        </div>
      </div>
    </div>
  </div>
</template>
