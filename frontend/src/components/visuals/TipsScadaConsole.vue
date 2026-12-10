<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, type CSSProperties } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

interface ZoneStatus {
  name: string;
  metric: string;
  tone: 'emerald' | 'sky';
}

const PLANT_ZONES: ZoneStatus[] = [
  { name: 'Paint Booth A1', metric: 'Normal', tone: 'emerald' },
  { name: 'Curing Oven Z2', metric: '182°C', tone: 'sky' },
  { name: 'Main Conveyor', metric: '1.2 m/s', tone: 'emerald' },
  { name: 'Edge PLC Bus', metric: '0 Faults', tone: 'emerald' },
];

const stageRef = ref<HTMLElement | null>(null);
const elapsed = ref(0);
const targetRotX = ref(3.5);
const targetRotY = ref(-5.5);
const currentRotX = ref(3.5);
const currentRotY = ref(-5.5);

let rafId: number | null = null;
let startTs = 0;

// Live smooth telemetry readouts
const oeePercent = computed(() => 94.2 + Math.sin(elapsed.value * 0.85) * 0.25);
const availabilityPct = computed(() => Math.round(96 + Math.sin(elapsed.value * 1.1) * 0.8));
const performancePct = computed(() => Math.round(93 + Math.cos(elapsed.value * 0.9) * 1.1));
const qualityPct = computed(() => 98.5);
const cycleSec = computed(() => (41.4 + Math.sin(elapsed.value * 1.2) * 0.3).toFixed(1));
const powerKw = computed(() => Math.round(128 + Math.cos(elapsed.value * 0.75) * 2));

const RING_RADIUS = 56;
const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;
const ringDashOffset = computed(
  () => RING_CIRCUMFERENCE * (1 - oeePercent.value / 100),
);
const ringTipPos = computed(() => {
  const angle = -Math.PI / 2 + Math.PI * 2 * (oeePercent.value / 100);
  return {
    x: 72 + Math.cos(angle) * RING_RADIUS,
    y: 72 + Math.sin(angle) * RING_RADIUS,
  };
});

// Live streaming dual-channel SVG waveform paths (viewBox 420 x 126)
function buildWavePath(
  baseY: number,
  amp: number,
  freq: number,
  speed: number,
  closeArea: boolean,
): { line: string; area: string; tipX: number; tipY: number } {
  const t = elapsed.value;
  const pts: string[] = [];
  let lastX = 8;
  let lastY = baseY;
  for (let x = 8; x <= 410; x += 6) {
    const u = (x - 8) / 402;
    const y =
      baseY +
      Math.sin(u * freq - t * speed) * amp +
      Math.cos(u * (freq * 0.52) + t * (speed * 0.62)) * (amp * 0.42);
    pts.push(`${x === 8 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`);
    lastX = x;
    lastY = y;
  }
  const line = pts.join(' ');
  const area = closeArea ? `${line} L ${lastX.toFixed(1)} 122 L 8 122 Z` : '';
  return { line, area, tipX: lastX, tipY: lastY };
}

const primaryWave = computed(() => buildWavePath(52, 18, 10.2, 2.4, true));
const secondaryWave = computed(() => buildWavePath(88, 11, 7.8, 1.8, false));

const bezelTransformStyle = computed<CSSProperties>(() => ({
  transform: `perspective(1200px) rotateX(${currentRotX.value.toFixed(2)}deg) rotateY(${currentRotY.value.toFixed(2)}deg)`,
}));

function handlePointerMove(e: PointerEvent): void {
  if (prefersReducedMotionNow() || !stageRef.value) return;
  const rect = stageRef.value.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;
  const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  const ny = ((e.clientY - rect.top) / rect.height) * 2 - 1;
  targetRotY.value = nx * 8.5;
  targetRotX.value = -ny * 6.5;
}

function handlePointerLeave(): void {
  targetRotX.value = 3.5;
  targetRotY.value = -5.5;
}

onMounted(() => {
  if (prefersReducedMotionNow()) {
    currentRotX.value = 0;
    currentRotY.value = 0;
    return;
  }
  const tick = (now: number) => {
    if (!startTs) startTs = now;
    elapsed.value = (now - startTs) * 0.001;
    currentRotX.value += (targetRotX.value - currentRotX.value) * 0.09;
    currentRotY.value += (targetRotY.value - currentRotY.value) * 0.09;
    rafId = window.requestAnimationFrame(tick);
  };
  rafId = window.requestAnimationFrame(tick);
});

onUnmounted(() => {
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
});
</script>

