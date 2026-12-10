<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

type LangCode = 'en' | 'hi' | 'ja';

interface LangConversation {
  label: string;
  nativeLabel: string;
  operatorQuery: string;
  assistantReply: string;
  sourceRef: string;
  latencyLabel: string;
}

const CONVERSATIONS: Record<LangCode, LangConversation> = {
  en: {
    label: 'English',
    nativeLabel: 'English',
    operatorQuery: 'Why did Paint Booth Line 01 pressure dip 4 minutes ago?',
    assistantReply:
      'i-TIPS logged a 6.2% intake damper drop on AHU-02 at 10:14 IST. Differential filter pressure is nearing 240 Pa; SOP-PB-14 recommends inspecting pre-filter bank B during the next shift change. No coating defects flagged by i-Vision.',
    sourceRef: 'SOP-PB-14 · i-TIPS Live Tag · i-Vision Cam 04',
    latencyLabel: 'Local LLM · 0.42s',
  },
  hi: {
    label: 'Hindi',
    nativeLabel: 'हिन्दी',
    operatorQuery: 'पेंट बूथ लाइन 01 में 4 मिनट पहले एयर प्रेशर कम क्यों हुआ?',
    assistantReply:
      'i-TIPS के अनुसार 10:14 IST पर AHU-02 डैम्पर में 6.2% गिरावट दर्ज हुई। फ़िल्टर प्रेशर 240 Pa के पास है; SOP-PB-14 के अनुसार अगली शिफ्ट में प्री-फ़िल्टर बैंक B की जांच करें। i-Vision में कोई कोटिंग दोष नहीं मिला।',
    sourceRef: 'SOP-PB-14 · i-TIPS लाइव डेटा · i-Vision कैमरा 04',
    latencyLabel: 'ऑन-प्रिमाइस LLM · 0.44s',
  },
  ja: {
    label: 'Japanese',
    nativeLabel: '日本語',
    operatorQuery: '4分前に塗装ブースライン01の気圧が低下した原因は？',
    assistantReply:
      '10:14 ISTにAHU-02吸気ダンパーの6.2%低下をi-TIPSが記録しました。フィルタ差圧が240 Paに近づいています。SOP-PB-14に基づき次回シフト交代時にプレフィルタBの点検を推奨します。i-Visionで塗装不良は検出されていません。',
    sourceRef: 'SOP-PB-14 · i-TIPS 稼働データ · i-Vision カメラ 04',
    latencyLabel: 'オンプレミス LLM · 0.41s',
  },
};

const activeLang = ref<LangCode>('en');
const typedLength = ref(0);
const isTyping = ref(false);
const voiceActive = ref(true);
const waveTick = ref(0);

let typeTimer: number | null = null;
let waveTimer: number | null = null;

const currentConvo = computed(() => CONVERSATIONS[activeLang.value]);
const visibleReply = computed(() => currentConvo.value.assistantReply.slice(0, typedLength.value));

const voiceBars = computed(() =>
  Array.from({ length: 14 }, (_, idx) => {
    if (!voiceActive.value) return 18;
    const h = 24 + Math.abs(Math.sin(waveTick.value * 0.45 + idx * 0.72)) * 68;
    return Math.round(h);
  }),
);

function startTyping(): void {
  if (typeTimer !== null) {
    window.clearInterval(typeTimer);
    typeTimer = null;
  }

  const fullText = currentConvo.value.assistantReply;
  if (prefersReducedMotionNow()) {
    typedLength.value = fullText.length;
    isTyping.value = false;
    return;
  }

  typedLength.value = 0;
  isTyping.value = true;
  typeTimer = window.setInterval(() => {
    typedLength.value += 4;
    if (typedLength.value >= fullText.length) {
      typedLength.value = fullText.length;
      isTyping.value = false;
      if (typeTimer !== null) {
        window.clearInterval(typeTimer);
        typeTimer = null;
      }
    }
  }, 20);
}

watch(activeLang, () => {
  startTyping();
});

onMounted(() => {
  startTyping();
  if (!prefersReducedMotionNow()) {
    waveTimer = window.setInterval(() => {
      if (voiceActive.value) waveTick.value += 1;
    }, 90);
  }
});

onUnmounted(() => {
  if (typeTimer !== null) window.clearInterval(typeTimer);
  if (waveTimer !== null) window.clearInterval(waveTimer);
});
</script>

