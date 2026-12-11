<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import gsap from 'gsap';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import {
  detectWebGLSupport,
  getMaxTextureAnisotropy,
  getRecommendedPixelRatio,
  isPrimaryTouchDeviceNow,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

type ArchitectureMode = 'integrated' | 'standalone';
type StationKey = 'i-tips' | 'i-vision' | 'physical-ai' | 'xr';
type AllNodeKey = 'i-assist' | StationKey;
type ShopKey = 'shop-plc' | 'shop-gpu' | 'shop-conv';

const PILLAR_HEX: Record<AllNodeKey, number> = {
  'i-assist': 0x0d9488,
  'i-tips': 0x2678c5,
  'i-vision': 0x4f46e5,
  'physical-ai': 0xf59e0b,
  xr: 0x0284c7,
};

const PILLAR_CSS: Record<AllNodeKey, string> = {
  'i-assist': '#0D9488',
  'i-tips': '#2678C5',
  'i-vision': '#4F46E5',
  'physical-ai': '#F59E0B',
  xr: '#0284C7',
};

const SHOP_PILLAR_CSS: Record<ShopKey, string> = {
  'shop-plc': '#2678C5',
  'shop-gpu': '#0D9488',
  'shop-conv': '#F59E0B',
};

interface McpCommandSpec {
  id: string;
  title: string;
  shortTitle: string;
  target: StationKey;
  targetName: string;
  routeLabel: string;
  result: string;
  shopSources: ShopKey[];
}

interface StandaloneModuleSpec {
  id: AllNodeKey;
  name: string;
  role: string;
  scope: string;
  hardware: string;
}

const MCP_COMMANDS: McpCommandSpec[] = [
  {
    id: 'oee-alarms',
    title: 'Check Booth 2 OEE & Alarms',
    shortTitle: 'Booth 2 OEE & Alarms',
    target: 'i-tips',
    targetName: 'i-TIPS',
    routeLabel: 'i-Assist ↔ i-TIPS',
    result: 'OEE 94.2% · 0 Critical Faults · 18ms Local',
    shopSources: ['shop-plc', 'shop-gpu'],
  },
  {
    id: 'vision-defects',
    title: 'Query Line 3 Vision Defects',
    shortTitle: 'Line 3 Vision Defects',
    target: 'i-vision',
    targetName: 'i-Vision',
    routeLabel: 'i-Assist ↔ i-Vision',
    result: '2 Surface Anomalies Flagged · Cam-04',
    shopSources: ['shop-gpu', 'shop-conv'],
  },
  {
    id: 'pick-offset',
    title: 'Sync Conveyor Pick Offset',
    shortTitle: 'Conveyor Pick Offset',
    target: 'physical-ai',
    targetName: 'Physical AI',
    routeLabel: 'i-Assist ↔ Physical AI',
    result: 'Pose Delta ±0.3mm Synced · 1kHz Loop',
    shopSources: ['shop-plc', 'shop-conv'],
  },
  {
    id: 'spatial-twin',
    title: 'Open Booth 2 Spatial Twin',
    shortTitle: 'Booth 2 Spatial Twin',
    target: 'xr',
    targetName: 'XR',
    routeLabel: 'i-Assist ↔ XR',
    result: 'Loaded Booth A1 1:1 CAD Twin',
    shopSources: ['shop-gpu'],
  },
];

const STANDALONE_MODULES: StandaloneModuleSpec[] = [
  {
    id: 'i-tips',
    name: 'i-TIPS',
    role: 'Industrial IoT Suite',
    scope: 'Direct PLC polling, SCADA HMI, EMS & PPMS dashboards.',
    hardware: 'PLCs & Field Sensors',
  },
  {
    id: 'i-vision',
    name: 'i-Vision',
    role: 'Visual AI Studio',
    scope: 'Dedicated multi-camera defect inspection & pass/fail IO.',
    hardware: 'Industrial Cameras & Edge GPU',
  },
  {
    id: 'i-assist',
    name: 'i-Assist',
    role: 'On-Premise AI',
    scope: 'Air-gapped multilingual SOP manuals & voice chat locally.',
    hardware: 'Local Edge-AI Workstation',
  },
  {
    id: 'physical-ai',
    name: 'Physical AI',
    role: 'Robotic Control',
    scope: 'Autonomous 6-axis kinematics & conveyor motion sync.',
    hardware: 'Robot Controllers & Servos',
  },
  {
    id: 'xr',
    name: 'XR',
    role: 'Spatial Twin',
    scope: 'Offline 1:1 CAD walkthroughs & LOTO safety rehearsal.',
    hardware: 'Standalone VR Headsets',
  },
];

const mode = ref<ArchitectureMode>('integrated');
const activeCommandIndex = ref(0);
const userPinnedCommand = ref(false);
const activeStandaloneId = ref<AllNodeKey>('i-tips');
const webglSupported = ref(true);

const activeCommand = computed<McpCommandSpec>(
  () => MCP_COMMANDS[activeCommandIndex.value] ?? MCP_COMMANDS[0],
);

const stageHostRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);

interface ProjectedLabel {
  id: AllNodeKey | ShopKey;
  title: string;
  subtitle: string;
  accent: string;
  x: number;
  y: number;
  visible: boolean;
}

const projectedLabels = reactive<ProjectedLabel[]>([
  { id: 'i-assist', title: 'i-Assist', subtitle: 'MCP Host', accent: PILLAR_CSS['i-assist'], x: 50, y: 31, visible: false },
  { id: 'i-tips', title: 'i-TIPS', subtitle: 'Industrial IoT Suite', accent: PILLAR_CSS['i-tips'], x: 24, y: 12, visible: false },
  { id: 'i-vision', title: 'i-Vision', subtitle: 'Visual AI', accent: PILLAR_CSS['i-vision'], x: 76, y: 12, visible: false },
  { id: 'physical-ai', title: 'Physical AI', subtitle: '6-Axis Cell', accent: PILLAR_CSS['physical-ai'], x: 22, y: 53, visible: false },
  { id: 'xr', title: 'XR', subtitle: 'Spatial Twin', accent: PILLAR_CSS.xr, x: 78, y: 53, visible: false },
  { id: 'shop-plc', title: 'PLCs', subtitle: '', accent: SHOP_PILLAR_CSS['shop-plc'], x: 26, y: 88, visible: false },
  { id: 'shop-gpu', title: 'Edge GPUs', subtitle: '', accent: SHOP_PILLAR_CSS['shop-gpu'], x: 50, y: 88, visible: false },
  { id: 'shop-conv', title: 'Conveyors', subtitle: '', accent: SHOP_PILLAR_CSS['shop-conv'], x: 74, y: 88, visible: false },
]);

const activePathwayBadge = reactive({
  x: 50,
  y: 45,
  visible: false,
  label: 'MCP · Booth 2 OEE & Alarms',
  accent: PILLAR_CSS['i-tips'],
});

// Touch-safe 3D camera controls (default scroll-safe pan-y on touch devices)
const isTouchDevice = ref(isPrimaryTouchDeviceNow());
const is3DInteractEnabled = ref(false);
const CAMERA_VIEW_ANGLES = [
  { label: 'Overview', yawOffset: 0 },
  { label: 'Left 3/4', yawOffset: -0.34 },
  { label: 'Right 3/4', yawOffset: 0.34 },
] as const;
const activeAngleIdx = ref(0);

function selectMode(next: ArchitectureMode): void {
  mode.value = next;
  if (next === 'integrated') {
    userPinnedCommand.value = false;
  }
}

function selectCommand(idx: number): void {
  mode.value = 'integrated';
  activeCommandIndex.value = idx;
  userPinnedCommand.value = true;
}

function selectStandalone(id: AllNodeKey): void {
  mode.value = 'standalone';
  activeStandaloneId.value = id;
}

function handleBadgeClick(id: ProjectedLabel['id']): void {
  if (id === 'shop-plc' || id === 'shop-gpu' || id === 'shop-conv') {
    const cmdIdx = MCP_COMMANDS.findIndex((c) => c.shopSources.includes(id));
    if (cmdIdx >= 0) selectCommand(cmdIdx);
    return;
  }
  if (mode.value === 'standalone') {
    selectStandalone(id);
    return;
  }
  if (id === 'i-assist') {
    userPinnedCommand.value = false;
    return;
  }
  const cmdIdx = MCP_COMMANDS.findIndex((c) => c.target === id);
  if (cmdIdx >= 0) selectCommand(cmdIdx);
}

function isNodeHighlighted(id: ProjectedLabel['id']): boolean {
  if (id === 'shop-plc' || id === 'shop-gpu' || id === 'shop-conv') {
    if (mode.value === 'standalone') return false;
    return activeCommand.value.shopSources.includes(id);
  }
  if (mode.value === 'standalone') {
    return activeStandaloneId.value === id;
  }
  return id === 'i-assist' || activeCommand.value.target === id;
}

// ─── Three.js Industrial CAD Studio Scene State ──────────────────────────────
let renderer: THREE.WebGLRenderer | null = null;
let scene: THREE.Scene | null = null;
let camera: THREE.PerspectiveCamera | null = null;
let controls: OrbitControls | null = null;
let pmremGenerator: THREE.PMREMGenerator | null = null;
let envRenderTarget: THREE.WebGLRenderTarget | null = null;
let resizeObserver: ResizeObserver | null = null;
let intersectionObserver: IntersectionObserver | null = null;
let rafId: number | null = null;
let isVisible = true;
let sceneDisposed = true;
let componentUnmounted = false;

const INTEGRATED_TARGET = new THREE.Vector3(0, 0.36, 0.55);
const STANDALONE_TARGET = new THREE.Vector3(0, 0.62, -0.15);
let resettingCamera = false;
const targetCamPos = new THREE.Vector3(0, 9.2, 14.8);
const targetLookAt = new THREE.Vector3().copy(INTEGRATED_TARGET);
let activeModeTweens: gsap.core.Tween[] = [];

function killModeTweens(): void {
  activeModeTweens.forEach((tw) => tw.kill());
  activeModeTweens = [];
}

function getActiveCameraTarget(currentMode: ArchitectureMode = mode.value): THREE.Vector3 {
  return currentMode === 'standalone' ? STANDALONE_TARGET : INTEGRATED_TARGET;
}

function computeResponsiveFov(aspect: number): number {
  if (aspect < 0.85) return 44;
  if (aspect < 1.15) return 39;
  if (aspect > 2.05) return 32;
  return 35;
}

function computeResponsiveCameraPos(
  aspect: number,
  width: number,
  currentMode: ArchitectureMode = mode.value,
  angleIdx: number = activeAngleIdx.value,
): THREE.Vector3 {
  const safeAspect = Math.max(0.72, aspect);
  const mobileExtra = width < 640 ? 1.08 : 1;
  const yaw = CAMERA_VIEW_ANGLES[angleIdx]?.yawOffset ?? 0;
  const target = getActiveCameraTarget(currentMode);

  let baseY = 9.2;
  let baseZ = 14.8;
  if (currentMode === 'standalone') {
    const k = Math.max(0.95, 1.66 / safeAspect) * mobileExtra;
    baseY = 6.6 * k;
    baseZ = 17.8 * k;
  } else {
    const k = Math.max(0.95, 1.38 / safeAspect) * mobileExtra;
    baseY = 9.2 * k;
    baseZ = 14.8 * k;
  }

  return new THREE.Vector3(
    target.x + Math.sin(yaw) * baseZ,
    baseY,
    target.z + Math.cos(yaw) * baseZ,
  );
}

function syncOrbitTouchPolicy(): void {
  isTouchDevice.value = isPrimaryTouchDeviceNow();
  if (!controls) return;
  controls.enableRotate = !isTouchDevice.value || is3DInteractEnabled.value;
}

function toggle3DInteract(): void {
  is3DInteractEnabled.value = !is3DInteractEnabled.value;
  syncOrbitTouchPolicy();
}

function cycleCameraAngle(delta: -1 | 1): void {
  activeAngleIdx.value =
    (activeAngleIdx.value + delta + CAMERA_VIEW_ANGLES.length) % CAMERA_VIEW_ANGLES.length;
  if (!camera || !controls || !stageHostRef.value) return;
  killModeTweens();
  const w = Math.max(1, stageHostRef.value.clientWidth);
  const h = Math.max(1, stageHostRef.value.clientHeight);
  targetCamPos.copy(computeResponsiveCameraPos(w / h, w, mode.value, activeAngleIdx.value));
  targetLookAt.copy(getActiveCameraTarget(mode.value));
  resettingCamera = true;
}

function resetCameraView(): void {
  activeAngleIdx.value = 0;
  if (!camera || !controls || !stageHostRef.value) return;
  killModeTweens();
  const w = Math.max(1, stageHostRef.value.clientWidth);
  const h = Math.max(1, stageHostRef.value.clientHeight);
  targetCamPos.copy(computeResponsiveCameraPos(w / h, w, mode.value, 0));
  targetLookAt.copy(getActiveCameraTarget(mode.value));
  resettingCamera = true;
}

// Animated references
interface LocalLoopRig {
  group: THREE.Group;
  ringMat: THREE.MeshStandardMaterial;
  coreMat: THREE.MeshStandardMaterial;
  haloMesh: THREE.Mesh;
  pulses: Array<{ mesh: THREE.Group; dir: 1 | -1; railX: number; phaseOffset: number }>;
}

interface StationRig {
  key: AllNodeKey;
  accentHex: number;
  group: THREE.Group;
  integratedPos: THREE.Vector3;
  integratedRotY: number;
  standalonePos: THREE.Vector3;
  plinthRingMat: THREE.MeshStandardMaterial;
  labelAnchorOffset: THREE.Vector3;
  localLoop: LocalLoopRig;
}

interface ConduitRig {
  target: StationKey;
  accentHex: number;
  curve: THREE.CatmullRomCurve3;
  channelMat: THREE.MeshStandardMaterial;
  glowMat: THREE.MeshStandardMaterial;
  pulses: THREE.Group[];
}

interface ShopConduitRig {
  source: ShopKey;
  accentHex: number;
  curve: THREE.CatmullRomCurve3;
  channelMat: THREE.MeshStandardMaterial;
  glowMat: THREE.MeshStandardMaterial;
  pulses: THREE.Group[];
}

