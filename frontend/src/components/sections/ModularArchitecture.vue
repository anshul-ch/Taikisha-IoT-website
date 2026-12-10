<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch, type CSSProperties } from 'vue';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon, { type TechIconName } from '@/components/common/TechIcon.vue';
import { useSiteContent } from '@/composables/useSiteContent';
import { scrollToModule } from '@/composables/useLenisScroll';
import {
  detectWebGLSupport,
  isDesktopViewportNow,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';
import type { ModuleId } from '@/types/content';

gsap.registerPlugin(ScrollTrigger);

interface SculpturePlatformSpec {
  id: ModuleId;
  index: string;
  name: string;
  subtitle: string;
  icon: TechIconName;
  accent: string;
  accentHex: number;
  integratedPos: [number, number, number];
  standalonePos: [number, number, number];
  busPortX: number;
  hardwareIds: Array<'plc' | 'camera' | 'robotics'>;
  standaloneNote: string;
  integratedNote: string;
}

interface HardwareRigSpec {
  id: 'plc' | 'camera' | 'robotics';
  index: string;
  label: string;
  protocols: string;
  pos: [number, number, number];
  busPortX: number;
}

// Generous 3-Tier Vertical & Horizontal Separation: Top y = +2.4, Bus y = 0.0, Hardware y = -2.2
const DEFAULT_PLATFORMS: SculpturePlatformSpec[] = [
  {
    id: 'i-tips',
    index: '01',
    name: 'i-TIPS',
    subtitle: 'Industrial SCADA',
    icon: 'activity',
    accent: '#2678C5',
    accentHex: 0x2678c5,
    integratedPos: [-5.4, 2.4, -0.3],
    standalonePos: [-5.8, 2.55, 0.5],
    busPortX: -4.8,
    hardwareIds: ['plc'],
    standaloneNote:
      'Operates independently as a dedicated plant SCADA platform for real-time OEE and PLC health.',
    integratedNote:
      'Streams live PLC telemetry and alarms across the On-Premise Integration Bus to i-Assist and XR.',
  },
  {
    id: 'i-vision',
    index: '02',
    name: 'i-Vision',
    subtitle: 'Visual AI Studio',
    icon: 'scan-eye',
    accent: '#4F46E5',
    accentHex: 0x4f46e5,
    integratedPos: [-2.7, 2.4, -0.42],
    standalonePos: [-2.9, 2.55, -0.58],
    busPortX: -2.4,
    hardwareIds: ['camera'],
    standaloneNote:
      'Runs local multi-camera inspection, no-code workflows, and AI Studio training on its own GPU node.',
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
    integratedPos: [0, 2.4, -0.48],
    standalonePos: [0, 2.58, 0.56],
    busPortX: 0,
    hardwareIds: ['plc', 'camera'],
    standaloneNote:
      'Runs air-gapped on plant SOPs and manuals via voice and chat in English, Hindi, and Japanese.',
    integratedNote:
      'Correlates live i-TIPS SCADA telemetry and i-Vision QA alerts over the bus for root-cause guidance.',
  },
  {
    id: 'xr',
    index: '04',
    name: 'XR',
    subtitle: 'Spatial Twin',
    icon: 'box-3d',
    accent: '#0284C7',
    accentHex: 0x0284c7,
    integratedPos: [2.7, 2.4, -0.42],
    standalonePos: [2.9, 2.55, -0.58],
    busPortX: 2.4,
    hardwareIds: ['robotics', 'plc'],
    standaloneNote:
      'Delivers standalone 1:1 CAD plant walkthroughs, LOTO safety training, and commissioning reviews locally.',
    integratedNote:
      'Overlays live i-TIPS station states and active fault telemetry onto 3D plant twins over the bus.',
  },
  {
    id: 'i-motion',
    index: '05',
    name: 'i-Motion',
    subtitle: 'Applied Robotics',
    icon: 'bot',
    accent: '#38BDF8',
    accentHex: 0x38bdf8,
    integratedPos: [5.4, 2.4, -0.3],
    standalonePos: [5.8, 2.55, 0.5],
    busPortX: 4.8,
    hardwareIds: ['robotics', 'camera'],
    standaloneNote:
      'Runs closed-loop conveyor robotics and Raspberry Pi motion control directly on edge hardware.',
    integratedNote:
      'Fuses i-Vision pose streams and conveyor encoders across the bus for synchronized robotic pick-and-place.',
  },
];

const DEFAULT_HARDWARE: HardwareRigSpec[] = [
  {
    id: 'plc',
    index: 'HW 01',
    label: 'PLCs & Paint Shops',
    protocols: 'OPC-UA · Modbus TCP',
    pos: [-4.2, -2.2, 0.55],
    busPortX: -3.8,
  },
  {
    id: 'camera',
    index: 'HW 02',
    label: 'Cameras & Edge GPUs',
    protocols: 'RTSP / GigE · Inference',
    pos: [0, -2.2, 0.65],
    busPortX: 0,
  },
  {
    id: 'robotics',
    index: 'HW 03',
    label: 'Robotics & CAD Twins',
    protocols: 'Local REST / gRPC · glTF',
    pos: [4.2, -2.2, 0.55],
    busPortX: 3.8,
  },
];

const { architecture } = useSiteContent();

const platforms = computed<SculpturePlatformSpec[]>(() =>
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

const hardwareRigsList = computed<HardwareRigSpec[]>(() =>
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

const busProtocols = computed<string[]>(() =>
  architecture.value.protocols.length
    ? architecture.value.protocols
    : ['OPC-UA', 'Modbus TCP', 'RTSP / GigE', 'Local REST / gRPC'],
);

const archHeadlineLines: RevealLineSpec[] = [
  { text: 'Standalone Power.', class: 'text-[#64748B]' },
  { text: 'Integrated Intelligence.', class: 'text-[#0F172A]' },
];

const mode = ref<'standalone' | 'integrated'>('integrated');
const hoveredId = ref<ModuleId | null>(null);
const selectedId = ref<ModuleId>('i-tips');
const isCameraFocused = ref(false);
const webglSupported = ref(true);

const activePlatform = computed<SculpturePlatformSpec>(() => {
  const id = hoveredId.value ?? selectedId.value;
  return platforms.value.find((p) => p.id === id) ?? platforms.value[0];
});

// ─── Sticky Scrubbed Expansion ONLY on the Canvas Area (Caption Bar NEVER Clipped!) ───
const trackRef = ref<HTMLElement | null>(null);
const viewportRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);

const useStickyDesktop = ref(
  typeof window !== 'undefined' && isDesktopViewportNow() && !prefersReducedMotionNow(),
);
const canvasExpansion = ref(0);

const canvasFrameClipStyle = computed<CSSProperties>(() => {
  if (!useStickyDesktop.value) return {};
  const e = canvasExpansion.value;
  const v = 2.5 * (1 - e);
  const h = 3.0 * (1 - e);
  const r = 20 * (1 - e);
  return {
    clipPath: `inset(${v.toFixed(2)}% ${h.toFixed(2)}% ${v.toFixed(2)}% ${h.toFixed(2)}% round ${r.toFixed(1)}px)`,
  };
});

// ─── Real-Time Projected HTML Labels Clamped Strictly Within [8%, 92%] ───────
interface ProjectedPoint {
  x: number;
  y: number;
  visible: boolean;
}

const platformLabels = reactive<Record<ModuleId, ProjectedPoint>>({
  'i-tips': { x: 16, y: 14, visible: true },
  'i-vision': { x: 33, y: 14, visible: true },
  'i-assist': { x: 50, y: 14, visible: true },
  xr: { x: 67, y: 14, visible: true },
  'i-motion': { x: 84, y: 14, visible: true },
});

const hardwareLabels = reactive<Record<'plc' | 'camera' | 'robotics', ProjectedPoint>>({
  plc: { x: 22, y: 86, visible: true },
  camera: { x: 50, y: 86, visible: true },
  robotics: { x: 78, y: 86, visible: true },
});

const busLabel = reactive<ProjectedPoint>({ x: 50, y: 54, visible: true });

// ─── Three.js Studio Scene State ─────────────────────────────────────────────
const DEFAULT_CAM_POS = new THREE.Vector3(0, 4.4, 14.4);
const DEFAULT_CAM_TARGET = new THREE.Vector3(0, 0.1, 0.15);

let scene: THREE.Scene | null = null;
let camera: THREE.PerspectiveCamera | null = null;
let renderer: THREE.WebGLRenderer | null = null;
let controls: OrbitControls | null = null;
let pmremGen: THREE.PMREMGenerator | null = null;
let envRT: THREE.WebGLRenderTarget | null = null;
let worldRoot: THREE.Group | null = null;
let busGroup: THREE.Group | null = null;
let busBodyMat: THREE.MeshStandardMaterial | null = null;
let busFiberCoreMat: THREE.MeshBasicMaterial | null = null;
let resizeObserver: ResizeObserver | null = null;
let intersectionObserver: IntersectionObserver | null = null;
let mm: gsap.MatchMedia | null = null;
let rafId: number | null = null;
let isInView = true;

interface SculptureRig {
  spec: SculpturePlatformSpec;
  group: THREE.Group;
  sculptureGroup: THREE.Group;
  hitMesh: THREE.Mesh;
  accentMats: THREE.MeshStandardMaterial[];
  localBaseMesh: THREE.Mesh;
  localBaseMat: THREE.MeshBasicMaterial;
  // Per-sculpture custom animated parts
  tipsNeedle?: THREE.Group;
  tipsBars?: THREE.Mesh[];
  visionConeMat?: THREE.MeshBasicMaterial;
  assistCore?: THREE.Mesh;
  assistRings?: THREE.Mesh[];
  xrWireCube?: THREE.LineSegments;
  motionArmPivot?: THREE.Group;
  motionForePivot?: THREE.Group;
}

interface OpticalConduit {
  curve: THREE.CatmullRomCurve3;
  tubeMat: THREE.MeshBasicMaterial;
  pulseMesh: THREE.Mesh;
  pulseMat: THREE.MeshBasicMaterial;
  speed: number;
  phase: number;
  reverse: boolean;
  kind: 'integrated-top' | 'integrated-bot' | 'standalone-direct';
  moduleId?: ModuleId;
  hardwareId?: 'plc' | 'camera' | 'robotics';
}

interface BusPacket {
  mesh: THREE.Mesh;
  mat: THREE.MeshBasicMaterial;
  zOff: number;
  speed: number;
  dir: number;
  xPos: number;
}

interface HardwareMeshRig {
  spec: HardwareRigSpec;
  group: THREE.Group;
  accentMats: THREE.MeshStandardMaterial[];
  robotArmPivot?: THREE.Group;
  cameraLensRing?: THREE.Mesh;
}

const sculptureRigs: SculptureRig[] = [];
const conduits: OpticalConduit[] = [];
const busPackets: BusPacket[] = [];
const hardwareMeshRigs: HardwareMeshRig[] = [];
const pickableMeshes: THREE.Mesh[] = [];

const modeBlend = { value: 1 };
let modeTween: gsap.core.Tween | null = null;
let camTweenPos: gsap.core.Tween | null = null;
let camTweenTarget: gsap.core.Tween | null = null;

const raycaster = new THREE.Raycaster();
const pointerNdc = new THREE.Vector2(-99, -99);
let pointerDownPos = { x: 0, y: 0 };

/**
 * Build 5 Distinct, Recognizable 3D Miniature Platform Sculptures on Clean #FFFFFF / Matte-Slate Pedestals
 */
function buildPlatformSculptureRig(spec: SculpturePlatformSpec): SculptureRig {
  const group = new THREE.Group();
  group.position.set(...spec.integratedPos);

  const accentMats: THREE.MeshStandardMaterial[] = [];

  const whitePedestalMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    metalness: 0.08,
    roughness: 0.28,
  });
  const matteSlateMat = new THREE.MeshStandardMaterial({
    color: 0x1e293b,
    metalness: 0.42,
    roughness: 0.34,
  });
  const brushedMetalMat = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1,
    metalness: 0.72,
    roughness: 0.22,
  });
  const accentMat = new THREE.MeshStandardMaterial({
    color: spec.accentHex,
    emissive: new THREE.Color(spec.accentHex),
    emissiveIntensity: 0.7,
    metalness: 0.25,
    roughness: 0.22,
  });
  accentMats.push(accentMat);

  // Clean architectural white + matte-slate pedestal disc with accent collar ring
  const pedestalTop = new THREE.Mesh(
    new THREE.CylinderGeometry(0.76, 0.82, 0.14, 32),
    whitePedestalMat,
  );
  pedestalTop.position.y = -0.22;
  pedestalTop.castShadow = true;
  pedestalTop.receiveShadow = true;
  group.add(pedestalTop);

  const pedestalBase = new THREE.Mesh(
    new THREE.CylinderGeometry(0.68, 0.72, 0.1, 32),
    matteSlateMat,
  );
  pedestalBase.position.y = -0.33;
  group.add(pedestalBase);

  const collarRing = new THREE.Mesh(new THREE.TorusGeometry(0.77, 0.024, 12, 48), accentMat);
  collarRing.rotation.x = Math.PI / 2;
  collarRing.position.y = -0.15;
  group.add(collarRing);

  const sculptureGroup = new THREE.Group();
  sculptureGroup.position.y = 0.04;
  group.add(sculptureGroup);

  const rig: SculptureRig = {
    spec,
    group,
    sculptureGroup,
    hitMesh: new THREE.Mesh(),
    accentMats,
    localBaseMesh: new THREE.Mesh(),
    localBaseMat: new THREE.MeshBasicMaterial(),
  };

  if (spec.id === 'i-tips') {
    // 1. i-TIPS (#2678C5): Stylized 3D Industrial SCADA OEE Dial Ring + 3 Glowing Vertical Telemetry Bars
    const dialBezel = new THREE.Mesh(new THREE.TorusGeometry(0.38, 0.048, 16, 48), matteSlateMat);
    dialBezel.position.set(-0.18, 0.34, 0);
    dialBezel.castShadow = true;
    sculptureGroup.add(dialBezel);

    const dialArc = new THREE.Mesh(
      new THREE.TorusGeometry(0.38, 0.056, 16, 40, Math.PI * 1.55),
      accentMat,
    );
    dialArc.position.set(-0.18, 0.34, 0.012);
    dialArc.rotation.z = -Math.PI * 0.25;
    sculptureGroup.add(dialArc);

    const dialHub = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.08, 18), brushedMetalMat);
    dialHub.rotation.x = Math.PI / 2;
    dialHub.position.set(-0.18, 0.34, 0.02);
    sculptureGroup.add(dialHub);

    const needlePivot = new THREE.Group();
    needlePivot.position.set(-0.18, 0.34, 0.05);
    const needle = new THREE.Mesh(new THREE.BoxGeometry(0.036, 0.28, 0.02), accentMat);
    needle.position.y = 0.12;
    needlePivot.add(needle);
    sculptureGroup.add(needlePivot);
    rig.tipsNeedle = needlePivot;

    // 3 Glowing Vertical Status / Telemetry Bars
    const barColors = [0x2678c5, 0x38bdf8, 0x10b981];
    const bars: THREE.Mesh[] = [];
    barColors.forEach((col, i) => {
      const bMat = new THREE.MeshStandardMaterial({
        color: col,
        emissive: new THREE.Color(col),
        emissiveIntensity: 0.65,
        roughness: 0.22,
      });
      accentMats.push(bMat);
      const bar = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.56, 0.11), bMat);
      bar.position.set(0.3 + i * 0.16, 0.24, 0);
      bar.castShadow = true;
      sculptureGroup.add(bar);
      bars.push(bar);
    });
    rig.tipsBars = bars;
  } else if (spec.id === 'i-vision') {
    // 2. i-Vision (#4F46E5): Stylized 3D Machine-Vision Multi-Ring Camera Lens + Translucent Indigo Scan Frustum
    const lensGroup = new THREE.Group();
    lensGroup.position.set(0, 0.44, -0.06);
    lensGroup.rotation.x = 0.38;
    sculptureGroup.add(lensGroup);

    const camBody = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.28, 0.32, 28), matteSlateMat);
    camBody.rotation.x = Math.PI / 2;
    camBody.castShadow = true;
    lensGroup.add(camBody);

    const ring1 = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.29, 0.07, 28), brushedMetalMat);
    ring1.rotation.x = Math.PI / 2;
    ring1.position.z = 0.14;
    lensGroup.add(ring1);

    const ring2 = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.03, 14, 32), accentMat);
    ring2.position.z = 0.2;
    lensGroup.add(ring2);

    const glassAperture = new THREE.Mesh(
      new THREE.SphereGeometry(0.16, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.5),
      new THREE.MeshPhysicalMaterial({
        color: 0x312e81,
        metalness: 0.15,
        roughness: 0.05,
        clearcoat: 1.0,
      }),
    );
    glassAperture.rotation.x = Math.PI / 2;
    glassAperture.position.z = 0.17;
    lensGroup.add(glassAperture);

    // Translucent Indigo Detection Frustum / Scan Cone
    const coneGeo = new THREE.ConeGeometry(0.42, 0.72, 4, 1, true);
    const coneMat = new THREE.MeshBasicMaterial({
      color: 0x4f46e5,
      transparent: true,
      opacity: 0.24,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const scanCone = new THREE.Mesh(coneGeo, coneMat);
    scanCone.rotation.x = -Math.PI / 2;
    scanCone.rotation.y = Math.PI / 4;
    scanCone.position.z = 0.56;
    lensGroup.add(scanCone);

    const coneEdges = new THREE.LineSegments(
      new THREE.EdgesGeometry(coneGeo),
      new THREE.LineBasicMaterial({ color: 0x6366f1, transparent: true, opacity: 0.85 }),
    );
    coneEdges.rotation.copy(scanCone.rotation);
    coneEdges.position.copy(scanCone.position);
    lensGroup.add(coneEdges);
    rig.visionConeMat = coneMat;
  } else if (spec.id === 'i-assist') {
    // 3. i-Assist (#0D9488): Stylized 3D Voice-AI Acoustic Core (Pulsing Central Sphere + Concentric Audio-Wave Rings)
    const core = new THREE.Mesh(
      new THREE.SphereGeometry(0.27, 28, 28),
      new THREE.MeshStandardMaterial({
        color: 0x0d9488,
        emissive: new THREE.Color(0x0d9488),
        emissiveIntensity: 0.8,
        metalness: 0.3,
        roughness: 0.15,
      }),
    );
    core.position.y = 0.38;
    core.castShadow = true;
    sculptureGroup.add(core);
    rig.assistCore = core;
    accentMats.push(core.material as THREE.MeshStandardMaterial);

    const rings: THREE.Mesh[] = [];
    const ringSpecs = [
      { r: 0.4, tube: 0.024, tiltX: 0.4, tiltZ: 0.25, col: 0x14b8a6 },
      { r: 0.52, tube: 0.02, tiltX: -0.55, tiltZ: 0.42, col: 0x2678c5 },
      { r: 0.64, tube: 0.018, tiltX: 0.72, tiltZ: -0.35, col: 0x0d9488 },
    ];
    ringSpecs.forEach((rs) => {
      const rMat = new THREE.MeshStandardMaterial({
        color: rs.col,
        emissive: new THREE.Color(rs.col),
        emissiveIntensity: 0.75,
        roughness: 0.2,
      });
      accentMats.push(rMat);
      const torus = new THREE.Mesh(new THREE.TorusGeometry(rs.r, rs.tube, 14, 48), rMat);
      torus.position.y = 0.38;
      torus.rotation.set(rs.tiltX, 0, rs.tiltZ);
      sculptureGroup.add(torus);
      rings.push(torus);
    });
    rig.assistRings = rings;
  } else if (spec.id === 'xr') {
    // 4. XR (#0284C7): Stylized Curved Spatial Headset Visor + Floating Wireframe Digital-Twin Factory Cube
    const visorGeo = new THREE.CylinderGeometry(
      0.56,
      0.56,
      0.34,
      28,
      1,
      true,
      -Math.PI * 0.34,
      Math.PI * 0.68,
    );
    const visorMat = new THREE.MeshPhysicalMaterial({
      color: 0x0f172a,
      emissive: new THREE.Color(0x0284c7),
      emissiveIntensity: 0.35,
      metalness: 0.45,
      roughness: 0.1,
      clearcoat: 1.0,
      side: THREE.DoubleSide,
    });
    const visorMesh = new THREE.Mesh(visorGeo, visorMat);
    visorMesh.position.set(0, 0.32, -0.14);
    visorMesh.castShadow = true;
    sculptureGroup.add(visorMesh);

    const visorTrim = new THREE.LineSegments(
      new THREE.EdgesGeometry(visorGeo),
      new THREE.LineBasicMaterial({ color: 0x38bdf8 }),
    );
    visorTrim.position.copy(visorMesh.position);
    sculptureGroup.add(visorTrim);

    // Floating Rotating Wireframe Digital-Twin Cube Inside / Above the Spatial Visor
    const cubeGeo = new THREE.BoxGeometry(0.36, 0.36, 0.36);
    const wireCube = new THREE.LineSegments(
      new THREE.EdgesGeometry(cubeGeo),
      new THREE.LineBasicMaterial({ color: 0x0284c7 }),
    );
    wireCube.position.set(0, 0.46, 0.08);
    sculptureGroup.add(wireCube);

    const innerCore = new THREE.Mesh(
      new THREE.BoxGeometry(0.18, 0.18, 0.18),
      new THREE.MeshStandardMaterial({
        color: 0x38bdf8,
        emissive: new THREE.Color(0x0284c7),
        emissiveIntensity: 0.85,
        transparent: true,
        opacity: 0.72,
      }),
    );
    wireCube.add(innerCore);
    rig.xrWireCube = wireCube;
  } else {
    // 5. i-Motion (#38BDF8): Stylized 3D 3-Axis Articulated Robotic Arm with Glowing Gripper Tip
    const baseTurret = new THREE.Mesh(
      new THREE.CylinderGeometry(0.24, 0.3, 0.16, 24),
      matteSlateMat,
    );
    baseTurret.position.y = 0.04;
    sculptureGroup.add(baseTurret);

    const armPivot = new THREE.Group();
    armPivot.position.y = 0.12;
    sculptureGroup.add(armPivot);
    rig.motionArmPivot = armPivot;

    const shoulderJoint = new THREE.Mesh(
      new THREE.CylinderGeometry(0.095, 0.095, 0.22, 18),
      accentMat,
    );
    shoulderJoint.rotation.z = Math.PI / 2;
    shoulderJoint.position.y = 0.06;
    armPivot.add(shoulderJoint);

    const lowerLink = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.48, 0.12), brushedMetalMat);
    lowerLink.position.set(0, 0.28, -0.05);
    lowerLink.rotation.x = -0.22;
    lowerLink.castShadow = true;
    armPivot.add(lowerLink);

    const forePivot = new THREE.Group();
    forePivot.position.set(0, 0.5, -0.1);
    armPivot.add(forePivot);
    rig.motionForePivot = forePivot;

    const elbowJoint = new THREE.Mesh(
      new THREE.CylinderGeometry(0.08, 0.08, 0.2, 18),
      accentMat,
    );
    elbowJoint.rotation.z = Math.PI / 2;
    forePivot.add(elbowJoint);

    const upperLink = new THREE.Mesh(new THREE.BoxGeometry(0.095, 0.095, 0.44), matteSlateMat);
    upperLink.position.set(0, 0.04, 0.22);
    upperLink.castShadow = true;
    forePivot.add(upperLink);

    // Glowing Twin-Finger Gripper Tip
    const wristCollar = new THREE.Mesh(new THREE.SphereGeometry(0.065, 14, 14), accentMat);
    wristCollar.position.set(0, 0.04, 0.46);
    forePivot.add(wristCollar);

    [-0.06, 0.06].forEach((gx) => {
      const finger = new THREE.Mesh(new THREE.BoxGeometry(0.028, 0.05, 0.14), accentMat);
      finger.position.set(gx, 0.04, 0.54);
      forePivot.add(finger);
    });
  }

  // Standalone Self-Contained Base Ring Directly Under Separated Stack
  const localBaseMat = new THREE.MeshBasicMaterial({
    color: spec.accentHex,
    transparent: true,
    opacity: 0.0,
  });
  const localBaseMesh = new THREE.Mesh(new THREE.RingGeometry(0.52, 0.62, 36), localBaseMat);
  localBaseMesh.rotation.x = -Math.PI / 2;
  localBaseMesh.position.set(spec.standalonePos[0], -2.56, spec.standalonePos[2]);
  worldRoot!.add(localBaseMesh);
  rig.localBaseMesh = localBaseMesh;
  rig.localBaseMat = localBaseMat;

  // Raycast hit sphere for clean click/hover picking
  const hitMesh = new THREE.Mesh(
    new THREE.CylinderGeometry(0.92, 0.92, 1.35, 16),
    new THREE.MeshBasicMaterial({ visible: false }),
  );
  hitMesh.position.y = 0.22;
  hitMesh.userData.moduleId = spec.id;
  group.add(hitMesh);
  pickableMeshes.push(hitMesh);
  rig.hitMesh = hitMesh;

  return rig;
}

