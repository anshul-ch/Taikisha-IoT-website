<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

const oeeScore = ref(89.4);
const availability = ref(94.2);
const performance = ref(96.1);
const quality = ref(98.8);
const curveProgress = ref(0);
const activeStation = ref(0);

const stations = [
  { name: 'Paint Booth Line 01', metric: '54 JPH', temp: '24.2 °C', status: 'Optimal' },
  { name: 'Curing Oven Zone B', metric: '162 °C', temp: 'Δ 0.4 °C', status: 'Stable' },
  { name: 'Conveyor Drive C4', metric: '14.8 A', temp: '41.0 °C', status: 'Nominal' },
  { name: 'Edge OPC-UA Core', metric: '12 ms', temp: '99.98% Up', status: 'Synced' },
];

const circumference = 2 * Math.PI * 52;
const strokeDashoffset = computed(() => circumference * (1 - oeeScore.value / 100));

const curveLength = 390;
const curveDashOffset = computed(() => curveLength * (1 - curveProgress.value));

let intervalId: number | null = null;
let drawRaf: number | null = null;

onMounted(() => {
  if (prefersReducedMotionNow()) {
    curveProgress.value = 1;
    return;
  }

  const start = window.performance.now();
  const animateCurve = (now: number) => {
    const t = Math.min(1, (now - start) / 1100);
    curveProgress.value = 1 - Math.pow(1 - t, 3);
    if (t < 1) {
      drawRaf = window.requestAnimationFrame(animateCurve);
    }
  };
  drawRaf = window.requestAnimationFrame(animateCurve);

  let step = 0;
  intervalId = window.setInterval(() => {
    step += 1;
    const wave = Math.sin(step * 0.7);
    oeeScore.value = Number((89.4 + wave * 0.6).toFixed(1));
    availability.value = Number((94.2 + wave * 0.3).toFixed(1));
    performance.value = Number((96.1 + Math.cos(step * 0.5) * 0.4).toFixed(1));
    quality.value = Number((98.8 + wave * 0.1).toFixed(1));
    activeStation.value = (activeStation.value + 1) % stations.length;
  }, 2600);
});

onUnmounted(() => {
  if (drawRaf !== null) window.cancelAnimationFrame(drawRaf);
  if (intervalId !== null) window.clearInterval(intervalId);
});
</script>

