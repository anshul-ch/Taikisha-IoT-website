<script setup lang="ts">
import { onMounted, onUnmounted, reactive, ref } from 'vue';
import * as THREE from 'three';
import {
  detectWebGLSupport,
  getMaxTextureAnisotropy,
  getRecommendedPixelRatio,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

interface ConstellationPillar {
  id: 'i-tips' | 'i-vision' | 'i-assist' | 'xr' | 'physical-ai';
  shortLabel: string;
  hudTag: string;
  subtitle: string;
  colorHex: string;
  colorNum: number;
  // Base seed offsets so all 5 icons start nicely dispersed and wander organically
  seedX: number;
  seedY: number;
  seedZ: number;
  freqX: number;
  freqY: number;
  freqZ: number;
  phaseX: number;
  phaseY: number;
  phaseZ: number;
}

const PILLARS: ConstellationPillar[] = [
  {
    id: 'i-tips',
    shortLabel: 'i-TIPS',
    hudTag: '01 · i-TIPS',
    subtitle: 'Industrial IoT Suite',
    colorHex: '#2678C5',
    colorNum: 0x2678c5,
    seedX: -2.1,
    seedY: 1.15,
    seedZ: 0.65,
    freqX: 0.24,
    freqY: 0.31,
    freqZ: 0.19,
    phaseX: 0.4,
    phaseY: 1.2,
    phaseZ: 2.1,
  },
  {
    id: 'i-vision',
    shortLabel: 'i-Vision',
    hudTag: '02 · i-Vision',
    subtitle: 'Visual AI Studio',
    colorHex: '#7C3AED',
    colorNum: 0x7c3aed,
    seedX: 1.4,
    seedY: 1.4,
    seedZ: -0.7,
    freqX: 0.29,
    freqY: 0.23,
    freqZ: 0.27,
    phaseX: 2.1,
    phaseY: 0.6,
    phaseZ: 3.9,
  },
  {
    id: 'i-assist',
    shortLabel: 'i-Assist',
    hudTag: '03 · i-Assist',
    subtitle: 'On-Premise AI',
    colorHex: '#10B981',
    colorNum: 0x10b981,
    seedX: -0.35,
    seedY: -0.15,
    seedZ: 1.15,
    freqX: 0.21,
    freqY: 0.27,
    freqZ: 0.24,
    phaseX: 4.0,
    phaseY: 2.7,
    phaseZ: 0.9,
  },
  {
    id: 'xr',
    shortLabel: 'XR',
    hudTag: '04 · XR',
    subtitle: 'Spatial Digital Twin',
    colorHex: '#06B6D4',
    colorNum: 0x06b6d4,
    seedX: 2.25,
    seedY: -0.85,
    seedZ: 0.55,
    freqX: 0.26,
    freqY: 0.19,
    freqZ: 0.31,
    phaseX: 1.1,
    phaseY: 4.4,
    phaseZ: 2.6,
  },
  {
    id: 'physical-ai',
    shortLabel: 'Physical AI',
    hudTag: '05 · Physical AI',
    subtitle: 'Embodied Control',
    colorHex: '#F59E0B',
    colorNum: 0xf59e0b,
    seedX: -1.75,
    seedY: -1.1,
    seedZ: -0.9,
    freqX: 0.18,
    freqY: 0.26,
    freqZ: 0.22,
    phaseX: 5.2,
    phaseY: 1.8,
    phaseZ: 4.7,
  },
];

const hostRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);
const webglSupported = ref(true);
const isDraggingActive = ref(false);
const hoveredPillarIdx = ref<number | null>(null);
const mobileTappedPillarIdx = ref<number | null>(null);
let mobileTapClearTimer: number | null = null;
const hoveredTagPos = reactive({ x: 64, y: 38 });

// Sensor Wave Mesh Grid
const COLS = 38;
const ROWS = 22;
const NODE_COUNT = COLS * ROWS;
const SPACING_X = 0.72;
const SPACING_Z = 0.72;

// Spider-web cursor telemetry lines (connects cursor 3D focal point to nearest 14 mesh nodes)
const MAX_CURSOR_WEB_LINKS = 14;
const CURSOR_WEB_RADIUS = 4.6;

// Dynamic proximity links between the 5 drifting pillar icons (5 choose 2 = 10 pairs)
const MAX_PILLAR_PAIRS = 10;

let renderer: THREE.WebGLRenderer | null = null;
let scene: THREE.Scene | null = null;
let camera: THREE.PerspectiveCamera | null = null;
let resizeObserver: ResizeObserver | null = null;
let intersectionObserver: IntersectionObserver | null = null;
let rafId: number | null = null;
let isVisible = true;
let sceneDisposed = true;
let componentUnmounted = false;
let isCompactViewport = false;
let isMobilePhone = false;

let fieldGroup: THREE.Group | null = null;
let waveGroup: THREE.Group | null = null;
let networkGroup: THREE.Group | null = null;
let starDustPoints: THREE.Points | null = null;

// Wave mesh geometry + spider-web telemetry geometry
let pointsGeo: THREE.BufferGeometry | null = null;
let linesGeo: THREE.BufferGeometry | null = null;
let cursorWebGeo: THREE.BufferGeometry | null = null;
let cursorHaloSprite: THREE.Sprite | null = null;
let cursorRingMesh: THREE.Mesh | null = null;
let sonarRingGeo: THREE.RingGeometry | null = null;

// Dynamic curved energy arcs (QuadraticBezierCurve3) + magnetic cursor arc + traveling light packets
const ARC_SEGMENTS = 24;

interface CurvedArcRef {
  line: THREE.Line;
  geo: THREE.BufferGeometry;
  mat: THREE.LineBasicMaterial;
  curve: THREE.QuadraticBezierCurve3;
  ctrl: THREE.Vector3;
  pulse: THREE.Sprite;
  strength: number;
  bendSign: number;
}
const pairArcs: CurvedArcRef[] = [];

let cursorArcLine: THREE.Line | null = null;
let cursorArcGeo: THREE.BufferGeometry | null = null;
let cursorArcMat: THREE.LineBasicMaterial | null = null;
const cursorArcCurve = new THREE.QuadraticBezierCurve3();
const cursorArcCtrl = new THREE.Vector3();
let cursorArcPulse: THREE.Sprite | null = null;
let magneticPillarIdx = -1;
const arcSamplePt = new THREE.Vector3();
const arcMidPt = new THREE.Vector3();
const arcColorA = new THREE.Color();
const arcColorB = new THREE.Color();
const arcColorApex = new THREE.Color(0xbbe8ff);
const arcColorTmp = new THREE.Color();

const baseCoords: Array<{ x: number; z: number }> = [];
const nodeSpringY = new Float32Array(NODE_COUNT);
const nodeVelY = new Float32Array(NODE_COUNT);
const baseColors = new Float32Array(NODE_COUNT * 3);
const lineIndexPairs: Array<[number, number]> = [];

// Pre-allocated candidate array for finding nearest 14 wave mesh nodes cleanly without GC churn
const nearestBuf: Array<{ idx: number; distSq: number }> = [];

interface SonarPulse {
  cx: number;
  cz: number;
  bornAt: number;
  ringMesh: THREE.Mesh;
}
const activeSonars: SonarPulse[] = [];

interface PillarNodeRef {
  spec: ConstellationPillar;
  index: number;
  group: THREE.Group;
  iconSprite: THREE.Sprite;
  haloSprite: THREE.Sprite;
  pulseRing: THREE.Mesh;
  hitSphere: THREE.Mesh;
  pos: THREE.Vector3;
  vel: THREE.Vector3;
  target: THREE.Vector3;
  randOffset: THREE.Vector3;
  iconScale: number;
  haloScale: number;
  proximityBoost: number;
  clickWave: number;
}
const pillarNodes: PillarNodeRef[] = [];

// Pair index table (0..9)
const PILLAR_PAIRS: Array<[number, number]> = [];
for (let i = 0; i < PILLARS.length; i += 1) {
  for (let j = i + 1; j < PILLARS.length; j += 1) {
    PILLAR_PAIRS.push([i, j]);
  }
}

// Raycaster & Camera Orbit State
const raycaster = new THREE.Raycaster();
const pointerNDC = new THREE.Vector2(99, 99);
const meshPlaneWorld = new THREE.Plane(new THREE.Vector3(0, 1, 0), 1.35);
const iconPlaneWorld = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0.5);
const rayHitWorld = new THREE.Vector3();
const rayHitLocal = new THREE.Vector3();
const cursorIconWorld = new THREE.Vector3(3.8, 1.5, 0);
const cursorIconLocal = new THREE.Vector3(0, 0, 0);
const invFieldMatrix = new THREE.Matrix4();
const invNetMatrix = new THREE.Matrix4();
const projVec = new THREE.Vector3();
const worldTmp = new THREE.Vector3();
const diffTmp = new THREE.Vector3();