<template>
  <div
    ref="stageRef"
    class="relative w-full min-h-[470px] sm:min-h-[520px] lg:min-h-[570px] xl:min-h-[610px] rounded-[24px] bg-[#EEF3F9] border border-slate-200 shadow-[0_24px_58px_-28px_rgba(15,23,42,0.16)] overflow-hidden flex items-center justify-center p-4 sm:p-6 lg:p-8 select-none"
    @pointermove="handlePointerMove"
    @pointerleave="handlePointerLeave"
  >
    <!-- Crisp Architectural Coordinate Grid Backdrop -->
    <div
      class="pointer-events-none absolute inset-0 opacity-65"
      style="
        background-image:
          linear-gradient(to right, rgba(203, 213, 225, 0.55) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(203, 213, 225, 0.55) 1px, transparent 1px);
        background-size: 40px 40px;
      "
      aria-hidden="true"
    />

    <!-- 3D-Tilted Vector-Sharp Dark-Slate SCADA HMI Console Bezel -->
    <div
      class="relative z-10 w-full max-w-[760px] rounded-2xl bg-[#0F172A] border border-slate-700 shadow-[0_32px_70px_-20px_rgba(15,23,42,0.58)] overflow-hidden text-white"
      :style="bezelTransformStyle"
    >
      <!-- Console Top Bar -->
      <div class="px-5 py-3.5 bg-[#162238] border-b border-slate-700/80 flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-2.5">
          <span class="w-2.5 h-2.5 rounded-full bg-[#38BDF8] shadow-[0_0_8px_#38BDF8]" aria-hidden="true" />
          <span class="font-sans text-sm font-medium tracking-[0.08em] text-white">
            i-TIPS · PLANT SCADA
          </span>
        </div>

        <div class="flex items-center gap-3">
          <span class="inline-flex items-center gap-2 rounded-full bg-emerald-500/15 border border-emerald-400/40 px-3 py-1 font-sans text-[13px] font-medium text-emerald-300">
            <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" aria-hidden="true" />
            <span>OPC-UA CONNECTED</span>
          </span>
          <span class="hidden sm:inline font-sans text-[13px] font-medium text-[#E2E8F0] tabular-nums">
            11 ms
          </span>
        </div>
      </div>

      <!-- Console Main Dashboard Widgets -->
      <div class="p-5 sm:p-6 grid grid-cols-1 md:grid-cols-12 gap-5">
        <!-- Widget 1 (Left 5 Cols): Animated OEE Radial Ring (94.2%) + A/P/Q Bars -->
        <div class="md:col-span-5 rounded-xl bg-[#162238] border border-slate-700/75 p-5 flex flex-col justify-between gap-5">
          <div class="flex items-center justify-between">
            <span class="font-sans text-[13px] font-medium uppercase tracking-[0.1em] text-[#38BDF8]">
              Plant OEE
            </span>
            <span class="font-sans text-[13px] font-medium text-[#E2E8F0]">
              Shift A
            </span>
          </div>

          <!-- Crisp Vector SVG Radial Ring -->
          <div class="relative mx-auto w-[156px] h-[156px] flex items-center justify-center">
            <svg viewBox="0 0 144 144" class="w-full h-full" aria-label="Plant OEE 94.2 percent">
              <defs>
                <linearGradient id="tips-oee-grad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stop-color="#2678C5" />
                  <stop offset="100%" stop-color="#38BDF8" />
                </linearGradient>
              </defs>
              <circle
                cx="72"
                cy="72"
                :r="RING_RADIUS"
                fill="none"
                stroke="#1E293B"
                stroke-width="11"
              />
              <circle
                cx="72"
                cy="72"
                :r="RING_RADIUS"
                fill="none"
                stroke="url(#tips-oee-grad)"
                stroke-width="11"
                stroke-linecap="round"
                :stroke-dasharray="RING_CIRCUMFERENCE"
                :stroke-dashoffset="ringDashOffset"
                transform="rotate(-90 72 72)"
              />
              <circle :cx="ringTipPos.x" :cy="ringTipPos.y" r="5" fill="#FFFFFF" />
            </svg>

            <div class="absolute inset-0 flex flex-col items-center justify-center text-center">
              <span class="font-display text-3xl font-bold text-white tabular-nums tracking-tight">
                {{ oeePercent.toFixed(1) }}%
              </span>
              <span class="font-sans text-[13px] font-medium text-[#E2E8F0]">
                Efficiency
              </span>
            </div>
          </div>

          <!-- Availability / Performance / Quality Progress Bars -->
          <div class="space-y-3">
            <div class="space-y-1">
              <div class="flex items-center justify-between font-sans text-[13px]">
                <span class="text-[#E2E8F0]">Availability</span>
                <span class="font-semibold text-white tabular-nums">{{ availabilityPct }}%</span>
              </div>
              <div class="h-2 rounded-full bg-slate-800 overflow-hidden">
                <div
                  class="h-full rounded-full bg-[#10B981] transition-all duration-300"
                  :style="{ width: `${availabilityPct}%` }"
                />
              </div>
            </div>

            <div class="space-y-1">
              <div class="flex items-center justify-between font-sans text-[13px]">
                <span class="text-[#E2E8F0]">Performance</span>
                <span class="font-semibold text-white tabular-nums">{{ performancePct }}%</span>
              </div>
              <div class="h-2 rounded-full bg-slate-800 overflow-hidden">
                <div
                  class="h-full rounded-full bg-[#38BDF8] transition-all duration-300"
                  :style="{ width: `${performancePct}%` }"
                />
              </div>
            </div>

            <div class="space-y-1">
              <div class="flex items-center justify-between font-sans text-[13px]">
                <span class="text-[#E2E8F0]">Quality</span>
                <span class="font-semibold text-white tabular-nums">{{ qualityPct }}%</span>
              </div>
              <div class="h-2 rounded-full bg-slate-800 overflow-hidden">
                <div
                  class="h-full rounded-full bg-[#2678C5]"
                  :style="{ width: `${qualityPct}%` }"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- Right 7 Cols: Live Telemetry Waveform + Plant Floor Zone Status List -->
        <div class="md:col-span-7 flex flex-col gap-5">
          <!-- Widget 2: Live Animated SVG Production Telemetry Waveform -->
          <div class="rounded-xl bg-[#162238] border border-slate-700/75 p-4 sm:p-5 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="font-sans text-[13px] font-medium uppercase tracking-[0.1em] text-[#38BDF8]">
                Production Telemetry
              </span>
              <div class="flex items-center gap-3 font-sans text-[13px] text-[#E2E8F0] tabular-nums">
                <span>Cycle <strong class="text-white font-semibold">{{ cycleSec }}s</strong></span>
                <span class="text-slate-500">·</span>
                <span>Power <strong class="text-emerald-300 font-semibold">{{ powerKw }} kW</strong></span>
              </div>
            </div>

            <svg
              viewBox="0 0 420 126"
              class="w-full h-[126px] block overflow-visible"
              aria-label="Live production telemetry waveform"
            >
              <defs>
                <linearGradient id="tips-wave-fill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.28" />
                  <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.0" />
                </linearGradient>
              </defs>

              <!-- Crisp Scope Grid Lines -->
              <g stroke="rgba(148, 163, 184, 0.16)" stroke-width="1">
                <line x1="8" y1="26" x2="412" y2="26" />
                <line x1="8" y1="58" x2="412" y2="58" />
                <line x1="8" y1="90" x2="412" y2="90" />
                <line x1="8" y1="122" x2="412" y2="122" />
                <line x1="108" y1="10" x2="108" y2="122" />
                <line x1="210" y1="10" x2="210" y2="122" />
                <line x1="312" y1="10" x2="312" y2="122" />
              </g>

              <!-- Channel 1 Area & Stroke (Throughput) -->
              <path :d="primaryWave.area" fill="url(#tips-wave-fill)" />
              <path
                :d="primaryWave.line"
                fill="none"
                stroke="#38BDF8"
                stroke-width="2.6"
                stroke-linecap="round"
              />
              <circle :cx="primaryWave.tipX" :cy="primaryWave.tipY" r="4.5" fill="#FFFFFF" />

              <!-- Channel 2 Stroke (Line Efficiency) -->
              <path
                :d="secondaryWave.line"
                fill="none"
                stroke="#10B981"
                stroke-width="2"
                stroke-linecap="round"
              />
              <circle :cx="secondaryWave.tipX" :cy="secondaryWave.tipY" r="3.5" fill="#10B981" />
            </svg>
          </div>

          <!-- Widget 3: Plant Floor Zone Status List -->
          <div class="rounded-xl bg-[#162238] border border-slate-700/75 p-4 sm:p-5 space-y-3">
            <div class="flex items-center justify-between">
              <span class="font-sans text-[13px] font-medium uppercase tracking-[0.1em] text-[#38BDF8]">
                Plant Floor Zones
              </span>
              <span class="font-sans text-[13px] font-medium text-emerald-300">
                4 / 4 Online
              </span>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <div
                v-for="zone in PLANT_ZONES"
                :key="zone.name"
                class="rounded-lg bg-[#0F172A] border border-slate-700/80 px-3.5 py-2.5 flex items-center justify-between gap-2"
              >
                <div class="flex items-center gap-2.5 min-w-0">
                  <span
                    class="w-2.5 h-2.5 rounded-full shrink-0 animate-pulse"
                    :class="zone.tone === 'emerald' ? 'bg-emerald-400' : 'bg-[#38BDF8]'"
                    aria-hidden="true"
                  />
                  <span class="text-sm font-semibold text-white truncate">
                    {{ zone.name }}
                  </span>
                </div>
                <span
                  class="font-sans text-[13px] font-medium tabular-nums shrink-0"
                  :class="zone.tone === 'emerald' ? 'text-emerald-300' : 'text-[#38BDF8]'"
                >
                  {{ zone.metric }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
