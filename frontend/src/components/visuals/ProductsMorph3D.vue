<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import * as THREE from 'three';
import {
  detectWebGLSupport,
  getRecommendedPixelRatio,
  prefersReducedMotionNow,
} from '@/composables/useWebGLSupport';

export type MorphProductId = 'i-tips' | 'i-vision' | 'i-assist';

interface Props {
  activeProduct: MorphProductId;
  scrubProgress?: number;
}

const props = withDefaults(defineProps<Props>(), {
  scrubProgress: 0,
});

interface HudMeta {
  index: string;
  hudTitle: string;
  hudTag: string;
  accentHex: string;
  accentSoft: string;
  detailLine: string;
}

const HUD_BY_PRODUCT: Record<MorphProductId, HudMeta> = {
  'i-tips': {
    index: '01',
    hudTitle: '01 · TELEMETRY MESH',
    hudTag: 'OPC-UA · SCADA · LIVE',
    accentHex: '#2678C5',
    accentSoft: 'rgba(38, 120, 197, 0.12)',
    detailLine: 'GEODESIC TOPOLOGY · 162 NODE COLLECTORS',
  },
  'i-vision': {
    index: '02',
    hudTitle: '506 CUBES · VISION GRID',
    hudTag: 'AI STUDIO · MULTI-CAM',
    accentHex: '#4F46E5',
    accentSoft: 'rgba(79, 70, 229, 0.12)',
    detailLine: 'VOXEL INFERENCE MATRIX · REAL-TIME QA',
  },
  'i-assist': {
    index: '03',
    hudTitle: 'LOCAL LLM · AIR-GAPPED',
    hudTag: 'EN · हिन्दी · 日本語',
    accentHex: '#0D9488',
    accentSoft: 'rgba(13, 148, 136, 0.12)',
    detailLine: '420 TOKEN CLUSTERS · ZERO CLOUD CALLS',
  },
};

const activeHud = computed(() => HUD_BY_PRODUCT[props.activeProduct]);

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

let morphRoot: THREE.Group | null = null;
let tipsGroup: THREE.Group | null = null;
let visionGroup: THREE.Group | null = null;
let assistGroup: THREE.Group | null = null;
let scanRing: THREE.Mesh | null = null;

// Instanced voxel data for i-Vision (exact 506 cubes)
let voxelInstanced: THREE.InstancedMesh | null = null;
const voxelBasePositions: THREE.Vector3[] = [];
const voxelPhases: number[] = [];
const dummyMatrix = new THREE.Object3D();

// Dynamic weights for seamless morph transitions
const weights = { tips: 1, vision: 0, assist: 0 };

let pointerNx = 0;
let pointerNy = 0;
let smoothNx = 0;
let smoothNy = 0;

function onPointerMove(e: PointerEvent): void {
  if (e.pointerType === 'touch' || !hostRef.value) return;
  const rect = hostRef.value.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;
  pointerNx = Math.max(-1, Math.min(1, ((e.clientX - rect.left) / rect.width) * 2 - 1));
  pointerNy = Math.max(-1, Math.min(1, ((e.clientY - rect.top) / rect.height) * 2 - 1));
}

function onPointerLeave(): void {
  pointerNx = 0;
  pointerNy = 0;
}

function createTokenTexture(): THREE.CanvasTexture {
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 2, size / 2, size / 2, size / 2);
    grad.addColorStop(0, 'rgba(255, 255, 255, 1)');
    grad.addColorStop(0.35, 'rgba(204, 251, 241, 0.95)');
    grad.addColorStop(0.7, 'rgba(13, 148, 136, 0.45)');
    grad.addColorStop(1, 'rgba(38, 120, 197, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function setGroupOpacity(group: THREE.Object3D, alpha: number): void {
  group.visible = alpha > 0.015;
  group.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.LineSegments | THREE.LineLoop;
    const mat = anyObj.material;
    if (!mat) return;
    const mats = Array.isArray(mat) ? mat : [mat];
    for (const m of mats) {
      const baseOp = typeof m.userData.baseOpacity === 'number' ? m.userData.baseOpacity : 1;
      m.opacity = baseOp * alpha;
    }
  });
}

