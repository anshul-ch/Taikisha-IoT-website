<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import TipsScadaConsole from '@/components/visuals/TipsScadaConsole.vue';
import VisionVisual from '@/components/visuals/VisionVisual.vue';
import AssistVisual from '@/components/visuals/AssistVisual.vue';
import XrInterior3D from '@/components/visuals/XrInterior3D.vue';
import MotionVisual from '@/components/visuals/MotionVisual.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import type { ModuleId } from '@/types/content';
import { scrollToModule, scrollToTarget } from '@/composables/useLenisScroll';

interface UmbrellaModuleItem {
  code: string;
  name: string;
  detail: string;
}

const ITIPS_UMBRELLA_MODULES: UmbrellaModuleItem[] = [
  {
    code: '01',
    name: 'Live Dashboards',
    detail: 'Real-time equipment condition charts (3-axis current, spindle vibration, hydraulic oil temp, and tank KPI tiles) tailored for operators and plant leadership.',
  },
  {
    code: '02',
    name: 'SCADA Screen Monitoring',
    detail: 'Interactive plant-floor mimic screens providing live process state, interlock status, and station visibility across automated lines.',
  },
  {
    code: '03',
    name: 'EMS (Energy Management)',
    detail: 'Continuous utility, load, and power-factor monitoring across booths, ovens, chillers, and compressors to track specific energy consumption.',
  },
  {
    code: '04',
    name: 'PPMS (Production & Process Management)',
    detail: 'Shift-wise throughput, takt time, cycle compliance, and process workflow coordination bridging shop-floor equipment with management.',
  },
  {
    code: '05',
    name: 'SCADA Designer',
    detail: 'Visual drag-and-drop HMI layout editor enabling plant engineers to author and update custom SCADA screens without redeployment.',
  },
  {
    code: '06',
    name: 'Automated Alerting & Time-Series Explorer',
    detail: 'Configurable rule pipelines (Alert Rule → Alert Instances → Notification Policy → Contact Point) paired with high-resolution historical telemetry tables.',
  },
  {
    code: '07',
    name: 'Multi-PLC & System Configurations',
    detail: 'Unified onboarding and diagnostics for multi-vendor PLCs, industrial sensors, and data acquisition gateways over OPC-UA, Modbus TCP, and plant LAN.',
  },
];

interface SpecimenPlate {
  id: 'rig' | 'conveyor';
  calloutLine: string;
  title: string;
  summary: string;
  specs: Array<{ label: string; value: string }>;
}

const MOTION_SPECIMEN_PLATES: SpecimenPlate[] = [
  {
    id: 'conveyor',
    calloutLine: 'PL. 01 · VISION-GUIDED ROBOTICS · CONVEYOR PICK & PLACE',
    title: 'Vision-Guided Robotic Arm & Moving Conveyor',
    summary:
      'Camera-calibrated robotic arms fused with i-Vision pose estimation to track, grasp, and place components on moving plant conveyors.',
    specs: [
      { label: 'GUIDANCE', value: 'i-Vision Live 6-DoF Pose + Line Encoder Sync' },
      { label: 'PRECISION', value: '±0.4 mm Closed-Loop Conveyor Tracking' },
      { label: 'STATUS', value: 'Primary Robotic Line Prototype' },
    ],
  },
  {
    id: 'rig',
    calloutLine: 'PL. 02 · INVERTED PENDULUM · PYTHON / RASPBERRY PI',
    title: 'Self-Balancing Inverted Pendulum',
    summary:
      'Deterministic real-time Python PID and state-space stabilization loop validating edge disturbance rejection on Raspberry Pi.',
    specs: [
      { label: 'CONTROL LOOP', value: 'Python PID / LQR · 250 Hz Sampling' },
      { label: 'COMPUTE EDGE', value: 'Raspberry Pi + IMU + Quadrature Encoder' },
      { label: 'STATUS', value: 'Control Loop Validation Rig' },
    ],
  },
];

interface Props {
  moduleId: ModuleId;
}

const props = defineProps<Props>();
const router = useRouter();
const { allModules, moduleMap, contentLoaded, contentError, loadSiteContent } = useSiteContent();
const expandedPlateId = ref<'conveyor' | 'rig'>('conveyor');

onMounted(() => {
  void loadSiteContent();
});

const mod = computed(() => moduleMap.value[props.moduleId] ?? null);
const siblingModules = computed(() =>
  allModules.value.filter((item) => item.id !== props.moduleId),
);

async function backToSection(): Promise<void> {
  const targetModId = mod.value?.id ?? props.moduleId;
  await router.push('/');
  window.setTimeout(() => {
    scrollToModule(targetModId);
  }, 160);
}

async function requestBriefing(): Promise<void> {
  await router.push({
    path: '/',
    query: { interest: mod.value?.interestArea ?? 'General Inquiry' },
  });
  await nextTick();
  window.setTimeout(() => {
    scrollToTarget('#contact', { offset: -80 });
  }, 140);
}
</script>

