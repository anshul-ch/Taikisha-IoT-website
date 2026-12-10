<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import * as THREE from 'three';
import {
  detectWebGLSupport,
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
    hudTitle: '01 · HOLOGRAPHIC SCADA TWIN',
    hudTag: 'OPC-UA · LIVE OEE 94.2%',
    accentHex: '#2678C5',
    accentSoft: 'rgba(38, 120, 197, 0.11)',
    detailLine: 'PLANT CAD BLUEPRINT · 3-PANEL LIVE HMI VISOR · FIBER UPLINKS',
  },
  'i-vision': {
    index: '02',
    hudTitle: '02 · MACHINE-VISION RIG',
    hudTag: 'AI STUDIO · MULTI-CAM',
    accentHex: '#4F46E5',
    accentSoft: 'rgba(79, 70, 229, 0.11)',
    detailLine: 'SCAN FRUSTUM · 3D BOUNDING BOX · NEURAL INFERENCE PLANES',
  },
  'i-assist': {
    index: '03',
    hudTitle: '03 · NEURAL VOICE & CHAT CORE',
    hudTag: '100% LOCAL · ZERO CLOUD',
    accentHex: '#0D9488',
    accentSoft: 'rgba(13, 148, 136, 0.11)',
    detailLine: 'BREATHING VOICE ORB · HEX AIR-GAP SHIELD · EN / हि / 日本語 LOOP',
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
let visionGroup: THREE.Group | null = null;
let assistGroup: THREE.Group | null = null;

// ============================================================================
// MODEL 02 · i-Vision (Machine-Vision Camera Rig) Animated Refs
// ============================================================================
let visionPartGroup: THREE.Group | null = null;
let visionBBox: THREE.LineSegments | null = null;
let visionScanPlane: THREE.Mesh | null = null;
const visionNeuralPlanes: THREE.Mesh[] = [];
const visionConveyorRollers: THREE.Mesh[] = [];

// ============================================================================
// MODEL 03 · i-Assist (Breathing Neural Voice Orb + Conversation Loop) Refs
// ============================================================================
let assistOrbUniforms: {
  uTime: { value: number };
  uOpacity: { value: number };
  uActivity: { value: number };
} | null = null;
let assistOrbMesh: THREE.Mesh | null = null;
let assistHexOuterRing: THREE.LineLoop | null = null;
const assistEqBars: Array<{ mesh: THREE.Mesh; phase: number }> = [];

interface AssistConvoCard {
  group: THREE.Group;
  shimmerMat: THREE.LineBasicMaterial;
  eqBars: THREE.Mesh[];
  arcLine: THREE.Line;
  arcCurve: THREE.CatmullRomCurve3;
  packetSprite: THREE.Sprite;
  angleOffset: number;
  radius: number;
  baseY: number;
  loopPhase: number;
}
const assistConvoCards: AssistConvoCard[] = [];

// Smooth cross-fade morph weights (i-Vision & i-Assist)
const weights = { vision: 0, assist: 0 };

// Interactive cursor tilt + drag orbit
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

function onPointerDown(e: PointerEvent): void {
  if (e.button !== 0) return;
  isDragging = true;
  dragLastX = e.clientX;
  dragLastY = e.clientY;
}

function onPointerMove(e: PointerEvent): void {
  if (!hostRef.value) return;
  const rect = hostRef.value.getBoundingClientRect();
  if (rect.width > 0 && rect.height > 0 && e.pointerType !== 'touch') {
    pointerNx = Math.max(-1, Math.min(1, ((e.clientX - rect.left) / rect.width) * 2 - 1));
    pointerNy = Math.max(-1, Math.min(1, ((e.clientY - rect.top) / rect.height) * 2 - 1));
  }
  if (isDragging) {
    const dx = e.clientX - dragLastX;
    const dy = e.clientY - dragLastY;
    dragLastX = e.clientX;
    dragLastY = e.clientY;
    dragYaw += dx * 0.009;
    dragPitch = Math.max(-0.42, Math.min(0.42, dragPitch + dy * 0.006));
  }
}

function onPointerUp(): void {
  isDragging = false;
}

function onPointerLeave(): void {
  isDragging = false;
  pointerNx = 0;
  pointerNy = 0;
}

function registerOpacity<T extends THREE.Material>(mat: T, baseOpacity: number): T {
  mat.transparent = true;
  mat.opacity = baseOpacity;
  mat.userData.baseOpacity = baseOpacity;
  return mat;
}

function setGroupOpacity(group: THREE.Object3D, alpha: number): void {
  group.visible = alpha > 0.015;
  group.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.Line | THREE.LineSegments | THREE.LineLoop | THREE.Sprite;
    const mat = anyObj.material;
    if (!mat) return;
    const mats = Array.isArray(mat) ? mat : [mat];
    for (const m of mats) {
      if ((m as THREE.ShaderMaterial).isShaderMaterial) continue;
      const baseOp = typeof m.userData.baseOpacity === 'number' ? m.userData.baseOpacity : 1;
      m.opacity = baseOp * alpha;
    }
  });
}

