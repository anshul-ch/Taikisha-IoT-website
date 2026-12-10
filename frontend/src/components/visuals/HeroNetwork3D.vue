<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import * as THREE from 'three';
import {
  detectWebGLSupport,
  getRecommendedPixelRatio,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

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

const COLS = 30;
const ROWS = 18;
const SPACING_X = 1.1;
const SPACING_Z = 1.04;

// Core anchor coordinates in fieldGroup space (positioned cleanly on the right of the Hero composition)
const CORE_X = 4.6;
const CORE_Z = -1.2;

interface NetworkPulse {
  mesh: THREE.Mesh;
  axis: 'x' | 'z';
  fixedIndex: number;
  speed: number;
  offset: number;
  direction: 1 | -1;
}

interface OrbitSensor {
  group: THREE.Group;
  tetherLine: THREE.Line;
  radius: number;
  speed: number;
  phase: number;
  heightOffset: number;
  tiltAngle: number;
}

interface DataArcStream {
  sourceX: number;
  sourceZ: number;
  apexBoost: number;
  line: THREE.Line;
  packets: Array<{ mesh: THREE.Mesh; offset: number; speed: number }>;
  curve: THREE.QuadraticBezierCurve3;
}

let fieldGroup: THREE.Group | null = null;
let pointsGeo: THREE.BufferGeometry | null = null;
let linesGeo: THREE.BufferGeometry | null = null;
let cursorBeacon: THREE.Mesh | null = null;
let cursorRing: THREE.Mesh | null = null;

// Smart Plant / Edge IoT Core references
let iotCoreGroup: THREE.Group | null = null;
let coreInnerCrystal: THREE.Mesh | null = null;
let coreStatusBars: THREE.Mesh[] = [];
let corePointLight: THREE.PointLight | null = null;
let coreHaloRing: THREE.Mesh | null = null;

const baseCoords: Array<{ x: number; z: number; col: number; row: number }> = [];
const lineIndexPairs: Array<[number, number]> = [];
const pulses: NetworkPulse[] = [];
const orbitSensors: OrbitSensor[] = [];
const arcStreams: DataArcStream[] = [];

let pointerNx = 0;
let pointerNy = 0;
let smoothNx = 0;
let smoothNy = 0;
let cursorWorldX = CORE_X;
let cursorWorldZ = CORE_Z;
let smoothCursorX = CORE_X;
let smoothCursorZ = CORE_Z;
let pointerEnergy = 0;

function onGlobalPointerMove(e: PointerEvent): void {
  if (e.pointerType === 'touch') return;
  const vw = window.innerWidth || 1;
  const vh = window.innerHeight || 1;
  const nextNx = Math.max(-1, Math.min(1, (e.clientX / vw) * 2 - 1));
  const nextNy = Math.max(-1, Math.min(1, (e.clientY / vh) * 2 - 1));
  const delta = Math.hypot(nextNx - pointerNx, nextNy - pointerNy);
  pointerEnergy = Math.min(1.4, pointerEnergy + delta * 3.8);
  pointerNx = nextNx;
  pointerNy = nextNy;
  cursorWorldX = pointerNx * 11.4;
  cursorWorldZ = pointerNy * 6.0;
}

function onPointerLeave(): void {
  pointerNx = 0;
  pointerNy = 0;
}

function waveHeight(x: number, z: number, t: number, cx: number, cz: number): number {
  const harmonic =
    Math.sin(x * 0.24 + t * 0.58) * 0.54 +
    Math.cos(z * 0.3 - t * 0.44) * 0.46 +
    Math.sin((x + z) * 0.16 + t * 0.34) * 0.28;

  const dx = x - cx;
  const dz = z - cz;
  const cursorCrest = Math.exp(-(dx * dx + dz * dz) / 20.0) * 1.05;

  // Gently cradle the Smart Plant Core footprint so the plinth anchors cleanly onto the grid
  const cdx = x - CORE_X;
  const cdz = z - CORE_Z;
  const coreWell = Math.exp(-(cdx * cdx + cdz * cdz) / 14.0) * 0.35;

  const slope = x * 0.075 - z * 0.036;
  return harmonic + cursorCrest + coreWell + slope;
}

function createLuminousNodeTexture(): THREE.CanvasTexture {
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 1.5, size / 2, size / 2, size / 2);
    grad.addColorStop(0, 'rgba(255, 255, 255, 1)');
    grad.addColorStop(0.32, 'rgba(186, 230, 253, 0.92)');
    grad.addColorStop(0.65, 'rgba(56, 189, 248, 0.34)');
    grad.addColorStop(1, 'rgba(38, 120, 197, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.LineSegments | THREE.Line;
    if (anyObj.geometry) anyObj.geometry.dispose();
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        (m as THREE.PointsMaterial).map?.dispose();
        m.dispose();
      });
    } else if (mat) {
      (mat as THREE.PointsMaterial).map?.dispose();
      mat.dispose();
    }
  });
}

