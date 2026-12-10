<script setup lang="ts">
import { computed, nextTick } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import TipsVisual from '@/components/visuals/TipsVisual.vue';
import VisionVisual from '@/components/visuals/VisionVisual.vue';
import AssistVisual from '@/components/visuals/AssistVisual.vue';
import XrInterior3D from '@/components/visuals/XrInterior3D.vue';
import MotionVisual from '@/components/visuals/MotionVisual.vue';
import { ALL_MODULES, MODULE_MAP, type ModuleId } from '@/data/siteContent';
import { scrollToTarget } from '@/composables/useLenisScroll';

interface Props {
  moduleId: ModuleId;
}

const props = defineProps<Props>();
const router = useRouter();

const mod = computed(() => MODULE_MAP[props.moduleId]);
const siblingModules = computed(() => ALL_MODULES.filter((item) => item.id !== props.moduleId));

async function requestBriefing(): Promise<void> {
  await router.push({
    path: '/',
    query: { interest: mod.value.interestArea },
  });
  await nextTick();
  window.setTimeout(() => {
    scrollToTarget('#contact', { offset: -80 });
  }, 140);
}
</script>

<template>
  <div class="py-16 md:py-24">
    <div class="taikisha-container space-y-14">
      <div class="flex flex-wrap items-center justify-between gap-4 border-b border-[#E2E8F0] pb-5">
        <nav aria-label="Breadcrumb" class="flex items-center gap-2 font-mono text-xs font-medium text-[#64748B]">
          <RouterLink to="/" class="hover:text-[#2678C5] transition-colors">Home</RouterLink>
          <span aria-hidden="true">/</span>
          <span>{{ mod.category }}</span>
          <span aria-hidden="true">/</span>
          <span class="font-semibold text-[#0F172A]">{{ mod.name }}</span>
        </nav>

        <RouterLink
          to="/"
          class="inline-flex items-center gap-1.5 font-mono text-xs font-semibold text-[#2678C5] hover:underline"
        >
          <span aria-hidden="true">←</span>
          <span>Back to Executive Overview</span>
        </RouterLink>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-start">
        <div class="lg:col-span-5 corporate-card p-8 space-y-5">
          <p class="section-kicker">
            <span>{{ mod.category }} · Technical Brief</span>
          </p>

          <h1 class="text-2xl/[1.18] sm:text-3xl/[1.18] font-bold text-[#0F172A]">
            <span :style="{ color: mod.accent }">{{ mod.name }}</span> — {{ mod.shortTitle }}
          </h1>

          <p class="text-base/[1.6] text-[#475569]">
            {{ mod.phase2Overview }}
          </p>

          <div class="rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] p-4 text-xs/[1.6] text-[#475569]">
            <strong class="text-[#0F172A]">Phase-2 Deep-Dive Portal:</strong> Full interactive case
            studies, engineering datasheets, and benchmark architecture packs are prepared for
            qualified plant discussions.
          </div>

          <div class="pt-2 flex flex-wrap items-center gap-3">
            <button
              type="button"
              class="btn-taikisha text-sm"
              @click="requestBriefing"
            >
              <span>Request {{ mod.name }} Briefing</span>
              <span class="btn-arrow" aria-hidden="true">→</span>
            </button>
            <RouterLink to="/" class="btn-taikisha-outline text-sm">
              Explore Full Suite
            </RouterLink>
          </div>
        </div>

        <div class="lg:col-span-7">
          <div class="spotlight-frame">
            <div class="spotlight-frame-inner">
              <TipsVisual v-if="mod.id === 'i-tips'" />
              <VisionVisual v-else-if="mod.id === 'i-vision'" />
              <AssistVisual v-else-if="mod.id === 'i-assist'" />
              <div v-else-if="mod.id === 'xr'" class="h-[460px] sm:h-[500px]">
                <XrInterior3D :scroll-progress="0.45" :expansion="0" />
              </div>
              <MotionVisual v-else wide />
            </div>
          </div>
        </div>
      </div>

      <div class="space-y-6">
        <h2 class="text-2xl/[1.18] font-bold text-[#0F172A]">Core Architecture Highlights</h2>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div v-for="point in mod.architecturePoints" :key="point.title" class="rounded-2xl bg-white border border-[#E2E8F0] p-6 space-y-2 shadow-sm">
            <h3 class="text-base/[1.18] font-bold text-[#0F172A]">{{ point.title }}</h3>
            <p class="text-sm/[1.6] text-[#475569]">{{ point.detail }}</p>
          </div>
        </div>
      </div>

      <div class="corporate-card overflow-hidden">
        <div class="px-6 py-4 border-b border-[#E2E8F0] bg-[#F8FAFC]">
          <h2 class="font-mono text-xs font-bold uppercase tracking-[0.14em] text-[#0F172A]">
            Industrial Deployment Profile
          </h2>
        </div>
        <dl class="divide-y divide-[#E2E8F0]">
          <div
            v-for="row in mod.deploymentProfile"
            :key="row.label"
            class="px-6 py-4 grid grid-cols-1 sm:grid-cols-3 gap-2 text-sm"
          >
            <dt class="font-mono text-xs uppercase tracking-wider font-semibold text-[#64748B]">
              {{ row.label }}
            </dt>
            <dd class="sm:col-span-2 font-medium text-[#0F172A]">{{ row.value }}</dd>
          </div>
        </dl>
      </div>

      <div class="pt-4 border-t border-[#E2E8F0]">
        <p class="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#64748B]">
          Continue Exploring Taikisha India IoT
        </p>
        <div class="mt-4 flex flex-wrap gap-2.5">
          <RouterLink
            v-for="other in siblingModules"
            :key="other.id"
            :to="other.routePath"
            class="min-h-[42px] px-4 rounded-lg border border-[#E2E8F0] bg-white hover:border-[#2678C5] text-xs font-semibold text-[#0F172A] inline-flex items-center gap-2 transition-colors"
          >
            <span class="w-2 h-2 rounded-[2px]" :style="{ backgroundColor: other.accent }" />
            <span>{{ other.fullTitle }}</span>
          </RouterLink>
        </div>
      </div>
    </div>
  </div>
</template>
