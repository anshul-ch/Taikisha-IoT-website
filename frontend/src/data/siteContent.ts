import type { TechIconName } from '@/components/common/TechIcon.vue';

export type ModuleId = 'i-tips' | 'i-vision' | 'i-assist' | 'xr' | 'i-motion';
export type InterestAreaOption =
  | 'i-TIPS'
  | 'i-Vision'
  | 'i-Assist'
  | 'XR'
  | 'i-Motion'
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

export interface ModuleSpec {
  id: ModuleId;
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
  summary: string;
  highlights: string[];
  highlightItems: ModuleHighlight[];
  exploreLabel: string;
  phase2Overview: string;
  architecturePoints: { title: string; detail: string }[];
  deploymentProfile: { label: string; value: string }[];
}

export interface OverviewPillar {
  index: string;
  icon: TechIconName;
  title: string;
  description: string;
  tag: string;
}

export interface DeliveryStage {
  step: string;
  title: string;
  summary: string;
  deliverable: string;
}

export const COMPANY_INFO = {
  legalName: 'Taikisha Engineering India Pvt. Ltd.',
  department: 'IoT Department',
  contactEmail: 'contact@taikishaindia.com',
  location: 'Gurugram HQ · Pune Branch, India',
  offices: [
    {
      id: 'gurugram',
      label: 'Gurugram HQ',
      region: 'National Capital Region (NCR)',
      role: 'Corporate Headquarters & Core IoT Engineering',
    },
    {
      id: 'pune',
      label: 'Pune Branch',
      region: 'Maharashtra, Western India',
      role: 'Industrial Automation, Vision & Robotics Hub',
    },
  ],
  repositoryUrl: 'https://github.com/anshul-ch/Taikisha-IoT-website',
} as const;

export const HERO_CONTENT = {
  eyebrow: 'TAIKISHA INDIA · IOT DEPARTMENT',
  headlinePrimary: 'Where Industrial Engineering',
  headlineAccent: 'Meets Intelligence.',
  subheadline: 'In-house IoT platforms & applied R&D by Taikisha India.',
} as const;

export const OVERVIEW_CONTENT = {
  eyebrow: 'WHO WE ARE',
  headlinePrimary: 'In-house engineering from concept to',
  headlineAccent: 'live plant deployment.',
  subcopy:
    'Taikisha India’s IoT Department designs, builds, and commissions industrial software, visual AI, and spatial systems engineered around real plant floors.',
  pillars: [
    {
      index: '01',
      icon: 'cpu',
      title: 'End-to-End In-House Development',
      description:
        'Full source ownership across SCADA collectors, AI models, and edge interfaces—tailored directly to your production lines without vendor lock-in.',
      tag: 'SOURCE OWNERSHIP',
    },
    {
      index: '02',
      icon: 'shield-check',
      title: 'Proven On-Premise Deployment',
      description:
        'Engineered for air-gapped factory LANs so production telemetry, camera feeds, and plant manuals never leave your company infrastructure.',
      tag: 'AIR-GAPPED LAN',
    },
    {
      index: '03',
      icon: 'layers',
      title: 'Modular by Design',
      description:
        'Deploy any single platform standalone on day one, then link modules over a unified local bus as plant digitalization expands.',
      tag: 'STANDALONE OR INTEGRATED',
    },
  ] as OverviewPillar[],
} as const;

