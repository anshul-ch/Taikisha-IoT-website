import { nextTick, onMounted, onUnmounted, type Ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { prefersReducedMotionNow } from './useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

/**
 * Unified Headings-First Section Choreography:
 *
 * Every `[data-unified-section]` runs ONE single unified GSAP timeline
 * (`start: 'top 88%'`, `once: false`, `toggleActions: 'play none none reverse'`)
 * in strict top-to-bottom order:
 *   1. `[data-anim="heading"]` — Eyebrow + Main Heading FIRST (0.00s)
 *   2. `[data-anim="desc"]`    — Short Description (+0.08s)
 *   3. `[data-anim="stage"]`   — Visual / 3D Stage, Controls & CTA (+0.16s)
 *
 * Mobile (< 1024px): lightweight & fast (`duration: 0.4`, `y: 16 -> 0`, ZERO scrubbed timelines).
 * Desktop (>= 1024px): crisp architectural reveal (`duration: 0.58`, `y: 22 -> 0`).
 */
export function useSectionChoreography(rootRef: Ref<HTMLElement | null>): void {
  let mm: gsap.MatchMedia | null = null;

  onMounted(() => {
    const root = rootRef.value;
    if (!root || prefersReducedMotionNow()) return;

    const setupForMode = (isMobile: boolean): (() => void) => {
      let cancelled = false;
      let innerCtx: gsap.Context | null = null;

      void nextTick(() => {
        if (cancelled || !rootRef.value) return;

        innerCtx = gsap.context(() => {
          const yOffset = isMobile ? 16 : 22;
          const duration = isMobile ? 0.4 : 0.58;
          const ease = isMobile ? 'power2.out' : 'power3.out';

          const hairlines = Array.from(root.querySelectorAll<HTMLElement>('[data-hairline-draw]'));
          hairlines.forEach((hairline) => {
            gsap.fromTo(
              hairline,
              { scaleX: 0, transformOrigin: 'left center' },
              {
                scaleX: 1,
                duration: isMobile ? 0.45 : 0.72,
                ease: 'power2.out',
                clearProps: 'transform',
                scrollTrigger: {
                  trigger: hairline.parentElement ?? hairline,
                  start: 'top 88%',
                  once: false,
                  toggleActions: 'play none none reverse',
                  invalidateOnRefresh: true,
                },
              },
            );
          });

          const sections = Array.from(
            root.querySelectorAll<HTMLElement>('[data-unified-section]'),
          );
          sections.forEach((section) => {
            const headingEls = Array.from(
              section.querySelectorAll<HTMLElement>('[data-anim="heading"]'),
            );
            const descEls = Array.from(
              section.querySelectorAll<HTMLElement>('[data-anim="desc"]'),
            );
            const stageEls = Array.from(
              section.querySelectorAll<HTMLElement>('[data-anim="stage"]'),
            );

            if (!headingEls.length && !descEls.length && !stageEls.length) return;

            const tl = gsap.timeline({
              scrollTrigger: {
                trigger: section,
                start: 'top 88%',
                once: false,
                toggleActions: 'play none none reverse',
                invalidateOnRefresh: true,
              },
            });

            if (headingEls.length) {
              tl.fromTo(
                headingEls,
                { y: yOffset, opacity: 0 },
                {
                  y: 0,
                  opacity: 1,
                  duration,
                  ease,
                  clearProps: 'transform',
                },
                0,
              );
            }

            if (descEls.length) {
              tl.fromTo(
                descEls,
                { y: yOffset, opacity: 0 },
                {
                  y: 0,
                  opacity: 1,
                  duration,
                  ease,
                  clearProps: 'transform',
                },
                0.08,
              );
            }

            if (stageEls.length) {
              tl.fromTo(
                stageEls,
                { y: yOffset, opacity: 0 },
                {
                  y: 0,
                  opacity: 1,
                  duration,
                  stagger: 0.05,
                  ease,
                  clearProps: 'transform',
                },
                0.16,
              );
            }
          });
        }, root);

        ScrollTrigger.refresh();
      });

      return () => {
        cancelled = true;
        innerCtx?.revert();
        innerCtx = null;
      };
    };

    mm = gsap.matchMedia();
    mm.add('(max-width: 1023px)', () => setupForMode(true));
    mm.add('(min-width: 1024px)', () => setupForMode(false));
  });

  onUnmounted(() => {
    mm?.revert();
    mm = null;
  });
}