const stationRigs: StationRig[] = [];
const conduitRigs: ConduitRig[] = [];
const shopConduitRigs: ShopConduitRig[] = [];
const shopAnchors = new Map<ShopKey, THREE.Object3D>();
let mcpConduitsGroup: THREE.Group | null = null;
let shopBusGroup: THREE.Group | null = null;
let shopFloorStripGroup: THREE.Group | null = null;
let assistCoreRing: THREE.Mesh | null = null;
let assistHaloRing: THREE.Mesh | null = null;
let assistLogoMesh: THREE.Mesh | null = null;
let assistCornerMat: THREE.MeshStandardMaterial | null = null;
let tipsTrendCtx: CanvasRenderingContext2D | null = null;
let tipsTrendTex: THREE.CanvasTexture | null = null;
let tipsHmiCtx: CanvasRenderingContext2D | null = null;
let tipsHmiTex: THREE.CanvasTexture | null = null;
let tipsOkLampMat: THREE.MeshStandardMaterial | null = null;
let visionParts: THREE.Mesh[] = [];
let visionScannerMat: THREE.MeshBasicMaterial | null = null;
let visionLaserPlane: THREE.Mesh | null = null;
let robotBaseJoint: THREE.Group | null = null;
let robotShoulderJoint: THREE.Group | null = null;
let robotElbowJoint: THREE.Group | null = null;
let robotJawL: THREE.Mesh | null = null;
let robotJawR: THREE.Mesh | null = null;
let robotConveyorBoxes: THREE.Mesh[] = [];
let shopConveyorBlocks: THREE.Mesh[] = [];
let plcLedMats: THREE.MeshStandardMaterial[] = [];
let gpuBarMat: THREE.MeshStandardMaterial | null = null;
let xrHeadsetGroup: THREE.Group | null = null;
let xrHoloScanRing: THREE.Mesh | null = null;
let xrHoloCrane: THREE.Mesh | null = null;
let xrHoloMats: THREE.MeshStandardMaterial[] = [];

function drawTipsTrendCanvas(ctx: CanvasRenderingContext2D, phase = 0): void {
  ctx.fillStyle = '#071527';
  ctx.fillRect(0, 0, 512, 320);

  // Top Taikisha Blue Header
  ctx.fillStyle = '#1D5FA0';
  ctx.fillRect(0, 0, 512, 42);
  ctx.fillStyle = '#FFFFFF';
  ctx.font = 'bold 18px sans-serif';
  ctx.fillText('i-TIPS · Live Telemetry', 18, 27);
  ctx.fillStyle = '#22C55E';
  ctx.beginPath();
  ctx.arc(482, 21, 7, 0, Math.PI * 2);
  ctx.fill();

  // Crisp Luminous Trend Panel
  ctx.fillStyle = '#0C213D';
  ctx.strokeStyle = '#38BDF8';
  ctx.lineWidth = 2;
  ctx.fillRect(16, 56, 308, 246);
  ctx.strokeRect(16, 56, 308, 246);

  // Subtle Gridlines
  ctx.strokeStyle = 'rgba(56, 189, 248, 0.16)';
  ctx.lineWidth = 1;
  for (let gy = 96; gy <= 260; gy += 40) {
    ctx.beginPath();
    ctx.moveTo(26, gy);
    ctx.lineTo(314, gy);
    ctx.stroke();
  }

  // Animated Bright Blue & Emerald Live Curves
  ctx.strokeStyle = '#38BDF8';
  ctx.lineWidth = 4;
  ctx.beginPath();
  for (let x = 0; x <= 276; x += 12) {
    const y = 165 + Math.sin(x * 0.042 + phase * 1.9) * 32 - x * 0.08;
    if (x === 0) ctx.moveTo(30 + x, y);
    else ctx.lineTo(30 + x, y);
  }
  ctx.stroke();

  ctx.strokeStyle = '#22C55E';
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  for (let x = 0; x <= 276; x += 12) {
    const y = 228 + Math.cos(x * 0.036 - phase * 1.45) * 22;
    if (x === 0) ctx.moveTo(30 + x, y);
    else ctx.lineTo(30 + x, y);
  }
  ctx.stroke();

  // Pulsing Mini Bar Spectrum along bottom of Trend Panel
  for (let b = 0; b < 9; b++) {
    const h = 18 + Math.round((Math.sin(phase * 2.6 + b * 0.75) * 0.5 + 0.5) * 34);
    ctx.fillStyle = b % 2 === 0 ? '#22C55E' : '#38BDF8';
    ctx.fillRect(34 + b * 30, 294 - h, 18, h);
  }

  // Bright Glowing Green & Blue KPI Tiles
  const oeeVal = (93.8 + Math.sin(phase * 1.1) * 0.8).toFixed(1);
  ctx.fillStyle = '#16A34A';
  ctx.fillRect(338, 56, 158, 114);
  ctx.fillStyle = '#DCFCE7';
  ctx.font = 'bold 14px sans-serif';
  ctx.fillText('LINE OEE', 354, 84);
  ctx.fillStyle = '#FFFFFF';
  ctx.font = 'bold 38px sans-serif';
  ctx.fillText(`${oeeVal}%`, 352, 142);

  const kwVal = Math.round(86 + Math.cos(phase * 1.3) * 4);
  ctx.fillStyle = '#2678C5';
  ctx.fillRect(338, 188, 158, 114);
  ctx.fillStyle = '#DBEAFE';
  ctx.font = 'bold 14px sans-serif';
  ctx.fillText('EMS LOAD', 354, 216);
  ctx.fillStyle = '#FFFFFF';
  ctx.font = 'bold 38px sans-serif';
  ctx.fillText(`${kwVal}%`, 354, 274);
}

function drawTipsHmiCanvas(ctx: CanvasRenderingContext2D, phase = 0): void {
  ctx.fillStyle = '#09182D';
  ctx.fillRect(0, 0, 512, 320);

  // Header
  ctx.fillStyle = '#2678C5';
  ctx.fillRect(0, 0, 512, 42);
  ctx.fillStyle = '#FFFFFF';
  ctx.font = 'bold 18px sans-serif';
  ctx.fillText('i-TIPS · SCADA Process HMI', 18, 27);
  ctx.fillStyle = '#4ADE80';
  ctx.beginPath();
  ctx.arc(482, 21, 7, 0, Math.PI * 2);
  ctx.fill();

  // Process Pipe Flow with animated luminous pulses
  ctx.strokeStyle = '#38BDF8';
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.moveTo(80, 156);
  ctx.lineTo(432, 156);
  ctx.stroke();

  const flowX = 88 + ((phase * 95) % 330);
  ctx.fillStyle = '#4ADE80';
  ctx.beginPath();
  ctx.arc(flowX, 156, 8, 0, Math.PI * 2);
  ctx.fill();

  const tempBooth = (24.4 + Math.sin(phase * 1.2) * 0.3).toFixed(1);
  const tempOven = (183.8 + Math.cos(phase * 0.9) * 0.6).toFixed(1);
  const boxes = [
    { x: 26, w: 138, title: 'AHU-01', pv: `${tempBooth}°C`, color: '#22C55E', fill: 0.74 + Math.sin(phase) * 0.08 },
    { x: 186, w: 140, title: 'BOOTH A1', pv: '0.44 m/s', color: '#38BDF8', fill: 0.82 + Math.cos(phase * 1.3) * 0.06 },
    { x: 348, w: 138, title: 'OVEN Z2', pv: `${tempOven}°C`, color: '#10B981', fill: 0.68 + Math.sin(phase * 1.5) * 0.1 },
  ];
  boxes.forEach((b) => {
    ctx.fillStyle = '#0F2744';
    ctx.strokeStyle = b.color;
    ctx.lineWidth = 3;
    ctx.fillRect(b.x, 76, b.w, 214);
    ctx.strokeRect(b.x, 76, b.w, 214);

    ctx.fillStyle = '#E2E8F0';
    ctx.font = 'bold 16px monospace';
    ctx.fillText(b.title, b.x + 12, 108);

    // Status LED
    ctx.fillStyle = b.color;
    ctx.beginPath();
    ctx.arc(b.x + b.w - 18, 102, 7, 0, Math.PI * 2);
    ctx.fill();

    // Digital readout
    ctx.fillStyle = '#06101E';
    ctx.fillRect(b.x + 10, 128, b.w - 20, 48);
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 19px monospace';
    ctx.fillText(b.pv, b.x + 18, 160);

    // Live vertical level bar
    ctx.fillStyle = '#1E3A5F';
    ctx.fillRect(b.x + 14, 194, b.w - 28, 76);
    const barW = Math.round((b.w - 28) * Math.max(0.2, Math.min(0.96, b.fill)));
    ctx.fillStyle = b.color;
    ctx.fillRect(b.x + 14, 194, barW, 76);
  });
}

function createTipsScreenTexture(variant: 'trend' | 'hmi'): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 1024;
  canvas.height = 640;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.setTransform(2, 0, 0, 2, 0, 0);
    if (variant === 'trend') {
      tipsTrendCtx = ctx;
      drawTipsTrendCanvas(ctx, 0);
    } else {
      tipsHmiCtx = ctx;
      drawTipsHmiCanvas(ctx, 0);
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = getMaxTextureAnisotropy(renderer);
  if (variant === 'trend') tipsTrendTex = tex;
  else tipsHmiTex = tex;
  return tex;
}

function createAssistLogoPlateTexture(img?: HTMLImageElement): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 1024;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    // Rich dark charcoal anodized top plate so white & teal i-Assist logo is 100% crisp and visible
    const bgGrad = ctx.createLinearGradient(0, 0, 1024, 512);
    bgGrad.addColorStop(0, '#0F172A');
    bgGrad.addColorStop(0.5, '#132038');
    bgGrad.addColorStop(1, '#0B1324');
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, 1024, 512);

    // Glowing emerald/teal machined frame border
    ctx.strokeStyle = '#0D9488';
    ctx.lineWidth = 10;
    ctx.strokeRect(18, 18, 988, 476);

    ctx.strokeStyle = 'rgba(45, 212, 191, 0.35)';
    ctx.lineWidth = 3;
    ctx.strokeRect(34, 34, 956, 444);

    if (img && img.complete && img.naturalWidth > 0) {
      const maxW = 840;
      const maxH = 260;
      const ratio = Math.min(maxW / img.naturalWidth, maxH / img.naturalHeight);
      const dw = img.naturalWidth * ratio;
      const dh = img.naturalHeight * ratio;
      ctx.drawImage(img, (1024 - dw) / 2, 62 + (maxH - dh) / 2, dw, dh);
    } else {
      ctx.textAlign = 'center';
      ctx.font = 'bold 104px sans-serif';
      ctx.fillStyle = '#2DD4BF';
      ctx.fillText('i-', 320, 224);
      ctx.fillStyle = '#FFFFFF';
      ctx.fillText('Assist', 555, 224);
      ctx.fillStyle = '#CBD5E1';
      ctx.font = '600 28px sans-serif';
      ctx.fillText('ON-PREMISE INDUSTRIAL AI', 512, 286);
    }

    // Luminous Teal MCP Host Status Strip
    ctx.fillStyle = '#0D9488';
    ctx.fillRect(212, 386, 600, 58);
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 26px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('LOCAL MCP HOST · AIR-GAPPED', 512, 424);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = getMaxTextureAnisotropy(renderer);
  return tex;
}

function disposeObjectTree(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (mesh.geometry) mesh.geometry.dispose();
    const mat = mesh.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        const std = m as THREE.MeshStandardMaterial;
        std.map?.dispose();
        m.dispose();
      });
    } else if (mat) {
      const std = mat as THREE.MeshStandardMaterial;
      std.map?.dispose();
      mat.dispose();
    }
  });
}

function createStationPlinth(
  radiusX: number,
  radiusZ: number,
  accentHex = 0x2678c5,
): { base: THREE.Group; ringMat: THREE.MeshStandardMaterial } {
  const base = new THREE.Group();

  // Subtle dark-slate recessed shadow reveal beneath the aluminum pedestal
  const footGeo = new THREE.BoxGeometry(radiusX * 2 - 0.08, 0.024, radiusZ * 2 - 0.08);
  const footMat = new THREE.MeshStandardMaterial({
    color: 0x475569,
    roughness: 0.48,
    metalness: 0.42,
  });
  const foot = new THREE.Mesh(footGeo, footMat);
  foot.position.y = 0.012;
  foot.receiveShadow = true;
  base.add(foot);

  // Sleek low-profile brushed cool-slate / aluminum architectural slab (#CBD5E1)
  const slabGeo = new THREE.BoxGeometry(radiusX * 2, 0.092, radiusZ * 2);
  const slabMat = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1,
    roughness: 0.36,
    metalness: 0.48,
  });
  const slab = new THREE.Mesh(slabGeo, slabMat);
  slab.position.y = 0.068;
  slab.receiveShadow = true;
  slab.castShadow = true;
  base.add(slab);

  // Precision machined slate bevel trim collar (#475569)
  const trimRailGeo = new THREE.BoxGeometry(radiusX * 2 - 0.04, 0.022, radiusZ * 2 - 0.04);
  const trimRail = new THREE.Mesh(trimRailGeo, footMat);
  trimRail.position.y = 0.124;
  trimRail.receiveShadow = true;
  base.add(trimRail);

  // Clean light cool-silver machined top deck (#E2E8F0)
  const deckGeo = new THREE.BoxGeometry(radiusX * 2 - 0.14, 0.024, radiusZ * 2 - 0.14);
  const deckMat = new THREE.MeshStandardMaterial({
    color: 0xe2e8f0,
    roughness: 0.42,
    metalness: 0.24,
  });
  const deck = new THREE.Mesh(deckGeo, deckMat);
  deck.position.y = 0.146;
  deck.receiveShadow = true;
  base.add(deck);

  // Subtle pillar-colored edge indicator strip integrated cleanly into the base reveal
  const indicatorGeo = new THREE.BoxGeometry(radiusX * 2 + 0.035, 0.028, radiusZ * 2 + 0.035);
  const ringMat = new THREE.MeshStandardMaterial({
    color: accentHex,
    emissive: accentHex,
    emissiveIntensity: 0.45,
    roughness: 0.26,
    metalness: 0.3,
  });
  const indicator = new THREE.Mesh(indicatorGeo, ringMat);
  indicator.position.y = 0.042;
  indicator.receiveShadow = true;
  base.add(indicator);

  return { base, ringMat };
}