<template>
  <div class="w-full rounded-[1.2rem] bg-white overflow-hidden">
    <!-- Sleek Obsidian Telemetry Header Bezel -->
    <div class="px-5 py-3.5 bg-[#0F172A] border-b border-slate-800 flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <span class="w-2.5 h-2.5 rounded-full bg-[#38BDF8] shadow-[0_0_8px_#38BDF8]" aria-hidden="true" />
        <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-white">
          i-TIPS · Industrial SCADA &amp; OEE
        </span>
      </div>
      <span class="inline-flex items-center gap-1.5 rounded-full bg-[#2678C5]/20 border border-[#38BDF8]/30 px-3 py-1 font-mono text-[10.5px] font-semibold text-[#7DD3FC]">
        <span class="w-1.5 h-1.5 rounded-full bg-[#38BDF8] animate-pulse" aria-hidden="true" />
        OPC-UA · On-Premise
      </span>
    </div>

    <!-- High-Contrast Light + Dark-Accented Bento Telemetry Panel -->
    <div class="relative p-5 sm:p-6 grid grid-cols-1 md:grid-cols-12 gap-4 overflow-hidden bg-white">
      <!-- Dark-Accented OEE Radial Instrument Panel -->
      <div class="relative z-10 md:col-span-5 flex flex-col items-center justify-center rounded-2xl border border-slate-800 bg-gradient-to-b from-[#0F172A] to-[#111827] text-white p-5 shadow-md">
        <div class="relative w-36 h-36 flex items-center justify-center">
          <svg class="w-full h-full -rotate-90" viewBox="0 0 128 128" role="img" :aria-label="`Overall OEE ${oeeScore} percent`">
            <circle cx="64" cy="64" r="52" fill="none" stroke="#1E293B" stroke-width="9" />
            <circle
              cx="64"
              cy="64"
              r="52"
              fill="none"
              stroke="#38BDF8"
              stroke-width="9"
              stroke-linecap="round"
              :stroke-dasharray="circumference"
              :stroke-dashoffset="strokeDashoffset"
              class="transition-all duration-700 ease-out"
            />
          </svg>
          <div class="absolute inset-0 flex flex-col items-center justify-center font-mono">
            <span class="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              Line OEE
            </span>
            <span class="text-2xl font-bold text-white tabular-nums">
              {{ oeeScore.toFixed(1) }}%
            </span>
          </div>
        </div>

        <div class="mt-4 w-full grid grid-cols-3 gap-2 text-center border-t border-slate-800 pt-3 font-mono">
          <div>
            <p class="text-[10px] uppercase text-slate-400">Avail</p>
            <p class="text-xs font-bold text-white tabular-nums">{{ availability }}%</p>
          </div>
          <div>
            <p class="text-[10px] uppercase text-slate-400">Perf</p>
            <p class="text-xs font-bold text-[#7DD3FC] tabular-nums">{{ performance }}%</p>
          </div>
          <div>
            <p class="text-[10px] uppercase text-slate-400">Qual</p>
            <p class="text-xs font-bold text-emerald-400 tabular-nums">{{ quality }}%</p>
          </div>
        </div>
      </div>

      <!-- Light Throughput Curve + Live Station Health Cards -->
      <div class="relative z-10 md:col-span-7 flex flex-col justify-between gap-4">
        <div class="rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
          <div class="flex items-center justify-between text-[11px] mb-2 font-mono">
            <span class="font-semibold text-[#0F172A]">Shift Runtime &amp; Throughput</span>
            <span class="text-[#2678C5] font-semibold tabular-nums">+4.8% vs Target</span>
          </div>
          <svg viewBox="0 0 360 92" class="w-full h-24 overflow-visible" fill="none" role="img" aria-label="Production throughput curve">
            <defs>
              <linearGradient id="tips-area-light" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#2678C5" stop-opacity="0.22" />
                <stop offset="100%" stop-color="#2678C5" stop-opacity="0" />
              </linearGradient>
            </defs>
            <line x1="0" y1="22" x2="360" y2="22" stroke="#DCE4EE" stroke-dasharray="3 4" />
            <line x1="0" y1="54" x2="360" y2="54" stroke="#DCE4EE" stroke-dasharray="3 4" />
            <line x1="0" y1="84" x2="360" y2="84" stroke="#CBD5E1" />
            <path
              d="M0 70 C 42 64, 62 54, 98 51 C 138 48, 166 36, 206 39 C 248 42, 286 24, 326 22 L 360 18 L 360 84 L 0 84 Z"
              fill="url(#tips-area-light)"
              :style="{ opacity: curveProgress }"
            />
            <path
              d="M0 70 C 42 64, 62 54, 98 51 C 138 48, 166 36, 206 39 C 248 42, 286 24, 326 22 L 360 18"
              stroke="#2678C5"
              stroke-width="2.5"
              stroke-linecap="round"
              :stroke-dasharray="curveLength"
              :stroke-dashoffset="curveDashOffset"
            />
            <circle cx="206" cy="39" r="3.5" fill="#FFFFFF" stroke="#2678C5" stroke-width="2" />
            <circle cx="326" cy="22" r="4" fill="#0EA5E9" />
          </svg>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <div
            v-for="(st, idx) in stations"
            :key="st.name"
            class="rounded-xl border px-3.5 py-2.5 transition-all duration-300"
            :class="
              activeStation === idx
                ? 'border-[#2678C5]/50 bg-[#EBF4FC] shadow-xs'
                : 'border-[#E2E8F0] bg-[#F8FAFC]'
            "
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-semibold text-[#0F172A] truncate">{{ st.name }}</span>
              <span class="inline-flex items-center gap-1 font-mono text-[10px] font-semibold text-[#2678C5] shrink-0">
                <span class="w-1.5 h-1.5 rounded-full bg-[#0EA5E9]" />
                {{ st.status }}
              </span>
            </div>
            <div class="mt-1 flex items-center justify-between font-mono text-[11px] text-[#64748B] tabular-nums">
              <span>{{ st.metric }}</span>
              <span>{{ st.temp }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
