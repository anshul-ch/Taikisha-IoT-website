<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import gsap from 'gsap';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon, { type TechIconName } from '@/components/common/TechIcon.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import { scrollToModule } from '@/composables/useLenisScroll';
import { detectWebGLSupport, prefersReducedMotionNow } from '@/composables/useWebGLSupport';
import type { ModuleId } from '@/types/content';

interface GlassPlatformSpec {
  id: ModuleId;
  index: string;
  name: string;
  subtitle: string;
  icon: TechIconName;
  accent: string;
  accentHex: number;
  integratedPos: [number, number, number];
  standalonePos: [number, number, number];
  busAnchor: [number, number, number];
  hardwareIds: Array<'plc' | 'camera' | 'robotics'>;
  standaloneNote: string;
  integratedNote: string;
}

interface HardwareWaferSpec {
  id: 'plc' | 'camera' | 'robotics';
  index: string;
  label: string;
  protocols: string;
  pos: [number, number, number];
  busAnchor: [number, number, number];
}

const DEFAULT_PLATFORMS: GlassPlatformSpec[] = [
  {
    id: 'i-tips',
    index: '01',
    name: 'i-TIPS',
    subtitle: 'Industrial SCADA',
    icon: 'activity',
    accent: '#2678C5',
    accentHex: 0x2678c5,
    integratedPos: [-3.4, 1.66, -0.26],
    standalonePos: [-4.65, 1.88, 0.36],
    busAnchor: [-3.2, 0.05, -0.22],
    hardwareIds: ['plc'],
    standaloneNote:
      'Operates as an independent SCADA plane for real-time OEE analytics, shift runtime, and PLC health.',
    integratedNote:
      'Streams live PLC telemetry and equipment alarms through the Air-Gapped Bus to i-Assist and XR.',
  },
  {
    id: 'i-vision',
    index: '02',
    name: 'i-Vision',
    subtitle: 'Visual AI Studio',
    icon: 'scan-eye',
    accent: '#4F46E5',
    accentHex: 0x4f46e5,
    integratedPos: [-1.7, 1.74, -0.56],
    standalonePos: [-2.32, 1.94, -0.48],
    busAnchor: [-1.6, 0.05, -0.35],
    hardwareIds: ['camera'],
    standaloneNote:
      'Runs local multi-camera inspection, no-code workflows, and AI Studio training on a dedicated GPU node.',
    integratedNote:
      'Publishes real-time defect events to i-Assist and streams camera pose guidance to i-Motion over the bus.',
  },
  {
    id: 'i-assist',
    index: '03',
    name: 'i-Assist',
    subtitle: 'On-Premise AI',
    icon: 'mic',
    accent: '#0D9488',
    accentHex: 0x0d9488,
    integratedPos: [0, 1.78, -0.68],
    standalonePos: [0, 1.98, 0.42],
    busAnchor: [0, 0.05, -0.4],
    hardwareIds: ['plc', 'camera'],
    standaloneNote:
      'Runs air-gapped on plant SOPs and manuals via voice and chat in English, Hindi, and Japanese.',
    integratedNote:
      'Correlates live i-TIPS SCADA telemetry and i-Vision QA alerts over the bus for instant root-cause answers.',
  },
  {
    id: 'xr',
    index: '04',
    name: 'XR',
    subtitle: 'Spatial Twin',
    icon: 'box-3d',
    accent: '#0284C7',
    accentHex: 0x0284c7,
    integratedPos: [1.7, 1.74, -0.56],
    standalonePos: [2.32, 1.94, -0.48],
    busAnchor: [1.6, 0.05, -0.35],
    hardwareIds: ['robotics', 'plc'],
    standaloneNote:
      'Delivers standalone 1:1 CAD plant walkthroughs, LOTO safety training, and commissioning reviews locally.',
    integratedNote:
      'Overlays live i-TIPS station states and active fault telemetry onto 3D plant twins over the local bus.',
  },
  {
    id: 'i-motion',
    index: '05',
    name: 'i-Motion',
    subtitle: 'Applied Robotics',
    icon: 'bot',
    accent: '#38BDF8',
    accentHex: 0x38bdf8,
    integratedPos: [3.4, 1.66, -0.26],
    standalonePos: [4.65, 1.88, 0.36],
    busAnchor: [3.2, 0.05, -0.22],
    hardwareIds: ['robotics', 'camera'],
    standaloneNote:
      'Executes deterministic closed-loop conveyor robotics and Raspberry Pi motion control locally on edge hardware.',
    integratedNote:
      'Fuses i-Vision pose streams and conveyor encoders across the bus for synchronized robotic pick-and-place.',
  },
];

const DEFAULT_HARDWARE: HardwareWaferSpec[] = [
  {
    id: 'plc',
    index: 'HW 01',
    label: 'PLCs & Paint Shops',
    protocols: 'OPC-UA · Modbus TCP',
    pos: [-3.25, -1.62, 0.35],
    busAnchor: [-2.85, -0.05, 0.3],
  },
  {
    id: 'camera',
    index: 'HW 02',
    label: 'Cameras & Edge GPUs',
    protocols: 'RTSP / GigE · Inference',
    pos: [0, -1.62, 0.56],
    busAnchor: [0, -0.05, 0.45],
  },
  {
    id: 'robotics',
    index: 'HW 03',
    label: 'Robotics & CAD Twins',
    protocols: 'Local REST / gRPC · glTF',
    pos: [3.25, -1.62, 0.35],
    busAnchor: [2.85, -0.05, 0.3],
  },
];

const { architecture } = useSiteContent();

const platforms = computed<GlassPlatformSpec[]>(() =>
  DEFAULT_PLATFORMS.map((base) => {
    const apiItem = architecture.value.modules.find((m) => m.id === base.id);
    if (!apiItem) return base;
    return {
      ...base,
      index: apiItem.index || base.index,
      name: apiItem.name || base.name,
      standaloneNote: apiItem.standaloneNote || base.standaloneNote,
      integratedNote: apiItem.integratedNote || base.integratedNote,
    };
  }),
);

