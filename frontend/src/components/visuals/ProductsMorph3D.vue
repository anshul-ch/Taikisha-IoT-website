<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import * as THREE from 'three';
import {
  detectWebGLSupport,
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
    hudTitle: '01 · i-TIPS SCADA DIGITAL TWIN',
    hudTag: 'OPC-UA · LIVE OEE 94.6%',
    accentHex: '#2678C5',
    accentSoft: 'rgba(38, 120, 197, 0.12)',
    detailLine: 'PLANT LINE · SENSOR GANTRY · FLOATING HMI ARC',
  },
  'i-vision': {
    index: '02',
    hudTitle: '02 · i-VISION CAMERA RIG',
    hudTag: 'AI STUDIO · MULTI-CAM',
    accentHex: '#4F46E5',
    accentSoft: 'rgba(79, 70, 229, 0.12)',
    detailLine: 'SCAN FRUSTUM · 3D BOUNDING BOX · NEURAL PLANES',
  },
  'i-assist': {
    index: '03',
    hudTitle: '03 · i-ASSIST VOICE & CHAT AI',
    hudTag: 'EN · हिन्दी · 日本語',
    accentHex: '#0D9488',
    accentSoft: 'rgba(13, 148, 136, 0.12)',
    detailLine: 'ACOUSTIC VOICE ORB · AIR-GAP LOCK BASE · MULTILINGUAL',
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

// Model 1 (i-TIPS SCADA Digital Twin) animated refs
const tipsWorkpieces: Array<{ group: THREE.Group; offset: number }> = [];
const tipsRollers: THREE.Mesh[] = [];
const tipsProbeLeds: THREE.Mesh[] = [];
const tipsHealthLights: THREE.Mesh[] = [];
const tipsStreamPulses: Array<{
  mesh: THREE.Mesh;
  curve: THREE.QuadraticBezierCurve3;
  offset: number;
  speed: number;
}> = [];
let tipsWaveLineA: THREE.Line | null = null;
let tipsWaveLineB: THREE.Line | null = null;
let tipsOeeArcRing: THREE.Mesh | null = null;

// Model 2 (i-Vision Camera Rig) animated refs
let visionPartGroup: THREE.Group | null = null;
let visionBBox: THREE.LineSegments | null = null;
let visionScanPlane: THREE.Mesh | null = null;
const visionNeuralPlanes: THREE.Mesh[] = [];
const visionConveyorRollers: THREE.Mesh[] = [];

// Model 3 (i-Assist Voice-AI Orb + Multilingual Holographic Chat Cards) animated refs
const assistOrbRings: Array<{ line: THREE.LineLoop; radius: number; tiltX: number; tiltZ: number; phase: number }> = [];
const assistEqBars: Array<{ mesh: THREE.Mesh; angle: number; phase: number }> = [];
let assistCoreGlowSprite: THREE.Sprite | null = null;
let assistShieldRing: THREE.Group | null = null;
const assistChatCards: Array<{
  group: THREE.Group;
  eqBars: THREE.Mesh[];
  angleOffset: number;
  radius: number;
  baseY: number;
}> = [];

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
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.Line | THREE.LineSegments | THREE.LineLoop | THREE.Sprite;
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
  edgeOpacity = 0.7,
): THREE.Mesh {
  const geo = new THREE.BoxGeometry(w, h, d);
  const mat = registerOpacity(
    new THREE.MeshStandardMaterial({
      color: fillColor,
      roughness: 0.32,
      metalness: 0.24,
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

function createSoftGlowTexture(inner: string, mid: string, outer: string): THREE.CanvasTexture {
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 4, size / 2, size / 2, size / 2);
    grad.addColorStop(0, inner);
    grad.addColorStop(0.4, mid);
    grad.addColorStop(0.75, outer);
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function createScadaHmiArcTexture(): THREE.CanvasTexture {
  const w = 1024;
  const h = 384;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    // Deep translucent SCADA HMI glass panel backdrop
    ctx.fillStyle = 'rgba(11, 17, 30, 0.88)';
    ctx.fillRect(0, 0, w, h);

    // Subtle HMI grid lines
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.14)';
    ctx.lineWidth = 1.5;
    for (let x = 48; x < w; x += 64) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 48; y < h; y += 56) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    // Crisp outer border frame
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.65)';
    ctx.lineWidth = 4;
    ctx.strokeRect(4, 4, w - 8, h - 8);

    // Header bar
    ctx.fillStyle = 'rgba(38, 120, 197, 0.28)';
    ctx.fillRect(4, 4, w - 8, 52);
    ctx.fillStyle = '#38BDF8';
    ctx.font = '700 20px "JetBrains Mono", monospace';
    ctx.fillText('i-TIPS · LIVE SCADA HMI', 28, 37);
    ctx.fillStyle = '#10B981';
    ctx.fillText('● LINE 02 RUNNING  ·  OPC-UA 12ms', w - 410, 37);

    // Left section: Circular OEE Ring Gauge Graphic
    const cx = 165;
    const cy = 224;
    const r = 92;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.25)';
    ctx.lineWidth = 18;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(cx, cy, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * 0.946);
    ctx.strokeStyle = '#38BDF8';
    ctx.lineWidth = 18;
    ctx.lineCap = 'round';
    ctx.stroke();

    ctx.fillStyle = '#F8FAFC';
    ctx.font = '700 40px "Space Grotesk", system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('94.6%', cx, cy + 8);
    ctx.fillStyle = '#94A3B8';
    ctx.font = '600 16px "JetBrains Mono", monospace';
    ctx.fillText('PLANT OEE', cx, cy + 38);

    // Center section: Waveform telemetry pane label
    ctx.textAlign = 'left';
    ctx.fillStyle = '#94A3B8';
    ctx.font = '600 16px "JetBrains Mono", monospace';
    ctx.fillText('BOOTH TEMP & CYCLE WAVEFORM', 320, 102);

    // Subtle baseline for 3D curves hovering right in front of the center zone
    ctx.strokeStyle = 'rgba(38, 120, 197, 0.35)';
    ctx.lineWidth = 2;
    ctx.strokeRect(320, 118, 420, 210);

    // Right section: Machine Health Indicators
    ctx.fillStyle = '#94A3B8';
    ctx.fillText('MACHINE HEALTH', 776, 102);
    const items = [
      { label: 'BOOTH A1', val: 'OK · 68°C', col: '#10B981' },
      { label: 'CONVEYOR', val: 'SYNC · 1.2m/s', col: '#38BDF8' },
      { label: 'OVEN PLC', val: 'NOMINAL', col: '#10B981' },
      { label: 'AIR AHU', val: '99.2% EFF', col: '#38BDF8' },
    ];
    items.forEach((it, idx) => {
      const y = 136 + idx * 52;
      ctx.fillStyle = 'rgba(255, 255, 255, 0.05)';
      ctx.fillRect(776, y - 16, 214, 40);
      ctx.beginPath();
      ctx.arc(794, y + 4, 6, 0, Math.PI * 2);
      ctx.fillStyle = it.col;
      ctx.fill();
      ctx.fillStyle = '#F8FAFC';
      ctx.font = '700 14px "JetBrains Mono", monospace';
      ctx.fillText(it.label, 810, y + 8);
      ctx.fillStyle = it.col;
      ctx.font = '600 12px "JetBrains Mono", monospace';
      ctx.fillText(it.val, 898, y + 8);
    });
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

function createLockBaseDiscTexture(): THREE.CanvasTexture {
  const size = 256;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, size, size);
    const cx = size / 2;
    const cy = size / 2;
    ctx.beginPath();
    ctx.arc(cx, cy, 114, 0, Math.PI * 2);
    ctx.fillStyle = '#0B111E';
    ctx.fill();
    ctx.lineWidth = 6;
    ctx.strokeStyle = '#0D9488';
    ctx.stroke();

    // Inner dashed air-gap ring
    ctx.save();
    ctx.setLineDash([10, 8]);
    ctx.beginPath();
    ctx.arc(cx, cy, 92, 0, Math.PI * 2);
    ctx.lineWidth = 3;
    ctx.strokeStyle = '#38BDF8';
    ctx.stroke();
    ctx.restore();

    // Crisp padlock / shield emblem
    ctx.strokeStyle = '#14B8A6';
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.arc(cx, cy - 18, 22, Math.PI, 0);
    ctx.stroke();
    ctx.fillStyle = '#0D9488';
    ctx.fillRect(cx - 32, cy - 18, 64, 48);
    ctx.fillStyle = '#F8FAFC';
    ctx.beginPath();
    ctx.arc(cx, cy + 4, 7, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#94A3B8';
    ctx.font = '700 16px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText('AIR-GAPPED LAN', cx, cy + 62);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function createMultilingualChatCardTexture(
  langTag: string,
  phrase: string,
  accentHex: string,
): THREE.CanvasTexture {
  const w = 512;
  const h = 216;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, w, h);

    // Translucent glass holographic card with rounded corners + speech tail accent
    const r = 26;
    ctx.beginPath();
    ctx.moveTo(r + 8, 10);
    ctx.lineTo(w - r - 8, 10);
    ctx.quadraticCurveTo(w - 8, 10, w - 8, r + 10);
    ctx.lineTo(w - 8, h - r - 28);
    ctx.quadraticCurveTo(w - 8, h - 28, w - r - 8, h - 28);
    ctx.lineTo(96, h - 28);
    ctx.lineTo(64, h - 4);
    ctx.lineTo(64, h - 28);
    ctx.lineTo(r + 8, h - 28);
    ctx.quadraticCurveTo(8, h - 28, 8, h - r - 28);
    ctx.lineTo(8, r + 10);
    ctx.quadraticCurveTo(8, 10, r + 8, 10);
    ctx.closePath();

    ctx.fillStyle = 'rgba(255, 255, 255, 0.95)';
    ctx.fill();
    ctx.lineWidth = 4;
    ctx.strokeStyle = accentHex;
    ctx.stroke();

    // Language badge pill top-left
    ctx.fillStyle = `${accentHex}1F`;
    ctx.fillRect(28, 28, 198, 36);
    ctx.beginPath();
    ctx.arc(46, 46, 6, 0, Math.PI * 2);
    ctx.fillStyle = accentHex;
    ctx.fill();

    ctx.fillStyle = accentHex;
    ctx.font = '700 18px "JetBrains Mono", monospace';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(langTag, 62, 47);

    // Local encrypted lock marker top-right
    ctx.fillStyle = '#64748B';
    ctx.font = '600 16px "JetBrains Mono", monospace';
    ctx.textAlign = 'right';
    ctx.fillText('LOCAL AI', w - 30, 47);

    // Main Multilingual Query Phrase
    ctx.fillStyle = '#0F172A';
    ctx.font = '700 32px "Plus Jakarta Sans", "Noto Sans Devanagari", "Noto Sans JP", system-ui, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText(phrase, 30, 118);

    // Subtle response footer prompt
    ctx.fillStyle = '#475569';
    ctx.font = '600 16px "JetBrains Mono", monospace';
    ctx.fillText('● VOICE & CHAT READY', 30, 162);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

/**
 * MODEL 01 · i-TIPS (Recognizable Industrial SCADA Digital Twin)
 * Isometric plant floor conveyor line + moving industrial workpieces + arched sensor/paint-booth gantry
 * + upward telemetry pulses + curved translucent floating SCADA HMI display arc with live 3D waveforms & OEE ring.
 */
function buildTipsScadaDigitalTwin(): THREE.Group {
  const group = new THREE.Group();
  group.position.y = -0.35;
  group.rotation.y = -Math.PI * 0.16;

  tipsWorkpieces.length = 0;
  tipsRollers.length = 0;
  tipsProbeLeds.length = 0;
  tipsHealthLights.length = 0;
  tipsStreamPulses.length = 0;

  // 1. Isometric Plant Floor Deck & Conveyor Track
  addBoxWithEdges(group, 4.8, 0.14, 2.25, 0, -0.78, 0.12, 0xeef3f9, 0.98, 0x94a3b8, 0.52);

  // Conveyor Side Rails
  addBoxWithEdges(group, 4.5, 0.16, 0.1, 0, -0.6, 0.62, 0x0f172a, 0.94, 0x2678c5, 0.65);
  addBoxWithEdges(group, 4.5, 0.16, 0.1, 0, -0.6, -0.38, 0x0f172a, 0.94, 0x2678c5, 0.65);

  // Brushed Conveyor Rollers
  const rollerGeo = new THREE.CylinderGeometry(0.06, 0.06, 0.92, 14);
  const rollerMat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.35, metalness: 0.55 }),
    0.94,
  );
  for (let i = -6; i <= 6; i += 1) {
    const roller = new THREE.Mesh(rollerGeo, rollerMat);
    roller.rotation.x = Math.PI / 2;
    roller.position.set(i * 0.34, -0.62, 0.12);
    group.add(roller);
    tipsRollers.push(roller);
  }

  // 3 Stylized Industrial Workpieces Moving Smoothly Along the Plant Line
  for (let i = 0; i < 3; i += 1) {
    const wp = new THREE.Group();
    wp.position.set(-1.6 + i * 1.6, -0.42, 0.12);
    // Workpiece carrier pallet + contoured industrial chassis shell
    addBoxWithEdges(wp, 0.66, 0.08, 0.62, 0, -0.1, 0, 0x334155, 0.96, 0x64748b, 0.5);
    addBoxWithEdges(wp, 0.54, 0.24, 0.44, 0, 0.06, 0, 0xffffff, 0.98, 0x2678c5, 0.65);
    addBoxWithEdges(wp, 0.3, 0.14, 0.38, -0.04, 0.24, 0, 0xe0f2fe, 0.95, 0x2678c5, 0.72);
    group.add(wp);
    tipsWorkpieces.push({ group: wp, offset: i / 3 });
  }

  // 2. Arched Industrial Sensor / Paint-Booth Gantry Over the Conveyor Line
  const gantryX = 0.0;
  // Left & right arch pillars
  addBoxWithEdges(group, 0.28, 1.38, 0.22, gantryX - 0.18, -0.02, -0.66, 0x1e293b, 0.96, 0x2678c5, 0.78);
  addBoxWithEdges(group, 0.28, 1.38, 0.22, gantryX - 0.18, -0.02, 0.9, 0x1e293b, 0.96, 0x2678c5, 0.78);
  // Top arched crown header spanning across the conveyor
  addBoxWithEdges(group, 0.56, 0.24, 1.88, gantryX - 0.18, 0.66, 0.12, 0x0f172a, 0.96, 0x38bdf8, 0.85);
  // Translucent blue booth side glass shields
  addBoxWithEdges(group, 1.15, 0.98, 0.04, gantryX - 0.18, 0.06, -0.66, 0x2678c5, 0.16, 0x38bdf8, 0.6);
  addBoxWithEdges(group, 1.15, 0.98, 0.04, gantryX - 0.18, 0.06, 0.9, 0x2678c5, 0.16, 0x38bdf8, 0.6);

  // Pulsing #2678C5 & Emerald #10B981 Telemetry Probes Mounted Inside Gantry & Trackside
  const probeCoords: Array<[number, number, number, number]> = [
    [gantryX - 0.18, 0.48, -0.34, 0x2678c5],
    [gantryX - 0.18, 0.48, 0.12, 0x10b981],
    [gantryX - 0.18, 0.48, 0.58, 0x38bdf8],
    [-1.45, -0.4, -0.45, 0x10b981],
    [1.45, -0.4, -0.45, 0x2678c5],
  ];
  const ledGeo = new THREE.SphereGeometry(0.065, 14, 14);
  probeCoords.forEach(([px, py, pz, col]) => {
    const probeBody = new THREE.Mesh(
      new THREE.CylinderGeometry(0.055, 0.055, 0.18, 12),
      registerOpacity(
        new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.3, metalness: 0.55 }),
        0.96,
      ),
    );
    probeBody.position.set(px, py + 0.04, pz);
    group.add(probeBody);

    const led = new THREE.Mesh(
      ledGeo,
      registerOpacity(new THREE.MeshBasicMaterial({ color: col }), 0.98),
    );
    led.position.set(px, py - 0.06, pz);
    group.add(led);
    tipsProbeLeds.push(led);
  });

  // 3. Curved Translucent Floating SCADA HMI Display Arc Hovering Above the Line
  const arcRadius = 2.65;
  const arcHeight = 1.12;
  const arcThetaLen = Math.PI * 0.56;
  const arcThetaStart = Math.PI - arcThetaLen / 2;

  const hmiArcGeo = new THREE.CylinderGeometry(
    arcRadius,
    arcRadius,
    arcHeight,
    40,
    1,
    true,
    arcThetaStart,
    arcThetaLen,
  );
  // Flip UV horizontally so inner concave face facing camera reads left-to-right cleanly!
  const uvAttr = hmiArcGeo.getAttribute('uv');
  for (let i = 0; i < uvAttr.count; i += 1) {
    uvAttr.setX(i, 1 - uvAttr.getX(i));
  }
  uvAttr.needsUpdate = true;

  const hmiTex = createScadaHmiArcTexture();
  const hmiMat = registerOpacity(
    new THREE.MeshBasicMaterial({
      map: hmiTex,
      side: THREE.DoubleSide,
    }),
    0.94,
  );
  const hmiArcMesh = new THREE.Mesh(hmiArcGeo, hmiMat);
  hmiArcMesh.position.set(0, 1.48, 2.25);
  group.add(hmiArcMesh);

  // Subtle glowing 3D OEE Ring Gauge accent hovering just in front of left side of HMI arc
  const oeeGeo = new THREE.RingGeometry(0.24, 0.3, 40, 1, Math.PI * 0.5, Math.PI * 1.88);
  tipsOeeArcRing = new THREE.Mesh(
    oeeGeo,
    registerOpacity(
      new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        side: THREE.DoubleSide,
        depthWrite: false,
      }),
      0.92,
    ),
  );
  tipsOeeArcRing.position.set(-0.92, 1.38, -0.18);
  tipsOeeArcRing.rotation.y = 0.34;
  group.add(tipsOeeArcRing);

  // Live Animated 3D Waveform Curves Hovering Across the Curved HMI Arc Center
  const WAVE_PTS = 36;
  const buildWavePts = () =>
    Array.from({ length: WAVE_PTS }, (_, i) => {
      const u = i / (WAVE_PTS - 1);
      const angle = Math.PI - 0.32 + u * 0.64;
      const r = arcRadius - 0.08;
      return new THREE.Vector3(Math.sin(angle) * r, 1.42, 2.25 + Math.cos(angle) * r);
    });

  tipsWaveLineA = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints(buildWavePts()),
    registerOpacity(new THREE.LineBasicMaterial({ color: 0x38bdf8 }), 0.96),
  );
  group.add(tipsWaveLineA);

  tipsWaveLineB = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints(buildWavePts()),
    registerOpacity(new THREE.LineBasicMaterial({ color: 0x10b981 }), 0.88),
  );
  group.add(tipsWaveLineB);

  // 4 Machine-Health Pulsing 3D Indicator Lights along the right flank of the HMI Arc
  for (let i = 0; i < 4; i += 1) {
    const hl = new THREE.Mesh(
      new THREE.SphereGeometry(0.052, 12, 12),
      registerOpacity(
        new THREE.MeshBasicMaterial({ color: i % 2 === 0 ? 0x10b981 : 0x38bdf8 }),
        0.96,
      ),
    );
    hl.position.set(1.08, 1.72 - i * 0.16, -0.05);
    group.add(hl);
    tipsHealthLights.push(hl);
  }

  // 4. Upward Live Telemetry Data Streams Flowing from Booth & Conveyor Probes Into the HMI Arc
  const streamDefs: Array<[THREE.Vector3, THREE.Vector3, THREE.Vector3, number]> = [
    [new THREE.Vector3(-1.45, -0.32, -0.45), new THREE.Vector3(-1.28, 0.45, -0.35), new THREE.Vector3(-0.92, 0.95, -0.22), 0x10b981],
    [new THREE.Vector3(-0.18, 0.72, -0.34), new THREE.Vector3(-0.22, 0.96, -0.4), new THREE.Vector3(-0.26, 0.98, -0.35), 0x2678c5],
    [new THREE.Vector3(-0.18, 0.72, 0.12), new THREE.Vector3(0.0, 1.02, -0.18), new THREE.Vector3(0.06, 0.96, -0.38), 0x38bdf8],
    [new THREE.Vector3(1.45, -0.32, -0.45), new THREE.Vector3(1.26, 0.48, -0.3), new THREE.Vector3(0.95, 0.95, -0.2), 0x2678c5],
  ];

  const streamBeadGeo = new THREE.SphereGeometry(0.062, 12, 12);
  streamDefs.forEach(([v0, v1, v2, col], idx) => {
    const curve = new THREE.QuadraticBezierCurve3(v0, v1, v2);
    const lineGeo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(20));
    group.add(
      new THREE.Line(
        lineGeo,
        registerOpacity(new THREE.LineBasicMaterial({ color: col }), 0.55),
      ),
    );

    const mesh = new THREE.Mesh(
      streamBeadGeo,
      registerOpacity(new THREE.MeshBasicMaterial({ color: 0x38bdf8 }), 0.98),
    );
    group.add(mesh);
    tipsStreamPulses.push({
      mesh,
      curve,
      offset: idx * 0.24,
      speed: 0.52 + (idx % 2) * 0.12,
    });
  });

  return group;
}