function buildTipsGeodesic(): THREE.Group {
  const group = new THREE.Group();

  const icoGeo = new THREE.IcosahedronGeometry(1.78, 2);
  const wireGeo = new THREE.WireframeGeometry(icoGeo);
  const wireMat = new THREE.LineBasicMaterial({
    color: 0x2678c5,
    transparent: true,
    opacity: 0.78,
  });
  wireMat.userData.baseOpacity = 0.78;
  group.add(new THREE.LineSegments(wireGeo, wireMat));

  const coreMat = new THREE.MeshStandardMaterial({
    color: 0x2678c5,
    roughness: 0.35,
    metalness: 0.15,
    transparent: true,
    opacity: 0.14,
  });
  coreMat.userData.baseOpacity = 0.14;
  group.add(new THREE.Mesh(icoGeo, coreMat));

  // Vertex telemetry beacons
  const posAttr = icoGeo.getAttribute('position');
  const uniqueMap = new Map<string, THREE.Vector3>();
  for (let i = 0; i < posAttr.count; i += 1) {
    const vx = posAttr.getX(i);
    const vy = posAttr.getY(i);
    const vz = posAttr.getZ(i);
    const key = `${vx.toFixed(2)}_${vy.toFixed(2)}_${vz.toFixed(2)}`;
    if (!uniqueMap.has(key)) {
      uniqueMap.set(key, new THREE.Vector3(vx, vy, vz));
    }
  }
  const pts = Array.from(uniqueMap.values());
  const ptsGeo = new THREE.BufferGeometry().setFromPoints(pts);
  const ptsMat = new THREE.PointsMaterial({
    color: 0x38bdf8,
    size: 0.11,
    transparent: true,
    opacity: 0.95,
  });
  ptsMat.userData.baseOpacity = 0.95;
  group.add(new THREE.Points(ptsGeo, ptsMat));

  // Precision equatorial telemetry ring
  const ringPts = Array.from({ length: 96 }, (_, i) => {
    const a = (i / 96) * Math.PI * 2;
    return new THREE.Vector3(Math.cos(a) * 2.32, 0, Math.sin(a) * 2.32);
  });
  const ringMat = new THREE.LineBasicMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.55,
  });
  ringMat.userData.baseOpacity = 0.55;
  const eqRing = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(ringPts), ringMat);
  eqRing.rotation.z = 0.32;
  group.add(eqRing);

  return group;
}

function buildVisionVoxelMatrix(): THREE.Group {
  const group = new THREE.Group();

  // Sample 3D cubic lattice and pick the EXACT 506 voxels closest to spherical shell radius 1.62
  const candidates: Array<{ pos: THREE.Vector3; shellDist: number }> = [];
  const step = 0.285;
  const range = 7;
  const targetRadius = 1.62;

  for (let x = -range; x <= range; x += 1) {
    for (let y = -range; y <= range; y += 1) {
      for (let z = -range; z <= range; z += 1) {
        const px = x * step;
        const py = y * step;
        const pz = z * step;
        const r = Math.sqrt(px * px + py * py + pz * pz);
        if (r >= 1.12 && r <= 2.02) {
          candidates.push({
            pos: new THREE.Vector3(px, py, pz),
            shellDist: Math.abs(r - targetRadius),
          });
        }
      }
    }
  }

  candidates.sort((a, b) => a.shellDist - b.shellDist);
  const EXACT_VOXEL_COUNT = 506;
  const chosen = candidates.slice(0, EXACT_VOXEL_COUNT);

  voxelBasePositions.length = 0;
  voxelPhases.length = 0;

  const cubeGeo = new THREE.BoxGeometry(0.185, 0.185, 0.185);
  const cubeMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    roughness: 0.32,
    metalness: 0.25,
    transparent: true,
    opacity: 0.94,
  });
  cubeMat.userData.baseOpacity = 0.94;

  voxelInstanced = new THREE.InstancedMesh(cubeGeo, cubeMat, chosen.length);

  const cIndigo = new THREE.Color(0x4f46e5);
  const cViolet = new THREE.Color(0x6366f1);
  const cSlate = new THREE.Color(0x475569);
  const cIce = new THREE.Color(0xc7d2fe);

  chosen.forEach((item, idx) => {
    voxelBasePositions.push(item.pos);
    voxelPhases.push(idx * 0.17);

    dummyMatrix.position.copy(item.pos);
    dummyMatrix.scale.set(1, 1, 1);
    dummyMatrix.updateMatrix();
    voxelInstanced!.setMatrixAt(idx, dummyMatrix.matrix);

    const mix = (item.pos.y + 1.8) / 3.6;
    const col =
      idx % 5 === 0
        ? cSlate.clone().lerp(cIce, 0.35)
        : cIndigo.clone().lerp(cViolet, Math.max(0, Math.min(1, mix)));
    voxelInstanced!.setColorAt(idx, col);
  });

  voxelInstanced.instanceMatrix.needsUpdate = true;
  if (voxelInstanced.instanceColor) voxelInstanced.instanceColor.needsUpdate = true;
  group.add(voxelInstanced);

  // Subtle optical scan plane ring sweeping vertically through the voxel matrix
  const scanMat = new THREE.MeshBasicMaterial({
    color: 0x4f46e5,
    transparent: true,
    opacity: 0.22,
    side: THREE.DoubleSide,
  });
  scanMat.userData.baseOpacity = 0.22;
  scanRing = new THREE.Mesh(new THREE.RingGeometry(1.72, 2.08, 64), scanMat);
  scanRing.rotation.x = Math.PI / 2;
  group.add(scanRing);

  return group;
}

