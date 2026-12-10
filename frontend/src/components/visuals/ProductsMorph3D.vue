<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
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
}

const props = withDefaults(defineProps<Props>(), {
  scrubProgress: 0,
});

interface HudMeta {
  index: string;
  hudTitle: string;
  hudTag: string;
  accentHex: string;
  accentSoft: string;
  detailLine: string;
}

const HUD_BY_PRODUCT: Record<MorphProductId, HudMeta> = {
  'i-tips': {
    index: '01',
    hudTitle: '01 · SCADA TELEMETRY RIG',
    hudTag: 'OPC-UA · LIVE OEE',
    accentHex: '#2678C5',
    accentSoft: 'rgba(38, 120, 197, 0.12)',
    detailLine: 'PLC RACKS · LIVE OEE BARS · OPC-UA CONDUITS',
  },
  'i-vision': {
    index: '02',
    hudTitle: '02 · MACHINE-VISION RIG',
    hudTag: 'AI STUDIO · MULTI-CAM',
    accentHex: '#4F46E5',
    accentSoft: 'rgba(79, 70, 229, 0.12)',
    detailLine: 'SCAN FRUSTUM · 3D BOUNDING BOX · NEURAL PLANES',
  },
  'i-assist': {
    index: '03',
    hudTitle: '03 · AIR-GAPPED EDGE-AI CORE',
    hudTag: 'EN · हिन्दी · 日本語',
    accentHex: '#0D9488',
    accentSoft: 'rgba(13, 148, 136, 0.12)',
    detailLine: 'LOCAL COMPUTE CUBE · AIR-GAP SHIELD · VOICE RINGS',
  },
};

const activeHud = computed(() => HUD_BY_PRODUCT[props.activeProduct]);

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
let tipsGroup: THREE.Group | null = null;
let visionGroup: THREE.Group | null = null;
let assistGroup: THREE.Group | null = null;

// Model 1 (i-TIPS) animated refs
const oeeBars: Array<{ mesh: THREE.Mesh; cap: THREE.Mesh; baseH: number; phase: number }> = [];
const tipsLeds: THREE.Mesh[] = [];
const tipsConduitBeads: Array<{ mesh: THREE.Mesh; start: THREE.Vector3; end: THREE.Vector3; phase: number }> = [];

// Model 2 (i-Vision) animated refs
let visionPartGroup: THREE.Group | null = null;
let visionBBox: THREE.LineSegments | null = null;
let visionScanPlane: THREE.Mesh | null = null;
const visionNeuralPlanes: THREE.Mesh[] = [];
const visionConveyorRollers: THREE.Mesh[] = [];

// Model 3 (i-Assist) animated refs
let assistCubeCore: THREE.Mesh | null = null;
let assistAirGapRing: THREE.Group | null = null;
const assistWaveRings: Array<{ line: THREE.LineLoop; baseRadius: number; phase: number }> = [];
const assistLangSprites: Array<{ sprite: THREE.Sprite; angleOffset: number; radius: number; baseY: number }> = [];

// Smooth cross-fade morph weights
const weights = { tips: 1, vision: 0, assist: 0 };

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
  if (e.button !== 0) return;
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
    dragPitch = Math.max(-0.42, Math.min(0.42, dragPitch + dy * 0.006));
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
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.LineSegments | THREE.LineLoop | THREE.Sprite;
    const mat = anyObj.material;
    if (!mat) return;
    const mats = Array.isArray(mat) ? mat : [mat];
    for (const m of mats) {
      const baseOp = typeof m.userData.baseOpacity === 'number' ? m.userData.baseOpacity : 1;
      m.opacity = baseOp * alpha;
    }
  });
}

function addBoxWithEdges(
  parent: THREE.Object3D,
  w: number,
  h: number,
  d: number,
  x: number,
  y: number,
  z: number,
  fillColor: number,
  fillOpacity: number,
  edgeColor: number,
  edgeOpacity = 0.72,
): THREE.Mesh {
  const geo = new THREE.BoxGeometry(w, h, d);
  const mat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: fillColor,
      roughness: 0.34,
      metalness: 0.2,
    }),
    fillOpacity,
  );
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.set(x, y, z);
  parent.add(mesh);

  const edgeMat = registerOpacity(new THREE.LineBasicMaterial({ color: edgeColor }), edgeOpacity);
  mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo), edgeMat));
  return mesh;
}

