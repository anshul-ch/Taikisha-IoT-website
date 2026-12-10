import { nextTick, onMounted, onUnmounted, type Ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { prefersReducedMotionNow } from './useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

/**
 * Tactile Layered Curtain Section-to-Section Choreography (pin: false, snap: false for zero-jitter Lenis):
 *  1. Stacked Curtain Overlap ([data-curtain-section]):
 *     Incoming chapters carry ascending z-index + soft top elevation shadow and scrub rounded top corners
 *     from 32px -> 0px as they lock into the viewport.
 *  2. Outgoing Section Depth-Recede ([data-recede-layer] inside outgoing curtain):
 *     Scrubbed smoothly when the NEXT curtain rises from the bottom (scale 1.0 -> 0.94, opacity 1 -> 0.45, yPercent 0 -> -6).
 *     Because [data-recede-layer] lives INSIDE sticky viewports (never an ancestor of position:sticky), sticky tracks stay 100% intact.
 *  3. Incoming Section Focus-Wipe ([data-focus-wipe] & [data-panel-wipe]):
 *     Blur-to-focus reveal (blur(8px) -> blur(0px), y 32 -> 0, opacity 0 -> 1, clearProps: 'transform,filter').
 */
export function useSectionChoreography(rootRef: Ref<HTMLElement | null>): void {
  let ctx: gsap.Context | null = null;

  onMounted(() => {
    const root = rootRef.value;
    if (!root || prefersReducedMotionNow()) return;

    void nextTick(() => {
      if (!rootRef.value) return;

      ctx = gsap.context(() => {
        const curtains = Array.from(root.querySelectorAll<HTMLElement>('[data-curtain-section]'));
        const footerEl = document.querySelector<HTMLElement>('footer');
        const sequence: HTMLElement[] = footerEl ? [...curtains, footerEl] : [...curtains];

        // 1. Stacked Curtain Top-Corner Un-Rounding (rounded-t-[32px] -> 0px as chapter locks into view)
        curtains.forEach((curtain, idx) => {
          if (idx === 0) return; // Hero stays flush at top
          gsap.fromTo(
            curtain,
            { borderTopLeftRadius: '32px', borderTopRightRadius: '32px' },
            {
              borderTopLeftRadius: '0px',
              borderTopRightRadius: '0px',
              ease: 'none',
              scrollTrigger: {
                trigger: curtain,
                start: 'top 95%',
                end: 'top 10%',
                scrub: true,
                pin: false,
                invalidateOnRefresh: true,
              },
            },
          );
        });

        // 2. Outgoing Section Depth-Recede Triggered Smoothly as Next Curtain Rises Over It
        for (let i = 0; i < sequence.length - 1; i += 1) {
          const outgoing = sequence[i];
          const incoming = sequence[i + 1];
          const recedeTarget = outgoing.querySelector<HTMLElement>(':scope [data-recede-layer]');
          if (!recedeTarget) continue;

          gsap.fromTo(
            recedeTarget,
            { scale: 1, opacity: 1, yPercent: 0 },
            {
              scale: 0.94,
              opacity: 0.45,
              yPercent: -6,
              ease: 'none',
              scrollTrigger: {
                trigger: incoming,
                start: 'top bottom',
                end: 'top 12%',
                scrub: true,
                pin: false,
                invalidateOnRefresh: true,
              },
            },
          );
        }

        // 3. Incoming Section Blur-to-Focus Wipe on Headers & Primary Visuals
        const focusEls = Array.from(
          root.querySelectorAll<HTMLElement>('[data-focus-wipe], [data-section-reveal]'),
        );
        focusEls.forEach((el) => {
          gsap.fromTo(
            el,
            { y: 34, opacity: 0, filter: 'blur(8px)' },
            {
              y: 0,
              opacity: 1,
              filter: 'blur(0px)',
              duration: 0.92,
              ease: 'power3.out',
              clearProps: 'transform,filter',
              scrollTrigger: {
                trigger: el,
                start: 'top 86%',
                once: true,
              },
            },
          );
        });

        // 4. Smooth Clip-Path + Focus Wipe on Visual / 3D Panels
        const panelEls = Array.from(root.querySelectorAll<HTMLElement>('[data-panel-wipe]'));
        panelEls.forEach((el) => {
          gsap.fromTo(
            el,
            { clipPath: 'inset(10% 0% 0% 0% round 24px)', opacity: 0.35, filter: 'blur(6px)' },
            {
              clipPath: 'inset(0% 0% 0% 0% round 24px)',
              opacity: 1,
              filter: 'blur(0px)',
              duration: 0.98,
              ease: 'power3.out',
              clearProps: 'clipPath,filter',
              scrollTrigger: {
                trigger: el,
                start: 'top 85%',
                once: true,
              },
            },
          );
        });

        // 5. Subtle Foreground & Background Scrubbed Parallax Offsets (pin: false, snap: false)
        const fgEls = Array.from(root.querySelectorAll<HTMLElement>('[data-parallax-fg]'));
        fgEls.forEach((el) => {
          const offset = Number(el.dataset.parallaxFg) || 18;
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
          const offset = Number(el.dataset.parallaxBg) || 24;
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
