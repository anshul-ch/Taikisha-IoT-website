<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon, { type TechIconName } from '@/components/common/TechIcon.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import { scrollToModule } from '@/composables/useLenisScroll';
import type { ModuleId } from '@/types/content';

interface ArchNodeItem {
  id: ModuleId;
  index: string;
  name: string;
  shortRole: string;
  icon: TechIconName;
  accent: string;
  accentSoft: string;
  hardwareIds: Array<'plc' | 'camera' | 'robotics'>;
  standaloneNote: string;
  integratedNote: string;
}

interface ArchHardwareItem {
  id: 'plc' | 'camera' | 'robotics';
  index: string;
  icon: TechIconName;
  label: string;
  protocols: string;
}

const DEFAULT_NODES: ArchNodeItem[] = [
  {
    id: 'i-tips',
    index: '01',
    name: 'i-TIPS',
    shortRole: 'Industrial SCADA',
    icon: 'activity',
    accent: '#2678C5',
    accentSoft: '#EBF4FC',
    hardwareIds: ['plc'],
    standaloneNote:
      'Deploys independently for real-time plant OEE analytics, shift runtime tracking, and PLC health monitoring.',
    integratedNote:
      'Streams live PLC telemetry and equipment alarms through the On-Premise Bus to i-Assist and XR.',
  },
  {
    id: 'i-vision',
    index: '02',
    name: 'i-Vision',
    shortRole: 'Visual AI',
    icon: 'scan-eye',
    accent: '#4F46E5',
    accentSoft: '#EEF2FF',
    hardwareIds: ['camera'],
    standaloneNote:
      'Runs local multi-camera inspection, no-code workflows, and AI Studio training on a dedicated plant GPU node.',
    integratedNote:
      'Publishes real-time defect events to i-Assist and streams camera pose guidance to i-Motion across the bus.',
  },
  {
    id: 'i-assist',
    index: '03',
    name: 'i-Assist',
    shortRole: 'On-Premise AI',
    icon: 'mic',
    accent: '#0D9488',
    accentSoft: '#F0FDFA',
    hardwareIds: ['plc', 'camera'],
    standaloneNote:
      'Operates air-gapped on internal SOPs and maintenance manuals via voice and chat in English, Hindi, and Japanese.',
    integratedNote:
      'Correlates live i-TIPS SCADA telemetry and i-Vision quality alerts over the bus for root-cause guidance.',
  },
  {
    id: 'xr',
    index: '04',
    name: 'XR',
    shortRole: 'Spatial Twin',
    icon: 'box-3d',
    accent: '#0284C7',
    accentSoft: '#E0F2FE',
    hardwareIds: ['robotics', 'plc'],
    standaloneNote:
      'Delivers standalone 1:1 CAD plant walkthroughs, LOTO safety training, and commissioning reviews locally.',
    integratedNote:
      'Overlays live i-TIPS station states and active fault telemetry onto 3D plant twins over the local bus.',
  },
  {
    id: 'i-motion',
    index: '05',
    name: 'i-Motion',
    shortRole: 'Applied Robotics',
    icon: 'bot',
    accent: '#0284C7',
    accentSoft: '#E0F2FE',
    hardwareIds: ['robotics', 'camera'],
    standaloneNote:
      'Runs deterministic Raspberry Pi PID and state-space motion control loops independently on edge hardware.',
    integratedNote:
      'Fuses i-Vision pose streams and conveyor encoders over the bus for closed-loop robotic pick-and-place.',
  },
];

const DEFAULT_HARDWARE: ArchHardwareItem[] = [
  {
    id: 'plc',
    index: 'HW 01',
    icon: 'server',
    label: 'PLCs & Paint Shops',
    protocols: 'OPC-UA · Modbus TCP',
  },
  {
    id: 'camera',
    index: 'HW 02',
    icon: 'camera',
    label: 'Cameras & Edge GPUs',
    protocols: 'RTSP / GigE · Inference',
  },
  {
    id: 'robotics',
    index: 'HW 03',
    icon: 'bot',
    label: 'Robotics & CAD Twins',
    protocols: 'Local REST / gRPC · glTF',
  },
];

