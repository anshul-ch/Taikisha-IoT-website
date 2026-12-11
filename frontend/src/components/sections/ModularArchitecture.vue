<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import {
  detectWebGLSupport,
  getRecommendedPixelRatio,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

type ArchitectureMode = 'integrated' | 'standalone';
type StationKey = 'i-tips' | 'i-vision' | 'physical-ai' | 'xr';
type AllNodeKey = 'i-assist' | StationKey;

interface McpCommandSpec {
  id: string;
  title: string;
  shortTitle: string;
  target: StationKey;
  targetName: string;
  routeLabel: string;
  result: string;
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
  },
  {
    id: 'vision-defects',
    title: 'Query Line 3 Vision Defects',
    shortTitle: 'Line 3 Vision Defects',
    target: 'i-vision',
    targetName: 'i-Vision',
    routeLabel: 'i-Assist ↔ i-Vision',
    result: '2 Surface Anomalies Flagged · Cam-04',
  },
  {
    id: 'pick-offset',
    title: 'Sync Conveyor Pick Offset',
    shortTitle: 'Conveyor Pick Offset',
    target: 'physical-ai',
    targetName: 'Physical AI',
    routeLabel: 'i-Assist ↔ Physical AI',
    result: 'Pose Delta ±0.3mm Synced · 1kHz Loop',
  },
  {
    id: 'spatial-twin',
    title: 'Open Booth 2 Spatial Twin',
    shortTitle: 'Booth 2 Spatial Twin',
    target: 'xr',
    targetName: 'XR',
    routeLabel: 'i-Assist ↔ XR',
    result: 'Loaded Booth A1 1:1 CAD Twin',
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
  id: AllNodeKey | 'shop-plc' | 'shop-gpu' | 'shop-conv';
  title: string;
  subtitle: string;
  x: number;
  y: number;
  visible: boolean;
}

const projectedLabels = reactive<ProjectedLabel[]>([
  { id: 'i-assist', title: 'i-Assist', subtitle: 'MCP Host', x: 50, y: 50, visible: false },
  { id: 'i-tips', title: 'i-TIPS', subtitle: 'Industrial IoT Suite', x: 24, y: 30, visible: false },
  { id: 'i-vision', title: 'i-Vision', subtitle: 'Visual AI', x: 76, y: 30, visible: false },
  { id: 'physical-ai', title: 'Physical AI', subtitle: '6-Axis Cell', x: 24, y: 68, visible: false },
  { id: 'xr', title: 'XR', subtitle: 'Spatial Twin', x: 76, y: 68, visible: false },
  { id: 'shop-plc', title: 'PLCs', subtitle: '', x: 28, y: 88, visible: false },
  { id: 'shop-gpu', title: 'Edge GPUs', subtitle: '', x: 50, y: 88, visible: false },
  { id: 'shop-conv', title: 'Conveyors', subtitle: '', x: 72, y: 88, visible: false },
]);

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

function isNodeHighlighted(id: ProjectedLabel['id']): boolean {
  if (id === 'shop-plc' || id === 'shop-gpu' || id === 'shop-conv') return false;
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
let disposed = false;

const DEFAULT_CAM_POS = new THREE.Vector3(0, 6.2, 8.2);
const DEFAULT_TARGET = new THREE.Vector3(0, 0.35, 0.35);
let resettingCamera = false;
const targetCamPos = new THREE.Vector3().copy(DEFAULT_CAM_POS);

function computeResponsiveCameraPos(aspect: number, width: number): THREE.Vector3 {
  const narrowBoost = width < 640 ? 2.4 : aspect < 1.2 ? 1.55 : 0;
  return new THREE.Vector3(0, 6.1 + narrowBoost * 0.55, 8.05 + narrowBoost * 1.1);
}

function resetCameraView(): void {
  if (!camera || !controls || !stageHostRef.value) return;
  const w = Math.max(1, stageHostRef.value.clientWidth);
  const h = Math.max(1, stageHostRef.value.clientHeight);
  targetCamPos.copy(computeResponsiveCameraPos(w / h, w));
  resettingCamera = true;
}

// Animated references
interface StationRig {
  key: AllNodeKey;
  group: THREE.Group;
  integratedPos: THREE.Vector3;
  standalonePos: THREE.Vector3;
  plinthRingMat: THREE.MeshStandardMaterial;
  labelAnchorOffset: THREE.Vector3;
}

interface ConduitRig {
  target: StationKey;
  curve: THREE.CatmullRomCurve3;
  channelMat: THREE.MeshStandardMaterial;
  glowMat: THREE.MeshStandardMaterial;
  pulses: THREE.Mesh[];
}

const stationRigs: StationRig[] = [];
const conduitRigs: ConduitRig[] = [];
const shopAnchors = new Map<'shop-plc' | 'shop-gpu' | 'shop-conv', THREE.Object3D>();
let shopBusGroup: THREE.Group | null = null;
let assistCoreRing: THREE.Mesh | null = null;
let assistLogoMesh: THREE.Mesh | null = null;
let visionParts: THREE.Mesh[] = [];
let visionScannerMat: THREE.MeshBasicMaterial | null = null;
let robotBaseJoint: THREE.Group | null = null;
let robotShoulderJoint: THREE.Group | null = null;
let robotElbowJoint: THREE.Group | null = null;
let robotConveyorBox: THREE.Mesh | null = null;
let shopConveyorBlock: THREE.Mesh | null = null;
let xrHeadsetGroup: THREE.Group | null = null;

function createTipsScreenTexture(variant: 'trend' | 'hmi'): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 320;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.fillStyle = '#F8FAFC';
    ctx.fillRect(0, 0, 512, 320);

    // Top Navy Header
    ctx.fillStyle = '#0B1F3A';
    ctx.fillRect(0, 0, 512, 42);
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 18px sans-serif';
    ctx.fillText(variant === 'trend' ? 'i-TIPS · Live Telemetry' : 'i-TIPS · ISA-101 HMI', 18, 27);
    ctx.fillStyle = '#16A34A';
    ctx.beginPath();
    ctx.arc(482, 21, 7, 0, Math.PI * 2);
    ctx.fill();

    if (variant === 'trend') {
      // Crisp Trend Card
      ctx.fillStyle = '#FFFFFF';
      ctx.strokeStyle = '#CBD5E1';
      ctx.lineWidth = 2;
      ctx.fillRect(18, 58, 306, 240);
      ctx.strokeRect(18, 58, 306, 240);

      // Threshold dashed line
      ctx.strokeStyle = '#D97706';
      ctx.setLineDash([8, 6]);
      ctx.beginPath();
      ctx.moveTo(30, 118);
      ctx.lineTo(312, 118);
      ctx.stroke();
      ctx.setLineDash([]);

      // Trend curves
      ctx.strokeStyle = '#2678C5';
      ctx.lineWidth = 4;
      ctx.beginPath();
      for (let x = 0; x <= 270; x += 15) {
        const y = 195 + Math.sin(x * 0.04) * 34 - x * 0.12;
        if (x === 0) ctx.moveTo(34 + x, y);
        else ctx.lineTo(34 + x, y);
      }
      ctx.stroke();

      ctx.strokeStyle = '#0D9488';
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (let x = 0; x <= 270; x += 15) {
        const y = 235 + Math.cos(x * 0.035) * 20;
        if (x === 0) ctx.moveTo(34 + x, y);
        else ctx.lineTo(34 + x, y);
      }
      ctx.stroke();

      // Right Tank KPI Tiles
      ctx.fillStyle = '#16A34A';
      ctx.fillRect(340, 58, 154, 112);
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 14px sans-serif';
      ctx.fillText('LUBE TANK', 356, 86);
      ctx.font = 'bold 42px sans-serif';
      ctx.fillText('87%', 356, 146);

      ctx.fillStyle = '#15803D';
      ctx.fillRect(340, 186, 154, 112);
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 14px sans-serif';
      ctx.fillText('HYD TANK', 356, 214);
      ctx.font = 'bold 42px sans-serif';
      ctx.fillText('90%', 356, 274);
    } else {
      // ISA-101 Steel HMI Faceplate
      ctx.fillStyle = '#E5E7EB';
      ctx.fillRect(16, 56, 480, 246);
      ctx.strokeStyle = '#334155';
      ctx.lineWidth = 3;
      ctx.strokeRect(16, 56, 480, 246);

      // Process pipe
      ctx.strokeStyle = '#475569';
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.moveTo(120, 150);
      ctx.lineTo(392, 150);
      ctx.stroke();

      // AHU, Booth & Oven schematic blocks
      const boxes = [
        { x: 34, w: 96, title: 'AHU-01', pv: '24.6°C', ok: true },
        { x: 168, w: 138, title: 'BOOTH A1', pv: '0.42 m/s', ok: true },
        { x: 344, w: 132, title: 'OVEN Z2', pv: '184.2°C', ok: false },
      ];
      boxes.forEach((b) => {
        ctx.fillStyle = '#F1F5F9';
        ctx.strokeStyle = '#334155';
        ctx.lineWidth = 3;
        ctx.fillRect(b.x, 90, b.w, 174);
        ctx.strokeRect(b.x, 90, b.w, 174);
        ctx.fillStyle = '#0F172A';
        ctx.font = 'bold 16px monospace';
        ctx.fillText(b.title, b.x + 12, 120);
        ctx.fillRect(b.x + 12, 156, b.w - 24, 52);
        ctx.fillStyle = b.ok ? '#F8FAFC' : '#FBBF24';
        ctx.font = 'bold 20px monospace';
        ctx.fillText(b.pv, b.x + 20, 190);
        ctx.fillStyle = b.ok ? '#16A34A' : '#D97706';
        ctx.beginPath();
        ctx.arc(b.x + b.w - 18, 114, 7, 0, Math.PI * 2);
        ctx.fill();
      });
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function createAssistLogoPlateTexture(img?: HTMLImageElement): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 768;
  canvas.height = 384;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 0, 768, 384);

    // Subtle machined border frame
    ctx.strokeStyle = '#CBD5E1';
    ctx.lineWidth = 8;
    ctx.strokeRect(14, 14, 740, 356);

    if (img && img.complete && img.naturalWidth > 0) {
      const maxW = 630;
      const maxH = 210;
      const ratio = Math.min(maxW / img.naturalWidth, maxH / img.naturalHeight);
      const dw = img.naturalWidth * ratio;
      const dh = img.naturalHeight * ratio;
      ctx.drawImage(img, (768 - dw) / 2, 54 + (maxH - dh) / 2, dw, dh);
    } else {
      ctx.fillStyle = '#0F172A';
      ctx.font = 'bold 76px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('i-Assist', 384, 182);
      ctx.fillStyle = '#2678C5';
      ctx.font = 'bold 24px sans-serif';
      ctx.fillText('ON-PREMISE INDUSTRIAL AI', 384, 232);
    }

    // Crisp MCP Host subtitle footer strip
    ctx.fillStyle = '#EBF4FC';
    ctx.fillRect(180, 294, 408, 46);
    ctx.fillStyle = '#1D5FA0';
    ctx.font = 'bold 22px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('LOCAL MCP HOST · AIR-GAPPED', 384, 325);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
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

  const slabGeo = new THREE.BoxGeometry(radiusX * 2, 0.14, radiusZ * 2);
  const slabMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    roughness: 0.45,
    metalness: 0.08,
  });
  const slab = new THREE.Mesh(slabGeo, slabMat);
  slab.position.y = 0.07;
  slab.receiveShadow = true;
  slab.castShadow = true;
  base.add(slab);

  // Subtle top bevel trim
  const trimGeo = new THREE.BoxGeometry(radiusX * 2 + 0.06, 0.04, radiusZ * 2 + 0.06);
  const ringMat = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1,
    emissive: accentHex,
    emissiveIntensity: 0,
    roughness: 0.35,
    metalness: 0.35,
  });
  const trim = new THREE.Mesh(trimGeo, ringMat);
  trim.position.y = 0.02;
  trim.receiveShadow = true;
  base.add(trim);

  return { base, ringMat };
}

