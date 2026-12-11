<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';

type ArchitectureMode = 'integrated' | 'standalone';
type PillarKey = 'i-tips' | 'i-vision' | 'i-assist' | 'physical-ai' | 'xr';
type SatelliteKey = 'i-tips' | 'i-vision' | 'physical-ai' | 'xr';
type ShopKey = 'shop-plc' | 'shop-gpu' | 'shop-conv';
type SelectedTarget = 'all' | PillarKey;

interface PillarSpec {
  id: PillarKey;
  name: string;
  role: string;
  tagline: string;
  accent: string;
  accentSoft: string;
  protocolBadge: string;
  mcpRouteLabel: string;
  mcpCommand: string;
  mcpResponse: string;
  latencyLabel: string;
  shopSources: ShopKey[];
  standaloneScope: string;
  standaloneHardware: string;
  standaloneLoopTop: string;
  standaloneLoopBottom: string;
  standaloneMetric: string;
}

interface ShopHardwareSpec {
  id: ShopKey;
  title: string;
  subtitle: string;
  protocols: string;
  accent: string;
  connectedPillars: PillarKey[];
}

const PILLAR_SPECS: Record<PillarKey, PillarSpec> = {
  'i-tips': {
    id: 'i-tips',
    name: 'i-TIPS',
    role: 'Industrial IoT & SCADA',
    tagline: 'Direct multi-PLC telemetry, SCADA HMI, EMS & PMS.',
    accent: '#2678C5',
    accentSoft: 'rgba(38, 120, 197, 0.18)',
    protocolBadge: 'SCADA Telemetry',
    mcpRouteLabel: 'i-Assist ↔ i-TIPS',
    mcpCommand: 'Check Booth 2 OEE, Oven Z2 & Shift PMS output',
    mcpResponse: 'OEE 94.2% · Oven Z2 165.0°C · 472/500 Units · 0 Faults',
    latencyLabel: '18 ms Local',
    shopSources: ['shop-plc', 'shop-gpu'],
    standaloneScope: 'Direct PLC polling, SCADA HMI, EMS & PMS dashboards.',
    standaloneHardware: 'Plant PLCs & Field Sensors',
    standaloneLoopTop: 'SCADA / EMS / PMS',
    standaloneLoopBottom: 'Siemens · Mitsubishi · AB',
    standaloneMetric: '15 ms PLC Scan',
  },
  'i-vision': {
    id: 'i-vision',
    name: 'i-Vision',
    role: 'No-Code Visual AI',
    tagline: 'Multi-camera surface inspection & live pass/fail IO.',
    accent: '#7C3AED',
    accentSoft: 'rgba(124, 58, 237, 0.18)',
    protocolBadge: 'Defect Alerts',
    mcpRouteLabel: 'i-Assist ↔ i-Vision',
    mcpCommand: 'Query Line 2 surface anomalies & Cam-04 confidence',
    mcpResponse: '2 Micro-Pinholes Flagged · Cam-04 · 99.4% Conf. · Divert Active',
    latencyLabel: '14 ms Local',
    shopSources: ['shop-gpu', 'shop-conv'],
    standaloneScope: 'Dedicated multi-camera defect inspection & pass/fail IO.',
    standaloneHardware: 'Industrial Cameras & Edge GPU',
    standaloneLoopTop: 'No-Code Vision Engine',
    standaloneLoopBottom: 'GigE Cameras · Local GPU',
    standaloneMetric: '120 FPS Inference',
  },
  'i-assist': {
    id: 'i-assist',
    name: 'i-Assist',
    role: 'On-Premise MCP Host',
    tagline: 'Air-gapped multilingual LLM orchestrating every station.',
    accent: '#0D9488',
    accentSoft: 'rgba(13, 148, 136, 0.2)',
    protocolBadge: 'MCP Core Host',
    mcpRouteLabel: 'i-Assist · Unified MCP Bus',
    mcpCommand: 'Orchestrate cross-plant SCADA, Vision, XR & Robotics tools',
    mcpResponse: '4 MCP Servers Online · 0 Cloud Egress · EN / HI / JA Ready',
    latencyLabel: '18 ms Avg',
    shopSources: ['shop-plc', 'shop-gpu', 'shop-conv'],
    standaloneScope: 'Air-gapped multilingual SOP manuals & voice chat locally.',
    standaloneHardware: 'Local Edge-AI Workstation',
    standaloneLoopTop: 'Local LLM & Voice Engine',
    standaloneLoopBottom: 'On-Prem GPU · SOP Index',
    standaloneMetric: '0 Cloud · EN / HI / JA',
  },
  'physical-ai': {
    id: 'physical-ai',
    name: 'Physical AI',
    role: 'Robotic Motion Control',
    tagline: '6-axis conveyor tracking & closed-loop pose sync.',
    accent: '#F59E0B',
    accentSoft: 'rgba(245, 158, 11, 0.18)',
    protocolBadge: 'Pose Commands',
    mcpRouteLabel: 'i-Assist ↔ Physical AI',
    mcpCommand: 'Sync Paint Line 01 conveyor pick-and-place offset',
    mcpResponse: 'Pose Delta ±0.3 mm Synced · 1 kHz Servo Loop Nominal',
    latencyLabel: '1 ms Servo / 16 ms MCP',
    shopSources: ['shop-plc', 'shop-conv'],
    standaloneScope: 'Autonomous 6-axis kinematics & conveyor motion sync.',
    standaloneHardware: 'Robot Controllers & Servos',
    standaloneLoopTop: 'Edge Kinematics Core',
    standaloneLoopBottom: '6-Axis Servos · Encoders',
    standaloneMetric: '±0.3 mm · 1 kHz Loop',
  },
  xr: {
    id: 'xr',
    name: 'XR',
    role: 'Spatial Plant Twin',
    tagline: '1:1 CAD plant walkthroughs, guided maintenance & LOTO.',
    accent: '#06B6D4',
    accentSoft: 'rgba(6, 182, 212, 0.18)',
    protocolBadge: 'Spatial Sync',
    mcpRouteLabel: 'i-Assist ↔ XR',
    mcpCommand: 'Stream live Booth A1 telemetry into 1:1 Quest spatial twin',
    mcpResponse: 'Booth A1 CAD Twin Synced · 90 FPS · LOTO Checklist Armed',
    latencyLabel: '12 ms LAN Sync',
    shopSources: ['shop-gpu', 'shop-conv'],
    standaloneScope: 'Offline 1:1 CAD walkthroughs & LOTO safety rehearsal.',
    standaloneHardware: 'Standalone VR Headsets',
    standaloneLoopTop: 'Spatial Twin Runtime',
    standaloneLoopBottom: 'Meta Quest · Local CAD',
    standaloneMetric: '90 FPS Offline Twin',
  },
};

const STANDALONE_ORDER: PillarKey[] = ['i-tips', 'i-vision', 'i-assist', 'xr', 'physical-ai'];
const SATELLITE_ORDER: SatelliteKey[] = ['i-tips', 'i-vision', 'physical-ai', 'xr'];

const SHOP_HARDWARE: ShopHardwareSpec[] = [
  {
    id: 'shop-plc',
    title: 'PLCs · Siemens / Mitsubishi / Allen-Bradley',
    subtitle: 'Field Control & I/O Layer',
    protocols: 'OPC-UA · MC-TCP · EtherNet/IP',
    accent: '#2678C5',
    connectedPillars: ['i-tips', 'physical-ai', 'i-assist'],
  },
  {
    id: 'shop-gpu',
    title: 'On-Prem Edge GPUs',
    subtitle: 'Air-Gapped Compute Rack',
    protocols: 'Local LLM · TensorRT · 0 Cloud',
    accent: '#0D9488',
    connectedPillars: ['i-assist', 'i-tips', 'i-vision', 'xr'],
  },
  {
    id: 'shop-conv',
    title: 'Conveyors & Sensors',
    subtitle: 'Shop-Floor Actuation & Vision Triggers',
    protocols: '1 kHz Encoders · Pass/Fail IO',
    accent: '#F59E0B',
    connectedPillars: ['physical-ai', 'i-vision', 'xr', 'i-assist'],
  },
];

const mode = ref<ArchitectureMode>('integrated');
const selectedTarget = ref<SelectedTarget>('all');
const selectedStandalone = ref<PillarKey>('i-tips');
const reducedMotion = ref(false);

let reducedMotionMql: MediaQueryList | null = null;
const syncReducedMotion = () => {
  reducedMotion.value = Boolean(reducedMotionMql?.matches);
};

onMounted(() => {
  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
    reducedMotionMql = window.matchMedia('(prefers-reduced-motion: reduce)');
    syncReducedMotion();
    reducedMotionMql.addEventListener?.('change', syncReducedMotion);
  }
});

onUnmounted(() => {
  reducedMotionMql?.removeEventListener?.('change', syncReducedMotion);
  reducedMotionMql = null;
});

function setMode(next: ArchitectureMode) {
  mode.value = next;
}

function toggleInspectNode(node: PillarKey) {
  selectedTarget.value = selectedTarget.value === node ? 'all' : node;
}

