import { ref } from 'vue';
import Lenis from 'lenis';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import {
  isDesktopViewportNow,
  isPrimaryTouchDeviceNow,
  prefersReducedMotionNow,
} from './useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);
ScrollTrigger.config({ ignoreMobileResize: true });

type AnchorResolver = () => number | HTMLElement | null;

let lenisInstance: Lenis | null = null;
let tickerFn: ((time: number) => void) | null = null;
let resizeTimer: number | null = null;
let activeNativeScrollTween: gsap.core.Tween | null = null;
let activeNativeInterruptCleanup: (() => void) | null = null;

export function easeInOutPower2(t: number): number {
  return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
}

function cleanupNativeScrollInterrupt(): void {
  if (activeNativeInterruptCleanup) {
    activeNativeInterruptCleanup();
    activeNativeInterruptCleanup = null;
  }
}

export function cancelActiveScrollAnimation(): void {
  cleanupNativeScrollInterrupt();
  if (activeNativeScrollTween) {
    activeNativeScrollTween.kill();
    activeNativeScrollTween = null;
  }
}

const isSmoothActive = ref(false);
const isXrFullScreenActive = ref(false);
const moduleAnchors = new Map<string, AnchorResolver>();

export function setXrFullScreenActive(active: boolean): void {
  isXrFullScreenActive.value = active;
}

export function registerModuleAnchor(id: string, resolver: AnchorResolver): () => void {
  moduleAnchors.set(id, resolver);
  return () => {
    if (moduleAnchors.get(id) === resolver) {
      moduleAnchors.delete(id);
    }
  };
}

/**
 * Compute exact Y scroll position for a normalized progress (0..1) inside a
 * CSS `position: sticky` scroll track (`start: 'top top'`, `end: 'bottom bottom'`).
 */
export function getStickyTrackScrollY(trackEl: HTMLElement, targetProgress: number): number {
  const clamped = Math.max(0, Math.min(1, targetProgress));
  const trackTop = trackEl.getBoundingClientRect().top + window.scrollY;
  const scrollable = Math.max(0, trackEl.offsetHeight - window.innerHeight);
  return Math.max(0, Math.round(trackTop + scrollable * clamped));
}

function shouldEnableDesktopLenis(): boolean {
  // Disable Lenis on primary touch devices (phones, foldables, tablets incl. "Desktop site" mode < 1280px)
  // so touch momentum scroll stays 100% native while laptop/desktop mice & trackpads keep smooth scrolling.
  return isDesktopViewportNow() && !isPrimaryTouchDeviceNow() && !prefersReducedMotionNow();
}

export function forceScrollToTopImmediate(): void {
  if (typeof window === 'undefined') return;
  cancelActiveScrollAnimation();
  if ('scrollRestoration' in window.history) {
    window.history.scrollRestoration = 'manual';
  }
  if (lenisInstance) {
    lenisInstance.scrollTo(0, { immediate: true });
  }
  window.scrollTo({ top: 0, left: 0, behavior: 'instant' as ScrollBehavior });
}

export function initLenisScroll(): void {
  if (typeof window === 'undefined') {
    return;
  }

  const shouldEnable = shouldEnableDesktopLenis();
  if (!shouldEnable) {
    destroyLenisScroll();
    return;
  }

  if (lenisInstance) {
    return;
  }

  const lenis = new Lenis({
    autoRaf: false,
    lerp: 0.08,
    smoothWheel: true,
    wheelMultiplier: 0.65,
    touchMultiplier: 1.0,
  });

  lenis.on('scroll', ScrollTrigger.update);

  const update = (time: number) => {
    lenis.raf(time * 1000);
  };

  gsap.ticker.add(update);
  gsap.ticker.lagSmoothing(0);

  lenisInstance = lenis;
  tickerFn = update;
  isSmoothActive.value = true;
}

export function destroyLenisScroll(): void {
  cancelActiveScrollAnimation();
  if (resizeTimer !== null) {
    window.clearTimeout(resizeTimer);
    resizeTimer = null;
  }
  if (tickerFn) {
    gsap.ticker.remove(tickerFn);
    tickerFn = null;
  }
  if (lenisInstance) {
    lenisInstance.off('scroll', ScrollTrigger.update);
    lenisInstance.destroy();
    lenisInstance = null;
  }
  isSmoothActive.value = false;
}

export function pauseLenisScroll(): void {
  lenisInstance?.stop();
}

export function resumeLenisScroll(): void {
  lenisInstance?.start();
}

export function syncLenisWithViewport(): void {
  if (typeof window === 'undefined') {
    return;
  }
  if (resizeTimer !== null) {
    window.clearTimeout(resizeTimer);
  }
  resizeTimer = window.setTimeout(() => {
    const shouldEnable = shouldEnableDesktopLenis();
    if (shouldEnable && !lenisInstance) {
      initLenisScroll();
    } else if (!shouldEnable && lenisInstance) {
      destroyLenisScroll();
    }
    ScrollTrigger.refresh();
  }, 150);
}

export function scrollToTarget(
  target: string | number | HTMLElement,
  options: { offset?: number; duration?: number; immediate?: boolean } = {},
): void {
  if (typeof window === 'undefined') {
    return;
  }

  cancelActiveScrollAnimation();

  const offset = options.offset ?? -80;
  const duration = options.duration ?? 0.95;

  let destinationY: number;
  if (typeof target === 'number') {
    destinationY = Math.max(0, target + offset);
  } else {
    const element =
      typeof target === 'string' ? document.querySelector<HTMLElement>(target) : target;
    if (!element) {
      return;
    }
    destinationY = Math.max(0, element.getBoundingClientRect().top + window.scrollY + offset);
  }

  if (lenisInstance && !prefersReducedMotionNow()) {
    lenisInstance.scrollTo(destinationY, {
      duration,
      immediate: options.immediate ?? false,
    });
    return;
  }

  const behavior: ScrollBehavior =
    options.immediate || prefersReducedMotionNow() ? 'auto' : 'smooth';
  window.scrollTo({
    top: destinationY,
    behavior,
  });
}

