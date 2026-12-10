<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { useRoute } from 'vue-router';
import {
  scrollToModule,
  scrollToTarget,
  useLenisScroll,
} from '@/composables/useLenisScroll';
import type { ModuleId } from '@/data/siteContent';

interface RulerStop {
  id: string;
  label: string;
  code: string;
  dark: boolean;
  moduleId?: ModuleId;
}

const RULER_STOPS: RulerStop[] = [
  { id: 'overview', label: 'Overview', code: '01', dark: false },
  { id: 'approach', label: 'Approach', code: '02', dark: true },
  { id: 'products', label: 'Products', code: '03', dark: false },
  { id: 'xr', label: 'XR', code: '04', dark: true, moduleId: 'xr' },
  { id: 'i-motion', label: 'i-Motion', code: '05', dark: false, moduleId: 'i-motion' },
  { id: 'architecture', label: 'Architecture', code: '06', dark: false },
  { id: 'contact', label: 'Contact', code: '07', dark: false },
];

const route = useRoute();
const { isXrFullScreenActive } = useLenisScroll();

const activeId = ref<string>('overview');
const isDarkSurface = ref<boolean>(true);
const scrollPercent = ref<number>(0);

const isVisible = computed(() => route.path === '/' && !isXrFullScreenActive.value);

function updateRulerState(): void {
  if (typeof window === 'undefined' || route.path !== '/') return;

  const vh = window.innerHeight || 900;
  const docHeight = Math.max(1, document.documentElement.scrollHeight - vh);
  scrollPercent.value = Math.max(0, Math.min(1, window.scrollY / docHeight));

  // Determine whether viewport vertical center sits on a dark showcase surface
  const midY = vh * 0.5;
  const darkSectionIds = ['hero', 'approach', 'xr'];
  let onDark = false;
  for (const id of darkSectionIds) {
    const el = document.getElementById(id);
    if (!el) continue;
    const rect = el.getBoundingClientRect();
    if (rect.top <= midY && rect.bottom >= midY) {
      onDark = true;
      break;
    }
  }
  const footer = document.querySelector('footer');
  if (footer) {
    const fRect = footer.getBoundingClientRect();
    if (fRect.top <= midY) onDark = true;
  }
  isDarkSurface.value = onDark;

  // Determine active ruler stop
  const contactEl = document.getElementById('contact');
  if (contactEl) {
    const cRect = contactEl.getBoundingClientRect();
    if (window.scrollY + vh >= document.documentElement.scrollHeight - 120 || cRect.top <= vh * 0.45) {
      activeId.value = 'contact';
      return;
    }
  }

  const probeY = Math.round(vh * 0.36);
  let matched = 'overview';
  for (const stop of RULER_STOPS) {
    const el = document.getElementById(stop.id);
    if (!el) continue;
    const rect = el.getBoundingClientRect();
    if (rect.top <= probeY) {
      matched = stop.id;
    }
  }
  activeId.value = matched;
}

function jumpToStop(stop: RulerStop): void {
  if (stop.moduleId) {
    scrollToModule(stop.moduleId);
    return;
  }
  scrollToTarget(`#${stop.id}`, { offset: -80, duration: 0.95 });
}

onMounted(() => {
  updateRulerState();
  window.addEventListener('scroll', updateRulerState, { passive: true });
  window.addEventListener('resize', updateRulerState, { passive: true });
});

onUnmounted(() => {
  window.removeEventListener('scroll', updateRulerState);
  window.removeEventListener('resize', updateRulerState);
});
</script>

<template>
  <!-- temrysh.com-inspired Minimalist Right-Edge Vertical Scroll Ruler -->
  <nav
    v-if="isVisible"
    aria-label="Page section ruler"
    class="hidden xl:flex fixed right-4 2xl:right-6 top-1/2 -translate-y-1/2 z-40 flex-col items-end gap-1 select-none transition-opacity duration-300"
  >
    <!-- Live Scroll Depth Readout -->
    <div
      class="mb-2 pr-1 font-mono text-[10px] font-semibold tracking-[0.14em] tabular-nums transition-colors duration-200"
      :class="isDarkSurface ? 'text-[#94A3B8]' : 'text-[#64748B]'"
    >
      {{ String(Math.round(scrollPercent * 100)).padStart(3, '0') }}%
    </div>

    <div class="relative flex flex-col items-end gap-0.5">
      <template v-for="(stop, idx) in RULER_STOPS" :key="stop.id">
        <button
          type="button"
          class="group flex items-center gap-2.5 py-1.5 pl-3 pr-1 rounded-md focus-visible:outline-none"
          :aria-current="activeId === stop.id ? 'location' : undefined"
          @click="jumpToStop(stop)"
        >
          <!-- Label: always clear for active stop, reveals on hover for others -->
          <span
            class="font-mono text-[10px] uppercase tracking-[0.14em] transition-all duration-200"
            :class="
              activeId === stop.id
                ? isDarkSurface
                  ? 'text-[#38BDF8] font-semibold opacity-100 translate-x-0'
                  : 'text-[#2678C5] font-semibold opacity-100 translate-x-0'
                : isDarkSurface
                  ? 'text-[#94A3B8] opacity-0 translate-x-1 group-hover:opacity-100 group-hover:translate-x-0'
                  : 'text-[#475569] opacity-0 translate-x-1 group-hover:opacity-100 group-hover:translate-x-0'
            "
          >
            {{ stop.label }}
          </span>

          <!-- Precision Major Tick -->
          <span
            class="block h-[2px] rounded-full transition-all duration-200"
            :class="
              activeId === stop.id
                ? isDarkSurface
                  ? 'w-7 bg-[#38BDF8] shadow-[0_0_8px_rgba(56,189,248,0.65)]'
                  : 'w-7 bg-[#2678C5]'
                : isDarkSurface
                  ? 'w-3 bg-white/25 group-hover:w-5 group-hover:bg-white/70'
                  : 'w-3 bg-[#0F172A]/20 group-hover:w-5 group-hover:bg-[#2678C5]/70'
            "
            aria-hidden="true"
          />
        </button>

        <!-- Minor Architectural Ruler Sub-Ticks Between Stops -->
        <div
          v-if="idx < RULER_STOPS.length - 1"
          class="flex flex-col items-end gap-1 pr-1 py-0.5"
          aria-hidden="true"
        >
          <span
            class="block w-1.5 h-px"
            :class="isDarkSurface ? 'bg-white/15' : 'bg-[#0F172A]/12'"
          />
          <span
            class="block w-1.5 h-px"
            :class="isDarkSurface ? 'bg-white/15' : 'bg-[#0F172A]/12'"
          />
        </div>
      </template>
    </div>
  </nav>
</template>