function addBoxWithEdges(
  parent: THREE.Object3D,
  w: number,
  h: number,
  d: number,
  x: number,
  y: number,
  z: number,
  fillColor: number,
  fillOpacity: number,
  edgeColor: number,
  edgeOpacity = 0.7,
): THREE.Mesh {
  const geo = new THREE.BoxGeometry(w, h, d);
  const mat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: fillColor, roughness: 0.32, metalness: 0.24 }),
    fillOpacity,
  );
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.set(x, y, z);
  parent.add(mesh);

  const edgeMat = registerOpacity(new THREE.LineBasicMaterial({ color: edgeColor }), edgeOpacity);
  mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo), edgeMat));
  return mesh;
}

function createSoftGlowTexture(inner: string, mid: string, outer: string): THREE.CanvasTexture {
  const size = 96;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const grad = ctx.createRadialGradient(size / 2, size / 2, 2, size / 2, size / 2, size / 2);
    grad.addColorStop(0, inner);
    grad.addColorStop(0.35, mid);
    grad.addColorStop(0.7, outer);
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function getMaxAnisotropy(): number {
  return renderer ? Math.max(4, renderer.capabilities.getMaxAnisotropy()) : 8;
}

/**
 * MODEL 02 · i-Vision (Machine-Vision Camera & Detection Rig)
 */
function buildVisionCameraRig(): THREE.Group {
  const group = new THREE.Group();
  group.position.y = -0.22;
  group.rotation.y = -Math.PI * 0.2;

  visionNeuralPlanes.length = 0;
  visionConveyorRollers.length = 0;

  addBoxWithEdges(group, 4.3, 0.18, 1.38, 0, -0.68, 0.15, 0xe2e8f0, 0.96, 0x64748b, 0.55);
  addBoxWithEdges(group, 4.3, 0.12, 0.08, 0, -0.53, 0.8, 0x0f172a, 0.9, 0x4f46e5, 0.5);
  addBoxWithEdges(group, 4.3, 0.12, 0.08, 0, -0.53, -0.5, 0x0f172a, 0.9, 0x4f46e5, 0.5);

  const rollerGeo = new THREE.CylinderGeometry(0.065, 0.065, 1.18, 14);
  const rollerMat = registerOpacity(
    new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.35, metalness: 0.55 }),
    0.92,
  );
  for (let i = -5; i <= 5; i += 1) {
    const roller = new THREE.Mesh(rollerGeo, rollerMat);
    roller.rotation.x = Math.PI / 2;
    roller.position.set(i * 0.38, -0.56, 0.15);
    group.add(roller);
    visionConveyorRollers.push(roller);
  }

  visionPartGroup = new THREE.Group();
  visionPartGroup.position.set(0, -0.26, 0.15);
  group.add(visionPartGroup);

  addBoxWithEdges(visionPartGroup, 0.78, 0.44, 0.62, 0, 0, 0, 0x1e293b, 0.95, 0x94a3b8, 0.6);
  addBoxWithEdges(visionPartGroup, 0.42, 0.16, 0.38, 0, 0.28, 0, 0x334155, 0.95, 0xc7d2fe, 0.65);

  const bboxGeo = new THREE.EdgesGeometry(new THREE.BoxGeometry(0.98, 0.74, 0.82));
  const bboxMat = registerOpacity(new THREE.LineBasicMaterial({ color: 0x4f46e5 }), 0.96);
  visionBBox = new THREE.LineSegments(bboxGeo, bboxMat);
  visionBBox.position.y = 0.08;
  visionPartGroup.add(visionBBox);

  addBoxWithEdges(group, 0.18, 2.35, 0.18, -1.42, 0.48, -0.56, 0x334155, 0.95, 0x64748b, 0.55);
  addBoxWithEdges(group, 1.62, 0.14, 0.18, -0.68, 1.58, -0.56, 0x334155, 0.95, 0x64748b, 0.55);
  addBoxWithEdges(group, 0.16, 0.14, 0.78, 0, 1.58, -0.2, 0x334155, 0.95, 0x64748b, 0.55);

  addBoxWithEdges(group, 0.58, 0.42, 0.54, 0, 1.38, 0.15, 0x0f172a, 0.98, 0x4f46e5, 0.9);
  const lensMesh = new THREE.Mesh(
    new THREE.CylinderGeometry(0.18, 0.22, 0.24, 24),
    registerOpacity(
      new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.2, metalness: 0.7 }),
      0.98,
    ),
  );
  lensMesh.position.set(0, 1.07, 0.15);
  group.add(lensMesh);

  const lensRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.18, 0.025, 10, 28),
    registerOpacity(new THREE.MeshBasicMaterial({ color: 0x6366f1 }), 0.96),
  );
  lensRing.rotation.x = Math.PI / 2;
  lensRing.position.set(0, 0.95, 0.15);
  group.add(lensRing);

  const frustumGeo = new THREE.ConeGeometry(1.06, 1.52, 4, 1, true);
  const frustum = new THREE.Mesh(
    frustumGeo,
    registerOpacity(
      new THREE.MeshBasicMaterial({ color: 0x4f46e5, side: THREE.DoubleSide, depthWrite: false }),
      0.15,
    ),
  );
  frustum.position.set(0, 0.2, 0.15);
  frustum.rotation.y = Math.PI / 4;
  group.add(frustum);

  const frustumEdges = new THREE.LineSegments(
    new THREE.EdgesGeometry(frustumGeo),
    registerOpacity(new THREE.LineBasicMaterial({ color: 0x6366f1 }), 0.8),
  );
  frustumEdges.position.copy(frustum.position);
  frustumEdges.rotation.copy(frustum.rotation);
  group.add(frustumEdges);

  visionScanPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(1.26, 1.06),
    registerOpacity(
      new THREE.MeshBasicMaterial({ color: 0x818cf8, side: THREE.DoubleSide, depthWrite: false }),
      0.24,
    ),
  );
  visionScanPlane.rotation.x = Math.PI / 2;
  visionScanPlane.position.set(0, 0.25, 0.15);
  group.add(visionScanPlane);

  for (let i = 0; i < 3; i += 1) {
    const planeGeo = new THREE.PlaneGeometry(0.86, 0.62);
    const plane = new THREE.Mesh(
      planeGeo,
      registerOpacity(
        new THREE.MeshBasicMaterial({
          color: i === 2 ? 0x38bdf8 : 0x4f46e5,
          side: THREE.DoubleSide,
          depthWrite: false,
        }),
        0.16 + i * 0.05,
      ),
    );
    plane.position.set(1.42 + i * 0.24, 0.92 + i * 0.18, -0.32 + i * 0.14);
    plane.rotation.y = -0.45;
    plane.add(
      new THREE.LineSegments(
        new THREE.EdgesGeometry(planeGeo),
        registerOpacity(
          new THREE.LineBasicMaterial({ color: i === 2 ? 0x38bdf8 : 0x6366f1 }),
          0.85,
        ),
      ),
    );
    group.add(plane);
    visionNeuralPlanes.push(plane);
  }

  return group;
}

