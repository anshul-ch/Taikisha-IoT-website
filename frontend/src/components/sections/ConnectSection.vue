<script setup lang="ts">
import { computed, inject, onUnmounted, reactive, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import ScrambleText from '@/components/common/ScrambleText.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import {
  COMPANY_INFO,
  INTEREST_AREA_OPTIONS,
  type InterestAreaOption,
} from '@/data/siteContent';
import {
  useInquiryApi,
  type InquiryFormPayload,
  type InquirySuccessResult,
} from '@/composables/useInquiryApi';
import { useTextChoreography } from '@/composables/useTextChoreography';
import type { ToastPayload } from '@/components/common/ToastNotice.vue';

const route = useRoute();
const showToast = inject<(payload: ToastPayload) => void>('showToast');

const { isSubmitting, staticModeDetected, submitInquiry } = useInquiryApi();
const sectionRef = ref<HTMLElement | null>(null);
useTextChoreography(sectionRef);

const contactHeadlineLines: RevealLineSpec[] = [
  { text: "Let's talk.", class: 'text-[#0F172A]' },
];

const emailCopied = ref(false);
let copyTimer: number | null = null;

async function copyContactEmail(): Promise<void> {
  const email = COMPANY_INFO.contactEmail;
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(email);
    } else {
      const textarea = document.createElement('textarea');
      textarea.value = email;
      textarea.setAttribute('readonly', '');
      textarea.style.position = 'fixed';
      textarea.style.opacity = '0';
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand('copy');
      document.body.removeChild(textarea);
    }
    emailCopied.value = true;
    showToast?.({
      title: 'Email Copied',
      message: `${email} copied to your clipboard.`,
      tone: 'success',
    });
    if (copyTimer !== null) window.clearTimeout(copyTimer);
    copyTimer = window.setTimeout(() => {
      emailCopied.value = false;
      copyTimer = null;
    }, 2600);
  } catch {
    showToast?.({
      title: 'Direct Email',
      message: `Reach our team at ${email}`,
      tone: 'info',
    });
  }
}

onUnmounted(() => {
  if (copyTimer !== null) {
    window.clearTimeout(copyTimer);
    copyTimer = null;
  }
});

const form = reactive<InquiryFormPayload>({
  full_name: '',
  company: '',
  work_email: '',
  phone: '',
  interest_area: 'General Inquiry',
  message: '',
  website_url: '',
});

const touched = reactive<Record<string, boolean>>({
  full_name: false,
  company: false,
  work_email: false,
  phone: false,
  message: false,
});

const serverFieldErrors = ref<Record<string, string>>({});
const statusBannerError = ref('');
const fallbackMailtoHref = ref('');
const rateLimitRetrySec = ref<number | null>(null);
const submittedResult = ref<InquirySuccessResult | null>(null);

watch(
  () => route.query.interest,
  (val) => {
    if (typeof val === 'string' && INTEREST_AREA_OPTIONS.includes(val as InterestAreaOption)) {
      form.interest_area = val as InterestAreaOption;
    }
  },
  { immediate: true },
);

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const PHONE_RE = /^[0-9+\-\s]{0,25}$/;

const clientErrors = computed<Record<string, string>>(() => {
  const errs: Record<string, string> = {};
  const nameLen = form.full_name.trim().length;
  if (nameLen < 2 || nameLen > 100) {
    errs.full_name = 'Please enter your full name (2–100 characters).';
  }
  const companyLen = form.company.trim().length;
  if (companyLen < 2 || companyLen > 120) {
    errs.company = 'Please enter your company or organization (2–120 characters).';
  }
  if (!EMAIL_RE.test(form.work_email.trim())) {
    errs.work_email = 'Please enter a valid corporate email address.';
  }
  const phoneVal = form.phone.trim();
  if (phoneVal && (!PHONE_RE.test(phoneVal) || phoneVal.length > 25)) {
    errs.phone = 'Use digits, +, -, or spaces only (max 25 characters).';
  }
  const msgLen = form.message.trim().length;
  if (msgLen < 10 || msgLen > 1500) {
    errs.message = 'Please share a brief overview of your requirements (10–1500 characters).';
  }
  return errs;
});

function fieldError(name: keyof typeof touched): string {
  if (serverFieldErrors.value[name]) {
    return serverFieldErrors.value[name];
  }
  return touched[name] ? clientErrors.value[name] || '' : '';
}

