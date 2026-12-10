<script setup lang="ts">
import { computed, ref } from 'vue';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon, { type TechIconName } from '@/components/common/TechIcon.vue';
import { scrollToModule } from '@/composables/useLenisScroll';
import { useTextChoreography } from '@/composables/useTextChoreography';
import type { ModuleId } from '@/data/siteContent';

interface ArchModule {
  id: ModuleId;
  index: string;
  name: string;
  subtitle: string;
  icon: TechIconName;
  x: number; // exact center in 1000-unit SVG coordinate space (100, 300, 500, 700, 900)
  accent: string;
  accentSoft: string;
  accentText: string;
  peers: ModuleId[];
  hardwareIds: Array<'plc' | 'camera' | 'robotics'>;
  standaloneNote: string;
  integratedNote: string;
}

interface HardwareStation {
  id: 'plc' | 'camera' | 'robotics';
  index: string;
  icon: TechIconName;
  label: string;
  protocols: string;
  x: number; // exact center in 1000-unit SVG coordinate space (166.67, 500, 833.33)
}

const ARCH_MODULES: ArchModule[] = [
  {
    id: 'i-tips',
    index: '01',
    name: 'i-TIPS',
    subtitle: 'Industrial SCADA & OEE',
    icon: 'activity',
    x: 100,
    accent: '#2678C5',
    accentSoft: '#EBF4FC',
    accentText: '#1D5FA0',
    peers: ['i-assist', 'xr'],
    hardwareIds: ['plc'],
    standaloneNote: 'Deploys standalone on day one for unified SCADA, live OEE analytics, and equipment health monitoring.',
    integratedNote: 'Streams live PLC telemetry & alarms over the On-Premise Bus to i-Assist and XR.',
  },
  {
    id: 'i-vision',
    index: '02',
    name: 'i-Vision',
    subtitle: 'No-Code Visual AI',
    icon: 'scan-eye',
    x: 300,
    accent: '#4F46E5',
    accentSoft: '#EEF2FF',
    accentText: '#4338CA',
    peers: ['i-assist', 'i-motion'],
    hardwareIds: ['camera'],
    standaloneNote: 'Runs local multi-camera inspection, automated alerts, and AI Studio training independently.',
    integratedNote: 'Publishes inspection alerts to i-Assist and streams real-time pose guidance to i-Motion.',
  },
  {
    id: 'i-assist',
    index: '03',
    name: 'i-Assist',
    subtitle: 'On-Premise Multilingual AI',
    icon: 'mic',
    x: 500,
    accent: '#0D9488',
    accentSoft: '#F0FDFA',
    accentText: '#0F766E',
    peers: ['i-tips', 'i-vision'],
    hardwareIds: ['plc', 'camera'],
    standaloneNote: 'Operates air-gapped on plant SOPs & manuals via voice or chat in English, Hindi, and Japanese.',
    integratedNote: 'Correlates live i-TIPS SCADA telemetry and i-Vision QA events for instant root-cause answers.',
  },
  {
    id: 'xr',
    index: '04',
    name: 'XR',
    subtitle: 'Spatial Digital Twin',
    icon: 'box-3d',
    x: 700,
    accent: '#0284C7',
    accentSoft: '#E0F2FE',
    accentText: '#0369A1',
    peers: ['i-tips'],
    hardwareIds: ['robotics', 'plc'],
    standaloneNote: 'Delivers interactive 3D plant walkthroughs, guided maintenance, and zero-risk operator training.',
    integratedNote: 'Overlays live i-TIPS station metrics and maintenance states directly onto 3D plant twins.',
  },
  {
    id: 'i-motion',
    index: '05',
    name: 'i-Motion',
    subtitle: 'Autonomous Robotics',
    icon: 'bot',
    x: 900,
    accent: '#0284C7',
    accentSoft: '#E0F2FE',
    accentText: '#0369A1',
    peers: ['i-vision'],
    hardwareIds: ['robotics', 'camera'],
    standaloneNote: 'Validates deterministic Python edge control loops on self-balancing inverted pendulum prototypes.',
    integratedNote: 'Combines i-Vision camera tracking with conveyor encoders for automated robotic pick-and-place.',
  },
];

