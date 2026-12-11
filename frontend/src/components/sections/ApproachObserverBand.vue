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
  { text: 'Industrial' },
  { text: 'IoT,', tone: 'sky' },
  { text: 'Visual' },
  { text: 'AI,', tone: 'sky' },
  { text: 'On-Premise' },
  { text: 'AI,', tone: 'sky' },
  { text: 'XR,', tone: 'blue' },
  { text: 'and' },
  { text: 'Physical' },
  { text: 'AI', tone: 'blue' },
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

let mm: gsap.MatchMedia | null = null;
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

  mm = gsap.matchMedia();

  // Desktop (>= 1024px): smooth scroll-scrubbed word illumination
  mm.add('(min-width: 1024px)', () => {
    gsap.set(words, { opacity: 0.22 });
    gsap.to(words, {
      opacity: 1,
      stagger: 0.065,
      ease: 'none',
      scrollTrigger: {
        trigger: section,
        start: 'top 80%',
        end: 'bottom 58%',
        scrub: true,
        pin: false,
        invalidateOnRefresh: true,
      },
    });
  });

  // Mobile / Tablet (< 1024px): ZERO scrubbed ScrollTrigger — fast unified heading-first reveal
  mm.add('(max-width: 1023px)', () => {
    gsap.set(words, { opacity: 1 });
    const eyebrow = section.querySelector<HTMLElement>('[data-approach-eyebrow]');
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: section,
        start: 'top 88%',
        once: false,
        toggleActions: 'play none none reverse',
        invalidateOnRefresh: true,
      },
    });
    if (eyebrow) {
      tl.fromTo(
        eyebrow,
        { y: 16, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.4, ease: 'power2.out', clearProps: 'transform' },
        0,
      );
    }
    tl.fromTo(
      textEl,
      { y: 16, opacity: 0 },
      { y: 0, opacity: 1, duration: 0.4, ease: 'power2.out', clearProps: 'transform' },
      0.08,
    );
  });
});

onUnmounted(() => {
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  mm?.revert();
  mm = null;
});
</script>

<template>
  <!-- Executive Graphite Dark (#0B111E) Approach / Observer Band — Crisp Solid Surface & Cursor Light -->
  <section
    id="approach"
    ref="sectionRef"
    data-showcase-chapter="approach"
    class="scroll-mt-20 relative z-[20] bg-[#0B111E] border-t border-white/[0.10] py-10 md:py-24 lg:py-36 2xl:py-44 text-[#FFFFFF] overflow-clip"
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
        <p
          data-approach-eyebrow
          class="inline-flex items-center gap-2.5 font-sans text-xs sm:text-sm font-medium uppercase tracking-[0.16em] text-[#38BDF8]"
        >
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
  </section>
</template>