function addEdgedBlock(
  parent: THREE.Object3D,
  w: number,
  h: number,
  d: number,
  y: number,
  fillColor: number,
  fillOpacity: number,
  edgeColor: number,
  edgeOpacity: number,
): THREE.Mesh {
  const geo = new THREE.BoxGeometry(w, h, d);
  const mat = new THREE.MeshStandardMaterial({
    color: fillColor,
    roughness: 0.26,
    metalness: 0.45,
    transparent: fillOpacity < 1,
    opacity: fillOpacity,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.y = y;
  parent.add(mesh);

  const edgeGeo = new THREE.EdgesGeometry(geo);
  const edgeMat = new THREE.LineBasicMaterial({
    color: edgeColor,
    transparent: true,
    opacity: edgeOpacity,
  });
  mesh.add(new THREE.LineSegments(edgeGeo, edgeMat));
  return mesh;
}

function buildSmartPlantIoTCore(parentField: THREE.Group): void {
  iotCoreGroup = new THREE.Group();
  iotCoreGroup.position.set(CORE_X, 0.8, CORE_Z);
  iotCoreGroup.rotation.y = Math.PI * 0.25;
  parentField.add(iotCoreGroup);

  // Subtle base energy halo resting on the undulating telemetry field
  coreHaloRing = new THREE.Mesh(
    new THREE.RingGeometry(2.15, 2.34, 48),
    new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.36,
      side: THREE.DoubleSide,
    }),
  );
  coreHaloRing.rotation.x = -Math.PI / 2;
  coreHaloRing.position.y = 0.04;
  iotCoreGroup.add(coreHaloRing);

  // Tier 1: Wide Industrial Plant Plinth
  addEdgedBlock(iotCoreGroup, 2.75, 0.28, 2.75, 0.2, 0x101827, 0.88, 0x2678c5, 0.72);

  // Tier 2: Translucent Smoked-Glass Edge Compute Enclosure
  addEdgedBlock(iotCoreGroup, 2.1, 1.38, 2.1, 1.08, 0x16243d, 0.56, 0x38bdf8, 0.85);

  // Tier 3: Precision Top Telemetry Cap
  addEdgedBlock(iotCoreGroup, 1.48, 0.26, 1.48, 1.94, 0x101827, 0.88, 0x7dd3fc, 0.8);

  // Inner Pulsing Edge-AI / SCADA Processor Core
  const crystalGeo = new THREE.OctahedronGeometry(0.58, 0);
  const crystalMat = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    emissive: 0x38bdf8,
    emissiveIntensity: 0.85,
    roughness: 0.18,
    metalness: 0.5,
    transparent: true,
    opacity: 0.92,
  });
  coreInnerCrystal = new THREE.Mesh(crystalGeo, crystalMat);
  coreInnerCrystal.position.y = 1.08;
  iotCoreGroup.add(coreInnerCrystal);

  // 4 Vertical Glowing Rack Bus Strips along the isometric enclosure corners
  coreStatusBars = [];
  const barPositions: Array<[number, number]> = [
    [-0.92, -0.92],
    [0.92, -0.92],
    [0.92, 0.92],
    [-0.92, 0.92],
  ];
  barPositions.forEach(([bx, bz]) => {
    const bar = new THREE.Mesh(
      new THREE.BoxGeometry(0.08, 1.12, 0.08),
      new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.88,
      }),
    );
    bar.position.set(bx, 1.08, bz);
    iotCoreGroup!.add(bar);
    coreStatusBars.push(bar);
  });

  // Dedicated Core Point Light Responding to Mouse Energy
  corePointLight = new THREE.PointLight(0x38bdf8, 3.2, 16, 1.5);
  corePointLight.position.set(0, 1.6, 0);
  iotCoreGroup.add(corePointLight);

  // 6 Orbiting Glowing Sensor Nodes with Live Signal Tethers into the Hub
  orbitSensors.length = 0;
  const sensorColors = [0x38bdf8, 0x2678c5, 0x14b8a6, 0x6366f1, 0x38bdf8, 0x7dd3fc];
  for (let i = 0; i < 6; i += 1) {
    const pod = new THREE.Group();
    const housing = new THREE.Mesh(
      new THREE.BoxGeometry(0.24, 0.16, 0.24),
      new THREE.MeshStandardMaterial({
        color: 0x101827,
        roughness: 0.3,
        metalness: 0.6,
      }),
    );
    pod.add(housing);

    const led = new THREE.Mesh(
      new THREE.SphereGeometry(0.075, 12, 12),
      new THREE.MeshBasicMaterial({ color: sensorColors[i] }),
    );
    led.position.y = 0.11;
    pod.add(led);

    const podEdge = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(0.26, 0.18, 0.26)),
      new THREE.LineBasicMaterial({ color: sensorColors[i], transparent: true, opacity: 0.78 }),
    );
    pod.add(podEdge);
    iotCoreGroup.add(pod);

    const tetherGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, 1.15, 0),
      new THREE.Vector3(2.4, 1.15, 0),
    ]);
    const tetherLine = new THREE.Line(
      tetherGeo,
      new THREE.LineBasicMaterial({
        color: sensorColors[i],
        transparent: true,
        opacity: 0.24,
      }),
    );
    iotCoreGroup.add(tetherLine);

    orbitSensors.push({
      group: pod,
      tetherLine,
      radius: 2.55 + (i % 3) * 0.45,
      speed: 0.28 + (i % 3) * 0.09,
      phase: (i / 6) * Math.PI * 2,
      heightOffset: 0.85 + (i % 3) * 0.46,
      tiltAngle: (i % 2 === 0 ? 1 : -1) * 0.18,
    });
  }

  // 6 Animated Luminous Data-Packet Arcs Streaming Directly from Mesh Nodes Into the Central Core
  arcStreams.length = 0;
  const arcOrigins: Array<[number, number, number]> = [
    [-6.2, -3.6, 2.8],
    [-4.8, 3.8, 2.5],
    [0.2, 5.4, 2.4],
    [9.4, 3.6, 2.9],
    [10.2, -4.4, 3.1],
    [1.8, -6.2, 2.7],
  ];
  const packetGeo = new THREE.SphereGeometry(0.095, 12, 12);

  arcOrigins.forEach(([sx, sz, apexBoost], idx) => {
    const start = new THREE.Vector3(sx, 0, sz);
    const end = new THREE.Vector3(CORE_X, 2.0, CORE_Z);
    const mid = new THREE.Vector3((sx + CORE_X) * 0.5, apexBoost, (sz + CORE_Z) * 0.5);
    const curve = new THREE.QuadraticBezierCurve3(start, mid, end);

    const arcGeo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(28));
    const arcLine = new THREE.Line(
      arcGeo,
      new THREE.LineBasicMaterial({
        color: idx % 2 === 0 ? 0x38bdf8 : 0x2678c5,
        transparent: true,
        opacity: 0.34,
        blending: THREE.AdditiveBlending,
      }),
    );
    parentField.add(arcLine);

    const packets = [0, 0.5].map((phaseShift) => {
      const mesh = new THREE.Mesh(
        packetGeo,
        new THREE.MeshBasicMaterial({
          color: idx % 3 === 0 ? 0xe0f2fe : 0x38bdf8,
          transparent: true,
          opacity: 0.96,
        }),
      );
      parentField.add(mesh);
      return {
        mesh,
        offset: (idx * 0.17 + phaseShift) % 1,
        speed: 0.24 + (idx % 3) * 0.055,
      };
    });

    arcStreams.push({
      sourceX: sx,
      sourceZ: sz,
      apexBoost,
      line: arcLine,
      packets,
      curve,
    });
  });
}