const { architecture } = useSiteContent();

const archNodes = computed<ArchNodeItem[]>(() =>
  DEFAULT_NODES.map((base) => {
    const apiItem = architecture.value.modules.find((m) => m.id === base.id);
    if (!apiItem) return base;
    return {
      ...base,
      index: apiItem.index || base.index,
      name: apiItem.name || base.name,
      accent: apiItem.accent || base.accent,
      accentSoft: apiItem.accentSoft || base.accentSoft,
      standaloneNote: apiItem.standaloneNote || base.standaloneNote,
      integratedNote: apiItem.integratedNote || base.integratedNote,
    };
  }),
);

const hardwareItems = computed<ArchHardwareItem[]>(() =>
  DEFAULT_HARDWARE.map((base) => {
    const apiItem = architecture.value.hardware.find((h) => h.id === base.id);
    if (!apiItem) return base;
    return {
      ...base,
      index: apiItem.index || base.index,
      label: apiItem.label || base.label,
      protocols: apiItem.protocols || base.protocols,
    };
  }),
);

const busProtocols = computed<string[]>(() =>
  architecture.value.protocols.length
    ? architecture.value.protocols
    : ['OPC-UA', 'Modbus TCP', 'RTSP / GigE', 'Local REST / gRPC'],
);

const busName = computed<string>(
  () => architecture.value.busName || 'Air-Gapped On-Premise Integration Bus',
);

const archHeadlineLines: RevealLineSpec[] = [
  { text: 'Standalone Power.', class: 'text-[#64748B]' },
  { text: 'Integrated Intelligence.', class: 'text-[#0F172A]' },
];

const mode = ref<'standalone' | 'integrated'>('integrated');
const hoveredId = ref<ModuleId | null>(null);
const selectedId = ref<ModuleId>('i-tips');

const activeNode = computed<ArchNodeItem>(() => {
  const id = hoveredId.value ?? selectedId.value;
  return archNodes.value.find((m) => m.id === id) ?? archNodes.value[0];
});

// Measured exact card horizontal centers for zero-offset orthogonal SVG connectors
const diagramRef = ref<HTMLElement | null>(null);
const topCardEls = ref<HTMLElement[]>([]);
const bottomCardEls = ref<HTMLElement[]>([]);

const svgWidth = ref(1200);
const topCenters = ref<number[]>([120, 360, 600, 840, 1080]);
const bottomCenters = ref<number[]>([200, 600, 1000]);

const TOP_SVG_H = 76;
const BOT_SVG_H = 72;

function setTopCardRef(el: unknown, idx: number): void {
  if (el instanceof HTMLElement) {
    topCardEls.value[idx] = el;
  }
}

function setBottomCardRef(el: unknown, idx: number): void {
  if (el instanceof HTMLElement) {
    bottomCardEls.value[idx] = el;
  }
}

function measureCardCenters(): void {
  const host = diagramRef.value;
  if (!host) return;
  const hostRect = host.getBoundingClientRect();
  if (hostRect.width <= 0) return;

  svgWidth.value = Math.round(hostRect.width);

  const nextTop = topCardEls.value
    .slice(0, 5)
    .map((el) => {
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return Math.round((r.left - hostRect.left + r.width / 2) * 10) / 10;
    })
    .filter((v): v is number => v !== null);
  if (nextTop.length === 5) {
    topCenters.value = nextTop;
  }

  const nextBot = bottomCardEls.value
    .slice(0, 3)
    .map((el) => {
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return Math.round((r.left - hostRect.left + r.width / 2) * 10) / 10;
    })
    .filter((v): v is number => v !== null);
  if (nextBot.length === 3) {
    bottomCenters.value = nextBot;
  }
}

function isHardwareHighlighted(hwId: 'plc' | 'camera' | 'robotics'): boolean {
  return mode.value === 'integrated' && activeNode.value.hardwareIds.includes(hwId);
}

let ro: ResizeObserver | null = null;

