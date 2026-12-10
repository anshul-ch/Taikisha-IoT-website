<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

interface MicroNode {
  x: number;
  y: number;
  vx: number;
  vy: number;
  radius: number;
  phase: number;
}

interface RippleWave {
  x: number;
  y: number;
  radius: number;
  maxRadius: number;
  alpha: number;
  lineWidth: number;
}

const canvasRef = ref<HTMLCanvasElement | null>(null);
const enabled = ref(false);

let rafId: number | null = null;
let nodes: MicroNode[] = [];
let ripples: RippleWave[] = [];
let width = 0;
let height = 0;
let pointerX = -9999;
let pointerY = -9999;
let pointerActive = false;
let lastRippleAt = 0;
let tick = 0;

function initNodes(): void {
  const isCompact = width < 768;
  const count = isCompact
    ? Math.min(10, Math.max(8, Math.round((width * height) / 68000)))
    : Math.min(24, Math.max(20, Math.round((width * height) / 62000)));
  nodes = Array.from({ length: count }, () => ({
    x: Math.random() * width,
    y: Math.random() * height,
    vx: (Math.random() - 0.5) * 0.16,
    vy: (Math.random() - 0.5) * 0.16,
    radius: 1.5 + Math.random() * 1.1,
    phase: Math.random() * Math.PI * 2,
  }));
}

function resizeCanvas(): void {
  const canvas = canvasRef.value;
  if (!canvas) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
  width = window.innerWidth;
  height = window.innerHeight;
  canvas.width = Math.floor(width * dpr);
  canvas.height = Math.floor(height * dpr);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  if (nodes.length === 0) {
    initNodes();
  }
}

function spawnRipple(x: number, y: number, maxRadius = 145, startAlpha = 0.08, lineWidth = 0.9): void {
  if (ripples.length > 6) {
    ripples.shift();
  }
  ripples.push({
    x,
    y,
    radius: 10,
    maxRadius,
    alpha: startAlpha,
    lineWidth,
  });
}

function onPointerMove(e: PointerEvent): void {
  if (e.pointerType !== 'mouse') return;
  const dx = e.clientX - pointerX;
  const dy = e.clientY - pointerY;
  pointerX = e.clientX;
  pointerY = e.clientY;
  pointerActive = true;

  const now = performance.now();
  if (Math.hypot(dx, dy) > 22 && now - lastRippleAt > 650) {
    lastRippleAt = now;
    spawnRipple(pointerX, pointerY, 135, 0.075, 0.85);
  }
}

function onPointerDown(e: PointerEvent): void {
  if (e.pointerType !== 'mouse') return;
  spawnRipple(e.clientX, e.clientY, 175, 0.1, 1.0);
  spawnRipple(e.clientX, e.clientY, 105, 0.07, 0.8);
}

function onPointerLeave(): void {
  pointerActive = false;
}

