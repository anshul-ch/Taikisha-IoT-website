<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import * as THREE from 'three';
import {
  detectWebGLSupport,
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
    detailLine: 'LOCAL WORKSTATION · MULTILINGUAL VOICE & RAG · ZERO CLOUD DEPENDENCY',
  },
};

const activeHud = computed(() => HUD_BY_PRODUCT[props.activeProduct]);

// Live i-Assist Multilingual On-Premise AI Demo State
type AssistLangCode = 'en' | 'hi' | 'ja';

interface AssistLangDemo {
  code: AssistLangCode;
  label: string;
  queryLabel: string;
  query: string;
  response: string;
  badge: string;
  accentHex: number;
}

const ASSIST_LANG_DEMOS: AssistLangDemo[] = [
  {
    code: 'en',
    label: 'English',
    queryLabel: 'Query',
    query: 'Booth 2 OEE?',
    response: '94.2% · Optimal',
    badge: '100% On-Premise · 18 ms',
    accentHex: 0x0d9488,
  },
  {
    code: 'hi',
    label: 'हिन्दी',
    queryLabel: 'प्रश्न',
    query: 'बूथ 2 का OEE?',
    response: '94.2% · सामान्य',
    badge: '100% ऑन-प्रिमाइस · 18 ms',
    accentHex: 0x2678c5,
  },
  {
    code: 'ja',
    label: '日本語',
    queryLabel: '質問',
    query: 'ブース2のOEEは？',
    response: '94.2% · 正常',
    badge: '100% オンプレミス · 18 ms',
    accentHex: 0x0284c7,
  },
];

const activeAssistLang = ref<AssistLangCode>('en');
const assistLangPinned = ref(false);
let assistLangPulse = 0;
let assistLangAutoAccum = 0;

const currentAssistDemo = computed<AssistLangDemo>(
  () => ASSIST_LANG_DEMOS.find((d) => d.code === activeAssistLang.value) ?? ASSIST_LANG_DEMOS[0],
);

function selectAssistLang(code: AssistLangCode, pin = true): void {
  activeAssistLang.value = code;
  assistLangPulse = 1.0;
  assistLangAutoAccum = 0;
  if (pin) assistLangPinned.value = true;
}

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
let resizeObserver: ResizeObserver | null = null;
let intersectionObserver: IntersectionObserver | null = null;
let rafId: number | null = null;
let isVisible = true;
let disposed = false;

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
// MODEL 03 · i-Assist (Industrial Edge-AI Compute Unit + Illuminated AI Dock + 3D Language Beams)
// ============================================================================
interface AssistDataBeam {
  code: AssistLangCode;
  curve: THREE.CatmullRomCurve3;
  coreMat: THREE.MeshBasicMaterial;
  glowMat: THREE.MeshBasicMaterial;
  pulses: Array<{ sprite: THREE.Sprite; progress: number; speed: number }>;
  accentHex: number;
}

interface AssistGpuBar {
  mesh: THREE.Mesh;
  mat: THREE.MeshStandardMaterial;
  baseHeight: number;
  phase: number;
}

interface AssistLanLed {
  mat: THREE.MeshBasicMaterial;
  phase: number;
  baseHex: number;
}

let assistChassisGroup: THREE.Group | null = null;
let assistDockOuterRing: THREE.Mesh | null = null;
let assistDockInnerRing: THREE.Mesh | null = null;
let assistDockTickRing: THREE.Group | null = null;
let assistCoreScreenMat: THREE.MeshStandardMaterial | null = null;
let assistCoreEmblemMesh: THREE.Mesh | null = null;
let assistCoreInnerGlow: THREE.Mesh | null = null;
const assistGpuBars: AssistGpuBar[] = [];
const assistLanLeds: AssistLanLed[] = [];
const assistDataBeams: AssistDataBeam[] = [];
let isDockHovered = false;
let smoothDockHover = 0;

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
    isDockHovered = true;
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
  isDockHovered = false;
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
  return renderer ? Math.max(4, renderer.capabilities.getMaxAnisotropy()) : 8;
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
 * Create the precision circular telemetry deck texture for the interactive illuminated AI dock.
 */
function createAssistDockDeckTexture(): THREE.CanvasTexture {
  const size = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    ctx.clearRect(0, 0, size, size);
    const cx = size / 2;
    const cy = size / 2;

    const bgGrad = ctx.createRadialGradient(cx, cy, 40, cx, cy, 490);
    bgGrad.addColorStop(0, '#162A44');
    bgGrad.addColorStop(0.58, '#0D192B');
    bgGrad.addColorStop(1, '#070E1A');

    ctx.beginPath();
    ctx.arc(cx, cy, 488, 0, Math.PI * 2);
    ctx.fillStyle = bgGrad;
    ctx.fill();

    // Precision outer & inner status ring grooves
    ctx.lineWidth = 6;
    ctx.strokeStyle = 'rgba(13, 148, 136, 0.85)';
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(cx, cy, 442, 0, Math.PI * 2);
    ctx.lineWidth = 2;
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.42)';
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(cx, cy, 344, 0, Math.PI * 2);
    ctx.lineWidth = 1.5;
    ctx.setLineDash([14, 10]);
    ctx.strokeStyle = 'rgba(45, 212, 191, 0.35)';
    ctx.stroke();
    ctx.setLineDash([]);

    // 48 precision radial telemetry ticks around the perimeter
    for (let i = 0; i < 48; i += 1) {
      const a = (i / 48) * Math.PI * 2;
      const major = i % 6 === 0;
      const rInner = major ? 404 : 420;
      const rOuter = 440;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a) * rInner, cy + Math.sin(a) * rInner);
      ctx.lineTo(cx + Math.cos(a) * rOuter, cy + Math.sin(a) * rOuter);
      ctx.lineWidth = major ? 4 : 2;
      ctx.strokeStyle = major ? '#2DD4BF' : 'rgba(148, 163, 184, 0.45)';
      ctx.stroke();
    }

    // Subtle orthogonal alignment traces under the compute chassis
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.22)';
    ctx.lineWidth = 2;
    for (let i = 0; i < 4; i += 1) {
      const a = (i / 4) * Math.PI * 2 + Math.PI / 4;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a) * 140, cy + Math.sin(a) * 140);
      ctx.lineTo(cx + Math.cos(a) * 335, cy + Math.sin(a) * 335);
      ctx.stroke();
    }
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
 * Create the crisp, uncut, generously padded front illuminated nameplate texture
 * displaying the official `i-Assist` logo + `ON-PREMISE INDUSTRIAL AI`.
 */
