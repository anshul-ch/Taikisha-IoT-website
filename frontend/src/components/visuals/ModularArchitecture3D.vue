<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import * as THREE from 'three';
import gsap from 'gsap';
import RevealText, { type RevealLineSpec } from '@/components/RevealText.vue';
import TechIcon, { type TechIconName } from '@/components/common/TechIcon.vue';
import { scrollToModule } from '@/composables/useLenisScroll';
import {
  detectWebGLSupport,
  getRecommendedPixelRatio,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';
import type { ModuleId } from '@/data/siteContent';

interface ArchModule {
  id: ModuleId;
  index: string;
  name: string;
  subtitle: string;
  icon: TechIconName;
  accent: string;
  accentHex: number;
  accentSoft: string;
  accentText: string;
  integratedPos: [number, number, number];
  standalonePos: [number, number, number];
  hardwareIds: Array<'plc' | 'camera' | 'robotics'>;
  standaloneNote: string;
  integratedNote: string;
}

interface HardwareStation {
  id: 'plc' | 'camera' | 'robotics';
  index: string;
  icon: TechIconName;
  label: string;
  protocols: string;
  pos: [number, number, number];
}

const ARCH_MODULES: ArchModule[] = [
  {
    id: 'i-tips',
    index: '01',
    name: 'i-TIPS',
    subtitle: 'Industrial SCADA & OEE',
    icon: 'activity',
    accent: '#2678C5',
    accentHex: 0x2678c5,
    accentSoft: '#EBF4FC',
    accentText: '#1D5FA0',
    integratedPos: [-3.3, 1.72, 0],
    standalonePos: [-4.45, 2.1, 0.45],
    hardwareIds: ['plc'],
    standaloneNote:
      'Operates completely standalone as an isolated SCADA pillar for live OEE analytics, shift runtime, and equipment health.',
    integratedNote:
      'Streams live PLC telemetry & alarms across the illuminated On-Premise Bus to i-Assist and XR.',
  },
  {
    id: 'i-vision',
    index: '02',
    name: 'i-Vision',
    subtitle: 'No-Code Visual AI',
    icon: 'scan-eye',
    accent: '#4F46E5',
    accentHex: 0x4f46e5,
    accentSoft: '#EEF2FF',
    accentText: '#4338CA',
    integratedPos: [-1.65, 1.72, 0],
    standalonePos: [-2.22, 2.1, -0.38],
    hardwareIds: ['camera'],
    standaloneNote:
      'Runs local multi-camera inspection, automated alerts, and AI Studio training independently on a dedicated factory GPU server.',
    integratedNote:
      'Publishes real-time defect events to i-Assist and streams camera pose guidance to i-Motion over the local bus.',
  },
  {
    id: 'i-assist',
    index: '03',
    name: 'i-Assist',
    subtitle: 'On-Premise Multilingual AI',
    icon: 'mic',
    accent: '#0D9488',
    accentHex: 0x0d9488,
    accentSoft: '#F0FDFA',
    accentText: '#0F766E',
    integratedPos: [0, 1.72, 0],
    standalonePos: [0, 2.14, 0.52],
    hardwareIds: ['plc', 'camera'],
    standaloneNote:
      'Runs air-gapped on internal plant SOPs & manuals via voice and chat in English, Hindi, and Japanese with zero cross-module requirement.',
    integratedNote:
      'Correlates live i-TIPS SCADA telemetry and i-Vision QA events through the bus for instant shop-floor root-cause guidance.',
  },
  {
    id: 'xr',
    index: '04',
    name: 'XR',
    subtitle: 'Spatial Digital Twin',
    icon: 'box-3d',
    accent: '#0284C7',
    accentHex: 0x0284c7,
    accentSoft: '#E0F2FE',
    accentText: '#0369A1',
    integratedPos: [1.65, 1.72, 0],
    standalonePos: [2.22, 2.1, -0.38],
    hardwareIds: ['robotics', 'plc'],
    standaloneNote:
      'Delivers standalone 1:1 CAD plant walkthroughs, LOTO training, and maintenance guidance directly on local workstations or headsets.',
    integratedNote:
      'Overlays live i-TIPS station states and active fault telemetry onto 3D plant twins over the local bus.',
  },
  {
    id: 'i-motion',
    index: '05',
    name: 'i-Motion',
    subtitle: 'Autonomous Robotics',
    icon: 'bot',
    accent: '#0284C7',
    accentHex: 0x0284c7,
    accentSoft: '#E0F2FE',
    accentText: '#0369A1',
    integratedPos: [3.3, 1.72, 0],
    standalonePos: [4.45, 2.1, 0.45],
    hardwareIds: ['robotics', 'camera'],
    standaloneNote:
      'Validates deterministic edge PID & state-space motion control loops independently on Raspberry Pi embedded hardware.',
    integratedNote:
      'Fuses i-Vision pose streams and conveyor encoders across the bus for closed-loop robotic pick-and-place.',
  },
];

const HARDWARE_STATIONS: HardwareStation[] = [
  {
    id: 'plc',
    index: 'HW 01',
    icon: 'server',
    label: 'PLCs & Paint Shops',
    protocols: 'OPC-UA · Modbus TCP',
    pos: [-2.8, -1.72, 0.15],
  },
  {
    id: 'camera',
    index: 'HW 02',
    icon: 'camera',
    label: 'Cameras & Edge GPUs',
    protocols: 'RTSP / GigE · Inference',
    pos: [0, -1.72, 0.15],
  },
  {
    id: 'robotics',
    index: 'HW 03',
    icon: 'bot',
    label: 'Robotics & CAD Twins',
    protocols: 'Local REST / gRPC · glTF',
    pos: [2.8, -1.72, 0.15],
  },
];

const BUS_PROTOCOLS = ['OPC-UA', 'Modbus TCP', 'RTSP / GigE', 'Local REST / gRPC'] as const;

const archHeadlineLines: RevealLineSpec[] = [
  { text: 'Standalone Power.', class: 'text-[#64748B]' },
  { text: 'Integrated Intelligence.', class: 'text-[#0F172A]' },
];

const mode = ref<'standalone' | 'integrated'>('integrated');
const hoveredId = ref<ModuleId | null>(null);
const selectedId = ref<ModuleId>('i-tips');
const webglSupported = ref(true);

const stageHostRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);