function buildAssistTokenCloud(): THREE.Group {
  const group = new THREE.Group();

  const TOKEN_COUNT = 420;
  const positions = new Float32Array(TOKEN_COUNT * 3);
  const colors = new Float32Array(TOKEN_COUNT * 3);
  const pts: THREE.Vector3[] = [];

  const cEmerald = new THREE.Color(0x0d9488);
  const cTeal = new THREE.Color(0x14b8a6);
  const cBlue = new THREE.Color(0x2678c5);

  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < TOKEN_COUNT; i += 1) {
    const y = 1 - (i / (TOKEN_COUNT - 1)) * 2;
    const radiusAtY = Math.sqrt(Math.max(0, 1 - y * y));
    const theta = goldenAngle * i;
    const shellJitter = 1.62 + Math.sin(i * 1.7) * 0.22;

    const px = Math.cos(theta) * radiusAtY * shellJitter;
    const py = y * shellJitter;
    const pz = Math.sin(theta) * radiusAtY * shellJitter;

    positions[i * 3] = px;
    positions[i * 3 + 1] = py;
    positions[i * 3 + 2] = pz;
    pts.push(new THREE.Vector3(px, py, pz));

    const col = cEmerald
      .clone()
      .lerp(cTeal, (y + 1) * 0.45)
      .lerp(cBlue, (i % 7) / 14);
    colors[i * 3] = col.r;
    colors[i * 3 + 1] = col.g;
    colors[i * 3 + 2] = col.b;
  }

  const ptsGeo = new THREE.BufferGeometry();
  ptsGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  ptsGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const ptsMat = new THREE.PointsMaterial({
    size: 0.17,
    map: createTokenTexture(),
    vertexColors: true,
    transparent: true,
    opacity: 0.96,
    depthWrite: false,
  });
  ptsMat.userData.baseOpacity = 0.96;
  group.add(new THREE.Points(ptsGeo, ptsMat));

  // Semantic local-LLM edges connecting nearby token nodes
  const edgePositions: number[] = [];
  for (let i = 0; i < TOKEN_COUNT; i += 2) {
    const a = pts[i];
    let links = 0;
    for (let j = i + 1; j < TOKEN_COUNT && links < 2; j += 3) {
      const b = pts[j];
      if (a.distanceTo(b) < 0.72) {
        edgePositions.push(a.x, a.y, a.z, b.x, b.y, b.z);
        links += 1;
      }
    }
  }
  const edgeGeo = new THREE.BufferGeometry();
  edgeGeo.setAttribute('position', new THREE.Float32BufferAttribute(edgePositions, 3));
  const edgeMat = new THREE.LineBasicMaterial({
    color: 0x0d9488,
    transparent: true,
    opacity: 0.28,
  });
  edgeMat.userData.baseOpacity = 0.28;
  group.add(new THREE.LineSegments(edgeGeo, edgeMat));

  // Inner air-gapped security boundary core
  const innerShellMat = new THREE.MeshStandardMaterial({
    color: 0x0d9488,
    wireframe: true,
    transparent: true,
    opacity: 0.2,
  });
  innerShellMat.userData.baseOpacity = 0.2;
  group.add(new THREE.Mesh(new THREE.OctahedronGeometry(0.86, 1), innerShellMat));

  return group;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.LineSegments;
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

