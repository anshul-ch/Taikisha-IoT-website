<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import {
  detectWebGLSupport,
  getMaxTextureAnisotropy,
  getRecommendedPixelRatio,
  isPrimaryTouchDeviceNow,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

interface Props {
  wide?: boolean;
  scrollProgress?: number;
  compactLandscape?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  wide: false,
  scrollProgress: 0,
  compactLandscape: false,
});

const activeTab = ref<'conveyor' | 'rig'>('conveyor');
const wrapperRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);
const webglSupported = ref(true);

// Touch-safe 3D camera interaction controls (never hijack scroll by default on touchscreens)
const isTouchDevice = ref(isPrimaryTouchDeviceNow());
const is3DInteractEnabled = ref(false);
const CAMERA_PRESETS = [
  { label: 'Front', x: -0.15, y: 3.05, zMult: 1.0 },
  { label: 'Side', x: 5.1, y: 2.85, zMult: 0.72 },
  { label: 'Top 3/4', x: -4.1, y: 4.35, zMult: 0.84 },
] as const;
const activeAngleIdx = ref(0);
let desiredCamPos: THREE.Vector3 | null = null;
let lastContainerW = 640;
let lastContainerH = 340;

// --- Closed-Loop Self-Balancing Inverted Pendulum Physics (Python PID on Raspberry Pi) ---
const theta = ref(0.06); // radians
const thetaDot = ref(0.24);
const cartX = ref(0); // normalized [-1 .. +1]
const cartVel = ref(0);
const impulseDir = ref<-1 | 1>(1);

const HISTORY_LEN = 72;
const tiltHistory = ref<number[]>(
  Array.from({ length: HISTORY_LEN }, (_, idx) => {
    const t = idx / HISTORY_LEN;
    return Math.sin(t * Math.PI * 3.5) * Math.exp(-t * 2.2) * 3.4;
  }),
);
let sampleAccum = 0;
let autoPulseTimer = 3.0;

const tiltDegrees = computed(() => (theta.value * 180) / Math.PI);
const isRecovering = computed(() => Math.abs(tiltDegrees.value) > 1.6);

const sparklinePoints = computed(() => {
  const arr = tiltHistory.value;
  const w = 480;
  const midY = 24;
  const scaleY = 1.05;
  return arr
    .map((deg, idx) => {
      const x = 14 + (idx / (HISTORY_LEN - 1)) * w;
      const y = Math.max(4, Math.min(44, midY - deg * scaleY));
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');
});

const sparklineArea = computed(() => {
  const pts = sparklinePoints.value;
  if (!pts) return '';
  return `14,24 ${pts} 494,24`;
});

function applyImpulse(): void {
  const dir = impulseDir.value;
  impulseDir.value = dir === 1 ? -1 : 1;
  thetaDot.value += dir * 2.4;
  theta.value = Math.max(-0.42, Math.min(0.42, theta.value + dir * 0.085));
  autoPulseTimer = 6.5;
}

function resetRig(): void {
  theta.value = 0;
  thetaDot.value = 0;
  cartX.value = 0;
  cartVel.value = 0;
  tiltHistory.value = Array.from({ length: HISTORY_LEN }, () => 0);
  autoPulseTimer = 5.5;
}

// --- Moving-Conveyor Vision-Guided Robotic Arm Kinematics ---
const CONVEYOR_STAGES = [
  { step: '1', label: 'Vision Pose Lock' },
  { step: '2', label: 'Conveyor Sync' },
  { step: '3', label: 'Precision Pick' },
  { step: '4', label: 'Pallet Place' },
] as const;

const cyclePhase = ref(0.14);
const pickedCount = ref(148);
const activePhaseLabel = ref('1. Vision Pose Lock');
const activeStageIndex = ref<0 | 1 | 2 | 3>(0);
let cycleCounted = false;

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

// --- Three.js Scene Handles ---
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
let sceneDisposed = true;
let componentUnmounted = false;
let userManualOrbit = false;

// Animated 3D node references
let rigGroup: THREE.Group | null = null;
let rigCartGroup: THREE.Group | null = null;
let rigPendulumPivot: THREE.Group | null = null;
let rpiLedMesh: THREE.Mesh | null = null;

let conveyorGroup: THREE.Group | null = null;
let beltSlats: THREE.Mesh[] = [];
let beltRollers: THREE.Mesh[] = [];
let beltWorkpiece: THREE.Object3D | null = null;
let queuedWorkpieceA: THREE.Object3D | null = null;
let queuedWorkpieceB: THREE.Object3D | null = null;
let poseGizmoGroup: THREE.Group | null = null;
let poseYawRing: THREE.Mesh | null = null;
let visionBeamMesh: THREE.Mesh | null = null;
let trajectoryCurve: THREE.CatmullRomCurve3 | null = null;
let trajectoryPulseOrb: THREE.Mesh | null = null;
let trajectoryArcMat: THREE.MeshBasicMaterial | null = null;
let edgeCableCurve: THREE.CatmullRomCurve3 | null = null;
let edgeCablePulses: THREE.Mesh[] = [];
let visionFiberCurve: THREE.CatmullRomCurve3 | null = null;
let visionFiberPulse: THREE.Mesh | null = null;
let edgeStatusLeds: THREE.Mesh[] = [];
let palletTargetRing: THREE.Mesh | null = null;
let placedWorkpiece: THREE.Object3D | null = null;
let armBaseYaw: THREE.Group | null = null;
let armShoulderPivot: THREE.Group | null = null;
let armElbowPivot: THREE.Group | null = null;
let armGripperLeft: THREE.Mesh | null = null;
let armGripperRight: THREE.Mesh | null = null;
let carriedWorkpiece: THREE.Object3D | null = null;

function createAxisLabelSprite(text: string, hexColor: string): THREE.Sprite {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.scale(4, 4);
    ctx.clearRect(0, 0, 64, 64);
    ctx.fillStyle = 'rgba(255, 255, 255, 0.94)';
    ctx.beginPath();
    ctx.arc(32, 32, 24, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = hexColor;
    ctx.lineWidth = 4;
    ctx.stroke();
    ctx.fillStyle = hexColor;
    ctx.font = '700 30px "Inter", system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, 32, 34);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = getMaxTextureAnisotropy(renderer);
  const material = new THREE.SpriteMaterial({ map: texture, transparent: true, depthTest: false });
  const sprite = new THREE.Sprite(material);
  sprite.scale.set(0.18, 0.18, 1);
  return sprite;
}

function createWorkpieceAssembly(
  bodyMat: THREE.Material,
  trimMat: THREE.Material,
  pinMat: THREE.Material,
): THREE.Group {
  const part = new THREE.Group();
  const base = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.18, 0.34), bodyMat);
  base.position.y = -0.03;
  base.castShadow = true;
  base.receiveShadow = true;
  part.add(base);

  const topBoss = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.07, 0.24), trimMat);
  topBoss.position.y = 0.095;
  topBoss.castShadow = true;
  part.add(topBoss);

  const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.04, 14), pinMat);
  pin.position.set(0.07, 0.145, 0);
  part.add(pin);

  return part;
}

function createPoseGizmo6D(): { group: THREE.Group; yawRing: THREE.Mesh } {
  const gizmo = new THREE.Group();

  // Crisp 3D cyan bounding frame around the tracked industrial workpiece
  const edges = new THREE.EdgesGeometry(new THREE.BoxGeometry(0.48, 0.34, 0.44));
  const boxWire = new THREE.LineSegments(
    edges,
    new THREE.LineBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.92 }),
  );
  gizmo.add(boxWire);

  // Glowing 6D origin anchor & yaw orientation ring
  const origin = new THREE.Mesh(
    new THREE.SphereGeometry(0.045, 16, 16),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8 }),
  );
  origin.position.set(0, 0.17, 0);
  gizmo.add(origin);

  const yawRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.25, 0.012, 10, 32),
    new THREE.MeshBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.85 }),
  );
  yawRing.rotation.x = Math.PI / 2;
  yawRing.position.set(0, 0.17, 0);
  gizmo.add(yawRing);

  // Orthogonal glowing 6D Pose-Axis Arrows (X = Red, Y = Green, Z = Blue)
  const axesSpec: Array<{
    axis: 'X' | 'Y' | 'Z';
    color: number;
    hex: string;
    rot: [number, number, number];
    tipPos: [number, number, number];
  }> = [
    { axis: 'X', color: 0xef4444, hex: '#DC2626', rot: [0, 0, -Math.PI / 2], tipPos: [0.54, 0.17, 0] },
    { axis: 'Y', color: 0x22c55e, hex: '#16A34A', rot: [0, 0, 0], tipPos: [0, 0.71, 0] },
    { axis: 'Z', color: 0x2563eb, hex: '#2563EB', rot: [Math.PI / 2, 0, 0], tipPos: [0, 0.17, 0.54] },
  ];

  const shaftGeo = new THREE.CylinderGeometry(0.016, 0.016, 0.34, 10);
  const coneGeo = new THREE.ConeGeometry(0.044, 0.11, 12);

  for (const spec of axesSpec) {
    const axisGroup = new THREE.Group();
    axisGroup.position.set(0, 0.17, 0);
    axisGroup.rotation.set(spec.rot[0], spec.rot[1], spec.rot[2]);

    const mat = new THREE.MeshBasicMaterial({ color: spec.color });
    const shaft = new THREE.Mesh(shaftGeo, mat);
    shaft.position.y = 0.17;
    axisGroup.add(shaft);

    const cone = new THREE.Mesh(coneGeo, mat);
    cone.position.y = 0.375;
    axisGroup.add(cone);

    gizmo.add(axisGroup);

    const label = createAxisLabelSprite(spec.axis, spec.hex);
    label.position.set(spec.tipPos[0], spec.tipPos[1], spec.tipPos[2]);
    gizmo.add(label);
  }

  return { group: gizmo, yawRing };
}