const activeModule = computed<ArchModule>(() => {
  const id = hoveredId.value ?? selectedId.value;
  return ARCH_MODULES.find((m) => m.id === id) ?? ARCH_MODULES[0];
});

// Projected 2D screen percentages for crisp floating labels synced with live 3D positions
const projectedModules = reactive<Record<ModuleId, { x: number; y: number; visible: boolean }>>({
  'i-tips': { x: 18, y: 20, visible: true },
  'i-vision': { x: 34, y: 20, visible: true },
  'i-assist': { x: 50, y: 20, visible: true },
  xr: { x: 66, y: 20, visible: true },
  'i-motion': { x: 82, y: 20, visible: true },
});

const projectedHardware = reactive<Record<'plc' | 'camera' | 'robotics', { x: number; y: number }>>({
  plc: { x: 24, y: 84 },
  camera: { x: 50, y: 84 },
  robotics: { x: 76, y: 84 },
});

const projectedBus = reactive({ x: 50, y: 52 });

// Three.js scene objects
let renderer: THREE.WebGLRenderer | null = null;
let scene: THREE.Scene | null = null;
let camera: THREE.PerspectiveCamera | null = null;
let dioramaRoot: THREE.Group | null = null;
let resizeObserver: ResizeObserver | null = null;
let intersectionObserver: IntersectionObserver | null = null;
let rafId: number | null = null;
let isVisible = true;
let disposed = false;

interface Module3DRef {
  spec: ArchModule;
  group: THREE.Group;
  bodyMat: THREE.MeshStandardMaterial;
  accentCapMat: THREE.MeshStandardMaterial;
  edgeMat: THREE.LineBasicMaterial;
  standaloneRing: THREE.Mesh;
  beamLine: THREE.Line;
  beamTubeMat: THREE.MeshBasicMaterial;
  packet: THREE.Mesh;
  packetOffset: number;
}

interface Hardware3DRef {
  spec: HardwareStation;
  group: THREE.Group;
  edgeMat: THREE.LineBasicMaterial;
  beamLine: THREE.Line;
  packet: THREE.Mesh;
  packetOffset: number;
}

const module3Ds: Module3DRef[] = [];
const hardware3Ds: Hardware3DRef[] = [];
let busMesh: THREE.Mesh | null = null;
let busMat: THREE.MeshStandardMaterial | null = null;
let busEdgeMat: THREE.LineBasicMaterial | null = null;
const busStreamPackets: Array<{ mesh: THREE.Mesh; dir: 1 | -1; offset: number; zOffset: number }> = [];

// Animated state driven smoothly by GSAP when toggling Standalone <-> Integrated
const modeState = {
  integratedWeight: 1, // 1 = integrated, 0 = standalone
  busGlow: 1,
  standaloneGlow: 0,
};
let modeTween: gsap.core.Timeline | null = null;

// Raycasting & pointer tilt/drag
const raycaster = new THREE.Raycaster();
const pointerNDC = new THREE.Vector2();
const projVec = new THREE.Vector3();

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

function setMode(next: 'standalone' | 'integrated'): void {
  if (mode.value === next) return;
  mode.value = next;
}

function animateModeTransition(next: 'standalone' | 'integrated'): void {
  modeTween?.kill();
  const isInt = next === 'integrated';
  const dur = prefersReducedMotionNow() ? 0.01 : 0.85;

  modeTween = gsap.timeline({ defaults: { duration: dur, ease: 'power3.inOut' } });
  modeTween.to(
    modeState,
    {
      integratedWeight: isInt ? 1 : 0,
      busGlow: isInt ? 1 : 0.16,
      standaloneGlow: isInt ? 0 : 1,
    },
    0,
  );

  module3Ds.forEach((m, idx) => {
    const target = isInt ? m.spec.integratedPos : m.spec.standalonePos;
    modeTween!.to(
      m.group.position,
      {
        x: target[0],
        y: target[1],
        z: target[2],
      },
      idx * 0.035,
    );
  });
}

