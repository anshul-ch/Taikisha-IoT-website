<script setup lang="ts">
/**
 * Native-DOM landscape hub-and-spoke blueprint for the mobile full-screen MCP Host overlay.
 *
 * - Every label is real HTML text (no canvas text, no downscaling transforms, no blur).
 * - Conduits are drawn in an SVG layer whose coordinates are measured from the live card
 *   layout (offsetLeft/offsetTop chain), so they stay attached to the exact card edges at any
 *   canvas size. Layout offsets are transform-independent, so the 90deg rotated portrait canvas
 *   produces identical geometry to a natively landscape phone.
 * - No viewport breakpoints are used inside this component: in rotated portrait the viewport
 *   width is NOT the canvas width, so everything sizes from the container itself.
 */
import { computed, nextTick, onMounted, onUnmounted, ref, type ComponentPublicInstance } from 'vue';

type PillarKey = 'i-tips' | 'i-vision' | 'i-assist' | 'physical-ai' | 'xr';
type SatelliteKey = Exclude<PillarKey, 'i-assist'>;
type ShopKey = 'shop-plc' | 'shop-gpu' | 'shop-conv';
type SelectedTarget = 'all' | PillarKey;
type NodeKey = PillarKey | ShopKey | 'bus-lane';

interface PillarLite {
  name: string;
  role: string;
  tagline: string;
  protocolBadge: string;
  accent: string;
  roleTextColor: string;
}

interface ShopLite {
  id: ShopKey;
  title: string;
  protocols: string;
  accent: string;
  protocolTextColor: string;
}

interface Props {
  selectedTarget: SelectedTarget;
  reducedMotion: boolean;
  shopSourcesMap: Record<PillarKey, ShopKey[]>;
  pillars: Record<PillarKey, PillarLite>;
  shopHardware: ShopLite[];
}

interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

interface PortDot {
  x: number;
  y: number;
  stroke: string;
}

interface Geometry {
  width: number;
  height: number;
  bus: string;
  paths: Record<string, string>;
  ports: PortDot[];
  junctions: PortDot[];
}

const props = defineProps<Props>();

const emit = defineEmits<{
  (e: 'toggle-node', node: PillarKey): void;
}>();

const SATELLITE_CELLS: Array<{ key: SatelliteKey; col: number; row: number }> = [
  { key: 'i-tips', col: 1, row: 1 },
  { key: 'physical-ai', col: 1, row: 2 },
  { key: 'i-vision', col: 5, row: 1 },
  { key: 'xr', col: 5, row: 2 },
];

const BADGE_CELLS: Array<{ key: SatelliteKey; col: number; row: number }> = [
  { key: 'i-tips', col: 2, row: 1 },
  { key: 'physical-ai', col: 2, row: 2 },
  { key: 'i-vision', col: 4, row: 1 },
  { key: 'xr', col: 4, row: 2 },
];

const CONDUITS: Array<{ sat: SatelliteKey; color: string; pulse: string; begin: string }> = [
  { sat: 'i-tips', color: '#38BDF8', pulse: '#7DD3FC', begin: '0.8s' },
  { sat: 'i-vision', color: '#A78BFA', pulse: '#C4B5FD', begin: '0.9s' },
  { sat: 'physical-ai', color: '#FBBF24', pulse: '#FDE68A', begin: '0.7s' },
  { sat: 'xr', color: '#22D3EE', pulse: '#67E8F9', begin: '0.85s' },
];

const RISERS: Array<{ key: string; pillar: PillarKey; color: string; pulse: string; dur: string }> = [
  { key: 'tips', pillar: 'i-tips', color: '#38BDF8', pulse: '#7DD3FC', dur: '3.1s' },
  { key: 'phys', pillar: 'physical-ai', color: '#FBBF24', pulse: '#FDE68A', dur: '1.9s' },
  { key: 'gpu', pillar: 'i-assist', color: '#10B981', pulse: '#6EE7B7', dur: '2.0s' },
  { key: 'xr', pillar: 'xr', color: '#22D3EE', pulse: '#67E8F9', dur: '2.1s' },
  { key: 'vision', pillar: 'i-vision', color: '#A78BFA', pulse: '#C4B5FD', dur: '3.0s' },
];

