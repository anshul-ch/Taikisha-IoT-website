<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

type LangCode = 'en' | 'hi' | 'ja';
type McpToolId = 'itips' | 'ivision' | 'pms-ems' | 'sop';
type KpiTone = 'emerald' | 'amber';
type ExchangeStage = 'querying' | 'streaming' | 'done';

interface KpiCardSpec {
  label: Record<LangCode, string>;
  value: string;
  status: Record<LangCode, string>;
  tone: KpiTone;
}

interface WorkspaceScenario {
  id: string;
  sidebarLabel: Record<LangCode, string>;
  chipLabel: Record<LangCode, string>;
  starterSubtitle: Record<LangCode, string>;
  userPrompt: Record<LangCode, string>;
  tools: McpToolId[];
  latencyMs: number;
  mcpTrace: string;
  answer: Record<LangCode, string>;
  kpis: [KpiCardSpec, KpiCardSpec, KpiCardSpec];
}

interface ChatExchange {
  uid: number;
  scenarioId: string | 'custom';
  customPrompt?: string;
  scenario: WorkspaceScenario;
  stage: ExchangeStage;
  revealedWords: number;
  traceOpen: boolean;
}

const LANG_OPTIONS: ReadonlyArray<{ code: LangCode; label: string }> = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'ja', label: '日本語' },
];

const MCP_TOOLS: ReadonlyArray<{ id: McpToolId; name: Record<LangCode, string> }> = [
  {
    id: 'itips',
    name: { en: 'i-TIPS SCADA', hi: 'i-TIPS SCADA', ja: 'i-TIPS SCADA' },
  },
  {
    id: 'ivision',
    name: { en: 'i-Vision AI', hi: 'i-Vision AI', ja: 'i-Vision AI' },
  },
  {
    id: 'pms-ems',
    name: { en: 'PMS & EMS', hi: 'PMS व EMS', ja: 'PMS・EMS' },
  },
  {
    id: 'sop',
    name: { en: 'SOP Manuals', hi: 'SOP मैनुअल', ja: 'SOP手順書' },
  },
];

const UI_COPY: Record<
  LangCode,
  {
    companySub: string;
    newChat: string;
    connectedTools: string;
    recentQueries: string;
    liveBadge: string;
    localNode: string;
    headerTitle: string;
    headerSubtitle: string;
    autoDemoOn: string;
    autoDemoOff: string;
    airGappedPill: string;
    welcomeHeading: string;
    welcomeBody: string;
    queryingPrefix: string;
    queriedPrefix: string;
    localSuffix: string;
    inputPlaceholder: string;
    voiceListening: string;
    cancel: string;
    openMenu: string;
    closeMenu: string;
    sendAria: string;
    micAria: string;
  }
> = {
  en: {
    companySub: 'Taikisha Engineering India',
    newChat: '+ New Chat',
    connectedTools: 'CONNECTED MCP TOOLS',
    recentQueries: 'RECENT QUERIES',
    liveBadge: 'LIVE',
    localNode: 'Taikisha Local Node · 0 Cloud',
    headerTitle: 'i-Assist Local LLM · 100% On-Premise',
    headerSubtitle: 'Multilingual Industrial AI & MCP Orchestrator',
    autoDemoOn: 'Auto Demo: ON',
    autoDemoOff: 'Auto Demo: OFF',
    airGappedPill: '18 ms · Air-Gapped',
    welcomeHeading: 'Ask Taikisha Plant Intelligence Locally',
    welcomeBody: 'Query live PLCs, i-Vision defect cameras, EMS power loads, or LOTO SOP manuals with zero cloud traffic.',
    queryingPrefix: 'Querying',
    queriedPrefix: 'Queried',
    localSuffix: 'local',
    inputPlaceholder: 'Ask i-Assist in English, हिन्दी, or 日本語...',
    voiceListening: 'Listening locally on edge mic (100% air-gapped)...',
    cancel: 'Cancel',
    openMenu: 'Open i-Assist sidebar',
    closeMenu: 'Close sidebar',
    sendAria: 'Send message to i-Assist',
    micAria: 'Toggle local edge voice input',
  },
  hi: {
    companySub: 'ताइकिशा इंजीनियरिंग इंडिया',
    newChat: '+ नई चैट',
    connectedTools: 'कनेक्टेड MCP टूल्स',
    recentQueries: 'हाल की क्वेरीज़',
    liveBadge: 'LIVE',
    localNode: 'ताइकिशा लोकल नोड · 0 क्लाउड',
    headerTitle: 'i-Assist लोकल LLM · 100% ऑन-प्रिमाइस',
    headerSubtitle: 'बहुभाषी इंडस्ट्रियल AI एवं MCP ऑर्केस्ट्रेटर',
    autoDemoOn: 'ऑटो डेमो: ON',
    autoDemoOff: 'ऑटो डेमो: OFF',
    airGappedPill: '18 ms · एयर-गैप्ड',
    welcomeHeading: 'ताइकिशा प्लांट इंटेलिजेंस से सीधे पूछें',
    welcomeBody: 'बिना किसी क्लाउड ट्रैफ़िक के लाइव PLC, i-Vision कैमरे, EMS लोड और LOTO SOP मैनुअल की जांच करें।',
    queryingPrefix: 'जांच जारी:',
    queriedPrefix: 'क्वेरी पूर्ण:',
    localSuffix: 'लोकल',
    inputPlaceholder: 'English, हिन्दी, या 日本語 में i-Assist से पूछें...',
    voiceListening: 'एज माइक पर लोकल रूप से सुना जा रहा है (100% एयर-गैप्ड)...',
    cancel: 'रद्द करें',
    openMenu: 'i-Assist साइडबार खोलें',
    closeMenu: 'साइडबार बंद करें',
    sendAria: 'i-Assist को संदेश भेजें',
    micAria: 'लोकल वॉइस इनपुट चालू/बंद करें',
  },
  ja: {
    companySub: '大気社エンジニアリング・インディア',
    newChat: '+ 新規チャット',
    connectedTools: '接続済み MCP ツール',
    recentQueries: '最近のクエリ',
    liveBadge: 'LIVE',
    localNode: 'Taikisha ローカルノード · 0 Cloud',
    headerTitle: 'i-Assist ローカル LLM · 100% オンプレミス',
    headerSubtitle: '多言語インダストリアル AI & MCP オーケストレーター',
    autoDemoOn: '自動デモ: ON',
    autoDemoOff: '自動デモ: OFF',
    airGappedPill: '18 ms · 完全閉域',
    welcomeHeading: 'Taikisha 工場インテリジェンスにローカル照会',
    welcomeBody: 'クラウド通信ゼロで PLC 稼働・i-Vision 欠陥検査・EMS 電力・LOTO 手順書を即時照会します。',
    queryingPrefix: 'ローカル照会中:',
    queriedPrefix: '照会完了:',
    localSuffix: 'ローカル',
    inputPlaceholder: 'English・हिन्दी・日本語で i-Assist に質問...',
    voiceListening: 'エッジマイクでローカル音声認識中（100% 閉域網）...',
    cancel: 'キャンセル',
    openMenu: 'i-Assist サイドバーを開く',
    closeMenu: 'サイドバーを閉じる',
    sendAria: 'i-Assist に送信',
    micAria: 'ローカル音声入力を切り替え',
  },
};

