<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

const activeMode = ref<'quality' | 'safety'>('quality');
const scanPosition = ref(24);
const pulsePhase = ref(0);
const trackingDrift = ref(0);
const reduceMotion = ref(false);
let rafId: number | null = null;

const boxShiftX = computed(() => Math.sin(trackingDrift.value) * 3.4);
const boxShiftY = computed(() => Math.cos(trackingDrift.value * 0.8) * 1.7);

onMounted(() => {
  if (prefersReducedMotionNow()) {
    reduceMotion.value = true;
    scanPosition.value = 50;
    return;
  }

  let start: number | null = null;
  const tick = (ts: number) => {
    if (start === null) start = ts;
    const elapsed = (ts - start) / 1000;
    scanPosition.value = 10 + ((Math.sin(elapsed * 1.4) + 1) / 2) * 80;
    pulsePhase.value = (elapsed * 0.55) % 1;
    trackingDrift.value = elapsed * 1.35;
    rafId = window.requestAnimationFrame(tick);
  };
  rafId = window.requestAnimationFrame(tick);
});

onUnmounted(() => {
  if (rafId !== null) window.cancelAnimationFrame(rafId);
});
</script>

<template>
  <div class="w-full rounded-[1.2rem] bg-white overflow-hidden">
    <!-- Sleek Obsidian Vision & AI Studio Header -->
    <div class="px-5 py-3.5 bg-[#0F172A] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2.5">
      <div class="flex items-center gap-2.5">
        <span class="w-2.5 h-2.5 rounded-full bg-[#818CF8] shadow-[0_0_8px_#818CF8]" aria-hidden="true" />
        <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-white">
          i-Vision · No-Code Flow &amp; AI Studio
        </span>
      </div>
      <div class="inline-flex rounded-xl border border-slate-700 bg-slate-900 p-0.5 text-[11px] font-semibold gap-0.5">
        <button
          type="button"
          class="px-3.5 py-1.5 rounded-lg transition-all"
          :class="
            activeMode === 'quality'
              ? 'bg-[#4F46E5] text-white shadow-xs'
              : 'text-slate-300 hover:text-white'
          "
          @click="activeMode = 'quality'"
        >
          Surface QA
        </button>
        <button
          type="button"
          class="px-3.5 py-1.5 rounded-lg transition-all"
          :class="
            activeMode === 'safety'
              ? 'bg-[#4F46E5] text-white shadow-xs'
              : 'text-slate-300 hover:text-white'
          "
          @click="activeMode = 'safety'"
        >
          Safety Zone
        </button>
      </div>
    </div>

    <div class="relative p-5 sm:p-6 space-y-4 overflow-hidden bg-white">
      <!-- Clean Light No-Code Vision Workflow Canvas -->
      <div class="relative z-10 rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
        <div class="flex flex-wrap items-center justify-between gap-2 mb-2 font-mono">
          <span class="text-[10px] font-semibold uppercase tracking-wider text-[#475569]">
            Drag-and-Drop Vision Workflow
          </span>
          <span class="inline-flex items-center gap-1.5 text-[10px] font-semibold text-[#4F46E5]">
            <span class="w-1.5 h-1.5 rounded-full bg-[#4F46E5]" />
            AI Studio · Annotate → Train → Eval
          </span>
        </div>

        <svg viewBox="0 0 640 124" class="w-full h-auto" fill="none" role="img" aria-label="No-code vision workflow connecting camera feed to AI model and PLC output">
          <defs>
            <path id="v-flow-1" d="M132 62 C164 62, 166 42, 198 42" />
            <path id="v-flow-2" d="M316 42 C348 42, 350 76, 382 76" />
            <path id="v-flow-3" d="M500 76 C526 76, 526 52, 548 52" />
          </defs>

          <use href="#v-flow-1" stroke="#CBD5E1" stroke-width="2" />
          <use href="#v-flow-2" stroke="#CBD5E1" stroke-width="2" />
          <use href="#v-flow-3" stroke="#CBD5E1" stroke-width="2" />

          <use href="#v-flow-1" stroke="#4F46E5" stroke-width="2.2" stroke-dasharray="12 58" :stroke-dashoffset="-pulsePhase * 70" />
          <use href="#v-flow-2" stroke="#6366F1" stroke-width="2.2" stroke-dasharray="12 58" :stroke-dashoffset="-pulsePhase * 70" />
          <use href="#v-flow-3" stroke="#2678C5" stroke-width="2.2" stroke-dasharray="10 48" :stroke-dashoffset="-pulsePhase * 58" />

          <template v-if="!reduceMotion">
            <circle r="3.5" fill="#4F46E5">
              <animateMotion dur="1.7s" repeatCount="indefinite"><mpath href="#v-flow-1" /></animateMotion>
            </circle>
            <circle r="3.5" fill="#6366F1">
              <animateMotion dur="1.9s" begin="0.4s" repeatCount="indefinite"><mpath href="#v-flow-2" /></animateMotion>
            </circle>
            <circle r="3.5" fill="#2678C5">
              <animateMotion dur="1.5s" begin="0.8s" repeatCount="indefinite"><mpath href="#v-flow-3" /></animateMotion>
            </circle>
          </template>

          <rect x="8" y="34" width="124" height="56" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.3" />
          <rect x="20" y="48" width="7" height="7" rx="2" fill="#4F46E5" />
          <text x="34" y="56" fill="#0F172A" font-size="11.5" font-weight="600">GigE Cam 04</text>
          <text x="20" y="75" fill="#64748B" font-size="10">RTSP · 30 FPS</text>

          <rect x="198" y="14" width="118" height="56" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.3" />
          <rect x="210" y="28" width="7" height="7" rx="2" fill="#6366F1" />
          <text x="224" y="36" fill="#0F172A" font-size="11.5" font-weight="600">ROI Crop</text>
          <text x="210" y="55" fill="#64748B" font-size="10">Auto Exposure</text>

          <rect x="382" y="48" width="118" height="56" rx="10" fill="#EEF2FF" stroke="#4F46E5" stroke-width="1.5" />
          <rect x="394" y="62" width="7" height="7" rx="2" fill="#4F46E5" />
          <text x="408" y="70" fill="#0F172A" font-size="11.5" font-weight="700">AI Studio</text>
          <text x="394" y="89" fill="#4F46E5" font-size="10" font-weight="600">mAP 98.4%</text>

          <rect x="548" y="24" width="84" height="56" rx="10" fill="#0F172A" stroke="#2678C5" stroke-width="1.4" />
          <text x="560" y="49" fill="#FFFFFF" font-size="11.5" font-weight="700">PLC I/O</text>
          <text x="560" y="66" fill="#7DD3FC" font-size="10" font-weight="600">OK / Alert</text>
        </svg>
      </div>

      <!-- Dark-Accented Live Multi-Camera Detection HUD -->
      <div class="relative z-10 rounded-2xl border border-slate-800 bg-[#0B1120] p-4 sm:p-5 overflow-hidden text-white">
        <div class="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] mb-3">
          <div class="flex items-center gap-2 text-white font-semibold">
            <span class="w-2 h-2 rounded-full bg-[#38BDF8] animate-pulse" />
            <span>
              {{ activeMode === 'quality' ? 'Station 04 · Live Multi-Camera QA' : 'Bay B2 · Active Safety Zone Monitor' }}
            </span>
          </div>
          <div class="flex items-center gap-2">
            <span class="rounded-lg bg-white/[0.08] border border-white/[0.12] px-2.5 py-0.5 text-[10px] font-semibold text-[#C7D2FE]">
              14 ms · Edge GPU
            </span>
            <span class="rounded-lg bg-emerald-500/15 border border-emerald-400/30 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-300">
              {{ activeMode === 'quality' ? '0 Defects' : 'Zone Clear' }}
            </span>
          </div>
        </div>

        <div class="relative h-44 rounded-xl border border-slate-800 bg-[#0F172A] overflow-hidden">
          <div
            class="absolute inset-0 opacity-35"
            style="
              background-image:
                linear-gradient(to right, rgba(56, 189, 248, 0.16) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(56, 189, 248, 0.16) 1px, transparent 1px);
              background-size: 28px 28px;
            "
          />

          <div
            class="absolute top-0 bottom-0 w-0.5 bg-[#38BDF8] z-20"
            :style="{ left: `${scanPosition}%` }"
            aria-hidden="true"
          >
            <div class="absolute inset-y-0 -left-14 w-14 bg-gradient-to-r from-transparent to-[#38BDF8]/25" />
          </div>

          <svg v-if="activeMode === 'quality'" viewBox="0 0 460 176" class="w-full h-full relative z-10" fill="none">
            <path d="M72 132 L112 58 L348 58 L388 132 Z" fill="#1E293B" stroke="#38BDF8" stroke-opacity="0.6" stroke-width="1.4" />
            <path d="M142 74 H318 L334 114 H126 Z" fill="#27364F" stroke="#7DD3FC" stroke-width="1" />

            <g :transform="`translate(${boxShiftX.toFixed(2)}, ${boxShiftY.toFixed(2)})`">
              <rect x="108" y="48" width="144" height="86" rx="4" fill="#6366F1" fill-opacity="0.16" stroke="#818CF8" stroke-width="1.7" />
              <path d="M108 60 V48 H120 M240 48 H252 V60 M252 122 V134 H240 M120 134 H108 V122" stroke="#E0E7FF" stroke-width="2.4" />
              <rect x="108" y="27" width="134" height="19" rx="4" fill="#4F46E5" />
              <text x="116" y="40" fill="#FFFFFF" font-size="9.5" font-weight="700">Body Panel · 98.4%</text>
            </g>

            <g :transform="`translate(${(-boxShiftX * 0.7).toFixed(2)}, ${(-boxShiftY * 0.7).toFixed(2)})`">
              <rect x="272" y="64" width="102" height="58" rx="4" fill="#2678C5" fill-opacity="0.16" stroke="#38BDF8" stroke-width="1.6" stroke-dasharray="5 3" />
              <rect x="272" y="43" width="112" height="19" rx="4" fill="#2678C5" />
              <text x="280" y="56" fill="#FFFFFF" font-size="9.5" font-weight="700">Finish Spec · OK</text>
            </g>
          </svg>

          <svg v-else viewBox="0 0 460 176" class="w-full h-full relative z-10" fill="none">
            <polygon points="242,28 430,28 430,152 242,152" fill="#38BDF8" fill-opacity="0.12" stroke="#38BDF8" stroke-width="1.6" stroke-dasharray="6 4" />
            <rect x="252" y="36" width="132" height="19" rx="4" fill="#2678C5" />
            <text x="260" y="49" fill="#FFFFFF" font-size="9.5" font-weight="700">Safety Zone · Clear</text>

            <g :transform="`translate(${boxShiftX.toFixed(2)}, 0)`">
              <rect x="78" y="44" width="92" height="104" rx="4" fill="#6366F1" fill-opacity="0.14" stroke="#818CF8" stroke-width="1.7" />
              <rect x="78" y="23" width="126" height="19" rx="4" fill="#4F46E5" />
              <text x="86" y="36" fill="#FFFFFF" font-size="9.5" font-weight="700">PPE Verified · 99.1%</text>
              <circle cx="124" cy="72" r="12" stroke="#93C5FD" stroke-width="1.6" />
              <path d="M104 134 C104 102, 144 102, 144 134" stroke="#93C5FD" stroke-width="1.6" />
            </g>
          </svg>
        </div>
      </div>
    </div>
  </div>
</template>
