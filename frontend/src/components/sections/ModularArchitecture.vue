<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, type CSSProperties } from 'vue';
import ModularBlueprintDiagram from '@/components/sections/ModularBlueprintDiagram.vue';
import { pauseLenisScroll, resumeLenisScroll } from '@/composables/useLenisScroll';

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

const viewportW = ref<number>(typeof window !== 'undefined' ? window.innerWidth : 1440);
const viewportH = ref<number>(typeof window !== 'undefined' ? window.innerHeight : 900);
const isMobileViewport = computed<boolean>(() => viewportW.value < 768);
const isMobilePortrait = computed<boolean>(() => viewportH.value > viewportW.value);

// Device-aware default: Mobile (< 768px) -> Standalone Mode; Tablet/Desktop/4K (>= 768px) -> MCP Host Mode
const mode = ref<ArchitectureMode>(
  typeof window !== 'undefined' && window.innerWidth < 768 ? 'standalone' : 'integrated',
);
const mobileBlueprintOpen = ref<boolean>(false);
const selectedTarget = ref<SelectedTarget>('all');
const selectedStandalone = ref<PillarKey>('i-tips');
const activeCarouselIndex = ref<number>(0);
const standaloneCarouselRef = ref<HTMLElement | null>(null);
const reducedMotion = ref(false);

const SHOP_SOURCES_MAP: Record<PillarKey, ShopKey[]> = {
  'i-tips': PILLAR_SPECS['i-tips'].shopSources,
  'i-vision': PILLAR_SPECS['i-vision'].shopSources,
  'i-assist': PILLAR_SPECS['i-assist'].shopSources,
  'physical-ai': PILLAR_SPECS['physical-ai'].shopSources,
  xr: PILLAR_SPECS.xr.shopSources,
};

let reducedMotionMql: MediaQueryList | null = null;
const syncReducedMotion = () => {
  reducedMotion.value = Boolean(reducedMotionMql?.matches);
};

function syncViewportSize(): void {
  if (typeof window === 'undefined') return;
  viewportW.value = window.innerWidth;
  viewportH.value = window.innerHeight;
  if (viewportW.value >= 768 && mobileBlueprintOpen.value) {
    closeMobileBlueprint();
    mode.value = 'integrated';
  }
}

function handleEscapeKey(e: KeyboardEvent): void {
  if (e.key === 'Escape' && mobileBlueprintOpen.value) {
    closeMobileBlueprint();
  }
}

onMounted(() => {
  syncViewportSize();
  if (typeof window !== 'undefined') {
    window.addEventListener('resize', syncViewportSize, { passive: true });
    window.addEventListener('orientationchange', syncViewportSize, { passive: true });
    window.addEventListener('keydown', handleEscapeKey);
    if (typeof window.matchMedia === 'function') {
      reducedMotionMql = window.matchMedia('(prefers-reduced-motion: reduce)');
      syncReducedMotion();
      reducedMotionMql.addEventListener?.('change', syncReducedMotion);
    }
  }
});

onUnmounted(() => {
  if (typeof window !== 'undefined') {
    window.removeEventListener('resize', syncViewportSize);
    window.removeEventListener('orientationchange', syncViewportSize);
    window.removeEventListener('keydown', handleEscapeKey);
  }
  if (mobileBlueprintOpen.value) {
    if (typeof document !== 'undefined') {
      document.body.style.overflow = '';
    }
    resumeLenisScroll();
  }
  reducedMotionMql?.removeEventListener?.('change', syncReducedMotion);
  reducedMotionMql = null;
});

function openMobileBlueprint(): void {
  mobileBlueprintOpen.value = true;
  if (typeof document !== 'undefined') {
    document.body.style.overflow = 'hidden';
  }
  pauseLenisScroll();
}

function closeMobileBlueprint(): void {
  mobileBlueprintOpen.value = false;
  if (typeof document !== 'undefined') {
    document.body.style.overflow = '';
  }
  resumeLenisScroll();
  if (isMobileViewport.value) {
    mode.value = 'standalone';
  }
}