watch(mode, (next) => {
  animateModeTransition(next);
});

function handleSelectModule(id: ModuleId): void {
  selectedId.value = id;
}

function onPointerDown(e: PointerEvent): void {
  if (e.button !== 0) return;
  isDragging = true;
  dragLastX = e.clientX;
  dragLastY = e.clientY;
}

function onPointerMove(e: PointerEvent): void {
  const host = stageHostRef.value;
  if (!host) return;
  const rect = host.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;

  const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  const ny = ((e.clientY - rect.top) / rect.height) * 2 - 1;
  if (e.pointerType !== 'touch') {
    pointerNx = Math.max(-1, Math.min(1, nx));
    pointerNy = Math.max(-1, Math.min(1, ny));
  }

  if (isDragging) {
    const dx = e.clientX - dragLastX;
    const dy = e.clientY - dragLastY;
    dragLastX = e.clientX;
    dragLastY = e.clientY;
    dragYaw = Math.max(-0.55, Math.min(0.55, dragYaw + dx * 0.006));
    dragPitch = Math.max(-0.26, Math.min(0.28, dragPitch + dy * 0.0045));
    return;
  }

  // Hover raycasting on the 5 elevated 3D platform blocks
  if (camera && module3Ds.length > 0 && e.pointerType !== 'touch') {
    pointerNDC.set(nx, -ny);
    raycaster.setFromCamera(pointerNDC, camera);
    const hitTargets = module3Ds.map((m) => m.group);
    const hits = raycaster.intersectObjects(hitTargets, true);
    if (hits.length > 0) {
      let obj: THREE.Object3D | null = hits[0].object;
      while (obj && !obj.userData.moduleId) {
        obj = obj.parent;
      }
      if (obj?.userData.moduleId) {
        hoveredId.value = obj.userData.moduleId as ModuleId;
        return;
      }
    }
    hoveredId.value = null;
  }
}

function onPointerUp(): void {
  isDragging = false;
}

function onPointerLeave(): void {
  isDragging = false;
  pointerNx = 0;
  pointerNy = 0;
  hoveredId.value = null;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Line | THREE.LineSegments;
    if (anyObj.geometry) anyObj.geometry.dispose();
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => m.dispose());
    } else if (mat) {
      mat.dispose();
    }
  });
}

