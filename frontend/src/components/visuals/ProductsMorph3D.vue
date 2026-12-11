<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import {
  detectWebGLSupport,
  getMaxTextureAnisotropy,
  getRecommendedPixelRatio,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

export type MorphProductId = 'i-tips' | 'i-vision' | 'i-assist';

interface Props {
  activeProduct: MorphProductId;
  scrubProgress?: number;
  mobileStandalone?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  scrubProgress: 0,
  mobileStandalone: false,
});

interface HudMeta {
  index: string;
  hudTitle: string;
  hudTag: string;
  accentHex: string;
  detailLine: string;
}

const HUD_BY_PRODUCT: Record<MorphProductId, HudMeta> = {
  'i-tips': {
    index: '01',
    hudTitle: '01 · INDUSTRIAL IOT SUITE',
    hudTag: 'LIVE DASHBOARDS · EMS & PMS',
    accentHex: '#2678C5',
    detailLine: 'SHOP-FLOOR PLCS TO MANAGEMENT DASHBOARDS',
  },
  'i-vision': {
    index: '02',
    hudTitle: '02 · MACHINE-VISION INSPECTION',
    hudTag: 'AI STUDIO · MULTI-CAM',
    accentHex: '#4F46E5',
    detailLine: 'REAL-TIME CONVEYOR QA · OK / DEFECT BOUNDING BOXES · EDGE GPU',
  },
  'i-assist': {
    index: '03',
    hudTitle: '03 · INDUSTRIAL EDGE-AI COMPUTE',
    hudTag: '100% ON-PREMISE · AIR-GAPPED',
    accentHex: '#0D9488',
    detailLine: 'ON-PREMISE APPLIANCE · MULTILINGUAL VOICE & RAG · ZERO CLOUD',
  },
};

const activeHud = computed(() => HUD_BY_PRODUCT[props.activeProduct]);

// Live i-Assist Multilingual On-Premise Streaming State (Randomized Non-Repeating Pool)
type AssistLangCode = 'en' | 'hi' | 'ja';

interface AssistQueryItem {
  prompt: string;
  response: string;
}

interface AssistLangTab {
  code: AssistLangCode;
  label: string;
  badge: string;
  accentHex: number;
}

const ASSIST_LANG_TABS: AssistLangTab[] = [
  { code: 'en', label: 'English', badge: '100% On-Premise · 18 ms', accentHex: 0x0d9488 },
  { code: 'hi', label: 'हिन्दी', badge: '100% ऑन-प्रिमाइस · 18 ms', accentHex: 0x2678c5 },
  { code: 'ja', label: '日本語', badge: '100% オンプレミス · 18 ms', accentHex: 0x0284c7 },
];

const ASSIST_QUERY_POOLS: Record<AssistLangCode, AssistQueryItem[]> = {
  en: [
    {
      prompt: 'Paint Line 01 OEE status & active faults?',
      response: 'OEE 94.2% · Availability 96.4% · 0 active faults',
    },
    {
      prompt: 'Curing Oven Zone 2 temperature trend?',
      response: '165.0 °C steady · Within ±1.2 °C setpoint band',
    },
    {
      prompt: 'Any active Paint Booth A1 alarms?',
      response: '0 critical alarms · Booth pressure +12 Pa · Airflow nominal',
    },
    {
      prompt: 'Line 2 i-Vision defect count this shift?',
      response: '2 micro-pinholes flagged on Cam-04 · 99.6% pass rate',
    },
    {
      prompt: 'Shift A PMS production output vs target?',
      response: '472 / 500 units complete · 94.4% target · +6 units ahead',
    },
    {
      prompt: 'Upcoming preventive maintenance checks?',
      response: 'Lube Tank 1 filter due in 140 hrs · Booth fan belt OK',
    },
  ],
  hi: [
    {
      prompt: 'पेंट लाइन 01 का OEE स्टेटस और अलार्म?',
      response: 'OEE 94.2% · उपलब्धता 96.4% · कोई सक्रिय अलार्म नहीं',
    },
    {
      prompt: 'क्योरिंग ओवन ज़ोन 2 का तापमान?',
      response: '165.0 °C स्थिर · ±1.2 °C सेटपॉइंट सीमा के भीतर',
    },
    {
      prompt: 'पेंट बूथ A1 में कोई सक्रिय अलार्म?',
      response: '0 क्रिटिकल अलार्म · एयरफ्लो और प्रेशर सामान्य',
    },
    {
      prompt: 'लाइन 2 i-Vision डिफेक्ट काउंट?',
      response: 'Cam-04 पर 2 डिफेक्ट फ्लैग · 99.6% पास रेट',
    },
    {
      prompt: 'शिफ्ट A का PMS प्रोडक्शन आउटपुट?',
      response: '472 / 500 यूनिट पूर्ण · 94.4% लक्ष्य · +6 यूनिट आगे',
    },
    {
      prompt: 'आगामी प्रिवेंटिव मेंटेनेंस जांच?',
      response: 'ल्यूब टैंक 1 फिल्टर 140 घंटे में · बूथ फैन बेल्ट ठीक',
    },
  ],
  ja: [
    {
      prompt: '塗装ライン01のOEE状況と異常は？',
      response: 'OEE 94.2% · 稼働率 96.4% · 異常アラームなし',
    },
    {
      prompt: '乾燥炉ゾーン2の温度推移は？',
      response: '165.0 °C 安定 · 設定値 ±1.2 °C 以内で推移',
    },
    {
      prompt: '塗装ブースA1のアラーム状況は？',
      response: '重大アラーム 0件 · 風量・静圧 +12 Pa 正常',
    },
    {
      prompt: 'ライン2 i-Visionの不良検出数は？',
      response: 'Cam-04 で2件検出 · 良品率 99.6%',
    },
    {
      prompt: 'シフトAのPMS生産実績と目標比は？',
      response: '472 / 500 台完了 · 進捗 94.4% · 計画比 +6台',
    },
    {
      prompt: '次回の予防保全チェック項目は？',
      response: '潤滑油タンク1 フィルタ交換まで140時間 · ベルト正常',
    },
  ],
};

const activeAssistLang = ref<AssistLangCode>('en');
const activeAssistPrompt = ref<string>(ASSIST_QUERY_POOLS.en[0].prompt);
const streamedAssistResponse = ref<string>(ASSIST_QUERY_POOLS.en[0].response);
const isAssistThinking = ref<boolean>(false);
const isAssistStreaming = ref<boolean>(false);

const lastQueryIndexByLang: Record<AssistLangCode, number> = {
  en: 0,
  hi: -1,
  ja: -1,
};

let assistStreamEnergy = 0;
let assistPulseWave = 0;
let assistPulseDirection: 'in' | 'out' = 'in';
let assistAutoCycleAccum = 0;
let assistThinkTimer: number | null = null;
let assistStreamTimer: number | null = null;

const currentAssistTab = computed<AssistLangTab>(
  () => ASSIST_LANG_TABS.find((t) => t.code === activeAssistLang.value) ?? ASSIST_LANG_TABS[0],
);

function segmentGraphemes(text: string, lang: AssistLangCode): string[] {
  const intlAny = Intl as unknown as {
    Segmenter?: new (
      locale: string,
      opts: { granularity: 'grapheme' },
    ) => { segment: (input: string) => Iterable<{ segment: string }> };
  };
  if (typeof intlAny.Segmenter === 'function') {
    const seg = new intlAny.Segmenter(lang, { granularity: 'grapheme' });
    return Array.from(seg.segment(text), (s) => s.segment);
  }
  return Array.from(text);
}

function stopAssistStreamTimer(): void {
  if (assistThinkTimer !== null) {
    window.clearTimeout(assistThinkTimer);
    assistThinkTimer = null;
  }
  if (assistStreamTimer !== null) {
    window.clearInterval(assistStreamTimer);
    assistStreamTimer = null;
  }
}

function triggerAssistQuery(code: AssistLangCode): void {
  stopAssistStreamTimer();
  const pool = ASSIST_QUERY_POOLS[code];
  const prevIdx = lastQueryIndexByLang[code];
  const candidateIndices: number[] = [];
  for (let i = 0; i < pool.length; i += 1) {
    if (i !== prevIdx) candidateIndices.push(i);
  }
  const pickedIdx = candidateIndices[Math.floor(Math.random() * candidateIndices.length)] ?? 0;
  lastQueryIndexByLang[code] = pickedIdx;

  const item = pool[pickedIdx];
  activeAssistLang.value = code;
  activeAssistPrompt.value = item.prompt;
  assistAutoCycleAccum = 0;
  assistStreamEnergy = 1.0;
  assistPulseWave = 1.0;
  assistPulseDirection = 'in';

  if (prefersReducedMotionNow()) {
    isAssistThinking.value = false;
    streamedAssistResponse.value = item.response;
    isAssistStreaming.value = false;
    return;
  }

  // Brief inward light-pulse & thinking ripple before streaming instant local answer
  streamedAssistResponse.value = '';
  isAssistThinking.value = true;
  isAssistStreaming.value = false;

  assistThinkTimer = window.setTimeout(() => {
    assistThinkTimer = null;
    isAssistThinking.value = false;
    isAssistStreaming.value = true;
    assistPulseWave = 1.0;
    assistPulseDirection = 'out';
    assistStreamEnergy = 1.0;

    const units = segmentGraphemes(item.response, code);
    const step = Math.max(1, Math.ceil(units.length / 22));
    let cursor = 0;

    assistStreamTimer = window.setInterval(() => {
      cursor = Math.min(units.length, cursor + step);
      streamedAssistResponse.value = units.slice(0, cursor).join('');
      assistStreamEnergy = Math.max(assistStreamEnergy, 0.9);
      if (cursor >= units.length) {
        stopAssistStreamTimer();
        isAssistStreaming.value = false;
      }
    }, 30);
  }, 260);
}

function selectAssistLang(code: AssistLangCode): void {
  triggerAssistQuery(code);
}

function cycleAssistQuery(): void {
  triggerAssistQuery(activeAssistLang.value);
}

watch(
  () => props.activeProduct,
  (next) => {
    if (next === 'i-assist') {
      triggerAssistQuery(activeAssistLang.value);
    } else {
      stopAssistStreamTimer();
      isAssistThinking.value = false;
      isAssistStreaming.value = false;
    }
  },
);

