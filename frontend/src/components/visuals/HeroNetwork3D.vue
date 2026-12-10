<script setup lang="ts">
import { onMounted, onUnmounted, reactive, ref } from 'vue';
import * as THREE from 'three';
import {
  detectWebGLSupport,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

interface ConstellationPillar {
  id: 'i-tips' | 'i-vision' | 'i-assist' | 'xr' | 'i-motion';
  hudTag: string;
  subtitle: string;
  colorHex: string;
  colorNum: number;
  basePos: [number, number, number];
  meshAnchor: [number, number];
}

const PILLARS: ConstellationPillar[] = [
  {
    id: 'i-tips',
    hudTag: '01 · i-TIPS',
    subtitle: 'SCADA & OEE',
    colorHex: '#2678C5',
    colorNum: 0x2678c5,
    basePos: [3.2, 3.05, -0.4],
    meshAnchor: [1.6, 2.2],
  },
  {
    id: 'i-vision',
    hudTag: '02 · i-Vision',
    subtitle: 'Visual AI Studio',
    colorHex: '#4F46E5',
    colorNum: 0x4f46e5,
    basePos: [6.4, 3.65, -2.1],
    meshAnchor: [6.8, -3.8],
  },
  {
    id: 'i-assist',
    hudTag: '03 · i-Assist',
    subtitle: 'On-Premise AI',
    colorHex: '#0D9488',
    colorNum: 0x0d9488,
    basePos: [5.0, 2.45, 1.85],
    meshAnchor: [5.2, 4.4],
  },
  {
    id: 'xr',
    hudTag: '04 · XR',
    subtitle: 'Spatial Twin',
    colorHex: '#0284C7',
    colorNum: 0x0284c7,
    basePos: [8.4, 2.75, 0.35],
    meshAnchor: [9.4, 1.2],
  },
  {
    id: 'i-motion',
    hudTag: '05 · i-Motion',
    subtitle: 'Robotics R&D',
    colorHex: '#38BDF8',
    colorNum: 0x38bdf8,
    basePos: [3.9, 3.85, -3.3],
    meshAnchor: [2.2, -5.2],
  },
];

// Inter-pillar constellation topology pairs
const CONSTELLATION_EDGES: Array<[number, number]> = [
  [0, 1],
  [1, 3],
  [3, 2],
  [2, 0],
  [0, 4],
  [1, 4],
  [2, 1],
];

const hostRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);
const webglSupported = ref(true);

const hoveredPillarIdx = ref<number | null>(null);
const hoveredTagPos = reactive({ x: 65, y: 38 });
const isDraggingActive = ref(false);

let renderer: THREE.WebGLRenderer | null = null;
let scene: THREE.Scene | null = null;
let camera: THREE.PerspectiveCamera | null = null;
let resizeObserver: ResizeObserver | null = null;
let intersectionObserver: IntersectionObserver | null = null;
let rafId: number | null = null;
let isVisible = true;
let disposed = false;

// Sensor Mesh Grid Constants
const COLS = 32;
const ROWS = 20;
const NODE_COUNT = COLS * ROWS;
const SPACING_X = 1.06;
const SPACING_Z = 1.0;
const CURSOR_LINK_COUNT = 14;

let fieldGroup: THREE.Group | null = null;
let pointsGeo: THREE.BufferGeometry | null = null;
let linesGeo: THREE.BufferGeometry | null = null;
let cursorLinksGeo: THREE.BufferGeometry | null = null;
let cursorBeaconSprite: THREE.Sprite | null = null;
let cursorRingMesh: THREE.Mesh | null = null;

const baseCoords: Array<{ x: number; z: number }> = [];
const baseColors: Float32Array = new Float32Array(NODE_COUNT * 3);
const nodeSpringY: Float32Array = new Float32Array(NODE_COUNT);
const nodeVelY: Float32Array = new Float32Array(NODE_COUNT);
const lineIndexPairs: Array<[number, number]> = [];

// Reusable nearest-node buffer to avoid per-frame allocations
const nearestDist = new Float32Array(CURSOR_LINK_COUNT);
const nearestIdx = new Int32Array(CURSOR_LINK_COUNT);

// Sonar Pulses on Click
interface SonarPulse {
  cx: number;
  cz: number;
  bornAt: number;
  ringMesh: THREE.Mesh;
}
const activeSonars: SonarPulse[] = [];
let sonarRingGeo: THREE.RingGeometry | null = null;

// 5-Pillar Constellation Three.js Refs
interface PillarNodeRef {
  spec: ConstellationPillar;
  index: number;
  group: THREE.Group;
  coreMesh: THREE.Mesh;
  haloSprite: THREE.Sprite;
  hitSphere: THREE.Mesh;
  currentPos: THREE.Vector3;
  haloScale: number;
}

