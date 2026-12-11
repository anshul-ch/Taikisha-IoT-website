import type { TechIconName } from '@/components/common/TechIcon.vue';

export type ModuleId = 'i-tips' | 'i-vision' | 'i-assist' | 'xr' | 'physical-ai';
export type InterestAreaOption =
  | 'i-TIPS'
  | 'i-Vision'
  | 'i-Assist'
  | 'XR'
  | 'Physical AI'
  | 'General Inquiry';

export interface NavSubItem {
  id: ModuleId;
  label: string;
  subtitle: string;
  accent: string;
  icon: TechIconName;
  routePath: string;
}

export interface ModuleHighlight {
  icon: TechIconName;
  text: string;
}

export interface OfficeSpec {
  id: string;
  label: string;
  region: string;
  role: string;
}

export interface CompanyInfo {
  legalName: string;
  department: string;
  contactEmail: string;
  location: string;
  offices: OfficeSpec[];
}

export interface HeroContent {
  eyebrow: string;
  headlinePrimary: string;
  headlineAccent: string;
  subheadline: string;
}

export interface ModuleSpec {
  id: ModuleId;
  index?: string;
  category: 'Products' | 'Our Research';
  name: string;
  shortTitle: string;
  tagline: string;
  fullTitle: string;
  interestArea: InterestAreaOption;
  accent: string;
  accentSoft: string;
  icon: TechIconName;
  routePath: string;
  eyebrow: string;
  stageSentence?: string;
  chips?: [string, string, string];
  summary: string;
  highlights: string[];
  highlightItems: ModuleHighlight[];
  exploreLabel: string;
  phase2Overview: string;
  architecturePoints: { title: string; detail: string }[];
  deploymentProfile: { label: string; value: string }[];
}

export interface ArchModuleCatalogItem {
  id: ModuleId;
  index: string;
  name: string;
  subtitle: string;
  icon: TechIconName;
  accent: string;
  accentSoft: string;
  accentText: string;
  hardwareIds: Array<'plc' | 'camera' | 'robotics'>;
  standaloneNote: string;
  integratedNote: string;
}

export interface ArchHardwareCatalogItem {
  id: 'plc' | 'camera' | 'robotics';
  index: string;
  icon: TechIconName;
  label: string;
  protocols: string;
}

export interface ArchitectureCatalog {
  busName: string;
  protocols: string[];
  modules: ArchModuleCatalogItem[];
  hardware: ArchHardwareCatalogItem[];
}

export interface SiteContentPayload {
  version: string;
  company: CompanyInfo;
  hero: HeroContent;
  interestAreas: InterestAreaOption[];
  products: ModuleSpec[];
  research: ModuleSpec[];
  architecture: ArchitectureCatalog;
}
