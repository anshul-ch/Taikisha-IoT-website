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

// Grid lattice parameters for sweeping 3D Connected IoT Field
const COLS = 28;
const ROWS = 18;
const SPACING_X = 1.12;
const SPACING_Z = 1.05;

interface MeshPulse {
  mesh: THREE.Mesh;
  axis: 'x' | 'z';
  fixedIndex: number;
  speed: number;
  offset: number;
  direction: 1 | -1;
}

interface TrailSpark {
  mesh: THREE.Mesh;
  x: number;
  y: number;
  z: number;
}

let fieldGroup: THREE.Group | null = null;
let pointsGeo: THREE.BufferGeometry | null = null;
let linesGeo: THREE.BufferGeometry | null = null;
let cursorBeacon: THREE.Mesh | null = null;
const baseCoords: Array<{ x: number; z: number; col: number; row: number }> = [];
const lineIndexPairs: Array<[number, number]> = [];
const pulses: MeshPulse[] = [];
const trailSparks: TrailSpark[] = [];

// Smooth cursor parallax & world-space cursor beacon targets
let pointerNx = 0;
let pointerNy = 0;
let smoothNx = 0;
let smoothNy = 0;
let cursorWorldX = 2.0;
let cursorWorldZ = 0.0;
let smoothCursorX = 2.0;
let smoothCursorZ = 0.0;

function onGlobalPointerMove(e: PointerEvent): void {
  if (e.pointerType === 'touch') return;
  const vw = window.innerWidth || 1;
  const vh = window.innerHeight || 1;
  pointerNx = Math.max(-1, Math.min(1, (e.clientX / vw) * 2 - 1));
  pointerNy = Math.max(-1, Math.min(1, (e.clientY / vh) * 2 - 1));
  cursorWorldX = pointerNx * 11.5;
  cursorWorldZ = pointerNy * 6.5;
}

function onPointerLeave(): void {
  pointerNx = 0;
  pointerNy = 0;
}

function waveHeight(x: number, z: number, t: number, cx: number, cz: number): number {
  const baseWave =
    Math.sin(x * 0.28 + t * 0.72) * 0.68 +
    Math.cos(z * 0.34 - t * 0.54) * 0.56 +
    Math.sin((x + z) * 0.18 + t * 0.42) * 0.38;

  // Subtle responsive cursor-driven harmonic crest
  const dx = x - cx;
  const dz = z - cz;
  const distSq = dx * dx + dz * dz;
  const cursorLift = Math.exp(-distSq / 18.0) * 1.05;

  // Gentle right-side sculptural rise so left Hero text breathes cleanly
  const compositionalSlope = x * 0.075 - z * 0.04;
  return baseWave + cursorLift + compositionalSlope;
}

function createCircleSpriteTexture(): THREE.CanvasTexture {
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 2, size / 2, size / 2, size / 2);
    grad.addColorStop(0, 'rgba(255, 255, 255, 1)');
    grad.addColorStop(0.38, 'rgba(255, 255, 255, 0.92)');
    grad.addColorStop(0.68, 'rgba(255, 255, 255, 0.32)');
    grad.addColorStop(1, 'rgba(255, 255, 255, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.LineSegments;
    if (anyObj.geometry) {
      anyObj.geometry.dispose();
    }
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        const map = (m as THREE.PointsMaterial).map;
        map?.dispose();
        m.dispose();
      });
    } else if (mat) {
      const map = (mat as THREE.PointsMaterial).map;
      map?.dispose();
      mat.dispose();
    }
  });
}

function buildIotField(targetScene: THREE.Scene): void {
  fieldGroup = new THREE.Group();
  fieldGroup.position.set(1.2, -1.65, -2.0);
  targetScene.add(fieldGroup);

  const count = COLS * ROWS;
  const positions = new Float32Array(count * 3);
  const colors = new Float32Array(count * 3);

  const cBlue = new THREE.Color(0x2678c5); // Taikisha Blue
  const cCyan = new THREE.Color(0x0ea5e9); // Sky Cyan
  const cIndigo = new THREE.Color(0x4f46e5); // Soft Indigo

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

      // Blend Taikisha Blue -> Sky Cyan -> Soft Indigo smoothly across the data topography
      const u = col / (COLS - 1);
      const v = row / (ROWS - 1);
      const nodeColor = cBlue.clone().lerp(cCyan, u * 0.65).lerp(cIndigo, v * 0.45);
      colors[ptr] = nodeColor.r;
      colors[ptr + 1] = nodeColor.g;
      colors[ptr + 2] = nodeColor.b;
      ptr += 3;

      if (col < COLS - 1) {
        lineIndexPairs.push([idx, idx + 1]);
      }
      if (row < ROWS - 1) {
        lineIndexPairs.push([idx, idx + COLS]);
      }
    }
  }

  // 1. Luminous IoT Nodes
  pointsGeo = new THREE.BufferGeometry();
  pointsGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  pointsGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const spriteTex = createCircleSpriteTexture();
  const pointsMat = new THREE.PointsMaterial({
    size: 0.34,
    map: spriteTex,
    vertexColors: true,
    transparent: true,
    opacity: 0.88,
    depthWrite: false,
    sizeAttenuation: true,
  });
  const pointCloud = new THREE.Points(pointsGeo, pointsMat);
  fieldGroup.add(pointCloud);

  // 2. Crisp Connecting Signal Filaments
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
    opacity: 0.34,
    depthWrite: false,
  });
  const wireMesh = new THREE.LineSegments(linesGeo, linesMat);
  fieldGroup.add(wireMesh);

  // 3. Flowing Telemetry Pulses gliding along rows & columns
  const pulseGeo = new THREE.SphereGeometry(0.11, 12, 12);
  const pulsePalette = [0x2678c5, 0x0ea5e9, 0x4f46e5, 0x0d9488];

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
      speed: 0.11 + (i % 4) * 0.035,
      offset: (i * 0.19) % 1,
      direction: i % 3 === 0 ? -1 : 1,
    });
  }

  // 4. Subtle Cursor-Following Light Trail Beacons
  const beaconGeo = new THREE.SphereGeometry(0.15, 14, 14);
  cursorBeacon = new THREE.Mesh(
    beaconGeo,
    new THREE.MeshBasicMaterial({
      color: 0x0ea5e9,
      transparent: true,
      opacity: 0.55,
    }),
  );
  fieldGroup.add(cursorBeacon);

  const sparkGeo = new THREE.SphereGeometry(0.085, 10, 10);
  for (let i = 0; i < 6; i += 1) {
    const spark = new THREE.Mesh(
      sparkGeo,
      new THREE.MeshBasicMaterial({
        color: i % 2 === 0 ? 0x2678c5 : 0x0ea5e9,
        transparent: true,
        opacity: Math.max(0.12, 0.46 - i * 0.065),
      }),
    );
    spark.scale.setScalar(Math.max(0.45, 1 - i * 0.1));
    fieldGroup.add(spark);
    trailSparks.push({ mesh: spark, x: cursorWorldX, y: 0, z: cursorWorldZ });
  }
}