interface FiberArcRef {
  pillarIndices: number[];
  isDownlink: boolean;
  anchorX?: number;
  anchorZ?: number;
  curve: THREE.CatmullRomCurve3;
  line: THREE.Line;
  packets: Array<{ sprite: THREE.Sprite; progress: number; baseSpeed: number }>;
}

const pillarNodes: PillarNodeRef[] = [];
const fiberArcs: FiberArcRef[] = [];

// Raycaster & Interactive Camera Orbit State
const raycaster = new THREE.Raycaster();
const pointerNDC = new THREE.Vector2(99, 99);
const meshPlaneWorld = new THREE.Plane(new THREE.Vector3(0, 1, 0), 1.15);
const rayHitWorld = new THREE.Vector3();
const rayHitLocal = new THREE.Vector3();
const invFieldMatrix = new THREE.Matrix4();
const projVec = new THREE.Vector3();

let pointerInCanvas = false;
let pointerNx = 0;
let pointerNy = 0;
let smoothNx = 0;
let smoothNy = 0;

let cursorLocalX = 4.6;
let cursorLocalZ = 0.0;
let smoothCursorX = 4.6;
let smoothCursorZ = 0.0;

// Drag-to-Look Spherical Orbit (gently eases back on release)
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

function createGlowSpriteTexture(coreHex: string, midHex: string, outerRgba: string): THREE.CanvasTexture {
  const size = 96;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 1.5, size / 2, size / 2, size / 2);
    grad.addColorStop(0, coreHex);
    grad.addColorStop(0.28, midHex);
    grad.addColorStop(0.62, outerRgba);
    grad.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function ambientWaveY(x: number, z: number, t: number): number {
  return (
    Math.sin(x * 0.24 + t * 0.56) * 0.42 +
    Math.cos(z * 0.28 - t * 0.42) * 0.36 +
    Math.sin((x + z) * 0.15 + t * 0.32) * 0.24 +
    x * 0.055 -
    z * 0.03
  );
}

function spawnSonarPulse(cx: number, cz: number): void {
  if (!fieldGroup || !sonarRingGeo) return;

  // Keep max 4 concurrent sonar rings
  if (activeSonars.length >= 4) {
    const oldest = activeSonars.shift();
    if (oldest) {
      fieldGroup.remove(oldest.ringMesh);
      (oldest.ringMesh.material as THREE.Material).dispose();
    }
  }

  const mat = new THREE.MeshBasicMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.9,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const ringMesh = new THREE.Mesh(sonarRingGeo, mat);
  ringMesh.rotation.x = -Math.PI / 2;
  ringMesh.position.set(cx, ambientWaveY(cx, cz, lastClockTime) + 0.14, cz);
  ringMesh.scale.setScalar(0.15);
  fieldGroup.add(ringMesh);

  activeSonars.push({
    cx,
    cz,
    bornAt: lastClockTime,
    ringMesh,
  });
}

function updatePointerRay(clientX: number, clientY: number): void {
  const host = hostRef.value;
  if (!host || !camera || !fieldGroup) return;
  const rect = host.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;

  const nx = ((clientX - rect.left) / rect.width) * 2 - 1;
  const ny = ((clientY - rect.top) / rect.height) * 2 - 1;
  pointerNx = Math.max(-1, Math.min(1, nx));
  pointerNy = Math.max(-1, Math.min(1, ny));
  pointerNDC.set(pointerNx, -pointerNy);

  raycaster.setFromCamera(pointerNDC, camera);

  // 1. Raycast against the 5-Pillar Constellation nodes first
  const hitTargets = pillarNodes.map((p) => p.hitSphere);
  const hits = raycaster.intersectObjects(hitTargets, false);
  if (hits.length > 0) {
    const idx = hits[0].object.userData.pillarIndex as number;
    hoveredPillarIdx.value = idx;
  } else {
    hoveredPillarIdx.value = null;
  }

  // 2. Raycast onto the 3D sensor mesh plane for ripple + telemetry links
  if (raycaster.ray.intersectPlane(meshPlaneWorld, rayHitWorld)) {
    fieldGroup.updateMatrixWorld(true);
    invFieldMatrix.copy(fieldGroup.matrixWorld).invert();
    rayHitLocal.copy(rayHitWorld).applyMatrix4(invFieldMatrix);
    cursorLocalX = Math.max(-15, Math.min(15, rayHitLocal.x));
    cursorLocalZ = Math.max(-9.5, Math.min(9.5, rayHitLocal.z));
  }
}

function onPointerDown(e: PointerEvent): void {
  if (e.button !== 0 || e.pointerType === 'touch') return;
  pointerDown = true;
  isDraggingActive.value = true;
  downX = e.clientX;
  downY = e.clientY;
  lastX = e.clientX;
  lastY = e.clientY;
  totalDragDist = 0;
  pointerInCanvas = true;
  updatePointerRay(e.clientX, e.clientY);
}