/**
 * Programmatically drive page scroll smoothly across an eased duration (`power2.inOut`)
 * so scroll-scrubbed timelines (such as XRStage's reverse Meta Quest visor pull-out)
 * play out seamlessly on both desktop (Lenis) and mobile/touch (GSAP RAF scroll tween).
 */
export function animateScrollTo(
  target: string | number | HTMLElement,
  options: {
    offset?: number;
    duration?: number;
    easing?: (t: number) => number;
    gsapEase?: string;
    onComplete?: () => void;
  } = {},
): () => void {
  if (typeof window === 'undefined') {
    return () => {};
  }

  cancelActiveScrollAnimation();

  const offset = options.offset ?? 0;
  const duration = options.duration ?? 1.7;
  const maxScrollY = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);

  let destinationY: number;
  if (typeof target === 'number') {
    destinationY = Math.max(0, Math.min(maxScrollY, Math.round(target + offset)));
  } else {
    const element =
      typeof target === 'string' ? document.querySelector<HTMLElement>(target) : target;
    if (!element) {
      return () => {};
    }
    destinationY = Math.max(
      0,
      Math.min(maxScrollY, Math.round(element.getBoundingClientRect().top + window.scrollY + offset)),
    );
  }

  if (prefersReducedMotionNow() || Math.abs(destinationY - window.scrollY) < 2) {
    if (lenisInstance) {
      lenisInstance.scrollTo(destinationY, { immediate: true });
    } else {
      window.scrollTo({ top: destinationY, left: 0, behavior: 'instant' as ScrollBehavior });
      ScrollTrigger.update();
    }
    options.onComplete?.();
    return () => {};
  }

  let cancelled = false;

  if (lenisInstance) {
    lenisInstance.scrollTo(destinationY, {
      duration,
      easing: options.easing ?? easeInOutPower2,
      onComplete: () => {
        if (!cancelled) {
          options.onComplete?.();
        }
      },
    });
    return () => {
      cancelled = true;
    };
  }

  // Mobile / touch / native scroll: drive exact RAF-synced scroll frames with GSAP power2.inOut
  const proxy = { y: window.scrollY };
  const handleUserInterrupt = () => {
    if (cancelled) return;
    cancelled = true;
    cancelActiveScrollAnimation();
    options.onComplete?.();
  };

  let rafAttachId: number | null = window.requestAnimationFrame(() => {
    rafAttachId = null;
    if (cancelled) return;
    window.addEventListener('touchstart', handleUserInterrupt, { passive: true, once: true });
    window.addEventListener('wheel', handleUserInterrupt, { passive: true, once: true });
    activeNativeInterruptCleanup = () => {
      window.removeEventListener('touchstart', handleUserInterrupt);
      window.removeEventListener('wheel', handleUserInterrupt);
    };
  });

  activeNativeScrollTween = gsap.to(proxy, {
    y: destinationY,
    duration,
    ease: options.gsapEase ?? 'power2.inOut',
    overwrite: true,
    onUpdate: () => {
      if (cancelled) return;
      window.scrollTo({ top: proxy.y, left: 0, behavior: 'instant' as ScrollBehavior });
      ScrollTrigger.update();
    },
    onComplete: () => {
      if (rafAttachId !== null) {
        window.cancelAnimationFrame(rafAttachId);
        rafAttachId = null;
      }
      cleanupNativeScrollInterrupt();
      activeNativeScrollTween = null;
      if (!cancelled) {
        window.scrollTo({ top: destinationY, left: 0, behavior: 'instant' as ScrollBehavior });
        ScrollTrigger.update();
        options.onComplete?.();
      }
    },
  });

  return () => {
    cancelled = true;
    if (rafAttachId !== null) {
      window.cancelAnimationFrame(rafAttachId);
      rafAttachId = null;
    }
    cancelActiveScrollAnimation();
  };
}

export function scrollToModule(moduleId: string): boolean {
  const resolver = moduleAnchors.get(moduleId);
  if (resolver) {
    const resolved = resolver();
    if (typeof resolved === 'number') {
      scrollToTarget(resolved, { offset: 0, duration: 1.0 });
      return true;
    }
    if (resolved instanceof HTMLElement) {
      scrollToTarget(resolved, { offset: -80, duration: 0.95 });
      return true;
    }
  }

  const fallbackEl = document.getElementById(moduleId);
  if (fallbackEl) {
    scrollToTarget(fallbackEl, { offset: -80, duration: 0.95 });
    return true;
  }
  return false;
}

export function useLenisScroll() {
  return {
    isSmoothActive,
    isXrFullScreenActive,
    setXrFullScreenActive,
    initLenisScroll,
    destroyLenisScroll,
    pauseLenisScroll,
    resumeLenisScroll,
    syncLenisWithViewport,
    forceScrollToTopImmediate,
    scrollToTarget,
    animateScrollTo,
    cancelActiveScrollAnimation,
    easeInOutPower2,
    scrollToModule,
    registerModuleAnchor,
    getStickyTrackScrollY,
  };
}
