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
  <div class="relative w-full aspect-[1200/580] select-none">
    <!-- Precision SVG Schematic Routing Layer (Zero Line Crossings!) -->
    <svg
      class="absolute inset-0 w-full h-full pointer-events-none"
      viewBox="0 0 1200 580"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <filter :id="`${idPrefix}-glow-soft`" x="-25%" y="-25%" width="150%" height="150%">
          <feGaussianBlur stdDeviation="2.6" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <linearGradient :id="`${idPrefix}-grad-tips`" x1="342" y1="124" x2="466" y2="124" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#2678C5" />
          <stop offset="100%" stop-color="#0D9488" />
        </linearGradient>
        <linearGradient :id="`${idPrefix}-grad-vision`" x1="734" y1="124" x2="858" y2="124" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#0D9488" />
          <stop offset="100%" stop-color="#7C3AED" />
        </linearGradient>
        <linearGradient :id="`${idPrefix}-grad-phys`" x1="342" y1="272" x2="466" y2="272" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#F59E0B" />
          <stop offset="100%" stop-color="#0D9488" />
        </linearGradient>
        <linearGradient :id="`${idPrefix}-grad-xr`" x1="734" y1="272" x2="858" y2="272" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#0D9488" />
          <stop offset="100%" stop-color="#06B6D4" />
        </linearGradient>
      </defs>

      <!-- ==================== 1. SHOP-FLOOR INFRASTRUCTURE BUS ==================== -->
      <line
        x1="204"
        y1="424"
        x2="996"
        y2="424"
        stroke="#334155"
        stroke-width="2"
        stroke-dasharray="5 5"
      />

      <!-- Riser 1: PLCs -> Outer Left Spine -> i-TIPS -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive('i-tips') ? 1 : 0.16 }"
      >
        <path
          :id="`${idPrefix}-ot-path-tips`"
          d="M 204 462 L 204 424 L 28 424 Q 20 424 20 416 L 20 100 Q 20 92 28 92 L 58 92"
          stroke="#2678C5"
          :stroke-width="isPillarFocused('i-tips') ? 2.8 : 1.9"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <circle v-if="!reducedMotion" r="3.4" fill="#60A5FA" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="3.1s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-tips`" />
          </animateMotion>
        </circle>
        <circle cx="58" cy="92" r="4.2" fill="#0B1220" stroke="#60A5FA" stroke-width="2" />
      </g>

      <!-- Riser 2: PLCs -> Physical AI -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive('physical-ai') ? 1 : 0.16 }"
      >
        <path
          :id="`${idPrefix}-ot-path-phys`"
          d="M 204 462 L 204 372"
          stroke="#F59E0B"
          :stroke-width="isPillarFocused('physical-ai') ? 2.8 : 1.9"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="3.4" fill="#FBBF24" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="1.9s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-phys`" />
          </animateMotion>
        </circle>
        <circle cx="204" cy="372" r="4.2" fill="#0B1220" stroke="#FBBF24" stroke-width="2" />
      </g>

      <!-- Riser 3: On-Prem Edge GPUs -> i-Assist MCP Host -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isShopActive('shop-gpu') ? 1 : 0.2 }"
      >
        <path
          :id="`${idPrefix}-ot-path-gpu`"
          d="M 600 462 L 600 320"
          stroke="#0D9488"
          :stroke-width="selectedTarget === 'i-assist' || selectedTarget === 'all' ? 2.8 : 2.1"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="3.8" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="2.0s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-gpu`" />
          </animateMotion>
        </circle>
        <circle cx="600" cy="320" r="4.5" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>

      <!-- Riser 4: Conveyors & Sensors -> XR -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive('xr') ? 1 : 0.16 }"
      >
        <path
          :id="`${idPrefix}-ot-path-xr`"
          d="M 996 462 L 996 372"
          stroke="#06B6D4"
          :stroke-width="isPillarFocused('xr') ? 2.8 : 1.9"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="3.4" fill="#22D3EE" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="2.1s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-xr`" />
          </animateMotion>
        </circle>
        <circle cx="996" cy="372" r="4.2" fill="#0B1220" stroke="#22D3EE" stroke-width="2" />
      </g>

      <!-- Riser 5: Conveyors & Sensors -> Outer Right Spine -> i-Vision -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive('i-vision') ? 1 : 0.16 }"
      >
        <path
          :id="`${idPrefix}-ot-path-vision`"
          d="M 996 462 L 996 424 L 1172 424 Q 1180 424 1180 416 L 1180 100 Q 1180 92 1172 92 L 1142 92"
          stroke="#7C3AED"
          :stroke-width="isPillarFocused('i-vision') ? 2.8 : 1.9"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <circle v-if="!reducedMotion" r="3.4" fill="#A78BFA" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion dur="3.0s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-ot-path-vision`" />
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
      <!-- Conduit A: i-TIPS <-> i-Assist -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive('i-tips') ? 1 : 0.14 }"
      >
        <path
          :id="`${idPrefix}-mcp-path-tips-in`"
          d="M 342 121 L 466 121"
          :stroke="`url(#${idPrefix}-grad-tips)`"
          :stroke-width="isPillarFocused('i-tips') ? 3.2 : 2.2"
          stroke-linecap="round"
        />
        <path
          :id="`${idPrefix}-mcp-path-tips-out`"
          d="M 466 129 L 342 129"
          stroke="#2DD4BF"
          stroke-opacity="0.55"
          stroke-width="1.4"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="4" fill="#60A5FA" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('i-tips')" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-tips-in`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('i-tips')" begin="0.8s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-tips-out`" />
          </animateMotion>
        </circle>
        <circle cx="342" cy="124" r="4.8" fill="#0B1220" stroke="#38BDF8" stroke-width="2.2" />
        <circle cx="466" cy="124" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>

      <!-- Conduit B: i-Vision <-> i-Assist -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive('i-vision') ? 1 : 0.14 }"
      >
        <path
          :id="`${idPrefix}-mcp-path-vision-in`"
          d="M 858 121 L 734 121"
          :stroke="`url(#${idPrefix}-grad-vision)`"
          :stroke-width="isPillarFocused('i-vision') ? 3.2 : 2.2"
          stroke-linecap="round"
        />
        <path
          :id="`${idPrefix}-mcp-path-vision-out`"
          d="M 734 129 L 858 129"
          stroke="#2DD4BF"
          stroke-opacity="0.55"
          stroke-width="1.4"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="4" fill="#A78BFA" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('i-vision')" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-vision-in`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('i-vision')" begin="0.9s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-vision-out`" />
          </animateMotion>
        </circle>
        <circle cx="858" cy="124" r="4.8" fill="#0B1220" stroke="#A78BFA" stroke-width="2.2" />
        <circle cx="734" cy="124" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>

      <!-- Conduit C: Physical AI <-> i-Assist -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive('physical-ai') ? 1 : 0.14 }"
      >
        <path
          :id="`${idPrefix}-mcp-path-phys-out`"
          d="M 466 269 L 342 269"
          :stroke="`url(#${idPrefix}-grad-phys)`"
          :stroke-width="isPillarFocused('physical-ai') ? 3.2 : 2.2"
          stroke-linecap="round"
        />
        <path
          :id="`${idPrefix}-mcp-path-phys-in`"
          d="M 342 277 L 466 277"
          stroke="#FBBF24"
          stroke-opacity="0.55"
          stroke-width="1.4"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="4" fill="#FBBF24" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('physical-ai')" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-phys-out`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('physical-ai')" begin="0.7s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-phys-in`" />
          </animateMotion>
        </circle>
        <circle cx="342" cy="272" r="4.8" fill="#0B1220" stroke="#FBBF24" stroke-width="2.2" />
        <circle cx="466" cy="272" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>

      <!-- Conduit D: XR <-> i-Assist -->
      <g
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive('xr') ? 1 : 0.14 }"
      >
        <path
          :id="`${idPrefix}-mcp-path-xr-out`"
          d="M 734 269 L 858 269"
          :stroke="`url(#${idPrefix}-grad-xr)`"
          :stroke-width="isPillarFocused('xr') ? 3.2 : 2.2"
          stroke-linecap="round"
        />
        <path
          :id="`${idPrefix}-mcp-path-xr-in`"
          d="M 858 277 L 734 277"
          stroke="#22D3EE"
          stroke-opacity="0.55"
          stroke-width="1.4"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="4" fill="#22D3EE" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('xr')" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-xr-out`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="3" fill="#2DD4BF" :filter="`url(#${idPrefix}-glow-soft)`">
          <animateMotion :dur="packetDur('xr')" begin="0.85s" repeatCount="indefinite">
            <mpath :href="`#${idPrefix}-mcp-path-xr-in`" />
          </animateMotion>
        </circle>
        <circle cx="858" cy="272" r="4.8" fill="#0B1220" stroke="#22D3EE" stroke-width="2.2" />
        <circle cx="734" cy="272" r="4.8" fill="#0B1220" stroke="#2DD4BF" stroke-width="2.2" />
      </g>
    </svg>

    <!-- NON-OVERLAPPING PROTOCOL BADGES -->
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

    <!-- SHOP-FLOOR BUS LABEL CHIPS -->
    <div class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2" style="left: 33.5%; top: 73.1%;">
      <span class="rounded-md bg-[#0B1220] border border-slate-700/80 px-2 py-0.5 text-[9.5px] font-mono uppercase tracking-[0.1em] text-slate-400 whitespace-nowrap">
        OT Shop-Floor Bus
      </span>
    </div>
    <div class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2" style="left: 66.5%; top: 73.1%;">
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
      @click="emit('toggle-node', 'i-assist')"
    >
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
      @click="emit('toggle-node', 'i-tips')"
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
      @click="emit('toggle-node', 'i-vision')"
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
      @click="emit('toggle-node', 'physical-ai')"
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
      @click="emit('toggle-node', 'xr')"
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
    <div
      class="arch-hw-card absolute rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-300"
      style="left: 1.67%; top: 79.65%; width: 30.67%; height: 17.24%;"
      :style="{
        opacity: isShopActive('shop-plc') ? 1 : 0.3,
        borderColor: isShopActive('shop-plc') ? 'rgba(38,120,197,0.5)' : 'rgba(255,255,255,0.08)',
      }"
    >
      <div class="w-11 h-11 rounded-xl bg-[#2678C5]/15 border border-[#2678C5]/35 flex items-center justify-center shrink-0">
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

    <div
      class="arch-hw-card absolute rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-300"
      style="left: 34.67%; top: 79.65%; width: 30.67%; height: 17.24%;"
      :style="{
        opacity: isShopActive('shop-gpu') ? 1 : 0.3,
        borderColor: isShopActive('shop-gpu') ? 'rgba(13,148,136,0.55)' : 'rgba(255,255,255,0.08)',
      }"
    >
      <div class="w-11 h-11 rounded-xl bg-[#0D9488]/15 border border-[#0D9488]/35 flex items-center justify-center shrink-0">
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

    <div
      class="arch-hw-card absolute rounded-2xl px-4 py-3 flex items-center gap-3.5 transition-all duration-300"
      style="left: 67.67%; top: 79.65%; width: 30.67%; height: 17.24%;"
      :style="{
        opacity: isShopActive('shop-conv') ? 1 : 0.3,
        borderColor: isShopActive('shop-conv') ? 'rgba(245,158,11,0.5)' : 'rgba(255,255,255,0.08)',
      }"
    >
      <div class="w-11 h-11 rounded-xl bg-[#F59E0B]/15 border border-[#F59E0B]/35 flex items-center justify-center shrink-0">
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
</template>

<style scoped>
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