function createLocalLoopIndicator(accentHex: number, pos: THREE.Vector3): LocalLoopRig {
  const group = new THREE.Group();
  group.position.set(pos.x, 0, pos.z);
  group.scale.set(1, 0.01, 1);
  group.visible = false;

  // Dedicated per-lane isolated floor boundary plate so Standalone Mode shows 5 clear independent islands
  const laneTile = new THREE.Mesh(
    new THREE.BoxGeometry(2.38, 0.02, 2.65),
    new THREE.MeshStandardMaterial({
      color: 0xf8fafc,
      roughness: 0.72,
      metalness: 0.08,
    }),
  );
  laneTile.position.y = 0.01;
  laneTile.receiveShadow = true;
  group.add(laneTile);

  const laneAccentBar = new THREE.Mesh(
    new THREE.BoxGeometry(2.38, 0.026, 0.075),
    new THREE.MeshStandardMaterial({
      color: accentHex,
      emissive: accentHex,
      emissiveIntensity: 0.55,
      roughness: 0.28,
    }),
  );
  laneAccentBar.position.set(0, 0.018, 1.3);
  group.add(laneAccentBar);

  // Machined brushed-aluminum local-node floor anchor disc
  const padMat = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1,
    roughness: 0.38,
    metalness: 0.48,
  });
  const pad = new THREE.Mesh(new THREE.CylinderGeometry(0.56, 0.64, 0.045, 32), padMat);
  pad.position.y = 0.032;
  pad.receiveShadow = true;
  pad.castShadow = true;
  group.add(pad);

  // Luminous pillar-colored base ring indicating autonomous local loop
  const ringMat = new THREE.MeshStandardMaterial({
    color: accentHex,
    emissive: accentHex,
    emissiveIntensity: 1.15,
    roughness: 0.22,
    metalness: 0.25,
  });
  const baseRing = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.026, 12, 40), ringMat);
  baseRing.rotation.x = Math.PI / 2;
  baseRing.position.y = 0.05;
  group.add(baseRing);

  // Subtle pulsing outer floor halo
  const haloMesh = new THREE.Mesh(
    new THREE.RingGeometry(0.62, 0.72, 40),
    new THREE.MeshBasicMaterial({
      color: accentHex,
      transparent: true,
      opacity: 0.42,
      side: THREE.DoubleSide,
    }),
  );
  haloMesh.rotation.x = -Math.PI / 2;
  haloMesh.position.y = 0.012;
  group.add(haloMesh);

  // Vertical translucent local-loop telemetry core connecting station directly to its own local floor node
  const coreMat = new THREE.MeshStandardMaterial({
    color: accentHex,
    emissive: accentHex,
    emissiveIntensity: 0.95,
    roughness: 0.2,
    transparent: true,
    opacity: 0.45,
  });
  const coreCol = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.14, 0.56, 20), coreMat);
  coreCol.position.y = 0.3;
  group.add(coreCol);

  // Twin vertical optical loop rails + bidirectional looping packets
  const railMat = new THREE.MeshStandardMaterial({
    color: 0x475569,
    roughness: 0.34,
    metalness: 0.55,
  });
  for (const rx of [-0.26, 0.26]) {
    const rail = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.54, 10), railMat);
    rail.position.set(rx, 0.29, 0);
    group.add(rail);
  }

  const pulses: LocalLoopRig['pulses'] = [];
  const specs: Array<{ dir: 1 | -1; railX: number; phaseOffset: number }> = [
    { dir: 1, railX: -0.26, phaseOffset: 0 },
    { dir: 1, railX: -0.26, phaseOffset: 0.5 },
    { dir: -1, railX: 0.26, phaseOffset: 0.25 },
    { dir: -1, railX: 0.26, phaseOffset: 0.75 },
  ];
  specs.forEach((sp) => {
    const mesh = createOpticalPacketMesh(accentHex);
    mesh.scale.setScalar(0.74);
    mesh.visible = true;
    mesh.position.set(sp.railX, 0.28, 0);
    group.add(mesh);
    pulses.push({ mesh, ...sp });
  });

  return { group, ringMat, coreMat, haloMesh, pulses };
}

function createOpticalPacketMesh(accentHex: number): THREE.Group {
  const packet = new THREE.Group();
  const core = new THREE.Mesh(
    new THREE.SphereGeometry(0.075, 14, 14),
    new THREE.MeshBasicMaterial({ color: 0xffffff }),
  );
  const halo = new THREE.Mesh(
    new THREE.SphereGeometry(0.135, 14, 14),
    new THREE.MeshBasicMaterial({
      color: accentHex,
      transparent: true,
      opacity: 0.72,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }),
  );
  packet.add(halo, core);
  packet.visible = false;
  return packet;
}

