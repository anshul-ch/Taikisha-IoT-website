<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

export interface RevealLineSpec {
  text: string;
  class?: string;
}

interface Props {
  lines: Array<string | RevealLineSpec>;
  tag?: 'h1' | 'h2' | 'h3' | 'p' | 'div';
  immediate?: boolean;
  /** Keep text at opacity 1 across long CSS position:sticky tracks instead of reversing mid-track */
  sticky?: boolean;
  delay?: number;
  start?: string;
  stagger?: number;
  duration?: number;
}

const props = withDefaults(defineProps<Props>(), {
  tag: 'h2',
  immediate: false,
  sticky: false,
  delay: 0,
  start: 'top 85%',
  stagger: 0.08,
  duration: 0.95,
});

const rootRef = ref<HTMLElement | null>(null);
let ctx: gsap.Context | null = null;
let rafId: number | null = null;

const normalizedLines = computed<RevealLineSpec[]>(() =>
  props.lines.map((line) => (typeof line === 'string' ? { text: line } : line)),
);

onMounted(() => {
  const el = rootRef.value;
  if (!el) return;

  const lineEls = Array.from(el.querySelectorAll<HTMLElement>('.reveal-line'));
  if (!lineEls.length) return;

  if (prefersReducedMotionNow()) {
    gsap.set(lineEls, {
      yPercent: 0,
      opacity: 1,
      clearProps: 'transform,filter',
    });
    return;
  }

  ctx = gsap.context(() => {
    gsap.set(lineEls, { yPercent: 115, opacity: 0 });

    const targetVars: gsap.TweenVars = {
      yPercent: 0,
      opacity: 1,
      duration: props.duration,
      ease: 'power4.out',
      stagger: props.stagger,
      delay: props.delay,
      clearProps: 'transform,filter',
    };

    if (props.immediate) {
      rafId = window.requestAnimationFrame(() => {
        gsap.to(lineEls, targetVars);
      });
      return;
    }

    gsap.to(lineEls, {
      ...targetVars,
      scrollTrigger: {
        trigger: el,
        start: props.start,
        end: props.sticky ? 'bottom top' : 'bottom 8%',
        toggleActions: props.sticky ? 'play none none reverse' : 'play reverse play reverse',
        invalidateOnRefresh: true,
      },
    });
  }, el);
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
  <component :is="tag" ref="rootRef">
    <span
      v-for="(line, idx) in normalizedLines"
      :key="`${idx}-${line.text}`"
      class="block overflow-hidden pb-[0.06em] -mb-[0.06em]"
    >
      <span class="reveal-line inline-block" :class="line.class">
        {{ line.text }}
      </span>
    </span>
  </component>
</template>
