<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch, type CSSProperties } from 'vue';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import WebGLFallback from '@/components/common/WebGLFallback.vue';
import {
  detectWebGLSupport,
  getRecommendedPixelRatio,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';
import {
  pauseLenisScroll,
  resumeLenisScroll,
  setXrFullScreenActive,
} from '@/composables/useLenisScroll';

interface Props {
  scrollProgress?: number;
  expansion?: number;
  clipMode?: boolean;
  expanded?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  scrollProgress: 0.16,
  expansion: 0,
  clipMode: false,
  expanded: false,
});

const isFullscreen = ref(false);

const effectiveExpansion = computed<number>(() =>
  isFullscreen.value ? 1 : Math.max(0, Math.min(1, props.expansion)),
);

// In GPU clip-path mode (desktop sticky track), keep WebGL canvas fixed at 100vw x 100vh and position overlays inside the visible inset window
const clipTopBarStyle = computed<CSSProperties>(() => {
  const e = effectiveExpansion.value;
  if (isFullscreen.value) {
    return {
      top: '20px',
      left: '24px',
      right: '24px',
    };
  }
  return {
    top: `calc(${((1 - e) * 14).toFixed(2)}% + ${((1 - e) * 14 + e * 96).toFixed(1)}px)`,
    left: `calc(${((1 - e) * 46).toFixed(2)}% + ${((1 - e) * 16 + e * 24).toFixed(1)}px)`,
    right: `calc(${((1 - e) * 4).toFixed(2)}% + ${((1 - e) * 16 + e * 24).toFixed(1)}px)`,
  };
});

const clipHotspotBarStyle = computed<CSSProperties>(() => {
  const e = effectiveExpansion.value;
  if (isFullscreen.value) {
    return {
      bottom: '24px',
      left: '16px',
      right: '16px',
    };
  }
  return {
    bottom: `calc(${((1 - e) * 12).toFixed(2)}% + ${((1 - e) * 16 + e * 24).toFixed(1)}px)`,
    left: `calc(${((1 - e) * 46).toFixed(2)}% + ${((1 - e) * 16 + e * 16).toFixed(1)}px)`,
    right: `calc(${((1 - e) * 4).toFixed(2)}% + ${((1 - e) * 16 + e * 16).toFixed(1)}px)`,
  };
});

const clipDetailCardStyle = computed<CSSProperties>(() => {
  const e = effectiveExpansion.value;
  if (isFullscreen.value) {
    return {
      left: '24px',
      bottom: '88px',
    };
  }
  return {
    left: `calc(${((1 - e) * 46).toFixed(2)}% + ${((1 - e) * 16 + e * 24).toFixed(1)}px)`,
    bottom: `calc(${((1 - e) * 12).toFixed(2)}% + ${((1 - e) * 72 + e * 84).toFixed(1)}px)`,
  };
});

const mobileFrameStyle = computed<CSSProperties>(() => ({
  borderRadius: isFullscreen.value ? '0px' : '16px',
  borderWidth: isFullscreen.value ? '0px' : '1px',
  borderStyle: 'solid',
  borderColor: isFullscreen.value ? 'transparent' : '#E2E8F0',
}));

interface XrHotspot {
  id: 'walkthrough' | 'maintenance' | 'safety';
  label: string;
  tag: string;
  summary: string;
  metric: string;
  camPos: [number, number, number];
  target: [number, number, number];
}

const HOTSPOTS: XrHotspot[] = [
  {
    id: 'walkthrough',
    label: 'Walkthrough View',
    tag: 'Spatial Digital Twin',
    summary:
      'Inspect full-scale paint bay geometry, equipment clearances, and operator lines of sight inside the interior plant corridor before civil construction.',
    metric: '1:1 CAD Scale · 360° Orbit',
    camPos: [0.0, 2.35, 9.8],
    target: [0.0, 1.85, -3.5],
  },
  {
    id: 'maintenance',
    label: 'Guided Maintenance',
    tag: 'Step-by-Step Overlay',
    summary:
      'Highlight serviceable valve manifolds, motor access panels, and lockout-tagout verification points directly on Station B2 control enclosures.',
    metric: 'MTTR Reduction · LOTO Verified',
    camPos: [-2.4, 2.05, 1.8],
    target: [-4.6, 1.65, -1.6],
  },
  {
    id: 'safety',
    label: 'Safety Training',
    tag: 'Zero-Risk Simulation',
    summary:
      'Rehearse overhead gantry travel clearances, pedestrian walkway discipline, and emergency-stop responses before live line commissioning.',
    metric: 'Zero Hazard Exposure',
    camPos: [3.2, 2.6, 4.4],
    target: [1.8, 2.2, -2.2],
  },
];