function buildEcosystemScene(targetScene: THREE.Scene): void {
  stationRigs.length = 0;
  conduitRigs.length = 0;
  shopConduitRigs.length = 0;
  mcpConduitsGroup = null;
  shopBusGroup = null;
  shopFloorStripGroup = null;
  assistCornerMat = null;
  visionParts = [];
  robotConveyorBoxes = [];
  shopConveyorBlocks = [];
  plcLedMats = [];
  xrHoloMats = [];
  shopAnchors.clear();

  // Rich Architectural Contrast Palette (dark charcoal bases + vibrant distinct pillar materials)
  const brushedAlum = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1,
    roughness: 0.34,
    metalness: 0.65,
  });
  const darkCharcoal = new THREE.MeshStandardMaterial({
    color: 0x0f172a,
    roughness: 0.38,
    metalness: 0.34,
  });
  const darkSlate = new THREE.MeshStandardMaterial({
    color: 0x1e293b,
    roughness: 0.42,
    metalness: 0.36,
  });
  const midSlate = new THREE.MeshStandardMaterial({
    color: 0x334155,
    roughness: 0.48,
    metalness: 0.3,
  });
  const crispWhite = new THREE.MeshStandardMaterial({
    color: 0xf8fafc,
    roughness: 0.32,
    metalness: 0.1,
  });
  const taikishaBlue = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    emissive: 0x1d4ed8,
    emissiveIntensity: 0.14,
    roughness: 0.28,
    metalness: 0.34,
  });
  const emeraldTeal = new THREE.MeshStandardMaterial({
    color: 0x0d9488,
    emissive: 0x0d9488,
    emissiveIntensity: 0.55,
    roughness: 0.26,
    metalness: 0.3,
  });
  assistCornerMat = emeraldTeal;
  const royalIndigo = new THREE.MeshStandardMaterial({
    color: 0x4f46e5,
    emissive: 0x4338ca,
    emissiveIntensity: 0.22,
    roughness: 0.28,
    metalness: 0.36,
  });
  const industrialAmber = new THREE.MeshStandardMaterial({
    color: 0xf59e0b,
    emissive: 0xd97706,
    emissiveIntensity: 0.16,
    roughness: 0.3,
    metalness: 0.35,
  });
  const xrCyan = new THREE.MeshStandardMaterial({
    color: 0x0284c7,
    emissive: 0x0284c7,
    emissiveIntensity: 0.42,
    roughness: 0.24,
    metalness: 0.3,
  });
  const beltMat = new THREE.MeshStandardMaterial({
    color: 0x1e293b,
    roughness: 0.78,
    metalness: 0.18,
  });
  const darkSteelConv = new THREE.MeshStandardMaterial({
    color: 0x293548,
    roughness: 0.42,
    metalness: 0.58,
  });
  const greenLed = new THREE.MeshStandardMaterial({
    color: 0x22c55e,
    emissive: 0x22c55e,
    emissiveIntensity: 0.95,
    roughness: 0.25,
  });

  // ─── Clean Light-Studio Floor (#EEF3F9) + Subtle Architectural Grid ───
  const floorGeo = new THREE.PlaneGeometry(64, 64);
  const floorMat = new THREE.MeshStandardMaterial({
    color: 0xeef3f9,
    roughness: 0.88,
    metalness: 0.04,
  });
  const floor = new THREE.Mesh(floorGeo, floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  targetScene.add(floor);

  const grid = new THREE.GridHelper(44, 44, 0xcbd5e1, 0xdce4ee);
  grid.position.y = 0.005;
  const gridMat = grid.material as THREE.Material;
  gridMat.transparent = true;
  gridMat.opacity = 0.52;
  targetScene.add(grid);

  // ─── 1. CENTER HUB: i-Assist (MCP Host) — Dark Charcoal #0F172A + Emerald/Teal #0D9488 ───
  const assistGroup = new THREE.Group();
  const assistPlinth = createStationPlinth(1.2, 1.06, PILLAR_HEX['i-assist']);
  assistGroup.add(assistPlinth.base);

  // Deep charcoal anodized Edge-AI Compute Chassis
  const chassis = new THREE.Mesh(new THREE.BoxGeometry(1.58, 0.78, 1.34), darkCharcoal);
  chassis.position.y = 0.56;
  chassis.castShadow = true;
  chassis.receiveShadow = true;
  assistGroup.add(chassis);

  // Anodized graphite & brushed aluminum precision top bezel
  const topBezel = new THREE.Mesh(new THREE.BoxGeometry(1.68, 0.11, 1.44), darkSlate);
  topBezel.position.y = 0.98;
  topBezel.castShadow = true;
  assistGroup.add(topBezel);

  // Precision cooling ribs along sides
  for (let i = -3; i <= 3; i++) {
    const fin = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.52, 1.39), midSlate);
    fin.position.set(i * 0.21, 0.56, 0);
    assistGroup.add(fin);
  }

  // 4 Glowing Emerald/Teal Corner Fiber Pillars
  for (const cx of [-0.79, 0.79]) {
    for (const cz of [-0.67, 0.67]) {
      const pillar = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.72, 0.06), emeraldTeal);
      pillar.position.set(cx, 0.56, cz);
      assistGroup.add(pillar);
    }
  }

  // Breathing Emerald/Teal Core Waist Ring (#0D9488)
  const ringGeo = new THREE.BoxGeometry(1.66, 0.065, 1.42);
  const ringGlowMat = new THREE.MeshStandardMaterial({
    color: 0x14b8a6,
    emissive: 0x0d9488,
    emissiveIntensity: 0.95,
    roughness: 0.2,
  });
  assistCoreRing = new THREE.Mesh(ringGeo, ringGlowMat);
  assistCoreRing.position.y = 0.28;
  assistGroup.add(assistCoreRing);

  // Subtle hovering emerald/teal telemetry halo above the hub
  const haloMat = new THREE.MeshBasicMaterial({
    color: 0x14b8a6,
    transparent: true,
    opacity: 0.45,
    side: THREE.DoubleSide,
  });
  assistHaloRing = new THREE.Mesh(new THREE.RingGeometry(0.92, 0.99, 48), haloMat);
  assistHaloRing.rotation.x = -Math.PI / 2;
  assistHaloRing.position.y = 1.07;
  assistGroup.add(assistHaloRing);

  // Dark Charcoal #0F172A Top Display Plate carrying crisp white/teal i-Assist logo
  const logoTex = createAssistLogoPlateTexture();
  const logoMat = new THREE.MeshStandardMaterial({
    map: logoTex,
    emissive: 0xffffff,
    emissiveMap: logoTex,
    emissiveIntensity: 0.34,
    roughness: 0.24,
    metalness: 0.08,
  });
  assistLogoMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.48, 0.74), logoMat);
  assistLogoMesh.position.set(0, 1.06, 0.02);
  assistLogoMesh.rotation.x = -Math.PI * 0.42;
  assistGroup.add(assistLogoMesh);

  // Load official SVG logo asynchronously onto crisp dark charcoal plate texture
  const currentLogoMesh = assistLogoMesh;
  const svgImg = new Image();
  svgImg.crossOrigin = 'anonymous';
  svgImg.onload = () => {
    if (sceneDisposed || componentUnmounted || !assistLogoMesh || assistLogoMesh !== currentLogoMesh) return;
    const upgradedTex = createAssistLogoPlateTexture(svgImg);
    const mat = assistLogoMesh.material as THREE.MeshStandardMaterial;
    mat.map?.dispose();
    mat.map = upgradedTex;
    mat.emissiveMap = upgradedTex;
    mat.needsUpdate = true;
  };
  svgImg.src = `${import.meta.env.BASE_URL}assets/logos/i-assist-logo.svg`;

  const assistIntPos = new THREE.Vector3(0, 0, -0.25);
  const assistStdPos = new THREE.Vector3(0, 0.62, -0.15);
  assistGroup.position.copy(assistIntPos);
  targetScene.add(assistGroup);
  const assistLoop = createLocalLoopIndicator(PILLAR_HEX['i-assist'], assistStdPos);
  targetScene.add(assistLoop.group);
  stationRigs.push({
    key: 'i-assist',
    accentHex: PILLAR_HEX['i-assist'],
    group: assistGroup,
    integratedPos: assistIntPos,
    integratedRotY: 0,
    standalonePos: assistStdPos,
    plinthRingMat: assistPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0, 1.54, 0),
    localLoop: assistLoop,
  });

  // ─── 2. STATION A (Back-Left): i-TIPS — Taikisha Blue #2678C5 + Glowing Live Dashboards ───
  const tipsGroup = new THREE.Group();
  const tipsPlinth = createStationPlinth(1.2, 0.96, PILLAR_HEX['i-tips']);
  tipsGroup.add(tipsPlinth.base);

  // Dark anodized pedestal + Taikisha Blue structural side cheeks
  const pedestal = new THREE.Mesh(new THREE.BoxGeometry(0.94, 0.72, 0.62), darkSlate);
  pedestal.position.set(0, 0.52, -0.08);
  pedestal.castShadow = true;
  tipsGroup.add(pedestal);

  for (const sx of [-0.49, 0.49]) {
    const cheek = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.72, 0.66), taikishaBlue);
    cheek.position.set(sx, 0.52, -0.08);
    cheek.castShadow = true;
    tipsGroup.add(cheek);
  }

  const deskSlope = new THREE.Mesh(new THREE.BoxGeometry(1.46, 0.1, 0.68), darkCharcoal);
  deskSlope.position.set(0, 0.9, 0.14);
  deskSlope.rotation.x = 0.22;
  deskSlope.castShadow = true;
  tipsGroup.add(deskSlope);

  // Taikisha Blue console front trim bar
  const deskTrim = new THREE.Mesh(new THREE.BoxGeometry(1.48, 0.045, 0.05), taikishaBlue);
  deskTrim.position.set(0, 0.84, 0.47);
  tipsGroup.add(deskTrim);

  // Brushed aluminum keyboard pad on console shelf
  const keyboard = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.03, 0.26), brushedAlum);
  keyboard.position.set(-0.1, 0.97, 0.2);
  keyboard.rotation.x = 0.22;
  tipsGroup.add(keyboard);

  // Live pulsing green run status lamp
  tipsOkLampMat = greenLed.clone();
  const okLamp = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.045, 16), tipsOkLampMat);
  okLamp.position.set(0.46, 0.96, 0.18);
  tipsGroup.add(okLamp);

  // Dual Monitor VESA Mast + Taikisha Blue Cross-Mount
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.08, 0.82, 16), midSlate);
  mast.position.set(0, 1.26, -0.22);
  mast.castShadow = true;
  tipsGroup.add(mast);

  const vesaBar = new THREE.Mesh(new THREE.BoxGeometry(1.16, 0.08, 0.07), taikishaBlue);
  vesaBar.position.set(0, 1.48, -0.2);
  tipsGroup.add(vesaBar);

  // Dual Angled Widescreen Glowing Live Dashboard Displays
  const leftScreenGroup = new THREE.Group();
  leftScreenGroup.position.set(-0.5, 1.5, -0.1);
  leftScreenGroup.rotation.y = 0.16;
  const leftBezel = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.62, 0.06), darkCharcoal);
  leftBezel.castShadow = true;
  leftScreenGroup.add(leftBezel);
  const leftAccent = new THREE.Mesh(new THREE.BoxGeometry(0.98, 0.04, 0.07), taikishaBlue);
  leftAccent.position.y = -0.32;
  leftScreenGroup.add(leftAccent);
  const leftFace = new THREE.Mesh(
    new THREE.PlaneGeometry(0.88, 0.54),
    new THREE.MeshBasicMaterial({ map: createTipsScreenTexture('trend') }),
  );
  leftFace.position.z = 0.034;
  leftScreenGroup.add(leftFace);
  tipsGroup.add(leftScreenGroup);

  const rightScreenGroup = new THREE.Group();
  rightScreenGroup.position.set(0.5, 1.5, -0.1);
  rightScreenGroup.rotation.y = -0.16;
  const rightBezel = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.62, 0.06), darkCharcoal);
  rightBezel.castShadow = true;
  rightScreenGroup.add(rightBezel);
  const rightAccent = new THREE.Mesh(new THREE.BoxGeometry(0.98, 0.04, 0.07), taikishaBlue);
  rightAccent.position.y = -0.32;
  rightScreenGroup.add(rightAccent);
  const rightFace = new THREE.Mesh(
    new THREE.PlaneGeometry(0.88, 0.54),
    new THREE.MeshBasicMaterial({ map: createTipsScreenTexture('hmi') }),
  );
  rightFace.position.z = 0.034;
  rightScreenGroup.add(rightFace);
  tipsGroup.add(rightScreenGroup);

  const tipsIntPos = new THREE.Vector3(-3.85, 0, -2.65);
  const tipsStdPos = new THREE.Vector3(-5.8, 0.62, -0.15);
  tipsGroup.position.copy(tipsIntPos);
  tipsGroup.rotation.y = 0.24;
  targetScene.add(tipsGroup);
  const tipsLoop = createLocalLoopIndicator(PILLAR_HEX['i-tips'], tipsStdPos);
  targetScene.add(tipsLoop.group);
  stationRigs.push({
    key: 'i-tips',
    accentHex: PILLAR_HEX['i-tips'],
    group: tipsGroup,
    integratedPos: tipsIntPos,
    integratedRotY: 0.24,
    standalonePos: tipsStdPos,
    plinthRingMat: tipsPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0, 2.18, -0.1),
    localLoop: tipsLoop,
  });

  // ─── 3. STATION B (Back-Right): i-Vision — Royal Indigo #4F46E5 Camera & Sweeping Frustum ───
  const visionGroup = new THREE.Group();
  const visionPlinth = createStationPlinth(1.24, 0.96, PILLAR_HEX['i-vision']);
  visionGroup.add(visionPlinth.base);

  // Dark steel mini inspection conveyor bed
  const convFrame = new THREE.Mesh(new THREE.BoxGeometry(2.08, 0.24, 0.66), darkSteelConv);
  convFrame.position.set(0, 0.44, 0.05);
  convFrame.castShadow = true;
  visionGroup.add(convFrame);

  const convBelt = new THREE.Mesh(new THREE.BoxGeometry(1.98, 0.05, 0.52), beltMat);
  convBelt.position.set(0, 0.58, 0.05);
  visionGroup.add(convBelt);

  // Indigo conveyor side guide rails
  for (const rz of [-0.25, 0.35]) {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(2.08, 0.045, 0.035), royalIndigo);
    rail.position.set(0, 0.57, rz);
    visionGroup.add(rail);
  }

  for (const lx of [-0.85, 0.85]) {
    for (const lz of [-0.2, 0.26]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.28, 0.08), darkSlate);
      leg.position.set(lx, 0.24, lz);
      visionGroup.add(leg);
    }
  }

  // Extruded Dark Steel + Royal Indigo Overhead Camera Gantry Arch
  for (const gx of [-0.54, 0.54]) {
    const col = new THREE.Mesh(new THREE.BoxGeometry(0.11, 1.38, 0.11), brushedAlum);
    col.position.set(gx, 0.88, -0.3);
    col.castShadow = true;
    visionGroup.add(col);
  }
  const crossBeam = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.13, 0.44), darkSlate);
  crossBeam.position.set(0, 1.56, -0.1);
  crossBeam.castShadow = true;
  visionGroup.add(crossBeam);

  const gantryStripe = new THREE.Mesh(new THREE.BoxGeometry(1.32, 0.05, 0.46), royalIndigo);
  gantryStripe.position.set(0, 1.63, -0.1);
  visionGroup.add(gantryStripe);

  // Royal Indigo #4F46E5 Industrial Machine-Vision Camera Housing + Optical Lens + Glowing Ring Light
  const camBody = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.28, 0.32), royalIndigo);
  camBody.position.set(0, 1.35, 0.05);
  camBody.castShadow = true;
  visionGroup.add(camBody);

  const camLens = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.105, 0.16, 20), darkCharcoal);
  camLens.position.set(0, 1.17, 0.05);
  visionGroup.add(camLens);

  const ringLight = new THREE.Mesh(
    new THREE.TorusGeometry(0.15, 0.028, 12, 24),
    new THREE.MeshStandardMaterial({
      color: 0x818cf8,
      emissive: 0x4f46e5,
      emissiveIntensity: 1.35,
    }),
  );
  ringLight.rotation.x = Math.PI / 2;
  ringLight.position.set(0, 1.08, 0.05);
  visionGroup.add(ringLight);

  // Luminous Indigo Volumetric Scan Frustum + Active Sweeping Laser Plane
  visionScannerMat = new THREE.MeshBasicMaterial({
    color: 0x6366f1,
    transparent: true,
    opacity: 0.24,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const scanCone = new THREE.Mesh(new THREE.ConeGeometry(0.42, 0.54, 4, 1, true), visionScannerMat);
  scanCone.position.set(0, 0.82, 0.05);
  scanCone.rotation.y = Math.PI / 4;
  visionGroup.add(scanCone);

  visionLaserPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(0.04, 0.56),
    new THREE.MeshBasicMaterial({
      color: 0xa5b4fc,
      transparent: true,
      opacity: 0.85,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }),
  );
  visionLaserPlane.position.set(0, 0.82, 0.05);
  visionLaserPlane.rotation.y = Math.PI / 2;
  visionGroup.add(visionLaserPlane);

  // 4 Continuous moving workpieces along inspection belt
  for (let i = 0; i < 4; i++) {
    const part = new THREE.Mesh(
      new THREE.BoxGeometry(0.24, 0.14, 0.24),
      i % 2 === 0 ? crispWhite : royalIndigo,
    );
    part.position.set(-0.78 + i * 0.52, 0.68, 0.05);
    part.castShadow = true;
    visionGroup.add(part);
    visionParts.push(part);
  }

  const visionIntPos = new THREE.Vector3(3.85, 0, -2.65);
  const visionStdPos = new THREE.Vector3(-2.9, 0.62, -0.15);
  visionGroup.position.copy(visionIntPos);
  visionGroup.rotation.y = -0.24;
  targetScene.add(visionGroup);
  const visionLoop = createLocalLoopIndicator(PILLAR_HEX['i-vision'], visionStdPos);
  targetScene.add(visionLoop.group);
  stationRigs.push({
    key: 'i-vision',
    accentHex: PILLAR_HEX['i-vision'],
    group: visionGroup,
    integratedPos: visionIntPos,
    integratedRotY: -0.24,
    standalonePos: visionStdPos,
    plinthRingMat: visionPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0, 2.08, -0.1),
    localLoop: visionLoop,
  });

  // ─── 4. STATION C (Front-Left): Physical AI — Industrial Amber #F59E0B 6-Axis Robot + Dark Steel Conveyor ───
  const physGroup = new THREE.Group();
  const physPlinth = createStationPlinth(1.24, 0.96, PILLAR_HEX['physical-ai']);
  physGroup.add(physPlinth.base);

  // Dark steel precision conveyor track beside robotic cell
  const rConv = new THREE.Mesh(new THREE.BoxGeometry(1.82, 0.2, 0.48), darkSteelConv);
  rConv.position.set(0.12, 0.34, 0.42);
  rConv.castShadow = true;
  physGroup.add(rConv);
  const rBelt = new THREE.Mesh(new THREE.BoxGeometry(1.72, 0.04, 0.36), beltMat);
  rBelt.position.set(0.12, 0.46, 0.42);
  physGroup.add(rBelt);

  // Subtle amber safety trim along front conveyor rail
  const rRail = new THREE.Mesh(new THREE.BoxGeometry(1.82, 0.04, 0.03), industrialAmber);
  rRail.position.set(0.12, 0.42, 0.66);
  physGroup.add(rRail);

  for (let b = 0; b < 2; b++) {
    const box = new THREE.Mesh(
      new THREE.BoxGeometry(0.22, 0.16, 0.22),
      b === 0 ? industrialAmber : brushedAlum,
    );
    box.position.set(-0.35 + b * 0.85, 0.56, 0.42);
    box.castShadow = true;
    physGroup.add(box);
    robotConveyorBoxes.push(box);
  }

  // 6-Axis Industrial Amber/Orange Articulated Robotic Arm
  const rPedestal = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 0.34, 24), darkCharcoal);
  rPedestal.position.set(-0.38, 0.34, -0.24);
  rPedestal.castShadow = true;
  physGroup.add(rPedestal);

  robotBaseJoint = new THREE.Group();
  robotBaseJoint.position.set(-0.38, 0.51, -0.24);
  physGroup.add(robotBaseJoint);

  const turret = new THREE.Mesh(new THREE.CylinderGeometry(0.21, 0.23, 0.24, 20), industrialAmber);
  turret.position.y = 0.12;
  turret.castShadow = true;
  robotBaseJoint.add(turret);

  robotShoulderJoint = new THREE.Group();
  robotShoulderJoint.position.set(0, 0.24, 0);
  robotBaseJoint.add(robotShoulderJoint);

  const shoulderHub = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.3, 16), darkCharcoal);
  shoulderHub.rotation.z = Math.PI / 2;
  robotShoulderJoint.add(shoulderHub);

  const upperArm = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.72, 0.18), industrialAmber);
  upperArm.position.y = 0.36;
  upperArm.castShadow = true;
  robotShoulderJoint.add(upperArm);

  robotElbowJoint = new THREE.Group();
  robotElbowJoint.position.set(0, 0.72, 0);
  robotShoulderJoint.add(robotElbowJoint);

  const elbowHub = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.26, 16), darkCharcoal);
  elbowHub.rotation.z = Math.PI / 2;
  robotElbowJoint.add(elbowHub);

  const forearm = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.13, 0.64), industrialAmber);
  forearm.position.set(0, 0.03, 0.32);
  forearm.castShadow = true;
  robotElbowJoint.add(forearm);

  const wrist = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.065, 0.16, 14), darkCharcoal);
  wrist.position.set(0, -0.05, 0.64);
  robotElbowJoint.add(wrist);

  // Articulated parallel gripper jaws
  robotJawL = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.15, 0.055), brushedAlum);
  robotJawL.position.set(-0.065, -0.16, 0.64);
  robotJawR = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.15, 0.055), brushedAlum);
  robotJawR.position.set(0.065, -0.16, 0.64);
  robotElbowJoint.add(robotJawL, robotJawR);

  const physIntPos = new THREE.Vector3(-3.85, 0, 1.85);
  const physStdPos = new THREE.Vector3(2.9, 0.62, -0.15);
  physGroup.position.copy(physIntPos);
  physGroup.rotation.y = 0.18;
  targetScene.add(physGroup);
  const physLoop = createLocalLoopIndicator(PILLAR_HEX['physical-ai'], physStdPos);
  targetScene.add(physLoop.group);
  stationRigs.push({
    key: 'physical-ai',
    accentHex: PILLAR_HEX['physical-ai'],
    group: physGroup,
    integratedPos: physIntPos,
    integratedRotY: 0.18,
    standalonePos: physStdPos,
    plinthRingMat: physPlinth.ringMat,
    // Anchored cleanly directly above the 6-axis amber robotic cell
    labelAnchorOffset: new THREE.Vector3(-0.18, 1.78, 0.18),
    localLoop: physLoop,
  });

  // ─── 5. STATION D (Front-Right): XR — Crisp White & Cyan #0284C7 Quest Visor + Glowing Holographic Plant ───
  const xrGroup = new THREE.Group();
  const xrPlinth = createStationPlinth(1.24, 0.96, PILLAR_HEX.xr);
  xrGroup.add(xrPlinth.base);

  // Dark holographic emitter pad on left half of plinth
  const miniPad = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.08, 0.94), darkCharcoal);
  miniPad.position.set(-0.46, 0.2, 0.02);
  miniPad.receiveShadow = true;
  xrGroup.add(miniPad);

  const emitterRing = new THREE.Mesh(
    new THREE.RingGeometry(0.36, 0.44, 32),
    new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.75,
      side: THREE.DoubleSide,
    }),
  );
  emitterRing.rotation.x = -Math.PI / 2;
  emitterRing.position.set(-0.46, 0.245, 0.02);
  xrGroup.add(emitterRing);

  // Glowing Blue Holographic Cutaway Plant
  const holoBoothMat = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x0284c7,
    emissiveIntensity: 0.95,
    transparent: true,
    opacity: 0.56,
    roughness: 0.15,
  });
  const holoOvenMat = new THREE.MeshStandardMaterial({
    color: 0x0284c7,
    emissive: 0x0369a1,
    emissiveIntensity: 0.85,
    transparent: true,
    opacity: 0.62,
    roughness: 0.18,
  });
  xrHoloMats.push(holoBoothMat, holoOvenMat);

  const wireLineMat = new THREE.LineBasicMaterial({
    color: 0xbae6fd,
    transparent: true,
    opacity: 0.9,
  });

  const miniBoothGeo = new THREE.BoxGeometry(0.46, 0.44, 0.46);
  const miniBooth = new THREE.Mesh(miniBoothGeo, holoBoothMat);
  miniBooth.position.set(-0.68, 0.46, -0.06);
  miniBooth.add(new THREE.LineSegments(new THREE.EdgesGeometry(miniBoothGeo), wireLineMat));
  xrGroup.add(miniBooth);

  const miniOvenGeo = new THREE.BoxGeometry(0.42, 0.38, 0.42);
  const miniOven = new THREE.Mesh(miniOvenGeo, holoOvenMat);
  miniOven.position.set(-0.18, 0.43, -0.06);
  miniOven.add(new THREE.LineSegments(new THREE.EdgesGeometry(miniOvenGeo), wireLineMat));
  xrGroup.add(miniOven);

  // Animated Holographic Overhead Gantry Crane Beam
  xrHoloCrane = new THREE.Mesh(
    new THREE.BoxGeometry(0.96, 0.07, 0.09),
    new THREE.MeshStandardMaterial({
      color: 0x7dd3fc,
      emissive: 0x38bdf8,
      emissiveIntensity: 1.2,
    }),
  );
  xrHoloCrane.position.set(-0.44, 0.76, 0.12);
  xrGroup.add(xrHoloCrane);

  for (const cx of [-0.88, 0.0]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.52, 0.045), xrCyan);
    leg.position.set(cx, 0.48, 0.18);
    xrGroup.add(leg);
  }

  // Sweeping holographic scan ring vertically traversing the mini cutaway plant
  xrHoloScanRing = new THREE.Mesh(
    new THREE.BoxGeometry(1.02, 0.025, 0.86),
    new THREE.MeshBasicMaterial({
      color: 0x7dd3fc,
      transparent: true,
      opacity: 0.55,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }),
  );
  xrHoloScanRing.position.set(-0.45, 0.48, 0.02);
  xrGroup.add(xrHoloScanRing);

  // Crisp White & Cyan #0284C7 Meta Quest VR Headset on Dark Stand (Right Half of Plinth)
  const standBase = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.28, 0.06, 24), darkCharcoal);
  standBase.position.set(0.56, 0.19, 0.06);
  xrGroup.add(standBase);
  const standStem = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.055, 0.46, 16), midSlate);
  standStem.position.set(0.56, 0.44, 0.06);
  xrGroup.add(standStem);

  xrHeadsetGroup = new THREE.Group();
  xrHeadsetGroup.position.set(0.56, 0.78, 0.06);
  xrHeadsetGroup.rotation.y = -0.38;
  xrGroup.add(xrHeadsetGroup);

  const visorBody = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.34, 0.32), crispWhite);
  visorBody.castShadow = true;
  xrHeadsetGroup.add(visorBody);

  // Luminous Cyan #0284C7 Perimeter Trim Band around Visor
  const visorCyanTrim = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.05, 0.34), xrCyan);
  visorCyanTrim.position.y = -0.14;
  xrHeadsetGroup.add(visorCyanTrim);

  const visorFace = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.28, 0.03), crispWhite);
  visorFace.position.z = 0.16;
  xrHeadsetGroup.add(visorFace);

  for (const px of [-0.18, 0, 0.18]) {
    const pill = new THREE.Mesh(new THREE.BoxGeometry(0.075, 0.145, 0.038), darkCharcoal);
    pill.position.set(px, 0, 0.172);
    xrHeadsetGroup.add(pill);
    const lensRing = new THREE.Mesh(new THREE.BoxGeometry(0.088, 0.025, 0.04), xrCyan);
    lensRing.position.set(px, 0.08, 0.173);
    xrHeadsetGroup.add(lensRing);
  }

  const cushion = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.28, 0.12), darkCharcoal);
  cushion.position.z = -0.18;
  xrHeadsetGroup.add(cushion);

  for (const sx of [-0.34, 0.34]) {
    const strap = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.09, 0.56), crispWhite);
    strap.position.set(sx, 0, -0.2);
    xrHeadsetGroup.add(strap);
  }
  const backStrap = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.1, 0.05), xrCyan);
  backStrap.position.set(0, 0, -0.46);
  xrHeadsetGroup.add(backStrap);

  const xrIntPos = new THREE.Vector3(3.85, 0, 1.85);
  const xrStdPos = new THREE.Vector3(5.8, 0.62, -0.15);
  xrGroup.position.copy(xrIntPos);
  xrGroup.rotation.y = -0.18;
  targetScene.add(xrGroup);
  const xrLoop = createLocalLoopIndicator(PILLAR_HEX.xr, xrStdPos);
  targetScene.add(xrLoop.group);
  stationRigs.push({
    key: 'xr',
    accentHex: PILLAR_HEX.xr,
    group: xrGroup,
    integratedPos: xrIntPos,
    integratedRotY: -0.18,
    standalonePos: xrStdPos,
    plinthRingMat: xrPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0.18, 1.62, 0.16),
    localLoop: xrLoop,
  });

  // ─── 6. SHOP FLOOR STRIP ALONG FRONT EDGE: Sleek Cool-Slate / Brushed-Aluminum Base for PLCs, Edge GPUs, Conveyors ───
  shopFloorStripGroup = new THREE.Group();
  const stripSlabMat = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1,
    roughness: 0.36,
    metalness: 0.48,
  });
  const stripTrimMat = new THREE.MeshStandardMaterial({
    color: 0x475569,
    roughness: 0.45,
    metalness: 0.42,
  });
  const stripDeckMat = new THREE.MeshStandardMaterial({
    color: 0xe2e8f0,
    roughness: 0.42,
    metalness: 0.24,
  });

  const stripPlinth = new THREE.Mesh(
    new THREE.BoxGeometry(9.4, 0.1, 1.06),
    stripSlabMat,
  );
  stripPlinth.position.set(0, 0.055, 4.25);
  stripPlinth.receiveShadow = true;
  stripPlinth.castShadow = true;
  shopFloorStripGroup.add(stripPlinth);

  const stripDeck = new THREE.Mesh(
    new THREE.BoxGeometry(9.22, 0.025, 0.92),
    stripDeckMat,
  );
  stripDeck.position.set(0, 0.118, 4.25);
  stripDeck.receiveShadow = true;
  shopFloorStripGroup.add(stripDeck);

  const stripFrontTrim = new THREE.Mesh(
    new THREE.BoxGeometry(9.44, 0.028, 0.036),
    stripTrimMat,
  );
  stripFrontTrim.position.set(0, 0.095, 4.78);
  shopFloorStripGroup.add(stripFrontTrim);

  // Unit 1: PLCs Rack (Front-Left)
  const plcUnit = new THREE.Group();
  plcUnit.position.set(-3.25, 0.13, 4.25);
  const plcChassis = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.44, 0.52), darkCharcoal);
  plcChassis.position.y = 0.22;
  plcChassis.castShadow = true;
  plcUnit.add(plcChassis);
  for (let m = 0; m < 5; m++) {
    const mod = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.35, 0.06), brushedAlum);
    mod.position.set(-0.42 + m * 0.21, 0.22, 0.26);
    plcUnit.add(mod);
    const ledMat = greenLed.clone();
    plcLedMats.push(ledMat);
    const led = new THREE.Mesh(new THREE.BoxGeometry(0.044, 0.044, 0.03), ledMat);
    led.position.set(-0.42 + m * 0.21, 0.34, 0.29);
    plcUnit.add(led);
  }
  shopFloorStripGroup.add(plcUnit);
  shopAnchors.set('shop-plc', plcUnit);

  // Unit 2: Edge GPUs Appliance (Front-Center)
  const gpuUnit = new THREE.Group();
  gpuUnit.position.set(0, 0.13, 4.25);
  const gpuBox = new THREE.Mesh(new THREE.BoxGeometry(1.26, 0.4, 0.56), midSlate);
  gpuBox.position.y = 0.2;
  gpuBox.castShadow = true;
  gpuUnit.add(gpuBox);
  const gpuFront = new THREE.Mesh(new THREE.BoxGeometry(1.12, 0.26, 0.04), darkCharcoal);
  gpuFront.position.set(0, 0.2, 0.28);
  gpuUnit.add(gpuFront);
  gpuBarMat = new THREE.MeshStandardMaterial({
    color: 0x14b8a6,
    emissive: 0x0d9488,
    emissiveIntensity: 1.1,
  });
  const gpuBar = new THREE.Mesh(new THREE.BoxGeometry(0.78, 0.048, 0.032), gpuBarMat);
  gpuBar.position.set(0, 0.2, 0.302);
  gpuUnit.add(gpuBar);
  shopFloorStripGroup.add(gpuUnit);
  shopAnchors.set('shop-gpu', gpuUnit);

  // Unit 3: Conveyors Drive Module (Front-Right)
  const convUnit = new THREE.Group();
  convUnit.position.set(3.25, 0.13, 4.25);
  const cBed = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.2, 0.54), darkSteelConv);
  cBed.position.y = 0.16;
  cBed.castShadow = true;
  convUnit.add(cBed);
  const cTrack = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.04, 0.38), beltMat);
  cTrack.position.y = 0.27;
  convUnit.add(cTrack);
  for (let cb = 0; cb < 2; cb++) {
    const blk = new THREE.Mesh(
      new THREE.BoxGeometry(0.21, 0.15, 0.21),
      cb === 0 ? industrialAmber : taikishaBlue,
    );
    blk.position.set(-0.3 + cb * 0.6, 0.36, 0);
    blk.castShadow = true;
    convUnit.add(blk);
    shopConveyorBlocks.push(blk);
  }
  shopFloorStripGroup.add(convUnit);
  shopAnchors.set('shop-conv', convUnit);
  targetScene.add(shopFloorStripGroup);

  // Helper: Precision Machined Port Socket Collar (anchors every port-to-port conduit cleanly)
  const addPortSocket = (parent: THREE.Group, pos: THREE.Vector3, accentHex: number): void => {
    const collar = new THREE.Mesh(
      new THREE.CylinderGeometry(0.145, 0.165, 0.09, 18),
      darkSlate,
    );
    collar.position.set(pos.x, pos.y + 0.015, pos.z);
    collar.castShadow = true;
    parent.add(collar);

    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(0.125, 0.022, 10, 24),
      new THREE.MeshStandardMaterial({
        color: accentHex,
        emissive: accentHex,
        emissiveIntensity: 1.05,
        roughness: 0.22,
      }),
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.set(pos.x, pos.y + 0.062, pos.z);
    parent.add(ring);
  };

  // ─── 7. COLOR-CODED SHOP-FLOOR OPTICAL BUS CONDUITS (Port-to-Port: PLCs / Edge GPUs / Conveyors -> Hub) ───
  shopBusGroup = new THREE.Group();
  const shopBusDefs: Array<{ source: ShopKey; accentHex: number; pts: THREE.Vector3[] }> = [
    {
      source: 'shop-plc',
      accentHex: 0x2678c5,
      pts: [
        new THREE.Vector3(-3.25, 0.05, 3.74),
        new THREE.Vector3(-2.65, 0.05, 2.58),
        new THREE.Vector3(-0.78, 0.05, 0.78),
      ],
    },
    {
      source: 'shop-gpu',
      accentHex: 0x0d9488,
      pts: [
        new THREE.Vector3(0, 0.05, 3.74),
        new THREE.Vector3(0, 0.05, 2.26),
        new THREE.Vector3(0, 0.05, 0.84),
      ],
    },
    {
      source: 'shop-conv',
      accentHex: 0xf59e0b,
      pts: [
        new THREE.Vector3(3.25, 0.05, 3.74),
        new THREE.Vector3(2.65, 0.05, 2.58),
        new THREE.Vector3(0.78, 0.05, 0.78),
      ],
    },
  ];

  shopBusDefs.forEach(({ source, accentHex, pts }) => {
    const curve = new THREE.CatmullRomCurve3(pts);
    const channelMat = new THREE.MeshStandardMaterial({
      color: 0x475569,
      roughness: 0.36,
      metalness: 0.55,
      transparent: true,
      opacity: 0.85,
    });
    const shell = new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.072, 10, false), channelMat);
    shell.scale.y = 0.42;
    shopBusGroup?.add(shell);

    const glowMat = new THREE.MeshStandardMaterial({
      color: accentHex,
      emissive: accentHex,
      emissiveIntensity: 0.55,
      roughness: 0.2,
      transparent: true,
      opacity: 0.82,
    });
    const core = new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.036, 10, false), glowMat);
    core.position.y = 0.025;
    shopBusGroup?.add(core);

    if (shopBusGroup) {
      addPortSocket(shopBusGroup, pts[0], accentHex);
      addPortSocket(shopBusGroup, pts[pts.length - 1], accentHex);
    }

    const pulses: THREE.Group[] = [];
    for (let p = 0; p < 4; p++) {
      const pkt = createOpticalPacketMesh(accentHex);
      shopBusGroup?.add(pkt);
      pulses.push(pkt);
    }

    shopConduitRigs.push({
      source,
      accentHex,
      curve,
      channelMat,
      glowMat,
      pulses,
    });
  });
  targetScene.add(shopBusGroup);

  // ─── 8. RICH COLOR-CODED PORT-TO-PORT MCP OPTICAL CONDUITS (Center i-Assist Ports <-> 4 Station Ports) ───
  mcpConduitsGroup = new THREE.Group();
  const conduitDefs: Array<{ target: StationKey; pts: THREE.Vector3[] }> = [
    {
      target: 'i-tips',
      pts: [
        new THREE.Vector3(-1.02, 0.055, -0.92),
        new THREE.Vector3(-2.05, 0.055, -1.78),
        new THREE.Vector3(-2.96, 0.055, -2.18),
      ],
    },
    {
      target: 'i-vision',
      pts: [
        new THREE.Vector3(1.02, 0.055, -0.92),
        new THREE.Vector3(2.05, 0.055, -1.78),
        new THREE.Vector3(2.96, 0.055, -2.18),
      ],
    },
    {
      target: 'physical-ai',
      pts: [
        new THREE.Vector3(-1.04, 0.055, 0.34),
        new THREE.Vector3(-2.12, 0.055, 1.08),
        new THREE.Vector3(-2.96, 0.055, 1.46),
      ],
    },
    {
      target: 'xr',
      pts: [
        new THREE.Vector3(1.04, 0.055, 0.34),
        new THREE.Vector3(2.12, 0.055, 1.08),
        new THREE.Vector3(2.96, 0.055, 1.46),
      ],
    },
  ];

  conduitDefs.forEach(({ target, pts }) => {
    const accentHex = PILLAR_HEX[target];
    const curve = new THREE.CatmullRomCurve3(pts);

    // Machined cool-slate floor channel shell
    const shellGeo = new THREE.TubeGeometry(curve, 40, 0.098, 12, false);
    const channelMat = new THREE.MeshStandardMaterial({
      color: 0x475569,
      roughness: 0.34,
      metalness: 0.56,
      transparent: true,
      opacity: 0.88,
    });
    const shell = new THREE.Mesh(shellGeo, channelMat);
    shell.scale.y = 0.42;
    mcpConduitsGroup?.add(shell);

    // Rich pillar-colored luminous optical filament
    const coreGeo = new THREE.TubeGeometry(curve, 40, 0.046, 12, false);
    const glowMat = new THREE.MeshStandardMaterial({
      color: accentHex,
      emissive: accentHex,
      emissiveIntensity: 0.62,
      roughness: 0.18,
      transparent: true,
      opacity: 0.88,
    });
    const core = new THREE.Mesh(coreGeo, glowMat);
    core.position.y = 0.032;
    mcpConduitsGroup?.add(core);

    if (mcpConduitsGroup) {
      addPortSocket(mcpConduitsGroup, pts[0], accentHex);
      addPortSocket(mcpConduitsGroup, pts[pts.length - 1], accentHex);
    }

    // 6 Luminous Optical Data Packets per Conduit (continuous high-speed stream on active path + ambient pulses)
    const pulses: THREE.Group[] = [];
    for (let p = 0; p < 6; p++) {
      const pkt = createOpticalPacketMesh(accentHex);
      mcpConduitsGroup?.add(pkt);
      pulses.push(pkt);
    }

    conduitRigs.push({
      target,
      accentHex,
      curve,
      channelMat,
      glowMat,
      pulses,
    });
  });
  targetScene.add(mcpConduitsGroup);
}

