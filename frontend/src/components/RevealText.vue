<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { isDesktopViewportNow, prefersReducedMotionNow } from '@/composables/useWebGLSupport';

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
  /** When true, parent section's unified GSAP timeline controls entrance (no competing ScrollTrigger) */
  managed?: boolean;
  delay?: number;
  start?: string;
  stagger?: number;
  duration?: number;
}

const props = withDefaults(defineProps<Props>(), {
  tag: 'h2',
  immediate: false,
  sticky: false,
  managed: false,
  delay: 0,
  start: 'top 88%',
  stagger: 0.06,
  duration: 0.65,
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

  if (props.managed || prefersReducedMotionNow()) {
    gsap.set(lineEls, {
      yPercent: 0,
      opacity: 1,
      clearProps: 'transform,filter',
    });
    return;
  }

  const mobile = !isDesktopViewportNow();
  const effectiveDuration = mobile ? Math.min(0.4, props.duration) : props.duration;

  ctx = gsap.context(() => {
    gsap.set(lineEls, { yPercent: mobile ? 36 : 105, opacity: 0 });

    const targetVars: gsap.TweenVars = {
      yPercent: 0,
      opacity: 1,
      duration: effectiveDuration,
      ease: mobile ? 'power2.out' : 'power3.out',
      stagger: mobile ? 0.04 : props.stagger,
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
        once: false,
        toggleActions: 'play none none reverse',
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