const hardwarePads = computed<HardwareWaferSpec[]>(() =>
  DEFAULT_HARDWARE.map((base) => {
    const apiItem = architecture.value.hardware.find((h) => h.id === base.id);
    if (!apiItem) return base;
    return {
      ...base,
      index: apiItem.index || base.index,
      label: apiItem.label || base.label,
      protocols: apiItem.protocols || base.protocols,
    };
  }),
);

const archHeadlineLines: RevealLineSpec[] = [
  { text: 'Standalone Power.', class: 'text-[#64748B]' },
  { text: 'Integrated Intelligence.', class: 'text-[#0F172A]' },
];

const mode = ref<'standalone' | 'integrated'>('integrated');
const hoveredId = ref<ModuleId | null>(null);
const selectedId = ref<ModuleId>('i-tips');
const webglSupported = ref(true);

const viewportRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);

const activePlatform = computed<GlassPlatformSpec>(() => {
  const id = hoveredId.value ?? selectedId.value;
  return platforms.value.find((p) => p.id === id) ?? platforms.value[0];
});

interface ProjectedLabel {
  x: number;
  y: number;
  visible: boolean;
}

const platformLabels = reactive<Record<ModuleId, ProjectedLabel>>({
  'i-tips': { x: 16, y: 20, visible: true },
  'i-vision': { x: 33, y: 15, visible: true },
  'i-assist': { x: 50, y: 13, visible: true },
  xr: { x: 67, y: 15, visible: true },
  'i-motion': { x: 84, y: 20, visible: true },
});

const hardwareLabels = reactive<Record<'plc' | 'camera' | 'robotics', ProjectedLabel>>({
  plc: { x: 22, y: 82, visible: true },
  camera: { x: 50, y: 84, visible: true },
  robotics: { x: 78, y: 82, visible: true },
});

// ─── Three.js NVIDIA / Apple Silicon 3-Tier Layered Glass Stack State ────────
let scene: THREE.Scene | null = null;
let camera: THREE.PerspectiveCamera | null = null;
let renderer: THREE.WebGLRenderer | null = null;
let controls: OrbitControls | null = null;
let pmremGen: THREE.PMREMGenerator | null = null;
let envRT: THREE.WebGLRenderTarget | null = null;
let stackRoot: THREE.Group | null = null;
let busPlaneGroup: THREE.Group | null = null;
let busGlassMat: THREE.MeshPhysicalMaterial | null = null;
let busCircuitMat: THREE.MeshBasicMaterial | null = null;
let busRimMat: THREE.LineBasicMaterial | null = null;
let resizeObserver: ResizeObserver | null = null;
let intersectionObserver: IntersectionObserver | null = null;
let rafId: number | null = null;
let isInView = true;

interface GlassTileRig {
  spec: GlassPlatformSpec;
  group: THREE.Group;
  hitMesh: THREE.Mesh;
  glassMat: THREE.MeshPhysicalMaterial;
  rimMat: THREE.LineBasicMaterial;
  glowMat: THREE.MeshBasicMaterial;
  lanePadMesh: THREE.Mesh;
  lanePadMat: THREE.MeshBasicMaterial;
}

interface OpticalBeam {
  curve: THREE.CatmullRomCurve3;
  coreMat: THREE.MeshBasicMaterial;
  haloMat: THREE.MeshBasicMaterial;
  pulseMesh: THREE.Mesh;
  pulseMat: THREE.MeshBasicMaterial;
  speed: number;
  phase: number;
  reverse: boolean;
  kind: 'integrated-top' | 'integrated-bot' | 'standalone-direct';
  moduleId?: ModuleId;
  hardwareId?: 'plc' | 'camera' | 'robotics';
}

interface BusParticle {
  mesh: THREE.Mesh;
  mat: THREE.MeshBasicMaterial;
  laneZ: number;
  speed: number;
  dir: number;
  xPos: number;
}

interface HardwarePadRig {
  spec: HardwareWaferSpec;
  group: THREE.Group;
  rimMat: THREE.LineBasicMaterial;
  glowMat: THREE.MeshBasicMaterial;
}

const tileRigs: GlassTileRig[] = [];
const opticalBeams: OpticalBeam[] = [];
const busParticles: BusParticle[] = [];
const hardwareRigs: HardwarePadRig[] = [];
const pickableMeshes: THREE.Mesh[] = [];

// Smooth GSAP blend: 1 = integrated, 0 = standalone
const modeBlend = { value: 1 };
let modeTween: gsap.core.Tween | null = null;

const raycaster = new THREE.Raycaster();
const pointerNdc = new THREE.Vector2(-99, -99);
let pointerDownPos = { x: 0, y: 0 };

function getMaxAnisotropy(): number {
  return renderer ? Math.max(4, renderer.capabilities.getMaxAnisotropy()) : 8;
}

function createRoundedRectShape(width: number, depth: number, radius: number): THREE.Shape {
  const hw = width / 2;
  const hd = depth / 2;
  const r = Math.min(radius, hw, hd);
  const shape = new THREE.Shape();
  shape.moveTo(-hw + r, -hd);
  shape.lineTo(hw - r, -hd);
  shape.quadraticCurveTo(hw, -hd, hw, -hd + r);
  shape.lineTo(hw, hd - r);
  shape.quadraticCurveTo(hw, hd, hw - r, hd);
  shape.lineTo(-hw + r, hd);
  shape.quadraticCurveTo(-hw, hd, -hw, hd - r);
  shape.lineTo(-hw, -hd + r);
  shape.quadraticCurveTo(-hw, -hd, -hw + r, -hd);
  return shape;
}

/**
 * Razor-thin beveled translucent glass wafer (height ~0.08 total, lying flat in XZ)
 */
function createThinGlassWaferGeometry(
  width: number,
  depth: number,
  height = 0.056,
  cornerRadius = 0.14,
): THREE.BufferGeometry {
  const shape = createRoundedRectShape(width, depth, cornerRadius);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: height,
    bevelEnabled: true,
    bevelThickness: 0.012,
    bevelSize: 0.012,
    bevelSegments: 3,
    curveSegments: 16,
  });
  geo.rotateX(-Math.PI / 2);
  geo.center();
  return geo;
}

