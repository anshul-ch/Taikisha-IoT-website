<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import BrandLogo from '@/components/common/BrandLogo.vue';
import ScrambleText from '@/components/common/ScrambleText.vue';
import TechIcon from '@/components/common/TechIcon.vue';
import {
  PRODUCTS_NAV_ITEMS,
  RESEARCH_NAV_ITEMS,
  type ModuleId,
} from '@/data/siteContent';
import { scrollToModule, scrollToTarget, useLenisScroll } from '@/composables/useLenisScroll';

const router = useRouter();
const route = useRoute();
const { isXrFullScreenActive } = useLenisScroll();

const openMenu = ref<'products' | 'research' | null>(null);
const isScrolled = ref(false);
const isDarkHeader = ref(true);
const activeSection = ref<'overview' | 'products' | 'research' | 'architecture' | 'contact' | null>(null);
const mobileDrawerOpen = ref(false);
const mobileProductsExpanded = ref(true);
const mobileResearchExpanded = ref(true);

const headerRef = ref<HTMLElement | null>(null);
const productsBtnRef = ref<HTMLButtonElement | null>(null);
const researchBtnRef = ref<HTMLButtonElement | null>(null);
let closeTimer: number | null = null;

function cancelCloseTimer(): void {
  if (closeTimer !== null) {
    window.clearTimeout(closeTimer);
    closeTimer = null;
  }
}

function closeAllMenus(): void {
  cancelCloseTimer();
  openMenu.value = null;
}

function openDropdown(menu: 'products' | 'research'): void {
  cancelCloseTimer();
  openMenu.value = menu;
}

function scheduleCloseDropdown(): void {
  cancelCloseTimer();
  closeTimer = window.setTimeout(() => {
    openMenu.value = null;
    closeTimer = null;
  }, 190);
}

function handleDropdownFocusOut(event: FocusEvent): void {
  const currentTarget = event.currentTarget as HTMLElement | null;
  const related = event.relatedTarget as Node | null;
  if (currentTarget && (!related || !currentTarget.contains(related))) {
    scheduleCloseDropdown();
  }
}

function toggleDropdown(menu: 'products' | 'research'): void {
  cancelCloseTimer();
  openMenu.value = openMenu.value === menu ? null : menu;
}

async function ensureHomeThenRun(action: () => void): Promise<void> {
  closeAllMenus();
  mobileDrawerOpen.value = false;

  if (route.path !== '/') {
    await router.push('/');
    await nextTick();
    window.setTimeout(action, 140);
  } else {
    action();
  }
}

function navigateToSection(sectionId: string): void {
  void ensureHomeThenRun(() => {
    scrollToTarget(`#${sectionId}`, { offset: -80, duration: 0.95 });
  });
}

function navigateToModule(moduleId: ModuleId): void {
  void ensureHomeThenRun(() => {
    scrollToModule(moduleId);
  });
}

function handleLogoClick(): void {
  closeAllMenus();
  mobileDrawerOpen.value = false;
  if (route.path !== '/') {
    void router.push('/');
  } else {
    scrollToTarget(0, { offset: 0, duration: 0.85 });
  }
}

function handleDocumentClick(event: MouseEvent): void {
  const target = event.target as Node | null;
  if (headerRef.value && target && !headerRef.value.contains(target)) {
    closeAllMenus();
  }
}

function handleKeyDown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    const previousMenu = openMenu.value;
    closeAllMenus();
    if (mobileDrawerOpen.value) {
      mobileDrawerOpen.value = false;
    }
    if (previousMenu === 'products') {
      productsBtnRef.value?.focus();
    } else if (previousMenu === 'research') {
      researchBtnRef.value?.focus();
    }
  }
}

function computeActiveSection(): void {
  isScrolled.value = window.scrollY > 18;

  if (route.path !== '/') {
    activeSection.value = null;
    isDarkHeader.value = false;
    return;
  }

  // Adaptive polarity: inspect which section sits directly beneath the navbar midpoint (y = 40px)
  const navProbeY = 44;
  const darkIds = ['hero', 'approach', 'research-head', 'xr'];
  let overDark = false;
  for (const id of darkIds) {
    const el = document.getElementById(id);
    if (!el) continue;
    const rect = el.getBoundingClientRect();
    if (rect.top <= navProbeY && rect.bottom > navProbeY) {
      overDark = true;
      break;
    }
  }
  isDarkHeader.value = overDark;

  const vh = window.innerHeight || 900;
  const docHeight = document.documentElement.scrollHeight;

  const contactEl = document.getElementById('contact');
  if (contactEl) {
    const contactRect = contactEl.getBoundingClientRect();
    const nearPageBottom = window.scrollY + vh >= docHeight - 120;
    if (nearPageBottom || contactRect.top <= vh * 0.5) {
      activeSection.value = 'contact';
      return;
    }
  }

  const probeLine = Math.min(200, Math.round(vh * 0.25));
  const orderedIds: Array<'architecture' | 'research' | 'products' | 'overview'> = [
    'architecture',
    'research',
    'products',
    'overview',
  ];

  let matched: 'overview' | 'products' | 'research' | 'architecture' | 'contact' | null = null;
  for (const id of orderedIds) {
    const el = document.getElementById(id);
    if (!el) continue;
    const rect = el.getBoundingClientRect();
    if (rect.top <= probeLine && rect.bottom > 80) {
      matched = id;
      break;
    }
  }
  activeSection.value = matched;
}