function createLanguageBadgeTexture(label: string, sub: string): THREE.CanvasTexture {
  const w = 180;
  const h = 92;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, w, h);
    // Crisp pill card
    const r = 22;
    ctx.beginPath();
    ctx.moveTo(r + 4, 6);
    ctx.lineTo(w - r - 4, 6);
    ctx.quadraticCurveTo(w - 4, 6, w - 4, r + 6);
    ctx.lineTo(w - 4, h - r - 6);
    ctx.quadraticCurveTo(w - 4, h - 6, w - r - 4, h - 6);
    ctx.lineTo(r + 4, h - 6);
    ctx.quadraticCurveTo(4, h - 6, 4, h - r - 6);
    ctx.lineTo(4, r + 6);
    ctx.quadraticCurveTo(4, 6, r + 4, 6);
    ctx.closePath();

    ctx.fillStyle = 'rgba(255, 255, 255, 0.96)';
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = '#0D9488';
    ctx.stroke();

    // Accent dot
    ctx.beginPath();
    ctx.arc(28, h / 2 - 8, 5, 0, Math.PI * 2);
    ctx.fillStyle = '#0D9488';
    ctx.fill();

    // Main glyph
    ctx.fillStyle = '#0F172A';
    ctx.font = '700 32px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, w / 2 + 8, h / 2 - 8);

    // Subtitle
    ctx.fillStyle = '#0D9488';
    ctx.font = '600 14px "JetBrains Mono", monospace';
    ctx.fillText(sub, w / 2 + 4, h - 20);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

/**
 * MODEL 01 · i-TIPS (SCADA Telemetry & Plant Control Rig)
 * Multi-tier translucent PLC/server racks + live animated 3D OEE bars + OPC-UA signal conduits + equipment nodes.
 */
function buildTipsScadaRig(): THREE.Group {
  const group = new THREE.Group();
  group.position.y = -0.32;
  group.rotation.y = -Math.PI * 0.22;

  oeeBars.length = 0;
  tipsLeds.length = 0;
  tipsConduitBeads.length = 0;

  // Isometric architectural base platform
  addBoxWithEdges(group, 4.1, 0.16, 3.3, 0, -0.58, 0, 0xeef3f9, 0.96, 0x94a3b8, 0.55);

  // Two multi-tier translucent industrial PLC / SCADA server racks in back
  const rackXs = [-1.22, 1.22];
  rackXs.forEach((rx, rIdx) => {
    // Rack outer translucent chassis
    addBoxWithEdges(group, 1.08, 2.08, 0.92, rx, 0.54, -0.78, 0x2678c5, 0.16, 0x2678c5, 0.85);

    // 4 Stacked PLC/Server blade tiers inside each rack
    for (let tier = 0; tier < 4; tier += 1) {
      const ty = -0.22 + tier * 0.48;
      addBoxWithEdges(group, 0.92, 0.26, 0.76, rx, ty, -0.78, 0x0f172a, 0.86, 0x38bdf8, 0.55);

      // Pulsing equipment status LED node on rack front face
      const ledMat = registerOpacity(
        new THREE.MeshBasicMaterial({
          color: tier === 3 && rIdx === 1 ? 0x38bdf8 : tier % 2 === 0 ? 0x38bdf8 : 0x22c55e,
        }),
        0.95,
      );
      const led = new THREE.Mesh(new THREE.SphereGeometry(0.052, 12, 12), ledMat);
      led.position.set(rx + 0.3, ty, -0.37);
      group.add(led);
      tipsLeds.push(led);
    }
  });

  // Central Plant Telemetry Pedestal with 5 Live Animated 3D OEE / Runtime Bars
  addBoxWithEdges(group, 2.45, 0.14, 1.25, 0, -0.42, 0.72, 0xffffff, 0.96, 0x2678c5, 0.65);

  const barConfigs = [
    { x: -0.84, baseH: 0.92, color: 0x2678c5, phase: 0.0 },
    { x: -0.42, baseH: 1.38, color: 0x2678c5, phase: 1.1 },
    { x: 0.0, baseH: 1.62, color: 0x38bdf8, phase: 2.1 },
    { x: 0.42, baseH: 1.22, color: 0x2678c5, phase: 3.0 },
    { x: 0.84, baseH: 1.46, color: 0x0284c7, phase: 4.1 },
  ];

  barConfigs.forEach((cfg) => {
    const barGeo = new THREE.BoxGeometry(0.26, 1, 0.26);
    const barMat = registerOpacity(
      new THREE.MeshStandardMaterial({
        color: cfg.color,
        emissive: cfg.color,
        emissiveIntensity: 0.18,
        roughness: 0.28,
        metalness: 0.18,
      }),
      0.86,
    );
    const mesh = new THREE.Mesh(barGeo, barMat);
    mesh.position.set(cfg.x, -0.35 + cfg.baseH / 2, 0.72);
    mesh.scale.y = cfg.baseH;
    group.add(mesh);

    const capMat = registerOpacity(new THREE.MeshBasicMaterial({ color: 0x38bdf8 }), 0.96);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.045, 0.28), capMat);
    cap.position.set(cfg.x, -0.35 + cfg.baseH + 0.03, 0.72);
    group.add(cap);

    oeeBars.push({ mesh, cap, baseH: cfg.baseH, phase: cfg.phase });
  });

  // Glowing OPC-UA Signal Conduits linking both PLC racks to the central telemetry deck
  const conduitRoutes: Array<[THREE.Vector3, THREE.Vector3]> = [
    [new THREE.Vector3(-1.22, -0.36, -0.28), new THREE.Vector3(-0.62, -0.36, 0.35)],
    [new THREE.Vector3(1.22, -0.36, -0.28), new THREE.Vector3(0.62, -0.36, 0.35)],
    [new THREE.Vector3(-0.68, 0.75, -0.78), new THREE.Vector3(0.68, 0.75, -0.78)],
    [new THREE.Vector3(-0.68, 0.25, -0.78), new THREE.Vector3(0.68, 0.25, -0.78)],
  ];

  const beadGeo = new THREE.SphereGeometry(0.068, 12, 12);
  conduitRoutes.forEach(([start, end], idx) => {
    const lineGeo = new THREE.BufferGeometry().setFromPoints([start, end]);
    const lineMat = registerOpacity(new THREE.LineBasicMaterial({ color: 0x2678c5 }), 0.78);
    group.add(new THREE.Line(lineGeo, lineMat));

    const beadMat = registerOpacity(new THREE.MeshBasicMaterial({ color: 0x38bdf8 }), 0.98);
    const bead = new THREE.Mesh(beadGeo, beadMat);
    group.add(bead);
    tipsConduitBeads.push({ mesh: bead, start, end, phase: idx * 0.27 });
  });

  return group;
}