export const PRODUCT_MODULES: ModuleSpec[] = [
  {
    id: 'i-tips',
    category: 'Products',
    name: 'i-TIPS',
    shortTitle: 'Integrated Plant Suite',
    tagline: 'Industrial SCADA & OEE Intelligence',
    fullTitle: 'i-TIPS — Integrated Plant Suite',
    interestArea: 'i-TIPS',
    accent: '#2678C5',
    accentSoft: '#EBF4FC',
    icon: 'activity',
    routePath: '/products/i-tips',
    eyebrow: 'PRODUCTS · 01 / 03',
    summary:
      'Unified industrial SCADA uniting real-time production and runtime tracking, shift OEE analytics, and proactive equipment health monitoring across the plant floor.',
    highlights: [
      'Unified SCADA view with live production and runtime tracking across multi-vendor PLCs',
      'Deterministic OEE analytics comparing availability, performance, and quality by shift',
      'Proactive equipment health monitoring to detect thermal, load, and cycle drift early',
    ],
    highlightItems: [
      {
        icon: 'activity',
        text: 'Unified SCADA view with live production and runtime tracking across multi-vendor PLCs',
      },
      {
        icon: 'gauge',
        text: 'Deterministic OEE analytics comparing availability, performance, and quality by shift',
      },
      {
        icon: 'shield-check',
        text: 'Proactive equipment health monitoring to detect thermal, load, and cycle drift early',
      },
    ],
    exploreLabel: 'Explore i-TIPS Architecture',
    phase2Overview:
      'i-TIPS unifies multi-vendor PLCs, energy meters, conveyors, and process controllers into an operator-clear SCADA suite deployed entirely inside the plant network.',
    architecturePoints: [
      {
        title: 'Protocol-Native Edge Collectors',
        detail:
          'High-frequency ingestion across OPC-UA, Modbus TCP, MQTT, and vendor-specific PLC gateways.',
      },
      {
        title: 'Live OEE & Runtime Engine',
        detail:
          'Deterministic shift calculation, micro-stop classification, and bottleneck attribution per station.',
      },
      {
        title: 'Equipment Health Monitoring',
        detail:
          'Baseline drift monitoring for motors, curing ovens, air-handling units, and robotic paint booths.',
      },
    ],
    deploymentProfile: [
      { label: 'Hosting Model', value: '100% On-Premise / Plant LAN' },
      { label: 'Integration Mode', value: 'Standalone or Native Bridge to i-Assist & XR' },
      {
        label: 'Target Environments',
        value: 'Automotive Paint Shops, General Manufacturing, HVAC Plants',
      },
    ],
  },
  {
    id: 'i-vision',
    category: 'Products',
    name: 'i-Vision',
    shortTitle: 'Industrial Vision',
    tagline: 'No-Code Visual AI & AI Studio',
    fullTitle: 'i-Vision — Industrial Vision',
    interestArea: 'i-Vision',
    accent: '#4F46E5',
    accentSoft: '#EEF2FF',
    icon: 'scan-eye',
    routePath: '/products/i-vision',
    eyebrow: 'PRODUCTS · 02 / 03',
    summary:
      'No-code industrial computer vision combining a drag-and-drop workflow builder, live multi-camera monitoring, automated alerts, and an in-house AI Studio for dataset annotation, model training, and evaluation.',
    highlights: [
      'Drag-and-drop vision workflow builder linking cameras, inference nodes, and PLC outputs',
      'Live multi-camera monitoring with instant automated quality and safety-zone alerts',
      'Built-in AI Studio for on-premise dataset annotation, model training, and evaluation',
    ],
    highlightItems: [
      {
        icon: 'workflow',
        text: 'Drag-and-drop vision workflow builder linking cameras, inference nodes, and PLC outputs',
      },
      {
        icon: 'bell-ring',
        text: 'Live multi-camera monitoring with instant automated quality and safety-zone alerts',
      },
      {
        icon: 'sparkles',
        text: 'Built-in AI Studio for on-premise dataset annotation, model training, and evaluation',
      },
    ],
    exploreLabel: 'Explore i-Vision Studio',
    phase2Overview:
      'i-Vision replaces fragile hand-coded inspection scripts with a governed, no-code industrial computer-vision suite engineered to run on local factory GPU servers.',
    architecturePoints: [
      {
        title: 'Drag-and-Drop Workflow Canvas',
        detail:
          'Compose camera ingestion, ROI cropping, multi-model inference, and PLC relay actions without writing code.',
      },
      {
        title: 'In-House AI Studio',
        detail:
          'End-to-end dataset annotation, versioned model training, and precision/recall evaluation on local GPUs.',
      },
      {
        title: 'Live Multi-Camera Alerts',
        detail:
          'Low-latency on-premise execution synchronized with line triggers, conveyors, and safety interlocks.',
      },
    ],
    deploymentProfile: [
      { label: 'Camera Support', value: 'Standard IP (RTSP), GigE Vision, Industrial USB3' },
      { label: 'Training Pipeline', value: 'On-Premise AI Studio (Zero Cloud Image Upload)' },
      { label: 'Primary Use Cases', value: 'Surface Defects, Part Presence, PPE & Zone Safety' },
    ],
  },
  {
    id: 'i-assist',
    category: 'Products',
    name: 'i-Assist',
    shortTitle: 'Industrial Assist',
    tagline: '100% On-Premise Multilingual AI',
    fullTitle: 'i-Assist — Industrial Assist',
    interestArea: 'i-Assist',
    accent: '#0D9488',
    accentSoft: '#F0FDFA',
    icon: 'mic',
    routePath: '/products/i-assist',
    eyebrow: 'PRODUCTS · 03 / 03',
    summary:
      'Local, air-gapped voice and chat industrial assistant supporting English, Hindi, and Japanese—deployable standalone for SOP knowledge or natively integrated with i-TIPS and i-Vision.',
    highlights: [
      '100% on-premise air-gapped inference keeping SOPs and plant telemetry strictly internal',
      'Multilingual voice and chat assistant fluent in English, Hindi (हिन्दी), and Japanese (日本語)',
      'Deployable standalone on day one or natively connected to live i-TIPS & i-Vision context',
    ],
    highlightItems: [
      {
        icon: 'lock',
        text: '100% on-premise air-gapped inference keeping SOPs and plant telemetry strictly internal',
      },
      {
        icon: 'languages',
        text: 'Multilingual voice and chat assistant fluent in English, Hindi (हिन्दी), and Japanese (日本語)',
      },
      {
        icon: 'link',
        text: 'Deployable standalone on day one or natively connected to live i-TIPS & i-Vision context',
      },
    ],
    exploreLabel: 'Explore i-Assist Core',
    phase2Overview:
      'i-Assist helps operators, maintenance engineers, and plant managers resolve faults faster in their preferred language while keeping all industrial data inside the factory network.',
    architecturePoints: [
      {
        title: 'Air-Gapped On-Premise Core',
        detail:
          'Local LLM, speech-to-text, and retrieval pipelines deployed inside your factory DMZ with RBAC.',
      },
      {
        title: 'Multilingual Voice & Chat',
        detail:
          'Seamless technical troubleshooting across English, Hindi, and Japanese shop-floor teams.',
      },
      {
        title: 'Standalone or Native Integration',
        detail:
          'Queries manuals standalone or pulls live alarm history from i-TIPS and defect events from i-Vision.',
      },
    ],
    deploymentProfile: [
      { label: 'Data Residency', value: '100% On-Premise · Air-Gap Ready' },
      { label: 'Languages', value: 'English · हिन्दी (Hindi) · 日本語 (Japanese)' },
      { label: 'Interface Modes', value: 'Web Console, Shop-Floor Tablet, Hands-Free Voice' },
    ],
  },
];