function onPointerMove(e: PointerEvent): void {
  if (e.pointerType === 'touch') return;
  pointerInCanvas = true;

  if (pointerDown) {
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    totalDragDist += Math.hypot(dx, dy);
    dragYaw += dx * 0.0072;
    dragPitch = Math.max(-0.46, Math.min(0.42, dragPitch + dy * 0.0052));
  }

  updatePointerRay(e.clientX, e.clientY);
}

function onPointerUp(e: PointerEvent): void {
  if (!pointerDown) return;
  pointerDown = false;
  isDraggingActive.value = false;

  // Clean click (not a drag) triggers expanding circular telemetry sonar pulse across the mesh
  if (totalDragDist < 7 && Math.hypot(e.clientX - downX, e.clientY - downY) < 7) {
    updatePointerRay(e.clientX, e.clientY);
    spawnSonarPulse(cursorLocalX, cursorLocalZ);
  }
}

function onPointerLeave(): void {
  pointerInCanvas = false;
  hoveredPillarIdx.value = null;
  if (!pointerDown) {
    pointerNx = 0;
    pointerNy = 0;
  }
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.LineSegments | THREE.Line | THREE.Sprite;
    if (anyObj.geometry) anyObj.geometry.dispose();
    const mat = anyObj.material;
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

function buildHeroConstellationScene(targetScene: THREE.Scene): void {
  fieldGroup = new THREE.Group();
  fieldGroup.position.set(1.2, -1.15, -0.6);
  targetScene.add(fieldGroup);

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
      const colMix = cTaikishaBlue.clone().lerp(cSky, 0.18 + u * 0.42);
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

  // 1. Sensor Mesh Points (depthWrite: false, AdditiveBlending)
  pointsGeo = new THREE.BufferGeometry();
  pointsGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  pointsGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const nodeTex = createGlowSpriteTexture(
    'rgba(255,255,255,1)',
    'rgba(186,230,253,0.9)',
    'rgba(38,120,197,0.34)',
  );
  const pointsMat = new THREE.PointsMaterial({
    size: 0.44,
    map: nodeTex,
    vertexColors: true,
    transparent: true,
    opacity: 0.94,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    sizeAttenuation: true,
  });
  fieldGroup.add(new THREE.Points(pointsGeo, pointsMat));

  // 2. Wireframe Sensor Grid Lattice (depthWrite: false, AdditiveBlending)
  const linePositions = new Float32Array(lineIndexPairs.length * 6);
  const lineColors = new Float32Array(lineIndexPairs.length * 6);
  linesGeo = new THREE.BufferGeometry();
  linesGeo.setAttribute('position', new THREE.BufferAttribute(linePositions, 3));
  linesGeo.setAttribute('color', new THREE.BufferAttribute(lineColors, 3));

  const linesMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.34,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  fieldGroup.add(new THREE.LineSegments(linesGeo, linesMat));

  // 3. Dynamic Raycasted Cursor Telemetry Links to Closest 14 Mesh Nodes
  const linkPositions = new Float32Array(CURSOR_LINK_COUNT * 6);
  const linkColors = new Float32Array(CURSOR_LINK_COUNT * 6);
  for (let i = 0; i < CURSOR_LINK_COUNT; i += 1) {
    // Endpoint A (Cursor Focal Point): Pure luminous white
    linkColors[i * 6] = 1.0;
    linkColors[i * 6 + 1] = 1.0;
    linkColors[i * 6 + 2] = 1.0;
    // Endpoint B (Mesh Node): Luminous cyan #38BDF8
    linkColors[i * 6 + 3] = 0.22;
    linkColors[i * 6 + 4] = 0.74;
    linkColors[i * 6 + 5] = 0.97;
  }
  cursorLinksGeo = new THREE.BufferGeometry();
  cursorLinksGeo.setAttribute('position', new THREE.BufferAttribute(linkPositions, 3));
  cursorLinksGeo.setAttribute('color', new THREE.BufferAttribute(linkColors, 3));
  const cursorLinksMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.88,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  fieldGroup.add(new THREE.LineSegments(cursorLinksGeo, cursorLinksMat));

  // 4. Cursor Focal Glow Sprite & Subtle Ground Ring (depthWrite: false, AdditiveBlending)
  const beaconTex = createGlowSpriteTexture(
    'rgba(255,255,255,1)',
    'rgba(56,189,248,0.85)',
    'rgba(38,120,197,0.28)',
  );
  cursorBeaconSprite = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: beaconTex,
      transparent: true,
      opacity: 0.9,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    }),
  );
  cursorBeaconSprite.scale.set(0.85, 0.85, 1);
  fieldGroup.add(cursorBeaconSprite);

  cursorRingMesh = new THREE.Mesh(
    new THREE.RingGeometry(0.32, 0.42, 36),
    new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.55,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
    }),
  );
  cursorRingMesh.rotation.x = -Math.PI / 2;
  fieldGroup.add(cursorRingMesh);

  sonarRingGeo = new THREE.RingGeometry(0.84, 1.0, 64);

  // 5. 5-Pillar Industrial IoT Constellation (Floating Cleanly Above Right Half of Mesh)
  pillarNodes.length = 0;
  fiberArcs.length = 0;

  const coreGeo = new THREE.OctahedronGeometry(0.32, 0);
  const hitGeo = new THREE.SphereGeometry(0.85, 12, 12);
  const hitMat = new THREE.MeshBasicMaterial({ visible: false });

  PILLARS.forEach((spec, idx) => {
    const group = new THREE.Group();
    const pos = new THREE.Vector3(...spec.basePos);
    group.position.copy(pos);

    // Crisp opaque faceted core (zero transparent Z-fighting!)
    const coreMat = new THREE.MeshStandardMaterial({
      color: spec.colorNum,
      emissive: spec.colorNum,
      emissiveIntensity: 0.92,
      roughness: 0.18,
      metalness: 0.45,
      flatShading: true,
    });
    const coreMesh = new THREE.Mesh(coreGeo, coreMat);
    group.add(coreMesh);

    // Soft additive outer halo sprite (depthWrite: false, AdditiveBlending)
    const c = new THREE.Color(spec.colorNum);
    const r = Math.round(c.r * 255);
    const g = Math.round(c.g * 255);
    const b = Math.round(c.b * 255);
    const haloTex = createGlowSpriteTexture(
      'rgba(255,255,255,0.95)',
      `rgba(${r},${g},${b},0.65)`,
      `rgba(${r},${g},${b},0.16)`,
    );
    const haloSprite = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: haloTex,
        transparent: true,
        opacity: 0.92,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    );
    haloSprite.scale.set(1.55, 1.55, 1);
    group.add(haloSprite);

    // Invisible hover hit sphere for generous raycasting
    const hitSphere = new THREE.Mesh(hitGeo, hitMat);
    hitSphere.userData.pillarIndex = idx;
    group.add(hitSphere);

    fieldGroup!.add(group);
    pillarNodes.push({
      spec,
      index: idx,
      group,
      coreMesh,
      haloSprite,
      hitSphere,
      currentPos: pos.clone(),
      haloScale: 1.55,
    });
  });

  // Shared luminous light-packet sprite texture
  const pktTex = createGlowSpriteTexture(
    'rgba(255,255,255,1)',
    'rgba(125,211,252,0.9)',
    'rgba(56,189,248,0.22)',
  );

  // Build Inter-Pillar Curved CatmullRomCurve3 Fiber-Optic Arcs
  CONSTELLATION_EDGES.forEach(([aIdx, bIdx], edgeNum) => {
    const a = pillarNodes[aIdx];
    const b = pillarNodes[bIdx];
    const mid = a.currentPos.clone().lerp(b.currentPos, 0.5);
    mid.y += 0.52;
    const curve = new THREE.CatmullRomCurve3([a.currentPos.clone(), mid, b.currentPos.clone()]);

    const arcGeo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(28));
    const arcLine = new THREE.Line(
      arcGeo,
      new THREE.LineBasicMaterial({
        color: a.spec.colorNum,
        transparent: true,
        opacity: 0.45,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    );
    fieldGroup!.add(arcLine);

    const packets = [0, 0.5].map((shift) => {
      const sprite = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: pktTex,
          color: b.spec.colorNum,
          transparent: true,
          opacity: 0.95,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        }),
      );
      sprite.scale.set(0.32, 0.32, 1);
      fieldGroup!.add(sprite);
      return {
        sprite,
        progress: (edgeNum * 0.17 + shift) % 1,
        baseSpeed: 0.24 + (edgeNum % 3) * 0.05,
      };
    });

    fiberArcs.push({
      pillarIndices: [aIdx, bIdx],
      isDownlink: false,
      curve,
      line: arcLine,
      packets,
    });
  });

  // Build 5 Downlink CatmullRomCurve3 Fiber-Optic Arcs Connecting Each Pillar Down to the Live Mesh
  pillarNodes.forEach((p, idx) => {
    const [ax, az] = p.spec.meshAnchor;
    const ay = ambientWaveY(ax, az, 0);
    const start = new THREE.Vector3(ax, ay, az);
    const mid = new THREE.Vector3(
      (ax + p.currentPos.x) * 0.5,
      p.currentPos.y * 0.65 + 0.55,
      (az + p.currentPos.z) * 0.5,
    );
    const curve = new THREE.CatmullRomCurve3([start, mid, p.currentPos.clone()]);

    const arcGeo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(28));
    const arcLine = new THREE.Line(
      arcGeo,
      new THREE.LineBasicMaterial({
        color: p.spec.colorNum,
        transparent: true,
        opacity: 0.42,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    );
    fieldGroup!.add(arcLine);

    const packets = [0, 0.5].map((shift) => {
      const sprite = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: pktTex,
          color: p.spec.colorNum,
          transparent: true,
          opacity: 0.95,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        }),
      );
      sprite.scale.set(0.34, 0.34, 1);
      fieldGroup!.add(sprite);
      return {
        sprite,
        progress: (idx * 0.21 + shift) % 1,
        baseSpeed: 0.28 + (idx % 3) * 0.05,
      };
    });

    fiberArcs.push({
      pillarIndices: [idx],
      isDownlink: true,
      anchorX: ax,
      anchorZ: az,
      curve,
      line: arcLine,
      packets,
    });
  });
}