function buildNetworkField(targetScene: THREE.Scene): void {
  fieldGroup = new THREE.Group();
  fieldGroup.position.set(1.6, -0.75, -0.8);
  fieldGroup.rotation.z = 0.035;
  targetScene.add(fieldGroup);

  const count = COLS * ROWS;
  const positions = new Float32Array(count * 3);
  const colors = new Float32Array(count * 3);

  const cTaikishaBlue = new THREE.Color(0x2678c5);
  const cLuminousCyan = new THREE.Color(0x38bdf8);
  const cIceWhite = new THREE.Color(0xe0f2fe);

  baseCoords.length = 0;
  lineIndexPairs.length = 0;

  let ptr = 0;
  for (let row = 0; row < ROWS; row += 1) {
    for (let col = 0; col < COLS; col += 1) {
      const x = (col - (COLS - 1) / 2) * SPACING_X;
      const z = (row - (ROWS - 1) / 2) * SPACING_Z;
      const idx = row * COLS + col;
      baseCoords.push({ x, z, col, row });

      const y = waveHeight(x, z, 0, cursorWorldX, cursorWorldZ);
      positions[ptr] = x;
      positions[ptr + 1] = y;
      positions[ptr + 2] = z;

      const u = col / (COLS - 1);
      const v = row / (ROWS - 1);
      const nodeColor = cTaikishaBlue
        .clone()
        .lerp(cLuminousCyan, 0.35 + u * 0.6)
        .lerp(cIceWhite, v * 0.36);

      colors[ptr] = nodeColor.r;
      colors[ptr + 1] = nodeColor.g;
      colors[ptr + 2] = nodeColor.b;
      ptr += 3;

      if (col < COLS - 1) lineIndexPairs.push([idx, idx + 1]);
      if (row < ROWS - 1) lineIndexPairs.push([idx, idx + COLS]);
    }
  }

  // 1. Luminous IoT Network Nodes
  pointsGeo = new THREE.BufferGeometry();
  pointsGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  pointsGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const spriteTex = createLuminousNodeTexture();
  const pointsMat = new THREE.PointsMaterial({
    size: 0.44,
    map: spriteTex,
    vertexColors: true,
    transparent: true,
    opacity: 0.92,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    sizeAttenuation: true,
  });
  fieldGroup.add(new THREE.Points(pointsGeo, pointsMat));

  // 2. Wireframe Telemetry Lattice
  const linePositions = new Float32Array(lineIndexPairs.length * 6);
  const lineColors = new Float32Array(lineIndexPairs.length * 6);
  for (let i = 0; i < lineIndexPairs.length; i += 1) {
    const [a, b] = lineIndexPairs[i];
    lineColors[i * 6] = colors[a * 3];
    lineColors[i * 6 + 1] = colors[a * 3 + 1];
    lineColors[i * 6 + 2] = colors[a * 3 + 2];
    lineColors[i * 6 + 3] = colors[b * 3];
    lineColors[i * 6 + 4] = colors[b * 3 + 1];
    lineColors[i * 6 + 5] = colors[b * 3 + 2];
  }

  linesGeo = new THREE.BufferGeometry();
  linesGeo.setAttribute('position', new THREE.BufferAttribute(linePositions, 3));
  linesGeo.setAttribute('color', new THREE.BufferAttribute(lineColors, 3));

  const linesMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.38,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  fieldGroup.add(new THREE.LineSegments(linesGeo, linesMat));

  // 3. Flowing Mesh Telemetry Pulses
  const pulseGeo = new THREE.SphereGeometry(0.09, 12, 12);
  const pulsePalette = [0x38bdf8, 0x7dd3fc, 0xe0f2fe, 0x2678c5];

  for (let i = 0; i < 16; i += 1) {
    const axis: 'x' | 'z' = i % 2 === 0 ? 'x' : 'z';
    const fixedIndex =
      axis === 'x'
        ? Math.floor(((i / 2 + 1) / 9) * (ROWS - 2)) + 1
        : Math.floor((((i - 1) / 2 + 1) / 9) * (COLS - 2)) + 1;

    const pMat = new THREE.MeshBasicMaterial({
      color: pulsePalette[i % pulsePalette.length],
      transparent: true,
      opacity: 0.92,
    });
    const mesh = new THREE.Mesh(pulseGeo, pMat);
    fieldGroup.add(mesh);

    pulses.push({
      mesh,
      axis,
      fixedIndex,
      speed: 0.11 + (i % 4) * 0.03,
      offset: (i * 0.19) % 1,
      direction: i % 3 === 0 ? -1 : 1,
    });
  }

  // 4. Cursor-Responsive Beacon + Ring
  cursorBeacon = new THREE.Mesh(
    new THREE.SphereGeometry(0.13, 14, 14),
    new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.85,
    }),
  );
  fieldGroup.add(cursorBeacon);

  cursorRing = new THREE.Mesh(
    new THREE.RingGeometry(0.24, 0.34, 28),
    new THREE.MeshBasicMaterial({
      color: 0x7dd3fc,
      transparent: true,
      opacity: 0.48,
      side: THREE.DoubleSide,
    }),
  );
  cursorRing.rotation.x = -Math.PI / 2;
  fieldGroup.add(cursorRing);

  // 5. Integrated 3D Smart Plant / Edge IoT Core + Orbiting Sensor Pods + Streaming Packet Arcs
  buildSmartPlantIoTCore(fieldGroup);
}