const SCENARIOS: ReadonlyArray<WorkspaceScenario> = [
  {
    id: 'booth2-oee',
    sidebarLabel: {
      en: 'Booth 2 OEE & Load',
      hi: 'बूथ 2 OEE व लोड',
      ja: 'ブース2 OEE・電力',
    },
    chipLabel: {
      en: 'Booth 2 OEE & Defects',
      hi: 'बूथ 2 OEE और दोष',
      ja: 'ブース2 OEEと欠陥',
    },
    starterSubtitle: {
      en: 'Live SCADA OEE, power draw & camera defect count',
      hi: 'लाइव SCADA OEE, पावर लोड और कैमरा दोष गणना',
      ja: 'SCADA OEE・電力負荷・カメラ欠陥数を照会',
    },
    userPrompt: {
      en: 'Summarize Paint Booth 2 OEE, real-time kW load, and any i-Vision defects this shift.',
      hi: 'इस शिफ्ट में पेंट बूथ 2 का OEE, लाइव kW लोड और i-Vision के किसी भी दोष का सारांश दें।',
      ja: '今シフトの塗装ブース2のOEE、リアルタイム電力負荷、i-Vision欠陥検出状況を要約してください。',
    },
    tools: ['itips', 'ivision'],
    latencyMs: 18,
    mcpTrace:
      'mcp://local-node/call -> itips.get_booth_metrics(booth="B2") [7ms] + ivision.query_defects(cam="Cam-04", shift="A") [11ms] => 200 OK · 0 Cloud Egress',
    answer: {
      en: 'Paint Booth 2 is running at 94.2% OEE (+2.8% above shift target) with steady 141.8 kW load and zero PLC interlock trips. Cam-04 flagged 2 micro-pinhole defects on Roof Panel #184 and automatically queued robotic touch-up.',
      hi: 'पेंट बूथ 2 अभी 94.2% OEE (शिफ्ट लक्ष्य से +2.8% अधिक) और स्थिर 141.8 kW लोड पर चल रहा है—कोई PLC अलार्म नहीं। Cam-04 ने रूफ पैनल #184 पर 2 माइक्रो-पिनहोल पकड़े और रोबोटिक टच-अप कतार में जोड़ दिया है।',
      ja: '塗装ブース2はOEE 94.2%（シフト目標比+2.8%）、電力負荷141.8 kWで安定稼働中でPLC異常はゼロです。Cam-04がルーフパネル#184で微細ピンホール2件を検出し、ロボット補修へ自動連携済みです。',
    },
    kpis: [
      {
        label: { en: 'Booth 2 OEE', hi: 'बूथ 2 OEE', ja: 'ブース2 OEE' },
        value: '94.2%',
        status: { en: 'Optimal', hi: 'उत्कृष्ट', ja: '最適' },
        tone: 'emerald',
      },
      {
        label: { en: 'Power Load', hi: 'पावर लोड', ja: '電力負荷' },
        value: '141.8 kW',
        status: { en: 'Normal', hi: 'सामान्य', ja: '正常' },
        tone: 'emerald',
      },
      {
        label: { en: 'Cam-04 Defects', hi: 'Cam-04 दोष', ja: 'Cam-04 欠陥' },
        value: '2 NG',
        status: { en: 'Micro-pinhole', hi: 'माइक्रो-पिनहोल', ja: '微細ピンホール' },
        tone: 'amber',
      },
    ],
  },
  {
    id: 'shift-a-pms',
    sidebarLabel: {
      en: 'Shift A PMS Output',
      hi: 'शिफ्ट A PMS उत्पादन',
      ja: 'シフトA PMS実績',
    },
    chipLabel: {
      en: 'Shift A PMS Output',
      hi: 'शिफ्ट A PMS आउटपुट',
      ja: 'シフトA PMS生産数',
    },
    starterSubtitle: {
      en: 'Plan vs actual bodies, takt adherence & energy per body',
      hi: 'प्लान बनाम वास्तविक बॉडी, टैक्ट समय और ऊर्जा खपत',
      ja: '計画対実績・タクト遵守率・台あたり電力量',
    },
    userPrompt: {
      en: 'How is Shift A PMS production tracking against plan, takt time, and energy per vehicle?',
      hi: 'शिफ्ट A का PMS उत्पादन प्लान, टैक्ट टाइम और प्रति वाहन ऊर्जा खपत के मुकाबले कैसा चल रहा है?',
      ja: 'シフトAのPMS生産実績は計画・タクトタイム・車両1台あたり電力量に対してどう推移していますか？',
    },
    tools: ['pms-ems', 'itips'],
    latencyMs: 16,
    mcpTrace:
      'mcp://local-node/call -> pms.shift_summary(shift="A", line="Topcoat-1") [9ms] + ems.specific_energy(window="1h") [7ms] => 200 OK · Local PostgreSQL',
    answer: {
      en: 'Shift A has completed 198 of 200 planned bodies (99.0% schedule adherence) holding a 58.4 s takt time across Topcoat Line 1. Specific plant energy is 24.6 kWh/body, 6.2% leaner than last week.',
      hi: 'शिफ्ट A ने 200 में से 198 लक्षित बॉडी पूरी कर ली हैं (99.0% अनुपालन) और टॉपकोट लाइन 1 पर 58.4 सेकंड का टैक्ट टाइम बना हुआ है। प्रति बॉडी ऊर्जा खपत 24.6 kWh है, जो पिछले सप्ताह से 6.2% बेहतर है।',
      ja: 'シフトAは計画200台中198台を完了（達成率99.0%）、トップコートライン1のタクトタイム58.4秒を維持しています。1台あたり電力量は24.6 kWhで前週比6.2%改善中です。',
    },
    kpis: [
      {
        label: { en: 'Shift A Output', hi: 'शिफ्ट A आउटपुट', ja: 'シフトA実績' },
        value: '198 / 200',
        status: { en: 'On Track', hi: 'लक्ष्य पर', ja: '順調' },
        tone: 'emerald',
      },
      {
        label: { en: 'Line 1 Takt', hi: 'लाइन 1 टैक्ट', ja: 'ライン1 タクト' },
        value: '58.4 sec',
        status: { en: 'Steady', hi: 'स्थिर', ja: '安定' },
        tone: 'emerald',
      },
      {
        label: { en: 'Energy / Body', hi: 'ऊर्जा / बॉडी', ja: '電力 / 台' },
        value: '24.6 kWh',
        status: { en: '-6.2% vs Avg', hi: '-6.2% बचत', ja: '平均比 -6.2%' },
        tone: 'emerald',
      },
    ],
  },
  {
    id: 'oven-z2-diag',
    sidebarLabel: {
      en: 'Oven Z2 Diagnostics',
      hi: 'ओवन Z2 डायग्नोस्टिक्स',
      ja: '乾燥炉Z2 診断',
    },
    chipLabel: {
      en: 'Oven Z2 Temp',
      hi: 'ओवन Z2 तापमान',
      ja: '乾燥炉Z2 温度',
    },
    starterSubtitle: {
      en: 'Cure oven thermal band, damper balance & gas valve draw',
      hi: 'क्योर ओवन तापमान बैंड, डैम्पर संतुलन और बर्नर जांच',
      ja: '焼付炉温度帯・ダンパー開度・バーナー状態',
    },
    userPrompt: {
      en: 'Run thermal diagnostics on Bake Oven Zone 2 and flag any recirculation damper drift.',
      hi: 'बेक ओवन ज़ोन 2 का थर्मल डायग्नोस्टिक चलाएं और डैम्पर विचलन की जांच करें।',
      ja: '焼付炉ゾーン2の温度診断を実行し、循環ダンパーのドリフト有無を確認してください。',
    },
    tools: ['itips', 'pms-ems'],
    latencyMs: 17,
    mcpTrace:
      'mcp://local-node/call -> itips.read_opcua_cluster(zone="Oven-Z2") [10ms] + ems.burner_efficiency(zone="Z2") [7ms] => 200 OK · OPC-UA LAN',
    answer: {
      en: 'Bake Oven Zone 2 is holding 148.4°C (±0.4°C cure band) with zero thermal drop across all 6 thermocouples. Recirculation Damper D-02 is at 68% (+4% above nominal) — recommend filter inspection at next shift changeover.',
      hi: 'बेक ओवन ज़ोन 2 सभी 6 थर्मोकपल पर 148.4°C (±0.4°C बैंड) पर स्थिर है। रीसर्कुलेशन डैम्पर D-02 अभी 68% (+4% सामान्य से ऊपर) पर है — अगली शिफ्ट बदलाव पर फ़िल्टर जांच की सलाह है।',
      ja: '焼付炉ゾーン2は全6点の熱電対で148.4°C（±0.4°C帯）を安定維持しています。循環ダンパーD-02が68%（定格比+4%）のため、次シフト交代時のフィルター点検を推奨します。',
    },
    kpis: [
      {
        label: { en: 'Zone 2 Temp', hi: 'ज़ोन 2 तापमान', ja: 'ゾーン2 温度' },
        value: '148.4°C',
        status: { en: '±0.4°C Band', hi: '±0.4°C बैंड', ja: '±0.4°C 安定' },
        tone: 'emerald',
      },
      {
        label: { en: 'Burner Eff.', hi: 'बर्नर दक्षता', ja: 'バーナー効率' },
        value: '93.6%',
        status: { en: 'Optimal', hi: 'उत्कृष्ट', ja: '最適' },
        tone: 'emerald',
      },
      {
        label: { en: 'Damper D-02', hi: 'डैम्पर D-02', ja: 'ダンパー D-02' },
        value: '68.0%',
        status: { en: 'Check Filter', hi: 'फ़िल्टर जांचें', ja: '要フィルター確認' },
        tone: 'amber',
      },
    ],
  },
  {
    id: 'loto-safety',
    sidebarLabel: {
      en: 'LOTO Safety Checklist',
      hi: 'LOTO सुरक्षा चेकलिस्ट',
      ja: 'LOTO 安全手順',
    },
    chipLabel: {
      en: 'LOTO Checklist',
      hi: 'LOTO चेकलिस्ट',
      ja: 'LOTO 手順確認',
    },
    starterSubtitle: {
      en: 'Air-gapped SOP lockout steps & PLC interlock status',
      hi: 'एयर-गैप्ड SOP लॉकआउट चरण और PLC इंटरलॉक स्थिति',
      ja: '閉域SOPロックアウト手順とPLCインターロック',
    },
    userPrompt: {
      en: 'Pull the LOTO isolation checklist for AHU-04 blower servicing and verify PLC interlocks.',
      hi: 'AHU-04 ब्लोअर सर्विसिंग के लिए LOTO आइसोलेशन चेकलिस्ट निकालें और PLC इंटरलॉक सत्यापित करें।',
      ja: 'AHU-04ブロワー点検用のLOTO遮断チェックリストを取得し、PLCインターロックを確認してください。',
    },
    tools: ['sop', 'itips'],
    latencyMs: 19,
    mcpTrace:
      'mcp://local-node/call -> sop.rag_lookup(doc="TKI-SOP-LOTO-042", rev="4.2") [12ms] + itips.check_safety_plc(asset="AHU-04") [7ms] => 200 OK · Local Vector DB',
    answer: {
      en: 'Loaded SOP TKI-LOTO-042 Rev 4.2: (1) Lock main 415V breaker Q4-B at MCC-2, (2) Bleed pneumatic damper line to 0.0 bar, (3) Verify zero energy via Safety PLC Guard-04. Interlock status is currently ARMED — ready for lockout.',
      hi: 'SOP TKI-LOTO-042 Rev 4.2 लोड हुआ: (1) MCC-2 पर मुख्य 415V ब्रेकर Q4-B लॉक करें, (2) न्यूमैटिक डैम्पर लाइन को 0.0 bar तक खाली करें, (3) सेफ्टी PLC Guard-04 पर ज़ीरो एनर्जी जांचें। इंटरलॉक अभी ARMED है।',
      ja: 'SOP TKI-LOTO-042 Rev 4.2を取得：(1) MCC-2の415V主遮断器Q4-Bを施錠、(2) 空圧ダンパー配管を0.0 barへ残圧解放、(3) 安全PLC Guard-04で無エネルギー確認。インターロックは待機中です。',
    },
    kpis: [
      {
        label: { en: 'SOP Revision', hi: 'SOP संस्करण', ja: 'SOP 版数' },
        value: 'Rev 4.2',
        status: { en: 'Verified', hi: 'सत्यापित', ja: '認証済み' },
        tone: 'emerald',
      },
      {
        label: { en: 'Safety PLC', hi: 'सेफ्टी PLC', ja: '安全PLC' },
        value: 'Guard-04',
        status: { en: 'Armed', hi: 'तैयार', ja: '待機中' },
        tone: 'emerald',
      },
      {
        label: { en: 'Lock Points', hi: 'लॉक पॉइंट्स', ja: '施錠箇所' },
        value: '3 Steps',
        status: { en: 'Zero-Energy', hi: 'ज़ीरो-एनर्जी', ja: '無エネルギー確認' },
        tone: 'amber',
      },
    ],
  },
];