let pointerInCanvas = false;
let pointerNx = 0;
let pointerNy = 0;
let smoothNx = 0;
let smoothNy = 0;

let cursorLocalX = 3.8;
let cursorLocalZ = 0.0;
let smoothCursorX = 3.8;
let smoothCursorZ = 0.0;

let pointerDown = false;
let downX = 0;
let downY = 0;
let lastX = 0;
let lastY = 0;
let totalDragDist = 0;
let dragYaw = 0;
let dragPitch = 0;
let smoothDragYaw = 0;
let smoothDragPitch = 0;
let lastClockTime = 0;

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

function createGlowSpriteTexture(coreHex: string, midHex: string, outerRgba: string): THREE.CanvasTexture {
  const size = 96;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 1.5, size / 2, size / 2, size / 2);
    grad.addColorStop(0, coreHex);
    grad.addColorStop(0.32, midHex);
    grad.addColorStop(0.66, outerRgba);
    grad.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

/**
 * Draw crisp circular glass app-icon badges for the 5 pillars
 * (i-TIPS, i-Vision, i-Assist, XR, Physical AI).
 */
function createPillarAppIconTexture(spec: ConstellationPillar): THREE.CanvasTexture {
  const size = 256;
  const hiRes = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = hiRes;
  canvas.height = hiRes;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.scale(hiRes / size, hiRes / size);
    ctx.clearRect(0, 0, size, size);
    const cx = size / 2;
    const cy = size / 2;

    const glow = ctx.createRadialGradient(cx, cy, 42, cx, cy, 126);
    glow.addColorStop(0, `${spec.colorHex}A6`);
    glow.addColorStop(0.55, `${spec.colorHex}42`);
    glow.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, 126, 0, Math.PI * 2);
    ctx.fill();

    const r = 84;
    const bgGrad = ctx.createLinearGradient(cx - r, cy - r, cx + r, cy + r);
    bgGrad.addColorStop(0, '#1B2F52');
    bgGrad.addColorStop(0.55, '#111E38');
    bgGrad.addColorStop(1, '#091224');
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fillStyle = bgGrad;
    ctx.fill();

    // Subtle top optical specular highlight inside medallion
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, r - 3, 0, Math.PI * 2);
    ctx.clip();
    const sheen = ctx.createLinearGradient(cx, cy - r, cx, cy + 6);
    sheen.addColorStop(0, 'rgba(255, 255, 255, 0.24)');
    sheen.addColorStop(1, 'rgba(255, 255, 255, 0)');
    ctx.fillStyle = sheen;
    ctx.fillRect(cx - r, cy - r, r * 2, r + 6);
    ctx.restore();

    // High-contrast glowing pillar accent outer rim
    ctx.save();
    ctx.shadowColor = spec.colorHex;
    ctx.shadowBlur = 14;
    ctx.lineWidth = 5.5;
    ctx.strokeStyle = spec.colorHex;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    // Crisp inner specular rim highlight
    ctx.beginPath();
    ctx.arc(cx, cy, r - 7, 0, Math.PI * 2);
    ctx.lineWidth = 1.8;
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.34)';
    ctx.stroke();

    ctx.save();
    ctx.translate(cx, cy - 12);
    ctx.strokeStyle = '#FFFFFF';
    ctx.fillStyle = '#FFFFFF';
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    if (spec.id === 'i-tips') {
      ctx.lineWidth = 5.5;
      ctx.strokeStyle = '#38BDF8';
      ctx.beginPath();
      ctx.moveTo(-36, 4);
      ctx.lineTo(-18, 4);
      ctx.lineTo(-9, -20);
      ctx.lineTo(4, 16);
      ctx.lineTo(14, -8);
      ctx.lineTo(22, 4);
      ctx.lineTo(36, 4);
      ctx.stroke();

      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(-28, 20, 12, 14);
      ctx.fillStyle = '#38BDF8';
      ctx.fillRect(-6, 13, 12, 21);
      ctx.fillStyle = '#34D399';
      ctx.fillRect(16, 17, 12, 17);
    } else if (spec.id === 'i-vision') {
      const s = 30;
      const b = 12;
      ctx.lineWidth = 5;
      ctx.strokeStyle = '#C4B5FD';
      ctx.beginPath();
      ctx.moveTo(-s, -s + b); ctx.lineTo(-s, -s); ctx.lineTo(-s + b, -s);
      ctx.moveTo(s - b, -s); ctx.lineTo(s, -s); ctx.lineTo(s, -s + b);
      ctx.moveTo(s, s - b); ctx.lineTo(s, s); ctx.lineTo(s - b, s);
      ctx.moveTo(-s + b, s); ctx.lineTo(-s, s); ctx.lineTo(-s, s - b);
      ctx.stroke();

      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 4.8;
      ctx.beginPath();
      ctx.arc(0, 0, 18, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = '#A78BFA';
      ctx.beginPath();
      ctx.arc(0, 0, 8.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.beginPath();
      ctx.arc(-3, -3, 2.8, 0, Math.PI * 2);
      ctx.fill();
    } else if (spec.id === 'i-assist') {
      // Crisp Emerald Hexagonal AI Core glyph
      ctx.lineWidth = 4.5;
      ctx.strokeStyle = '#34D399';
      ctx.fillStyle = 'rgba(16, 185, 129, 0.22)';
      ctx.beginPath();
      for (let i = 0; i < 6; i += 1) {
        const ang = (Math.PI / 3) * i - Math.PI / 2;
        const hx = Math.cos(ang) * 28;
        const hy = Math.sin(ang) * 28;
        if (i === 0) ctx.moveTo(hx, hy);
        else ctx.lineTo(hx, hy);
      }
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      ctx.strokeStyle = '#A7F3D0';
      ctx.lineWidth = 2.6;
      for (let i = 0; i < 6; i += 1) {
        const ang = (Math.PI / 3) * i - Math.PI / 2;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(Math.cos(ang) * 16, Math.sin(ang) * 16);
        ctx.stroke();
      }
      ctx.fillStyle = '#6EE7B7';
      ctx.beginPath();
      ctx.arc(0, 0, 7.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 2.2;
      ctx.stroke();
    } else if (spec.id === 'xr') {
      ctx.lineWidth = 5;
      ctx.strokeStyle = '#22D3EE';
      ctx.beginPath();
      ctx.roundRect(-38, -20, 76, 42, 16);
      ctx.stroke();
      ctx.fillStyle = 'rgba(6, 182, 212, 0.22)';
      ctx.fill();

      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 4.2;
      ctx.beginPath();
      ctx.arc(-16, 1, 11.5, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(16, 1, 11.5, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = '#67E8F9';
      ctx.beginPath();
      ctx.arc(-16, 1, 4.4, 0, Math.PI * 2);
      ctx.arc(16, 1, 4.4, 0, Math.PI * 2);
      ctx.fill();
    } else {
      ctx.lineWidth = 3.2;
      ctx.setLineDash([5, 5]);
      ctx.strokeStyle = '#FCD34D';
      ctx.beginPath();
      ctx.arc(0, 12, 34, Math.PI * 1.12, Math.PI * 1.88);
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.lineWidth = 6.5;
      ctx.strokeStyle = '#FFFFFF';
      ctx.beginPath();
      ctx.moveTo(-24, 24);
      ctx.lineTo(-10, -4);
      ctx.lineTo(18, -14);
      ctx.lineTo(28, 2);
      ctx.stroke();

      ctx.fillStyle = '#F59E0B';
      ctx.fillRect(-34, 22, 22, 8);
      for (const [jx, jy] of [[-10, -4], [18, -14]] as Array<[number, number]>) {
        ctx.beginPath();
        ctx.arc(jx, jy, 6.8, 0, Math.PI * 2);
        ctx.fillStyle = '#FBBF24';
        ctx.fill();
        ctx.beginPath();
        ctx.arc(jx, jy, 3, 0, Math.PI * 2);
        ctx.fillStyle = '#FFFFFF';
        ctx.fill();
      }
    }
    ctx.restore();

    // High-contrast crisp label with subtle shadow for instant legibility
    ctx.save();
    ctx.shadowColor = 'rgba(2, 6, 23, 0.92)';
    ctx.shadowBlur = 8;
    ctx.fillStyle = '#FFFFFF';
    ctx.font = '700 24px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(spec.shortLabel, cx, cy + 50);
    ctx.restore();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = getMaxTextureAnisotropy(renderer);
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

function ambientWaveY(x: number, z: number, t: number): number {
  return (
    Math.sin(x * 0.24 + t * 0.56) * 0.38 +
    Math.cos(z * 0.28 - t * 0.42) * 0.32 +
    Math.sin((x + z) * 0.15 + t * 0.32) * 0.2 +
    x * 0.045 -
    z * 0.025
  );
}

function spawnSonarPulse(cx: number, cz: number): void {
  if (!waveGroup || !sonarRingGeo) return;

  if (activeSonars.length >= 4) {
    const oldest = activeSonars.shift();
    if (oldest) {
      waveGroup.remove(oldest.ringMesh);
      (oldest.ringMesh.material as THREE.Material).dispose();
    }
  }

  const ringMat = new THREE.MeshBasicMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.78,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const ringMesh = new THREE.Mesh(sonarRingGeo, ringMat);
  ringMesh.rotation.x = -Math.PI / 2;
  ringMesh.position.set(cx, ambientWaveY(cx, cz, lastClockTime) + 0.14, cz);
  ringMesh.scale.setScalar(0.35);
  waveGroup.add(ringMesh);

  activeSonars.push({
    cx,
    cz,
    bornAt: lastClockTime,
    ringMesh,
  });
}

function updatePointerRay(clientX: number, clientY: number): void {
  if (!hostRef.value || !camera || !waveGroup || !networkGroup) return;
  const rect = hostRef.value.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;

  const nx = ((clientX - rect.left) / rect.width) * 2 - 1;
  const ny = -(((clientY - rect.top) / rect.height) * 2 - 1);
  pointerNDC.set(nx, ny);
  pointerNx = Math.max(-1, Math.min(1, nx));
  pointerNy = Math.max(-1, Math.min(1, -ny));

  raycaster.setFromCamera(pointerNDC, camera);

  // 1. Check hover against the 5 drifting pillar icon hit spheres
  const hitTargets = pillarNodes.map((n) => n.hitSphere);
  const hits = raycaster.intersectObjects(hitTargets, false);
  if (hits.length > 0) {
    const matched = pillarNodes.find((n) => n.hitSphere === hits[0].object);
    hoveredPillarIdx.value = matched ? matched.index : null;
  } else {
    hoveredPillarIdx.value = null;
  }

  // 2. Intersect ray with wave mesh plane for cursor spider-web + spring ripple
  waveGroup.updateMatrixWorld(true);
  if (raycaster.ray.intersectPlane(meshPlaneWorld, rayHitWorld)) {
    invFieldMatrix.copy(waveGroup.matrixWorld).invert();
    rayHitLocal.copy(rayHitWorld).applyMatrix4(invFieldMatrix);
    cursorLocalX = Math.max(-14, Math.min(14, rayHitLocal.x));
    cursorLocalZ = Math.max(-9, Math.min(9, rayHitLocal.z));
  }

  // 3. Intersect ray with vertical icon interaction plane so cursor connects dynamically to drifting icons
  networkGroup.updateMatrixWorld(true);
  if (raycaster.ray.intersectPlane(iconPlaneWorld, cursorIconWorld)) {
    invNetMatrix.copy(networkGroup.matrixWorld).invert();
    cursorIconLocal.copy(cursorIconWorld).applyMatrix4(invNetMatrix);
  }
}

function onPointerDown(e: PointerEvent): void {
  if (e.pointerType !== 'touch' && e.button !== 0) return;
  pointerDown = e.pointerType !== 'touch';
  isDraggingActive.value = pointerDown;
  downX = e.clientX;
  downY = e.clientY;
  lastX = e.clientX;
  lastY = e.clientY;
  totalDragDist = 0;
  pointerInCanvas = true;
  updatePointerRay(e.clientX, e.clientY);
}

function onPointerMove(e: PointerEvent): void {
  pointerInCanvas = true;

  if (pointerDown && e.pointerType !== 'touch') {
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    totalDragDist += Math.hypot(dx, dy);
    dragYaw += dx * 0.0068;
    dragPitch = Math.max(-0.38, Math.min(0.36, dragPitch + dy * 0.0048));
  }

  updatePointerRay(e.clientX, e.clientY);
}

function onPointerUp(e: PointerEvent): void {
  const wasDown = pointerDown || e.pointerType === 'touch';
  pointerDown = false;
  isDraggingActive.value = false;
  if (!wasDown) return;

  if (totalDragDist < 10 && Math.hypot(e.clientX - downX, e.clientY - downY) < 12) {
    updatePointerRay(e.clientX, e.clientY);
    spawnSonarPulse(cursorLocalX, cursorLocalZ);

    // Fire magnetic pulse wave on the hovered or nearest pillar icon
    let nearestIdx = hoveredPillarIdx.value ?? -1;
    if (nearestIdx < 0 && pillarNodes.length > 0) {
      let bestDist = Infinity;
      for (let i = 0; i < pillarNodes.length; i += 1) {
        const d = pillarNodes[i].pos.distanceTo(cursorIconLocal);
        if (d < bestDist) {
          bestDist = d;
          nearestIdx = i;
        }
      }
    }
    if (nearestIdx >= 0 && pillarNodes[nearestIdx]) {
      pillarNodes[nearestIdx].clickWave = 1.0;
      if (isCompactViewport) {
        mobileTappedPillarIdx.value = nearestIdx;
        if (mobileTapClearTimer !== null) {
          window.clearTimeout(mobileTapClearTimer);
        }
        mobileTapClearTimer = window.setTimeout(() => {
          mobileTappedPillarIdx.value = null;
          mobileTapClearTimer = null;
        }, 2800);
      }
    }
  }
}

function onPointerLeave(): void {
  pointerInCanvas = false;
  hoveredPillarIdx.value = null;
  pointerNx = 0;
  pointerNy = 0;
}

function disposeScene(targetScene: THREE.Scene): void {
  targetScene.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    mesh.geometry?.dispose();
    const mat = mesh.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        (m as THREE.PointsMaterial | THREE.SpriteMaterial).map?.dispose();
        m.dispose();
      });
    } else if (mat) {
      (mat as THREE.PointsMaterial | THREE.SpriteMaterial).map?.dispose();
      mat.dispose();
    }
  });
}