/**
 * MODEL 02 · i-Vision (Machine-Vision Camera & Detection Rig)
 * Industrial camera + translucent indigo scan frustum + conveyor rail + inspected part + 3D bounding box + neural planes.
 */
function buildVisionCameraRig(): THREE.Group {
  const group = new THREE.Group();
  group.position.y = -0.24;
  group.rotation.y = -Math.PI * 0.2;

  visionNeuralPlanes.length = 0;
  visionConveyorRollers.length = 0;

  // Base Conveyor Frame & Guide Rails
  addBoxWithEdges(group, 4.3, 0.18, 1.38, 0, -0.68, 0.15, 0xe2e8f0, 0.96, 0x64748b, 0.55);
  addBoxWithEdges(group, 4.3, 0.12, 0.08, 0, -0.53, 0.8, 0x0f172a, 0.9, 0x4f46e5, 0.5);
  addBoxWithEdges(group, 4.3, 0.12, 0.08, 0, -0.53, -0.5, 0x0f172a, 0.9, 0x4f46e5, 0.5);

  // Conveyor rollers
  const rollerGeo = new THREE.CylinderGeometry(0.065, 0.065, 1.18, 14);
  const rollerMat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.35, metalness: 0.55 }),
    0.92,
  );
  for (let i = -5; i <= 5; i += 1) {
    const roller = new THREE.Mesh(rollerGeo, rollerMat);
    roller.rotation.x = Math.PI / 2;
    roller.position.set(i * 0.38, -0.56, 0.15);
    group.add(roller);
    visionConveyorRollers.push(roller);
  }

  // Inspected Industrial Part on Conveyor + Live 3D Wireframe Bounding Box
  visionPartGroup = new THREE.Group();
  visionPartGroup.position.set(0, -0.26, 0.15);
  group.add(visionPartGroup);

  addBoxWithEdges(visionPartGroup, 0.78, 0.44, 0.62, 0, 0, 0, 0x1e293b, 0.95, 0x94a3b8, 0.6);
  addBoxWithEdges(visionPartGroup, 0.42, 0.16, 0.38, 0, 0.28, 0, 0x334155, 0.95, 0xc7d2fe, 0.65);

  const bboxGeo = new THREE.EdgesGeometry(new THREE.BoxGeometry(0.98, 0.74, 0.82));
  const bboxMat = registerOpacity(new THREE.LineBasicMaterial({ color: 0x4f46e5 }), 0.96);
  visionBBox = new THREE.LineSegments(bboxGeo, bboxMat);
  visionBBox.position.y = 0.08;
  visionPartGroup.add(visionBBox);

  // Overhead Camera Gantry Mast + Stylized 3D Industrial Machine-Vision Camera
  addBoxWithEdges(group, 0.18, 2.35, 0.18, -1.42, 0.48, -0.56, 0x334155, 0.95, 0x64748b, 0.55);
  addBoxWithEdges(group, 1.62, 0.14, 0.18, -0.68, 1.58, -0.56, 0x334155, 0.95, 0x64748b, 0.55);
  addBoxWithEdges(group, 0.16, 0.14, 0.78, 0, 1.58, -0.2, 0x334155, 0.95, 0x64748b, 0.55);

  // Camera Body
  addBoxWithEdges(group, 0.58, 0.42, 0.54, 0, 1.38, 0.15, 0x0f172a, 0.98, 0x4f46e5, 0.9);
  const lensMesh = new THREE.Mesh(
    new THREE.CylinderGeometry(0.18, 0.22, 0.24, 24),
    registerOpacity(
      new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.2, metalness: 0.7 }),
      0.98,
    ),
  );
  lensMesh.position.set(0, 1.07, 0.15);
  group.add(lensMesh);

  const lensRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.18, 0.025, 10, 28),
    registerOpacity(new THREE.MeshBasicMaterial({ color: 0x6366f1 }), 0.96),
  );
  lensRing.rotation.x = Math.PI / 2;
  lensRing.position.set(0, 0.95, 0.15);
  group.add(lensRing);

  // Translucent Indigo Laser / Vision Scan Frustum (4-Sided Optical Pyramid)
  const frustumGeo = new THREE.ConeGeometry(1.06, 1.52, 4, 1, true);
  const frustumMat = registerOpacity(
    new THREE.MeshBasicMaterial({
      color: 0x4f46e5,
      side: THREE.DoubleSide,
      depthWrite: false,
    }),
    0.15,
  );
  const frustum = new THREE.Mesh(frustumGeo, frustumMat);
  frustum.position.set(0, 0.2, 0.15);
  frustum.rotation.y = Math.PI / 4;
  group.add(frustum);

  const frustumEdges = new THREE.LineSegments(
    new THREE.EdgesGeometry(frustumGeo),
    registerOpacity(new THREE.LineBasicMaterial({ color: 0x6366f1 }), 0.8),
  );
  frustumEdges.position.copy(frustum.position);
  frustumEdges.rotation.copy(frustum.rotation);
  group.add(frustumEdges);

  // Moving Horizontal Optical Laser Scan Plane inside Frustum
  visionScanPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(1.26, 1.06),
    registerOpacity(
      new THREE.MeshBasicMaterial({
        color: 0x818cf8,
        side: THREE.DoubleSide,
        depthWrite: false,
      }),
      0.24,
    ),
  );
  visionScanPlane.rotation.x = Math.PI / 2;
  visionScanPlane.position.set(0, 0.25, 0.15);
  group.add(visionScanPlane);

  // 3 Floating Neural-Layer Inference Planes beside the Camera Rig
  for (let i = 0; i < 3; i += 1) {
    const planeGeo = new THREE.PlaneGeometry(0.86, 0.62);
    const planeMat = registerOpacity(
      new THREE.MeshBasicMaterial({
        color: i === 2 ? 0x38bdf8 : 0x4f46e5,
        side: THREE.DoubleSide,
        depthWrite: false,
      }),
      0.16 + i * 0.05,
    );
    const plane = new THREE.Mesh(planeGeo, planeMat);
    plane.position.set(1.42 + i * 0.24, 0.92 + i * 0.18, -0.32 + i * 0.14);
    plane.rotation.y = -0.45;
    plane.add(
      new THREE.LineSegments(
        new THREE.EdgesGeometry(planeGeo),
        registerOpacity(
          new THREE.LineBasicMaterial({ color: i === 2 ? 0x38bdf8 : 0x6366f1 }),
          0.85,
        ),
      ),
    );
    group.add(plane);
    visionNeuralPlanes.push(plane);
  }

  return group;
}