function disposeTree(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.LineSegments | THREE.Sprite;
    if ('geometry' in anyObj && anyObj.geometry) {
      anyObj.geometry.dispose();
    }
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        if ('map' in m && m.map) (m.map as THREE.Texture).dispose();
        m.dispose();
      });
    } else if (mat) {
      if ('map' in mat && mat.map) (mat.map as THREE.Texture).dispose();
      mat.dispose();
    }
  });
}

function buildSelfBalancingRig3D(): THREE.Group {
  const group = new THREE.Group();

  const brushedSteel = new THREE.MeshStandardMaterial({
    color: 0xdbe3ee,
    roughness: 0.3,
    metalness: 0.55,
  });
  const darkSteel = new THREE.MeshStandardMaterial({
    color: 0x475569,
    roughness: 0.42,
    metalness: 0.45,
  });
  const matteWhite = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    roughness: 0.55,
    metalness: 0.08,
  });
  const taikishaBlue = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    roughness: 0.34,
    metalness: 0.25,
  });
  const amberAccent = new THREE.MeshStandardMaterial({
    color: 0xd97706,
    roughness: 0.3,
    metalness: 0.35,
  });
  const rpiBoardMat = new THREE.MeshStandardMaterial({
    color: 0x0f766e,
    roughness: 0.5,
    metalness: 0.15,
  });
  const ledMat = new THREE.MeshStandardMaterial({
    color: 0x22c55e,
    emissive: 0x16a34a,
    emissiveIntensity: 1.4,
    roughness: 0.2,
  });

  // Machined Base Bed
  const basePlate = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.22, 1.55), matteWhite);
  basePlate.position.set(0, 0.11, 0);
  basePlate.receiveShadow = true;
  basePlate.castShadow = true;
  group.add(basePlate);

  // Twin Linear Guide Rails
  const railGeo = new THREE.CylinderGeometry(0.055, 0.055, 6.0, 20);
  railGeo.rotateZ(Math.PI / 2);
  for (const rz of [-0.32, 0.32]) {
    const rail = new THREE.Mesh(railGeo, brushedSteel);
    rail.position.set(0, 0.44, rz);
    rail.castShadow = true;
    group.add(rail);
  }

  // Timing Belt Strip
  const belt = new THREE.Mesh(new THREE.BoxGeometry(6.0, 0.04, 0.14), darkSteel);
  belt.position.set(0, 0.32, 0);
  group.add(belt);

  // End-Stop Stanchions with Taikisha Blue Caps
  for (const sx of [-3.12, 3.12]) {
    const stanchion = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.72, 1.15), matteWhite);
    stanchion.position.set(sx, 0.48, 0);
    stanchion.castShadow = true;
    stanchion.receiveShadow = true;
    group.add(stanchion);

    const cap = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.08, 1.17), taikishaBlue);
    cap.position.set(sx, 0.84, 0);
    group.add(cap);
  }

  // Side-Mounted Raspberry Pi Python Control Enclosure
  const rpiBox = new THREE.Group();
  rpiBox.position.set(-2.35, 0.22, 0.92);

  const rpiCase = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.26, 0.62), brushedSteel);
  rpiCase.position.set(0, 0.13, 0);
  rpiCase.castShadow = true;
  rpiBox.add(rpiCase);

  const rpiPcb = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.04, 0.46), rpiBoardMat);
  rpiPcb.position.set(0, 0.27, 0);
  rpiBox.add(rpiPcb);

  rpiLedMesh = new THREE.Mesh(new THREE.SphereGeometry(0.045, 12, 12), ledMat);
  rpiLedMesh.position.set(0.28, 0.3, 0.14);
  rpiBox.add(rpiLedMesh);
  group.add(rpiBox);

  // Motorized Servo Carriage (Translates along X)
  rigCartGroup = new THREE.Group();
  rigCartGroup.position.set(0, 0.46, 0);

  const cartBody = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.38, 0.88), taikishaBlue);
  cartBody.position.set(0, 0.12, 0);
  cartBody.castShadow = true;
  cartBody.receiveShadow = true;
  rigCartGroup.add(cartBody);

  const cartTop = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.1, 0.72), brushedSteel);
  cartTop.position.set(0, 0.34, 0);
  rigCartGroup.add(cartTop);

  // Precision Encoder Hub
  const hubGeo = new THREE.CylinderGeometry(0.14, 0.14, 0.26, 24);
  hubGeo.rotateX(Math.PI / 2);
  const hub = new THREE.Mesh(hubGeo, darkSteel);
  hub.position.set(0, 0.44, 0.22);
  rigCartGroup.add(hub);

  // Inverted Pendulum Rod + Inertial Counterweight Pivot
  rigPendulumPivot = new THREE.Group();
  rigPendulumPivot.position.set(0, 0.44, 0.22);

  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.042, 2.25, 16), brushedSteel);
  rod.position.set(0, 1.12, 0);
  rod.castShadow = true;
  rigPendulumPivot.add(rod);

  const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.095, 0.12, 20), amberAccent);
  collar.position.set(0, 0.1, 0);
  rigPendulumPivot.add(collar);

  const tipWeight = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.28, 28), amberAccent);
  tipWeight.rotation.x = Math.PI / 2;
  tipWeight.position.set(0, 2.26, 0);
  tipWeight.castShadow = true;
  rigPendulumPivot.add(tipWeight);

  const tipCore = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.31, 20), matteWhite);
  tipCore.rotation.x = Math.PI / 2;
  tipCore.position.set(0, 2.26, 0);
  rigPendulumPivot.add(tipCore);

  rigCartGroup.add(rigPendulumPivot);
  group.add(rigCartGroup);

  return group;
}

