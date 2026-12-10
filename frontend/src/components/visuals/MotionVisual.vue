<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import {
  detectWebGLSupport,
  getRecommendedPixelRatio,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

interface Props {
  wide?: boolean;
  scrollProgress?: number;
}

const props = withDefaults(defineProps<Props>(), {
  wide: false,
  scrollProgress: 0,
});

const activeTab = ref<'rig' | 'conveyor'>('rig');
const wrapperRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);
const webglSupported = ref(true);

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
const cyclePhase = ref(0.14);
const pickedCount = ref(148);
const activePhaseLabel = ref('Vision Tracking');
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
let disposed = false;
let userManualOrbit = false;

// Animated 3D node references
let rigGroup: THREE.Group | null = null;
let rigCartGroup: THREE.Group | null = null;
let rigPendulumPivot: THREE.Group | null = null;
let rpiLedMesh: THREE.Mesh | null = null;

let conveyorGroup: THREE.Group | null = null;
let beltSlats: THREE.Mesh[] = [];
let beltWorkpiece: THREE.Mesh | null = null;
let visionFrame: THREE.LineSegments | null = null;
let placedWorkpiece: THREE.Mesh | null = null;
let armBaseYaw: THREE.Group | null = null;
let armShoulderPivot: THREE.Group | null = null;
let armElbowPivot: THREE.Group | null = null;
let armGripperLeft: THREE.Mesh | null = null;
let armGripperRight: THREE.Mesh | null = null;
let carriedWorkpiece: THREE.Mesh | null = null;

function disposeTree(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.LineSegments;
    anyObj.geometry?.dispose();
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => m.dispose());
    } else if (mat) {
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

  // Overhead i-Vision Camera Arch
  const archLeft = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.85, 0.1), brushedAlum);
  archLeft.position.set(-1.45, 1.48, -0.68);
  group.add(archLeft);
  const archRight = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.85, 0.1), brushedAlum);
  archRight.position.set(-1.45, 1.48, 0.68);
  group.add(archRight);
  const archBeam = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.12, 1.48), brushedAlum);
  archBeam.position.set(-1.45, 2.38, 0);
  group.add(archBeam);

  const camUnit = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.18, 0.26), taikishaBlue);
  camUnit.position.set(-1.45, 2.24, 0);
  group.add(camUnit);

  const scanCone = new THREE.Mesh(new THREE.ConeGeometry(0.75, 1.38, 4, 1, true), skyConeMat);
  scanCone.position.set(-1.45, 1.46, 0);
  scanCone.rotation.y = Math.PI / 4;
  group.add(scanCone);

  // Precision Outfeed Pallet Station (Right)
  const palletBase = new THREE.Mesh(new THREE.BoxGeometry(1.45, 0.52, 1.25), matteWhite);
  palletBase.position.set(2.15, 0.26, 0);
  palletBase.castShadow = true;
  palletBase.receiveShadow = true;
  group.add(palletBase);

  const palletTop = new THREE.Mesh(new THREE.BoxGeometry(1.32, 0.06, 1.12), taikishaBlue);
  palletTop.position.set(2.15, 0.55, 0);
  group.add(palletTop);

  // Workpieces (On Belt + Placed + Carried)
  const partGeo = new THREE.BoxGeometry(0.38, 0.24, 0.34);
  beltWorkpiece = new THREE.Mesh(partGeo, taikishaBlue);
  beltWorkpiece.position.set(-2.6, 0.86, 0);
  beltWorkpiece.castShadow = true;
  group.add(beltWorkpiece);

  const edges = new THREE.EdgesGeometry(new THREE.BoxGeometry(0.48, 0.34, 0.44));
  visionFrame = new THREE.LineSegments(
    edges,
    new THREE.LineBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.85 }),
  );
  visionFrame.position.copy(beltWorkpiece.position);
  group.add(visionFrame);

  placedWorkpiece = new THREE.Mesh(partGeo, taikishaBlue);
  placedWorkpiece.position.set(2.15, 0.7, 0);
  placedWorkpiece.castShadow = true;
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

  carriedWorkpiece = new THREE.Mesh(partGeo, taikishaBlue);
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