function applyResponsiveNetworkLayout(width: number): void {
  isCompactViewport = width < 1024;
  isMobilePhone = width < 768;
  if (!networkGroup || !waveGroup) return;

  if (isMobilePhone) {
    // Frame the vibrant 5-pillar 3D constellation prominently in the lower-center open mobile stage below Hero CTA buttons
    networkGroup.position.set(0.0, -1.55, 0.35);
    waveGroup.position.set(0.0, -3.35, -1.5);
  } else if (isCompactViewport) {
    // Balanced tablet distribution with bright full-luminance icons
    networkGroup.position.set(1.25, 0.55, -1.2);
    waveGroup.position.set(0.0, -2.65, -1.25);
  } else {
    // Wide 3D spatial depth across the right-center Hero expanse (clear of headline)
    networkGroup.position.set(3.4, 1.35, -0.95);
    waveGroup.position.set(1.2, -1.75, -0.9);
  }
}

function buildHeroConstellationScene(targetScene: THREE.Scene, initialWidth: number): void {
  fieldGroup = new THREE.Group();
  targetScene.add(fieldGroup);

  // 1. Interactive Raycasted 3D Sensor Wave Mesh + Spider-Web Cursor Telemetry
  waveGroup = new THREE.Group();
  fieldGroup.add(waveGroup);

  const positions = new Float32Array(NODE_COUNT * 3);
  const colors = new Float32Array(NODE_COUNT * 3);

  const cTaikishaBlue = new THREE.Color(0x2678c5);
  const cSky = new THREE.Color(0x38bdf8);

  baseCoords.length = 0;
  lineIndexPairs.length = 0;

  let ptr = 0;
  for (let row = 0; row < ROWS; row += 1) {
    for (let col = 0; col < COLS; col += 1) {
      const x = (col - (COLS - 1) / 2) * SPACING_X;
      const z = (row - (ROWS - 1) / 2) * SPACING_Z;
      const idx = row * COLS + col;
      baseCoords.push({ x, z });

      const y = ambientWaveY(x, z, 0);
      nodeSpringY[idx] = y;
      nodeVelY[idx] = 0;

      positions[ptr] = x;
      positions[ptr + 1] = y;
      positions[ptr + 2] = z;

      const u = col / (COLS - 1);
      const colMix = cTaikishaBlue.clone().lerp(cSky, 0.16 + u * 0.42);
      baseColors[ptr] = colMix.r;
      baseColors[ptr + 1] = colMix.g;
      baseColors[ptr + 2] = colMix.b;

      colors[ptr] = colMix.r;
      colors[ptr + 1] = colMix.g;
      colors[ptr + 2] = colMix.b;
      ptr += 3;

      if (col < COLS - 1) lineIndexPairs.push([idx, idx + 1]);
      if (row < ROWS - 1) lineIndexPairs.push([idx, idx + COLS]);
    }
  }

  pointsGeo = new THREE.BufferGeometry();
  pointsGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  pointsGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const pointTex = createGlowSpriteTexture(
    'rgba(255,255,255,0.95)',
    'rgba(56,189,248,0.72)',
    'rgba(38,120,197,0.12)',
  );

  const pointsMat = new THREE.PointsMaterial({
    size: 0.25,
    map: pointTex,
    vertexColors: true,
    transparent: true,
    opacity: 0.78,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  waveGroup.add(new THREE.Points(pointsGeo, pointsMat));

  const linePositions = new Float32Array(lineIndexPairs.length * 6);
  const lineColors = new Float32Array(lineIndexPairs.length * 6);
  linesGeo = new THREE.BufferGeometry();
  linesGeo.setAttribute('position', new THREE.BufferAttribute(linePositions, 3));
  linesGeo.setAttribute('color', new THREE.BufferAttribute(lineColors, 3));

  const linesMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.22,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  waveGroup.add(new THREE.LineSegments(linesGeo, linesMat));

  // Spider-Web Cursor Telemetry Lines (dynamically links cursor focal point to nearest 14 wave nodes)
  const webPositions = new Float32Array(MAX_CURSOR_WEB_LINKS * 6);
  const webColors = new Float32Array(MAX_CURSOR_WEB_LINKS * 6);
  cursorWebGeo = new THREE.BufferGeometry();
  cursorWebGeo.setAttribute('position', new THREE.BufferAttribute(webPositions, 3));
  cursorWebGeo.setAttribute('color', new THREE.BufferAttribute(webColors, 3));
  cursorWebGeo.setDrawRange(0, 0);

  const cursorWebMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.85,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  waveGroup.add(new THREE.LineSegments(cursorWebGeo, cursorWebMat));

  // Luminous focal cursor beacon hovering over the wave mesh
  cursorHaloSprite = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: createGlowSpriteTexture(
        'rgba(255,255,255,0.95)',
        'rgba(56,189,248,0.65)',
        'rgba(38,120,197,0)',
      ),
      transparent: true,
      opacity: 0,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    }),
  );
  cursorHaloSprite.scale.set(1.15, 1.15, 1);
  waveGroup.add(cursorHaloSprite);

  cursorRingMesh = new THREE.Mesh(
    new THREE.RingGeometry(0.32, 0.42, 36),
    new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
    }),
  );
  cursorRingMesh.rotation.x = -Math.PI / 2;
  waveGroup.add(cursorRingMesh);

  sonarRingGeo = new THREE.RingGeometry(0.84, 1.0, 64);

  // 2. Dynamic Drifting 5-Pillar Interactive Network (NO rigid circular loop)
  networkGroup = new THREE.Group();
  fieldGroup.add(networkGroup);
  applyResponsiveNetworkLayout(initialWidth);

  // Ambient subtle star-field particles drifting around the right-side network
  const STAR_COUNT = 160;
  const starPositions = new Float32Array(STAR_COUNT * 3);
  const starColors = new Float32Array(STAR_COUNT * 3);
  const starPalette = [
    new THREE.Color(0xe0f2fe),
    new THREE.Color(0x38bdf8),
    new THREE.Color(0x818cf8),
    new THREE.Color(0x2dd4bf),
  ];
  for (let i = 0; i < STAR_COUNT; i += 1) {
    const u = ((i * 73 + 19) % 100) / 100 - 0.5;
    const v = ((i * 41 + 31) % 100) / 100 - 0.5;
    const w = ((i * 59 + 11) % 100) / 100 - 0.5;
    starPositions[i * 3] = u * 8.4;
    starPositions[i * 3 + 1] = v * 5.2;
    starPositions[i * 3 + 2] = w * 4.4;
    const col = starPalette[i % starPalette.length];
    const dim = 0.35 + ((i * 37) % 55) / 100;
    starColors[i * 3] = col.r * dim;
    starColors[i * 3 + 1] = col.g * dim;
    starColors[i * 3 + 2] = col.b * dim;
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute('position', new THREE.BufferAttribute(starPositions, 3));
  starGeo.setAttribute('color', new THREE.BufferAttribute(starColors, 3));
  starDustPoints = new THREE.Points(
    starGeo,
    new THREE.PointsMaterial({
      size: 0.14,
      map: createGlowSpriteTexture('rgba(255,255,255,0.95)', 'rgba(186,230,253,0.6)', 'rgba(56,189,248,0)'),
      vertexColors: true,
      transparent: true,
      opacity: 0.65,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    }),
  );
  networkGroup.add(starDustPoints);

  // Dynamic Smoothly Curving Luminous Energy Arcs (QuadraticBezierCurve3) — Zero Rigid Triangles
  pairArcs.length = 0;
  const pulseTex = createGlowSpriteTexture(
    'rgba(255,255,255,1)',
    'rgba(125,211,252,0.88)',
    'rgba(38,120,197,0)',
  );

  for (let p = 0; p < MAX_PILLAR_PAIRS; p += 1) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array((ARC_SEGMENTS + 1) * 3), 3));
    geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array((ARC_SEGMENTS + 1) * 3), 3));

    const mat = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const line = new THREE.Line(geo, mat);
    line.visible = false;
    networkGroup.add(line);

    const pulse = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: pulseTex,
        transparent: true,
        opacity: 0,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    );
    pulse.scale.set(0.36, 0.36, 1);
    networkGroup.add(pulse);

    pairArcs.push({
      line,
      geo,
      mat,
      curve: new THREE.QuadraticBezierCurve3(),
      ctrl: new THREE.Vector3(),
      pulse,
      strength: 0,
      bendSign: p % 2 === 0 ? 1 : -1,
    });
  }

  // Smooth Curved Magnetic Pointer Arc (connects cursor focal point to the magnetically nearest icon)
  cursorArcGeo = new THREE.BufferGeometry();
  cursorArcGeo.setAttribute(
    'position',
    new THREE.BufferAttribute(new Float32Array((ARC_SEGMENTS + 1) * 3), 3),
  );
  cursorArcGeo.setAttribute(
    'color',
    new THREE.BufferAttribute(new Float32Array((ARC_SEGMENTS + 1) * 3), 3),
  );
  cursorArcMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  cursorArcLine = new THREE.Line(cursorArcGeo, cursorArcMat);
  cursorArcLine.visible = false;
  networkGroup.add(cursorArcLine);

  cursorArcPulse = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: pulseTex,
      transparent: true,
      opacity: 0,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    }),
  );
  cursorArcPulse.scale.set(0.34, 0.34, 1);
  networkGroup.add(cursorArcPulse);

  // 5 Expansively Spread 3D-Depth Pillar Icon Nodes
  const wideSeeds: Array<[number, number, number]> = [
    [-4.2, 2.0, -1.8],
    [3.8, 2.2, 1.4],
    [-0.6, 0.3, 2.2],
    [4.4, -1.5, -1.6],
    [-3.1, -1.9, 0.8],
  ];
  const pulseRingGeo = new THREE.RingGeometry(0.74, 0.84, 36);

  pillarNodes.length = 0;
  PILLARS.forEach((spec, idx) => {
    const group = new THREE.Group();
    const randPhase = new THREE.Vector3(
      Math.random() * Math.PI * 2,
      Math.random() * Math.PI * 2,
      Math.random() * Math.PI * 2,
    );
    const [sx, sy, sz] = wideSeeds[idx] ?? [spec.seedX, spec.seedY, spec.seedZ];
    const pos = new THREE.Vector3(sx, sy, sz);
    group.position.copy(pos);

    const haloSprite = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: createGlowSpriteTexture(spec.colorHex, `${spec.colorHex}55`, 'rgba(38,120,197,0)'),
        transparent: true,
        opacity: 0.52,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    );
    haloSprite.scale.set(2.1, 2.1, 1);
    group.add(haloSprite);

    const pulseRing = new THREE.Mesh(
      pulseRingGeo,
      new THREE.MeshBasicMaterial({
        color: spec.colorNum,
        transparent: true,
        opacity: 0,
        side: THREE.DoubleSide,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    );
    group.add(pulseRing);

    const iconSprite = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: createPillarAppIconTexture(spec),
        transparent: true,
        opacity: 0.96,
        depthWrite: false,
      }),
    );
    iconSprite.scale.set(1.38, 1.38, 1);
    group.add(iconSprite);

    const hitSphere = new THREE.Mesh(
      new THREE.SphereGeometry(0.92, 12, 12),
      new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false }),
    );
    group.add(hitSphere);

    networkGroup!.add(group);
    pillarNodes.push({
      spec,
      index: idx,
      group,
      iconSprite,
      haloSprite,
      pulseRing,
      hitSphere,
      pos,
      vel: new THREE.Vector3(),
      target: pos.clone(),
      randOffset: randPhase,
      iconScale: 1.38,
      haloScale: 2.1,
      proximityBoost: 0,
      clickWave: 0,
    });
  });
}