function drawFrame(): void {
  const canvas = canvasRef.value;
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  tick += 0.01;
  ctx.clearRect(0, 0, width, height);

  const rgb = '38, 120, 197';

  // Subtle cursor radial glow (0.08 - 0.14 opacity range)
  if (pointerActive) {
    const gradient = ctx.createRadialGradient(pointerX, pointerY, 0, pointerX, pointerY, 220);
    gradient.addColorStop(0, `rgba(${rgb}, 0.095)`);
    gradient.addColorStop(0.55, `rgba(${rgb}, 0.035)`);
    gradient.addColorStop(1, `rgba(${rgb}, 0)`);
    ctx.fillStyle = gradient;
    ctx.fillRect(pointerX - 220, pointerY - 220, 440, 440);
  }

  // Soft expanding hover/click ripple waves (<= 0.10 opacity)
  for (let r = ripples.length - 1; r >= 0; r -= 1) {
    const wave = ripples[r];
    wave.radius += 1.3;
    const progress = wave.radius / wave.maxRadius;
    const currentAlpha = wave.alpha * (1 - progress) * (1 - progress * 0.35);
    if (progress >= 1 || currentAlpha <= 0.004) {
      ripples.splice(r, 1);
      continue;
    }
    ctx.beginPath();
    ctx.arc(wave.x, wave.y, wave.radius, 0, Math.PI * 2);
    ctx.strokeStyle = `rgba(${rgb}, ${currentAlpha.toFixed(3)})`;
    ctx.lineWidth = wave.lineWidth;
    ctx.stroke();
  }

  // Subtle calm Taikisha Blue network nodes & soft proximity lines (0.08 - 0.14 opacity)
  for (let i = 0; i < nodes.length; i += 1) {
    const n = nodes[i];

    if (pointerActive) {
      const mdx = pointerX - n.x;
      const mdy = pointerY - n.y;
      const mDist = Math.hypot(mdx, mdy);
      if (mDist > 24 && mDist < 220) {
        const pull = (1 - mDist / 220) * 0.14;
        n.x += (mdx / mDist) * pull;
        n.y += (mdy / mDist) * pull;
      }
    }

    n.x += n.vx;
    n.y += n.vy;

    if (n.x < -18) n.x = width + 18;
    if (n.x > width + 18) n.x = -18;
    if (n.y < -18) n.y = height + 18;
    if (n.y > height + 18) n.y = -18;

    const cDistToCursor = pointerActive ? Math.hypot(pointerX - n.x, pointerY - n.y) : 9999;
    const cursorBoost = cDistToCursor < 200 ? (1 - cDistToCursor / 200) * 0.04 : 0;
    const pulse = 0.5 + 0.5 * Math.sin(tick + n.phase);

    // Subtle outer node ring
    ctx.beginPath();
    ctx.arc(n.x, n.y, n.radius + 2.0 + pulse * 0.6, 0, Math.PI * 2);
    ctx.strokeStyle = `rgba(${rgb}, ${(0.075 + cursorBoost * 0.7).toFixed(3)})`;
    ctx.lineWidth = 0.7;
    ctx.stroke();

    // Soft node core (0.10 - 0.14 opacity)
    ctx.beginPath();
    ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
    ctx.fillStyle = `rgba(${rgb}, ${(0.1 + cursorBoost).toFixed(3)})`;
    ctx.fill();

    // Gentle cursor tether lines (<= 0.13 opacity)
    if (pointerActive && cDistToCursor < 185) {
      const cAlpha = (1 - cDistToCursor / 185) * 0.13;
      ctx.beginPath();
      ctx.moveTo(n.x, n.y);
      ctx.lineTo(pointerX, pointerY);
      ctx.strokeStyle = `rgba(${rgb}, ${cAlpha.toFixed(3)})`;
      ctx.lineWidth = 0.75;
      ctx.stroke();
    }

    // Soft inter-node proximity web (0.08 - 0.11 max opacity)
    const isCompact = width < 768;
    const maxDist = isCompact ? 130 : 180;
    const maxDistSq = maxDist * maxDist;
    const baseLineAlpha = isCompact ? 0.08 : 0.11;
    for (let j = i + 1; j < nodes.length; j += 1) {
      const m = nodes[j];
      const dx = n.x - m.x;
      const dy = n.y - m.y;
      const distSq = dx * dx + dy * dy;
      if (distSq < maxDistSq) {
        const alpha = (1 - Math.sqrt(distSq) / maxDist) * baseLineAlpha;
        ctx.beginPath();
        ctx.moveTo(n.x, n.y);
        ctx.lineTo(m.x, m.y);
        ctx.strokeStyle = `rgba(${rgb}, ${alpha.toFixed(3)})`;
        ctx.lineWidth = 0.7;
        ctx.stroke();
      }
    }
  }

  rafId = window.requestAnimationFrame(drawFrame);
}

onMounted(() => {
  const isTouchOrCoarse =
    window.matchMedia('(pointer: coarse)').matches ||
    ('ontouchstart' in window && window.innerWidth < 1024);
  if (isTouchOrCoarse || prefersReducedMotionNow()) {
    enabled.value = false;
    return;
  }

  enabled.value = true;
  window.requestAnimationFrame(() => {
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas, { passive: true });
    window.addEventListener('pointermove', onPointerMove, { passive: true });
    window.addEventListener('pointerdown', onPointerDown, { passive: true });
    window.addEventListener('pointerleave', onPointerLeave, { passive: true });
    rafId = window.requestAnimationFrame(drawFrame);
  });
});

onUnmounted(() => {
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId);
    rafId = null;
  }
  window.removeEventListener('resize', resizeCanvas);
  window.removeEventListener('pointermove', onPointerMove);
  window.removeEventListener('pointerdown', onPointerDown);
  window.removeEventListener('pointerleave', onPointerLeave);
});
</script>

<template>
  <!-- z-[5] renders subtly over light section backgrounds while staying behind z-10 content cards -->
  <canvas
    v-if="enabled"
    ref="canvasRef"
    aria-hidden="true"
    class="fixed inset-0 z-[5] pointer-events-none select-none"
  />
</template>