function buildDioramaScene(targetScene: THREE.Scene): void {
  dioramaRoot = new THREE.Group();
  targetScene.add(dioramaRoot);

  // Subtle architectural base floor coordinate grid under the bottom hardware tier
  const grid = new THREE.GridHelper(13, 26, 0xcbd5e1, 0xe2e8f0);
  grid.position.y = -2.26;
  dioramaRoot.add(grid);

  // =========================================================================
  // MIDDLE TIER: Wide 3D Glass Air-Gapped On-Premise Integration Bus
  // =========================================================================
  const busGeo = new THREE.BoxGeometry(8.1, 0.34, 1.92);
  busMat = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    emissive: 0x2678c5,
    emissiveIntensity: 0.22,
    roughness: 0.18,
    metalness: 0.25,
    transparent: true,
    opacity: 0.28,
  });
  busMesh = new THREE.Mesh(busGeo, busMat);
  busMesh.position.set(0, 0, 0);
  dioramaRoot.add(busMesh);

  busEdgeMat = new THREE.LineBasicMaterial({
    color: 0x2678c5,
    transparent: true,
    opacity: 0.9,
  });
  busMesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(busGeo), busEdgeMat));

  // Inner horizontal fiber rails + streaming bus packets
  busStreamPackets.length = 0;
  const zTracks = [-0.46, 0, 0.46];
  const pktGeo = new THREE.SphereGeometry(0.075, 12, 12);
  zTracks.forEach((zOff, idx) => {
    const trackGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(-3.8, 0, zOff),
      new THREE.Vector3(3.8, 0, zOff),
    ]);
    const trackLine = new THREE.Line(
      trackGeo,
      new THREE.LineBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.55 }),
    );
    busMesh!.add(trackLine);

    for (let k = 0; k < 2; k += 1) {
      const mesh = new THREE.Mesh(
        pktGeo,
        new THREE.MeshBasicMaterial({
          color: idx === 1 ? 0x38bdf8 : 0x2678c5,
          transparent: true,
          opacity: 0.96,
        }),
      );
      dioramaRoot!.add(mesh);
      busStreamPackets.push({
        mesh,
        dir: idx % 2 === 0 ? 1 : -1,
        offset: (idx * 0.29 + k * 0.5) % 1,
        zOffset: zOff,
      });
    }
  });

  // =========================================================================
  // TOP TIER: 5 Elevated Translucent/Matte 3D Platform Blocks
  // =========================================================================
  module3Ds.length = 0;
  const modBodyGeo = new THREE.BoxGeometry(1.24, 0.62, 1.06);
  const modCapGeo = new THREE.BoxGeometry(1.26, 0.08, 1.08);
  const modInnerGeo = new THREE.BoxGeometry(0.76, 0.28, 0.64);
  const ringGeo = new THREE.RingGeometry(0.74, 0.9, 36);
  const packetGeo = new THREE.SphereGeometry(0.075, 12, 12);

  ARCH_MODULES.forEach((spec, idx) => {
    const group = new THREE.Group();
    group.userData.moduleId = spec.id;
    group.position.set(...spec.integratedPos);

    const bodyMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.26,
      metalness: 0.12,
      transparent: true,
      opacity: 0.94,
    });
    const bodyMesh = new THREE.Mesh(modBodyGeo, bodyMat);
    bodyMesh.userData.moduleId = spec.id;
    group.add(bodyMesh);

    // Pillar color-coded top edge accent cap
    const accentCapMat = new THREE.MeshStandardMaterial({
      color: spec.accentHex,
      emissive: spec.accentHex,
      emissiveIntensity: 0.22,
      roughness: 0.22,
      metalness: 0.2,
    });
    const capMesh = new THREE.Mesh(modCapGeo, accentCapMat);
    capMesh.position.y = 0.34;
    capMesh.userData.moduleId = spec.id;
    group.add(capMesh);

    // Subtle translucent colored inner core
    const innerCore = new THREE.Mesh(
      modInnerGeo,
      new THREE.MeshBasicMaterial({
        color: spec.accentHex,
        transparent: true,
        opacity: 0.18,
      }),
    );
    group.add(innerCore);

    const edgeMat = new THREE.LineBasicMaterial({
      color: spec.accentHex,
      transparent: true,
      opacity: 0.72,
    });
    bodyMesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(modBodyGeo), edgeMat));

    // Local self-contained glow ring (illuminates cleanly in Standalone Mode!)
    const standaloneRing = new THREE.Mesh(
      ringGeo,
      new THREE.MeshBasicMaterial({
        color: spec.accentHex,
        transparent: true,
        opacity: 0,
        side: THREE.DoubleSide,
      }),
    );
    standaloneRing.rotation.x = -Math.PI / 2;
    standaloneRing.position.y = -0.44;
    group.add(standaloneRing);

    dioramaRoot!.add(group);

    // Live vertical 3D fiber-optic connector linking module -> Integration Bus
    const beamGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(spec.integratedPos[0], spec.integratedPos[1] - 0.31, spec.integratedPos[2]),
      new THREE.Vector3(spec.integratedPos[0], 0.17, 0),
    ]);
    const beamLineMat = new THREE.LineBasicMaterial({
      color: spec.accentHex,
      transparent: true,
      opacity: 0.85,
    });
    const beamLine = new THREE.Line(beamGeo, beamLineMat);
    dioramaRoot!.add(beamLine);

    const beamTubeMat = new THREE.MeshBasicMaterial({
      color: spec.accentHex,
      transparent: true,
      opacity: 0.95,
    });
    const packet = new THREE.Mesh(packetGeo, beamTubeMat);
    dioramaRoot!.add(packet);

    module3Ds.push({
      spec,
      group,
      bodyMat,
      accentCapMat,
      edgeMat,
      standaloneRing,
      beamLine,
      beamTubeMat,
      packet,
      packetOffset: (idx * 0.21) % 1,
    });
  });

  // =========================================================================
  // BOTTOM TIER: 3 Elevated 3D Plant Hardware Blocks
  // =========================================================================
  hardware3Ds.length = 0;
  const hwGeo = new THREE.BoxGeometry(2.15, 0.56, 1.3);

  HARDWARE_STATIONS.forEach((spec, idx) => {
    const group = new THREE.Group();
    group.position.set(...spec.pos);

    const hwBody = new THREE.Mesh(
      hwGeo,
      new THREE.MeshStandardMaterial({
        color: 0x1e293b,
        roughness: 0.36,
        metalness: 0.45,
      }),
    );
    group.add(hwBody);

    const edgeMat = new THREE.LineBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.65,
    });
    hwBody.add(new THREE.LineSegments(new THREE.EdgesGeometry(hwGeo), edgeMat));

    // Top industrial port strip + status LEDs
    const portBar = new THREE.Mesh(
      new THREE.BoxGeometry(1.75, 0.07, 0.22),
      new THREE.MeshBasicMaterial({ color: 0x2678c5 }),
    );
    portBar.position.set(0, 0.31, 0.38);
    group.add(portBar);

    dioramaRoot!.add(group);

    // Vertical fiber-optic uplink connecting Hardware -> Bus
    const beamGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(spec.pos[0], spec.pos[1] + 0.28, spec.pos[2]),
      new THREE.Vector3(spec.pos[0], -0.17, 0),
    ]);
    const beamLine = new THREE.Line(
      beamGeo,
      new THREE.LineBasicMaterial({
        color: 0x2678c5,
        transparent: true,
        opacity: 0.8,
      }),
    );
    dioramaRoot!.add(beamLine);

    const packet = new THREE.Mesh(
      packetGeo,
      new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.95,
      }),
    );
    dioramaRoot!.add(packet);

    hardware3Ds.push({
      spec,
      group,
      edgeMat,
      beamLine,
      packet,
      packetOffset: (idx * 0.33) % 1,
    });
  });
}