const archHeadlineLines: RevealLineSpec[] = [
  { text: 'Standalone Power.', class: 'text-[#64748B]' },
  { text: 'Integrated Intelligence.', class: 'text-[#0F172A]' },
];

const HARDWARE_STATIONS: HardwareStation[] = [
  {
    id: 'plc',
    index: 'HW 01',
    icon: 'server',
    label: 'PLCs & Paint Shops',
    protocols: 'OPC-UA · Modbus TCP · Edge Collectors',
    x: 166.67,
  },
  {
    id: 'camera',
    index: 'HW 02',
    icon: 'camera',
    label: 'Cameras & Edge GPUs',
    protocols: 'RTSP / GigE · On-Premise Inference',
    x: 500,
  },
  {
    id: 'robotics',
    index: 'HW 03',
    icon: 'bot',
    label: 'Robotics & CAD Twins',
    protocols: 'Local REST / gRPC · glTF / Draco',
    x: 833.33,
  },
];

const mode = ref<'standalone' | 'integrated'>('integrated');
const hoveredId = ref<ModuleId | null>(null);
const selectedStandaloneId = ref<ModuleId>('i-tips');
const rootRef = ref<HTMLElement | null>(null);

useTextChoreography(rootRef);

// In Standalone Mode, always isolate ONE individual module cleanly
const focusedStandaloneId = computed<ModuleId>(
  () => hoveredId.value ?? selectedStandaloneId.value,
);

const activeModule = computed<ArchModule | null>(() => {
  const id = mode.value === 'standalone' ? focusedStandaloneId.value : hoveredId.value;
  if (!id) return null;
  return ARCH_MODULES.find((m) => m.id === id) ?? null;
});

function isModuleHighlighted(id: ModuleId): boolean {
  if (mode.value === 'standalone') {
    return focusedStandaloneId.value === id;
  }
  if (!hoveredId.value) return true;
  if (hoveredId.value === id) return true;
  const hovered = ARCH_MODULES.find((m) => m.id === hoveredId.value);
  return hovered ? hovered.peers.includes(id) : false;
}

function isModuleFocused(id: ModuleId): boolean {
  return (mode.value === 'standalone' && focusedStandaloneId.value === id) || hoveredId.value === id;
}

function isHardwareHighlighted(hwId: 'plc' | 'camera' | 'robotics'): boolean {
  if (mode.value === 'standalone') {
    const mod = ARCH_MODULES.find((m) => m.id === focusedStandaloneId.value);
    return mod ? mod.hardwareIds.includes(hwId) : false;
  }
  if (!hoveredId.value) return true;
  const mod = activeModule.value;
  if (!mod) return true;
  return mod.hardwareIds.includes(hwId);
}

function handleModuleClick(id: ModuleId): void {
  if (mode.value === 'standalone') {
    selectedStandaloneId.value = id;
    return;
  }
  scrollToModule(id);
}
</script>