// Live i-Vision inspection counters & active scan-zone status badge
const visionStats = reactive({
  inspected: 1248,
  pass: 1236,
  alerts: 12,
  zoneStatus: 'scanning' as 'scanning' | 'ok' | 'defect',
  confidence: '99.4%',
});

const hostRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);
const webglSupported = ref(true);

let renderer: THREE.WebGLRenderer | null = null;
let scene: THREE.Scene | null = null;
let camera: THREE.PerspectiveCamera | null = null;
let pmremGenerator: THREE.PMREMGenerator | null = null;
let envRenderTarget: THREE.WebGLRenderTarget | null = null;
let resizeObserver: ResizeObserver | null = null;
let intersectionObserver: IntersectionObserver | null = null;
let rafId: number | null = null;
let isVisible = true;
let sceneDisposed = true;
let componentUnmounted = false;

let morphRoot: THREE.Group | null = null;
let visionGroup: THREE.Group | null = null;
let assistGroup: THREE.Group | null = null;

// ============================================================================
// MODEL 02 · i-Vision (Realistic Moving Conveyor + Clear OK/NG Inspection)
// ============================================================================
interface ConveyorPart {
  group: THREE.Group;
  bbox: THREE.LineSegments;
  bboxMat: THREE.LineBasicMaterial;
  alertRing: THREE.Mesh;
  alertRingMat: THREE.MeshBasicMaterial;
  flawPatch: THREE.Mesh;
  phase: number; // 0..1 across conveyor span
  seqId: number;
  isDefect: boolean;
  countedThisPass: boolean;
}

const CONVEYOR_HALF_LEN = 2.35;
const CONVEYOR_SPEED = 0.24; // normalized passes per second
const CONVEYOR_SLAT_COUNT = 22;

let visionBeltTexture: THREE.CanvasTexture | null = null;
const visionEndRollers: THREE.Mesh[] = [];
const visionBeltSlats: Array<{ mesh: THREE.Mesh; phase: number }> = [];
const visionParts: ConveyorPart[] = [];
let visionLaserLine: THREE.Mesh | null = null;
let visionRingLightMat: THREE.MeshBasicMaterial | null = null;
let visionScanZoneMat: THREE.MeshBasicMaterial | null = null;
let visionFrustumMat: THREE.MeshBasicMaterial | null = null;
let nextPartSeq = 1;

// ============================================================================
// MODEL 03 · i-Assist (Translucent Glass / Liquid-Energy AI Bubble Orb + Orbital Audio Waves)
// ============================================================================
interface AssistWaveRing {
  pivot: THREE.Group;
  line: THREE.LineLoop;
  positions: Float32Array;
  mat: THREE.LineBasicMaterial;
  baseRadius: number;
  freqA: number;
  freqB: number;
  speedA: number;
  speedB: number;
  spinSpeed: number;
  phase: number;
  baseOpacity: number;
  baseHex: number;
}

interface AssistDustMeta {
  angle: number;
  radius: number;
  y: number;
  baseY: number;
  angularSpeed: number;
  phase: number;
}

let assistOrbGroup: THREE.Group | null = null;
let assistOuterGlassMat: THREE.MeshPhysicalMaterial | null = null;
let assistLiquidCoreMesh: THREE.Mesh | null = null;
let assistLiquidCoreMat: THREE.MeshPhysicalMaterial | null = null;
let assistPlasmaVeilMesh: THREE.Mesh | null = null;
let assistPlasmaVeilMat: THREE.MeshBasicMaterial | null = null;
let assistCoreGlowSprite: THREE.Sprite | null = null;
let assistCoreGlowMat: THREE.SpriteMaterial | null = null;
let assistEmblemSprite: THREE.Sprite | null = null;
let assistPulseRingMesh: THREE.Mesh | null = null;
let assistPulseRingMat: THREE.MeshBasicMaterial | null = null;
let assistGroundShadowMesh: THREE.Mesh | null = null;
let assistDustPoints: THREE.Points | null = null;
let assistDustPositions: Float32Array | null = null;
let assistDustMat: THREE.PointsMaterial | null = null;
const assistWaveRings: AssistWaveRing[] = [];
const assistDustMeta: AssistDustMeta[] = [];
const assistColorA = new THREE.Color(0x0d9488);
const assistColorB = new THREE.Color(0x2678c5);
const assistColorMix = new THREE.Color();

// Smooth cross-fade morph weights
const weights = { vision: 0, assist: 0 };

// Interactive cursor tilt + drag orbit
let pointerNx = 0;
let pointerNy = 0;
let smoothNx = 0;
let smoothNy = 0;
let isDragging = false;
let dragLastX = 0;
let dragLastY = 0;
let dragYaw = 0;
let dragPitch = 0;
let smoothDragYaw = 0;
let smoothDragPitch = 0;

function onPointerDown(e: PointerEvent): void {
  if (e.button !== 0 || e.pointerType === 'touch') return;
  isDragging = true;
  dragLastX = e.clientX;
  dragLastY = e.clientY;
}

function onPointerMove(e: PointerEvent): void {
  if (!hostRef.value) return;
  const rect = hostRef.value.getBoundingClientRect();
  if (rect.width > 0 && rect.height > 0 && e.pointerType !== 'touch') {
    pointerNx = Math.max(-1, Math.min(1, ((e.clientX - rect.left) / rect.width) * 2 - 1));
    pointerNy = Math.max(-1, Math.min(1, ((e.clientY - rect.top) / rect.height) * 2 - 1));
  }
  if (isDragging) {
    const dx = e.clientX - dragLastX;
    const dy = e.clientY - dragLastY;
    dragLastX = e.clientX;
    dragLastY = e.clientY;
    dragYaw += dx * 0.009;
    dragPitch = Math.max(-0.4, Math.min(0.4, dragPitch + dy * 0.006));
  }
}

function onPointerUp(): void {
  isDragging = false;
}

function onPointerLeave(): void {
  isDragging = false;
  pointerNx = 0;
  pointerNy = 0;
}

function registerOpacity<T extends THREE.Material>(mat: T, baseOpacity: number): T {
  mat.transparent = true;
  mat.opacity = baseOpacity;
  mat.userData.baseOpacity = baseOpacity;
  return mat;
}

function setGroupOpacity(group: THREE.Object3D, alpha: number): void {
  group.visible = alpha > 0.015;
  group.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.Line | THREE.LineSegments | THREE.LineLoop | THREE.Sprite;
    const mat = anyObj.material;
    if (!mat) return;
    const mats = Array.isArray(mat) ? mat : [mat];
    for (const m of mats) {
      if (m.userData.dynamicOpacity) continue;
      const baseOp = typeof m.userData.baseOpacity === 'number' ? m.userData.baseOpacity : 1;
      m.opacity = baseOp * alpha;
    }
  });
}

function getMaxAnisotropy(): number {
  return getMaxTextureAnisotropy(renderer);
}

