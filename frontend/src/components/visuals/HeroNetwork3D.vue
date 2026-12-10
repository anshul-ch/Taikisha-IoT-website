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

interface NetworkPulse {
  mesh: THREE.Mesh;
  axis: 'x' | 'z';
  fixedIndex: number;
  speed: number;
  offset: number;
  direction: 1 | -1;
}

let fieldGroup: THREE.Group | null = null;
let pointsGeo: THREE.BufferGeometry | null = null;
let linesGeo: THREE.BufferGeometry | null = null;
let cursorBeacon: THREE.Mesh | null = null;
let cursorRing: THREE.Mesh | null = null;
let telemetryRingGroup: THREE.Group | null = null;

const baseCoords: Array<{ x: number; z: number; col: number; row: number }> = [];
const lineIndexPairs: Array<[number, number]> = [];
const pulses: NetworkPulse[] = [];

let pointerNx = 0;
let pointerNy = 0;
let smoothNx = 0;
let smoothNy = 0;
let cursorWorldX = 2.8;
let cursorWorldZ = 0.0;
let smoothCursorX = 2.8;
let smoothCursorZ = 0.0;

function onGlobalPointerMove(e: PointerEvent): void {
  if (e.pointerType === 'touch') return;
  const vw = window.innerWidth || 1;
  const vh = window.innerHeight || 1;
  pointerNx = Math.max(-1, Math.min(1, (e.clientX / vw) * 2 - 1));
  pointerNy = Math.max(-1, Math.min(1, (e.clientY / vh) * 2 - 1));
  cursorWorldX = pointerNx * 11.4;
  cursorWorldZ = pointerNy * 6.0;
}

function onPointerLeave(): void {
  pointerNx = 0;
  pointerNy = 0;
}