function updateProjectedLabels(): void {
  if (!camera || !dioramaRoot) return;
  dioramaRoot.updateMatrixWorld(true);

  for (const m of module3Ds) {
    projVec.set(0, 0.68, 0).applyMatrix4(m.group.matrixWorld).project(camera);
    projectedModules[m.spec.id].x = (projVec.x * 0.5 + 0.5) * 100;
    projectedModules[m.spec.id].y = (-projVec.y * 0.5 + 0.5) * 100;
    projectedModules[m.spec.id].visible = projVec.z < 1;
  }

  if (busMesh) {
    projVec.set(0, 0, 1.05).applyMatrix4(busMesh.matrixWorld).project(camera);
    projectedBus.x = (projVec.x * 0.5 + 0.5) * 100;
    projectedBus.y = (-projVec.y * 0.5 + 0.5) * 100;
  }

  for (const hw of hardware3Ds) {
    projVec.set(0, -0.58, 0.35).applyMatrix4(hw.group.matrixWorld).project(camera);
    projectedHardware[hw.spec.id].x = (projVec.x * 0.5 + 0.5) * 100;
    projectedHardware[hw.spec.id].y = (-projVec.y * 0.5 + 0.5) * 100;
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
    const width = Math.max(1, mount.clientWidth || 980);
    const height = Math.max(1, mount.clientHeight || 520);

    scene = new THREE.Scene();
    scene.background = null;

    camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 60);
    camera.position.set(0, 3.25, 11.4);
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

    scene.add(new THREE.AmbientLight(0xffffff, 1.25));
    const key = new THREE.DirectionalLight(0xf8fafc, 1.4);
    key.position.set(6, 10, 8);
    scene.add(key);

    const rim = new THREE.DirectionalLight(0x38bdf8, 0.75);
    rim.position.set(-7, 4, -5);
    scene.add(rim);

    buildDioramaScene(scene);
    updateProjectedLabels();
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
      updateProjectedLabels();
      renderer.render(scene, camera);
    });
    resizeObserver.observe(mount);

    if (stageHostRef.value && typeof IntersectionObserver !== 'undefined') {
      intersectionObserver = new IntersectionObserver(
        (entries) => {
          isVisible = entries[0]?.isIntersecting ?? true;
        },
        { threshold: 0.02 },
      );
      intersectionObserver.observe(stageHostRef.value);
    }

    const clock = new THREE.Clock();
    const reduced = prefersReducedMotionNow();
    let prevElapsed = 0;

    const animate = () => {
      if (disposed) return;
      rafId = window.requestAnimationFrame(animate);
      if (!isVisible || !renderer || !scene || !camera || !dioramaRoot) return;

      const elapsed = clock.getElapsedTime();
      const dt = Math.min(0.05, Math.max(0.001, elapsed - prevElapsed));
      prevElapsed = elapsed;

      const damp = 1 - Math.exp(-dt * 5.2);
      smoothNx += (pointerNx - smoothNx) * damp;
      smoothNy += (pointerNy - smoothNy) * damp;
      smoothDragYaw += (dragYaw - smoothDragYaw) * damp;
      smoothDragPitch += (dragPitch - smoothDragPitch) * damp;

      if (!reduced) {
        dioramaRoot.rotation.y = smoothNx * 0.16 + smoothDragYaw;
        dioramaRoot.rotation.x = smoothNy * 0.08 + smoothDragPitch;
      }

      const intW = modeState.integratedWeight;
      const standW = modeState.standaloneGlow;
      const focusedId = hoveredId.value ?? selectedId.value;

      // Update Bus luminance & glass opacity
      if (busMat && busEdgeMat) {
        busMat.opacity = 0.07 + intW * 0.24;
        busMat.emissiveIntensity = 0.02 + intW * 0.26;
        busEdgeMat.opacity = 0.16 + intW * 0.78;
      }

      // Horizontal Integration Bus packets
      for (const bp of busStreamPackets) {
        bp.mesh.visible = intW > 0.08;
        if (bp.mesh.visible) {
          const raw = (((elapsed * 0.32 + bp.offset) % 1) + 1) % 1;
          const u = bp.dir === 1 ? raw : 1 - raw;
          bp.mesh.position.set(-3.75 + u * 7.5, 0, bp.zOffset);
          (bp.mesh.material as THREE.MeshBasicMaterial).opacity = intW * 0.95;
        }
      }

      // Update Top-Tier 3D Modules, Standalone Rings, & Fiber-Optic Beams
      for (const m of module3Ds) {
        const isFocused = focusedId === m.spec.id;
        const targetHoverY = isFocused ? 0.16 : 0;
        const bob = reduced ? 0 : Math.sin(elapsed * 1.8 + m.packetOffset * 6) * 0.035;
        m.group.children[0].position.y = targetHoverY + bob;
        m.group.children[1].position.y = 0.34 + targetHoverY + bob;
        m.group.children[2].position.y = targetHoverY + bob;

        m.accentCapMat.emissiveIntensity = isFocused ? 0.65 : 0.22;
        m.edgeMat.opacity = isFocused ? 1.0 : 0.62;

        // Self-contained Standalone glow ring underneath each module
        const ringMat = m.standaloneRing.material as THREE.MeshBasicMaterial;
        m.standaloneRing.visible = standW > 0.02;
        ringMat.opacity = standW * (isFocused ? 0.88 : 0.45);
        const rPulse = 1 + Math.sin(elapsed * 2.6 + m.packetOffset * 6) * 0.07;
        m.standaloneRing.scale.set(rPulse, rPulse, 1);

        // Live fiber-optic vertical beam -> Integration Bus (only active in Integrated Mode)
        const beamVisible = intW > 0.06;
        m.beamLine.visible = beamVisible;
        m.packet.visible = beamVisible;

        if (beamVisible) {
          const bPos = m.beamLine.geometry.getAttribute('position') as THREE.BufferAttribute;
          const sx = m.group.position.x;
          const sy = m.group.position.y - 0.31 + targetHoverY + bob;
          const sz = m.group.position.z;
          bPos.setXYZ(0, sx, sy, sz);
          bPos.setXYZ(1, sx, 0.17, 0);
          bPos.needsUpdate = true;

          const lineMat = m.beamLine.material as THREE.LineBasicMaterial;
          lineMat.opacity = intW * (isFocused ? 0.98 : 0.5);

          const u = (((elapsed * 0.55 + m.packetOffset) % 1) + 1) % 1;
          m.packet.position.set(
            sx,
            THREE.MathUtils.lerp(sy, 0.17, u),
            THREE.MathUtils.lerp(sz, 0, u),
          );
          m.beamTubeMat.opacity = intW * (isFocused ? 1 : 0.72);
        }
      }

      // Update Bottom-Tier Hardware Beams & Packets
      for (const hw of hardware3Ds) {
        const linked = activeModule.value.hardwareIds.includes(hw.spec.id);
        const activeLink = intW > 0.06;
        hw.beamLine.visible = activeLink;
        hw.packet.visible = activeLink;
        hw.edgeMat.opacity = linked ? 0.95 : 0.42;

        if (activeLink) {
          (hw.beamLine.material as THREE.LineBasicMaterial).opacity =
            intW * (linked ? 0.95 : 0.38);
          const u = (((elapsed * 0.5 + hw.packetOffset) % 1) + 1) % 1;
          hw.packet.position.set(
            hw.spec.pos[0],
            THREE.MathUtils.lerp(hw.spec.pos[1] + 0.28, -0.17, u),
            THREE.MathUtils.lerp(hw.spec.pos[2], 0, u),
          );
          (hw.packet.material as THREE.MeshBasicMaterial).opacity =
            intW * (linked ? 1 : 0.55);
        }
      }

      updateProjectedLabels();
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
  modeTween?.kill();
  window.removeEventListener('pointerup', onPointerUp);
  if (rafId !== null) window.cancelAnimationFrame(rafId);
  resizeObserver?.disconnect();
  intersectionObserver?.disconnect();
  if (scene) disposeScene(scene);
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  module3Ds.length = 0;
  hardware3Ds.length = 0;
  busStreamPackets.length = 0;
});
</script>