const wrapperRef = ref<HTMLDivElement | null>(null);
const canvasMountRef = ref<HTMLDivElement | null>(null);
const webglSupported = ref(true);
const activeHotspotId = ref<XrHotspot['id'] | null>(null);
const modelSource = ref<'procedural' | 'glb'>('procedural');

const activeHotspot = computed(
  () => HOTSPOTS.find((h) => h.id === activeHotspotId.value) ?? null,
);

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
let lastWidth = 0;
let lastHeight = 0;

let gantryBridgeGroup: THREE.Group | null = null;
let userManualOverride = false;
const desiredCamPos = new THREE.Vector3(0.0, 2.55, 11.4);
const desiredTarget = new THREE.Vector3(0.0, 1.9, -2.5);

function applyProjectionOffset(): void {
  if (!camera || !lastWidth || !lastHeight) return;
  if (props.clipMode && !isFullscreen.value) {
    // Shift perspective vanishing point smoothly from 71% (center of docked right inset 46%..96%) -> 50% (full-screen center) without resizing WebGL buffer
    const e = effectiveExpansion.value;
    const shiftX = -0.21 * (1 - e) * lastWidth;
    if (Math.abs(shiftX) > 0.5) {
      camera.setViewOffset(lastWidth, lastHeight, shiftX, 0, lastWidth, lastHeight);
    } else {
      camera.clearViewOffset();
    }
  } else {
    camera.clearViewOffset();
  }
}

function syncViewportSize(): void {
  const mount = canvasMountRef.value;
  if (!mount || !camera || !renderer || !scene || disposed) return;

  const w = Math.max(1, Math.floor(mount.clientWidth));
  const h = Math.max(1, Math.floor(mount.clientHeight));

  if (w !== lastWidth || h !== lastHeight) {
    lastWidth = w;
    lastHeight = h;
    camera.aspect = w / h;
    applyProjectionOffset();
    camera.updateProjectionMatrix();
    renderer.setPixelRatio(getRecommendedPixelRatio());
    renderer.setSize(w, h, false);
    renderer.render(scene, camera);
  } else if (props.clipMode) {
    applyProjectionOffset();
    camera.updateProjectionMatrix();
  }
}

function setFullscreenState(next: boolean): void {
  if (isFullscreen.value === next) return;
  isFullscreen.value = next;

  if (controls) {
    controls.enableZoom = next;
  }

  if (typeof document !== 'undefined') {
    document.body.style.overflow = next ? 'hidden' : '';
  }

  if (next) {
    pauseLenisScroll();
    setXrFullScreenActive(true);
  } else {
    resumeLenisScroll();
    setXrFullScreenActive(false);
  }

  void nextTick(() => {
    syncViewportSize();
    window.requestAnimationFrame(() => {
      syncViewportSize();
    });
  });
}

function openFullscreen(): void {
  setFullscreenState(true);
}

function closeFullscreen(): void {
  setFullscreenState(false);
}

function toggleFullscreen(): void {
  setFullscreenState(!isFullscreen.value);
}

function handleEscapeKey(event: KeyboardEvent): void {
  if (event.key === 'Escape' && isFullscreen.value) {
    closeFullscreen();
  }
}

defineExpose({
  syncViewportSize,
  openFullscreen,
  closeFullscreen,
  toggleFullscreen,
});

function disposeObjectTree(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (mesh.geometry) {
      mesh.geometry.dispose();
    }
    const mat = mesh.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => m.dispose());
    } else if (mat) {
      mat.dispose();
    }
  });
}

