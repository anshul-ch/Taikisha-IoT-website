<script setup lang="ts">
import { onErrorCaptured, ref } from 'vue';

const hasError = ref(false);
const errorSummary = ref('');

onErrorCaptured((err) => {
  hasError.value = true;
  errorSummary.value = err instanceof Error ? err.message : 'An unexpected display error occurred.';
  if (import.meta.env.DEV) {
    console.error('[ErrorBoundary]', err);
  }
  return false;
});

function handleReset(): void {
  hasError.value = false;
  errorSummary.value = '';
}
</script>

<template>
  <div
    v-if="hasError"
    role="alert"
    class="taikisha-container py-24 flex items-center justify-center"
  >
    <div class="max-w-lg w-full corporate-card p-8 border-t-4 border-t-[#2678C5] text-center">
      <p class="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
        Display Recovery
      </p>
      <h2 class="mt-3 text-xl font-bold text-[#0F172A]">
        This section encountered a temporary rendering issue.
      </h2>
      <p class="mt-2 text-sm text-[#475569]">
        {{ errorSummary }}
      </p>
      <button
        type="button"
        class="mt-6 btn-taikisha text-sm"
        @click="handleReset"
      >
        Reload View
      </button>
    </div>
  </div>
  <slot v-else />
</template>