function buildEcosystemScene(targetScene: THREE.Scene): void {
  stationRigs.length = 0;
  conduitRigs.length = 0;
  visionParts = [];
  shopAnchors.clear();

  // Shared industrial CAD materials (brushed aluminum, matte slate, clean glass, Taikisha Blue)
  const brushedAlum = new THREE.MeshStandardMaterial({
    color: 0xdbe3ec,
    roughness: 0.34,
    metalness: 0.62,
  });
  const darkSlate = new THREE.MeshStandardMaterial({
    color: 0x1e293b,
    roughness: 0.44,
    metalness: 0.32,
  });
  const midSlate = new THREE.MeshStandardMaterial({
    color: 0x475569,
    roughness: 0.5,
    metalness: 0.25,
  });
  const matteWhite = new THREE.MeshStandardMaterial({
    color: 0xf8fafc,
    roughness: 0.38,
    metalness: 0.08,
  });
  const taikishaBlue = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    roughness: 0.32,
    metalness: 0.28,
  });
  const beltMat = new THREE.MeshStandardMaterial({
    color: 0x334155,
    roughness: 0.72,
    metalness: 0.12,
  });
  const greenLed = new THREE.MeshStandardMaterial({
    color: 0x16a34a,
    emissive: 0x16a34a,
    emissiveIntensity: 0.75,
    roughness: 0.3,
  });

  // ─── Studio CAD Architectural Floor & Crisp Hairline Grid ───────────────────
  const floorGeo = new THREE.PlaneGeometry(36, 36);
  const floorMat = new THREE.MeshStandardMaterial({
    color: 0xf4f7fb,
    roughness: 0.86,
    metalness: 0.04,
  });
  const floor = new THREE.Mesh(floorGeo, floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  targetScene.add(floor);

  const grid = new THREE.GridHelper(22, 22, 0xcbd5e1, 0xe2e8f0);
  grid.position.y = 0.004;
  const gridMat = grid.material as THREE.Material;
  gridMat.transparent = true;
  gridMat.opacity = 0.55;
  targetScene.add(grid);

  // ─── 1. CENTER HUB: i-Assist (MCP Host) ─────────────────────────────────────
  const assistGroup = new THREE.Group();
  const assistPlinth = createStationPlinth(1.18, 1.05, 0x2678c5);
  assistGroup.add(assistPlinth.base);

  // Matte-slate & brushed aluminum Edge-AI Compute Chassis
  const chassis = new THREE.Mesh(new THREE.BoxGeometry(1.56, 0.78, 1.32), darkSlate);
  chassis.position.y = 0.54;
  chassis.castShadow = true;
  chassis.receiveShadow = true;
  assistGroup.add(chassis);

  // Brushed aluminum upper frame & cooling ribs
  const topBezel = new THREE.Mesh(new THREE.BoxGeometry(1.66, 0.1, 1.42), brushedAlum);
  topBezel.position.y = 0.96;
  topBezel.castShadow = true;
  assistGroup.add(topBezel);

  for (let i = -3; i <= 3; i++) {
    const fin = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.52, 1.38), brushedAlum);
    fin.position.set(i * 0.21, 0.54, 0);
    assistGroup.add(fin);
  }

  // Subtle Taikisha Blue status ring around chassis waist
  const ringGeo = new THREE.BoxGeometry(1.64, 0.055, 1.4);
  const ringGlowMat = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    emissive: 0x2678c5,
    emissiveIntensity: 0.65,
    roughness: 0.25,
  });
  assistCoreRing = new THREE.Mesh(ringGeo, ringGlowMat);
  assistCoreRing.position.y = 0.24;
  assistGroup.add(assistCoreRing);

  // Crisp angled top display plaque carrying the official i-Assist logo
  const logoTex = createAssistLogoPlateTexture();
  const logoMat = new THREE.MeshStandardMaterial({
    map: logoTex,
    roughness: 0.22,
    metalness: 0.06,
  });
  assistLogoMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.42, 0.72), logoMat);
  assistLogoMesh.position.set(0, 1.045, 0.02);
  assistLogoMesh.rotation.x = -Math.PI * 0.42;
  assistGroup.add(assistLogoMesh);

  // Load real SVG logo asynchronously onto crisp plaque texture
  const svgImg = new Image();
  svgImg.crossOrigin = 'anonymous';
  svgImg.onload = () => {
    if (disposed || !assistLogoMesh) return;
    const upgradedTex = createAssistLogoPlateTexture(svgImg);
    const mat = assistLogoMesh.material as THREE.MeshStandardMaterial;
    mat.map?.dispose();
    mat.map = upgradedTex;
    mat.needsUpdate = true;
  };
  svgImg.src = `${import.meta.env.BASE_URL}assets/logos/i-assist-logo.svg`;

  const assistIntPos = new THREE.Vector3(0, 0, -0.1);
  const assistStdPos = new THREE.Vector3(0, 0, -0.15);
  assistGroup.position.copy(assistIntPos);
  targetScene.add(assistGroup);
  stationRigs.push({
    key: 'i-assist',
    group: assistGroup,
    integratedPos: assistIntPos,
    standalonePos: assistStdPos,
    plinthRingMat: assistPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0, 1.48, 0),
  });

  // ─── 2. STATION A (Back-Left): i-TIPS — Dual-Screen Industrial Console Stand ──
  const tipsGroup = new THREE.Group();
  const tipsPlinth = createStationPlinth(1.18, 0.95, 0x2678c5);
  tipsGroup.add(tipsPlinth.base);

  // Industrial pedestal base & angled operator desk
  const pedestal = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.72, 0.62), brushedAlum);
  pedestal.position.set(0, 0.5, -0.08);
  pedestal.castShadow = true;
  tipsGroup.add(pedestal);

  const deskSlope = new THREE.Mesh(new THREE.BoxGeometry(1.42, 0.1, 0.66), darkSlate);
  deskSlope.position.set(0, 0.88, 0.14);
  deskSlope.rotation.x = 0.22;
  deskSlope.castShadow = true;
  tipsGroup.add(deskSlope);

  // Stainless steel keyboard pad on console shelf
  const keyboard = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.03, 0.26), brushedAlum);
  keyboard.position.set(-0.1, 0.95, 0.2);
  keyboard.rotation.x = 0.22;
  tipsGroup.add(keyboard);

  // Emergency Stop green/amber indicator buttons
  const okLamp = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.04, 16), greenLed);
  okLamp.position.set(0.46, 0.94, 0.18);
  tipsGroup.add(okLamp);

  // Dual Monitor VESA Mast
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.075, 0.82, 16), midSlate);
  mast.position.set(0, 1.24, -0.22);
  mast.castShadow = true;
  tipsGroup.add(mast);

  // Dual Angled Widescreen Industrial Displays
  const leftScreenGroup = new THREE.Group();
  leftScreenGroup.position.set(-0.48, 1.48, -0.1);
  leftScreenGroup.rotation.y = 0.16;
  const leftBezel = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.6, 0.06), darkSlate);
  leftBezel.castShadow = true;
  leftScreenGroup.add(leftBezel);
  const leftFace = new THREE.Mesh(
    new THREE.PlaneGeometry(0.84, 0.52),
    new THREE.MeshBasicMaterial({ map: createTipsScreenTexture('trend') }),
  );
  leftFace.position.z = 0.033;
  leftScreenGroup.add(leftFace);
  tipsGroup.add(leftScreenGroup);

  const rightScreenGroup = new THREE.Group();
  rightScreenGroup.position.set(0.48, 1.48, -0.1);
  rightScreenGroup.rotation.y = -0.16;
  const rightBezel = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.6, 0.06), darkSlate);
  rightBezel.castShadow = true;
  rightScreenGroup.add(rightBezel);
  const rightFace = new THREE.Mesh(
    new THREE.PlaneGeometry(0.84, 0.52),
    new THREE.MeshBasicMaterial({ map: createTipsScreenTexture('hmi') }),
  );
  rightFace.position.z = 0.033;
  rightScreenGroup.add(rightFace);
  tipsGroup.add(rightScreenGroup);

  const tipsIntPos = new THREE.Vector3(-2.75, 0, -1.85);
  const tipsStdPos = new THREE.Vector3(-3.55, 0, -2.35);
  tipsGroup.position.copy(tipsIntPos);
  tipsGroup.rotation.y = 0.32;
  targetScene.add(tipsGroup);
  stationRigs.push({
    key: 'i-tips',
    group: tipsGroup,
    integratedPos: tipsIntPos,
    standalonePos: tipsStdPos,
    plinthRingMat: tipsPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0, 2.02, 0),
  });

  // ─── 3. STATION B (Back-Right): i-Vision — Overhead Camera Gantry + Mini Conveyor ──
  const visionGroup = new THREE.Group();
  const visionPlinth = createStationPlinth(1.24, 0.95, 0x2678c5);
  visionGroup.add(visionPlinth.base);

  // Mini inspection conveyor bed
  const convFrame = new THREE.Mesh(new THREE.BoxGeometry(2.05, 0.24, 0.64), brushedAlum);
  convFrame.position.set(0, 0.42, 0.05);
  convFrame.castShadow = true;
  visionGroup.add(convFrame);

  const convBelt = new THREE.Mesh(new THREE.BoxGeometry(1.96, 0.05, 0.52), beltMat);
  convBelt.position.set(0, 0.56, 0.05);
  visionGroup.add(convBelt);

  // Conveyor legs
  for (const lx of [-0.85, 0.85]) {
    for (const lz of [-0.2, 0.26]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.28, 0.08), midSlate);
      leg.position.set(lx, 0.22, lz);
      visionGroup.add(leg);
    }
  }

  // Extruded Aluminum Overhead Camera Gantry Arch
  for (const gx of [-0.52, 0.52]) {
    const col = new THREE.Mesh(new THREE.BoxGeometry(0.11, 1.38, 0.11), brushedAlum);
    col.position.set(gx, 0.86, -0.3);
    col.castShadow = true;
    visionGroup.add(col);
  }
  const crossBeam = new THREE.Mesh(new THREE.BoxGeometry(1.26, 0.12, 0.42), brushedAlum);
  crossBeam.position.set(0, 1.54, -0.1);
  crossBeam.castShadow = true;
  visionGroup.add(crossBeam);

  // Industrial Machine-Vision Camera Housing & Optical Lens + Ring Light
  const camBody = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.26, 0.28), darkSlate);
  camBody.position.set(0, 1.34, 0.05);
  camBody.castShadow = true;
  visionGroup.add(camBody);

  const camLens = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 0.16, 20), midSlate);
  camLens.position.set(0, 1.16, 0.05);
  visionGroup.add(camLens);

  const ringLight = new THREE.Mesh(
    new THREE.TorusGeometry(0.14, 0.025, 10, 24),
    new THREE.MeshStandardMaterial({
      color: 0x38bdf8,
      emissive: 0x2678c5,
      emissiveIntensity: 0.7,
    }),
  );
  ringLight.rotation.x = Math.PI / 2;
  ringLight.position.set(0, 1.07, 0.05);
  visionGroup.add(ringLight);

  // Subtle inspection cone frustum
  visionScannerMat = new THREE.MeshBasicMaterial({
    color: 0x2678c5,
    transparent: true,
    opacity: 0.12,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const scanCone = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.48, 4, 1, true), visionScannerMat);
  scanCone.position.set(0, 0.82, 0.05);
  scanCone.rotation.y = Math.PI / 4;
  visionGroup.add(scanCone);

  // Moving parts along inspection belt
  for (let i = 0; i < 3; i++) {
    const part = new THREE.Mesh(
      new THREE.BoxGeometry(0.26, 0.14, 0.24),
      i === 1 ? taikishaBlue : matteWhite,
    );
    part.position.set(-0.7 + i * 0.7, 0.66, 0.05);
    part.castShadow = true;
    visionGroup.add(part);
    visionParts.push(part);
  }

  const visionIntPos = new THREE.Vector3(2.75, 0, -1.85);
  const visionStdPos = new THREE.Vector3(3.55, 0, -2.35);
  visionGroup.position.copy(visionIntPos);
  visionGroup.rotation.y = -0.32;
  targetScene.add(visionGroup);
  stationRigs.push({
    key: 'i-vision',
    group: visionGroup,
    integratedPos: visionIntPos,
    standalonePos: visionStdPos,
    plinthRingMat: visionPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0, 1.92, 0),
  });

  // ─── 4. STATION C (Front-Left): Physical AI — 6-Axis Robotic Arm + Conveyor ──
  const physGroup = new THREE.Group();
  const physPlinth = createStationPlinth(1.24, 0.96, 0x2678c5);
  physGroup.add(physPlinth.base);

  // Precision conveyor track beside robot
  const rConv = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.18, 0.46), brushedAlum);
  rConv.position.set(0.12, 0.32, 0.42);
  rConv.castShadow = true;
  physGroup.add(rConv);
  const rBelt = new THREE.Mesh(new THREE.BoxGeometry(1.66, 0.04, 0.36), beltMat);
  rBelt.position.set(0.12, 0.43, 0.42);
  physGroup.add(rBelt);
  robotConveyorBox = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.16, 0.22), taikishaBlue);
  robotConveyorBox.position.set(0.12, 0.53, 0.42);
  robotConveyorBox.castShadow = true;
  physGroup.add(robotConveyorBox);

  // 6-Axis Industrial Articulated Robot Pedestal & Turret
  const rPedestal = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.32, 0.34, 24), darkSlate);
  rPedestal.position.set(-0.36, 0.31, -0.25);
  rPedestal.castShadow = true;
  physGroup.add(rPedestal);

  robotBaseJoint = new THREE.Group();
  robotBaseJoint.position.set(-0.36, 0.48, -0.25);
  physGroup.add(robotBaseJoint);

  const turret = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.22, 0.24, 20), brushedAlum);
  turret.position.y = 0.12;
  turret.castShadow = true;
  robotBaseJoint.add(turret);

  robotShoulderJoint = new THREE.Group();
  robotShoulderJoint.position.set(0, 0.24, 0);
  robotBaseJoint.add(robotShoulderJoint);

  const shoulderHub = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.28, 16), taikishaBlue);
  shoulderHub.rotation.z = Math.PI / 2;
  robotShoulderJoint.add(shoulderHub);

  const upperArm = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.72, 0.17), matteWhite);
  upperArm.position.y = 0.36;
  upperArm.castShadow = true;
  robotShoulderJoint.add(upperArm);

  robotElbowJoint = new THREE.Group();
  robotElbowJoint.position.set(0, 0.72, 0);
  robotShoulderJoint.add(robotElbowJoint);

  const elbowHub = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.24, 16), darkSlate);
  elbowHub.rotation.z = Math.PI / 2;
  robotElbowJoint.add(elbowHub);

  const forearm = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.12, 0.62), brushedAlum);
  forearm.position.set(0, 0.03, 0.31);
  forearm.castShadow = true;
  robotElbowJoint.add(forearm);

  const wrist = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.16, 14), taikishaBlue);
  wrist.position.set(0, -0.05, 0.62);
  robotElbowJoint.add(wrist);

  // Precision parallel gripper jaws
  const jawL = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.14, 0.05), darkSlate);
  jawL.position.set(-0.06, -0.16, 0.62);
  const jawR = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.14, 0.05), darkSlate);
  jawR.position.set(0.06, -0.16, 0.62);
  robotElbowJoint.add(jawL, jawR);

  const physIntPos = new THREE.Vector3(-2.75, 0, 1.35);
  const physStdPos = new THREE.Vector3(-3.55, 0, 1.75);
  physGroup.position.copy(physIntPos);
  physGroup.rotation.y = 0.22;
  targetScene.add(physGroup);
  stationRigs.push({
    key: 'physical-ai',
    group: physGroup,
    integratedPos: physIntPos,
    standalonePos: physStdPos,
    plinthRingMat: physPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0, 1.85, 0),
  });

  // ─── 5. STATION D (Front-Right): XR — Meta Quest VR Headset + Mini Plant Cutaway ──
  const xrGroup = new THREE.Group();
  const xrPlinth = createStationPlinth(1.24, 0.96, 0x2678c5);
  xrGroup.add(xrPlinth.base);

  // Miniature 1:1 Industrial Plant Cutaway on Left Half of Plinth
  const miniPad = new THREE.Mesh(new THREE.BoxGeometry(1.06, 0.08, 0.92), brushedAlum);
  miniPad.position.set(-0.46, 0.18, 0.02);
  miniPad.receiveShadow = true;
  xrGroup.add(miniPad);

  // Mini Paint Booth Enclosure
  const miniBooth = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.42, 0.46), matteWhite);
  miniBooth.position.set(-0.68, 0.43, -0.06);
  miniBooth.castShadow = true;
  xrGroup.add(miniBooth);
  const miniBoothGlass = new THREE.Mesh(
    new THREE.BoxGeometry(0.32, 0.2, 0.04),
    new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.15, metalness: 0.2 }),
  );
  miniBoothGlass.position.set(-0.68, 0.45, 0.17);
  xrGroup.add(miniBoothGlass);

  // Mini Curing Oven Tunnel
  const miniOven = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.36, 0.42), midSlate);
  miniOven.position.set(-0.18, 0.4, -0.06);
  miniOven.castShadow = true;
  xrGroup.add(miniOven);

  // Mini Overhead Gantry Crane Beam
  const miniCrane = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.07, 0.09), taikishaBlue);
  miniCrane.position.set(-0.44, 0.72, 0.18);
  xrGroup.add(miniCrane);
  for (const cx of [-0.88, 0.0]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.52, 0.05), darkSlate);
    leg.position.set(cx, 0.46, 0.18);
    xrGroup.add(leg);
  }

  // Matte-White Meta Quest-Style VR Headset on Stand (Right Half of Plinth)
  const standBase = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.28, 0.06, 24), brushedAlum);
  standBase.position.set(0.56, 0.17, 0.06);
  xrGroup.add(standBase);
  const standStem = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.055, 0.46, 16), midSlate);
  standStem.position.set(0.56, 0.42, 0.06);
  xrGroup.add(standStem);

  xrHeadsetGroup = new THREE.Group();
  xrHeadsetGroup.position.set(0.56, 0.76, 0.06);
  xrHeadsetGroup.rotation.y = -0.38;
  xrGroup.add(xrHeadsetGroup);

  // Rounded Quest 3 Front Visor Body
  const visorBody = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.34, 0.32), matteWhite);
  visorBody.castShadow = true;
  xrHeadsetGroup.add(visorBody);

  // Front Curved Faceplate Accent + 3 Tracking Camera Pills
  const visorFace = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.28, 0.03), brushedAlum);
  visorFace.position.z = 0.16;
  xrHeadsetGroup.add(visorFace);

  for (const px of [-0.18, 0, 0.18]) {
    const pill = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.14, 0.035), darkSlate);
    pill.position.set(px, 0, 0.17);
    xrHeadsetGroup.add(pill);
  }

  // Dark Facial Interface Cushion & Rigid Side Strap Arms
  const cushion = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.28, 0.12), darkSlate);
  cushion.position.z = -0.18;
  xrHeadsetGroup.add(cushion);

  for (const sx of [-0.34, 0.34]) {
    const strap = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.09, 0.56), matteWhite);
    strap.position.set(sx, 0, -0.2);
    xrHeadsetGroup.add(strap);
  }
  const backStrap = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.1, 0.05), matteWhite);
  backStrap.position.set(0, 0, -0.46);
  xrHeadsetGroup.add(backStrap);

  const xrIntPos = new THREE.Vector3(2.75, 0, 1.35);
  const xrStdPos = new THREE.Vector3(3.55, 0, 1.75);
  xrGroup.position.copy(xrIntPos);
  xrGroup.rotation.y = -0.22;
  targetScene.add(xrGroup);
  stationRigs.push({
    key: 'xr',
    group: xrGroup,
    integratedPos: xrIntPos,
    standalonePos: xrStdPos,
    plinthRingMat: xrPlinth.ringMat,
    labelAnchorOffset: new THREE.Vector3(0, 1.55, 0),
  });

  // ─── 6. SHOP FLOOR STRIP ALONG FRONT EDGE: PLCs, Edge GPUs, Conveyors ───────
  const stripPlinth = new THREE.Mesh(
    new THREE.BoxGeometry(7.2, 0.12, 1.05),
    new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.55, metalness: 0.15 }),
  );
  stripPlinth.position.set(0, 0.06, 3.15);
  stripPlinth.receiveShadow = true;
  targetScene.add(stripPlinth);

  // Unit 1: PLCs Rack (Front-Left)
  const plcUnit = new THREE.Group();
  plcUnit.position.set(-2.25, 0.12, 3.15);
  const plcChassis = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.44, 0.52), darkSlate);
  plcChassis.position.y = 0.22;
  plcChassis.castShadow = true;
  plcUnit.add(plcChassis);
  for (let m = 0; m < 5; m++) {
    const mod = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.36, 0.06), brushedAlum);
    mod.position.set(-0.42 + m * 0.21, 0.22, 0.26);
    plcUnit.add(mod);
    const led = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.04, 0.03), greenLed);
    led.position.set(-0.42 + m * 0.21, 0.34, 0.29);
    plcUnit.add(led);
  }
  targetScene.add(plcUnit);
  shopAnchors.set('shop-plc', plcUnit);

  // Unit 2: Edge GPUs Appliance (Front-Center)
  const gpuUnit = new THREE.Group();
  gpuUnit.position.set(0, 0.12, 3.15);
  const gpuBox = new THREE.Mesh(new THREE.BoxGeometry(1.24, 0.38, 0.58), brushedAlum);
  gpuBox.position.y = 0.19;
  gpuBox.castShadow = true;
  gpuUnit.add(gpuBox);
  const gpuFront = new THREE.Mesh(new THREE.BoxGeometry(1.12, 0.24, 0.04), darkSlate);
  gpuFront.position.set(0, 0.19, 0.29);
  gpuUnit.add(gpuFront);
  const gpuBar = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.04, 0.03), taikishaBlue);
  gpuBar.position.set(0, 0.19, 0.31);
  gpuUnit.add(gpuBar);
  targetScene.add(gpuUnit);
  shopAnchors.set('shop-gpu', gpuUnit);

  // Unit 3: Conveyors Drive Module (Front-Right)
  const convUnit = new THREE.Group();
  convUnit.position.set(2.25, 0.12, 3.15);
  const cBed = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.2, 0.52), brushedAlum);
  cBed.position.y = 0.16;
  cBed.castShadow = true;
  convUnit.add(cBed);
  const cTrack = new THREE.Mesh(new THREE.BoxGeometry(1.26, 0.04, 0.38), beltMat);
  cTrack.position.y = 0.27;
  convUnit.add(cTrack);
  shopConveyorBlock = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.16, 0.22), taikishaBlue);
  shopConveyorBlock.position.set(0, 0.37, 0);
  shopConveyorBlock.castShadow = true;
  convUnit.add(shopConveyorBlock);
  targetScene.add(convUnit);
  shopAnchors.set('shop-conv', convUnit);

  // Clean metallic floor bus ties connecting Front Shop-Floor Strip underneath the stations
  shopBusGroup = new THREE.Group();
  const tieMat = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1,
    roughness: 0.45,
    metalness: 0.45,
  });
  const tiePositions: Array<[number, number, number, number]> = [
    [-2.25, 2.25, 0.09, 1.3],
    [0, 1.65, 0.09, 2.4],
    [2.25, 2.25, 0.09, 1.3],
  ];
  tiePositions.forEach(([x, z, w, l]) => {
    const tie = new THREE.Mesh(new THREE.BoxGeometry(w, 0.025, l), tieMat);
    tie.position.set(x, 0.015, z);
    shopBusGroup?.add(tie);
  });
  targetScene.add(shopBusGroup);

  // ─── 7. RESTRAINED MCP OPTICAL FLOOR CONDUITS (Center i-Assist <-> 4 Stations) ──
  const conduitTargets: Array<{ target: StationKey; end: THREE.Vector3; mid: THREE.Vector3 }> = [
    { target: 'i-tips', end: tipsIntPos, mid: new THREE.Vector3(-1.35, 0.035, -1.05) },
    { target: 'i-vision', end: visionIntPos, mid: new THREE.Vector3(1.35, 0.035, -1.05) },
    { target: 'physical-ai', end: physIntPos, mid: new THREE.Vector3(-1.35, 0.035, 0.72) },
    { target: 'xr', end: xrIntPos, mid: new THREE.Vector3(1.35, 0.035, 0.72) },
  ];

  conduitTargets.forEach(({ target, end, mid }) => {
    const start = new THREE.Vector3(assistIntPos.x, 0.035, assistIntPos.z);
    const finish = new THREE.Vector3(end.x, 0.035, end.z);
    const curve = new THREE.CatmullRomCurve3([start, mid, finish]);

    // Metallic floor channel shell
    const shellGeo = new THREE.TubeGeometry(curve, 32, 0.068, 8, false);
    const channelMat = new THREE.MeshStandardMaterial({
      color: 0xcbd5e1,
      roughness: 0.35,
      metalness: 0.55,
      transparent: true,
      opacity: 0.85,
    });
    const shell = new THREE.Mesh(shellGeo, channelMat);
    shell.scale.y = 0.38;
    targetScene.add(shell);

    // Optical core filament (ONLY active path lights up cleanly in #2678C5)
    const coreGeo = new THREE.TubeGeometry(curve, 32, 0.028, 8, false);
    const glowMat = new THREE.MeshStandardMaterial({
      color: 0x94a3b8,
      emissive: 0x2678c5,
      emissiveIntensity: 0,
      roughness: 0.25,
      transparent: true,
      opacity: 0.45,
    });
    const core = new THREE.Mesh(coreGeo, glowMat);
    core.position.y = 0.02;
    targetScene.add(core);

    // 3 Traveling Optical Signal Pulses per Conduit
    const pulses: THREE.Mesh[] = [];
    const pulseGeo = new THREE.SphereGeometry(0.072, 14, 14);
    const pulseMat = new THREE.MeshBasicMaterial({ color: 0x2678c5 });
    for (let p = 0; p < 3; p++) {
      const pulse = new THREE.Mesh(pulseGeo, pulseMat);
      pulse.visible = false;
      targetScene.add(pulse);
      pulses.push(pulse);
    }

    conduitRigs.push({
      target,
      curve,
      channelMat,
      glowMat,
      pulses,
    });
  });
}