function applyModeTransition(nextMode: ArchitectureMode, instant = false): void {
  if (!scene || !camera || !controls) return;
  killModeTweens();
  resettingCamera = false;

  const isStandalone = nextMode === 'standalone';
  const reduced = instant || prefersReducedMotionNow();

  // Immediately hide/reveal all MCP hub & shop-floor bus conduits so Standalone Mode has zero inter-station ties
  if (mcpConduitsGroup) {
    mcpConduitsGroup.visible = !isStandalone;
  }
  if (shopBusGroup) {
    shopBusGroup.visible = !isStandalone;
  }

  // Smoothly animate the 5 stations between Radial Integrated Hub and 5-Column Horizontal Standalone Formation
  stationRigs.forEach((rig) => {
    const dest = isStandalone ? rig.standalonePos : rig.integratedPos;
    const destRotY = isStandalone ? 0 : rig.integratedRotY;
    const destScale = isStandalone ? 0.78 : 1;

    if (reduced) {
      rig.group.position.copy(dest);
      rig.group.rotation.y = destRotY;
      rig.group.scale.setScalar(destScale);
      rig.localLoop.group.visible = isStandalone;
      rig.localLoop.group.scale.y = isStandalone ? 1 : 0.01;
    } else {
      activeModeTweens.push(
        gsap.to(rig.group.position, {
          x: dest.x,
          y: dest.y,
          z: dest.z,
          duration: 0.9,
          ease: 'power3.inOut',
        }),
        gsap.to(rig.group.rotation, {
          y: destRotY,
          duration: 0.85,
          ease: 'power3.inOut',
        }),
        gsap.to(rig.group.scale, {
          x: destScale,
          y: destScale,
          z: destScale,
          duration: 0.85,
          ease: 'power3.inOut',
        }),
      );

      if (isStandalone) {
        rig.localLoop.group.visible = true;
        activeModeTweens.push(
          gsap.to(rig.localLoop.group.scale, {
            y: 1,
            duration: 0.78,
            delay: 0.14,
            ease: 'power3.out',
          }),
        );
      } else {
        activeModeTweens.push(
          gsap.to(rig.localLoop.group.scale, {
            y: 0.01,
            duration: 0.42,
            ease: 'power2.in',
            onComplete: () => {
              if (mode.value === 'integrated') {
                rig.localLoop.group.visible = false;
              }
            },
          }),
        );
      }
    }
  });

  // Tuck away shared front shop-floor bus strip in Standalone Mode so the 5 independent local loops stand unobstructed
  if (shopFloorStripGroup) {
    if (reduced) {
      shopFloorStripGroup.visible = !isStandalone;
      shopFloorStripGroup.position.y = isStandalone ? -0.65 : 0;
    } else if (isStandalone) {
      activeModeTweens.push(
        gsap.to(shopFloorStripGroup.position, {
          y: -0.65,
          duration: 0.45,
          ease: 'power2.in',
          onComplete: () => {
            if (mode.value === 'standalone' && shopFloorStripGroup) {
              shopFloorStripGroup.visible = false;
            }
          },
        }),
      );
    } else {
      shopFloorStripGroup.visible = true;
      activeModeTweens.push(
        gsap.to(shopFloorStripGroup.position, {
          y: 0,
          duration: 0.72,
          delay: 0.1,
          ease: 'power3.out',
        }),
      );
    }
  }

  // Smoothly re-frame camera & target for full side-to-side breathing room in both layouts
  const host = stageHostRef.value;
  if (host) {
    const w = Math.max(1, host.clientWidth);
    const h = Math.max(1, host.clientHeight);
    const nextCam = computeResponsiveCameraPos(w / h, w, nextMode);
    const nextTarget = getActiveCameraTarget(nextMode);
    targetCamPos.copy(nextCam);
    targetLookAt.copy(nextTarget);

    if (reduced) {
      camera.position.copy(nextCam);
      controls.target.copy(nextTarget);
      controls.update();
    } else {
      activeModeTweens.push(
        gsap.to(camera.position, {
          x: nextCam.x,
          y: nextCam.y,
          z: nextCam.z,
          duration: 0.9,
          ease: 'power3.inOut',
        }),
        gsap.to(controls.target, {
          x: nextTarget.x,
          y: nextTarget.y,
          z: nextTarget.z,
          duration: 0.9,
          ease: 'power3.inOut',
        }),
      );
    }
  }
}