function buildProceduralFactoryInterior(targetScene: THREE.Scene): THREE.Group {
  const hallGroup = new THREE.Group();
  targetScene.add(hallGroup);

  // Clean, brightly lit architectural steel & aluminum materials (ZERO pitch-black silhouettes!)
  const floorMat = new THREE.MeshStandardMaterial({
    color: 0xe4ecf5,
    roughness: 0.62,
    metalness: 0.06,
  });
  const walkwayMat = new THREE.MeshStandardMaterial({
    color: 0xf4f8fd,
    roughness: 0.58,
    metalness: 0.04,
  });
  const wallMat = new THREE.MeshStandardMaterial({
    color: 0xf8fbff,
    roughness: 0.82,
    metalness: 0.03,
  });
  const lightSteelMat = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1,
    roughness: 0.4,
    metalness: 0.2,
  });
  const brushedAluminumMat = new THREE.MeshStandardMaterial({
    color: 0xe2e8f0,
    roughness: 0.3,
    metalness: 0.28,
  });
  const archSlateMat = new THREE.MeshStandardMaterial({
    color: 0x475569,
    roughness: 0.46,
    metalness: 0.16,
  });
  const taikishaBlueMat = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    roughness: 0.32,
    metalness: 0.16,
  });
  const safetyAmberMat = new THREE.MeshStandardMaterial({
    color: 0xd97706,
    roughness: 0.36,
    metalness: 0.18,
  });
  const cyanLedMat = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x0ea5e9,
    emissiveIntensity: 0.85,
    roughness: 0.2,
  });
  const greenLedMat = new THREE.MeshStandardMaterial({
    color: 0x34d399,
    emissive: 0x10b981,
    emissiveIntensity: 0.85,
    roughness: 0.2,
  });
  const skylightMat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
  });

  // 1. Interior Factory Hall Floor & Safety Walkway
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(16, 28), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, 0, -2);
  floor.receiveShadow = true;
  hallGroup.add(floor);

  const walkway = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 26), walkwayMat);
  walkway.rotation.x = -Math.PI / 2;
  walkway.position.set(0, 0.01, -2);
  walkway.receiveShadow = true;
  hallGroup.add(walkway);

  const stripeGeo = new THREE.PlaneGeometry(0.11, 26);
  for (const xPos of [-1.62, 1.62]) {
    const stripe = new THREE.Mesh(stripeGeo, taikishaBlueMat);
    stripe.rotation.x = -Math.PI / 2;
    stripe.position.set(xPos, 0.015, -2);
    hallGroup.add(stripe);
  }

  // 2. Interior Walls, Clerestory & Far Bay
  const leftWall = new THREE.Mesh(new THREE.PlaneGeometry(28, 7.6), wallMat);
  leftWall.rotation.y = Math.PI / 2;
  leftWall.position.set(-7.6, 3.8, -2);
  hallGroup.add(leftWall);

  const rightWall = new THREE.Mesh(new THREE.PlaneGeometry(28, 7.6), wallMat);
  rightWall.rotation.y = -Math.PI / 2;
  rightWall.position.set(7.6, 3.8, -2);
  hallGroup.add(rightWall);

  const backWall = new THREE.Mesh(new THREE.PlaneGeometry(15.4, 7.6), wallMat);
  backWall.position.set(0, 3.8, -15.5);
  hallGroup.add(backWall);

  // Far bay aluminum service shutter with Taikisha Blue header bar
  const shutter = new THREE.Mesh(new THREE.BoxGeometry(4.4, 3.8, 0.16), lightSteelMat);
  shutter.position.set(0, 1.9, -15.35);
  hallGroup.add(shutter);

  const shutterHeader = new THREE.Mesh(new THREE.BoxGeometry(4.5, 0.2, 0.2), taikishaBlueMat);
  shutterHeader.position.set(0, 3.9, -15.33);
  hallGroup.add(shutterHeader);

  // Ceiling (does not block studio lights!)
  const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(15.6, 28), wallMat);
  ceiling.rotation.x = Math.PI / 2;
  ceiling.position.set(0, 7.5, -2);
  ceiling.castShadow = false;
  hallGroup.add(ceiling);

  // 3. Structural Light-Steel Columns, Roof Trusses & Bright Skylight Strips
  const columnGeo = new THREE.BoxGeometry(0.32, 7.5, 0.32);
  const trussBeamGeo = new THREE.BoxGeometry(15.2, 0.26, 0.22);
  const skylightGeo = new THREE.PlaneGeometry(3.1, 0.65);

  for (let z = 8; z >= -14; z -= 4.4) {
    const colL = new THREE.Mesh(columnGeo, archSlateMat);
    colL.position.set(-7.35, 3.75, z);
    hallGroup.add(colL);

    const colR = new THREE.Mesh(columnGeo, archSlateMat);
    colR.position.set(7.35, 3.75, z);
    hallGroup.add(colR);

    const truss = new THREE.Mesh(trussBeamGeo, lightSteelMat);
    truss.position.set(0, 6.9, z);
    hallGroup.add(truss);

    for (const sx of [-3.2, 3.2]) {
      const lightPanel = new THREE.Mesh(skylightGeo, skylightMat);
      lightPanel.rotation.x = Math.PI / 2;
      lightPanel.position.set(sx, 7.42, z - 2.2);
      hallGroup.add(lightPanel);
    }
  }

  // Crane Runway Beams
  const railGeo = new THREE.BoxGeometry(0.24, 0.28, 26);
  const railL = new THREE.Mesh(railGeo, safetyAmberMat);
  railL.position.set(-6.95, 5.45, -2);
  hallGroup.add(railL);

  const railR = new THREE.Mesh(railGeo, safetyAmberMat);
  railR.position.set(6.95, 5.45, -2);
  hallGroup.add(railR);

  // 4. Overhead Traveling Bridge Gantry Crane
  gantryBridgeGroup = new THREE.Group();
  gantryBridgeGroup.position.set(0, 5.7, -3.5);
  hallGroup.add(gantryBridgeGroup);

  const bridgeMain = new THREE.Mesh(new THREE.BoxGeometry(14.1, 0.42, 0.55), safetyAmberMat);
  gantryBridgeGroup.add(bridgeMain);

  const trolley = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.46, 0.85), archSlateMat);
  trolley.position.set(1.2, -0.35, 0);
  gantryBridgeGroup.add(trolley);

  const hoistCable = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1.4, 8), lightSteelMat);
  hoistCable.position.set(1.2, -1.2, 0);
  gantryBridgeGroup.add(hoistCable);

  const hookBlock = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.28, 0.28), taikishaBlueMat);
  hookBlock.position.set(1.2, -1.9, 0);
  gantryBridgeGroup.add(hookBlock);

  // 5. Left Bay: Matte Light-Steel & Brushed Aluminum Process Stations with Taikisha Blue Trims + Status LEDs
  const glassMat = new THREE.MeshStandardMaterial({
    color: 0xdbeafe,
    roughness: 0.14,
    metalness: 0.08,
    transparent: true,
    opacity: 0.52,
  });

  const stationZPositions = [3.6, -1.6, -6.8, -11.4];
  for (let idx = 0; idx < stationZPositions.length; idx += 1) {
    const sz = stationZPositions[idx];
    const station = new THREE.Group();
    station.position.set(-4.6, 0, sz);
    hallGroup.add(station);

    // Base plinth in architectural slate
    const basePlinth = new THREE.Mesh(new THREE.BoxGeometry(3.32, 0.22, 3.52), archSlateMat);
    basePlinth.position.set(0, 0.11, 0);
    station.add(basePlinth);

    // Main brushed-aluminum & light-steel machine enclosure
    const chassis = new THREE.Mesh(new THREE.BoxGeometry(3.2, 2.55, 3.4), brushedAluminumMat);
    chassis.position.set(0, 1.49, 0);
    chassis.castShadow = true;
    chassis.receiveShadow = true;
    station.add(chassis);

    // Crisp side panel frame detail
    const panelBezel = new THREE.Mesh(new THREE.BoxGeometry(0.06, 2.2, 3.1), lightSteelMat);
    panelBezel.position.set(1.6, 1.5, 0);
    station.add(panelBezel);

    // Top Taikisha Blue corporate trim band
    const fascia = new THREE.Mesh(new THREE.BoxGeometry(3.28, 0.18, 3.48), taikishaBlueMat);
    fascia.position.set(0, 2.84, 0);
    station.add(fascia);

    // Clean illuminated observation window
    const win = new THREE.Mesh(new THREE.BoxGeometry(0.09, 1.15, 1.95), glassMat);
    win.position.set(1.62, 1.68, -0.2);
    station.add(win);

    // Status LED indicators (glowing green + cyan)
    const ledGreen = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.12, 0.12), greenLedMat);
    ledGreen.position.set(1.64, 2.52, 1.25);
    station.add(ledGreen);

    const ledCyan = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.12, 0.12), cyanLedMat);
    ledCyan.position.set(1.64, 2.52, 1.02);
    station.add(ledCyan);

    // Overhead stainless exhaust duct
    const duct = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 3.1, 14), lightSteelMat);
    duct.position.set(-0.3, 4.35, 0);
    station.add(duct);

    // Guided Maintenance highlight bezel on Station B2 (index 1)
    if (idx === 1) {
      const maintScreen = new THREE.Mesh(new THREE.BoxGeometry(0.12, 1.1, 0.8), cyanLedMat);
      maintScreen.position.set(1.65, 1.38, 1.12);
      station.add(maintScreen);
    }
  }

  // 6. Right Bay: Light-Steel & Slate Operator HMI Control Consoles with Illuminated Screens
  const consoleZPositions = [4.6, 0.2, -4.4, -9.2];
  for (const cz of consoleZPositions) {
    const hmiGroup = new THREE.Group();
    hmiGroup.position.set(3.65, 0, cz);
    hallGroup.add(hmiGroup);

    const cabinet = new THREE.Mesh(new THREE.BoxGeometry(1.15, 1.72, 1.5), lightSteelMat);
    cabinet.position.set(0.45, 0.86, 0);
    cabinet.castShadow = true;
    hmiGroup.add(cabinet);

    const cabinetTrim = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.1, 1.54), taikishaBlueMat);
    cabinetTrim.position.set(0.45, 1.76, 0);
    hmiGroup.add(cabinetTrim);

    const bezel = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.68, 1.04), archSlateMat);
    bezel.position.set(-0.14, 1.32, 0);
    hmiGroup.add(bezel);

    const screen = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.54, 0.9), cyanLedMat);
    screen.position.set(-0.16, 1.32, 0);
    hmiGroup.add(screen);

    const statusLed = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.08, 0.08), greenLedMat);
    statusLed.position.set(-0.16, 1.66, 0.52);
    hmiGroup.add(statusLed);

    const pedestal = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.94, 0.92), brushedAluminumMat);
    pedestal.position.set(-0.55, 0.47, 0);
    hmiGroup.add(pedestal);
  }

  // Safety Guardrails lining the right assembly zone
  const railPostGeo = new THREE.CylinderGeometry(0.04, 0.04, 1.05, 8);
  const railBarGeo = new THREE.CylinderGeometry(0.03, 0.03, 18, 8);
  const topGuardBar = new THREE.Mesh(railBarGeo, safetyAmberMat);
  topGuardBar.rotation.x = Math.PI / 2;
  topGuardBar.position.set(2.15, 1.0, -2.0);
  hallGroup.add(topGuardBar);

  const midGuardBar = new THREE.Mesh(railBarGeo, safetyAmberMat);
  midGuardBar.rotation.x = Math.PI / 2;
  midGuardBar.position.set(2.15, 0.55, -2.0);
  hallGroup.add(midGuardBar);

  for (let z = 6.5; z >= -10.5; z -= 2.8) {
    const post = new THREE.Mesh(railPostGeo, archSlateMat);
    post.position.set(2.15, 0.52, z);
    hallGroup.add(post);
  }

  const anchorPositions: [number, number, number][] = [
    [0.0, 0.04, 1.5],
    [-2.75, 0.04, -1.6],
    [1.8, 0.04, -2.2],
  ];
  for (const [ax, ay, az] of anchorPositions) {
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.32, 0.44, 28), taikishaBlueMat);
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(ax, ay, az);
    hallGroup.add(ring);
  }

  return hallGroup;
}