function createHexAirGapBadgeTexture(): THREE.CanvasTexture {
  const size = 384;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, size, size);
    const cx = size / 2;
    const cy = size / 2;

    // Crisp Hexagon fill
    ctx.beginPath();
    for (let i = 0; i < 6; i += 1) {
      const a = (i / 6) * Math.PI * 2 - Math.PI / 6;
      const x = cx + Math.cos(a) * 168;
      const y = cy + Math.sin(a) * 168;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
    ctx.fillStyle = '#0B111E';
    ctx.fill();
    ctx.lineWidth = 6;
    ctx.strokeStyle = '#0D9488';
    ctx.stroke();

    // Inner glowing hex ring
    ctx.beginPath();
    for (let i = 0; i < 6; i += 1) {
      const a = (i / 6) * Math.PI * 2 - Math.PI / 6;
      const x = cx + Math.cos(a) * 142;
      const y = cy + Math.sin(a) * 142;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.65)';
    ctx.stroke();

    // Crisp minimalist shield / lock emblem
    ctx.strokeStyle = '#14B8A6';
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.arc(cx, cy - 34, 24, Math.PI, 0);
    ctx.stroke();
    ctx.fillStyle = '#0D9488';
    ctx.fillRect(cx - 34, cy - 34, 68, 52);
    ctx.fillStyle = '#F8FAFC';
    ctx.beginPath();
    ctx.arc(cx, cy - 10, 7.5, 0, Math.PI * 2);
    ctx.fill();

    // High-contrast On-Premise Badge Text
    ctx.fillStyle = '#F8FAFC';
    ctx.font = '600 22px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('100% LOCAL', cx, cy + 56);
    ctx.fillStyle = '#38BDF8';
    ctx.font = '500 18px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText('ZERO CLOUD', cx, cy + 84);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

function createMultilingualChatCardTexture(
  langTag: string,
  phrase: string,
  responsePreview: string,
  accentHex: string,
): THREE.CanvasTexture {
  const w = 1024;
  const h = 448;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, w, h);

    const r = 48;
    ctx.beginPath();
    ctx.moveTo(r + 14, 18);
    ctx.lineTo(w - r - 14, 18);
    ctx.quadraticCurveTo(w - 14, 18, w - 14, r + 18);
    ctx.lineTo(w - 14, h - r - 40);
    ctx.quadraticCurveTo(w - 14, h - 40, w - r - 14, h - 40);
    ctx.lineTo(r + 14, h - 40);
    ctx.quadraticCurveTo(14, h - 40, 14, h - r - 40);
    ctx.lineTo(14, r + 18);
    ctx.quadraticCurveTo(14, 18, r + 14, 18);
    ctx.closePath();

    ctx.fillStyle = '#FFFFFF';
    ctx.fill();
    ctx.lineWidth = 8;
    ctx.strokeStyle = accentHex;
    ctx.stroke();

    // Language badge top-left
    ctx.fillStyle = `${accentHex}1F`;
    ctx.fillRect(52, 52, 410, 68);
    ctx.beginPath();
    ctx.arc(88, 86, 12, 0, Math.PI * 2);
    ctx.fillStyle = accentHex;
    ctx.fill();

    ctx.fillStyle = accentHex;
    ctx.font = '600 32px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(langTag, 118, 88);

    ctx.fillStyle = '#475569';
    ctx.font = '500 28px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText('ON-PREMISE', w - 56, 88);

    // Operator query prompt
    ctx.fillStyle = '#0F172A';
    ctx.font = '700 58px "Plus Jakarta Sans", "Noto Sans Devanagari", "Noto Sans JP", system-ui, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText(phrase, 56, 214);

    // AI response shimmer preview line
    ctx.fillStyle = '#0D9488';
    ctx.font = '600 32px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(responsePreview, 56, 316);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = getMaxAnisotropy();
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

/**
 * MODEL 03 · i-Assist (Organic Breathing Shader Neural Voice Orb + Hex Air-Gap Pedestal + Live Conversation Loop)
 */
function buildAssistNeuralVoiceCore(): THREE.Group {
  const group = new THREE.Group();
  group.position.y = -0.16;

  assistEqBars.length = 0;
  assistConvoCards.length = 0;

  const orbCenterY = 0.28;

  // 1. Organic Breathing Vertex-Displaced GLSL Shader Neural Voice Orb (#0D9488 Emerald/Teal + #2678C5 Taikisha Blue)
  assistOrbUniforms = {
    uTime: { value: 0 },
    uOpacity: { value: 1 },
    uActivity: { value: 0.2 },
  };

  const orbGeo = new THREE.IcosahedronGeometry(0.84, 5);
  const orbShaderMat = new THREE.ShaderMaterial({
    uniforms: assistOrbUniforms,
    transparent: true,
    depthWrite: true,
    vertexShader: `
      uniform float uTime;
      uniform float uActivity;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      varying float vDisp;

      void main() {
        vec3 p = position;
        float t = uTime * (1.35 + uActivity * 0.9);
        float wave1 = sin(p.x * 3.8 + t) * cos(p.y * 3.4 - t * 0.85);
        float wave2 = sin(p.z * 4.4 - t * 1.15) * cos((p.x + p.y) * 2.6 + t * 0.6);
        float disp = (wave1 * 0.55 + wave2 * 0.45) * (0.075 + uActivity * 0.065);
        vec3 displaced = p + normal * disp;

        vDisp = disp;
        vec4 mvPosition = modelViewMatrix * vec4(displaced, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vViewDir = normalize(-mvPosition.xyz);
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform float uOpacity;
      uniform float uActivity;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      varying float vDisp;

      void main() {
        float fresnel = pow(1.0 - max(dot(vNormal, vViewDir), 0.0), 2.35);
        float blend = clamp(0.5 + vDisp * 6.5 + sin(uTime * 0.9) * 0.14, 0.0, 1.0);

        vec3 emerald = vec3(0.051, 0.580, 0.533);   // #0D9488
        vec3 brandBlue = vec3(0.149, 0.471, 0.773); // #2678C5
        vec3 skyRim = vec3(0.220, 0.741, 0.973);    // #38BDF8
        vec3 iceCore = vec3(0.85, 0.98, 0.96);

        vec3 baseCol = mix(brandBlue, emerald, blend);
        vec3 col = mix(baseCol, skyRim, fresnel * 0.82);
        col += iceCore * pow(fresnel, 3.2) * (0.55 + uActivity * 0.5);
        col += vec3(0.06, 0.18, 0.16) * uActivity;

        float alpha = (0.86 + fresnel * 0.14) * uOpacity;
        gl_FragColor = vec4(col, alpha);
      }
    `,
  });

  assistOrbMesh = new THREE.Mesh(orbGeo, orbShaderMat);
  assistOrbMesh.position.y = orbCenterY;
  group.add(assistOrbMesh);

  // Fine 48-Bar 3D Radial Audio-Equalizer Ring Encircling the Neural Voice Orb
  const EQ_BARS = 48;
  const eqGeo = new THREE.BoxGeometry(0.036, 1, 0.036);
  for (let i = 0; i < EQ_BARS; i += 1) {
    const angle = (i / EQ_BARS) * Math.PI * 2;
    const bar = new THREE.Mesh(
      eqGeo,
      registerOpacity(
        new THREE.MeshBasicMaterial({
          color: i % 3 === 0 ? 0x2678c5 : 0x0d9488,
          depthWrite: false,
        }),
        0.9,
      ),
    );
    bar.position.set(Math.cos(angle) * 1.24, orbCenterY, Math.sin(angle) * 1.24);
    bar.scale.y = 0.22;
    group.add(bar);
    assistEqBars.push({ mesh: bar, phase: i * 0.34 });
  }

  // 2. Low-Profile Glowing Hexagonal Air-Gap Local-Compute Pedestal ("100% LOCAL · ZERO CLOUD")
  const hexPedestalY = -0.96;
  const hexGeo = new THREE.CylinderGeometry(1.36, 1.46, 0.14, 6);
  const hexMesh = new THREE.Mesh(
    hexGeo,
    registerOpacity(
      new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.26, metalness: 0.34 }),
      0.98,
    ),
  );
  hexMesh.position.y = hexPedestalY;
  group.add(hexMesh);
  hexMesh.add(
    new THREE.LineSegments(
      new THREE.EdgesGeometry(hexGeo),
      registerOpacity(new THREE.LineBasicMaterial({ color: 0x0d9488 }), 0.92),
    ),
  );

  // Crisp 100% LOCAL · ZERO CLOUD Hex Badge Disc Resting on Pedestal Top
  const badgeDisc = new THREE.Mesh(
    new THREE.CircleGeometry(1.16, 6),
    registerOpacity(
      new THREE.MeshBasicMaterial({ map: createHexAirGapBadgeTexture() }),
      0.98,
    ),
  );
  badgeDisc.rotation.x = -Math.PI / 2;
  badgeDisc.rotation.z = Math.PI / 6;
  badgeDisc.position.y = hexPedestalY + 0.075;
  group.add(badgeDisc);

  // Outer Floating Hexagonal Air-Gap Shield Perimeter Ring
  const hexRingPts = Array.from({ length: 6 }, (_, i) => {
    const a = (i / 6) * Math.PI * 2;
    return new THREE.Vector3(Math.cos(a) * 1.72, 0, Math.sin(a) * 1.72);
  });
  assistHexOuterRing = new THREE.LineLoop(
    new THREE.BufferGeometry().setFromPoints(hexRingPts),
    registerOpacity(new THREE.LineBasicMaterial({ color: 0x0d9488 }), 0.72),
  );
  assistHexOuterRing.position.y = hexPedestalY + 0.08;
  group.add(assistHexOuterRing);

  // 3. Live Multilingual Prompt-to-Response Conversation Loop (3 Floating 3D-Tilted Cards + Bidirectional Signal Arcs)
  const cardsCfg = [
    {
      langTag: 'ENGLISH · VOICE',
      phrase: '"Check Line 2 OEE"',
      reply: '↳ OEE 94.2% · Booth A1 Nominal',
      accentHex: '#0D9488',
      accentNum: 0x0d9488,
      angle: -0.45,
      radius: 2.38,
      y: 1.08,
      loopPhase: 0.0,
    },
    {
      langTag: 'हिन्दी · CHAT',
      phrase: '"लाइन 2 की स्थिति?"',
      reply: '↳ सभी स्टेशन सक्रिय · 0 अलार्म',
      accentHex: '#2678C5',
      accentNum: 0x2678c5,
      angle: 1.65,
      radius: 2.38,
      y: 0.64,
      loopPhase: 0.33,
    },
    {
      langTag: '日本語 · VOICE',
      phrase: '"ライン稼働率を確認"',
      reply: '↳ 稼働率 94.2% · 正常稼働中',
      accentHex: '#0284C7',
      accentNum: 0x0284c7,
      angle: 3.75,
      radius: 2.38,
      y: 0.96,
      loopPhase: 0.66,
    },
  ];

  const cardGeo = new THREE.PlaneGeometry(2.02, 0.88);
  const shimmerFrameGeo = new THREE.EdgesGeometry(new THREE.PlaneGeometry(2.1, 0.96));
  const miniBarGeo = new THREE.BoxGeometry(0.048, 1, 0.025);
  const pktGlowTex = createSoftGlowTexture(
    'rgba(255,255,255,1)',
    'rgba(56,189,248,0.9)',
    'rgba(13,148,136,0.2)',
  );

  cardsCfg.forEach((cfg) => {
    const cardGroup = new THREE.Group();
    const tex = createMultilingualChatCardTexture(cfg.langTag, cfg.phrase, cfg.reply, cfg.accentHex);
    const mesh = new THREE.Mesh(
      cardGeo,
      registerOpacity(new THREE.MeshBasicMaterial({ map: tex, side: THREE.DoubleSide }), 0.98),
    );
    cardGroup.add(mesh);

    // Response shimmer highlight ring framing each card
    const shimmerMat = registerOpacity(new THREE.LineBasicMaterial({ color: 0x14b8a6 }), 0.45);
    const shimmerFrame = new THREE.LineSegments(shimmerFrameGeo, shimmerMat);
    shimmerFrame.position.z = 0.02;
    cardGroup.add(shimmerFrame);

    // 5 animated equalizer bars along bottom-right of card
    const eqBars: THREE.Mesh[] = [];
    for (let b = 0; b < 5; b += 1) {
      const bm = new THREE.Mesh(
        miniBarGeo,
        registerOpacity(new THREE.MeshBasicMaterial({ color: cfg.accentNum }), 0.92),
      );
      bm.position.set(0.5 + b * 0.09, -0.18, 0.03);
      bm.scale.y = 0.08;
      cardGroup.add(bm);
      eqBars.push(bm);
    }

    group.add(cardGroup);

    // Curved bidirectional signal arc linking card <-> central neural orb
    const initialCardPos = new THREE.Vector3(
      Math.cos(cfg.angle) * cfg.radius,
      cfg.y,
      Math.sin(cfg.angle) * cfg.radius,
    );
    const orbPos = new THREE.Vector3(0, orbCenterY, 0);
    const midPos = initialCardPos.clone().lerp(orbPos, 0.5);
    midPos.y += 0.45;
    const arcCurve = new THREE.CatmullRomCurve3([initialCardPos, midPos, orbPos]);
    const arcLine = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(arcCurve.getPoints(24)),
      registerOpacity(new THREE.LineBasicMaterial({ color: cfg.accentNum, depthWrite: false }), 0.52),
    );
    group.add(arcLine);

    const packetSprite = new THREE.Sprite(
      registerOpacity(
        new THREE.SpriteMaterial({
          map: pktGlowTex,
          color: 0x38bdf8,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        }),
        0.96,
      ),
    );
    packetSprite.scale.set(0.36, 0.36, 1);
    group.add(packetSprite);

    assistConvoCards.push({
      group: cardGroup,
      shimmerMat,
      eqBars,
      arcLine,
      arcCurve,
      packetSprite,
      angleOffset: cfg.angle,
      radius: cfg.radius,
      baseY: cfg.y,
      loopPhase: cfg.loopPhase,
    });
  });

  return group;
}