function createGlowTexture(inner: string, mid: string, outer: string): THREE.CanvasTexture {
  const size = 96;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 2, size / 2, size / 2, size / 2);
    grad.addColorStop(0, inner);
    grad.addColorStop(0.35, mid);
    grad.addColorStop(0.7, outer);
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function createScrollingBeltTexture(): THREE.CanvasTexture {
  const w = 256;
  const h = 128;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.fillStyle = '#334155';
    ctx.fillRect(0, 0, w, h);

    // Repeating ribbed industrial belt treads
    for (let x = 0; x < w; x += 32) {
      ctx.fillStyle = '#1E293B';
      ctx.fillRect(x, 0, 10, h);
      ctx.fillStyle = '#475569';
      ctx.fillRect(x + 10, 0, 4, h);
    }
    // Subtle chevron alignment guide stripe along center
    ctx.fillStyle = 'rgba(148, 163, 184, 0.25)';
    ctx.fillRect(0, h / 2 - 4, w, 8);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.repeat.set(7, 1);
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/**
 * MODEL 02 · i-Vision (Realistic Continuous Conveyor + Clear Overhead Inspection Workflow)
 */
function buildVisionInspectionRig(): THREE.Group {
  const group = new THREE.Group();
  group.position.set(0, -0.2, 0);
  group.rotation.y = -Math.PI * 0.16;

  visionEndRollers.length = 0;
  visionBeltSlats.length = 0;
  visionParts.length = 0;

  const alumMat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: 0xdbe3ee, roughness: 0.3, metalness: 0.56 }),
    0.98,
  );
  const darkFrameMat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.34, metalness: 0.45 }),
    0.98,
  );
  const railMat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.28, metalness: 0.65 }),
    0.96,
  );
  const rollerDrumMat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.28, metalness: 0.72 }),
    0.98,
  );
  const slatMat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.62, metalness: 0.25 }),
    0.96,
  );

  // 1. Conveyor Chassis, Legs, Side Guide Rails, Scrolling Belt Surface & Rotating Cylindrical End Rollers
  const bedLength = CONVEYOR_HALF_LEN * 2;
  const beltY = -0.44;
  const beltZ = 0.12;

  const chassis = new THREE.Mesh(new THREE.BoxGeometry(bedLength, 0.24, 1.38), alumMat);
  chassis.position.set(0, beltY - 0.16, beltZ);
  group.add(chassis);

  // Support Stanchion Legs
  for (const lx of [-1.85, 0, 1.85]) {
    for (const lz of [beltZ - 0.54, beltZ + 0.54]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.58, 0.11), alumMat);
      leg.position.set(lx, beltY - 0.55, lz);
      group.add(leg);
    }
  }

  // Scrolling Belt Top Track
  visionBeltTexture = createScrollingBeltTexture();
  const beltSurface = new THREE.Mesh(
    new THREE.BoxGeometry(bedLength - 0.04, 0.05, 1.14),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        map: visionBeltTexture,
        roughness: 0.76,
        metalness: 0.12,
      }),
      0.99,
    ),
  );
  beltSurface.position.set(0, beltY, beltZ);
  group.add(beltSurface);

  // Moving Belt Slats (continuously wrap seamlessly along belt span)
  const slatGeo = new THREE.BoxGeometry(0.055, 0.024, 1.1);
  for (let i = 0; i < CONVEYOR_SLAT_COUNT; i += 1) {
    const slat = new THREE.Mesh(slatGeo, slatMat);
    const phase = i / CONVEYOR_SLAT_COUNT;
    slat.position.set(-CONVEYOR_HALF_LEN + phase * bedLength, beltY + 0.032, beltZ);
    group.add(slat);
    visionBeltSlats.push({ mesh: slat, phase });
  }

  // Rotating Cylindrical End Rollers (Left & Right Drums with Visible Ribbed Spoke Strips)
  const drumGeo = new THREE.CylinderGeometry(0.175, 0.175, 1.24, 24);
  drumGeo.rotateX(Math.PI / 2);
  const spokeGeo = new THREE.BoxGeometry(0.36, 0.035, 1.26);
  const axleGeo = new THREE.CylinderGeometry(0.05, 0.05, 1.48, 16);
  axleGeo.rotateX(Math.PI / 2);

  for (const rx of [-CONVEYOR_HALF_LEN, CONVEYOR_HALF_LEN]) {
    const rollerDrum = new THREE.Mesh(drumGeo, rollerDrumMat);
    rollerDrum.position.set(rx, beltY - 0.14, beltZ);
    // Add contrasting radial rib bars so rotation is crystal clear
    const rib1 = new THREE.Mesh(spokeGeo, darkFrameMat);
    const rib2 = new THREE.Mesh(spokeGeo, darkFrameMat);
    rib2.rotation.z = Math.PI / 2;
    rollerDrum.add(rib1, rib2);

    const axle = new THREE.Mesh(axleGeo, alumMat);
    rollerDrum.add(axle);

    group.add(rollerDrum);
    visionEndRollers.push(rollerDrum);
  }

  // Side Guide Rails + Posts
  for (const rz of [beltZ - 0.64, beltZ + 0.64]) {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(bedLength + 0.14, 0.09, 0.07), railMat);
    rail.position.set(0, beltY + 0.11, rz);
    group.add(rail);
    const accentTrim = new THREE.Mesh(
      new THREE.BoxGeometry(bedLength + 0.14, 0.025, 0.08),
      registerOpacity(new THREE.MeshBasicMaterial({ color: 0x4f46e5 }), 0.72),
    );
    accentTrim.position.set(0, beltY + 0.16, rz);
    group.add(accentTrim);
  }

  // 2. Overhead Industrial Machine-Vision Gantry & Camera Assembly
  const gantryPillarL = new THREE.Mesh(new THREE.BoxGeometry(0.16, 2.25, 0.16), darkFrameMat);
  gantryPillarL.position.set(-0.62, 0.56, beltZ - 0.74);
  group.add(gantryPillarL);

  const gantryPillarR = new THREE.Mesh(new THREE.BoxGeometry(0.16, 2.25, 0.16), darkFrameMat);
  gantryPillarR.position.set(0.62, 0.56, beltZ - 0.74);
  group.add(gantryPillarR);

  const gantryTopBar = new THREE.Mesh(new THREE.BoxGeometry(1.48, 0.15, 0.18), darkFrameMat);
  gantryTopBar.position.set(0, 1.62, beltZ - 0.74);
  group.add(gantryTopBar);

  const cameraArm = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.14, 0.94), alumMat);
  cameraArm.position.set(0, 1.62, beltZ - 0.34);
  group.add(cameraArm);

  // Industrial Machine-Vision Camera Body
  const camBody = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.42, 0.52), darkFrameMat);
  camBody.position.set(0, 1.38, beltZ);
  camBody.add(
    new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(0.57, 0.43, 0.53)),
      registerOpacity(new THREE.LineBasicMaterial({ color: 0x6366f1 }), 0.9),
    ),
  );
  group.add(camBody);

  const lensBarrel = new THREE.Mesh(
    new THREE.CylinderGeometry(0.16, 0.2, 0.24, 24),
    registerOpacity(
      new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.2, metalness: 0.78 }),
      0.98,
    ),
  );
  lensBarrel.position.set(0, 1.07, beltZ);
  group.add(lensBarrel);

  // Dynamic Ring Light (Green on OK, Red on Defect, Indigo on Standby)
  visionRingLightMat = registerOpacity(new THREE.MeshBasicMaterial({ color: 0x6366f1 }), 0.98);
  const ringLight = new THREE.Mesh(new THREE.TorusGeometry(0.18, 0.028, 12, 32), visionRingLightMat);
  ringLight.rotation.x = Math.PI / 2;
  ringLight.position.set(0, 0.95, beltZ);
  group.add(ringLight);

  // Projected Camera Scan Frustum + Ground Inspection Zone + Sweeping Scan Line
  const frustumGeo = new THREE.ConeGeometry(0.95, 1.38, 4, 1, true);
  visionFrustumMat = registerOpacity(
    new THREE.MeshBasicMaterial({ color: 0x4f46e5, side: THREE.DoubleSide, depthWrite: false }),
    0.12,
  );
  const frustum = new THREE.Mesh(frustumGeo, visionFrustumMat);
  frustum.position.set(0, 0.26, beltZ);
  frustum.rotation.y = Math.PI / 4;
  group.add(frustum);

  const frustumEdges = new THREE.LineSegments(
    new THREE.EdgesGeometry(frustumGeo),
    registerOpacity(new THREE.LineBasicMaterial({ color: 0x6366f1 }), 0.62),
  );
  frustumEdges.position.copy(frustum.position);
  frustumEdges.rotation.copy(frustum.rotation);
  group.add(frustumEdges);

  // Crisp Inspection Zone Frame on Conveyor Bed
  const scanRectGeo = new THREE.PlaneGeometry(1.16, 1.02);
  visionScanZoneMat = registerOpacity(
    new THREE.MeshBasicMaterial({ color: 0x4f46e5, side: THREE.DoubleSide, depthWrite: false }),
    0.15,
  );
  const scanZoneRect = new THREE.Mesh(scanRectGeo, visionScanZoneMat);
  scanZoneRect.rotation.x = -Math.PI / 2;
  scanZoneRect.position.set(0, beltY + 0.042, beltZ);
  group.add(scanZoneRect);

  visionLaserLine = new THREE.Mesh(
    new THREE.BoxGeometry(0.03, 0.015, 1.04),
    registerOpacity(new THREE.MeshBasicMaterial({ color: 0x38bdf8 }), 0.95),
  );
  visionLaserLine.position.set(0, beltY + 0.06, beltZ);
  group.add(visionLaserLine);

  // 3. Four Evenly Spaced Industrial Parts Moving Smoothly Entry -> Inspection -> Exit
  const partBodyGeo = new THREE.BoxGeometry(0.62, 0.34, 0.52);
  const partCapGeo = new THREE.BoxGeometry(0.34, 0.12, 0.32);
  const bboxEdgesGeo = new THREE.EdgesGeometry(new THREE.BoxGeometry(0.78, 0.56, 0.68));
  const alertRingGeo = new THREE.RingGeometry(0.34, 0.44, 32);
  alertRingGeo.rotateX(-Math.PI / 2);

  for (let i = 0; i < 4; i += 1) {
    const seq = nextPartSeq++;
    const isDefect = seq % 4 === 0;
    const partGroup = new THREE.Group();

    const bodyMat = registerOpacity(
      new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.34, metalness: 0.45 }),
      0.98,
    );
    const capMat = registerOpacity(
      new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.28, metalness: 0.58 }),
      0.98,
    );
    const body = new THREE.Mesh(partBodyGeo, bodyMat);
    body.position.y = 0.17;
    partGroup.add(body);

    const cap = new THREE.Mesh(partCapGeo, capMat);
    cap.position.y = 0.4;
    partGroup.add(cap);

    // Visible crimson flaw mark shown only on defective parts
    const flawMat = registerOpacity(
      new THREE.MeshBasicMaterial({ color: 0xef4444 }),
      isDefect ? 0.95 : 0,
    );
    flawMat.userData.dynamicOpacity = true;
    const flawPatch = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.03, 0.16), flawMat);
    flawPatch.position.set(0.08, 0.47, 0.04);
    flawPatch.visible = isDefect;
    partGroup.add(flawPatch);

    // Real-Time Animated 3D Bounding Box Overlay (Green OK vs Red Defect)
    const bboxMat = new THREE.LineBasicMaterial({
      color: isDefect ? 0xef4444 : 0x10b981,
      transparent: true,
      opacity: 0,
    });
    bboxMat.userData.dynamicOpacity = true;
    const bbox = new THREE.LineSegments(bboxEdgesGeo, bboxMat);
    bbox.position.y = 0.26;
    partGroup.add(bbox);

    // Expanding Alert Pulse Ring (Triggered on Defect inside scan zone)
    const alertRingMat = new THREE.MeshBasicMaterial({
      color: 0xef4444,
      transparent: true,
      opacity: 0,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    alertRingMat.userData.dynamicOpacity = true;
    const alertRing = new THREE.Mesh(alertRingGeo, alertRingMat);
    alertRing.position.y = 0.04;
    partGroup.add(alertRing);

    const phase = i / 4;
    partGroup.position.set(-CONVEYOR_HALF_LEN + phase * bedLength, beltY + 0.03, beltZ);
    group.add(partGroup);

    visionParts.push({
      group: partGroup,
      bbox,
      bboxMat,
      alertRing,
      alertRingMat,
      flawPatch,
      phase,
      seqId: seq,
      isDefect,
      countedThisPass: false,
    });
  }

  return group;
}

/**
 * Soft circular studio ground contact shadow under the floating glass AI orb.
 */
