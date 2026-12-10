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
  /** ScrollTrigger viewport entry threshold (default: 'top 84%') */
  start?: string;
  /** Optional alternate trigger element (defaults to containerRef) */
  triggerRef?: Ref<HTMLElement | null>;
}

/**
 * Razor-Sharp 4-Beat Sequential Text Choreography (Zero Blur at Any Frame):
 *   Beat 1 (0ms)   — [data-choreo="kicker"]           : crisp eyebrow slide/fade (y: 12 -> 0)
 *   Beat 2a (120ms)— [data-choreo="headline-primary"] : word/line mask formation (y: 24 -> 0)
 *   Beat 2b (220ms)— [data-choreo="headline-accent"]  : staggered second line mask reveal (y: 24 -> 0)
 *   Beat 3 (320ms) — [data-choreo="lead"]             : supporting paragraph clean fade-and-rise
 *   Beat 4 (420ms+)— [data-choreo="item"]             : module cards / controls / CTAs (stagger: 0.08)
 *
 * Always passes clearProps: 'transform,clipPath,willChange' so resting typography stays 100% razor-sharp.
 */
export function useTextChoreography(
  containerRef: Ref<HTMLElement | null>,
  options: TextChoreographyOptions = {},
): { hasPlayed: Ref<boolean>; playNow: () => void } {
  const hasPlayed = ref(false);
  let ctx: gsap.Context | null = null;
  let observer: IntersectionObserver | null = null;
  let rafId: number | null = null;
  let tl: gsap.core.Timeline | null = null;
  let played = false;

  function playNow(): void {
    if (played) return;
    played = true;
    hasPlayed.value = true;
    tl?.play(0);
    observer?.disconnect();
    observer = null;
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
      played = true;
      hasPlayed.value = true;
      return;
    }

    const triggerEl = options.triggerRef?.value ?? container;

    ctx = gsap.context(() => {
      // Beat 1 initial state — Eyebrow / category pill
      if (kickers.length) {
        gsap.set(kickers, {
          opacity: 0,
          y: 12,
          willChange: 'transform, opacity',
        });
      }

      // Beat 2a — Headline primary crisp mask reveal (zero blur)
      if (primaries.length) {
        gsap.set(primaries, {
          opacity: 0,
          y: 24,
          clipPath: 'inset(0% 0% 100% 0%)',
          willChange: 'transform, opacity, clip-path',
        });
      }

      // Beat 2b — Headline accent crisp mask reveal (zero blur)
      if (accents.length) {
        gsap.set(accents, {
          opacity: 0,
          y: 24,
          clipPath: 'inset(0% 0% 100% 0%)',
          willChange: 'transform, opacity, clip-path',
        });
      }

      // Beat 3 — Supporting lead paragraph
      if (leads.length) {
        gsap.set(leads, {
          opacity: 0,
          y: 16,
          willChange: 'transform, opacity',
        });
      }

      // Beat 4 — Cards, interactive controls, and CTAs
      if (items.length) {
        items.forEach((el) => {
          const slideX = el.dataset.choreoDir === 'x';
          gsap.set(el, {
            opacity: 0,
            x: slideX ? 18 : 0,
            y: slideX ? 0 : 18,
            willChange: 'transform, opacity',
          });
        });
      }

      const offset = options.delay ?? 0;
      tl = gsap.timeline({ paused: true });

      // Beat 1 — Eyebrow / category pill slides & fades in
      if (kickers.length) {
        tl.to(
          kickers,
          {
            opacity: 1,
            y: 0,
            duration: 0.42,
            ease: 'power3.out',
            clearProps: 'transform,willChange',
          },
          offset,
        );
      }

      // Beat 2a — Headline primary crisp line-mask formation (y: 24 -> 0)
      if (primaries.length) {
        tl.to(
          primaries,
          {
            opacity: 1,
            y: 0,
            clipPath: 'inset(0% 0% 0% 0%)',
            duration: 0.56,
            ease: 'power3.out',
            clearProps: 'transform,clipPath,willChange',
          },
          Math.max(0, 0.12 + offset),
        );
      }

      // Beat 2b — Headline accent line-mask formation (y: 24 -> 0, razor-sharp)
      if (accents.length) {
        tl.to(
          accents,
          {
            opacity: 1,
            y: 0,
            clipPath: 'inset(0% 0% 0% 0%)',
            duration: 0.56,
            ease: 'power3.out',
            clearProps: 'transform,clipPath,willChange',
          },
          Math.max(0.1, 0.22 + offset),
        );
      }

      // Beat 3 — Supporting description fades in cleanly
      if (leads.length) {
        tl.to(
          leads,
          {
            opacity: 1,
            y: 0,
            duration: 0.48,
            ease: 'power2.out',
            clearProps: 'transform,willChange',
          },
          Math.max(0.18, 0.32 + offset),
        );
      }

      // Beat 4 — Module cards / interactive controls / CTAs stagger in (stagger: 0.08)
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
            clearProps: 'transform,willChange',
          },
          Math.max(0.28, 0.42 + offset),
        );
      }

      if (options.immediate) {
        rafId = window.requestAnimationFrame(() => {
          playNow();
        });
        return;
      }

      ScrollTrigger.create({
        trigger: triggerEl,
        start: options.start ?? 'top 84%',
        once: true,
        onEnter: playNow,
        onEnterBack: playNow,
      });

      // Fallback observer + immediate check for direct hash/dropdown navigation
      if (triggerEl.getBoundingClientRect().top < window.innerHeight * 0.92) {
        rafId = window.requestAnimationFrame(() => {
          playNow();
        });
      } else if (typeof IntersectionObserver !== 'undefined') {
        observer = new IntersectionObserver(
          (entries) => {
            if (entries[0]?.isIntersecting) {
              playNow();
            }
          },
          { threshold: 0.04, rootMargin: '0px 0px -6% 0px' },
        );
        observer.observe(triggerEl);
      }
    }, container);
  });

  onUnmounted(() => {
    if (rafId !== null) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
    observer?.disconnect();
    observer = null;
    ctx?.revert();
    ctx = null;
    tl = null;
  });

  return { hasPlayed, playNow };
}