function initThree(): void {
  const mount = canvasMountRef.value;
  if (!mount) return;

  if (!detectWebGLSupport()) {
    webglSupported.value = false;
    return;
  }

  try {
    const width = Math.max(1, mount.clientWidth || 560);
    const height = Math.max(1, mount.clientHeight || 480);

    scene = new THREE.Scene();
    scene.background = null;

    camera = new THREE.PerspectiveCamera(38, width / height, 0.1, 50);
    camera.position.set(0, 0.2, 6.2);
    camera.lookAt(0, 0, 0);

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

    // Clean MNC Studio Lighting
    scene.add(new THREE.AmbientLight(0xffffff, 1.15));
    const keyLight = new THREE.DirectionalLight(0xf8fafc, 1.45);
    keyLight.position.set(4, 6, 5);
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.85);
    rimLight.position.set(-5, -3, -4);
    scene.add(rimLight);

    morphRoot = new THREE.Group();
    scene.add(morphRoot);

    tipsGroup = buildTipsGeodesic();
    visionGroup = buildVisionVoxelMatrix();
    assistGroup = buildAssistTokenCloud();

    morphRoot.add(tipsGroup);
    morphRoot.add(visionGroup);
    morphRoot.add(assistGroup);

    // Initialize weights to current active product
    weights.tips = props.activeProduct === 'i-tips' ? 1 : 0;
    weights.vision = props.activeProduct === 'i-vision' ? 1 : 0;
    weights.assist = props.activeProduct === 'i-assist' ? 1 : 0;
    setGroupOpacity(tipsGroup, weights.tips);
    setGroupOpacity(visionGroup, weights.vision);
    setGroupOpacity(assistGroup, weights.assist);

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

    const clock = new THREE.Clock();
    const reduced = prefersReducedMotionNow();
    let prevElapsed = 0;

    const animate = () => {
      if (disposed) return;
      rafId = window.requestAnimationFrame(animate);
      if (!isVisible || !renderer || !scene || !camera || !morphRoot) return;

      const elapsed = clock.getElapsedTime();
      const dt = Math.min(0.05, Math.max(0.001, elapsed - prevElapsed));
      prevElapsed = elapsed;

      const targetTips = props.activeProduct === 'i-tips' ? 1 : 0;
      const targetVision = props.activeProduct === 'i-vision' ? 1 : 0;
      const targetAssist = props.activeProduct === 'i-assist' ? 1 : 0;

      const morphSpeed = reduced ? 1 : 1 - Math.exp(-dt * 5.6);
      weights.tips += (targetTips - weights.tips) * morphSpeed;
      weights.vision += (targetVision - weights.vision) * morphSpeed;
      weights.assist += (targetAssist - weights.assist) * morphSpeed;

      const damp = 1 - Math.exp(-dt * 4.5);
      smoothNx += (pointerNx - smoothNx) * damp;
      smoothNy += (pointerNy - smoothNy) * damp;

      if (!reduced) {
        const scrollYaw = props.scrubProgress * Math.PI * 1.4;
        morphRoot.rotation.y = elapsed * 0.22 + scrollYaw + smoothNx * 0.45;
        morphRoot.rotation.x = 0.16 + smoothNy * 0.32;
      }

      if (tipsGroup) {
        const s = 0.72 + weights.tips * 0.28;
        tipsGroup.scale.setScalar(s);
        tipsGroup.rotation.z = elapsed * 0.08;
        setGroupOpacity(tipsGroup, weights.tips);
      }

      if (visionGroup) {
        const s = 0.72 + weights.vision * 0.28;
        visionGroup.scale.setScalar(s);
        setGroupOpacity(visionGroup, weights.vision);

        if (weights.vision > 0.02 && voxelInstanced && !reduced) {
          const scanY = Math.sin(elapsed * 1.45) * 1.65;
          if (scanRing) {
            scanRing.position.y = scanY;
          }
          for (let i = 0; i < voxelBasePositions.length; i += 1) {
            const base = voxelBasePositions[i];
            const distScan = Math.abs(base.y - scanY);
            const boost = distScan < 0.34 ? 1 + (0.34 - distScan) * 0.85 : 1;
            const radialPulse = 1 + Math.sin(elapsed * 2.1 + voxelPhases[i]) * 0.028;
            dummyMatrix.position.set(
              base.x * radialPulse,
              base.y * radialPulse,
              base.z * radialPulse,
            );
            dummyMatrix.scale.setScalar(boost);
            dummyMatrix.updateMatrix();
            voxelInstanced.setMatrixAt(i, dummyMatrix.matrix);
          }
          voxelInstanced.instanceMatrix.needsUpdate = true;
        }
      }

      if (assistGroup) {
        const s = 0.72 + weights.assist * 0.28;
        assistGroup.scale.setScalar(s);
        assistGroup.rotation.y = -elapsed * 0.14;
        setGroupOpacity(assistGroup, weights.assist);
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
  voxelBasePositions.length = 0;
  voxelPhases.length = 0;
});
</script>

<template>
  <div
    ref="hostRef"
    class="relative w-full h-[420px] sm:h-[470px] lg:h-[520px] xl:h-[550px] rounded-[24px] bg-white border border-[#E2E8F0] shadow-[0_22px_54px_-28px_rgba(15,23,42,0.16)] overflow-hidden select-none"
    @pointermove="onPointerMove"
    @pointerleave="onPointerLeave"
  >
    <!-- Crisp Architectural Coordinate Grid Backdrop -->
    <div
      class="pointer-events-none absolute inset-0 opacity-70"
      style="
        background-image:
          linear-gradient(to right, rgba(226, 232, 240, 0.75) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(226, 232, 240, 0.75) 1px, transparent 1px);
        background-size: 40px 40px;
      "
      aria-hidden="true"
    />

    <!-- Soft Pillar-Tinted Radial Depth Halo -->
    <div
      class="pointer-events-none absolute inset-0 transition-all duration-500"
      :style="{
        background: `radial-gradient(circle at 50% 50%, ${activeHud.accentSoft} 0%, rgba(244, 247, 251, 0) 64%)`,
      }"
      aria-hidden="true"
    />

    <!-- Precision Corner Engineering Crosshairs (+) -->
    <span class="pointer-events-none absolute top-3.5 left-4 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute top-3.5 right-4 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute bottom-3.5 left-4 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute bottom-3.5 right-4 font-mono text-xs text-[#94A3B8]" aria-hidden="true">+</span>

    <!-- Top Live Monospace HUD Bar -->
    <div class="absolute top-4 inset-x-8 z-10 flex items-center justify-between gap-3 pointer-events-none">
      <div class="inline-flex items-center gap-2 rounded-full bg-white/90 backdrop-blur-md border border-[#E2E8F0] px-3 py-1 font-mono text-[10.5px] font-semibold uppercase tracking-[0.14em] text-[#0F172A] shadow-sm">
        <span
          class="w-2 h-2 rounded-full transition-colors duration-300"
          :style="{ backgroundColor: activeHud.accentHex }"
          aria-hidden="true"
        />
        <span>{{ activeHud.hudTitle }}</span>
      </div>

      <span
        class="hidden sm:inline-flex items-center rounded-full bg-[#F4F7FB]/90 border border-[#E2E8F0] px-2.5 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.12em]"
        :style="{ color: activeHud.accentHex }"
      >
        {{ activeHud.hudTag }}
      </span>
    </div>

    <!-- Live WebGL Morphing 3D Canvas -->
    <div
      v-if="webglSupported"
      ref="canvasMountRef"
      class="relative z-[2] w-full h-full"
    />

    <!-- Crisp SVG Geometric Fallback When WebGL Unavailable -->
    <div
      v-else
      class="relative z-[2] w-full h-full flex items-center justify-center p-12"
    >
      <svg viewBox="0 0 260 260" class="w-56 h-56" fill="none" aria-hidden="true">
        <circle cx="130" cy="130" r="96" :stroke="activeHud.accentHex" stroke-width="1.5" stroke-dasharray="5 5" />
        <polygon points="130,36 212,84 212,176 130,224 48,176 48,84" :stroke="activeHud.accentHex" stroke-width="1.6" />
        <circle cx="130" cy="130" r="42" :stroke="activeHud.accentHex" stroke-width="1.2" opacity="0.55" />
      </svg>
    </div>

    <!-- Bottom Technical HUD Footer Strip -->
    <div class="absolute bottom-4 inset-x-8 z-10 flex items-center justify-between gap-3 pointer-events-none font-mono text-[10px] uppercase tracking-[0.14em] text-[#475569]">
      <span class="truncate">{{ activeHud.detailLine }}</span>
      <span class="shrink-0 tabular-nums font-semibold text-[#0F172A]">
        {{ activeHud.index }} / 03
      </span>
    </div>
  </div>
</template>