function createSoftGroundShadowTexture(): THREE.CanvasTexture {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    ctx.clearRect(0, 0, size, size);
    const cx = size / 2;
    const cy = size / 2;
    const grad = ctx.createRadialGradient(cx, cy, 18, cx, cy, 240);
    grad.addColorStop(0, 'rgba(13, 148, 136, 0.22)');
    grad.addColorStop(0.32, 'rgba(38, 120, 197, 0.14)');
    grad.addColorStop(0.64, 'rgba(15, 23, 42, 0.06)');
    grad.addColorStop(1, 'rgba(15, 23, 42, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

/**
 * Smooth iridescent liquid-energy texture blending Taikisha Blue (#2678C5) & Teal (#0D9488).
 */
function createLiquidEnergyTexture(): THREE.CanvasTexture {
  const w = 512;
  const h = 512;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    const baseGrad = ctx.createLinearGradient(0, 0, w, h);
    baseGrad.addColorStop(0, '#0D9488');
    baseGrad.addColorStop(0.35, '#1B86B8');
    baseGrad.addColorStop(0.68, '#2678C5');
    baseGrad.addColorStop(1, '#0F766E');
    ctx.fillStyle = baseGrad;
    ctx.fillRect(0, 0, w, h);

    // Smooth translucent aurora ribbons for silky liquid-glass refraction
    const blobs = [
      { x: 130, y: 145, r: 210, c0: 'rgba(56, 189, 248, 0.72)', c1: 'rgba(56, 189, 248, 0)' },
      { x: 385, y: 205, r: 225, c0: 'rgba(45, 212, 191, 0.68)', c1: 'rgba(45, 212, 191, 0)' },
      { x: 255, y: 380, r: 220, c0: 'rgba(186, 230, 253, 0.52)', c1: 'rgba(38, 120, 197, 0)' },
      { x: 90, y: 360, r: 170, c0: 'rgba(13, 148, 136, 0.65)', c1: 'rgba(13, 148, 136, 0)' },
    ];
    for (const b of blobs) {
      const rg = ctx.createRadialGradient(b.x, b.y, 14, b.x, b.y, b.r);
      rg.addColorStop(0, b.c0);
      rg.addColorStop(1, b.c1);
      ctx.fillStyle = rg;
      ctx.fillRect(0, 0, w, h);
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Crisp circular frosted i-Assist emblem texture floating cleanly at the heart of the glass orb.
 */
function createAssistOrbEmblemTexture(): THREE.CanvasTexture {
  const size = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    ctx.clearRect(0, 0, size, size);
    const cx = size / 2;
    const cy = size / 2;

    // Subtle frosted translucent inner medallion halo (keeps text razor-sharp over luminous liquid core)
    const medGrad = ctx.createRadialGradient(cx, cy, 40, cx, cy, 340);
    medGrad.addColorStop(0, 'rgba(11, 18, 32, 0.62)');
    medGrad.addColorStop(0.68, 'rgba(11, 18, 32, 0.36)');
    medGrad.addColorStop(1, 'rgba(11, 18, 32, 0)');
    ctx.fillStyle = medGrad;
    ctx.beginPath();
    ctx.arc(cx, cy, 340, 0, Math.PI * 2);
    ctx.fill();

    // Fine luminous circular optical ring
    ctx.beginPath();
    ctx.arc(cx, cy, 286, 0, Math.PI * 2);
    ctx.lineWidth = 3.5;
    ctx.strokeStyle = 'rgba(224, 242, 254, 0.55)';
    ctx.stroke();

    // Compact Neural Hex-Core Mark above wordmark
    const hexCy = cy - 96;
    const hexR = 68;
    ctx.beginPath();
    for (let i = 0; i < 6; i += 1) {
      const a = (Math.PI / 3) * i - Math.PI / 2;
      const hx = cx + Math.cos(a) * hexR;
      const hy = hexCy + Math.sin(a) * hexR;
      if (i === 0) ctx.moveTo(hx, hy);
      else ctx.lineTo(hx, hy);
    }
    ctx.closePath();
    ctx.fillStyle = 'rgba(11, 18, 32, 0.72)';
    ctx.fill();
    ctx.lineWidth = 5;
    ctx.strokeStyle = '#5EEAD4';
    ctx.stroke();

    // Neural rays & glowing center node
    for (let i = 0; i < 6; i += 1) {
      const a = (Math.PI / 3) * i - Math.PI / 2;
      const nx = cx + Math.cos(a) * 38;
      const ny = hexCy + Math.sin(a) * 38;
      ctx.beginPath();
      ctx.moveTo(cx, hexCy);
      ctx.lineTo(nx, ny);
      ctx.lineWidth = 3;
      ctx.strokeStyle = i % 2 === 0 ? '#5EEAD4' : '#7DD3FC';
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(nx, ny, 7, 0, Math.PI * 2);
      ctx.fillStyle = i % 2 === 0 ? '#5EEAD4' : '#38BDF8';
      ctx.fill();
    }
    ctx.beginPath();
    ctx.arc(cx, hexCy, 14, 0, Math.PI * 2);
    ctx.fillStyle = '#FFFFFF';
    ctx.fill();

    // Crisp luminous i-Assist Wordmark
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '700 116px "Space Grotesk", "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.shadowColor = 'rgba(11, 18, 32, 0.55)';
    ctx.shadowBlur = 18;
    ctx.fillStyle = '#FFFFFF';
    ctx.fillText('i-Assist', cx, cy + 56);

    ctx.shadowBlur = 8;
    ctx.font = '600 28px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillStyle = '#CCFBF1';
    ctx.fillText('ON-PREMISE AI', cx, cy + 132);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

/**
 * MODEL 03 · i-Assist (Luminous 3D Translucent Glass / Liquid-Energy AI Bubble Orb)
 * Smooth iridescent glass outer shell + swirling Taikisha Blue/Teal liquid core
 * + centered crisp i-Assist emblem + 3 gentle breathing orbital audio-wave rings
 * + interactive query light-pulse ripple wave.
 */
function buildAssistEdgeComputeUnit(): THREE.Group {
  const group = new THREE.Group();

  assistWaveRings.length = 0;
  assistDustMeta.length = 0;

  // ── 1. Soft Circular Studio Ground Shadow ──
  assistGroundShadowMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(3.5, 3.5),
    registerOpacity(
      new THREE.MeshBasicMaterial({
        map: createSoftGroundShadowTexture(),
        depthWrite: false,
      }),
      0.9,
    ),
  );
  assistGroundShadowMesh.rotation.x = -Math.PI / 2;
  assistGroundShadowMesh.position.y = -1.42;
  group.add(assistGroundShadowMesh);

  // ── 2. Levitating AI Bubble Orb Assembly ──
  assistOrbGroup = new THREE.Group();
  assistOrbGroup.position.set(0, 0.04, 0);
  group.add(assistOrbGroup);

  const liquidTex = createLiquidEnergyTexture();

  // Inner Iridescent Liquid-Energy Core Sphere
  assistLiquidCoreMat = registerOpacity(
    new THREE.MeshPhysicalMaterial({
      map: liquidTex,
      color: 0xdcf7ff,
      emissive: 0x0d9488,
      emissiveIntensity: 0.42,
      roughness: 0.16,
      metalness: 0.06,
      clearcoat: 0.9,
      clearcoatRoughness: 0.08,
      iridescence: 0.78,
      iridescenceIOR: 1.3,
      envMapIntensity: 1.15,
    }),
    0.88,
  );
  assistLiquidCoreMesh = new THREE.Mesh(
    new THREE.SphereGeometry(0.84, 56, 56),
    assistLiquidCoreMat,
  );
  assistOrbGroup.add(assistLiquidCoreMesh);

  // Counter-Rotating Translucent Liquid Mist Veil
  assistPlasmaVeilMat = registerOpacity(
    new THREE.MeshBasicMaterial({
      map: liquidTex,
      color: 0x5eead4,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }),
    0.22,
  );
  assistPlasmaVeilMat.userData.dynamicOpacity = true;
  assistPlasmaVeilMesh = new THREE.Mesh(
    new THREE.SphereGeometry(0.96, 48, 48),
    assistPlasmaVeilMat,
  );
  assistOrbGroup.add(assistPlasmaVeilMesh);

  // Luminous Ambient Halo Sprite Behind Emblem
  const haloTex = createGlowTexture(
    'rgba(224, 247, 255, 0.78)',
    'rgba(45, 212, 191, 0.34)',
    'rgba(38, 120, 197, 0)',
  );
  assistCoreGlowMat = registerOpacity(
    new THREE.SpriteMaterial({
      map: haloTex,
      color: 0x38bdf8,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }),
    0.58,
  );
  assistCoreGlowMat.userData.dynamicOpacity = true;
  assistCoreGlowSprite = new THREE.Sprite(assistCoreGlowMat);
  assistCoreGlowSprite.scale.set(2.9, 2.9, 1);
  assistOrbGroup.add(assistCoreGlowSprite);

  // Crisp Centered i-Assist Emblem Floating Inside the Translucent Orb
  const emblemMat = registerOpacity(
    new THREE.SpriteMaterial({
      map: createAssistOrbEmblemTexture(),
      depthWrite: false,
      depthTest: false,
    }),
    0.98,
  );
  assistEmblemSprite = new THREE.Sprite(emblemMat);
  assistEmblemSprite.scale.set(1.54, 1.54, 1);
  assistEmblemSprite.renderOrder = 6;
  assistOrbGroup.add(assistEmblemSprite);

  // Outer Translucent Crystal Glass Bubble Shell
  assistOuterGlassMat = registerOpacity(
    new THREE.MeshPhysicalMaterial({
      color: 0xe6f7ff,
      roughness: 0.05,
      metalness: 0.05,
      clearcoat: 1.0,
      clearcoatRoughness: 0.03,
      iridescence: 0.96,
      iridescenceIOR: 1.33,
      iridescenceThicknessRange: [140, 480],
      reflectivity: 0.98,
      envMapIntensity: 1.55,
      depthWrite: false,
    }),
    0.34,
  );
  const outerGlassMesh = new THREE.Mesh(
    new THREE.SphereGeometry(1.16, 64, 64),
    assistOuterGlassMat,
  );
  outerGlassMesh.renderOrder = 8;
  assistOrbGroup.add(outerGlassMesh);

  // Interactive Light-Pulse Energy Ring (Fires Inward on Language Click -> Blooms Outward on Answer)
  assistPulseRingMat = registerOpacity(
    new THREE.MeshBasicMaterial({
      color: 0x2dd4bf,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }),
    0.0,
  );
  assistPulseRingMat.userData.dynamicOpacity = true;
  assistPulseRingMesh = new THREE.Mesh(
    new THREE.TorusGeometry(1.0, 0.018, 16, 96),
    assistPulseRingMat,
  );
  assistPulseRingMesh.rotation.x = Math.PI * 0.34;
  assistOrbGroup.add(assistPulseRingMesh);

  // ── 3. Three Delicate Smooth Orbital Audio-Wave Rings (Gentle Breathing, Zero Spikes) ──
  const ringSpecs = [
    {
      baseRadius: 1.38,
      tiltX: 0.44,
      tiltZ: 0.16,
      freqA: 2,
      freqB: 3,
      speedA: 1.15,
      speedB: -1.65,
      spinSpeed: 0.16,
      phase: 0.0,
      opacity: 0.62,
      hex: 0x0d9488,
    },
    {
      baseRadius: 1.54,
      tiltX: -0.38,
      tiltZ: 0.34,
      freqA: 3,
      freqB: 2,
      speedA: -1.35,
      speedB: 1.9,
      spinSpeed: -0.14,
      phase: 2.1,
      opacity: 0.52,
      hex: 0x2678c5,
    },
    {
      baseRadius: 1.7,
      tiltX: 0.18,
      tiltZ: -0.46,
      freqA: 2,
      freqB: 4,
      speedA: 0.95,
      speedB: -1.4,
      spinSpeed: 0.11,
      phase: 4.2,
      opacity: 0.38,
      hex: 0x38bdf8,
    },
  ];

  const ringSegments = 128;
  ringSpecs.forEach((spec) => {
    const pivot = new THREE.Group();
    pivot.rotation.set(spec.tiltX, 0, spec.tiltZ);
    assistOrbGroup?.add(pivot);

    const positions = new Float32Array(ringSegments * 3);
    for (let i = 0; i < ringSegments; i += 1) {
      const theta = (i / ringSegments) * Math.PI * 2;
      positions[i * 3] = Math.cos(theta) * spec.baseRadius;
      positions[i * 3 + 1] = 0;
      positions[i * 3 + 2] = Math.sin(theta) * spec.baseRadius;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const mat = registerOpacity(
      new THREE.LineBasicMaterial({
        color: spec.hex,
        depthWrite: false,
      }),
      spec.opacity,
    );
    mat.userData.dynamicOpacity = true;
    const line = new THREE.LineLoop(geo, mat);
    pivot.add(line);

    assistWaveRings.push({
      pivot,
      line,
      positions,
      mat,
      baseRadius: spec.baseRadius,
      freqA: spec.freqA,
      freqB: spec.freqB,
      speedA: spec.speedA,
      speedB: spec.speedB,
      spinSpeed: spec.spinSpeed,
      phase: spec.phase,
      baseOpacity: spec.opacity,
      baseHex: spec.hex,
    });
  });

  // ── 4. Delicate Ambient Luminous Motes Orbiting the Bubble ──
  const dustCount = 48;
  assistDustPositions = new Float32Array(dustCount * 3);
  const dustColors = new Float32Array(dustCount * 3);
  const palette = [new THREE.Color(0x0d9488), new THREE.Color(0x2678c5), new THREE.Color(0x38bdf8)];

  for (let i = 0; i < dustCount; i += 1) {
    const angle = (i / dustCount) * Math.PI * 2 + (i % 5) * 0.41;
    const radius = 1.32 + ((i * 37) % 100) / 100 * 0.65;
    const baseY = -0.82 + ((i * 53) % 100) / 100 * 1.64;
    assistDustPositions[i * 3] = Math.cos(angle) * radius;
    assistDustPositions[i * 3 + 1] = baseY;
    assistDustPositions[i * 3 + 2] = Math.sin(angle) * radius;

    const c = palette[i % palette.length];
    dustColors[i * 3] = c.r;
    dustColors[i * 3 + 1] = c.g;
    dustColors[i * 3 + 2] = c.b;

    assistDustMeta.push({
      angle,
      radius,
      y: baseY,
      baseY,
      angularSpeed: (i % 2 === 0 ? 1 : -1) * (0.14 + ((i * 13) % 10) * 0.018),
      phase: i * 0.57,
    });
  }

  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position', new THREE.BufferAttribute(assistDustPositions, 3));
  dustGeo.setAttribute('color', new THREE.BufferAttribute(dustColors, 3));

  const dustTex = createGlowTexture(
    'rgba(255,255,255,0.95)',
    'rgba(45,212,191,0.52)',
    'rgba(38,120,197,0.02)',
  );
  assistDustMat = registerOpacity(
    new THREE.PointsMaterial({
      size: 0.068,
      map: dustTex,
      vertexColors: true,
      transparent: true,
      depthWrite: false,
      sizeAttenuation: true,
    }),
    0.66,
  );
  assistDustMat.userData.dynamicOpacity = true;
  assistDustPoints = new THREE.Points(dustGeo, assistDustMat);
  assistOrbGroup.add(assistDustPoints);

  return group;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as
      | THREE.Mesh
      | THREE.Points
      | THREE.Line
      | THREE.LineSegments
      | THREE.LineLoop
      | THREE.Sprite;
    anyObj.geometry?.dispose();
    const mat = anyObj.material;
    const disposeSingleMat = (m: THREE.Material) => {
      const std = m as THREE.MeshStandardMaterial;
      std.map?.dispose();
      std.roughnessMap?.dispose();
      std.bumpMap?.dispose();
      m.dispose();
    };
    if (Array.isArray(mat)) {
      mat.forEach(disposeSingleMat);
    } else if (mat) {
      disposeSingleMat(mat);
    }
  });
}

function unmountThree(): void {
  sceneDisposed = true;
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  resizeObserver?.disconnect();
  resizeObserver = null;
  if (scene) disposeScene(scene);
  envRenderTarget?.dispose();
  envRenderTarget = null;
  pmremGenerator?.dispose();
  pmremGenerator = null;
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  renderer = null;
  scene = null;
  camera = null;
  morphRoot = null;
  visionGroup = null;
  assistGroup = null;
  visionBeltTexture = null;
  visionLaserLine = null;
  visionRingLightMat = null;
  visionScanZoneMat = null;
  visionFrustumMat = null;
  assistOrbGroup = null;
  assistOuterGlassMat = null;
  assistLiquidCoreMesh = null;
  assistLiquidCoreMat = null;
  assistPlasmaVeilMesh = null;
  assistPlasmaVeilMat = null;
  assistCoreGlowSprite = null;
  assistCoreGlowMat = null;
  assistEmblemSprite = null;
  assistPulseRingMesh = null;
  assistPulseRingMat = null;
  assistGroundShadowMesh = null;
  assistDustPoints = null;
  assistDustPositions = null;
  assistDustMat = null;
  visionEndRollers.length = 0;
  visionBeltSlats.length = 0;
  visionParts.length = 0;
  assistWaveRings.length = 0;
  assistDustMeta.length = 0;
}

function updateResponsiveCamera(w: number, h: number): void {
  if (!camera) return;
  const aspect = w / Math.max(1, h);
  let fov = 35;
  let camZ = 6.2;
  let camY = 1.38;

  if (aspect < 0.85) {
    fov = 42;
    camZ = Math.min(8.4, 6.2 / Math.max(0.72, aspect));
    camY = 1.48;
  } else if (aspect < 1.15) {
    fov = 38;
    camZ = 6.75;
    camY = 1.42;
  } else if (aspect > 2.05) {
    fov = 32;
    camZ = 5.95;
    camY = 1.3;
  }

  camera.fov = fov;
  camera.aspect = aspect;
  camera.position.set(0, camY, camZ);
  camera.lookAt(0, 0.02, 0);
  camera.updateProjectionMatrix();
}

function initThree(): void {
  if (componentUnmounted || renderer) return;
  const mount = canvasMountRef.value;
  if (!mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    sceneDisposed = false;
    const width = Math.max(1, mount.clientWidth || 720);
    const height = Math.max(1, mount.clientHeight || 540);

    scene = new THREE.Scene();
    scene.background = null;

    camera = new THREE.PerspectiveCamera(35, width / height, 0.1, 80);
    updateResponsiveCamera(width, height);

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(getRecommendedPixelRatio());
    renderer.setSize(width, height, false);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.04;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    // Soft studio HDR reflections for realistic brushed aluminum & matte graphite
    pmremGenerator = new THREE.PMREMGenerator(renderer);
    envRenderTarget = pmremGenerator.fromScene(new RoomEnvironment(), 0.04);
    scene.environment = envRenderTarget.texture;
    scene.environmentIntensity = 0.56;

    // Balanced studio lighting for clean light industrial backdrop (#F8FAFC)
    scene.add(new THREE.AmbientLight(0xffffff, 0.92));
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.35);
    keyLight.position.set(4.5, 8.5, 5.5);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xdbeafe, 0.65);
    fillLight.position.set(-5.5, 4.5, -3.5);
    scene.add(fillLight);

    const rimLight = new THREE.DirectionalLight(0xccfbf1, 0.42);
    rimLight.position.set(0, 3.2, -6.5);
    scene.add(rimLight);

    morphRoot = new THREE.Group();
    scene.add(morphRoot);

    visionGroup = buildVisionInspectionRig();
    assistGroup = buildAssistEdgeComputeUnit();

    morphRoot.add(visionGroup);
    morphRoot.add(assistGroup);

    weights.vision = props.activeProduct === 'i-vision' ? 1 : 0;
    weights.assist = props.activeProduct === 'i-assist' ? 1 : 0;
    setGroupOpacity(visionGroup, weights.vision);
    setGroupOpacity(assistGroup, weights.assist);

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !camera || !renderer || !scene || sceneDisposed) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      updateResponsiveCamera(w, h);
      renderer.setPixelRatio(getRecommendedPixelRatio());
      renderer.setSize(w, h, false);
      renderer.render(scene, camera);
    });
    resizeObserver.observe(mount);

    const clock = new THREE.Clock();
    const reduced = prefersReducedMotionNow();
    let prevElapsed = 0;

    const animate = () => {
      if (sceneDisposed) return;
      rafId = window.requestAnimationFrame(animate);
      if (!isVisible || !renderer || !scene || !camera || !morphRoot) return;

      const elapsed = clock.getElapsedTime();
      const dt = Math.min(0.05, Math.max(0.001, elapsed - prevElapsed));
      prevElapsed = elapsed;

      const targetVision = props.activeProduct === 'i-vision' ? 1 : 0;
      const targetAssist = props.activeProduct === 'i-assist' ? 1 : 0;
      const blendRate = reduced ? 1 : 1 - Math.exp(-dt * 8.5);
      weights.vision += (targetVision - weights.vision) * blendRate;
      weights.assist += (targetAssist - weights.assist) * blendRate;

      if (visionGroup) setGroupOpacity(visionGroup, weights.vision);
      if (assistGroup) setGroupOpacity(assistGroup, weights.assist);

      if (!reduced) {
        if (!isDragging) {
          dragYaw *= Math.exp(-dt * 1.6);
          dragPitch *= Math.exp(-dt * 2.0);
        }
        const damp = 1 - Math.exp(-dt * 5.5);
        smoothNx += (pointerNx - smoothNx) * damp;
        smoothNy += (pointerNy - smoothNy) * damp;
        smoothDragYaw += (dragYaw - smoothDragYaw) * (1 - Math.exp(-dt * 7.5));
        smoothDragPitch += (dragPitch - smoothDragPitch) * (1 - Math.exp(-dt * 7.5));

        morphRoot.rotation.y = smoothNx * 0.2 + smoothDragYaw;
        morphRoot.rotation.x = smoothNy * 0.1 + smoothDragPitch;

        // ─── Animate Model 02: i-Vision Conveyor + Real-Time OK / Defect Detection ───
        if (weights.vision > 0.02) {
          const bedLength = CONVEYOR_HALF_LEN * 2;
          const linearVel = CONVEYOR_SPEED * bedLength;

          // Scroll belt texture seamlessly
          if (visionBeltTexture) {
            visionBeltTexture.offset.x = (visionBeltTexture.offset.x - dt * CONVEYOR_SPEED * 7) % 1;
          }

          // Rotate cylindrical end rollers in sync with belt speed
          for (const roller of visionEndRollers) {
            roller.rotation.z -= (linearVel * dt) / 0.175;
          }

          // Advance evenly spaced belt slats continuously
          for (const s of visionBeltSlats) {
            s.phase = (s.phase + dt * CONVEYOR_SPEED) % 1;
            s.mesh.position.x = -CONVEYOR_HALF_LEN + s.phase * bedLength;
          }

          // Sweep laser line across scan zone
          if (visionLaserLine) {
            visionLaserLine.position.x = Math.sin(elapsed * 5.2) * 0.44;
          }

          // Advance 4 evenly spaced parts smoothly from entry -> inspection zone -> exit
          let currentZoneState: 'scanning' | 'ok' | 'defect' = 'scanning';
          for (const part of visionParts) {
            part.phase += dt * CONVEYOR_SPEED;
            if (part.phase >= 1) {
              part.phase -= 1;
              part.seqId = nextPartSeq++;
              part.isDefect = part.seqId % 4 === 0;
              part.countedThisPass = false;
              part.flawPatch.visible = part.isDefect;
              (part.flawPatch.material as THREE.MeshBasicMaterial).opacity = part.isDefect ? 0.95 : 0;
              part.bboxMat.color.setHex(part.isDefect ? 0xef4444 : 0x10b981);
            }

            const x = -CONVEYOR_HALF_LEN + part.phase * bedLength;
            part.group.position.x = x;

            // Smooth entry/exit scale easing so parts emerge/depart gracefully (no teleport pop)
            const edgeFade = Math.min(
              1,
              Math.min(part.phase / 0.09, (1 - part.phase) / 0.09),
            );
            const s = 0.01 + Math.max(0, edgeFade) * 0.99;
            part.group.scale.setScalar(s);

            const inScanZone = Math.abs(x) < 0.56;
            const pastCenter = x > 0.08;

            if (inScanZone) {
              const boxAlpha = Math.min(1, (0.56 - Math.abs(x)) / 0.14) * weights.vision;
              part.bboxMat.opacity = boxAlpha * 0.98;
              currentZoneState = part.isDefect ? 'defect' : 'ok';

              if (part.isDefect) {
                const pulse = (elapsed * 3.4) % 1;
                part.alertRing.scale.setScalar(0.85 + pulse * 0.95);
                part.alertRingMat.opacity = (1 - pulse) * 0.9 * weights.vision;
              } else {
                part.alertRingMat.opacity = 0;
              }

              if (pastCenter && !part.countedThisPass) {
                part.countedThisPass = true;
                visionStats.inspected += 1;
                if (part.isDefect) {
                  visionStats.alerts += 1;
                } else {
                  visionStats.pass += 1;
                }
              }
            } else {
              part.bboxMat.opacity = 0;
              part.alertRingMat.opacity = 0;
            }
          }

          visionStats.zoneStatus = currentZoneState;
          const activeColor =
            currentZoneState === 'defect'
              ? 0xef4444
              : currentZoneState === 'ok'
                ? 0x10b981
                : 0x6366f1;
          visionRingLightMat?.color.setHex(activeColor);
          visionScanZoneMat?.color.setHex(activeColor);
          visionFrustumMat?.color.setHex(activeColor);
        }

        // ─── Smooth Camera Framing (Elevated Studio 3/4 View for Sleek i-Assist Top Logo & Halo) ───
        const hostW = hostRef.value?.clientWidth ?? 1200;
        const isNarrow = camera.aspect < 1.18;
        const narrowZBoost = isNarrow ? 1.45 : hostW < 768 ? 0.95 : 0;
        const targetCamY = 1.32 - weights.assist * 0.94;
        const targetCamZ = 6.2 + narrowZBoost - weights.assist * 0.78;
        const targetLookY = 0.02 + weights.assist * 0.03;
        camera.position.y += (targetCamY - camera.position.y) * Math.min(1, dt * 6);
        camera.position.z += (targetCamZ - camera.position.z) * Math.min(1, dt * 6);
        camera.lookAt(0, targetLookY, 0);

        // ─── Animate Model 03: Luminous Glass AI Bubble Orb + Orbital Audio-Wave Rings ───
        if (weights.assist > 0.02) {
          // Auto-cycle across English / Hindi / Japanese every 5.2s with randomized non-repeating queries
          if (props.activeProduct === 'i-assist') {
            assistAutoCycleAccum += dt;
            if (assistAutoCycleAccum >= 5.2) {
              assistAutoCycleAccum = 0;
              const curIdx = ASSIST_LANG_TABS.findIndex((t) => t.code === activeAssistLang.value);
              const nextTab = ASSIST_LANG_TABS[(curIdx + 1) % ASSIST_LANG_TABS.length];
              triggerAssistQuery(nextTab.code);
            }
          }

          // Smooth energy & light-pulse decay
          const activePulse = isAssistThinking.value || isAssistStreaming.value;
          const energyFloor = activePulse ? 0.86 : 0.14;
          const decayRate = activePulse ? 3.2 : 1.75;
          assistStreamEnergy += (energyFloor - assistStreamEnergy) * Math.min(1, dt * decayRate);
          const streamBoost = Math.max(0, assistStreamEnergy - 0.14);

          if (assistPulseWave > 0.001) {
            assistPulseWave = Math.max(0, assistPulseWave - dt * (assistPulseDirection === 'in' ? 2.4 : 1.35));
          }

          // Gentle studio levitation & synchronized shadow breathing
          const floatOffset = Math.sin(elapsed * 1.35) * 0.07;
          if (assistOrbGroup) {
            assistOrbGroup.position.y = 0.04 + floatOffset;
          }
          if (assistGroundShadowMesh) {
            const shadowScale = 1 - floatOffset * 0.45 + streamBoost * 0.04;
            assistGroundShadowMesh.scale.setScalar(shadowScale);
          }

          // Smooth Taikisha Blue (#2678C5) <-> Emerald Teal (#0D9488) liquid-energy breathing
          const breathSpeed = 1.15 + streamBoost * 2.2;
          const colorBlend = 0.5 + 0.5 * Math.sin(elapsed * breathSpeed);
          assistColorMix.copy(assistColorA).lerp(assistColorB, colorBlend);

          if (assistLiquidCoreMesh && assistLiquidCoreMat) {
            assistLiquidCoreMesh.rotation.y += dt * (0.28 + streamBoost * 0.65);
            assistLiquidCoreMesh.rotation.x = Math.sin(elapsed * 0.55) * 0.24;
            const coreScale = 1 + Math.sin(elapsed * 1.8) * 0.022 + streamBoost * 0.048;
            assistLiquidCoreMesh.scale.setScalar(coreScale);
            assistLiquidCoreMat.emissive.copy(assistColorMix);
            assistLiquidCoreMat.emissiveIntensity = 0.36 + Math.sin(elapsed * 1.9) * 0.1 + streamBoost * 0.52;
          }

          if (assistPlasmaVeilMesh && assistPlasmaVeilMat) {
            assistPlasmaVeilMesh.rotation.y -= dt * (0.22 + streamBoost * 0.5);
            assistPlasmaVeilMesh.rotation.z += dt * 0.16;
            assistPlasmaVeilMat.color.copy(assistColorMix);
            assistPlasmaVeilMat.opacity = (0.18 + streamBoost * 0.24) * weights.assist;
          }

          if (assistCoreGlowSprite && assistCoreGlowMat) {
            const haloSize = 2.8 + Math.sin(elapsed * 1.6) * 0.14 + streamBoost * 0.55;
            assistCoreGlowSprite.scale.set(haloSize, haloSize, 1);
            assistCoreGlowMat.color.copy(assistColorMix);
            assistCoreGlowMat.opacity = (0.46 + streamBoost * 0.32) * weights.assist;
          }

          if (assistOuterGlassMat) {
            assistOuterGlassMat.iridescence = 0.92 + Math.sin(elapsed * 1.2) * 0.06;
          }

          // Interactive Query Light-Pulse Ring (glides inward on click -> blooms gently outward on reply)
          if (assistPulseRingMesh && assistPulseRingMat) {
            if (assistPulseWave > 0.01) {
              const t = 1 - assistPulseWave;
              const ringScale =
                assistPulseDirection === 'in' ? 1.82 - t * 0.92 : 0.96 + t * 0.94;
              assistPulseRingMesh.scale.setScalar(ringScale);
              assistPulseRingMesh.rotation.z = elapsed * 0.6;
              assistPulseRingMat.color.setHex(currentAssistTab.value.accentHex);
              assistPulseRingMat.opacity = Math.sin(t * Math.PI) * 0.78 * weights.assist;
            } else {
              assistPulseRingMat.opacity = 0;
            }
          }

          // 3 Smooth Tilted Orbital Audio-Wave Rings (Gentle Idle Breath -> Smooth Query Sync)
          const waveSpeedMult = 1.0 + streamBoost * 1.45;
          const ampScale = 0.55 + streamBoost * 1.35;
          for (let rIdx = 0; rIdx < assistWaveRings.length; rIdx += 1) {
            const ring = assistWaveRings[rIdx];
            ring.pivot.rotation.y += dt * ring.spinSpeed * (1 + streamBoost * 1.2);
            const posAttr = ring.line.geometry.getAttribute('position') as THREE.BufferAttribute;
            const arr = ring.positions;
            const segCount = arr.length / 3;

            for (let i = 0; i < segCount; i += 1) {
              const theta = (i / segCount) * Math.PI * 2;
              const h1 = Math.sin(theta * ring.freqA + elapsed * ring.speedA * waveSpeedMult + ring.phase);
              const h2 = Math.cos(theta * ring.freqB + elapsed * ring.speedB * waveSpeedMult + ring.phase * 1.3);
              const radialBreath = (h1 * 0.022 + h2 * 0.012) * ampScale;
              const verticalDrift = (h1 * 0.026 + h2 * 0.016) * ampScale;
              const rad = ring.baseRadius + radialBreath + streamBoost * 0.05;
              arr[i * 3] = Math.cos(theta) * rad;
              arr[i * 3 + 1] = verticalDrift;
              arr[i * 3 + 2] = Math.sin(theta) * rad;
            }
            posAttr.needsUpdate = true;
            ring.mat.opacity =
              Math.min(0.92, ring.baseOpacity + streamBoost * 0.28) * weights.assist;
          }

          // Delicate Luminous Motes Gently Orbiting Around the Glass Bubble
          if (assistDustPoints && assistDustPositions && assistDustMat) {
            const dustSpeedMult = 1.0 + streamBoost * 1.35;
            for (let i = 0; i < assistDustMeta.length; i += 1) {
              const meta = assistDustMeta[i];
              meta.angle += dt * meta.angularSpeed * dustSpeedMult;
              const rDrift = meta.radius + Math.sin(elapsed * 1.15 + meta.phase) * 0.055;
              const yDrift = meta.baseY + Math.cos(elapsed * 0.9 + meta.phase) * 0.09;
              assistDustPositions[i * 3] = Math.cos(meta.angle) * rDrift;
              assistDustPositions[i * 3 + 1] = yDrift;
              assistDustPositions[i * 3 + 2] = Math.sin(meta.angle) * rDrift;
            }
            (assistDustPoints.geometry.getAttribute('position') as THREE.BufferAttribute).needsUpdate = true;
            assistDustMat.opacity = Math.min(0.9, 0.5 + streamBoost * 0.34) * weights.assist;
          }
        }
      }

      renderer.render(scene, camera);
    };

    animate();
  } catch {
    webglSupported.value = false;
  }
}