function updateScene(t: number, dt: number): void {
  if (!pointsGeo || !linesGeo || !cursorWebGeo || !fieldGroup || !waveGroup || !networkGroup) {
    return;
  }

  const posAttr = pointsGeo.getAttribute('position') as THREE.BufferAttribute;
  const colAttr = pointsGeo.getAttribute('color') as THREE.BufferAttribute;
  const linePosAttr = linesGeo.getAttribute('position') as THREE.BufferAttribute;
  const lineColAttr = linesGeo.getAttribute('color') as THREE.BufferAttribute;

  // Update active click sonar pulses
  for (let s = activeSonars.length - 1; s >= 0; s -= 1) {
    const sonar = activeSonars[s];
    const age = t - sonar.bornAt;
    if (age > 2.4) {
      waveGroup.remove(sonar.ringMesh);
      (sonar.ringMesh.material as THREE.Material).dispose();
      activeSonars.splice(s, 1);
    } else {
      const radius = 0.35 + age * 6.5;
      const fade = Math.max(0, 1 - age / 2.4);
      sonar.ringMesh.scale.setScalar(radius);
      (sonar.ringMesh.material as THREE.MeshBasicMaterial).opacity = fade * 0.7;
    }
  }

  const springStiffness = 38;
  const springDamping = 7.6;
  const webRadiusSq = CURSOR_WEB_RADIUS * CURSOR_WEB_RADIUS;
  nearestBuf.length = 0;

  // 1. Update Sensor Wave Mesh Nodes & collect nearby nodes for cursor spider-web
  for (let i = 0; i < NODE_COUNT; i += 1) {
    const { x, z } = baseCoords[i];
    const dx = x - smoothCursorX;
    const dz = z - smoothCursorZ;
    const distSq = dx * dx + dz * dz;

    let targetY = ambientWaveY(x, z, t);
    let highlight = 0;

    if (pointerInCanvas && distSq < webRadiusSq) {
      nearestBuf.push({ idx: i, distSq });
      const dist = Math.sqrt(distSq);
      const influence = Math.exp(-(dist * dist) / 4.2);
      targetY += influence * 0.72;
      highlight = Math.max(highlight, influence * 0.95);
    }

    for (let s = 0; s < activeSonars.length; s += 1) {
      const sonar = activeSonars[s];
      const age = t - sonar.bornAt;
      const waveR = 0.35 + age * 6.5;
      const sDist = Math.hypot(x - sonar.cx, z - sonar.cz);
      const band = Math.abs(sDist - waveR);
      if (band < 1.35) {
        const env = (1 - band / 1.35) * Math.max(0, 1 - age / 2.4);
        targetY += Math.cos((band / 1.35) * Math.PI * 0.5) * env * 0.95;
        highlight = Math.max(highlight, env * 0.95);
      }
    }

    const disp = targetY - nodeSpringY[i];
    nodeVelY[i] += (disp * springStiffness - nodeVelY[i] * springDamping) * dt;
    nodeSpringY[i] += nodeVelY[i] * dt;

    posAttr.setXYZ(i, x, nodeSpringY[i], z);

    const bIdx = i * 3;
    const r = Math.min(1, baseColors[bIdx] + highlight * 0.56);
    const g = Math.min(1, baseColors[bIdx + 1] + highlight * 0.44);
    const b = Math.min(1, baseColors[bIdx + 2] + highlight * 0.24);
    colAttr.setXYZ(i, r, g, b);
  }
  posAttr.needsUpdate = true;
  colAttr.needsUpdate = true;

  // 2. Update Wave Mesh Grid Segments
  const lpArr = linePosAttr.array as Float32Array;
  const lcArr = lineColAttr.array as Float32Array;
  const pArr = posAttr.array as Float32Array;
  const cArr = colAttr.array as Float32Array;

  for (let i = 0; i < lineIndexPairs.length; i += 1) {
    const [a, b] = lineIndexPairs[i];
    const ai = a * 3;
    const bi = b * 3;
    const o = i * 6;
    lpArr[o] = pArr[ai];
    lpArr[o + 1] = pArr[ai + 1];
    lpArr[o + 2] = pArr[ai + 2];
    lpArr[o + 3] = pArr[bi];
    lpArr[o + 4] = pArr[bi + 1];
    lpArr[o + 5] = pArr[bi + 2];

    lcArr[o] = cArr[ai];
    lcArr[o + 1] = cArr[ai + 1];
    lcArr[o + 2] = cArr[ai + 2];
    lcArr[o + 3] = cArr[bi];
    lcArr[o + 4] = cArr[bi + 1];
    lcArr[o + 5] = cArr[bi + 2];
  }
  linePosAttr.needsUpdate = true;
  lineColAttr.needsUpdate = true;

  // 3. Interactive Cursor "Spider-Web" Telemetry Lines (nearest 12-14 mesh nodes)
  const webPosAttr = cursorWebGeo.getAttribute('position') as THREE.BufferAttribute;
  const webColAttr = cursorWebGeo.getAttribute('color') as THREE.BufferAttribute;
  const wpArr = webPosAttr.array as Float32Array;
  const wcArr = webColAttr.array as Float32Array;

  const cursorSurfaceY = ambientWaveY(smoothCursorX, smoothCursorZ, t) + 0.34;
  if (pointerInCanvas && !isCompactViewport && nearestBuf.length > 0) {
    nearestBuf.sort((a, b) => a.distSq - b.distSq);
    const linkCount = Math.min(MAX_CURSOR_WEB_LINKS, nearestBuf.length);
    for (let k = 0; k < linkCount; k += 1) {
      const { idx, distSq } = nearestBuf[k];
      const dist = Math.sqrt(distSq);
      const strength = Math.pow(Math.max(0, 1 - dist / CURSOR_WEB_RADIUS), 1.25);
      const ni = idx * 3;
      const o = k * 6;

      wpArr[o] = smoothCursorX;
      wpArr[o + 1] = cursorSurfaceY;
      wpArr[o + 2] = smoothCursorZ;
      wpArr[o + 3] = pArr[ni];
      wpArr[o + 4] = pArr[ni + 1];
      wpArr[o + 5] = pArr[ni + 2];

      // Luminous crisp sky-white at cursor focal point -> soft blue fade at connected mesh node
      wcArr[o] = 0.72 * strength;
      wcArr[o + 1] = 0.94 * strength;
      wcArr[o + 2] = 1.0 * strength;
      wcArr[o + 3] = 0.16 * strength;
      wcArr[o + 4] = 0.56 * strength;
      wcArr[o + 5] = 0.96 * strength;
    }
    cursorWebGeo.setDrawRange(0, linkCount * 2);
    webPosAttr.needsUpdate = true;
    webColAttr.needsUpdate = true;
  } else {
    cursorWebGeo.setDrawRange(0, 0);
  }

  // Soft glowing cursor beacon & surface ring
  if (cursorRingMesh && cursorHaloSprite) {
    const showCursor = pointerInCanvas && !isCompactViewport;
    const ringMat = cursorRingMesh.material as THREE.MeshBasicMaterial;
    const haloMat = cursorHaloSprite.material as THREE.SpriteMaterial;
    const targetRingOp = showCursor ? 0.52 : 0;
    const targetHaloOp = showCursor ? 0.78 : 0;
    ringMat.opacity += (targetRingOp - ringMat.opacity) * (1 - Math.exp(-dt * 10));
    haloMat.opacity += (targetHaloOp - haloMat.opacity) * (1 - Math.exp(-dt * 10));
    cursorRingMesh.position.set(smoothCursorX, cursorSurfaceY - 0.18, smoothCursorZ);
    cursorRingMesh.scale.setScalar(1 + Math.sin(t * 4.0) * 0.08);
    cursorHaloSprite.position.set(smoothCursorX, cursorSurfaceY, smoothCursorZ);
  }

  // 4. Gently Drift Star-Field Dust
  if (starDustPoints) {
    starDustPoints.rotation.y = t * 0.025;
  }

  // 5. Wide 3D-Depth Floating Drift + Soft Repulsion + Magnetic Nearest-Icon Illumination
  const activeHover = hoveredPillarIdx.value;
  const boundX = isMobilePhone ? 2.65 : isCompactViewport ? 3.8 : 5.2;
  const boundY = isMobilePhone ? 1.32 : isCompactViewport ? 2.55 : 2.95;
  const boundZ = isMobilePhone ? 1.35 : isCompactViewport ? 2.4 : 3.2;
  const minSeparation = isMobilePhone ? 1.88 : isCompactViewport ? 2.65 : 3.35;
  const baseIconSize = isMobilePhone ? 1.54 : isCompactViewport ? 1.34 : 1.38;

  // Identify magnetically nearest pillar to pointer
  magneticPillarIdx = -1;
  let nearestPointerDist = Infinity;
  if (pointerInCanvas) {
    for (let i = 0; i < pillarNodes.length; i += 1) {
      const d = pillarNodes[i].pos.distanceTo(cursorIconLocal);
      if (d < nearestPointerDist) {
        nearestPointerDist = d;
        magneticPillarIdx = i;
      }
    }
    if (nearestPointerDist > (isCompactViewport ? 4.8 : 5.6)) {
      magneticPillarIdx = -1;
    }
  }
  const focusedIdx = activeHover !== null ? activeHover : magneticPillarIdx;

  for (let i = 0; i < pillarNodes.length; i += 1) {
    const node = pillarNodes[i];
    const s = node.spec;

    // Gentle independent floating drift across expansive x/y/z depth
    const tx =
      Math.sin(t * s.freqX * 0.72 + s.phaseX + node.randOffset.x) * boundX * 0.78 +
      Math.cos(t * s.freqX * 0.39 + s.phaseZ) * boundX * 0.22;
    const ty =
      Math.cos(t * s.freqY * 0.74 + s.phaseY + node.randOffset.y) * boundY * 0.74 +
      Math.sin(t * s.freqY * 0.44 + s.phaseX) * boundY * 0.26;
    const tz =
      Math.sin(t * s.freqZ * 0.68 + s.phaseZ + node.randOffset.z) * boundZ * 0.85;

    node.target.set(tx, ty, tz);

    const springK = 1.15;
    node.vel.x += (node.target.x - node.pos.x) * springK * dt;
    node.vel.y += (node.target.y - node.pos.y) * springK * dt;
    node.vel.z += (node.target.z - node.pos.z) * springK * dt;

    // Subtle magnetic illumination & drift response on nearest / hovered icon
    let prox = 0;
    if (pointerInCanvas) {
      diffTmp.subVectors(cursorIconLocal, node.pos);
      const d = diffTmp.length();
      const maxReach = isCompactViewport ? 4.5 : 5.4;
      if (d < maxReach && d > 0.05) {
        prox = (1 - d / maxReach) * (i === focusedIdx ? 1.25 : 0.45);
        if (d > 1.5 && i === focusedIdx) {
          node.vel.addScaledVector(diffTmp.normalize(), prox * 0.52 * dt);
        }
      }
    }
    node.proximityBoost += (Math.min(1, prox) - node.proximityBoost) * (1 - Math.exp(-dt * 6.5));
    node.clickWave = Math.max(0, node.clickWave - dt * 1.1);
  }

  // Generous pairwise repulsion so icons stay expansively spread across 3D depth (never clumped)
  for (let i = 0; i < pillarNodes.length; i += 1) {
    for (let j = i + 1; j < pillarNodes.length; j += 1) {
      const a = pillarNodes[i];
      const b = pillarNodes[j];
      diffTmp.subVectors(b.pos, a.pos);
      const dist = diffTmp.length();
      if (dist < minSeparation && dist > 0.001) {
        const push = ((minSeparation - dist) / minSeparation) * 7.2 * dt;
        diffTmp.divideScalar(dist);
        a.vel.addScaledVector(diffTmp, -push);
        b.vel.addScaledVector(diffTmp, push);
      }
    }
  }

  // Integrate damped velocity & apply depth perspective scaling + click pulse wave ring
  const damping = Math.exp(-dt * 2.55);
  for (let i = 0; i < pillarNodes.length; i += 1) {
    const node = pillarNodes[i];
    const isFocused = focusedIdx === i;
    node.vel.multiplyScalar(damping);
    node.pos.addScaledVector(node.vel, dt);

    node.pos.x = Math.max(-boundX, Math.min(boundX, node.pos.x));
    node.pos.y = Math.max(-boundY, Math.min(boundY, node.pos.y));
    node.pos.z = Math.max(-boundZ, Math.min(boundZ, node.pos.z));
    node.group.position.copy(node.pos);

    const depthNorm = (node.pos.z + boundZ) / (2 * boundZ);
    const depthScale = 0.72 + depthNorm * 0.46; // Strong cinematic 3D parallax depth
    const interactiveLift = (isFocused ? 1.18 : 1) + node.proximityBoost * 0.14 + node.clickWave * 0.18;
    const targetScale = baseIconSize * depthScale * interactiveLift;
    node.iconScale += (targetScale - node.iconScale) * (1 - Math.exp(-dt * 8.5));
    node.iconSprite.scale.set(node.iconScale, node.iconScale, 1);

    const depthOrder = Math.round(depthNorm * 14);
    node.iconSprite.renderOrder = 20 + depthOrder;
    node.haloSprite.renderOrder = 10 + depthOrder;
    const isMobileSelected = isMobilePhone && mobileTappedPillarIdx.value === i;
    const mobilePulse = isMobilePhone ? Math.sin(t * 2.05 + i * 1.25) * 0.09 : 0;
    const baseNodeOpacity =
      isFocused || isMobileSelected
        ? 1.0
        : isMobilePhone
          ? Math.min(1, 0.9 + depthNorm * 0.1 + node.clickWave * 0.1)
          : Math.min(1, 0.72 + depthNorm * 0.28 + node.proximityBoost * 0.18);
    (node.iconSprite.material as THREE.SpriteMaterial).opacity = baseNodeOpacity;

    const targetHalo =
      (isFocused || isMobileSelected
        ? 2.85
        : (isMobilePhone ? 2.25 : 1.9) + node.proximityBoost * 0.6 + node.clickWave * 1.15) *
      depthScale;
    node.haloScale += (targetHalo - node.haloScale) * (1 - Math.exp(-dt * 8));
    node.haloSprite.scale.set(node.haloScale, node.haloScale, 1);
    (node.haloSprite.material as THREE.SpriteMaterial).opacity = Math.min(
      0.98,
      (isFocused || isMobileSelected ? 0.92 : isMobilePhone ? 0.72 + mobilePulse : 0.52) +
        node.clickWave * 0.35,
    );

    // Expanding luminous pulse wave ring on click/tap
    if (camera) {
      node.pulseRing.lookAt(camera.position);
    }
    const prMat = node.pulseRing.material as THREE.MeshBasicMaterial;
    if (node.clickWave > 0.01) {
      const waveProgress = 1 - node.clickWave;
      const ringScale = (1.0 + waveProgress * 2.4) * depthScale;
      node.pulseRing.scale.setScalar(ringScale);
      prMat.opacity = node.clickWave * 0.85;
      node.pulseRing.visible = true;
    } else {
      prMat.opacity = 0;
      node.pulseRing.visible = false;
    }
  }

  // 6. Smoothly Curving Luminous Energy Arcs (QuadraticBezierCurve3) — Only Closest Pairs / Focused Node
  const connectRadius = isCompactViewport ? 5.2 : 6.4;
  const pairRanking: Array<{ k: number; dist: number; boosted: boolean }> = [];
  for (let k = 0; k < PILLAR_PAIRS.length; k += 1) {
    const [ia, ib] = PILLAR_PAIRS[k];
    const dist = pillarNodes[ia].pos.distanceTo(pillarNodes[ib].pos);
    const boosted = focusedIdx === ia || focusedIdx === ib;
    if (dist < (boosted ? connectRadius * 1.2 : connectRadius)) {
      pairRanking.push({ k, dist: boosted ? dist * 0.72 : dist, boosted });
    }
  }
  pairRanking.sort((a, b) => a.dist - b.dist);
  const allowedPairs = new Set<number>();
  const maxActiveArcs = focusedIdx >= 0 ? 4 : 3;
  for (let i = 0; i < Math.min(maxActiveArcs, pairRanking.length); i += 1) {
    allowedPairs.add(pairRanking[i].k);
  }

  for (let k = 0; k < pairArcs.length; k += 1) {
    const arc = pairArcs[k];
    const [ia, ib] = PILLAR_PAIRS[k];
    const na = pillarNodes[ia];
    const nb = pillarNodes[ib];
    const dist = na.pos.distanceTo(nb.pos);
    const isBoosted = focusedIdx === ia || focusedIdx === ib;
    const radiusCap = isBoosted ? connectRadius * 1.2 : connectRadius;
    const targetStrength = allowedPairs.has(k)
      ? Math.min(1, smoothstep(radiusCap, 2.2, dist) * (isBoosted ? 1.22 : 0.85))
      : 0;

    arc.strength += (targetStrength - arc.strength) * (1 - Math.exp(-dt * 4.8));

    if (arc.strength > 0.015) {
      arc.line.visible = true;
      arcMidPt.addVectors(na.pos, nb.pos).multiplyScalar(0.5);
      const bow = Math.min(2.2, dist * 0.32) * arc.bendSign;
      arc.ctrl.set(
        arcMidPt.x + Math.sin(t * 0.55 + k) * 0.45,
        arcMidPt.y + bow * 0.72 + Math.cos(t * 0.48 + k) * 0.28,
        arcMidPt.z + Math.abs(bow) * 0.48,
      );

      arc.curve.v0.copy(na.pos);
      arc.curve.v1.copy(arc.ctrl);
      arc.curve.v2.copy(nb.pos);

      const posAttr = arc.geo.getAttribute('position') as THREE.BufferAttribute;
      const colAttr = arc.geo.getAttribute('color') as THREE.BufferAttribute;
      const pArrArc = posAttr.array as Float32Array;
      const cArrArc = colAttr.array as Float32Array;

      arcColorA.setHex(na.spec.colorNum);
      arcColorB.setHex(nb.spec.colorNum);

      for (let s = 0; s <= ARC_SEGMENTS; s += 1) {
        const u = s / ARC_SEGMENTS;
        arc.curve.getPoint(u, arcSamplePt);
        const o = s * 3;
        pArrArc[o] = arcSamplePt.x;
        pArrArc[o + 1] = arcSamplePt.y;
        pArrArc[o + 2] = arcSamplePt.z;

        const archGlow = Math.sin(u * Math.PI);
        arcColorTmp.lerpColors(arcColorA, arcColorB, u).lerp(arcColorApex, archGlow * 0.52);
        const fade = (0.35 + archGlow * 0.65) * arc.strength;
        cArrArc[o] = arcColorTmp.r * fade;
        cArrArc[o + 1] = arcColorTmp.g * fade;
        cArrArc[o + 2] = arcColorTmp.b * fade;
      }
      posAttr.needsUpdate = true;
      colAttr.needsUpdate = true;
      arc.mat.opacity = Math.min(0.94, arc.strength * (isMobilePhone ? 0.9 : 0.85));

      // Traveling luminous energy packet along the curved arc
      const uPulse = (t * (0.34 + (k % 3) * 0.08) + k * 0.19) % 1;
      arc.curve.getPoint(uPulse, arcSamplePt);
      arc.pulse.position.copy(arcSamplePt);
      const pulseScale = (isMobilePhone ? 0.3 : 0.24) + Math.sin(uPulse * Math.PI) * 0.18;
      arc.pulse.scale.set(pulseScale, pulseScale, 1);
      (arc.pulse.material as THREE.SpriteMaterial).opacity = Math.min(1, arc.strength * 0.96);
    } else {
      arc.line.visible = false;
      (arc.pulse.material as THREE.SpriteMaterial).opacity = 0;
    }
  }

  // 7. Smooth Curved Magnetic Pointer Arc to Nearest Pillar Icon
  if (cursorArcLine && cursorArcGeo && cursorArcMat && cursorArcPulse) {
    const showArc = pointerInCanvas && focusedIdx >= 0;
    const targetOp = showArc ? 0.78 : 0;
    cursorArcMat.opacity += (targetOp - cursorArcMat.opacity) * (1 - Math.exp(-dt * 8));

    if (showArc && cursorArcMat.opacity > 0.02) {
      const targetNode = pillarNodes[focusedIdx];
      cursorArcLine.visible = true;
      arcMidPt.addVectors(cursorIconLocal, targetNode.pos).multiplyScalar(0.5);
      cursorArcCtrl.set(
        arcMidPt.x,
        arcMidPt.y + 0.85,
        arcMidPt.z + 0.65,
      );
      cursorArcCurve.v0.copy(cursorIconLocal);
      cursorArcCurve.v1.copy(cursorArcCtrl);
      cursorArcCurve.v2.copy(targetNode.pos);

      const posAttr = cursorArcGeo.getAttribute('position') as THREE.BufferAttribute;
      const colAttr = cursorArcGeo.getAttribute('color') as THREE.BufferAttribute;
      const pArrCur = posAttr.array as Float32Array;
      const cArrCur = colAttr.array as Float32Array;
      arcColorB.setHex(targetNode.spec.colorNum);

      for (let s = 0; s <= ARC_SEGMENTS; s += 1) {
        const u = s / ARC_SEGMENTS;
        cursorArcCurve.getPoint(u, arcSamplePt);
        const o = s * 3;
        pArrCur[o] = arcSamplePt.x;
        pArrCur[o + 1] = arcSamplePt.y;
        pArrCur[o + 2] = arcSamplePt.z;

        arcColorTmp.lerpColors(arcColorApex, arcColorB, u);
        const lum = 0.55 + Math.sin(u * Math.PI) * 0.45;
        cArrCur[o] = arcColorTmp.r * lum;
        cArrCur[o + 1] = arcColorTmp.g * lum;
        cArrCur[o + 2] = arcColorTmp.b * lum;
      }
      posAttr.needsUpdate = true;
      colAttr.needsUpdate = true;

      const uCur = (t * 0.85) % 1;
      cursorArcCurve.getPoint(uCur, arcSamplePt);
      cursorArcPulse.position.copy(arcSamplePt);
      (cursorArcPulse.material as THREE.SpriteMaterial).opacity = cursorArcMat.opacity * 0.95;
    } else {
      cursorArcLine.visible = false;
      (cursorArcPulse.material as THREE.SpriteMaterial).opacity = 0;
    }
  }

  // 8. Project Hovered Pillar Coordinates for Minimalist Desktop Tag
  if (activeHover !== null && camera && !isCompactViewport) {
    networkGroup.updateMatrixWorld(true);
    const targetNode = pillarNodes[activeHover];
    worldTmp.copy(targetNode.pos).applyMatrix4(networkGroup.matrixWorld);
    projVec.copy(worldTmp).project(camera);
    hoveredTagPos.x = Math.max(12, Math.min(88, (projVec.x * 0.5 + 0.5) * 100));
    hoveredTagPos.y = Math.max(14, Math.min(84, (-projVec.y * 0.5 + 0.5) * 100));
  }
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
  sonarRingGeo?.dispose();
  sonarRingGeo = null;
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  renderer = null;
  scene = null;
  camera = null;
  fieldGroup = null;
  waveGroup = null;
  networkGroup = null;
  starDustPoints = null;
  pointsGeo = null;
  linesGeo = null;
  cursorWebGeo = null;
  cursorHaloSprite = null;
  cursorRingMesh = null;
  cursorArcLine = null;
  cursorArcGeo = null;
  cursorArcMat = null;
  cursorArcPulse = null;
  activeSonars.length = 0;
  pillarNodes.length = 0;
  pairArcs.length = 0;
  baseCoords.length = 0;
  lineIndexPairs.length = 0;
  nearestBuf.length = 0;
  hoveredPillarIdx.value = null;
  isDraggingActive.value = false;
  pointerDown = false;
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
    const width = Math.max(1, mount.clientWidth || window.innerWidth);
    const height = Math.max(1, mount.clientHeight || 720);

    scene = new THREE.Scene();
    scene.background = null;
    scene.fog = null;

    scene.add(new THREE.AmbientLight(0xcbd5e1, 0.85));
    const key = new THREE.DirectionalLight(0xffffff, 1.0);
    key.position.set(8, 12, 10);
    scene.add(key);

    const computeResponsiveFov = (w: number, h: number): number => {
      const aspect = w / Math.max(1, h);
      if (aspect < 0.72) return 48;
      if (aspect < 1.05) return 44;
      if (aspect > 2.15) return 35;
      return 40;
    };

    camera = new THREE.PerspectiveCamera(computeResponsiveFov(width, height), width / height, 0.1, 100);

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

    buildHeroConstellationScene(scene, width);

    const orbitTarget = new THREE.Vector3();

    const applyCameraOrbit = () => {
      if (!camera) return;
      const w = mount.clientWidth || window.innerWidth;
      const h = Math.max(1, mount.clientHeight || window.innerHeight);
      const aspect = w / h;
      if (isCompactViewport) {
        orbitTarget.set(0.0, 0.75, -0.2);
        const aspectFactor = aspect < 0.75 ? 1.12 : aspect > 1.5 ? 0.92 : 1.0;
        const compactDist = (w < 440 ? 12.2 : 10.6) * aspectFactor;
        const az = smoothNx * 0.14 - smoothDragYaw;
        const el = Math.max(0.14, Math.min(0.68, 0.24 - smoothNy * 0.08 + smoothDragPitch));
        camera.position.set(
          orbitTarget.x + Math.sin(az) * Math.cos(el) * compactDist,
          orbitTarget.y + Math.sin(el) * compactDist,
          orbitTarget.z + Math.cos(az) * Math.cos(el) * compactDist,
        );
      } else {
        orbitTarget.set(aspect > 2.1 ? 2.25 : 1.9, 0.65, -0.6);
        const orbitRadius = aspect > 2.1 ? 14.6 : 15.6;
        const az = -0.16 + smoothNx * 0.18 - smoothDragYaw;
        const el = Math.max(0.14, Math.min(0.84, 0.34 - smoothNy * 0.11 + smoothDragPitch));
        camera.position.set(
          orbitTarget.x + Math.sin(az) * Math.cos(el) * orbitRadius,
          orbitTarget.y + Math.sin(el) * orbitRadius,
          orbitTarget.z + Math.cos(az) * Math.cos(el) * orbitRadius,
        );
      }
      camera.lookAt(orbitTarget);
    };

    applyCameraOrbit();
    updateScene(0, 0.016);
    renderer.render(scene, camera);

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !camera || !renderer || !scene || sceneDisposed) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      applyResponsiveNetworkLayout(w);
      camera.fov = computeResponsiveFov(w, h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      applyCameraOrbit();
      renderer.setPixelRatio(getRecommendedPixelRatio());
      renderer.setSize(w, h, false);
      renderer.render(scene, camera);
    });
    resizeObserver.observe(mount);

    const reduced = prefersReducedMotionNow();
    const clock = new THREE.Clock();

    const animate = () => {
      if (sceneDisposed) return;
      rafId = window.requestAnimationFrame(animate);
      if (!isVisible || !renderer || !scene || !camera) return;

      const dt = Math.min(0.05, Math.max(0.004, clock.getDelta()));
      const elapsed = clock.elapsedTime;
      lastClockTime = elapsed;

      const smoothK = 1 - Math.exp(-dt * 8.5);
      smoothNx += (pointerNx - smoothNx) * smoothK;
      smoothNy += (pointerNy - smoothNy) * smoothK;
      smoothCursorX += (cursorLocalX - smoothCursorX) * (1 - Math.exp(-dt * 12));
      smoothCursorZ += (cursorLocalZ - smoothCursorZ) * (1 - Math.exp(-dt * 12));
      smoothDragYaw += (dragYaw - smoothDragYaw) * (1 - Math.exp(-dt * 7));
      smoothDragPitch += (dragPitch - smoothDragPitch) * (1 - Math.exp(-dt * 7));

      if (!reduced) {
        updateScene(elapsed, dt);
      }

      applyCameraOrbit();
      renderer.render(scene, camera);
    };

    rafId = window.requestAnimationFrame(animate);
  } catch {
    webglSupported.value = false;
  }
}