const FALLBACK_CUSTOM_SCENARIO: WorkspaceScenario = {
  id: 'custom-plant-telemetry',
  sidebarLabel: { en: 'Custom Query', hi: 'कस्टम क्वेरी', ja: 'カスタム照会' },
  chipLabel: { en: 'Plant Snapshot', hi: 'प्लांट स्नैपशॉट', ja: '工場スナップショット' },
  starterSubtitle: { en: 'Air-gapped plant telemetry check', hi: 'एयर-गैप्ड प्लांट टेलीमेट्री जांच', ja: '閉域工場テレメトリ確認' },
  userPrompt: { en: '', hi: '', ja: '' },
  tools: ['itips', 'pms-ems', 'sop'],
  latencyMs: 18,
  mcpTrace:
    'mcp://local-node/call -> itips.plant_health() [6ms] + pms_ems.active_load() [6ms] + sop.local_index() [6ms] => 200 OK · 0 Cloud Egress',
  answer: {
    en: 'Queried Taikisha local MCP bus across 14 PLC clusters and edge GPUs: overall plant OEE is 93.1%, total active power load is 486 kW (134 kW peak headroom), and all vision & safety interlocks are green.',
    hi: 'ताइकिशा लोकल MCP बस (14 PLC क्लस्टर व एज GPU) की जांच पूर्ण: कुल प्लांट OEE 93.1%, सक्रिय पावर लोड 486 kW (134 kW सुरक्षित मार्जिन), और सभी विज़न व सेफ्टी इंटरलॉक सामान्य हैं।',
    ja: 'TaikishaローカルMCPバス（14 PLCクラスタ・エッジGPU）を照会完了：工場全体OEE 93.1%、総電力負荷486 kW（ピーク余裕134 kW）、全ビジョン・安全インターロック正常です。',
  },
  kpis: [
    {
      label: { en: 'Plant OEE', hi: 'प्लांट OEE', ja: '工場全体 OEE' },
      value: '93.1%',
      status: { en: 'Optimal', hi: 'उत्कृष्ट', ja: '最適' },
      tone: 'emerald',
    },
    {
      label: { en: 'Active Grid', hi: 'सक्रिय लोड', ja: '総電力負荷' },
      value: '486 kW',
      status: { en: '134 kW Margin', hi: '134 kW मार्जिन', ja: '余裕 134 kW' },
      tone: 'emerald',
    },
    {
      label: { en: 'PLC Nodes', hi: 'PLC नोड्स', ja: 'PLC ノード' },
      value: '14 / 14',
      status: { en: 'Air-Gapped', hi: 'एयर-गैप्ड', ja: '完全閉域' },
      tone: 'emerald',
    },
  ],
};

const AUTO_CYCLE_DELAY_MS = 4600;
const USER_INACTIVITY_RESUME_MS = 12000;
const QUERYING_PHASE_MS = 820;
const STREAM_TICK_MS = 28;
const VOICE_SUBMIT_MS = 1600;

const rootRef = ref<HTMLElement | null>(null);
const chatScrollRef = ref<HTMLElement | null>(null);

const lang = ref<LangCode>('en');
const autoDemoEnabled = ref<boolean>(true);
const mobileDrawerOpen = ref<boolean>(false);
const inputText = ref<string>('');
const isVoiceListening = ref<boolean>(false);
const activeScenarioId = ref<string>('booth2-oee');
const exchanges = ref<ChatExchange[]>([]);
const activeMcpTools = ref<McpToolId[]>([]);
const reducedMotion = ref<boolean>(false);
const shellWidth = ref<number>(typeof window !== 'undefined' ? window.innerWidth : 1024);
const showDockedSidebar = computed<boolean>(() => shellWidth.value >= 600);

let runSequenceId = 0;
let exchangeUidCounter = 0;
let autoCycleIndex = 0;
let isVisible = false;
let userPausedAuto = false;

let activeTimeouts: number[] = [];
let activeStreamInterval: number | null = null;
let autoCycleTimer: number | null = null;
let inactivityResumeTimer: number | null = null;
let voiceSubmitTimer: number | null = null;
let viewportObserver: IntersectionObserver | null = null;
let shellResizeObserver: ResizeObserver | null = null;