function updateNetworkGeometry(t: number): void {
  if (!pointsGeo || !linesGeo) return;
  const posAttr = pointsGeo.getAttribute('position') as THREE.BufferAttribute;
  const linePosAttr = linesGeo.getAttribute('position') as THREE.BufferAttribute;

  for (let i = 0; i < baseCoords.length; i += 1) {
    const pt = baseCoords[i];
    const y = waveHeight(pt.x, pt.z, t, smoothCursorX, smoothCursorZ);
    posAttr.setXYZ(i, pt.x, y, pt.z);
  }
  posAttr.needsUpdate = true;

  for (let i = 0; i < lineIndexPairs.length; i += 1) {
    const [a, b] = lineIndexPairs[i];
    linePosAttr.setXYZ(i * 2, posAttr.getX(a), posAttr.getY(a), posAttr.getZ(a));
    linePosAttr.setXYZ(i * 2 + 1, posAttr.getX(b), posAttr.getY(b), posAttr.getZ(b));
  }
  linePosAttr.needsUpdate = true;

  const spanX = (COLS - 1) * SPACING_X;
  const spanZ = (ROWS - 1) * SPACING_Z;
  const speedBoost = 1 + pointerEnergy * 0.42;

  for (const p of pulses) {
    const raw = (((t * p.speed + p.offset) % 1) + 1) % 1;
    const u = p.direction === 1 ? raw : 1 - raw;
    if (p.axis === 'x') {
      const px = -spanX / 2 + u * spanX;
      const pz = (p.fixedIndex - (ROWS - 1) / 2) * SPACING_Z;
      const py = waveHeight(px, pz, t, smoothCursorX, smoothCursorZ);
      p.mesh.position.set(px, py + 0.06, pz);
    } else {
      const px = (p.fixedIndex - (COLS - 1) / 2) * SPACING_X;
      const pz = -spanZ / 2 + u * spanZ;
      const py = waveHeight(px, pz, t, smoothCursorX, smoothCursorZ);
      p.mesh.position.set(px, py + 0.06, pz);
    }
  }

  // Anchor Smart Plant Core smoothly onto the live undulating mesh elevation
  const coreBaseY = waveHeight(CORE_X, CORE_Z, t, smoothCursorX, smoothCursorZ) + 0.05;
  if (iotCoreGroup) {
    iotCoreGroup.position.set(CORE_X, coreBaseY, CORE_Z);
    iotCoreGroup.rotation.y = Math.PI * 0.25 + Math.sin(t * 0.26) * 0.12 + smoothNx * 0.28;
    iotCoreGroup.rotation.x = -smoothNy * 0.14;
    iotCoreGroup.rotation.z = -smoothNx * 0.08;
  }

  if (coreInnerCrystal) {
    coreInnerCrystal.rotation.y = t * 0.85;
    coreInnerCrystal.rotation.x = Math.sin(t * 0.6) * 0.25;
    const mat = coreInnerCrystal.material as THREE.MeshStandardMaterial;
    mat.emissiveIntensity = 0.78 + Math.sin(t * 2.4) * 0.18 + pointerEnergy * 0.55;
  }

  if (coreHaloRing) {
    const hs = 1 + Math.sin(t * 1.9) * 0.06 + pointerEnergy * 0.08;
    coreHaloRing.scale.set(hs, hs, 1);
  }

  if (corePointLight) {
    corePointLight.intensity = 3.0 + Math.sin(t * 2.2) * 0.4 + pointerEnergy * 1.8;
  }

  coreStatusBars.forEach((bar, i) => {
    const pulse = 0.55 + 0.45 * Math.sin(t * 2.8 + i * 1.15);
    (bar.material as THREE.MeshBasicMaterial).opacity = Math.min(1, pulse + pointerEnergy * 0.25);
  });

  // Update orbiting sensor pods and live signal tether lines
  for (const sensor of orbitSensors) {
    const angle = t * sensor.speed + sensor.phase;
    const ox = Math.cos(angle) * sensor.radius;
    const oz = Math.sin(angle) * sensor.radius;
    const oy = sensor.heightOffset + Math.sin(angle * 2) * sensor.tiltAngle;
    sensor.group.position.set(ox, oy, oz);
    sensor.group.rotation.y = -angle;

    const linePos = sensor.tetherLine.geometry.getAttribute('position') as THREE.BufferAttribute;
    linePos.setXYZ(0, 0, 1.15, 0);
    linePos.setXYZ(1, ox, oy, oz);
    linePos.needsUpdate = true;
  }

  // Update data-packet arcs streaming from the undulating mesh directly into the Smart Plant Core
  const coreIntakeY = coreBaseY + 1.55;
  for (const stream of arcStreams) {
    const sy = waveHeight(stream.sourceX, stream.sourceZ, t, smoothCursorX, smoothCursorZ) + 0.06;
    stream.curve.v0.set(stream.sourceX, sy, stream.sourceZ);
    stream.curve.v2.set(CORE_X, coreIntakeY, CORE_Z);
    stream.curve.v1.set(
      (stream.sourceX + CORE_X) * 0.5,
      Math.max(sy, coreIntakeY) + stream.apexBoost,
      (stream.sourceZ + CORE_Z) * 0.5,
    );

    const pts = stream.curve.getPoints(28);
    const attr = stream.line.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let k = 0; k < pts.length; k += 1) {
      attr.setXYZ(k, pts[k].x, pts[k].y, pts[k].z);
    }
    attr.needsUpdate = true;

    const lineMat = stream.line.material as THREE.LineBasicMaterial;
    lineMat.opacity = Math.min(0.68, 0.3 + pointerEnergy * 0.22);

    for (const pkt of stream.packets) {
      const u = (((t * pkt.speed * speedBoost + pkt.offset) % 1) + 1) % 1;
      const pt = stream.curve.getPoint(u);
      pkt.mesh.position.copy(pt);
      const scale = 0.85 + Math.sin(u * Math.PI) * 0.55 + pointerEnergy * 0.25;
      pkt.mesh.scale.setScalar(scale);
    }
  }

  const by = waveHeight(smoothCursorX, smoothCursorZ, t, smoothCursorX, smoothCursorZ) + 0.16;
  if (cursorBeacon) {
    cursorBeacon.position.set(smoothCursorX, by, smoothCursorZ);
  }
  if (cursorRing) {
    cursorRing.position.set(smoothCursorX, by - 0.04, smoothCursorZ);
    const pulseScale = 1 + Math.sin(t * 2.6) * 0.14;
    cursorRing.scale.set(pulseScale, pulseScale, 1);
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
    scene.fog = new THREE.FogExp2(0x0b111e, 0.017);

    // Subtle studio lighting for the translucent 3D Smart Plant Core & orbiting sensor pods
    scene.add(new THREE.AmbientLight(0x94a3b8, 0.7));
    const keyLight = new THREE.DirectionalLight(0xe0f2fe, 1.35);
    keyLight.position.set(8, 12, 9);
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight(0x2678c5, 1.1);
    rimLight.position.set(-8, 5, -6);
    scene.add(rimLight);

    camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.set(-0.9, 4.4, 14.6);
    camera.lookAt(2.2, 0.2, -1.0);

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

    buildNetworkField(scene);
    updateNetworkGeometry(0);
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

    window.addEventListener('pointermove', onGlobalPointerMove, { passive: true });
    document.addEventListener('mouseleave', onPointerLeave, { passive: true });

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

      if (!reduced) {
        pointerEnergy = Math.max(0, pointerEnergy - dt * 1.4);
        const damp = 1 - Math.exp(-dt * 4.4);
        smoothNx += (pointerNx - smoothNx) * damp;
        smoothNy += (pointerNy - smoothNy) * damp;
        smoothCursorX += (cursorWorldX - smoothCursorX) * (1 - Math.exp(-dt * 5.6));
        smoothCursorZ += (cursorWorldZ - smoothCursorZ) * (1 - Math.exp(-dt * 5.6));

        camera.position.x = -0.9 + smoothNx * 1.65;
        camera.position.y = 4.4 - smoothNy * 0.85;
        camera.lookAt(2.2 + smoothNx * 0.4, 0.2 - smoothNy * 0.22, -1.0);

        updateNetworkGeometry(elapsed);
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
});