function initThreeScene(): void {
  const host = stageHostRef.value;
  const mount = canvasMountRef.value;
  if (!host || !mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    const width = Math.max(1, Math.floor(host.clientWidth || 720));
    const height = Math.max(1, Math.floor(host.clientHeight || 520));

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf8fafc);

    camera = new THREE.PerspectiveCamera(36, width / height, 0.1, 80);
    camera.position.copy(computeResponsiveCameraPos(width / height, width));
    camera.lookAt(DEFAULT_TARGET);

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
    renderer.toneMappingExposure = 1.08;

    pmremGenerator = new THREE.PMREMGenerator(renderer);
    envRenderTarget = pmremGenerator.fromScene(new RoomEnvironment(), 0.04);
    scene.environment = envRenderTarget.texture;

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    // Bright, crisp industrial CAD studio lighting
    scene.add(new THREE.HemisphereLight(0xffffff, 0xcbd5e1, 1.18));
    scene.add(new THREE.AmbientLight(0xffffff, 0.35));

    const keyLight = new THREE.DirectionalLight(0xffffff, 1.35);
    keyLight.position.set(6.5, 11.5, 7.2);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.near = 2;
    keyLight.shadow.camera.far = 28;
    keyLight.shadow.camera.left = -7.5;
    keyLight.shadow.camera.right = 7.5;
    keyLight.shadow.camera.top = 7.5;
    keyLight.shadow.camera.bottom = -7.5;
    keyLight.shadow.bias = -0.0004;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xdbeafe, 0.65);
    fillLight.position.set(-7.0, 6.0, -5.0);
    scene.add(fillLight);

    buildEcosystemScene(scene);

    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enableZoom = false;
    controls.enablePan = false;
    controls.minPolarAngle = 0.38;
    controls.maxPolarAngle = Math.PI / 2.28;
    controls.target.copy(DEFAULT_TARGET);
    controls.update();

    controls.addEventListener('start', () => {
      resettingCamera = false;
    });

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !camera || !renderer || !scene || disposed) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setPixelRatio(getRecommendedPixelRatio());
      renderer.setSize(w, h, false);
      if (w < 640 && !resettingCamera) {
        camera.position.copy(computeResponsiveCameraPos(w / h, w));
      }
      renderer.render(scene, camera);
    });
    resizeObserver.observe(host);

    if (typeof IntersectionObserver !== 'undefined') {
      intersectionObserver = new IntersectionObserver(
        (entries) => {
          isVisible = entries[0]?.isIntersecting ?? true;
        },
        { threshold: 0.04 },
      );
      intersectionObserver.observe(host);
    }

    const clock = new THREE.Clock();
    const reduced = prefersReducedMotionNow();
    const projVec = new THREE.Vector3();
    let autoCycleAccum = 0;

    const animate = () => {
      if (disposed) return;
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

      // Smoothly transition between Integrated Hub and physically separated Autonomous Standalone Islands
      stationRigs.forEach((rig) => {
        const dest = isStandalone ? rig.standalonePos : rig.integratedPos;
        rig.group.position.lerp(dest, Math.min(1, dt * 5.2));

        const highlighted = isStandalone
          ? activeStandaloneId.value === rig.key
          : rig.key === 'i-assist' || rig.key === activeTarget;

        const targetEmissive = highlighted ? 0.55 : 0;
        rig.plinthRingMat.emissiveIntensity +=
          (targetEmissive - rig.plinthRingMat.emissiveIntensity) * Math.min(1, dt * 7);
        rig.plinthRingMat.color.setHex(highlighted ? 0x2678c5 : 0xcbd5e1);
      });

      // Restrained MCP Floor Conduits: Turn off cleanly in Standalone Mode, illuminate ONLY active path in Integrated Mode
      conduitRigs.forEach((conduit) => {
        const isActivePath = !isStandalone && conduit.target === activeTarget;
        const targetShellOp = isStandalone ? 0.08 : isActivePath ? 0.95 : 0.45;
        const targetGlowOp = isStandalone ? 0.0 : isActivePath ? 1.0 : 0.22;
        const targetEmissive = isActivePath ? 1.15 : 0;

        conduit.channelMat.opacity += (targetShellOp - conduit.channelMat.opacity) * Math.min(1, dt * 6);
        conduit.glowMat.opacity += (targetGlowOp - conduit.glowMat.opacity) * Math.min(1, dt * 6);
        conduit.glowMat.emissiveIntensity +=
          (targetEmissive - conduit.glowMat.emissiveIntensity) * Math.min(1, dt * 7);
        conduit.glowMat.color.setHex(isActivePath ? 0x2678c5 : 0x94a3b8);

        conduit.pulses.forEach((pulse, pIdx) => {
          pulse.visible = isActivePath && !reduced;
          if (pulse.visible) {
            // Bidirectional traveling optical pulses along the active MCP conduit
            const phase = (elapsed * 0.58 + pIdx * 0.333) % 1;
            const t = pIdx % 2 === 0 ? phase : 1 - phase;
            conduit.curve.getPointAt(t, pulse.position);
            pulse.position.y += 0.055;
          }
        });
      });

      if (shopBusGroup) {
        shopBusGroup.visible = !isStandalone;
      }

      // Subtle industrial motion on hardware stations
      if (!reduced) {
        if (assistCoreRing) {
          const mat = assistCoreRing.material as THREE.MeshStandardMaterial;
          mat.emissiveIntensity = isStandalone ? 0.25 : 0.65 + Math.sin(elapsed * 2.8) * 0.22;
        }

        // i-Vision conveyor parts gliding beneath camera gantry
        visionParts.forEach((part, idx) => {
          const x = (((elapsed * 0.42 + idx * 0.66) % 1.98) - 0.99);
          part.position.x = x;
        });
        if (visionScannerMat) {
          const visionActive = !isStandalone && activeTarget === 'i-vision';
          visionScannerMat.opacity = visionActive
            ? 0.22 + Math.sin(elapsed * 5) * 0.06
            : 0.1;
        }

        // Physical AI 6-axis robotic arm picking synchronized with precision conveyor
        if (robotBaseJoint && robotShoulderJoint && robotElbowJoint && robotConveyorBox) {
          const cycle = Math.sin(elapsed * 1.15);
          robotBaseJoint.rotation.y = cycle * 0.48;
          robotShoulderJoint.rotation.x = 0.22 + Math.cos(elapsed * 1.15) * 0.18;
          robotElbowJoint.rotation.x = 0.24 - Math.cos(elapsed * 1.15) * 0.22;
          robotConveyorBox.position.x = 0.12 + Math.sin(elapsed * 1.15) * 0.55;
        }

        // XR headset subtle display hover
        if (xrHeadsetGroup) {
          xrHeadsetGroup.position.y = 0.76 + Math.sin(elapsed * 1.5) * 0.025;
        }

        // Shop floor conveyor strip motion
        if (shopConveyorBlock) {
          shopConveyorBlock.position.x = Math.sin(elapsed * 1.1) * 0.42;
        }
      }

      if (resettingCamera) {
        camera.position.lerp(targetCamPos, Math.min(1, dt * 6));
        controls.target.lerp(DEFAULT_TARGET, Math.min(1, dt * 6));
        if (camera.position.distanceTo(targetCamPos) < 0.04) {
          resettingCamera = false;
        }
      }

      controls.update();
      renderer.render(scene, camera);

      // Project crisp HTML label anchors
      for (const lbl of projectedLabels) {
        if (lbl.id === 'shop-plc' || lbl.id === 'shop-gpu' || lbl.id === 'shop-conv') {
          const obj = shopAnchors.get(lbl.id);
          if (!obj) continue;
          projVec.copy(obj.position);
          projVec.y += 0.62;
        } else {
          const rig = stationRigs.find((r) => r.key === lbl.id);
          if (!rig) continue;
          projVec.copy(rig.group.position).add(rig.labelAnchorOffset);
        }
        projVec.project(camera);
        lbl.visible = projVec.z >= -1 && projVec.z <= 1;
        lbl.x = (projVec.x * 0.5 + 0.5) * 100;
        lbl.y = (-projVec.y * 0.5 + 0.5) * 100;
      }
    };

    animate();
  } catch {
    webglSupported.value = false;
  }
}