const copy = computed(() => UI_COPY[lang.value]);

function clearRunTimers(): void {
  for (const id of activeTimeouts) {
    window.clearTimeout(id);
  }
  activeTimeouts = [];
  if (activeStreamInterval !== null) {
    window.clearInterval(activeStreamInterval);
    activeStreamInterval = null;
  }
}

function clearAutoCycleTimer(): void {
  if (autoCycleTimer !== null) {
    window.clearTimeout(autoCycleTimer);
    autoCycleTimer = null;
  }
}

function clearInactivityTimer(): void {
  if (inactivityResumeTimer !== null) {
    window.clearTimeout(inactivityResumeTimer);
    inactivityResumeTimer = null;
  }
}

function clearVoiceTimer(): void {
  if (voiceSubmitTimer !== null) {
    window.clearTimeout(voiceSubmitTimer);
    voiceSubmitTimer = null;
  }
}

function splitAnswerTokens(text: string): string[] {
  // Support smooth chunked streaming for both space-delimited (EN/HI) and CJK (JA) text
  if (text.includes(' ')) {
    return text.split(/(\s+)/).filter((part) => part.length > 0);
  }
  const chunks: string[] = [];
  for (let i = 0; i < text.length; i += 3) {
    chunks.push(text.slice(i, i + 3));
  }
  return chunks;
}

function formatToolsSummary(tools: McpToolId[]): string {
  const names = tools.map((id) => {
    const found = MCP_TOOLS.find((t) => t.id === id);
    return found ? found.name[lang.value] : id;
  });
  return names.join(' & ');
}

function getPromptText(item: ChatExchange): string {
  return item.customPrompt ? item.customPrompt : item.scenario.userPrompt[lang.value];
}

function getVisibleAnswerText(item: ChatExchange): string {
  const full = item.scenario.answer[lang.value];
  if (item.stage === 'done') return full;
  if (item.stage === 'querying') return '';
  const tokens = splitAnswerTokens(full);
  return tokens.slice(0, item.revealedWords).join('');
}

function scrollChatToBottom(): void {
  void nextTick(() => {
    const el = chatScrollRef.value;
    if (el) {
      el.scrollTop = el.scrollHeight;
    }
  });
}

function canAutoAdvanceNow(): boolean {
  if (!autoDemoEnabled.value || reducedMotion.value) return false;
  if (!isVisible || userPausedAuto || isVoiceListening.value) return false;
  if (typeof document !== 'undefined' && document.visibilityState !== 'visible') return false;
  return true;
}

function scheduleNextAutoCycle(): void {
  clearAutoCycleTimer();
  if (!canAutoAdvanceNow()) return;

  autoCycleTimer = window.setTimeout(() => {
    autoCycleTimer = null;
    if (!canAutoAdvanceNow()) return;
    autoCycleIndex = (autoCycleIndex + 1) % SCENARIOS.length;
    const nextScenario = SCENARIOS[autoCycleIndex] ?? SCENARIOS[0];
    runScenarioExchange(nextScenario, { append: false, isAuto: true });
  }, AUTO_CYCLE_DELAY_MS);
}

function pauseAutoForUserInteraction(): void {
  userPausedAuto = true;
  clearAutoCycleTimer();
  clearInactivityTimer();

  if (!autoDemoEnabled.value) return;

  inactivityResumeTimer = window.setTimeout(() => {
    inactivityResumeTimer = null;
    userPausedAuto = false;
    scheduleNextAutoCycle();
  }, USER_INACTIVITY_RESUME_MS);
}

function runScenarioExchange(
  scenario: WorkspaceScenario,
  opts: { customPrompt?: string; append?: boolean; isAuto?: boolean } = {},
): void {
  clearRunTimers();
  clearAutoCycleTimer();

  runSequenceId += 1;
  const seqId = runSequenceId;
  activeScenarioId.value = scenario.id;

  const idxInPool = SCENARIOS.findIndex((s) => s.id === scenario.id);
  if (idxInPool >= 0) {
    autoCycleIndex = idxInPool;
  }

  const entry: ChatExchange = {
    uid: ++exchangeUidCounter,
    scenarioId: opts.customPrompt ? 'custom' : scenario.id,
    customPrompt: opts.customPrompt,
    scenario,
    stage: reducedMotion.value ? 'done' : 'querying',
    revealedWords: reducedMotion.value ? 9999 : 0,
    traceOpen: false,
  };

  if (opts.append) {
    // Keep last 4 exchanges to keep DOM light and crisp
    exchanges.value = [...exchanges.value.slice(-3), entry];
  } else {
    exchanges.value = [entry];
  }
  scrollChatToBottom();

  if (reducedMotion.value) {
    activeMcpTools.value = [];
    if (opts.isAuto) {
      scheduleNextAutoCycle();
    }
    return;
  }

  // Light up exact matching MCP tools in the sidebar
  activeMcpTools.value = [...scenario.tools];

  // Transition from Querying Spinner -> Word-by-Word Streaming
  const queryTimer = window.setTimeout(() => {
    if (seqId !== runSequenceId) return;
    const target = exchanges.value.find((e) => e.uid === entry.uid);
    if (!target) return;

    target.stage = 'streaming';
    target.revealedWords = 0;
    scrollChatToBottom();

    activeStreamInterval = window.setInterval(() => {
      if (seqId !== runSequenceId) {
        if (activeStreamInterval !== null) {
          window.clearInterval(activeStreamInterval);
          activeStreamInterval = null;
        }
        return;
      }
      const current = exchanges.value.find((e) => e.uid === entry.uid);
      if (!current) {
        if (activeStreamInterval !== null) {
          window.clearInterval(activeStreamInterval);
          activeStreamInterval = null;
        }
        return;
      }

      const tokens = splitAnswerTokens(current.scenario.answer[lang.value]);
      current.revealedWords += 2;
      scrollChatToBottom();

      if (current.revealedWords >= tokens.length) {
        if (activeStreamInterval !== null) {
          window.clearInterval(activeStreamInterval);
          activeStreamInterval = null;
        }
        current.stage = 'done';
        current.revealedWords = tokens.length;
        activeMcpTools.value = [];
        scrollChatToBottom();

        if (canAutoAdvanceNow()) {
          scheduleNextAutoCycle();
        }
      }
    }, STREAM_TICK_MS);
  }, QUERYING_PHASE_MS);

  activeTimeouts.push(queryTimer);
}

function matchScenarioByKeywords(raw: string): WorkspaceScenario {
  const q = raw.toLowerCase();
  if (/loto|safety|sop|lock|breaker|ahu|सुरक्षा|लॉक|安全|手順/.test(q)) {
    return SCENARIOS[3];
  }
  if (/oven|temp|zone|burner|damper|thermal|ओवन|तापमान|炉|温度/.test(q)) {
    return SCENARIOS[2];
  }
  if (/pms|shift|takt|output|ems|energy|kwh|production|शिफ्ट|उत्पादन|ऊर्जा|シフト|生産|電力/.test(q)) {
    return SCENARIOS[1];
  }
  if (/oee|booth|defect|vision|cam|pinhole|load|kw|बूथ|दोष|ブース|欠陥/.test(q)) {
    return SCENARIOS[0];
  }
  return FALLBACK_CUSTOM_SCENARIO;
}

function handleSelectScenario(scenario: WorkspaceScenario): void {
  mobileDrawerOpen.value = false;
  cancelVoiceInput();
  pauseAutoForUserInteraction();
  runScenarioExchange(scenario, { append: false, isAuto: false });
}

function handleNewChat(): void {
  mobileDrawerOpen.value = false;
  cancelVoiceInput();
  pauseAutoForUserInteraction();
  clearRunTimers();
  runSequenceId += 1;
  activeMcpTools.value = [];
  activeScenarioId.value = '';
  exchanges.value = [];
}

function handleSendCustom(): void {
  const trimmed = inputText.value.trim();
  if (!trimmed) return;
  cancelVoiceInput();
  pauseAutoForUserInteraction();
  const matched = matchScenarioByKeywords(trimmed);
  inputText.value = '';
  runScenarioExchange(matched, { customPrompt: trimmed, append: exchanges.value.length > 0, isAuto: false });
}

