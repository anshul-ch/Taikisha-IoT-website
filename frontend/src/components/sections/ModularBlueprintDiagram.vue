<script setup lang="ts">
export type BlueprintPillarKey = 'i-tips' | 'i-vision' | 'i-assist' | 'xr' | 'physical-ai';
export type BlueprintSatelliteKey = 'i-tips' | 'i-vision' | 'xr' | 'physical-ai';
export type BlueprintShopKey = 'shop-plc' | 'shop-gpu' | 'shop-conv';
export type BlueprintSelectedTarget = 'all' | BlueprintPillarKey;

interface Props {
  idPrefix?: string;
  selectedTarget: BlueprintSelectedTarget;
  reducedMotion: boolean;
  shopSourcesMap: Record<BlueprintPillarKey, BlueprintShopKey[]>;
}

const props = withDefaults(defineProps<Props>(), {
  idPrefix: 'arch',
});

const emit = defineEmits<{
  (e: 'toggle-node', node: BlueprintPillarKey): void;
}>();

function isPillarActive(id: BlueprintPillarKey): boolean {
  if (props.selectedTarget === 'all' || props.selectedTarget === 'i-assist') return true;
  if (id === 'i-assist') return true;
  return props.selectedTarget === id;
}

function isPillarFocused(id: BlueprintPillarKey): boolean {
  return props.selectedTarget === id;
}

function isConduitActive(sat: BlueprintSatelliteKey): boolean {
  if (props.selectedTarget === 'all' || props.selectedTarget === 'i-assist') return true;
  return props.selectedTarget === sat;
}

function isShopActive(shop: BlueprintShopKey): boolean {
  if (props.selectedTarget === 'all' || props.selectedTarget === 'i-assist') return true;
  return props.shopSourcesMap[props.selectedTarget].includes(shop);
}

function isRiserActive(pillar: BlueprintPillarKey): boolean {
  if (props.selectedTarget === 'all' || props.selectedTarget === 'i-assist') return true;
  return props.selectedTarget === pillar;
}

function packetDur(sat: BlueprintSatelliteKey): string {
  return props.selectedTarget === sat ? '1.65s' : '2.7s';
}
</script>