async function tryLoadDropInGlb(
  targetScene: THREE.Scene,
  proceduralFallback: THREE.Group,
): Promise<void> {
  const baseUrl = import.meta.env.BASE_URL || '/';
  const glbUrl = `${baseUrl}models/plant-interior.glb`;

  try {
    const response = await fetch(glbUrl, { method: 'GET' });
    if (!response.ok) return;

    const contentType = (response.headers.get('content-type') || '').toLowerCase();
    if (contentType.includes('text/html')) return;

    const buffer = await response.arrayBuffer();
    if (buffer.byteLength < 12) return;

    const header = new Uint8Array(buffer, 0, 4);
    const isValidGlb =
      header[0] === 0x67 && header[1] === 0x6c && header[2] === 0x54 && header[3] === 0x46;
    if (!isValidGlb) return;

    const dracoLoader = new DRACOLoader();
    dracoLoader.setDecoderPath(`${baseUrl}draco/`);

    const gltfLoader = new GLTFLoader();
    gltfLoader.setDRACOLoader(dracoLoader);

    await new Promise<void>((resolve) => {
      gltfLoader.parse(
        buffer,
        `${baseUrl}models/`,
        (gltf) => {
          if (disposed) {
            dracoLoader.dispose();
            resolve();
            return;
          }
          targetScene.remove(proceduralFallback);
          disposeObjectTree(proceduralFallback);
          targetScene.add(gltf.scene);
          modelSource.value = 'glb';
          if (renderer && camera) {
            renderer.render(targetScene, camera);
          }
          dracoLoader.dispose();
          resolve();
        },
        () => {
          dracoLoader.dispose();
          resolve();
        },
      );
    });
  } catch {
    // Keep procedural factory hall silently with zero console errors
  }
}