function disposeScene(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const anyObj = obj as THREE.Mesh | THREE.Points | THREE.Line | THREE.LineSegments | THREE.Sprite;
    if (anyObj.geometry) anyObj.geometry.dispose();
    const mat = anyObj.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        (m as THREE.SpriteMaterial | THREE.MeshBasicMaterial).map?.dispose();
        m.dispose();
      });
    } else if (mat) {
      (mat as THREE.SpriteMaterial | THREE.MeshBasicMaterial).map?.dispose();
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
    const width = Math.max(1, mount.clientWidth || 680);
    const height = Math.max(1, mount.clientHeight || 540);

    scene = new THREE.Scene();
    scene.background = null;

    camera = new THREE.PerspectiveCamera(35, width / height, 0.1, 60);
    camera.position.set(0, 1.9, 7.25);
    camera.lookAt(0, 0.18, 0);

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
    });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';

    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0xffffff, 1.25));
    const keyLight = new THREE.DirectionalLight(0xf8fafc, 1.45);
    keyLight.position.set(5, 8, 6);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0x38bdf8, 0.65);
    fillLight.position.set(-6, 3, -4);
    scene.add(fillLight);

    morphRoot = new THREE.Group();
    scene.add(morphRoot);

    visionGroup = buildVisionCameraRig();
    assistGroup = buildAssistNeuralVoiceCore();

    morphRoot.add(visionGroup);
    morphRoot.add(assistGroup);

    weights.vision = props.activeProduct === 'i-vision' ? 1 : 0;
    weights.assist = props.activeProduct === 'i-assist' ? 1 : 0;
    setGroupOpacity(visionGroup, weights.vision);
    setGroupOpacity(assistGroup, weights.assist);
    if (assistOrbUniforms) assistOrbUniforms.uOpacity.value = weights.assist;

    renderer.render(scene, camera);

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !camera || !renderer || !scene) return;
      const w = Math.max(1, Math.floor(entry.contentRect.width));
      const h = Math.max(1, Math.floor(entry.contentRect.height));
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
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
      if (
        !isVisible ||
        props.activeProduct === 'i-tips' ||
        !renderer ||
        !scene ||
        !camera ||
        !morphRoot
      ) {
        return;
      }

      const elapsed = clock.getElapsedTime();
      const dt = Math.min(0.05, Math.max(0.001, elapsed - prevElapsed));
      prevElapsed = elapsed;

      const targetVision = props.activeProduct === 'i-vision' ? 1 : 0;
      const targetAssist = props.activeProduct === 'i-assist' ? 1 : 0;

      const morphSpeed = reduced ? 1 : 1 - Math.exp(-dt * 5.8);
      weights.vision += (targetVision - weights.vision) * morphSpeed;
      weights.assist += (targetAssist - weights.assist) * morphSpeed;

      const damp = 1 - Math.exp(-dt * 5.0);
      smoothNx += (pointerNx - smoothNx) * damp;
      smoothNy += (pointerNy - smoothNy) * damp;
      smoothDragYaw += (dragYaw - smoothDragYaw) * damp;
      smoothDragPitch += (dragPitch - smoothDragPitch) * damp;

      if (!reduced) {
        morphRoot.rotation.y =
          Math.sin(elapsed * 0.28) * 0.13 + smoothNx * 0.3 + smoothDragYaw;
        morphRoot.rotation.x = smoothNy * 0.14 + smoothDragPitch;
      }

      // 02 · i-Vision Machine-Vision Animation
      if (visionGroup) {
        const s = 0.86 + weights.vision * 0.14;
        visionGroup.scale.setScalar(s);
        visionGroup.position.y = -0.22 - (1 - weights.vision) * 0.28;
        setGroupOpacity(visionGroup, weights.vision);

        if (weights.vision > 0.02 && !reduced) {
          const cycle = (elapsed * 0.22) % 1;
          const partX = -1.75 + cycle * 3.5;
          if (visionPartGroup) visionPartGroup.position.x = partX;
          const inScanZone = Math.abs(partX) < 0.88;
          if (visionBBox) {
            (visionBBox.material as THREE.LineBasicMaterial).opacity =
              (inScanZone ? 0.95 : 0.28) * weights.vision;
            visionBBox.scale.setScalar(inScanZone ? 1 + Math.sin(elapsed * 7) * 0.02 : 0.96);
          }
          if (visionScanPlane) {
            const scanU = 0.5 + Math.sin(elapsed * 2.4) * 0.5;
            visionScanPlane.position.y = -0.3 + scanU * 1.05;
            const planeScale = 0.32 + (1 - scanU) * 0.72;
            visionScanPlane.scale.set(planeScale, planeScale, 1);
          }
          visionConveyorRollers.forEach((r) => {
            r.rotation.z = -elapsed * 2.2;
          });
          visionNeuralPlanes.forEach((plane, idx) => {
            plane.position.y = 0.92 + idx * 0.18 + Math.sin(elapsed * 2.1 + idx * 0.85) * 0.05;
          });
        }
      }

      // 03 · i-Assist Organic Breathing Neural Voice Orb + Live Multilingual Conversation Loop
      if (assistGroup) {
        const s = 0.86 + weights.assist * 0.14;
        assistGroup.scale.setScalar(s);
        assistGroup.position.y = -0.16 - (1 - weights.assist) * 0.28;
        setGroupOpacity(assistGroup, weights.assist);
        if (assistOrbUniforms) {
          assistOrbUniforms.uOpacity.value = weights.assist;
        }

        if (weights.assist > 0.02 && !reduced) {
          let peakOrbProcessing = 0.22;
          const orbCenter = new THREE.Vector3(0, 0.28, 0);

          // Update 3 multilingual cards & live prompt -> orb processing -> response conversation loop
          assistConvoCards.forEach((card, idx) => {
            const a = card.angleOffset + elapsed * 0.16;
            const cx = Math.cos(a) * card.radius;
            const cz = Math.sin(a) * card.radius;
            const cy = card.baseY + Math.sin(elapsed * 1.65 + idx * 2.1) * 0.08;
            card.group.position.set(cx, cy, cz);
            card.group.rotation.y = -morphRoot!.rotation.y + Math.sin(a) * 0.16;
            card.group.rotation.x = -0.07;

            // Sync signal arc endpoints to moving card position
            card.arcCurve.points[0].set(cx, cy - 0.18, cz);
            card.arcCurve.points[1].set(cx * 0.5, Math.max(cy, 0.28) + 0.36, cz * 0.5);
            card.arcCurve.points[2].copy(orbCenter);
            const pts = card.arcCurve.getPoints(24);
            const attr = card.arcLine.geometry.getAttribute('position') as THREE.BufferAttribute;
            for (let k = 0; k < pts.length; k += 1) {
              attr.setXYZ(k, pts[k].x, pts[k].y, pts[k].z);
            }
            attr.needsUpdate = true;

            // Back-and-forth prompt-to-response cycle:
            // [0.00..0.42] Operator voice wave Card -> Orb
            // [0.42..0.58] Orb neural processing surge
            // [0.58..1.00] AI response shimmer Orb -> Card
            const loopU = (((elapsed * 0.28 + card.loopPhase) % 1) + 1) % 1;
            const pMat = card.packetSprite.material as THREE.SpriteMaterial;
            let cardShimmer = 0.35;

            if (loopU < 0.42) {
              const tIn = loopU / 0.42;
              card.packetSprite.position.copy(card.arcCurve.getPoint(tIn));
              pMat.color.setHex(0x38bdf8); // incoming operator voice wave
              card.packetSprite.scale.setScalar(0.36);
              (card.arcLine.material as THREE.LineBasicMaterial).opacity = 0.65 * weights.assist;
            } else if (loopU < 0.58) {
              // Orb processing glow surge
              const proc = Math.sin(((loopU - 0.42) / 0.16) * Math.PI);
              peakOrbProcessing = Math.max(peakOrbProcessing, 0.25 + proc * 0.85);
              card.packetSprite.position.copy(orbCenter);
              card.packetSprite.scale.setScalar(0.18 + proc * 0.32);
              pMat.color.setHex(0x14b8a6);
              (card.arcLine.material as THREE.LineBasicMaterial).opacity = 0.48 * weights.assist;
            } else {
              const tOut = 1 - (loopU - 0.58) / 0.42;
              card.packetSprite.position.copy(card.arcCurve.getPoint(tOut));
              pMat.color.setHex(0x14b8a6); // outgoing AI response shimmer
              card.packetSprite.scale.setScalar(0.42);
              (card.arcLine.material as THREE.LineBasicMaterial).opacity = 0.78 * weights.assist;
              // Shimmer illuminates the card frame cleanly as AI reply arrives
              if (tOut < 0.22) {
                cardShimmer = 0.98;
              }
            }

            card.shimmerMat.opacity = cardShimmer * weights.assist;
            card.eqBars.forEach((bar, bIdx) => {
              const bh =
                0.05 +
                Math.abs(Math.sin(elapsed * 5.8 + idx * 1.9 + bIdx * 0.85)) *
                  (cardShimmer > 0.6 ? 0.2 : 0.13);
              bar.scale.y = bh;
            });
          });

          if (assistOrbUniforms) {
            assistOrbUniforms.uTime.value = elapsed;
            assistOrbUniforms.uActivity.value = peakOrbProcessing;
          }
          if (assistOrbMesh) {
            assistOrbMesh.rotation.y = elapsed * 0.26;
          }
          if (assistHexOuterRing) {
            assistHexOuterRing.rotation.y = -elapsed * 0.22;
          }
          assistEqBars.forEach((b) => {
            const voiceBoost = 0.75 + peakOrbProcessing * 0.85;
            const h =
              0.12 +
              Math.abs(
                Math.sin(elapsed * 5.1 + b.phase) * 0.34 +
                  Math.cos(elapsed * 3.0 - b.phase * 1.5) * 0.16,
              ) *
                voiceBoost;
            b.mesh.scale.y = h;
          });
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
  window.addEventListener('pointerup', onPointerUp, { passive: true });
});