function createPerimeterLineGeometry(
  width: number,
  depth: number,
  cornerRadius = 0.14,
  yOffset = 0.044,
): THREE.BufferGeometry {
  const shape = createRoundedRectShape(width + 0.018, depth + 0.018, cornerRadius + 0.01);
  const pts2d = shape.getPoints(48);
  const pts3d = pts2d.map((p) => new THREE.Vector3(p.x, yOffset, -p.y));
  return new THREE.BufferGeometry().setFromPoints(pts3d);
}

function createGlowOrbTexture(hexColor: string): THREE.CanvasTexture {
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 1, size / 2, size / 2, size / 2);
    grad.addColorStop(0, '#FFFFFF');
    grad.addColorStop(0.32, hexColor);
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/**
 * High-DPI 2048x1024 Etched Circuit Trace & Protocol Texture for the Middle Integration Bus Wafer
 */
function createIntegrationBusTexture(): THREE.CanvasTexture {
  const w = 2048;
  const h = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, w, h);

    // Fine wafer engineering micro-grid
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.12)';
    ctx.lineWidth = 2;
    for (let x = 64; x < w; x += 64) {
      ctx.beginPath();
      ctx.moveTo(x, 36);
      ctx.lineTo(x, h - 36);
      ctx.stroke();
    }
    for (let y = 64; y < h; y += 64) {
      ctx.beginPath();
      ctx.moveTo(36, y);
      ctx.lineTo(w - 36, y);
      ctx.stroke();
    }

    // Four glowing horizontal bus circuit lanes
    const laneYs = [220, 412, 612, 804];
    laneYs.forEach((ly, idx) => {
      ctx.strokeStyle = idx % 2 === 0 ? 'rgba(38, 120, 197, 0.85)' : 'rgba(56, 189, 248, 0.78)';
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(92, ly);
      ctx.lineTo(w - 92, ly);
      ctx.stroke();

      // Solder vias / port junctions along each bus lane
      for (let vx = 180; vx <= w - 180; vx += 280) {
        ctx.beginPath();
        ctx.arc(vx, ly, 12, 0, Math.PI * 2);
        ctx.fillStyle = '#0B111E';
        ctx.fill();
        ctx.lineWidth = 4;
        ctx.strokeStyle = '#38BDF8';
        ctx.stroke();
      }
    });

    // Orthogonal vertical cross-ties between bus tracks
    const crossXs = [320, 680, 1024, 1368, 1728];
    crossXs.forEach((cx) => {
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.42)';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx, 130);
      ctx.lineTo(cx, h - 130);
      ctx.stroke();

      // Glowing wafer anchor pads
      ctx.beginPath();
      ctx.arc(cx, 316, 18, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(56, 189, 248, 0.25)';
      ctx.fill();
      ctx.strokeStyle = '#38BDF8';
      ctx.lineWidth = 4;
      ctx.stroke();
    });

    // Etched Title Banner on Front Edge of Bus Plane
    ctx.fillStyle = 'rgba(11, 17, 30, 0.88)';
    ctx.fillRect(620, 464, 808, 96);
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.72)';
    ctx.lineWidth = 3;
    ctx.strokeRect(620, 464, 808, 96);

    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#FFFFFF';
    ctx.font = '700 34px "JetBrains Mono", monospace';
    ctx.fillText('AIR-GAPPED ON-PREMISE INTEGRATION BUS', w / 2, 512);

    // Four Etched Protocol Pills across lower bus lanes
    const protocols = ['OPC-UA', 'MODBUS TCP', 'RTSP / GIGE', 'LOCAL REST / GRPC'];
    const pillXs = [330, 770, 1220, 1690];
    protocols.forEach((proto, i) => {
      const px = pillXs[i];
      const py = 708;
      const pw = i === 3 ? 350 : 260;
      ctx.fillStyle = 'rgba(15, 23, 42, 0.92)';
      ctx.fillRect(px - pw / 2, py - 32, pw, 64);
      ctx.strokeStyle = '#38BDF8';
      ctx.lineWidth = 3;
      ctx.strokeRect(px - pw / 2, py - 32, pw, 64);

      ctx.fillStyle = '#E0F2FE';
      ctx.font = '700 28px "JetBrains Mono", monospace';
      ctx.fillText(proto, px, py);
    });
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

function createWaferTopCircuitTexture(accentHex: string, code: string): THREE.CanvasTexture {
  const w = 512;
  const h = 360;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, w, h);

    // Subtle silicon die traces
    ctx.strokeStyle = `${accentHex}66`;
    ctx.lineWidth = 3;
    ctx.strokeRect(24, 24, w - 48, h - 48);

    ctx.strokeStyle = `${accentHex}44`;
    ctx.lineWidth = 2;
    for (let x = 80; x < w - 60; x += 64) {
      ctx.beginPath();
      ctx.moveTo(x, 42);
      ctx.lineTo(x, h - 42);
      ctx.stroke();
    }

    // Corner micro-vias
    [
      [44, 44],
      [w - 44, 44],
      [44, h - 44],
      [w - 44, h - 44],
    ].forEach(([cx, cy]) => {
      ctx.beginPath();
      ctx.arc(cx, cy, 7, 0, Math.PI * 2);
      ctx.fillStyle = accentHex;
      ctx.fill();
    });

    // Crisp etched index stamp
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#FFFFFF';
    ctx.font = '700 44px "JetBrains Mono", monospace';
    ctx.fillText(code, w / 2, h / 2);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

