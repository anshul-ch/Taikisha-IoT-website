<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

interface ManifestoWord {
  text: string;
  accent?: boolean;
}

const STATEMENT_WORDS: ManifestoWord[] = [
  { text: 'Industrial' },
  { text: 'intelligence' },
  { text: 'belongs' },
  { text: 'inside' },
  { text: 'the' },
  { text: 'plant' },
  { text: '—' },
  { text: 'not' },
  { text: 'locked' },
  { text: 'in' },
  { text: 'external' },
  { text: 'clouds.' },
  { text: 'We' },
  { text: 'engineer' },
  { text: 'SCADA,', accent: true },
  { text: 'visual' },
  { text: 'AI,', accent: true },
  { text: 'on-premise' },
  { text: 'copilots,', accent: true },
  { text: 'spatial' },
  { text: 'twins,' },
  { text: 'and' },
  { text: 'autonomous' },
  { text: 'robotics' },
  { text: 'built' },
  { text: 'in-house' },
  { text: 'by' },
  { text: 'Taikisha' },
  { text: 'India.', accent: true },
];

const sectionRef = ref<HTMLElement | null>(null);
const textRef = ref<HTMLElement | null>(null);
let ctx: gsap.Context | null = null;

onMounted(() => {
  const section = sectionRef.value;
  const textEl = textRef.value;
  if (!section || !textEl) return;

  const words = Array.from(textEl.querySelectorAll<HTMLElement>('.manifesto-word'));
  if (!words.length) return;

  if (prefersReducedMotionNow()) {
    gsap.set(words, { opacity: 1 });
    return;
  }

  ctx = gsap.context(() => {
    gsap.set(words, { opacity: 0.15 });

    gsap.to(words, {
      opacity: 1,
      stagger: 0.08,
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
  ctx?.revert();
  ctx = null;
});
</script>

<template>
  <!-- Pure Apple White (#FFFFFF) Scroll-Scrubbed Editorial Manifesto Band -->
  <section
    id="manifesto"
    ref="sectionRef"
    class="relative bg-white text-[#1D1D1F] border-b border-black/[0.07] py-28 sm:py-36 lg:py-44"
    aria-label="Taikisha India IoT Engineering Manifesto"
  >
    <div class="taikisha-container relative z-10">
      <div class="max-w-5xl mx-auto text-center space-y-8">
        <p class="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-[#2678C5]">
          BUILT FOR THE FACTORY FLOOR
        </p>

        <p
          ref="textRef"
          class="font-display font-semibold tracking-[-0.03em] leading-[1.16]"
          style="font-size: clamp(1.75rem, 3.6vw, 3.4rem);"
        >
          <span
            v-for="(word, idx) in STATEMENT_WORDS"
            :key="`${idx}-${word.text}`"
            class="manifesto-word inline-block mr-[0.28em]"
            :class="word.accent ? 'text-[#2678C5]' : 'text-[#1D1D1F]'"
          >
            {{ word.text }}
          </span>
        </p>
      </div>
    </div>
  </section>
</template>