onMounted(() => {
  componentUnmounted = false;
  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  if (typeof window !== 'undefined') {
    window.addEventListener('pointerup', onPointerUp, { passive: true });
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

    // Mount immediately if already within initial viewport buffer (prevents first-frame flash)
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
  if (mobileTapClearTimer !== null) {
    window.clearTimeout(mobileTapClearTimer);
    mobileTapClearTimer = null;
  }
  if (typeof window !== 'undefined') {
    window.removeEventListener('pointerup', onPointerUp);
  }
  intersectionObserver?.disconnect();
  intersectionObserver = null;
  unmountThree();
});
</script>

<template>
  <div
    ref="hostRef"
    class="relative w-full h-full select-none overflow-hidden bg-[#0B111E] touch-pan-y"
    :class="
      hoveredPillarIdx !== null
        ? 'cursor-pointer'
        : isDraggingActive
          ? 'cursor-grabbing'
          : 'cursor-grab'
    "
    @pointerdown="onPointerDown"
    @pointermove="onPointerMove"
    @pointerleave="onPointerLeave"
  >
    <div
      v-if="webglSupported"
      ref="canvasMountRef"
      class="absolute inset-0 w-full h-full z-[1]"
      role="img"
      aria-label="Interactive 3D spider-web sensor mesh with organically drifting and dynamically connecting i-TIPS, i-Vision, i-Assist, XR, and Physical AI icons"
    />

    <!-- Crisp Vector Fallback if WebGL unavailable -->
    <div v-else class="absolute inset-0 flex items-center justify-end px-8 opacity-85" aria-hidden="true">
      <svg viewBox="0 0 600 420" class="w-full max-w-xl h-auto" fill="none">
        <line x1="180" y1="140" x2="340" y2="110" stroke="#38BDF8" stroke-opacity="0.45" stroke-width="1.5" />
        <line x1="340" y1="110" x2="450" y2="220" stroke="#6366F1" stroke-opacity="0.45" stroke-width="1.5" />
        <line x1="180" y1="140" x2="290" y2="260" stroke="#14B8A6" stroke-opacity="0.45" stroke-width="1.5" />
        <line x1="290" y1="260" x2="450" y2="220" stroke="#0EA5E9" stroke-opacity="0.45" stroke-width="1.5" />
        <circle cx="180" cy="140" r="24" fill="#13213D" stroke="#2678C5" stroke-width="2" />
        <circle cx="340" cy="110" r="24" fill="#13213D" stroke="#6366F1" stroke-width="2" />
        <circle cx="290" cy="260" r="24" fill="#13213D" stroke="#14B8A6" stroke-width="2" />
        <circle cx="450" cy="220" r="24" fill="#13213D" stroke="#0EA5E9" stroke-width="2" />
        <circle cx="200" cy="310" r="24" fill="#13213D" stroke="#38BDF8" stroke-width="2" />
      </svg>
    </div>

    <!-- Desktop-Only Hovered Pillar Tag -->
    <Transition
      enter-active-class="transition duration-150 ease-out"
      enter-from-class="opacity-0 scale-95"
      enter-to-class="opacity-100 scale-100"
      leave-active-class="transition duration-120 ease-in"
      leave-from-class="opacity-100 scale-100"
      leave-to-class="opacity-0 scale-95"
    >
      <div
        v-if="hoveredPillarIdx !== null"
        class="hidden lg:block pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-[132%] rounded-xl bg-[#101827] border border-white/25 px-4 py-2.5 shadow-[0_14px_34px_-10px_rgba(0,0,0,0.9)]"
        :style="{
          left: `${hoveredTagPos.x}%`,
          top: `${hoveredTagPos.y}%`,
        }"
      >
        <div class="flex items-center gap-2 font-sans text-sm font-medium uppercase tracking-[0.08em] text-[#FFFFFF] whitespace-nowrap">
          <span
            class="w-2.5 h-2.5 rounded-full shrink-0"
            :style="{
              backgroundColor: PILLARS[hoveredPillarIdx].colorHex,
              boxShadow: `0 0 10px ${PILLARS[hoveredPillarIdx].colorHex}`,
            }"
            aria-hidden="true"
          />
          <span>{{ PILLARS[hoveredPillarIdx].hudTag }}</span>
        </div>
        <p class="mt-0.5 font-sans text-[13px] font-normal uppercase tracking-[0.06em] text-[#E2E8F0] pl-4 whitespace-nowrap">
          {{ PILLARS[hoveredPillarIdx].subtitle }}
        </p>
      </div>
    </Transition>

    <!-- Mobile / Tablet Tap Feedback Pill (Shows Tapped 3D Pillar Cleanly at Bottom) -->
    <Transition
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0 translate-y-2"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition duration-150 ease-in"
      leave-from-class="opacity-100 translate-y-0"
      leave-to-class="opacity-0 translate-y-2"
    >
      <div
        v-if="mobileTappedPillarIdx !== null"
        class="lg:hidden pointer-events-none absolute inset-x-4 bottom-4 z-20 flex justify-center"
      >
        <div class="inline-flex items-center gap-2.5 rounded-full bg-[#0F172A]/92 border border-white/25 px-4 py-2 shadow-[0_12px_30px_-8px_rgba(0,0,0,0.85)] backdrop-blur-md">
          <span
            class="w-2.5 h-2.5 rounded-full shrink-0"
            :style="{
              backgroundColor: PILLARS[mobileTappedPillarIdx].colorHex,
              boxShadow: `0 0 10px ${PILLARS[mobileTappedPillarIdx].colorHex}`,
            }"
            aria-hidden="true"
          />
          <span class="font-sans text-xs font-bold uppercase tracking-[0.06em] text-white whitespace-nowrap">
            {{ PILLARS[mobileTappedPillarIdx].hudTag }}
          </span>
          <span class="text-slate-400 text-xs" aria-hidden="true">·</span>
          <span class="font-sans text-xs font-medium text-slate-200 whitespace-nowrap">
            {{ PILLARS[mobileTappedPillarIdx].subtitle }}
          </span>
        </div>
      </div>
    </Transition>

    <!-- Desktop-Only Left Readability Scrim -->
    <div
      class="pointer-events-none hidden lg:block absolute inset-0 z-[2]"
      style="background: linear-gradient(90deg, rgba(11, 17, 30, 0.92) 0%, rgba(11, 17, 30, 0.56) 40%, rgba(11, 17, 30, 0.02) 72%);"
      aria-hidden="true"
    />
    <div
      class="pointer-events-none absolute inset-x-0 bottom-0 h-16 lg:h-28 z-[2]"
      style="background: linear-gradient(0deg, rgba(11, 17, 30, 0.96) 0%, rgba(11, 17, 30, 0) 100%);"
      aria-hidden="true"
    />
  </div>
</template>
