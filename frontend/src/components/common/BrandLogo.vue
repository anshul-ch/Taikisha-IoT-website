<script setup lang="ts">
import { computed, ref, watch } from 'vue';

interface Props {
  variant?: 'light' | 'dark';
  compact?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  variant: 'light',
  compact: false,
});

const baseUrl = import.meta.env.BASE_URL || '/';
const pngFailed = ref(false);

const isDarkSurface = computed(() => props.variant === 'dark');

const logoSrc = computed(() =>
  isDarkSurface.value
    ? `${baseUrl}assets/logos/taikisha-blue-white.png`
    : `${baseUrl}assets/logos/taikisha-blue-black.png`,
);

watch(logoSrc, () => {
  pngFailed.value = false;
});

function handleImageError(): void {
  pngFailed.value = true;
}
</script>

<template>
  <span class="inline-flex items-center select-none shrink-0">
    <img
      v-if="!pngFailed"
      :src="logoSrc"
      alt="Taikisha India"
      :class="
        isDarkSurface
          ? 'h-9 w-auto object-contain'
          : compact
            ? 'h-7 md:h-8 w-auto object-contain'
            : 'h-8 md:h-9 w-auto object-contain'
      "
      loading="eager"
      decoding="async"
      @error="handleImageError"
    />
    <svg
      v-else
      :class="compact ? 'h-7 w-auto' : 'h-8 sm:h-9 w-auto'"
      viewBox="0 0 214 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="Taikisha India"
    >
      <rect x="0" y="4" width="32" height="32" rx="6" fill="#2678C5" />
      <path d="M7.5 12H24.5V16H18V28.5H14V16H7.5V12Z" fill="#FFFFFF" />
      <rect x="21" y="23.5" width="4.5" height="4.5" rx="1" fill="#38BDF8" />
      <text
        x="43"
        y="22.5"
        :fill="isDarkSurface ? '#FFFFFF' : '#0F172A'"
        font-family="'Space Grotesk', 'Plus Jakarta Sans', system-ui, sans-serif"
        font-size="16.5"
        font-weight="700"
        letter-spacing="0.06em"
      >
        TAIKISHA
      </text>
      <text
        x="43.5"
        y="34"
        :fill="isDarkSurface ? '#38BDF8' : '#2678C5'"
        font-family="'Plus Jakarta Sans', system-ui, sans-serif"
        font-size="8.5"
        font-weight="500"
        letter-spacing="0.2em"
      >
        INDIA · IOT
      </text>
    </svg>
  </span>
</template>