/**
 * Sleek Brushed-Metallic Optical Integration Bus Manifold (y = 0.0)
 */
function buildIntegrationBusManifold(): THREE.Group {
  const group = new THREE.Group();
  group.position.set(0, 0, 0);
  busPackets.length = 0;

  busBodyMat = new THREE.MeshStandardMaterial({
    color: 0x1e293b,
    metalness: 0.45,
    roughness: 0.3,
    transparent: true,
    opacity: 0.96,
  });
  const alumRailMat = new THREE.MeshStandardMaterial({
    color: 0xdbeafe,
    metalness: 0.68,
    roughness: 0.24,
  });

  const mainBar = new THREE.Mesh(new THREE.BoxGeometry(10.8, 0.28, 1.35), busBodyMat);
  mainBar.castShadow = true;
  mainBar.receiveShadow = true;
  group.add(mainBar);

  [-0.68, 0.68].forEach((rz) => {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(10.92, 0.08, 0.08), alumRailMat);
    rail.position.set(0, 0.12, rz);
    group.add(rail);
  });

  busFiberCoreMat = new THREE.MeshBasicMaterial({
    color: 0x2678c5,
    transparent: true,
    opacity: 0.94,
  });
  const coreBar = new THREE.Mesh(new THREE.BoxGeometry(10.3, 0.06, 0.18), busFiberCoreMat);
  coreBar.position.set(0, 0.145, 0);
  group.add(coreBar);

  const frontStripe = new THREE.Mesh(new THREE.BoxGeometry(10.3, 0.045, 0.03), busFiberCoreMat);
  frontStripe.position.set(0, 0, 0.685);
  group.add(frontStripe);

  const collarGeo = new THREE.CylinderGeometry(0.09, 0.11, 0.1, 16);
  DEFAULT_PLATFORMS.forEach((p) => {
    const col = new THREE.Mesh(collarGeo, alumRailMat);
    col.position.set(p.busPortX, 0.18, -0.2);
    group.add(col);
  });
  DEFAULT_HARDWARE.forEach((hw) => {
    const col = new THREE.Mesh(collarGeo, alumRailMat);
    col.position.set(hw.busPortX, -0.18, 0.24);
    group.add(col);
  });

  const packetGeo = new THREE.SphereGeometry(0.065, 12, 12);
  [-0.32, 0.32].forEach((zOff, idx) => {
    for (let i = 0; i < 6; i += 1) {
      const mat = new THREE.MeshBasicMaterial({
        color: idx === 0 ? 0x38bdf8 : 0x2678c5,
        transparent: true,
        opacity: 0.96,
      });
      const mesh = new THREE.Mesh(packetGeo, mat);
      const startX = -4.8 + (i / 6) * 9.6;
      mesh.position.set(startX, 0.18, zOff);
      group.add(mesh);
      busPackets.push({
        mesh,
        mat,
        zOff,
        speed: 2.0 + idx * 0.35,
        dir: idx === 0 ? 1 : -1,
        xPos: startX,
      });
    }
  });

  return group;
}

