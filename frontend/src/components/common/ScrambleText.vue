<script setup lang="ts">
import { onUnmounted, ref, watch } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

interface Props {
  text: string;
  durationMs?: number;
}

const props = withDefaults(defineProps<Props>(), {
  durationMs: 320,
});

const GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/_+#';
const displayText = ref(props.text);
const isScrambling = ref(false);
let rafId: number | null = null;

watch(
  () => props.text,
  (next) => {
    stopScramble();
    displayText.value = next;
  },
);

function stopScramble(): void {
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  isScrambling.value = false;
}

function trigger(): void {
  if (typeof window === 'undefined' || prefersReducedMotionNow()) {
    displayText.value = props.text;
    return;
  }

  stopScramble();
  const target = props.text;
  const start = window.performance.now();
  isScrambling.value = true;

  const step = (now: number) => {
    const elapsed = now - start;
    const progress = Math.min(1, elapsed / props.durationMs);
    const settledCount = Math.floor(progress * target.length);

    let out = '';
    for (let i = 0; i < target.length; i += 1) {
      const ch = target[i];
      if (ch === ' ' || i < settledCount) {
        out += ch;
      } else {
        out += GLYPHS[Math.floor(Math.random() * GLYPHS.length)];
      }
    }

    displayText.value = out;

    if (progress < 1) {
      rafId = window.requestAnimationFrame(step);
    } else {
      displayText.value = target;
      isScrambling.value = false;
      rafId = null;
    }
  };

  rafId = window.requestAnimationFrame(step);
}

onUnmounted(() => {
  stopScramble();
});

defineExpose({ trigger });
</script>

<template>
  <!-- Stable width overlay so glyph cycling never causes layout shift -->
  <span
    class="relative inline-grid place-items-center"
    @mouseenter="trigger"
    @focus="trigger"
  >
    <span class="col-start-1 row-start-1 invisible select-none" aria-hidden="true">
      {{ text }}
    </span>
    <span
      class="col-start-1 row-start-1 whitespace-nowrap"
      :class="isScrambling ? 'font-sans font-medium tracking-[0.02em] tabular-nums' : ''"
    >
      {{ displayText }}
    </span>
  </span>
</template>