function toggleAutoDemo(): void {
  autoDemoEnabled.value = !autoDemoEnabled.value;
  if (autoDemoEnabled.value) {
    userPausedAuto = false;
    clearInactivityTimer();
    if (exchanges.value.length === 0) {
      runScenarioExchange(SCENARIOS[0], { append: false, isAuto: true });
    } else {
      scheduleNextAutoCycle();
    }
  } else {
    clearAutoCycleTimer();
    clearInactivityTimer();
  }
}

function switchLanguage(nextLang: LangCode): void {
  lang.value = nextLang;
  pauseAutoForUserInteraction();
  // If any exchange is mid-stream, normalize revealed token index cleanly for the new language
  for (const ex of exchanges.value) {
    if (ex.stage === 'done') {
      ex.revealedWords = splitAnswerTokens(ex.scenario.answer[nextLang]).length;
    }
  }
}

function toggleTrace(uid: number): void {
  pauseAutoForUserInteraction();
  const target = exchanges.value.find((e) => e.uid === uid);
  if (target && target.stage !== 'querying') {
    target.traceOpen = !target.traceOpen;
    scrollChatToBottom();
  }
}

function cancelVoiceInput(): void {
  clearVoiceTimer();
  isVoiceListening.value = false;
}

function toggleVoiceMic(): void {
  if (isVoiceListening.value) {
    cancelVoiceInput();
    return;
  }
  pauseAutoForUserInteraction();
  isVoiceListening.value = true;
  clearVoiceTimer();

  voiceSubmitTimer = window.setTimeout(() => {
    voiceSubmitTimer = null;
    isVoiceListening.value = false;
    // Submit a realistic spoken plant query (rotating next scenario from current)
    const nextIdx = (autoCycleIndex + 1) % SCENARIOS.length;
    const spokenScenario = SCENARIOS[nextIdx] ?? SCENARIOS[0];
    runScenarioExchange(spokenScenario, { append: exchanges.value.length > 0, isAuto: false });
  }, VOICE_SUBMIT_MS);
}

function isToolLive(id: McpToolId): boolean {
  return activeMcpTools.value.includes(id);
}

function handleVisibilityChange(): void {
  if (document.visibilityState === 'visible') {
    if (canAutoAdvanceNow() && exchanges.value.every((e) => e.stage === 'done')) {
      scheduleNextAutoCycle();
    }
  } else {
    clearAutoCycleTimer();
  }
}

watch(mobileDrawerOpen, (open) => {
  if (open) {
    pauseAutoForUserInteraction();
  }
});

onMounted(() => {
  reducedMotion.value = prefersReducedMotionNow();

  if (rootRef.value) {
    if (rootRef.value.clientWidth > 0) {
      shellWidth.value = rootRef.value.clientWidth;
    }
    if (typeof ResizeObserver !== 'undefined') {
      shellResizeObserver = new ResizeObserver((entries) => {
        const w = entries[0]?.contentRect.width ?? rootRef.value?.clientWidth ?? 0;
        if (w > 0) {
          shellWidth.value = w;
          if (w >= 600 && mobileDrawerOpen.value) {
            mobileDrawerOpen.value = false;
          }
        }
      });
      shellResizeObserver.observe(rootRef.value);
    }
  }

  if (typeof document !== 'undefined') {
    document.addEventListener('visibilitychange', handleVisibilityChange);
  }

  if (rootRef.value && typeof IntersectionObserver !== 'undefined') {
    viewportObserver = new IntersectionObserver(
      (entries) => {
        const visible = entries.some((entry) => entry.isIntersecting && entry.intersectionRatio >= 0.18);
        const becameVisible = visible && !isVisible;
        isVisible = visible;

        if (visible) {
          if (becameVisible && exchanges.value.length === 0) {
            runScenarioExchange(SCENARIOS[0], { append: false, isAuto: true });
          } else if (canAutoAdvanceNow() && exchanges.value.every((e) => e.stage === 'done')) {
            scheduleNextAutoCycle();
          }
        } else {
          clearAutoCycleTimer();
        }
      },
      { threshold: [0, 0.18, 0.45] },
    );
    viewportObserver.observe(rootRef.value);
  } else {
    isVisible = true;
    runScenarioExchange(SCENARIOS[0], { append: false, isAuto: true });
  }
});

onUnmounted(() => {
  runSequenceId += 1;
  clearRunTimers();
  clearAutoCycleTimer();
  clearInactivityTimer();
  clearVoiceTimer();
  viewportObserver?.disconnect();
  viewportObserver = null;
  shellResizeObserver?.disconnect();
  shellResizeObserver = null;
  if (typeof document !== 'undefined') {
    document.removeEventListener('visibilitychange', handleVisibilityChange);
  }
});
</script>