<template>
  <div ref="rootRef" class="space-y-10">
    <!-- Top Section Header & Clean Light Segmented Mode Switch -->
    <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
      <div class="space-y-3 max-w-2xl">
        <p
          data-choreo="kicker"
          class="section-kicker"
        >
          MODULAR ARCHITECTURE
        </p>
        <RevealText
          tag="h2"
          :lines="archHeadlineLines"
          class="font-display text-fluid-h2 font-bold"
        />
        <p
          data-choreo="lead"
          class="text-fluid-lead text-[#475569]"
        >
          Deploy any platform independently on day one, or connect all five over an air-gapped
          On-Premise Integration Bus.
        </p>
      </div>

      <!-- Clean Light Architectural Segmented Switch -->
      <div
        class="inline-flex self-start lg:self-auto rounded-xl border border-[#E2E8F0] bg-white p-1 text-xs font-semibold gap-1 shrink-0 shadow-[0_6px_18px_-10px_rgba(15,23,42,0.12)]"
        role="tablist"
        aria-label="Architecture deployment mode"
      >
        <button
          type="button"
          role="tab"
          :aria-selected="mode === 'standalone'"
          class="min-h-[38px] px-4 rounded-lg transition-colors"
          :class="
            mode === 'standalone'
              ? 'bg-[#2678C5] text-white shadow-sm'
              : 'text-[#475569] hover:text-[#0F172A]'
          "
          @click="mode = 'standalone'"
        >
          Standalone Mode
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="mode === 'integrated'"
          class="min-h-[38px] px-4 rounded-lg transition-colors"
          :class="
            mode === 'integrated'
              ? 'bg-[#2678C5] text-white shadow-sm'
              : 'text-[#475569] hover:text-[#0F172A]'
          "
          @click="mode = 'integrated'"
        >
          Integrated Mode
        </button>
      </div>
    </div>

    <!-- kore.ai-Inspired Crosshair Architectural Grid Frame (#F4F7FB + 1px #E2E8F0 Gridlines + Corner Crosshairs) -->
    <div class="relative rounded-2xl border border-[#E2E8F0] bg-[#F4F7FB] p-6 sm:p-8 lg:p-10 overflow-hidden shadow-[0_14px_34px_-18px_rgba(15,23,42,0.1)]">
      <!-- Subtle 1px Architectural Coordinate Gridlines (#E2E8F0) -->
      <div
        class="pointer-events-none absolute inset-0 opacity-85"
        style="
          background-image:
            linear-gradient(to right, rgba(226, 232, 240, 0.95) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(226, 232, 240, 0.95) 1px, transparent 1px);
          background-size: 48px 48px;
        "
        aria-hidden="true"
      />

      <!-- Crisp + Corner & Midpoint Engineering Crosshairs -->
      <span class="pointer-events-none absolute top-2.5 left-3 font-mono text-xs font-semibold text-[#94A3B8] select-none" aria-hidden="true">+</span>
      <span class="pointer-events-none absolute top-2.5 left-1/2 -translate-x-1/2 font-mono text-xs font-semibold text-[#CBD5E1] select-none hidden sm:inline" aria-hidden="true">+</span>
      <span class="pointer-events-none absolute top-2.5 right-3 font-mono text-xs font-semibold text-[#94A3B8] select-none" aria-hidden="true">+</span>
      <span class="pointer-events-none absolute bottom-2.5 left-3 font-mono text-xs font-semibold text-[#94A3B8] select-none" aria-hidden="true">+</span>
      <span class="pointer-events-none absolute bottom-2.5 left-1/2 -translate-x-1/2 font-mono text-xs font-semibold text-[#CBD5E1] select-none hidden sm:inline" aria-hidden="true">+</span>
      <span class="pointer-events-none absolute bottom-2.5 right-3 font-mono text-xs font-semibold text-[#94A3B8] select-none" aria-hidden="true">+</span>

      <div class="relative z-10">
        <!-- LAYER 1: 5 Equal-Width Pure White rounded-2xl Module Columns (Exact Centers at x = 100, 300, 500, 700, 900) -->
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-y-4 sm:gap-4 lg:gap-0">
          <div
            v-for="mod in ARCH_MODULES"
            :key="mod.id"
            data-choreo="item"
            class="lg:px-2 flex"
          >
            <button
              type="button"
              class="group relative w-full rounded-2xl bg-white border-x border-b border-t-2 p-4 sm:p-5 text-left transition-all duration-200 focus-visible:outline-none overflow-hidden"
              :class="
                isModuleFocused(mod.id)
                  ? '-translate-y-0.5'
                  : isModuleHighlighted(mod.id)
                    ? 'hover:-translate-y-0.5'
                    : 'opacity-45'
              "
              :style="{
                borderTopColor: mod.accent,
                borderLeftColor: isModuleFocused(mod.id) ? `${mod.accent}99` : '#DCE4EE',
                borderRightColor: isModuleFocused(mod.id) ? `${mod.accent}99` : '#DCE4EE',
                borderBottomColor: isModuleFocused(mod.id) ? `${mod.accent}99` : '#DCE4EE',
                boxShadow: isModuleFocused(mod.id)
                  ? `0 12px 28px -10px ${mod.accent}33, 0 8px 24px -10px rgba(15, 23, 42, 0.08)`
                  : '0 8px 24px -10px rgba(15, 23, 42, 0.08)',
              }"
              @mouseenter="hoveredId = mod.id"
              @mouseleave="hoveredId = null"
              @focus="hoveredId = mod.id"
              @blur="hoveredId = null"
              @click="handleModuleClick(mod.id)"
            >
              <div class="flex items-center justify-between gap-2 font-mono text-[11px]">
                <span
                  class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md font-semibold border"
                  :style="{
                    backgroundColor: mod.accentSoft,
                    color: mod.accentText,
                    borderColor: `${mod.accent}35`,
                  }"
                >
                  <TechIcon :name="mod.icon" size-class="w-3.5 h-3.5" />
                  <span>{{ mod.index }}</span>
                </span>
                <span
                  class="inline-flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-wider"
                  :style="{ color: mode === 'integrated' ? mod.accentText : '#64748B' }"
                >
                  <span
                    class="w-1.5 h-1.5 rounded-full"
                    :style="{ backgroundColor: mod.accent }"
                    aria-hidden="true"
                  />
                  {{ mode === 'integrated' ? 'Synced' : 'Isolated' }}
                </span>
              </div>

              <p class="mt-3.5 font-display text-lg font-bold text-[#0F172A] transition-colors">
                {{ mod.name }}
              </p>
              <p class="mt-0.5 text-xs text-[#64748B]">
                {{ mod.subtitle }}
              </p>
            </button>
          </div>
        </div>

        <!-- LAYER 2 (Desktop): 5 Exact Center-Aligned Vertical Connectors (x = 100, 300, 500, 700, 900) -->
        <div class="hidden lg:block relative w-full h-16">
          <svg
            viewBox="0 0 1000 64"
            class="w-full h-full block"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <g v-for="(mod, idx) in ARCH_MODULES" :key="mod.id">
              <!-- Clean Straight Vertical Base Line (#CBD5E1 / #2678C5) -->
              <line
                :x1="mod.x"
                y1="0"
                :x2="mod.x"
                y2="64"
                :stroke="isModuleHighlighted(mod.id) ? '#2678C5' : '#CBD5E1'"
                :stroke-width="isModuleHighlighted(mod.id) ? 1.8 : 1.3"
                :stroke-dasharray="mode === 'standalone' && !isModuleHighlighted(mod.id) ? '4 5' : 'none'"
                :opacity="isModuleHighlighted(mod.id) ? 0.6 : 0.7"
                vector-effect="non-scaling-stroke"
                class="transition-all duration-200"
              />
              <!-- Smooth Glowing Taikisha Blue (#2678C5) Vertical Data Pulse -->
              <template v-if="isModuleHighlighted(mod.id)">
                <line
                  :x1="mod.x"
                  y1="0"
                  :x2="mod.x"
                  y2="64"
                  stroke="#2678C5"
                  stroke-width="6"
                  stroke-linecap="round"
                  stroke-dasharray="14 70"
                  opacity="0.22"
                  vector-effect="non-scaling-stroke"
                  class="arch-pulse-down"
                  :style="{ animationDuration: `${2.0 + idx * 0.22}s`, animationDelay: `${idx * 0.28}s` }"
                />
                <line
                  :x1="mod.x"
                  y1="0"
                  :x2="mod.x"
                  y2="64"
                  stroke="#2678C5"
                  stroke-width="2.4"
                  stroke-linecap="round"
                  stroke-dasharray="12 72"
                  opacity="0.95"
                  vector-effect="non-scaling-stroke"
                  class="arch-pulse-down"
                  :style="{ animationDuration: `${2.0 + idx * 0.22}s`, animationDelay: `${idx * 0.28}s` }"
                />
              </template>
            </g>
          </svg>

          <!-- Perfectly Circular Endpoint Anchor Nodes at Exact Column Centers -->
          <template v-for="mod in ARCH_MODULES" :key="`dot-${mod.id}`">
            <span
              class="pointer-events-none absolute -top-1 w-2 h-2 rounded-full -translate-x-1/2 border border-white transition-all duration-200"
              :style="{
                left: `${mod.x / 10}%`,
                backgroundColor: isModuleHighlighted(mod.id) ? '#2678C5' : '#CBD5E1',
              }"
              aria-hidden="true"
            />
            <span
              class="pointer-events-none absolute -bottom-1 w-2 h-2 rounded-full -translate-x-1/2 border border-[#EAF2FC] transition-all duration-200"
              :style="{
                left: `${mod.x / 10}%`,
                backgroundColor: isModuleHighlighted(mod.id) ? '#2678C5' : '#CBD5E1',
              }"
              aria-hidden="true"
            />
          </template>
        </div>

        <!-- LAYER 3: Unified On-Premise Integration Bus Bar (#EAF2FC Soft Taikisha Blue Surface + 1px #2678C5 Border) -->
        <div
          class="mt-4 lg:mt-0 lg:mx-2 relative rounded-xl px-5 sm:px-6 pt-4 pb-5 overflow-hidden transition-all duration-300"
          :class="
            mode === 'integrated'
              ? 'border border-[#2678C5] bg-[#EAF2FC] shadow-[0_8px_24px_-12px_rgba(38,120,197,0.22)]'
              : 'border border-[#CBD5E1] bg-[#F1F5F9]'
          "
        >
          <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div class="flex items-center gap-3">
              <span
                class="w-2.5 h-2.5 rounded-[2px] shrink-0 transition-colors"
                :class="mode === 'integrated' ? 'bg-[#2678C5]' : 'bg-[#94A3B8]'"
                aria-hidden="true"
              />
              <div>
                <p class="font-display text-sm sm:text-base font-bold text-[#0F172A] tracking-tight">
                  {{ mode === 'integrated' ? 'Air-Gapped On-Premise Integration Bus' : 'Direct Plant Network (Standalone Mode)' }}
                </p>
                <p class="font-mono text-[11px] text-[#475569]">
                  {{
                    mode === 'integrated'
                      ? '100% On-Premise LAN · Deterministic telemetry & event bus'
                      : 'Independent single-module deployment · Zero cross-module dependency'
                  }}
                </p>
              </div>
            </div>

            <div class="flex flex-wrap items-center gap-2 font-mono text-[11px] font-semibold">
              <span
                class="rounded-lg border px-2.5 py-1 transition-colors"
                :class="mode === 'integrated' ? 'border-[#2678C5]/30 bg-white text-[#2678C5]' : 'border-[#CBD5E1] bg-white/80 text-[#64748B]'"
              >
                OPC-UA
              </span>
              <span
                class="rounded-lg border px-2.5 py-1 transition-colors"
                :class="mode === 'integrated' ? 'border-[#2678C5]/30 bg-white text-[#2678C5]' : 'border-[#CBD5E1] bg-white/80 text-[#64748B]'"
              >
                Modbus TCP
              </span>
              <span
                class="rounded-lg border px-2.5 py-1 transition-colors"
                :class="mode === 'integrated' ? 'border-[#2678C5]/30 bg-white text-[#2678C5]' : 'border-[#CBD5E1] bg-white/80 text-[#64748B]'"
              >
                RTSP / GigE
              </span>
              <span
                class="rounded-lg border px-2.5 py-1 transition-colors"
                :class="mode === 'integrated' ? 'border-[#2678C5]/30 bg-white text-[#2678C5]' : 'border-[#CBD5E1] bg-white/80 text-[#64748B]'"
              >
                Local REST / gRPC
              </span>
            </div>
          </div>

          <!-- Subtle Recessed Horizontal Data Bus Track (Inside the Bus Bar When Integrated) -->
          <div
            class="mt-3.5 relative h-[3px] w-full rounded-full overflow-hidden"
            :class="mode === 'integrated' ? 'bg-[#2678C5]/15' : 'bg-[#CBD5E1]/60'"
            aria-hidden="true"
          >
            <template v-if="mode === 'integrated'">
              <span class="arch-bus-pulse-ltr absolute top-0 bottom-0 w-28 rounded-full bg-gradient-to-r from-transparent via-[#2678C5] to-transparent opacity-85" />
              <span class="arch-bus-pulse-rtl absolute top-0 bottom-0 w-24 rounded-full bg-gradient-to-r from-transparent via-[#38BDF8] to-transparent opacity-75" />
            </template>
          </div>
        </div>

        <!-- LAYER 4 (Desktop): 3 Exact Center-Aligned Vertical Connectors (x = 166.6, 500, 833.3) -->
        <div class="hidden lg:block relative w-full h-14">
          <svg
            viewBox="0 0 1000 56"
            class="w-full h-full block"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <g v-for="(hw, idx) in HARDWARE_STATIONS" :key="hw.id">
              <line
                :x1="hw.x"
                y1="0"
                :x2="hw.x"
                y2="56"
                :stroke="isHardwareHighlighted(hw.id) ? '#2678C5' : '#CBD5E1'"
                :stroke-width="isHardwareHighlighted(hw.id) ? 1.8 : 1.3"
                :stroke-dasharray="isHardwareHighlighted(hw.id) ? 'none' : '4 5'"
                :opacity="isHardwareHighlighted(hw.id) ? 0.6 : 0.7"
                vector-effect="non-scaling-stroke"
                class="transition-all duration-200"
              />
              <!-- Smooth Animated Upward Taikisha Blue (#2678C5) Telemetry Pulse -->
              <template v-if="isHardwareHighlighted(hw.id)">
                <line
                  :x1="hw.x"
                  y1="0"
                  :x2="hw.x"
                  y2="56"
                  stroke="#2678C5"
                  stroke-width="6"
                  stroke-linecap="round"
                  stroke-dasharray="14 62"
                  opacity="0.22"
                  vector-effect="non-scaling-stroke"
                  class="arch-pulse-up"
                  :style="{ animationDuration: `${2.1 + idx * 0.26}s`, animationDelay: `${idx * 0.32}s` }"
                />
                <line
                  :x1="hw.x"
                  y1="0"
                  :x2="hw.x"
                  y2="56"
                  stroke="#2678C5"
                  stroke-width="2.4"
                  stroke-linecap="round"
                  stroke-dasharray="12 64"
                  opacity="0.95"
                  vector-effect="non-scaling-stroke"
                  class="arch-pulse-up"
                  :style="{ animationDuration: `${2.1 + idx * 0.26}s`, animationDelay: `${idx * 0.32}s` }"
                />
              </template>
            </g>
          </svg>

          <!-- Perfectly Circular Endpoint Anchor Nodes at Exact Hardware Column Centers -->
          <template v-for="hw in HARDWARE_STATIONS" :key="`hw-dot-${hw.id}`">
            <span
              class="pointer-events-none absolute -top-1 w-2 h-2 rounded-full -translate-x-1/2 border border-[#EAF2FC] transition-all duration-200"
              :style="{
                left: `${hw.x / 10}%`,
                backgroundColor: isHardwareHighlighted(hw.id) ? '#2678C5' : '#CBD5E1',
              }"
              aria-hidden="true"
            />
            <span
              class="pointer-events-none absolute -bottom-1 w-2 h-2 rounded-full -translate-x-1/2 border border-white transition-all duration-200"
              :style="{
                left: `${hw.x / 10}%`,
                backgroundColor: isHardwareHighlighted(hw.id) ? '#2678C5' : '#CBD5E1',
              }"
              aria-hidden="true"
            />
          </template>
        </div>

        <!-- LAYER 5: 3 Equal-Width Pure White Plant Hardware Columns (Exact Centers at x = 166.6, 500, 833.3) -->
        <div class="mt-4 lg:mt-0 grid grid-cols-1 md:grid-cols-3 gap-4 lg:gap-0">
          <div
            v-for="hw in HARDWARE_STATIONS"
            :key="hw.id"
            class="lg:px-2 flex"
          >
            <div
              class="w-full rounded-xl bg-white px-5 py-4 transition-all duration-200"
              :class="
                isHardwareHighlighted(hw.id) && (hoveredId || mode === 'standalone')
                  ? 'border border-[#2678C5] shadow-[0_10px_26px_-10px_rgba(38,120,197,0.22)]'
                  : isHardwareHighlighted(hw.id)
                    ? 'border border-[#DCE4EE] shadow-[0_8px_24px_-10px_rgba(15,23,42,0.08)]'
                    : 'border border-[#E2E8F0] opacity-45'
              "
            >
              <div class="flex items-start gap-3.5">
                <span class="w-9 h-9 rounded-xl bg-[#EBF4FC] border border-[#2678C5]/20 text-[#2678C5] flex items-center justify-center shrink-0 mt-0.5" aria-hidden="true">
                  <TechIcon :name="hw.icon" size-class="w-4 h-4" />
                </span>
                <div class="min-w-0">
                  <p class="font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
                    {{ hw.index }} · Plant Hardware Layer
                  </p>
                  <p class="mt-1 font-display text-base font-bold text-[#0F172A]">
                    {{ hw.label }}
                  </p>
                  <p class="mt-1 font-mono text-[11px] text-[#64748B]">
                    {{ hw.protocols }}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Clean Light Architecture Caption Strip -->
    <div class="rounded-xl border border-[#DCE4EE] bg-white px-5 py-4 flex flex-wrap items-center justify-between gap-3 text-xs sm:text-sm shadow-[0_8px_24px_-10px_rgba(15,23,42,0.06)]">
      <div class="flex items-center gap-2.5 text-[#334155]">
        <span
          class="w-2 h-2 rounded-[2px] shrink-0"
          :style="{ backgroundColor: activeModule ? activeModule.accent : '#2678C5' }"
          aria-hidden="true"
        />
        <span v-if="activeModule">
          <strong class="font-display text-[#0F172A]">{{ activeModule.name }}:</strong>
          {{ mode === 'integrated' ? activeModule.integratedNote : activeModule.standaloneNote }}
        </span>
        <span v-else-if="mode === 'integrated'">
          <strong class="font-display text-[#2678C5]">Integrated Mode:</strong>
          Local connections link production monitoring, camera inspection, the plant assistant, XR, and robotics.
        </span>
        <span v-else>
          <strong class="font-display text-[#2678C5]">Standalone Mode:</strong>
          Each platform can work on its own. Connect others as the plant’s needs grow.
        </span>
      </div>

      <div class="flex items-center gap-3 shrink-0">
        <button
          v-if="mode === 'standalone' && activeModule"
          type="button"
          class="font-mono text-[11px] font-semibold uppercase tracking-wider text-[#2678C5] hover:text-[#0F172A] transition-colors"
          @click="scrollToModule(activeModule.id)"
        >
          Open {{ activeModule.name }} →
        </button>
        <span class="font-mono text-[11px] uppercase tracking-wider text-[#64748B]">
          {{ mode === 'standalone' ? 'Click any module to isolate' : 'Hover to trace paths · Click any module to jump' }}
        </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