<template>
  <div class="w-full rounded-[1.2rem] bg-white overflow-hidden">
    <!-- Sleek Obsidian On-Premise AI Header -->
    <div class="px-5 py-3.5 bg-[#0F172A] border-b border-slate-800 flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <span class="inline-flex items-center gap-1.5 rounded-full bg-[#0D9488]/20 border border-[#2DD4BF]/35 px-3 py-1 font-mono text-[11px] font-semibold text-[#5EEAD4]">
          <svg class="w-3.5 h-3.5" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
            <rect x="3.5" y="7" width="9" height="6.5" rx="1.5" />
            <path d="M5.5 7V5a2.5 2.5 0 015 0v2" />
          </svg>
          100% On-Premise
        </span>
        <span class="font-mono text-[11px] text-slate-400 font-medium hidden sm:inline">
          Air-Gapped Plant LAN
        </span>
      </div>

      <div
        class="inline-flex rounded-xl border border-slate-700 bg-slate-900 p-0.5 text-xs font-semibold gap-0.5"
        role="tablist"
        aria-label="i-Assist language preview"
      >
        <button
          v-for="code in (['en', 'hi', 'ja'] as LangCode[])"
          :key="code"
          type="button"
          role="tab"
          :aria-selected="activeLang === code"
          class="min-h-[30px] px-3 rounded-lg transition-all"
          :class="
            activeLang === code
              ? 'bg-[#0D9488] text-white shadow-xs'
              : 'text-slate-300 hover:text-white'
          "
          @click="activeLang = code"
        >
          {{ CONVERSATIONS[code].nativeLabel }}
        </button>
      </div>
    </div>

    <div class="relative p-5 sm:p-6 space-y-4 overflow-hidden bg-white">
      <!-- Native Context Integration Badges -->
      <div class="relative z-10 flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]">
        <div class="flex flex-wrap items-center gap-2">
          <span class="font-semibold uppercase tracking-wider text-[#64748B]">Context:</span>
          <span class="inline-flex items-center gap-1.5 rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-0.5 font-medium text-[#0F172A]">
            <span class="w-1.5 h-1.5 rounded-full bg-[#2678C5]" />
            i-TIPS SCADA
          </span>
          <span class="inline-flex items-center gap-1.5 rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-0.5 font-medium text-[#0F172A]">
            <span class="w-1.5 h-1.5 rounded-full bg-[#4F46E5]" />
            i-Vision QA
          </span>
        </div>
        <span class="text-[#64748B] tabular-nums">{{ currentConvo.latencyLabel }}</span>
      </div>

      <!-- High-Contrast Dialogue Panel -->
      <div class="relative z-10 space-y-3 rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
        <div class="flex justify-end">
          <div class="max-w-[88%] rounded-2xl rounded-tr-sm bg-[#0F172A] text-white px-4 py-2.5 text-sm leading-[1.6] shadow-xs">
            {{ currentConvo.operatorQuery }}
          </div>
        </div>

        <div class="flex items-start gap-3">
          <div
            class="w-8 h-8 rounded-xl bg-[#0D9488] text-white flex items-center justify-center font-mono text-xs font-bold shrink-0 mt-0.5"
            aria-hidden="true"
          >
            AI
          </div>
          <div class="flex-1 min-w-0 rounded-2xl rounded-tl-sm bg-white border border-[#E2E8F0] px-4 py-3 text-sm text-[#0F172A] leading-[1.6] min-h-[118px] shadow-xs">
            <p>
              {{ visibleReply }}
              <span
                v-if="isTyping"
                class="inline-block w-1.5 h-4 align-middle bg-[#0D9488] ml-0.5 animate-pulse"
                aria-hidden="true"
              />
            </p>
            <p class="mt-2.5 pt-2 border-t border-[#F1F5F9] font-mono text-[10.5px] font-medium text-[#0F766E]">
              Sources: {{ currentConvo.sourceRef }}
            </p>
          </div>
        </div>
      </div>

      <!-- Dark-Accented Local Voice Engine Footer -->
      <div class="relative z-10 rounded-xl bg-[#0F172A] text-white px-4 py-3 flex items-center justify-between gap-4">
        <div class="flex items-center gap-3 flex-1">
          <button
            type="button"
            class="min-h-[36px] px-3.5 rounded-lg text-xs font-semibold inline-flex items-center gap-2 transition-colors"
            :class="
              voiceActive
                ? 'bg-[#0D9488] text-white shadow-xs'
                : 'border border-slate-700 bg-slate-800 text-slate-200 hover:border-[#2DD4BF]'
            "
            @click="voiceActive = !voiceActive"
          >
            <svg class="w-3.5 h-3.5" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
              <rect x="5.5" y="2" width="5" height="8" rx="2.5" />
              <path d="M3.5 7.5a4.5 4.5 0 009 0M8 12v2.5" stroke-linecap="round" />
            </svg>
            <span>{{ voiceActive ? 'Voice Active (On-Prem)' : 'Voice Mode' }}</span>
          </button>

          <div class="flex items-center gap-1 h-6 flex-1 max-w-[170px]" aria-hidden="true">
            <span
              v-for="(barH, idx) in voiceBars"
              :key="idx"
              class="flex-1 rounded-[2px] transition-all duration-100"
              :class="voiceActive ? 'bg-[#2DD4BF]' : 'bg-slate-700'"
              :style="{ height: `${barH}%` }"
            />
          </div>
        </div>

        <button
          type="button"
          class="font-mono text-xs font-semibold text-[#5EEAD4] hover:text-white transition-colors shrink-0"
          @click="startTyping"
        >
          Replay
        </button>
      </div>
    </div>
  </div>
</template>
