<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

type LangCode = 'en' | 'hi' | 'ja';
type PulseStage = 'idle' | 'sending' | 'processing' | 'receiving';

interface LocalizedScenario {
  id: string;
  tag: string;
  question: Record<LangCode, string>;
  answer: Record<LangCode, string>;
  metrics: [string, string];
  latencyMs: number;
}

const LANG_OPTIONS: ReadonlyArray<{ code: LangCode; label: string }> = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'ja', label: '日本語' },
];

// Curated multilingual Q/A language pairs cycled automatically until user pins a specific language
const AUTO_LANG_PAIRS: ReadonlyArray<[LangCode, LangCode]> = [
  ['en', 'en'],
  ['hi', 'hi'],
  ['ja', 'ja'],
  ['hi', 'en'],
  ['en', 'ja'],
  ['ja', 'en'],
];

const SCENARIO_POOL: ReadonlyArray<LocalizedScenario> = [
  {
    id: 'booth2-oee',
    tag: 'i-TIPS · Booth 2',
    question: {
      en: 'What is Booth 2 OEE and energy load right now?',
      hi: 'अभी बूथ 2 का OEE और ऊर्जा लोड कितना है?',
      ja: '現在、ブース2のOEEと電力負荷はどのくらいですか？',
    },
    answer: {
      en: 'Booth 2 OEE is 91.4% (+2.1% vs shift target) at 312 kW with 0.96 power factor—zero PLC faults.',
      hi: 'बूथ 2 का OEE 91.4% है (लक्ष्य से +2.1% अधिक), लोड 312 kW और पावर फैक्टर 0.96—कोई PLC त्रुटि नहीं।',
      ja: 'ブース2のOEEは91.4%（目標比+2.1%）、負荷312 kW・力率0.96でPLC異常はゼロです。',
    },
    metrics: ['91.4% OEE', '312 kW'],
    latencyMs: 18,
  },
  {
    id: 'oven-zone3-temp',
    tag: 'Paint Shop · Cure Oven',
    question: {
      en: 'Check Bake Oven Zone 3 thermal stability over the last hour.',
      hi: 'पिछले एक घंटे में बेक ओवन ज़ोन 3 की तापमान स्थिरता जांचें।',
      ja: '過去1時間の焼付炉ゾーン3の温度安定性を確認してください。',
    },
    answer: {
      en: 'Zone 3 is holding 148.2°C (±0.4°C band) with recirculation damper steady at 64%—no thermal drift.',
      hi: 'ज़ोन 3 का तापमान 148.2°C (±0.4°C बैंड) पर स्थिर है और डैम्पर 64% पर संतुलित है—कोई विचलन नहीं।',
      ja: 'ゾーン3は148.2°C（±0.4°C帯）で安定推移し、循環ダンパーは64%で温度ドリフトはありません。',
    },
    metrics: ['148.2°C', '±0.4°C'],
    latencyMs: 17,
  },
  {
    id: 'ivision-seal',
    tag: 'i-Vision · Line 4',
    question: {
      en: 'Summarize any surface defects caught on Line 4 today.',
      hi: 'आज लाइन 4 पर पकड़े गए सतह दोषों का सारांश दें।',
      ja: '本日ライン4で検出された塗面欠陥の概要を教えてください。',
    },
    answer: {
      en: '2 micro-pinhole anomalies flagged on Roof Panel #184 at 99.6% confidence; robotic touch-up queued.',
      hi: 'रूफ पैनल #184 पर 99.6% सटीकता के साथ 2 माइक्रो-पिनहोल मिले; रोबोटिक टच-अप कतार में है।',
      ja: 'ルーフパネル#184で99.6%信頼度の微細ピンホール2件を検出し、ロボット補修を予約済みです。',
    },
    metrics: ['99.6% Conf.', '2 Flagged'],
    latencyMs: 19,
  },
  {
    id: 'ems-peak-load',
    tag: 'i-TIPS EMS · Plant Grid',
    question: {
      en: 'Are we approaching our 620 kW peak demand ceiling?',
      hi: 'क्या हम अपनी 620 kW पीक डिमांड सीमा के करीब हैं?',
      ja: '620 kWのピーク電力上限に近づいていますか？',
    },
    answer: {
      en: 'Current plant load is 486 kW (134 kW headroom) with 94.2% compressor efficiency and balanced 3-phase draw.',
      hi: 'वर्तमान प्लांट लोड 486 kW है (134 kW सुरक्षित मार्जिन), कंप्रेसर दक्षता 94.2% और संतुलित लोड।',
      ja: '現在の工場負荷は486 kW（余裕134 kW）、コンプレッサー効率94.2%で三相負荷は均等です。',
    },
    metrics: ['486 kW', '134 kW Margin'],
    latencyMs: 16,
  },
  {
    id: 'ahu-filter-dp',
    tag: 'Air House · AHU-04',
    question: {
      en: 'When is the next differential-pressure filter swap on AHU-04?',
      hi: 'AHU-04 पर अगला डिफ़रेंशियल-प्रेशर फ़िल्टर बदलाव कब आवश्यक है?',
      ja: 'AHU-04の差圧フィルター交換は次回いつ必要ですか？',
    },
    answer: {
      en: 'AHU-04 pressure drop is 162 Pa (threshold 240 Pa). Recommended swap scheduled in 11 operating days.',
      hi: 'AHU-04 का प्रेशर ड्रॉप 162 Pa है (सीमा 240 Pa)। अगला फ़िल्टर बदलाव 11 कार्य दिवसों में निर्धारित है।',
      ja: 'AHU-04の差圧は162 Pa（閾値240 Pa）です。交換推奨は11稼働日後に設定されています。',
    },
    metrics: ['162 Pa ΔP', '11 Days Left'],
    latencyMs: 18,
  },
  {
    id: 'robot-torque',
    tag: 'Physical AI · Cell 2',
    question: {
      en: 'Any axis torque warnings on Sealer Robot R-07?',
      hi: 'सीलर रोबोट R-07 के किसी एक्सिस टॉर्क पर कोई चेतावनी है?',
      ja: 'シーラーロボットR-07の軸トルクに警告は出ていますか？',
    },
    answer: {
      en: 'All 6 axes within nominal band (peak Axis-3 at 58% rated torque) with ±0.03 mm path repeatability.',
      hi: 'सभी 6 एक्सिस सामान्य सीमा में हैं (एक्सिस-3 अधिकतम 58% टॉर्क), पाथ सटीकता ±0.03 mm।',
      ja: '全6軸が定格範囲内（第3軸最大58%トルク）、経路繰返し精度±0.03 mmで正常稼働中です。',
    },
    metrics: ['58% Peak', '±0.03 mm'],
    latencyMs: 17,
  },
  {
    id: 'plc-opcua-health',
    tag: 'i-Assist · MCP Host',
    question: {
      en: 'Confirm OPC-UA gateway sync across all PLC clusters.',
      hi: 'सभी PLC क्लस्टर्स में OPC-UA गेटवे सिंक की पुष्टि करें।',
      ja: '全PLCクラスタのOPC-UAゲートウェイ同期状況を確認してください。',
    },
    answer: {
      en: '14 of 14 PLC nodes synced at 100% packet integrity, 18 ms local inference, zero cloud egress.',
      hi: '14 में से 14 PLC नोड्स 100% पैकेट अखंडता के साथ सिंक हैं, 18 ms लोकल प्रोसेसिंग, शून्य क्लाउड ट्रैफ़िक।',
      ja: '全14台のPLCノードがパケット整合性100%で同期中。ローカル推論18 ms、外部送信ゼロです。',
    },
    metrics: ['14/14 PLCs', '0 Cloud'],
    latencyMs: 18,
  },
];