function buildMiddleBusWafer(): THREE.Group {
  const group = new THREE.Group();
  group.position.set(0, 0, 0);
  busParticles.length = 0;

  const waferGeo = createThinGlassWaferGeometry(9.0, 2.75, 0.048, 0.24);
  busGlassMat = new THREE.MeshPhysicalMaterial({
    color: 0x0f172a,
    metalness: 0.28,
    roughness: 0.14,
    clearcoat: 1.0,
    clearcoatRoughness: 0.1,
    transparent: true,
    opacity: 0.78,
  });
  group.add(new THREE.Mesh(waferGeo, busGlassMat));

  // Etched glowing circuit trace top layer
  busCircuitMat = new THREE.MeshBasicMaterial({
    map: createIntegrationBusTexture(),
    transparent: true,
    opacity: 0.96,
    depthWrite: false,
  });
  const circuitPlane = new THREE.Mesh(new THREE.PlaneGeometry(8.85, 2.62), busCircuitMat);
  circuitPlane.rotation.x = -Math.PI / 2;
  circuitPlane.position.y = 0.04;
  group.add(circuitPlane);

  // Luminous perimeter rim
  busRimMat = new THREE.LineBasicMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.92,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  group.add(new THREE.LineLoop(createPerimeterLineGeometry(9.0, 2.75, 0.24, 0.042), busRimMat));

  // Zipping luminous cyan particles along the 4 etched horizontal bus tracks
  const laneZs = [-0.76, -0.26, 0.26, 0.76];
  const particleGeo = new THREE.SphereGeometry(0.046, 10, 10);
  laneZs.forEach((lz, lIdx) => {
    for (let i = 0; i < 6; i += 1) {
      const mat = new THREE.MeshBasicMaterial({
        color: lIdx % 2 === 0 ? 0x38bdf8 : 0x60a5fa,
        transparent: true,
        opacity: 0.95,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      });
      const mesh = new THREE.Mesh(particleGeo, mat);
      const startX = -4.1 + (i / 6) * 8.2;
      mesh.position.set(startX, 0.065, lz);
      group.add(mesh);
      busParticles.push({
        mesh,
        mat,
        laneZ: lz,
        speed: 1.45 + (lIdx % 2) * 0.45 + (i % 3) * 0.18,
        dir: lIdx % 2 === 0 ? 1 : -1,
        xPos: startX,
      });
    }
  });

  return group;
}