/**
 * Bottom Tier (y = -2.2): 3 Recognizable Plant Hardware Terminal Rigs
 */
function buildHardwareTerminalRig(spec: HardwareRigSpec): HardwareMeshRig {
  const group = new THREE.Group();
  group.position.set(...spec.pos);
  const accentMats: THREE.MeshStandardMaterial[] = [];

  const plinthMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    metalness: 0.12,
    roughness: 0.36,
  });
  const metalMat = new THREE.MeshStandardMaterial({
    color: 0x94a3b8,
    metalness: 0.72,
    roughness: 0.25,
  });
  const darkMetalMat = new THREE.MeshStandardMaterial({
    color: 0x1e293b,
    metalness: 0.45,
    roughness: 0.35,
  });
  const blueAccentMat = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    emissive: new THREE.Color(0x2678c5),
    emissiveIntensity: 0.4,
    metalness: 0.35,
    roughness: 0.25,
  });
  accentMats.push(blueAccentMat);

  const plinth = new THREE.Mesh(new THREE.BoxGeometry(2.35, 0.14, 1.38), plinthMat);
  plinth.position.y = -0.32;
  plinth.receiveShadow = true;
  plinth.castShadow = true;
  group.add(plinth);

  const plinthRim = new THREE.Mesh(new THREE.BoxGeometry(2.38, 0.032, 1.42), blueAccentMat);
  plinthRim.position.y = -0.24;
  group.add(plinthRim);

  let robotArmPivot: THREE.Group | undefined;
  let cameraLensRing: THREE.Mesh | undefined;

  if (spec.id === 'plc') {
    const backplane = new THREE.Mesh(new THREE.BoxGeometry(1.78, 0.58, 0.12), metalMat);
    backplane.position.set(0, 0.05, -0.22);
    backplane.castShadow = true;
    group.add(backplane);

    const dinRail = new THREE.Mesh(new THREE.BoxGeometry(1.66, 0.08, 0.08), darkMetalMat);
    dinRail.position.set(0, 0.05, -0.14);
    group.add(dinRail);

    const ledMat = new THREE.MeshBasicMaterial({ color: 0x10b981 });
    for (let i = 0; i < 4; i += 1) {
      const mx = -0.58 + i * 0.39;
      const modMesh = new THREE.Mesh(
        new THREE.BoxGeometry(0.32, 0.5, 0.36),
        i === 0 ? blueAccentMat : darkMetalMat,
      );
      modMesh.position.set(mx, 0.03, 0.04);
      modMesh.castShadow = true;
      group.add(modMesh);

      const led = new THREE.Mesh(new THREE.SphereGeometry(0.028, 8, 8), ledMat);
      led.position.set(mx - 0.08, 0.17, 0.23);
      group.add(led);
    }
  } else if (spec.id === 'camera') {
    const gpuBody = new THREE.Mesh(new THREE.BoxGeometry(0.88, 0.34, 0.7), darkMetalMat);
    gpuBody.position.set(-0.44, -0.06, 0.02);
    gpuBody.castShadow = true;
    group.add(gpuBody);

    for (let f = 0; f < 6; f += 1) {
      const fin = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.07, 0.03), metalMat);
      fin.position.set(-0.44, 0.14, -0.25 + f * 0.1);
      group.add(fin);
    }

    const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.045, 0.58, 12), metalMat);
    mast.position.set(0.56, 0.04, -0.08);
    group.add(mast);

    const camHead = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.26, 0.36), darkMetalMat);
    camHead.position.set(0.56, 0.28, 0.04);
    camHead.rotation.x = 0.25;
    camHead.castShadow = true;
    group.add(camHead);

    const lensBarrel = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.105, 0.14, 18), metalMat);
    lensBarrel.rotation.x = Math.PI / 2 + 0.25;
    lensBarrel.position.set(0.56, 0.24, 0.25);
    group.add(lensBarrel);

    const lensRingMat = new THREE.MeshStandardMaterial({
      color: 0x4f46e5,
      emissive: new THREE.Color(0x4f46e5),
      emissiveIntensity: 0.9,
    });
    accentMats.push(lensRingMat);
    cameraLensRing = new THREE.Mesh(new THREE.TorusGeometry(0.085, 0.018, 10, 24), lensRingMat);
    cameraLensRing.rotation.x = 0.25;
    cameraLensRing.position.set(0.56, 0.22, 0.32);
    group.add(cameraLensRing);
  } else {
    const rotaryBase = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.38, 0.18, 24), darkMetalMat);
    rotaryBase.position.set(0, -0.16, 0);
    rotaryBase.castShadow = true;
    group.add(rotaryBase);

    robotArmPivot = new THREE.Group();
    robotArmPivot.position.set(0, -0.06, 0);
    group.add(robotArmPivot);

    const shoulderJoint = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.22, 16), blueAccentMat);
    shoulderJoint.rotation.z = Math.PI / 2;
    shoulderJoint.position.set(0, 0.1, 0);
    robotArmPivot.add(shoulderJoint);

    const lowerArm = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.56, 0.14), metalMat);
    lowerArm.position.set(0, 0.34, -0.06);
    lowerArm.rotation.x = -0.25;
    lowerArm.castShadow = true;
    robotArmPivot.add(lowerArm);

    const elbowJoint = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.2, 16), blueAccentMat);
    elbowJoint.rotation.z = Math.PI / 2;
    elbowJoint.position.set(0, 0.58, -0.12);
    robotArmPivot.add(elbowJoint);

    const foreArm = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.11, 0.52), darkMetalMat);
    foreArm.position.set(0, 0.62, 0.12);
    foreArm.castShadow = true;
    robotArmPivot.add(foreArm);

    const gripper = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.06, 0.12), blueAccentMat);
    gripper.position.set(0, 0.59, 0.4);
    robotArmPivot.add(gripper);
  }

  return { spec, group, accentMats, robotArmPivot, cameraLensRing };
}