function selectTarget(target: SelectedTarget) {
  selectedTarget.value = target;
}

function isPillarActive(id: PillarKey): boolean {
  if (selectedTarget.value === 'all') return true;
  if (selectedTarget.value === 'i-assist') return true;
  if (id === 'i-assist') return true;
  return selectedTarget.value === id;
}

function isPillarFocused(id: PillarKey): boolean {
  return selectedTarget.value === id;
}

function isConduitActive(sat: SatelliteKey): boolean {
  if (selectedTarget.value === 'all' || selectedTarget.value === 'i-assist') return true;
  return selectedTarget.value === sat;
}

function isShopActive(shop: ShopKey): boolean {
  if (selectedTarget.value === 'all' || selectedTarget.value === 'i-assist') return true;
  return PILLAR_SPECS[selectedTarget.value].shopSources.includes(shop);
}

function isRiserActive(pillar: PillarKey): boolean {
  if (selectedTarget.value === 'all' || selectedTarget.value === 'i-assist') return true;
  return selectedTarget.value === pillar;
}

const activeInspectionSpec = computed<PillarSpec>(() => {
  if (selectedTarget.value === 'all') {
    return PILLAR_SPECS['i-assist'];
  }
  return PILLAR_SPECS[selectedTarget.value];
});

const activeShopLabels = computed<string[]>(() => {
  const keys = activeInspectionSpec.value.shopSources;
  return SHOP_HARDWARE.filter((s) => keys.includes(s.id)).map((s) => s.title.split('·')[0].trim());
});

const activeStandaloneSpec = computed<PillarSpec>(() => PILLAR_SPECS[selectedStandalone.value]);

const packetDur = (sat: SatelliteKey): string => {
  return selectedTarget.value === sat ? '1.65s' : '2.7s';
};
</script>