function buildTopGlassTile(spec: GlassPlatformSpec): GlassTileRig {
  const group = new THREE.Group();
  group.position.set(...spec.integratedPos);

  // Ultra-thin beveled translucent dark-glass wafer (height ~0.08)
  const waferGeo = createThinGlassWaferGeometry(1.48, 1.04, 0.056, 0.14);
  const glassMat = new THREE.MeshPhysicalMaterial({
    color: 0x0f172a,
    emissive: new THREE.Color(spec.accentHex),
    emissiveIntensity: 0.16,
    metalness: 0.24,
    roughness: 0.12,
    clearcoat: 1.0,
    clearcoatRoughness: 0.08,
    transparent: true,
    opacity: 0.84,
  });
  const waferMesh = new THREE.Mesh(waferGeo, glassMat);
  group.add(waferMesh);

  // Subtle etched die stamp on glass top surface
  const topDecal = new THREE.Mesh(
    new THREE.PlaneGeometry(1.38, 0.95),
    new THREE.MeshBasicMaterial({
      map: createWaferTopCircuitTexture(spec.accent, spec.index),
      transparent: true,
      opacity: 0.88,
      depthWrite: false,
    }),
  );
  topDecal.rotation.x = -Math.PI / 2;
  topDecal.position.y = 0.044;
  group.add(topDecal);

  // Glowing colored top perimeter rim
  const rimMat = new THREE.LineBasicMaterial({
    color: spec.accentHex,
    transparent: true,
    opacity: 0.95,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  group.add(new THREE.LineLoop(createPerimeterLineGeometry(1.48, 1.04, 0.14, 0.046), rimMat));

  // Additive soft halo glow plane underneath tile
  const glowMat = new THREE.MeshBasicMaterial({
    map: createGlowOrbTexture(spec.accent),
    transparent: true,
    opacity: 0.35,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const glowPlane = new THREE.Mesh(new THREE.PlaneGeometry(2.15, 1.65), glowMat);
  glowPlane.rotation.x = -Math.PI / 2;
  glowPlane.position.y = -0.042;
  group.add(glowPlane);

  // Standalone direct base landing ring (appears directly below separated tile in Standalone Mode)
  const lanePadMat = new THREE.MeshBasicMaterial({
    color: spec.accentHex,
    transparent: true,
    opacity: 0.0,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const lanePadMesh = new THREE.Mesh(new THREE.RingGeometry(0.42, 0.5, 32), lanePadMat);
  lanePadMesh.rotation.x = -Math.PI / 2;
  lanePadMesh.position.set(spec.standalonePos[0], -1.62, spec.standalonePos[2]);
  stackRoot!.add(lanePadMesh);

  // Raycast hit target
  const hitMesh = new THREE.Mesh(
    new THREE.BoxGeometry(1.65, 0.45, 1.25),
    new THREE.MeshBasicMaterial({ visible: false }),
  );
  hitMesh.userData.moduleId = spec.id;
  group.add(hitMesh);
  pickableMeshes.push(hitMesh);

  return {
    spec,
    group,
    hitMesh,
    glassMat,
    rimMat,
    glowMat,
    lanePadMesh,
    lanePadMat,
  };
}

function buildHardwareWafer(spec: HardwareWaferSpec): HardwarePadRig {
  const group = new THREE.Group();
  group.position.set(...spec.pos);

  const waferGeo = createThinGlassWaferGeometry(2.45, 1.38, 0.052, 0.16);
  const glassMat = new THREE.MeshPhysicalMaterial({
    color: 0x0f172a,
    emissive: new THREE.Color(0x2678c5),
    emissiveIntensity: 0.14,
    metalness: 0.32,
    roughness: 0.16,
    clearcoat: 0.9,
    transparent: true,
    opacity: 0.86,
  });
  group.add(new THREE.Mesh(waferGeo, glassMat));

  const decal = new THREE.Mesh(
    new THREE.PlaneGeometry(2.3, 1.24),
    new THREE.MeshBasicMaterial({
      map: createWaferTopCircuitTexture('#38BDF8', spec.index),
      transparent: true,
      opacity: 0.85,
      depthWrite: false,
    }),
  );
  decal.rotation.x = -Math.PI / 2;
  decal.position.y = 0.042;
  group.add(decal);

  const rimMat = new THREE.LineBasicMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.78,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  group.add(new THREE.LineLoop(createPerimeterLineGeometry(2.45, 1.38, 0.16, 0.044), rimMat));

  const glowMat = new THREE.MeshBasicMaterial({
    map: createGlowOrbTexture('#2678C5'),
    transparent: true,
    opacity: 0.32,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const glowPlane = new THREE.Mesh(new THREE.PlaneGeometry(3.1, 2.0), glowMat);
  glowPlane.rotation.x = -Math.PI / 2;
  glowPlane.position.y = -0.04;
  group.add(glowPlane);

  return { spec, group, rimMat, glowMat };
}

function addOpticalFiberBeam(
  parent: THREE.Group,
  points: THREE.Vector3[],
  colorHex: number,
  options: {
    speed: number;
    phase: number;
    reverse?: boolean;
    kind: OpticalBeam['kind'];
    moduleId?: ModuleId;
    hardwareId?: 'plc' | 'camera' | 'robotics';
  },
): void {
  const curve = new THREE.CatmullRomCurve3(points);

  // Additive thin optical core stream
  const coreMat = new THREE.MeshBasicMaterial({
    color: colorHex,
    transparent: true,
    opacity: options.kind === 'standalone-direct' ? 0 : 0.72,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  parent.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.015, 8, false), coreMat));

  // Additive soft outer optical halo
  const haloMat = new THREE.MeshBasicMaterial({
    color: colorHex,
    transparent: true,
    opacity: options.kind === 'standalone-direct' ? 0 : 0.2,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  parent.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.04, 8, false), haloMat));

  // Luminous traveling pulse bead
  const pulseMat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: options.kind === 'standalone-direct' ? 0 : 0.96,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const pulseMesh = new THREE.Mesh(new THREE.SphereGeometry(0.052, 10, 10), pulseMat);
  parent.add(pulseMesh);

  opticalBeams.push({
    curve,
    coreMat,
    haloMat,
    pulseMesh,
    pulseMat,
    speed: options.speed,
    phase: options.phase,
    reverse: Boolean(options.reverse),
    kind: options.kind,
    moduleId: options.moduleId,
    hardwareId: options.hardwareId,
  });
}

function buildGlassStackScene(): void {
  if (!stackRoot) return;

  tileRigs.length = 0;
  opticalBeams.length = 0;
  hardwareRigs.length = 0;
  pickableMeshes.length = 0;

  // Fine Perspective Blueprint Grid Below Bottom Hardware Wafers
  const grid = new THREE.GridHelper(18, 36, 0x2678c5, 0x1e293b);
  grid.position.y = -1.96;
  const gMat = grid.material as THREE.Material;
  gMat.transparent = true;
  gMat.opacity = 0.34;
  stackRoot.add(grid);

  // Tier 2: Middle Luminous Integration Bus Wafer
  busPlaneGroup = buildMiddleBusWafer();
  stackRoot.add(busPlaneGroup);

  // Tier 1: Five Top Translucent Glass Platform Tiles
  DEFAULT_PLATFORMS.forEach((spec) => {
    const rig = buildTopGlassTile(spec);
    stackRoot!.add(rig.group);
    tileRigs.push(rig);
  });

  // Tier 3: Three Bottom Hardware Base Wafers
  DEFAULT_HARDWARE.forEach((hw) => {
    const rig = buildHardwareWafer(hw);
    stackRoot!.add(rig.group);
    hardwareRigs.push(rig);
  });

  // Luminous Optical Fiber Beams (Integrated: Top 5 -> Middle Bus)
  tileRigs.forEach((rig, idx) => {
    const start = new THREE.Vector3(
      rig.spec.integratedPos[0],
      rig.spec.integratedPos[1] - 0.05,
      rig.spec.integratedPos[2],
    );
    const end = new THREE.Vector3(...rig.spec.busAnchor);
    const mid = new THREE.Vector3(
      (start.x + end.x) * 0.5,
      (start.y + end.y) * 0.5,
      (start.z + end.z) * 0.5 + 0.14,
    );
    addOpticalFiberBeam(stackRoot!, [start, mid, end], rig.spec.accentHex, {
      speed: 0.48 + (idx % 3) * 0.07,
      phase: idx * 0.21,
      kind: 'integrated-top',
      moduleId: rig.spec.id,
    });

    // Standalone Direct Downward Lane Optical Beam (Reveals Smoothly When Bus Retracts)
    const sTop = new THREE.Vector3(
      rig.spec.standalonePos[0],
      rig.spec.standalonePos[1] - 0.05,
      rig.spec.standalonePos[2],
    );
    const sMid = new THREE.Vector3(
      rig.spec.standalonePos[0],
      0.15,
      rig.spec.standalonePos[2],
    );
    const sBot = new THREE.Vector3(
      rig.spec.standalonePos[0],
      -1.6,
      rig.spec.standalonePos[2],
    );
    addOpticalFiberBeam(stackRoot!, [sTop, sMid, sBot], rig.spec.accentHex, {
      speed: 0.42 + (idx % 2) * 0.09,
      phase: idx * 0.18,
      kind: 'standalone-direct',
      moduleId: rig.spec.id,
    });
  });

  // Luminous Optical Fiber Beams (Integrated: Middle Bus -> Bottom 3 Hardware Pads)
  hardwareRigs.forEach((hw, idx) => {
    const start = new THREE.Vector3(...hw.spec.busAnchor);
    const end = new THREE.Vector3(hw.spec.pos[0], hw.spec.pos[1] + 0.05, hw.spec.pos[2]);
    const mid = new THREE.Vector3(
      (start.x + end.x) * 0.5,
      (start.y + end.y) * 0.5,
      (start.z + end.z) * 0.5 + 0.12,
    );
    addOpticalFiberBeam(stackRoot!, [start, mid, end], 0x38bdf8, {
      speed: 0.44 + idx * 0.06,
      phase: 0.15 + idx * 0.26,
      reverse: idx === 1,
      kind: 'integrated-bot',
      hardwareId: hw.spec.id,
    });
  });
}

function animateModeTransition(targetMode: 'standalone' | 'integrated'): void {
  const isIntegrated = targetMode === 'integrated';
  const duration = prefersReducedMotionNow() ? 0 : 0.92;

  modeTween?.kill();
  modeTween = gsap.to(modeBlend, {
    value: isIntegrated ? 1 : 0,
    duration,
    ease: 'power3.inOut',
  });

  tileRigs.forEach((rig, idx) => {
    const dest = isIntegrated ? rig.spec.integratedPos : rig.spec.standalonePos;
    gsap.to(rig.group.position, {
      x: dest[0],
      y: dest[1],
      z: dest[2],
      duration,
      delay: duration ? idx * 0.03 : 0,
      ease: 'power3.inOut',
    });
  });

  if (busPlaneGroup) {
    gsap.to(busPlaneGroup.position, {
      y: isIntegrated ? 0 : -0.78,
      duration,
      ease: 'power3.inOut',
    });
    gsap.to(busPlaneGroup.scale, {
      x: isIntegrated ? 1 : 0.76,
      y: isIntegrated ? 1 : 0.76,
      z: isIntegrated ? 1 : 0.76,
      duration,
      ease: 'power3.inOut',
    });
  }
}

watch(mode, (next) => {
  animateModeTransition(next);
});

const tmpProj = new THREE.Vector3();

function projectWorld(worldPos: THREE.Vector3, target: ProjectedLabel): void {
  if (!camera) return;
  tmpProj.copy(worldPos).project(camera);
  target.visible = tmpProj.z >= -1 && tmpProj.z <= 1;
  target.x = Math.max(8, Math.min(92, (tmpProj.x * 0.5 + 0.5) * 100));
  target.y = Math.max(9, Math.min(89, (-tmpProj.y * 0.5 + 0.5) * 100));
}

function onPointerDown(e: PointerEvent): void {
  pointerDownPos = { x: e.clientX, y: e.clientY };
}

function onPointerMove(e: PointerEvent): void {
  const host = viewportRef.value;
  if (!host || !camera || !pickableMeshes.length) return;
  const rect = host.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;

  pointerNdc.set(
    ((e.clientX - rect.left) / rect.width) * 2 - 1,
    -((e.clientY - rect.top) / rect.height) * 2 + 1,
  );
  raycaster.setFromCamera(pointerNdc, camera);
  const hits = raycaster.intersectObjects(pickableMeshes, false);
  hoveredId.value = hits.length > 0 ? ((hits[0].object.userData.moduleId as ModuleId) ?? null) : null;
}

function onPointerUp(e: PointerEvent): void {
  const dist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
  if (dist < 6 && hoveredId.value) {
    selectedId.value = hoveredId.value;
  }
}

function onPointerLeave(): void {
  hoveredId.value = null;
}

function initThree(): void {
  const mount = canvasMountRef.value;
  if (!mount) return;
  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    const width = Math.max(1, mount.clientWidth || 1080);
    const height = Math.max(1, mount.clientHeight || 560);

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b111e);
    scene.fog = null;

    camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 80);
    camera.position.set(0, 4.15, 11.4);

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: false,
      powerPreference: 'high-performance',
    });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    // Subtle specular studio reflections for thin translucent glass wafers
    pmremGen = new THREE.PMREMGenerator(renderer);
    envRT = pmremGen.fromScene(new RoomEnvironment(), 0.04);
    scene.environment = envRT.texture;

    scene.add(new THREE.AmbientLight(0xdbeafe, 0.65));
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.4);
    keyLight.position.set(6, 12, 8);
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight(0x38bdf8, 1.1);
    rimLight.position.set(-7, 5, -6);
    scene.add(rimLight);

    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enableZoom = false; // Never trap Lenis page scroll!
    controls.enablePan = false;
    controls.minPolarAngle = Math.PI * 0.16;
    controls.maxPolarAngle = Math.PI * 0.46;
    controls.minAzimuthAngle = -Math.PI * 0.42;
    controls.maxAzimuthAngle = Math.PI * 0.42;
    controls.target.set(0, 0.05, 0);
    controls.update();

    stackRoot = new THREE.Group();
    scene.add(stackRoot);

    buildGlassStackScene();
    animateModeTransition(mode.value);

    const clock = new THREE.Clock();
    const worldTmp = new THREE.Vector3();

    const loop = () => {
      rafId = window.requestAnimationFrame(loop);
      if (!isInView || !renderer || !scene || !camera || !controls || !stackRoot) return;

      const dt = Math.min(0.05, clock.getDelta());
      const t = clock.elapsedTime;
      const b = modeBlend.value; // 1 = integrated, 0 = standalone
      const sFactor = 1 - b;
      const activeId = hoveredId.value ?? selectedId.value;
      const activeSpec = platforms.value.find((p) => p.id === activeId);

      controls.update();
      stackRoot.updateMatrixWorld(true);

      // 1. Update Middle Integration Bus Wafer & Zipping Cyan Particles
      if (busGlassMat) busGlassMat.opacity = 0.14 + b * 0.66;
      if (busCircuitMat) busCircuitMat.opacity = 0.12 + b * 0.84;
      if (busRimMat) busRimMat.opacity = 0.16 + b * 0.78;

      busParticles.forEach((bp) => {
        bp.xPos += bp.dir * bp.speed * dt * (0.2 + b * 0.8);
        if (bp.xPos > 4.2) bp.xPos = -4.2;
        if (bp.xPos < -4.2) bp.xPos = 4.2;
        bp.mesh.position.set(bp.xPos, 0.065, bp.laneZ);
        bp.mesh.visible = b > 0.08;
        bp.mat.opacity = b * 0.95;
      });

      // 2. Update 5 Top Thin Translucent Glass Tiles & Project Non-Overlapping White Pills
      tileRigs.forEach((rig, idx) => {
        const isActive = rig.spec.id === activeId;
        const floatY = Math.sin(t * 1.45 + idx * 0.95) * 0.035;
        rig.glassMat.emissiveIntensity = isActive ? 0.52 : 0.14;
        rig.rimMat.opacity = isActive ? 1.0 : 0.68;
        rig.glowMat.opacity = isActive ? 0.72 : 0.28;
        rig.lanePadMat.opacity = sFactor * (isActive ? 0.85 : 0.42);
        rig.lanePadMesh.visible = sFactor > 0.03;

        const targetScale = isActive ? 1.07 : 1.0;
        rig.group.scale.lerp(new THREE.Vector3(targetScale, 1, targetScale), 0.12);

        worldTmp.set(0, 0.34 + floatY, 0).applyMatrix4(rig.group.matrixWorld);
        projectWorld(worldTmp, platformLabels[rig.spec.id]);
      });

      // 3. Update Luminous Optical Fiber Beams & Traveling Pulses
      opticalBeams.forEach((beam) => {
        if (beam.kind === 'standalone-direct') {
          const isActive = beam.moduleId === activeId;
          beam.coreMat.opacity = sFactor * (isActive ? 0.92 : 0.45);
          beam.haloMat.opacity = sFactor * (isActive ? 0.28 : 0.11);
          const u = (t * beam.speed * (isActive ? 1.3 : 1) + beam.phase) % 1;
          beam.curve.getPointAt(u, beam.pulseMesh.position);
          beam.pulseMesh.visible = sFactor > 0.08;
          beam.pulseMat.opacity = sFactor * (isActive ? 1.0 : 0.72);
        } else {
          const highlighted =
            (beam.moduleId && beam.moduleId === activeId) ||
            (beam.hardwareId && activeSpec?.hardwareIds.includes(beam.hardwareId));
          beam.coreMat.opacity = b * (highlighted ? 0.95 : 0.42);
          beam.haloMat.opacity = b * (highlighted ? 0.3 : 0.1);
          const rawU = (t * beam.speed * (highlighted ? 1.35 : 1) + beam.phase) % 1;
          const u = beam.reverse ? 1 - rawU : rawU;
          beam.curve.getPointAt(u, beam.pulseMesh.position);
          beam.pulseMesh.visible = b > 0.08;
          beam.pulseMat.opacity = b * (highlighted ? 1.0 : 0.78);
        }
      });

      // 4. Update 3 Sleek Hardware Base Wafers & Project Crisp Dark Labels
      hardwareRigs.forEach((hw) => {
        const linked = b > 0.3 && Boolean(activeSpec?.hardwareIds.includes(hw.spec.id));
        hw.rimMat.opacity = linked ? 1.0 : 0.55;
        hw.glowMat.opacity = linked ? 0.65 : 0.26;
        worldTmp.set(0, -0.22, 0.72).applyMatrix4(hw.group.matrixWorld);
        projectWorld(worldTmp, hardwareLabels[hw.spec.id]);
      });

      renderer.render(scene, camera);
    };

    loop();

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !camera || !renderer) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(w, h, false);
    });
    resizeObserver.observe(mount);

    intersectionObserver = new IntersectionObserver(
      (entries) => {
        isInView = Boolean(entries[0]?.isIntersecting);
      },
      { threshold: 0.02 },
    );
    intersectionObserver.observe(mount);
  } catch {
    webglSupported.value = false;
  }
}

