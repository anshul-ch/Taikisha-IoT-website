<script setup lang="ts">
interface Props {
  mode: 'hero-plant' | 'xr-interior';
  accent?: string;
}

withDefaults(defineProps<Props>(), {
  accent: '#2678C5',
});
</script>

<template>
  <div
    class="w-full h-full flex flex-col items-center justify-center bg-surface-subtle border border-hairline rounded-2xl p-6 text-center select-none"
    role="img"
    :aria-label="
      mode === 'hero-plant'
        ? 'Isometric industrial plant integration architectural diagram'
        : 'Extended reality factory floor interior architectural diagram'
    "
  >
    <!-- Hero Isometric Plant Architectural Blueprint Fallback -->
    <svg
      v-if="mode === 'hero-plant'"
      viewBox="0 0 640 420"
      class="w-full max-w-[540px] h-auto"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <!-- Isometric stepped plinth -->
      <polygon points="320,350 560,238 320,126 80,238" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.5" />
      <polygon points="320,350 560,238 560,256 320,368" fill="#E2E8F0" stroke="#CBD5E1" stroke-width="1" />
      <polygon points="320,350 80,238 80,256 320,368" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1" />

      <!-- Production Bay -->
      <polygon points="220,210 310,168 380,200 290,242" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.5" />
      <polygon points="220,210 290,242 290,290 220,258" fill="#FFFFFF" stroke="#94A3B8" stroke-width="1.5" />
      <polygon points="290,242 380,200 380,248 290,290" fill="#EFF6FC" stroke="#2678C5" stroke-width="1.5" />

      <!-- Vision Gantry Arch -->
      <path d="M295 256 L295 190 L370 155 L370 220" stroke="#2678C5" stroke-width="2.5" stroke-linejoin="round" />
      <circle cx="332" cy="172" r="5" fill="#38BDF8" />

      <!-- Edge Server Core -->
      <polygon points="150,242 195,221 225,235 180,256" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.5" />
      <polygon points="150,242 180,256 180,294 150,280" fill="#F8FAFC" stroke="#0F172A" stroke-width="1.5" />
      <polygon points="180,256 225,235 225,273 180,294" fill="#E2E8F0" stroke="#0F172A" stroke-width="1.5" />
      <circle cx="164" cy="262" r="3" fill="#2678C5" />
      <circle cx="164" cy="272" r="3" fill="#38BDF8" />

      <!-- Robotic Cell -->
      <ellipse cx="430" cy="240" rx="34" ry="16" fill="#FFFFFF" stroke="#2678C5" stroke-width="1.5" />
      <path d="M430 236 L430 198 L462 174 L478 192" stroke="#0F172A" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />
      <circle cx="430" cy="198" r="5" fill="#38BDF8" />
      <circle cx="462" cy="174" r="4.5" fill="#2678C5" />

      <!-- XR Wireframe Canopy -->
      <polygon
        points="320,96 456,160 320,224 184,160"
        fill="#EBF4FC"
        fill-opacity="0.35"
        stroke="#2678C5"
        stroke-width="1.4"
        stroke-dasharray="5 4"
      />

      <!-- Right-angled 3D Data Conduits -->
      <path d="M225 268 L260 284 L320 256 L396 244" stroke="#2678C5" stroke-width="2.2" stroke-linecap="round" />
      <circle cx="260" cy="284" r="4" fill="#2678C5" />
      <circle cx="320" cy="256" r="4" fill="#2678C5" />
      <circle cx="396" cy="244" r="4" fill="#2678C5" />
    </svg>

    <!-- XR Interior Factory Hall Architectural Fallback -->
    <svg
      v-else
      viewBox="0 0 640 380"
      class="w-full max-w-[560px] h-auto"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect x="28" y="28" width="584" height="324" rx="14" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.5" />
      <!-- Perspective Factory Corridor -->
      <line x1="28" y1="312" x2="215" y2="220" stroke="#94A3B8" stroke-width="1.2" />
      <line x1="612" y1="312" x2="425" y2="220" stroke="#94A3B8" stroke-width="1.2" />
      <line x1="28" y1="68" x2="215" y2="128" stroke="#CBD5E1" stroke-width="1.2" />
      <line x1="612" y1="68" x2="425" y2="128" stroke="#CBD5E1" stroke-width="1.2" />
      <rect x="215" y="128" width="210" height="92" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.5" />

      <!-- Overhead Bridge Gantry -->
      <line x1="120" y1="98" x2="520" y2="98" :stroke="accent" stroke-width="4" />
      <rect x="285" y="92" width="70" height="16" rx="3" fill="#0F172A" />

      <!-- Floor Safety Walkway -->
      <polygon points="245,352 292,220 348,220 395,352" fill="#EBF4FC" stroke="#2678C5" stroke-width="1.2" />

      <!-- Interactive Hotspot Markers -->
      <g>
        <circle cx="170" cy="235" r="10" fill="#FFFFFF" :stroke="accent" stroke-width="2" />
        <circle cx="170" cy="235" r="3.5" :fill="accent" />
        <circle cx="320" cy="176" r="10" fill="#FFFFFF" :stroke="accent" stroke-width="2" />
        <circle cx="320" cy="176" r="3.5" :fill="accent" />
        <circle cx="470" cy="235" r="10" fill="#FFFFFF" :stroke="accent" stroke-width="2" />
        <circle cx="470" cy="235" r="3.5" :fill="accent" />
      </g>
    </svg>

    <p class="mt-3 text-xs font-medium text-ink-muted">
      Interactive 2D engineering schematic shown (hardware WebGL context unavailable on this device).
    </p>
  </div>
</template>