function unmountThreeScene(): void {
  sceneDisposed = true;
  killModeTweens();
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  resizeObserver?.disconnect();
  resizeObserver = null;
  controls?.dispose();
  controls = null;
  envRenderTarget?.dispose();
  envRenderTarget = null;
  pmremGenerator?.dispose();
  pmremGenerator = null;
  tipsTrendTex = null;
  tipsTrendCtx = null;
  tipsHmiTex = null;
  tipsHmiCtx = null;
  if (scene) disposeObjectTree(scene);
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  renderer = null;
  scene = null;
  camera = null;
  mcpConduitsGroup = null;
  shopBusGroup = null;
  shopFloorStripGroup = null;
  assistCoreRing = null;
  assistHaloRing = null;
  assistLogoMesh = null;
  assistCornerMat = null;
  tipsOkLampMat = null;
  visionScannerMat = null;
  visionLaserPlane = null;
  robotBaseJoint = null;
  robotShoulderJoint = null;
  robotElbowJoint = null;
  robotJawL = null;
  robotJawR = null;
  gpuBarMat = null;
  xrHeadsetGroup = null;
  xrHoloScanRing = null;
  xrHoloCrane = null;
  stationRigs.length = 0;
  conduitRigs.length = 0;
  shopConduitRigs.length = 0;
  visionParts.length = 0;
  robotConveyorBoxes.length = 0;
  shopConveyorBlocks.length = 0;
  plcLedMats.length = 0;
  xrHoloMats.length = 0;
  shopAnchors.clear();
  activePathwayBadge.visible = false;
}