function createAssistNameplateTexture(): THREE.CanvasTexture {
  const width = 1280;
  const height = 360;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');

  const drawNameplate = (logoImg?: HTMLImageElement) => {
    if (!ctx) return;
    ctx.clearRect(0, 0, width, height);

    // Sleek dark obsidian panel background with generous safe margins
    const grad = ctx.createLinearGradient(0, 0, width, height);
    grad.addColorStop(0, '#0D1B2E');
    grad.addColorStop(0.5, '#091322');
    grad.addColorStop(1, '#0F223A');

    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, width, height);

    // Subtle top illumination sheen
    const sheen = ctx.createLinearGradient(0, 0, 0, 96);
    sheen.addColorStop(0, 'rgba(45, 212, 191, 0.16)');
    sheen.addColorStop(1, 'rgba(45, 212, 191, 0)');
    ctx.fillStyle = sheen;
    ctx.fillRect(0, 0, width, 96);

    // Precision glowing perimeter bezel with corner accent ticks
    ctx.lineWidth = 6;
    const borderGrad = ctx.createLinearGradient(0, 0, width, 0);
    borderGrad.addColorStop(0, '#0D9488');
    borderGrad.addColorStop(0.5, '#38BDF8');
    borderGrad.addColorStop(1, '#2678C5');
    ctx.strokeStyle = borderGrad;
    ctx.strokeRect(14, 14, width - 28, height - 28);

    ctx.lineWidth = 2;
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.25)';
    ctx.strokeRect(26, 26, width - 52, height - 52);

    // Safe inner bounding box guaranteeing generous padding on every side (zero clipping)
    const safeMaxW = width - 200;
    const safeMaxH = height - 88;

    if (logoImg && logoImg.complete && logoImg.naturalWidth > 0) {
      const aspect = logoImg.naturalWidth / logoImg.naturalHeight;
      let drawW = safeMaxW;
      let drawH = drawW / aspect;
      if (drawH > safeMaxH) {
        drawH = safeMaxH;
        drawW = drawH * aspect;
      }
      const drawX = (width - drawW) / 2;
      const drawY = (height - drawH) / 2;
      ctx.drawImage(logoImg, drawX, drawY, drawW, drawH);
    } else {
      // Pixel-measured fallback before SVG load finishes — guaranteed zero clipping
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';

      ctx.font = '700 112px "Space Grotesk", "Plus Jakarta Sans", system-ui, sans-serif';
      ctx.fillStyle = '#F8FAFC';
      ctx.fillText('i-Assist', width / 2, height * 0.44);

      const subtitle = 'ON-PREMISE INDUSTRIAL AI';
      let fontSize = 32;
      ctx.font = `600 ${fontSize}px "Plus Jakarta Sans", system-ui, sans-serif`;
      while (ctx.measureText(subtitle).width > safeMaxW * 0.85 && fontSize > 18) {
        fontSize -= 2;
        ctx.font = `600 ${fontSize}px "Plus Jakarta Sans", system-ui, sans-serif`;
      }
      ctx.fillStyle = '#CBD5E1';
      ctx.fillText(subtitle, width / 2, height * 0.74);
    }
  };

  drawNameplate();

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
    drawNameplate(img);
    tex.needsUpdate = true;
  };
  img.src = logoUrl;

  return tex;
}

/**
 * Create the glowing neural-silicon status emblem inside the front recessed glass window.
 */