<template>
  <div class="pt-28 pb-16 md:pt-32 md:pb-24 bg-white">
    <div v-if="mod" class="taikisha-container space-y-14">
      <div class="flex flex-wrap items-center justify-between gap-4 border-b border-[#E2E8F0] pb-5">
        <nav aria-label="Breadcrumb" class="flex items-center gap-2 font-sans text-sm font-medium text-[#475569]">
          <RouterLink to="/" class="hover:text-[#2678C5] transition-colors">Home</RouterLink>
          <span aria-hidden="true">/</span>
          <span>{{ mod.category }}</span>
          <span aria-hidden="true">/</span>
          <span class="font-semibold text-[#0F172A]">{{ mod.name }}</span>
        </nav>

        <button
          type="button"
          class="inline-flex items-center gap-1.5 font-sans text-sm font-medium text-[#2678C5] hover:underline"
          @click="backToSection"
        >
          <span aria-hidden="true">←</span>
          <span>{{ mod.category === 'Products' ? 'Back to Products' : 'Back to Research' }}</span>
        </button>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-start">
        <div class="lg:col-span-5 corporate-card p-8 space-y-5">
          <p class="section-kicker">
            <span>{{ mod.category }} · Technical Brief</span>
          </p>

          <h1 class="font-display text-fluid-h2 font-bold text-[#0F172A]">
            <span :style="{ color: mod.accent }">{{ mod.name }}</span> — {{ mod.shortTitle }}
          </h1>

          <p class="text-sm sm:text-base lg:text-lg leading-[1.6] text-[#334155]">
            {{ mod.phase2Overview }}
          </p>

          <div class="rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] p-4 text-xs sm:text-sm leading-[1.6] text-[#334155]">
            <strong class="text-[#0F172A]">Phase-2 Deep-Dive Portal:</strong> Full interactive case
            studies, engineering datasheets, and benchmark architecture packs are prepared for
            qualified plant discussions.
          </div>

          <div class="pt-2 flex flex-wrap items-center gap-3">
            <button
              type="button"
              class="btn-taikisha text-xs sm:text-sm"
              @click="requestBriefing"
            >
              <span>Request {{ mod.name }} Briefing</span>
              <span class="btn-arrow" aria-hidden="true">→</span>
            </button>
            <RouterLink to="/" class="btn-taikisha-outline text-xs sm:text-sm">
              Explore Full Suite
            </RouterLink>
          </div>
        </div>

        <div class="lg:col-span-7">
          <TipsScadaConsole v-if="mod.id === 'i-tips'" />
          <div v-else class="spotlight-frame">
            <div class="spotlight-frame-inner">
              <VisionVisual v-if="mod.id === 'i-vision'" />
              <AssistVisual v-else-if="mod.id === 'i-assist'" />
              <div v-else-if="mod.id === 'xr'" class="h-[460px] sm:h-[500px]">
                <XrInterior3D :scroll-progress="0.45" :expansion="0" />
              </div>
              <MotionVisual v-else wide />
            </div>
          </div>
        </div>
      </div>

      <!-- i-TIPS Official Umbrella Modules Suite (Integrated Plant Suite) -->
      <div v-if="mod.id === 'i-tips'" class="space-y-5">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p class="font-sans text-xs font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
              Integrated Plant Suite · Taikisha Engineering India Pvt. Ltd.
            </p>
            <h2 class="mt-1 font-display text-fluid-h3 font-bold text-[#0F172A]">
              i-TIPS Umbrella Modules
            </h2>
          </div>
          <span class="inline-flex items-center rounded-full bg-[#EBF4FC] border border-[#BFDBFE] px-3.5 py-1 text-xs font-semibold text-[#1D5FA0]">
            7 Integrated Modules · Shop Floor to Management
          </span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <article
            v-for="um in ITIPS_UMBRELLA_MODULES"
            :key="um.code"
            class="rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] p-5 space-y-2 hover:border-[#2678C5]/50 hover:bg-white transition-colors"
          >
            <div class="flex items-center gap-2.5">
              <span class="inline-flex items-center justify-center w-7 h-7 rounded-lg bg-[#EBF4FC] text-xs font-bold text-[#2678C5] tabular-nums">
                {{ um.code }}
              </span>
              <h3 class="font-display text-base font-bold text-[#0F172A] leading-snug">
                {{ um.name }}
              </h3>
            </div>
            <p class="text-sm leading-[1.6] text-[#475569]">
              {{ um.detail }}
            </p>
          </article>
        </div>
      </div>

      <!-- Extended Physical AI Hardware Prototype Roadmap & Expandable Engineering Plates -->
      <div v-if="mod.id === 'physical-ai'" class="space-y-5">
        <h2 class="font-display text-fluid-h3 font-bold text-[#0F172A]">Prototype Milestones &amp; Hardware Specs</h2>
        <div class="rounded-2xl bg-white border border-[#E2E8F0] divide-y divide-[#E2E8F0] overflow-hidden shadow-xs">
          <article
            v-for="plate in MOTION_SPECIMEN_PLATES"
            :key="plate.id"
            class="transition-colors duration-200"
            :class="expandedPlateId === plate.id ? 'bg-[#F4F7FB]/80' : 'bg-white hover:bg-[#F4F7FB]/40'"
          >
            <button
              type="button"
              class="w-full py-5 px-6 text-left flex items-center justify-between gap-4"
              :aria-expanded="expandedPlateId === plate.id"
              @click="expandedPlateId = plate.id"
            >
              <div class="space-y-1">
                <p
                  class="font-sans text-sm font-medium uppercase tracking-[0.1em]"
                  :class="expandedPlateId === plate.id ? 'text-[#0284C7]' : 'text-[#475569]'"
                >
                  {{ plate.calloutLine }}
                </p>
                <h3 class="font-display text-xl font-bold text-[#0F172A]">
                  {{ plate.title }}
                </h3>
              </div>

              <span
                class="w-9 h-9 rounded-lg border flex items-center justify-center shrink-0 transition-colors"
                :class="
                  expandedPlateId === plate.id
                    ? 'bg-[#0284C7] border-[#0284C7] text-white'
                    : 'bg-white border-[#CBD5E1] text-[#334155]'
                "
                aria-hidden="true"
              >
                <TechIcon :name="expandedPlateId === plate.id ? 'minus' : 'plus'" size-class="w-4 h-4" />
              </span>
            </button>

            <div v-if="expandedPlateId === plate.id" class="px-6 pb-6 space-y-4">
              <p class="text-base leading-[1.6] text-[#334155]">
                {{ plate.summary }}
              </p>
              <dl class="rounded-xl bg-white border border-[#E2E8F0] divide-y divide-[#E2E8F0] px-4">
                <div
                  v-for="spec in plate.specs"
                  :key="spec.label"
                  class="py-3 flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 text-sm"
                >
                  <dt class="font-sans font-medium uppercase tracking-[0.08em] text-[#475569]">
                    {{ spec.label }}
                  </dt>
                  <dd class="font-semibold text-[#0F172A] sm:text-right">
                    {{ spec.value }}
                  </dd>
                </div>
              </dl>
            </div>
          </article>
        </div>
      </div>

      <div class="space-y-6">
        <h2 class="font-display text-fluid-h3 font-bold text-[#0F172A]">Core Architecture Highlights</h2>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div v-for="point in mod.architecturePoints" :key="point.title" class="rounded-2xl bg-white border border-[#E2E8F0] p-6 space-y-2.5 shadow-sm">
            <h3 class="text-base sm:text-lg font-bold text-[#0F172A]">{{ point.title }}</h3>
            <p class="text-sm sm:text-base leading-[1.6] text-[#334155]">{{ point.detail }}</p>
          </div>
        </div>
      </div>

      <div class="corporate-card overflow-hidden">
        <div class="px-6 py-4 border-b border-[#E2E8F0] bg-[#F8FAFC]">
          <h2 class="font-sans text-sm font-medium uppercase tracking-[0.12em] text-[#0F172A]">
            Industrial Deployment Profile
          </h2>
        </div>
        <dl class="divide-y divide-[#E2E8F0]">
          <div
            v-for="row in mod.deploymentProfile"
            :key="row.label"
            class="px-6 py-4 grid grid-cols-1 sm:grid-cols-3 gap-2 text-base"
          >
            <dt class="font-sans text-sm uppercase tracking-wider font-medium text-[#475569]">
              {{ row.label }}
            </dt>
            <dd class="sm:col-span-2 font-medium text-[#0F172A]">{{ row.value }}</dd>
          </div>
        </dl>
      </div>

      <div class="pt-4 border-t border-[#E2E8F0]">
        <p class="font-sans text-sm font-medium uppercase tracking-[0.12em] text-[#475569]">
          Continue Exploring Taikisha India IoT
        </p>
        <div class="mt-4 flex flex-wrap gap-3">
          <RouterLink
            v-for="other in siblingModules"
            :key="other.id"
            :to="other.routePath"
            class="min-h-[44px] px-4 rounded-lg border border-[#E2E8F0] bg-white hover:border-[#2678C5] text-sm font-semibold text-[#0F172A] inline-flex items-center gap-2 transition-colors"
          >
            <span class="w-2.5 h-2.5 rounded-[2px]" :style="{ backgroundColor: other.accent }" />
            <span>{{ other.fullTitle }}</span>
          </RouterLink>
        </div>
      </div>
    </div>

    <div v-else class="taikisha-container py-20 text-center space-y-4">
      <p class="font-sans text-xs font-medium uppercase tracking-[0.14em] text-[#2678C5]">
        {{ contentLoaded ? 'Module Unavailable' : 'Loading Technical Brief' }}
      </p>
      <p class="text-sm text-[#475569]">
        {{ contentError || 'Retrieving authoritative specifications from the Taikisha India IoT API…' }}
      </p>
      <RouterLink to="/" class="btn-taikisha-outline text-sm inline-flex">
        Return to Overview
      </RouterLink>
    </div>
  </div>
</template>
