import { nextTick, onMounted, onUnmounted, type Ref } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { prefersReducedMotionNow } from './useWebGLSupport';

gsap.registerPlugin(ScrollTrigger);

/**
 * Restrained, Crystal-Sharp Section Choreography (pin: false, snap: false, ZERO blur filters):
 *
 * - Showcase chapters (Hero, Approach, Products, XR, i-Motion) use unobstructed pure CSS
 *   position:sticky tracks and scroll-scrubbed timelines directly inside each stage—never
 *   putting transform / clip-path / filter / overflow:hidden on sticky ancestors.
 * - Lower sections (Modular Architecture, Contact Us, Footer) flow cleanly with NO curtain
 *   overlap or receding card shrink: instead they animate crisp 1px top hairlines
 *   ([data-hairline-draw]) and staggered element entrances ([data-lower-reveal]), always
 *   clearing transform at rest (`clearProps: 'transform'`) and replaying both scroll directions.
 */
export function useSectionChoreography(rootRef: Ref<HTMLElement | null>): void {
  let ctx: gsap.Context | null = null;

  onMounted(() => {
    const root = rootRef.value;
    if (!root || prefersReducedMotionNow()) return;

    void nextTick(() => {
      if (!rootRef.value) return;

      ctx = gsap.context(() => {
        const lowerSections = Array.from(
          document.querySelectorAll<HTMLElement>('[data-lower-section]'),
        );

        lowerSections.forEach((section) => {
          const hairlines = Array.from(
            section.querySelectorAll<HTMLElement>('[data-hairline-draw]'),
          );
          if (hairlines.length) {
            gsap.fromTo(
              hairlines,
              { scaleX: 0, transformOrigin: 'left center' },
              {
                scaleX: 1,
                duration: 0.85,
                ease: 'power3.out',
                clearProps: 'transform',
                scrollTrigger: {
                  trigger: section,
                  start: 'top 88%',
                  end: 'bottom 8%',
                  toggleActions: 'play reverse play reverse',
                  invalidateOnRefresh: true,
                },
              },
            );
          }

          const reveals = Array.from(
            section.querySelectorAll<HTMLElement>('[data-lower-reveal]'),
          );
          if (reveals.length) {
            gsap.fromTo(
              reveals,
              { y: 20, opacity: 0 },
              {
                y: 0,
                opacity: 1,
                duration: 0.65,
                stagger: 0.08,
                ease: 'power3.out',
                clearProps: 'transform',
                scrollTrigger: {
                  trigger: section,
                  start: 'top 86%',
                  end: 'bottom 8%',
                  toggleActions: 'play reverse play reverse',
                  invalidateOnRefresh: true,
                },
              },
            );
          }
        });
      }, root);
    });
  });

  onUnmounted(() => {
    ctx?.revert();
    ctx = null;
  });
}
