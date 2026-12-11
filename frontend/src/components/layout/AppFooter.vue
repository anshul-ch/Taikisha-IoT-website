<script setup lang="ts">
import { nextTick } from 'vue';
import { RouterLink, useRoute, useRouter } from 'vue-router';
import BrandLogo from '@/components/common/BrandLogo.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import { scrollToTarget } from '@/composables/useLenisScroll';

const router = useRouter();
const route = useRoute();
const { company, products, research } = useSiteContent();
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
  <!-- Executive Graphite Dark (#0B111E) 4-Column Footer — Crisp White & #E2E8F0, Generous Right Padding for Scroll Ruler -->
  <footer
    data-lower-section="footer"
    class="relative z-[20] bg-[#0B111E] text-[#E2E8F0] overflow-x-clip"
  >
    <div
      data-hairline-draw
      class="absolute top-0 inset-x-0 h-px bg-white/15 origin-left"
      aria-hidden="true"
    />
    <div class="taikisha-container py-10 md:py-16 md:pr-12 lg:pr-16">
      <div class="grid grid-cols-2 md:grid-cols-[1.5fr_1fr_1fr_1.3fr] gap-7 md:gap-10">
        <!-- Column 1: Brand & Engineering Center -->
        <div data-lower-reveal class="col-span-2 md:col-span-1 space-y-3.5">
          <RouterLink to="/" class="inline-flex items-center" aria-label="Taikisha India Home">
            <BrandLogo variant="dark" />
          </RouterLink>
          <p class="text-sm sm:text-base text-[#E2E8F0] leading-relaxed max-w-sm">
            In-house Industrial IoT platforms, Visual AI, On-Premise AI, spatial digital twins, and
            Physical AI engineered by Taikisha India.
          </p>
          <div class="space-y-0.5 text-xs sm:text-sm font-medium text-[#FFFFFF]">
            <p>{{ company.location }}</p>
            <p class="text-[#E2E8F0]">{{ company.department }}</p>
          </div>
        </div>

        <!-- Column 2: Products (Side-by-Side with Research on Mobile in 2-Column Grid) -->
        <div data-lower-reveal class="col-span-1">
          <h3 class="font-sans text-xs sm:text-sm font-medium uppercase tracking-[0.14em] text-[#FFFFFF]">
            Products
          </h3>
          <ul class="mt-3 sm:mt-4 space-y-2.5 sm:space-y-3 text-sm sm:text-base">
            <li v-for="mod in products" :key="mod.id">
              <RouterLink
                :to="mod.routePath"
                class="group inline-flex flex-wrap items-baseline gap-1 text-[#E2E8F0] hover:text-[#FFFFFF] transition-colors"
              >
                <span class="font-semibold text-[#FFFFFF] group-hover:text-[#38BDF8] transition-colors">{{ mod.name }}</span>
                <span class="hidden sm:inline text-sm text-[#E2E8F0]">({{ mod.shortTitle }})</span>
              </RouterLink>
            </li>
          </ul>
        </div>

        <!-- Column 3: Research & Platform (Side-by-Side with Products on Mobile) -->
        <div data-lower-reveal class="col-span-1">
          <h3 class="font-sans text-xs sm:text-sm font-medium uppercase tracking-[0.14em] text-[#FFFFFF]">
            Research
          </h3>
          <ul class="mt-3 sm:mt-4 space-y-2.5 sm:space-y-3 text-sm sm:text-base">
            <li v-for="mod in research" :key="mod.id">
              <RouterLink
                :to="mod.routePath"
                class="group inline-flex flex-wrap items-baseline gap-1 text-[#E2E8F0] hover:text-[#FFFFFF] transition-colors"
              >
                <span class="font-semibold text-[#FFFFFF] group-hover:text-[#38BDF8] transition-colors">{{ mod.name }}</span>
                <span class="hidden sm:inline text-sm text-[#E2E8F0]">({{ mod.shortTitle }})</span>
              </RouterLink>
            </li>
            <li>
              <button
                type="button"
                class="font-medium text-[#E2E8F0] hover:text-[#FFFFFF] transition-colors text-left"
                @click="jumpToHomeSection('approach')"
              >
                Approach
              </button>
            </li>
            <li>
              <button
                type="button"
                class="font-medium text-[#E2E8F0] hover:text-[#FFFFFF] transition-colors text-left"
                @click="jumpToHomeSection('architecture')"
              >
                Architecture
              </button>
            </li>
          </ul>
        </div>

        <!-- Column 4: Connect -->
        <div data-lower-reveal class="col-span-2 md:col-span-1">
          <h3 class="font-sans text-xs sm:text-sm font-medium uppercase tracking-[0.14em] text-[#FFFFFF]">
            Connect
          </h3>
          <ul class="mt-3 sm:mt-4 space-y-2.5 sm:space-y-3 text-sm sm:text-base">
            <li>
              <button
                type="button"
                class="font-medium text-[#E2E8F0] hover:text-[#FFFFFF] transition-colors text-left"
                @click="jumpToHomeSection('contact')"
              >
                Contact Us
              </button>
            </li>
            <li>
              <a
                :href="`mailto:${company.contactEmail}`"
                class="font-semibold text-[#38BDF8] hover:text-[#FFFFFF] hover:underline underline-offset-4 transition-colors break-all sm:break-normal"
              >
                {{ company.contactEmail }}
              </a>
            </li>
            <li class="text-[#E2E8F0]">
              Gurugram HQ, India
            </li>
          </ul>
        </div>
      </div>

      <!-- Hairline Bottom Bar (Only Place for Privacy Policy & Terms of Use, Zero Back-to-Top Button) -->
      <div class="mt-12 pt-6 border-t border-white/15 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-sm text-[#E2E8F0]">
        <p>© {{ currentYear }} {{ company.legalName }}</p>
        <div class="flex items-center gap-3">
          <RouterLink to="/privacy" class="hover:text-[#FFFFFF] transition-colors">
            Privacy Policy
          </RouterLink>
          <span aria-hidden="true">·</span>
          <RouterLink to="/terms" class="hover:text-[#FFFFFF] transition-colors">
            Terms of Use
          </RouterLink>
        </div>
      </div>
    </div>
  </footer>
</template>
