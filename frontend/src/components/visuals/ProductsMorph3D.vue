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
    hudTag: 'LIVE DASHBOARDS · EMS & PPMS',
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
  { code: 'en', label: 'English', badge: '100% On-Premise · Air-Gapped', accentHex: 0x0d9488 },
  { code: 'hi', label: 'हिन्दी', badge: '100% ऑन-प्रिमाइस · एयर-गैप्ड', accentHex: 0x2678c5 },
  { code: 'ja', label: '日本語', badge: '100% オンプレミス · ローカル', accentHex: 0x0284c7 },
];

const ASSIST_QUERY_POOLS: Record<AssistLangCode, AssistQueryItem[]> = {
  en: [
    {
      prompt: 'Booth 2 OEE & active faults?',
      response: 'OEE 94.2% · 0 active faults · 18 ms local',
    },
    {
      prompt: 'Summarize Line 3 vision defects this shift',
      response: '2 surface scratches flagged on Cam-04 · 99.6% pass rate',
    },
    {
      prompt: 'Current Paint Shop EMS power load?',
      response: '143.7 kW · Power Factor 0.98 · 4% below shift target',
    },
    {
      prompt: 'Curing Oven Zone 2 temperature trend?',
      response: '182.4 °C · Stable within ±1.5 °C setpoint',
    },
    {
      prompt: 'Check Lube Tank 1 level & maintenance SOP',
      response: '87% nominal · Next filter swap in 140 runtime hrs',
    },
  ],
  hi: [
    {
      prompt: 'बूथ 2 का OEE और अलार्म?',
      response: 'OEE 94.2% · कोई अलार्म नहीं · 18 ms लोकल',
    },
    {
      prompt: 'लाइन 3 विज़न डिफेक्ट रिपोर्ट?',
      response: 'Cam-04 पर 2 स्क्रैच डिटेक्ट · 99.6% पास रेट',
    },
    {
      prompt: 'पेंट शॉप की वर्तमान बिजली खपत?',
      response: '143.7 kW · पावर फैक्टर 0.98 · लक्ष्य से 4% कम',
    },
    {
      prompt: 'क्योरिंग ओवन ज़ोन 2 का तापमान?',
      response: '182.4 °C · सेटपॉइंट के भीतर स्थिर',
    },
    {
      prompt: 'ल्यूब टैंक 1 का स्तर क्या है?',
      response: '87% सामान्य · अगला फिल्टर बदलाव 140 घंटे में',
    },
  ],
  ja: [
    {
      prompt: 'ブース2のOEEと異常は？',
      response: 'OEE 94.2% · 異常なし · 18 ms ローカル',
    },
    {
      prompt: 'ライン3の外観検査不良を確認',
      response: 'Cam-04で2件検出 · 良品率 99.6%',
    },
    {
      prompt: '塗装ラインの現在の電力負荷は？',
      response: '143.7 kW · 力率 0.98 · 目標比 -4%',
    },
    {
      prompt: '乾燥炉ゾーン2の温度推移は？',
      response: '182.4 °C · 設定値 ±1.5 °C 以内で安定',
    },
    {
      prompt: '潤滑油タンク1の残量を確認',
      response: '87% 正常 · 次回フィルタ交換まで140時間',
    },
  ],
};

const activeAssistLang = ref<AssistLangCode>('en');
const activeAssistPrompt = ref<string>(ASSIST_QUERY_POOLS.en[0].prompt);
const streamedAssistResponse = ref<string>(ASSIST_QUERY_POOLS.en[0].response);
const isAssistStreaming = ref<boolean>(false);

const lastQueryIndexByLang: Record<AssistLangCode, number> = {
  en: -1,
  hi: -1,
  ja: -1,
};

let assistStreamEnergy = 0;
let assistAutoCycleAccum = 0;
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

  if (prefersReducedMotionNow()) {
    streamedAssistResponse.value = item.response;
    isAssistStreaming.value = false;
    return;
  }

  const units = segmentGraphemes(item.response, code);
  const step = Math.max(1, Math.ceil(units.length / 26));
  let cursor = 0;
  streamedAssistResponse.value = '';
  isAssistStreaming.value = true;

  assistStreamTimer = window.setInterval(() => {
    cursor = Math.min(units.length, cursor + step);
    streamedAssistResponse.value = units.slice(0, cursor).join('');
    assistStreamEnergy = Math.max(assistStreamEnergy, 0.92);
    if (cursor >= units.length) {
      stopAssistStreamTimer();
      isAssistStreaming.value = false;
    }
  }, 36);
}

function selectAssistLang(code: AssistLangCode): void {
  triggerAssistQuery(code);
}

