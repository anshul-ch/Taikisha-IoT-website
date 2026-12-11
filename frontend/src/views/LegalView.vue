<script setup lang="ts">
import { computed } from 'vue';
import { RouterLink } from 'vue-router';
import { useSiteContent } from '@/composables/useSiteContent';

interface Props {
  documentType: 'privacy' | 'terms';
}

const props = defineProps<Props>();
const { company } = useSiteContent();
const isPrivacy = computed(() => props.documentType === 'privacy');
</script>

<template>
  <div class="py-16 md:py-24">
    <div class="max-w-4xl mx-auto px-6 md:px-12">
      <div class="corporate-card p-8 md:p-10">
        <div class="mb-8 flex items-center justify-between gap-4 border-b border-[#E2E8F0] pb-5">
          <RouterLink
            to="/"
            class="inline-flex items-center gap-1.5 font-sans text-sm font-medium text-[#2678C5] hover:underline"
          >
            <span aria-hidden="true">←</span>
            <span>Back to Home</span>
          </RouterLink>

          <div class="flex items-center gap-3 font-sans text-sm font-medium">
            <RouterLink
              to="/privacy"
              :class="isPrivacy ? 'text-[#2678C5]' : 'text-[#64748B] hover:text-[#0F172A]'"
            >
              Privacy Policy
            </RouterLink>
            <span class="text-slate-300">|</span>
            <RouterLink
              to="/terms"
              :class="!isPrivacy ? 'text-[#2678C5]' : 'text-[#64748B] hover:text-[#0F172A]'"
            >
              Terms of Use
            </RouterLink>
          </div>
        </div>

        <article v-if="isPrivacy" class="space-y-8">
          <div>
            <p class="font-sans text-xs font-medium uppercase tracking-[0.14em] text-[#2678C5]">
              Data Governance · DPDP Act (India) &amp; GDPR Aligned
            </p>
            <h1 class="mt-2 font-display text-fluid-h2 font-bold text-[#0F172A]">Privacy Policy</h1>
            <p class="mt-2 font-sans text-xs font-normal text-[#64748B]">
              Effective Date: 2026 · Controller: {{ company.legalName }}
            </p>
          </div>

          <section class="space-y-3 text-sm sm:text-base text-[#475569] leading-relaxed">
            <h2 class="text-lg font-bold text-[#0F172A]">1. Scope &amp; Purpose Limitation</h2>
            <p>
              {{ company.legalName }} ({{ company.department }}) processes business contact
              details submitted voluntarily through our Executive Connect form—specifically your full
              name, organization, corporate email address, optional phone number, selected interest
              area, and inquiry scope—solely to respond to your engineering or demonstration request.
            </p>
          </section>

          <section class="space-y-3 text-sm sm:text-base text-[#475569] leading-relaxed">
            <h2 class="text-lg font-bold text-[#0F172A]">2. Zero Third-Party Tracking &amp; Self-Hosted Delivery</h2>
            <p>
              This website is engineered with strict corporate privacy restraint: typography and 3D
              WebGL decoder assets are 100% self-hosted without external marketing trackers, third-party
              advertising cookies, or cross-site behavioral analytics.
            </p>
          </section>

          <section class="space-y-3 text-sm sm:text-base text-[#475569] leading-relaxed">
            <h2 class="text-lg font-bold text-[#0F172A]">3. Security, Redacted Audit Logs &amp; Retention</h2>
            <p>
              All API traffic is encrypted in transit via HTTPS/TLS. Operational security logs record
              request trace identifiers, inquiry reference IDs, and redacted email domains only—never
              plain-text credentials or unsolicited message dumps.
            </p>
          </section>

          <section class="space-y-3 text-sm sm:text-base text-[#475569] leading-relaxed">
            <h2 class="text-lg font-bold text-[#0F172A]">4. Your Rights (DPDP Act 2023 &amp; GDPR)</h2>
            <p>
              Under India’s Digital Personal Data Protection (DPDP) Act and applicable international
              frameworks including the EU GDPR, you have the right to request access, correction,
              withdrawal of consent, or erasure of your business contact details at any time by
              emailing
              <a :href="`mailto:${company.contactEmail}`" class="font-semibold text-[#2678C5] hover:underline">
                {{ company.contactEmail }}
              </a>
              with your inquiry reference ID.
            </p>
          </section>
        </article>

        <article v-else class="space-y-8">
          <div>
            <p class="font-sans text-xs font-medium uppercase tracking-[0.14em] text-[#2678C5]">
              Corporate Legal Notice
            </p>
            <h1 class="mt-2 font-display text-fluid-h2 font-bold text-[#0F172A]">Terms of Use</h1>
            <p class="mt-2 font-sans text-xs font-normal text-[#64748B]">
              Effective Date: 2026 · {{ company.legalName }}
            </p>
          </div>

          <section class="space-y-3 text-sm sm:text-base text-[#475569] leading-relaxed">
            <h2 class="text-lg font-bold text-[#0F172A]">1. Informational Showcase</h2>
            <p>
              All product demonstrations, interactive simulations (including i-TIPS telemetry previews,
              i-Vision workflow diagrams, i-Assist conversation previews, XR 3D spatial walkthroughs,
              and Physical AI 3D simulations), and capability descriptions on this site are provided for
              executive overview and architectural discussion. Final plant specifications are governed
              exclusively by executed commercial statements of work.
            </p>
          </section>

          <section class="space-y-3 text-sm sm:text-base text-[#475569] leading-relaxed">
            <h2 class="text-lg font-bold text-[#0F172A]">2. Intellectual Property</h2>
            <p>
              Taikisha brand marks, platform names (i-TIPS, i-Vision, i-Assist, Physical AI), visual
              layouts, and original engineering materials remain the proprietary intellectual property
              of {{ company.legalName }} and Taikisha Ltd.
            </p>
          </section>

          <section class="space-y-3 text-sm sm:text-base text-[#475569] leading-relaxed">
            <h2 class="text-lg font-bold text-[#0F172A]">3. Acceptable Use &amp; Service Protection</h2>
            <p>
              Automated scraping, denial-of-service attempts, or abuse of the Executive Connect inquiry
              endpoint are prohibited and subject to automated IP rate limiting and security filtering.
            </p>
          </section>
        </article>
      </div>
    </div>
  </div>
</template>