onMounted(() => {
  void nextTick(() => {
    measureCardCenters();
  });
  if (diagramRef.value && typeof ResizeObserver !== 'undefined') {
    ro = new ResizeObserver(() => measureCardCenters());
    ro.observe(diagramRef.value);
  }
  window.addEventListener('resize', measureCardCenters, { passive: true });
});

watch(mode, () => {
  void nextTick(() => measureCardCenters());
});

onUnmounted(() => {
  ro?.disconnect();
  ro = null;
  window.removeEventListener('resize', measureCardCenters);
});
</script>

<template>
  <div class="space-y-10">
    <!-- Section Header + Clean Standalone ↔ Integrated Mode Toggle -->
    <div data-lower-reveal class="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
      <div class="max-w-2xl space-y-4">
        <p class="section-kicker">
          MODULAR ARCHITECTURE
        </p>
        <RevealText
          tag="h2"
          :lines="archHeadlineLines"
          class="font-display text-fluid-h2 font-bold"
        />
        <p class="text-fluid-lead text-[#334155]">
          Deploy any platform independently in its own self-contained stack, or unify all five over
          our air-gapped on-premise integration bus.
        </p>
      </div>

      <!-- Segmented Mode Switcher -->
      <div
        class="inline-flex rounded-xl border border-slate-200 bg-white p-1.5 shadow-xs self-start lg:self-end shrink-0"
        role="group"
        aria-label="Architecture deployment mode"
      >
        <button
          type="button"
          class="min-h-[44px] px-4 sm:px-5 rounded-lg font-mono text-sm font-semibold transition-all duration-200 flex items-center gap-2"
          :class="
            mode === 'standalone'
              ? 'bg-[#0F172A] text-white shadow-xs'
              : 'text-[#334155] hover:text-[#0F172A]'
          "
          :aria-pressed="mode === 'standalone'"
          @click="mode = 'standalone'"
        >
          <span
            class="w-2 h-2 rounded-full"
            :class="mode === 'standalone' ? 'bg-[#38BDF8]' : 'bg-slate-300'"
            aria-hidden="true"
          />
          <span>Standalone Mode</span>
        </button>

        <button
          type="button"
          class="min-h-[44px] px-4 sm:px-5 rounded-lg font-mono text-sm font-semibold transition-all duration-200 flex items-center gap-2"
          :class="
            mode === 'integrated'
              ? 'bg-[#2678C5] text-white shadow-xs'
              : 'text-[#334155] hover:text-[#0F172A]'
          "
          :aria-pressed="mode === 'integrated'"
          @click="mode = 'integrated'"
        >
          <span
            class="w-2 h-2 rounded-full"
            :class="mode === 'integrated' ? 'bg-white' : 'bg-slate-300'"
            aria-hidden="true"
          />
          <span>Integrated Mode</span>
        </button>
      </div>
    </div>

    <!-- Clean Executive Interactive SVG + Card Schematic (Stripe / Linear Craft) -->
    <div ref="diagramRef" data-lower-reveal class="relative">
      <!-- TOP ROW: 5 Clean White Platform Cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 xl:gap-5 relative z-10">
        <button
          v-for="(node, idx) in archNodes"
          :key="node.id"
          :ref="(el) => setTopCardRef(el, idx)"
          type="button"
          class="group text-left rounded-2xl bg-white border p-5 sm:p-6 transition-all duration-200 focus-visible:outline-none"
          :class="
            activeNode.id === node.id
              ? 'border-[#2678C5] shadow-[0_14px_34px_-16px_rgba(38,120,197,0.28)] -translate-y-0.5'
              : 'border-slate-200 shadow-[0_6px_20px_-14px_rgba(15,23,42,0.12)] hover:border-slate-300 hover:-translate-y-0.5'
          "
          :style="activeNode.id === node.id ? { borderColor: node.accent } : undefined"
          @mouseenter="hoveredId = node.id"
          @mouseleave="hoveredId = null"
          @click="selectedId = node.id"
        >
          <div class="flex items-center justify-between gap-2">
            <span
              class="w-11 h-11 rounded-xl flex items-center justify-center border transition-colors"
              :style="{
                backgroundColor: activeNode.id === node.id ? node.accent : node.accentSoft,
                borderColor: activeNode.id === node.id ? node.accent : `${node.accent}33`,
                color: activeNode.id === node.id ? '#FFFFFF' : node.accent,
              }"
              aria-hidden="true"
            >
              <TechIcon :name="node.icon" size-class="w-5 h-5" />
            </span>

            <span class="font-mono text-sm font-semibold text-[#475569] tabular-nums">
              {{ node.index }}
            </span>
          </div>

          <div class="mt-4 space-y-1">
            <h3 class="font-display text-lg xl:text-xl font-bold text-[#0F172A]">
              {{ node.name }}
            </h3>
            <p class="text-sm font-medium text-[#475569]">
              {{ node.shortRole }}
            </p>
          </div>

          <!-- Independent Deployment Badge Shown Cleanly in Standalone Mode -->
          <div
            class="mt-4 overflow-hidden transition-all duration-300"
            :class="mode === 'standalone' ? 'max-h-12 opacity-100' : 'max-h-0 opacity-0 mt-0'"
          >
            <span class="inline-flex items-center gap-1.5 rounded-full bg-[#F1F5F9] border border-slate-200 px-3 py-1 font-mono text-[13px] font-semibold text-[#0F172A]">
              <span class="w-1.5 h-1.5 rounded-full bg-[#0D9488]" aria-hidden="true" />
              <span>Independent Deployment</span>
            </span>
          </div>
        </button>
      </div>

      <!-- Concise Single-Line Active Node Summary Strip (Zero Duplicate Selector Bar) -->
      <div
        class="mt-4 rounded-xl bg-white border border-slate-200 px-5 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs"
      >
        <div class="flex items-start sm:items-center gap-3 min-w-0">
          <span
            class="w-2.5 h-2.5 rounded-full shrink-0 mt-2 sm:mt-0"
            :style="{ backgroundColor: activeNode.accent }"
            aria-hidden="true"
          />
          <p class="text-base text-[#334155] leading-snug">
            <strong class="font-display font-bold text-[#0F172A]">{{ activeNode.name }}:</strong>
            {{ mode === 'integrated' ? activeNode.integratedNote : activeNode.standaloneNote }}
          </p>
        </div>

        <button
          type="button"
          class="shrink-0 inline-flex items-center gap-1.5 font-mono text-sm font-semibold text-[#2678C5] hover:text-[#0F172A] transition-colors self-end sm:self-center"
          @click="scrollToModule(activeNode.id)"
        >
          <span>View {{ activeNode.name }}</span>
          <span aria-hidden="true">→</span>
        </button>
      </div>

      <!-- UPPER ORTHOGONAL SVG CONNECTORS (Top 5 Cards -> Integration Bus, Strictly Center-Aligned) -->
      <div
        class="hidden lg:block w-full transition-all duration-500 overflow-hidden"
        :class="mode === 'integrated' ? 'h-[76px] opacity-100' : 'h-[28px] opacity-20'"
        aria-hidden="true"
      >
        <svg
          :viewBox="`0 0 ${svgWidth} ${TOP_SVG_H}`"
          class="w-full h-[76px] block"
          fill="none"
        >
          <!-- Orthogonal Horizontal Spine Connecting All 5 Platform Stems -->
          <path
            :d="`M ${topCenters[0]} 38 H ${topCenters[4]}`"
            stroke="#CBD5E1"
            stroke-width="2"
          />
          <path
            v-if="mode === 'integrated'"
            :d="`M ${topCenters[0]} 38 H ${topCenters[4]}`"
            stroke="#2678C5"
            stroke-width="2"
            stroke-opacity="0.35"
          />

          <!-- Strictly Center-Aligned Vertical Drops From Each of the 5 Cards -->
          <g v-for="(node, idx) in archNodes" :key="`top-wire-${node.id}`">
            <path
              :id="`arch-top-path-${node.id}`"
              :d="`M ${topCenters[idx]} 0 V ${TOP_SVG_H}`"
              :stroke="
                mode === 'integrated' && activeNode.id === node.id
                  ? node.accent
                  : mode === 'integrated'
                    ? '#94A3B8'
                    : '#CBD5E1'
              "
              :stroke-width="mode === 'integrated' && activeNode.id === node.id ? 2.5 : 1.75"
              :stroke-dasharray="mode === 'standalone' ? '4 6' : undefined"
              class="transition-all duration-300"
            />
            <!-- Junction Node on Orthogonal Spine -->
            <circle
              :cx="topCenters[idx]"
              cy="38"
              :r="mode === 'integrated' && activeNode.id === node.id ? 4.5 : 3"
              :fill="
                mode === 'integrated' && activeNode.id === node.id ? node.accent : '#FFFFFF'
              "
              :stroke="mode === 'integrated' ? '#2678C5' : '#CBD5E1'"
              stroke-width="2"
            />
            <!-- Smooth Traveling Data Light Pulse in Integrated Mode -->
            <circle
              v-if="mode === 'integrated'"
              :r="activeNode.id === node.id ? 4.5 : 3.5"
              :fill="activeNode.id === node.id ? node.accent : '#2678C5'"
            >
              <animateMotion
                :dur="`${1.7 + idx * 0.16}s`"
                repeatCount="indefinite"
                :begin="`${idx * 0.24}s`"
                :path="`M ${topCenters[idx]} 0 V ${TOP_SVG_H}`"
              />
            </circle>
          </g>
        </svg>
      </div>

      <!-- Mobile Spacer -->
      <div class="lg:hidden h-4" aria-hidden="true" />

      <!-- MIDDLE LAYER: Sleek Air-Gapped On-Premise Integration Bus Bar -->
      <div
        class="relative z-10 rounded-2xl bg-white border border-slate-200 border-l-4 px-6 py-5 sm:px-8 sm:py-6 transition-all duration-400"
        :class="
          mode === 'integrated'
            ? 'border-l-[#2678C5] shadow-[0_14px_34px_-18px_rgba(38,120,197,0.22)] opacity-100'
            : 'border-l-slate-300 shadow-none opacity-45'
        "
      >
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div class="flex items-start sm:items-center gap-3.5">
            <span
              class="w-3 h-3 rounded-full shrink-0 mt-1.5 sm:mt-0 transition-colors"
              :class="mode === 'integrated' ? 'bg-[#2678C5]' : 'bg-slate-300'"
              aria-hidden="true"
            />
            <div>
              <div class="flex flex-wrap items-center gap-3">
                <h3 class="font-display text-lg sm:text-xl font-bold text-[#0F172A]">
                  {{ busName }}
                </h3>
                <span
                  class="inline-flex items-center rounded-full px-3 py-0.5 font-mono text-[13px] font-semibold"
                  :class="
                    mode === 'integrated'
                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      : 'bg-slate-100 text-slate-600 border border-slate-200'
                  "
                >
                  {{ mode === 'integrated' ? 'Active · Unified LAN' : 'Bypassed in Standalone Mode' }}
                </span>
              </div>
              <p class="mt-0.5 text-sm sm:text-base text-[#475569]">
                Deterministic, zero-cloud local data fabric connecting plant telemetry, vision AI,
                and robotics.
              </p>
            </div>
          </div>

          <!-- Crisp Protocol Pills (>= 13px-14px) -->
          <div class="flex flex-wrap items-center gap-2">
            <span
              v-for="proto in busProtocols"
              :key="proto"
              class="inline-flex items-center rounded-lg px-3 py-1.5 font-mono text-[13px] sm:text-sm font-semibold border transition-colors"
              :class="
                mode === 'integrated'
                  ? 'bg-[#EEF3F9] border-[#2678C5]/25 text-[#2678C5]'
                  : 'bg-slate-50 border-slate-200 text-slate-500'
              "
            >
              {{ proto }}
            </span>
          </div>
        </div>
      </div>

      <!-- LOWER ORTHOGONAL SVG CONNECTORS (Integration Bus -> 3 Hardware Cards, Strictly Center-Aligned) -->
      <div
        class="hidden lg:block w-full transition-all duration-500 overflow-hidden"
        :class="mode === 'integrated' ? 'h-[72px] opacity-100' : 'h-[28px] opacity-20'"
        aria-hidden="true"
      >
        <svg
          :viewBox="`0 0 ${svgWidth} ${BOT_SVG_H}`"
          class="w-full h-[72px] block"
          fill="none"
        >
          <!-- Orthogonal Horizontal Spine Across the 3 Hardware Drops -->
          <path
            :d="`M ${bottomCenters[0]} 36 H ${bottomCenters[2]}`"
            stroke="#CBD5E1"
            stroke-width="2"
          />

          <g v-for="(hw, idx) in hardwareItems" :key="`bot-wire-${hw.id}`">
            <path
              :d="`M ${bottomCenters[idx]} 0 V ${BOT_SVG_H}`"
              :stroke="
                isHardwareHighlighted(hw.id)
                  ? activeNode.accent
                  : mode === 'integrated'
                    ? '#94A3B8'
                    : '#CBD5E1'
              "
              :stroke-width="isHardwareHighlighted(hw.id) ? 2.5 : 1.75"
              :stroke-dasharray="mode === 'standalone' ? '4 6' : undefined"
              class="transition-all duration-300"
            />
            <circle
              :cx="bottomCenters[idx]"
              cy="36"
              :r="isHardwareHighlighted(hw.id) ? 4.5 : 3"
              :fill="isHardwareHighlighted(hw.id) ? activeNode.accent : '#FFFFFF'"
              :stroke="mode === 'integrated' ? '#2678C5' : '#CBD5E1'"
              stroke-width="2"
            />
            <!-- Traveling Data Pulse Into Hardware Layer -->
            <circle
              v-if="mode === 'integrated'"
              :r="isHardwareHighlighted(hw.id) ? 4.5 : 3.5"
              :fill="isHardwareHighlighted(hw.id) ? activeNode.accent : '#2678C5'"
            >
              <animateMotion
                :dur="`${1.85 + idx * 0.2}s`"
                repeatCount="indefinite"
                :begin="`${0.2 + idx * 0.28}s`"
                :path="`M ${bottomCenters[idx]} 0 V ${BOT_SVG_H}`"
              />
            </circle>
          </g>
        </svg>
      </div>

      <!-- Mobile Spacer -->
      <div class="lg:hidden h-4" aria-hidden="true" />

      <!-- BOTTOM ROW: 3 Clean Plant Hardware Cards -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4 xl:gap-5 relative z-10">
        <div
          v-for="(hw, idx) in hardwareItems"
          :key="hw.id"
          :ref="(el) => setBottomCardRef(el, idx)"
          class="rounded-2xl bg-white border p-5 sm:p-6 flex items-start gap-4 transition-all duration-200"
          :class="
            isHardwareHighlighted(hw.id)
              ? 'border-[#2678C5] shadow-[0_12px_28px_-16px_rgba(38,120,197,0.24)]'
              : 'border-slate-200 shadow-[0_6px_18px_-14px_rgba(15,23,42,0.10)]'
          "
        >
          <span
            class="w-11 h-11 rounded-xl border flex items-center justify-center shrink-0 transition-colors"
            :class="
              isHardwareHighlighted(hw.id)
                ? 'bg-[#2678C5] border-[#2678C5] text-white'
                : 'bg-[#F4F7FB] border-slate-200 text-[#2678C5]'
            "
            aria-hidden="true"
          >
            <TechIcon :name="hw.icon" size-class="w-5 h-5" />
          </span>

          <div class="min-w-0 space-y-1.5">
            <div class="flex items-center gap-2">
              <span class="font-mono text-[13px] font-semibold uppercase tracking-wider text-[#475569]">
                {{ hw.index }}
              </span>
            </div>
            <h4 class="font-display text-lg font-bold text-[#0F172A]">
              {{ hw.label }}
            </h4>
            <p class="font-mono text-sm font-semibold text-[#2678C5]">
              {{ hw.protocols }}
            </p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