function addOpticalConduit(
  parent: THREE.Group,
  points: THREE.Vector3[],
  colorHex: number,
  options: {
    speed: number;
    phase: number;
    reverse?: boolean;
    kind: OpticalConduit['kind'];
    moduleId?: ModuleId;
    hardwareId?: 'plc' | 'camera' | 'robotics';
  },
): void {
  const curve = new THREE.CatmullRomCurve3(points);
  const tubeMat = new THREE.MeshBasicMaterial({
    color: colorHex,
    transparent: true,
    opacity: options.kind === 'standalone-direct' ? 0 : 0.72,
  });
  parent.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.024, 10, false), tubeMat));

  const pulseMat = new THREE.MeshBasicMaterial({
    color: colorHex,
    transparent: true,
    opacity: options.kind === 'standalone-direct' ? 0 : 0.98,
  });
  const pulseMesh = new THREE.Mesh(new THREE.SphereGeometry(0.075, 12, 12), pulseMat);
  pulseMesh.add(
    new THREE.Mesh(
      new THREE.SphereGeometry(0.042, 8, 8),
      new THREE.MeshBasicMaterial({ color: 0xffffff }),
    ),
  );
  parent.add(pulseMesh);

  conduits.push({
    curve,
    tubeMat,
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

function buildSceneContent(): void {
  if (!worldRoot) return;

  sculptureRigs.length = 0;
  conduits.length = 0;
  hardwareMeshRigs.length = 0;
  pickableMeshes.length = 0;

  // Clean Light Architectural Studio Floor Plane & Fine #E2E8F0 Grid
  const floorPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(42, 42),
    new THREE.MeshStandardMaterial({ color: 0xf4f7fb, roughness: 0.92, metalness: 0.02 }),
  );
  floorPlane.rotation.x = -Math.PI / 2;
  floorPlane.position.y = -2.6;
  floorPlane.receiveShadow = true;
  worldRoot.add(floorPlane);

  const floorGrid = new THREE.GridHelper(28, 56, 0xcbd5e1, 0xe2e8f0);
  floorGrid.position.y = -2.59;
  worldRoot.add(floorGrid);

  // Middle Tier (y = 0): Optical Integration Bus Manifold
  busGroup = buildIntegrationBusManifold();
  worldRoot.add(busGroup);

  // Top Tier (y = +2.4): 5 Distinct Recognizable 3D Platform Sculptures
  DEFAULT_PLATFORMS.forEach((spec) => {
    const rig = buildPlatformSculptureRig(spec);
    worldRoot!.add(rig.group);
    sculptureRigs.push(rig);
  });

  // Bottom Tier (y = -2.2): 3 Plant Hardware Rigs
  DEFAULT_HARDWARE.forEach((hw) => {
    const rig = buildHardwareTerminalRig(hw);
    worldRoot!.add(rig.group);
    hardwareMeshRigs.push(rig);
  });

  // Optical Fiber Conduits: Top 5 Sculptures -> Middle Bus Manifold
  sculptureRigs.forEach((rig, idx) => {
    const start = new THREE.Vector3(
      rig.spec.integratedPos[0],
      rig.spec.integratedPos[1] - 0.36,
      rig.spec.integratedPos[2],
    );
    const end = new THREE.Vector3(rig.spec.busPortX, 0.16, -0.2);
    const mid = new THREE.Vector3(
      (start.x + end.x) * 0.5,
      (start.y + end.y) * 0.5,
      (start.z + end.z) * 0.5 + 0.2,
    );
    addOpticalConduit(worldRoot!, [start, mid, end], rig.spec.accentHex, {
      speed: 0.46 + (idx % 3) * 0.07,
      phase: idx * 0.2,
      kind: 'integrated-top',
      moduleId: rig.spec.id,
    });

    // Direct Standalone Downward Stack Link
    const sTop = new THREE.Vector3(
      rig.spec.standalonePos[0],
      rig.spec.standalonePos[1] - 0.36,
      rig.spec.standalonePos[2],
    );
    const sMid = new THREE.Vector3(rig.spec.standalonePos[0], 0.0, rig.spec.standalonePos[2]);
    const sBot = new THREE.Vector3(rig.spec.standalonePos[0], -2.54, rig.spec.standalonePos[2]);
    addOpticalConduit(worldRoot!, [sTop, sMid, sBot], rig.spec.accentHex, {
      speed: 0.42 + (idx % 2) * 0.08,
      phase: idx * 0.19,
      kind: 'standalone-direct',
      moduleId: rig.spec.id,
    });
  });

  // Optical Fiber Conduits: Middle Bus Manifold -> Bottom 3 Plant Hardware Rigs
  hardwareMeshRigs.forEach((hw, idx) => {
    const start = new THREE.Vector3(hw.spec.busPortX, -0.16, 0.24);
    const end = new THREE.Vector3(hw.spec.pos[0], hw.spec.pos[1] + 0.26, hw.spec.pos[2]);
    const mid = new THREE.Vector3(
      (start.x + end.x) * 0.5,
      (start.y + end.y) * 0.5,
      (start.z + end.z) * 0.5 + 0.22,
    );
    addOpticalConduit(worldRoot!, [start, mid, end], 0x2678c5, {
      speed: 0.44 + idx * 0.06,
      phase: 0.14 + idx * 0.26,
      reverse: idx === 1,
      kind: 'integrated-bot',
      hardwareId: hw.spec.id,
    });
  });
}

function animateModeTransition(targetMode: 'standalone' | 'integrated'): void {
  const isIntegrated = targetMode === 'integrated';
  const duration = prefersReducedMotionNow() ? 0 : 0.88;

  modeTween?.kill();
  modeTween = gsap.to(modeBlend, {
    value: isIntegrated ? 1 : 0,
    duration,
    ease: 'power3.inOut',
  });

  sculptureRigs.forEach((rig, idx) => {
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

  if (busGroup) {
    gsap.to(busGroup.position, {
      y: isIntegrated ? 0 : -0.82,
      duration,
      ease: 'power3.inOut',
    });
    gsap.to(busGroup.scale, {
      x: isIntegrated ? 1 : 0.78,
      y: isIntegrated ? 1 : 0.78,
      z: isIntegrated ? 1 : 0.78,
      duration,
      ease: 'power3.inOut',
    });
  }
}

function focusSubsystem(id: ModuleId): void {
  selectedId.value = id;
  const rig = sculptureRigs.find((r) => r.spec.id === id);
  if (!rig || !camera || !controls) return;

  isCameraFocused.value = true;
  const pos = rig.group.position.clone();
  const focusCam = new THREE.Vector3(pos.x * 0.7, Math.max(3.1, pos.y + 1.5), pos.z + 7.2);
  const focusTarget = new THREE.Vector3(pos.x * 0.78, pos.y - 0.55, pos.z);

  const dur = prefersReducedMotionNow() ? 0 : 0.85;
  camTweenPos?.kill();
  camTweenTarget?.kill();
  camTweenPos = gsap.to(camera.position, {
    x: focusCam.x,
    y: focusCam.y,
    z: focusCam.z,
    duration: dur,
    ease: 'power3.out',
  });
  camTweenTarget = gsap.to(controls.target, {
    x: focusTarget.x,
    y: focusTarget.y,
    z: focusTarget.z,
    duration: dur,
    ease: 'power3.out',
  });
}

function resetCameraFocus(): void {
  isCameraFocused.value = false;
  if (!camera || !controls) return;
  const dur = prefersReducedMotionNow() ? 0 : 0.8;
  camTweenPos?.kill();
  camTweenTarget?.kill();
  camTweenPos = gsap.to(camera.position, {
    x: DEFAULT_CAM_POS.x,
    y: DEFAULT_CAM_POS.y,
    z: DEFAULT_CAM_POS.z,
    duration: dur,
    ease: 'power3.out',
  });
  camTweenTarget = gsap.to(controls.target, {
    x: DEFAULT_CAM_TARGET.x,
    y: DEFAULT_CAM_TARGET.y,
    z: DEFAULT_CAM_TARGET.z,
    duration: dur,
    ease: 'power3.out',
  });
}

watch(mode, (next) => {
  animateModeTransition(next);
});

const tmpProj = new THREE.Vector3();

/**
 * Project 3D world point to container percentage, clamped strictly within [8%, 92%] horizontally
 * so labels never clip off left/right viewport edges while rotating.
 */
function projectWorld(worldPos: THREE.Vector3, target: ProjectedPoint): void {
  if (!camera) return;
  tmpProj.copy(worldPos).project(camera);
  target.visible = tmpProj.z >= -1 && tmpProj.z <= 1;
  target.x = Math.max(8, Math.min(92, (tmpProj.x * 0.5 + 0.5) * 100));
  target.y = Math.max(8, Math.min(90, (-tmpProj.y * 0.5 + 0.5) * 100));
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
    focusSubsystem(hoveredId.value);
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
    const width = Math.max(1, mount.clientWidth || 1100);
    const height = Math.max(1, mount.clientHeight || 560);

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf4f7fb);
    scene.fog = null;

    camera = new THREE.PerspectiveCamera(36, width / height, 0.1, 80);
    camera.position.copy(DEFAULT_CAM_POS);

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: false,
      powerPreference: 'high-performance',
    });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    pmremGen = new THREE.PMREMGenerator(renderer);
    envRT = pmremGen.fromScene(new RoomEnvironment(), 0.04);
    scene.environment = envRT.texture;

    scene.add(new THREE.HemisphereLight(0xffffff, 0xcbd5e1, 1.4));
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.45);
    keyLight.position.set(6, 13, 9);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.left = -10;
    keyLight.shadow.camera.right = 10;
    keyLight.shadow.camera.top = 8;
    keyLight.shadow.camera.bottom = -8;
    keyLight.shadow.bias = -0.0005;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xdbeafe, 0.75);
    fillLight.position.set(-7, 5, -6);
    scene.add(fillLight);

    // Disciplined Orbit Bounds Preventing Layer Overlap or Flipping While Preserving Smooth 3D Inspection
    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enableZoom = false;
    controls.enablePan = false;
    controls.minPolarAngle = Math.PI * 0.22;
    controls.maxPolarAngle = Math.PI * 0.44;
    controls.minAzimuthAngle = -Math.PI * 0.28;
    controls.maxAzimuthAngle = Math.PI * 0.28;
    controls.target.copy(DEFAULT_CAM_TARGET);
    controls.update();

    worldRoot = new THREE.Group();
    scene.add(worldRoot);

    buildSceneContent();
    animateModeTransition(mode.value);

    const clock = new THREE.Clock();
    const worldTmp = new THREE.Vector3();

    const loop = () => {
      rafId = window.requestAnimationFrame(loop);
      if (!isInView || !renderer || !scene || !camera || !controls || !worldRoot) return;

      const dt = Math.min(0.05, clock.getDelta());
      const t = clock.elapsedTime;
      const b = modeBlend.value;
      const sFactor = 1 - b;
      const activeId = hoveredId.value ?? selectedId.value;
      const activeSpec = platforms.value.find((p) => p.id === activeId);

      controls.update();
      worldRoot.updateMatrixWorld(true);

      // 1. Update Integration Bus Manifold & Front-Edge Label Anchor (z = +1.1 — Zero Collision With Hardware Below!)
      if (busBodyMat) busBodyMat.opacity = 0.2 + b * 0.76;
      if (busFiberCoreMat) busFiberCoreMat.opacity = 0.12 + b * 0.84;

      busPackets.forEach((bp) => {
        bp.xPos += bp.dir * bp.speed * dt * (0.2 + b * 0.8);
        if (bp.xPos > 4.95) bp.xPos = -4.95;
        if (bp.xPos < -4.95) bp.xPos = 4.95;
        bp.mesh.position.set(bp.xPos, 0.18, bp.zOff);
        bp.mesh.visible = b > 0.08;
        bp.mat.opacity = b * 0.96;
      });

      if (busGroup) {
        worldTmp.set(0, 0.2, 1.1).applyMatrix4(busGroup.matrixWorld);
        projectWorld(worldTmp, busLabel);
      }

      // 2. Animate Each of the 5 Distinct Platform Sculptures & Project Clamped HTML Pills
      sculptureRigs.forEach((rig, idx) => {
        const isActive = rig.spec.id === activeId;
        rig.sculptureGroup.position.y = 0.04 + Math.sin(t * 1.6 + idx * 1.1) * 0.045;

        rig.accentMats.forEach((m) => {
          m.emissiveIntensity = isActive ? 1.25 : 0.62;
        });

        // Distinct per-sculpture idle motion
        if (rig.tipsNeedle) {
          rig.tipsNeedle.rotation.z = -0.55 + Math.sin(t * 1.35) * 0.35;
        }
        if (rig.tipsBars) {
          rig.tipsBars.forEach((bar, bIdx) => {
            const hScale = 0.65 + 0.35 * Math.sin(t * 2.2 + bIdx * 1.4);
            bar.scale.y = hScale;
            bar.position.y = 0.28 * hScale;
          });
        }
        if (rig.visionConeMat) {
          rig.visionConeMat.opacity = (isActive ? 0.36 : 0.22) + Math.sin(t * 3.1) * 0.06;
        }
        if (rig.assistCore) {
          const pulse = 1 + Math.sin(t * 3.2) * 0.065;
          rig.assistCore.scale.setScalar(pulse);
        }
        if (rig.assistRings) {
          rig.assistRings.forEach((ring, rIdx) => {
            ring.rotation.z += dt * (0.55 + rIdx * 0.25) * (rIdx % 2 === 0 ? 1 : -1);
            ring.rotation.y += dt * (0.35 + rIdx * 0.15);
          });
        }
        if (rig.xrWireCube) {
          rig.xrWireCube.rotation.y = t * 0.85;
          rig.xrWireCube.rotation.x = Math.sin(t * 0.65) * 0.35;
        }
        if (rig.motionArmPivot && rig.motionForePivot) {
          rig.motionArmPivot.rotation.y = Math.sin(t * 1.1) * 0.55;
          rig.motionForePivot.rotation.x = Math.sin(t * 1.8) * 0.24;
        }

        rig.localBaseMat.opacity = sFactor * (isActive ? 0.88 : 0.45);
        rig.localBaseMesh.visible = sFactor > 0.03;

        const targetScale = isActive ? 1.09 : 1.0;
        rig.group.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), 0.12);

        worldTmp.set(0, 1.12, 0).applyMatrix4(rig.group.matrixWorld);
        projectWorld(worldTmp, platformLabels[rig.spec.id]);
      });

      // 3. Update 3D Optical Fiber Conduits & Glowing Data Packets
      conduits.forEach((c) => {
        if (c.kind === 'standalone-direct') {
          const isActive = c.moduleId === activeId;
          c.tubeMat.opacity = sFactor * (isActive ? 0.92 : 0.42);
          const u = (t * c.speed * (isActive ? 1.3 : 1) + c.phase) % 1;
          c.curve.getPointAt(u, c.pulseMesh.position);
          c.pulseMesh.visible = sFactor > 0.08;
          c.pulseMat.opacity = sFactor * (isActive ? 1.0 : 0.72);
        } else {
          const highlighted =
            (c.moduleId && c.moduleId === activeId) ||
            (c.hardwareId && activeSpec?.hardwareIds.includes(c.hardwareId));
          c.tubeMat.opacity = b * (highlighted ? 0.95 : 0.42);
          const rawU = (t * c.speed * (highlighted ? 1.35 : 1) + c.phase) % 1;
          const u = c.reverse ? 1 - rawU : rawU;
          c.curve.getPointAt(u, c.pulseMesh.position);
          c.pulseMesh.visible = b > 0.08;
          c.pulseMat.opacity = b * (highlighted ? 1.0 : 0.78);
        }
      });

      // 4. Update 3 Plant Hardware Rigs & Project Clamped Labels Cleanly Below
      hardwareMeshRigs.forEach((hw) => {
        const linked = b > 0.3 && Boolean(activeSpec?.hardwareIds.includes(hw.spec.id));
        hw.accentMats.forEach((m) => {
          m.emissiveIntensity = linked ? 1.0 : 0.35;
        });
        if (hw.robotArmPivot) {
          hw.robotArmPivot.rotation.y = Math.sin(t * 0.9) * 0.55;
        }
        if (hw.cameraLensRing) {
          hw.cameraLensRing.scale.setScalar(0.95 + Math.sin(t * 3.5) * 0.06);
        }

        worldTmp.set(0, -0.52, 0.55).applyMatrix4(hw.group.matrixWorld);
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

  if (prefersReducedMotionNow() || !trackRef.value) {
    useStickyDesktop.value = false;
    canvasExpansion.value = 1;
    return;
  }

  mm = gsap.matchMedia();
  mm.add('(min-width: 1024px)', () => {
    const trackEl = trackRef.value;
    if (!trackEl) return;

    useStickyDesktop.value = true;
    const proxy = { expansion: 0 };

    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: trackEl,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 0.65,
        pin: false,
        invalidateOnRefresh: true,
      },
      onUpdate: () => {
        canvasExpansion.value = proxy.expansion;
      },
    });

    tl.to(proxy, { expansion: 1, duration: 0.35, ease: 'power2.out' }, 0);
    tl.to(proxy, { expansion: 1, duration: 0.55, ease: 'none' }, 0.35);
    tl.to(proxy, { expansion: 0.65, duration: 0.1, ease: 'power2.inOut' }, 0.9);

    void nextTick(() => {
      ScrollTrigger.refresh();
    });

    return () => {
      tl.scrollTrigger?.kill();
      tl.kill();
      useStickyDesktop.value = false;
      canvasExpansion.value = 1;
    };
  });
});