onUnmounted(() => {
  disposed = true;
  window.removeEventListener('pointermove', onGlobalPointerMove);
  document.removeEventListener('mouseleave', onPointerLeave);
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
  pulses.length = 0;
  orbitSensors.length = 0;
  arcStreams.length = 0;
  coreStatusBars.length = 0;
  baseCoords.length = 0;
  lineIndexPairs.length = 0;
});
</script>

<template>
  <div
    ref="hostRef"
    aria-hidden="true"
    class="absolute inset-0 w-full h-full pointer-events-none select-none overflow-hidden"
  >
    <!-- Subtle Atmospheric Taikisha Blue Radial Depth Behind 3D Smart Plant IoT Core -->
    <div
      class="absolute -right-[6%] top-[8%] w-[58vw] h-[58vw] max-w-[760px] max-h-[760px] rounded-full opacity-45 blur-3xl"
      style="background: radial-gradient(circle, rgba(38, 120, 197, 0.36) 0%, rgba(56, 189, 248, 0.14) 46%, transparent 72%);"
    />

    <div v-if="webglSupported" ref="canvasMountRef" class="relative z-[1] w-full h-full" />

    <!-- Clean SVG Architectural Network Fallback if WebGL unavailable -->
    <svg
      v-else
      viewBox="0 0 1440 760"
      preserveAspectRatio="xMidYMid slice"
      class="relative z-[1] w-full h-full opacity-40"
      fill="none"
    >
      <path d="M0 540 Q380 420 740 500 T1440 430" stroke="#38BDF8" stroke-width="1.4" />
      <path d="M0 600 Q380 480 740 555 T1440 490" stroke="#2678C5" stroke-width="1.2" />
      <path d="M0 660 Q380 545 740 615 T1440 555" stroke="#7DD3FC" stroke-width="1" />
    </svg>

    <!-- Balanced Left Executive Graphite (#0B111E) Readability Scrim Letting Smart Plant Core & Mesh Glow Prominently -->
    <div
      class="absolute inset-0 z-[2]"
      style="background: linear-gradient(90deg, rgba(11, 17, 30, 0.92) 0%, rgba(11, 17, 30, 0.56) 44%, rgba(11, 17, 30, 0.04) 80%);"
    />
    <div
      class="absolute inset-x-0 bottom-0 h-28 z-[2]"
      style="background: linear-gradient(0deg, rgba(11, 17, 30, 0.98) 0%, rgba(11, 17, 30, 0) 100%);"
    />
  </div>
</template>
