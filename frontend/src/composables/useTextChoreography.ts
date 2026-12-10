import { onMounted, onUnmounted, ref, type Ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

export interface TextChoreographyOptions {
  /** Play immediately on mount (e.g. above-the-fold Hero) instead of waiting for scroll */
  immediate?: boolean;
  /** Optional delay in seconds before Beat 1 begins */
  delay?: number;
  /** ScrollTrigger viewport entry threshold (default: 'top 86%') */
  start?: string;
  /** Optional alternate trigger element (defaults to containerRef) */
  triggerRef?: Ref<HTMLElement | null>;
}

/**
 * Two-Way Replaying 4-Beat Sequential Text Choreography:
 * Plays smoothly top-to-bottom AND bottom-to-top using toggleActions: 'play reverse play reverse'
 * (ZERO once: true locks), clearing transform/clipPath at rest so typography stays razor-sharp.
 */
export function useTextChoreography(
  containerRef: Ref<HTMLElement | null>,
  options: TextChoreographyOptions = {},
): { hasPlayed: Ref<boolean>; playNow: () => void } {
  const hasPlayed = ref(false);
  let ctx: gsap.Context | null = null;
  let rafId: number | null = null;
  let tl: gsap.core.Timeline | null = null;

  function playNow(): void {
    hasPlayed.value = true;
    tl?.play(0);
  }

  onMounted(() => {
    const container = containerRef.value;
    if (!container) return;

    const kickers = Array.from(container.querySelectorAll<HTMLElement>('[data-choreo="kicker"]'));
    const primaries = Array.from(
      container.querySelectorAll<HTMLElement>('[data-choreo="headline-primary"]'),
    );
    const accents = Array.from(
      container.querySelectorAll<HTMLElement>('[data-choreo="headline-accent"]'),
    );
    const leads = Array.from(container.querySelectorAll<HTMLElement>('[data-choreo="lead"]'));
    const items = Array.from(container.querySelectorAll<HTMLElement>('[data-choreo="item"]'));

    const allTargets = [...kickers, ...primaries, ...accents, ...leads, ...items];
    if (!allTargets.length) return;

    if (prefersReducedMotionNow()) {
      gsap.set(allTargets, {
        opacity: 1,
        x: 0,
        y: 0,
        clipPath: 'none',
        clearProps: 'transform,clipPath,willChange',
      });
      hasPlayed.value = true;
      return;
    }

    const triggerEl = options.triggerRef?.value ?? container;

    ctx = gsap.context(() => {
      if (kickers.length) {
        gsap.set(kickers, { opacity: 0, y: 12 });
      }
      if (primaries.length) {
        gsap.set(primaries, { opacity: 0, y: 24, clipPath: 'inset(0% 0% 100% 0%)' });
      }
      if (accents.length) {
        gsap.set(accents, { opacity: 0, y: 24, clipPath: 'inset(0% 0% 100% 0%)' });
      }
      if (leads.length) {
        gsap.set(leads, { opacity: 0, y: 16 });
      }
      if (items.length) {
        items.forEach((el) => {
          const slideX = el.dataset.choreoDir === 'x';
          gsap.set(el, {
            opacity: 0,
            x: slideX ? 18 : 0,
            y: slideX ? 0 : 18,
          });
        });
      }

      const offset = options.delay ?? 0;

      tl = gsap.timeline(
        options.immediate
          ? { paused: true }
          : {
              scrollTrigger: {
                trigger: triggerEl,
                start: options.start ?? 'top 86%',
                end: 'bottom 8%',
                toggleActions: 'play reverse play reverse',
                invalidateOnRefresh: true,
                onEnter: () => {
                  hasPlayed.value = true;
                },
                onEnterBack: () => {
                  hasPlayed.value = true;
                },
              },
            },
      );

      if (kickers.length) {
        tl.to(
          kickers,
          { opacity: 1, y: 0, duration: 0.42, ease: 'power3.out', clearProps: 'transform' },
          offset,
        );
      }
      if (primaries.length) {
        tl.to(
          primaries,
          {
            opacity: 1,
            y: 0,
            clipPath: 'inset(0% 0% 0% 0%)',
            duration: 0.56,
            ease: 'power3.out',
            clearProps: 'transform,clipPath',
          },
          Math.max(0, 0.12 + offset),
        );
      }
      if (accents.length) {
        tl.to(
          accents,
          {
            opacity: 1,
            y: 0,
            clipPath: 'inset(0% 0% 0% 0%)',
            duration: 0.56,
            ease: 'power3.out',
            clearProps: 'transform,clipPath',
          },
          Math.max(0.1, 0.22 + offset),
        );
      }
      if (leads.length) {
        tl.to(
          leads,
          { opacity: 1, y: 0, duration: 0.48, ease: 'power2.out', clearProps: 'transform' },
          Math.max(0.18, 0.32 + offset),
        );
      }
      if (items.length) {
        tl.to(
          items,
          {
            opacity: 1,
            x: 0,
            y: 0,
            duration: 0.46,
            stagger: 0.08,
            ease: 'power3.out',
            clearProps: 'transform',
          },
          Math.max(0.28, 0.42 + offset),
        );
      }

      if (options.immediate) {
        rafId = window.requestAnimationFrame(() => {
          playNow();
        });
      }
    }, container);
  });

  onUnmounted(() => {
    if (rafId !== null) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
    tl?.kill();
    tl = null;
    ctx?.revert();
    ctx = null;
  });

  return { hasPlayed, playNow };
}