function updateFieldGeometry(t: number): void {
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

  for (const p of pulses) {
    const raw = (((t * p.speed + p.offset) % 1) + 1) % 1;
    const u = p.direction === 1 ? raw : 1 - raw;
    if (p.axis === 'x') {
      const px = -spanX / 2 + u * spanX;
      const pz = (p.fixedIndex - (ROWS - 1) / 2) * SPACING_Z;
      const py = waveHeight(px, pz, t, smoothCursorX, smoothCursorZ);
      p.mesh.position.set(px, py + 0.04, pz);
    } else {
      const px = (p.fixedIndex - (COLS - 1) / 2) * SPACING_X;
      const pz = -spanZ / 2 + u * spanZ;
      const py = waveHeight(px, pz, t, smoothCursorX, smoothCursorZ);
      p.mesh.position.set(px, py + 0.04, pz);
    }
  }

  // Update cursor beacon and trailing light sparks along the undulating 3D topography
  const beaconY = waveHeight(smoothCursorX, smoothCursorZ, t, smoothCursorX, smoothCursorZ) + 0.14;
  if (cursorBeacon) {
    cursorBeacon.position.set(smoothCursorX, beaconY, smoothCursorZ);
  }

  let prevX = smoothCursorX;
  let prevY = beaconY;
  let prevZ = smoothCursorZ;
  for (let i = 0; i < trailSparks.length; i += 1) {
    const sp = trailSparks[i];
    sp.x += (prevX - sp.x) * 0.24;
    sp.y += (prevY - sp.y) * 0.24;
    sp.z += (prevZ - sp.z) * 0.24;
    sp.mesh.position.set(sp.x, sp.y, sp.z);
    prevX = sp.x;
    prevY = sp.y;
    prevZ = sp.z;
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
    const height = Math.max(1, mount.clientHeight || 680);

    scene = new THREE.Scene();
    scene.background = null;
    scene.fog = new THREE.FogExp2(0xf4f7fb, 0.036);

    camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.set(0.0, 5.2, 13.8);
    camera.lookAt(0.8, -0.8, -1.5);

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

    buildIotField(scene);
    updateFieldGeometry(0);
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
        const damp = 1 - Math.exp(-dt * 4.5);
        smoothNx += (pointerNx - smoothNx) * damp;
        smoothNy += (pointerNy - smoothNy) * damp;
        smoothCursorX += (cursorWorldX - smoothCursorX) * (1 - Math.exp(-dt * 6.0));
        smoothCursorZ += (cursorWorldZ - smoothCursorZ) * (1 - Math.exp(-dt * 6.0));

        // Smooth damped 3D camera parallax following cursor
        camera.position.x = smoothNx * 1.65;
        camera.position.y = 5.2 - smoothNy * 0.72;
        camera.lookAt(0.8 + smoothNx * 0.4, -0.8 - smoothNy * 0.2, -1.5);

        updateFieldGeometry(elapsed);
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
  if (scene) {
    disposeScene(scene);
  }
  renderer?.dispose();
  if (renderer?.domElement?.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
  pulses.length = 0;
  trailSparks.length = 0;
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
    <div v-if="webglSupported" ref="canvasMountRef" class="w-full h-full" />
    <!-- Subtle SVG Data Mesh Fallback if WebGL unavailable -->
    <svg
      v-else
      viewBox="0 0 1440 720"
      preserveAspectRatio="xMidYMid slice"
      class="w-full h-full opacity-45"
      fill="none"
    >
      <path d="M0 520 Q360 400 720 480 T1440 420" stroke="#2678C5" stroke-width="1.5" />
      <path d="M0 580 Q360 460 720 530 T1440 470" stroke="#0EA5E9" stroke-width="1.2" />
      <path d="M0 640 Q360 520 720 585 T1440 525" stroke="#4F46E5" stroke-width="1" />
    </svg>

    <!-- Soft atmospheric fade blending 3D mesh seamlessly into #F4F7FB -->
    <div
      class="absolute inset-0 bg-gradient-to-r from-[#F4F7FB]/95 via-[#F4F7FB]/55 to-transparent"
    />
    <div
      class="absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#F4F7FB] to-transparent"
    />
  </div>
</template>