const rootRef = ref<HTMLElement | null>(null);
const geometry = ref<Geometry | null>(null);
const rootHeight = ref<number>(0);
const nodeEls = new Map<NodeKey, HTMLElement>();
let resizeObserver: ResizeObserver | null = null;
let rafId: number | null = null;

// Hide pillar taglines on very short canvases (e.g. 667x375 phones) so cards never clip.
const compact = computed<boolean>(() => rootHeight.value > 0 && rootHeight.value < 320);

function isPillarActive(id: PillarKey): boolean {
  if (props.selectedTarget === 'all' || props.selectedTarget === 'i-assist') return true;
  if (id === 'i-assist') return true;
  return props.selectedTarget === id;
}

function isPillarFocused(id: PillarKey): boolean {
  return props.selectedTarget === id;
}

function isConduitActive(sat: SatelliteKey): boolean {
  if (props.selectedTarget === 'all' || props.selectedTarget === 'i-assist') return true;
  return props.selectedTarget === sat;
}

function isShopActive(shop: ShopKey): boolean {
  if (props.selectedTarget === 'all' || props.selectedTarget === 'i-assist') return true;
  return props.shopSourcesMap[props.selectedTarget].includes(shop);
}

function isRiserActive(riser: { key: string; pillar: PillarKey }): boolean {
  if (riser.key === 'gpu') return isShopActive('shop-gpu');
  if (props.selectedTarget === 'all' || props.selectedTarget === 'i-assist') return true;
  return props.selectedTarget === riser.pillar;
}

function packetDur(sat: SatelliteKey): string {
  return props.selectedTarget === sat ? '1.65s' : '2.7s';
}

function registerNode(key: NodeKey, el: Element | ComponentPublicInstance | null): void {
  const prev = nodeEls.get(key);
  if (el instanceof HTMLElement) {
    if (prev === el) return;
    if (prev) resizeObserver?.unobserve(prev);
    nodeEls.set(key, el);
    resizeObserver?.observe(el);
  } else if (prev) {
    resizeObserver?.unobserve(prev);
    nodeEls.delete(key);
  }
}

/** Layout-space rect relative to the root (unaffected by CSS transforms on ancestors). */
function layoutRect(el: HTMLElement, root: HTMLElement): Box | null {
  let x = 0;
  let y = 0;
  let node: HTMLElement | null = el;
  while (node && node !== root) {
    x += node.offsetLeft;
    y += node.offsetTop;
    node = node.offsetParent as HTMLElement | null;
  }
  if (node !== root) return null;
  return { x, y, w: el.offsetWidth, h: el.offsetHeight };
}

const r = (n: number): number => Math.round(n * 2) / 2;