<template>
  <div
    ref="rootRef"
    class="relative w-full h-[clamp(250px,42svh,380px)] sm:h-[clamp(290px,46svh,440px)] md:h-[clamp(255px,70svh,516px)] lg:h-[clamp(420px,74svh,552px)] rounded-2xl bg-white border border-emerald-200/80 shadow-[0_24px_60px_-28px_rgba(6,78,59,0.2)] overflow-hidden flex text-[#0F172A] font-sans antialiased"
    role="region"
    aria-label="i-Assist On-Premise Industrial AI Workspace"
  >
    <!-- ====================================================================== -->
    <!-- DOCKED LEFT SIDEBAR (Container >= 600px): Emerald Enterprise Nav       -->
    <!-- ====================================================================== -->
    <aside
      v-if="showDockedSidebar"
      class="flex w-52 xl:w-60 shrink-0 flex-col bg-emerald-50/80 border-r border-emerald-200/70 min-h-0"
      aria-label="i-Assist tools and recent queries"
    >
      <!-- Sidebar Brand Header -->
      <div class="px-4 py-3.5 border-b border-emerald-200/70 flex items-center gap-2.5 shrink-0">
        <div class="w-9 h-9 rounded-xl bg-emerald-600 flex items-center justify-center shadow-xs shrink-0">
          <svg class="w-5 h-5" viewBox="0 0 48 48" fill="none" aria-hidden="true">
            <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" fill="#064E3B" stroke="#6EE7B7" stroke-width="2.6" />
            <line x1="15" y1="19" x2="24" y2="24" stroke="#A7F3D0" stroke-width="2" />
            <line x1="33" y1="19" x2="24" y2="24" stroke="#A7F3D0" stroke-width="2" />
            <line x1="15" y1="29" x2="24" y2="24" stroke="#6EE7B7" stroke-width="2" />
            <line x1="33" y1="29" x2="24" y2="24" stroke="#6EE7B7" stroke-width="2" />
            <circle cx="24" cy="24" r="4.5" fill="#34D399" stroke="#FFFFFF" stroke-width="1.6" />
          </svg>
        </div>
        <div class="min-w-0">
          <p class="font-display text-sm font-bold text-[#0F172A] leading-tight truncate">
            i-Assist
          </p>
          <p class="text-[11px] font-medium text-emerald-800/80 leading-tight truncate">
            {{ copy.companySub }}
          </p>
        </div>
      </div>

      <!-- + New Chat Button -->
      <div class="px-3 pt-3 pb-2 shrink-0">
        <button
          type="button"
          class="w-full min-h-[36px] rounded-xl bg-white hover:bg-emerald-600 text-emerald-800 hover:text-white border border-emerald-300/90 hover:border-emerald-600 px-3 py-1.5 text-xs font-semibold flex items-center justify-center gap-1.5 shadow-2xs transition-colors cursor-pointer"
          @click="handleNewChat"
        >
          <span>{{ copy.newChat }}</span>
        </button>
      </div>

      <!-- Scrollable Sidebar Body: Connected MCP Tools + Recent Queries -->
      <div class="flex-1 min-h-0 overflow-y-auto no-scrollbar px-3 py-2 space-y-4">
        <!-- CONNECTED MCP TOOLS -->
        <div>
          <p class="px-1.5 mb-1.5 text-[10px] font-semibold uppercase tracking-[0.1em] text-emerald-900/70">
            {{ copy.connectedTools }}
          </p>
          <ul class="space-y-1">
            <li
              v-for="tool in MCP_TOOLS"
              :key="`desk-tool-${tool.id}`"
              class="rounded-lg px-2 py-1.5 flex items-center justify-between gap-2 text-xs font-medium transition-all duration-200 border"
              :class="
                isToolLive(tool.id)
                  ? 'bg-emerald-100/90 border-emerald-400/80 text-emerald-950 shadow-2xs'
                  : 'bg-transparent border-transparent text-slate-700'
              "
            >
              <div class="flex items-center gap-2 min-w-0">
                <span class="relative flex h-2 w-2 shrink-0" aria-hidden="true">
                  <span
                    v-if="isToolLive(tool.id)"
                    class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-85"
                  />
                  <span
                    class="relative inline-flex rounded-full h-2 w-2 transition-colors"
                    :class="isToolLive(tool.id) ? 'bg-emerald-500 ring-2 ring-emerald-300' : 'bg-emerald-500/75'"
                  />
                </span>
                <span class="truncate">{{ tool.name[lang] }}</span>
              </div>
              <span
                v-if="isToolLive(tool.id)"
                class="shrink-0 rounded-full bg-emerald-600 px-1.5 py-0.5 text-[9px] font-bold tracking-wider text-white"
              >
                {{ copy.liveBadge }}
              </span>
            </li>
          </ul>
        </div>

        <!-- RECENT QUERIES -->
        <div>
          <p class="px-1.5 mb-1.5 text-[10px] font-semibold uppercase tracking-[0.1em] text-emerald-900/70">
            {{ copy.recentQueries }}
          </p>
          <div class="space-y-1">
            <button
              v-for="sc in SCENARIOS"
              :key="`desk-recent-${sc.id}`"
              type="button"
              class="w-full text-left rounded-lg px-2.5 py-2 text-xs font-medium transition-colors cursor-pointer flex items-center gap-2"
              :class="
                activeScenarioId === sc.id && exchanges.length > 0
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'text-slate-700 hover:bg-emerald-100/80 hover:text-emerald-950'
              "
              @click="handleSelectScenario(sc)"
            >
              <span
                class="w-1.5 h-1.5 rounded-full shrink-0"
                :class="activeScenarioId === sc.id && exchanges.length > 0 ? 'bg-emerald-200' : 'bg-emerald-500/50'"
                aria-hidden="true"
              />
              <span class="truncate">{{ sc.sidebarLabel[lang] }}</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Bottom Local Node Badge -->
      <div class="px-3 py-2.5 border-t border-emerald-200/70 bg-emerald-100/50 shrink-0">
        <div class="flex items-center gap-2 text-[11px] font-semibold text-emerald-900">
          <span class="w-2 h-2 rounded-full bg-emerald-600 shrink-0" aria-hidden="true" />
          <span class="truncate">{{ copy.localNode }}</span>
        </div>
      </div>
    </aside>

    <!-- ====================================================================== -->
    <!-- SLIDE-OVER SIDEBAR DRAWER (Compact Containers < 600px)                 -->
    <!-- ====================================================================== -->
    <Transition name="assist-drawer-fade">
      <div
        v-if="!showDockedSidebar && mobileDrawerOpen"
        class="absolute inset-0 z-40 flex"
        role="dialog"
        aria-modal="true"
        aria-label="i-Assist menu"
      >
        <div
          class="absolute inset-0 bg-slate-950/45 backdrop-blur-[2px]"
          aria-hidden="true"
          @click="mobileDrawerOpen = false"
        />
        <aside class="relative z-10 w-[80%] max-w-[260px] h-full bg-emerald-50 border-r border-emerald-200 shadow-2xl flex flex-col min-h-0">
          <div class="px-3.5 py-3 border-b border-emerald-200/80 flex items-center justify-between gap-2 shrink-0">
            <div class="flex items-center gap-2 min-w-0">
              <div class="w-8 h-8 rounded-lg bg-emerald-600 flex items-center justify-center shrink-0">
                <svg class="w-5 h-5" viewBox="0 0 48 48" fill="none" aria-hidden="true">
                  <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" fill="#064E3B" stroke="#6EE7B7" stroke-width="2.6" />
                  <circle cx="24" cy="24" r="5" fill="#34D399" stroke="#FFFFFF" stroke-width="1.6" />
                </svg>
              </div>
              <div class="min-w-0">
                <p class="font-display text-sm font-bold text-[#0F172A] leading-tight truncate">i-Assist</p>
                <p class="text-[10.5px] font-medium text-emerald-800/80 truncate">{{ copy.companySub }}</p>
              </div>
            </div>
            <button
              type="button"
              class="min-h-[34px] min-w-[34px] rounded-lg bg-white border border-emerald-200 text-slate-700 flex items-center justify-center cursor-pointer shrink-0"
              :aria-label="copy.closeMenu"
              @click="mobileDrawerOpen = false"
            >
              ✕
            </button>
          </div>

          <div class="px-3 pt-2.5 pb-1.5 shrink-0">
            <button
              type="button"
              class="w-full min-h-[36px] rounded-xl bg-white text-emerald-800 border border-emerald-300 px-3 py-1.5 text-xs font-semibold cursor-pointer"
              @click="handleNewChat"
            >
              {{ copy.newChat }}
            </button>
          </div>

          <div class="flex-1 min-h-0 overflow-y-auto no-scrollbar px-3 py-2 space-y-3.5">
            <div>
              <p class="px-1 mb-1 text-[10px] font-semibold uppercase tracking-[0.1em] text-emerald-900/70">
                {{ copy.connectedTools }}
              </p>
              <ul class="space-y-1">
                <li
                  v-for="tool in MCP_TOOLS"
                  :key="`mob-tool-${tool.id}`"
                  class="rounded-lg px-2 py-1.5 flex items-center justify-between gap-2 text-xs font-medium border"
                  :class="
                    isToolLive(tool.id)
                      ? 'bg-emerald-100 border-emerald-400 text-emerald-950'
                      : 'bg-transparent border-transparent text-slate-700'
                  "
                >
                  <div class="flex items-center gap-2 min-w-0">
                    <span class="relative flex h-2 w-2 shrink-0" aria-hidden="true">
                      <span v-if="isToolLive(tool.id)" class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-85" />
                      <span class="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
                    </span>
                    <span class="truncate">{{ tool.name[lang] }}</span>
                  </div>
                  <span
                    v-if="isToolLive(tool.id)"
                    class="rounded-full bg-emerald-600 px-1.5 py-0.5 text-[9px] font-bold text-white shrink-0"
                  >
                    {{ copy.liveBadge }}
                  </span>
                </li>
              </ul>
            </div>

            <div>
              <p class="px-1 mb-1 text-[10px] font-semibold uppercase tracking-[0.1em] text-emerald-900/70">
                {{ copy.recentQueries }}
              </p>
              <div class="space-y-1">
                <button
                  v-for="sc in SCENARIOS"
                  :key="`mob-recent-${sc.id}`"
                  type="button"
                  class="w-full text-left rounded-lg px-2.5 py-2 text-xs font-medium cursor-pointer flex items-center gap-2"
                  :class="
                    activeScenarioId === sc.id && exchanges.length > 0
                      ? 'bg-emerald-600 text-white'
                      : 'text-slate-700 hover:bg-emerald-100'
                  "
                  @click="handleSelectScenario(sc)"
                >
                  <span class="truncate">{{ sc.sidebarLabel[lang] }}</span>
                </button>
              </div>
            </div>
          </div>

          <div class="px-3 py-2.5 border-t border-emerald-200/80 bg-emerald-100/60 shrink-0 text-[11px] font-semibold text-emerald-900 flex items-center gap-2">
            <span class="w-2 h-2 rounded-full bg-emerald-600 shrink-0" aria-hidden="true" />
            <span class="truncate">{{ copy.localNode }}</span>
          </div>
        </aside>
      </div>
    </Transition>

    <!-- ====================================================================== -->
    <!-- MAIN CHAT WORKSPACE COLUMN                                             -->
    <!-- ====================================================================== -->
    <div class="flex-1 min-w-0 flex flex-col min-h-0 bg-white">
      <!-- TOP HEADER BAR -->
      <header class="shrink-0 px-3 sm:px-4 py-2.5 border-b border-emerald-100 bg-white flex flex-wrap items-center justify-between gap-2">
        <div class="flex items-center gap-2 min-w-0">
          <!-- Compact Sidebar Hamburger Toggle -->
          <button
            v-if="!showDockedSidebar"
            type="button"
            class="min-h-[34px] min-w-[34px] rounded-lg bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-emerald-800 flex items-center justify-center cursor-pointer shrink-0"
            :aria-label="copy.openMenu"
            @click="mobileDrawerOpen = true"
          >
            <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <path d="M4 7h16M4 12h16M4 17h12" stroke-linecap="round" />
            </svg>
          </button>

          <div class="min-w-0">
            <p class="text-xs sm:text-[13px] font-bold text-[#0F172A] leading-tight truncate">
              {{ copy.headerTitle }}
            </p>
            <p class="hidden sm:block text-[11px] font-medium text-slate-500 leading-tight truncate">
              {{ copy.headerSubtitle }}
            </p>
          </div>
        </div>

        <!-- Header Right Controls: Language Switcher + Auto Demo + 18 ms Air-Gapped Pill -->
        <div class="flex flex-wrap items-center gap-1.5 sm:gap-2">
          <!-- Compact Emerald Language Switcher -->
          <div
            class="inline-flex items-center gap-1 rounded-lg bg-emerald-50/90 border border-emerald-200/80 p-0.5"
            role="group"
            aria-label="Workspace language"
          >
            <button
              v-for="opt in LANG_OPTIONS"
              :key="`lang-${opt.code}`"
              type="button"
              class="px-2 py-1 rounded-md text-[11px] font-semibold transition-colors cursor-pointer leading-none"
              :class="
                lang === opt.code
                  ? 'bg-emerald-600 text-white shadow-2xs'
                  : 'text-emerald-900/75 hover:text-emerald-950'
              "
              @click="switchLanguage(opt.code)"
            >
              {{ opt.label }}
            </button>
          </div>

          <!-- Auto Demo: ON / OFF Toggle -->
          <button
            type="button"
            class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold border transition-colors cursor-pointer leading-none inline-flex items-center gap-1.5"
            :class="
              autoDemoEnabled
                ? 'bg-emerald-50 border-emerald-300 text-emerald-800 hover:bg-emerald-100'
                : 'bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100'
            "
            :aria-pressed="autoDemoEnabled"
            @click="toggleAutoDemo"
          >
            <span
              class="w-1.5 h-1.5 rounded-full"
              :class="autoDemoEnabled ? 'bg-emerald-500' : 'bg-slate-400'"
              aria-hidden="true"
            />
            <span>{{ autoDemoEnabled ? copy.autoDemoOn : copy.autoDemoOff }}</span>
          </button>

          <!-- 18 ms · Air-Gapped Pill -->
          <span
            class="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-1 text-[11px] font-semibold text-emerald-800 leading-none"
          >
            <span class="w-1.5 h-1.5 rounded-full bg-emerald-500" aria-hidden="true" />
            <span>{{ copy.airGappedPill }}</span>
          </span>
        </div>
      </header>

      <!-- CHAT MESSAGE FEED (min-h-0 flex-1 overflow-y-auto — Zero Clipping on Any Screen Height) -->
      <div
        ref="chatScrollRef"
        class="flex-1 min-h-0 overflow-y-auto px-3 sm:px-5 py-3.5 sm:py-4 space-y-4 bg-gradient-to-b from-emerald-50/20 via-white to-white"
      >
        <!-- CLEAN WELCOME STATE (Shown after + New Chat) -->
        <div
          v-if="exchanges.length === 0"
          class="min-h-full flex flex-col items-center justify-center text-center max-w-lg mx-auto py-3 space-y-4"
        >
          <div class="w-11 h-11 rounded-2xl bg-emerald-600 flex items-center justify-center shadow-md">
            <svg class="w-6 h-6" viewBox="0 0 48 48" fill="none" aria-hidden="true">
              <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" fill="#064E3B" stroke="#6EE7B7" stroke-width="2.6" />
              <circle cx="24" cy="24" r="5" fill="#34D399" stroke="#FFFFFF" stroke-width="1.6" />
            </svg>
          </div>
          <div class="space-y-1">
            <h3 class="font-display text-base sm:text-lg font-bold text-[#0F172A]">
              {{ copy.welcomeHeading }}
            </h3>
            <p class="text-xs sm:text-[13px] text-slate-600 leading-relaxed">
              {{ copy.welcomeBody }}
            </p>
          </div>
          <div class="w-full grid grid-cols-1 sm:grid-cols-2 gap-2 text-left">
            <button
              v-for="sc in SCENARIOS"
              :key="`starter-${sc.id}`"
              type="button"
              class="rounded-xl bg-white hover:bg-emerald-50/90 border border-emerald-200/90 hover:border-emerald-400 p-2.5 transition-all cursor-pointer shadow-2xs"
              @click="handleSelectScenario(sc)"
            >
              <p class="text-xs font-bold text-emerald-900">{{ sc.sidebarLabel[lang] }}</p>
              <p class="mt-0.5 text-[11px] text-slate-600 leading-snug">{{ sc.starterSubtitle[lang] }}</p>
            </button>
          </div>
        </div>

        <!-- ACTIVE CONVERSATION EXCHANGES -->
        <template v-else>
          <div
            v-for="item in exchanges"
            :key="item.uid"
            class="space-y-3"
          >
            <!-- 1. Right-Aligned Emerald User Bubble -->
            <div class="flex justify-end assist-msg-in">
              <div class="max-w-[88%] sm:max-w-[80%] rounded-2xl rounded-br-sm bg-emerald-600 text-white px-3.5 py-2.5 text-xs sm:text-[13.5px] font-medium leading-relaxed shadow-xs">
                {{ getPromptText(item) }}
              </div>
            </div>

            <!-- 2. Left-Aligned i-Assist Response -->
            <div class="flex items-start gap-2.5 assist-msg-in">
              <!-- Compact Emerald Hex Avatar -->
              <div class="w-7 h-7 rounded-lg bg-emerald-600 flex items-center justify-center shrink-0 mt-0.5 shadow-2xs">
                <svg class="w-4 h-4" viewBox="0 0 48 48" fill="none" aria-hidden="true">
                  <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" fill="#064E3B" stroke="#6EE7B7" stroke-width="3" />
                  <circle cx="24" cy="24" r="5.5" fill="#34D399" stroke="#FFFFFF" stroke-width="1.6" />
                </svg>
              </div>

              <div class="flex-1 min-w-0 space-y-2.5">
                <!-- MCP Tool Activity / Trace Pill -->
                <div>
                  <div
                    v-if="item.stage === 'querying'"
                    class="inline-flex items-center gap-2 rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 text-[11.5px] font-semibold text-emerald-800"
                  >
                    <svg class="w-3.5 h-3.5 text-emerald-600 animate-spin shrink-0" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                      <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-opacity="0.25" stroke-width="3" />
                      <path d="M12 3a9 9 0 0 1 9 9" stroke="currentColor" stroke-width="3" stroke-linecap="round" />
                    </svg>
                    <span>{{ copy.queryingPrefix }} {{ formatToolsSummary(item.scenario.tools) }}...</span>
                  </div>

                  <button
                    v-else
                    type="button"
                    class="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 hover:bg-emerald-100 border border-emerald-200/90 px-3 py-1 text-[11.5px] font-semibold text-emerald-800 transition-colors cursor-pointer"
                    :aria-expanded="item.traceOpen"
                    @click="toggleTrace(item.uid)"
                  >
                    <span class="text-emerald-600 font-bold" aria-hidden="true">✓</span>
                    <span>
                      {{ copy.queriedPrefix }} {{ formatToolsSummary(item.scenario.tools) }} · {{ item.scenario.latencyMs }} ms {{ copy.localSuffix }}
                    </span>
                    <span
                      class="text-[10px] transition-transform duration-200"
                      :class="item.traceOpen ? 'rotate-180' : ''"
                      aria-hidden="true"
                    >
                      ▾
                    </span>
                  </button>

                  <!-- Expandable Dark Terminal MCP Trace Box -->
                  <div
                    v-if="item.traceOpen && item.stage !== 'querying'"
                    class="mt-2 rounded-xl bg-[#0F172A] border border-emerald-500/30 px-3 py-2 text-[11px] font-mono text-emerald-300 leading-relaxed overflow-x-auto"
                  >
                    <span class="text-emerald-400 select-none">$ </span>{{ item.scenario.mcpTrace }}
                  </div>
                </div>

                <!-- Word-by-Word Streaming Localized Answer -->
                <div
                  v-if="item.stage !== 'querying'"
                  class="rounded-2xl rounded-tl-sm bg-slate-50/90 border border-slate-200/80 px-3.5 py-2.5 text-xs sm:text-[13.5px] text-slate-800 leading-relaxed"
                >
                  <span>{{ getVisibleAnswerText(item) }}</span>
                  <span
                    v-if="item.stage === 'streaming'"
                    class="assist-stream-cursor inline-block align-middle ml-0.5 w-[2px] h-[14px] bg-emerald-600"
                    aria-hidden="true"
                  />
                </div>

                <!-- 3 Crisp Stagger-Animated Inline KPI Metric Cards -->
                <div
                  v-if="item.stage === 'done'"
                  class="grid grid-cols-1 sm:grid-cols-3 gap-2"
                >
                  <div
                    v-for="(kpi, kIdx) in item.scenario.kpis"
                    :key="`${item.uid}-kpi-${kIdx}`"
                    class="assist-kpi-in rounded-xl bg-white border border-emerald-200/80 px-3 py-2 shadow-2xs"
                    :style="{ animationDelay: `${kIdx * 90}ms` }"
                  >
                    <p class="text-[11px] font-medium text-slate-500 leading-tight truncate">
                      {{ kpi.label[lang] }}
                    </p>
                    <div class="mt-1 flex items-center justify-between gap-1.5">
                      <span class="font-display text-sm font-bold text-[#0F172A] tabular-nums">
                        {{ kpi.value }}
                      </span>
                      <span
                        class="rounded-full px-2 py-0.5 text-[10.5px] font-semibold leading-none whitespace-nowrap"
                        :class="
                          kpi.tone === 'amber'
                            ? 'bg-amber-50 text-amber-800 border border-amber-200'
                            : 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                        "
                      >
                        {{ kpi.status[lang] }}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>
      </div>

      <!-- BOTTOM COMPOSER AREA: Voice Banner + Quick Prompt Chips + Real Input -->
      <div class="shrink-0 border-t border-emerald-100 bg-emerald-50/35 px-3 sm:px-4 py-2.5 space-y-2">
        <!-- Animated 5-Bar Edge Voice Listening Banner -->
        <Transition name="assist-voice-slide">
          <div
            v-if="isVoiceListening"
            class="rounded-xl bg-emerald-600 text-white px-3 py-2 flex flex-wrap items-center justify-between gap-2 shadow-sm"
            role="status"
            aria-live="polite"
          >
            <div class="flex items-center gap-2.5 min-w-0">
              <div class="flex items-end gap-0.5 h-4 shrink-0" aria-hidden="true">
                <span class="assist-wave-bar w-1 rounded-full bg-emerald-200" style="animation-delay: 0ms;" />
                <span class="assist-wave-bar w-1 rounded-full bg-white" style="animation-delay: 120ms;" />
                <span class="assist-wave-bar w-1 rounded-full bg-emerald-100" style="animation-delay: 240ms;" />
                <span class="assist-wave-bar w-1 rounded-full bg-white" style="animation-delay: 360ms;" />
                <span class="assist-wave-bar w-1 rounded-full bg-emerald-200" style="animation-delay: 180ms;" />
              </div>
              <span class="text-xs font-medium truncate">
                {{ copy.voiceListening }}
              </span>
            </div>
            <button
              type="button"
              class="shrink-0 rounded-lg bg-white/15 hover:bg-white/25 px-2.5 py-1 text-[11px] font-semibold text-white transition-colors cursor-pointer"
              @click="cancelVoiceInput"
            >
              {{ copy.cancel }}
            </button>
          </div>
        </Transition>

        <!-- Quick Prompt Chips (flex-wrap, Zero Horizontal Overflow) -->
        <div class="flex flex-wrap items-center gap-1.5">
          <button
            v-for="sc in SCENARIOS"
            :key="`chip-${sc.id}`"
            type="button"
            class="rounded-full px-2.5 py-1 text-[11px] font-semibold border transition-colors cursor-pointer leading-none"
            :class="
              activeScenarioId === sc.id && exchanges.length > 0
                ? 'bg-emerald-600 text-white border-emerald-600'
                : 'bg-white hover:bg-emerald-50 text-emerald-900 border-emerald-200/90 hover:border-emerald-400'
            "
            @click="handleSelectScenario(sc)"
          >
            {{ sc.chipLabel[lang] }}
          </button>
        </div>

        <!-- Real Type-and-Send Input + Voice Mic + Emerald Send Button -->
        <form class="flex items-center gap-2" @submit.prevent="handleSendCustom">
          <div class="flex-1 min-w-0 relative flex items-center rounded-xl bg-white border border-emerald-200 focus-within:border-emerald-500 focus-within:ring-2 focus-within:ring-emerald-500/20 transition-all shadow-2xs">
            <input
              v-model="inputText"
              type="text"
              class="w-full min-h-[38px] bg-transparent pl-3 pr-2 py-2 text-xs sm:text-[13px] text-[#0F172A] placeholder:text-slate-400 focus:outline-none"
              :placeholder="copy.inputPlaceholder"
              @focus="pauseAutoForUserInteraction"
            />
            <button
              type="button"
              class="mr-1 min-h-[32px] min-w-[32px] rounded-lg flex items-center justify-center transition-colors cursor-pointer shrink-0"
              :class="
                isVoiceListening
                  ? 'bg-emerald-600 text-white'
                  : 'text-emerald-700 hover:bg-emerald-50'
              "
              :aria-label="copy.micAria"
              :aria-pressed="isVoiceListening"
              @click="toggleVoiceMic"
            >
              <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <rect x="9" y="2.5" width="6" height="11" rx="3" />
                <path d="M5.5 10.5a6.5 6.5 0 0 0 13 0M12 17v4.5M8.5 21.5h7" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </button>
          </div>

          <button
            type="submit"
            class="min-h-[38px] min-w-[38px] rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-45 text-white flex items-center justify-center shadow-xs transition-colors cursor-pointer shrink-0"
            :aria-label="copy.sendAria"
            :disabled="!inputText.trim()"
          >
            <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true">
              <path d="M12 19V5M6 11l6-6 6 6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.assist-msg-in {
  animation: assistMsgIn 280ms cubic-bezier(0.22, 1, 0.36, 1) both;
}

