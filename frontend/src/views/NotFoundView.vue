<script setup lang="ts">
import { RouterLink } from 'vue-router';
</script>

<template>
  <section class="py-24 md:py-32">
    <div class="taikisha-container flex flex-col items-center text-center">
      <div class="max-w-lg corporate-card p-8 sm:p-10 border-t-4 border-t-[#2678C5] space-y-5">
        <p class="font-sans text-xs font-medium uppercase tracking-[0.18em] text-[#2678C5] tabular-nums">
          Error 404
        </p>
        <h1 class="font-display text-fluid-h2 font-bold text-[#0F172A]">
          Page Not Found
        </h1>
        <p class="text-sm sm:text-base lg:text-lg text-[#475569] leading-relaxed">
          The requested page does not exist or has moved within the Taikisha India IoT platform.
        </p>
        <div class="pt-2">
          <RouterLink to="/" class="btn-taikisha text-xs sm:text-sm">
            <span>Return to Home</span>
            <span class="btn-arrow" aria-hidden="true">→</span>
          </RouterLink>
        </div>
      </div>
    </div>
  </section>
</template>