function recompute(): void {
  const root = rootRef.value;
  if (!root) return;
  const width = root.clientWidth;
  const height = root.clientHeight;
  if (width <= 0 || height <= 0) return;
  rootHeight.value = height;

  const box = (k: NodeKey): Box | null => {
    const el = nodeEls.get(k);
    return el ? layoutRect(el, root) : null;
  };

  const tips = box('i-tips');
  const vision = box('i-vision');
  const phys = box('physical-ai');
  const xr = box('xr');
  const core = box('i-assist');
  const plc = box('shop-plc');
  const gpu = box('shop-gpu');
  const conv = box('shop-conv');
  const lane = box('bus-lane');
  if (!tips || !vision || !phys || !xr || !core || !plc || !gpu || !conv || !lane) return;

  const cy = (b: Box) => b.y + b.h / 2;
  const cx = (b: Box) => b.x + b.w / 2;
  const right = (b: Box) => b.x + b.w;
  const bottom = (b: Box) => b.y + b.h;

  const busY = r(cy(lane));
  const spineL = r(Math.max(5, Math.min(tips.x, phys.x) - 8));
  const spineR = r(Math.min(width - 5, Math.max(right(vision), right(xr)) + 8));
  const coreL = r(core.x);
  const coreR = r(right(core));

  const tipsY = r(cy(tips));
  const visY = r(cy(vision));
  const physY = r(cy(phys));
  const xrY = r(cy(xr));

  const paths: Record<string, string> = {
    // MCP conduits: primary (solid) + return (dashed), 4px either side of the card centreline
    'conduit-i-tips-a': `M ${r(right(tips))} ${tipsY - 4} H ${coreL}`,
    'conduit-i-tips-b': `M ${coreL} ${tipsY + 4} H ${r(right(tips))}`,
    'conduit-physical-ai-a': `M ${coreL} ${physY - 4} H ${r(right(phys))}`,
    'conduit-physical-ai-b': `M ${r(right(phys))} ${physY + 4} H ${coreL}`,
    'conduit-i-vision-a': `M ${r(vision.x)} ${visY - 4} H ${coreR}`,
    'conduit-i-vision-b': `M ${coreR} ${visY + 4} H ${r(vision.x)}`,
    'conduit-xr-a': `M ${coreR} ${xrY - 4} H ${r(xr.x)}`,
    'conduit-xr-b': `M ${r(xr.x)} ${xrY + 4} H ${coreR}`,
    // Shop-floor risers (orthogonal, routed outside every card)
    'riser-tips': `M ${r(cx(plc))} ${r(plc.y)} V ${busY} H ${spineL} V ${tipsY} H ${r(tips.x)}`,
    'riser-phys': `M ${r(cx(plc))} ${r(plc.y)} V ${busY} H ${r(cx(phys))} V ${r(bottom(phys))}`,
    'riser-gpu': `M ${r(cx(gpu))} ${r(gpu.y)} V ${busY} H ${r(cx(core))} V ${r(bottom(core))}`,
    'riser-xr': `M ${r(cx(conv))} ${r(conv.y)} V ${busY} H ${r(cx(xr))} V ${r(bottom(xr))}`,
    'riser-vision': `M ${r(cx(conv))} ${r(conv.y)} V ${busY} H ${spineR} V ${visY} H ${r(right(vision))}`,
  };

  const busStart = r(Math.min(cx(plc), cx(phys)));
  const busEnd = r(Math.max(cx(conv), cx(xr)));

  geometry.value = {
    width,
    height,
    bus: `M ${busStart} ${busY} H ${busEnd}`,
    paths,
    ports: [
      { x: r(right(tips)), y: tipsY, stroke: '#38BDF8' },
      { x: r(right(phys)), y: physY, stroke: '#FBBF24' },
      { x: r(vision.x), y: visY, stroke: '#A78BFA' },
      { x: r(xr.x), y: xrY, stroke: '#22D3EE' },
      { x: coreL, y: tipsY, stroke: '#34D399' },
      { x: coreL, y: physY, stroke: '#34D399' },
      { x: coreR, y: visY, stroke: '#34D399' },
      { x: coreR, y: xrY, stroke: '#34D399' },
      { x: r(cx(core)), y: r(bottom(core)), stroke: '#34D399' },
    ],
    junctions: [
      { x: r(cx(plc)), y: busY, stroke: '#7DD3FC' },
      { x: r(cx(gpu)), y: busY, stroke: '#6EE7B7' },
      { x: r(cx(conv)), y: busY, stroke: '#FDE68A' },
    ],
  };
}

function scheduleRecompute(): void {
  if (rafId !== null) return;
  rafId = window.requestAnimationFrame(() => {
    rafId = null;
    recompute();
  });
}

onMounted(() => {
  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => scheduleRecompute());
    if (rootRef.value) resizeObserver.observe(rootRef.value);
    nodeEls.forEach((el) => resizeObserver?.observe(el));
  }
  window.addEventListener('resize', scheduleRecompute, { passive: true });
  window.addEventListener('orientationchange', scheduleRecompute, { passive: true });
  void nextTick(() => {
    recompute();
    // Web fonts can shift card heights after first paint; re-measure once they settle.
    if (typeof document !== 'undefined' && document.fonts?.ready) {
      void document.fonts.ready.then(() => scheduleRecompute());
    }
  });
});

onUnmounted(() => {
  resizeObserver?.disconnect();
  resizeObserver = null;
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  window.removeEventListener('resize', scheduleRecompute);
  window.removeEventListener('orientationchange', scheduleRecompute);
  nodeEls.clear();
});
</script>

