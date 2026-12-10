<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

interface StatementWord {
  text: string;
  tone?: 'white' | 'blue' | 'sky';
}

const STATEMENT_WORDS: StatementWord[] = [
  { text: 'Taikisha' },
  { text: 'India' },
  { text: 'engineers' },
  { text: 'SCADA,', tone: 'sky' },
  { text: 'Vision' },
  { text: 'AI,', tone: 'sky' },
  { text: 'On-Premise' },
  { text: 'AI,', tone: 'sky' },
  { text: 'XR,', tone: 'blue' },
  { text: 'and' },
  { text: 'Robotics', tone: 'blue' },
  { text: 'completely' },
  { text: 'in-house' },
  { text: '—' },
  { text: 'so' },
  { text: 'mission-critical' },
  { text: 'plant' },
  { text: 'intelligence' },
  { text: 'runs' },
  { text: 'deterministically' },
  { text: 'inside' },
  { text: 'your' },
  { text: 'factory' },
  { text: 'network.' },
];

const sectionRef = ref<HTMLElement | null>(null);
const textRef = ref<HTMLElement | null>(null);

const lightX = ref(50);
const lightY = ref(46);
const targetX = ref(50);
const targetY = ref(46);
const pointerActive = ref(false);

let ctx: gsap.Context | null = null;
let rafId: number | null = null;

function handlePointerMove(e: PointerEvent): void {
  if (e.pointerType === 'touch' || !sectionRef.value) return;
  const rect = sectionRef.value.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;
  targetX.value = Math.max(0, Math.min(100, ((e.clientX - rect.left) / rect.width) * 100));
  targetY.value = Math.max(0, Math.min(100, ((e.clientY - rect.top) / rect.height) * 100));
  pointerActive.value = true;
}

function handlePointerLeave(): void {
  pointerActive.value = false;
  targetX.value = 50;
  targetY.value = 46;
}

function tickLight(): void {
  const dx = targetX.value - lightX.value;
  const dy = targetY.value - lightY.value;
  if (Math.abs(dx) > 0.04 || Math.abs(dy) > 0.04) {
    lightX.value += dx * 0.1;
    lightY.value += dy * 0.1;
  }
  rafId = window.requestAnimationFrame(tickLight);
}

onMounted(() => {
  const section = sectionRef.value;
  const textEl = textRef.value;
  if (!section || !textEl) return;

  const words = Array.from(textEl.querySelectorAll<HTMLElement>('.observer-word'));
  const reduced = prefersReducedMotionNow();

  if (!reduced) {
    rafId = window.requestAnimationFrame(tickLight);
  }

  if (!words.length) return;

  if (reduced) {
    gsap.set(words, { opacity: 1 });
    return;
  }

  ctx = gsap.context(() => {
    gsap.set(words, { opacity: 0.2 });

    gsap.to(words, {
      opacity: 1,
      stagger: 0.075,
      ease: 'none',
      scrollTrigger: {
        trigger: section,
        start: 'top 76%',
        end: 'bottom 58%',
        scrub: true,
        pin: false,
        invalidateOnRefresh: true,
      },
    });
  }, section);
});

onUnmounted(() => {
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  ctx?.revert();
  ctx = null;
});
</script>

<template>
  <!-- Executive Graphite Dark (#0B111E) Approach / Observer Band — Crisp Solid Surface & Cursor Light -->
  <section
    id="approach"
    ref="sectionRef"
    data-showcase-chapter="approach"
    class="scroll-mt-20 relative z-[20] bg-[#0B111E] border-t border-white/[0.10] py-28 sm:py-36 lg:py-44 text-[#FFFFFF] overflow-clip"
    aria-label="Taikisha India Engineering Approach"
    @pointermove="handlePointerMove"
    @pointerleave="handlePointerLeave"
  >
    <!-- Crisp Architectural Coordinate Grid -->
    <div
      class="pointer-events-none absolute inset-0 opacity-[0.14]"
      style="
        background-image:
          linear-gradient(to right, rgba(148, 163, 184, 0.24) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(148, 163, 184, 0.24) 1px, transparent 1px);
        background-size: 64px 64px;
      "
      aria-hidden="true"
    />

    <!-- Subtle Cursor-Following Taikisha Blue Point-Light (Never Overpowers Typography) -->
    <div
      class="pointer-events-none absolute inset-0 transition-opacity duration-300"
      :style="{
        background: `radial-gradient(520px circle at ${lightX.toFixed(2)}% ${lightY.toFixed(2)}%, rgba(56, 189, 248, ${pointerActive ? 0.11 : 0.06}) 0%, rgba(38, 120, 197, ${pointerActive ? 0.07 : 0.04}) 38%, transparent 72%)`,
      }"
      aria-hidden="true"
    />

    <!-- Main Scroll-Illuminated Statement -->
    <div class="taikisha-container relative z-10">
      <div class="max-w-5xl mx-auto text-center space-y-8">
        <p class="inline-flex items-center gap-2.5 font-mono text-sm font-semibold uppercase tracking-[0.16em] text-[#38BDF8]">
          <span class="w-6 h-[2px] rounded-full bg-[#38BDF8]" aria-hidden="true" />
          <span>OUR APPROACH · IN-HOUSE ENGINEERING</span>
        </p>

        <p
          ref="textRef"
          class="font-display font-semibold tracking-[-0.03em] leading-[1.18]"
          style="font-size: clamp(1.7rem, 3.45vw, 3.35rem);"
        >
          <span
            v-for="(word, idx) in STATEMENT_WORDS"
            :key="`${idx}-${word.text}`"
            class="observer-word inline-block mr-[0.28em]"
            :class="
              word.tone === 'sky'
                ? 'text-[#38BDF8]'
                : word.tone === 'blue'
                  ? 'text-[#60A5FA]'
                  : 'text-[#FFFFFF]'
            "
          >
            {{ word.text }}
          </span>
        </p>
      </div>
    </div>

    <!-- Bottom-Left Observer Monospace HUD (>= 13px-14px High Contrast White & Ice) -->
    <div
      class="taikisha-container relative z-10 mt-16 lg:mt-20 flex flex-wrap items-end justify-between gap-4 pointer-events-none select-none"
      aria-hidden="true"
    >
      <div class="space-y-1 font-mono text-[13px] sm:text-sm uppercase tracking-[0.14em]">
        <div class="flex items-center gap-2 text-[#FFFFFF] font-bold">
          <span class="w-2 h-2 rounded-full bg-[#38BDF8]" />
          <span>OBSERVER</span>
        </div>
        <p class="text-[#E2E8F0]">LIGHT FOLLOWS THE CURSOR</p>
        <p class="text-[#38BDF8] font-semibold">IN-HOUSE · AIR-GAPPED</p>
      </div>

      <div class="hidden sm:flex items-center gap-3 font-mono text-[13px] sm:text-sm uppercase tracking-[0.14em] text-[#E2E8F0] tabular-nums">
        <span>X {{ Math.round(lightX).toString().padStart(3, '0') }}</span>
        <span class="text-white/40">/</span>
        <span>Y {{ Math.round(lightY).toString().padStart(3, '0') }}</span>
      </div>
    </div>
  </section>
</template>