function buildConveyorRobotics3D(): THREE.Group {
  const group = new THREE.Group();
  beltSlats = [];
  beltRollers = [];
  edgeCablePulses = [];
  edgeStatusLeds = [];

  const brushedAlum = new THREE.MeshStandardMaterial({
    color: 0xdbe3ee,
    roughness: 0.32,
    metalness: 0.52,
  });
  const matteWhite = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    roughness: 0.55,
    metalness: 0.08,
  });
  const beltMat = new THREE.MeshStandardMaterial({
    color: 0x64748b,
    roughness: 0.78,
    metalness: 0.1,
  });
  const slatMat = new THREE.MeshStandardMaterial({
    color: 0x94a3b8,
    roughness: 0.65,
    metalness: 0.15,
  });
  const taikishaBlue = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    roughness: 0.32,
    metalness: 0.24,
  });
  const amberJoint = new THREE.MeshStandardMaterial({
    color: 0xd97706,
    roughness: 0.3,
    metalness: 0.32,
  });
  const skyConeMat = new THREE.MeshBasicMaterial({
    color: 0x0ea5e9,
    transparent: true,
    opacity: 0.12,
    side: THREE.DoubleSide,
    depthWrite: false,
  });

  // Left Moving Conveyor Bed
  const convFrame = new THREE.Mesh(new THREE.BoxGeometry(3.5, 0.26, 1.25), brushedAlum);
  convFrame.position.set(-1.7, 0.56, 0);
  convFrame.castShadow = true;
  convFrame.receiveShadow = true;
  group.add(convFrame);

  const beltTop = new THREE.Mesh(new THREE.BoxGeometry(3.42, 0.05, 1.04), beltMat);
  beltTop.position.set(-1.7, 0.71, 0);
  beltTop.receiveShadow = true;
  group.add(beltTop);

  // Conveyor Legs
  for (const lx of [-3.15, -0.25]) {
    for (const lz of [-0.48, 0.48]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.56, 0.12), brushedAlum);
      leg.position.set(lx, 0.28, lz);
      group.add(leg);
    }
  }

  // Animated Belt Slats
  const slatGeo = new THREE.BoxGeometry(0.06, 0.02, 1.0);
  for (let i = 0; i < 11; i += 1) {
    const slat = new THREE.Mesh(slatGeo, slatMat);
    slat.position.set(-3.3 + i * 0.32, 0.74, 0);
    group.add(slat);
    beltSlats.push(slat);
  }

  // Rotating Cylindrical End Rollers & Brushed Side Guide Rails
  const endRollerGeo = new THREE.CylinderGeometry(0.145, 0.145, 1.12, 22);
  endRollerGeo.rotateX(Math.PI / 2);
  const spokeGeo = new THREE.BoxGeometry(0.3, 0.03, 1.14);
  const rollerMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.3, metalness: 0.72 });
  for (const rx of [-3.44, 0.04]) {
    const roller = new THREE.Mesh(endRollerGeo, rollerMat);
    roller.position.set(rx, 0.59, 0);
    roller.add(new THREE.Mesh(spokeGeo, beltMat));
    group.add(roller);
    beltRollers.push(roller);
  }
  for (const gz of [-0.57, 0.57]) {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(3.52, 0.07, 0.05), brushedAlum);
    rail.position.set(-1.7, 0.78, gz);
    group.add(rail);
  }

  // Overhead i-Vision Camera Arch & Vision-Pose Sensor Beam
  const archLeft = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.85, 0.1), brushedAlum);
  archLeft.position.set(-1.65, 1.48, -0.68);
  group.add(archLeft);
  const archRight = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.85, 0.1), brushedAlum);
  archRight.position.set(-1.65, 1.48, 0.68);
  group.add(archRight);
  const archBeam = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.12, 1.48), brushedAlum);
  archBeam.position.set(-1.65, 2.38, 0);
  group.add(archBeam);

  const camUnit = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.2, 0.28), taikishaBlue);
  camUnit.position.set(-1.65, 2.24, 0);
  group.add(camUnit);

  const camLens = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 0.12, 18), amberJoint);
  camLens.position.set(-1.65, 2.09, 0);
  group.add(camLens);

  visionBeamMesh = new THREE.Mesh(new THREE.ConeGeometry(0.76, 1.38, 4, 1, true), skyConeMat);
  visionBeamMesh.position.set(-1.65, 1.44, 0);
  visionBeamMesh.rotation.y = Math.PI / 4;
  group.add(visionBeamMesh);

  const beamEdges = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.ConeGeometry(0.76, 1.38, 4, 1, true)),
    new THREE.LineBasicMaterial({ color: 0x0284c7, transparent: true, opacity: 0.55 }),
  );
  beamEdges.position.copy(visionBeamMesh.position);
  beamEdges.rotation.copy(visionBeamMesh.rotation);
  group.add(beamEdges);

  // Glowing Curved 3D Robot Pick-to-Place Trajectory Arc (Conveyor Pick Zone -> 2x3 Outfeed Pallet)
  trajectoryCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-1.05, 0.94, 0),
    new THREE.Vector3(-0.25, 2.28, 0.28),
    new THREE.Vector3(0.75, 2.48, 0.34),
    new THREE.Vector3(1.58, 1.94, 0.18),
    new THREE.Vector3(2.02, 0.84, 0),
  ]);
  trajectoryArcMat = new THREE.MeshBasicMaterial({
    color: 0x0ea5e9,
    transparent: true,
    opacity: 0.72,
  });
  const trajectoryTube = new THREE.Mesh(
    new THREE.TubeGeometry(trajectoryCurve, 44, 0.028, 10, false),
    trajectoryArcMat,
  );
  group.add(trajectoryTube);

  trajectoryPulseOrb = new THREE.Mesh(
    new THREE.SphereGeometry(0.085, 16, 16),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8 }),
  );
  trajectoryPulseOrb.position.copy(trajectoryCurve.getPoint(0));
  group.add(trajectoryPulseOrb);

  // Subtle Industrial Safety-Zone Floor Perimeter Lines & Corner Bollards
  const perimeterGroup = new THREE.Group();
  const safetyAmberMat = new THREE.MeshBasicMaterial({
    color: 0xd97706,
    transparent: true,
    opacity: 0.62,
  });
  const safetySlateMat = new THREE.MeshBasicMaterial({
    color: 0x94a3b8,
    transparent: true,
    opacity: 0.45,
  });

  const minX = -3.72;
  const maxX = 3.04;
  const minZ = -1.68;
  const maxZ = 1.38;
  const dashLen = 0.28;
  const dashGap = 0.18;

  // Dashed amber safety perimeter lines on floor
  for (let x = minX; x < maxX; x += dashLen + dashGap) {
    const segW = Math.min(dashLen, maxX - x);
    for (const pz of [minZ, maxZ]) {
      const dash = new THREE.Mesh(new THREE.BoxGeometry(segW, 0.008, 0.045), safetyAmberMat);
      dash.position.set(x + segW / 2, 0.008, pz);
      perimeterGroup.add(dash);
    }
  }
  for (let z = minZ; z < maxZ; z += dashLen + dashGap) {
    const segD = Math.min(dashLen, maxZ - z);
    for (const px of [minX, maxX]) {
      const dash = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.008, segD), safetyAmberMat);
      dash.position.set(px, 0.008, z + segD / 2);
      perimeterGroup.add(dash);
    }
  }

  // Outer fine slate boundary frame
  const outerW = maxX - minX + 0.22;
  const outerD = maxZ - minZ + 0.22;
  const outerCenterX = (minX + maxX) / 2;
  const outerCenterZ = (minZ + maxZ) / 2;
  const outerFramePts = [
    new THREE.Vector3(outerCenterX - outerW / 2, 0.009, outerCenterZ - outerD / 2),
    new THREE.Vector3(outerCenterX + outerW / 2, 0.009, outerCenterZ - outerD / 2),
    new THREE.Vector3(outerCenterX + outerW / 2, 0.009, outerCenterZ + outerD / 2),
    new THREE.Vector3(outerCenterX - outerW / 2, 0.009, outerCenterZ + outerD / 2),
  ];
  const outerLoop = new THREE.LineLoop(
    new THREE.BufferGeometry().setFromPoints(outerFramePts),
    new THREE.LineBasicMaterial({ color: 0x94a3b8, transparent: true, opacity: 0.5 }),
  );
  perimeterGroup.add(outerLoop);

  // Subtle robot swing-zone safety ring around pedestal
  const robotZoneRing = new THREE.Mesh(
    new THREE.RingGeometry(0.76, 0.81, 48),
    safetyAmberMat,
  );
  robotZoneRing.rotation.x = -Math.PI / 2;
  robotZoneRing.position.set(0.48, 0.01, 0);
  perimeterGroup.add(robotZoneRing);

  // Low-profile industrial corner safety bollards
  const bollardBodyGeo = new THREE.CylinderGeometry(0.042, 0.052, 0.34, 14);
  const bollardCapGeo = new THREE.CylinderGeometry(0.044, 0.044, 0.06, 14);
  const bollardRingGeo = new THREE.RingGeometry(0.06, 0.095, 16);
  for (const [bx, bz] of [
    [minX, minZ],
    [maxX, minZ],
    [maxX, maxZ],
    [minX, maxZ],
  ] as Array<[number, number]>) {
    const post = new THREE.Mesh(bollardBodyGeo, brushedAlum);
    post.position.set(bx, 0.17, bz);
    post.castShadow = true;
    perimeterGroup.add(post);

    const cap = new THREE.Mesh(bollardCapGeo, amberJoint);
    cap.position.set(bx, 0.35, bz);
    perimeterGroup.add(cap);

    const baseRing = new THREE.Mesh(bollardRingGeo, safetySlateMat);
    baseRing.rotation.x = -Math.PI / 2;
    baseRing.position.set(bx, 0.009, bz);
    perimeterGroup.add(baseRing);
  }
  group.add(perimeterGroup);

  // Edge Motion Controller Cabinet (Raspberry Pi / 1 kHz Real-Time Controller) beside Robot Pedestal
  const controllerGroup = new THREE.Group();
  controllerGroup.position.set(1.06, 0, -1.16);
  controllerGroup.rotation.y = -0.24;

  const cabinetPlinth = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.12, 0.48), beltMat);
  cabinetPlinth.position.y = 0.06;
  cabinetPlinth.castShadow = true;
  cabinetPlinth.receiveShadow = true;
  controllerGroup.add(cabinetPlinth);

  const cabinetBody = new THREE.Mesh(new THREE.BoxGeometry(0.62, 1.04, 0.44), matteWhite);
  cabinetBody.position.y = 0.64;
  cabinetBody.castShadow = true;
  cabinetBody.receiveShadow = true;
  controllerGroup.add(cabinetBody);

  const cabinetTrim = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.07, 0.46), taikishaBlue);
  cabinetTrim.position.y = 1.18;
  controllerGroup.add(cabinetTrim);

  // Recessed Dark Window showing Real-Time Edge Controller PCB (Raspberry Pi + Heatsink)
  const windowBackMat = new THREE.MeshStandardMaterial({
    color: 0x0f172a,
    roughness: 0.3,
    metalness: 0.35,
  });
  const windowFrame = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.44, 0.04), windowBackMat);
  windowFrame.position.set(0, 0.82, 0.21);
  controllerGroup.add(windowFrame);

  const edgePcbMat = new THREE.MeshStandardMaterial({
    color: 0x0f766e,
    roughness: 0.45,
    metalness: 0.18,
  });
  const edgePcb = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.24, 0.03), edgePcbMat);
  edgePcb.position.set(0, 0.82, 0.228);
  controllerGroup.add(edgePcb);

  // Metallic Heatsink Fins on the Edge Controller PCB
  for (let f = -2; f <= 2; f += 1) {
    const fin = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.13, 0.03), brushedAlum);
    fin.position.set(f * 0.034 - 0.04, 0.83, 0.245);
    controllerGroup.add(fin);
  }

  // Pulsing Status LEDs on Cabinet Front Panel (PWR Green, 1 kHz Cyan, SYNC Amber)
  const ledSpecs: Array<{ x: number; color: number; emissive: number }> = [
    { x: -0.14, color: 0x22c55e, emissive: 0x16a34a },
    { x: -0.02, color: 0x38bdf8, emissive: 0x0284c7 },
    { x: 0.10, color: 0xf59e0b, emissive: 0xd97706 },
  ];
  for (const spec of ledSpecs) {
    const led = new THREE.Mesh(
      new THREE.SphereGeometry(0.026, 12, 12),
      new THREE.MeshStandardMaterial({
        color: spec.color,
        emissive: spec.emissive,
        emissiveIntensity: 1.5,
        roughness: 0.2,
      }),
    );
    led.position.set(spec.x, 0.48, 0.23);
    controllerGroup.add(led);
    edgeStatusLeds.push(led);
  }

  // Cabinet Ventilation Louvers & Top Stack Beacon
  for (let v = 0; v < 3; v += 1) {
    const vent = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.018, 0.02), slatMat);
    vent.position.set(0, 0.24 + v * 0.05, 0.225);
    controllerGroup.add(vent);
  }
  const stackPost = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.12, 12), brushedAlum);
  stackPost.position.set(0.18, 1.27, 0);
  controllerGroup.add(stackPost);
  const stackBeacon = new THREE.Mesh(
    new THREE.CylinderGeometry(0.042, 0.042, 0.09, 14),
    new THREE.MeshStandardMaterial({
      color: 0x38bdf8,
      emissive: 0x0284c7,
      emissiveIntensity: 1.4,
      roughness: 0.2,
    }),
  );
  stackBeacon.position.set(0.18, 1.36, 0);
  controllerGroup.add(stackBeacon);
  edgeStatusLeds.push(stackBeacon);

  group.add(controllerGroup);

  // Glowing Real-Time Control Cable (Edge Controller Cabinet -> Robot Pedestal Base)
  edgeCableCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0.86, 0.26, -1.04),
    new THREE.Vector3(0.76, 0.07, -0.78),
    new THREE.Vector3(0.64, 0.05, -0.52),
    new THREE.Vector3(0.54, 0.14, -0.34),
  ]);
  const cableMat = new THREE.MeshStandardMaterial({
    color: 0x0284c7,
    emissive: 0x0ea5e9,
    emissiveIntensity: 0.9,
    roughness: 0.3,
    metalness: 0.2,
  });
  const edgeCableTube = new THREE.Mesh(
    new THREE.TubeGeometry(edgeCableCurve, 32, 0.024, 10, false),
    cableMat,
  );
  group.add(edgeCableTube);

  for (let i = 0; i < 2; i += 1) {
    const pulse = new THREE.Mesh(
      new THREE.SphereGeometry(0.048, 12, 12),
      new THREE.MeshBasicMaterial({ color: 0x7dd3fc }),
    );
    pulse.position.copy(edgeCableCurve.getPoint(i * 0.5));
    group.add(pulse);
    edgeCablePulses.push(pulse);
  }

  // Secondary Optical Data Link (i-Vision Gantry -> Edge Controller Cabinet)
  visionFiberCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-1.65, 0.45, -0.68),
    new THREE.Vector3(-1.12, 0.05, -1.08),
    new THREE.Vector3(-0.08, 0.05, -1.24),
    new THREE.Vector3(0.78, 0.24, -1.16),
  ]);
  const fiberTube = new THREE.Mesh(
    new THREE.TubeGeometry(visionFiberCurve, 36, 0.015, 8, false),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.65 }),
  );
  group.add(fiberTube);
  visionFiberPulse = new THREE.Mesh(
    new THREE.SphereGeometry(0.036, 10, 10),
    new THREE.MeshBasicMaterial({ color: 0x0ea5e9 }),
  );
  visionFiberPulse.position.copy(visionFiberCurve.getPoint(0));
  group.add(visionFiberPulse);

  // Structured 2×3 Outfeed Pallet Station (Right) with Bay Grid & Stacked Finished Units
  const palletBase = new THREE.Mesh(new THREE.BoxGeometry(1.48, 0.48, 1.48), matteWhite);
  palletBase.position.set(2.28, 0.24, 0);
  palletBase.castShadow = true;
  palletBase.receiveShadow = true;
  group.add(palletBase);

  const palletTop = new THREE.Mesh(new THREE.BoxGeometry(1.38, 0.06, 1.38), brushedAlum);
  palletTop.position.set(2.28, 0.51, 0);
  palletTop.receiveShadow = true;
  group.add(palletTop);

  // Crisp 2 columns (X) × 3 rows (Z) pallet slot frames
  const slotCols = [2.02, 2.54];
  const slotRows = [-0.42, 0, 0.42];
  const slotFrameGeo = new THREE.EdgesGeometry(new THREE.BoxGeometry(0.42, 0.018, 0.36));
  const slotFrameMat = new THREE.LineBasicMaterial({ color: 0x2678c5, transparent: true, opacity: 0.62 });
  for (const sx of slotCols) {
    for (const sz of slotRows) {
      const slotBorder = new THREE.LineSegments(slotFrameGeo, slotFrameMat);
      slotBorder.position.set(sx, 0.55, sz);
      group.add(slotBorder);
    }
  }

  // Pre-stacked finished industrial units across 5 of the 6 grid slots (leaving 2.02, 0 as live active target)
  const stackedBodyMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.38, metalness: 0.36 });
  const stackedTrimMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.34, metalness: 0.45 });
  const preStackedLayout: Array<[number, number, number]> = [
    [2.54, -0.42, 2],
    [2.54, 0, 2],
    [2.54, 0.42, 1],
    [2.02, -0.42, 2],
    [2.02, 0.42, 1],
  ];
  for (const [px, pz, tiers] of preStackedLayout) {
    for (let t = 0; t < tiers; t += 1) {
      const unit = createWorkpieceAssembly(stackedBodyMat, stackedTrimMat, amberJoint);
      unit.position.set(px, 0.66 + t * 0.255, pz);
      group.add(unit);
    }
  }

  palletTargetRing = new THREE.Mesh(
    new THREE.RingGeometry(0.18, 0.23, 32),
    new THREE.MeshBasicMaterial({ color: 0x10b981, side: THREE.DoubleSide, transparent: true, opacity: 0.9 }),
  );
  palletTargetRing.rotation.x = -Math.PI / 2;
  palletTargetRing.position.set(2.02, 0.555, 0);
  group.add(palletTargetRing);

  // Multi-Part Conveyor Queue (Active Tracked Part + 2 Evenly Spaced Incoming Parts)
  const activeTrimMat = new THREE.MeshStandardMaterial({ color: 0x0ea5e9, roughness: 0.28, metalness: 0.3 });
  beltWorkpiece = createWorkpieceAssembly(taikishaBlue, activeTrimMat, amberJoint);
  beltWorkpiece.position.set(-2.18, 0.85, 0);
  group.add(beltWorkpiece);

  queuedWorkpieceA = createWorkpieceAssembly(taikishaBlue, activeTrimMat, amberJoint);
  queuedWorkpieceA.position.set(-3.12, 0.85, 0);
  group.add(queuedWorkpieceA);

  queuedWorkpieceB = createWorkpieceAssembly(taikishaBlue, activeTrimMat, amberJoint);
  queuedWorkpieceB.position.set(-3.46, 0.85, 0);
  queuedWorkpieceB.visible = false;
  group.add(queuedWorkpieceB);

  // Live Glowing 6D Pose-Axis Gizmo (X/Y/Z + Cyan Bounding Lock) snapping onto parts under i-Vision camera
  const gizmoBuilt = createPoseGizmo6D();
  poseGizmoGroup = gizmoBuilt.group;
  poseYawRing = gizmoBuilt.yawRing;
  poseGizmoGroup.position.copy(beltWorkpiece.position);
  group.add(poseGizmoGroup);

  placedWorkpiece = createWorkpieceAssembly(taikishaBlue, activeTrimMat, amberJoint);
  placedWorkpiece.position.set(2.02, 0.66, 0);
  placedWorkpiece.visible = false;
  group.add(placedWorkpiece);

  // Center 6-Axis Articulated Robotic Arm Pedestal
  const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.46, 0.78, 28), matteWhite);
  pedestal.position.set(0.48, 0.39, 0);
  pedestal.castShadow = true;
  pedestal.receiveShadow = true;
  group.add(pedestal);

  armBaseYaw = new THREE.Group();
  armBaseYaw.position.set(0.48, 0.8, 0);

  const turret = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.32, 0.32, 24), taikishaBlue);
  turret.position.set(0, 0.16, 0);
  armBaseYaw.add(turret);

  armShoulderPivot = new THREE.Group();
  armShoulderPivot.position.set(0, 0.32, 0);

  const shoulderHub = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.34, 20), amberJoint);
  shoulderHub.rotation.x = Math.PI / 2;
  armShoulderPivot.add(shoulderHub);

  const upperArm = new THREE.Mesh(new THREE.BoxGeometry(0.18, 1.35, 0.18), brushedAlum);
  upperArm.position.set(0, 0.68, 0);
  upperArm.castShadow = true;
  armShoulderPivot.add(upperArm);

  armElbowPivot = new THREE.Group();
  armElbowPivot.position.set(0, 1.32, 0);

  const elbowHub = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.28, 20), amberJoint);
  elbowHub.rotation.x = Math.PI / 2;
  armElbowPivot.add(elbowHub);

  const forearm = new THREE.Mesh(new THREE.BoxGeometry(0.14, 1.24, 0.14), brushedAlum);
  forearm.position.set(0, 0.62, 0);
  forearm.castShadow = true;
  armElbowPivot.add(forearm);

  // Parallel Gripper Head at Forearm Tip
  const wrist = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.14, 0.22), taikishaBlue);
  wrist.position.set(0, 1.26, 0);
  armElbowPivot.add(wrist);

  const fingerGeo = new THREE.BoxGeometry(0.05, 0.22, 0.12);
  armGripperLeft = new THREE.Mesh(fingerGeo, amberJoint);
  armGripperLeft.position.set(-0.1, 1.42, 0);
  armElbowPivot.add(armGripperLeft);

  armGripperRight = new THREE.Mesh(fingerGeo, amberJoint);
  armGripperRight.position.set(0.1, 1.42, 0);
  armElbowPivot.add(armGripperRight);

  carriedWorkpiece = createWorkpieceAssembly(taikishaBlue, activeTrimMat, amberJoint);
  carriedWorkpiece.position.set(0, 1.54, 0);
  carriedWorkpiece.visible = false;
  armElbowPivot.add(carriedWorkpiece);

  armShoulderPivot.add(armElbowPivot);
  armBaseYaw.add(armShoulderPivot);
  group.add(armBaseYaw);

  return group;
}