function setMode(next: ArchitectureMode) {
  if (next === 'integrated' && isMobileViewport.value) {
    openMobileBlueprint();
    return;
  }
  mode.value = next;
}

function goToCarouselSlide(index: number): void {
  const clamped = Math.max(0, Math.min(STANDALONE_ORDER.length - 1, index));
  activeCarouselIndex.value = clamped;
  selectedStandalone.value = STANDALONE_ORDER[clamped];
  const track = standaloneCarouselRef.value;
  if (!track) return;
  const slideEl = track.children[clamped] as HTMLElement | undefined;
  if (slideEl) {
    const targetLeft = slideEl.offsetLeft - (track.clientWidth - slideEl.clientWidth) / 2;
    track.scrollTo({ left: Math.max(0, targetLeft), behavior: 'smooth' });
  }
}

function stepCarousel(delta: number): void {
  const nextIdx = (activeCarouselIndex.value + delta + STANDALONE_ORDER.length) % STANDALONE_ORDER.length;
  goToCarouselSlide(nextIdx);
}

function handleCarouselScroll(): void {
  const track = standaloneCarouselRef.value;
  if (!track || track.children.length === 0) return;
  const center = track.scrollLeft + track.clientWidth / 2;
  let closestIdx = 0;
  let closestDist = Infinity;
  for (let i = 0; i < track.children.length; i += 1) {
    const child = track.children[i] as HTMLElement;
    const childCenter = child.offsetLeft + child.clientWidth / 2;
    const d = Math.abs(childCenter - center);
    if (d < closestDist) {
      closestDist = d;
      closestIdx = i;
    }
  }
  if (activeCarouselIndex.value !== closestIdx) {
    activeCarouselIndex.value = closestIdx;
    selectedStandalone.value = STANDALONE_ORDER[closestIdx];
  }
}

// Auto-landscape dimensions & precision fit scale for Mobile Full-Screen MCP Blueprint Modal
const landscapeModalStyle = computed<CSSProperties>(() => {
  if (isMobilePortrait.value) {
    return {
      width: `${viewportH.value}px`,
      height: `${viewportW.value}px`,
      transform: 'translate(-50%, -50%) rotate(90deg)',
    };
  }
  return {
    width: `${viewportW.value}px`,
    height: `${viewportH.value}px`,
    transform: 'translate(-50%, -50%)',
  };
});

const landscapeBlueprintScale = computed<number>(() => {
  const landW = Math.max(320, isMobilePortrait.value ? viewportH.value : viewportW.value);
  const landH = Math.max(260, isMobilePortrait.value ? viewportW.value : viewportH.value);
  const availW = Math.max(280, landW - 36);
  const availH = Math.max(160, landH - 118);
  return Math.min(1, availW / 1200, availH / 580);
});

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