function clearServerError(field: string): void {
  if (serverFieldErrors.value[field]) {
    const next = { ...serverFieldErrors.value };
    delete next[field];
    serverFieldErrors.value = next;
  }
}

async function handleSubmit(): Promise<void> {
  touched.full_name = true;
  touched.company = true;
  touched.work_email = true;
  touched.phone = true;
  touched.message = true;

  statusBannerError.value = '';
  fallbackMailtoHref.value = '';
  rateLimitRetrySec.value = null;
  serverFieldErrors.value = {};

  if (Object.keys(clientErrors.value).length > 0) {
    statusBannerError.value = 'Please review the highlighted fields before submitting.';
    return;
  }

  const outcome = await submitInquiry({ ...form });

  if (outcome.ok && outcome.data) {
    submittedResult.value = outcome.data;
    showToast?.({
      title: `Inquiry Confirmed (${outcome.data.referenceId})`,
      message: 'Our Taikisha India IoT engineering team has received your request.',
      tone: 'success',
    });
    return;
  }

  if (outcome.fieldErrors) serverFieldErrors.value = outcome.fieldErrors;
  if (outcome.rateLimited) rateLimitRetrySec.value = outcome.retryAfterSeconds ?? 60;
  if (outcome.mailtoHref) fallbackMailtoHref.value = outcome.mailtoHref;
  statusBannerError.value =
    outcome.errorMessage || 'We could not complete your request right now.';
}

function resetForm(): void {
  submittedResult.value = null;
  statusBannerError.value = '';
  fallbackMailtoHref.value = '';
  rateLimitRetrySec.value = null;
  serverFieldErrors.value = {};
  form.full_name = '';
  form.company = '';
  form.work_email = '';
  form.phone = '';
  form.message = '';
  form.website_url = '';
  Object.keys(touched).forEach((k) => {
    touched[k] = false;
  });
}
</script>

