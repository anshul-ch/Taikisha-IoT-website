<script setup lang="ts">
export interface ToastPayload {
  title: string;
  message: string;
  tone?: 'success' | 'info' | 'warning';
}

interface Props {
  toast: ToastPayload | null;
}

defineProps<Props>();

const emit = defineEmits<{
  (e: 'dismiss'): void;
}>();
</script>

<template>
  <Transition
    enter-active-class="transition duration-200 ease-out"
    enter-from-class="translate-y-4 opacity-0"
    enter-to-class="translate-y-0 opacity-100"
    leave-active-class="transition duration-150 ease-in"
    leave-from-class="translate-y-0 opacity-100"
    leave-to-class="translate-y-2 opacity-0"
  >
    <div
      v-if="toast"
      role="status"
      aria-live="polite"
      class="fixed bottom-5 right-5 z-50 max-w-sm w-[calc(100vw-2.5rem)] rounded-xl bg-white border border-[#E2E8F0] shadow-elevated p-4 flex items-start gap-3"
      :class="{
        'border-l-4 border-l-[#2678C5]': !toast.tone || toast.tone === 'info',
        'border-l-4 border-l-[#0D9488]': toast.tone === 'success',
        'border-l-4 border-l-[#D97706]': toast.tone === 'warning',
      }"
    >
      <div class="flex-1 min-w-0">
        <p class="text-sm font-semibold text-[#0F172A]">{{ toast.title }}</p>
        <p class="mt-0.5 text-xs text-[#475569] leading-relaxed">{{ toast.message }}</p>
      </div>
      <button
        type="button"
        class="shrink-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center rounded-lg text-[#64748B] hover:text-[#0F172A] hover:bg-[#F4F7FB] transition-colors"
        aria-label="Dismiss notification"
        @click="emit('dismiss')"
      >
        <svg class="w-4 h-4" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6">
          <path d="M4 4l8 8M12 4l-8 8" stroke-linecap="round" />
        </svg>
      </button>
    </div>
  </Transition>
</template>