function updateScrollCameraPose(progress: number): void {
  if (userManualOverride || activeHotspotId.value !== null) return;
  const clamped = Math.min(1, Math.max(0, progress));
  desiredCamPos.set(
    Math.sin(clamped * Math.PI) * 0.65,
    2.65 - clamped * 0.42,
    11.4 - clamped * 9.0,
  );
  desiredTarget.set(
    Math.sin(clamped * Math.PI * 1.1) * 0.4,
    1.95 - clamped * 0.22,
    -2.5 - clamped * 6.5,
  );
}

watch(
  () => [props.scrollProgress, props.expansion, props.clipMode] as const,
  ([val]) => {
    updateScrollCameraPose(val);
    applyProjectionOffset();
    if (camera) {
      camera.updateProjectionMatrix();
    }
  },
);

function selectHotspot(hotspot: XrHotspot): void {
  activeHotspotId.value = hotspot.id;
  userManualOverride = true;
  desiredCamPos.set(...hotspot.camPos);
  desiredTarget.set(...hotspot.target);
}

function resetWalkthrough(): void {
  activeHotspotId.value = null;
  userManualOverride = false;
  updateScrollCameraPose(props.scrollProgress);
}

function initXrScene(): void {
  const mount = canvasMountRef.value;
  if (!mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    const width = Math.max(1, Math.floor(mount.clientWidth || 720));
    const height = Math.max(1, Math.floor(mount.clientHeight || 440));
    lastWidth = width;
    lastHeight = height;

    scene = new THREE.Scene();
    const bgHex = 0x09090b;
    scene.background = new THREE.Color(bgHex);
    scene.fog = new THREE.Fog(bgHex, 18, 42);

    camera = new THREE.PerspectiveCamera(48, width / height, 0.1, 80);
    camera.position.copy(desiredCamPos);
    applyProjectionOffset();
    camera.updateProjectionMatrix();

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
    renderer.toneMappingExposure = 1.12;

    // Self-contained procedural studio environment map so metals reflect clean light, never black
    pmremGenerator = new THREE.PMREMGenerator(renderer);
    envRenderTarget = pmremGenerator.fromScene(new RoomEnvironment(), 0.04);
    scene.environment = envRenderTarget.texture;

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    // Bright architectural studio lighting rig
    scene.add(new THREE.HemisphereLight(0xf8fafc, 0x94a3b8, 1.35));
    scene.add(new THREE.AmbientLight(0xffffff, 0.45));

    const keyLight = new THREE.DirectionalLight(0xffffff, 1.4);
    keyLight.position.set(4.5, 6.6, 5.5);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.bias = -0.0004;
    scene.add(keyLight);

    const coolFill = new THREE.DirectionalLight(0xbae6fd, 0.72);
    coolFill.position.set(-5, 5.5, -4);
    scene.add(coolFill);

    const aislePoint = new THREE.PointLight(0xffffff, 1.15, 24);
    aislePoint.position.set(0, 6.2, -3);
    scene.add(aislePoint);

    const proceduralHall = buildProceduralFactoryInterior(scene);
    void tryLoadDropInGlb(scene, proceduralHall);

    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.065;
    controls.enableZoom = false;
    controls.enablePan = false;
    controls.maxPolarAngle = Math.PI * 0.58;
    controls.minPolarAngle = Math.PI * 0.22;
    controls.target.copy(desiredTarget);
    controls.update();

    controls.addEventListener('start', () => {
      userManualOverride = true;
    });

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !camera || !renderer || !scene || disposed) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      if (w === lastWidth && h === lastHeight) return;
      lastWidth = w;
      lastHeight = h;
      camera.aspect = w / h;
      applyProjectionOffset();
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
          if (isVisible) {
            syncViewportSize();
          }
        },
        { threshold: 0.01 },
      );
      intersectionObserver.observe(wrapperRef.value);
    }

    renderer.render(scene, camera);

    const clock = new THREE.Clock();
    const reduced = prefersReducedMotionNow();

    const animate = () => {
      if (disposed) return;
      rafId = window.requestAnimationFrame(animate);
      if (!isVisible || !renderer || !scene || !camera || !controls) return;

      const elapsed = clock.getElapsedTime();

      if (!reduced && gantryBridgeGroup) {
        gantryBridgeGroup.position.z = -3.8 + Math.sin(elapsed * 0.32) * 3.6;
      }

      if (!userManualOverride || activeHotspotId.value !== null) {
        camera.position.lerp(desiredCamPos, 0.085);
        controls.target.lerp(desiredTarget, 0.085);
      }

      controls.update();
      renderer.render(scene, camera);
    };

    animate();
  } catch {
    webglSupported.value = false;
  }
}