function initThreeScene(): void {
  if (componentUnmounted || renderer) return;
  const host = stageHostRef.value;
  const mount = canvasMountRef.value;
  if (!host || !mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    sceneDisposed = false;
    const width = Math.max(1, Math.floor(host.clientWidth || 720));
    const height = Math.max(1, Math.floor(host.clientHeight || 520));

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0xeef3f9);
    scene.fog = new THREE.Fog(0xeef3f9, 28, 56);

    camera = new THREE.PerspectiveCamera(computeResponsiveFov(width / height), width / height, 0.1, 120);
    camera.position.copy(computeResponsiveCameraPos(width / height, width, mode.value));
    camera.lookAt(getActiveCameraTarget(mode.value));

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: false,
      powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(getRecommendedPixelRatio());
    renderer.setSize(width, height, false);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.04;

    pmremGenerator = new THREE.PMREMGenerator(renderer);
    envRenderTarget = pmremGenerator.fromScene(new RoomEnvironment(), 0.04);
    scene.environment = envRenderTarget.texture;

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    // Architectural studio lighting tuned for strong depth, soft shadows & vivid pillar colors
    scene.add(new THREE.HemisphereLight(0xf8fafc, 0x94a3b8, 1.05));
    scene.add(new THREE.AmbientLight(0xffffff, 0.28));

    const keyLight = new THREE.DirectionalLight(0xffffff, 1.48);
    keyLight.position.set(8.5, 14.5, 9.2);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.near = 2;
    keyLight.shadow.camera.far = 42;
    keyLight.shadow.camera.left = -12.5;
    keyLight.shadow.camera.right = 12.5;
    keyLight.shadow.camera.top = 11.5;
    keyLight.shadow.camera.bottom = -11.5;
    keyLight.shadow.bias = -0.0004;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xbae6fd, 0.62);
    fillLight.position.set(-9.0, 7.5, -6.5);
    scene.add(fillLight);

    buildEcosystemScene(scene);

    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enableZoom = false;
    controls.enablePan = false;
    controls.minPolarAngle = 0.42;
    controls.maxPolarAngle = 1.08;
    controls.minAzimuthAngle = -0.6;
    controls.maxAzimuthAngle = 0.6;
    controls.target.copy(getActiveCameraTarget(mode.value));
    syncOrbitTouchPolicy();
    controls.update();

    applyModeTransition(mode.value, true);

    controls.addEventListener('start', () => {
      resettingCamera = false;
      killModeTweens();
    });

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !camera || !renderer || !scene || sceneDisposed) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      syncOrbitTouchPolicy();
      camera.fov = computeResponsiveFov(w / h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setPixelRatio(getRecommendedPixelRatio());
      renderer.setSize(w, h, false);
      if (!resettingCamera && activeModeTweens.length === 0) {
        camera.position.copy(computeResponsiveCameraPos(w / h, w, mode.value));
        controls?.target.copy(getActiveCameraTarget(mode.value));
      }
      renderer.render(scene, camera);
    });
    resizeObserver.observe(host);

    const clock = new THREE.Clock();
    const reduced = prefersReducedMotionNow();
    const projVec = new THREE.Vector3();
    let autoCycleAccum = 0;
    let tipsCanvasAccum = 0;

    const animate = () => {
      if (sceneDisposed) return;
      rafId = window.requestAnimationFrame(animate);
      if (!isVisible || !renderer || !scene || !camera || !controls) return;

      const dt = Math.min(0.05, clock.getDelta());
      const elapsed = clock.getElapsedTime();

      // Gentle auto-cycle across the 4 real-world MCP commands in Integrated Mode until user clicks one
      if (!reduced && mode.value === 'integrated' && !userPinnedCommand.value) {
        autoCycleAccum += dt;
        if (autoCycleAccum >= 4.5) {
          autoCycleAccum = 0;
          activeCommandIndex.value = (activeCommandIndex.value + 1) % MCP_COMMANDS.length;
        }
      }

      const isStandalone = mode.value === 'standalone';
      const activeTarget = activeCommand.value.target;
      const activeShopSources = activeCommand.value.shopSources;

      // Update pillar-colored edge indicators & Standalone vertical local-loop animations
      stationRigs.forEach((rig, rigIdx) => {
        const highlighted = isStandalone
          ? activeStandaloneId.value === rig.key
          : rig.key === 'i-assist' || rig.key === activeTarget;

        const targetEmissive = highlighted ? 1.35 + Math.sin(elapsed * 4.2) * 0.25 : 0.38;
        rig.plinthRingMat.emissiveIntensity +=
          (targetEmissive - rig.plinthRingMat.emissiveIntensity) * Math.min(1, dt * 7);
        rig.plinthRingMat.color.setHex(rig.accentHex);

        // Animate the 5 independent vertical local-loop indicators beneath each station in Standalone Mode
        if (isStandalone && rig.localLoop.group.visible) {
          const boost = highlighted ? 1.55 : 0.85;
          rig.localLoop.ringMat.emissiveIntensity =
            boost + Math.sin(elapsed * 4.0 + rigIdx * 0.9) * 0.28;
          rig.localLoop.coreMat.emissiveIntensity =
            (highlighted ? 1.25 : 0.72) + Math.sin(elapsed * 3.4 + rigIdx) * 0.2;
          const haloScale = 1 + Math.sin(elapsed * 2.8 + rigIdx * 0.8) * 0.08;
          rig.localLoop.haloMesh.scale.set(haloScale, haloScale, 1);

          if (!reduced) {
            const loopSpeed = highlighted ? 0.92 : 0.58;
            rig.localLoop.pulses.forEach((lp) => {
              const phase = (elapsed * loopSpeed + lp.phaseOffset + rigIdx * 0.13) % 1;
              const t = lp.dir === 1 ? phase : 1 - phase;
              lp.mesh.position.set(lp.railX, 0.07 + t * 0.48, 0);
              lp.mesh.scale.setScalar(highlighted ? 0.82 : 0.62);
            });
          }
        }
      });

      // Rich Color-Coded MCP Optical Conduits + Continuous Rapid Luminous Data Packets (Integrated Mode Only)
      if (!isStandalone) {
        conduitRigs.forEach((conduit) => {
          const isActivePath = conduit.target === activeTarget;
          const targetShellOp = isActivePath ? 0.94 : 0.62;
          const targetGlowOp = isActivePath ? 1.0 : 0.55;
          const targetEmissive = isActivePath ? 2.1 : 0.42;

          conduit.channelMat.opacity += (targetShellOp - conduit.channelMat.opacity) * Math.min(1, dt * 6);
          conduit.glowMat.opacity += (targetGlowOp - conduit.glowMat.opacity) * Math.min(1, dt * 6);
          conduit.glowMat.emissiveIntensity +=
            (targetEmissive - conduit.glowMat.emissiveIntensity) * Math.min(1, dt * 7);

          conduit.pulses.forEach((pulse, pIdx) => {
            const showPulse = !reduced && (isActivePath || pIdx < 2);
            pulse.visible = showPulse;
            if (showPulse) {
              const speed = isActivePath ? 1.15 : 0.38;
              const stride = isActivePath ? 1 / conduit.pulses.length : 0.5;
              const phase = (elapsed * speed + pIdx * stride) % 1;
              const t = pIdx % 2 === 0 ? phase : 1 - phase;
              conduit.curve.getPointAt(t, pulse.position);
              pulse.position.y += 0.055;
              const scale = isActivePath ? 1.12 + Math.sin(elapsed * 8 + pIdx) * 0.16 : 0.68;
              pulse.scale.setScalar(scale);
            }
          });
        });

        // Color-Coded Shop-Floor Bus Conduits streaming live packets from PLCs, Edge GPUs & Conveyors
        shopConduitRigs.forEach((sConduit) => {
          const isSourceActive = activeShopSources.includes(sConduit.source);
          const targetEmissive = isSourceActive ? 1.9 : 0.42;
          sConduit.glowMat.emissiveIntensity +=
            (targetEmissive - sConduit.glowMat.emissiveIntensity) * Math.min(1, dt * 7);

          sConduit.pulses.forEach((pulse, pIdx) => {
            const showPulse = !reduced && (isSourceActive || pIdx < 1);
            pulse.visible = showPulse;
            if (showPulse) {
              const speed = isSourceActive ? 1.05 : 0.35;
              const phase = (elapsed * speed + pIdx * 0.25) % 1;
              const t = pIdx % 2 === 0 ? phase : 1 - phase;
              sConduit.curve.getPointAt(t, pulse.position);
              pulse.position.y += 0.05;
              pulse.scale.setScalar(isSourceActive ? 0.98 : 0.62);
            }
          });
        });
      }

      // i-Assist Hub Glow: Active Emerald/Teal MCP Host in Integrated Mode — Completely OFF in Standalone Mode
      if (assistCoreRing) {
        const mat = assistCoreRing.material as THREE.MeshStandardMaterial;
        if (isStandalone) {
          mat.color.setHex(0x64748b);
          mat.emissiveIntensity = 0;
        } else {
          mat.color.setHex(0x14b8a6);
          mat.emissiveIntensity = reduced ? 0.9 : 1.05 + Math.sin(elapsed * 3.2) * 0.38;
        }
      }
      if (assistCornerMat) {
        assistCornerMat.emissiveIntensity = isStandalone ? 0.04 : 0.62;
      }
      if (assistHaloRing) {
        assistHaloRing.visible = !isStandalone;
        if (!isStandalone && !reduced) {
          assistHaloRing.rotation.z = elapsed * 0.65;
          const s = 1 + Math.sin(elapsed * 2.6) * 0.045;
          assistHaloRing.scale.set(s, s, 1);
        }
      }

      // Continuous Live Animations Across Every Single Station & Shop-Floor Hardware
      if (!reduced) {
        // 1. i-TIPS Pulsing Live Charts & SCADA Mimic (throttled ~12fps canvas redraw for crisp motion)
        tipsCanvasAccum += dt;
        if (tipsCanvasAccum >= 0.085) {
          tipsCanvasAccum = 0;
          if (tipsTrendCtx && tipsTrendTex) {
            drawTipsTrendCanvas(tipsTrendCtx, elapsed);
            tipsTrendTex.needsUpdate = true;
          }
          if (tipsHmiCtx && tipsHmiTex) {
            drawTipsHmiCanvas(tipsHmiCtx, elapsed);
            tipsHmiTex.needsUpdate = true;
          }
        }
        if (tipsOkLampMat) {
          tipsOkLampMat.emissiveIntensity = 0.7 + Math.sin(elapsed * 4.5) * 0.45;
        }

        // 3. i-Vision Conveyor Parts Gliding + Sweeping Royal Indigo Scan Beam
        visionParts.forEach((part, idx) => {
          const x = (((elapsed * 0.52 + idx * 0.5) % 2.0) - 1.0);
          part.position.x = x;
        });
        if (visionScannerMat) {
          const visionActive = !isStandalone && activeTarget === 'i-vision';
          visionScannerMat.opacity = visionActive
            ? 0.34 + Math.sin(elapsed * 6.5) * 0.09
            : 0.2 + Math.sin(elapsed * 3.5) * 0.05;
        }
        if (visionLaserPlane) {
          visionLaserPlane.position.x = Math.sin(elapsed * 3.8) * 0.34;
        }

        // 4. Physical AI Articulated 6-Axis Pick-and-Place + Moving Conveyor Trays
        if (robotBaseJoint && robotShoulderJoint && robotElbowJoint) {
          const cycle = elapsed * 1.45;
          robotBaseJoint.rotation.y = Math.sin(cycle) * 0.62;
          robotShoulderJoint.rotation.x = 0.28 + Math.cos(cycle * 2) * 0.22;
          robotElbowJoint.rotation.x = 0.32 - Math.cos(cycle * 2) * 0.26;
          if (robotJawL && robotJawR) {
            const gripSpread = 0.048 + (Math.sin(cycle * 2) * 0.5 + 0.5) * 0.032;
            robotJawL.position.x = -gripSpread;
            robotJawR.position.x = gripSpread;
          }
        }
        robotConveyorBoxes.forEach((box, bIdx) => {
          const x = (((elapsed * 0.46 + bIdx * 0.86) % 1.66) - 0.83) + 0.12;
          box.position.x = x;
        });

        // 5. XR Hovering Quest Visor + Animated Cyan Holographic Plant Cutaway
        if (xrHeadsetGroup) {
          xrHeadsetGroup.position.y = 0.78 + Math.sin(elapsed * 1.8) * 0.035;
          xrHeadsetGroup.rotation.y = -0.38 + Math.sin(elapsed * 0.9) * 0.14;
        }
        if (xrHoloScanRing) {
          xrHoloScanRing.position.y = 0.28 + ((elapsed * 0.38) % 0.54);
        }
        if (xrHoloCrane) {
          xrHoloCrane.position.z = -0.14 + Math.sin(elapsed * 1.6) * 0.24;
        }
        xrHoloMats.forEach((m, mIdx) => {
          m.emissiveIntensity = 0.85 + Math.sin(elapsed * 3.4 + mIdx * 1.2) * 0.28;
        });

        // 6. Shop Floor PLCs LED Chase, Edge GPU Telemetry Pulse & Moving Conveyor Blocks
        plcLedMats.forEach((m, lIdx) => {
          const activePulse = Math.sin(elapsed * 5.2 - lIdx * 0.95) * 0.5 + 0.5;
          m.emissiveIntensity = 0.35 + activePulse * 1.25;
        });
        if (gpuBarMat) {
          gpuBarMat.emissiveIntensity = 0.75 + Math.sin(elapsed * 4.2) * 0.45;
        }
        shopConveyorBlocks.forEach((blk, cbIdx) => {
          blk.position.x = (((elapsed * 0.48 + cbIdx * 0.62) % 1.24) - 0.62);
        });
      }

      if (resettingCamera) {
        camera.position.lerp(targetCamPos, Math.min(1, dt * 6));
        controls.target.lerp(targetLookAt, Math.min(1, dt * 6));
        if (camera.position.distanceTo(targetCamPos) < 0.04) {
          resettingCamera = false;
        }
      }

      controls.update();
      renderer.render(scene, camera);

      // Project crisp HTML label anchors cleanly above each 3D station with collision-free spacing
      for (const lbl of projectedLabels) {
        if (lbl.id === 'shop-plc' || lbl.id === 'shop-gpu' || lbl.id === 'shop-conv') {
          if (isStandalone || !shopFloorStripGroup?.visible) {
            lbl.visible = false;
            continue;
          }
          const obj = shopAnchors.get(lbl.id);
          if (!obj) continue;
          projVec.copy(obj.position);
          projVec.y += 0.16 + shopFloorStripGroup.position.y;
          projVec.z += 0.52;
        } else {
          const rig = stationRigs.find((r) => r.key === lbl.id);
          if (!rig) continue;
          const sc = rig.group.scale.y;
          projVec.set(
            rig.group.position.x + rig.labelAnchorOffset.x * sc,
            rig.group.position.y + rig.labelAnchorOffset.y * sc + (isStandalone ? 0.28 : 0.06),
            rig.group.position.z + rig.labelAnchorOffset.z * sc,
          );
        }
        projVec.project(camera);
        lbl.visible = projVec.z >= -1 && projVec.z <= 1;
        lbl.x = Math.max(8, Math.min(92, (projVec.x * 0.5 + 0.5) * 100));
        lbl.y = Math.max(8, Math.min(93, (-projVec.y * 0.5 + 0.5) * 100));

        // Keep labels clear of top-right camera toolbar
        if (lbl.x > 64 && lbl.y < 16) {
          lbl.y = 16;
        }
      }

      // Deterministic screen-space label de-overlap pass (zero collisions across phones to 4K LEDs)
      for (let pass = 0; pass < 4; pass++) {
        for (let i = 0; i < projectedLabels.length; i++) {
          const a = projectedLabels[i];
          if (!a.visible) continue;
          for (let j = i + 1; j < projectedLabels.length; j++) {
            const b = projectedLabels[j];
            if (!b.visible) continue;
            const dx = Math.abs(a.x - b.x);
            const dy = Math.abs(a.y - b.y);
            if (dx < 16.5 && dy < 11.5) {
              const push = (11.5 - dy) * 0.54;
              if (a.y <= b.y) {
                a.y = Math.max(8, a.y - push);
                b.y = Math.min(93, b.y + push);
              } else {
                a.y = Math.min(93, a.y + push);
                b.y = Math.max(8, b.y - push);
              }
            }
          }
        }
      }

      // Project Active MCP Tool-Call Pathway Badge cleanly on the glowing active conduit midpoint
      if (!isStandalone) {
        const activeConduit = conduitRigs.find((c) => c.target === activeTarget);
        if (activeConduit) {
          const midPt = activeConduit.curve.getPointAt(0.52);
          projVec.set(midPt.x, midPt.y + 0.34, midPt.z).project(camera);
          activePathwayBadge.visible = projVec.z >= -1 && projVec.z <= 1;
          activePathwayBadge.x = Math.max(14, Math.min(86, (projVec.x * 0.5 + 0.5) * 100));
          activePathwayBadge.y = Math.max(14, Math.min(86, (-projVec.y * 0.5 + 0.5) * 100));
          activePathwayBadge.label = `MCP · ${activeCommand.value.shortTitle}`;
          activePathwayBadge.accent = PILLAR_CSS[activeTarget];
        } else {
          activePathwayBadge.visible = false;
        }
      } else {
        activePathwayBadge.visible = false;
      }
    };

    animate();
  } catch {
    webglSupported.value = false;
  }
}

watch(mode, (next) => {
  applyModeTransition(next, false);
});

onMounted(() => {
  componentUnmounted = false;
  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  if (stageHostRef.value && typeof IntersectionObserver !== 'undefined') {
    intersectionObserver = new IntersectionObserver(
      (entries) => {
        const nearViewport = entries[0]?.isIntersecting ?? true;
        isVisible = nearViewport;
        if (nearViewport) {
          if (!renderer) initThreeScene();
        } else if (renderer) {
          unmountThreeScene();
        }
      },
      { rootMargin: '400px 0px', threshold: 0.01 },
    );
    intersectionObserver.observe(stageHostRef.value);

    const rect = stageHostRef.value.getBoundingClientRect();
    const vh = window.innerHeight || 900;
    if (rect.bottom >= -400 && rect.top <= vh + 400) {
      isVisible = true;
      initThreeScene();
    }
  } else {
    isVisible = true;
    initThreeScene();
  }
});

onUnmounted(() => {
  componentUnmounted = true;
  intersectionObserver?.disconnect();
  intersectionObserver = null;
  unmountThreeScene();
});
</script>