function waveHeight(x: number, z: number, t: number, cx: number, cz: number): number {
  const harmonic =
    Math.sin(x * 0.25 + t * 0.62) * 0.6 +
    Math.cos(z * 0.31 - t * 0.46) * 0.5 +
    Math.sin((x + z) * 0.16 + t * 0.35) * 0.32;

  const dx = x - cx;
  const dz = z - cz;
  const cursorCrest = Math.exp(-(dx * dx + dz * dz) / 20.0) * 1.12;
  const slope = x * 0.08 - z * 0.038;
  return harmonic + cursorCrest + slope;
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
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.LineSegments;
    if (anyObj.geometry) {
      anyObj.geometry.dispose();
    }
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

function buildNetworkField(targetScene: THREE.Scene): void {
  fieldGroup = new THREE.Group();
  fieldGroup.position.set(2.4, -0.5, -1.0);
  fieldGroup.rotation.z = 0.055;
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
        .lerp(cIceWhite, v * 0.38);

      colors[ptr] = nodeColor.r;
      colors[ptr + 1] = nodeColor.g;
      colors[ptr + 2] = nodeColor.b;
      ptr += 3;

      if (col < COLS - 1) lineIndexPairs.push([idx, idx + 1]);
      if (row < ROWS - 1) lineIndexPairs.push([idx, idx + COLS]);
    }
  }

  // 1. Luminous IoT Network Nodes on Deep Obsidian
  pointsGeo = new THREE.BufferGeometry();
  pointsGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  pointsGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const spriteTex = createLuminousNodeTexture();
  const pointsMat = new THREE.PointsMaterial({
    size: 0.48,
    map: spriteTex,
    vertexColors: true,
    transparent: true,
    opacity: 0.95,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    sizeAttenuation: true,
  });
  fieldGroup.add(new THREE.Points(pointsGeo, pointsMat));

  // 2. Luminous Wireframe Telemetry Lattice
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
    opacity: 0.44,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  fieldGroup.add(new THREE.LineSegments(linesGeo, linesMat));

  // 3. Flowing Telemetry Data Pulses
  const pulseGeo = new THREE.SphereGeometry(0.1, 14, 14);
  const pulsePalette = [0x38bdf8, 0x7dd3fc, 0xe0f2fe, 0x2678c5];

  for (let i = 0; i < 20; i += 1) {
    const axis: 'x' | 'z' = i % 2 === 0 ? 'x' : 'z';
    const fixedIndex =
      axis === 'x'
        ? Math.floor(((i / 2 + 1) / 11) * (ROWS - 2)) + 1
        : Math.floor((((i - 1) / 2 + 1) / 11) * (COLS - 2)) + 1;

    const pMat = new THREE.MeshBasicMaterial({
      color: pulsePalette[i % pulsePalette.length],
      transparent: true,
      opacity: 0.95,
    });
    const mesh = new THREE.Mesh(pulseGeo, pMat);
    fieldGroup.add(mesh);

    pulses.push({
      mesh,
      axis,
      fixedIndex,
      speed: 0.11 + (i % 4) * 0.032,
      offset: (i * 0.19) % 1,
      direction: i % 3 === 0 ? -1 : 1,
    });
  }

  // 4. Cursor-Responsive Luminous Beacon + Halo Ring
  cursorBeacon = new THREE.Mesh(
    new THREE.SphereGeometry(0.15, 16, 16),
    new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.85,
    }),
  );
  fieldGroup.add(cursorBeacon);

  cursorRing = new THREE.Mesh(
    new THREE.RingGeometry(0.26, 0.36, 28),
    new THREE.MeshBasicMaterial({
      color: 0x7dd3fc,
      transparent: true,
      opacity: 0.48,
      side: THREE.DoubleSide,
    }),
  );
  cursorRing.rotation.x = -Math.PI / 2;
  fieldGroup.add(cursorRing);

  // Subtle architectural wireframe telemetry ring hovering cleanly over the data mesh (zero planet/moons)
  telemetryRingGroup = new THREE.Group();
  telemetryRingGroup.position.set(5.4, 2.3, -2.6);
  telemetryRingGroup.rotation.set(0.58, -0.32, 0.24);

  const outerWireTorus = new THREE.Mesh(
    new THREE.TorusGeometry(3.45, 0.16, 12, 64),
    new THREE.MeshBasicMaterial({
      color: 0x2678c5,
      wireframe: true,
      transparent: true,
      opacity: 0.28,
    }),
  );
  telemetryRingGroup.add(outerWireTorus);

  const innerFineRing = new THREE.LineLoop(
    new THREE.BufferGeometry().setFromPoints(
      Array.from({ length: 96 }, (_, i) => {
        const theta = (i / 96) * Math.PI * 2;
        return new THREE.Vector3(Math.cos(theta) * 2.55, Math.sin(theta) * 2.55, 0);
      }),
    ),
    new THREE.LineBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.42,
    }),
  );
  telemetryRingGroup.add(innerFineRing);
  targetScene.add(telemetryRingGroup);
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

    camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.set(-0.8, 4.3, 14.5);
    camera.lookAt(1.8, -0.2, -1.0);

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
        const damp = 1 - Math.exp(-dt * 4.2);
        smoothNx += (pointerNx - smoothNx) * damp;
        smoothNy += (pointerNy - smoothNy) * damp;
        smoothCursorX += (cursorWorldX - smoothCursorX) * (1 - Math.exp(-dt * 5.6));
        smoothCursorZ += (cursorWorldZ - smoothCursorZ) * (1 - Math.exp(-dt * 5.6));

        camera.position.x = -0.8 + smoothNx * 1.4;
        camera.position.y = 4.3 - smoothNy * 0.65;
        camera.lookAt(1.8 + smoothNx * 0.35, -0.2 - smoothNy * 0.18, -1.0);

        updateNetworkGeometry(elapsed);

        if (telemetryRingGroup) {
          telemetryRingGroup.rotation.z = 0.24 + elapsed * 0.09;
          telemetryRingGroup.rotation.y = -0.32 + smoothNx * 0.22;
          telemetryRingGroup.rotation.x = 0.58 - smoothNy * 0.14;
        }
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
    <!-- Subtle Atmospheric Taikisha Blue Radial Depth Behind 3D Telemetry Field -->
    <div
      class="absolute -right-[8%] top-[6%] w-[60vw] h-[60vw] max-w-[780px] max-h-[780px] rounded-full opacity-45 blur-3xl"
      style="background: radial-gradient(circle, rgba(38, 120, 197, 0.34) 0%, rgba(56, 189, 248, 0.12) 45%, transparent 72%);"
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

    <!-- Balanced Left Executive Graphite (#0B111E) Readability Scrim Letting 3D Data Mesh & Ring Glow Prominently -->
    <div
      class="absolute inset-0 z-[2]"
      style="background: linear-gradient(90deg, rgba(11, 17, 30, 0.92) 0%, rgba(11, 17, 30, 0.54) 45%, rgba(11, 17, 30, 0.05) 84%);"
    />
    <div
      class="absolute inset-x-0 bottom-0 h-28 z-[2]"
      style="background: linear-gradient(0deg, rgba(11, 17, 30, 0.98) 0%, rgba(11, 17, 30, 0) 100%);"
    />
  </div>
</template>