/**
 * MODEL 03 · i-Assist (100% On-Premise Air-Gapped Edge-AI Core & Voice Waveforms)
 * Isometric compute cube + protective translucent air-gap ring + animated 3D acoustic voice-wave rings + EN/हि/日本語 badges.
 */
function buildAssistEdgeAiRig(): THREE.Group {
  const group = new THREE.Group();
  group.position.y = -0.1;

  assistWaveRings.length = 0;
  assistLangSprites.length = 0;

  // Isometric Local AI Compute Cube (Layered Matte Core + Translucent Teal Glass Housing)
  assistCubeCore = addBoxWithEdges(
    group,
    1.12,
    1.12,
    1.12,
    0,
    0.1,
    0,
    0x0f172a,
    0.96,
    0x14b8a6,
    0.92,
  );
  assistCubeCore.rotation.y = Math.PI * 0.25;

  // Outer Translucent Glass Containment Shell around the compute cube
  const outerShell = addBoxWithEdges(
    group,
    1.46,
    1.46,
    1.46,
    0,
    0.1,
    0,
    0x0d9488,
    0.14,
    0x0d9488,
    0.72,
  );
  outerShell.rotation.y = Math.PI * 0.25;

  // Inner Glowing Emerald Heart
  const heart = new THREE.Mesh(
    new THREE.OctahedronGeometry(0.38, 0),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x0d9488,
        emissive: 0x14b8a6,
        emissiveIntensity: 0.75,
        roughness: 0.2,
      }),
      0.95,
    ),
  );
  heart.position.y = 0.1;
  group.add(heart);

  // Protective Translucent Air-Gap Shield Ring Encircling the Core
  assistAirGapRing = new THREE.Group();
  assistAirGapRing.position.y = 0.1;
  group.add(assistAirGapRing);

  const shieldTorus = new THREE.Mesh(
    new THREE.TorusGeometry(1.78, 0.055, 16, 72),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x0d9488,
        emissive: 0x0d9488,
        emissiveIntensity: 0.22,
        roughness: 0.25,
        metalness: 0.35,
      }),
      0.84,
    ),
  );
  shieldTorus.rotation.x = Math.PI / 2;
  assistAirGapRing.add(shieldTorus);

  // Translucent vertical security barrier band around air-gap perimeter
  const shieldBand = new THREE.Mesh(
    new THREE.CylinderGeometry(1.78, 1.78, 0.42, 48, 1, true),
    registerOpacity(
      new THREE.MeshBasicMaterial({
        color: 0x0d9488,
        side: THREE.DoubleSide,
        depthWrite: false,
      }),
      0.11,
    ),
  );
  assistAirGapRing.add(shieldBand);

  // 12 precision perimeter lock ticks along the air-gap ring
  const tickGeo = new THREE.BoxGeometry(0.06, 0.18, 0.06);
  const tickMat = registerOpacity(new THREE.MeshBasicMaterial({ color: 0x2678c5 }), 0.9);
  for (let i = 0; i < 12; i += 1) {
    const a = (i / 12) * Math.PI * 2;
    const tick = new THREE.Mesh(tickGeo, tickMat);
    tick.position.set(Math.cos(a) * 1.78, 0, Math.sin(a) * 1.78);
    assistAirGapRing.add(tick);
  }

  // 4 Animated Concentric 3D Acoustic Voice-Wave Rings Rippling Horizontally Around Core
  const SEGMENTS = 72;
  for (let rIdx = 0; rIdx < 4; rIdx += 1) {
    const baseRadius = 1.24 + rIdx * 0.38;
    const pts = Array.from({ length: SEGMENTS }, (_, s) => {
      const a = (s / SEGMENTS) * Math.PI * 2;
      return new THREE.Vector3(Math.cos(a) * baseRadius, 0, Math.sin(a) * baseRadius);
    });
    const waveGeo = new THREE.BufferGeometry().setFromPoints(pts);
    const waveMat = registerOpacity(
      new THREE.LineBasicMaterial({ color: rIdx % 2 === 0 ? 0x0d9488 : 0x2678c5 }),
      0.72 - rIdx * 0.11,
    );
    const waveLine = new THREE.LineLoop(waveGeo, waveMat);
    waveLine.position.y = -0.58;
    group.add(waveLine);
    assistWaveRings.push({ line: waveLine, baseRadius, phase: rIdx * 1.15 });
  }

  // Subtle Floating Multilingual Badges (EN · हि · 日本語)
  const langs = [
    { glyph: 'EN', sub: 'ENGLISH', angle: -0.45, y: 1.02 },
    { glyph: 'हि', sub: 'HINDI', angle: 1.75, y: 0.72 },
    { glyph: '日本語', sub: 'JAPANESE', angle: 3.85, y: 0.96 },
  ];

  langs.forEach((item) => {
    const tex = createLanguageBadgeTexture(item.glyph, item.sub);
    const mat = registerOpacity(new THREE.SpriteMaterial({ map: tex, depthWrite: false }), 0.98);
    const sprite = new THREE.Sprite(mat);
    sprite.scale.set(0.92, 0.47, 1);
    group.add(sprite);
    assistLangSprites.push({
      sprite,
      angleOffset: item.angle,
      radius: 2.08,
      baseY: item.y,
    });
  });

  return group;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.LineSegments | THREE.Sprite;
    if (anyObj.geometry) anyObj.geometry.dispose();
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        (m as THREE.SpriteMaterial).map?.dispose();
        m.dispose();
      });
    } else if (mat) {
      (mat as THREE.SpriteMaterial).map?.dispose();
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
    const width = Math.max(1, mount.clientWidth || 560);
    const height = Math.max(1, mount.clientHeight || 480);

    scene = new THREE.Scene();
    scene.background = null;

    camera = new THREE.PerspectiveCamera(36, width / height, 0.1, 60);
    camera.position.set(0, 2.05, 6.75);
    camera.lookAt(0, 0.05, 0);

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

    // Clean MNC Studio Lighting
    scene.add(new THREE.AmbientLight(0xffffff, 1.25));
    const keyLight = new THREE.DirectionalLight(0xf8fafc, 1.45);
    keyLight.position.set(5, 8, 6);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0x38bdf8, 0.65);
    fillLight.position.set(-6, 3, -4);
    scene.add(fillLight);

    morphRoot = new THREE.Group();
    scene.add(morphRoot);

    tipsGroup = buildTipsScadaRig();
    visionGroup = buildVisionCameraRig();
    assistGroup = buildAssistEdgeAiRig();

    morphRoot.add(tipsGroup);
    morphRoot.add(visionGroup);
    morphRoot.add(assistGroup);

    weights.tips = props.activeProduct === 'i-tips' ? 1 : 0;
    weights.vision = props.activeProduct === 'i-vision' ? 1 : 0;
    weights.assist = props.activeProduct === 'i-assist' ? 1 : 0;
    setGroupOpacity(tipsGroup, weights.tips);
    setGroupOpacity(visionGroup, weights.vision);
    setGroupOpacity(assistGroup, weights.assist);

    renderer.render(scene, camera);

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

    const animate = () => {
      if (disposed) return;
      rafId = window.requestAnimationFrame(animate);
      if (!isVisible || !renderer || !scene || !camera || !morphRoot) return;

      const elapsed = clock.getElapsedTime();
      const dt = Math.min(0.05, Math.max(0.001, elapsed - prevElapsed));
      prevElapsed = elapsed;

      const targetTips = props.activeProduct === 'i-tips' ? 1 : 0;
      const targetVision = props.activeProduct === 'i-vision' ? 1 : 0;
      const targetAssist = props.activeProduct === 'i-assist' ? 1 : 0;

      const morphSpeed = reduced ? 1 : 1 - Math.exp(-dt * 5.8);
      weights.tips += (targetTips - weights.tips) * morphSpeed;
      weights.vision += (targetVision - weights.vision) * morphSpeed;
      weights.assist += (targetAssist - weights.assist) * morphSpeed;

      const damp = 1 - Math.exp(-dt * 5.0);
      smoothNx += (pointerNx - smoothNx) * damp;
      smoothNy += (pointerNy - smoothNy) * damp;
      smoothDragYaw += (dragYaw - smoothDragYaw) * damp;
      smoothDragPitch += (dragPitch - smoothDragPitch) * damp;

      if (!reduced) {
        morphRoot.rotation.y =
          Math.sin(elapsed * 0.35) * 0.16 + smoothNx * 0.34 + smoothDragYaw;
        morphRoot.rotation.x = smoothNy * 0.16 + smoothDragPitch;
      }

      // 01 · i-TIPS SCADA Animation
      if (tipsGroup) {
        const s = 0.84 + weights.tips * 0.16;
        tipsGroup.scale.setScalar(s);
        tipsGroup.position.y = -0.32 - (1 - weights.tips) * 0.3;
        setGroupOpacity(tipsGroup, weights.tips);

        if (weights.tips > 0.02 && !reduced) {
          oeeBars.forEach((b) => {
            const h = b.baseH + Math.sin(elapsed * 1.85 + b.phase) * 0.24;
            b.mesh.scale.y = Math.max(0.28, h);
            b.mesh.position.y = -0.35 + b.mesh.scale.y / 2;
            b.cap.position.y = -0.35 + b.mesh.scale.y + 0.03;
          });
          tipsLeds.forEach((led, idx) => {
            const pulse = 0.45 + 0.55 * Math.sin(elapsed * 3.4 + idx * 0.9);
            (led.material as THREE.MeshBasicMaterial).opacity = pulse * weights.tips;
          });
          tipsConduitBeads.forEach((bead) => {
            const u = (((elapsed * 0.48 + bead.phase) % 1) + 1) % 1;
            bead.mesh.position.lerpVectors(bead.start, bead.end, u);
          });
        }
      }

      // 02 · i-Vision Machine-Vision Animation
      if (visionGroup) {
        const s = 0.84 + weights.vision * 0.16;
        visionGroup.scale.setScalar(s);
        visionGroup.position.y = -0.24 - (1 - weights.vision) * 0.3;
        setGroupOpacity(visionGroup, weights.vision);

        if (weights.vision > 0.02 && !reduced) {
          const cycle = (elapsed * 0.22) % 1;
          const partX = -1.75 + cycle * 3.5;
          if (visionPartGroup) {
            visionPartGroup.position.x = partX;
          }
          const inScanZone = Math.abs(partX) < 0.88;
          if (visionBBox) {
            const pulse = inScanZone ? 0.95 : 0.28;
            (visionBBox.material as THREE.LineBasicMaterial).opacity = pulse * weights.vision;
            const bScale = inScanZone ? 1 + Math.sin(elapsed * 7) * 0.02 : 0.96;
            visionBBox.scale.setScalar(bScale);
          }
          if (visionScanPlane) {
            const scanU = 0.5 + Math.sin(elapsed * 2.4) * 0.5;
            visionScanPlane.position.y = -0.3 + scanU * 1.05;
            const planeScale = 0.32 + (1 - scanU) * 0.72;
            visionScanPlane.scale.set(planeScale, planeScale, 1);
          }
          visionConveyorRollers.forEach((r) => {
            r.rotation.z = -elapsed * 2.2;
          });
          visionNeuralPlanes.forEach((plane, idx) => {
            plane.position.y = 0.92 + idx * 0.18 + Math.sin(elapsed * 2.1 + idx * 0.85) * 0.05;
          });
        }
      }

      // 03 · i-Assist Air-Gapped Edge-AI Core & Voice Waveforms Animation
      if (assistGroup) {
        const s = 0.84 + weights.assist * 0.16;
        assistGroup.scale.setScalar(s);
        assistGroup.position.y = -0.1 - (1 - weights.assist) * 0.3;
        setGroupOpacity(assistGroup, weights.assist);

        if (weights.assist > 0.02 && !reduced) {
          if (assistCubeCore) {
            assistCubeCore.rotation.y = Math.PI * 0.25 + elapsed * 0.28;
          }
          if (assistAirGapRing) {
            assistAirGapRing.rotation.y = -elapsed * 0.22;
          }
          assistWaveRings.forEach((ring, rIdx) => {
            const attr = ring.line.geometry.getAttribute('position') as THREE.BufferAttribute;
            const count = attr.count;
            for (let k = 0; k < count; k += 1) {
              const a = (k / count) * Math.PI * 2;
              const voiceAmp =
                Math.sin(a * 6 + elapsed * 3.8 + ring.phase) * 0.075 +
                Math.cos(a * 3 - elapsed * 2.5) * 0.045;
              const radialBreath = 1 + Math.sin(elapsed * 2.2 - rIdx * 0.7) * 0.05;
              const r = ring.baseRadius * radialBreath;
              attr.setXYZ(k, Math.cos(a) * r, voiceAmp, Math.sin(a) * r);
            }
            attr.needsUpdate = true;
          });
          assistLangSprites.forEach((badge, idx) => {
            const a = badge.angleOffset + elapsed * 0.22;
            badge.sprite.position.set(
              Math.cos(a) * badge.radius,
              badge.baseY + Math.sin(elapsed * 1.8 + idx * 2.1) * 0.09,
              Math.sin(a) * badge.radius,
            );
          });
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
  oeeBars.length = 0;
  tipsLeds.length = 0;
  tipsConduitBeads.length = 0;
  visionNeuralPlanes.length = 0;
  visionConveyorRollers.length = 0;
  assistWaveRings.length = 0;
  assistLangSprites.length = 0;
});
</script>

<template>
  <div
    ref="hostRef"
    class="relative w-full h-[420px] sm:h-[470px] lg:h-[520px] xl:h-[550px] rounded-[24px] bg-white border border-[#E2E8F0] shadow-[0_22px_54px_-28px_rgba(15,23,42,0.16)] overflow-hidden select-none cursor-grab active:cursor-grabbing"
    @pointerdown="onPointerDown"
    @pointermove="onPointerMove"
    @pointerleave="onPointerLeave"
  >
    <!-- Crisp Architectural Coordinate Grid Backdrop -->
    <div
      class="pointer-events-none absolute inset-0 opacity-70"
      style="
        background-image:
          linear-gradient(to right, rgba(226, 232, 240, 0.75) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(226, 232, 240, 0.75) 1px, transparent 1px);
        background-size: 40px 40px;
      "
      aria-hidden="true"
    />

    <!-- Soft Pillar-Tinted Radial Depth Halo -->
    <div
      class="pointer-events-none absolute inset-0 transition-all duration-500"
      :style="{
        background: `radial-gradient(circle at 50% 52%, ${activeHud.accentSoft} 0%, rgba(244, 247, 251, 0) 64%)`,
      }"
      aria-hidden="true"
    />

    <!-- Precision Corner Engineering Crosshairs (+) -->
    <span class="pointer-events-none absolute top-3.5 left-4 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute top-3.5 right-4 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute bottom-3.5 left-4 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute bottom-3.5 right-4 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>

    <!-- Top Live Monospace HUD Bar -->
    <div class="absolute top-4 inset-x-8 z-10 flex items-center justify-between gap-3 pointer-events-none">
      <div class="inline-flex items-center gap-2 rounded-full bg-white/92 backdrop-blur-md border border-[#E2E8F0] px-3 py-1 font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em] text-[#0F172A] shadow-sm">
        <span
          class="w-2 h-2 rounded-full transition-colors duration-300"
          :style="{ backgroundColor: activeHud.accentHex }"
          aria-hidden="true"
        />
        <span>{{ activeHud.hudTitle }}</span>
      </div>

      <span
        class="hidden sm:inline-flex items-center rounded-full bg-[#F4F7FB]/92 border border-[#E2E8F0] px-2.5 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.12em]"
        :style="{ color: activeHud.accentHex }"
      >
        {{ activeHud.hudTag }}
      </span>
    </div>

    <!-- Live WebGL Interactive Product-Specific 3D Canvas -->
    <div
      v-if="webglSupported"
      ref="canvasMountRef"
      class="relative z-[2] w-full h-full"
    />

    <!-- Crisp SVG Geometric Fallback When WebGL Unavailable -->
    <div
      v-else
      class="relative z-[2] w-full h-full flex items-center justify-center p-12"
    >
      <svg viewBox="0 0 260 260" class="w-56 h-56" fill="none" aria-hidden="true">
        <rect x="44" y="64" width="172" height="132" rx="14" :stroke="activeHud.accentHex" stroke-width="1.6" />
        <line x1="76" y1="164" x2="76" y2="108" :stroke="activeHud.accentHex" stroke-width="10" stroke-linecap="round" />
        <line x1="130" y1="164" x2="130" y2="90" :stroke="activeHud.accentHex" stroke-width="10" stroke-linecap="round" />
        <line x1="184" y1="164" x2="184" y2="118" :stroke="activeHud.accentHex" stroke-width="10" stroke-linecap="round" />
      </svg>
    </div>

    <!-- Bottom Technical HUD Footer Strip -->
    <div class="absolute bottom-4 inset-x-8 z-10 flex items-center justify-between gap-3 pointer-events-none font-mono text-[10px] uppercase tracking-[0.14em] text-[#475569]">
      <span class="truncate">{{ activeHud.detailLine }}</span>
      <span class="shrink-0 tabular-nums font-semibold text-[#0F172A]">
        DRAG TO ORBIT · {{ activeHud.index }} / 03
      </span>
    </div>
  </div>
</template>