function updateScene(t: number, dt: number): void {
  if (!pointsGeo || !linesGeo || !cursorLinksGeo || !fieldGroup) return;

  const posAttr = pointsGeo.getAttribute('position') as THREE.BufferAttribute;
  const colAttr = pointsGeo.getAttribute('color') as THREE.BufferAttribute;
  const linePosAttr = linesGeo.getAttribute('position') as THREE.BufferAttribute;
  const lineColAttr = linesGeo.getAttribute('color') as THREE.BufferAttribute;

  // Update active click sonar pulses & prune finished ones
  for (let s = activeSonars.length - 1; s >= 0; s -= 1) {
    const sonar = activeSonars[s];
    const age = t - sonar.bornAt;
    if (age > 2.6) {
      fieldGroup.remove(sonar.ringMesh);
      (sonar.ringMesh.material as THREE.Material).dispose();
      activeSonars.splice(s, 1);
    } else {
      const radius = 0.35 + age * 6.8;
      const fade = Math.max(0, 1 - age / 2.6);
      sonar.ringMesh.scale.setScalar(radius);
      (sonar.ringMesh.material as THREE.MeshBasicMaterial).opacity = fade * 0.72;
    }
  }

  // Initialize nearest-14 tracking buffers
  nearestDist.fill(1e9);
  nearestIdx.fill(0);

  const springStiffness = 38;
  const springDamping = 7.6;

  // 1. Update Sensor Mesh Nodes (Spring-damped cursor ripple + click sonar waves + dynamic color brightening)
  for (let i = 0; i < NODE_COUNT; i += 1) {
    const pt = baseCoords[i];
    const dx = pt.x - smoothCursorX;
    const dz = pt.z - smoothCursorZ;
    const d2 = dx * dx + dz * dz;
    const d = Math.sqrt(d2);

    // Track closest 14 nodes to raycasted cursor point
    if (d2 < nearestDist[CURSOR_LINK_COUNT - 1]) {
      let insertAt = CURSOR_LINK_COUNT - 1;
      while (insertAt > 0 && d2 < nearestDist[insertAt - 1]) {
        nearestDist[insertAt] = nearestDist[insertAt - 1];
        nearestIdx[insertAt] = nearestIdx[insertAt - 1];
        insertAt -= 1;
      }
      nearestDist[insertAt] = d2;
      nearestIdx[insertAt] = i;
    }

    // Cursor lift & ripple wave
    const cursorWeight = pointerInCanvas ? Math.exp(-d2 / 14.5) : Math.exp(-d2 / 18.0) * 0.45;
    const cursorRipple = cursorWeight * (1.18 + Math.sin(d * 2.15 - t * 4.8) * 0.24);

    // Click sonar wave contributions
    let sonarLift = 0;
    let sonarGlow = 0;
    for (let s = 0; s < activeSonars.length; s += 1) {
      const sn = activeSonars[s];
      const age = t - sn.bornAt;
      const ringR = 0.35 + age * 6.8;
      const distToCenter = Math.hypot(pt.x - sn.cx, pt.z - sn.cz);
      const band = distToCenter - ringR;
      const envelope = Math.exp(-(band * band) / 1.45) * Math.max(0, 1 - age / 2.6);
      sonarLift += envelope * 1.15;
      sonarGlow += envelope;
    }

    const targetY = ambientWaveY(pt.x, pt.z, t) + cursorRipple + sonarLift;

    // Smooth spring physics integration
    const accel = (targetY - nodeSpringY[i]) * springStiffness - nodeVelY[i] * springDamping;
    nodeVelY[i] += accel * dt;
    nodeSpringY[i] += nodeVelY[i] * dt;

    posAttr.setXYZ(i, pt.x, nodeSpringY[i], pt.z);

    // Dynamic brightening: #2678C5 -> luminous #38BDF8 -> pure #FFFFFF
    const glow = Math.min(1, cursorWeight * 1.15 + sonarGlow * 1.1);
    const br = baseColors[i * 3];
    const bg = baseColors[i * 3 + 1];
    const bb = baseColors[i * 3 + 2];

    // First brighten toward #38BDF8 (0.22, 0.74, 0.97), then peak to #FFFFFF (1, 1, 1)
    const skyMix = Math.min(1, glow * 1.4);
    const whiteMix = Math.max(0, (glow - 0.45) / 0.55);
    const r1 = br + (0.22 - br) * skyMix;
    const g1 = bg + (0.74 - bg) * skyMix;
    const b1 = bb + (0.97 - bb) * skyMix;

    colAttr.setXYZ(
      i,
      r1 + (1.0 - r1) * whiteMix,
      g1 + (1.0 - g1) * whiteMix,
      b1 + (1.0 - b1) * whiteMix,
    );
  }
  posAttr.needsUpdate = true;
  colAttr.needsUpdate = true;

  // 2. Sync Wireframe Grid Edges + Colors
  for (let i = 0; i < lineIndexPairs.length; i += 1) {
    const [a, b] = lineIndexPairs[i];
    linePosAttr.setXYZ(i * 2, posAttr.getX(a), posAttr.getY(a), posAttr.getZ(a));
    linePosAttr.setXYZ(i * 2 + 1, posAttr.getX(b), posAttr.getY(b), posAttr.getZ(b));
    lineColAttr.setXYZ(i * 2, colAttr.getX(a), colAttr.getY(a), colAttr.getZ(a));
    lineColAttr.setXYZ(i * 2 + 1, colAttr.getX(b), colAttr.getY(b), colAttr.getZ(b));
  }
  linePosAttr.needsUpdate = true;
  lineColAttr.needsUpdate = true;

  // 3. Draw Crisp Glowing Telemetry Links from Raycasted Cursor Focal Point to Closest 14 Mesh Nodes
  const cursorFocalY = ambientWaveY(smoothCursorX, smoothCursorZ, t) + (pointerInCanvas ? 1.38 : 0.72);
  const linkPosAttr = cursorLinksGeo.getAttribute('position') as THREE.BufferAttribute;
  for (let k = 0; k < CURSOR_LINK_COUNT; k += 1) {
    const nIdx = nearestIdx[k];
    linkPosAttr.setXYZ(k * 2, smoothCursorX, cursorFocalY, smoothCursorZ);
    linkPosAttr.setXYZ(k * 2 + 1, posAttr.getX(nIdx), posAttr.getY(nIdx), posAttr.getZ(nIdx));
  }
  linkPosAttr.needsUpdate = true;

  if (cursorBeaconSprite) {
    cursorBeaconSprite.position.set(smoothCursorX, cursorFocalY, smoothCursorZ);
    (cursorBeaconSprite.material as THREE.SpriteMaterial).opacity = pointerInCanvas ? 0.96 : 0.35;
  }
  if (cursorRingMesh) {
    cursorRingMesh.position.set(smoothCursorX, cursorFocalY - 0.14, smoothCursorZ);
    const rs = 1 + Math.sin(t * 3.1) * 0.16;
    cursorRingMesh.scale.set(rs, rs, 1);
    (cursorRingMesh.material as THREE.MeshBasicMaterial).opacity = pointerInCanvas ? 0.62 : 0.22;
  }

  // 4. Animate 5-Pillar IoT Constellation Nodes (Hover Halo Boost + Faceted Core Spin)
  const activeHover = hoveredPillarIdx.value;
  for (let i = 0; i < pillarNodes.length; i += 1) {
    const node = pillarNodes[i];
    const isHov = activeHover === i;
    const floatY = Math.sin(t * 1.15 + i * 1.35) * 0.16;
    node.currentPos.set(
      node.spec.basePos[0],
      node.spec.basePos[1] + floatY,
      node.spec.basePos[2],
    );
    node.group.position.copy(node.currentPos);

    node.coreMesh.rotation.y = t * (isHov ? 1.55 : 0.55) + i;
    node.coreMesh.rotation.x = Math.sin(t * 0.8 + i) * 0.35;

    const targetCoreScale = isHov ? 1.28 : 1.0;
    node.coreMesh.scale.lerp(
      new THREE.Vector3(targetCoreScale, targetCoreScale, targetCoreScale),
      1 - Math.exp(-dt * 8),
    );

    const targetHalo = isHov ? 2.45 : 1.5 + Math.sin(t * 2.1 + i) * 0.1;
    node.haloScale += (targetHalo - node.haloScale) * (1 - Math.exp(-dt * 8));
    node.haloSprite.scale.set(node.haloScale, node.haloScale, 1);
  }

  // 5. Update Curved CatmullRomCurve3 Fiber-Optic Arcs + Traveling Light Packets
  for (const arc of fiberArcs) {
    const boosted = activeHover !== null && arc.pillarIndices.includes(activeHover);
    const speedMult = boosted ? 2.65 : 1.0;

    if (arc.isDownlink) {
      const pNode = pillarNodes[arc.pillarIndices[0]];
      const ax = arc.anchorX ?? 0;
      const az = arc.anchorZ ?? 0;
      const ay = ambientWaveY(ax, az, t) + 0.06;
      arc.curve.points[0].set(ax, ay, az);
      arc.curve.points[1].set(
        (ax + pNode.currentPos.x) * 0.5,
        pNode.currentPos.y * 0.65 + 0.52,
        (az + pNode.currentPos.z) * 0.5,
      );
      arc.curve.points[2].copy(pNode.currentPos);
    } else {
      const a = pillarNodes[arc.pillarIndices[0]].currentPos;
      const b = pillarNodes[arc.pillarIndices[1]].currentPos;
      arc.curve.points[0].copy(a);
      arc.curve.points[1].copy(a).lerp(b, 0.5);
      arc.curve.points[1].y += 0.52;
      arc.curve.points[2].copy(b);
    }

    const pts = arc.curve.getPoints(28);
    const attr = arc.line.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let k = 0; k < pts.length; k += 1) {
      attr.setXYZ(k, pts[k].x, pts[k].y, pts[k].z);
    }
    attr.needsUpdate = true;

    (arc.line.material as THREE.LineBasicMaterial).opacity = boosted ? 0.85 : 0.36;

    for (const pkt of arc.packets) {
      pkt.progress = (pkt.progress + dt * pkt.baseSpeed * speedMult) % 1;
      const pos = arc.curve.getPoint(pkt.progress);
      pkt.sprite.position.copy(pos);
      const pScale = (boosted ? 0.48 : 0.3) * (0.85 + Math.sin(pkt.progress * Math.PI) * 0.35);
      pkt.sprite.scale.set(pScale, pScale, 1);
    }
  }

  // 6. Project Hovered Constellation Node Coordinates for Minimalist Monospace HUD Tag
  if (activeHover !== null && camera) {
    fieldGroup.updateMatrixWorld(true);
    const targetNode = pillarNodes[activeHover];
    projVec.copy(targetNode.currentPos).applyMatrix4(fieldGroup.matrixWorld).project(camera);
    hoveredTagPos.x = Math.max(12, Math.min(88, (projVec.x * 0.5 + 0.5) * 100));
    hoveredTagPos.y = Math.max(14, Math.min(84, (-projVec.y * 0.5 + 0.5) * 100));
  }
}