function updateActiveSceneVisibility(): void {
  if (rigGroup) rigGroup.visible = activeTab.value === 'rig';
  if (conveyorGroup) conveyorGroup.visible = activeTab.value === 'conveyor';
}

watch(activeTab, () => {
  updateActiveSceneVisibility();
});

function computeResponsiveCamZ(w: number, h: number): number {
  const aspect = Math.max(0.62, w / Math.max(1, h));
  const baseZ = w < 640 ? 9.2 : 8.2;
  if (aspect < 1.3) return baseZ / Math.max(0.68, aspect / 1.3);
  if (aspect > 2.1) return baseZ * 0.92;
  return baseZ;
}

function computeResponsiveFov(w: number, h: number): number {
  const aspect = w / Math.max(1, h);
  if (aspect < 0.85) return 44;
  if (aspect < 1.15) return 40;
  if (aspect > 2.05) return 33;
  return 36;
}

function syncOrbitTouchPolicy(): void {
  isTouchDevice.value = isPrimaryTouchDeviceNow();
  if (!controls) return;
  const allowRotate = !isTouchDevice.value || is3DInteractEnabled.value;
  controls.enableRotate = allowRotate;
}

function toggle3DInteract(): void {
  is3DInteractEnabled.value = !is3DInteractEnabled.value;
  syncOrbitTouchPolicy();
}

