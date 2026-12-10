<script setup lang="ts">
interface Props {
  variant?: 'overview' | 'products' | 'research' | 'motion';
  accent?: string;
}

withDefaults(defineProps<Props>(), {
  variant: 'products',
  accent: '#2678C5',
});
</script>

<template>
  <!-- Subtle Floating Minimalist 1px IoT Vector Watermarks in Outer Margins (0.06 Opacity) -->
  <div
    class="pointer-events-none select-none hidden xl:block absolute inset-0 overflow-hidden z-[1]"
    aria-hidden="true"
  >
    <!-- Top-Left Outer Margin Technical Icon -->
    <svg
      class="absolute left-5 top-24 w-24 h-24 opacity-[0.06] watermark-breathe"
      viewBox="0 0 96 96"
      fill="none"
      :stroke="accent"
      stroke-width="1.25"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <template v-if="variant === 'overview'">
        <rect x="24" y="24" width="48" height="48" rx="8" />
        <rect x="36" y="36" width="24" height="24" rx="4" />
        <path d="M36 12v12M48 12v12M60 12v12M36 72v12M48 72v12M60 72v12M12 36h12M12 48h12M12 60h12M72 36h12M72 48h12M72 60h12" />
      </template>
      <template v-else-if="variant === 'products'">
        <path d="M12 52h18l10-26 16 48 10-22h18" />
        <circle cx="48" cy="48" r="38" stroke-dasharray="4 6" />
      </template>
      <template v-else-if="variant === 'research'">
        <path d="M48 12l30 17v38L48 84 18 67V29l30-17z" />
        <path d="M48 48l30-19M48 48v36M48 48L18 29" />
      </template>
      <template v-else>
        <circle cx="26" cy="70" r="8" />
        <circle cx="48" cy="36" r="8" />
        <circle cx="74" cy="24" r="6" />
        <path d="M31 63l13-20M55 32l13-6M16 80h64" />
      </template>
    </svg>

    <!-- Bottom-Right Outer Margin Technical Icon -->
    <svg
      class="absolute right-6 bottom-20 w-28 h-28 opacity-[0.06] animate-motif-drift"
      viewBox="0 0 96 96"
      fill="none"
      :stroke="accent"
      stroke-width="1.2"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <template v-if="variant === 'overview'">
        <path d="M48 14l28 12v22c0 18-12 30-28 36-16-6-28-18-28-36V26l28-12z" />
        <path d="M36 48l8 8 16-18" />
      </template>
      <template v-else-if="variant === 'products'">
        <path d="M16 32V20a4 4 0 0 1 4-4h12M64 16h12a4 4 0 0 1 4 4v12M80 64v12a4 4 0 0 1-4 4H64M32 80H20a4 4 0 0 1-4-4V64" />
        <circle cx="48" cy="48" r="14" />
        <path d="M48 26v8M48 62v8M26 48h8M62 48h8" />
      </template>
      <template v-else-if="variant === 'research'">
        <rect x="14" y="30" width="68" height="36" rx="12" />
        <circle cx="34" cy="48" r="8" />
        <circle cx="62" cy="48" r="8" />
        <path d="M42 48h12" />
      </template>
      <template v-else>
        <circle cx="48" cy="48" r="32" stroke-dasharray="6 5" />
        <circle cx="48" cy="48" r="16" />
        <path d="M48 8v12M48 76v12M8 48h12M76 48h12" />
      </template>
    </svg>
  </div>
</template>

<style scoped>
@keyframes watermarkBreathe {
  0%,
  100% {
    opacity: 0.05;
    transform: scale(1);
  }
  50% {
    opacity: 0.07;
    transform: scale(1.025);
  }
}

.watermark-breathe {
  animation: watermarkBreathe 7s ease-in-out infinite;
  transform-origin: center;
}

@media (prefers-reduced-motion: reduce) {
  .watermark-breathe {
    animation: none;
    opacity: 0.06;
  }
}
</style>
