import { nextTick, onMounted, onUnmounted, type Ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { prefersReducedMotionNow } from './useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

/**
 * Cohesive Section-to-Section GSAP Choreography (pin: false, snap: false for zero-jitter Lenis):
 *  - [data-section-reveal] : depth-scale & elevation entrance (scale 0.96 -> 1, y 48 -> 0, opacity 0 -> 1, clearProps: 'transform')
 *  - [data-panel-wipe]     : smooth clip-path wipe reveal on 3D & visual panels (clearProps: 'clipPath')
 *  - [data-parallax-fg]    : subtle scrubbed foreground parallax offset against 3D canvases
 *  - [data-parallax-bg]    : subtle counter-parallax drift on ambient/background layers
 */
export function useSectionChoreography(rootRef: Ref<HTMLElement | null>): void {
  let ctx: gsap.Context | null = null;

  onMounted(() => {
    const root = rootRef.value;
    if (!root || prefersReducedMotionNow()) return;

    void nextTick(() => {
      if (!rootRef.value) return;

      ctx = gsap.context(() => {
        // 1. Depth-scale & elevation entrances on inner section containers
        const revealEls = Array.from(root.querySelectorAll<HTMLElement>('[data-section-reveal]'));
        revealEls.forEach((el) => {
          gsap.fromTo(
            el,
            { scale: 0.96, y: 48, opacity: 0 },
            {
              scale: 1,
              y: 0,
              opacity: 1,
              duration: 0.92,
              ease: 'power3.out',
              clearProps: 'transform',
              scrollTrigger: {
                trigger: el,
                start: 'top 86%',
                once: true,
              },
            },
          );
        });

        // 2. Smooth clip-path wipe reveals on visual / 3D panels
        const wipeEls = Array.from(root.querySelectorAll<HTMLElement>('[data-panel-wipe]'));
        wipeEls.forEach((el) => {
          gsap.fromTo(
            el,
            { clipPath: 'inset(10% 0% 0% 0% round 24px)', opacity: 0.35 },
            {
              clipPath: 'inset(0% 0% 0% 0% round 24px)',
              opacity: 1,
              duration: 1.0,
              ease: 'power3.out',
              clearProps: 'clipPath',
              scrollTrigger: {
                trigger: el,
                start: 'top 84%',
                once: true,
              },
            },
          );
        });

        // 3. Subtle scrubbed parallax offset between foreground cards & background canvases (pin: false, snap: false)
        const fgEls = Array.from(root.querySelectorAll<HTMLElement>('[data-parallax-fg]'));
        fgEls.forEach((el) => {
          const offset = Number(el.dataset.parallaxFg) || 22;
          gsap.fromTo(
            el,
            { y: offset },
            {
              y: -offset,
              ease: 'none',
              scrollTrigger: {
                trigger: el.closest('section') ?? el,
                start: 'top bottom',
                end: 'bottom top',
                scrub: true,
                pin: false,
                invalidateOnRefresh: true,
              },
            },
          );
        });

        const bgEls = Array.from(root.querySelectorAll<HTMLElement>('[data-parallax-bg]'));
        bgEls.forEach((el) => {
          const offset = Number(el.dataset.parallaxBg) || 28;
          gsap.fromTo(
            el,
            { y: -offset },
            {
              y: offset,
              ease: 'none',
              scrollTrigger: {
                trigger: el.closest('section') ?? el,
                start: 'top bottom',
                end: 'bottom top',
                scrub: true,
                pin: false,
                invalidateOnRefresh: true,
              },
            },
          );
        });
      }, root);

      ScrollTrigger.refresh();
    });
  });

  onUnmounted(() => {
    ctx?.revert();
    ctx = null;
  });
}