// Timings for the crisp 3-step animation sequence
const SEND_DURATION_MS = 650; // 0ms -> 650ms: Question fade-in + blue comet into core
const INFER_END_MS = 1050; // 650ms -> 1050ms: Calm single-wave hexagonal rim glow
const ANSWER_REVEAL_MS = 1320; // Reveal answer smoothly as emerald comet reaches Answer card
const RECEIVE_END_MS = 1700; // 1050ms -> 1700ms: Emerald comet out to Answer card -> return to idle

const AUTO_CYCLE_INTERVAL_MS = 4800; // 4.5s-5s cycle cadence
const USER_INACTIVITY_RESUME_MS = 8000; // Resume auto-cycle ~8s after manual interaction

const cardRootRef = ref<HTMLElement | null>(null);
const questionLang = ref<LangCode>('en');
const answerLang = ref<LangCode>('en');
const activeIndex = ref<number>(0);
const pulseStage = ref<PulseStage>('idle');
const pulseNonce = ref<number>(0);
const questionNonce = ref<number>(0);
const inferenceNonce = ref<number>(0);
const answerNonce = ref<number>(0);
const answerRevealed = ref<boolean>(true);
const reducedMotion = ref<boolean>(false);

const isInViewport = ref<boolean>(false);
const isHovered = ref<boolean>(false);
const isFocusWithin = ref<boolean>(false);

let recentIndices: number[] = [0];
let autoPairCursor = 0;
let userPinnedLanguage = false;
let activePulseTimers: number[] = [];
let autoCycleTimer: number | null = null;
let inactivityTimer: number | null = null;
let userPausedForInactivity = false;
let viewportObserver: IntersectionObserver | null = null;

const activeScenario = computed<LocalizedScenario>(() => SCENARIO_POOL[activeIndex.value] ?? SCENARIO_POOL[0]);
const activeQuestionText = computed<string>(() => activeScenario.value.question[questionLang.value]);
const activeAnswerText = computed<string>(() => activeScenario.value.answer[answerLang.value]);

const isSending = computed(() => pulseStage.value === 'sending');
const isProcessing = computed(() => pulseStage.value === 'processing');
const isReceiving = computed(() => pulseStage.value === 'receiving');
const isCoreLit = computed(() => pulseStage.value === 'processing');

function clearPulseTimers(): void {
  for (const id of activePulseTimers) {
    window.clearTimeout(id);
  }
  activePulseTimers = [];
}

function clearAutoCycleTimer(): void {
  if (autoCycleTimer !== null) {
    window.clearTimeout(autoCycleTimer);
    autoCycleTimer = null;
  }
}

function clearInactivityTimer(): void {
  if (inactivityTimer !== null) {
    window.clearTimeout(inactivityTimer);
    inactivityTimer = null;
  }
}

function canAutoCycleNow(): boolean {
  if (reducedMotion.value) return false;
  if (!isInViewport.value) return false;
  if (isHovered.value || isFocusWithin.value) return false;
  if (userPausedForInactivity) return false;
  if (typeof document !== 'undefined' && document.visibilityState !== 'visible') return false;
  return true;
}

function scheduleNextAutoCycle(delayMs = AUTO_CYCLE_INTERVAL_MS): void {
  clearAutoCycleTimer();
  if (!canAutoCycleNow()) return;

  autoCycleTimer = window.setTimeout(() => {
    autoCycleTimer = null;
    if (!canAutoCycleNow()) return;
    advanceRandomizedScenario(true);
    scheduleNextAutoCycle(AUTO_CYCLE_INTERVAL_MS);
  }, delayMs);
}

function pauseForUserInteraction(): void {
  userPausedForInactivity = true;
  clearAutoCycleTimer();
  clearInactivityTimer();

  inactivityTimer = window.setTimeout(() => {
    inactivityTimer = null;
    userPausedForInactivity = false;
    scheduleNextAutoCycle(AUTO_CYCLE_INTERVAL_MS);
  }, USER_INACTIVITY_RESUME_MS);
}

function triggerQueryPulse(revealDelay = true): void {
  clearPulseTimers();
  pulseNonce.value += 1;
  questionNonce.value += 1;

  if (reducedMotion.value) {
    pulseStage.value = 'idle';
    answerRevealed.value = true;
    return;
  }

  if (revealDelay) {
    answerRevealed.value = false;
  }

  // Step 1 (0ms -> 650ms): Question fade-in + blue energy comet along left curved path into core
  pulseStage.value = 'sending';

  // Step 2 (650ms -> 1050ms): Local Inference — calm single-wave hexagonal rim glow
  activePulseTimers.push(
    window.setTimeout(() => {
      inferenceNonce.value += 1;
      pulseStage.value = 'processing';
    }, SEND_DURATION_MS),
  );

  // Step 3 (1050ms -> 1700ms): Receive — glowing emerald comet along right curved path to Answer card
  activePulseTimers.push(
    window.setTimeout(() => {
      pulseStage.value = 'receiving';
    }, INFER_END_MS),
  );

  // Smoothly reveal verified local answer & metric pills as the emerald comet lands
  activePulseTimers.push(
    window.setTimeout(() => {
      answerNonce.value += 1;
      answerRevealed.value = true;
    }, ANSWER_REVEAL_MS),
  );

  // Return cleanly to calm resting state at 1700ms
  activePulseTimers.push(
    window.setTimeout(() => {
      pulseStage.value = 'idle';
    }, RECEIVE_END_MS),
  );
}

function advanceRandomizedScenario(isAuto = false): void {
  const candidates: number[] = [];
  for (let i = 0; i < SCENARIO_POOL.length; i += 1) {
    if (!recentIndices.includes(i)) {
      candidates.push(i);
    }
  }
  const pool =
    candidates.length > 0
      ? candidates
      : SCENARIO_POOL.map((_, i) => i).filter((i) => i !== activeIndex.value);
  const chosen = pool[Math.floor(Math.random() * pool.length)] ?? 0;

  activeIndex.value = chosen;
  recentIndices.push(chosen);
  if (recentIndices.length > 3) {
    recentIndices = recentIndices.slice(-3);
  }

  if (isAuto && !userPinnedLanguage) {
    autoPairCursor = (autoPairCursor + 1) % AUTO_LANG_PAIRS.length;
    const [qLang, aLang] = AUTO_LANG_PAIRS[autoPairCursor] ?? ['en', 'en'];
    questionLang.value = qLang;
    answerLang.value = aLang;
  }

  triggerQueryPulse(true);
}

function handleNextClick(): void {
  pauseForUserInteraction();
  advanceRandomizedScenario(false);
}

function setQuestionLang(lang: LangCode): void {
  userPinnedLanguage = true;
  pauseForUserInteraction();
  questionLang.value = lang;
  triggerQueryPulse(true);
}

function setAnswerLang(lang: LangCode): void {
  userPinnedLanguage = true;
  pauseForUserInteraction();
  answerLang.value = lang;
  triggerQueryPulse(true);
}

function selectOrbitLang(lang: LangCode): void {
  userPinnedLanguage = true;
  pauseForUserInteraction();
  questionLang.value = lang;
  answerLang.value = lang;
  triggerQueryPulse(true);
}

function handlePointerEnter(): void {
  isHovered.value = true;
  clearAutoCycleTimer();
}

function handlePointerLeave(): void {
  isHovered.value = false;
  scheduleNextAutoCycle(AUTO_CYCLE_INTERVAL_MS);
}

function handleFocusIn(): void {
  isFocusWithin.value = true;
  clearAutoCycleTimer();
}

function handleFocusOut(event: FocusEvent): void {
  const nextTarget = event.relatedTarget as Node | null;
  if (cardRootRef.value && nextTarget && cardRootRef.value.contains(nextTarget)) {
    return;
  }
  isFocusWithin.value = false;
  scheduleNextAutoCycle(AUTO_CYCLE_INTERVAL_MS);
}

