<script setup lang="ts">
import { computed, type Component } from 'vue';
import {
  Activity,
  BellRing,
  Bot,
  Box,
  Building2,
  Camera,
  Cog,
  Cpu,
  Gauge,
  HardHat,
  Languages,
  Layers,
  Link2,
  Lock,
  Mail,
  MapPin,
  Maximize2,
  Mic,
  Scale,
  ScanEye,
  Server,
  ShieldCheck,
  Sparkles,
  Workflow,
  Wrench,
} from 'lucide-vue-next';

export type TechIconName =
  | 'activity'
  | 'gauge'
  | 'shield-check'
  | 'cpu'
  | 'layers'
  | 'scan-eye'
  | 'workflow'
  | 'sparkles'
  | 'bell-ring'
  | 'languages'
  | 'mic'
  | 'lock'
  | 'link'
  | 'box-3d'
  | 'wrench'
  | 'hard-hat'
  | 'scale'
  | 'bot'
  | 'conveyor'
  | 'server'
  | 'camera'
  | 'building'
  | 'map-pin'
  | 'mail'
  | 'maximize';

interface Props {
  name: TechIconName;
  sizeClass?: string;
}

const props = withDefaults(defineProps<Props>(), {
  sizeClass: 'w-5 h-5',
});

const ICON_MAP: Record<TechIconName, Component> = {
  activity: Activity,
  gauge: Gauge,
  'shield-check': ShieldCheck,
  cpu: Cpu,
  layers: Layers,
  'scan-eye': ScanEye,
  workflow: Workflow,
  sparkles: Sparkles,
  'bell-ring': BellRing,
  languages: Languages,
  mic: Mic,
  lock: Lock,
  link: Link2,
  'box-3d': Box,
  wrench: Wrench,
  'hard-hat': HardHat,
  scale: Scale,
  bot: Bot,
  conveyor: Cog,
  server: Server,
  camera: Camera,
  building: Building2,
  'map-pin': MapPin,
  mail: Mail,
  maximize: Maximize2,
};

const resolvedIcon = computed(() => ICON_MAP[props.name] ?? Activity);
</script>

<template>
  <component
    :is="resolvedIcon"
    :class="sizeClass"
    :stroke-width="1.85"
    aria-hidden="true"
  />
</template>