function createAssistCoreEmblemTexture(): THREE.CanvasTexture {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    ctx.fillStyle = '#06111E';
    ctx.fillRect(0, 0, size, size);

    const cx = size / 2;
    const cy = size / 2;

    // Soft radial neural core glow
    const g = ctx.createRadialGradient(cx, cy, 12, cx, cy, 220);
    g.addColorStop(0, 'rgba(45, 212, 191, 0.45)');
    g.addColorStop(0.55, 'rgba(38, 120, 197, 0.22)');
    g.addColorStop(1, 'rgba(6, 17, 30, 0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, size, size);

    // PCB radial circuit traces radiating from the tensor processor core
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.55)';
    ctx.lineWidth = 4;
    for (let i = 0; i < 8; i += 1) {
      const a = (i / 8) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a) * 84, cy + Math.sin(a) * 84);
      ctx.lineTo(cx + Math.cos(a) * 195, cy + Math.sin(a) * 195);
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(cx + Math.cos(a) * 202, cy + Math.sin(a) * 202, 7, 0, Math.PI * 2);
      ctx.fillStyle = i % 2 === 0 ? '#2DD4BF' : '#38BDF8';
      ctx.fill();
    }

    // Outer hexagonal neural processor die frame
    ctx.beginPath();
    for (let i = 0; i < 6; i += 1) {
      const a = (i / 6) * Math.PI * 2 - Math.PI / 2;
      const x = cx + Math.cos(a) * 116;
      const y = cy + Math.sin(a) * 116;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
    ctx.fillStyle = '#0A1E33';
    ctx.fill();
    ctx.lineWidth = 7;
    ctx.strokeStyle = '#2DD4BF';
    ctx.stroke();

    // Inner silicon core square + glowing AI matrix dots
    ctx.strokeStyle = '#38BDF8';
    ctx.lineWidth = 4;
    ctx.strokeRect(cx - 52, cy - 52, 104, 104);

    for (let r = -1; r <= 1; r += 1) {
      for (let c = -1; c <= 1; c += 1) {
        ctx.beginPath();
        ctx.arc(cx + c * 28, cy + r * 28, r === 0 && c === 0 ? 11 : 6, 0, Math.PI * 2);
        ctx.fillStyle = r === 0 && c === 0 ? '#FFFFFF' : '#2DD4BF';
        ctx.fill();
      }
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/**
 * MODEL 03 · i-Assist (Industrial Edge-AI Compute Unit + Illuminated AI Dock + 3D Language Data Beams)
 * Zero floating sphere/bubble rings.
 */
function buildAssistEdgeComputeUnit(): THREE.Group {
  const group = new THREE.Group();
  const dockY = -1.04;

  assistGpuBars.length = 0;
  assistLanLeds.length = 0;
  assistDataBeams.length = 0;

  // ── 1. Advanced Interactive Illuminated AI Dock / Pedestal ──
  const dockPedestal = new THREE.Mesh(
    new THREE.CylinderGeometry(1.78, 1.94, 0.16, 64),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x0f172a,
        metalness: 0.65,
        roughness: 0.34,
      }),
      0.98,
    ),
  );
  dockPedestal.position.y = dockY;
  group.add(dockPedestal);

  // Machined brushed-aluminum collar flange
  const dockFlange = new THREE.Mesh(
    new THREE.CylinderGeometry(1.66, 1.72, 0.055, 64),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x94a3b8,
        metalness: 0.78,
        roughness: 0.28,
      }),
      0.96,
    ),
  );
  dockFlange.position.y = dockY + 0.095;
  group.add(dockFlange);

  // Precision radial telemetry top deck plate
  const dockDeck = new THREE.Mesh(
    new THREE.CircleGeometry(1.63, 64),
    registerOpacity(
      new THREE.MeshBasicMaterial({ map: createAssistDockDeckTexture() }),
      0.99,
    ),
  );
  dockDeck.rotation.x = -Math.PI / 2;
  dockDeck.position.y = dockY + 0.125;
  group.add(dockDeck);

  // Glowing outer teal status ring (brightens on hover & language query pulses)
  assistDockOuterRing = new THREE.Mesh(
    new THREE.TorusGeometry(1.76, 0.032, 16, 72),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x14b8a6,
        emissive: 0x0d9488,
        emissiveIntensity: 1.25,
        roughness: 0.22,
        metalness: 0.3,
      }),
      0.96,
    ),
  );
  assistDockOuterRing.rotation.x = Math.PI / 2;
  assistDockOuterRing.position.y = dockY + 0.088;
  group.add(assistDockOuterRing);

  // Glowing inner cyan status ring
  assistDockInnerRing = new THREE.Mesh(
    new THREE.TorusGeometry(1.34, 0.018, 12, 64),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x38bdf8,
        emissive: 0x2678c5,
        emissiveIntensity: 1.05,
        roughness: 0.25,
      }),
      0.92,
    ),
  );
  assistDockInnerRing.rotation.x = Math.PI / 2;
  assistDockInnerRing.position.y = dockY + 0.132;
  group.add(assistDockInnerRing);

  // 24 physical 3D precision telemetry tick indicators around the dock collar
  assistDockTickRing = new THREE.Group();
  assistDockTickRing.position.y = dockY + 0.132;
  const tickGeoMajor = new THREE.BoxGeometry(0.032, 0.022, 0.12);
  const tickGeoMinor = new THREE.BoxGeometry(0.02, 0.016, 0.07);
  const tickMatMajor = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x2dd4bf,
      emissive: 0x0d9488,
      emissiveIntensity: 0.9,
      roughness: 0.25,
    }),
    0.92,
  );
  const tickMatMinor = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x64748b,
      metalness: 0.7,
      roughness: 0.3,
    }),
    0.85,
  );
  for (let i = 0; i < 24; i += 1) {
    const a = (i / 24) * Math.PI * 2;
    const isMajor = i % 3 === 0;
    const tick = new THREE.Mesh(isMajor ? tickGeoMajor : tickGeoMinor, isMajor ? tickMatMajor : tickMatMinor);
    const r = 1.54;
    tick.position.set(Math.cos(a) * r, 0, Math.sin(a) * r);
    tick.rotation.y = -a + Math.PI / 2;
    assistDockTickRing.add(tick);
  }
  group.add(assistDockTickRing);

  // Front-Facing Angled Illuminated Brand Plaque (100% centered, unobstructed & uncut i-Assist logo)
  const plaqueGroup = new THREE.Group();
  plaqueGroup.position.set(0, dockY + 0.28, 1.46);
  plaqueGroup.rotation.x = -0.52;
  group.add(plaqueGroup);

  const plaqueHousing = new THREE.Mesh(
    new THREE.BoxGeometry(2.44, 0.72, 0.1),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x0f172a,
        metalness: 0.72,
        roughness: 0.3,
      }),
      0.98,
    ),
  );
  plaqueGroup.add(plaqueHousing);

  const plaqueTrim = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(2.46, 0.74, 0.11)),
    registerOpacity(new THREE.LineBasicMaterial({ color: 0x2dd4bf }), 0.75),
  );
  plaqueGroup.add(plaqueTrim);

  const plaqueFace = new THREE.Mesh(
    new THREE.PlaneGeometry(2.34, 0.66),
    registerOpacity(
      new THREE.MeshBasicMaterial({ map: createAssistNameplateTexture() }),
      0.99,
    ),
  );
  plaqueFace.position.z = 0.054;
  plaqueGroup.add(plaqueFace);

  // ── 2. Sleek 3D Industrial Edge-AI Compute Unit / Local AI Workstation Chassis ──
  assistChassisGroup = new THREE.Group();
  assistChassisGroup.position.set(0, 0.16, -0.14);
  group.add(assistChassisGroup);

  const chassisAnodizedMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x162133,
      metalness: 0.62,
      roughness: 0.36,
    }),
    0.99,
  );
  const chassisDarkMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x0b1220,
      metalness: 0.55,
      roughness: 0.44,
    }),
    0.99,
  );
  const milledAluminumMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0xcbd5e1,
      metalness: 0.82,
      roughness: 0.24,
    }),
    0.97,
  );
  const brushedRailMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x64748b,
      metalness: 0.76,
      roughness: 0.28,
    }),
    0.96,
  );

  // 4 Machined Isolation Risers connecting chassis to illuminated dock
  const riserGeo = new THREE.CylinderGeometry(0.11, 0.14, 0.48, 20);
  [
    [-0.78, -0.84, -0.44],
    [0.78, -0.84, -0.44],
    [-0.78, -0.84, 0.44],
    [0.78, -0.84, 0.44],
  ].forEach(([rx, ry, rz]) => {
    const riser = new THREE.Mesh(riserGeo, brushedRailMat);
    riser.position.set(rx, ry, rz);
    assistChassisGroup!.add(riser);
  });

  // Main Matte Dark-Anodized Compute Enclosure
  const bodyW = 2.08;
  const bodyH = 1.24;
  const bodyD = 1.32;
  const chassisCore = new THREE.Mesh(new THREE.BoxGeometry(bodyW, bodyH, bodyD), chassisAnodizedMat);
  assistChassisGroup.add(chassisCore);

  // Subtle metallic bevel edge outline
  const chassisEdges = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(bodyW + 0.012, bodyH + 0.012, bodyD + 0.012)),
    registerOpacity(new THREE.LineBasicMaterial({ color: 0x475569 }), 0.65),
  );
  assistChassisGroup.add(chassisEdges);

  // Heavy-duty vertical brushed-aluminum corner bumpers & hex bolts
  const cornerGeo = new THREE.BoxGeometry(0.11, bodyH + 0.04, 0.11);
  const boltGeo = new THREE.CylinderGeometry(0.028, 0.028, 0.03, 6);
  boltGeo.rotateX(Math.PI / 2);
  [
    [-bodyW / 2 + 0.02, -bodyD / 2 + 0.02],
    [bodyW / 2 - 0.02, -bodyD / 2 + 0.02],
    [-bodyW / 2 + 0.02, bodyD / 2 - 0.02],
    [bodyW / 2 - 0.02, bodyD / 2 - 0.02],
  ].forEach(([cx, cz]) => {
    const pillar = new THREE.Mesh(cornerGeo, brushedRailMat);
    pillar.position.set(cx, 0, cz);
    assistChassisGroup!.add(pillar);
  });

  [-0.96, 0.96].forEach((bx) => {
    [-0.54, 0.54].forEach((by) => {
      const bolt = new THREE.Mesh(boltGeo, milledAluminumMat);
      bolt.position.set(bx, by, bodyD / 2 + 0.03);
      assistChassisGroup!.add(bolt);
    });
  });

  // Milled Aluminum Top Thermal Cooling Fins (13 precision fins)
  const topCrownBase = new THREE.Mesh(
    new THREE.BoxGeometry(bodyW - 0.14, 0.055, bodyD - 0.14),
    chassisDarkMat,
  );
  topCrownBase.position.y = bodyH / 2 + 0.026;
  assistChassisGroup.add(topCrownBase);

  const topFinGeo = new THREE.BoxGeometry(0.048, 0.15, bodyD - 0.18);
  const topFinCount = 13;
  for (let i = 0; i < topFinCount; i += 1) {
    const x = -0.84 + (i / (topFinCount - 1)) * 1.68;
    const fin = new THREE.Mesh(topFinGeo, milledAluminumMat);
    fin.position.set(x, bodyH / 2 + 0.125, 0);
    assistChassisGroup.add(fin);
  }

  // Milled Aluminum Side Heatsink Fins (6 horizontal ribs on both left & right flanks)
  const sideFinGeo = new THREE.BoxGeometry(0.085, 0.048, bodyD - 0.24);
  for (let i = 0; i < 6; i += 1) {
    const fy = -0.38 + i * 0.152;
    const leftFin = new THREE.Mesh(sideFinGeo, milledAluminumMat);
    leftFin.position.set(-bodyW / 2 - 0.036, fy, 0);
    assistChassisGroup.add(leftFin);

    const rightFin = new THREE.Mesh(sideFinGeo, milledAluminumMat);
    rightFin.position.set(bodyW / 2 + 0.036, fy, 0);
    assistChassisGroup.add(rightFin);
  }

  // ── 3. Recessed Glowing Front Neural-Core Status Window & Live GPU Compute Bars ──
  const frontZ = bodyD / 2 + 0.008;

  // Recessed dark bezel surrounding the upper status display
  const windowBezel = new THREE.Mesh(new THREE.BoxGeometry(1.76, 0.72, 0.05), chassisDarkMat);
  windowBezel.position.set(0, 0.16, frontZ);
  assistChassisGroup.add(windowBezel);

  // Glowing teal/blue status frame around the neural-core window
  assistCoreScreenMat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: 0x0d9488,
      emissive: 0x0d9488,
      emissiveIntensity: 1.35,
      roughness: 0.2,
      metalness: 0.2,
    }),
    0.95,
  );
  const windowGlowFrame = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.66, 0.025), assistCoreScreenMat);
  windowGlowFrame.position.set(0, 0.16, frontZ + 0.022);
  assistChassisGroup.add(windowGlowFrame);

  // Deep smoked-glass recessed screen interior
  const windowGlassBack = new THREE.Mesh(
    new THREE.PlaneGeometry(1.63, 0.59),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x050d18,
        emissive: 0x091f36,
        emissiveIntensity: 0.5,
        roughness: 0.15,
        metalness: 0.4,
      }),
      0.98,
    ),
  );
  windowGlassBack.position.set(0, 0.16, frontZ + 0.038);
  assistChassisGroup.add(windowGlassBack);

  // Left Half of Window: Glowing Neural-Core Processor Emblem
  assistCoreEmblemMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(0.56, 0.52),
    registerOpacity(
      new THREE.MeshBasicMaterial({ map: createAssistCoreEmblemTexture() }),
      0.98,
    ),
  );
  assistCoreEmblemMesh.position.set(-0.46, 0.16, frontZ + 0.044);
  assistChassisGroup.add(assistCoreEmblemMesh);

  // Subtle internal glowing neural pulse ring inside the window
  assistCoreInnerGlow = new THREE.Mesh(
    new THREE.RingGeometry(0.17, 0.21, 32),
    registerOpacity(
      new THREE.MeshBasicMaterial({
        color: 0x2dd4bf,
        side: THREE.DoubleSide,
      }),
      0.75,
    ),
  );
  assistCoreInnerGlow.position.set(-0.46, 0.16, frontZ + 0.047);
  assistChassisGroup.add(assistCoreInnerGlow);

  // Vertical divider bar inside the neural-core status window
  const windowDivider = new THREE.Mesh(
    new THREE.PlaneGeometry(0.012, 0.5),
    registerOpacity(new THREE.MeshBasicMaterial({ color: 0x1e3a5f }), 0.9),
  );
  windowDivider.position.set(-0.1, 0.16, frontZ + 0.044);
  assistChassisGroup.add(windowDivider);

  // Right Half of Window: 8 Live Pulsing Vertical GPU Compute Bars
  const barTrackMat = registerOpacity(new THREE.MeshBasicMaterial({ color: 0x0f2239 }), 0.9);
  const barCount = 8;
  const barUnitGeo = new THREE.BoxGeometry(0.068, 0.44, 0.022);
  // Shift geometry pivot to bottom edge so scale.y grows cleanly upward from baseline
  barUnitGeo.translate(0, 0.22, 0);

  for (let i = 0; i < barCount; i += 1) {
    const bx = 0.02 + i * 0.104;
    const baseY = -0.06;

    const track = new THREE.Mesh(new THREE.PlaneGeometry(0.072, 0.46), barTrackMat);
    track.position.set(bx, 0.16, frontZ + 0.042);
    assistChassisGroup.add(track);

    const barColor = i % 2 === 0 ? 0x2dd4bf : 0x38bdf8;
    const barMat = registerOpacity(
      new THREE.MeshStandardMaterial({
        color: barColor,
        emissive: barColor,
        emissiveIntensity: 1.15,
        roughness: 0.2,
      }),
      0.96,
    );
    const barMesh = new THREE.Mesh(barUnitGeo, barMat);
    barMesh.position.set(bx, baseY, frontZ + 0.046);
    const initialH = 0.35 + ((i * 19) % 5) * 0.12;
    barMesh.scale.y = initialH;
    assistChassisGroup.add(barMesh);

    assistGpuBars.push({
      mesh: barMesh,
      mat: barMat,
      baseHeight: initialH,
      phase: i * 0.68,
    });
  }

  // ── 4. Air-Gapped Local LAN Fiber Port Bank (Lower Front Panel) ──
  const ioPanel = new THREE.Mesh(new THREE.BoxGeometry(1.76, 0.24, 0.04), brushedRailMat);
  ioPanel.position.set(0, -0.39, frontZ);
  assistChassisGroup.add(ioPanel);

  const portCageGeo = new THREE.BoxGeometry(0.2, 0.13, 0.05);
  const portHoleGeo = new THREE.BoxGeometry(0.14, 0.08, 0.055);
  const ledGeo = new THREE.BoxGeometry(0.032, 0.024, 0.055);

  for (let i = 0; i < 4; i += 1) {
    const px = -0.66 + i * 0.26;
    const cage = new THREE.Mesh(portCageGeo, milledAluminumMat);
    cage.position.set(px, -0.39, frontZ + 0.015);
    assistChassisGroup.add(cage);

    const hole = new THREE.Mesh(portHoleGeo, chassisDarkMat);
    hole.position.set(px, -0.395, frontZ + 0.018);
    assistChassisGroup.add(hole);

    // Dual SFP/RJ45 fiber link activity LEDs above each port
    const ledHex = i < 3 ? 0x10b981 : 0x38bdf8;
    const ledMat = registerOpacity(new THREE.MeshBasicMaterial({ color: ledHex }), 0.95);
    const led = new THREE.Mesh(ledGeo, ledMat);
    led.position.set(px + 0.055, -0.32, frontZ + 0.02);
    assistChassisGroup.add(led);
    assistLanLeds.push({ mat: ledMat, phase: i * 1.4, baseHex: ledHex });
  }

  // Air-gap security lock status LED cluster on lower-right fascia
  const lockHousing = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.14, 0.045), chassisDarkMat);
  lockHousing.position.set(0.58, -0.39, frontZ + 0.014);
  assistChassisGroup.add(lockHousing);

  [0x10b981, 0x2dd4bf, 0x38bdf8].forEach((hex, idx) => {
    const statusMat = registerOpacity(new THREE.MeshBasicMaterial({ color: hex }), 0.95);
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.024, 12, 12), statusMat);
    dot.position.set(0.46 + idx * 0.12, -0.39, frontZ + 0.038);
    assistChassisGroup!.add(dot);
    assistLanLeds.push({ mat: statusMat, phase: 4.5 + idx * 1.1, baseHex: hex });
  });

  // ── 5. Three Animated Luminous 3D Data Beams (English / Hindi / Japanese -> Edge-AI Compute Box) ──
  const pulseTex = createGlowTexture(
    'rgba(255,255,255,1)',
    'rgba(45,212,191,0.92)',
    'rgba(38,120,197,0.04)',
  );

  const beamConfigs: Array<{
    code: AssistLangCode;
    points: THREE.Vector3[];
    accentHex: number;
  }> = [
    {
      // Upper-left English card -> Left-front intake of Edge-AI neural window
      code: 'en',
      points: [
        new THREE.Vector3(-2.6, 1.34, 0.35),
        new THREE.Vector3(-1.55, 1.06, 0.54),
        new THREE.Vector3(-0.92, 0.42, 0.62),
      ],
      accentHex: 0x0d9488,
    },
    {
      // Upper-right Hindi card -> Right-front intake of Edge-AI neural window
      code: 'hi',
      points: [
        new THREE.Vector3(2.6, 1.34, 0.35),
        new THREE.Vector3(1.55, 1.06, 0.54),
        new THREE.Vector3(0.92, 0.42, 0.62),
      ],
      accentHex: 0x2678c5,
    },
    {
      // Lower-right Japanese card -> Lower-right intake of Edge-AI chassis
      code: 'ja',
      points: [
        new THREE.Vector3(2.55, -0.52, 0.56),
        new THREE.Vector3(1.56, -0.1, 0.68),
        new THREE.Vector3(0.92, 0.12, 0.62),
      ],
      accentHex: 0x0284c7,
    },
  ];

  beamConfigs.forEach((cfg) => {
    const curve = new THREE.CatmullRomCurve3(cfg.points);

    const coreMat = registerOpacity(
      new THREE.MeshBasicMaterial({ color: cfg.accentHex }),
      0.85,
    );
    const coreTube = new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.017, 8, false), coreMat);
    group.add(coreTube);

    const glowMat = registerOpacity(
      new THREE.MeshBasicMaterial({
        color: cfg.accentHex,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      }),
      0.32,
    );
    const glowTube = new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.048, 8, false), glowMat);
    group.add(glowTube);

    const pulses: Array<{ sprite: THREE.Sprite; progress: number; speed: number }> = [];
    for (let i = 0; i < 4; i += 1) {
      const sprite = new THREE.Sprite(
        registerOpacity(
          new THREE.SpriteMaterial({
            map: pulseTex,
            color: cfg.accentHex,
            blending: THREE.AdditiveBlending,
            depthWrite: false,
          }),
          0.95,
        ),
      );
      sprite.scale.set(0.28, 0.28, 1);
      group.add(sprite);
      pulses.push({
        sprite,
        progress: i / 4,
        speed: 0.55 + i * 0.06,
      });
    }

    assistDataBeams.push({
      code: cfg.code,
      curve,
      coreMat,
      glowMat,
      pulses,
      accentHex: cfg.accentHex,
    });
  });

  return group;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Line | THREE.LineSegments | THREE.LineLoop | THREE.Sprite;
    anyObj.geometry?.dispose();
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        (m as THREE.MeshBasicMaterial).map?.dispose();
        m.dispose();
      });
    } else if (mat) {
      (mat as THREE.MeshBasicMaterial).map?.dispose();
      mat.dispose();
    }
  });
}