function cycleCameraAngle(delta: -1 | 1): void {
  activeAngleIdx.value =
    (activeAngleIdx.value + delta + CAMERA_PRESETS.length) % CAMERA_PRESETS.length;
  const preset = CAMERA_PRESETS[activeAngleIdx.value];
  const baseZ = computeResponsiveCamZ(lastContainerW, lastContainerH);
  userManualOrbit = true;
  desiredCamPos = new THREE.Vector3(preset.x, preset.y, baseZ * preset.zMult);
}

function unmountThreeScene(): void {
  sceneDisposed = true;
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  resizeObserver?.disconnect();
  resizeObserver = null;
  controls?.dispose();
  controls = null;
  envRenderTarget?.dispose();
  envRenderTarget = null;
  pmremGenerator?.dispose();
  pmremGenerator = null;
  if (scene) disposeTree(scene);
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  renderer = null;
  scene = null;
  camera = null;
  rigGroup = null;
  rigCartGroup = null;
  rigPendulumPivot = null;
  rpiLedMesh = null;
  conveyorGroup = null;
  beltWorkpiece = null;
  queuedWorkpieceA = null;
  queuedWorkpieceB = null;
  poseGizmoGroup = null;
  poseYawRing = null;
  visionBeamMesh = null;
  trajectoryCurve = null;
  trajectoryPulseOrb = null;
  trajectoryArcMat = null;
  edgeCableCurve = null;
  visionFiberCurve = null;
  visionFiberPulse = null;
  palletTargetRing = null;
  placedWorkpiece = null;
  armBaseYaw = null;
  armShoulderPivot = null;
  armElbowPivot = null;
  armGripperLeft = null;
  armGripperRight = null;
  carriedWorkpiece = null;
  beltSlats.length = 0;
  beltRollers.length = 0;
  edgeCablePulses.length = 0;
  edgeStatusLeds.length = 0;
}