<template>
  <section
    id="architecture"
    data-unified-section="true"
    class="scroll-mt-20 relative z-[35] bg-[#F8FAFC] border-t border-slate-200 py-12 md:py-24 text-[#0F172A] overflow-x-clip"
    aria-label="Modular Architecture — MCP Host Mode and Standalone Deployment Blueprint"
  >
    <div class="taikisha-container space-y-6 md:space-y-8">
      <!-- Executive Section Header + Clean Mode Switcher -->
      <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-5">
        <div data-anim="heading" class="space-y-2.5 max-w-2xl">
          <p class="font-sans text-xs sm:text-sm font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
            MODULAR ARCHITECTURE
          </p>
          <h2 class="font-display text-fluid-h2 font-bold tracking-[-0.03em] leading-[1.08] text-[#0F172A]">
            Standalone Power. Integrated Intelligence.
          </h2>
          <p data-anim="desc" class="text-sm sm:text-base lg:text-lg leading-[1.6] text-[#475569]">
            Start with any individual on-premise system, or unify every factory pillar through
            <strong class="font-semibold text-[#0F172A]">i-Assist</strong> as your local MCP Host.
          </p>
        </div>

        <!-- Clean Top-Bar Mode Toggle: MCP Host Mode vs Standalone Mode -->
        <div
          class="inline-flex self-start lg:self-end items-center rounded-xl bg-white border border-slate-200 p-1 shadow-xs"
          role="tablist"
          aria-label="Deployment architecture mode"
        >
          <button
            type="button"
            role="tab"
            :aria-selected="mode === 'integrated'"
            class="min-h-[44px] px-3.5 sm:px-4.5 py-2 rounded-lg text-xs sm:text-sm font-semibold transition-all duration-200 cursor-pointer flex items-center gap-2"
            :class="
              mode === 'integrated'
                ? 'bg-[#0B1220] text-white shadow-sm'
                : 'text-[#475569] hover:text-[#0F172A]'
            "
            @click="setMode('integrated')"
          >
            <span
              class="w-2 h-2 rounded-full transition-colors"
              :class="mode === 'integrated' ? 'bg-[#2DD4BF]' : 'bg-slate-300'"
              aria-hidden="true"
            />
            MCP Host Mode
          </button>
          <button
            type="button"
            role="tab"
            :aria-selected="mode === 'standalone'"
            class="min-h-[44px] px-3.5 sm:px-4.5 py-2 rounded-lg text-xs sm:text-sm font-semibold transition-all duration-200 cursor-pointer flex items-center gap-2"
            :class="
              mode === 'standalone'
                ? 'bg-[#2678C5] text-white shadow-sm'
                : 'text-[#475569] hover:text-[#0F172A]'
            "
            @click="setMode('standalone')"
          >
            <span
              class="w-2 h-2 rounded-full transition-colors"
              :class="mode === 'standalone' ? 'bg-white' : 'bg-slate-300'"
              aria-hidden="true"
            />
            Standalone Mode
          </button>
        </div>
      </div>

      <!-- 2.5D Interactive Enterprise Architecture Studio Surface -->
      <div
        data-anim="stage"
        class="arch-blueprint-shell relative w-full rounded-3xl bg-[#0B1220] border border-slate-800/90 shadow-[0_28px_72px_-28px_rgba(11,18,32,0.55)] overflow-hidden text-white"
      >
        <!-- Subtle Precision Blueprint Gridlines & Radial Studio Glow -->
        <div class="arch-grid-bg pointer-events-none absolute inset-0" aria-hidden="true" />
        <div
          class="pointer-events-none absolute inset-0 transition-opacity duration-500"
          :style="{
            background:
              mode === 'integrated'
                ? 'radial-gradient(circle at 50% 38%, rgba(13,148,136,0.16) 0%, rgba(38,120,197,0.08) 36%, rgba(11,18,32,0) 70%)'
                : 'radial-gradient(circle at 50% 20%, rgba(38,120,197,0.13) 0%, rgba(11,18,32,0) 65%)',
          }"
          aria-hidden="true"
        />

        <!-- Top Blueprint Telemetry Chrome Bar -->
        <div
          class="relative z-10 flex flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-3 border-b border-white/[0.08] bg-[#0F172A]/75 backdrop-blur-md"
        >
          <div class="flex items-center gap-2.5">
            <span
              class="w-2 h-2 rounded-full"
              :class="mode === 'integrated' ? 'bg-[#2DD4BF] shadow-[0_0_10px_#2DD4BF]' : 'bg-[#38BDF8] shadow-[0_0_10px_#38BDF8]'"
              aria-hidden="true"
            />
            <span class="font-mono text-[11px] sm:text-xs font-semibold uppercase tracking-[0.12em] text-slate-200">
              {{ mode === 'integrated' ? 'MCP Host Topology · Hub-and-Spoke Plant Bus' : 'Standalone Topology · 5 Independent Edge Islands' }}
            </span>
          </div>

          <div class="flex items-center gap-2 text-[11px] font-mono text-slate-300">
            <span class="rounded-full bg-white/[0.06] border border-white/10 px-2.5 py-0.5 text-emerald-300 font-semibold">
              100% On-Premise
            </span>
            <span class="hidden sm:inline-block rounded-full bg-white/[0.06] border border-white/10 px-2.5 py-0.5 text-slate-300">
              {{ mode === 'integrated' ? 'Click any module to isolate pathways' : 'Zero mandatory bundling' }}
            </span>
          </div>
        </div>

        <!-- MAIN STAGE VIEWPORT (Smooth Transition Between MCP Host Mode & Standalone Mode) -->
        <div class="relative z-10 p-4 sm:p-6 lg:p-7">
          <Transition name="arch-mode-fade" mode="out-in">
            <!-- ============================================================ -->
            <!-- MODE 1: MCP HOST MODE (Hub-and-Spoke + Shop-Floor Infra Bus) -->
            <!-- ============================================================ -->
            <div v-if="mode === 'integrated'" key="integrated" class="space-y-4">
              <!-- DESKTOP & TABLET LANDSCAPE (lg+): Precision 1200x580 Coordinate-Locked 2.5D Blueprint -->
              <div class="hidden lg:block relative w-full max-w-[1440px] mx-auto aspect-[1200/580] select-none">
                <!-- Precision SVG Schematic Routing Layer (Zero Line Crossings!) -->
                <svg
                  class="absolute inset-0 w-full h-full pointer-events-none"
                  viewBox="0 0 1200 580"
                  fill="none"
                  aria-hidden="true"
                >
                  <defs>
                    <filter id="arch-glow-soft" x="-25%" y="-25%" width="150%" height="150%">
                      <feGaussianBlur stdDeviation="2.6" result="blur" />
                      <feMerge>
                        <feMergeNode in="blur" />
                        <feMergeNode in="SourceGraphic" />
                      </feMerge>
                    </filter>
                    <linearGradient id="grad-tips" x1="342" y1="124" x2="466" y2="124" gradientUnits="userSpaceOnUse">
                      <stop offset="0%" stop-color="#2678C5" />
                      <stop offset="100%" stop-color="#0D9488" />
                    </linearGradient>
                    <linearGradient id="grad-vision" x1="734" y1="124" x2="858" y2="124" gradientUnits="userSpaceOnUse">
                      <stop offset="0%" stop-color="#0D9488" />
                      <stop offset="100%" stop-color="#7C3AED" />
                    </linearGradient>
                    <linearGradient id="grad-phys" x1="342" y1="272" x2="466" y2="272" gradientUnits="userSpaceOnUse">
                      <stop offset="0%" stop-color="#F59E0B" />
                      <stop offset="100%" stop-color="#0D9488" />
                    </linearGradient>
                    <linearGradient id="grad-xr" x1="734" y1="272" x2="858" y2="272" gradientUnits="userSpaceOnUse">
                      <stop offset="0%" stop-color="#0D9488" />
                      <stop offset="100%" stop-color="#06B6D4" />
                    </linearGradient>
                  </defs>

                  <!-- ==================== 1. SHOP-FLOOR INFRASTRUCTURE BUS ==================== -->
                  <!-- Horizontal OT Shop-Floor Backplane Rail -->
                  <line
                    x1="204"
                    y1="424"
                    x2="996"
                    y2="424"
                    stroke="#334155"
                    stroke-width="2"
                    stroke-dasharray="5 5"
                  />

                  <!-- Riser 1: PLCs (204,462) -> Outer Left Spine (20,424 -> 20,92) -> i-TIPS Left Port (58,92) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isRiserActive('i-tips') ? 1 : 0.16 }"
                  >
                    <path
                      id="ot-path-tips"
                      d="M 204 462 L 204 424 L 28 424 Q 20 424 20 416 L 20 100 Q 20 92 28 92 L 58 92"
                      stroke="#2678C5"
                      :stroke-width="isPillarFocused('i-tips') ? 2.8 : 1.9"
                      stroke-linecap="round"
                      stroke-linejoin="round"
                    />
                    <circle v-if="!reducedMotion" r="3.4" fill="#60A5FA" filter="url(#arch-glow-soft)">
                      <animateMotion dur="3.1s" repeatCount="indefinite">
                        <mpath href="#ot-path-tips" />
                      </animateMotion>
                    </circle>
                    <circle cx="58" cy="92" r="4.2" fill="#0B1220" stroke="#60A5FA" stroke-width="2" />
                  </g>

                  <!-- Riser 2: PLCs (204,462) -> Physical AI Bottom Port (204,372) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isRiserActive('physical-ai') ? 1 : 0.16 }"
                  >
                    <path
                      id="ot-path-phys"
                      d="M 204 462 L 204 372"
                      stroke="#F59E0B"
                      :stroke-width="isPillarFocused('physical-ai') ? 2.8 : 1.9"
                      stroke-linecap="round"
                    />
                    <circle v-if="!reducedMotion" r="3.4" fill="#FBBF24" filter="url(#arch-glow-soft)">
                      <animateMotion dur="1.9s" repeatCount="indefinite">
                        <mpath href="#ot-path-phys" />
                      </animateMotion>
                    </circle>
                    <circle cx="204" cy="372" r="4.2" fill="#0B1220" stroke="#FBBF24" stroke-width="2" />
                  </g>

                  <!-- Riser 3: On-Prem Edge GPUs (600,462) -> i-Assist MCP Host Bottom Port (600,320) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isShopActive('shop-gpu') ? 1 : 0.2 }"
                  >
                    <path
                      id="ot-path-gpu"
                      d="M 600 462 L 600 320"
                      stroke="#0D9488"
                      :stroke-width="selectedTarget === 'i-assist' || selectedTarget === 'all' ? 2.8 : 2.1"
                      stroke-linecap="round"
                    />
                    <circle v-if="!reducedMotion" r="3.8" fill="#2DD4BF" filter="url(#arch-glow-soft)">
                      <animateMotion dur="2.0s" repeatCount="indefinite">
                        <mpath href="#ot-path-gpu" />
                      </animateMotion>
                    </circle>
                    <circle cx="600" cy="320" r="4.5" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
                  </g>

                  <!-- Riser 4: Conveyors & Sensors (996,462) -> XR Bottom Port (996,372) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isRiserActive('xr') ? 1 : 0.16 }"
                  >
                    <path
                      id="ot-path-xr"
                      d="M 996 462 L 996 372"
                      stroke="#06B6D4"
                      :stroke-width="isPillarFocused('xr') ? 2.8 : 1.9"
                      stroke-linecap="round"
                    />
                    <circle v-if="!reducedMotion" r="3.4" fill="#22D3EE" filter="url(#arch-glow-soft)">
                      <animateMotion dur="2.1s" repeatCount="indefinite">
                        <mpath href="#ot-path-xr" />
                      </animateMotion>
                    </circle>
                    <circle cx="996" cy="372" r="4.2" fill="#0B1220" stroke="#22D3EE" stroke-width="2" />
                  </g>

                  <!-- Riser 5: Conveyors & Sensors (996,462) -> Outer Right Spine (1180,424 -> 1180,92) -> i-Vision Right Port (1142,92) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isRiserActive('i-vision') ? 1 : 0.16 }"
                  >
                    <path
                      id="ot-path-vision"
                      d="M 996 462 L 996 424 L 1172 424 Q 1180 424 1180 416 L 1180 100 Q 1180 92 1172 92 L 1142 92"
                      stroke="#7C3AED"
                      :stroke-width="isPillarFocused('i-vision') ? 2.8 : 1.9"
                      stroke-linecap="round"
                      stroke-linejoin="round"
                    />
                    <circle v-if="!reducedMotion" r="3.4" fill="#A78BFA" filter="url(#arch-glow-soft)">
                      <animateMotion dur="3.0s" repeatCount="indefinite">
                        <mpath href="#ot-path-vision" />
                      </animateMotion>
                    </circle>
                    <circle cx="1142" cy="92" r="4.2" fill="#0B1220" stroke="#A78BFA" stroke-width="2" />
                  </g>

                  <!-- Clean OT Bus Junction Nodes & Source Port Pins -->
                  <circle cx="204" cy="424" r="4.2" fill="#0F172A" stroke="#60A5FA" stroke-width="2" />
                  <circle cx="600" cy="424" r="4.5" fill="#0F172A" stroke="#2DD4BF" stroke-width="2" />
                  <circle cx="996" cy="424" r="4.2" fill="#0F172A" stroke="#FBBF24" stroke-width="2" />
                  <circle cx="204" cy="462" r="4" fill="#0B1220" stroke="#60A5FA" stroke-width="2" />
                  <circle cx="600" cy="462" r="4" fill="#0B1220" stroke="#2DD4BF" stroke-width="2" />
                  <circle cx="996" cy="462" r="4" fill="#0B1220" stroke="#FBBF24" stroke-width="2" />

                  <!-- ==================== 2. MCP HUB-AND-SPOKE CONDUITS ==================== -->
                  <!-- Conduit A: i-TIPS (342,124) <-> i-Assist (466,124) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isConduitActive('i-tips') ? 1 : 0.14 }"
                  >
                    <path
                      id="mcp-path-tips-in"
                      d="M 342 121 L 466 121"
                      stroke="url(#grad-tips)"
                      :stroke-width="isPillarFocused('i-tips') ? 3.2 : 2.2"
                      stroke-linecap="round"
                    />
                    <path
                      id="mcp-path-tips-out"
                      d="M 466 129 L 342 129"
                      stroke="#2DD4BF"
                      stroke-opacity="0.55"
                      stroke-width="1.4"
                      stroke-dasharray="4 4"
                      stroke-linecap="round"
                    />
                    <circle v-if="!reducedMotion" r="4" fill="#60A5FA" filter="url(#arch-glow-soft)">
                      <animateMotion :dur="packetDur('i-tips')" repeatCount="indefinite">
                        <mpath href="#mcp-path-tips-in" />
                      </animateMotion>
                    </circle>
                    <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" filter="url(#arch-glow-soft)">
                      <animateMotion :dur="packetDur('i-tips')" begin="0.8s" repeatCount="indefinite">
                        <mpath href="#mcp-path-tips-out" />
                      </animateMotion>
                    </circle>
                    <circle cx="342" cy="124" r="4.8" fill="#0B1220" stroke="#38BDF8" stroke-width="2.2" />
                    <circle cx="466" cy="124" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
                  </g>

                  <!-- Conduit B: i-Vision (858,124) <-> i-Assist (734,124) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isConduitActive('i-vision') ? 1 : 0.14 }"
                  >
                    <path
                      id="mcp-path-vision-in"
                      d="M 858 121 L 734 121"
                      stroke="url(#grad-vision)"
                      :stroke-width="isPillarFocused('i-vision') ? 3.2 : 2.2"
                      stroke-linecap="round"
                    />
                    <path
                      id="mcp-path-vision-out"
                      d="M 734 129 L 858 129"
                      stroke="#2DD4BF"
                      stroke-opacity="0.55"
                      stroke-width="1.4"
                      stroke-dasharray="4 4"
                      stroke-linecap="round"
                    />
                    <circle v-if="!reducedMotion" r="4" fill="#A78BFA" filter="url(#arch-glow-soft)">
                      <animateMotion :dur="packetDur('i-vision')" repeatCount="indefinite">
                        <mpath href="#mcp-path-vision-in" />
                      </animateMotion>
                    </circle>
                    <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" filter="url(#arch-glow-soft)">
                      <animateMotion :dur="packetDur('i-vision')" begin="0.9s" repeatCount="indefinite">
                        <mpath href="#mcp-path-vision-out" />
                      </animateMotion>
                    </circle>
                    <circle cx="858" cy="124" r="4.8" fill="#0B1220" stroke="#A78BFA" stroke-width="2.2" />
                    <circle cx="734" cy="124" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
                  </g>

                  <!-- Conduit C: Physical AI (342,272) <-> i-Assist (466,272) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isConduitActive('physical-ai') ? 1 : 0.14 }"
                  >
                    <path
                      id="mcp-path-phys-out"
                      d="M 466 269 L 342 269"
                      stroke="url(#grad-phys)"
                      :stroke-width="isPillarFocused('physical-ai') ? 3.2 : 2.2"
                      stroke-linecap="round"
                    />
                    <path
                      id="mcp-path-phys-in"
                      d="M 342 277 L 466 277"
                      stroke="#FBBF24"
                      stroke-opacity="0.55"
                      stroke-width="1.4"
                      stroke-dasharray="4 4"
                      stroke-linecap="round"
                    />
                    <circle v-if="!reducedMotion" r="4" fill="#FBBF24" filter="url(#arch-glow-soft)">
                      <animateMotion :dur="packetDur('physical-ai')" repeatCount="indefinite">
                        <mpath href="#mcp-path-phys-out" />
                      </animateMotion>
                    </circle>
                    <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" filter="url(#arch-glow-soft)">
                      <animateMotion :dur="packetDur('physical-ai')" begin="0.7s" repeatCount="indefinite">
                        <mpath href="#mcp-path-phys-in" />
                      </animateMotion>
                    </circle>
                    <circle cx="342" cy="272" r="4.8" fill="#0B1220" stroke="#FBBF24" stroke-width="2.2" />
                    <circle cx="466" cy="272" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
                  </g>

                  <!-- Conduit D: XR (858,272) <-> i-Assist (734,272) -->
                  <g
                    class="transition-opacity duration-300"
                    :style="{ opacity: isConduitActive('xr') ? 1 : 0.14 }"
                  >
                    <path
                      id="mcp-path-xr-out"
                      d="M 734 269 L 858 269"
                      stroke="url(#grad-xr)"
                      :stroke-width="isPillarFocused('xr') ? 3.2 : 2.2"
                      stroke-linecap="round"
                    />
                    <path
                      id="mcp-path-xr-in"
                      d="M 858 277 L 734 277"
                      stroke="#22D3EE"
                      stroke-opacity="0.55"
                      stroke-width="1.4"
                      stroke-dasharray="4 4"
                      stroke-linecap="round"
                    />
                    <circle v-if="!reducedMotion" r="4" fill="#22D3EE" filter="url(#arch-glow-soft)">
                      <animateMotion :dur="packetDur('xr')" repeatCount="indefinite">
                        <mpath href="#mcp-path-xr-out" />
                      </animateMotion>
                    </circle>
                    <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" filter="url(#arch-glow-soft)">
                      <animateMotion :dur="packetDur('xr')" begin="0.85s" repeatCount="indefinite">
                        <mpath href="#mcp-path-xr-in" />
                      </animateMotion>
                    </circle>
                    <circle cx="858" cy="272" r="4.8" fill="#0B1220" stroke="#22D3EE" stroke-width="2.2" />
                    <circle cx="734" cy="272" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
                  </g>
                </svg>

                <!-- NON-OVERLAPPING PROTOCOL BADGES (Anchored Cleanly Above Each Horizontal Bus) -->
                <div
                  class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 transition-opacity duration-300"
                  style="left: 33.66%; top: 17.2%;"
                  :style="{ opacity: isConduitActive('i-tips') ? 1 : 0.2 }"
                >
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#0F1B30]/95 border border-[#2678C5]/50 px-2.5 py-0.5 text-[10px] font-mono font-semibold text-sky-200 shadow-md whitespace-nowrap">
                    <span class="w-1.5 h-1.5 rounded-full bg-[#38BDF8]" />
                    SCADA Telemetry
                  </span>
                </div>

                <div
                  class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 transition-opacity duration-300"
                  style="left: 66.33%; top: 17.2%;"
                  :style="{ opacity: isConduitActive('i-vision') ? 1 : 0.2 }"
                >
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#191332]/95 border border-[#7C3AED]/50 px-2.5 py-0.5 text-[10px] font-mono font-semibold text-violet-200 shadow-md whitespace-nowrap">
                    <span class="w-1.5 h-1.5 rounded-full bg-[#A78BFA]" />
                    Defect Alerts
                  </span>
                </div>

                <div
                  class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 transition-opacity duration-300"
                  style="left: 33.66%; top: 42.7%;"
                  :style="{ opacity: isConduitActive('physical-ai') ? 1 : 0.2 }"
                >
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#241A0B]/95 border border-[#F59E0B]/50 px-2.5 py-0.5 text-[10px] font-mono font-semibold text-amber-200 shadow-md whitespace-nowrap">
                    <span class="w-1.5 h-1.5 rounded-full bg-[#FBBF24]" />
                    Pose Commands
                  </span>
                </div>

                <div
                  class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 transition-opacity duration-300"
                  style="left: 66.33%; top: 42.7%;"
                  :style="{ opacity: isConduitActive('xr') ? 1 : 0.2 }"
                >
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#09212C]/95 border border-[#06B6D4]/50 px-2.5 py-0.5 text-[10px] font-mono font-semibold text-cyan-200 shadow-md whitespace-nowrap">
                    <span class="w-1.5 h-1.5 rounded-full bg-[#22D3EE]" />
                    Spatial Sync
                  </span>
                </div>

                <!-- SHOP-FLOOR BUS LABEL CHIPS (In Clear Open Channel Gaps Between Vertical Risers) -->
                <div
                  class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2"
                  style="left: 33.5%; top: 73.1%;"
                >
                  <span class="rounded-md bg-[#0B1220] border border-slate-700/80 px-2 py-0.5 text-[9.5px] font-mono uppercase tracking-[0.1em] text-slate-400 whitespace-nowrap">
                    OT Shop-Floor Bus
                  </span>
                </div>
                <div
                  class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2"
                  style="left: 66.5%; top: 73.1%;"
                >
                  <span class="rounded-md bg-[#0B1220] border border-slate-700/80 px-2 py-0.5 text-[9.5px] font-mono uppercase tracking-[0.1em] text-slate-400 whitespace-nowrap">
                    Air-Gapped Plant LAN
                  </span>
                </div>

                <!-- ==================== CENTER CORE: i-Assist · MCP Host ==================== -->
                <button
                  type="button"
                  class="arch-card arch-core-card absolute text-left rounded-2xl p-4 flex flex-col justify-between transition-all duration-300 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#2DD4BF]"
                  style="left: 38.83%; top: 12.76%; width: 22.33%; height: 42.41%;"
                  :aria-pressed="isPillarFocused('i-assist')"
                  :class="
                    isPillarFocused('i-assist')
                      ? 'ring-2 ring-[#2DD4BF] shadow-[0_0_40px_-8px_rgba(13,148,136,0.65)]'
                      : 'hover:border-[#2DD4BF]/60'
                  "
                  @click="toggleInspectNode('i-assist')"
                >
                  <!-- Subtle Concentric Pulse Rings Behind Core Emblem -->
                  <div class="pointer-events-none absolute inset-0 overflow-hidden rounded-2xl" aria-hidden="true">
                    <div
                      class="arch-pulse-ring absolute left-1/2 top-[38%] -translate-x-1/2 -translate-y-1/2 w-28 h-28 rounded-full border border-[#2DD4BF]/30"
                      :class="{ 'arch-pulse-paused': reducedMotion }"
                    />
                    <div
                      class="arch-pulse-ring arch-pulse-ring-delayed absolute left-1/2 top-[38%] -translate-x-1/2 -translate-y-1/2 w-40 h-40 rounded-full border border-[#38BDF8]/20"
                      :class="{ 'arch-pulse-paused': reducedMotion }"
                    />
                  </div>

                  <div class="relative z-10 flex items-center justify-between gap-2">
                    <span class="inline-flex items-center gap-1.5 rounded-full bg-[#0D9488]/20 border border-[#2DD4BF]/40 px-2 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider text-[#5EEAD4]">
                      <span class="w-1.5 h-1.5 rounded-full bg-[#2DD4BF]" />
                      MCP Host
                    </span>
                    <span class="font-mono text-[10px] text-slate-400">CORE HUB</span>
                  </div>

                  <!-- Luminous Core Emblem & Title -->
                  <div class="relative z-10 flex flex-col items-center text-center my-auto py-1">
                    <div class="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#0D9488]/30 via-[#0B1220] to-[#2678C5]/30 border border-[#2DD4BF]/45 shadow-[0_0_24px_-4px_rgba(45,212,191,0.45)] flex items-center justify-center mb-2">
                      <svg class="w-7 h-7" viewBox="0 0 48 48" fill="none" aria-hidden="true">
                        <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.4" />
                        <circle cx="24" cy="24" r="10" stroke="#38BDF8" stroke-opacity="0.45" stroke-width="1.5" stroke-dasharray="3 3" />
                        <line x1="15" y1="19" x2="24" y2="24" stroke="#5EEAD4" stroke-width="1.8" />
                        <line x1="33" y1="19" x2="24" y2="24" stroke="#5EEAD4" stroke-width="1.8" />
                        <line x1="15" y1="29" x2="24" y2="24" stroke="#38BDF8" stroke-width="1.8" />
                        <line x1="33" y1="29" x2="24" y2="24" stroke="#38BDF8" stroke-width="1.8" />
                        <circle cx="24" cy="24" r="4.5" fill="#2DD4BF" stroke="#FFFFFF" stroke-width="1.5" />
                      </svg>
                    </div>
                    <h3 class="font-display text-base xl:text-lg font-bold tracking-tight text-white leading-tight">
                      i-Assist · MCP Host
                    </h3>
                    <p class="mt-0.5 text-[11px] text-slate-300 leading-snug">
                      Unified Local AI Orchestrator
                    </p>
                  </div>

                  <!-- Crisp Protocol Badge -->
                  <div class="relative z-10 rounded-xl bg-[#0B1220]/90 border border-[#2DD4BF]/30 px-2.5 py-1.5 text-center">
                    <span class="block font-mono text-[10px] xl:text-[10.5px] font-semibold text-[#5EEAD4] tracking-tight">
                      Local LLM · MCP Protocol · 0 Cloud
                    </span>
                  </div>
                </button>

                <!-- ==================== TOP-LEFT: i-TIPS ==================== -->
                <button
                  type="button"
                  class="arch-card absolute text-left rounded-2xl p-2.5 xl:p-4 flex flex-col justify-between transition-all duration-300 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#38BDF8]"
                  style="left: 4.83%; top: 3.45%; width: 23.67%; height: 24.83%;"
                  :aria-pressed="isPillarFocused('i-tips')"
                  :style="{
                    opacity: isPillarActive('i-tips') ? 1 : 0.35,
                    borderColor: isPillarFocused('i-tips') ? '#38BDF8' : 'rgba(38,120,197,0.35)',
                    boxShadow: isPillarFocused('i-tips') ? '0 0 32px -8px rgba(38,120,197,0.65)' : undefined,
                  }"
                  @click="toggleInspectNode('i-tips')"
                >
                  <div class="flex items-start justify-between gap-2">
                    <div class="flex items-center gap-2.5">
                      <div class="w-9 h-9 rounded-xl bg-[#2678C5]/20 border border-[#2678C5]/45 flex items-center justify-center shrink-0">
                        <svg class="w-5 h-5 text-[#60A5FA]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <rect x="2.5" y="3.5" width="19" height="13" rx="2" />
                          <path d="M6 12.5l3-3 2.5 2 4.5-4.5 2 2" stroke-linecap="round" stroke-linejoin="round" />
                          <path d="M8 20.5h8M12 16.5v4" stroke-linecap="round" />
                        </svg>
                      </div>
                      <div>
                        <h3 class="font-display text-sm xl:text-base font-bold text-white leading-tight">i-TIPS</h3>
                        <p class="font-mono text-[10px] text-sky-300 font-semibold">Industrial IoT &amp; SCADA</p>
                      </div>
                    </div>
                    <span class="font-mono text-[9.5px] uppercase tracking-wider rounded-md bg-[#2678C5]/15 border border-[#2678C5]/35 px-1.5 py-0.5 text-sky-200">
                      MCP
                    </span>
                  </div>
                  <p class="text-[11px] xl:text-xs text-slate-300 leading-snug">
                    Multi-PLC SCADA HMI, EMS &amp; PMS production telemetry.
                  </p>
                  <div class="flex items-center justify-between text-[10px] font-mono text-slate-400 pt-1 border-t border-white/[0.06]">
                    <span>OPC-UA · EMS · PMS</span>
                    <span class="text-sky-300 font-semibold">15 ms scan</span>
                  </div>
                </button>

                <!-- ==================== TOP-RIGHT: i-Vision ==================== -->
                <button
                  type="button"
                  class="arch-card absolute text-left rounded-2xl p-2.5 xl:p-4 flex flex-col justify-between transition-all duration-300 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#A78BFA]"
                  style="left: 71.5%; top: 3.45%; width: 23.67%; height: 24.83%;"
                  :aria-pressed="isPillarFocused('i-vision')"
                  :style="{
                    opacity: isPillarActive('i-vision') ? 1 : 0.35,
                    borderColor: isPillarFocused('i-vision') ? '#A78BFA' : 'rgba(124,58,237,0.35)',
                    boxShadow: isPillarFocused('i-vision') ? '0 0 32px -8px rgba(124,58,237,0.65)' : undefined,
                  }"
                  @click="toggleInspectNode('i-vision')"
                >
                  <div class="flex items-start justify-between gap-2">
                    <div class="flex items-center gap-2.5">
                      <div class="w-9 h-9 rounded-xl bg-[#7C3AED]/20 border border-[#7C3AED]/45 flex items-center justify-center shrink-0">
                        <svg class="w-5 h-5 text-[#A78BFA]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12s-3.5 6.5-9.5 6.5S2.5 12 2.5 12z" />
                          <circle cx="12" cy="12" r="3" />
                          <path d="M4 5V3h2M20 5V3h-2M4 19v2h2M20 19v2h-2" stroke-linecap="round" />
                        </svg>
                      </div>
                      <div>
                        <h3 class="font-display text-sm xl:text-base font-bold text-white leading-tight">i-Vision</h3>
                        <p class="font-mono text-[10px] text-violet-300 font-semibold">No-Code Visual AI</p>
                      </div>
                    </div>
                    <span class="font-mono text-[9.5px] uppercase tracking-wider rounded-md bg-[#7C3AED]/15 border border-[#7C3AED]/35 px-1.5 py-0.5 text-violet-200">
                      MCP
                    </span>
                  </div>
                  <p class="text-[11px] xl:text-xs text-slate-300 leading-snug">
                    Multi-camera surface defect inspection &amp; real-time reject IO.
                  </p>
                  <div class="flex items-center justify-between text-[10px] font-mono text-slate-400 pt-1 border-t border-white/[0.06]">
                    <span>GigE Vision · TensorRT</span>
                    <span class="text-violet-300 font-semibold">120 FPS</span>
                  </div>
                </button>

                <!-- ==================== MID-LOWER LEFT: Physical AI ==================== -->
                <button
                  type="button"
                  class="arch-card absolute text-left rounded-2xl p-2.5 xl:p-4 flex flex-col justify-between transition-all duration-300 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#FBBF24]"
                  style="left: 4.83%; top: 39.31%; width: 23.67%; height: 24.83%;"
                  :aria-pressed="isPillarFocused('physical-ai')"
                  :style="{
                    opacity: isPillarActive('physical-ai') ? 1 : 0.35,
                    borderColor: isPillarFocused('physical-ai') ? '#FBBF24' : 'rgba(245,158,11,0.35)',
                    boxShadow: isPillarFocused('physical-ai') ? '0 0 32px -8px rgba(245,158,11,0.6)' : undefined,
                  }"
                  @click="toggleInspectNode('physical-ai')"
                >
                  <div class="flex items-start justify-between gap-2">
                    <div class="flex items-center gap-2.5">
                      <div class="w-9 h-9 rounded-xl bg-[#F59E0B]/20 border border-[#F59E0B]/45 flex items-center justify-center shrink-0">
                        <svg class="w-5 h-5 text-[#FBBF24]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <path d="M4 20h10M7 20v-4l4.5-6.5L17 11l2.5-3.5" stroke-linecap="round" stroke-linejoin="round" />
                          <circle cx="11.5" cy="9.5" r="1.75" />
                          <circle cx="17" cy="11" r="1.5" />
                          <path d="M18.5 5.5l2.5 2M21 5l-1.5 3.5" stroke-linecap="round" />
                        </svg>
                      </div>
                      <div>
                        <h3 class="font-display text-sm xl:text-base font-bold text-white leading-tight">Physical AI</h3>
                        <p class="font-mono text-[10px] text-amber-300 font-semibold">6-Axis Robotic Control</p>
                      </div>
                    </div>
                    <span class="font-mono text-[9.5px] uppercase tracking-wider rounded-md bg-[#F59E0B]/15 border border-[#F59E0B]/35 px-1.5 py-0.5 text-amber-200">
                      MCP
                    </span>
                  </div>
                  <p class="text-[11px] xl:text-xs text-slate-300 leading-snug">
                    Closed-loop conveyor tracking &amp; sub-millimeter edge kinematics.
                  </p>
                  <div class="flex items-center justify-between text-[10px] font-mono text-slate-400 pt-1 border-t border-white/[0.06]">
                    <span>6-Axis Servo Sync</span>
                    <span class="text-amber-300 font-semibold">±0.3 mm · 1 kHz</span>
                  </div>
                </button>

                <!-- ==================== MID-LOWER RIGHT: XR ==================== -->
                <button
                  type="button"
                  class="arch-card absolute text-left rounded-2xl p-2.5 xl:p-4 flex flex-col justify-between transition-all duration-300 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#22D3EE]"
                  style="left: 71.5%; top: 39.31%; width: 23.67%; height: 24.83%;"
                  :aria-pressed="isPillarFocused('xr')"
                  :style="{
                    opacity: isPillarActive('xr') ? 1 : 0.35,
                    borderColor: isPillarFocused('xr') ? '#22D3EE' : 'rgba(6,182,212,0.35)',
                    boxShadow: isPillarFocused('xr') ? '0 0 32px -8px rgba(6,182,212,0.6)' : undefined,
                  }"
                  @click="toggleInspectNode('xr')"
                >
                  <div class="flex items-start justify-between gap-2">
                    <div class="flex items-center gap-2.5">
                      <div class="w-9 h-9 rounded-xl bg-[#06B6D4]/20 border border-[#06B6D4]/45 flex items-center justify-center shrink-0">
                        <svg class="w-5 h-5 text-[#22D3EE]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <rect x="2.5" y="7" width="19" height="10" rx="3.5" />
                          <path d="M9.5 17l2.5-3 2.5 3" stroke-linecap="round" stroke-linejoin="round" />
                          <circle cx="8" cy="11.5" r="1.5" />
                          <circle cx="16" cy="11.5" r="1.5" />
                        </svg>
                      </div>
                      <div>
                        <h3 class="font-display text-sm xl:text-base font-bold text-white leading-tight">XR</h3>
                        <p class="font-mono text-[10px] text-cyan-300 font-semibold">Spatial Plant Twin</p>
                      </div>
                    </div>
                    <span class="font-mono text-[9.5px] uppercase tracking-wider rounded-md bg-[#06B6D4]/15 border border-[#06B6D4]/35 px-1.5 py-0.5 text-cyan-200">
                      MCP
                    </span>
                  </div>
                  <p class="text-[11px] xl:text-xs text-slate-300 leading-snug">
                    1:1 CAD booth walkthroughs, guided maintenance &amp; LOTO training.
                  </p>
                  <div class="flex items-center justify-between text-[10px] font-mono text-slate-400 pt-1 border-t border-white/[0.06]">
                    <span>Quest Twin · LOTO</span>
                    <span class="text-cyan-300 font-semibold">90 FPS LAN</span>
                  </div>
                </button>

                <!-- ==================== BOTTOM SHOP-FLOOR INFRASTRUCTURE BUS (3 Hardware Modules) ==================== -->
                <!-- Shop 1: PLCs -->
                <div
                  class="arch-hw-card absolute rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-300"
                  style="left: 1.67%; top: 79.65%; width: 30.67%; height: 17.24%;"
                  :style="{
                    opacity: isShopActive('shop-plc') ? 1 : 0.3,
                    borderColor: isShopActive('shop-plc') ? 'rgba(38,120,197,0.5)' : 'rgba(255,255,255,0.08)',
                  }"
                >
                  <div class="w-11 h-11 rounded-xl bg-[#2678C5]/15 border border-[#2678C5]/35 flex items-center justify-center shrink-0">
                    <!-- Clean Industrial PLC Rack Schematic Illustration -->
                    <svg class="w-6 h-6 text-[#60A5FA]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
                      <rect x="3" y="4" width="18" height="16" rx="2" />
                      <line x1="8" y1="4" x2="8" y2="20" />
                      <line x1="13" y1="4" x2="13" y2="20" />
                      <circle cx="5.5" cy="8" r="0.9" fill="currentColor" />
                      <circle cx="10.5" cy="8" r="0.9" fill="currentColor" />
                      <circle cx="16.5" cy="8" r="0.9" fill="currentColor" />
                      <path d="M15.5 13h3M15.5 16h3" stroke-linecap="round" />
                    </svg>
                  </div>
                  <div class="min-w-0">
                    <p class="font-display text-xs xl:text-[13px] font-bold text-white leading-tight truncate">
                      PLCs · Siemens / Mitsubishi / Allen-Bradley
                    </p>
                    <p class="mt-0.5 font-mono text-[10px] text-sky-300/90 truncate">
                      OPC-UA · MC-TCP · EtherNet/IP
                    </p>
                  </div>
                </div>

                <!-- Shop 2: On-Prem Edge GPUs -->
                <div
                  class="arch-hw-card absolute rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-300"
                  style="left: 34.67%; top: 79.65%; width: 30.67%; height: 17.24%;"
                  :style="{
                    opacity: isShopActive('shop-gpu') ? 1 : 0.3,
                    borderColor: isShopActive('shop-gpu') ? 'rgba(13,148,136,0.55)' : 'rgba(255,255,255,0.08)',
                  }"
                >
                  <div class="w-11 h-11 rounded-xl bg-[#0D9488]/15 border border-[#0D9488]/35 flex items-center justify-center shrink-0">
                    <!-- Clean Edge GPU Server Blade Schematic Illustration -->
                    <svg class="w-6 h-6 text-[#2DD4BF]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
                      <rect x="3" y="4" width="18" height="6.5" rx="1.5" />
                      <rect x="3" y="13.5" width="18" height="6.5" rx="1.5" />
                      <circle cx="7" cy="7.25" r="1" fill="currentColor" />
                      <circle cx="7" cy="16.75" r="1" fill="currentColor" />
                      <path d="M11 7.25h6M11 16.75h6" stroke-linecap="round" />
                    </svg>
                  </div>
                  <div class="min-w-0">
                    <p class="font-display text-xs xl:text-[13px] font-bold text-white leading-tight truncate">
                      On-Prem Edge GPUs
                    </p>
                    <p class="mt-0.5 font-mono text-[10px] text-teal-300/90 truncate">
                      Local LLM · TensorRT · Air-Gapped Rack
                    </p>
                  </div>
                </div>

                <!-- Shop 3: Conveyors & Sensors -->
                <div
                  class="arch-hw-card absolute rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-300"
                  style="left: 67.67%; top: 79.65%; width: 30.67%; height: 17.24%;"
                  :style="{
                    opacity: isShopActive('shop-conv') ? 1 : 0.3,
                    borderColor: isShopActive('shop-conv') ? 'rgba(245,158,11,0.5)' : 'rgba(255,255,255,0.08)',
                  }"
                >
                  <div class="w-11 h-11 rounded-xl bg-[#F59E0B]/15 border border-[#F59E0B]/35 flex items-center justify-center shrink-0">
                    <!-- Clean Conveyor & Optical Sensor Schematic Illustration -->
                    <svg class="w-6 h-6 text-[#FBBF24]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
                      <rect x="3" y="13" width="18" height="6" rx="3" />
                      <circle cx="7" cy="16" r="1.2" fill="currentColor" />
                      <circle cx="12" cy="16" r="1.2" fill="currentColor" />
                      <circle cx="17" cy="16" r="1.2" fill="currentColor" />
                      <rect x="8.5" y="5" width="7" height="5" rx="1" />
                      <path d="M12 10v3" stroke-linecap="round" />
                    </svg>
                  </div>
                  <div class="min-w-0">
                    <p class="font-display text-xs xl:text-[13px] font-bold text-white leading-tight truncate">
                      Conveyors &amp; Sensors
                    </p>
                    <p class="mt-0.5 font-mono text-[10px] text-amber-300/90 truncate">
                      1 kHz Encoders · GigE Triggers · Pass/Fail IO
                    </p>
                  </div>
                </div>
              </div>

              <!-- MOBILE & PORTRAIT TABLET (< lg): Crisp Stacked Hub-and-Spoke Architecture -->
              <div class="lg:hidden space-y-3.5">
                <!-- Center Core Hub Card -->
                <button
                  type="button"
                  class="arch-card arch-core-card w-full text-left rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 cursor-pointer"
                  :class="isPillarFocused('i-assist') ? 'ring-2 ring-[#2DD4BF]' : ''"
                  @click="toggleInspectNode('i-assist')"
                >
                  <div class="flex items-center gap-3">
                    <div class="w-11 h-11 rounded-xl bg-[#0D9488]/25 border border-[#2DD4BF]/50 flex items-center justify-center shrink-0">
                      <svg class="w-6 h-6" viewBox="0 0 48 48" fill="none" aria-hidden="true">
                        <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.6" />
                        <circle cx="24" cy="24" r="5" fill="#2DD4BF" stroke="#FFFFFF" stroke-width="1.5" />
                      </svg>
                    </div>
                    <div>
                      <div class="flex items-center gap-2">
                        <h3 class="font-display text-base font-bold text-white">i-Assist · MCP Host</h3>
                        <span class="rounded-full bg-[#0D9488]/20 border border-[#2DD4BF]/40 px-2 py-0.5 text-[10px] font-mono text-[#5EEAD4]">
                          CORE
                        </span>
                      </div>
                      <p class="text-xs text-slate-300">Unified On-Premise AI Orchestrator</p>
                    </div>
                  </div>
                  <span class="self-start sm:self-center rounded-lg bg-[#0B1220]/90 border border-[#2DD4BF]/30 px-2.5 py-1 font-mono text-[10px] font-semibold text-[#5EEAD4]">
                    Local LLM · MCP Protocol · 0 Cloud
                  </span>
                </button>

                <!-- Clean Vertical Bus Connector -->
                <div class="flex items-center justify-center gap-2 py-0.5 text-[10px] font-mono uppercase tracking-[0.12em] text-teal-300/80">
                  <span class="h-px flex-1 bg-gradient-to-r from-transparent via-[#2DD4BF]/40 to-transparent" />
                  <span>Bidirectional Local MCP Bus</span>
                  <span class="h-px flex-1 bg-gradient-to-r from-transparent via-[#2DD4BF]/40 to-transparent" />
                </div>

                <!-- 4 Connected Pillars Grid -->
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <button
                    v-for="satKey in SATELLITE_ORDER"
                    :key="satKey"
                    type="button"
                    class="arch-card text-left rounded-2xl p-3.5 space-y-2 transition-all duration-200 cursor-pointer"
                    :style="{
                      opacity: isPillarActive(satKey) ? 1 : 0.42,
                      borderColor: isPillarFocused(satKey) ? PILLAR_SPECS[satKey].accent : 'rgba(255,255,255,0.1)',
                    }"
                    @click="toggleInspectNode(satKey)"
                  >
                    <div class="flex items-center justify-between gap-2">
                      <div class="flex items-center gap-2">
                        <span
                          class="w-2.5 h-2.5 rounded-full shrink-0"
                          :style="{ backgroundColor: PILLAR_SPECS[satKey].accent }"
                        />
                        <span class="font-display text-sm font-bold text-white">{{ PILLAR_SPECS[satKey].name }}</span>
                      </div>
                      <span
                        class="rounded-full px-2 py-0.5 text-[10px] font-mono font-semibold border"
                        :style="{
                          backgroundColor: PILLAR_SPECS[satKey].accentSoft,
                          borderColor: `${PILLAR_SPECS[satKey].accent}66`,
                          color: '#F8FAFC',
                        }"
                      >
                        {{ PILLAR_SPECS[satKey].protocolBadge }}
                      </span>
                    </div>
                    <p class="text-xs text-slate-300 leading-snug">{{ PILLAR_SPECS[satKey].tagline }}</p>
                  </button>
                </div>

                <!-- Structured Shop-Floor Infrastructure Bus -->
                <div class="rounded-2xl bg-[#0F172A]/90 border border-white/10 p-3.5 space-y-2.5">
                  <p class="font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-slate-400">
                    Shop-Floor Infrastructure Bus · Air-Gapped LAN
                  </p>
                  <div class="grid grid-cols-1 sm:grid-cols-3 gap-2">
                    <div
                      v-for="hw in SHOP_HARDWARE"
                      :key="hw.id"
                      class="rounded-xl bg-[#0B1220]/90 border px-3 py-2 transition-opacity"
                      :style="{
                        opacity: isShopActive(hw.id) ? 1 : 0.35,
                        borderColor: isShopActive(hw.id) ? `${hw.accent}66` : 'rgba(255,255,255,0.08)',
                      }"
                    >
                      <p class="font-display text-xs font-bold text-white leading-snug">{{ hw.title }}</p>
                      <p class="font-mono text-[10px] text-slate-400 mt-0.5">{{ hw.protocols }}</p>
                    </div>
                  </div>
                </div>
              </div>

              <!-- DEDICATED DOCKED INSPECTION READOUT BAR (Never Floating Over Any Node) -->
              <div
                class="rounded-2xl bg-[#0F172A]/95 border border-white/10 p-3.5 sm:p-4 flex flex-col xl:flex-row xl:items-center justify-between gap-4"
              >
                <div class="space-y-1.5 min-w-0">
                  <div class="flex flex-wrap items-center gap-2 text-[11px] font-mono">
                    <span
                      class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 font-semibold text-white"
                      :style="{
                        backgroundColor: activeInspectionSpec.accentSoft,
                        border: `1px solid ${activeInspectionSpec.accent}88`,
                      }"
                    >
                      <span
                        class="w-1.5 h-1.5 rounded-full"
                        :style="{ backgroundColor: activeInspectionSpec.accent }"
                      />
                      {{ selectedTarget === 'all' ? 'All MCP Pathways Active' : activeInspectionSpec.mcpRouteLabel }}
                    </span>
                    <span class="text-slate-400">{{ activeInspectionSpec.protocolBadge }}</span>
                    <span class="text-slate-600">•</span>
                    <span class="text-emerald-300 font-semibold">{{ activeInspectionSpec.latencyLabel }}</span>
                    <span class="hidden sm:inline text-slate-600">•</span>
                    <span class="hidden sm:inline text-slate-400">
                      Sources: {{ activeShopLabels.join(' + ') }}
                    </span>
                  </div>
                  <p class="font-mono text-xs sm:text-[13px] font-semibold text-white leading-snug">
                    <span class="text-slate-400 font-normal mr-1.5">&gt;</span>
                    {{ activeInspectionSpec.mcpResponse }}
                  </p>
                </div>

                <!-- Quick Pathway Filter Pills -->
                <div class="flex flex-wrap items-center gap-1.5 shrink-0" role="group" aria-label="Isolate module pathway">
                  <button
                    type="button"
                    class="min-h-[34px] px-2.5 py-1 rounded-lg text-[11px] font-mono font-semibold transition-colors cursor-pointer border"
                    :class="
                      selectedTarget === 'all'
                        ? 'bg-white text-[#0B1220] border-white'
                        : 'bg-white/[0.04] text-slate-300 border-white/10 hover:bg-white/[0.1]'
                    "
                    @click="selectTarget('all')"
                  >
                    All
                  </button>
                  <button
                    v-for="key in STANDALONE_ORDER"
                    :key="`filter-${key}`"
                    type="button"
                    class="min-h-[34px] px-2.5 py-1 rounded-lg text-[11px] font-mono font-semibold transition-colors cursor-pointer border"
                    :style="
                      selectedTarget === key
                        ? {
                            backgroundColor: PILLAR_SPECS[key].accent,
                            borderColor: PILLAR_SPECS[key].accent,
                            color: '#FFFFFF',
                          }
                        : undefined
                    "
                    :class="
                      selectedTarget === key
                        ? ''
                        : 'bg-white/[0.04] text-slate-300 border-white/10 hover:bg-white/[0.1]'
                    "
                    @click="toggleInspectNode(key)"
                  >
                    {{ PILLAR_SPECS[key].name }}
                  </button>
                </div>
              </div>
            </div>

            <!-- ========================================================================= -->
            <!-- MODE 2: STANDALONE MODE (5 Wide Full-Width Independent Vertical Columns) -->
            <!-- ZERO Connecting Buses Between Columns!                                   -->
            <!-- ========================================================================= -->
            <div v-else key="standalone" class="space-y-4">
              <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5 xl:gap-4">
                <button
                  v-for="modKey in STANDALONE_ORDER"
                  :key="`standalone-${modKey}`"
                  type="button"
                  class="arch-standalone-col group relative text-left rounded-2xl p-4 flex flex-col justify-between gap-4 transition-all duration-300 cursor-pointer overflow-hidden"
                  :style="{
                    borderColor:
                      selectedStandalone === modKey
                        ? PILLAR_SPECS[modKey].accent
                        : 'rgba(255,255,255,0.1)',
                    boxShadow:
                      selectedStandalone === modKey
                        ? `0 18px 40px -18px ${PILLAR_SPECS[modKey].accent}66`
                        : undefined,
                  }"
                  @click="selectedStandalone = modKey"
                >
                  <!-- Distinct Top Pillar Glow Bar -->
                  <div
                    class="pointer-events-none absolute top-0 inset-x-0 h-[3px]"
                    :style="{ backgroundColor: PILLAR_SPECS[modKey].accent }"
                    aria-hidden="true"
                  />

                  <!-- Header: Module Icon, Title & Scope -->
                  <div class="space-y-3">
                    <div class="flex items-center justify-between gap-2">
                      <div
                        class="w-10 h-10 rounded-xl flex items-center justify-center border shrink-0"
                        :style="{
                          backgroundColor: PILLAR_SPECS[modKey].accentSoft,
                          borderColor: `${PILLAR_SPECS[modKey].accent}66`,
                          color: PILLAR_SPECS[modKey].accent,
                        }"
                      >
                        <!-- Crisp Pillar Hardware Icon -->
                        <svg v-if="modKey === 'i-tips'" class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <rect x="2.5" y="3.5" width="19" height="13" rx="2" />
                          <path d="M6 12.5l3-3 2.5 2 4.5-4.5 2 2" stroke-linecap="round" stroke-linejoin="round" />
                          <path d="M8 20.5h8M12 16.5v4" stroke-linecap="round" />
                        </svg>
                        <svg v-else-if="modKey === 'i-vision'" class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12s-3.5 6.5-9.5 6.5S2.5 12 2.5 12z" />
                          <circle cx="12" cy="12" r="3" />
                        </svg>
                        <svg v-else-if="modKey === 'i-assist'" class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <polygon points="12,2.5 20.5,7.25 20.5,16.75 12,21.5 3.5,16.75 3.5,7.25" />
                          <circle cx="12" cy="12" r="3" />
                        </svg>
                        <svg v-else-if="modKey === 'xr'" class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <rect x="2.5" y="7" width="19" height="10" rx="3.5" />
                          <path d="M9.5 17l2.5-3 2.5 3" stroke-linecap="round" stroke-linejoin="round" />
                        </svg>
                        <svg v-else class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                          <path d="M4 20h10M7 20v-4l4.5-6.5L17 11l2.5-3.5" stroke-linecap="round" stroke-linejoin="round" />
                          <circle cx="11.5" cy="9.5" r="1.75" />
                        </svg>
                      </div>
                      <span class="font-mono text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                        Isolated
                      </span>
                    </div>

                    <div>
                      <h3 class="font-display text-base xl:text-lg font-bold text-white leading-tight">
                        {{ PILLAR_SPECS[modKey].name }}
                      </h3>
                      <p
                        class="mt-0.5 font-mono text-[10.5px] font-semibold"
                        :style="{ color: PILLAR_SPECS[modKey].accent }"
                      >
                        {{ PILLAR_SPECS[modKey].role }}
                      </p>
                      <p class="mt-2 text-xs text-slate-300 leading-relaxed">
                        {{ PILLAR_SPECS[modKey].standaloneScope }}
                      </p>
                    </div>
                  </div>

                  <!-- Self-Contained Local Edge Compute / Sensor Loop Animation -->
                  <div class="rounded-xl bg-[#090F1C] border border-white/[0.08] p-3 space-y-2">
                    <div class="flex items-center justify-between text-[10px] font-mono text-slate-400">
                      <span>LOCAL LOOP</span>
                      <span class="text-slate-200 font-semibold">{{ PILLAR_SPECS[modKey].standaloneMetric }}</span>
                    </div>

                    <!-- Top Node inside card -->
                    <div class="rounded-lg bg-white/[0.04] border border-white/[0.08] px-2.5 py-1.5 text-center font-mono text-[10.5px] font-semibold text-white">
                      {{ PILLAR_SPECS[modKey].standaloneLoopTop }}
                    </div>

                    <!-- Animated Vertical Local Loop SVG (Zero Cross-Column Links) -->
                    <div class="flex justify-center py-0.5">
                      <svg class="w-24 h-11" viewBox="0 0 96 44" fill="none" aria-hidden="true">
                        <path
                          :id="`loop-down-${modKey}`"
                          d="M 34 2 L 34 42"
                          :stroke="PILLAR_SPECS[modKey].accent"
                          stroke-opacity="0.55"
                          stroke-width="1.8"
                          stroke-dasharray="3 3"
                        />
                        <path
                          :id="`loop-up-${modKey}`"
                          d="M 62 42 L 62 2"
                          :stroke="PILLAR_SPECS[modKey].accent"
                          stroke-opacity="0.85"
                          stroke-width="1.8"
                        />
                        <circle v-if="!reducedMotion" r="3" :fill="PILLAR_SPECS[modKey].accent">
                          <animateMotion dur="1.7s" repeatCount="indefinite">
                            <mpath :href="`#loop-down-${modKey}`" />
                          </animateMotion>
                        </circle>
                        <circle v-if="!reducedMotion" r="3" fill="#FFFFFF">
                          <animateMotion dur="1.7s" begin="0.85s" repeatCount="indefinite">
                            <mpath :href="`#loop-up-${modKey}`" />
                          </animateMotion>
                        </circle>
                      </svg>
                    </div>

                    <!-- Dedicated Local Hardware Bottom Node -->
                    <div class="rounded-lg bg-white/[0.03] border border-white/[0.07] px-2.5 py-1.5 text-center font-mono text-[10px] text-slate-300">
                      {{ PILLAR_SPECS[modKey].standaloneLoopBottom }}
                    </div>
                  </div>

                  <!-- Bottom Deploy Independently Status Pill -->
                  <div class="pt-1 flex items-center justify-between gap-2">
                    <span
                      class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[10.5px] font-mono font-semibold border"
                      :style="{
                        backgroundColor: PILLAR_SPECS[modKey].accentSoft,
                        borderColor: `${PILLAR_SPECS[modKey].accent}55`,
                        color: '#F8FAFC',
                      }"
                    >
                      <span
                        class="w-1.5 h-1.5 rounded-full"
                        :style="{ backgroundColor: PILLAR_SPECS[modKey].accent }"
                      />
                      Deploy Independently
                    </span>
                  </div>
                </button>
              </div>

              <!-- Clean Standalone Inspection Footer Strip -->
              <div
                class="rounded-2xl bg-[#0F172A]/95 border border-white/10 p-3.5 sm:p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div class="space-y-0.5">
                  <div class="flex flex-wrap items-center gap-2 text-[11px] font-mono">
                    <span class="font-bold text-white">{{ activeStandaloneSpec.name }} Standalone</span>
                    <span class="text-slate-600">•</span>
                    <span class="text-slate-300">Hardware: {{ activeStandaloneSpec.standaloneHardware }}</span>
                    <span class="text-slate-600">•</span>
                    <span class="text-emerald-300 font-semibold">No Hub Required</span>
                  </div>
                  <p class="text-xs sm:text-[13px] text-slate-300">
                    Runs fully air-gapped on your plant floor today—connect into the i-Assist MCP Host bus anytime without re-platforming.
                  </p>
                </div>

                <button
                  type="button"
                  class="self-start sm:self-center shrink-0 min-h-[40px] px-4 py-2 rounded-xl bg-[#0D9488] hover:bg-[#0F766E] text-white font-sans text-xs sm:text-sm font-semibold transition-colors cursor-pointer"
                  @click="setMode('integrated')"
                >
                  Switch to MCP Host Mode →
                </button>
              </div>
            </div>
          </Transition>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.arch-grid-bg {
  background-image:
    linear-gradient(to right, rgba(148, 163, 184, 0.065) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(148, 163, 184, 0.065) 1px, transparent 1px);
  background-size: 32px 32px;
  mask-image: radial-gradient(ellipse 88% 85% at 50% 48%, #000 55%, transparent 100%);
}

.arch-card {
  background: linear-gradient(160deg, rgba(22, 33, 56, 0.94) 0%, rgba(13, 21, 38, 0.96) 100%);
  border: 1px solid rgba(148, 163, 184, 0.16);
  box-shadow:
    0 14px 32px -14px rgba(2, 6, 23, 0.8),
    inset 0 1px 0 rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(12px);
}

.arch-card:hover {
  transform: translateY(-2px);
}

.arch-core-card {
  background: linear-gradient(155deg, rgba(14, 38, 48, 0.96) 0%, rgba(12, 23, 42, 0.98) 58%, rgba(16, 33, 58, 0.96) 100%);
  border: 1px solid rgba(45, 212, 191, 0.42);
  box-shadow:
    0 20px 44px -14px rgba(13, 148, 136, 0.32),
    inset 0 1px 0 rgba(94, 234, 212, 0.22);
}

.arch-hw-card {
  background: linear-gradient(180deg, rgba(19, 29, 49, 0.92) 0%, rgba(12, 19, 34, 0.96) 100%);
  border: 1px solid rgba(148, 163, 184, 0.14);
  box-shadow:
    0 10px 24px -12px rgba(2, 6, 23, 0.75),
    inset 0 1px 0 rgba(255, 255, 255, 0.06);
}

.arch-standalone-col {
  background: linear-gradient(170deg, rgba(21, 31, 52, 0.95) 0%, rgba(12, 19, 35, 0.97) 100%);
  border: 1px solid rgba(148, 163, 184, 0.14);
  box-shadow:
    0 14px 30px -16px rgba(2, 6, 23, 0.8),
    inset 0 1px 0 rgba(255, 255, 255, 0.07);
}

.arch-standalone-col:hover {
  transform: translateY(-3px);
}

.arch-pulse-ring {
  animation: arch-core-pulse 3.4s cubic-bezier(0.22, 1, 0.36, 1) infinite;
}

.arch-pulse-ring-delayed {
  animation-delay: 1.7s;
}

.arch-pulse-paused {
  animation: none;
}

@keyframes arch-core-pulse {
  0% {
    opacity: 0.55;
    transform: translate(-50%, -50%) scale(0.76);
  }
  70% {
    opacity: 0.12;
  }
  100% {
    opacity: 0;
    transform: translate(-50%, -50%) scale(1.36);
  }
}

.arch-mode-fade-enter-active,
.arch-mode-fade-leave-active {
  transition: opacity 0.26s ease, transform 0.26s ease;
}

.arch-mode-fade-enter-from,
.arch-mode-fade-leave-to {
  opacity: 0;
  transform: translateY(6px);
}
</style>