function handleScroll(): void {
  computeActiveSection();
}

watch(
  () => route.path,
  () => {
    void nextTick(() => {
      computeActiveSection();
    });
  },
);

onMounted(() => {
  computeActiveSection();
  window.addEventListener('scroll', handleScroll, { passive: true });
  window.addEventListener('resize', handleScroll, { passive: true });
  document.addEventListener('click', handleDocumentClick);
  document.addEventListener('keydown', handleKeyDown);
});

onUnmounted(() => {
  cancelCloseTimer();
  window.removeEventListener('scroll', handleScroll);
  window.removeEventListener('resize', handleScroll);
  document.removeEventListener('click', handleDocumentClick);
  document.removeEventListener('keydown', handleKeyDown);
});
</script>

<template>
  <header
    ref="headerRef"
    class="z-50 w-full h-20 transition-all duration-300"
    :class="[
      route.path === '/' ? 'fixed top-0 inset-x-0' : 'sticky top-0',
      isDarkHeader
        ? isScrolled
          ? 'bg-[#0B111E]/86 backdrop-blur-xl border-b border-white/[0.10] shadow-[0_12px_30px_-16px_rgba(2,6,23,0.75)]'
          : 'bg-[#0B111E]/55 backdrop-blur-lg border-b border-white/[0.08]'
        : isScrolled
          ? 'bg-white/85 backdrop-blur-xl shadow-[0_8px_24px_-16px_rgba(15,23,42,0.12)] border-b border-[#E2E8F0]'
          : 'bg-white/95 backdrop-blur-md border-b border-[#E2E8F0]',
      isXrFullScreenActive && !openMenu && !mobileDrawerOpen
        ? 'opacity-0 -translate-y-full pointer-events-none'
        : 'opacity-100 translate-y-0',
    ]"
  >
    <div class="w-full px-6 md:px-12 lg:px-16 h-full flex items-center justify-between gap-4">
      <!-- Extreme Left: Adaptive Official Taikisha Logo (blue-white over dark / blue-black over light) -->
      <a
        href="#/"
        class="inline-flex items-center min-h-[44px] py-1 focus-visible:rounded-lg shrink-0"
        aria-label="Taikisha India IoT Home"
        @click.prevent="handleLogoClick"
      >
        <BrandLogo :variant="isDarkHeader ? 'dark' : 'light'" />
      </a>

      <!-- Extreme Right: Unified Navigation Group -->
      <nav
        aria-label="Primary Navigation"
        class="hidden lg:flex ml-auto items-center gap-2.5 xl:gap-4 text-sm font-medium"
      >
        <button
          type="button"
          :class="[
            isDarkHeader ? 'nav-link-dark' : 'nav-link-animated',
            { 'is-active font-semibold': activeSection === 'overview' },
          ]"
          @click="navigateToSection('overview')"
        >
          Overview
        </button>

        <!-- Products Dropdown (i-TIPS, i-Vision, i-Assist ONLY — Zero Flicker) -->
        <div
          class="relative"
          @mouseenter="openDropdown('products')"
          @mouseleave="scheduleCloseDropdown"
          @focusin="openDropdown('products')"
          @focusout="handleDropdownFocusOut"
        >
          <button
            ref="productsBtnRef"
            type="button"
            :class="[
              isDarkHeader ? 'nav-link-dark' : 'nav-link-animated',
              { 'is-active font-semibold': openMenu === 'products' || activeSection === 'products' },
            ]"
            :aria-expanded="openMenu === 'products'"
            aria-haspopup="true"
            aria-controls="nav-products-menu"
            @click="toggleDropdown('products')"
          >
            <span>Products</span>
            <svg
              class="w-3.5 h-3.5 transition-transform duration-200"
              :class="{ 'rotate-180': openMenu === 'products' }"
              viewBox="0 0 16 16"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              aria-hidden="true"
            >
              <path d="M4 6l4 4 4-4" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>

          <!-- Invisible Zero-Gap Hover Bridge (pt-2) + Solid White Rounded-2xl Dropdown -->
          <div
            class="nav-dropdown-panel absolute right-0 top-full pt-2 z-50 min-w-[318px]"
            :class="openMenu === 'products' ? 'is-open' : 'is-closed'"
            :aria-hidden="openMenu !== 'products'"
            @mouseenter="cancelCloseTimer"
            @mouseleave="scheduleCloseDropdown"
          >
            <div
              id="nav-products-menu"
              role="menu"
              class="w-full rounded-2xl bg-white border border-[#E2E8F0] p-2 space-y-1"
              style="box-shadow: 0 22px 48px -14px rgba(15, 23, 42, 0.22), 0 4px 12px -2px rgba(15, 23, 42, 0.06);"
            >
              <button
                v-for="item in PRODUCTS_NAV_ITEMS"
                :key="item.id"
                type="button"
                role="menuitem"
                :tabindex="openMenu === 'products' ? 0 : -1"
                class="w-full min-h-[58px] px-3 py-2.5 rounded-xl text-left flex items-center gap-3.5 hover:bg-[#F4F7FB] transition-colors duration-150 group"
                @click="navigateToModule(item.id)"
              >
                <span
                  class="w-10 h-10 rounded-xl flex items-center justify-center shrink-0 transition-transform duration-150 group-hover:scale-105 border"
                  :style="{
                    backgroundColor: `${item.accent}12`,
                    borderColor: `${item.accent}2E`,
                    color: item.accent,
                  }"
                  aria-hidden="true"
                >
                  <TechIcon :name="item.icon" size-class="w-[18px] h-[18px]" />
                </span>
                <span class="min-w-0 flex-1">
                  <span class="block font-display text-[14px] font-bold text-[#0F172A] leading-[1.25] group-hover:text-[#2678C5] transition-colors">
                    {{ item.label }}
                  </span>
                  <span class="block text-xs text-[#475569] leading-[1.4] mt-0.5 truncate">
                    {{ item.subtitle }}
                  </span>
                </span>
                <span
                  class="text-sm font-semibold text-[#2678C5] opacity-0 -translate-x-1.5 group-hover:opacity-100 group-hover:translate-x-0 transition-all duration-150 shrink-0"
                  aria-hidden="true"
                >
                  →
                </span>
              </button>
            </div>
          </div>
        </div>

        <!-- Our Research Dropdown (XR, i-Motion ONLY — Zero Flicker) -->
        <div
          class="relative"
          @mouseenter="openDropdown('research')"
          @mouseleave="scheduleCloseDropdown"
          @focusin="openDropdown('research')"
          @focusout="handleDropdownFocusOut"
        >
          <button
            ref="researchBtnRef"
            type="button"
            :class="[
              isDarkHeader ? 'nav-link-dark' : 'nav-link-animated',
              { 'is-active font-semibold': openMenu === 'research' || activeSection === 'research' },
            ]"
            :aria-expanded="openMenu === 'research'"
            aria-haspopup="true"
            aria-controls="nav-research-menu"
            @click="toggleDropdown('research')"
          >
            <span>Our Research</span>
            <svg
              class="w-3.5 h-3.5 transition-transform duration-200"
              :class="{ 'rotate-180': openMenu === 'research' }"
              viewBox="0 0 16 16"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              aria-hidden="true"
            >
              <path d="M4 6l4 4 4-4" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>

          <div
            class="nav-dropdown-panel absolute right-0 top-full pt-2 z-50 min-w-[318px]"
            :class="openMenu === 'research' ? 'is-open' : 'is-closed'"
            :aria-hidden="openMenu !== 'research'"
            @mouseenter="cancelCloseTimer"
            @mouseleave="scheduleCloseDropdown"
          >
            <div
              id="nav-research-menu"
              role="menu"
              class="w-full rounded-2xl bg-white border border-[#E2E8F0] p-2 space-y-1"
              style="box-shadow: 0 22px 48px -14px rgba(15, 23, 42, 0.22), 0 4px 12px -2px rgba(15, 23, 42, 0.06);"
            >
              <button
                v-for="item in RESEARCH_NAV_ITEMS"
                :key="item.id"
                type="button"
                role="menuitem"
                :tabindex="openMenu === 'research' ? 0 : -1"
                class="w-full min-h-[58px] px-3 py-2.5 rounded-xl text-left flex items-center gap-3.5 hover:bg-[#F4F7FB] transition-colors duration-150 group"
                @click="navigateToModule(item.id)"
              >
                <span
                  class="w-10 h-10 rounded-xl flex items-center justify-center shrink-0 transition-transform duration-150 group-hover:scale-105 border"
                  :style="{
                    backgroundColor: '#0284C714',
                    borderColor: '#0284C730',
                    color: '#0284C7',
                  }"
                  aria-hidden="true"
                >
                  <TechIcon :name="item.icon" size-class="w-[18px] h-[18px]" />
                </span>
                <span class="min-w-0 flex-1">
                  <span class="block font-display text-[14px] font-bold text-[#0F172A] leading-[1.25] group-hover:text-[#2678C5] transition-colors">
                    {{ item.label }}
                  </span>
                  <span class="block text-xs text-[#475569] leading-[1.4] mt-0.5 truncate">
                    {{ item.subtitle }}
                  </span>
                </span>
                <span
                  class="text-sm font-semibold text-[#2678C5] opacity-0 -translate-x-1.5 group-hover:opacity-100 group-hover:translate-x-0 transition-all duration-150 shrink-0"
                  aria-hidden="true"
                >
                  →
                </span>
              </button>
            </div>
          </div>
        </div>

        <button
          type="button"
          :class="[
            isDarkHeader ? 'nav-link-dark' : 'nav-link-animated',
            { 'is-active font-semibold': activeSection === 'architecture' },
          ]"
          @click="navigateToSection('architecture')"
        >
          Architecture
        </button>

        <!-- Primary Right CTA: Contact Us with Glyph-Scramble Hover -->
        <button
          type="button"
          class="group ml-2 inline-flex items-center justify-center gap-2 min-h-[42px] px-5 rounded-xl text-white text-sm font-semibold shadow-sm hover:-translate-y-0.5 hover:shadow-md transition-all duration-200"
          :class="
            activeSection === 'contact'
              ? 'bg-[#1D62A3] ring-2 ring-[#38BDF8]/40'
              : 'bg-[#2678C5] hover:bg-[#1D62A3]'
          "
          :aria-current="activeSection === 'contact' ? 'location' : undefined"
          @click="navigateToSection('contact')"
        >
          <ScrambleText text="Contact Us" />
          <span class="inline-block transition-transform duration-200 group-hover:translate-x-[3px]" aria-hidden="true">→</span>
        </button>
      </nav>

      <!-- Mobile Menu Toggle (< 1024px) -->
      <div class="flex lg:hidden items-center gap-3 ml-auto">
        <button
          type="button"
          class="inline-flex items-center justify-center min-h-[42px] min-w-[42px] rounded-xl border transition-colors"
          :class="
            isDarkHeader
              ? 'border-white/15 bg-white/10 text-[#F8FAFC] hover:bg-white/15'
              : 'border-[#E2E8F0] bg-white text-[#0F172A] hover:bg-[#F4F7FB]'
          "
          :aria-expanded="mobileDrawerOpen"
          aria-controls="mobile-nav-drawer"
          aria-label="Toggle navigation menu"
          @click="mobileDrawerOpen = !mobileDrawerOpen"
        >
          <svg
            v-if="!mobileDrawerOpen"
            class="w-5 h-5"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
          >
            <path d="M4 7h16M4 12h16M4 17h16" stroke-linecap="round" />
          </svg>
          <svg
            v-else
            class="w-5 h-5"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
          >
            <path d="M6 6l12 12M18 6L6 18" stroke-linecap="round" />
          </svg>
        </button>
      </div>
    </div>

    <!-- Mobile Slide-Out Drawer Teleported to body -->
    <Teleport to="body">
      <Transition
        enter-active-class="transition duration-200 ease-out"
        enter-from-class="opacity-0"
        enter-to-class="opacity-100"
        leave-active-class="transition duration-150 ease-in"
        leave-from-class="opacity-100"
        leave-to-class="opacity-0"
      >
        <div
          v-if="mobileDrawerOpen"
          id="mobile-nav-drawer"
          class="lg:hidden fixed inset-x-0 top-20 bottom-0 z-50 bg-slate-900/25 backdrop-blur-xs"
          @click.self="mobileDrawerOpen = false"
        >
          <div
            class="ml-auto h-full w-full max-w-sm bg-white border-l border-[#E2E8F0] shadow-elevated overflow-y-auto px-5 py-6 flex flex-col gap-2.5"
            role="dialog"
            aria-modal="true"
            aria-label="Mobile Navigation"
          >
            <button
              type="button"
              class="min-h-[46px] px-3 rounded-xl text-left text-base font-semibold text-[#0F172A] hover:bg-[#F4F7FB]"
              @click="navigateToSection('overview')"
            >
              Overview
            </button>

            <div class="rounded-2xl border border-[#E2E8F0] bg-[#F4F7FB] p-2">
              <button
                type="button"
                class="w-full min-h-[44px] px-2 flex items-center justify-between text-left font-display text-sm font-bold text-[#0F172A]"
                :aria-expanded="mobileProductsExpanded"
                @click="mobileProductsExpanded = !mobileProductsExpanded"
              >
                <span>Products</span>
                <svg
                  class="w-4 h-4 text-[#64748B] transition-transform"
                  :class="{ 'rotate-180': mobileProductsExpanded }"
                  viewBox="0 0 16 16"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                >
                  <path d="M4 6l4 4 4-4" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>
              <div v-if="mobileProductsExpanded" class="mt-1 space-y-1">
                <button
                  v-for="item in PRODUCTS_NAV_ITEMS"
                  :key="item.id"
                  type="button"
                  class="w-full min-h-[50px] px-2.5 py-2 rounded-xl text-left flex items-center gap-3 hover:bg-white transition-colors"
                  @click="navigateToModule(item.id)"
                >
                  <span
                    class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
                    :style="{
                      color: item.accent,
                      backgroundColor: `${item.accent}14`,
                      border: `1px solid ${item.accent}24`,
                    }"
                    aria-hidden="true"
                  >
                    <TechIcon :name="item.icon" size-class="w-4 h-4" />
                  </span>
                  <span class="min-w-0">
                    <span class="block font-display text-sm font-bold text-[#0F172A]">{{ item.label }}</span>
                    <span class="block text-xs text-[#64748B] truncate">{{ item.subtitle }}</span>
                  </span>
                </button>
              </div>
            </div>

            <div class="rounded-2xl border border-[#E2E8F0] bg-[#F4F7FB] p-2">
              <button
                type="button"
                class="w-full min-h-[44px] px-2 flex items-center justify-between text-left font-display text-sm font-bold text-[#0F172A]"
                :aria-expanded="mobileResearchExpanded"
                @click="mobileResearchExpanded = !mobileResearchExpanded"
              >
                <span>Our Research</span>
                <svg
                  class="w-4 h-4 text-[#64748B] transition-transform"
                  :class="{ 'rotate-180': mobileResearchExpanded }"
                  viewBox="0 0 16 16"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                >
                  <path d="M4 6l4 4 4-4" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>
              <div v-if="mobileResearchExpanded" class="mt-1 space-y-1">
                <button
                  v-for="item in RESEARCH_NAV_ITEMS"
                  :key="item.id"
                  type="button"
                  class="w-full min-h-[50px] px-2.5 py-2 rounded-xl text-left flex items-center gap-3 hover:bg-white transition-colors"
                  @click="navigateToModule(item.id)"
                >
                  <span
                    class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
                    :style="{
                      color: item.accent,
                      backgroundColor: `${item.accent}14`,
                      border: `1px solid ${item.accent}24`,
                    }"
                    aria-hidden="true"
                  >
                    <TechIcon :name="item.icon" size-class="w-4 h-4" />
                  </span>
                  <span class="min-w-0">
                    <span class="block font-display text-sm font-bold text-[#0F172A]">{{ item.label }}</span>
                    <span class="block text-xs text-[#64748B] truncate">{{ item.subtitle }}</span>
                  </span>
                </button>
              </div>
            </div>

            <button
              type="button"
              class="min-h-[46px] px-3 rounded-xl text-left text-base font-semibold text-[#0F172A] hover:bg-[#F4F7FB]"
              @click="navigateToSection('architecture')"
            >
              Architecture
            </button>

            <div class="mt-auto pt-4 border-t border-[#E2E8F0]">
              <button
                type="button"
                class="w-full btn-taikisha text-sm"
                @click="navigateToSection('contact')"
              >
                <span>Contact Us</span>
                <span class="btn-arrow" aria-hidden="true">→</span>
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </header>
</template>

<style scoped>
.nav-dropdown-panel {
  transform-origin: top right;
  transition:
    opacity 180ms cubic-bezier(0.16, 1, 0.3, 1),
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
    visibility 180ms step-end;
}

.nav-dropdown-panel.is-open {
  opacity: 1;
  transform: scale(1) translateY(0);
  visibility: visible;
  pointer-events: auto;
  transition:
    opacity 180ms cubic-bezier(0.16, 1, 0.3, 1),
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
    visibility 0ms;
}

.nav-dropdown-panel.is-closed {
  opacity: 0;
  transform: scale(0.97) translateY(-4px);
  visibility: hidden;
  pointer-events: none;
}
</style>