function initThreeScene(): void {
  if (componentUnmounted || renderer) return;
  const mount = canvasMountRef.value;
  if (!mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    sceneDisposed = false;
    const width = Math.max(1, mount.clientWidth || 640);
    const height = Math.max(1, mount.clientHeight || 340);
    lastContainerW = width;
    lastContainerH = height;

    scene = new THREE.Scene();
    // Crisp MNC Cool-Ice Studio backdrop (#F4F7FB) — zero foreground fog haze
    const bgColor = 0xf4f7fb;
    scene.background = new THREE.Color(bgColor);
    scene.fog = null;

    camera = new THREE.PerspectiveCamera(computeResponsiveFov(width, height), width / height, 0.1, 60);
    const preset = CAMERA_PRESETS[activeAngleIdx.value];
    camera.position.set(
      preset.x,
      preset.y,
      computeResponsiveCamZ(width, height) * preset.zMult,
    );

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
    renderer.toneMappingExposure = 1.1;

    pmremGenerator = new THREE.PMREMGenerator(renderer);
    envRenderTarget = pmremGenerator.fromScene(new RoomEnvironment(), 0.04);
    scene.environment = envRenderTarget.texture;

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    // Bright Clean Studio Lighting
    scene.add(new THREE.HemisphereLight(0xffffff, 0xcbd5e1, 1.3));
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.35);
    keyLight.position.set(4.5, 7.5, 5.5);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.left = -6;
    keyLight.shadow.camera.right = 6;
    keyLight.shadow.camera.top = 5;
    keyLight.shadow.camera.bottom = -5;
    keyLight.shadow.bias = -0.0005;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xe0f2fe, 0.65);
    fillLight.position.set(-5, 4, -4);
    scene.add(fillLight);

    // Clean Neutral Apple Studio Floor & Architectural Grid
    const floorMat = new THREE.MeshStandardMaterial({
      color: 0xf4f7fb,
      roughness: 0.92,
      metalness: 0.02,
    });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(24, 24), floorMat);
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    const grid = new THREE.GridHelper(16, 32, 0xcbd5e1, 0xe2e8f0);
    grid.position.y = 0.004;
    scene.add(grid);

    rigGroup = buildSelfBalancingRig3D();
    conveyorGroup = buildConveyorRobotics3D();
    scene.add(rigGroup);
    scene.add(conveyorGroup);
    updateActiveSceneVisibility();

    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.enableZoom = false;
    controls.enablePan = false;
    controls.maxPolarAngle = Math.PI * 0.48;
    controls.minPolarAngle = Math.PI * 0.18;
    controls.target.set(-0.18, 1.05, -0.05);
    syncOrbitTouchPolicy();
    controls.update();

    controls.addEventListener('start', () => {
      userManualOrbit = true;
      desiredCamPos = null;
    });

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !camera || !renderer || !scene || sceneDisposed) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      lastContainerW = w;
      lastContainerH = h;
      syncOrbitTouchPolicy();
      camera.fov = computeResponsiveFov(w, h);
      camera.aspect = w / h;
      if (!userManualOrbit) {
        camera.position.z = computeResponsiveCamZ(w, h);
      }
      camera.updateProjectionMatrix();
      renderer.setPixelRatio(getRecommendedPixelRatio());
      renderer.setSize(w, h, false);
      renderer.render(scene, camera);
    });
    resizeObserver.observe(mount);

    const reduced = prefersReducedMotionNow();
    let lastTs = performance.now();

    const animate = (now: number) => {
      if (sceneDisposed) return;
      rafId = window.requestAnimationFrame(animate);
      if (!isVisible || !renderer || !scene || !camera || !controls) return;

      const rawDt = Math.min(0.05, Math.max(0.004, (now - lastTs) / 1000));
      lastTs = now;

      if (!reduced) {
        // 1. Update Inverted Pendulum PID Control Physics
        autoPulseTimer -= rawDt;
        if (autoPulseTimer <= 0 && activeTab.value === 'rig') {
          const dir = impulseDir.value;
          impulseDir.value = dir === 1 ? -1 : 1;
          thetaDot.value += dir * 1.45;
          autoPulseTimer = 5.4;
        }

        const subSteps = 4;
        const h = rawDt / subSteps;
        for (let s = 0; s < subSteps; s += 1) {
          const u =
            -26.0 * theta.value -
            7.2 * thetaDot.value -
            1.7 * cartX.value -
            2.1 * cartVel.value;
          const clampedU = Math.max(-24, Math.min(24, u));
          const thetaAcc = 12.5 * Math.sin(theta.value) + clampedU * 0.92 - thetaDot.value * 0.45;
          const cartAcc = -clampedU * 0.12 - cartX.value * 1.15 - cartVel.value * 1.55;

          thetaDot.value += thetaAcc * h;
          theta.value += thetaDot.value * h;
          cartVel.value += cartAcc * h;
          cartX.value += cartVel.value * h;

          if (cartX.value > 0.95) {
            cartX.value = 0.95;
            cartVel.value *= -0.35;
          } else if (cartX.value < -0.95) {
            cartX.value = -0.95;
            cartVel.value *= -0.35;
          }
          if (theta.value > 0.56) {
            theta.value = 0.56;
            thetaDot.value *= -0.25;
          } else if (theta.value < -0.56) {
            theta.value = -0.56;
            thetaDot.value *= -0.25;
          }
        }

        sampleAccum += rawDt;
        if (sampleAccum >= 0.055) {
          sampleAccum = 0;
          tiltHistory.value = [...tiltHistory.value.slice(1), (theta.value * 180) / Math.PI];
        }

        if (rigCartGroup && rigPendulumPivot) {
          rigCartGroup.position.x = cartX.value * 2.15;
          rigPendulumPivot.rotation.z = -theta.value;
        }
        if (rpiLedMesh) {
          const mat = rpiLedMesh.material as THREE.MeshStandardMaterial;
          mat.emissiveIntensity = 0.8 + Math.abs(Math.sin(now * 0.008)) * 1.1;
        }

        // 2. Update Conveyor Robotics 3D Cell
        const nextPhase = cyclePhase.value + rawDt * 0.24;
        if (nextPhase >= 1) {
          cyclePhase.value = nextPhase - Math.floor(nextPhase);
          cycleCounted = false;
        } else {
          cyclePhase.value = nextPhase;
        }

        const p = cyclePhase.value;
        // Move slats & rotate cylindrical end rollers continuously along belt
        for (const slat of beltSlats) {
          slat.position.x += rawDt * 0.9;
          if (slat.position.x > -0.05) {
            slat.position.x -= 3.52;
          }
        }
        for (const roller of beltRollers) {
          roller.rotation.z -= (rawDt * 0.9) / 0.145;
        }

        // Seamless Multi-Part Queue feeding smoothly along the conveyor
        if (queuedWorkpieceA) {
          queuedWorkpieceA.visible = true;
          queuedWorkpieceA.position.x = lerp(-3.12, -2.18, p);
          queuedWorkpieceA.scale.setScalar(1);
        }
        if (queuedWorkpieceB) {
          if (p >= 0.22) {
            const qb = smoothstep(0.22, 1.0, p);
            queuedWorkpieceB.visible = true;
            queuedWorkpieceB.position.x = lerp(-3.46, -3.12, qb);
            const enterScale = smoothstep(0.22, 0.36, p);
            queuedWorkpieceB.scale.setScalar(0.05 + enterScale * 0.95);
          } else {
            queuedWorkpieceB.visible = false;
          }
        }

        // Pulse Edge Motion Controller LEDs & Real-Time Control Cable Packets
        edgeStatusLeds.forEach((led, idx) => {
          const mat = led.material as THREE.MeshStandardMaterial;
          mat.emissiveIntensity = 0.75 + Math.abs(Math.sin(now * 0.0065 + idx * 1.4)) * 1.35;
        });
        if (edgeCableCurve) {
          edgeCablePulses.forEach((orb, idx) => {
            const u = ((now * 0.00085) + idx * 0.5) % 1;
            orb.position.copy(edgeCableCurve!.getPoint(u));
          });
        }
        if (visionFiberCurve && visionFiberPulse) {
          const fu = (now * 0.00072) % 1;
          visionFiberPulse.position.copy(visionFiberCurve.getPoint(fu));
        }

        // Animate workpiece, glowing 6D pose-axis gizmo, trajectory arc & robotic arm across 4 clear stages:
        // 0: 1. Vision Pose Lock (0.00..0.22)
        // 1: 2. Conveyor Sync    (0.22..0.42)
        // 2: 3. Precision Pick   (0.42..0.74)
        // 3: 4. Pallet Place     (0.74..1.00)
        let yaw = 0;
        let shoulderZ = 0.25;
        let elbowZ = 1.45;
        let gripGap = 0.14;
        let carrying = false;
        let showPlaced = false;
        let trajU = 0;

        if (p < 0.22) {
          const u = smoothstep(0, 0.22, p);
          activeStageIndex.value = 0;
          activePhaseLabel.value = '1. Vision Pose Lock';
          if (beltWorkpiece && poseGizmoGroup) {
            beltWorkpiece.visible = true;
            beltWorkpiece.position.x = lerp(-2.18, -1.65, u);
            poseGizmoGroup.visible = true;
            poseGizmoGroup.position.copy(beltWorkpiece.position);
            const snapScale = 0.72 + smoothstep(0, 0.28, u) * 0.28;
            poseGizmoGroup.scale.setScalar(snapScale);
          }
          yaw = 0;
          shoulderZ = lerp(0.18, 0.42, u);
          elbowZ = lerp(1.35, 1.56, u);
          gripGap = 0.15;
          trajU = 0;
        } else if (p < 0.42) {
          const u = smoothstep(0.22, 0.42, p);
          activeStageIndex.value = 1;
          activePhaseLabel.value = '2. Conveyor Sync';
          if (beltWorkpiece && poseGizmoGroup) {
            beltWorkpiece.visible = true;
            beltWorkpiece.position.x = lerp(-1.65, -1.05, u);
            poseGizmoGroup.visible = true;
            poseGizmoGroup.position.copy(beltWorkpiece.position);
            poseGizmoGroup.scale.setScalar(1);
          }
          yaw = 0;
          shoulderZ = lerp(0.42, 0.78, u);
          elbowZ = lerp(1.56, 1.88, u);
          gripGap = lerp(0.15, 0.09, smoothstep(0.65, 1.0, u));
          trajU = u * 0.08;
        } else if (p < 0.74) {
          const u = smoothstep(0.42, 0.74, p);
          activeStageIndex.value = 2;
          activePhaseLabel.value = '3. Precision Pick';
          carrying = true;
          if (beltWorkpiece) beltWorkpiece.visible = false;
          if (poseGizmoGroup) poseGizmoGroup.visible = false;
          const liftArc = Math.sin(u * Math.PI) * 0.4;
          yaw = lerp(0, Math.PI, u);
          shoulderZ = lerp(0.78, 0.64, u) - liftArc;
          elbowZ = lerp(1.88, 1.75, u) - liftArc * 0.3;
          gripGap = 0.09;
          trajU = lerp(0.08, 0.96, u);
        } else if (p < 0.88) {
          const u = smoothstep(0.74, 0.88, p);
          activeStageIndex.value = 3;
          activePhaseLabel.value = '4. Pallet Place';
          carrying = u < 0.45;
          showPlaced = u >= 0.45;
          if (showPlaced && !cycleCounted) {
            cycleCounted = true;
            pickedCount.value += 1;
          }
          if (poseGizmoGroup) poseGizmoGroup.visible = false;
          yaw = Math.PI;
          shoulderZ = lerp(0.64, 0.78, u);
          elbowZ = lerp(1.75, 1.86, u);
          gripGap = lerp(0.09, 0.15, u);
          trajU = 1;
        } else {
          const u = smoothstep(0.88, 1, p);
          activeStageIndex.value = 3;
          activePhaseLabel.value = '4. Pallet Place';
          showPlaced = true;
          // Pre-acquire glowing 6D pose gizmo onto incoming part A as it enters the vision gantry zone
          if (poseGizmoGroup && queuedWorkpieceA) {
            poseGizmoGroup.visible = true;
            poseGizmoGroup.position.copy(queuedWorkpieceA.position);
            poseGizmoGroup.scale.setScalar(0.55 + u * 0.2);
          }
          yaw = lerp(Math.PI, 0, u);
          shoulderZ = lerp(0.78, 0.18, u);
          elbowZ = lerp(1.86, 1.35, u);
          gripGap = 0.15;
          trajU = 1 - u;
        }

        if (poseYawRing && poseGizmoGroup?.visible) {
          poseYawRing.rotation.z = now * 0.0022;
        }

        if (trajectoryCurve && trajectoryPulseOrb && trajectoryArcMat) {
          trajectoryPulseOrb.position.copy(trajectoryCurve.getPoint(Math.max(0, Math.min(1, trajU))));
          trajectoryArcMat.opacity = activeStageIndex.value === 2 ? 0.95 : 0.42;
        }
        if (visionBeamMesh) {
          (visionBeamMesh.material as THREE.MeshBasicMaterial).opacity =
            activeStageIndex.value <= 1 ? 0.2 : 0.07;
        }
        if (palletTargetRing) {
          const pulse = 1 + Math.sin(now * 0.006) * 0.08;
          palletTargetRing.scale.setScalar(activeStageIndex.value === 3 ? pulse * 1.08 : 1);
        }

        if (armBaseYaw && armShoulderPivot && armElbowPivot) {
          armBaseYaw.rotation.y = yaw;
          armShoulderPivot.rotation.z = shoulderZ;
          armElbowPivot.rotation.z = elbowZ;
        }
        if (armGripperLeft && armGripperRight) {
          armGripperLeft.position.x = -gripGap;
          armGripperRight.position.x = gripGap;
        }
        if (carriedWorkpiece) carriedWorkpiece.visible = carrying;
        if (placedWorkpiece) placedWorkpiece.visible = showPlaced;

        // Smoothly glide to Prev/Next preset angle OR subtle scroll-linked camera glide
        if (desiredCamPos) {
          camera.position.lerp(desiredCamPos, 0.09);
          if (camera.position.distanceTo(desiredCamPos) < 0.04) {
            camera.position.copy(desiredCamPos);
            desiredCamPos = null;
          }
        } else if (!userManualOrbit) {
          const desiredX = (props.scrollProgress - 0.5) * 2.2 + Math.sin(now * 0.00035) * 0.35;
          camera.position.x += (desiredX - camera.position.x) * 0.05;
        }
      }

      controls.update();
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

  if (wrapperRef.value && typeof IntersectionObserver !== 'undefined') {
    intersectionObserver = new IntersectionObserver(
      (entries) => {
        const nearViewport = entries[0]?.isIntersecting ?? true;
        isVisible = nearViewport;
        if (nearViewport) {
          if (!renderer) initThreeScene();
        } else if (renderer) {
          unmountThreeScene();
        }
      },
      { rootMargin: '400px 0px', threshold: 0.01 },
    );
    intersectionObserver.observe(wrapperRef.value);

    const rect = wrapperRef.value.getBoundingClientRect();
    const vh = window.innerHeight || 900;
    if (rect.bottom >= -400 && rect.top <= vh + 400) {
      isVisible = true;
      initThreeScene();
    }
  } else {
    isVisible = true;
    initThreeScene();
  }
});