onMounted(() => {
  initThreeScene();
});

onUnmounted(() => {
  disposed = true;
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  resizeObserver?.disconnect();
  intersectionObserver?.disconnect();
  controls?.dispose();
  envRenderTarget?.dispose();
  pmremGenerator?.dispose();
  if (scene) disposeObjectTree(scene);
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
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
          <h2 class="font-display text-2xl sm:text-4xl lg:text-[2.75rem] font-bold tracking-[-0.03em] leading-[1.08] text-[#0F172A]">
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
            class="px-3.5 sm:px-4 py-2 rounded-lg text-xs sm:text-sm font-semibold transition-all duration-200 cursor-pointer"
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
            class="px-3.5 sm:px-4 py-2 rounded-lg text-xs sm:text-sm font-semibold transition-all duration-200 cursor-pointer"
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

      <!-- Spacious Full-Width Industrial CAD Ecosystem Card: Left 65% Interactive 3D Stage | Right 35% Panel -->
      <div
        data-anim="stage"
        class="w-full max-w-[1440px] mx-auto rounded-3xl bg-white border border-slate-200 overflow-hidden shadow-[0_24px_56px_-28px_rgba(15,23,42,0.14)] flex flex-col lg:flex-row"
      >
        <!-- LEFT 65%: Full-Scale Interactive 3D CAD Studio Ecosystem -->
        <div
          ref="stageHostRef"
          class="relative w-full lg:w-[65%] aspect-[16/10] h-[220px] sm:h-[270px] lg:aspect-auto lg:h-[580px] xl:h-[620px] bg-[#F8FAFC] overflow-hidden select-none touch-pan-y lg:touch-none"
        >
          <div
            v-if="webglSupported"
            ref="canvasMountRef"
            class="w-full h-full cursor-grab active:cursor-grabbing"
            role="img"
            aria-label="Interactive 3D i-Assist MCP Ecosystem showing i-TIPS, i-Vision, Physical AI, XR, and shop-floor PLCs"
          />

          <!-- Clean SVG Fallback if WebGL Unavailable -->
          <div v-else class="w-full h-full flex items-center justify-center p-6 text-center text-sm text-[#475569]">
            Interactive 3D CAD Ecosystem requires WebGL support.
          </div>

          <!-- Subtle Top-Right Reset View Control (Zero AI Buzzword Pills) -->
          <div class="absolute top-3 right-3 z-20 flex items-center gap-2">
            <span class="hidden sm:inline-flex items-center rounded-lg bg-white/90 border border-slate-200 px-2.5 py-1 text-[11px] font-medium text-[#64748B]">
              Drag to orbit
            </span>
            <button
              type="button"
              class="rounded-lg bg-white/95 border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-[#334155] hover:border-[#2678C5] hover:text-[#2678C5] shadow-2xs transition-colors cursor-pointer"
              @click="resetCameraView"
            >
              Reset View
            </button>
          </div>

          <!-- Clean Projected 3D Station Labels (Desktop & Tablet — Hidden on Tiny Phones to Avoid Crowding) -->
          <div class="pointer-events-none hidden sm:block absolute inset-0 z-10 overflow-hidden">
            <div
              v-for="lbl in projectedLabels"
              :key="lbl.id"
              v-show="lbl.visible"
              class="absolute -translate-x-1/2 -translate-y-1/2 transition-colors duration-200"
              :style="{ left: `${lbl.x.toFixed(1)}%`, top: `${lbl.y.toFixed(1)}%` }"
            >
              <!-- Shop Floor Hardware Strip Badges -->
              <span
                v-if="!lbl.subtitle"
                class="inline-block rounded-md bg-white/92 border border-slate-200/90 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#475569] shadow-2xs whitespace-nowrap"
              >
                {{ lbl.title }}
              </span>

              <!-- Primary Platform Station Labels -->
              <div
                v-else
                class="rounded-lg px-2.5 py-1 border shadow-xs backdrop-blur-xs whitespace-nowrap text-center transition-all duration-200"
                :class="
                  isNodeHighlighted(lbl.id)
                    ? 'bg-[#2678C5] border-[#2678C5] text-white'
                    : 'bg-white/92 border-slate-200/90 text-[#0F172A]'
                "
              >
                <span class="block font-display text-[11px] font-bold leading-tight">
                  {{ lbl.title }}
                </span>
                <span
                  class="block font-sans text-[9px] font-medium leading-tight"
                  :class="isNodeHighlighted(lbl.id) ? 'text-sky-100' : 'text-[#64748B]'"
                >
                  {{ lbl.subtitle }}
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- RIGHT 35%: Interactive MCP Command Panel / Standalone Deployment Breakdown -->
        <div class="w-full lg:w-[35%] border-t lg:border-t-0 lg:border-l border-slate-200 bg-white p-4 sm:p-6 flex flex-col justify-between gap-4">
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