watch(
  () => props.activeProduct,
  (next) => {
    if (next === 'i-assist') {
      triggerAssistQuery(activeAssistLang.value);
    } else {
      stopAssistStreamTimer();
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
// MODEL 03 · i-Assist (Sleek Chamfered AI Appliance + Flush Top Logo + Holographic Halo)
// ============================================================================
interface AssistWaveRing {
  line: THREE.LineLoop;
  positions: Float32Array;
  mat: THREE.LineBasicMaterial;
  baseRadius: number;
  baseY: number;
  freqA: number;
  freqB: number;
  speedA: number;
  speedB: number;
  phase: number;
  baseOpacity: number;
  baseHex: number;
}

interface AssistDustMeta {
  angle: number;
  radius: number;
  y: number;
  speedY: number;
  angularSpeed: number;
  phase: number;
}

interface AssistRearLed {
  mat: THREE.MeshBasicMaterial;
  phase: number;
}

let assistChassisGroup: THREE.Group | null = null;
let assistFrontLedMat: THREE.MeshStandardMaterial | null = null;
let assistFrontGlowMat: THREE.MeshBasicMaterial | null = null;
let assistFrontStatusDotMat: THREE.MeshBasicMaterial | null = null;
let assistHaloVeilMat: THREE.MeshBasicMaterial | null = null;
let assistDustPoints: THREE.Points | null = null;
let assistDustPositions: Float32Array | null = null;
let assistDustMat: THREE.PointsMaterial | null = null;
const assistWaveRings: AssistWaveRing[] = [];
const assistDustMeta: AssistDustMeta[] = [];
const assistRearLeds: AssistRearLed[] = [];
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

function createRoundedRectShape(width: number, height: number, radius: number): THREE.Shape {
  const shape = new THREE.Shape();
  const hw = width / 2;
  const hh = height / 2;
  const r = Math.min(radius, hw * 0.45, hh * 0.45);
  shape.moveTo(-hw + r, -hh);
  shape.lineTo(hw - r, -hh);
  shape.quadraticCurveTo(hw, -hh, hw, -hh + r);
  shape.lineTo(hw, hh - r);
  shape.quadraticCurveTo(hw, hh, hw - r, hh);
  shape.lineTo(-hw + r, hh);
  shape.quadraticCurveTo(-hw, hh, -hw, hh - r);
  shape.lineTo(-hw, -hh + r);
  shape.quadraticCurveTo(-hw, -hh, -hw + r, -hh);
  return shape;
}

function drawRoundedRectPath(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
): void {
  const cr = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + cr, y);
  ctx.lineTo(x + w - cr, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + cr);
  ctx.lineTo(x + w, y + h - cr);
  ctx.quadraticCurveTo(x + w, y + h, x + w - cr, y + h);
  ctx.lineTo(x + cr, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - cr);
  ctx.lineTo(x, y + cr);
  ctx.quadraticCurveTo(x, y, x + cr, y);
  ctx.closePath();
}

/**
 * Subtle brushed-aluminum grain texture for precision machined studio surfaces.
 */
function createBrushedAluminumTexture(): THREE.CanvasTexture {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    ctx.fillStyle = '#D7E0EA';
    ctx.fillRect(0, 0, size, size);

    for (let y = 0; y < size; y += 1) {
      const n = Math.sin(y * 1.7) * 0.5 + Math.cos(y * 4.3) * 0.5;
      const alpha = 0.025 + ((n + 1) * 0.5) * 0.035;
      ctx.fillStyle = y % 2 === 0 ? `rgba(255,255,255,${alpha})` : `rgba(100,116,139,${alpha})`;
      ctx.fillRect(0, y, size, 1);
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
 * Soft studio ground contact shadow under the sleek AI appliance on #F8FAFC.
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

    const outer = ctx.createRadialGradient(cx, cy, 42, cx, cy, 244);
    outer.addColorStop(0, 'rgba(15, 23, 42, 0.24)');
    outer.addColorStop(0.42, 'rgba(15, 23, 42, 0.14)');
    outer.addColorStop(0.72, 'rgba(15, 23, 42, 0.045)');
    outer.addColorStop(1, 'rgba(15, 23, 42, 0)');
    ctx.fillStyle = outer;
    ctx.fillRect(0, 0, size, size);

    // Subtle tighter ambient-occlusion footprint right beneath the plinth
    ctx.save();
    ctx.filter = 'blur(18px)';
    drawRoundedRectPath(ctx, 134, 134, 244, 244, 46);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.22)';
    ctx.fill();
    ctx.restore();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

/**
 * Soft horizontal bloom halo for the recessed front breathing LED light strip.
 */
function createFrontSeamGlowTexture(): THREE.CanvasTexture {
  const w = 256;
  const h = 64;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    ctx.clearRect(0, 0, w, h);
    const grad = ctx.createRadialGradient(w / 2, h / 2, 2, w / 2, h / 2, w * 0.48);
    grad.addColorStop(0, 'rgba(255, 255, 255, 0.95)');
    grad.addColorStop(0.35, 'rgba(45, 212, 191, 0.55)');
    grad.addColorStop(0.72, 'rgba(38, 120, 197, 0.14)');
    grad.addColorStop(1, 'rgba(38, 120, 197, 0)');
    ctx.save();
    ctx.scale(1, 0.32);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h / 0.32);
    ctx.restore();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

/**
 * Ultra-subtle vertical alpha gradient for the delicate holographic light veil above the top surface.
 */
function createHaloVeilTexture(): THREE.CanvasTexture {
  const w = 64;
  const h = 256;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    ctx.clearRect(0, 0, w, h);
    const grad = ctx.createLinearGradient(0, h, 0, 0);
    grad.addColorStop(0, 'rgba(13, 148, 136, 0.32)');
    grad.addColorStop(0.45, 'rgba(38, 120, 197, 0.16)');
    grad.addColorStop(0.82, 'rgba(56, 189, 248, 0.05)');
    grad.addColorStop(1, 'rgba(56, 189, 248, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

/**
 * Flush centered top-surface i-Assist logo inlay texture (1024x1024, max anisotropy, SRGB).
 * Generous safe margins ensure zero letters or emblem strokes ever clip.
 */
function createAssistTopLogoTexture(): THREE.CanvasTexture {
  const size = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  const drawTopPlate = (logoImg?: HTMLImageElement) => {
    if (!ctx) return;
    ctx.clearRect(0, 0, size, size);

    const pad = 22;
    const plateSize = size - pad * 2;
    const cornerR = 148;

    // Flush matte-graphite anodized inlay surface with soft satin studio radial sheen
    drawRoundedRectPath(ctx, pad, pad, plateSize, plateSize, cornerR);
    const bgGrad = ctx.createRadialGradient(size * 0.42, size * 0.36, 40, size / 2, size / 2, 620);
    bgGrad.addColorStop(0, '#1B273A');
    bgGrad.addColorStop(0.55, '#111A28');
    bgGrad.addColorStop(1, '#0B121E');
    ctx.fillStyle = bgGrad;
    ctx.fill();

    // Fine CNC-chamfered brushed silver outer rim
    ctx.lineWidth = 5;
    ctx.strokeStyle = 'rgba(203, 213, 225, 0.55)';
    ctx.stroke();

    // Subtle inner precision hairline border
    drawRoundedRectPath(ctx, pad + 22, pad + 22, plateSize - 44, plateSize - 44, cornerR - 18);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = 'rgba(45, 212, 191, 0.24)';
    ctx.stroke();

    // Subtle concentric optical alignment ring behind logo
    ctx.beginPath();
    ctx.arc(size / 2, size / 2, 355, 0, Math.PI * 2);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.12)';
    ctx.stroke();

    // Generous safe bounding box (16% horizontal margin on each side -> guaranteed zero clipping)
    const safeMaxW = size * 0.72;
    const safeMaxH = size * 0.3;

    if (logoImg && logoImg.complete && logoImg.naturalWidth > 0) {
      const aspect = logoImg.naturalWidth / logoImg.naturalHeight;
      let drawW = safeMaxW;
      let drawH = drawW / aspect;
      if (drawH > safeMaxH) {
        drawH = safeMaxH;
        drawW = drawH * aspect;
      }
      const drawX = (size - drawW) / 2;
      const drawY = (size - drawH) / 2;
      ctx.drawImage(logoImg, drawX, drawY, drawW, drawH);
    } else {
      // Crisp pixel-measured fallback before SVG load finishes
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = '700 132px "Space Grotesk", "Plus Jakarta Sans", system-ui, sans-serif';
      ctx.fillStyle = '#F8FAFC';
      ctx.fillText('i-Assist', size / 2, size * 0.47);

      const subtitle = 'ON-PREMISE INDUSTRIAL AI';
      let fontSize = 30;
      ctx.font = `600 ${fontSize}px "Plus Jakarta Sans", system-ui, sans-serif`;
      while (ctx.measureText(subtitle).width > safeMaxW * 0.78 && fontSize > 18) {
        fontSize -= 2;
        ctx.font = `600 ${fontSize}px "Plus Jakarta Sans", system-ui, sans-serif`;
      }
      ctx.fillStyle = '#94A3B8';
      ctx.fillText(subtitle, size / 2, size * 0.59);
    }
  };

  drawTopPlate();

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;

  const logoUrl = `${import.meta.env.BASE_URL}assets/logos/i-assist-logo.svg`;
  const img = new Image();
  img.crossOrigin = 'anonymous';
  img.onload = () => {
    drawTopPlate(img);
    tex.needsUpdate = true;
  };
  img.src = logoUrl;

  return tex;
}

/**
 * MODEL 03 · i-Assist (Sleek Precision-Chamfered NVIDIA DGX / Mac Studio Industrial AI Appliance)
 * Flush top i-Assist logo + recessed front breathing LED strip + rear fiber-optic port glow
 * + refined overhead holographic neural-waveform halo & floating particle dust.
 */
function buildAssistEdgeComputeUnit(): THREE.Group {
  const group = new THREE.Group();

  assistWaveRings.length = 0;
  assistDustMeta.length = 0;
  assistRearLeds.length = 0;

  // ── 1. Soft Studio Ground Contact Shadow on #F8FAFC ──
  const shadowPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(4.5, 4.5),
    registerOpacity(
      new THREE.MeshBasicMaterial({
        map: createSoftGroundShadowTexture(),
        depthWrite: false,
      }),
      0.95,
    ),
  );
  shadowPlane.rotation.x = -Math.PI / 2;
  shadowPlane.position.y = -0.74;
  group.add(shadowPlane);

  // ── 2. Sleek Appliance Assembly (Subtle Micro-Float / Studio Presence) ──
  assistChassisGroup = new THREE.Group();
  assistChassisGroup.position.set(0, 0, 0);
  group.add(assistChassisGroup);

  const brushedTex = createBrushedAluminumTexture();
  const brushedAluminumMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0xdce4ee,
      map: brushedTex,
      metalness: 0.84,
      roughness: 0.24,
    }),
    0.99,
  );

  const matteGraphiteMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x1e293b,
      metalness: 0.42,
      roughness: 0.54,
    }),
    0.99,
  );

  const deepAnodizedMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x0f172a,
      metalness: 0.52,
      roughness: 0.46,
    }),
    0.99,
  );

  const machinedTrimMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x94a3b8,
      metalness: 0.88,
      roughness: 0.2,
    }),
    0.98,
  );

  // Recessed Matte-Graphite Intake Plinth (Signature Mac Studio / DGX Floating Reveal Base)
  const plinthShape = createRoundedRectShape(2.02, 2.02, 0.34);
  const plinthGeo = new THREE.ExtrudeGeometry(plinthShape, {
    depth: 0.14,
    bevelEnabled: true,
    bevelThickness: 0.025,
    bevelSize: 0.025,
    bevelSegments: 5,
    curveSegments: 24,
  });
  plinthGeo.translate(0, 0, -0.07);
  plinthGeo.rotateX(-Math.PI / 2);
  const plinthMesh = new THREE.Mesh(plinthGeo, matteGraphiteMat);
  plinthMesh.position.y = -0.62;
  assistChassisGroup.add(plinthMesh);

  // Main Precision-Chamfered Brushed-Aluminum Unibody Enclosure
  const bodyShape = createRoundedRectShape(2.26, 2.26, 0.36);
  const bodyGeo = new THREE.ExtrudeGeometry(bodyShape, {
    depth: 0.62,
    bevelEnabled: true,
    bevelThickness: 0.085,
    bevelSize: 0.085,
    bevelSegments: 10,
    curveSegments: 28,
  });
  bodyGeo.translate(0, 0, -0.31);
  bodyGeo.rotateX(-Math.PI / 2);
  const bodyMesh = new THREE.Mesh(bodyGeo, brushedAluminumMat);
  bodyMesh.position.y = -0.15;
  assistChassisGroup.add(bodyMesh);

  // Precision Dark Seam Groove Encircling Lower Waist
  const waistShape = createRoundedRectShape(2.275, 2.275, 0.365);
  const waistGeo = new THREE.ExtrudeGeometry(waistShape, {
    depth: 0.022,
    bevelEnabled: false,
    curveSegments: 24,
  });
  waistGeo.translate(0, 0, -0.011);
  waistGeo.rotateX(-Math.PI / 2);
  const waistGroove = new THREE.Mesh(waistGeo, deepAnodizedMat);
  waistGroove.position.y = -0.44;
  assistChassisGroup.add(waistGroove);

  // ── 3. Flush Centered Top i-Assist Logo Inlay (1024x1024, Zero Clipping) ──
  const topLogoPlate = new THREE.Mesh(
    new THREE.PlaneGeometry(2.04, 2.04),
    registerOpacity(
      new THREE.MeshBasicMaterial({
        map: createAssistTopLogoTexture(),
        depthWrite: true,
      }),
      0.99,
    ),
  );
  topLogoPlate.rotation.x = -Math.PI / 2;
  topLogoPlate.position.y = 0.252;
  assistChassisGroup.add(topLogoPlate);

  // ── 4. Subtle Recessed Front Breathing LED Light Strip (z = +1.215) ──
  const frontZ = 1.215;

  const frontChannel = new THREE.Mesh(
    new THREE.BoxGeometry(1.48, 0.044, 0.024),
    deepAnodizedMat,
  );
  frontChannel.position.set(0, -0.34, frontZ);
  assistChassisGroup.add(frontChannel);

  assistFrontLedMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x14b8a6,
      emissive: 0x0d9488,
      emissiveIntensity: 1.45,
      roughness: 0.18,
      metalness: 0.15,
    }),
    0.98,
  );
  const frontLedBar = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.017, 0.022), assistFrontLedMat);
  frontLedBar.position.set(0, -0.34, frontZ + 0.006);
  assistChassisGroup.add(frontLedBar);

  // Soft additive front LED seam glow
  assistFrontGlowMat = registerOpacity(
    new THREE.MeshBasicMaterial({
      map: createFrontSeamGlowTexture(),
      color: 0x0d9488,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }),
    0.58,
  );
  assistFrontGlowMat.userData.dynamicOpacity = true;
  const frontLedGlow = new THREE.Mesh(new THREE.PlaneGeometry(1.78, 0.22), assistFrontGlowMat);
  frontLedGlow.position.set(0, -0.34, frontZ + 0.02);
  assistChassisGroup.add(frontLedGlow);

  // Subtle precision pinhole power/link status LED on front-right edge
  assistFrontStatusDotMat = registerOpacity(
    new THREE.MeshBasicMaterial({ color: 0x2dd4bf }),
    0.92,
  );
  const frontStatusDot = new THREE.Mesh(
    new THREE.CircleGeometry(0.015, 16),
    assistFrontStatusDotMat,
  );
  frontStatusDot.position.set(0.84, -0.34, frontZ + 0.008);
  assistChassisGroup.add(frontStatusDot);

  // ── 5. Subtle Rear Fiber-Optic Port Bay & Link Glow (z = -1.215, Visible on Orbit) ──
  const rearZ = -1.215;

  const rearBay = new THREE.Mesh(new THREE.BoxGeometry(1.42, 0.2, 0.026), deepAnodizedMat);
  rearBay.position.set(0, -0.24, rearZ);
  assistChassisGroup.add(rearBay);

  const sfpCageGeo = new THREE.BoxGeometry(0.16, 0.095, 0.022);
  const sfpPortGeo = new THREE.BoxGeometry(0.11, 0.056, 0.026);
  const rearLedGeo = new THREE.CircleGeometry(0.014, 12);

  for (let i = 0; i < 4; i += 1) {
    const px = -0.45 + i * 0.3;
    const cage = new THREE.Mesh(sfpCageGeo, machinedTrimMat);
    cage.position.set(px, -0.24, rearZ - 0.008);
    assistChassisGroup.add(cage);

    const hole = new THREE.Mesh(sfpPortGeo, matteGraphiteMat);
    hole.position.set(px, -0.244, rearZ - 0.012);
    assistChassisGroup.add(hole);

    const ledHex = i % 2 === 0 ? 0x0d9488 : 0x38bdf8;
    const rearLedMat = registerOpacity(new THREE.MeshBasicMaterial({ color: ledHex }), 0.9);
    rearLedMat.userData.dynamicOpacity = true;
    const rearLed = new THREE.Mesh(rearLedGeo, rearLedMat);
    rearLed.rotation.y = Math.PI;
    rearLed.position.set(px + 0.048, -0.18, rearZ - 0.022);
    assistChassisGroup.add(rearLed);
    assistRearLeds.push({ mat: rearLedMat, phase: i * 1.45 });
  }

  // ── 6. Refined Overhead Holographic Neural-Waveform Halo (Fine Rings + Soft Particle Dust) ──
  const haloGroup = new THREE.Group();
  assistChassisGroup.add(haloGroup);

  // Delicate ultra-faint conical holographic light veil
  assistHaloVeilMat = registerOpacity(
    new THREE.MeshBasicMaterial({
      map: createHaloVeilTexture(),
      color: 0x2dd4bf,
      transparent: true,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      depthWrite: false,
    }),
    0.16,
  );
  assistHaloVeilMat.userData.dynamicOpacity = true;
  const haloVeil = new THREE.Mesh(
    new THREE.CylinderGeometry(1.06, 0.68, 0.78, 48, 1, true),
    assistHaloVeilMat,
  );
  haloVeil.position.y = 0.66;
  haloGroup.add(haloVeil);

  // 4 Fine Concentric Frequency-Modulated Neural Waveform Rings (Zero Clunky Spheres)
  const ringSpecs = [
    {
      baseRadius: 0.54,
      baseY: 0.56,
      freqA: 4,
      freqB: 7,
      speedA: 2.1,
      speedB: -3.2,
      phase: 0.0,
      opacity: 0.78,
      hex: 0x0d9488,
    },
    {
      baseRadius: 0.74,
      baseY: 0.74,
      freqA: 6,
      freqB: 10,
      speedA: -2.4,
      speedB: 3.6,
      phase: 1.3,
      opacity: 0.68,
      hex: 0x2678c5,
    },
    {
      baseRadius: 0.94,
      baseY: 0.92,
      freqA: 5,
      freqB: 9,
      speedA: 1.9,
      speedB: -2.9,
      phase: 2.7,
      opacity: 0.54,
      hex: 0x0d9488,
    },
    {
      baseRadius: 1.12,
      baseY: 1.09,
      freqA: 7,
      freqB: 12,
      speedA: -1.6,
      speedB: 2.5,
      phase: 4.1,
      opacity: 0.36,
      hex: 0x38bdf8,
    },
  ];

  const ringSegments = 128;
  ringSpecs.forEach((spec) => {
    const positions = new Float32Array(ringSegments * 3);
    for (let i = 0; i < ringSegments; i += 1) {
      const theta = (i / ringSegments) * Math.PI * 2;
      positions[i * 3] = Math.cos(theta) * spec.baseRadius;
      positions[i * 3 + 1] = spec.baseY;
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
    haloGroup.add(line);

    assistWaveRings.push({
      line,
      positions,
      mat,
      baseRadius: spec.baseRadius,
      baseY: spec.baseY,
      freqA: spec.freqA,
      freqB: spec.freqB,
      speedA: spec.speedA,
      speedB: spec.speedB,
      phase: spec.phase,
      baseOpacity: spec.opacity,
      baseHex: spec.hex,
    });
  });

  // Soft Floating Holographic Particle Dust (72 Fine Glowing Motes)
  const dustCount = 72;
  assistDustPositions = new Float32Array(dustCount * 3);
  const dustColors = new Float32Array(dustCount * 3);
  const palette = [new THREE.Color(0x0d9488), new THREE.Color(0x2678c5), new THREE.Color(0x38bdf8)];

  for (let i = 0; i < dustCount; i += 1) {
    const angle = (i / dustCount) * Math.PI * 2 + (i % 7) * 0.43;
    const radius = 0.34 + ((i * 37) % 100) / 100 * 0.88;
    const y = 0.34 + ((i * 53) % 100) / 100 * 0.98;
    assistDustPositions[i * 3] = Math.cos(angle) * radius;
    assistDustPositions[i * 3 + 1] = y;
    assistDustPositions[i * 3 + 2] = Math.sin(angle) * radius;

    const c = palette[i % palette.length];
    dustColors[i * 3] = c.r;
    dustColors[i * 3 + 1] = c.g;
    dustColors[i * 3 + 2] = c.b;

    assistDustMeta.push({
      angle,
      radius,
      y,
      speedY: 0.14 + ((i * 19) % 10) * 0.022,
      angularSpeed: (i % 2 === 0 ? 1 : -1) * (0.22 + ((i * 13) % 10) * 0.03),
      phase: i * 0.51,
    });
  }

  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position', new THREE.BufferAttribute(assistDustPositions, 3));
  dustGeo.setAttribute('color', new THREE.BufferAttribute(dustColors, 3));

  const dustTex = createGlowTexture(
    'rgba(255,255,255,0.95)',
    'rgba(45,212,191,0.55)',
    'rgba(38,120,197,0.02)',
  );
  assistDustMat = registerOpacity(
    new THREE.PointsMaterial({
      size: 0.072,
      map: dustTex,
      vertexColors: true,
      transparent: true,
      depthWrite: false,
      sizeAttenuation: true,
    }),
    0.72,
  );
  assistDustMat.userData.dynamicOpacity = true;
  assistDustPoints = new THREE.Points(dustGeo, assistDustMat);
  haloGroup.add(assistDustPoints);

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
  assistChassisGroup = null;
  assistFrontLedMat = null;
  assistFrontGlowMat = null;
  assistFrontStatusDotMat = null;
  assistHaloVeilMat = null;
  assistDustPoints = null;
  assistDustPositions = null;
  assistDustMat = null;
  visionEndRollers.length = 0;
  visionBeltSlats.length = 0;
  visionParts.length = 0;
  assistWaveRings.length = 0;
  assistDustMeta.length = 0;
  assistRearLeds.length = 0;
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
        const targetCamY = 1.32 + weights.assist * 0.94;
        const targetCamZ = 6.2 + narrowZBoost - weights.assist * 0.72;
        const targetLookY = 0.02 + weights.assist * 0.2;
        camera.position.y += (targetCamY - camera.position.y) * Math.min(1, dt * 6);
        camera.position.z += (targetCamZ - camera.position.z) * Math.min(1, dt * 6);
        camera.lookAt(0, targetLookY, 0);

        // ─── Animate Model 03: Sleek i-Assist Appliance + Synchronized Holographic Waveform Halo ───
        if (weights.assist > 0.02) {
          // Auto-cycle across English / Hindi / Japanese every 4.5s with randomized non-repeating queries
          if (props.activeProduct === 'i-assist') {
            assistAutoCycleAccum += dt;
            if (assistAutoCycleAccum >= 4.5) {
              assistAutoCycleAccum = 0;
              const curIdx = ASSIST_LANG_TABS.findIndex((t) => t.code === activeAssistLang.value);
              const nextTab = ASSIST_LANG_TABS[(curIdx + 1) % ASSIST_LANG_TABS.length];
              triggerAssistQuery(nextTab.code);
            }
          }

          // Smooth stream energy decay (pulses high while tokens stream, glides to calm breathing idle)
          const energyFloor = isAssistStreaming.value ? 0.88 : 0.14;
          const decayRate = isAssistStreaming.value ? 2.5 : 1.85;
          assistStreamEnergy += (energyFloor - assistStreamEnergy) * Math.min(1, dt * decayRate);
          const streamBoost = Math.max(0, assistStreamEnergy - 0.14);

          // Gentle studio levitation micro-breathing
          if (assistChassisGroup) {
            assistChassisGroup.position.y = Math.sin(elapsed * 1.3) * 0.022;
          }

          // Front recessed breathing LED light strip smoothly shifting #0D9488 <-> #2678C5
          const breathSpeed = 1.7 + streamBoost * 4.2;
          const colorBlend = 0.5 + 0.5 * Math.sin(elapsed * breathSpeed);
          assistColorMix.copy(assistColorA).lerp(assistColorB, colorBlend);

          if (assistFrontLedMat) {
            assistFrontLedMat.color.copy(assistColorMix);
            assistFrontLedMat.emissive.copy(assistColorMix);
            assistFrontLedMat.emissiveIntensity =
              1.15 + Math.sin(elapsed * breathSpeed * 1.4) * 0.28 + streamBoost * 1.65;
          }
          if (assistFrontGlowMat) {
            assistFrontGlowMat.color.copy(assistColorMix);
            const glowOp = 0.34 + Math.sin(elapsed * breathSpeed * 1.4) * 0.12 + streamBoost * 0.44;
            assistFrontGlowMat.opacity = Math.min(0.95, glowOp) * weights.assist;
          }
          if (assistFrontStatusDotMat) {
            assistFrontStatusDotMat.color.copy(assistColorMix);
          }

          // Subtle rear fiber-optic port link activity LEDs
          for (let i = 0; i < assistRearLeds.length; i += 1) {
            const led = assistRearLeds[i];
            const freq = 3.2 + (i % 3) * 1.3 + streamBoost * 4.5;
            const on = Math.sin(elapsed * freq + led.phase) > -0.25 ? 0.92 : 0.25;
            led.mat.opacity = on * weights.assist;
          }

          // Delicate conical holographic veil breathing softly with query pulses
          if (assistHaloVeilMat) {
            assistHaloVeilMat.color.copy(assistColorMix);
            assistHaloVeilMat.opacity = (0.1 + streamBoost * 0.16) * weights.assist;
          }

          // 4 Refined Concentric Frequency-Modulated Neural Waveform Rings
          const waveSpeedMult = 1.0 + streamBoost * 2.15;
          const ampScale = 1.0 + streamBoost * 2.2;
          for (let rIdx = 0; rIdx < assistWaveRings.length; rIdx += 1) {
            const ring = assistWaveRings[rIdx];
            const posAttr = ring.line.geometry.getAttribute('position') as THREE.BufferAttribute;
            const arr = ring.positions;
            const segCount = arr.length / 3;

            for (let i = 0; i < segCount; i += 1) {
              const theta = (i / segCount) * Math.PI * 2;
              const h1 = Math.sin(theta * ring.freqA + elapsed * ring.speedA * waveSpeedMult + ring.phase);
              const h2 = Math.cos(theta * ring.freqB + elapsed * ring.speedB * waveSpeedMult + ring.phase * 1.4);
              const radialRipple = (h1 * 0.014 + h2 * 0.008) * ampScale;
              const verticalWave = (h1 * 0.022 + h2 * 0.014) * ampScale;
              const rad = ring.baseRadius + radialRipple;
              arr[i * 3] = Math.cos(theta) * rad;
              arr[i * 3 + 1] = ring.baseY + verticalWave;
              arr[i * 3 + 2] = Math.sin(theta) * rad;
            }
            posAttr.needsUpdate = true;
            ring.mat.opacity =
              Math.min(0.95, ring.baseOpacity + streamBoost * 0.28) * weights.assist;
          }

          // Soft Floating Particle Dust drifting smoothly upward & orbiting faster during streaming
          if (assistDustPoints && assistDustPositions && assistDustMat) {
            const dustSpeedMult = 1.0 + streamBoost * 1.9;
            for (let i = 0; i < assistDustMeta.length; i += 1) {
              const meta = assistDustMeta[i];
              meta.angle += dt * meta.angularSpeed * dustSpeedMult;
              meta.y += dt * meta.speedY * dustSpeedMult;
              if (meta.y > 1.36) {
                meta.y = 0.34;
              }
              const rDrift = meta.radius + Math.sin(elapsed * 1.8 + meta.phase) * 0.04;
              assistDustPositions[i * 3] = Math.cos(meta.angle) * rDrift;
              assistDustPositions[i * 3 + 1] = meta.y;
              assistDustPositions[i * 3 + 2] = Math.sin(meta.angle) * rDrift;
            }
            (assistDustPoints.geometry.getAttribute('position') as THREE.BufferAttribute).needsUpdate = true;
            assistDustMat.opacity = Math.min(0.95, 0.56 + streamBoost * 0.34) * weights.assist;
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

          <!-- i-Assist Air-Gapped Status Pill -->
          <div
            v-else-if="activeProduct === 'i-assist'"
            class="inline-flex items-center gap-2 rounded-full bg-white/95 border border-teal-200 px-3.5 py-1.5 font-sans text-[11px] font-bold uppercase tracking-[0.07em] text-[#0F766E] shadow-xs"
          >
            <span
              class="w-2 h-2 rounded-full bg-[#0D9488]"
              :class="isAssistStreaming ? 'animate-ping' : 'animate-pulse'"
              aria-hidden="true"
            />
            <span>{{ currentAssistTab.badge }}</span>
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

      <!-- Desktop-Only Docked Bottom Multilingual Live Inference Bar (Clean Separate Flex Footer — Zero Overlap) -->
      <div
        v-if="!mobileStandalone && activeProduct === 'i-assist'"
        class="hidden lg:flex shrink-0 flex-col gap-2.5 bg-white border-t border-slate-200/90 px-5 py-3.5 z-20"
        role="region"
        aria-label="i-Assist live multilingual on-premise inference"
        @pointerdown.stop
      >
        <div class="flex items-center justify-between gap-3">
          <!-- Segmented Language Tabs: English | हिन्दी | 日本語 -->
          <div
            class="inline-flex items-center gap-1 rounded-xl bg-slate-100/90 border border-slate-200/80 p-1"
            role="tablist"
            aria-label="Select inference language"
          >
            <button
              v-for="tab in ASSIST_LANG_TABS"
              :key="tab.code"
              type="button"
              role="tab"
              :aria-selected="activeAssistLang === tab.code"
              class="inline-flex items-center gap-1.5 rounded-lg px-3 py-1 font-sans text-xs font-bold transition-all duration-200 cursor-pointer"
              :class="
                activeAssistLang === tab.code
                  ? 'bg-white text-[#0F766E] shadow-2xs ring-1 ring-teal-200/90'
                  : 'text-[#475569] hover:text-[#0F172A]'
              "
              @click.stop="selectAssistLang(tab.code)"
            >
              <span
                class="w-1.5 h-1.5 rounded-full transition-colors"
                :class="
                  activeAssistLang === tab.code
                    ? isAssistStreaming
                      ? 'bg-[#0D9488] animate-ping'
                      : 'bg-[#0D9488]'
                    : 'bg-slate-300'
                "
                aria-hidden="true"
              />
              <span>{{ tab.label }}</span>
            </button>
          </div>

          <span class="inline-flex items-center gap-1.5 font-sans text-[11px] font-semibold text-[#64748B] tabular-nums">
            <span
              class="w-1.5 h-1.5 rounded-full"
              :class="isAssistStreaming ? 'bg-[#0D9488] animate-pulse' : 'bg-emerald-500'"
              aria-hidden="true"
            />
            <span>{{ isAssistStreaming ? 'Streaming local inference…' : 'Local Edge GPU · Ready' }}</span>
          </span>
        </div>

        <!-- Crisp Horizontally Aligned Prompt -> Token-by-Token Streaming Local Response -->
        <div class="flex items-center gap-3 rounded-xl bg-[#F8FAFC] border border-slate-200/90 px-3.5 py-2.5 min-h-[44px]">
          <div class="flex items-center gap-2 min-w-0 shrink max-w-[44%]">
            <span class="shrink-0 rounded-md bg-slate-200/80 px-1.5 py-0.5 font-sans text-[10px] font-bold uppercase tracking-[0.06em] text-[#475569]">
              Prompt
            </span>
            <span class="font-sans text-[13px] font-semibold text-[#0F172A] truncate">
              “{{ activeAssistPrompt }}”
            </span>
          </div>

          <span class="shrink-0 font-sans text-sm font-bold text-[#0D9488]" aria-hidden="true">→</span>

          <div class="flex-1 min-w-0 flex items-center font-sans text-[13px] font-semibold text-[#0F766E] tabular-nums">
            <span class="truncate">{{ streamedAssistResponse }}</span>
            <span
              v-if="isAssistStreaming"
              class="ml-0.5 inline-block w-[2px] h-3.5 bg-[#0D9488] animate-pulse shrink-0"
              aria-hidden="true"
            />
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
      <div class="grid grid-cols-3 gap-1.5" role="tablist" aria-label="Select inference language">
        <button
          v-for="tab in ASSIST_LANG_TABS"
          :key="tab.code"
          type="button"
          role="tab"
          :aria-selected="activeAssistLang === tab.code"
          class="min-h-[40px] flex items-center justify-center gap-1.5 rounded-lg border px-2 py-1.5 font-sans text-xs font-bold transition-all duration-200 cursor-pointer"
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
                ? isAssistStreaming
                  ? 'bg-[#0D9488] animate-ping'
                  : 'bg-[#0D9488]'
                : 'bg-slate-300'
            "
            aria-hidden="true"
          />
          <span class="truncate">{{ tab.label }}</span>
        </button>
      </div>

      <div class="rounded-lg bg-[#F8FAFC] border border-slate-200/90 px-2.5 py-2 space-y-1 font-sans text-xs">
        <p class="font-semibold text-[#0F172A] leading-snug">
          “{{ activeAssistPrompt }}”
        </p>
        <p class="font-semibold text-[#0F766E] leading-snug tabular-nums flex items-center gap-1">
          <span class="font-bold text-[#0D9488]" aria-hidden="true">→</span>
          <span>{{ streamedAssistResponse }}</span>
          <span
            v-if="isAssistStreaming"
            class="inline-block w-[2px] h-3.5 bg-[#0D9488] animate-pulse shrink-0"
            aria-hidden="true"
          />
        </p>
      </div>
    </div>
  </div>
</template>