function initThree(): void {
  const mount = canvasMountRef.value;
  if (!mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    const width = Math.max(1, mount.clientWidth || window.innerWidth);
    const height = Math.max(1, mount.clientHeight || 720);

    scene = new THREE.Scene();
    scene.background = null;
    scene.fog = new THREE.FogExp2(0x0b111e, 0.016);

    // Clean studio lights strictly for the 5 opaque faceted constellation cores
    scene.add(new THREE.AmbientLight(0xcbd5e1, 0.85));
    const key = new THREE.DirectionalLight(0xffffff, 1.35);
    key.position.set(8, 12, 10);
    scene.add(key);

    camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);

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

    buildHeroConstellationScene(scene);

    // Spherical orbit camera parameters centered toward right-mid composition
    const orbitTarget = new THREE.Vector3(2.4, 0.45, -1.0);
    const orbitRadius = 15.6;
    const baseAzimuth = -0.22;
    const baseElevation = 0.29;

    const applyCameraOrbit = () => {
      if (!camera) return;
      const az = baseAzimuth + smoothNx * 0.24 - smoothDragYaw;
      const el = Math.max(
        0.08,
        Math.min(0.88, baseElevation - smoothNy * 0.14 + smoothDragPitch),
      );
      camera.position.set(
        orbitTarget.x + Math.sin(az) * Math.cos(el) * orbitRadius,
        orbitTarget.y + Math.sin(el) * orbitRadius,
        orbitTarget.z + Math.cos(az) * Math.cos(el) * orbitRadius,
      );
      camera.lookAt(orbitTarget);
    };

    applyCameraOrbit();
    updateScene(0, 0.016);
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
      if (!isVisible || !renderer || !scene || !camera) return;

      const elapsed = clock.getElapsedTime();
      const dt = Math.min(0.05, Math.max(0.001, elapsed - prevElapsed));
      prevElapsed = elapsed;
      lastClockTime = elapsed;

      if (!reduced) {
        // Gentle release spring-back after dragging
        if (!pointerDown) {
          dragYaw *= Math.exp(-dt * 1.55);
          dragPitch *= Math.exp(-dt * 1.9);
        }

        const damp = 1 - Math.exp(-dt * 5.2);
        smoothNx += (pointerNx - smoothNx) * damp;
        smoothNy += (pointerNy - smoothNy) * damp;
        smoothDragYaw += (dragYaw - smoothDragYaw) * (1 - Math.exp(-dt * 7.5));
        smoothDragPitch += (dragPitch - smoothDragPitch) * (1 - Math.exp(-dt * 7.5));

        const cursorDamp = 1 - Math.exp(-dt * 9.5);
        smoothCursorX += (cursorLocalX - smoothCursorX) * cursorDamp;
        smoothCursorZ += (cursorLocalZ - smoothCursorZ) * cursorDamp;

        applyCameraOrbit();
        updateScene(elapsed, dt);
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
  sonarRingGeo?.dispose();
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  activeSonars.length = 0;
  pillarNodes.length = 0;
  fiberArcs.length = 0;
  baseCoords.length = 0;
  lineIndexPairs.length = 0;
});
</script>