@keyframes assistMsgIn {
  0% {
    opacity: 0;
    transform: translateY(6px);
  }
  100% {
    opacity: 1;
    transform: translateY(0);
  }
}

.assist-kpi-in {
  animation: assistKpiIn 320ms cubic-bezier(0.22, 1, 0.36, 1) both;
}

@keyframes assistKpiIn {
  0% {
    opacity: 0;
    transform: translateY(8px);
  }
  100% {
    opacity: 1;
    transform: translateY(0);
  }
}

.assist-stream-cursor {
  animation: assistCursorBlink 0.72s steps(2, start) infinite;
}

@keyframes assistCursorBlink {
  0%,
  49% {
    opacity: 1;
  }
  50%,
  100% {
    opacity: 0;
  }
}

.assist-wave-bar {
  height: 5px;
  animation: assistWaveBounce 0.7s ease-in-out infinite;
}

@keyframes assistWaveBounce {
  0%,
  100% {
    height: 5px;
  }
  50% {
    height: 15px;
  }
}

.assist-drawer-fade-enter-active,
.assist-drawer-fade-leave-active {
  transition: opacity 0.2s ease;
}
.assist-drawer-fade-enter-from,
.assist-drawer-fade-leave-to {
  opacity: 0;
}

.assist-voice-slide-enter-active,
.assist-voice-slide-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.assist-voice-slide-enter-from,
.assist-voice-slide-leave-to {
  opacity: 0;
  transform: translateY(4px);
}

@media (prefers-reduced-motion: reduce) {
  .assist-msg-in,
  .assist-kpi-in,
  .assist-stream-cursor,
  .assist-wave-bar {
    animation: none;
  }
}
</style>