export const RESEARCH_MODULES: ModuleSpec[] = [
  {
    id: 'xr',
    category: 'Our Research',
    name: 'XR',
    shortTitle: 'Extended Reality',
    tagline: 'Spatial Digital Twins & Operator Training',
    fullTitle: 'XR — Extended Reality',
    interestArea: 'XR',
    accent: '#0284C7',
    accentSoft: '#E0F2FE',
    icon: 'box-3d',
    routePath: '/research/xr',
    eyebrow: 'OUR RESEARCH · 01 / 02',
    summary:
      'Spatial engineering research bringing interactive 3D plant walkthroughs, guided equipment maintenance, and safe operator training to industrial floors.',
    highlights: [
      'Full-scale interactive 3D plant walkthroughs for design sign-off and remote inspection',
      'Step-by-step guided maintenance overlays highlighting serviceable assemblies and LOTO points',
      'Safe virtual operator training inside automated paint booths before physical startup',
    ],
    highlightItems: [
      {
        icon: 'box-3d',
        text: 'Full-scale interactive 3D plant walkthroughs for design sign-off and remote inspection',
      },
      {
        icon: 'wrench',
        text: 'Step-by-step guided maintenance overlays highlighting serviceable assemblies and LOTO points',
      },
      {
        icon: 'hard-hat',
        text: 'Safe virtual operator training inside automated paint booths before physical startup',
      },
    ],
    exploreLabel: 'Explore XR Research',
    phase2Overview:
      'Our Extended Reality research lab bridges CAD plant layouts, real-time WebGL visualization, and headset-ready spatial workflows to shorten commissioning cycles and elevate operator safety.',
    architecturePoints: [
      {
        title: 'CAD-to-WebGL Optimization',
        detail:
          'Draco-compressed industrial glTF pipelines running smoothly from tablets to 75" exhibition LEDs.',
      },
      {
        title: 'Guided Maintenance Hotspots',
        detail:
          'Interactive inspection anchors tied directly to maintenance checklists and lockout-tagout procedures.',
      },
      {
        title: 'Safe Virtual Commissioning',
        detail:
          'Train operators on emergency stops, booth ergonomics, and hazard zones prior to physical startup.',
      },
    ],
    deploymentProfile: [
      { label: 'Asset Pipeline', value: 'glTF / .glb + Local Draco WASM Decoders' },
      { label: 'Target Devices', value: 'Desktop WebGL, Large LED Displays, Standalone XR Headsets' },
      { label: 'Research Focus', value: '3D Plant Walkthroughs, Guided Maintenance, Safe Training' },
    ],
  },
  {
    id: 'i-motion',
    category: 'Our Research',
    name: 'i-Motion',
    shortTitle: 'Autonomous Motion & Robotics',
    tagline: 'Active Prototype · Control Loops & Conveyor Robotics',
    fullTitle: 'i-Motion — Autonomous Motion & Robotics',
    interestArea: 'i-Motion',
    accent: '#D97706',
    accentSoft: '#FFFBEB',
    icon: 'bot',
    routePath: '/research/i-motion',
    eyebrow: 'OUR RESEARCH · 02 / 02 · ACTIVE PROTOTYPE',
    summary:
      'Applied robotics and embedded control research—from our active self-balancing inverted pendulum prototype running a real-time Python control loop on Raspberry Pi to future vision-guided robotic arms picking and placing on moving conveyors.',
    highlights: [
      'Self-balancing inverted pendulum prototype running a real-time Python PID control loop on Raspberry Pi',
      'Real-time IMU and encoder feedback achieving deterministic millisecond edge stabilization',
      'Future vision-guided robotic arms synchronized to pick and place parts on moving conveyors',
    ],
    highlightItems: [
      {
        icon: 'scale',
        text: 'Self-balancing inverted pendulum prototype running a real-time Python PID control loop on Raspberry Pi',
      },
      {
        icon: 'cpu',
        text: 'Real-time IMU and encoder feedback achieving deterministic millisecond edge stabilization',
      },
      {
        icon: 'conveyor',
        text: 'Future vision-guided robotic arms synchronized to pick and place parts on moving conveyors',
      },
    ],
    exploreLabel: 'Explore i-Motion Lab',
    phase2Overview:
      'i-Motion combines embedded control theory, machine vision, and robotic kinematics to move intelligence beyond dashboards directly into high-precision physical actuation.',
    architecturePoints: [
      {
        title: 'Raspberry Pi Python Control Loop',
        detail:
          'Closed-loop PID and state-space stabilization validated on our physical self-balancing inverted pendulum bench.',
      },
      {
        title: 'Conveyor-Synchronized Kinematics',
        detail:
          'Encoder and i-Vision pose fusion guiding robotic end-effectors onto continuously moving production belts.',
      },
      {
        title: 'Safe Industrial Cell Integration',
        detail:
          'Velocity-bounded trajectories built to coexist with plant PLC safety curtains and interlocks.',
      },
    ],
    deploymentProfile: [
      { label: 'Prototype Hardware', value: 'Raspberry Pi · Python Real-Time Control Loop + IMU' },
      { label: 'Perception Link', value: 'Optical Encoders + i-Vision Pose Estimation' },
      {
        label: 'Roadmap Focus',
        value: 'Inverted Pendulum Bench → Moving-Conveyor Pick & Place Robotics',
      },
    ],
  },
];