function initThreeScene(): void {
  const mount = canvasMountRef.value;
  if (!mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    const width = Math.max(1, mount.clientWidth || 640);
    const height = Math.max(1, mount.clientHeight || 340);

    scene = new THREE.Scene();
    // Harmonized dark obsidian studio background matching the Research stage (#0F172A) — zero bright-blue clash
    const bgColor = 0x0f172a;
    scene.background = new THREE.Color(bgColor);
    scene.fog = new THREE.Fog(bgColor, 14, 28);

    camera = new THREE.PerspectiveCamera(36, width / height, 0.1, 60);
    camera.position.set(0.3, 2.65, 7.6);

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

    // Subtle Dark Architectural Studio Floor & Grid
    const floorMat = new THREE.MeshStandardMaterial({
      color: 0x0b1120,
      roughness: 0.86,
      metalness: 0.14,
    });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(24, 24), floorMat);
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    const grid = new THREE.GridHelper(16, 32, 0x334155, 0x1e293b);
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
    controls.target.set(0, 1.25, 0);
    controls.update();

    controls.addEventListener('start', () => {
      userManualOrbit = true;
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
      renderer.render(scene, camera);
    });
    resizeObserver.observe(mount);

    if (wrapperRef.value && typeof IntersectionObserver !== 'undefined') {
      intersectionObserver = new IntersectionObserver(
        (entries) => {
          isVisible = entries[0]?.isIntersecting ?? true;
        },
        { threshold: 0.05 },
      );
      intersectionObserver.observe(wrapperRef.value);
    }

    const reduced = prefersReducedMotionNow();
    let lastTs = performance.now();

    const animate = (now: number) => {
      if (disposed) return;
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
        // Move slats continuously along belt
        for (const slat of beltSlats) {
          slat.position.x += rawDt * 0.9;
          if (slat.position.x > -0.05) {
            slat.position.x -= 3.52;
          }
        }

        // Animate workpiece & robotic arm through smooth pick-and-place cycle
        let yaw = 0;
        let shoulderZ = 0.25;
        let elbowZ = 1.45;
        let gripGap = 0.14;
        let carrying = false;
        let showPlaced = false;

        if (p < 0.34) {
          const u = smoothstep(0, 0.34, p);
          activePhaseLabel.value = 'Vision Tracking';
          if (beltWorkpiece && visionFrame) {
            beltWorkpiece.visible = true;
            beltWorkpiece.position.x = lerp(-2.95, -1.05, u);
            visionFrame.visible = true;
            visionFrame.position.copy(beltWorkpiece.position);
          }
          yaw = 0;
          shoulderZ = lerp(0.18, 0.62, u);
          elbowZ = lerp(1.35, 1.72, u);
          gripGap = 0.14;
        } else if (p < 0.44) {
          const u = smoothstep(0.34, 0.44, p);
          activePhaseLabel.value = 'Gripper Latch';
          if (beltWorkpiece && visionFrame) {
            beltWorkpiece.visible = true;
            beltWorkpiece.position.x = -1.05;
            visionFrame.visible = false;
          }
          yaw = 0;
          shoulderZ = lerp(0.62, 0.78, u);
          elbowZ = lerp(1.72, 1.88, u);
          gripGap = lerp(0.14, 0.09, u);
        } else if (p < 0.74) {
          const u = smoothstep(0.44, 0.74, p);
          activePhaseLabel.value = 'Transfer to Pallet';
          carrying = true;
          if (beltWorkpiece && visionFrame) {
            beltWorkpiece.visible = false;
            visionFrame.visible = false;
          }
          const liftArc = Math.sin(u * Math.PI) * 0.38;
          yaw = lerp(0, Math.PI, u);
          shoulderZ = lerp(0.78, 0.64, u) - liftArc;
          elbowZ = lerp(1.88, 1.75, u) - liftArc * 0.3;
          gripGap = 0.09;
        } else if (p < 0.85) {
          const u = smoothstep(0.74, 0.85, p);
          activePhaseLabel.value = 'Precision Place';
          carrying = u < 0.45;
          showPlaced = u >= 0.45;
          if (showPlaced && !cycleCounted) {
            cycleCounted = true;
            pickedCount.value += 1;
          }
          yaw = Math.PI;
          shoulderZ = lerp(0.64, 0.78, u);
          elbowZ = lerp(1.75, 1.86, u);
          gripGap = lerp(0.09, 0.15, u);
        } else {
          const u = smoothstep(0.85, 1, p);
          activePhaseLabel.value = 'Return Home';
          showPlaced = true;
          yaw = lerp(Math.PI, 0, u);
          shoulderZ = lerp(0.78, 0.18, u);
          elbowZ = lerp(1.86, 1.35, u);
          gripGap = 0.15;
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

        // Subtle Scroll-Linked Studio Camera Glide when user is not orbiting manually
        if (!userManualOrbit) {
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
  initThreeScene();
});

onUnmounted(() => {
  disposed = true;
  if (rafId !== null) window.cancelAnimationFrame(rafId);
  resizeObserver?.disconnect();
  intersectionObserver?.disconnect();
  controls?.dispose();
  envRenderTarget?.dispose();
  pmremGenerator?.dispose();
  if (scene) disposeTree(scene);
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  beltSlats.length = 0;
});
</script>

<template>
  <div ref="wrapperRef" class="w-full rounded-[1.2rem] bg-[#0F172A] text-white overflow-hidden">
    <!-- Unified Dark Architectural i-Motion Lab Header -->
    <div class="px-5 py-3.5 bg-[#0B1120] border-b border-white/[0.08] flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <span class="w-2.5 h-2.5 rounded-full bg-[#FBBF24] shadow-[0_0_8px_#F59E0B]" aria-hidden="true" />
        <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-white">
          i-Motion · 3D Control &amp; Robotics Lab
        </span>
      </div>

      <div
        class="inline-flex rounded-xl border border-slate-700 bg-slate-900 p-0.5 text-xs font-semibold gap-0.5"
        role="tablist"
        aria-label="i-Motion 3D prototype scenes"
      >
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'rig'"
          class="min-h-[32px] px-3.5 rounded-lg transition-all"
          :class="
            activeTab === 'rig'
              ? 'bg-[#D97706] text-white shadow-xs'
              : 'text-slate-300 hover:text-white'
          "
          @click="activeTab = 'rig'"
        >
          Self-Balancing Rig
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'conveyor'"
          class="min-h-[32px] px-3.5 rounded-lg transition-all"
          :class="
            activeTab === 'conveyor'
              ? 'bg-[#D97706] text-white shadow-xs'
              : 'text-slate-300 hover:text-white'
          "
          @click="activeTab = 'conveyor'"
        >
          Conveyor Robotics
        </button>
      </div>
    </div>

    <!-- Harmonized Dark Architectural Studio 3D Viewport (#0F172A) -->
    <div class="relative w-full bg-[#0F172A] border-b border-white/[0.08]" :class="wide ? 'h-[360px]' : 'h-[310px] sm:h-[340px]'">
      <div
        v-if="webglSupported"
        ref="canvasMountRef"
        class="w-full h-full cursor-grab active:cursor-grabbing"
        role="img"
        :aria-label="
          activeTab === 'rig'
            ? 'Interactive 3D self-balancing inverted pendulum prototype running Python PID control on Raspberry Pi'
            : 'Interactive 3D vision-guided robotic arm picking and placing parts on a moving conveyor'
        "
      />

      <!-- Clean Dark SVG Schematic Fallback if WebGL unavailable -->
      <div v-else class="w-full h-full flex items-center justify-center p-6">
        <svg viewBox="0 0 480 220" class="w-full max-w-md h-auto" fill="none">
          <rect x="40" y="168" width="400" height="12" rx="4" fill="#334155" />
          <rect x="200" y="136" width="80" height="32" rx="6" fill="#2678C5" />
          <line x1="240" y1="136" x2="240" y2="46" stroke="#CBD5E1" stroke-width="6" stroke-linecap="round" />
          <circle cx="240" cy="46" r="14" fill="#F59E0B" />
        </svg>
      </div>

      <!-- Subtle Glass Top-Left Mode Pill inside 3D Studio -->
      <div class="pointer-events-none absolute top-3 left-3 z-10 inline-flex items-center gap-2 rounded-xl bg-[#0B1120]/85 backdrop-blur-md border border-white/15 px-3 py-1.5 font-mono text-[10.5px] font-semibold text-slate-200 shadow-xs">
        <span class="w-1.5 h-1.5 rounded-full bg-[#FBBF24]" />
        <span>
          {{ activeTab === 'rig' ? 'Raspberry Pi · Python PID Loop' : 'i-Vision + 6-Axis Conveyor Sync' }}
        </span>
      </div>

      <div class="pointer-events-none hidden sm:inline-flex absolute top-3 right-3 z-10 items-center gap-1.5 rounded-xl bg-[#0B1120]/85 backdrop-blur-md border border-white/15 px-3 py-1.5 font-mono text-[10px] font-medium text-slate-400">
        360° Drag Orbit
      </div>
    </div>

    <!-- Bottom Interactive Telemetry & Control Strip -->
    <div v-if="activeTab === 'rig'" class="p-4 sm:p-5 bg-[#111827] space-y-4">
      <!-- Live Tilt Sparkline -->
      <div class="rounded-xl border border-white/[0.08] bg-[#0B1120] px-3.5 py-2.5">
        <div class="flex items-center justify-between font-mono text-[10px] text-slate-400 mb-1">
          <span class="uppercase tracking-wider font-semibold">Live Pendulum Tilt Telemetry (deg)</span>
          <span class="text-[#38BDF8] font-semibold">Setpoint 0.0°</span>
        </div>
        <svg viewBox="0 0 508 48" class="w-full h-11 overflow-visible" fill="none" aria-hidden="true">
          <line x1="14" y1="24" x2="494" y2="24" stroke="#334155" stroke-dasharray="4 4" stroke-width="1" />
          <polygon :points="sparklineArea" fill="#38BDF8" opacity="0.14" />
          <polyline
            :points="sparklinePoints"
            stroke="#38BDF8"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="grid grid-cols-3 gap-2.5 font-mono flex-1 min-w-[230px]">
          <div class="rounded-xl border border-white/[0.08] bg-[#0B1120] px-3 py-2">
            <p class="text-[10px] uppercase text-slate-400">Tilt Angle</p>
            <p class="mt-0.5 text-sm font-bold text-white tabular-nums">
              {{ tiltDegrees >= 0 ? '+' : '' }}{{ tiltDegrees.toFixed(1) }}°
            </p>
          </div>
          <div class="rounded-xl border border-white/[0.08] bg-[#0B1120] px-3 py-2">
            <p class="text-[10px] uppercase text-slate-400">Controller</p>
            <p class="mt-0.5 text-xs font-bold text-[#38BDF8] tabular-nums">RPi · 200 Hz</p>
          </div>
          <div class="rounded-xl border border-white/[0.08] bg-[#0B1120] px-3 py-2">
            <p class="text-[10px] uppercase text-slate-400">State</p>
            <p
              class="mt-0.5 text-xs font-bold"
              :class="isRecovering ? 'text-[#FBBF24]' : 'text-emerald-400'"
            >
              {{ isRecovering ? 'Recovering' : 'Stabilized' }}
            </p>
          </div>
        </div>

        <div class="flex items-center gap-2 shrink-0">
          <button
            type="button"
            class="min-h-[40px] px-4 rounded-xl bg-[#D97706] text-white text-xs font-semibold hover:bg-[#F59E0B] transition-colors shadow-xs"
            @click="applyImpulse"
          >
            Apply Impulse
          </button>
          <button
            type="button"
            class="min-h-[40px] px-4 rounded-xl border border-slate-700 bg-slate-800/80 text-slate-200 text-xs font-semibold hover:border-[#FBBF24] hover:text-white transition-colors"
            @click="resetRig"
          >
            Reset
          </button>
        </div>
      </div>
    </div>

    <div v-else class="p-4 sm:p-5 bg-[#111827]">
      <div class="grid grid-cols-3 gap-3 font-mono">
        <div class="rounded-xl border border-white/[0.08] bg-[#0B1120] px-3.5 py-2.5">
          <p class="text-[10px] uppercase text-slate-400">Active Phase</p>
          <p class="mt-0.5 text-xs font-bold text-[#FBBF24] truncate">{{ activePhaseLabel }}</p>
        </div>
        <div class="rounded-xl border border-white/[0.08] bg-[#0B1120] px-3.5 py-2.5">
          <p class="text-[10px] uppercase text-slate-400">Tracking Sync</p>
          <p class="mt-0.5 text-sm font-bold text-[#38BDF8] tabular-nums">±0.4 mm</p>
        </div>
        <div class="rounded-xl border border-white/[0.08] bg-[#0B1120] px-3.5 py-2.5">
          <p class="text-[10px] uppercase text-slate-400">Picked Units</p>
          <p class="mt-0.5 text-sm font-bold text-white tabular-nums">{{ pickedCount }}</p>
        </div>
      </div>
    </div>
  </div>
</template>