onUnmounted(() => {
  mm?.revert();
  modeTween?.kill();
  camTweenPos?.kill();
  camTweenTarget?.kill();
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
  <section
    id="architecture"
    data-lower-section="architecture"
    class="scroll-mt-20 relative z-[20] bg-[#F4F7FB] text-[#0F172A]"
    aria-label="Taikisha India Modular Architecture"
  >
    <div
      data-hairline-draw
      class="absolute top-0 inset-x-0 h-px bg-[#E2E8F0] origin-left"
      aria-hidden="true"
    />

    <!-- NORMAL UNCLIPPED HEADER & MODE TOGGLE (Tight Spacing — Zero Blank White Gap, Clear of Right Ruler) -->
    <div class="max-w-[1440px] mx-auto px-6 md:px-10 lg:pr-16 pt-14 md:pt-16 pb-6">
      <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
        <div class="max-w-2xl space-y-3.5">
          <p class="section-kicker">
            MODULAR ARCHITECTURE
          </p>
          <RevealText
            tag="h2"
            :lines="archHeadlineLines"
            class="font-display text-fluid-h2 font-bold"
          />
          <p class="text-fluid-lead text-[#334155]">
            Deploy any platform as an independent system, or unify all five across our air-gapped
            on-premise integration bus.
          </p>
        </div>

        <!-- Crisp Standalone ↔ Integrated Mode Toggle -->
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
              :class="mode === 'standalone' ? 'bg-emerald-400' : 'bg-slate-300'"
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
    </div>

    <!-- STICKY 3D STAGE SAFELY CONSTRAINED INSIDE max-w-[1440px] (Caption Bar NEVER Clipped!) -->
    <div
      ref="trackRef"
      class="relative"
      :class="useStickyDesktop ? 'lg:h-[160vh]' : 'pb-16'"
    >
      <div
        class="w-full"
        :class="
          useStickyDesktop
            ? 'lg:sticky lg:top-0 lg:h-screen lg:flex lg:items-center lg:pt-16'
            : ''
        "
      >
        <div class="w-full max-w-[1440px] mx-auto px-6 md:px-10 lg:pr-16">
          <div class="rounded-[24px] bg-white border border-[#CBD5E1] shadow-[0_26px_64px_-30px_rgba(15,23,42,0.16)] overflow-hidden flex flex-col">
            <!-- ONLY the 3D Canvas Viewport Animates Its Smooth Framed Expansion (Bottom Caption Stays 100% Unclipped!) -->
            <div
              ref="viewportRef"
              class="relative w-full bg-[#F4F7FB] overflow-hidden select-none"
              :class="[
                useStickyDesktop ? 'lg:h-[68vh] lg:min-h-[490px] lg:max-h-[680px]' : 'h-[480px]',
                hoveredId ? 'cursor-pointer' : 'cursor-grab active:cursor-grabbing',
              ]"
              :style="canvasFrameClipStyle"
              @pointerdown="onPointerDown"
              @pointermove="onPointerMove"
              @pointerup="onPointerUp"
              @pointerleave="onPointerLeave"
            >
              <!-- Optional Reset Camera Button (Only Shown When Focused on a Subsystem) -->
              <div v-if="isCameraFocused" class="absolute top-4 right-5 z-20">
                <button
                  type="button"
                  class="min-h-[38px] px-4 rounded-xl bg-white border border-slate-300 font-mono text-sm font-semibold text-[#0F172A] hover:border-[#2678C5] hover:text-[#2678C5] shadow-sm transition-colors"
                  @click.stop="resetCameraFocus"
                >
                  Reset View
                </button>
              </div>

              <!-- Three.js 5 Distinct Platform Sculptures + Bus Manifold + 3 Plant Rigs -->
              <div
                v-if="webglSupported"
                ref="canvasMountRef"
                class="absolute inset-0 z-[1] w-full h-full"
              />

              <div
                v-else
                class="absolute inset-0 z-[1] flex items-center justify-center p-8 text-center text-base text-[#334155]"
              >
                Interactive 3D architecture preview requires WebGL.
              </div>

              <!-- Real-Time Projected HTML Floating Badges Clamped Strictly Within [8%, 92%] -->
              <div class="pointer-events-none absolute inset-0 z-10 overflow-hidden">
                <!-- 5 Platform Badges -->
                <button
                  v-for="plat in platforms"
                  :key="`proj-plat-${plat.id}`"
                  type="button"
                  class="pointer-events-auto absolute rounded-full bg-white px-3.5 py-1.5 shadow-[0_10px_24px_-8px_rgba(15,23,42,0.22)] transition-all duration-150 inline-flex items-center gap-2 whitespace-nowrap border-2"
                  :style="{
                    left: `${platformLabels[plat.id].x}%`,
                    top: `${platformLabels[plat.id].y}%`,
                    opacity: platformLabels[plat.id].visible ? 1 : 0,
                    borderColor: activePlatform.id === plat.id ? plat.accent : '#E2E8F0',
                    transform: `translate(-50%, -100%) scale(${activePlatform.id === plat.id ? 1.07 : 1})`,
                  }"
                  @mouseenter="hoveredId = plat.id"
                  @mouseleave="hoveredId = null"
                  @click.stop="focusSubsystem(plat.id)"
                >
                  <span
                    class="w-2.5 h-2.5 rounded-full shrink-0"
                    :style="{ backgroundColor: plat.accent }"
                    aria-hidden="true"
                  />
                  <span class="font-display text-sm font-bold text-[#0F172A]">{{ plat.name }}</span>
                  <span
                    v-if="mode === 'standalone'"
                    class="rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 font-mono text-[12px] font-semibold text-emerald-700"
                  >
                    Standalone
                  </span>
                </button>

                <!-- Front-Edge Projected On-Premise Integration Bus Pill (z = +1.1 — Clear of Hardware Below) -->
                <div
                  class="absolute -translate-x-1/2 -translate-y-1/2 transition-opacity duration-400"
                  :style="{
                    left: `${busLabel.x}%`,
                    top: `${busLabel.y}%`,
                    opacity: mode === 'integrated' && busLabel.visible ? 1 : 0,
                  }"
                >
                  <div class="inline-flex flex-wrap items-center justify-center gap-2 rounded-full bg-[#0F172A] border border-[#38BDF8]/60 px-4 py-1.5 shadow-lg whitespace-nowrap">
                    <span class="w-2 h-2 rounded-full bg-[#38BDF8]" aria-hidden="true" />
                    <span class="font-display text-sm font-bold text-white">
                      On-Premise Integration Bus
                    </span>
                    <span class="hidden xl:inline text-white/35">·</span>
                    <span
                      v-for="proto in busProtocols"
                      :key="proto"
                      class="hidden xl:inline font-mono text-[13px] font-semibold text-[#38BDF8]"
                    >
                      {{ proto }}
                    </span>
                  </div>
                </div>

                <!-- 3 Hardware Terminal Badges -->
                <div
                  v-for="hw in hardwareRigsList"
                  :key="`proj-hw-${hw.id}`"
                  class="absolute -translate-x-1/2 rounded-xl bg-white border px-3.5 py-1.5 text-center shadow-md transition-all duration-200"
                  :style="{
                    left: `${hardwareLabels[hw.id].x}%`,
                    top: `${Math.min(84, hardwareLabels[hw.id].y)}%`,
                    opacity: hardwareLabels[hw.id].visible ? 1 : 0,
                    borderColor:
                      mode === 'integrated' && activePlatform.hardwareIds.includes(hw.id)
                        ? '#2678C5'
                        : '#CBD5E1',
                  }"
                >
                  <p class="font-display text-sm font-bold text-[#0F172A] whitespace-nowrap">
                    {{ hw.label }}
                  </p>
                  <p class="mt-0.5 font-mono text-[13px] font-semibold text-[#2678C5] whitespace-nowrap">
                    {{ hw.protocols }}
                  </p>
                </div>
              </div>
            </div>

            <!-- UNCLIPPED Bottom 1-Line Caption Bar Safely Inside max-w-[1440px] Card -->
            <div class="relative z-20 bg-white border-t border-slate-200 px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div class="flex items-center gap-3 min-w-0">
                <span
                  class="w-9 h-9 rounded-lg flex items-center justify-center shrink-0 border"
                  :style="{
                    backgroundColor: `${activePlatform.accent}18`,
                    borderColor: `${activePlatform.accent}44`,
                    color: activePlatform.accent,
                  }"
                  aria-hidden="true"
                >
                  <TechIcon :name="activePlatform.icon" size-class="w-4 h-4" />
                </span>
                <p class="text-sm sm:text-base text-[#334155] leading-snug">
                  <strong class="font-display font-bold text-[#0F172A]">{{ activePlatform.name }}:</strong>
                  {{ mode === 'integrated' ? activePlatform.integratedNote : activePlatform.standaloneNote }}
                </p>
              </div>

              <button
                type="button"
                class="shrink-0 inline-flex items-center gap-1.5 font-mono text-sm font-semibold text-[#2678C5] hover:text-[#0F172A] transition-colors self-end sm:self-center whitespace-nowrap"
                @click="scrollToModule(activePlatform.id)"
              >
                <span>Inspect {{ activePlatform.name }}</span>
                <span aria-hidden="true">→</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