function isShopActive(shop: ShopKey): boolean {
  if (selectedTarget.value === 'all' || selectedTarget.value === 'i-assist') return true;
  return PILLAR_SPECS[selectedTarget.value].shopSources.includes(shop);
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

        <!-- Top Blueprint Telemetry Chrome Bar (Compact on Mobile — Zero Blank Void) -->
        <div
          class="relative z-10 flex flex-wrap items-center justify-between gap-2 px-3.5 sm:px-6 py-2.5 sm:py-3 border-b border-white/[0.08] bg-[#0F172A]/75 backdrop-blur-md"
        >
          <div class="flex items-center gap-2">
            <span
              class="w-2 h-2 rounded-full shrink-0"
              :class="mode === 'integrated' ? 'bg-[#2DD4BF] shadow-[0_0_10px_#2DD4BF]' : 'bg-[#38BDF8] shadow-[0_0_10px_#38BDF8]'"
              aria-hidden="true"
            />
            <span class="font-mono text-[10.5px] sm:text-xs font-semibold uppercase tracking-[0.11em] text-slate-200">
              {{ mode === 'integrated' ? 'MCP Host Topology · Hub-and-Spoke Plant Bus' : 'Standalone Topology · 5 Independent Edge Islands' }}
            </span>
          </div>

          <div class="flex items-center gap-2 text-[10.5px] sm:text-[11px] font-mono text-slate-300">
            <span class="rounded-full bg-white/[0.06] border border-white/10 px-2.5 py-0.5 text-emerald-300 font-semibold">
              100% On-Premise
            </span>
            <span class="hidden sm:inline-block rounded-full bg-white/[0.06] border border-white/10 px-2.5 py-0.5 text-slate-300">
              {{ mode === 'integrated' ? 'Click any module to isolate pathways' : 'Zero mandatory bundling' }}
            </span>
          </div>
        </div>

        <!-- MAIN STAGE VIEWPORT (Smooth Transition Between MCP Host Mode & Standalone Mode) -->
        <div class="relative z-10 p-3 sm:p-6 lg:p-7">
          <Transition name="arch-mode-fade" mode="out-in">
            <!-- ============================================================ -->
            <!-- MODE 1: MCP HOST MODE (Hub-and-Spoke + Shop-Floor Infra Bus) -->
            <!-- ============================================================ -->
            <div v-if="mode === 'integrated'" key="integrated" class="space-y-4">
              <!-- DESKTOP & TABLET LANDSCAPE (lg+): Precision 1200x580 Coordinate-Locked 2.5D Blueprint -->
              <div class="hidden lg:block w-full max-w-[1440px] mx-auto">
                <ModularBlueprintDiagram
                  id-prefix="desk"
                  :selected-target="selectedTarget"
                  :reduced-motion="reducedMotion"
                  :shop-sources-map="SHOP_SOURCES_MAP"
                  @toggle-node="toggleInspectNode"
                />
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
            <!-- MODE 2: STANDALONE MODE                                                   -->
            <!-- Mobile (< 768px): Compact Swipeable Snap Carousel + Dots & Prev/Next      -->
            <!-- Tablet / Desktop (md+): Full 5-Column Independent Showcase                -->
            <!-- ========================================================================= -->
            <div v-else key="standalone" class="space-y-3 sm:space-y-4">
              <!-- MOBILE (< 768px ONLY): Horizontal Swipeable Snap Carousel (Zero Top Void) -->
              <div class="md:hidden space-y-3">
                <div
                  ref="standaloneCarouselRef"
                  class="flex overflow-x-auto snap-x snap-mandatory scroll-smooth gap-3 pb-1 -mx-1 px-1 no-scrollbar touch-pan-x"
                  style="-webkit-overflow-scrolling: touch;"
                  @scroll.passive="handleCarouselScroll"
                >
                  <button
                    v-for="(modKey, slideIdx) in STANDALONE_ORDER"
                    :key="`standalone-mob-${modKey}`"
                    type="button"
                    class="arch-standalone-col group relative w-[88%] shrink-0 snap-center text-left rounded-2xl p-4 flex flex-col justify-between gap-3.5 transition-all duration-300 cursor-pointer overflow-hidden"
                    :style="{
                      borderColor:
                        selectedStandalone === modKey
                          ? PILLAR_SPECS[modKey].accent
                          : 'rgba(255,255,255,0.12)',
                      boxShadow:
                        selectedStandalone === modKey
                          ? `0 16px 34px -18px ${PILLAR_SPECS[modKey].accent}66`
                          : undefined,
                    }"
                    @click="goToCarouselSlide(slideIdx)"
                  >
                    <div
                      class="pointer-events-none absolute top-0 inset-x-0 h-[3px]"
                      :style="{ backgroundColor: PILLAR_SPECS[modKey].accent }"
                      aria-hidden="true"
                    />

                    <div class="space-y-2.5">
                      <div class="flex items-center justify-between gap-2">
                        <div
                          class="w-9 h-9 rounded-xl flex items-center justify-center border shrink-0"
                          :style="{
                            backgroundColor: PILLAR_SPECS[modKey].accentSoft,
                            borderColor: `${PILLAR_SPECS[modKey].accent}66`,
                            color: PILLAR_SPECS[modKey].accent,
                          }"
                        >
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
                          {{ slideIdx + 1 }} / 5 · Isolated
                        </span>
                      </div>

                      <div>
                        <h3 class="font-display text-base font-bold text-white leading-tight">
                          {{ PILLAR_SPECS[modKey].name }}
                        </h3>
                        <p
                          class="mt-0.5 font-mono text-[10.5px] font-semibold"
                          :style="{ color: PILLAR_SPECS[modKey].accent }"
                        >
                          {{ PILLAR_SPECS[modKey].role }}
                        </p>
                        <p class="mt-1.5 text-xs text-slate-300 leading-relaxed">
                          {{ PILLAR_SPECS[modKey].standaloneScope }}
                        </p>
                      </div>
                    </div>

                    <div class="rounded-xl bg-[#090F1C] border border-white/[0.08] p-2.5 space-y-2">
                      <div class="flex items-center justify-between text-[10px] font-mono text-slate-400">
                        <span>LOCAL LOOP</span>
                        <span class="text-slate-200 font-semibold">{{ PILLAR_SPECS[modKey].standaloneMetric }}</span>
                      </div>
                      <div class="rounded-lg bg-white/[0.04] border border-white/[0.08] px-2.5 py-1.5 text-center font-mono text-[10.5px] font-semibold text-white">
                        {{ PILLAR_SPECS[modKey].standaloneLoopTop }}
                      </div>
                      <div class="flex justify-center">
                        <svg class="w-20 h-9" viewBox="0 0 96 44" fill="none" aria-hidden="true">
                          <path
                            :id="`loop-mob-down-${modKey}`"
                            d="M 34 2 L 34 42"
                            :stroke="PILLAR_SPECS[modKey].accent"
                            stroke-opacity="0.55"
                            stroke-width="1.8"
                            stroke-dasharray="3 3"
                          />
                          <path
                            :id="`loop-mob-up-${modKey}`"
                            d="M 62 42 L 62 2"
                            :stroke="PILLAR_SPECS[modKey].accent"
                            stroke-opacity="0.85"
                            stroke-width="1.8"
                          />
                          <circle v-if="!reducedMotion" r="3" :fill="PILLAR_SPECS[modKey].accent">
                            <animateMotion dur="1.7s" repeatCount="indefinite">
                              <mpath :href="`#loop-mob-down-${modKey}`" />
                            </animateMotion>
                          </circle>
                          <circle v-if="!reducedMotion" r="3" fill="#FFFFFF">
                            <animateMotion dur="1.7s" begin="0.85s" repeatCount="indefinite">
                              <mpath :href="`#loop-mob-up-${modKey}`" />
                            </animateMotion>
                          </circle>
                        </svg>
                      </div>
                      <div class="rounded-lg bg-white/[0.03] border border-white/[0.07] px-2.5 py-1.5 text-center font-mono text-[10px] text-slate-300">
                        {{ PILLAR_SPECS[modKey].standaloneLoopBottom }}
                      </div>
                    </div>

                    <div class="flex items-center justify-between gap-2">
                      <span
                        class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[10.5px] font-mono font-semibold border"
                        :style="{
                          backgroundColor: PILLAR_SPECS[modKey].accentSoft,
                          borderColor: `${PILLAR_SPECS[modKey].accent}55`,
                          color: '#F8FAFC',
                        }"
                      >
                        <span class="w-1.5 h-1.5 rounded-full" :style="{ backgroundColor: PILLAR_SPECS[modKey].accent }" />
                        Deploy Independently
                      </span>
                    </div>
                  </button>
                </div>

                <!-- Carousel Prev / Pagination Dots / Next Controls -->
                <div class="flex items-center justify-between gap-2 px-1">
                  <button
                    type="button"
                    class="min-h-[44px] min-w-[44px] rounded-xl bg-white/[0.07] hover:bg-white/[0.14] border border-white/15 text-white flex items-center justify-center transition-colors cursor-pointer"
                    aria-label="Previous standalone system"
                    @click="stepCarousel(-1)"
                  >
                    <span aria-hidden="true" class="text-base leading-none">←</span>
                  </button>

                  <div class="flex items-center gap-2" role="tablist" aria-label="Standalone modules">
                    <button
                      v-for="(modKey, idx) in STANDALONE_ORDER"
                      :key="`dot-${modKey}`"
                      type="button"
                      role="tab"
                      :aria-selected="activeCarouselIndex === idx"
                      :aria-label="`Show ${PILLAR_SPECS[modKey].name}`"
                      class="h-2.5 rounded-full transition-all duration-200 cursor-pointer"
                      :style="{
                        width: activeCarouselIndex === idx ? '24px' : '10px',
                        backgroundColor:
                          activeCarouselIndex === idx ? PILLAR_SPECS[modKey].accent : 'rgba(148,163,184,0.38)',
                      }"
                      @click="goToCarouselSlide(idx)"
                    />
                  </div>

                  <button
                    type="button"
                    class="min-h-[44px] min-w-[44px] rounded-xl bg-white/[0.07] hover:bg-white/[0.14] border border-white/15 text-white flex items-center justify-center transition-colors cursor-pointer"
                    aria-label="Next standalone system"
                    @click="stepCarousel(1)"
                  >
                    <span aria-hidden="true" class="text-base leading-none">→</span>
                  </button>
                </div>
              </div>

              <!-- DESKTOP & TABLET (md+): Full 5-Column Independent Showcase -->
              <div class="hidden md:grid md:grid-cols-2 lg:grid-cols-5 gap-3.5 xl:gap-4">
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
                  class="self-start sm:self-center shrink-0 min-h-[44px] px-4 py-2 rounded-xl bg-[#0D9488] hover:bg-[#0F766E] text-white font-sans text-xs sm:text-sm font-semibold transition-colors cursor-pointer"
                  @click="setMode('integrated')"
                >
                  {{ isMobileViewport ? 'Open Full-Screen MCP Blueprint →' : 'Switch to MCP Host Mode →' }}
                </button>
              </div>
            </div>
          </Transition>
        </div>
      </div>
    </div>

    <!-- ============================================================================== -->
    <!-- MOBILE (< 768px) FULL-SCREEN LANDSCAPE-ORIENTED MCP HOST BLUEPRINT MODAL       -->
    <!-- ============================================================================== -->
    <Teleport to="body">
      <Transition name="arch-mode-fade">
        <div
          v-if="mobileBlueprintOpen"
          class="fixed inset-0 z-[120] bg-[#0B1220] text-white overflow-hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Full-Screen Landscape MCP Host Architecture Blueprint"
        >
          <!-- Auto-Rotated Landscape Surface (90deg on Portrait Phones, Native on Landscape) -->
          <div
            class="fixed left-1/2 top-1/2 flex flex-col justify-between bg-[#0B1220] overflow-hidden"
            :style="landscapeModalStyle"
          >
            <!-- Subtle Precision Gridlines -->
            <div class="arch-grid-bg pointer-events-none absolute inset-0" aria-hidden="true" />

            <!-- Compact Landscape Top Header + High-Contrast Safe-Area Exit Button -->
            <div
              class="relative z-20 shrink-0 flex items-center justify-between gap-2 px-4 py-2 bg-[#0F172A]/90 border-b border-white/10 backdrop-blur-md"
              style="padding-left: max(1rem, env(safe-area-inset-top, 0px)); padding-right: max(1rem, env(safe-area-inset-bottom, 0px));"
            >
              <div class="flex items-center gap-2 min-w-0">
                <span class="w-2 h-2 rounded-full bg-[#2DD4BF] shadow-[0_0_8px_#2DD4BF] shrink-0" aria-hidden="true" />
                <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.1em] text-white truncate">
                  MCP Host Mode · Full Plant Blueprint
                </span>
                <span class="hidden sm:inline-block rounded-full bg-white/10 border border-white/15 px-2 py-0.5 text-[10px] font-mono text-emerald-300 shrink-0">
                  100% On-Premise
                </span>
              </div>

              <button
                type="button"
                class="min-h-[40px] px-3.5 rounded-full bg-[#0B1220]/95 hover:bg-[#2678C5] border border-white/40 hover:border-[#38BDF8] text-white font-sans text-xs font-semibold inline-flex items-center gap-1.5 shadow-lg transition-colors cursor-pointer shrink-0"
                aria-label="Exit Full-Screen MCP Blueprint"
                @click="closeMobileBlueprint"
              >
                <span>Exit</span>
                <span aria-hidden="true" class="text-sm leading-none">✕</span>
              </button>
            </div>

            <!-- Centered Pixel-Scaled Complete 1200x580 Hub-and-Spoke Diagram -->
            <div class="relative z-10 flex-1 min-h-0 w-full flex items-center justify-center overflow-hidden px-3 py-1">
              <div
                class="relative shrink-0"
                :style="{
                  width: `${Math.round(1200 * landscapeBlueprintScale)}px`,
                  height: `${Math.round(580 * landscapeBlueprintScale)}px`,
                }"
              >
                <div
                  class="origin-top-left"
                  :style="{
                    width: '1200px',
                    height: '580px',
                    transform: `scale(${landscapeBlueprintScale.toFixed(4)})`,
                  }"
                >
                  <ModularBlueprintDiagram
                    id-prefix="mob-fs"
                    :selected-target="selectedTarget"
                    :reduced-motion="reducedMotion"
                    :shop-sources-map="SHOP_SOURCES_MAP"
                    @toggle-node="toggleInspectNode"
                  />
                </div>
              </div>
            </div>

            <!-- Compact Landscape Footer Readout & Quick Pillar Isolator -->
            <div
              class="relative z-20 shrink-0 flex items-center justify-between gap-2 px-4 py-1.5 bg-[#0F172A]/95 border-t border-white/10"
              style="padding-left: max(1rem, env(safe-area-inset-top, 0px)); padding-right: max(1rem, env(safe-area-inset-bottom, 0px));"
            >
              <p class="font-mono text-[10.5px] text-slate-200 truncate min-w-0">
                <span class="text-[#2DD4BF] font-bold mr-1">&gt;</span>
                {{ activeInspectionSpec.mcpResponse }}
              </p>

              <div class="flex items-center gap-1 shrink-0" role="group" aria-label="Filter blueprint pathways">
                <button
                  type="button"
                  class="min-h-[30px] px-2 rounded-md text-[10px] font-mono font-semibold border cursor-pointer"
                  :class="
                    selectedTarget === 'all'
                      ? 'bg-white text-[#0B1220] border-white'
                      : 'bg-white/[0.06] text-slate-300 border-white/15'
                  "
                  @click="selectTarget('all')"
                >
                  All
                </button>
                <button
                  v-for="key in STANDALONE_ORDER"
                  :key="`fs-filter-${key}`"
                  type="button"
                  class="min-h-[30px] px-2 rounded-md text-[10px] font-mono font-semibold border cursor-pointer"
                  :style="
                    selectedTarget === key
                      ? {
                          backgroundColor: PILLAR_SPECS[key].accent,
                          borderColor: PILLAR_SPECS[key].accent,
                          color: '#FFFFFF',
                        }
                      : undefined
                  "
                  :class="selectedTarget === key ? '' : 'bg-white/[0.06] text-slate-300 border-white/15'"
                  @click="toggleInspectNode(key)"
                >
                  {{ PILLAR_SPECS[key].name }}
                </button>
              </div>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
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