<template>
  <div class="space-y-9">
    <!-- Top Section Header & Working Standalone / Integrated Mode Switch -->
    <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
      <div class="space-y-3 max-w-2xl">
        <p class="section-kicker">MODULAR ARCHITECTURE</p>
        <RevealText
          tag="h2"
          :lines="archHeadlineLines"
          class="font-display text-fluid-h2 font-bold"
        />
        <p class="text-fluid-lead text-[#475569]">
          Deploy any platform independently as a self-contained pillar, or unify all five over our
          air-gapped On-Premise Integration Bus.
        </p>
      </div>

      <!-- Fully Working GSAP-Animated Standalone / Integrated Toggle -->
      <div
        class="inline-flex self-start lg:self-auto rounded-xl border border-[#E2E8F0] bg-white p-1 text-xs font-semibold gap-1 shrink-0 shadow-[0_6px_18px_-10px_rgba(15,23,42,0.12)]"
        role="tablist"
        aria-label="Architecture deployment mode"
      >
        <button
          type="button"
          role="tab"
          :aria-selected="mode === 'standalone'"
          class="min-h-[40px] px-4 rounded-lg transition-all duration-200"
          :class="
            mode === 'standalone'
              ? 'bg-[#0B111E] text-white shadow-sm'
              : 'text-[#475569] hover:text-[#0F172A]'
          "
          @click="setMode('standalone')"
        >
          Standalone Mode
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="mode === 'integrated'"
          class="min-h-[40px] px-4 rounded-lg transition-all duration-200"
          :class="
            mode === 'integrated'
              ? 'bg-[#2678C5] text-white shadow-sm'
              : 'text-[#475569] hover:text-[#0F172A]'
          "
          @click="setMode('integrated')"
        >
          Integrated Mode
        </button>
      </div>
    </div>

    <!-- Interactive 3D Isometric Architecture Diorama Frame with Crosshairs & Clip-Path Wipe -->
    <div
      ref="stageHostRef"
      data-panel-wipe
      class="relative rounded-[24px] border border-[#E2E8F0] bg-white shadow-[0_22px_54px_-28px_rgba(15,23,42,0.15)] overflow-hidden select-none"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerleave="onPointerLeave"
    >
      <!-- Subtle 1px Architectural Crosshair Grid Backdrop -->
      <div
        class="pointer-events-none absolute inset-0 opacity-65"
        style="
          background-image:
            linear-gradient(to right, rgba(226, 232, 240, 0.9) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(226, 232, 240, 0.9) 1px, transparent 1px);
          background-size: 48px 48px;
        "
        aria-hidden="true"
      />
      <span class="pointer-events-none absolute top-3 left-3.5 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
      <span class="pointer-events-none absolute top-3 right-3.5 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
      <span class="pointer-events-none absolute bottom-3 left-3.5 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
      <span class="pointer-events-none absolute bottom-3 right-3.5 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>

      <!-- Top HUD Status Bar -->
      <div class="relative z-20 px-6 sm:px-8 pt-5 flex flex-wrap items-center justify-between gap-3 pointer-events-none">
        <div class="inline-flex items-center gap-2 rounded-full bg-white/92 backdrop-blur-md border border-[#E2E8F0] px-3.5 py-1 font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em] text-[#0F172A] shadow-xs">
          <span
            class="w-2 h-2 rounded-full transition-colors duration-300"
            :class="mode === 'integrated' ? 'bg-[#2678C5]' : 'bg-[#0F172A]'"
            aria-hidden="true"
          />
          <span>
            {{ mode === 'integrated' ? 'INTEGRATED BUS · 5 MODULES SYNCED' : 'STANDALONE PILLARS · ISOLATED DEPLOYMENT' }}
          </span>
        </div>

        <span class="hidden sm:inline font-mono text-[10px] uppercase tracking-[0.14em] text-[#64748B]">
          DRAG TO TILT · CLICK ANY 3D MODULE TO INSPECT
        </span>
      </div>

      <!-- Live 3D Isometric Architecture Viewport -->
      <div class="relative w-full h-[460px] sm:h-[510px] lg:h-[550px] cursor-grab active:cursor-grabbing">
        <div
          v-if="webglSupported"
          ref="canvasMountRef"
          class="relative z-[2] w-full h-full"
        />

        <!-- Crisp Floating 3D-Projected Platform Labels (Desktop/Tablet) -->
        <div v-if="webglSupported" class="hidden md:block pointer-events-none absolute inset-0 z-10 overflow-hidden">
          <!-- Top Tier 5 Platform Floating Pills Tracking Live 3D Positions -->
          <button
            v-for="mod in ARCH_MODULES"
            :key="`label-${mod.id}`"
            type="button"
            class="pointer-events-auto absolute -translate-x-1/2 -translate-y-full rounded-xl bg-white/95 backdrop-blur-md border px-3 py-1.5 shadow-sm transition-shadow duration-150 flex items-center gap-2"
            :style="{
              left: `${projectedModules[mod.id].x}%`,
              top: `${projectedModules[mod.id].y}%`,
              borderColor: activeModule.id === mod.id ? mod.accent : '#E2E8F0',
              boxShadow:
                activeModule.id === mod.id
                  ? `0 10px 24px -10px ${mod.accent}55`
                  : '0 4px 12px -6px rgba(15,23,42,0.12)',
            }"
            @mouseenter="hoveredId = mod.id"
            @mouseleave="hoveredId = null"
            @click="handleSelectModule(mod.id)"
          >
            <span
              class="w-2 h-2 rounded-full shrink-0"
              :style="{ backgroundColor: mod.accent }"
              aria-hidden="true"
            />
            <span class="font-display text-xs font-bold text-[#0F172A] whitespace-nowrap">
              {{ mod.name }}
            </span>
          </button>

          <!-- Middle Tier Floating Integration Bus Pill -->
          <div
            class="absolute -translate-x-1/2 -translate-y-1/2 rounded-full backdrop-blur-md border px-3.5 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] transition-all duration-300 whitespace-nowrap"
            :class="
              mode === 'integrated'
                ? 'bg-[#EAF2FC]/92 border-[#2678C5]/45 text-[#1D5FA0] shadow-sm opacity-100'
                : 'bg-[#F8FAFC]/75 border-[#CBD5E1] text-[#94A3B8] opacity-65'
            "
            :style="{
              left: `${projectedBus.x}%`,
              top: `${projectedBus.y}%`,
            }"
          >
            {{ mode === 'integrated' ? 'Air-Gapped On-Premise Integration Bus' : 'Integration Bus Idle (Standalone Mode)' }}
          </div>

          <!-- Bottom Tier 3 Hardware Labels Tracking Live 3D Blocks -->
          <div
            v-for="hw in HARDWARE_STATIONS"
            :key="`hw-label-${hw.id}`"
            class="absolute -translate-x-1/2 rounded-xl bg-[#0B111E]/92 backdrop-blur-md border border-white/15 px-3 py-1.5 text-center shadow-md transition-opacity duration-200"
            :class="
              activeModule.hardwareIds.includes(hw.id)
                ? 'opacity-100'
                : 'opacity-55'
            "
            :style="{
              left: `${projectedHardware[hw.id].x}%`,
              top: `${projectedHardware[hw.id].y}%`,
            }"
          >
            <p class="font-display text-[11.5px] font-bold text-[#F8FAFC] whitespace-nowrap">
              {{ hw.label }}
            </p>
            <p class="font-mono text-[9.5px] text-[#38BDF8] whitespace-nowrap">
              {{ hw.protocols }}
            </p>
          </div>
        </div>

        <!-- Clean Fallback Grid if WebGL Unavailable -->
        <div v-else class="relative z-10 h-full p-6 flex flex-col justify-center gap-4">
          <div class="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <button
              v-for="mod in ARCH_MODULES"
              :key="`fb-${mod.id}`"
              type="button"
              class="rounded-xl bg-[#F4F7FB] border p-3 text-left"
              :style="{ borderColor: activeModule.id === mod.id ? mod.accent : '#E2E8F0' }"
              @click="handleSelectModule(mod.id)"
            >
              <p class="font-display text-sm font-bold text-[#0F172A]">{{ mod.name }}</p>
              <p class="text-[11px] text-[#475569]">{{ mod.subtitle }}</p>
            </button>
          </div>
          <div class="rounded-xl border border-[#2678C5]/40 bg-[#EAF2FC] px-4 py-3 text-center font-mono text-xs font-semibold text-[#1D5FA0]">
            Air-Gapped On-Premise Integration Bus · {{ BUS_PROTOCOLS.join(' · ') }}
          </div>
        </div>
      </div>

      <!-- Bottom Protocol Strip + Clickable Mobile/Accessibility Module Selector + Active Inspector -->
      <div class="relative z-20 border-t border-[#E2E8F0] bg-[#F4F7FB]/90 px-5 sm:px-8 py-5 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-1.5">
            <button
              v-for="mod in ARCH_MODULES"
              :key="`chip-${mod.id}`"
              type="button"
              class="inline-flex items-center gap-2 min-h-[34px] px-3 rounded-lg text-xs font-semibold border transition-all duration-150"
              :style="{
                backgroundColor: activeModule.id === mod.id ? mod.accentSoft : '#FFFFFF',
                borderColor: activeModule.id === mod.id ? mod.accent : '#E2E8F0',
                color: activeModule.id === mod.id ? mod.accentText : '#475569',
              }"
              @mouseenter="hoveredId = mod.id"
              @mouseleave="hoveredId = null"
              @click="handleSelectModule(mod.id)"
            >
              <TechIcon :name="mod.icon" size-class="w-3.5 h-3.5" />
              <span>{{ mod.name }}</span>
            </button>
          </div>

          <div class="flex flex-wrap items-center gap-1.5 font-mono text-[10.5px] font-semibold">
            <span
              v-for="proto in BUS_PROTOCOLS"
              :key="proto"
              class="rounded-md border px-2 py-0.5 transition-colors"
              :class="
                mode === 'integrated'
                  ? 'border-[#2678C5]/35 bg-white text-[#2678C5]'
                  : 'border-[#CBD5E1] bg-white/70 text-[#94A3B8]'
              "
            >
              {{ proto }}
            </span>
          </div>
        </div>

        <!-- Active Module Inspection Note -->
        <div class="rounded-xl bg-white border border-[#E2E8F0] px-4 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div class="flex items-start gap-3 min-w-0">
            <span
              class="mt-0.5 w-9 h-9 rounded-xl border flex items-center justify-center shrink-0"
              :style="{
                backgroundColor: activeModule.accentSoft,
                borderColor: `${activeModule.accent}35`,
                color: activeModule.accent,
              }"
              aria-hidden="true"
            >
              <TechIcon :name="activeModule.icon" size-class="w-4 h-4" />
            </span>
            <div class="min-w-0">
              <p class="font-display text-sm font-bold text-[#0F172A]">
                {{ activeModule.name }}
                <span class="font-mono text-[10.5px] font-semibold uppercase tracking-wider ml-2" :style="{ color: activeModule.accent }">
                  {{ mode === 'integrated' ? 'Integrated Mode' : 'Standalone Mode' }}
                </span>
              </p>
              <p class="text-xs sm:text-[13px] text-[#475569] leading-relaxed mt-0.5">
                {{ mode === 'integrated' ? activeModule.integratedNote : activeModule.standaloneNote }}
              </p>
            </div>
          </div>

          <button
            type="button"
            class="shrink-0 self-start sm:self-center inline-flex items-center gap-1.5 min-h-[36px] px-3.5 rounded-lg bg-[#F4F7FB] hover:bg-[#2678C5] text-[#0F172A] hover:text-white border border-[#E2E8F0] hover:border-[#2678C5] font-mono text-[11px] font-semibold uppercase tracking-wider transition-colors"
            @click="scrollToModule(activeModule.id)"
          >
            <span>Inspect {{ activeModule.name }}</span>
            <span aria-hidden="true">→</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