function handleVisibilityChange(): void {
  if (document.visibilityState === 'visible') {
    scheduleNextAutoCycle(AUTO_CYCLE_INTERVAL_MS);
  } else {
    clearAutoCycleTimer();
  }
}

onMounted(() => {
  reducedMotion.value = prefersReducedMotionNow();

  if (typeof document !== 'undefined') {
    document.addEventListener('visibilitychange', handleVisibilityChange);
  }

  if (cardRootRef.value && typeof IntersectionObserver !== 'undefined') {
    viewportObserver = new IntersectionObserver(
      (entries) => {
        const visible = entries.some((entry) => entry.isIntersecting && entry.intersectionRatio >= 0.22);
        const becameVisible = visible && !isInViewport.value;
        isInViewport.value = visible;

        if (visible) {
          if (becameVisible && !reducedMotion.value && pulseStage.value === 'idle') {
            // Fire a crisp live sequence right as i-Assist enters view, then continue cycling every 4.8s
            triggerQueryPulse(true);
          }
          scheduleNextAutoCycle(AUTO_CYCLE_INTERVAL_MS);
        } else {
          clearAutoCycleTimer();
        }
      },
      { threshold: [0, 0.22, 0.5] },
    );
    viewportObserver.observe(cardRootRef.value);
  } else {
    isInViewport.value = true;
    if (!reducedMotion.value) {
      activePulseTimers.push(
        window.setTimeout(() => {
          triggerQueryPulse(false);
          scheduleNextAutoCycle(AUTO_CYCLE_INTERVAL_MS);
        }, 380),
      );
    }
  }
});

onUnmounted(() => {
  clearPulseTimers();
  clearAutoCycleTimer();
  clearInactivityTimer();
  viewportObserver?.disconnect();
  viewportObserver = null;
  if (typeof document !== 'undefined') {
    document.removeEventListener('visibilitychange', handleVisibilityChange);
  }
});
</script>