onMounted(() => {
  initThree();
});

onUnmounted(() => {
  modeTween?.kill();
  if (rafId !== null) window.cancelAnimationFrame(rafId);
  resizeObserver?.disconnect();
  intersectionObserver?.disconnect();
  controls?.dispose();
  envRT?.dispose();
  pmremGen?.dispose();
  if (scene) {
    scene.traverse((obj) => {
      if ((obj as THREE.Mesh).geometry) (obj as THREE.Mesh).geometry.dispose();
      const mat = (obj as THREE.Mesh).material;
      if (Array.isArray(mat)) mat.forEach((m) => m.dispose());
      else if (mat) mat.dispose();
    });
  }
  renderer?.dispose();
  renderer = null;
  scene = null;
  camera = null;
});
</script>

<template>
  <div class="space-y-8">
    <!-- Section Header + Clean Standalone ↔ Integrated Mode Toggle -->
    <div data-lower-reveal class="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
      <div class="max-w-2xl space-y-4">
        <p class="section-kicker">
          MODULAR ARCHITECTURE
        </p>
        <RevealText
          tag="h2"
          :lines="archHeadlineLines"
          class="font-display text-fluid-h2 font-bold"
        />
        <p class="text-fluid-lead text-[#334155]">
          Deploy any platform in its own independent lane, or stack all five over our luminous
          air-gapped on-premise integration bus.
        </p>
      </div>

      <!-- Segmented Mode Switcher -->
      <div
        class="inline-flex rounded-xl border border-slate-200 bg-white p-1.5 shadow-xs self-start lg:self-end shrink-0"
        role="group"
        aria-label="Architecture deployment mode"
      >
        <button
          type="button"
          class="min-h-[44px] px-4 sm:px-5 rounded-lg font-mono text-sm font-semibold transition-all duration-200 flex items-center gap-2"
          :class="
            mode === 'standalone'
              ? 'bg-[#0F172A] text-white shadow-xs'
              : 'text-[#334155] hover:text-[#0F172A]'
          "
          :aria-pressed="mode === 'standalone'"
          @click="mode = 'standalone'"
        >
          <span
            class="w-2 h-2 rounded-full"
            :class="mode === 'standalone' ? 'bg-[#38BDF8]' : 'bg-slate-300'"
            aria-hidden="true"
          />
          <span>Standalone Mode</span>
        </button>

        <button
          type="button"
          class="min-h-[44px] px-4 sm:px-5 rounded-lg font-mono text-sm font-semibold transition-all duration-200 flex items-center gap-2"
          :class="
            mode === 'integrated'
              ? 'bg-[#2678C5] text-white shadow-xs'
              : 'text-[#334155] hover:text-[#0F172A]'
          "
          :aria-pressed="mode === 'integrated'"
          @click="mode = 'integrated'"
        >
          <span
            class="w-2 h-2 rounded-full"
            :class="mode === 'integrated' ? 'bg-white' : 'bg-slate-300'"
            aria-hidden="true"
          />
          <span>Integrated Mode</span>
        </button>
      </div>
    </div>

    <!-- Full-Width #0B111E Rounded-3xl 3D Layered Glass Stack Viewport (NVIDIA / Apple Silicon Style) -->
    <div
      ref="viewportRef"
      data-lower-reveal
      class="relative w-full h-[560px] rounded-3xl bg-[#0B111E] border border-slate-800 shadow-[0_32px_72px_-26px_rgba(11,17,30,0.58)] overflow-hidden select-none"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointerleave="onPointerLeave"
    >
      <!-- Top Viewport HUD Strip -->
      <div class="pointer-events-none absolute top-5 inset-x-6 z-20 flex flex-wrap items-center justify-between gap-3">
        <div class="inline-flex items-center gap-2.5 rounded-full bg-[#101827] border border-white/20 px-4 py-1.5 font-mono text-[13px] font-semibold uppercase tracking-[0.1em] text-white">
          <span
            class="w-2 h-2 rounded-full"
            :class="mode === 'integrated' ? 'bg-[#38BDF8]' : 'bg-emerald-400'"
            aria-hidden="true"
          />
          <span>
            {{
              mode === 'integrated'
                ? '3-TIER INTEGRATED GLASS STACK'
                : '5 INDEPENDENT STANDALONE LANES'
            }}
          </span>
        </div>

        <span class="hidden sm:inline-flex items-center gap-2 rounded-full bg-[#101827] border border-white/15 px-4 py-1.5 font-mono text-[13px] font-medium text-[#E2E8F0]">
          Drag to Rotate · Click Any Glass Tile
        </span>
      </div>

      <!-- Three.js WebGL Layered Glass Canvas -->
      <div
        v-if="webglSupported"
        ref="canvasMountRef"
        class="absolute inset-0 z-[1] w-full h-full cursor-grab active:cursor-grabbing"
      />

      <div
        v-else
        class="absolute inset-0 z-[1] flex items-center justify-center p-8 text-center text-base text-[#E2E8F0]"
      >
        Interactive 3D glass architecture requires WebGL. Use the platform controls to inspect each
        system in {{ mode }} mode.
      </div>

      <!-- Non-Overlapping Projected Crisp White Pill Labels (Top 5 Glass Tiles) & Dark Hardware Labels (Bottom 3 Pads) -->
      <div class="pointer-events-none absolute inset-0 z-10 overflow-hidden">
        <!-- 5 Crisp White Pills for Top Glass Platform Tiles -->
        <button
          v-for="plat in platforms"
          :key="`glass-pill-${plat.id}`"
          type="button"
          class="pointer-events-auto absolute -translate-x-1/2 -translate-y-full rounded-full bg-white px-3.5 py-1.5 shadow-[0_10px_24px_-6px_rgba(0,0,0,0.65)] transition-all duration-150 inline-flex items-center gap-2 whitespace-nowrap border-2"
          :style="{
            left: `${platformLabels[plat.id].x}%`,
            top: `${platformLabels[plat.id].y}%`,
            opacity: platformLabels[plat.id].visible ? 1 : 0,
            borderColor: activePlatform.id === plat.id ? plat.accent : '#FFFFFF',
            transform: `translate(-50%, -100%) scale(${activePlatform.id === plat.id ? 1.07 : 1})`,
          }"
          @mouseenter="hoveredId = plat.id"
          @mouseleave="hoveredId = null"
          @click.stop="selectedId = plat.id"
        >
          <span
            class="w-2.5 h-2.5 rounded-full shrink-0"
            :style="{ backgroundColor: plat.accent }"
            aria-hidden="true"
          />
          <span class="font-display text-sm font-bold text-[#0F172A]">{{ plat.name }}</span>
        </button>

        <!-- 3 Crisp High-Contrast Labels for Bottom Hardware Base Pads -->
        <div
          v-for="hw in hardwarePads"
          :key="`hw-pad-${hw.id}`"
          class="absolute -translate-x-1/2 rounded-xl bg-[#101827] border px-3.5 py-2 text-center shadow-lg transition-all duration-200"
          :style="{
            left: `${hardwareLabels[hw.id].x}%`,
            top: `${Math.min(78, hardwareLabels[hw.id].y)}%`,
            opacity: hardwareLabels[hw.id].visible ? 1 : 0,
            borderColor:
              mode === 'integrated' && activePlatform.hardwareIds.includes(hw.id)
                ? '#38BDF8'
                : 'rgba(255,255,255,0.18)',
          }"
        >
          <p class="font-display text-sm font-bold text-white whitespace-nowrap">
            {{ hw.label }}
          </p>
          <p class="mt-0.5 font-mono text-[13px] font-semibold text-[#38BDF8] whitespace-nowrap">
            {{ hw.protocols }}
          </p>
        </div>
      </div>

      <!-- Single Crisp 1-Line Bottom Caption Bar Inside Viewport (Zero Duplicate Bottom Selector Row) -->
      <div class="absolute bottom-0 inset-x-0 z-20 bg-[#0F172A]/95 border-t border-white/15 px-6 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="flex items-center gap-3 min-w-0">
          <span
            class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 border"
            :style="{
              backgroundColor: `${activePlatform.accent}24`,
              borderColor: `${activePlatform.accent}88`,
              color: '#FFFFFF',
            }"
            aria-hidden="true"
          >
            <TechIcon :name="activePlatform.icon" size-class="w-4 h-4" />
          </span>
          <p class="text-sm sm:text-base text-[#E2E8F0] truncate">
            <strong class="font-display font-bold text-white">{{ activePlatform.name }}</strong>
            <span class="mx-2 text-white/35">·</span>
            <span>{{ mode === 'integrated' ? activePlatform.integratedNote : activePlatform.standaloneNote }}</span>
          </p>
        </div>

        <button
          type="button"
          class="shrink-0 inline-flex items-center gap-1.5 font-mono text-sm font-semibold text-[#38BDF8] hover:text-white transition-colors self-end sm:self-center"
          @click.stop="scrollToModule(activePlatform.id)"
        >
          <span>Inspect {{ activePlatform.name }}</span>
          <span aria-hidden="true">→</span>
        </button>
      </div>
    </div>
  </div>
</template>