<template>
  <div class="relative w-full aspect-[1200/660] min-h-[640px] font-sans antialiased select-none">
    <!-- Precision SVG Schematic Routing Layer (Zero Line Crossings, Edge-Locked via preserveAspectRatio='none') -->
    <svg
      class="absolute inset-0 w-full h-full pointer-events-none"
      viewBox="0 0 1200 580"
      preserveAspectRatio="none"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <filter :id="`${idPrefix}-glow-soft`" x="-25%" y="-25%" width="150%" height="150%">
          <feGaussianBlur stdDeviation="2.4" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <linearGradient :id="`${idPrefix}-grad-tips`" x1="324" y1="118" x2="465" y2="118" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#38BDF8" />
          <stop offset="100%" stop-color="#2DD4BF" />
        </linearGradient>
        <linearGradient :id="`${idPrefix}-grad-vision`" x1="735" y1="118" x2="876" y2="118" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#2DD4BF" />
          <stop offset="100%" stop-color="#A78BFA" />
        </linearGradient>
        <linearGradient :id="`${idPrefix}-grad-phys`" x1="324" y1="282" x2="465" y2="282" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#FBBF24" />
          <stop offset="100%" stop-color="#2DD4BF" />
        </linearGradient>
        <linearGradient :id="`${idPrefix}-grad-xr`" x1="735" y1="282" x2="876" y2="282" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#2DD4BF" />
          <stop offset="100%" stop-color="#22D3EE" />
        </linearGradient>
      </defs>

      <!-- ==================== 1. SHOP-FLOOR INFRASTRUCTURE BUS ==================== -->
      <line
        x1="204"
        y1="420"
        x2="996"
        y2="420"
        stroke="#475569"
        stroke-width="2"
        stroke-dasharray="5 5"
      />

      <!-- Riser 1: PLCs -> Outer Left Spine -> i-TIPS -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive('i-tips') ? 1 : 0.28 }"
      >
        <path
          :id="`${idPrefix}-ot-path-tips`"
          d="M 204 460 L 204 420 L 22 420 Q 14 420 14 412 L 14 96 Q 14 88 22 88 L 42 88"
          stroke="#38BDF8"
          :stroke-width="isPillarFocused('i-tips') ? 2.8 : 2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <circle v-if="!reducedMotion" r="3.4" fill="#7DD3FC" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="3.1s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-tips`" />
          </animateMotion>
        </circle>
        <circle cx="42" cy="88" r="4.2" fill="#0B1220" stroke="#7DD3FC" stroke-width="2" />
      </g>

      <!-- Riser 2: PLCs -> Physical AI -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive('physical-ai') ? 1 : 0.28 }"
      >
        <path
          :id="`${idPrefix}-ot-path-phys`"
          d="M 204 460 L 204 377"
          stroke="#FBBF24"
          :stroke-width="isPillarFocused('physical-ai') ? 2.8 : 2"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="3.4" fill="#FDE68A" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="1.9s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-phys`" />
          </animateMotion>
        </circle>
        <circle cx="204" cy="377" r="4.2" fill="#0B1220" stroke="#FBBF24" stroke-width="2" />
      </g>

      <!-- Riser 3: On-Prem Edge GPUs -> i-Assist MCP Host -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isShopActive('shop-gpu') ? 1 : 0.34 }"
      >
        <path
          :id="`${idPrefix}-ot-path-gpu`"
          d="M 600 460 L 600 325"
          stroke="#2DD4BF"
          :stroke-width="selectedTarget === 'i-assist' || selectedTarget === 'all' ? 2.8 : 2.1"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="3.8" fill="#5EEAD4" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="2.0s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-gpu`" />
          </animateMotion>
        </circle>
        <circle cx="600" cy="325" r="4.5" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>

      <!-- Riser 4: Conveyors & Sensors -> XR -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive('xr') ? 1 : 0.28 }"
      >
        <path
          :id="`${idPrefix}-ot-path-xr`"
          d="M 996 460 L 996 377"
          stroke="#22D3EE"
          :stroke-width="isPillarFocused('xr') ? 2.8 : 2"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="3.4" fill="#67E8F9" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="2.1s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-xr`" />
          </animateMotion>
        </circle>
        <circle cx="996" cy="377" r="4.2" fill="#0B1220" stroke="#22D3EE" stroke-width="2" />
      </g>

      <!-- Riser 5: Conveyors & Sensors -> Outer Right Spine -> i-Vision -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive('i-vision') ? 1 : 0.28 }"
      >
        <path
          :id="`${idPrefix}-ot-path-vision`"
          d="M 996 460 L 996 420 L 1178 420 Q 1186 420 1186 412 L 1186 96 Q 1186 88 1178 88 L 1158 88"
          stroke="#A78BFA"
          :stroke-width="isPillarFocused('i-vision') ? 2.8 : 2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <circle v-if="!reducedMotion" r="3.4" fill="#C4B5FD" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="3.0s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-vision`" />
          </animateMotion>
        </circle>
        <circle cx="1158" cy="88" r="4.2" fill="#0B1220" stroke="#A78BFA" stroke-width="2" />
      </g>

      <!-- Clean OT Bus Junction Nodes & Source Port Pins -->
      <circle cx="204" cy="420" r="4.2" fill="#0F172A" stroke="#60A5FA" stroke-width="2" />
      <circle cx="600" cy="420" r="4.5" fill="#0F172A" stroke="#2DD4BF" stroke-width="2" />
      <circle cx="996" cy="420" r="4.2" fill="#0F172A" stroke="#FBBF24" stroke-width="2" />
      <circle cx="204" cy="460" r="4" fill="#0B1220" stroke="#60A5FA" stroke-width="2" />
      <circle cx="600" cy="460" r="4" fill="#0B1220" stroke="#2DD4BF" stroke-width="2" />
      <circle cx="996" cy="460" r="4" fill="#0B1220" stroke="#FBBF24" stroke-width="2" />

      <!-- ==================== 2. MCP HUB-AND-SPOKE CONDUITS ==================== -->
      <!-- Conduit A: i-TIPS <-> i-Assist -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive('i-tips') ? 1 : 0.25 }"
      >
        <path
          :id="`${idPrefix}-mcp-path-tips-in`"
          d="M 324 115 L 465 115"
          :stroke="`url(#${idPrefix}-grad-tips)`"
          :stroke-width="isPillarFocused('i-tips') ? 3.2 : 2.3"
          stroke-linecap="round"
        />
        <path
          :id="`${idPrefix}-mcp-path-tips-out`"
          d="M 465 123 L 324 123"
          stroke="#2DD4BF"
          stroke-opacity="0.6"
          stroke-width="1.5"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="4" fill="#7DD3FC" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('i-tips')" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-tips-in`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('i-tips')" begin="0.8s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-tips-out`" />
          </animateMotion>
        </circle>
        <circle cx="324" cy="118" r="4.8" fill="#0B1220" stroke="#38BDF8" stroke-width="2.2" />
        <circle cx="465" cy="118" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>

      <!-- Conduit B: i-Vision <-> i-Assist -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive('i-vision') ? 1 : 0.25 }"
      >
        <path
          :id="`${idPrefix}-mcp-path-vision-in`"
          d="M 876 115 L 735 115"
          :stroke="`url(#${idPrefix}-grad-vision)`"
          :stroke-width="isPillarFocused('i-vision') ? 3.2 : 2.3"
          stroke-linecap="round"
        />
        <path
          :id="`${idPrefix}-mcp-path-vision-out`"
          d="M 735 123 L 876 123"
          stroke="#2DD4BF"
          stroke-opacity="0.6"
          stroke-width="1.5"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="4" fill="#C4B5FD" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('i-vision')" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-vision-in`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('i-vision')" begin="0.9s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-vision-out`" />
          </animateMotion>
        </circle>
        <circle cx="876" cy="118" r="4.8" fill="#0B1220" stroke="#A78BFA" stroke-width="2.2" />
        <circle cx="735" cy="118" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>

      <!-- Conduit C: Physical AI <-> i-Assist -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive('physical-ai') ? 1 : 0.25 }"
      >
        <path
          :id="`${idPrefix}-mcp-path-phys-out`"
          d="M 465 279 L 324 279"
          :stroke="`url(#${idPrefix}-grad-phys)`"
          :stroke-width="isPillarFocused('physical-ai') ? 3.2 : 2.3"
          stroke-linecap="round"
        />
        <path
          :id="`${idPrefix}-mcp-path-phys-in`"
          d="M 324 287 L 465 287"
          stroke="#FBBF24"
          stroke-opacity="0.6"
          stroke-width="1.5"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="4" fill="#FDE68A" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('physical-ai')" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-phys-out`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('physical-ai')" begin="0.7s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-phys-in`" />
          </animateMotion>
        </circle>
        <circle cx="324" cy="282" r="4.8" fill="#0B1220" stroke="#FBBF24" stroke-width="2.2" />
        <circle cx="465" cy="282" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>

      <!-- Conduit D: XR <-> i-Assist -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive('xr') ? 1 : 0.25 }"
      >
        <path
          :id="`${idPrefix}-mcp-path-xr-out`"
          d="M 735 279 L 876 279"
          :stroke="`url(#${idPrefix}-grad-xr)`"
          :stroke-width="isPillarFocused('xr') ? 3.2 : 2.3"
          stroke-linecap="round"
        />
        <path
          :id="`${idPrefix}-mcp-path-xr-in`"
          d="M 876 287 L 735 287"
          stroke="#22D3EE"
          stroke-opacity="0.6"
          stroke-width="1.5"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="4" fill="#67E8F9" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('xr')" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-xr-out`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('xr')" begin="0.85s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-xr-in`" />
          </animateMotion>
        </circle>
        <circle cx="876" cy="282" r="4.8" fill="#0B1220" stroke="#22D3EE" stroke-width="2.2" />
        <circle cx="735" cy="282" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>
    </svg>

    <!-- CRISP SOLID-BACKDROP PROTOCOL BADGES (>= 12px font-sans antialiased) -->
    <div
      class="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-1/2 transition-opacity duration-300"
      style="left: 32.875%; top: 15.2%;"
      :style="{ opacity: isConduitActive('i-tips') ? 1 : 0.5 }"
    >
      <span class="inline-flex items-center gap-1.5 rounded-full bg-[#091122] border border-[#38BDF8]/65 px-2.5 py-1 text-xs font-sans font-semibold text-white shadow-lg whitespace-nowrap">
        <span class="w-1.5 h-1.5 rounded-full bg-[#38BDF8] shrink-0" />
        SCADA Telemetry
      </span>
    </div>

    <div
      class="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-1/2 transition-opacity duration-300"
      style="left: 67.125%; top: 15.2%;"
      :style="{ opacity: isConduitActive('i-vision') ? 1 : 0.5 }"
    >
      <span class="inline-flex items-center gap-1.5 rounded-full bg-[#091122] border border-[#A78BFA]/65 px-2.5 py-1 text-xs font-sans font-semibold text-white shadow-lg whitespace-nowrap">
        <span class="w-1.5 h-1.5 rounded-full bg-[#A78BFA] shrink-0" />
        Defect Alerts
      </span>
    </div>

    <div
      class="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-1/2 transition-opacity duration-300"
      style="left: 32.875%; top: 43.2%;"
      :style="{ opacity: isConduitActive('physical-ai') ? 1 : 0.5 }"
    >
      <span class="inline-flex items-center gap-1.5 rounded-full bg-[#091122] border border-[#FBBF24]/65 px-2.5 py-1 text-xs font-sans font-semibold text-white shadow-lg whitespace-nowrap">
        <span class="w-1.5 h-1.5 rounded-full bg-[#FBBF24] shrink-0" />
        Pose Commands
      </span>
    </div>

    <div
      class="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-1/2 transition-opacity duration-300"
      style="left: 67.125%; top: 43.2%;"
      :style="{ opacity: isConduitActive('xr') ? 1 : 0.5 }"
    >
      <span class="inline-flex items-center gap-1.5 rounded-full bg-[#091122] border border-[#22D3EE]/65 px-2.5 py-1 text-xs font-sans font-semibold text-white shadow-lg whitespace-nowrap">
        <span class="w-1.5 h-1.5 rounded-full bg-[#22D3EE] shrink-0" />
        Spatial Sync
      </span>
    </div>

    <!-- SHOP-FLOOR BUS LABEL CHIPS (Solid dark backdrop over bus line) -->
    <div class="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-1/2" style="left: 33.5%; top: 72.41%;">
      <span class="rounded-md bg-[#091122] border border-slate-600/80 px-2.5 py-1 text-xs font-sans font-semibold tracking-wide text-[#E2E8F0] shadow-md whitespace-nowrap">
        OT Shop-Floor Bus
      </span>
    </div>
    <div class="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-1/2" style="left: 66.5%; top: 72.41%;">
      <span class="rounded-md bg-[#091122] border border-slate-600/80 px-2.5 py-1 text-xs font-sans font-semibold tracking-wide text-[#E2E8F0] shadow-md whitespace-nowrap">
        Air-Gapped Plant LAN
      </span>
    </div>

    <!-- ==================== CENTER CORE: i-Assist · MCP Host ==================== -->
    <button
      type="button"
      class="arch-card arch-core-card absolute z-10 text-left rounded-2xl p-4 xl:p-5 flex flex-col justify-between transition-colors duration-200 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#2DD4BF]"
      style="left: 38.75%; top: 11%; width: 22.5%; height: 45%;"
      :aria-pressed="isPillarFocused('i-assist')"
      :class="
        isPillarFocused('i-assist')
          ? 'ring-2 ring-[#2DD4BF] shadow-[0_0_40px_-8px_rgba(13,148,136,0.65)]'
          : 'hover:border-[#2DD4BF]/75'
      "
      @click="emit('toggle-node', 'i-assist')"
    >
      <div class="pointer-events-none absolute inset-0 overflow-hidden rounded-2xl" aria-hidden="true">
        <div
          class="arch-pulse-ring absolute left-1/2 top-[40%] -translate-x-1/2 -translate-y-1/2 w-28 h-28 rounded-full border border-[#2DD4BF]/30"
          :class="{ 'arch-pulse-paused': reducedMotion }"
        />
        <div
          class="arch-pulse-ring arch-pulse-ring-delayed absolute left-1/2 top-[40%] -translate-x-1/2 -translate-y-1/2 w-40 h-40 rounded-full border border-[#38BDF8]/20"
          :class="{ 'arch-pulse-paused': reducedMotion }"
        />
      </div>

      <div class="relative z-10 flex items-center justify-between gap-2">
        <span class="inline-flex items-center gap-1.5 rounded-full bg-[#091122] border border-[#2DD4BF]/55 px-2.5 py-0.5 text-xs font-sans font-semibold text-teal-200">
          <span class="w-1.5 h-1.5 rounded-full bg-[#2DD4BF]" />
          MCP Host
        </span>
        <span class="font-sans text-xs font-semibold uppercase tracking-wide text-[#CBD5E1]">Core Hub</span>
      </div>

      <div class="relative z-10 flex flex-col items-center text-center my-auto py-1">
        <div class="w-12 h-12 rounded-2xl bg-[#091122] border border-[#2DD4BF]/60 shadow-[0_0_24px_-4px_rgba(45,212,191,0.45)] flex items-center justify-center mb-2.5">
          <svg class="w-7 h-7" viewBox="0 0 48 48" fill="none" aria-hidden="true">
            <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.4" />
            <circle cx="24" cy="24" r="10" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="1.5" stroke-dasharray="3 3" />
            <line x1="15" y1="19" x2="24" y2="24" stroke="#5EEAD4" stroke-width="1.8" />
            <line x1="33" y1="19" x2="24" y2="24" stroke="#5EEAD4" stroke-width="1.8" />
            <line x1="15" y1="29" x2="24" y2="24" stroke="#38BDF8" stroke-width="1.8" />
            <line x1="33" y1="29" x2="24" y2="24" stroke="#38BDF8" stroke-width="1.8" />
            <circle cx="24" cy="24" r="4.5" fill="#2DD4BF" stroke="#FFFFFF" stroke-width="1.5" />
          </svg>
        </div>
        <h3 class="font-display text-[17px] xl:text-[19px] font-bold tracking-tight text-white leading-tight">
          i-Assist · MCP Host
        </h3>
        <p class="mt-1 text-[13px] xl:text-sm font-sans text-[#E2E8F0] leading-snug">
          Unified Local AI Orchestrator
        </p>
      </div>

      <div class="relative z-10 rounded-xl bg-[#091122] border border-[#2DD4BF]/45 px-2.5 py-2 text-center">
        <span class="block font-sans text-xs font-semibold text-teal-200 tracking-normal">
          Local LLM · MCP · 0 Cloud
        </span>
      </div>
    </button>

    <!-- ==================== TOP-LEFT: i-TIPS ==================== -->
    <button
      type="button"
      class="arch-card absolute z-10 text-left rounded-2xl p-3.5 xl:p-4 flex flex-col justify-between transition-all duration-200 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#38BDF8]"
      style="left: 3.5%; top: 2.5%; width: 23.5%; height: 27.5%;"
      :aria-pressed="isPillarFocused('i-tips')"
      :style="{
        opacity: isPillarActive('i-tips') ? 1 : 0.54,
        borderColor: isPillarFocused('i-tips') ? '#38BDF8' : 'rgba(56,189,248,0.42)',
        boxShadow: isPillarFocused('i-tips') ? '0 0 32px -8px rgba(38,120,197,0.65)' : undefined,
      }"
      @click="emit('toggle-node', 'i-tips')"
    >
      <div class="flex items-start justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-9 h-9 rounded-xl bg-[#2678C5]/25 border border-[#38BDF8]/50 flex items-center justify-center shrink-0">
            <svg class="w-5 h-5 text-[#7DD3FC]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
              <rect x="2.5" y="3.5" width="19" height="13" rx="2" />
              <path d="M6 12.5l3-3 2.5 2 4.5-4.5 2 2" stroke-linecap="round" stroke-linejoin="round" />
              <path d="M8 20.5h8M12 16.5v4" stroke-linecap="round" />
            </svg>
          </div>
          <div class="min-w-0">
            <h3 class="font-display text-base xl:text-[18px] font-bold text-white leading-tight">i-TIPS</h3>
            <p class="font-sans text-xs text-sky-200 font-semibold leading-snug truncate">Industrial IoT &amp; SCADA</p>
          </div>
        </div>
        <span class="shrink-0 font-sans text-xs font-semibold rounded-md bg-[#091122] border border-[#38BDF8]/50 px-2 py-0.5 text-sky-200">
          MCP
        </span>
      </div>
      <p class="text-[13px] xl:text-sm font-sans text-[#E2E8F0] leading-snug">
        Multi-PLC SCADA HMI, EMS &amp; PMS production telemetry.
      </p>
      <div class="flex items-center justify-between gap-2 text-xs font-sans text-[#CBD5E1] pt-1.5 border-t border-white/10">
        <span class="truncate">OPC-UA · EMS · PMS</span>
        <span class="shrink-0 text-sky-200 font-semibold tabular-nums">15 ms scan</span>
      </div>
    </button>

    <!-- ==================== TOP-RIGHT: i-Vision ==================== -->
    <button
      type="button"
      class="arch-card absolute z-10 text-left rounded-2xl p-3.5 xl:p-4 flex flex-col justify-between transition-all duration-200 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#A78BFA]"
      style="left: 73%; top: 2.5%; width: 23.5%; height: 27.5%;"
      :aria-pressed="isPillarFocused('i-vision')"
      :style="{
        opacity: isPillarActive('i-vision') ? 1 : 0.54,
        borderColor: isPillarFocused('i-vision') ? '#C4B5FD' : 'rgba(167,139,250,0.42)',
        boxShadow: isPillarFocused('i-vision') ? '0 0 32px -8px rgba(124,58,237,0.65)' : undefined,
      }"
      @click="emit('toggle-node', 'i-vision')"
    >
      <div class="flex items-start justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-9 h-9 rounded-xl bg-[#7C3AED]/25 border border-[#A78BFA]/50 flex items-center justify-center shrink-0">
            <svg class="w-5 h-5 text-[#C4B5FD]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
              <path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12s-3.5 6.5-9.5 6.5S2.5 12 2.5 12z" />
              <circle cx="12" cy="12" r="3" />
              <path d="M4 5V3h2M20 5V3h-2M4 19v2h2M20 19v2h-2" stroke-linecap="round" />
            </svg>
          </div>
          <div class="min-w-0">
            <h3 class="font-display text-base xl:text-[18px] font-bold text-white leading-tight">i-Vision</h3>
            <p class="font-sans text-xs text-violet-200 font-semibold leading-snug truncate">No-Code Visual AI</p>
          </div>
        </div>
        <span class="shrink-0 font-sans text-xs font-semibold rounded-md bg-[#091122] border border-[#A78BFA]/50 px-2 py-0.5 text-violet-200">
          MCP
        </span>
      </div>
      <p class="text-[13px] xl:text-sm font-sans text-[#E2E8F0] leading-snug">
        Multi-camera surface defect inspection &amp; real-time reject IO.
      </p>
      <div class="flex items-center justify-between gap-2 text-xs font-sans text-[#CBD5E1] pt-1.5 border-t border-white/10">
        <span class="truncate">GigE Vision · TensorRT</span>
        <span class="shrink-0 text-violet-200 font-semibold tabular-nums">120 FPS</span>
      </div>
    </button>

    <!-- ==================== MID-LOWER LEFT: Physical AI ==================== -->
    <button
      type="button"
      class="arch-card absolute z-10 text-left rounded-2xl p-3.5 xl:p-4 flex flex-col justify-between transition-all duration-200 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#FBBF24]"
      style="left: 3.5%; top: 37.5%; width: 23.5%; height: 27.5%;"
      :aria-pressed="isPillarFocused('physical-ai')"
      :style="{
        opacity: isPillarActive('physical-ai') ? 1 : 0.54,
        borderColor: isPillarFocused('physical-ai') ? '#FCD34D' : 'rgba(251,191,36,0.42)',
        boxShadow: isPillarFocused('physical-ai') ? '0 0 32px -8px rgba(245,158,11,0.6)' : undefined,
      }"
      @click="emit('toggle-node', 'physical-ai')"
    >
      <div class="flex items-start justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-9 h-9 rounded-xl bg-[#F59E0B]/25 border border-[#FBBF24]/50 flex items-center justify-center shrink-0">
            <svg class="w-5 h-5 text-[#FCD34D]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
              <path d="M4 20h10M7 20v-4l4.5-6.5L17 11l2.5-3.5" stroke-linecap="round" stroke-linejoin="round" />
              <circle cx="11.5" cy="9.5" r="1.75" />
              <circle cx="17" cy="11" r="1.5" />
              <path d="M18.5 5.5l2.5 2M21 5l-1.5 3.5" stroke-linecap="round" />
            </svg>
          </div>
          <div class="min-w-0">
            <h3 class="font-display text-base xl:text-[18px] font-bold text-white leading-tight">Physical AI</h3>
            <p class="font-sans text-xs text-amber-200 font-semibold leading-snug truncate">6-Axis Robotic Control</p>
          </div>
        </div>
        <span class="shrink-0 font-sans text-xs font-semibold rounded-md bg-[#091122] border border-[#FBBF24]/50 px-2 py-0.5 text-amber-200">
          MCP
        </span>
      </div>
      <p class="text-[13px] xl:text-sm font-sans text-[#E2E8F0] leading-snug">
        Closed-loop conveyor tracking &amp; sub-millimeter edge kinematics.
      </p>
      <div class="flex items-center justify-between gap-2 text-xs font-sans text-[#CBD5E1] pt-1.5 border-t border-white/10">
        <span class="truncate">6-Axis Servo Sync</span>
        <span class="shrink-0 text-amber-200 font-semibold tabular-nums">±0.3 mm · 1 kHz</span>
      </div>
    </button>

    <!-- ==================== MID-LOWER RIGHT: XR ==================== -->
    <button
      type="button"
      class="arch-card absolute z-10 text-left rounded-2xl p-3.5 xl:p-4 flex flex-col justify-between transition-all duration-200 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#22D3EE]"
      style="left: 73%; top: 37.5%; width: 23.5%; height: 27.5%;"
      :aria-pressed="isPillarFocused('xr')"
      :style="{
        opacity: isPillarActive('xr') ? 1 : 0.54,
        borderColor: isPillarFocused('xr') ? '#67E8F9' : 'rgba(34,211,238,0.42)',
        boxShadow: isPillarFocused('xr') ? '0 0 32px -8px rgba(6,182,212,0.6)' : undefined,
      }"
      @click="emit('toggle-node', 'xr')"
    >
      <div class="flex items-start justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-9 h-9 rounded-xl bg-[#06B6D4]/25 border border-[#22D3EE]/50 flex items-center justify-center shrink-0">
            <svg class="w-5 h-5 text-[#67E8F9]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
              <rect x="2.5" y="7" width="19" height="10" rx="3.5" />
              <path d="M9.5 17l2.5-3 2.5 3" stroke-linecap="round" stroke-linejoin="round" />
              <circle cx="8" cy="11.5" r="1.5" />
              <circle cx="16" cy="11.5" r="1.5" />
            </svg>
          </div>
          <div class="min-w-0">
            <h3 class="font-display text-base xl:text-[18px] font-bold text-white leading-tight">XR</h3>
            <p class="font-sans text-xs text-cyan-200 font-semibold leading-snug truncate">Spatial Plant Twin</p>
          </div>
        </div>
        <span class="shrink-0 font-sans text-xs font-semibold rounded-md bg-[#091122] border border-[#22D3EE]/50 px-2 py-0.5 text-cyan-200">
          MCP
        </span>
      </div>
      <p class="text-[13px] xl:text-sm font-sans text-[#E2E8F0] leading-snug">
        1:1 CAD booth walkthroughs, guided maintenance &amp; LOTO training.
      </p>
      <div class="flex items-center justify-between gap-2 text-xs font-sans text-[#CBD5E1] pt-1.5 border-t border-white/10">
        <span class="truncate">Quest Twin · LOTO</span>
        <span class="shrink-0 text-cyan-200 font-semibold tabular-nums">90 FPS LAN</span>
      </div>
    </button>

    <!-- ==================== BOTTOM SHOP-FLOOR INFRASTRUCTURE BUS (3 Hardware Modules) ==================== -->
    <div
      class="arch-hw-card absolute z-10 rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-200"
      style="left: 1.5%; top: 79.3%; width: 31%; height: 18.2%;"
      :style="{
        opacity: isShopActive('shop-plc') ? 1 : 0.52,
        borderColor: isShopActive('shop-plc') ? 'rgba(56,189,248,0.55)' : 'rgba(148,163,184,0.2)',
      }"
    >
      <div class="w-11 h-11 rounded-xl bg-[#2678C5]/20 border border-[#38BDF8]/45 flex items-center justify-center shrink-0">
        <svg class="w-6 h-6 text-[#7DD3FC]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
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
        <p class="font-display text-[13.5px] xl:text-[15px] font-bold text-white leading-snug">
          PLCs · Siemens / Mitsubishi / AB
        </p>
        <p class="mt-0.5 font-sans text-xs font-medium text-sky-200 leading-snug">
          OPC-UA · MC-TCP · EtherNet/IP
        </p>
      </div>
    </div>

    <div
      class="arch-hw-card absolute z-10 rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-200"
      style="left: 34.5%; top: 79.3%; width: 31%; height: 18.2%;"
      :style="{
        opacity: isShopActive('shop-gpu') ? 1 : 0.52,
        borderColor: isShopActive('shop-gpu') ? 'rgba(45,212,191,0.58)' : 'rgba(148,163,184,0.2)',
      }"
    >
      <div class="w-11 h-11 rounded-xl bg-[#0D9488]/20 border border-[#2DD4BF]/45 flex items-center justify-center shrink-0">
        <svg class="w-6 h-6 text-[#5EEAD4]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
          <rect x="3" y="4" width="18" height="6.5" rx="1.5" />
          <rect x="3" y="13.5" width="18" height="6.5" rx="1.5" />
          <circle cx="7" cy="7.25" r="1" fill="currentColor" />
          <circle cx="7" cy="16.75" r="1" fill="currentColor" />
          <path d="M11 7.25h6M11 16.75h6" stroke-linecap="round" />
        </svg>
      </div>
      <div class="min-w-0">
        <p class="font-display text-[13.5px] xl:text-[15px] font-bold text-white leading-snug">
          On-Prem Edge GPUs
        </p>
        <p class="mt-0.5 font-sans text-xs font-medium text-teal-200 leading-snug">
          Local LLM · TensorRT · Air-Gapped Rack
        </p>
      </div>
    </div>

    <div
      class="arch-hw-card absolute z-10 rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-200"
      style="left: 67.5%; top: 79.3%; width: 31%; height: 18.2%;"
      :style="{
        opacity: isShopActive('shop-conv') ? 1 : 0.52,
        borderColor: isShopActive('shop-conv') ? 'rgba(251,191,36,0.55)' : 'rgba(148,163,184,0.2)',
      }"
    >
      <div class="w-11 h-11 rounded-xl bg-[#F59E0B]/20 border border-[#FBBF24]/45 flex items-center justify-center shrink-0">
        <svg class="w-6 h-6 text-[#FCD34D]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
          <rect x="3" y="13" width="18" height="6" rx="3" />
          <circle cx="7" cy="16" r="1.2" fill="currentColor" />
          <circle cx="12" cy="16" r="1.2" fill="currentColor" />
          <circle cx="17" cy="16" r="1.2" fill="currentColor" />
          <rect x="8.5" y="5" width="7" height="5" rx="1" />
          <path d="M12 10v3" stroke-linecap="round" />
        </svg>
      </div>
      <div class="min-w-0">
        <p class="font-display text-[13.5px] xl:text-[15px] font-bold text-white leading-snug">
          Conveyors &amp; Sensors
        </p>
        <p class="mt-0.5 font-sans text-xs font-medium text-amber-200 leading-snug">
          1 kHz Encoders · GigE Triggers · Pass/Fail IO
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.arch-card {
  background: linear-gradient(160deg, rgba(17, 27, 48, 0.98) 0%, rgba(10, 17, 32, 0.99) 100%);
  border: 1px solid rgba(148, 163, 184, 0.24);
  box-shadow:
    0 14px 32px -14px rgba(2, 6, 23, 0.85),
    inset 0 1px 0 rgba(255, 255, 255, 0.1);
}

.arch-core-card {
  background: linear-gradient(155deg, rgba(13, 38, 49, 0.99) 0%, rgba(10, 20, 38, 0.99) 58%, rgba(15, 31, 56, 0.99) 100%);
  border: 1px solid rgba(45, 212, 191, 0.55);
  box-shadow:
    0 20px 44px -14px rgba(13, 148, 136, 0.36),
    inset 0 1px 0 rgba(94, 234, 212, 0.25);
}

.arch-hw-card {
  background: linear-gradient(180deg, rgba(17, 27, 48, 0.98) 0%, rgba(10, 17, 32, 0.99) 100%);
  border: 1px solid rgba(148, 163, 184, 0.24);
  box-shadow:
    0 10px 24px -12px rgba(2, 6, 23, 0.8),
    inset 0 1px 0 rgba(255, 255, 255, 0.08);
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
</style>