export const ALL_MODULES: ModuleSpec[] = [...PRODUCT_MODULES, ...RESEARCH_MODULES];

export const MODULE_MAP: Record<ModuleId, ModuleSpec> = {
  'i-tips': PRODUCT_MODULES[0],
  'i-vision': PRODUCT_MODULES[1],
  'i-assist': PRODUCT_MODULES[2],
  xr: RESEARCH_MODULES[0],
  'i-motion': RESEARCH_MODULES[1],
};

export const PRODUCTS_NAV_ITEMS: NavSubItem[] = PRODUCT_MODULES.map((m) => ({
  id: m.id,
  label: m.name,
  subtitle: m.shortTitle,
  accent: m.accent,
  icon: m.icon,
  routePath: m.routePath,
}));

export const RESEARCH_NAV_ITEMS: NavSubItem[] = RESEARCH_MODULES.map((m) => ({
  id: m.id,
  label: m.name,
  subtitle: m.shortTitle,
  accent: m.accent,
  icon: m.icon,
  routePath: m.routePath,
}));

export const DELIVERY_STAGES: DeliveryStage[] = [
  {
    step: '01',
    title: 'Research & Prototype',
    summary:
      'Site study, PLC/camera audit, and rapid proof-of-value bench validation tailored to your exact production constraints.',
    deliverable: 'Validated Pilot Architecture',
  },
  {
    step: '02',
    title: 'In-House Engineering',
    summary:
      'Custom protocol adapters, vision models, UI workflows, and edge appliances engineered directly by Taikisha India.',
    deliverable: 'Factory-Tested Release',
  },
  {
    step: '03',
    title: 'On-Premise Deployment',
    summary:
      'Zero-disruption commissioning inside your plant LAN with strict cybersecurity hardening and operator training.',
    deliverable: 'Live Production Handover',
  },
  {
    step: '04',
    title: 'Scale & Support',
    summary:
      'Multi-line rollout, model retraining lifecycle, and long-term engineering support across global plant standards.',
    deliverable: 'Enterprise Plant Rollout',
  },
];

export const INTEREST_AREA_OPTIONS: InterestAreaOption[] = [
  'i-TIPS',
  'i-Vision',
  'i-Assist',
  'XR',
  'i-Motion',
  'General Inquiry',
];