function initThree(): void {
  const mount = canvasMountRef.value;
  if (!mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    const width = Math.max(1, mount.clientWidth || 720);
    const height = Math.max(1, mount.clientHeight || 540);

    scene = new THREE.Scene();
    scene.background = null;

    camera = new THREE.PerspectiveCamera(36, width / height, 0.1, 80);
    camera.position.set(0, 1.38, 6.2);
    camera.lookAt(0, 0.02, 0);

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(getRecommendedPixelRatio());
    renderer.setSize(width, height, false);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    // Balanced studio lighting for clean light industrial background
    scene.add(new THREE.AmbientLight(0xffffff, 1.15));
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.3);
    keyLight.position.set(5, 8, 6);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xbae6fd, 0.7);
    fillLight.position.set(-6, 4, -4);
    scene.add(fillLight);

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
      if (!entry || !camera || !renderer || !scene) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setPixelRatio(getRecommendedPixelRatio());
      renderer.setSize(w, h, false);
      renderer.render(scene, camera);
    });
    resizeObserver.observe(mount);

    if (hostRef.value && typeof IntersectionObserver !== 'undefined') {
      intersectionObserver = new IntersectionObserver(
        (entries) => {
          isVisible = entries[0]?.isIntersecting ?? true;
        },
        { threshold: 0.02 },
      );
      intersectionObserver.observe(hostRef.value);
    }

    const clock = new THREE.Clock();
    const reduced = prefersReducedMotionNow();
    let prevElapsed = 0;
    const tmpA = new THREE.Vector3();

    const animate = () => {
      if (disposed) return;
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

        // ─── Smooth Camera Framing (Compact Mobile Viewport & Crisp i-Assist Edge-AI Dock) ───
        const hostW = hostRef.value?.clientWidth ?? 1200;
        const isNarrow = camera.aspect < 1.18;
        const narrowZBoost = isNarrow ? 1.55 : hostW < 768 ? 1.05 : 0;
        const targetCamY = 1.32 + weights.assist * 0.26;
        const targetCamZ = 6.2 + narrowZBoost + weights.assist * 0.32;
        const targetLookY = 0.02 - weights.assist * 0.08;
        camera.position.y += (targetCamY - camera.position.y) * Math.min(1, dt * 6);
        camera.position.z += (targetCamZ - camera.position.z) * Math.min(1, dt * 6);
        camera.lookAt(0, targetLookY, 0);

        // ─── Animate Model 03: Industrial Edge-AI Compute Box + Illuminated Dock + 3D Language Beams ───
        if (weights.assist > 0.02) {
          // Gentle auto-cycle across English / Hindi / Japanese until user clicks a language card
          if (!assistLangPinned.value && props.activeProduct === 'i-assist') {
            assistLangAutoAccum += dt;
            if (assistLangAutoAccum >= 4.5) {
              assistLangAutoAccum = 0;
              const curIdx = ASSIST_LANG_DEMOS.findIndex((d) => d.code === activeAssistLang.value);
              const nextDemo = ASSIST_LANG_DEMOS[(curIdx + 1) % ASSIST_LANG_DEMOS.length];
              selectAssistLang(nextDemo.code, false);
            }
          }

          assistLangPulse = Math.max(0, assistLangPulse - dt * 1.05);
          const pulseBoost = assistLangPulse * assistLangPulse;
          const hoverTarget = isDockHovered ? 1 : 0;
          smoothDockHover += (hoverTarget - smoothDockHover) * Math.min(1, dt * 6.5);

          const activeColorHex = currentAssistDemo.value.accentHex;

          // Subtle micro-breathing float on the Edge-AI workstation chassis
          if (assistChassisGroup) {
            assistChassisGroup.position.y = 0.16 + Math.sin(elapsed * 1.45) * 0.028;
          }

          // Interactive Illuminated Dock status rings + rotating precision telemetry tick ring
          if (assistDockOuterRing) {
            const mat = assistDockOuterRing.material as THREE.MeshStandardMaterial;
            mat.emissive.setHex(activeColorHex);
            mat.emissiveIntensity = 1.15 + smoothDockHover * 0.75 + pulseBoost * 1.45 + Math.sin(elapsed * 2.4) * 0.18;
          }
          if (assistDockInnerRing) {
            const mat = assistDockInnerRing.material as THREE.MeshStandardMaterial;
            mat.emissiveIntensity = 0.95 + smoothDockHover * 0.6 + pulseBoost * 1.1 + Math.cos(elapsed * 2.8) * 0.18;
          }
          if (assistDockTickRing) {
            assistDockTickRing.rotation.y += dt * (0.14 + smoothDockHover * 0.25 + pulseBoost * 0.8);
          }

          // Front recessed neural-core window & pulsing emblem glow
          if (assistCoreScreenMat) {
            assistCoreScreenMat.emissive.setHex(activeColorHex);
            assistCoreScreenMat.emissiveIntensity = 1.2 + smoothDockHover * 0.4 + pulseBoost * 1.5;
          }
          if (assistCoreInnerGlow) {
            const s = 0.92 + Math.sin(elapsed * 3.1) * 0.12 + pulseBoost * 0.22;
            assistCoreInnerGlow.scale.setScalar(s);
            (assistCoreInnerGlow.material as THREE.MeshBasicMaterial).color.setHex(activeColorHex);
          }

          // 8 Live Pulsing Vertical GPU Compute Bars
          for (let i = 0; i < assistGpuBars.length; i += 1) {
            const bar = assistGpuBars[i];
            const wave =
              0.5 +
              0.32 * Math.sin(elapsed * 3.4 + bar.phase) +
              0.18 * Math.cos(elapsed * 5.6 + bar.phase * 1.3);
            const h = Math.max(0.16, Math.min(1.0, bar.baseHeight * 0.45 + wave * 0.55 + pulseBoost * 0.42));
            bar.mesh.scale.y = h;
            bar.mat.emissiveIntensity = 0.85 + h * 0.75 + pulseBoost * 1.1;
          }

          // Blinking Air-Gapped Local LAN Fiber Port LEDs
          for (let i = 0; i < assistLanLeds.length; i += 1) {
            const led = assistLanLeds[i];
            const blink = Math.sin(elapsed * (4.2 + (i % 3) * 1.7) + led.phase) > -0.25 ? 1 : 0.28;
            led.mat.opacity = blink * weights.assist;
          }

          // 3 Animated Luminous 3D Data Beams (active card fires bright beam + rapid pulses into Edge-AI box)
          for (const beam of assistDataBeams) {
            const isSelected = beam.code === activeAssistLang.value;
            const targetCoreOp = isSelected ? 0.92 : 0.16;
            const targetGlowOp = isSelected ? 0.36 + pulseBoost * 0.28 : 0.04;
            beam.coreMat.opacity += (targetCoreOp * weights.assist - beam.coreMat.opacity) * Math.min(1, dt * 9);
            beam.glowMat.opacity += (targetGlowOp * weights.assist - beam.glowMat.opacity) * Math.min(1, dt * 9);

            for (const p of beam.pulses) {
              const speedMult = isSelected ? 1.55 + pulseBoost * 2.1 : 0.38;
              p.progress = (p.progress + dt * p.speed * speedMult) % 1;
              beam.curve.getPointAt(p.progress, tmpA);
              p.sprite.position.copy(tmpA);
              const sizeScale = isSelected
                ? (0.28 + Math.sin(p.progress * Math.PI) * 0.18) * (1 + pulseBoost * 0.45)
                : 0.11;
              p.sprite.scale.set(sizeScale, sizeScale, 1);
              (p.sprite.material as THREE.SpriteMaterial).opacity =
                (isSelected ? 0.96 : 0.22) * weights.assist;
            }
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
  initThree();
  window.addEventListener('pointerup', onPointerUp, { passive: true });
});

onUnmounted(() => {
  disposed = true;
  window.removeEventListener('pointerup', onPointerUp);
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  resizeObserver?.disconnect();
  intersectionObserver?.disconnect();
  if (scene) disposeScene(scene);
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  visionEndRollers.length = 0;
  visionBeltSlats.length = 0;
  visionParts.length = 0;
  assistGpuBars.length = 0;
  assistLanLeds.length = 0;
  assistDataBeams.length = 0;
});
</script>

<template>
  <div class="w-full flex flex-col gap-3">
    <!-- 3D Interactive Stage Container -->
    <div
      ref="hostRef"
      class="relative w-full bg-white border border-[#E2E8F0] shadow-[0_24px_58px_-28px_rgba(15,23,42,0.16)] overflow-hidden select-none cursor-grab active:cursor-grabbing touch-pan-y lg:touch-none"
      :class="
        mobileStandalone
          ? 'aspect-[16/10] h-[205px] sm:h-[248px] rounded-2xl'
          : 'h-[205px] sm:h-[248px] lg:h-[520px] xl:h-[580px] 2xl:h-[620px] rounded-2xl lg:rounded-[24px]'
      "
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerleave="onPointerLeave"
    >
      <!-- Crisp Architectural Coordinate Grid Backdrop -->
      <div
        class="pointer-events-none absolute inset-0 opacity-65"
        style="
          background-image:
            linear-gradient(to right, rgba(226, 232, 240, 0.78) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(226, 232, 240, 0.78) 1px, transparent 1px);
          background-size: 40px 40px;
        "
        aria-hidden="true"
      />

      <!-- Desktop-Only Top HUD Bar (Never overlaid on < 1024px) -->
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
          <span class="w-2 h-2 rounded-full bg-[#0D9488] animate-pulse" aria-hidden="true" />
          <span>{{ currentAssistDemo.badge }}</span>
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

      <!-- Desktop-Only i-Assist: 3 Interactive Floating Multilingual Cards Firing 3D Luminous Data Beams -->
      <template v-if="!mobileStandalone && activeProduct === 'i-assist'">
        <button
          v-for="lang in ASSIST_LANG_DEMOS"
          :key="lang.code"
          type="button"
          class="hidden lg:flex flex-col text-left absolute z-10 w-[198px] xl:w-[218px] rounded-2xl border p-3 transition-all duration-300 cursor-pointer pointer-events-auto"
          :class="[
            lang.code === 'en'
              ? 'top-[60px] left-4'
              : lang.code === 'hi'
                ? 'top-[60px] right-4'
                : 'bottom-4 right-4',
            activeAssistLang === lang.code
              ? 'bg-white/98 border-[#0D9488] shadow-[0_14px_34px_-14px_rgba(13,148,136,0.48)] ring-2 ring-[#0D9488]/20 scale-[1.02]'
              : 'bg-white/90 border-slate-200/95 shadow-sm hover:border-[#2678C5]/60 hover:bg-white',
          ]"
          :aria-pressed="activeAssistLang === lang.code"
          @pointerdown.stop
          @mouseenter="selectAssistLang(lang.code, false)"
          @click.stop="selectAssistLang(lang.code, true)"
        >
          <div class="flex items-center justify-between gap-2 w-full">
            <span class="inline-flex items-center gap-1.5 font-sans text-xs font-bold text-[#0F172A]">
              <span
                class="w-2 h-2 rounded-full transition-colors"
                :class="activeAssistLang === lang.code ? 'bg-[#0D9488] animate-pulse' : 'bg-slate-300'"
                aria-hidden="true"
              />
              <span>{{ lang.label }}</span>
            </span>
            <span
              class="font-sans text-[10px] font-bold uppercase tracking-[0.08em] px-1.5 py-0.5 rounded-md transition-colors"
              :class="
                activeAssistLang === lang.code
                  ? 'bg-[#F0FDFA] text-[#0F766E] border border-teal-200'
                  : 'bg-slate-100 text-slate-500'
              "
            >
              {{ activeAssistLang === lang.code ? 'ACTIVE' : 'CLICK' }}
            </span>
          </div>

          <p class="mt-2 font-sans text-[11px] text-[#475569] leading-snug">
            <span class="font-semibold text-[#64748B]">{{ lang.queryLabel }}:</span>
            <span class="font-semibold text-[#0F172A]"> “{{ lang.query }}”</span>
          </p>

          <div
            class="mt-1.5 inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-[11px] font-semibold transition-colors w-full"
            :class="
              activeAssistLang === lang.code
                ? 'bg-[#F0FDFA] border border-teal-200 text-[#0F766E]'
                : 'bg-slate-50 border border-slate-200/80 text-[#334155]'
            "
          >
            <span class="font-bold text-[#0D9488]" aria-hidden="true">→</span>
            <span class="truncate">{{ lang.response }}</span>
          </div>
        </button>

        <!-- Compact Lower-Left Air-Gap Indicator Pill (Keeps Center Dock Nameplate 100% Unobstructed) -->
        <div class="hidden lg:inline-flex absolute bottom-4 left-4 z-10 items-center gap-2 rounded-xl bg-white/92 border border-slate-200 px-3 py-2 shadow-xs pointer-events-none">
          <span class="w-2 h-2 rounded-full bg-emerald-500" aria-hidden="true" />
          <span class="font-sans text-[11px] font-semibold text-[#334155]">
            Hover or click a language to beam live local inference
          </span>
        </div>
      </template>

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
      class="lg:hidden space-y-1.5"
      role="group"
      aria-label="i-Assist multilingual on-premise queries"
    >
      <div class="grid grid-cols-3 gap-1.5">
        <button
          v-for="lang in ASSIST_LANG_DEMOS"
          :key="lang.code"
          type="button"
          class="flex items-center justify-center gap-1.5 rounded-lg border px-2 py-1.5 font-sans text-xs font-bold transition-all duration-200 cursor-pointer"
          :class="
            activeAssistLang === lang.code
              ? 'bg-white border-[#0D9488] text-[#0F766E] shadow-2xs ring-1 ring-[#0D9488]/20'
              : 'bg-white/90 border-slate-200 text-[#475569] hover:border-[#2678C5]/50'
          "
          :aria-pressed="activeAssistLang === lang.code"
          @click="selectAssistLang(lang.code, true)"
        >
          <span
            class="w-1.5 h-1.5 rounded-full shrink-0"
            :class="activeAssistLang === lang.code ? 'bg-[#0D9488] animate-pulse' : 'bg-slate-300'"
            aria-hidden="true"
          />
          <span class="truncate">{{ lang.label }}</span>
        </button>
      </div>
      <div class="flex items-center justify-between gap-2 rounded-lg bg-white border border-teal-200/90 px-2.5 py-1.5 font-sans text-[11px] shadow-2xs">
        <span class="text-[#475569] truncate">
          “<strong class="text-[#0F172A]">{{ currentAssistDemo.query }}</strong>”
        </span>
        <span class="shrink-0 font-semibold text-[#0F766E]">
          → {{ currentAssistDemo.response }}
        </span>
      </div>
    </div>
  </div>
</template>