<template>
  <!-- Interactive Raycasted 3D Hero Canvas (pointer-events-auto for drag/hover/click sonar; vertical wheel passes cleanly to Lenis) -->
  <div
    ref="hostRef"
    class="absolute inset-0 w-full h-full select-none overflow-hidden touch-pan-y"
    :class="isDraggingActive ? 'cursor-grabbing' : hoveredPillarIdx !== null ? 'cursor-pointer' : 'cursor-grab'"
    @pointerdown="onPointerDown"
    @pointermove="onPointerMove"
    @pointerleave="onPointerLeave"
  >
    <!-- Subtle Atmospheric Taikisha Blue Radial Depth Behind Sensor Mesh & 5-Pillar Constellation -->
    <div
      class="pointer-events-none absolute -right-[6%] top-[6%] w-[58vw] h-[58vw] max-w-[780px] max-h-[780px] rounded-full opacity-40 blur-3xl"
      style="background: radial-gradient(circle, rgba(38, 120, 197, 0.36) 0%, rgba(56, 189, 248, 0.14) 46%, transparent 72%);"
      aria-hidden="true"
    />

    <div v-if="webglSupported" ref="canvasMountRef" class="relative z-[1] w-full h-full" />

    <!-- Clean SVG Architectural Network Fallback if WebGL unavailable -->
    <svg
      v-else
      viewBox="0 0 1440 760"
      preserveAspectRatio="xMidYMid slice"
      class="pointer-events-none relative z-[1] w-full h-full opacity-40"
      fill="none"
      aria-hidden="true"
    >
      <path d="M0 540 Q380 420 740 500 T1440 430" stroke="#38BDF8" stroke-width="1.4" />
      <path d="M0 600 Q380 480 740 555 T1440 490" stroke="#2678C5" stroke-width="1.2" />
      <path d="M0 660 Q380 545 740 615 T1440 555" stroke="#7DD3FC" stroke-width="1" />
    </svg>

    <!-- Minimalist Monospace Hover HUD Tag Projected Over Hovered 5-Pillar Constellation Node -->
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
        class="pointer-events-none absolute z-[4] -translate-x-1/2 -translate-y-[150%] rounded-xl bg-[#0B111E]/92 backdrop-blur-md border px-3.5 py-2 shadow-xl"
        :style="{
          left: `${hoveredTagPos.x}%`,
          top: `${hoveredTagPos.y}%`,
          borderColor: `${PILLARS[hoveredPillarIdx].colorHex}80`,
        }"
      >
        <div class="flex items-center gap-2 font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#F8FAFC] whitespace-nowrap">
          <span
            class="w-2 h-2 rounded-full shrink-0"
            :style="{
              backgroundColor: PILLARS[hoveredPillarIdx].colorHex,
              boxShadow: `0 0 10px ${PILLARS[hoveredPillarIdx].colorHex}`,
            }"
            aria-hidden="true"
          />
          <span>{{ PILLARS[hoveredPillarIdx].hudTag }}</span>
        </div>
        <p class="mt-0.5 font-mono text-[9.5px] uppercase tracking-[0.12em] text-[#94A3B8] pl-4 whitespace-nowrap">
          {{ PILLARS[hoveredPillarIdx].subtitle }}
        </p>
      </div>
    </Transition>

    <!-- Balanced Left Executive Graphite (#0B111E) Readability Scrim (pointer-events-none so canvas stays 100% interactive) -->
    <div
      class="pointer-events-none absolute inset-0 z-[2]"
      style="background: linear-gradient(90deg, rgba(11, 17, 30, 0.9) 0%, rgba(11, 17, 30, 0.48) 42%, rgba(11, 17, 30, 0.02) 76%);"
      aria-hidden="true"
    />
    <div
      class="pointer-events-none absolute inset-x-0 bottom-0 h-28 z-[2]"
      style="background: linear-gradient(0deg, rgba(11, 17, 30, 0.98) 0%, rgba(11, 17, 30, 0) 100%);"
      aria-hidden="true"
    />
  </div>
</template>