<template>
  <div
    ref="rootRef"
    class="relative w-full h-full min-h-[250px] px-4 py-2 flex flex-col font-sans antialiased select-none"
  >
    <!-- Measured SVG routing layer (behind cards; lanes are transparent so conduits show through) -->
    <svg
      v-if="geometry"
      class="pointer-events-none absolute inset-0 z-0"
      :width="geometry.width"
      :height="geometry.height"
      :viewBox="`0 0 ${geometry.width} ${geometry.height}`"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <filter id="ls-glow" x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation="2" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>

      <!-- Shop-floor infrastructure bus -->
      <path :d="geometry.bus" stroke="#475569" stroke-width="2" stroke-dasharray="5 5" />

      <!-- Risers -->
      <g
        v-for="riser in RISERS"
        :key="`riser-${riser.key}`"
        class="transition-opacity duration-300"
        :style="{ opacity: isRiserActive(riser) ? 1 : 0.24 }"
      >
        <path
          :id="`ls-riser-${riser.key}`"
          :d="geometry.paths[`riser-${riser.key}`]"
          :stroke="riser.color"
          :stroke-width="isPillarFocused(riser.pillar) ? 2.6 : 2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <circle v-if="!reducedMotion" r="3" :fill="riser.pulse" filter="url(#ls-glow)">
          <animateMotion :dur="riser.dur" repeatCount="indefinite">
            <mpath :href="`#ls-riser-${riser.key}`" />
          </animateMotion>
        </circle>
      </g>

      <!-- MCP hub-and-spoke conduits -->
      <g
        v-for="conduit in CONDUITS"
        :key="`conduit-${conduit.sat}`"
        class="transition-opacity duration-300"
        :style="{ opacity: isConduitActive(conduit.sat) ? 1 : 0.22 }"
      >
        <path
          :id="`ls-conduit-${conduit.sat}-a`"
          :d="geometry.paths[`conduit-${conduit.sat}-a`]"
          :stroke="conduit.color"
          :stroke-width="isPillarFocused(conduit.sat) ? 3 : 2.2"
          stroke-linecap="round"
        />
        <path
          :id="`ls-conduit-${conduit.sat}-b`"
          :d="geometry.paths[`conduit-${conduit.sat}-b`]"
          stroke="#34D399"
          stroke-opacity="0.65"
          stroke-width="1.5"
          stroke-dasharray="4 4"
          stroke-linecap="round"
        />
        <circle v-if="!reducedMotion" r="3.6" :fill="conduit.pulse" filter="url(#ls-glow)">
          <animateMotion :dur="packetDur(conduit.sat)" repeatCount="indefinite">
            <mpath :href="`#ls-conduit-${conduit.sat}-a`" />
          </animateMotion>
        </circle>
        <circle v-if="!reducedMotion" r="2.8" fill="#34D399" filter="url(#ls-glow)">
          <animateMotion :dur="packetDur(conduit.sat)" :begin="conduit.begin" repeatCount="indefinite">
            <mpath :href="`#ls-conduit-${conduit.sat}-b`" />
          </animateMotion>
        </circle>
      </g>

      <!-- Port pins & bus junctions -->
      <circle
        v-for="(p, idx) in geometry.ports"
        :key="`port-${idx}`"
        :cx="p.x"
        :cy="p.y"
        r="4"
        fill="#0B111E"
        :stroke="p.stroke"
        stroke-width="2"
      />
      <circle
        v-for="(j, idx) in geometry.junctions"
        :key="`junction-${idx}`"
        :cx="j.x"
        :cy="j.y"
        r="4"
        fill="#0F172A"
        :stroke="j.stroke"
        stroke-width="2"
      />
    </svg>

    <!-- HUB-AND-SPOKE GRID: [pillar] [lane] [core] [lane] [pillar] -->
    <div
      class="relative z-10 flex-1 min-h-0 grid grid-rows-2 gap-y-2.5"
      style="grid-template-columns: minmax(0, 1fr) minmax(84px, 0.6fr) minmax(148px, 0.92fr) minmax(84px, 0.6fr) minmax(0, 1fr);"
    >
      <!-- Satellite pillar cards -->
      <button
        v-for="cell in SATELLITE_CELLS"
        :key="`ls-card-${cell.key}`"
        :ref="(el) => registerNode(cell.key, el)"
        type="button"
        class="ls-card min-w-0 h-full text-left rounded-xl px-3 py-2 flex flex-col justify-center gap-0.5 cursor-pointer transition-[opacity,border-color,box-shadow] duration-200"
        :style="{
          gridColumn: String(cell.col),
          gridRow: String(cell.row),
          opacity: isPillarActive(cell.key) ? 1 : 0.55,
          borderColor: isPillarFocused(cell.key) ? pillars[cell.key].roleTextColor : 'rgba(255,255,255,0.18)',
          boxShadow: isPillarFocused(cell.key) ? `0 0 26px -8px ${pillars[cell.key].accent}` : undefined,
        }"
        :aria-pressed="isPillarFocused(cell.key)"
        @click="emit('toggle-node', cell.key)"
      >
        <span class="flex items-center gap-2 min-w-0">
          <span
            class="w-2.5 h-2.5 rounded-full shrink-0"
            :style="{ backgroundColor: pillars[cell.key].accent, boxShadow: `0 0 10px ${pillars[cell.key].accent}` }"
            aria-hidden="true"
          />
          <span class="text-[15px] font-bold leading-tight text-white">{{ pillars[cell.key].name }}</span>
        </span>
        <span class="block text-xs font-semibold leading-snug" :style="{ color: pillars[cell.key].roleTextColor }">
          {{ pillars[cell.key].role }}
        </span>
        <span v-if="!compact" class="block text-[13px] leading-snug text-[#E2E8F0]">
          {{ pillars[cell.key].tagline }}
        </span>
      </button>

      <!-- Protocol badges sitting on their conduits (solid dark backdrop) -->
      <div
        v-for="cell in BADGE_CELLS"
        :key="`ls-badge-${cell.key}`"
        class="pointer-events-none min-w-0 flex items-center justify-center px-1 transition-opacity duration-300"
        :style="{
          gridColumn: String(cell.col),
          gridRow: String(cell.row),
          opacity: isConduitActive(cell.key) ? 1 : 0.5,
        }"
      >
        <span
          class="inline-flex max-w-full items-center gap-1.5 rounded-lg bg-[#0B111E]/95 border border-white/20 px-2 py-1 text-xs font-semibold leading-tight text-[#E2E8F0] text-center shadow-md"
        >
          <span class="w-1.5 h-1.5 rounded-full shrink-0" :style="{ backgroundColor: pillars[cell.key].roleTextColor }" />
          <span>{{ pillars[cell.key].protocolBadge }}</span>
        </span>
      </div>

      <!-- Central core: i-Assist · MCP Host -->
      <button
        :ref="(el) => registerNode('i-assist', el)"
        type="button"
        class="ls-core-card relative overflow-hidden min-w-0 h-full rounded-2xl px-3 py-2 flex flex-col items-center justify-center text-center gap-1.5 cursor-pointer transition-shadow duration-200"
        :class="isPillarFocused('i-assist') ? 'ring-2 ring-[#34D399]' : ''"
        style="grid-column: 3; grid-row: 1 / span 2;"
        :aria-pressed="isPillarFocused('i-assist')"
        @click="emit('toggle-node', 'i-assist')"
      >
        <span class="pointer-events-none absolute inset-0" aria-hidden="true">
          <span
            class="ls-pulse-ring absolute left-1/2 top-1/2 w-24 h-24 rounded-full border border-[#34D399]/35"
            :class="{ 'ls-pulse-paused': reducedMotion }"
          />
        </span>

        <span
          v-if="!compact"
          class="relative inline-flex items-center gap-1.5 rounded-full bg-[#0B111E]/95 border border-white/20 px-2.5 py-0.5 text-xs font-semibold text-emerald-200"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-[#34D399]" />
          MCP Host
        </span>
        <span
          class="relative w-10 h-10 rounded-xl bg-[#0B111E] border border-[#34D399]/60 shadow-[0_0_22px_-4px_rgba(5,150,105,0.7)] flex items-center justify-center shrink-0"
          aria-hidden="true"
        >
          <svg class="w-6 h-6" viewBox="0 0 48 48" fill="none">
            <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" fill="#0B111E" stroke="#34D399" stroke-width="2.6" />
            <line x1="15" y1="19" x2="24" y2="24" stroke="#6EE7B7" stroke-width="1.8" />
            <line x1="33" y1="19" x2="24" y2="24" stroke="#6EE7B7" stroke-width="1.8" />
            <line x1="15" y1="29" x2="24" y2="24" stroke="#2DD4BF" stroke-width="1.8" />
            <line x1="33" y1="29" x2="24" y2="24" stroke="#2DD4BF" stroke-width="1.8" />
            <circle cx="24" cy="24" r="4.5" fill="#10B981" stroke="#FFFFFF" stroke-width="1.5" />
          </svg>
        </span>
        <span class="relative block text-base font-bold leading-tight text-white">i-Assist · MCP Host</span>
        <span v-if="!compact" class="relative block text-[13px] leading-snug text-[#E2E8F0]">
          Unified Local AI Orchestrator
        </span>
        <span
          class="relative inline-flex items-center rounded-lg bg-[#0B111E]/95 border border-white/20 px-2.5 py-1 text-xs font-semibold leading-tight text-emerald-200"
        >
          Local LLM · MCP · 0 Cloud
        </span>
      </button>
    </div>

    <!-- Shop-floor bus lane (bus line runs through its vertical centre) -->
    <div
      :ref="(el) => registerNode('bus-lane', el)"
      class="relative z-10 shrink-0 grid grid-cols-6 items-center h-7 mt-2.5 pointer-events-none"
    >
      <span
        class="col-start-2 col-span-2 justify-self-center rounded-md bg-[#0B111E]/95 border border-white/20 px-2.5 py-0.5 text-xs font-semibold text-[#E2E8F0] whitespace-nowrap"
      >
        OT Shop-Floor Bus
      </span>
      <span
        class="col-start-4 col-span-2 justify-self-center rounded-md bg-[#0B111E]/95 border border-white/20 px-2.5 py-0.5 text-xs font-semibold text-[#E2E8F0] whitespace-nowrap"
      >
        Air-Gapped Plant LAN
      </span>
    </div>

    <!-- Shop-floor hardware row -->
    <div class="relative z-10 shrink-0 grid grid-cols-3 gap-2.5">
      <div
        v-for="hw in shopHardware"
        :key="`ls-hw-${hw.id}`"
        :ref="(el) => registerNode(hw.id, el)"
        class="ls-hw-card min-w-0 rounded-xl px-3 py-2 flex items-center gap-2.5 transition-opacity duration-200"
        :style="{
          opacity: isShopActive(hw.id) ? 1 : 0.5,
          borderColor: isShopActive(hw.id) ? `${hw.accent}99` : 'rgba(255,255,255,0.16)',
        }"
      >
        <span class="w-2 h-2 rounded-full shrink-0" :style="{ backgroundColor: hw.accent }" aria-hidden="true" />
        <span class="min-w-0">
          <span class="block text-[13px] font-bold leading-snug text-white">{{ hw.title }}</span>
          <span class="block text-xs font-medium leading-snug" :style="{ color: hw.protocolTextColor }">
            {{ hw.protocols }}
          </span>
        </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ls-card,
.ls-hw-card {
  background: linear-gradient(160deg, #111b30 0%, #0b1222 100%);
  border: 1px solid rgba(255, 255, 255, 0.18);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.ls-core-card {
  background: linear-gradient(155deg, #0b2a26 0%, #0b1424 60%, #0e2034 100%);
  border: 1px solid rgba(52, 211, 153, 0.55);
  box-shadow:
    0 0 34px -10px rgba(5, 150, 105, 0.6),
    inset 0 1px 0 rgba(110, 231, 183, 0.22);
}

.ls-pulse-ring {
  transform: translate(-50%, -50%) scale(0.7);
  animation: ls-core-pulse 3.4s cubic-bezier(0.22, 1, 0.36, 1) infinite;
}

.ls-pulse-paused {
  animation: none;
  opacity: 0.3;
}

@keyframes ls-core-pulse {
  0% {
    opacity: 0.6;
    transform: translate(-50%, -50%) scale(0.7);
  }
  100% {
    opacity: 0;
    transform: translate(-50%, -50%) scale(1.9);
  }
}
</style>
