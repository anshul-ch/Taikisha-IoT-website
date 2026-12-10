import { computed, nextTick, ref } from 'vue';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import type {
  ArchitectureCatalog,
  CompanyInfo,
  HeroContent,
  InterestAreaOption,
  ModuleId,
  ModuleSpec,
  NavSubItem,
  SiteContentPayload,
} from '@/types/content';

const EMPTY_CONTENT: SiteContentPayload = {
  version: '',
  company: {
    legalName: 'Taikisha Engineering India Pvt. Ltd.',
    department: 'IoT Department',
    contactEmail: 'contact@taikishaindia.com',
    location: 'Gurugram HQ (NCR), India',
    offices: [
      {
        id: 'gurugram',
        label: 'Gurugram HQ',
        region: 'National Capital Region (NCR)',
        role: 'Corporate Headquarters & Core IoT Engineering Center, National Capital Region (NCR), India',
      },
    ],
  },
  hero: {
    eyebrow: 'TAIKISHA INDIA · IOT DEPARTMENT',
    headlinePrimary: 'Where Industrial Engineering',
    headlineAccent: 'Meets Intelligence.',
    subheadline: 'In-house IoT platforms & applied R&D by Taikisha India.',
  },
  interestAreas: ['i-TIPS', 'i-Vision', 'i-Assist', 'XR', 'i-Motion', 'General Inquiry'],
  products: [],
  research: [],
  architecture: {
    busName: 'Air-Gapped On-Premise Integration Bus',
    protocols: ['OPC-UA', 'Modbus TCP', 'RTSP / GigE', 'Local REST / gRPC'],
    modules: [],
    hardware: [],
  },
};

const contentState = ref<SiteContentPayload>(EMPTY_CONTENT);
const contentLoaded = ref(false);
const contentError = ref<string | null>(null);
let inflightPromise: Promise<void> | null = null;

function getApiBaseUrl(): string {
  const raw = (import.meta.env.VITE_API_BASE_URL || '').trim();
  return raw.replace(/\/+$/, '');
}

async function applyStaticPreviewFallback(): Promise<boolean> {
  if (import.meta.env.VITE_STATIC_PREVIEW === 'true') {
    const mod = await import('@/data/staticPreviewCatalog');
    contentState.value = mod.STATIC_PREVIEW_CATALOG;
    contentLoaded.value = true;
    contentError.value = null;
    return true;
  }
  return false;
}

export async function loadSiteContent(): Promise<void> {
  if (contentLoaded.value) return;
  if (inflightPromise) return inflightPromise;

  inflightPromise = (async () => {
    const endpoint = `${getApiBaseUrl()}/api/content`;
    try {
      const response = await fetch(endpoint, {
        method: 'GET',
        headers: { Accept: 'application/json' },
      });
      const contentType = response.headers.get('content-type') || '';
      if (response.ok && contentType.includes('application/json')) {
        const payload = (await response.json()) as SiteContentPayload;
        if (payload && Array.isArray(payload.products) && Array.isArray(payload.research)) {
          contentState.value = payload;
          contentLoaded.value = true;
          contentError.value = null;
          await nextTick();
          ScrollTrigger.refresh();
          return;
        }
      }
      if (await applyStaticPreviewFallback()) {
        await nextTick();
        ScrollTrigger.refresh();
        return;
      }
      contentError.value = 'Unable to load authoritative catalog from /api/content.';
    } catch {
      if (await applyStaticPreviewFallback()) {
        await nextTick();
        ScrollTrigger.refresh();
        return;
      }
      contentError.value = 'Unable to connect to the Taikisha IoT API service.';
    } finally {
      inflightPromise = null;
    }
  })();

  return inflightPromise;
}

export function useSiteContent() {
  const company = computed<CompanyInfo>(() => contentState.value.company);
  const hero = computed<HeroContent>(() => contentState.value.hero);
  const interestAreas = computed<InterestAreaOption[]>(() => contentState.value.interestAreas);
  const products = computed<ModuleSpec[]>(() => contentState.value.products);
  const research = computed<ModuleSpec[]>(() => contentState.value.research);
  const architecture = computed<ArchitectureCatalog>(() => contentState.value.architecture);

  const allModules = computed<ModuleSpec[]>(() => [
    ...contentState.value.products,
    ...contentState.value.research,
  ]);

  const moduleMap = computed<Partial<Record<ModuleId, ModuleSpec>>>(() => {
    const map: Partial<Record<ModuleId, ModuleSpec>> = {};
    for (const mod of allModules.value) {
      map[mod.id] = mod;
    }
    return map;
  });

  const productsNavItems = computed<NavSubItem[]>(() =>
    contentState.value.products.map((m) => ({
      id: m.id,
      label: m.name,
      subtitle: m.shortTitle,
      accent: m.accent,
      icon: m.icon,
      routePath: m.routePath,
    })),
  );

  const researchNavItems = computed<NavSubItem[]>(() =>
    contentState.value.research.map((m) => ({
      id: m.id,
      label: m.name,
      subtitle: m.shortTitle,
      accent: m.accent,
      icon: m.icon,
      routePath: m.routePath,
    })),
  );

  return {
    content: contentState,
    contentLoaded,
    contentError,
    company,
    hero,
    interestAreas,
    products,
    research,
    architecture,
    allModules,
    moduleMap,
    productsNavItems,
    researchNavItems,
    loadSiteContent,
  };
}