onMounted(() => {
  componentUnmounted = false;
  if (props.activeProduct === 'i-assist') {
    triggerAssistQuery('en');
  }
  window.addEventListener('pointerup', onPointerUp, { passive: true });

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  if (hostRef.value && typeof IntersectionObserver !== 'undefined') {
    intersectionObserver = new IntersectionObserver(
      (entries) => {
        const nearViewport = entries[0]?.isIntersecting ?? true;
        isVisible = nearViewport;
        if (nearViewport) {
          if (!renderer) initThree();
        } else if (renderer) {
          unmountThree();
        }
      },
      { rootMargin: '400px 0px', threshold: 0.01 },
    );
    intersectionObserver.observe(hostRef.value);

    const rect = hostRef.value.getBoundingClientRect();
    const vh = window.innerHeight || 900;
    if (rect.bottom >= -400 && rect.top <= vh + 400) {
      isVisible = true;
      initThree();
    }
  } else {
    isVisible = true;
    initThree();
  }
});

onUnmounted(() => {
  componentUnmounted = true;
  stopAssistStreamTimer();
  window.removeEventListener('pointerup', onPointerUp);
  intersectionObserver?.disconnect();
  intersectionObserver = null;
  unmountThree();
});
</script>

<template>
  <div class="w-full flex flex-col gap-3">
    <!-- 3D Interactive Stage Container -->
    <div
      ref="hostRef"
      class="relative w-full flex flex-col border border-[#E2E8F0] shadow-[0_24px_58px_-28px_rgba(15,23,42,0.16)] overflow-hidden select-none"
      :class="[
        activeProduct === 'i-assist' ? 'bg-[#F8FAFC]' : 'bg-white',
        mobileStandalone
          ? 'h-[clamp(200px,38svh,400px)] rounded-2xl'
          : 'h-[clamp(200px,38svh,430px)] lg:h-[clamp(380px,62svh,640px)] max-h-[68svh] rounded-2xl lg:rounded-[24px]',
      ]"
    >
      <!-- Interactive 3D Viewport Area (Dedicated flex-1 Canvas — Zero Overlap with Docked Inference Bar) -->
      <div
        class="relative flex-1 min-h-0 w-full cursor-grab active:cursor-grabbing touch-pan-y"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerleave="onPointerLeave"
      >
        <!-- Crisp Architectural Coordinate Grid for i-Vision; Soft Clean Studio Glow for i-Assist -->
        <div
          v-if="activeProduct !== 'i-assist'"
          class="pointer-events-none absolute inset-0 opacity-65"
          style="
            background-image:
              linear-gradient(to right, rgba(226, 232, 240, 0.78) 1px, transparent 1px),
              linear-gradient(to bottom, rgba(226, 232, 240, 0.78) 1px, transparent 1px);
            background-size: 40px 40px;
          "
          aria-hidden="true"
        />
        <div
          v-else
          class="pointer-events-none absolute inset-0"
          style="
            background: radial-gradient(
              ellipse 72% 62% at 50% 42%,
              rgba(255, 255, 255, 0.96) 0%,
              rgba(248, 250, 252, 0.92) 58%,
              rgba(241, 245, 249, 0.85) 100%
            );
          "
          aria-hidden="true"
        />

        <!-- Desktop-Only Minimal Top HUD Bar (Never overlaid on < 1024px) -->
        <div
          v-if="!mobileStandalone"
          class="hidden lg:flex absolute top-3.5 inset-x-5 z-10 flex-wrap items-center justify-between gap-2 pointer-events-none"
        >
          <div class="inline-flex items-center gap-2 rounded-full bg-white/95 border border-slate-200 px-3.5 py-1.5 font-sans text-xs font-semibold uppercase tracking-[0.07em] text-[#0F172A] shadow-xs">
            <span
              class="w-2 h-2 rounded-full transition-colors duration-300"
              :style="{ backgroundColor: activeHud.accentHex }"
              aria-hidden="true"
            />
            <span>{{ activeHud.hudTitle }}</span>
          </div>

          <!-- i-Vision Live OK / Defect Detection Overlay Pill -->
          <div
            v-if="activeProduct === 'i-vision'"
            class="inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 font-sans text-xs font-bold uppercase tracking-[0.06em] border shadow-xs transition-colors duration-200"
            :class="
              visionStats.zoneStatus === 'defect'
                ? 'bg-red-50 border-red-300 text-red-700'
                : visionStats.zoneStatus === 'ok'
                  ? 'bg-emerald-50 border-emerald-300 text-emerald-700'
                  : 'bg-indigo-50 border-indigo-200 text-indigo-700'
            "
          >
            <span
              class="w-2 h-2 rounded-full"
              :class="
                visionStats.zoneStatus === 'defect'
                  ? 'bg-red-500 animate-ping'
                  : visionStats.zoneStatus === 'ok'
                    ? 'bg-emerald-500'
                    : 'bg-indigo-500 animate-pulse'
              "
            />
            <span v-if="visionStats.zoneStatus === 'defect'">DEFECT DETECTED · NG ALERT</span>
            <span v-else-if="visionStats.zoneStatus === 'ok'">{{ visionStats.confidence }} OK · PASS</span>
            <span v-else>SCANNING CONVEYOR ZONE</span>
          </div>

          <!-- i-Assist Air-Gapped Latency Pill -->
          <div
            v-else-if="activeProduct === 'i-assist'"
            class="inline-flex items-center gap-2 rounded-full bg-white/95 backdrop-blur-md border border-teal-200 px-3.5 py-1.5 font-sans text-[11px] font-bold tracking-[0.04em] text-[#0F766E] shadow-xs tabular-nums"
          >
            <span
              class="w-2 h-2 rounded-full bg-[#0D9488]"
              :class="isAssistThinking || isAssistStreaming ? 'animate-ping' : 'animate-pulse'"
              aria-hidden="true"
            />
            <span>100% On-Premise · 18 ms</span>
          </div>
        </div>

        <!-- Live WebGL Interactive Product-Specific 3D Canvas -->
        <div
          v-if="webglSupported"
          ref="canvasMountRef"
          class="relative z-[2] w-full h-full"
        />

        <!-- Crisp SVG Fallback When WebGL Unavailable -->
        <div
          v-else
          class="relative z-[2] w-full h-full flex items-center justify-center p-12"
        >
          <svg viewBox="0 0 260 260" class="w-56 h-56" fill="none" aria-hidden="true">
            <rect x="44" y="64" width="172" height="132" rx="14" :stroke="activeHud.accentHex" stroke-width="1.6" />
            <circle cx="130" cy="130" r="46" :stroke="activeHud.accentHex" stroke-width="4" stroke-dasharray="220 60" />
          </svg>
        </div>

        <!-- Desktop-Only Bottom HUD for i-Vision -->
        <div
          v-if="!mobileStandalone && activeProduct === 'i-vision'"
          class="hidden lg:flex absolute bottom-3.5 inset-x-5 z-10 flex-wrap items-center justify-between gap-2 pointer-events-none"
        >
          <div class="inline-flex flex-wrap items-center gap-3.5 rounded-xl bg-white/95 border border-slate-200 px-3.5 py-2 shadow-sm text-xs font-semibold tabular-nums">
            <span class="text-[#334155]">
              Inspected: <strong class="text-[#0F172A]">{{ visionStats.inspected }}</strong>
            </span>
            <span class="text-slate-300">|</span>
            <span class="text-emerald-700">
              Pass: <strong>{{ visionStats.pass }}</strong>
            </span>
            <span class="text-slate-300">|</span>
            <span class="text-red-600">
              Alerts: <strong>{{ visionStats.alerts }}</strong>
            </span>
          </div>

          <span class="shrink-0 font-sans text-xs tabular-nums font-semibold text-[#0F172A] rounded-lg bg-white/90 border border-slate-200 px-2.5 py-1">
            {{ activeHud.index }} / 03
          </span>
        </div>
      </div>

      <!-- Desktop-Only Docked Interactive Multilingual Bubble Pills & Live Q&A Bar (Zero Orb Overlap) -->
      <div
        v-if="!mobileStandalone && activeProduct === 'i-assist'"
        class="hidden lg:flex shrink-0 flex-col gap-2.5 bg-white/95 backdrop-blur-md border-t border-slate-200/90 px-5 py-3.5 z-20"
        role="region"
        aria-label="i-Assist live multilingual on-premise inference"
        @pointerdown.stop
      >
        <div class="flex flex-wrap items-center justify-between gap-3">
          <!-- Floating Glassmorphic Language Bubbles + Next Query Cycle Button -->
          <div class="flex items-center gap-2" role="tablist" aria-label="Select inference language">
            <button
              v-for="tab in ASSIST_LANG_TABS"
              :key="tab.code"
              type="button"
              role="tab"
              :aria-selected="activeAssistLang === tab.code"
              class="inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 font-sans text-xs font-bold border transition-all duration-200 cursor-pointer backdrop-blur-md"
              :class="
                activeAssistLang === tab.code
                  ? 'bg-gradient-to-r from-[#0D9488]/12 to-[#2678C5]/12 border-[#0D9488] text-[#0F766E] shadow-[0_6px_16px_-8px_rgba(13,148,136,0.55)] scale-[1.02]'
                  : 'bg-slate-50/90 border-slate-200/90 text-[#475569] hover:border-[#2678C5]/50 hover:text-[#0F172A]'
              "
              @click.stop="selectAssistLang(tab.code)"
            >
              <span
                class="w-1.5 h-1.5 rounded-full transition-colors"
                :class="
                  activeAssistLang === tab.code
                    ? isAssistThinking || isAssistStreaming
                      ? 'bg-[#0D9488] animate-ping'
                      : 'bg-[#0D9488]'
                    : 'bg-slate-300'
                "
                aria-hidden="true"
              />
              <span>{{ tab.label }}</span>
            </button>

            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 font-sans text-xs font-semibold border border-slate-200 bg-white text-[#334155] hover:border-[#2678C5] hover:text-[#2678C5] transition-colors cursor-pointer"
              title="Trigger another realistic plant-floor query"
              @click.stop="cycleAssistQuery"
            >
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path d="M21 12a9 9 0 1 1-2.64-6.36" stroke-linecap="round" />
                <path d="M21 3v6h-6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
              <span>Next Query</span>
            </button>
          </div>

          <span class="inline-flex items-center gap-1.5 rounded-full bg-[#F0FDFA] border border-teal-200/90 px-2.5 py-1 font-mono text-[11px] font-semibold text-[#0F766E] tabular-nums">
            <span
              class="w-1.5 h-1.5 rounded-full"
              :class="isAssistThinking || isAssistStreaming ? 'bg-[#0D9488] animate-ping' : 'bg-emerald-500'"
              aria-hidden="true"
            />
            <span>
              {{
                isAssistThinking
                  ? 'Thinking locally…'
                  : isAssistStreaming
                    ? 'Streaming · 18 ms'
                    : '100% On-Premise · 18 ms'
              }}
            </span>
          </span>
        </div>

        <!-- Crisp Horizontally Aligned Prompt -> Thinking Ripple / Instant Local Answer -->
        <div class="flex items-center gap-3 rounded-xl bg-[#F8FAFC] border border-slate-200/90 px-3.5 py-2.5 min-h-[44px]">
          <div class="flex items-center gap-2 min-w-0 shrink max-w-[44%]">
            <span class="shrink-0 rounded-md bg-slate-200/80 px-1.5 py-0.5 font-sans text-[10px] font-bold uppercase tracking-[0.06em] text-[#475569]">
              Query
            </span>
            <span class="font-sans text-[13px] font-semibold text-[#0F172A] truncate">
              “{{ activeAssistPrompt }}”
            </span>
          </div>

          <span class="shrink-0 font-sans text-sm font-bold text-[#0D9488]" aria-hidden="true">→</span>

          <div class="flex-1 min-w-0 flex items-center font-sans text-[13px] font-semibold text-[#0F766E] tabular-nums">
            <span v-if="isAssistThinking" class="inline-flex items-center gap-1.5 text-[#2678C5]">
              <span class="w-1.5 h-1.5 rounded-full bg-[#0D9488] animate-bounce" />
              <span class="w-1.5 h-1.5 rounded-full bg-[#2678C5] animate-bounce [animation-delay:110ms]" />
              <span class="w-1.5 h-1.5 rounded-full bg-[#06B6D4] animate-bounce [animation-delay:220ms]" />
              <span class="text-xs font-mono text-slate-500 ml-1">Local LLM inferring…</span>
            </span>
            <template v-else>
              <span class="truncate">{{ streamedAssistResponse }}</span>
              <span
                v-if="isAssistStreaming"
                class="ml-0.5 inline-block w-[2px] h-3.5 bg-[#0D9488] animate-pulse shrink-0"
                aria-hidden="true"
              />
            </template>
          </div>
        </div>
      </div>
    </div>

    <!-- Mobile (< 1024px) Compact Controls Docked Cleanly BELOW the 3D Viewport (Zero Canvas Overlays) -->
    <div
      v-if="activeProduct === 'i-vision'"
      class="lg:hidden flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white border border-slate-200 px-3 py-1.5 shadow-2xs"
    >
      <div
        class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 font-sans text-[10px] font-bold uppercase tracking-[0.06em] border"
        :class="
          visionStats.zoneStatus === 'defect'
            ? 'bg-red-50 border-red-300 text-red-700'
            : visionStats.zoneStatus === 'ok'
              ? 'bg-emerald-50 border-emerald-300 text-emerald-700'
              : 'bg-indigo-50 border-indigo-200 text-indigo-700'
        "
      >
        <span
          class="w-1.5 h-1.5 rounded-full"
          :class="
            visionStats.zoneStatus === 'defect'
              ? 'bg-red-500 animate-ping'
              : visionStats.zoneStatus === 'ok'
                ? 'bg-emerald-500'
                : 'bg-indigo-500 animate-pulse'
          "
        />
        <span v-if="visionStats.zoneStatus === 'defect'">DEFECT · NG</span>
        <span v-else-if="visionStats.zoneStatus === 'ok'">{{ visionStats.confidence }} OK</span>
        <span v-else>SCANNING</span>
      </div>

      <div class="inline-flex items-center gap-2 font-sans text-[11px] font-semibold tabular-nums">
        <span class="text-[#334155]">Insp <strong class="text-[#0F172A]">{{ visionStats.inspected }}</strong></span>
        <span class="text-slate-300">|</span>
        <span class="text-emerald-700">Pass <strong>{{ visionStats.pass }}</strong></span>
        <span class="text-slate-300">|</span>
        <span class="text-red-600">NG <strong>{{ visionStats.alerts }}</strong></span>
      </div>
    </div>

    <div
      v-else-if="activeProduct === 'i-assist'"
      class="lg:hidden rounded-xl bg-white border border-slate-200 p-2.5 shadow-2xs space-y-2"
      role="region"
      aria-label="i-Assist multilingual on-premise queries"
    >
      <div class="flex flex-wrap items-center justify-between gap-1.5">
        <div class="flex flex-wrap items-center gap-1.5" role="tablist" aria-label="Select inference language">
          <button
            v-for="tab in ASSIST_LANG_TABS"
            :key="tab.code"
            type="button"
            role="tab"
            :aria-selected="activeAssistLang === tab.code"
            class="min-h-[38px] inline-flex items-center justify-center gap-1.5 rounded-full border px-3 py-1 font-sans text-xs font-bold transition-all duration-200 cursor-pointer"
            :class="
              activeAssistLang === tab.code
                ? 'bg-[#F0FDFA] border-[#0D9488] text-[#0F766E] shadow-2xs'
                : 'bg-slate-50 border-slate-200 text-[#475569] hover:border-[#2678C5]/50'
            "
            @click="selectAssistLang(tab.code)"
          >
            <span
              class="w-1.5 h-1.5 rounded-full shrink-0"
              :class="
                activeAssistLang === tab.code
                  ? isAssistThinking || isAssistStreaming
                    ? 'bg-[#0D9488] animate-ping'
                    : 'bg-[#0D9488]'
                  : 'bg-slate-300'
              "
              aria-hidden="true"
            />
            <span>{{ tab.label }}</span>
          </button>
        </div>

        <button
          type="button"
          class="min-h-[38px] inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white px-2.5 py-1 font-sans text-[11px] font-semibold text-[#334155] hover:border-[#2678C5] cursor-pointer"
          @click="cycleAssistQuery"
        >
          <span>Next ↻</span>
        </button>
      </div>

      <div class="rounded-lg bg-[#F8FAFC] border border-slate-200/90 px-2.5 py-2 space-y-1 font-sans text-xs">
        <div class="flex items-center justify-between gap-2">
          <p class="font-semibold text-[#0F172A] leading-snug">
            “{{ activeAssistPrompt }}”
          </p>
          <span class="shrink-0 rounded-full bg-[#F0FDFA] border border-teal-200 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#0F766E]">
            18 ms
          </span>
        </div>
        <p class="font-semibold text-[#0F766E] leading-snug tabular-nums flex items-center gap-1">
          <span class="font-bold text-[#0D9488]" aria-hidden="true">→</span>
          <span v-if="isAssistThinking" class="text-slate-500 font-mono text-[11px]">Thinking locally…</span>
          <template v-else>
            <span>{{ streamedAssistResponse }}</span>
            <span
              v-if="isAssistStreaming"
              class="inline-block w-[2px] h-3.5 bg-[#0D9488] animate-pulse shrink-0"
              aria-hidden="true"
            />
          </template>
        </p>
      </div>
    </div>
  </div>
</template>