onUnmounted(() => {
  disposed = true;
  window.removeEventListener('pointerup', onPointerUp);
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
  visionNeuralPlanes.length = 0;
  visionConveyorRollers.length = 0;
  assistEqBars.length = 0;
  assistConvoCards.length = 0;
});
</script>

<template>
  <div
    ref="hostRef"
    class="relative w-full h-[460px] sm:h-[520px] lg:h-[570px] xl:h-[610px] rounded-[24px] bg-white border border-[#E2E8F0] shadow-[0_24px_58px_-28px_rgba(15,23,42,0.16)] overflow-hidden select-none cursor-grab active:cursor-grabbing"
    @pointerdown="onPointerDown"
    @pointermove="onPointerMove"
    @pointerleave="onPointerLeave"
  >
    <!-- Crisp Architectural Coordinate Grid Backdrop (Zero Hazy Gradient Wash) -->
    <div
      class="pointer-events-none absolute inset-0 opacity-65"
      style="
        background-image:
          linear-gradient(to right, rgba(226, 232, 240, 0.78) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(226, 232, 240, 0.78) 1px, transparent 1px);
        background-size: 40px 40px;
      "
      aria-hidden="true"
    />

    <!-- Precision Corner Engineering Crosshairs (+) -->
    <span class="pointer-events-none absolute top-3.5 left-4 font-sans text-xs font-normal text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute top-3.5 right-4 font-sans text-xs font-normal text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute bottom-3.5 left-4 font-sans text-xs font-normal text-[#94A3B8]" aria-hidden="true">+</span>
    <span class="pointer-events-none absolute bottom-3.5 right-4 font-sans text-xs font-normal text-[#94A3B8]" aria-hidden="true">+</span>

    <!-- Top Live HUD Bar (>= 13px-14px Readable on Exhibition Displays) -->
    <div class="absolute top-4 inset-x-7 z-10 flex items-center justify-between gap-3 pointer-events-none">
      <div class="inline-flex items-center gap-2 rounded-full bg-white border border-slate-200 px-3.5 py-1.5 font-sans text-[13px] sm:text-sm font-medium uppercase tracking-[0.08em] text-[#0F172A] shadow-xs">
        <span
          class="w-2 h-2 rounded-full transition-colors duration-300"
          :style="{ backgroundColor: activeHud.accentHex }"
          aria-hidden="true"
        />
        <span>{{ activeHud.hudTitle }}</span>
      </div>

      <span
        class="hidden sm:inline-flex items-center rounded-full bg-[#F4F7FB] border border-slate-200 px-3 py-1.5 font-sans text-[13px] font-medium uppercase tracking-[0.06em]"
        :style="{ color: activeHud.accentHex }"
      >
        {{ activeHud.hudTag }}
      </span>
    </div>

    <!-- Live WebGL Interactive Product-Specific 3D Canvas -->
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
        <rect x="44" y="64" width="172" height="132" rx="14" :stroke="activeHud.accentHex" stroke-width="1.6" />
        <circle cx="130" cy="130" r="46" :stroke="activeHud.accentHex" stroke-width="4" stroke-dasharray="220 60" />
      </svg>
    </div>

    <!-- Bottom Technical HUD Footer Strip -->
    <div class="absolute bottom-4 inset-x-7 z-10 flex items-center justify-between gap-3 pointer-events-none font-sans text-[13px] font-medium uppercase tracking-[0.06em] text-[#334155]">
      <span class="truncate font-medium">{{ activeHud.detailLine }}</span>
      <span class="shrink-0 tabular-nums font-semibold text-[#0F172A]">
        {{ activeHud.index }} / 03
      </span>
    </div>
  </div>
</template>