@keyframes archPulseDown {
  0% {
    stroke-dashoffset: 84;
  }
  100% {
    stroke-dashoffset: 0;
  }
}

@keyframes archPulseUp {
  0% {
    stroke-dashoffset: 0;
  }
  100% {
    stroke-dashoffset: 76;
  }
}

@keyframes archBusLtr {
  0% {
    transform: translateX(-140%);
  }
  100% {
    transform: translateX(1100%);
  }
}

@keyframes archBusRtl {
  0% {
    transform: translateX(1150%);
  }
  100% {
    transform: translateX(-140%);
  }
}

.arch-pulse-down {
  animation-name: archPulseDown;
  animation-timing-function: linear;
  animation-iteration-count: infinite;
}

.arch-pulse-up {
  animation-name: archPulseUp;
  animation-timing-function: linear;
  animation-iteration-count: infinite;
}

.arch-bus-pulse-ltr {
  animation: archBusLtr 3.8s linear infinite;
}

.arch-bus-pulse-rtl {
  animation: archBusRtl 4.6s linear infinite;
}

@media (prefers-reduced-motion: reduce) {
  .arch-pulse-down,
  .arch-pulse-up,
  .arch-bus-pulse-ltr,
  .arch-bus-pulse-rtl {
    animation: none;
  }
}
</style>