<template>
  <div
    ref="cardRootRef"
    class="assist-studio-card relative w-full rounded-[20px] lg:rounded-[24px] bg-white border border-slate-200 shadow-[0_24px_58px_-28px_rgba(15,23,42,0.16)] overflow-hidden flex flex-col select-none"
    role="region"
    aria-label="i-Assist On-Premise Radial Neural Network Multilingual Plant AI"
    @mouseenter="handlePointerEnter"
    @mouseleave="handlePointerLeave"
    @focusin="handleFocusIn"
    @focusout="handleFocusOut"
  >
    <!-- Subtle Light-Studio Architectural Grid (#FFFFFF / #F4F7FB) -->
    <div
      class="pointer-events-none absolute inset-0 bg-[#F4F7FB]/70"
      aria-hidden="true"
    />
    <div
      class="pointer-events-none absolute inset-0 opacity-75"
      style="
        background-image:
          linear-gradient(to right, rgba(148, 163, 184, 0.16) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(148, 163, 184, 0.16) 1px, transparent 1px);
        background-size: 28px 28px;
      "
      aria-hidden="true"
    />
    <div
      class="pointer-events-none absolute inset-0"
      style="
        background:
          radial-gradient(circle at 50% 50%, rgba(255, 255, 255, 0.92) 0%, rgba(244, 247, 251, 0.45) 56%, rgba(244, 247, 251, 0.08) 100%);
      "
      aria-hidden="true"
    />

    <!-- Top Studio Telemetry Header Bar -->
    <div
      class="relative z-20 flex flex-wrap items-center justify-between gap-2 px-3.5 sm:px-5 py-2.5 sm:py-3 border-b border-slate-200/90 bg-white/92 backdrop-blur-xs"
    >
      <div class="flex items-center gap-2">
        <span class="w-2 h-2 rounded-full bg-[#2678C5]" aria-hidden="true" />
        <span class="font-mono text-[10.5px] sm:text-[11px] font-semibold uppercase tracking-[0.11em] text-[#0F172A]">
          03 · INDUSTRIAL EDGE-AI COMPUTE
        </span>
      </div>
      <div
        class="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200/90 px-2.5 py-0.5 text-[10.5px] sm:text-[11px] font-mono font-semibold text-[#0D9488]"
      >
        <span class="w-1.5 h-1.5 rounded-full bg-[#0D9488]" aria-hidden="true" />
        <span>100% On-Premise · {{ activeScenario.latencyMs }} ms</span>
      </div>
    </div>

    <!-- ====================================================================== -->
    <!-- TABLET & DESKTOP STAGE (md+): Floating Q&A + Machined Hexagonal Core   -->
    <!-- ====================================================================== -->
    <div class="hidden md:block relative z-10 w-full min-h-[520px] lg:min-h-[552px] overflow-hidden">
      <!-- Precision Curved SVG Data Beams, Glowing Energy Comets & Curve-Locked Status Pills -->
      <svg
        class="pointer-events-none absolute inset-0 w-full h-full"
        viewBox="0 0 640 520"
        preserveAspectRatio="xMidYMid meet"
        fill="none"
        aria-hidden="true"
      >
        <defs>
          <filter id="assist-comet-glow-blue" x="-80%" y="-80%" width="260%" height="260%">
            <feGaussianBlur stdDeviation="4.5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <filter id="assist-comet-glow-teal" x="-80%" y="-80%" width="260%" height="260%">
            <feGaussianBlur stdDeviation="4.5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <filter id="assist-pill-shadow-blue" x="-30%" y="-60%" width="160%" height="240%">
            <feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#2678C5" flood-opacity="0.42" />
          </filter>
          <filter id="assist-pill-shadow-teal" x="-30%" y="-60%" width="160%" height="240%">
            <feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#0D9488" flood-opacity="0.42" />
          </filter>
          <linearGradient id="assist-inward-grad" x1="142" y1="168" x2="254" y2="260" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#2678C5" stop-opacity="0.96" />
            <stop offset="100%" stop-color="#38BDF8" stop-opacity="1" />
          </linearGradient>
          <linearGradient id="assist-outward-grad" x1="386" y1="260" x2="498" y2="348" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#0D9488" stop-opacity="1" />
            <stop offset="100%" stop-color="#2DD4BF" stop-opacity="0.96" />
          </linearGradient>
        </defs>

        <!-- Delicate Concentric Architectural Orbital Rings (Calm, Zero Spin) -->
        <circle cx="320" cy="260" r="92" stroke="#CBD5E1" stroke-opacity="0.62" stroke-width="1" />
        <circle
          cx="320"
          cy="260"
          r="126"
          stroke="#94A3B8"
          stroke-opacity="0.4"
          stroke-width="1"
          stroke-dasharray="4 5"
        />
        <circle cx="320" cy="260" r="160" stroke="#CBD5E1" stroke-opacity="0.32" stroke-width="1" />

        <!-- 1. INWARD CURVED CONNECTOR: QUESTION Card -> Center Hexagonal Core (Taikisha Blue) -->
        <path
          id="assist-beam-in-desktop"
          d="M 142 168 C 142 246, 188 260, 254 260"
          stroke="#CBD5E1"
          stroke-width="1.6"
          stroke-dasharray="4 4"
        />
        <path
          d="M 142 168 C 142 246, 188 260, 254 260"
          stroke="url(#assist-inward-grad)"
          :stroke-width="isSending ? 3.2 : 1.7"
          :stroke-opacity="isSending ? 1 : 0.34"
          stroke-linecap="round"
          class="transition-all duration-300"
        />
        <!-- Animated Sweeping Blue Trail + Bright Glowing Energy Comet (0ms-650ms) -->
        <g v-if="isSending && !reducedMotion" :key="`in-comet-${pulseNonce}`">
          <path
            d="M 142 168 C 142 246, 188 260, 254 260"
            pathLength="100"
            stroke="#38BDF8"
            stroke-width="4.2"
            stroke-linecap="round"
            stroke-dasharray="28 110"
            filter="url(#assist-comet-glow-blue)"
            class="assist-comet-trail"
          />
          <g filter="url(#assist-comet-glow-blue)">
            <circle r="10" fill="#38BDF8" fill-opacity="0.34">
              <animateMotion dur="0.65s" fill="freeze" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.61 0.36 1">
                <mpath href="#assist-beam-in-desktop" />
              </animateMotion>
            </circle>
            <circle r="4.2" fill="#38BDF8" fill-opacity="0.72">
              <animateMotion begin="0.045s" dur="0.61s" fill="freeze" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.61 0.36 1">
                <mpath href="#assist-beam-in-desktop" />
              </animateMotion>
            </circle>
            <circle r="5.6" fill="#2678C5">
              <animateMotion dur="0.65s" fill="freeze" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.61 0.36 1">
                <mpath href="#assist-beam-in-desktop" />
              </animateMotion>
            </circle>
            <circle r="2.7" fill="#FFFFFF">
              <animateMotion dur="0.65s" fill="freeze" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.61 0.36 1">
                <mpath href="#assist-beam-in-desktop" />
              </animateMotion>
            </circle>
          </g>
        </g>

        <!-- 2. OUTWARD CURVED CONNECTOR: Center Hexagonal Core -> ANSWER Card (Emerald Teal) -->
        <path
          id="assist-beam-out-desktop"
          d="M 386 260 C 452 260, 498 274, 498 348"
          stroke="#CBD5E1"
          stroke-width="1.6"
          stroke-dasharray="4 4"
        />
        <path
          d="M 386 260 C 452 260, 498 274, 498 348"
          stroke="url(#assist-outward-grad)"
          :stroke-width="isReceiving ? 3.2 : 1.7"
          :stroke-opacity="isReceiving ? 1 : 0.34"
          stroke-linecap="round"
          class="transition-all duration-300"
        />
        <!-- Animated Sweeping Emerald Trail + Bright Glowing Energy Comet (1050ms-1700ms) -->
        <g v-if="isReceiving && !reducedMotion" :key="`out-comet-${pulseNonce}`">
          <path
            d="M 386 260 C 452 260, 498 274, 498 348"
            pathLength="100"
            stroke="#2DD4BF"
            stroke-width="4.2"
            stroke-linecap="round"
            stroke-dasharray="28 110"
            filter="url(#assist-comet-glow-teal)"
            class="assist-comet-trail"
          />
          <g filter="url(#assist-comet-glow-teal)">
            <circle r="10" fill="#2DD4BF" fill-opacity="0.34">
              <animateMotion dur="0.65s" fill="freeze" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.61 0.36 1">
                <mpath href="#assist-beam-out-desktop" />
              </animateMotion>
            </circle>
            <circle r="4.2" fill="#2DD4BF" fill-opacity="0.72">
              <animateMotion begin="0.045s" dur="0.61s" fill="freeze" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.61 0.36 1">
                <mpath href="#assist-beam-out-desktop" />
              </animateMotion>
            </circle>
            <circle r="5.6" fill="#0D9488">
              <animateMotion dur="0.65s" fill="freeze" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.61 0.36 1">
                <mpath href="#assist-beam-out-desktop" />
              </animateMotion>
            </circle>
            <circle r="2.7" fill="#FFFFFF">
              <animateMotion dur="0.65s" fill="freeze" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.61 0.36 1">
                <mpath href="#assist-beam-out-desktop" />
              </animateMotion>
            </circle>
          </g>
        </g>

        <!-- Anchor Terminal Nodes -->
        <circle cx="142" cy="168" r="3.8" :fill="isSending ? '#2678C5' : '#94A3B8'" class="transition-colors duration-300" />
        <circle cx="254" cy="260" r="3.8" :fill="isSending || isCoreLit ? '#38BDF8' : '#94A3B8'" class="transition-colors duration-300" />
        <circle cx="386" cy="260" r="3.8" :fill="isReceiving || isCoreLit ? '#2DD4BF' : '#94A3B8'" class="transition-colors duration-300" />
        <circle cx="498" cy="348" r="3.8" :fill="isReceiving ? '#0D9488' : '#94A3B8'" class="transition-colors duration-300" />

        <!-- Curve-Locked Status Pill 1: Question Sent -> (Hugging left curved connector, lights up ONLY during Send) -->
        <g
          transform="translate(154, 278)"
          :opacity="isSending ? 1 : 0.44"
          :filter="isSending ? 'url(#assist-pill-shadow-blue)' : undefined"
          class="transition-all duration-300"
        >
          <rect
            x="-58"
            y="-12"
            width="116"
            height="24"
            rx="12"
            :fill="isSending ? '#2678C5' : '#FFFFFF'"
            :stroke="isSending ? '#2678C5' : '#CBD5E1'"
            stroke-width="1.2"
          />
          <text
            x="0"
            y="3.5"
            text-anchor="middle"
            font-family="'JetBrains Mono', ui-monospace, monospace"
            font-size="9.5"
            font-weight="600"
            :fill="isSending ? '#FFFFFF' : '#64748B'"
          >
            Question Sent →
          </text>
        </g>

        <!-- Curve-Locked Status Pill 2: Answer Received -> (Hugging right curved connector, lights up ONLY during Receive) -->
        <g
          transform="translate(486, 240)"
          :opacity="isReceiving ? 1 : 0.44"
          :filter="isReceiving ? 'url(#assist-pill-shadow-teal)' : undefined"
          class="transition-all duration-300"
        >
          <rect
            x="-64"
            y="-12"
            width="128"
            height="24"
            rx="12"
            :fill="isReceiving ? '#0D9488' : '#FFFFFF'"
            :stroke="isReceiving ? '#0D9488' : '#CBD5E1'"
            stroke-width="1.2"
          />
          <text
            x="0"
            y="3.5"
            text-anchor="middle"
            font-family="'JetBrains Mono', ui-monospace, monospace"
            font-size="9.5"
            font-weight="600"
            :fill="isReceiving ? '#FFFFFF' : '#64748B'"
          >
            Answer Received →
          </text>
        </g>
      </svg>

      <!-- Clickable Outer-Ring Language Orbit Tags (English · हिन्दी · 日本語) in Clear Whitespace -->
      <button
        type="button"
        class="absolute left-[70%] lg:left-[69%] top-[20%] -translate-x-1/2 -translate-y-1/2 z-20 rounded-full px-3 py-1 text-[11px] font-semibold border transition-all duration-200 cursor-pointer"
        :class="
          questionLang === 'en' && answerLang === 'en'
            ? 'bg-[#2678C5] text-white border-[#2678C5] shadow-[0_6px_16px_-6px_rgba(38,120,197,0.65)]'
            : 'bg-white/95 text-[#334155] border-slate-200/95 hover:border-[#2678C5]/50 hover:text-[#2678C5] shadow-2xs'
        "
        aria-label="Query i-Assist in English"
        @click="selectOrbitLang('en')"
      >
        English
      </button>

      <button
        type="button"
        class="absolute left-[77%] lg:left-[76%] top-[30%] -translate-x-1/2 -translate-y-1/2 z-20 rounded-full px-3 py-1 text-[11px] font-semibold border transition-all duration-200 cursor-pointer"
        :class="
          questionLang === 'hi' && answerLang === 'hi'
            ? 'bg-[#2678C5] text-white border-[#2678C5] shadow-[0_6px_16px_-6px_rgba(38,120,197,0.65)]'
            : 'bg-white/95 text-[#334155] border-slate-200/95 hover:border-[#2678C5]/50 hover:text-[#2678C5] shadow-2xs'
        "
        aria-label="Query i-Assist in Hindi"
        @click="selectOrbitLang('hi')"
      >
        हिन्दी
      </button>

      <button
        type="button"
        class="absolute left-[24%] lg:left-[26%] top-[76%] -translate-x-1/2 -translate-y-1/2 z-20 rounded-full px-3 py-1 text-[11px] font-semibold border transition-all duration-200 cursor-pointer"
        :class="
          questionLang === 'ja' && answerLang === 'ja'
            ? 'bg-[#0D9488] text-white border-[#0D9488] shadow-[0_6px_16px_-6px_rgba(13,148,136,0.65)]'
            : 'bg-white/95 text-[#334155] border-slate-200/95 hover:border-[#0D9488]/50 hover:text-[#0D9488] shadow-2xs'
        "
        aria-label="Query i-Assist in Japanese"
        @click="selectOrbitLang('ja')"
      >
        日本語
      </button>

      <!-- CENTERPIECE: Machined Hexagonal i-Assist AI Core Medallion (Calm & Steady at Idle, Crisp Single-Wave Rim Glow on Inference) -->
      <div
        class="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-20 w-[148px] h-[158px] flex items-center justify-center"
      >
        <svg
          viewBox="0 0 160 172"
          class="w-full h-full overflow-visible"
          fill="none"
          aria-label="i-Assist Machined Hexagonal AI Core"
        >
          <defs>
            <!-- Brushed Aluminum & Frosted Glass Outer Hexagon Bevel -->
            <linearGradient id="assist-hex-bezel-d" x1="16" y1="8" x2="144" y2="164" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#FFFFFF" />
              <stop offset="32%" stop-color="#E8EEF6" />
              <stop offset="68%" stop-color="#CBD5E1" />
              <stop offset="100%" stop-color="#F1F5F9" />
            </linearGradient>
            <!-- Frosted Inner Chamfer Channel -->
            <linearGradient id="assist-hex-chamfer-d" x1="22" y1="16" x2="138" y2="156" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#CBD5E1" stop-opacity="0.85" />
              <stop offset="50%" stop-color="#F8FAFC" stop-opacity="0.92" />
              <stop offset="100%" stop-color="#94A3B8" stop-opacity="0.7" />
            </linearGradient>
            <!-- Deep Executive Slate Glass Inner Plate (#0F172A) -->
            <linearGradient id="assist-hex-slate-d" x1="30" y1="22" x2="130" y2="150" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#1A2942" />
              <stop offset="48%" stop-color="#0F172A" />
              <stop offset="100%" stop-color="#090E1A" />
            </linearGradient>
            <!-- Top Glass Specular Reflection -->
            <linearGradient id="assist-hex-sheen-d" x1="80" y1="20" x2="80" y2="92" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.16" />
              <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0" />
            </linearGradient>
            <!-- Taikisha Blue -> Emerald Teal Optical Rim Lighting -->
            <linearGradient id="assist-hex-rim-d" x1="14" y1="26" x2="146" y2="146" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#2678C5" />
              <stop offset="48%" stop-color="#38BDF8" />
              <stop offset="76%" stop-color="#0D9488" />
              <stop offset="100%" stop-color="#2DD4BF" />
            </linearGradient>
            <!-- Official i-Assist Core Orb Gradient -->
            <linearGradient id="assist-logo-core-d" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#38BDF8" />
              <stop offset="100%" stop-color="#0D9488" />
            </linearGradient>
            <filter id="assist-hex-shadow-d" x="-26%" y="-26%" width="152%" height="152%">
              <feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="#0F172A" flood-opacity="0.22" />
            </filter>
            <filter id="assist-hex-rim-glow-d" x="-35%" y="-35%" width="170%" height="170%">
              <feGaussianBlur stdDeviation="5.5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          <!-- Calm Single-Wave Hexagonal Rim Expansion During Local Inference (650ms-1050ms) -->
          <polygon
            v-if="isProcessing && !reducedMotion"
            :key="`hex-wave-d-${inferenceNonce}`"
            points="80,8 148,47 148,125 80,164 12,125 12,47"
            fill="none"
            stroke="url(#assist-hex-rim-d)"
            stroke-width="2.6"
            class="assist-hex-single-wave"
          />

          <!-- Outer Machined Brushed-Aluminum & Frosted-Glass Hexagon -->
          <polygon
            points="80,8 148,47 148,125 80,164 12,125 12,47"
            fill="url(#assist-hex-bezel-d)"
            stroke="#FFFFFF"
            stroke-width="1.5"
            filter="url(#assist-hex-shadow-d)"
          />
          <polygon
            points="80,8 148,47 148,125 80,164 12,125 12,47"
            fill="none"
            stroke="#94A3B8"
            stroke-opacity="0.45"
            stroke-width="1"
          />

          <!-- Recessed Machined Chamfer Ring -->
          <polygon
            points="80,16 141,51 141,121 80,156 19,121 19,51"
            fill="url(#assist-hex-chamfer-d)"
            stroke="#FFFFFF"
            stroke-opacity="0.72"
            stroke-width="0.9"
          />

          <!-- Active Rim Glow Aura (Subtle at Idle, Crisp Teal/Blue Illumination Only During Local Inference) -->
          <polygon
            points="80,21 136,53.5 136,118.5 80,151 24,118.5 24,53.5"
            fill="none"
            stroke="url(#assist-hex-rim-d)"
            :stroke-width="isCoreLit ? 3.2 : 1.5"
            :stroke-opacity="isCoreLit ? 0.96 : 0.42"
            :filter="isCoreLit ? 'url(#assist-hex-rim-glow-d)' : undefined"
            class="transition-all duration-300"
          />

          <!-- Deep Executive Slate (#0F172A) Glass Inner Hexagon Plate -->
          <polygon
            points="80,23 134,54.5 134,117.5 80,149 26,117.5 26,54.5"
            fill="url(#assist-hex-slate-d)"
            stroke="url(#assist-hex-rim-d)"
            :stroke-width="isCoreLit ? 2 : 1.2"
            :stroke-opacity="isCoreLit ? 1 : 0.65"
            class="transition-all duration-300"
          />

          <!-- Subtle Top Optical Glass Sheen Facet -->
          <polygon
            points="80,24 133,55 133,84 27,84 27,55"
            fill="url(#assist-hex-sheen-d)"
          />

          <!-- Crisp Official i-Assist Neural Emblem Mark (Centered Upper Half of Medallion) -->
          <g transform="translate(80, 67)">
            <circle
              cx="0"
              cy="0"
              r="18"
              stroke="#2DD4BF"
              :stroke-opacity="isCoreLit ? 0.65 : 0.34"
              stroke-width="1.2"
              stroke-dasharray="4 3.5"
              class="transition-all duration-300"
            />
            <!-- Neural Connections -->
            <line x1="0" y1="-19" x2="0" y2="0" stroke="#2DD4BF" :stroke-opacity="isCoreLit ? 1 : 0.72" stroke-width="1.8" />
            <line x1="-16" y1="-9" x2="0" y2="0" stroke="#5EEAD4" :stroke-opacity="isCoreLit ? 1 : 0.72" stroke-width="1.8" />
            <line x1="16" y1="-9" x2="0" y2="0" stroke="#5EEAD4" :stroke-opacity="isCoreLit ? 1 : 0.72" stroke-width="1.8" />
            <line x1="-16" y1="9" x2="0" y2="0" stroke="#38BDF8" :stroke-opacity="isCoreLit ? 1 : 0.72" stroke-width="1.8" />
            <line x1="16" y1="9" x2="0" y2="0" stroke="#38BDF8" :stroke-opacity="isCoreLit ? 1 : 0.72" stroke-width="1.8" />
            <line x1="0" y1="19" x2="0" y2="0" stroke="#2678C5" :stroke-opacity="isCoreLit ? 1 : 0.78" stroke-width="1.8" />
            <!-- Peripheral Neural Nodes -->
            <circle cx="0" cy="-19" :r="isCoreLit ? 3.5 : 3" fill="#2DD4BF" class="transition-all duration-300" />
            <circle cx="-16" cy="-9" :r="isCoreLit ? 3.2 : 2.7" fill="#5EEAD4" class="transition-all duration-300" />
            <circle cx="16" cy="-9" :r="isCoreLit ? 3.2 : 2.7" fill="#5EEAD4" class="transition-all duration-300" />
            <circle cx="-16" cy="9" :r="isCoreLit ? 3.2 : 2.7" fill="#38BDF8" class="transition-all duration-300" />
            <circle cx="16" cy="9" :r="isCoreLit ? 3.2 : 2.7" fill="#38BDF8" class="transition-all duration-300" />
            <circle cx="0" cy="19" :r="isCoreLit ? 3.5 : 3" fill="#2678C5" class="transition-all duration-300" />
            <!-- Central Luminous Core Node -->
            <circle
              cx="0"
              cy="0"
              :r="isCoreLit ? 6.8 : 6.1"
              fill="url(#assist-logo-core-d)"
              stroke="#FFFFFF"
              stroke-width="1.8"
              class="transition-all duration-300"
            />
          </g>

          <!-- Prominent Clean i-Assist Wordmark & Status Label -->
          <text
            x="80"
            y="112"
            text-anchor="middle"
            font-family="'Space Grotesk', 'Plus Jakarta Sans', system-ui, sans-serif"
            font-size="18.5"
            font-weight="700"
            letter-spacing="-0.45"
          >
            <tspan fill="#2DD4BF">i-</tspan><tspan fill="#FFFFFF">Assist</tspan>
          </text>
          <text
            x="80"
            y="127"
            text-anchor="middle"
            font-family="'JetBrains Mono', ui-monospace, monospace"
            font-size="8.2"
            font-weight="600"
            letter-spacing="1.4"
            :fill="isCoreLit ? '#5EEAD4' : '#94A3B8'"
            class="transition-colors duration-300"
          >
            {{ isCoreLit ? 'LOCAL INFERENCE' : 'ON-PREM AI CORE' }}
          </text>
        </svg>
      </div>

      <!-- FLOATING UPPER-LEFT QUESTION CARD -->
      <div
        class="absolute top-3.5 left-3.5 lg:top-4 lg:left-4 z-20 w-[56%] max-w-[388px] rounded-2xl bg-white/97 backdrop-blur-sm border shadow-[0_14px_34px_-18px_rgba(15,23,42,0.18)] p-3.5 lg:p-4 transition-all duration-300"
        :class="isSending ? 'border-[#2678C5] ring-2 ring-[#2678C5]/18' : 'border-slate-200/95'"
      >
        <div class="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-slate-100">
          <div class="flex items-center gap-1.5 min-w-0">
            <span class="w-2 h-2 rounded-full bg-[#2678C5] shrink-0" aria-hidden="true" />
            <span class="font-mono text-[10.5px] font-bold uppercase tracking-[0.12em] text-[#2678C5]">
              QUESTION
            </span>
          </div>

          <div
            class="inline-flex items-center gap-2 shrink-0"
            role="group"
            aria-label="Question language"
          >
            <button
              v-for="opt in LANG_OPTIONS"
              :key="`q-d-${opt.code}`"
              type="button"
              class="px-3 py-1.5 rounded-lg text-[11px] font-semibold border transition-colors cursor-pointer leading-none"
              :class="
                questionLang === opt.code
                  ? 'bg-[#2678C5] text-white border-[#2678C5] shadow-xs'
                  : 'bg-slate-50 text-[#475569] border-slate-200/90 hover:border-[#2678C5]/45 hover:text-[#0F172A]'
              "
              @click="setQuestionLang(opt.code)"
            >
              {{ opt.label }}
            </button>
          </div>
        </div>

        <p
          :key="`q-copy-d-${questionNonce}`"
          class="mt-2.5 text-[13px] font-medium text-[#0F172A] leading-[1.48] min-h-[38px] assist-copy-fade"
        >
          “{{ activeQuestionText }}”
        </p>

        <!-- Clean Card Footer Row: Scenario Tag + Well-Separated Next Button -->
        <div class="mt-2.5 pt-2.5 border-t border-slate-100 flex items-center justify-between gap-3">
          <div class="flex items-center gap-2 min-w-0 text-[10px] font-mono text-[#64748B]">
            <span class="truncate">{{ activeScenario.tag }}</span>
            <span class="hidden xl:inline text-slate-300" aria-hidden="true">·</span>
            <span class="hidden xl:inline shrink-0 text-[#2678C5] font-semibold">Voice / Text</span>
          </div>
          <button
            type="button"
            class="shrink-0 inline-flex items-center gap-1.5 rounded-lg bg-[#EFF6FF] hover:bg-[#DBEAFE] border border-[#2678C5]/30 px-3 py-1.5 text-[11px] font-semibold text-[#2678C5] transition-colors cursor-pointer leading-none"
            aria-label="Next plant query"
            @click="handleNextClick"
          >
            <span>Next</span>
            <span aria-hidden="true">→</span>
          </button>
        </div>
      </div>

      <!-- FLOATING LOWER-RIGHT ANSWER CARD -->
      <div
        class="absolute bottom-3.5 right-3.5 lg:bottom-4 lg:right-4 z-20 w-[58%] max-w-[404px] rounded-2xl bg-white/97 backdrop-blur-sm border shadow-[0_14px_34px_-18px_rgba(15,23,42,0.18)] p-3.5 lg:p-4 transition-all duration-300"
        :class="isReceiving ? 'border-[#0D9488] ring-2 ring-[#0D9488]/18' : 'border-slate-200/95'"
      >
        <div class="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-slate-100">
          <div class="flex items-center gap-1.5 min-w-0">
            <span class="w-2 h-2 rounded-full bg-[#0D9488] shrink-0" aria-hidden="true" />
            <span class="font-mono text-[10.5px] font-bold uppercase tracking-[0.12em] text-[#0D9488]">
              ANSWER
            </span>
          </div>

          <div
            class="inline-flex items-center gap-2 shrink-0"
            role="group"
            aria-label="Answer language"
          >
            <button
              v-for="opt in LANG_OPTIONS"
              :key="`a-d-${opt.code}`"
              type="button"
              class="px-3 py-1.5 rounded-lg text-[11px] font-semibold border transition-colors cursor-pointer leading-none"
              :class="
                answerLang === opt.code
                  ? 'bg-[#0D9488] text-white border-[#0D9488] shadow-xs'
                  : 'bg-slate-50 text-[#475569] border-slate-200/90 hover:border-[#0D9488]/45 hover:text-[#0F172A]'
              "
              @click="setAnswerLang(opt.code)"
            >
              {{ opt.label }}
            </button>
          </div>
        </div>

        <div
          class="mt-2.5 min-h-[42px] transition-opacity duration-300"
          :class="answerRevealed ? 'opacity-100' : 'opacity-28'"
        >
          <p
            :key="`a-copy-d-${answerNonce}`"
            class="text-[13px] font-normal text-[#1E293B] leading-[1.48]"
            :class="answerRevealed ? 'assist-copy-fade' : ''"
          >
            {{ activeAnswerText }}
          </p>
        </div>

        <div
          class="mt-2.5 flex flex-wrap items-center justify-between gap-2 pt-2.5 border-t border-slate-100 transition-opacity duration-300"
          :class="answerRevealed ? 'opacity-100' : 'opacity-35'"
        >
          <div class="flex flex-wrap items-center gap-2">
            <span
              v-for="metric in activeScenario.metrics"
              :key="`m-d-${metric}`"
              class="rounded-md bg-[#F0FDFA] border border-[#0D9488]/25 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-[#0F766E] tabular-nums"
            >
              {{ metric }}
            </span>
          </div>
          <span class="font-mono text-[10.5px] font-semibold text-[#0D9488] tabular-nums">
            ({{ activeScenario.latencyMs }} ms local)
          </span>
        </div>
      </div>
    </div>

    <!-- ====================================================================== -->
    <!-- MOBILE STACKED STAGE (< 768px): Question -> Hex Core -> Answer Flow    -->
    <!-- ====================================================================== -->
    <div class="md:hidden relative z-10 p-3 sm:p-4 max-h-[52svh] overflow-y-auto no-scrollbar flex flex-col items-stretch">
      <!-- 1. QUESTION CARD -->
      <div
        class="rounded-xl bg-white/97 border p-3 shadow-xs transition-all duration-300"
        :class="isSending ? 'border-[#2678C5] ring-2 ring-[#2678C5]/18' : 'border-slate-200'"
      >
        <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-100">
          <div class="flex items-center gap-1.5">
            <span class="w-1.5 h-1.5 rounded-full bg-[#2678C5]" aria-hidden="true" />
            <span class="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-[#2678C5]">
              QUESTION
            </span>
          </div>

          <div class="flex flex-wrap items-center gap-2" role="group" aria-label="Question language">
            <button
              v-for="opt in LANG_OPTIONS"
              :key="`q-m-${opt.code}`"
              type="button"
              class="min-h-[30px] px-2.5 py-1.5 rounded-lg text-[10.5px] font-semibold border transition-colors cursor-pointer leading-none"
              :class="
                questionLang === opt.code
                  ? 'bg-[#2678C5] text-white border-[#2678C5] shadow-2xs'
                  : 'bg-slate-50 text-[#475569] border-slate-200/90'
              "
              @click="setQuestionLang(opt.code)"
            >
              {{ opt.label }}
            </button>
          </div>
        </div>

        <p
          :key="`q-copy-m-${questionNonce}`"
          class="mt-2 text-[12.5px] font-medium text-[#0F172A] leading-[1.45] assist-copy-fade"
        >
          “{{ activeQuestionText }}”
        </p>

        <!-- Dedicated Footer Row on Mobile for Next Button (Zero Cramping) -->
        <div class="mt-2 pt-2 border-t border-slate-100 flex items-center justify-between gap-2">
          <span class="truncate font-mono text-[9.5px] text-[#64748B]">
            {{ activeScenario.tag }}
          </span>
          <button
            type="button"
            class="min-h-[30px] shrink-0 inline-flex items-center gap-1 rounded-lg bg-[#EFF6FF] border border-[#2678C5]/30 px-3 py-1.5 text-[10.5px] font-semibold text-[#2678C5] cursor-pointer leading-none"
            aria-label="Next plant query"
            @click="handleNextClick"
          >
            <span>Next</span>
            <span aria-hidden="true">→</span>
          </button>
        </div>
      </div>

      <!-- Vertical Inward Beam Connector (Question -> Core) -->
      <div class="relative h-8 flex items-center justify-center shrink-0">
        <svg class="w-48 h-8" viewBox="0 0 192 32" fill="none" aria-hidden="true">
          <path
            id="assist-beam-in-mobile"
            d="M 96 2 L 96 30"
            stroke="#2678C5"
            :stroke-width="isSending ? 2.8 : 1.4"
            :stroke-opacity="isSending ? 1 : 0.35"
            stroke-linecap="round"
            class="transition-all duration-300"
          />
          <g v-if="isSending && !reducedMotion" :key="`in-m-${pulseNonce}`">
            <circle r="6" fill="#38BDF8" fill-opacity="0.35">
              <animateMotion dur="0.62s" fill="freeze">
                <mpath href="#assist-beam-in-mobile" />
              </animateMotion>
            </circle>
            <circle r="3.6" fill="#2678C5">
              <animateMotion dur="0.62s" fill="freeze">
                <mpath href="#assist-beam-in-mobile" />
              </animateMotion>
            </circle>
            <circle r="1.6" fill="#FFFFFF">
              <animateMotion dur="0.62s" fill="freeze">
                <mpath href="#assist-beam-in-mobile" />
              </animateMotion>
            </circle>
          </g>
        </svg>
        <span
          class="absolute left-[calc(50%+12px)] rounded-full px-2.5 py-0.5 text-[9.5px] font-mono font-semibold border transition-all duration-300"
          :class="
            isSending
              ? 'opacity-100 bg-[#2678C5] text-white border-[#2678C5] shadow-xs'
              : 'opacity-45 bg-white text-[#64748B] border-slate-200'
          "
        >
          Question Sent →
        </span>
      </div>

      <!-- 2. MACHINED HEXAGONAL i-ASSIST CORE + CLICKABLE ORBIT TAGS (Mobile) -->
      <div class="relative py-1 flex items-center justify-center gap-4 shrink-0">
        <div class="relative w-[108px] h-[116px] flex items-center justify-center">
          <svg
            viewBox="0 0 160 172"
            class="w-full h-full overflow-visible"
            fill="none"
            aria-label="i-Assist Machined Hexagonal AI Core"
          >
            <defs>
              <linearGradient id="assist-hex-bezel-m" x1="16" y1="8" x2="144" y2="164" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#FFFFFF" />
                <stop offset="32%" stop-color="#E8EEF6" />
                <stop offset="68%" stop-color="#CBD5E1" />
                <stop offset="100%" stop-color="#F1F5F9" />
              </linearGradient>
              <linearGradient id="assist-hex-slate-m" x1="30" y1="22" x2="130" y2="150" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#1A2942" />
                <stop offset="50%" stop-color="#0F172A" />
                <stop offset="100%" stop-color="#090E1A" />
              </linearGradient>
              <linearGradient id="assist-hex-rim-m" x1="14" y1="26" x2="146" y2="146" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#2678C5" />
                <stop offset="50%" stop-color="#38BDF8" />
                <stop offset="100%" stop-color="#0D9488" />
              </linearGradient>
              <linearGradient id="assist-logo-core-m" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#38BDF8" />
                <stop offset="100%" stop-color="#0D9488" />
              </linearGradient>
            </defs>

            <polygon
              v-if="isProcessing && !reducedMotion"
              :key="`hex-wave-m-${inferenceNonce}`"
              points="80,8 148,47 148,125 80,164 12,125 12,47"
              fill="none"
              stroke="url(#assist-hex-rim-m)"
              stroke-width="3"
              class="assist-hex-single-wave"
            />
            <polygon
              points="80,8 148,47 148,125 80,164 12,125 12,47"
              fill="url(#assist-hex-bezel-m)"
              stroke="#CBD5E1"
              stroke-width="1.4"
            />
            <polygon
              points="80,22 135,54 135,118 80,150 25,118 25,54"
              fill="url(#assist-hex-slate-m)"
              stroke="url(#assist-hex-rim-m)"
              :stroke-width="isCoreLit ? 3 : 1.5"
              class="transition-all duration-300"
            />
            <g transform="translate(80, 67)">
              <circle cx="0" cy="0" r="18" stroke="#2DD4BF" :stroke-opacity="isCoreLit ? 0.7 : 0.35" stroke-width="1.2" stroke-dasharray="4 3.5" />
              <line x1="0" y1="-19" x2="0" y2="0" stroke="#2DD4BF" stroke-width="1.9" />
              <line x1="-16" y1="-9" x2="0" y2="0" stroke="#5EEAD4" stroke-width="1.9" />
              <line x1="16" y1="-9" x2="0" y2="0" stroke="#5EEAD4" stroke-width="1.9" />
              <line x1="-16" y1="9" x2="0" y2="0" stroke="#38BDF8" stroke-width="1.9" />
              <line x1="16" y1="9" x2="0" y2="0" stroke="#38BDF8" stroke-width="1.9" />
              <line x1="0" y1="19" x2="0" y2="0" stroke="#2678C5" stroke-width="1.9" />
              <circle cx="0" cy="-19" r="3.2" fill="#2DD4BF" />
              <circle cx="-16" cy="-9" r="2.9" fill="#5EEAD4" />
              <circle cx="16" cy="-9" r="2.9" fill="#5EEAD4" />
              <circle cx="-16" cy="9" r="2.9" fill="#38BDF8" />
              <circle cx="16" cy="9" r="2.9" fill="#38BDF8" />
              <circle cx="0" cy="19" r="3.2" fill="#2678C5" />
              <circle cx="0" cy="0" r="6.4" fill="url(#assist-logo-core-m)" stroke="#FFFFFF" stroke-width="1.8" />
            </g>
            <text
              x="80"
              y="112"
              text-anchor="middle"
              font-family="'Space Grotesk', 'Plus Jakarta Sans', system-ui, sans-serif"
              font-size="19"
              font-weight="700"
              letter-spacing="-0.4"
            >
              <tspan fill="#2DD4BF">i-</tspan><tspan fill="#FFFFFF">Assist</tspan>
            </text>
            <text
              x="80"
              y="128"
              text-anchor="middle"
              font-family="'JetBrains Mono', ui-monospace, monospace"
              font-size="8.5"
              font-weight="600"
              letter-spacing="1.2"
              :fill="isCoreLit ? '#5EEAD4' : '#94A3B8'"
            >
              {{ isCoreLit ? 'LOCAL LLM' : 'EDGE CORE' }}
            </text>
          </svg>
        </div>

        <!-- Subtle Clickable Orbit Language Pills Beside Core on Mobile -->
        <div class="relative z-10 flex flex-col items-start gap-1.5">
          <button
            v-for="opt in LANG_OPTIONS"
            :key="`orbit-m-${opt.code}`"
            type="button"
            class="min-h-[28px] rounded-full px-3 py-1 text-[10.5px] font-semibold border transition-colors cursor-pointer"
            :class="
              questionLang === opt.code && answerLang === opt.code
                ? 'bg-[#2678C5] text-white border-[#2678C5]'
                : 'bg-white text-[#334155] border-slate-200'
            "
            @click="selectOrbitLang(opt.code)"
          >
            {{ opt.label }}
          </button>
        </div>
      </div>

      <!-- Vertical Outward Beam Connector (Core -> Answer) -->
      <div class="relative h-8 flex items-center justify-center shrink-0">
        <svg class="w-48 h-8" viewBox="0 0 192 32" fill="none" aria-hidden="true">
          <path
            id="assist-beam-out-mobile"
            d="M 96 2 L 96 30"
            stroke="#0D9488"
            :stroke-width="isReceiving ? 2.8 : 1.4"
            :stroke-opacity="isReceiving ? 1 : 0.35"
            stroke-linecap="round"
            class="transition-all duration-300"
          />
          <g v-if="isReceiving && !reducedMotion" :key="`out-m-${pulseNonce}`">
            <circle r="6" fill="#2DD4BF" fill-opacity="0.35">
              <animateMotion dur="0.62s" fill="freeze">
                <mpath href="#assist-beam-out-mobile" />
              </animateMotion>
            </circle>
            <circle r="3.6" fill="#0D9488">
              <animateMotion dur="0.62s" fill="freeze">
                <mpath href="#assist-beam-out-mobile" />
              </animateMotion>
            </circle>
            <circle r="1.6" fill="#FFFFFF">
              <animateMotion dur="0.62s" fill="freeze">
                <mpath href="#assist-beam-out-mobile" />
              </animateMotion>
            </circle>
          </g>
        </svg>
        <span
          class="absolute left-[calc(50%+12px)] rounded-full px-2.5 py-0.5 text-[9.5px] font-mono font-semibold border transition-all duration-300"
          :class="
            isReceiving
              ? 'opacity-100 bg-[#0D9488] text-white border-[#0D9488] shadow-xs'
              : 'opacity-45 bg-white text-[#64748B] border-slate-200'
          "
        >
          Answer Received →
        </span>
      </div>

      <!-- 3. ANSWER CARD -->
      <div
        class="rounded-xl bg-white/97 border p-3 shadow-xs transition-all duration-300"
        :class="isReceiving ? 'border-[#0D9488] ring-2 ring-[#0D9488]/18' : 'border-slate-200'"
      >
        <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-100">
          <div class="flex items-center gap-1.5">
            <span class="w-1.5 h-1.5 rounded-full bg-[#0D9488]" aria-hidden="true" />
            <span class="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-[#0D9488]">
              ANSWER
            </span>
          </div>

          <div class="flex flex-wrap items-center gap-2" role="group" aria-label="Answer language">
            <button
              v-for="opt in LANG_OPTIONS"
              :key="`a-m-${opt.code}`"
              type="button"
              class="min-h-[30px] px-2.5 py-1.5 rounded-lg text-[10.5px] font-semibold border transition-colors cursor-pointer leading-none"
              :class="
                answerLang === opt.code
                  ? 'bg-[#0D9488] text-white border-[#0D9488] shadow-2xs'
                  : 'bg-slate-50 text-[#475569] border-slate-200/90'
              "
              @click="setAnswerLang(opt.code)"
            >
              {{ opt.label }}
            </button>
          </div>
        </div>

        <p
          :key="`a-copy-m-${answerNonce}`"
          class="mt-2 text-[12.5px] font-normal text-[#1E293B] leading-[1.46] transition-opacity duration-300"
          :class="answerRevealed ? 'opacity-100 assist-copy-fade' : 'opacity-28'"
        >
          {{ activeAnswerText }}
        </p>

        <div
          class="mt-2.5 flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 transition-opacity duration-300"
          :class="answerRevealed ? 'opacity-100' : 'opacity-35'"
        >
          <div class="flex flex-wrap items-center gap-1.5">
            <span
              v-for="metric in activeScenario.metrics"
              :key="`m-m-${metric}`"
              class="rounded-md bg-[#F0FDFA] border border-[#0D9488]/25 px-2 py-0.5 font-mono text-[9.5px] font-semibold text-[#0F766E] tabular-nums"
            >
              {{ metric }}
            </span>
          </div>
          <span class="font-mono text-[9.5px] font-semibold text-[#0D9488] tabular-nums">
            ({{ activeScenario.latencyMs }} ms local)
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Smooth copy reveal when a new question or verified answer lands */
.assist-copy-fade {
  animation: assistCopyReveal 340ms cubic-bezier(0.22, 1, 0.36, 1) both;
}

@keyframes assistCopyReveal {
  0% {
    opacity: 0.25;
    transform: translateY(3px);
  }
  100% {
    opacity: 1;
    transform: translateY(0);
  }
}

/* Luminous energy comet trail sweeping cleanly along curved SVG path (0ms-650ms) */
.assist-comet-trail {
  stroke-dashoffset: 32;
  animation: assistCometSweep 650ms cubic-bezier(0.22, 0.61, 0.36, 1) forwards;
}

@keyframes assistCometSweep {
  0% {
    stroke-dashoffset: 32;
    opacity: 0.2;
  }
  20% {
    opacity: 0.95;
  }
  85% {
    opacity: 0.85;
  }
  100% {
    stroke-dashoffset: -102;
    opacity: 0;
  }
}

/* Crisp single-wave hexagonal rim glow during Local Inference (650ms-1050ms; zero spinning/wobble) */
.assist-hex-single-wave {
  transform-origin: 80px 86px;
  transform-box: view-box;
  animation: assistHexSingleWave 420ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

@keyframes assistHexSingleWave {
  0% {
    transform: scale(0.99);
    opacity: 0.88;
  }
  100% {
    transform: scale(1.13);
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .assist-copy-fade,
  .assist-comet-trail,
  .assist-hex-single-wave {
    animation: none;
  }
}
</style>