<template>
  <section
    id="architecture"
    data-unified-section="true"
    class="scroll-mt-20 relative z-[35] bg-[#F8FAFC] border-t border-slate-200 py-10 md:py-24 text-[#0F172A] overflow-x-clip"
    aria-label="Modular Architecture — Standalone and i-Assist MCP Integrated Ecosystem"
  >
    <div class="taikisha-container space-y-6 md:space-y-10">
      <!-- Clean Section Header + Standalone / Integrated Mode Toggle -->
      <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-5">
        <div data-anim="heading" class="space-y-2.5 max-w-2xl">
          <p class="font-sans text-xs sm:text-sm font-semibold uppercase tracking-[0.14em] text-[#2678C5]">
            MODULAR ARCHITECTURE
          </p>
          <h2 class="font-display text-fluid-h2 font-bold tracking-[-0.03em] leading-[1.08] text-[#0F172A]">
            Standalone Power. Integrated Intelligence.
          </h2>
          <p data-anim="desc" class="text-sm sm:text-base lg:text-lg leading-[1.6] text-[#475569]">
            Deploy any industrial module independently on-premise, or connect every station through
            <strong class="font-semibold text-[#0F172A]">i-Assist</strong> as a local MCP Host.
          </p>
        </div>

        <!-- Crisp Mode Toggle -->
        <div
          class="inline-flex self-start lg:self-end items-center rounded-xl bg-white border border-slate-200 p-1 shadow-2xs"
          role="tablist"
          aria-label="Deployment architecture mode"
        >
          <button
            type="button"
            role="tab"
            :aria-selected="mode === 'standalone'"
            class="px-3 py-1.5 sm:px-4 sm:py-2 rounded-lg text-xs sm:text-sm font-semibold transition-all duration-200 cursor-pointer"
            :class="
              mode === 'standalone'
                ? 'bg-[#0F172A] text-white shadow-xs'
                : 'text-[#475569] hover:text-[#0F172A]'
            "
            @click="selectMode('standalone')"
          >
            Standalone Mode
          </button>
          <button
            type="button"
            role="tab"
            :aria-selected="mode === 'integrated'"
            class="px-3 py-1.5 sm:px-4 sm:py-2 rounded-lg text-xs sm:text-sm font-semibold transition-all duration-200 cursor-pointer"
            :class="
              mode === 'integrated'
                ? 'bg-[#2678C5] text-white shadow-xs'
                : 'text-[#475569] hover:text-[#0F172A]'
            "
            @click="selectMode('integrated')"
          >
            Integrated Mode
          </button>
        </div>
      </div>

      <!-- Enlarged Full-Width Industrial CAD Ecosystem Card: Left 68% Interactive 3D Stage | Right 32% Panel -->
      <div
        data-anim="stage"
        class="w-full mx-auto rounded-3xl bg-white border border-slate-200 overflow-hidden shadow-[0_24px_56px_-28px_rgba(15,23,42,0.14)] flex flex-col lg:flex-row"
      >
        <!-- LEFT 68%: Enlarged De-Cluttered Interactive 3D CAD Studio Ecosystem -->
        <div
          ref="stageHostRef"
          class="relative w-full lg:w-[68%] h-[clamp(270px,46svh,440px)] lg:h-[clamp(520px,68svh,760px)] bg-[#EEF3F9] overflow-hidden select-none"
          :class="
            isTouchDevice
              ? is3DInteractEnabled
                ? 'touch-none'
                : 'touch-pan-y'
              : 'touch-pan-y'
          "
        >
          <div
            v-if="webglSupported"
            ref="canvasMountRef"
            class="w-full h-full"
            :class="
              isTouchDevice && !is3DInteractEnabled
                ? 'cursor-default'
                : 'cursor-grab active:cursor-grabbing'
            "
            role="img"
            aria-label="Interactive 3D i-Assist MCP Ecosystem showing i-TIPS, i-Vision, Physical AI, XR, and shop-floor PLCs"
          />

          <!-- Clean SVG Fallback if WebGL Unavailable -->
          <div v-else class="w-full h-full flex items-center justify-center p-6 text-center text-sm text-[#475569]">
            Interactive 3D CAD Ecosystem requires WebGL support.
          </div>

          <!-- Top-Left Architecture Mode Pill -->
          <div class="pointer-events-none absolute top-3 left-3 z-20 hidden sm:inline-flex items-center gap-1.5 rounded-full bg-white/92 backdrop-blur-xs border border-slate-200/90 px-3 py-1 text-[11px] font-semibold text-[#0F172A] shadow-2xs">
            <span
              class="w-2 h-2 rounded-full"
              :class="mode === 'integrated' ? 'bg-[#0D9488] animate-pulse' : 'bg-[#0F172A]'"
              aria-hidden="true"
            />
            <span>
              {{
                mode === 'integrated'
                  ? 'MCP Host Topology · Port-to-Port Bus'
                  : '5 Independent Local-Loop Islands'
              }}
            </span>
          </div>

          <!-- Top-Right Universal Camera Controls: Touch "Interact 3D", Prev/Next View, Reset View -->
          <div class="absolute top-3 right-3 z-20 flex items-center gap-1.5">
            <button
              v-if="isTouchDevice"
              type="button"
              class="min-h-[36px] rounded-lg border px-2.5 py-1 text-[11px] font-semibold shadow-sm transition-colors cursor-pointer"
              :class="
                is3DInteractEnabled
                  ? 'bg-[#2678C5] border-[#2678C5] text-white'
                  : 'bg-white border-slate-200 text-[#0F172A]'
              "
              :aria-pressed="is3DInteractEnabled"
              @click="toggle3DInteract"
            >
              {{ is3DInteractEnabled ? 'Done 3D' : 'Interact 3D' }}
            </button>
            <div class="inline-flex items-center rounded-lg bg-white border border-slate-200 shadow-sm overflow-hidden">
              <button
                type="button"
                class="min-h-[36px] min-w-[32px] px-2 text-xs font-bold text-[#334155] hover:bg-slate-100 hover:text-[#0F172A] transition-colors cursor-pointer"
                aria-label="Previous camera angle"
                title="Previous View"
                @click="cycleCameraAngle(-1)"
              >
                ‹
              </button>
              <button
                type="button"
                class="min-h-[36px] min-w-[32px] px-2 text-xs font-bold text-[#334155] hover:bg-slate-100 hover:text-[#0F172A] transition-colors border-l border-slate-200 cursor-pointer"
                aria-label="Next camera angle"
                title="Next View"
                @click="cycleCameraAngle(1)"
              >
                ›
              </button>
            </div>
            <button
              type="button"
              class="min-h-[36px] rounded-lg bg-white border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-[#0F172A] hover:border-[#2678C5] hover:text-[#2678C5] shadow-sm transition-colors cursor-pointer"
              @click="resetCameraView"
            >
              Reset View
            </button>
          </div>

          <!-- Active MCP Tool-Call Pathway Badge (Integrated Mode Only) -->
          <div
            v-if="mode === 'integrated' && activePathwayBadge.visible"
            class="pointer-events-none hidden md:flex absolute z-[15] -translate-x-1/2 -translate-y-1/2 items-center gap-1.5 rounded-full bg-[#0F172A]/95 text-white px-2.5 py-1 shadow-lg border border-white/15 whitespace-nowrap transition-all duration-150"
            :style="{
              left: `${activePathwayBadge.x.toFixed(1)}%`,
              top: `${activePathwayBadge.y.toFixed(1)}%`,
            }"
          >
            <span
              class="w-1.5 h-1.5 rounded-full animate-ping shrink-0"
              :style="{ backgroundColor: activePathwayBadge.accent }"
              aria-hidden="true"
            />
            <span class="font-mono text-[10px] font-semibold tracking-tight">
              {{ activePathwayBadge.label }}
            </span>
          </div>

          <!-- 100% Opaque High-Contrast Interactive Projected 3D Station & Shop-Floor Labels -->
          <div class="pointer-events-none hidden sm:block absolute inset-0 z-10 overflow-hidden">
            <button
              v-for="lbl in projectedLabels"
              :key="lbl.id"
              v-show="lbl.visible"
              type="button"
              class="pointer-events-auto absolute -translate-x-1/2 -translate-y-1/2 transition-transform duration-150 cursor-pointer bg-transparent border-0 p-0 focus-visible:outline-2 focus-visible:outline-[#2678C5] rounded-xl"
              :style="{ left: `${lbl.x.toFixed(1)}%`, top: `${lbl.y.toFixed(1)}%` }"
              @click="handleBadgeClick(lbl.id)"
            >
              <!-- Shop Floor Hardware Strip Badges (100% Opaque High-Contrast Dark Ink) -->
              <span
                v-if="!lbl.subtitle"
                class="inline-flex items-center gap-1.5 rounded-full bg-white text-[#0F172A] font-semibold shadow-md border px-2.5 py-0.5 font-mono text-[10px] tracking-tight whitespace-nowrap transition-all duration-200"
                :class="
                  isNodeHighlighted(lbl.id)
                    ? 'border-[#0F172A] ring-2 ring-[#2678C5]/30 scale-105'
                    : 'border-slate-200 hover:border-slate-400'
                "
              >
                <span
                  class="w-1.5 h-1.5 rounded-full shrink-0"
                  :style="{ backgroundColor: lbl.accent }"
                  aria-hidden="true"
                />
                {{ lbl.title }}
              </span>

              <!-- Primary Platform Station Labels (100% Opaque White Pills + Crisp Pillar Color Indicator) -->
              <span
                v-else
                class="block rounded-xl px-2.5 py-1 bg-white text-[#0F172A] font-semibold shadow-md border whitespace-nowrap text-center transition-all duration-200"
                :class="
                  isNodeHighlighted(lbl.id)
                    ? 'border-[#0F172A] shadow-lg scale-[1.04]'
                    : 'border-slate-200 hover:border-slate-400'
                "
                :style="
                  isNodeHighlighted(lbl.id)
                    ? { borderColor: lbl.accent, boxShadow: `0 6px 18px -6px ${lbl.accent}66` }
                    : undefined
                "
              >
                <span class="inline-flex items-center justify-center gap-1.5">
                  <span
                    class="w-2 h-2 rounded-full shrink-0"
                    :style="{ backgroundColor: lbl.accent }"
                    aria-hidden="true"
                  />
                  <span class="font-display text-[11px] font-bold leading-tight text-[#0F172A]">
                    {{ lbl.title }}
                  </span>
                </span>
                <span class="block font-sans text-[9.5px] font-semibold leading-tight text-[#334155]">
                  {{ lbl.subtitle }}
                </span>
              </span>
            </button>
          </div>
        </div>

        <!-- RIGHT 32%: Interactive MCP Command Panel / Standalone Deployment Breakdown -->
        <div class="w-full lg:w-[32%] border-t lg:border-t-0 lg:border-l border-slate-200 bg-white p-4 sm:p-5 xl:p-6 flex flex-col justify-between gap-4">
          <!-- INTEGRATED MODE: 4 Clickable Real-World i-Assist MCP Commands + Dark-Slate Response Bar -->
          <template v-if="mode === 'integrated'">
            <div class="space-y-3.5">
              <div class="flex items-center justify-between gap-2">
                <div>
                  <p class="font-sans text-[11px] font-semibold uppercase tracking-[0.12em] text-[#2678C5]">
                    i-Assist MCP Host
                  </p>
                  <h3 class="font-display text-lg sm:text-xl font-bold text-[#0F172A] leading-tight">
                    Plant-Floor Commands
                  </h3>
                </div>
                <span class="rounded-full bg-[#EBF4FC] border border-[#BFDBFE] px-2.5 py-0.5 text-[11px] font-semibold text-[#1D5FA0]">
                  Local MCP
                </span>
              </div>

              <p class="text-xs sm:text-sm text-[#475569] leading-relaxed">
                Select any operator command below to route a live local MCP call from
                <strong class="text-[#0F172A]">i-Assist</strong> to the target station.
              </p>

              <!-- 4 Clickable MCP Commands (Compact 2-Column Grid on Mobile, Clean Stack on Desktop) -->
              <div class="grid grid-cols-2 lg:grid-cols-1 gap-2 sm:gap-2.5">
                <button
                  v-for="(cmd, idx) in MCP_COMMANDS"
                  :key="cmd.id"
                  type="button"
                  class="text-left rounded-xl border p-2.5 sm:p-3.5 transition-all duration-200 cursor-pointer flex flex-col gap-1"
                  :class="
                    activeCommandIndex === idx
                      ? 'bg-[#EBF4FC]/70 border-[#2678C5] shadow-xs ring-1 ring-[#2678C5]/15'
                      : 'bg-[#F8FAFC] border-slate-200 hover:border-slate-300 hover:bg-white'
                  "
                  :aria-pressed="activeCommandIndex === idx"
                  @click="selectCommand(idx)"
                >
                  <div class="flex items-center justify-between gap-1.5 w-full">
                    <span class="font-mono text-[10px] font-semibold uppercase tracking-wider text-[#2678C5] truncate">
                      {{ cmd.routeLabel }}
                    </span>
                    <span
                      class="w-2 h-2 rounded-full shrink-0 transition-colors"
                      :class="activeCommandIndex === idx ? 'bg-[#2678C5]' : 'bg-slate-300'"
                      aria-hidden="true"
                    />
                  </div>
                  <span class="font-display text-xs sm:text-sm font-bold text-[#0F172A] leading-snug">
                    <span class="sm:hidden">{{ cmd.shortTitle }}</span>
                    <span class="hidden sm:inline">{{ cmd.title }}</span>
                  </span>
                </button>
              </div>
            </div>

            <!-- Minimal Dark-Slate Live MCP Response Bar -->
            <div class="rounded-2xl bg-[#0F172A] text-white p-3.5 sm:p-4 space-y-1.5 border border-slate-800">
              <div class="flex items-center justify-between gap-2 text-[10px] sm:text-[11px] font-mono text-slate-400">
                <span class="inline-flex items-center gap-1.5 text-sky-300 font-semibold">
                  <span class="w-1.5 h-1.5 rounded-full bg-[#38BDF8]" aria-hidden="true" />
                  {{ activeCommand.routeLabel }}
                </span>
                <span>ON-PREMISE</span>
              </div>
              <p class="font-mono text-xs sm:text-[13px] font-semibold text-white leading-snug tabular-nums">
                {{ activeCommand.result }}
              </p>
            </div>
          </template>

          <!-- STANDALONE MODE: Clean Independent Deployment Breakdown -->
          <template v-else>
            <div class="space-y-3">
              <div class="flex items-center justify-between gap-2">
                <div>
                  <p class="font-sans text-[11px] font-semibold uppercase tracking-[0.12em] text-[#475569]">
                    Independent Islands
                  </p>
                  <h3 class="font-display text-lg sm:text-xl font-bold text-[#0F172A] leading-tight">
                    Standalone Deployment
                  </h3>
                </div>
                <span class="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-[11px] font-semibold text-[#334155]">
                  No Hub Required
                </span>
              </div>

              <p class="text-xs sm:text-sm text-[#475569] leading-relaxed">
                Start with any single platform on your factory network—zero mandatory bundling or cloud dependencies.
              </p>

              <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-2">
                <button
                  v-for="mod in STANDALONE_MODULES"
                  :key="mod.id"
                  type="button"
                  class="text-left rounded-xl border p-2.5 sm:p-3 transition-all duration-200 cursor-pointer"
                  :class="
                    activeStandaloneId === mod.id
                      ? 'bg-[#F8FAFC] border-[#2678C5] ring-1 ring-[#2678C5]/15'
                      : 'bg-white border-slate-200 hover:border-slate-300'
                  "
                  @click="selectStandalone(mod.id)"
                >
                  <div class="flex items-center justify-between gap-2">
                    <span class="font-display text-sm font-bold text-[#0F172A]">{{ mod.name }}</span>
                    <span class="font-mono text-[10px] font-semibold text-[#2678C5]">{{ mod.role }}</span>
                  </div>
                  <p class="mt-0.5 text-xs text-[#475569] leading-snug">
                    {{ mod.scope }}
                  </p>
                </button>
              </div>
            </div>

            <div class="rounded-xl bg-[#F8FAFC] border border-slate-200 px-3.5 py-2.5 text-xs text-[#475569] flex items-center justify-between gap-2">
              <span>Upgrade to unified MCP anytime without re-platforming.</span>
              <button
                type="button"
                class="shrink-0 font-semibold text-[#2678C5] hover:underline cursor-pointer"
                @click="selectMode('integrated')"
              >
                Connect →
              </button>
            </div>
          </template>
        </div>
      </div>
    </div>
  </section>
</template>