<template>
  <!-- Crisp White Contact Section (#FFFFFF): "Let's talk." + Copy Email Pill + #F4F7FB Office Cards + FastAPI Form -->
  <section
    id="contact"
    ref="sectionRef"
    class="scroll-mt-20 py-24 md:py-32 bg-white border-t border-[#E2E8F0]"
  >
    <div class="taikisha-container relative z-10 space-y-12">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 xl:gap-14 items-start">
        <!-- Left 5 Cols: "Let's talk." Editorial Lockup + One-Click Copy Email Pill + #F4F7FB Office Cards -->
        <div class="lg:col-span-5 space-y-7">
          <div class="space-y-4">
            <p data-choreo="kicker" class="section-kicker">
              CONTACT US
            </p>
            <RevealText
              tag="h2"
              :lines="contactHeadlineLines"
              class="font-display text-fluid-hero font-bold"
            />
            <p data-choreo="lead" class="text-fluid-lead text-[#475569]">
              Schedule a live platform walkthrough, plant-floor architecture briefing, or on-premise
              pilot scoping session directly with Taikisha India.
            </p>
          </div>

          <!-- One-Click Copy Email Pill + Direct Mailto Action -->
          <div data-choreo="item" class="rounded-2xl bg-[#F4F7FB] border border-[#E2E8F0] p-5 space-y-4">
            <div class="flex items-center justify-between gap-2">
              <span class="font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em] text-[#475569]">
                DIRECT ENGINEERING DESK
              </span>
              <span class="inline-flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#0D9488]">
                <span class="w-1.5 h-1.5 rounded-full bg-[#0D9488]" aria-hidden="true" />
                On-Premise Team
              </span>
            </div>

            <a
              :href="`mailto:${COMPANY_INFO.contactEmail}`"
              class="block font-mono text-base sm:text-lg font-semibold text-[#0F172A] hover:text-[#2678C5] transition-colors break-all"
            >
              {{ COMPANY_INFO.contactEmail }}
            </a>

            <div class="flex flex-wrap items-center gap-2.5 pt-1">
              <button
                type="button"
                class="inline-flex items-center gap-2 min-h-[40px] px-4 rounded-full text-xs font-semibold transition-all duration-200 border"
                :class="
                  emailCopied
                    ? 'bg-[#0D9488] text-white border-[#0D9488]'
                    : 'bg-white text-[#0F172A] border-[#E2E8F0] hover:border-[#2678C5] hover:text-[#2678C5] shadow-xs'
                "
                @click="copyContactEmail"
              >
                <TechIcon :name="emailCopied ? 'check' : 'copy'" size-class="w-3.5 h-3.5" />
                <ScrambleText :text="emailCopied ? 'Email Copied' : 'Copy Email'" />
              </button>

              <a
                :href="`mailto:${COMPANY_INFO.contactEmail}`"
                class="inline-flex items-center gap-1.5 min-h-[40px] px-4 rounded-full bg-[#EEF3F9] text-[#2678C5] hover:bg-[#2678C5] hover:text-white text-xs font-semibold transition-colors"
              >
                <span>Open Mail</span>
                <TechIcon name="arrow-up-right" size-class="w-3.5 h-3.5" />
              </a>
            </div>
          </div>

          <!-- Refined #F4F7FB Gurugram HQ & Pune Branch Cards -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div
              data-choreo="item"
              class="rounded-2xl bg-[#F4F7FB] text-[#0F172A] border border-[#E2E8F0] p-5 flex flex-col justify-between gap-4 hover:border-[#2678C5]/45 transition-colors"
            >
              <div class="flex items-center justify-between gap-2">
                <div
                  class="w-10 h-10 rounded-xl bg-white border border-[#E2E8F0] text-[#2678C5] flex items-center justify-center shrink-0"
                  aria-hidden="true"
                >
                  <TechIcon name="building" size-class="w-4 h-4" />
                </div>
                <span class="font-mono text-[10px] font-semibold uppercase tracking-wider text-[#2678C5]">
                  HQ · NCR
                </span>
              </div>
              <div>
                <p class="font-display text-base font-bold text-[#0F172A]">Gurugram HQ</p>
                <p class="mt-1 text-xs text-[#475569] leading-relaxed">
                  Corporate Headquarters &amp; Core IoT Engineering Center, Haryana
                </p>
              </div>
            </div>

            <div
              data-choreo="item"
              class="rounded-2xl bg-[#F4F7FB] text-[#0F172A] border border-[#E2E8F0] p-5 flex flex-col justify-between gap-4 hover:border-[#0D9488]/45 transition-colors"
            >
              <div class="flex items-center justify-between gap-2">
                <div
                  class="w-10 h-10 rounded-xl bg-white border border-[#E2E8F0] text-[#0D9488] flex items-center justify-center shrink-0"
                  aria-hidden="true"
                >
                  <TechIcon name="map-pin" size-class="w-4 h-4" />
                </div>
                <span class="font-mono text-[10px] font-semibold uppercase tracking-wider text-[#0D9488]">
                  West · MH
                </span>
              </div>
              <div>
                <p class="font-display text-base font-bold text-[#0F172A]">Pune Branch</p>
                <p class="mt-1 text-xs text-[#475569] leading-relaxed">
                  Industrial Automation, Vision QA &amp; Robotics Commissioning Hub
                </p>
              </div>
            </div>
          </div>
        </div>

        <!-- Right 7 Cols: Soft-Rounded Elevated Contact Form Wired to POST /api/contact -->
        <div data-choreo="item" class="lg:col-span-7">
          <div class="w-full rounded-2xl bg-white border border-[#E2E8F0] shadow-[0_20px_48px_-24px_rgba(15,23,42,0.14)] p-7 sm:p-9">
            <div
              v-if="submittedResult"
              role="status"
              aria-live="polite"
              class="space-y-6 py-4"
            >
              <span class="inline-flex items-center gap-2 rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 font-mono text-xs font-semibold uppercase tracking-wider text-emerald-700">
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                Inquiry Received
              </span>

              <h3 class="font-display text-2xl sm:text-3xl font-bold text-[#0F172A]">
                Thank you for contacting Taikisha India.
              </h3>

              <p class="text-sm sm:text-base text-[#475569] leading-relaxed">
                {{ submittedResult.message }}
              </p>

              <div class="rounded-2xl border border-[#DCE4EE] bg-[#F4F7FB] p-4 flex flex-wrap items-center justify-between gap-4">
                <div>
                  <p class="font-mono text-[10.5px] uppercase tracking-wider text-[#64748B]">
                    Reference ID
                  </p>
                  <p class="mt-1 text-lg font-bold text-[#0F172A] font-mono tracking-wide">
                    {{ submittedResult.referenceId }}
                  </p>
                </div>
                <div class="text-right font-mono text-xs text-[#64748B]">
                  <p>Mode: <strong class="text-[#0F172A] uppercase">{{ submittedResult.emailMode }}</strong></p>
                  <p v-if="submittedResult.requestId" class="mt-0.5 text-[11px]">
                    Trace: {{ submittedResult.requestId.slice(0, 12) }}
                  </p>
                </div>
              </div>

              <button
                type="button"
                class="btn-taikisha-outline text-sm"
                @click="resetForm"
              >
                Send Another Inquiry
              </button>
            </div>

            <form v-else novalidate class="space-y-5" @submit.prevent="handleSubmit">
              <div
                v-if="staticModeDetected"
                class="rounded-xl border border-[#2678C5]/30 bg-[#EBF4FC] px-4 py-3 text-xs text-[#0F172A]"
              >
                Static preview mode detected — submitting will prepare a pre-filled email, or email us directly at
                <a
                  :href="`mailto:${COMPANY_INFO.contactEmail}`"
                  class="font-semibold text-[#2678C5] underline underline-offset-2"
                >{{ COMPANY_INFO.contactEmail }}</a>.
              </div>

              <!-- Invisible Anti-Bot Honeypot (website field) -->
              <div class="absolute -left-[9999px] opacity-0 pointer-events-none" aria-hidden="true">
                <label for="inquiry-website">Website</label>
                <input
                  id="inquiry-website"
                  v-model="form.website_url"
                  type="text"
                  name="website"
                  tabindex="-1"
                  autocomplete="off"
                />
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-5">
                <div>
                  <label for="full_name" class="block text-xs font-semibold text-[#334155]">
                    Full Name <span class="text-[#2678C5]">*</span>
                  </label>
                  <input
                    id="full_name"
                    v-model="form.full_name"
                    type="text"
                    required
                    maxlength="100"
                    autocomplete="name"
                    placeholder="Your name"
                    class="mt-1.5 w-full min-h-[46px] rounded-xl border bg-white px-3.5 text-sm text-[#0F172A] placeholder:text-[#94A3B8] transition-colors"
                    :class="fieldError('full_name') ? 'border-red-600' : 'border-[#CBD5E1] focus:border-[#2678C5]'"
                    :aria-invalid="Boolean(fieldError('full_name'))"
                    @blur="touched.full_name = true"
                    @input="clearServerError('full_name')"
                  />
                  <p v-if="fieldError('full_name')" class="mt-1 text-xs text-red-600">
                    {{ fieldError('full_name') }}
                  </p>
                </div>

                <div>
                  <label for="company" class="block text-xs font-semibold text-[#334155]">
                    Company <span class="text-[#2678C5]">*</span>
                  </label>
                  <input
                    id="company"
                    v-model="form.company"
                    type="text"
                    required
                    maxlength="120"
                    autocomplete="organization"
                    placeholder="Company name"
                    class="mt-1.5 w-full min-h-[46px] rounded-xl border bg-white px-3.5 text-sm text-[#0F172A] placeholder:text-[#94A3B8] transition-colors"
                    :class="fieldError('company') ? 'border-red-600' : 'border-[#CBD5E1] focus:border-[#2678C5]'"
                    :aria-invalid="Boolean(fieldError('company'))"
                    @blur="touched.company = true"
                    @input="clearServerError('company')"
                  />
                  <p v-if="fieldError('company')" class="mt-1 text-xs text-red-600">
                    {{ fieldError('company') }}
                  </p>
                </div>
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-5">
                <div>
                  <label for="work_email" class="block text-xs font-semibold text-[#334155]">
                    Work Email <span class="text-[#2678C5]">*</span>
                  </label>
                  <input
                    id="work_email"
                    v-model="form.work_email"
                    type="email"
                    required
                    autocomplete="email"
                    placeholder="name@company.com"
                    class="mt-1.5 w-full min-h-[46px] rounded-xl border bg-white px-3.5 text-sm text-[#0F172A] placeholder:text-[#94A3B8] transition-colors"
                    :class="fieldError('work_email') ? 'border-red-600' : 'border-[#CBD5E1] focus:border-[#2678C5]'"
                    :aria-invalid="Boolean(fieldError('work_email'))"
                    @blur="touched.work_email = true"
                    @input="clearServerError('work_email')"
                  />
                  <p v-if="fieldError('work_email')" class="mt-1 text-xs text-red-600">
                    {{ fieldError('work_email') }}
                  </p>
                </div>

                <div>
                  <label for="phone" class="block text-xs font-semibold text-[#334155]">
                    Phone <span class="text-[#64748B] font-normal">(Optional)</span>
                  </label>
                  <input
                    id="phone"
                    v-model="form.phone"
                    type="tel"
                    maxlength="25"
                    autocomplete="tel"
                    placeholder="+91 98100 00000"
                    class="mt-1.5 w-full min-h-[46px] rounded-xl border bg-white px-3.5 text-sm text-[#0F172A] placeholder:text-[#94A3B8] transition-colors"
                    :class="fieldError('phone') ? 'border-red-600' : 'border-[#CBD5E1] focus:border-[#2678C5]'"
                    :aria-invalid="Boolean(fieldError('phone'))"
                    @blur="touched.phone = true"
                    @input="clearServerError('phone')"
                  />
                  <p v-if="fieldError('phone')" class="mt-1 text-xs text-red-600">
                    {{ fieldError('phone') }}
                  </p>
                </div>
              </div>

              <div>
                <label for="interest_area" class="block text-xs font-semibold text-[#334155]">
                  Area of Interest <span class="text-[#2678C5]">*</span>
                </label>
                <select
                  id="interest_area"
                  v-model="form.interest_area"
                  class="mt-1.5 w-full min-h-[46px] rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#0F172A] focus:border-[#2678C5]"
                >
                  <option v-for="option in INTEREST_AREA_OPTIONS" :key="option" :value="option">
                    {{ option }}
                  </option>
                </select>
              </div>

              <div>
                <div class="flex items-center justify-between">
                  <label for="message" class="block text-xs font-semibold text-[#334155]">
                    Message <span class="text-[#2678C5]">*</span>
                  </label>
                  <span class="font-mono text-[11px] text-[#64748B] tabular-nums">
                    {{ form.message.trim().length }} / 1500
                  </span>
                </div>
                <textarea
                  id="message"
                  v-model="form.message"
                  rows="4"
                  required
                  maxlength="1500"
                  placeholder="Tell us about your plant environment, product interest, or pilot objectives..."
                  class="mt-1.5 w-full rounded-xl border bg-white p-3.5 text-sm text-[#0F172A] placeholder:text-[#94A3B8] transition-colors resize-y"
                  :class="fieldError('message') ? 'border-red-600' : 'border-[#CBD5E1] focus:border-[#2678C5]'"
                  :aria-invalid="Boolean(fieldError('message'))"
                  @blur="touched.message = true"
                  @input="clearServerError('message')"
                />
                <p v-if="fieldError('message')" class="mt-1 text-xs text-red-600">
                  {{ fieldError('message') }}
                </p>
              </div>

              <div
                v-if="statusBannerError"
                role="alert"
                aria-live="polite"
                class="rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] p-4 text-sm text-[#0F172A] space-y-3"
              >
                <p class="leading-relaxed">{{ statusBannerError }}</p>
                <p v-if="rateLimitRetrySec" class="font-mono text-xs text-[#64748B] tabular-nums">
                  Please wait approximately {{ Math.ceil(rateLimitRetrySec / 60) }} minute(s) before retrying via the API.
                </p>
                <a
                  v-if="fallbackMailtoHref"
                  :href="fallbackMailtoHref"
                  class="btn-taikisha text-xs"
                >
                  <span>Open Email Client</span>
                  <span class="btn-arrow" aria-hidden="true">→</span>
                </a>
              </div>

              <div class="pt-1 flex flex-wrap items-center gap-4">
                <button
                  type="submit"
                  :disabled="isSubmitting"
                  class="btn-taikisha text-sm disabled:opacity-60 disabled:cursor-not-allowed"
                >
                  <span
                    v-if="isSubmitting"
                    class="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin"
                    aria-hidden="true"
                  />
                  <span>{{ isSubmitting ? 'Submitting…' : 'Submit Inquiry' }}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