onMounted(() => {
  initXrScene();
  window.addEventListener('keydown', handleEscapeKey);
});

onUnmounted(() => {
  window.removeEventListener('keydown', handleEscapeKey);
  if (isFullscreen.value) {
    if (typeof document !== 'undefined') {
      document.body.style.overflow = '';
    }
    resumeLenisScroll();
    setXrFullScreenActive(false);
  }
  disposed = true;
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  resizeObserver?.disconnect();
  intersectionObserver?.disconnect();
  controls?.dispose();
  envRenderTarget?.dispose();
  pmremGenerator?.dispose();
  if (scene) {
    disposeObjectTree(scene);
  }
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
});
</script>

<template>
  <!-- Fixed Full-Viewport Canvas in GPU Clip-Path Mode (Zero WebGL Resize During Scroll) -->
  <div class="relative w-full h-full">
    <div
      ref="wrapperRef"
      :class="
        isFullscreen
          ? 'fixed inset-0 z-[80] w-screen h-screen bg-[#09090B] overflow-hidden flex flex-col'
          : 'relative w-full h-full bg-[#09090B] overflow-hidden flex flex-col'
      "
      :style="clipMode && !isFullscreen ? undefined : mobileFrameStyle"
      :role="isFullscreen ? 'dialog' : undefined"
      :aria-modal="isFullscreen ? 'true' : undefined"
      :aria-label="isFullscreen ? 'XR Spatial Factory Fullscreen Inspection' : undefined"
    >
      <!-- Mobile / Non-Clip-Mode Dark Architectural Header Bar -->
      <div
        v-if="!clipMode || isFullscreen"
        class="shrink-0 px-5 py-3 bg-[#121215] text-[#FAFAFA] border-b border-white/[0.08] flex flex-wrap items-center justify-between gap-2"
      >
        <div class="flex items-center gap-2.5">
          <span class="w-2.5 h-2.5 rounded-full bg-[#38BDF8] shadow-[0_0_8px_#38BDF8]" aria-hidden="true" />
          <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-white">
            XR · Spatial Factory Hall
          </span>
        </div>

        <div class="flex items-center gap-2">
          <span class="hidden sm:inline font-mono text-[10.5px] font-medium text-slate-400 mr-1">
            {{ modelSource === 'glb' ? 'Custom .glb Loaded' : isFullscreen ? '360° Orbit · Scroll to Zoom · Esc to Exit' : '360° Drag Look-Around' }}
          </span>
          <button
            v-if="activeHotspot"
            type="button"
            class="min-h-[30px] px-3 rounded-xl bg-white/10 border border-white/15 text-[#7DD3FC] font-mono text-[10.5px] font-semibold hover:bg-white/20 transition-colors"
            @click="resetWalkthrough"
          >
            Reset View
          </button>
          <button
            type="button"
            class="min-h-[30px] px-3.5 rounded-xl bg-[#2678C5] text-white font-mono text-[10.5px] font-semibold inline-flex items-center gap-1.5 hover:bg-[#38BDF8] hover:text-[#0A0F1C] transition-colors shadow-xs"
            :aria-label="isFullscreen ? 'Exit Fullscreen' : 'Expand Fullscreen'"
            @click="toggleFullscreen"
          >
            <svg
              v-if="!isFullscreen"
              class="w-3.5 h-3.5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7" />
            </svg>
            <svg
              v-else
              class="w-3.5 h-3.5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M4 14h6v6M20 10h-6V4M14 10l7-7M10 14l-7 7" />
            </svg>
            <span>{{ isFullscreen ? 'Exit Fullscreen' : 'Expand Fullscreen' }}</span>
          </button>
        </div>
      </div>

      <div class="relative flex-1 min-h-0">
        <template v-if="webglSupported">
          <div
            ref="canvasMountRef"
            class="w-full h-full bg-[#09090B] cursor-grab active:cursor-grabbing"
            role="img"
            aria-label="Interactive 3D Extended Reality factory floor interior"
          />

          <!-- Subtle Spatial Wireframe Coordinate Grid Overlay -->
          <svg
            class="pointer-events-none absolute inset-0 w-full h-full opacity-[0.08]"
            viewBox="0 0 800 500"
            preserveAspectRatio="none"
            fill="none"
            aria-hidden="true"
          >
            <defs>
              <pattern id="xr-coord-grid" width="48" height="48" patternUnits="userSpaceOnUse">
                <path d="M 48 0 L 0 0 0 48" stroke="#0284C7" stroke-width="0.6" />
              </pattern>
            </defs>
            <rect width="800" height="500" fill="url(#xr-coord-grid)" />
          </svg>

          <!-- GPU Clip-Path Floating Top Bar (Safely Below Fixed Navbar at top-24 When Full-Screen) -->
          <div
            v-if="clipMode && !isFullscreen"
            class="absolute z-20 flex flex-wrap items-center justify-between gap-2 pointer-events-none"
            :style="clipTopBarStyle"
          >
            <div class="inline-flex items-center gap-2.5 rounded-2xl bg-[#121215]/90 backdrop-blur-md border border-white/[0.08] px-4 py-2 text-[#FAFAFA] shadow-lg pointer-events-auto">
              <span class="w-2 h-2 rounded-full bg-[#2678C5] shadow-[0_0_8px_#2678C5]" aria-hidden="true" />
              <span class="font-mono text-[11px] font-semibold uppercase tracking-[0.14em]">
                XR · Spatial Factory Hall
              </span>
            </div>

            <div class="flex items-center gap-2 pointer-events-auto">
              <button
                v-if="activeHotspot"
                type="button"
                class="min-h-[34px] px-4 rounded-xl bg-[#121215]/90 backdrop-blur-md border border-white/[0.08] font-mono text-[11px] font-semibold text-[#FAFAFA] hover:border-[#2678C5] shadow-md transition-colors"
                @click="resetWalkthrough"
              >
                Reset View
              </button>
              <span class="hidden xl:inline-flex items-center gap-1.5 rounded-2xl bg-[#121215]/90 backdrop-blur-md border border-white/[0.08] px-3.5 py-1.5 font-mono text-[10.5px] font-semibold text-[#A1A1AA] shadow-sm">
                <svg class="w-3.5 h-3.5 text-[#0284C7]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z" />
                  <path d="M12 12l8-4.5M12 12v9M12 12L4 7.5" />
                </svg>
                <span>{{ effectiveExpansion > 0.7 ? '360° Full-Screen Twin' : '360° Drag Look-Around' }}</span>
              </span>
            </div>
          </div>

          <!-- Active Hotspot Detail Card -->
          <Transition
            enter-active-class="transition duration-200 ease-out"
            enter-from-class="opacity-0 translate-y-2"
            enter-to-class="opacity-100 translate-y-0"
            leave-active-class="transition duration-150 ease-in"
            leave-from-class="opacity-100 translate-y-0"
            leave-to-class="opacity-0 translate-y-1"
          >
            <div
              v-if="activeHotspot"
              class="absolute max-w-sm rounded-2xl bg-[#121215]/94 backdrop-blur-md border border-white/[0.08] border-t-4 border-t-[#2678C5] p-4 shadow-2xl z-20"
              :style="clipMode ? clipDetailCardStyle : { left: '20px', bottom: '80px' }"
            >
              <div class="flex items-center justify-between gap-2 font-mono">
                <span class="text-[10px] font-bold uppercase tracking-[0.12em] text-[#2678C5]">
                  {{ activeHotspot.tag }}
                </span>
                <span class="text-[10px] font-semibold text-[#A1A1AA]">
                  {{ activeHotspot.metric }}
                </span>
              </div>
              <h4 class="mt-1 font-display text-sm font-bold text-[#FAFAFA] leading-[1.18]">{{ activeHotspot.label }}</h4>
              <p class="mt-1 text-xs text-[#A1A1AA] leading-[1.6]">
                {{ activeHotspot.summary }}
              </p>
            </div>
          </Transition>

          <!-- 3 Clickable VR Hotspots -->
          <div
            class="absolute flex flex-wrap items-center justify-center gap-2 z-20 pointer-events-none"
            :style="clipMode ? clipHotspotBarStyle : { bottom: '20px', left: '16px', right: '16px' }"
          >
            <div
              class="inline-flex flex-wrap items-center justify-center gap-1 rounded-2xl bg-[#121215]/90 backdrop-blur-md border border-white/[0.08] p-1.5 shadow-xl pointer-events-auto"
              role="group"
              aria-label="XR Interior Hotspots"
            >
              <button
                v-for="(spot, sIdx) in HOTSPOTS"
                :key="spot.id"
                type="button"
                class="min-h-[36px] px-3.5 rounded-xl text-xs font-semibold inline-flex items-center gap-2 transition-colors"
                :class="
                  activeHotspotId === spot.id
                    ? 'bg-[#2678C5] text-white shadow-sm'
                    : 'text-[#FAFAFA]/80 hover:bg-white/[0.06]'
                "
                @click="selectHotspot(spot)"
              >
                <span class="font-mono text-[10px] opacity-80">0{{ sIdx + 1 }}</span>
                <span>{{ spot.label }}</span>
              </button>
            </div>
          </div>
        </template>

        <WebGLFallback v-else mode="xr-interior" accent="#0284C7" />
      </div>
    </div>
  </div>
</template>
