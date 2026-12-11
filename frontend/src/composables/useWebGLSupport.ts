import { onMounted, onUnmounted, ref } from 'vue';

let cachedWebGLSupport: boolean | null = null;

export function detectWebGLSupport(): boolean {
  if (cachedWebGLSupport !== null) {
    return cachedWebGLSupport;
  }
  if (typeof window === 'undefined' || typeof document === 'undefined') {
    return false;
  }
  try {
    const canvas = document.createElement('canvas');
    const gl =
      canvas.getContext('webgl2', { failIfMajorPerformanceCaveat: false }) ||
      canvas.getContext('webgl', { failIfMajorPerformanceCaveat: false }) ||
      canvas.getContext('experimental-webgl');
    cachedWebGLSupport = Boolean(gl);
    return cachedWebGLSupport;
  } catch {
    cachedWebGLSupport = false;
    return false;
  }
}

export function prefersReducedMotionNow(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false;
  }
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function isDesktopViewportNow(): boolean {
  if (typeof window === 'undefined') {
    return true;
  }
  return window.innerWidth >= 1024;
}

export function isCoarsePointerNow(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false;
  }
  return window.matchMedia('(pointer: coarse)').matches;
}

export function getRecommendedPixelRatio(): number {
  if (typeof window === 'undefined') {
    return 1;
  }
  const dpr = window.devicePixelRatio || 1;
  return window.innerWidth < 1024 ? Math.min(dpr, 1.25) : Math.min(dpr, 2);
}

export function useWebGLSupport() {
  const webglAvailable = ref<boolean>(true);
  const reducedMotion = ref<boolean>(false);
  const isDesktop = ref<boolean>(true);

  let motionQuery: MediaQueryList | null = null;

  const handleMotionChange = () => {
    reducedMotion.value = Boolean(motionQuery?.matches);
  };

  const handleResize = () => {
    isDesktop.value = isDesktopViewportNow();
  };

  onMounted(() => {
    webglAvailable.value = detectWebGLSupport();
    isDesktop.value = isDesktopViewportNow();

    if (typeof window.matchMedia === 'function') {
      motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
      reducedMotion.value = motionQuery.matches;
      motionQuery.addEventListener('change', handleMotionChange);
    }
    window.addEventListener('resize', handleResize, { passive: true });
  });

  onUnmounted(() => {
    motionQuery?.removeEventListener('change', handleMotionChange);
    window.removeEventListener('resize', handleResize);
  });

  return {
    webglAvailable,
    reducedMotion,
    isDesktop,
    getRecommendedPixelRatio,
  };
}