onUnmounted(() => {
  componentUnmounted = true;
  intersectionObserver?.disconnect();
  intersectionObserver = null;
  unmountThreeScene();
});

function setTab(tab: 'rig' | 'conveyor'): void {
  activeTab.value = tab;
}

defineExpose({ setTab });
</script>

<template>
  <div ref="wrapperRef" class="w-full bg-white text-[#0F172A] overflow-hidden">
    <!-- Desktop-Only MNC Studio Header Bar (On < 1024px, tabs dock cleanly below the 3D viewport) -->
    <div class="hidden lg:flex px-5 py-3.5 bg-white border-b border-[#E2E8F0] flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <span class="w-2.5 h-2.5 rounded-full bg-[#0284C7]" aria-hidden="true" />
        <span class="font-sans text-[13px] font-medium uppercase tracking-[0.1em] text-[#0F172A]">
          Physical AI · Embodied Control Studio
        </span>
      </div>

      <div
        class="inline-flex rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] p-0.5 text-xs sm:text-sm font-semibold gap-0.5"
        role="tablist"
        aria-label="Physical AI 3D prototype scenes"
      >
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'conveyor'"
          class="min-h-[36px] px-3 sm:px-3.5 rounded-lg transition-all"
          :class="
            activeTab === 'conveyor'
              ? 'bg-white text-[#0F172A] shadow-xs'
              : 'text-[#475569] hover:text-[#0F172A]'
          "
          @click="activeTab = 'conveyor'"
        >
          01 · Conveyor Robotics
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'rig'"
          class="min-h-[36px] px-3 sm:px-3.5 rounded-lg transition-all"
          :class="
            activeTab === 'rig'
              ? 'bg-white text-[#0F172A] shadow-xs'
              : 'text-[#475569] hover:text-[#0F172A]'
          "
          @click="activeTab = 'rig'"
        >
          02 · Inverted Pendulum
        </button>
      </div>
    </div>

    <!-- Crisp Cool-Ice #F4F7FB Studio 3D Viewport (Responsive svh/clamp across Phones, Landscape, Tablets, Laptops & 4K LEDs) -->
    <div
      class="relative w-full bg-[#F4F7FB] border-b border-[#E2E8F0]"
      :class="
        compactLandscape
          ? 'h-[clamp(164px,44svh,240px)]'
          : wide
            ? 'h-[clamp(220px,36svh,380px)] lg:h-[clamp(310px,46svh,460px)] max-h-[60svh]'
            : 'h-[clamp(220px,36svh,360px)] lg:h-[clamp(300px,44svh,430px)] max-h-[58svh]'
      "
    >
      <div
        v-if="webglSupported"
        ref="canvasMountRef"
        class="w-full h-full"
        :class="
          isTouchDevice
            ? is3DInteractEnabled
              ? 'touch-none cursor-grab active:cursor-grabbing'
              : 'touch-pan-y cursor-default'
            : 'touch-pan-y cursor-grab active:cursor-grabbing'
        "
        role="img"
        :aria-label="
          activeTab === 'rig'
            ? 'Interactive 3D self-balancing inverted pendulum prototype running Python PID control on Raspberry Pi'
            : 'Interactive 3D vision-guided robotic arm picking and placing parts on a moving conveyor'
        "
      />

      <!-- Universal Touch-Safe Camera Controls: Prev / Next Angle + Touch "Interact 3D" Toggle -->
      <div
        v-if="webglSupported"
        class="absolute top-2.5 right-2.5 z-20 flex items-center gap-1.5"
      >
        <button
          v-if="isTouchDevice"
          type="button"
          class="min-h-[36px] px-2.5 rounded-lg border text-[11px] font-semibold shadow-xs transition-colors backdrop-blur-xs"
          :class="
            is3DInteractEnabled
              ? 'bg-[#2678C5] border-[#2678C5] text-white'
              : 'bg-white/92 border-slate-200 text-[#0F172A]'
          "
          :aria-pressed="is3DInteractEnabled"
          @click="toggle3DInteract"
        >
          {{ is3DInteractEnabled ? 'Done 3D' : 'Interact 3D' }}
        </button>
        <div class="inline-flex items-center rounded-lg border border-slate-200 bg-white/92 backdrop-blur-xs shadow-xs overflow-hidden">
          <button
            type="button"
            class="min-h-[36px] min-w-[34px] px-2 text-xs font-bold text-[#334155] hover:bg-slate-100 hover:text-[#0F172A] transition-colors"
            aria-label="Previous 3D camera angle"
            title="Previous View"
            @click="cycleCameraAngle(-1)"
          >
            ‹
          </button>
          <span class="hidden sm:inline px-1.5 text-[10px] font-semibold uppercase tracking-wider text-[#64748B]">
            {{ CAMERA_PRESETS[activeAngleIdx].label }}
          </span>
          <button
            type="button"
            class="min-h-[36px] min-w-[34px] px-2 text-xs font-bold text-[#334155] hover:bg-slate-100 hover:text-[#0F172A] transition-colors border-l border-slate-200/80"
            aria-label="Next 3D camera angle"
            title="Next View"
            @click="cycleCameraAngle(1)"
          >
            ›
          </button>
        </div>
      </div>

      <!-- Clean Neutral SVG Schematic Fallback if WebGL unavailable -->
      <div v-else class="w-full h-full flex items-center justify-center p-6">
        <svg viewBox="0 0 480 220" class="w-full max-w-md h-auto" fill="none">
          <rect x="40" y="168" width="400" height="12" rx="4" fill="#D4D4D8" />
          <rect x="200" y="136" width="80" height="32" rx="6" fill="#2678C5" />
          <line x1="240" y1="136" x2="240" y2="46" stroke="#0F172A" stroke-width="6" stroke-linecap="round" />
          <circle cx="240" cy="46" r="14" fill="#2678C5" />
        </svg>
      </div>

      <!-- Desktop-Only Studio Mode Badge (Never Overlays < 1024px Canvas) -->
      <div class="pointer-events-none hidden lg:inline-flex absolute top-3.5 left-3.5 z-10 items-center gap-2 rounded-xl bg-white/95 backdrop-blur-xs border border-slate-200 px-3.5 py-2 font-sans text-[13px] font-medium text-[#0F172A] shadow-xs">
        <span class="w-2 h-2 rounded-full bg-[#2678C5]" />
        <span>
          {{ activeTab === 'rig' ? 'Raspberry Pi · Python PID Loop' : 'i-Vision + 6-Axis Conveyor Sync' }}
        </span>
      </div>

      <!-- Desktop-Only Workcell Subsystem Callouts (Never Overlays < 1024px Canvas) -->
      <div
        v-if="activeTab === 'conveyor'"
        class="pointer-events-none hidden lg:flex absolute bottom-3 left-3.5 right-3.5 z-10 items-center justify-between gap-2"
      >
        <div
          class="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-semibold backdrop-blur-xs transition-colors"
          :class="
            activeStageIndex <= 1
              ? 'bg-[#EBF4FC]/95 border-[#0284C7] text-[#0369A1] shadow-xs'
              : 'bg-white/90 border-slate-200 text-[#475569]'
          "
        >
          <span class="w-1.5 h-1.5 rounded-full bg-[#0EA5E9]" />
          <span>i-Vision 6D Pose</span>
        </div>
        <div class="inline-flex items-center gap-1.5 rounded-lg border border-teal-200 bg-white/92 backdrop-blur-xs px-2.5 py-1 text-[11px] font-semibold text-[#0F766E] shadow-xs">
          <span class="w-1.5 h-1.5 rounded-full bg-[#10B981] animate-pulse" />
          <span>1 kHz Edge Control</span>
        </div>
        <div
          class="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-semibold backdrop-blur-xs transition-colors"
          :class="
            activeStageIndex >= 2
              ? 'bg-[#EBF4FC]/95 border-[#2678C5] text-[#1D4ED8] shadow-xs'
              : 'bg-white/90 border-slate-200 text-[#475569]'
          "
        >
          <span class="w-1.5 h-1.5 rounded-full bg-[#2678C5]" />
          <span>6-Axis Pick &amp; Place</span>
        </div>
      </div>
    </div>

    <!-- Mobile / Tablet (< 1024px) Scene Mode Switcher Cleanly Below the 3D Viewport -->
    <div class="lg:hidden px-4 pt-3.5 pb-1 bg-white">
      <div
        class="grid grid-cols-2 rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] p-1 text-xs font-semibold gap-1"
        role="tablist"
        aria-label="Physical AI 3D prototype scenes"
      >
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'conveyor'"
          class="min-h-[38px] px-2.5 rounded-lg transition-all"
          :class="
            activeTab === 'conveyor'
              ? 'bg-white text-[#0F172A] shadow-xs'
              : 'text-[#475569] hover:text-[#0F172A]'
          "
          @click="activeTab = 'conveyor'"
        >
          01 · Conveyor Robotics
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'rig'"
          class="min-h-[38px] px-2.5 rounded-lg transition-all"
          :class="
            activeTab === 'rig'
              ? 'bg-white text-[#0F172A] shadow-xs'
              : 'text-[#475569] hover:text-[#0F172A]'
          "
          @click="activeTab = 'rig'"
        >
          02 · Inverted Pendulum
        </button>
      </div>
    </div>

    <!-- Bottom Interactive Telemetry & Control Strip -->
    <div v-if="activeTab === 'rig'" class="p-4 sm:p-5 bg-white space-y-4">
      <div class="rounded-2xl border border-[#E2E8F0] bg-[#F4F7FB] px-4 py-3">
        <div class="flex items-center justify-between font-sans text-[13px] text-[#334155] mb-1.5">
          <span class="uppercase tracking-wider font-medium">Live Pendulum Tilt (deg)</span>
          <span class="text-[#2678C5] font-semibold tabular-nums">Setpoint 0.0°</span>
        </div>
        <svg viewBox="0 0 508 48" class="w-full h-11 overflow-visible" fill="none" aria-hidden="true">
          <line x1="14" y1="24" x2="494" y2="24" stroke="#D4D4D8" stroke-dasharray="4 4" stroke-width="1" />
          <polygon :points="sparklineArea" fill="#2678C5" opacity="0.1" />
          <polyline
            :points="sparklinePoints"
            stroke="#2678C5"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="grid grid-cols-3 gap-2.5 font-sans flex-1 min-w-[260px]">
          <div class="rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] px-3.5 py-2.5">
            <p class="text-[13px] uppercase text-[#475569]">Tilt Angle</p>
            <p class="mt-0.5 text-base font-bold text-[#0F172A] tabular-nums">
              {{ tiltDegrees >= 0 ? '+' : '' }}{{ tiltDegrees.toFixed(1) }}°
            </p>
          </div>
          <div class="rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] px-3.5 py-2.5">
            <p class="text-[13px] uppercase text-[#475569]">Controller</p>
            <p class="mt-0.5 text-sm font-bold text-[#2678C5] tabular-nums">RPi · 200 Hz</p>
          </div>
          <div class="rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] px-3.5 py-2.5">
            <p class="text-[13px] uppercase text-[#475569]">State</p>
            <p
              class="mt-0.5 text-sm font-bold"
              :class="isRecovering ? 'text-[#2678C5]' : 'text-[#0F172A]'"
            >
              {{ isRecovering ? 'Recovering' : 'Stabilized' }}
            </p>
          </div>
        </div>

        <div class="flex items-center gap-2 shrink-0">
          <button
            type="button"
            class="min-h-[42px] px-4 rounded-xl bg-[#2678C5] text-white text-sm font-semibold hover:bg-[#1D62A3] transition-colors shadow-xs"
            @click="applyImpulse"
          >
            Apply Impulse
          </button>
          <button
            type="button"
            class="min-h-[42px] px-4 rounded-xl border border-slate-300 bg-white text-[#0F172A] text-sm font-semibold hover:border-[#2678C5] hover:text-[#2678C5] transition-colors"
            @click="resetRig"
          >
            Reset
          </button>
        </div>
      </div>
    </div>

    <div v-else class="p-3.5 sm:p-5 bg-white space-y-3">
      <!-- Mobile / Tablet (< 1024px) Wrapped Subsystem Callouts (Zero Right-Edge Clipping) -->
      <div class="flex lg:hidden flex-wrap items-center gap-1.5">
        <span class="inline-flex items-center gap-1 rounded-md border border-[#BAE6FD] bg-[#F0F9FF] px-2 py-0.5 text-[10px] font-semibold text-[#0369A1]">
          <span class="w-1.5 h-1.5 rounded-full bg-[#0EA5E9] shrink-0" />
          i-Vision 6D Pose
        </span>
        <span class="inline-flex items-center gap-1 rounded-md border border-teal-200 bg-teal-50 px-2 py-0.5 text-[10px] font-semibold text-[#0F766E]">
          <span class="w-1.5 h-1.5 rounded-full bg-[#10B981] shrink-0" />
          1 kHz Edge Control
        </span>
        <span class="inline-flex items-center gap-1 rounded-md border border-[#BFDBFE] bg-[#EFF6FF] px-2 py-0.5 text-[10px] font-semibold text-[#1D4ED8]">
          <span class="w-1.5 h-1.5 rounded-full bg-[#2678C5] shrink-0" />
          6-Axis Pick &amp; Place
        </span>
      </div>

      <!-- Crisp Non-Overlapping 4-Step Conveyor Robotics Stage Pipeline -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-2" aria-label="Pick and place workflow stages">
        <div
          v-for="(stage, idx) in CONVEYOR_STAGES"
          :key="stage.step"
          class="rounded-xl border px-3 py-2 flex items-center gap-2 transition-all duration-200"
          :class="
            activeStageIndex === idx
              ? 'bg-[#EBF4FC] border-[#0284C7] text-[#0369A1] shadow-xs'
              : 'bg-[#F8FAFC] border-[#E2E8F0] text-[#475569]'
          "
        >
          <span
            class="w-5 h-5 rounded-full text-[11px] font-bold flex items-center justify-center shrink-0 tabular-nums"
            :class="
              activeStageIndex === idx
                ? 'bg-[#0284C7] text-white'
                : 'bg-slate-200 text-[#475569]'
            "
          >
            {{ stage.step }}
          </span>
          <span class="text-xs font-semibold leading-tight truncate">{{ stage.label }}</span>
        </div>
      </div>

      <!-- Mobile: Active Stage Full-Width Top Row Above 2-Column Tracking Sync & Palletized -->
      <div class="grid grid-cols-2 sm:grid-cols-3 gap-2.5 sm:gap-3 font-sans">
        <div class="col-span-2 sm:col-span-1 rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] px-3 py-2">
          <p class="text-[11px] sm:text-xs uppercase text-[#475569]">Active Stage</p>
          <p class="mt-0.5 text-xs sm:text-sm font-bold text-[#0284C7] leading-snug">{{ activePhaseLabel }}</p>
        </div>
        <div class="rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] px-3 py-2">
          <p class="text-[11px] sm:text-xs uppercase text-[#475569]">Tracking Sync</p>
          <p class="mt-0.5 text-sm sm:text-base font-bold text-[#0F172A] tabular-nums">±0.4 mm</p>
        </div>
        <div class="rounded-xl border border-[#E2E8F0] bg-[#F4F7FB] px-3 py-2">
          <p class="text-[11px] sm:text-xs uppercase text-[#475569]">Palletized</p>
          <p class="mt-0.5 text-sm sm:text-base font-bold text-[#0F172A] tabular-nums">{{ pickedCount }}</p>
        </div>
      </div>
    </div>
  </div>
</template>
