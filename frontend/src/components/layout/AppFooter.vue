<script setup lang="ts">
import { nextTick } from 'vue';
import { RouterLink, useRoute, useRouter } from 'vue-router';
import BrandLogo from '@/components/common/BrandLogo.vue';
import {
  COMPANY_INFO,
  PRODUCT_MODULES,
  RESEARCH_MODULES,
} from '@/data/siteContent';
import { scrollToTarget } from '@/composables/useLenisScroll';

const router = useRouter();
const route = useRoute();
const currentYear = new Date().getFullYear();

async function jumpToHomeSection(sectionId: string): Promise<void> {
  if (route.path !== '/') {
    await router.push('/');
    await nextTick();
    window.setTimeout(() => {
      scrollToTarget(`#${sectionId}`, { offset: -80, duration: 0.95 });
    }, 140);
  } else {
    scrollToTarget(`#${sectionId}`, { offset: -80, duration: 0.95 });
  }
}
</script>

<template>
  <!-- Pure Neutral Carbon Dark (#09090B) 4-Column Footer with taikisha-blue-white.png (NO Back-to-Top Button) -->
  <footer class="relative z-20 bg-[#09090B] text-[#A1A1AA] border-t border-white/[0.08]">
    <div class="taikisha-container py-16">
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-10 lg:gap-8">
        <!-- Column 1: Brand & Engineering Centers -->
        <div class="lg:col-span-4 space-y-4">
          <RouterLink to="/" class="inline-flex items-center" aria-label="Taikisha India Home">
            <BrandLogo variant="dark" />
          </RouterLink>
          <p class="text-sm text-[#A1A1AA] leading-relaxed max-w-sm">
            In-house industrial IoT platforms, computer vision, spatial digital twins, and applied
            robotics engineered by Taikisha India.
          </p>
          <div class="space-y-1 text-xs font-medium text-[#FAFAFA]">
            <p>Gurugram HQ (NCR) · Pune Branch, India</p>
            <p class="text-[#A1A1AA]">{{ COMPANY_INFO.department }}</p>
          </div>
        </div>

        <!-- Column 2: Products -->
        <div class="lg:col-span-3">
          <h3 class="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#FAFAFA]">
            Products
          </h3>
          <ul class="mt-4 space-y-3 text-sm">
            <li v-for="mod in PRODUCT_MODULES" :key="mod.id">
              <RouterLink
                :to="mod.routePath"
                class="group inline-flex flex-wrap items-baseline gap-1 text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors"
              >
                <span class="font-semibold text-[#FAFAFA] group-hover:text-[#2678C5] transition-colors">{{ mod.name }}</span>
                <span class="text-xs text-[#71717A]">({{ mod.shortTitle }})</span>
              </RouterLink>
            </li>
          </ul>
        </div>

        <!-- Column 3: Research & Architecture -->
        <div class="lg:col-span-3">
          <h3 class="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#FAFAFA]">
            Research &amp; Architecture
          </h3>
          <ul class="mt-4 space-y-3 text-sm">
            <li v-for="mod in RESEARCH_MODULES" :key="mod.id">
              <RouterLink
                :to="mod.routePath"
                class="group inline-flex flex-wrap items-baseline gap-1 text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors"
              >
                <span class="font-semibold text-[#FAFAFA] group-hover:text-[#2678C5] transition-colors">{{ mod.name }}</span>
                <span class="text-xs text-[#71717A]">({{ mod.shortTitle }})</span>
              </RouterLink>
            </li>
            <li>
              <button
                type="button"
                class="font-medium text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors text-left"
                @click="jumpToHomeSection('overview')"
              >
                Overview
              </button>
            </li>
            <li>
              <button
                type="button"
                class="font-medium text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors text-left"
                @click="jumpToHomeSection('architecture')"
              >
                Modular Architecture
              </button>
            </li>
          </ul>
        </div>

        <!-- Column 4: Connect & Legal -->
        <div class="lg:col-span-2">
          <h3 class="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#FAFAFA]">
            Connect &amp; Legal
          </h3>
          <ul class="mt-4 space-y-3 text-sm">
            <li>
              <button
                type="button"
                class="font-medium text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors text-left"
                @click="jumpToHomeSection('contact')"
              >
                Contact Us
              </button>
            </li>
            <li>
              <a
                :href="`mailto:${COMPANY_INFO.contactEmail}`"
                class="font-medium text-[#2678C5] hover:text-[#FAFAFA] hover:underline underline-offset-4 transition-colors break-all"
              >
                {{ COMPANY_INFO.contactEmail }}
              </a>
            </li>
            <li>
              <RouterLink
                to="/privacy"
                class="text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors"
              >
                Privacy Policy
              </RouterLink>
            </li>
            <li>
              <RouterLink
                to="/terms"
                class="text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors"
              >
                Terms of Use
              </RouterLink>
            </li>
          </ul>
        </div>
      </div>

      <!-- Grounded Bottom Legal Bar (Zero Back-to-Top Button) -->
      <div class="mt-12 pt-6 border-t border-white/[0.08] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs text-[#71717A]">
        <p>© {{ currentYear }} {{ COMPANY_INFO.legalName }}</p>
        <div class="flex items-center gap-2.5">
          <RouterLink to="/privacy" class="hover:text-[#FAFAFA] transition-colors">
            Privacy Policy
          </RouterLink>
          <span aria-hidden="true">·</span>
          <RouterLink to="/terms" class="hover:text-[#FAFAFA] transition-colors">
            Terms of Use
          </RouterLink>
        </div>
      </div>
    </div>
  </footer>
</template>