/**
 * MODEL 02 · i-Vision (Machine-Vision Camera & Detection Rig)
 */
function buildVisionCameraRig(): THREE.Group {
  const group = new THREE.Group();
  group.position.y = -0.24;
  group.rotation.y = -Math.PI * 0.2;

  visionNeuralPlanes.length = 0;
  visionConveyorRollers.length = 0;

  addBoxWithEdges(group, 4.3, 0.18, 1.38, 0, -0.68, 0.15, 0xe2e8f0, 0.96, 0x64748b, 0.55);
  addBoxWithEdges(group, 4.3, 0.12, 0.08, 0, -0.53, 0.8, 0x0f172a, 0.9, 0x4f46e5, 0.5);
  addBoxWithEdges(group, 4.3, 0.12, 0.08, 0, -0.53, -0.5, 0x0f172a, 0.9, 0x4f46e5, 0.5);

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

  addBoxWithEdges(group, 0.18, 2.35, 0.18, -1.42, 0.48, -0.56, 0x334155, 0.95, 0x64748b, 0.55);
  addBoxWithEdges(group, 1.62, 0.14, 0.18, -0.68, 1.58, -0.56, 0x334155, 0.95, 0x64748b, 0.55);
  addBoxWithEdges(group, 0.16, 0.14, 0.78, 0, 1.58, -0.2, 0x334155, 0.95, 0x64748b, 0.55);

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
 * MODEL 03 · i-Assist (Recognizable 3D Voice-AI Acoustic Core + Multilingual Holographic Chat Bubbles)
 * Multi-ring pulsing acoustic waveform orb (#0D9488 + #2678C5) + radial equalizer bars + air-gapped lock base
 * + 3 floating 3D-tilted multilingual dialogue cards (English, Hindi, Japanese) with animated typing/equalizer bars.
 */
function buildAssistVoiceAiRig(): THREE.Group {
  const group = new THREE.Group();
  group.position.y = -0.18;

  assistOrbRings.length = 0;
  assistEqBars.length = 0;
  assistChatCards.length = 0;

  // 1. Clean Air-Gapped Local-Server Lock Base Underneath (Zero Solid Black Cube!)
  const basePlinth = new THREE.Mesh(
    new THREE.CylinderGeometry(1.18, 1.38, 0.22, 48),
    registerOpacity(
      new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.28, metalness: 0.32 }),
      0.98,
    ),
  );
  basePlinth.position.y = -1.06;
  group.add(basePlinth);

  const lockDisc = new THREE.Mesh(
    new THREE.CircleGeometry(0.92, 48),
    registerOpacity(
      new THREE.MeshBasicMaterial({ map: createLockBaseDiscTexture() }),
      0.98,
    ),
  );
  lockDisc.rotation.x = -Math.PI / 2;
  lockDisc.position.y = -0.945;
  group.add(lockDisc);

  // Protective Air-Gap Containment Ring encircling the lock base
  assistShieldRing = new THREE.Group();
  assistShieldRing.position.y = -0.92;
  group.add(assistShieldRing);

  const shieldTorus = new THREE.Mesh(
    new THREE.TorusGeometry(1.52, 0.032, 12, 64),
    registerOpacity(new THREE.MeshBasicMaterial({ color: 0x0d9488 }), 0.78),
  );
  shieldTorus.rotation.x = Math.PI / 2;
  assistShieldRing.add(shieldTorus);

  // 2. Central AI Voice Core: Organically Pulsing Multi-Ring Acoustic Waveform Orb
  const orbCenterY = 0.24;

  // Soft glowing inner voice orb aura
  const auraTex = createSoftGlowTexture(
    'rgba(255,255,255,0.95)',
    'rgba(20,184,166,0.68)',
    'rgba(38,120,197,0.22)',
  );
  assistCoreGlowSprite = new THREE.Sprite(
    registerOpacity(
      new THREE.SpriteMaterial({
        map: auraTex,
        depthWrite: false,
      }),
      0.92,
    ),
  );
  assistCoreGlowSprite.position.y = orbCenterY;
  assistCoreGlowSprite.scale.set(1.72, 1.72, 1);
  group.add(assistCoreGlowSprite);

  // Inner faceted acoustic core crystal
  const innerVoiceHeart = new THREE.Mesh(
    new THREE.IcosahedronGeometry(0.36, 1),
    registerOpacity(
      new THREE.MeshStandardMaterial({
        color: 0x0d9488,
        emissive: 0x14b8a6,
        emissiveIntensity: 0.72,
        roughness: 0.2,
        metalness: 0.3,
        flatShading: true,
      }),
      0.95,
    ),
  );
  innerVoiceHeart.position.y = orbCenterY;
  group.add(innerVoiceHeart);

  // 6 Intersecting Organic 3D Acoustic Waveform Rings around the Voice Orb
  const RING_SEGS = 72;
  const ringConfigs = [
    { r: 0.86, tx: 0.25, tz: 0.15, col: 0x0d9488, phase: 0.0 },
    { r: 0.94, tx: 1.05, tz: -0.35, col: 0x2678c5, phase: 1.1 },
    { r: 0.98, tx: -0.95, tz: 0.55, col: 0x14b8a6, phase: 2.2 },
    { r: 1.05, tx: 0.65, tz: 1.15, col: 0x38bdf8, phase: 3.3 },
    { r: 1.12, tx: -0.4, tz: -1.1, col: 0x0d9488, phase: 4.4 },
    { r: 1.2, tx: 1.45, tz: 0.22, col: 0x2678c5, phase: 5.5 },
  ];

  ringConfigs.forEach((cfg) => {
    const pts = Array.from({ length: RING_SEGS }, (_, i) => {
      const a = (i / RING_SEGS) * Math.PI * 2;
      return new THREE.Vector3(Math.cos(a) * cfg.r, 0, Math.sin(a) * cfg.r);
    });
    const line = new THREE.LineLoop(
      new THREE.BufferGeometry().setFromPoints(pts),
      registerOpacity(new THREE.LineBasicMaterial({ color: cfg.col }), 0.84),
    );
    line.position.y = orbCenterY;
    line.rotation.set(cfg.tx, 0, cfg.tz);
    group.add(line);
    assistOrbRings.push({
      line,
      radius: cfg.r,
      tiltX: cfg.tx,
      tiltZ: cfg.tz,
      phase: cfg.phase,
    });
  });

  // 32 Radial Animated 3D Sound-Bar Equalizer Pillars Around the Voice Orb Equator
  const EQ_COUNT = 32;
  const eqGeo = new THREE.BoxGeometry(0.055, 1, 0.055);
  for (let i = 0; i < EQ_COUNT; i += 1) {
    const angle = (i / EQ_COUNT) * Math.PI * 2;
    const barMat = registerOpacity(
      new THREE.MeshBasicMaterial({ color: i % 3 === 0 ? 0x2678c5 : 0x0d9488 }),
      0.88,
    );
    const bar = new THREE.Mesh(eqGeo, barMat);
    bar.position.set(Math.cos(angle) * 1.32, orbCenterY, Math.sin(angle) * 1.32);
    bar.scale.y = 0.25;
    group.add(bar);
    assistEqBars.push({ mesh: bar, angle, phase: i * 0.42 });
  }

  // 3. Three Floating 3D-Tilted Multilingual Holographic Dialogue Cards (English, Hindi, Japanese)
  const dialogueCards = [
    {
      langTag: 'ENGLISH · VOICE',
      phrase: '"Check Line 2 OEE"',
      accentHex: '#0D9488',
      accentNum: 0x0d9488,
      angle: -0.42,
      radius: 2.08,
      y: 1.06,
    },
    {
      langTag: 'हिन्दी · CHAT',
      phrase: '"लाइन 2 की स्थिति?"',
      accentHex: '#2678C5',
      accentNum: 0x2678c5,
      angle: 1.68,
      radius: 2.08,
      y: 0.62,
    },
    {
      langTag: '日本語 · VOICE',
      phrase: '"ライン稼働率を確認"',
      accentHex: '#0284C7',
      accentNum: 0x0284c7,
      angle: 3.78,
      radius: 2.08,
      y: 0.94,
    },
  ];

  const cardGeo = new THREE.PlaneGeometry(1.88, 0.8);
  const miniBarGeo = new THREE.BoxGeometry(0.05, 1, 0.03);

  dialogueCards.forEach((cfg) => {
    const cardGroup = new THREE.Group();
    const tex = createMultilingualChatCardTexture(cfg.langTag, cfg.phrase, cfg.accentHex);
    const cardMesh = new THREE.Mesh(
      cardGeo,
      registerOpacity(
        new THREE.MeshBasicMaterial({ map: tex, side: THREE.DoubleSide }),
        0.98,
      ),
    );
    cardGroup.add(cardMesh);

    // 5 animated miniature voice equalizer bars sitting cleanly along bottom-right of each holographic dialogue card
    const eqBars: THREE.Mesh[] = [];
    for (let b = 0; b < 5; b += 1) {
      const bm = new THREE.Mesh(
        miniBarGeo,
        registerOpacity(new THREE.MeshBasicMaterial({ color: cfg.accentNum }), 0.92),
      );
      bm.position.set(0.42 + b * 0.095, -0.18, 0.03);
      bm.scale.y = 0.08;
      cardGroup.add(bm);
      eqBars.push(bm);
    }

    group.add(cardGroup);
    assistChatCards.push({
      group: cardGroup,
      eqBars,
      angleOffset: cfg.angle,
      radius: cfg.radius,
      baseY: cfg.y,
    });
  });

  return group;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.Line | THREE.LineSegments | THREE.Sprite;
    if (anyObj.geometry) anyObj.geometry.dispose();
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        (m as THREE.SpriteMaterial | THREE.MeshBasicMaterial).map?.dispose();
        m.dispose();
      });
    } else if (mat) {
      (mat as THREE.SpriteMaterial | THREE.MeshBasicMaterial).map?.dispose();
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
    camera.position.set(0, 1.95, 7.15);
    camera.lookAt(0, 0.15, 0);

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0xffffff, 1.25));
    const keyLight = new THREE.DirectionalLight(0xf8fafc, 1.45);
    keyLight.position.set(5, 8, 6);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0x38bdf8, 0.65);
    fillLight.position.set(-6, 3, -4);
    scene.add(fillLight);

    morphRoot = new THREE.Group();
    scene.add(morphRoot);

    tipsGroup = buildTipsScadaDigitalTwin();
    visionGroup = buildVisionCameraRig();
    assistGroup = buildAssistVoiceAiRig();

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
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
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
          Math.sin(elapsed * 0.32) * 0.14 + smoothNx * 0.32 + smoothDragYaw;
        morphRoot.rotation.x = smoothNy * 0.14 + smoothDragPitch;
      }

      // 01 · i-TIPS SCADA Digital Twin Animation
      if (tipsGroup) {
        const s = 0.85 + weights.tips * 0.15;
        tipsGroup.scale.setScalar(s);
        tipsGroup.position.y = -0.35 - (1 - weights.tips) * 0.3;
        setGroupOpacity(tipsGroup, weights.tips);

        if (weights.tips > 0.02 && !reduced) {
          tipsWorkpieces.forEach((wp) => {
            const u = (((elapsed * 0.16 + wp.offset) % 1) + 1) % 1;
            wp.group.position.x = -2.1 + u * 4.2;
          });
          tipsRollers.forEach((r) => {
            r.rotation.z = -elapsed * 2.1;
          });
          tipsProbeLeds.forEach((led, idx) => {
            const pulse = 0.45 + 0.55 * Math.sin(elapsed * 3.8 + idx * 1.1);
            (led.material as THREE.MeshBasicMaterial).opacity = pulse * weights.tips;
          });
          tipsHealthLights.forEach((hl, idx) => {
            const pulse = 0.5 + 0.5 * Math.sin(elapsed * 2.8 + idx * 0.9);
            (hl.material as THREE.MeshBasicMaterial).opacity = pulse * weights.tips;
          });
          tipsStreamPulses.forEach((sp) => {
            const u = (((elapsed * sp.speed + sp.offset) % 1) + 1) % 1;
            sp.mesh.position.copy(sp.curve.getPoint(u));
          });
          if (tipsOeeArcRing) {
            tipsOeeArcRing.rotation.z = Math.sin(elapsed * 0.9) * 0.08;
          }
          // Live animated 3D waveform curves across the curved HMI arc
          const arcR = 2.57;
          if (tipsWaveLineA && tipsWaveLineB) {
            const attrA = tipsWaveLineA.geometry.getAttribute('position') as THREE.BufferAttribute;
            const attrB = tipsWaveLineB.geometry.getAttribute('position') as THREE.BufferAttribute;
            for (let i = 0; i < attrA.count; i += 1) {
              const u = i / (attrA.count - 1);
              const angle = Math.PI - 0.32 + u * 0.64;
              const x = Math.sin(angle) * arcR;
              const z = 2.25 + Math.cos(angle) * arcR;
              const yA = 1.44 + Math.sin(u * 10 - elapsed * 3.2) * 0.14 + Math.cos(u * 5 + elapsed * 1.8) * 0.06;
              const yB = 1.24 + Math.cos(u * 8 - elapsed * 2.4) * 0.1 + Math.sin(u * 6 + elapsed * 1.5) * 0.05;
              attrA.setXYZ(i, x, yA, z);
              attrB.setXYZ(i, x, yB, z);
            }
            attrA.needsUpdate = true;
            attrB.needsUpdate = true;
          }
        }
      }

      // 02 · i-Vision Machine-Vision Animation
      if (visionGroup) {
        const s = 0.85 + weights.vision * 0.15;
        visionGroup.scale.setScalar(s);
        visionGroup.position.y = -0.24 - (1 - weights.vision) * 0.3;
        setGroupOpacity(visionGroup, weights.vision);

        if (weights.vision > 0.02 && !reduced) {
          const cycle = (elapsed * 0.22) % 1;
          const partX = -1.75 + cycle * 3.5;
          if (visionPartGroup) visionPartGroup.position.x = partX;
          const inScanZone = Math.abs(partX) < 0.88;
          if (visionBBox) {
            (visionBBox.material as THREE.LineBasicMaterial).opacity =
              (inScanZone ? 0.95 : 0.28) * weights.vision;
            visionBBox.scale.setScalar(inScanZone ? 1 + Math.sin(elapsed * 7) * 0.02 : 0.96);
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

      // 03 · i-Assist Voice-AI Acoustic Orb & Multilingual Holographic Cards Animation
      if (assistGroup) {
        const s = 0.85 + weights.assist * 0.15;
        assistGroup.scale.setScalar(s);
        assistGroup.position.y = -0.18 - (1 - weights.assist) * 0.3;
        setGroupOpacity(assistGroup, weights.assist);

        if (weights.assist > 0.02 && !reduced) {
          if (assistShieldRing) {
            assistShieldRing.rotation.y = -elapsed * 0.25;
          }
          if (assistCoreGlowSprite) {
            const gs = 1.65 + Math.sin(elapsed * 2.8) * 0.14;
            assistCoreGlowSprite.scale.set(gs, gs, 1);
          }
          // Organic acoustic waveform modulation on all 6 orb rings
          assistOrbRings.forEach((ring, rIdx) => {
            ring.line.rotation.y = elapsed * (rIdx % 2 === 0 ? 0.32 : -0.26);
            const attr = ring.line.geometry.getAttribute('position') as THREE.BufferAttribute;
            const count = attr.count;
            for (let k = 0; k < count; k += 1) {
              const a = (k / count) * Math.PI * 2;
              const amp =
                Math.sin(a * 5 + elapsed * 4.2 + ring.phase) * 0.06 +
                Math.cos(a * 3 - elapsed * 2.9 + ring.phase) * 0.04;
              const r = ring.radius + amp;
              attr.setXYZ(k, Math.cos(a) * r, amp * 0.6, Math.sin(a) * r);
            }
            attr.needsUpdate = true;
          });
          // Radial voice equalizer bars pulsing around orb equator
          assistEqBars.forEach((b) => {
            const h =
              0.16 +
              Math.abs(
                Math.sin(elapsed * 4.8 + b.phase) * 0.38 +
                  Math.cos(elapsed * 2.7 - b.phase * 1.4) * 0.18,
              );
            b.mesh.scale.y = h;
          });
          // Floating 3D-tilted multilingual dialogue cards orbiting smoothly and gently facing viewer
          assistChatCards.forEach((card, idx) => {
            const a = card.angleOffset + elapsed * 0.18;
            const cx = Math.cos(a) * card.radius;
            const cz = Math.sin(a) * card.radius;
            const cy = card.baseY + Math.sin(elapsed * 1.7 + idx * 2.1) * 0.08;
            card.group.position.set(cx, cy, cz);
            // Slight graceful 3D outward tilt while remaining clearly readable toward camera
            card.group.rotation.y = -morphRoot!.rotation.y + Math.sin(a) * 0.18;
            card.group.rotation.x = -0.08;

            card.eqBars.forEach((bar, bIdx) => {
              const bh = 0.06 + Math.abs(Math.sin(elapsed * 5.6 + idx * 1.9 + bIdx * 0.85)) * 0.16;
              bar.scale.y = bh;
            });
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
  tipsWorkpieces.length = 0;
  tipsRollers.length = 0;
  tipsProbeLeds.length = 0;
  tipsHealthLights.length = 0;
  tipsStreamPulses.length = 0;
  visionNeuralPlanes.length = 0;
  visionConveyorRollers.length = 0;
  assistOrbRings.length = 0;
  assistEqBars.length = 0;
  assistChatCards.length = 0;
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
        <circle cx="130" cy="130" r="46" :stroke="activeHud.accentHex" stroke-width="4" stroke-dasharray="220 60" />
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
