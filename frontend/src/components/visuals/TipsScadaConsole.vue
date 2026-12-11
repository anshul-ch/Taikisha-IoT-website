<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, type CSSProperties } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

type PanelId =
  | 'dashboards'
  | 'scada-screens'
  | 'ems'
  | 'ppms'
  | 'alerting'
  | 'plc-configs'
  | 'designer';

interface SidebarItem {
  id: PanelId;
  label: string;
}

const SIDEBAR_ITEMS: SidebarItem[] = [
  { id: 'dashboards', label: 'Dashboards' },
  { id: 'scada-screens', label: 'SCADA Screens' },
  { id: 'ems', label: 'EMS' },
  { id: 'ppms', label: 'PPMS' },
  { id: 'alerting', label: 'Alerting' },
  { id: 'plc-configs', label: 'PLC Configs' },
];

const AUTO_CYCLE_PANELS: PanelId[] = [
  'dashboards',
  'scada-screens',
  'ems',
  'ppms',
  'alerting',
  'plc-configs',
];

const PANEL_TITLES: Record<PanelId, string> = {
  dashboards: 'Live Telemetry & Condition Dashboards',
  'scada-screens': 'Live Plant-Floor SCADA Schematic',
  ems: 'EMS · Energy Management & Power Quality',
  ppms: 'PPMS · Production, Takt & OEE Monitor',
  alerting: 'Active Alarms & Automated Alerting Rules',
  'plc-configs': 'Multi-PLC Connections & Protocol Configs',
  designer: 'SCADA Designer · Live Widget Canvas',
};

interface PlcNode {
  id: string;
  name: string;
  proto: string;
  ip: string;
  rate: string;
  tags: number;
  online: boolean;
}

const plcNodes = ref<PlcNode[]>([
  { id: 's7', name: 'Siemens S7-1500', proto: 'OPC-UA', ip: '10.24.8.12', rate: '12 ms', tags: 148, online: true },
  { id: 'melsec', name: 'Mitsubishi MELSEC', proto: 'MC-TCP', ip: '10.24.8.19', rate: '18 ms', tags: 96, online: true },
  { id: 'ab', name: 'Allen-Bradley CLX', proto: 'EtherNet/IP', ip: '10.24.8.24', rate: '15 ms', tags: 112, online: true },
]);

const extraPlcTemplates: PlcNode[] = [
  { id: 'omron', name: 'Omron NX102', proto: 'OPC-UA', ip: '10.24.8.31', rate: '14 ms', tags: 64, online: true },
  { id: 'modbus', name: 'Energy Meter Gateway', proto: 'Modbus TCP', ip: '10.24.8.41', rate: '21 ms', tags: 42, online: true },
];
let extraPlcCursor = 0;

interface AlarmItem {
  id: string;
  title: string;
  source: string;
  severity: 'warn' | 'crit';
  value: string;
  time: string;
  acked: boolean;
}

const alarms = ref<AlarmItem[]>([
  {
    id: 'alm-lube',
    title: 'Lube Tank Low-Warn',
    source: 'Paint Line 01 · Hydraulic Unit',
    severity: 'warn',
    value: '87% · Threshold < 88%',
    time: '09:58:14',
    acked: false,
  },
  {
    id: 'alm-oven',
    title: 'Oven Z2 Temp Drift',
    source: 'Curing Oven Zone 2 · Burner B',
    severity: 'crit',
    value: '186.4 °C · Band 180±4 °C',
    time: '10:12:41',
    acked: false,
  },
]);

const unackedAlarmCount = computed(() => alarms.value.filter((a) => !a.acked).length);

function toggleAlarmAck(id: string): void {
  userPinned.value = true;
  const target = alarms.value.find((a) => a.id === id);
  if (target) target.acked = !target.acked;
}

function resetAlarms(): void {
  userPinned.value = true;
  alarms.value.forEach((a) => {
    a.acked = false;
  });
}

function addDemoPlc(): void {
  userPinned.value = true;
  if (extraPlcCursor < extraPlcTemplates.length) {
    plcNodes.value.push({ ...extraPlcTemplates[extraPlcCursor] });
    extraPlcCursor += 1;
  } else {
    plcNodes.value = plcNodes.value.slice(0, 3);
    extraPlcCursor = 0;
  }
}

// ─── SCADA Screens Authentic Plant HMI Sub-Screens ───────────────────────────
type HmiSubScreenId = 'booth-oven' | 'utility-tanks' | 'conveyor-line';

const HMI_SUB_SCREENS: Array<{ id: HmiSubScreenId; label: string }> = [
  { id: 'booth-oven', label: 'Paint Booth & Oven HMI' },
  { id: 'utility-tanks', label: 'Utility & Tank Farm HMI' },
  { id: 'conveyor-line', label: 'Conveyor & Line HMI' },
];

const activeHmiScreen = ref<HmiSubScreenId>('booth-oven');
const supplyValveOpen = ref(true);
const exhaustDamperAuto = ref(true);
const activeDutyPump = ref<'P-01' | 'P-02'>('P-01');

function selectHmiScreen(id: HmiSubScreenId): void {
  userPinned.value = true;
  activeHmiScreen.value = id;
}

function toggleSupplyValve(): void {
  userPinned.value = true;
  supplyValveOpen.value = !supplyValveOpen.value;
}

function toggleExhaustDamper(): void {
  userPinned.value = true;
  exhaustDamperAuto.value = !exhaustDamperAuto.value;
}

function swapDutyPump(): void {
  userPinned.value = true;
  activeDutyPump.value = activeDutyPump.value === 'P-01' ? 'P-02' : 'P-01';
}

// ─── SCADA Designer Live Draggable PLC Tag Widgets ───────────────────────────
interface DesignerWidget {
  id: string;
  tag: string;
  label: string;
  unit: string;
  plc: string;
  accent: string;
  x: number; // % of canvas width
  y: number; // % of canvas height
}

const designerCanvasRef = ref<HTMLElement | null>(null);
const designerWidgets = reactive<DesignerWidget[]>([
  { id: 'w1', tag: 'DB10.BOOTH_TEMP', label: 'Booth A1 Temp', unit: '°C', plc: 'S7-1500', accent: '#2678C5', x: 18, y: 28 },
  { id: 'w2', tag: 'D204.OVEN_Z2', label: 'Oven Z2 Heat', unit: '°C', plc: 'MELSEC', accent: '#D97706', x: 64, y: 26 },
  { id: 'w3', tag: 'CLX.CONV_SPD', label: 'Conveyor Line', unit: 'm/min', plc: 'CLX', accent: '#0D9488', x: 22, y: 72 },
  { id: 'w4', tag: 'DB12.LUBE_LVL', label: 'Lube Tank', unit: '%', plc: 'S7-1500', accent: '#16A34A', x: 68, y: 70 },
]);
const draggingWidgetId = ref<string | null>(null);

function startWidgetDrag(widgetId: string, e: PointerEvent): void {
  e.stopPropagation();
  userPinned.value = true;
  draggingWidgetId.value = widgetId;
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
}

function moveWidgetDrag(e: PointerEvent): void {
  if (!draggingWidgetId.value || !designerCanvasRef.value) return;
  const rect = designerCanvasRef.value.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;
  const widget = designerWidgets.find((w) => w.id === draggingWidgetId.value);
  if (!widget) return;
  const rawX = ((e.clientX - rect.left) / rect.width) * 100;
  const rawY = ((e.clientY - rect.top) / rect.height) * 100;
  widget.x = Math.max(14, Math.min(86, Math.round(rawX / 2) * 2));
  widget.y = Math.max(18, Math.min(82, Math.round(rawY / 2) * 2));
}

function endWidgetDrag(): void {
  draggingWidgetId.value = null;
}

function resetDesignerLayout(): void {
  userPinned.value = true;
  const defaults = [
    { x: 18, y: 28 },
    { x: 64, y: 26 },
    { x: 22, y: 72 },
    { x: 68, y: 70 },
  ];
  designerWidgets.forEach((w, idx) => {
    w.x = defaults[idx].x;
    w.y = defaults[idx].y;
  });
}

// ─── Console State & Interactive 3D Perspective ──────────────────────────────
const stageRef = ref<HTMLElement | null>(null);
const activePanel = ref<PanelId>('dashboards');
const isHoverPaused = ref(false);
const userPinned = ref(false);
const elapsed = ref(0);
const clockText = ref('10:42:18 IST');

const targetRotX = ref(2.2);
const targetRotY = ref(-3.5);
const currentRotX = ref(2.2);
const currentRotY = ref(-3.5);

let rafId: number | null = null;
let startTs = 0;
let autoCycleAccum = 0;
let lastFrameTs = 0;
let clockInterval: number | null = null;

function formatIstClock(): string {
  try {
    return (
      new Intl.DateTimeFormat('en-IN', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false,
        timeZone: 'Asia/Kolkata',
      }).format(new Date()) + ' IST'
    );
  } catch {
    return '10:42:18 IST';
  }
}

function selectPanel(id: PanelId, pin = true): void {
  activePanel.value = id;
  autoCycleAccum = 0;
  if (pin) userPinned.value = true;
}

function resumeAutoCycle(): void {
  userPinned.value = false;
  autoCycleAccum = 0;
}

// ─── Live Waveforms & Computed Metrics ───────────────────────────────────────
function buildMultiLinePath(
  width: number,
  baseY: number,
  amp: number,
  freq: number,
  phase: number,
  speed: number,
): string {
  const t = elapsed.value;
  const pts: string[] = [];
  for (let x = 6; x <= width - 6; x += 6) {
    const u = (x - 6) / (width - 12);
    const y =
      baseY +
      Math.sin(u * freq - t * speed + phase) * amp +
      Math.cos(u * freq * 0.48 + t * speed * 0.55 + phase) * (amp * 0.36);
    pts.push(`${x === 6 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`);
  }
  return pts.join(' ');
}

// Dashboards metrics
const axisXPath = computed(() => buildMultiLinePath(260, 44, 10.5, 9.5, 0.0, 2.2));
const axisYPath = computed(() => buildMultiLinePath(260, 52, 9.2, 8.2, 1.4, 1.9));
const axisZPath = computed(() => buildMultiLinePath(260, 60, 8.0, 7.4, 2.8, 2.5));
const spindleVibPath = computed(() => buildMultiLinePath(260, 50, 12.5, 13.0, 0.6, 3.1));
const hydraulicTempLine = computed(() => buildMultiLinePath(340, 44, 7.5, 6.2, 0.4, 1.25));
const hydraulicTempArea = computed(() => `${hydraulicTempLine.value} L 334 74 L 6 74 Z`);

const currentXVal = computed(() => (18.4 + Math.sin(elapsed.value * 1.6) * 0.9).toFixed(1));
const currentYVal = computed(() => (16.8 + Math.cos(elapsed.value * 1.4) * 0.8).toFixed(1));
const currentZVal = computed(() => (15.9 + Math.sin(elapsed.value * 1.9 + 1) * 0.7).toFixed(1));
const spindleRms = computed(() => (2.14 + Math.sin(elapsed.value * 2.1) * 0.28).toFixed(2));
const oilTempC = computed(() => (46.8 + Math.sin(elapsed.value * 0.85) * 0.9).toFixed(1));
const lubeTankPct = computed(() => Math.round(87 + Math.sin(elapsed.value * 0.45) * 0.6));
const hydTankPct = computed(() => Math.round(90 + Math.cos(elapsed.value * 0.38) * 0.6));

// SCADA Screens live authentic Plant HMI values
const boothTempC = computed(() => (24.6 + Math.sin(elapsed.value * 0.9) * 0.4).toFixed(1));
const boothAirflowMs = computed(() => (0.42 + Math.sin(elapsed.value * 1.1) * 0.01).toFixed(2));
const boothHumPct = computed(() => Math.round(62 + Math.cos(elapsed.value * 0.7) * 0.8));
const boothDiffPa = computed(() => `+${(14.0 + Math.sin(elapsed.value * 0.8) * 0.4).toFixed(1)} Pa`);
const ovenZ1Temp = computed(() => (178.4 + Math.sin(elapsed.value * 0.85) * 0.6).toFixed(1));
const ovenZ2Temp = computed(() => (184.2 + Math.cos(elapsed.value * 0.95) * 0.7).toFixed(1));
const ovenZ3Temp = computed(() => (181.0 + Math.sin(elapsed.value * 0.75 + 1.1) * 0.5).toFixed(1));
const ovenTempC = computed(() => (184.2 + Math.sin(elapsed.value * 1.1) * 0.8).toFixed(1));
const ahuFanAngle = computed(() => (elapsed.value * 210) % 360);
const pipeDashOffset = computed(() => -((elapsed.value * 26) % 24));
const chilledTankPct = computed(() => Math.round(74 + Math.sin(elapsed.value * 0.5) * 0.8));
const utilityFlowLpm = computed(() => (148.4 + Math.sin(elapsed.value * 1.2) * 2.1).toFixed(1));
const headerPressureBar = computed(() => (4.6 + Math.cos(elapsed.value * 0.9) * 0.08).toFixed(2));
const vfdFreqHz = computed(() => (48.5 + Math.sin(elapsed.value * 0.7) * 0.2).toFixed(1));
const conveyorSpeedMs = computed(() => (1.2 + Math.sin(elapsed.value * 0.6) * 0.02).toFixed(2));
const conveyorSpeed = computed(() => (4.8 + Math.sin(elapsed.value * 0.6) * 0.12).toFixed(2));

// Compute smooth closed-loop coordinates along overhead oval conveyor track for 4 live carriers
interface CarrierPoint {
  id: string;
  x: number;
  y: number;
  zone: string;
}

const conveyorCarriers = computed<CarrierPoint[]>(() => {
  const ids = ['CR-104', 'CR-105', 'CR-106', 'CR-107'];
  // Stadium perimeter: top straight (120..480, y=58), right arc (cx=480, cy=108, r=50),
  // bottom straight (480..120, y=158), left arc (cx=120, cy=108, r=50)
  const straight = 360;
  const arc = Math.PI * 50;
  const total = 2 * straight + 2 * arc;

  return ids.map((id, idx) => {
    const u = ((elapsed.value * 0.085 + idx * 0.25) % 1) * total;
    let x = 120;
    let y = 58;
    let zone = 'SPRAY';
    if (u < straight) {
      x = 120 + u;
      y = 58;
      zone = x < 290 ? 'LOAD' : 'SPRAY';
    } else if (u < straight + arc) {
      const a = -Math.PI / 2 + ((u - straight) / arc) * Math.PI;
      x = 480 + Math.cos(a) * 50;
      y = 108 + Math.sin(a) * 50;
      zone = 'CURE';
    } else if (u < 2 * straight + arc) {
      x = 480 - (u - straight - arc);
      y = 158;
      zone = x > 300 ? 'CURE' : 'UNLOAD';
    } else {
      const a = Math.PI / 2 + ((u - 2 * straight - arc) / arc) * Math.PI;
      x = 120 + Math.cos(a) * 50;
      y = 108 + Math.sin(a) * 50;
      zone = 'LOAD';
    }
    return { id, x, y, zone };
  });
});

// EMS live load graph & metrics
const emsLoadLine = computed(() => buildMultiLinePath(440, 44, 14, 8.2, 0.3, 1.5));
const emsLoadArea = computed(() => `${emsLoadLine.value} L 434 84 L 6 84 Z`);
const emsPowerKw = computed(() => (142.4 + Math.sin(elapsed.value * 0.75) * 4.2).toFixed(1));
const emsShiftKwh = computed(() => (1184 + Math.floor((elapsed.value * 0.6) % 24)).toLocaleString('en-IN'));

// PPMS live production & OEE
const ppmsTarget = 480;
const ppmsActual = computed(() => 436 + Math.floor((elapsed.value * 0.35) % 18));
const ppmsProgressPct = computed(() => Math.min(100, Math.round((ppmsActual.value / ppmsTarget) * 100)));
const oeeAvail = computed(() => (96.2 + Math.sin(elapsed.value * 0.5) * 0.3).toFixed(1));
const oeePerf = computed(() => (94.8 + Math.cos(elapsed.value * 0.45) * 0.4).toFixed(1));
const oeeQual = computed(() => (99.1 + Math.sin(elapsed.value * 0.4) * 0.1).toFixed(1));
const oeeTotal = computed(() =>
  ((Number(oeeAvail.value) * Number(oeePerf.value) * Number(oeeQual.value)) / 10000).toFixed(1),
);

// Alerting rule pipeline pulse
const pulsePos1 = computed(() => ((elapsed.value * 0.55) % 1) * 100);
const pulsePos2 = computed(() => (((elapsed.value * 0.55) + 0.33) % 1) * 100);
const pulsePos3 = computed(() => (((elapsed.value * 0.55) + 0.66) % 1) * 100);
const activeAlertStage = computed(() => Math.floor((elapsed.value * 0.9) % 4));

// Designer live tag readout helper
function designerLiveValue(id: string): string {
  if (id === 'w1') return boothTempC.value;
  if (id === 'w2') return ovenTempC.value;
  if (id === 'w3') return conveyorSpeed.value;
  return String(lubeTankPct.value);
}

// PLC telemetry stream rows
interface TelemetryRow {
  ts: string;
  tag: string;
  plc: string;
  value: string;
  status: 'OK' | 'WARN';
}

const telemetryRows = computed<TelemetryRow[]>(() => {
  const step = Math.floor(elapsed.value * 0.75);
  const baseSec = 10 + (step % 45);
  const mkTs = (offset: number) => `10:42:${String((baseSec + offset) % 60).padStart(2, '0')}`;
  const catalog: Omit<TelemetryRow, 'ts'>[] = [
    { tag: 'DB10.BOOTH_TEMP', plc: 'Siemens S7-1500', value: `${boothTempC.value} °C`, status: 'OK' },
    { tag: 'D204.OVEN_Z2_HEAT', plc: 'Mitsubishi MELSEC', value: `${ovenTempC.value} °C`, status: 'WARN' },
    { tag: 'CLX.CONV_SPEED', plc: 'Allen-Bradley CLX', value: `${conveyorSpeed.value} m/min`, status: 'OK' },
    { tag: 'DB12.SPINDLE_VIB', plc: 'Siemens S7-1500', value: `${spindleRms.value} mm/s`, status: 'OK' },
  ];
  return [0, 1, 2, 3].map((i) => {
    const item = catalog[(step + i) % catalog.length];
    return { ts: mkTs(i * 2), ...item };
  });
});

function handlePointerMove(e: PointerEvent): void {
  if (draggingWidgetId.value) return;
  const el = stageRef.value;
  if (!el || prefersReducedMotionNow()) return;
  const rect = el.getBoundingClientRect();
  const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  const ny = ((e.clientY - rect.top) / rect.height) * 2 - 1;
  targetRotY.value = Math.max(-5.5, Math.min(5.5, -2.5 + nx * 3.8));
  targetRotX.value = Math.max(-3.5, Math.min(4.5, 1.6 - ny * 2.8));
}

function handlePointerEnter(): void {
  isHoverPaused.value = true;
}

function handlePointerLeave(): void {
  isHoverPaused.value = false;
  targetRotX.value = 2.2;
  targetRotY.value = -3.5;
}

const bezelTransformStyle = computed<CSSProperties>(() => {
  if (prefersReducedMotionNow()) return {};
  if (typeof window !== 'undefined' && window.innerWidth < 1024) return {};
  return {
    transform: `perspective(1450px) rotateX(${currentRotX.value.toFixed(2)}deg) rotateY(${currentRotY.value.toFixed(2)}deg)`,
    transformStyle: 'preserve-3d',
  };
});

onMounted(() => {
  clockText.value = formatIstClock();
  clockInterval = window.setInterval(() => {
    clockText.value = formatIstClock();
  }, 1000);

  if (prefersReducedMotionNow()) return;

  const tick = (ts: number) => {
    if (!startTs) {
      startTs = ts;
      lastFrameTs = ts;
    }
    const dt = Math.min(0.05, (ts - lastFrameTs) / 1000);
    lastFrameTs = ts;
    elapsed.value = (ts - startTs) / 1000;

    currentRotX.value += (targetRotX.value - currentRotX.value) * 0.08;
    currentRotY.value += (targetRotY.value - currentRotY.value) * 0.08;

    // Gentle auto-cycle only when user is not hovering or pinned to a manually clicked tab
    if (!isHoverPaused.value && !userPinned.value) {
      autoCycleAccum += dt;
      if (autoCycleAccum >= 7.5) {
        autoCycleAccum = 0;
        const idx = AUTO_CYCLE_PANELS.indexOf(activePanel.value);
        const nextId = AUTO_CYCLE_PANELS[(idx + 1) % AUTO_CYCLE_PANELS.length];
        activePanel.value = nextId;
      }
    }

    rafId = window.requestAnimationFrame(tick);
  };
  rafId = window.requestAnimationFrame(tick);
});

onUnmounted(() => {
  if (rafId !== null) window.cancelAnimationFrame(rafId);
  if (clockInterval !== null) window.clearInterval(clockInterval);
});
</script>

<template>
  <div
    ref="stageRef"
    class="relative w-full min-h-0 lg:min-h-[530px] xl:min-h-[585px] 2xl:min-h-[620px] rounded-[20px] lg:rounded-[24px] bg-[#E8EFF8] border border-slate-200 shadow-[0_24px_58px_-28px_rgba(15,23,42,0.16)] overflow-hidden flex flex-col items-center justify-center p-1.5 sm:p-2.5 lg:p-6 select-none"
    @pointerenter="handlePointerEnter"
    @pointermove="handlePointerMove"
    @pointerleave="handlePointerLeave"
  >
    <!-- Crisp Architectural Coordinate Grid Backdrop -->
    <div
      class="pointer-events-none absolute inset-0 opacity-60"
      style="
        background-image:
          linear-gradient(to right, rgba(148, 163, 184, 0.25) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(148, 163, 184, 0.25) 1px, transparent 1px);
        background-size: 36px 36px;
      "
      aria-hidden="true"
    />

    <!-- 3D-Perspective Interactive i-TIPS Industrial IoT Suite Console -->
    <div
      class="relative z-10 w-full max-w-[840px] max-h-[236px] sm:max-h-[256px] lg:max-h-none flex flex-col rounded-xl lg:rounded-2xl bg-[#F8FAFC] border border-slate-300/90 shadow-[0_20px_48px_-18px_rgba(11,31,58,0.34)] lg:shadow-[0_32px_68px_-20px_rgba(11,31,58,0.42)] overflow-hidden text-[#0F172A] transition-shadow duration-300"
      :style="bezelTransformStyle"
    >
      <!-- Top Navy Header Bar: Every Action Button Wired to a Live Interactive Panel -->
      <div class="shrink-0 px-2.5 sm:px-4 py-1.5 lg:py-2.5 bg-[#0B1F3A] text-white flex items-center justify-between gap-2 border-b border-slate-800">
        <button
          type="button"
          class="flex items-center gap-1.5 lg:gap-2 text-left hover:opacity-95 transition-opacity shrink-0"
          @click="selectPanel('dashboards')"
        >
          <span class="inline-flex items-center justify-center w-5 h-5 lg:w-6 lg:h-6 rounded-md bg-[#2678C5] font-display text-[10px] lg:text-xs font-bold text-white shadow-xs">
            iT
          </span>
          <span class="font-display text-xs lg:text-sm font-bold tracking-tight">i-TIPS</span>
          <span class="hidden lg:inline text-[11px] font-medium text-sky-300/90 border-l border-white/15 pl-2">
            Industrial IoT Suite
          </span>
        </button>

        <div class="flex items-center gap-1 sm:gap-1.5 text-[10px] lg:text-[11px] font-medium overflow-x-auto no-scrollbar">
          <button
            type="button"
            class="shrink-0 px-2 lg:px-2.5 py-0.5 lg:py-1 rounded-md border transition-colors"
            :class="
              activePanel === 'designer'
                ? 'bg-[#2678C5] border-sky-300/70 text-white shadow-xs'
                : 'bg-white/10 hover:bg-white/20 border-white/15 text-slate-100'
            "
            @click="selectPanel('designer')"
          >
            <span class="hidden sm:inline">SCADA </span>Designer
          </button>
          <button
            type="button"
            class="shrink-0 px-2 lg:px-2.5 py-0.5 lg:py-1 rounded-md border transition-colors"
            :class="
              activePanel === 'plc-configs'
                ? 'bg-[#1D62A3] border-sky-300/80 text-white shadow-xs'
                : 'bg-[#2678C5]/85 hover:bg-[#2678C5] border-sky-400/40 text-white'
            "
            @click="selectPanel('plc-configs')"
          >
            + PLC
          </button>
          <button
            type="button"
            class="shrink-0 inline-flex items-center gap-1 lg:gap-1.5 px-2 lg:px-2.5 py-0.5 lg:py-1 rounded-md border transition-colors"
            :class="
              activePanel === 'alerting'
                ? 'bg-amber-500/35 border-amber-300 text-amber-100'
                : 'bg-amber-500/20 hover:bg-amber-500/30 border-amber-400/40 text-amber-200'
            "
            @click="selectPanel('alerting')"
          >
            <span
              class="w-1.5 h-1.5 rounded-full"
              :class="unackedAlarmCount > 0 ? 'bg-amber-400 animate-pulse' : 'bg-emerald-400'"
            />
            <span class="hidden sm:inline">Alarms</span>
            <span class="px-1 rounded bg-amber-400/25 text-[10px] tabular-nums">
              {{ unackedAlarmCount }}
            </span>
          </button>
          <span class="hidden lg:inline-flex items-center px-2 py-1 rounded-md bg-slate-900/70 border border-white/10 text-[11px] font-medium text-sky-200 tabular-nums">
            {{ clockText }}
          </span>
        </div>
      </div>

      <!-- Main Body: Left Sidebar + Right Active Module Canvas -->
      <div class="flex flex-col lg:grid lg:grid-cols-[148px_1fr] flex-1 min-h-0 lg:min-h-[375px]">
        <!-- Left Industrial Sidebar (Compact Horizontal Scrollable Tabs on Mobile) -->
        <aside class="shrink-0 bg-white border-b lg:border-b-0 lg:border-r border-slate-200 px-1.5 py-1 lg:p-2 flex lg:flex-col gap-1 overflow-x-auto no-scrollbar">
          <button
            v-for="item in SIDEBAR_ITEMS"
            :key="item.id"
            type="button"
            class="shrink-0 lg:w-full px-2 lg:px-2.5 py-1 lg:py-2 rounded-md lg:rounded-lg text-left text-[10px] lg:text-xs font-semibold flex items-center justify-between gap-1.5 lg:gap-2 transition-colors"
            :class="
              activePanel === item.id
                ? 'bg-[#EBF4FC] text-[#1D5FA0] border border-[#BFDBFE]'
                : 'text-[#475569] hover:bg-slate-100 border border-transparent'
            "
            @click="selectPanel(item.id)"
          >
            <span class="truncate">{{ item.label }}</span>
            <span
              v-if="item.id === 'alerting'"
              class="px-1 lg:px-1.5 py-0.2 lg:py-0.5 rounded-full text-[9px] lg:text-[10px] font-bold tabular-nums"
              :class="
                unackedAlarmCount > 0
                  ? 'bg-amber-100 text-amber-800'
                  : 'bg-emerald-100 text-emerald-700'
              "
            >
              {{ unackedAlarmCount }}
            </span>
          </button>

          <div class="hidden lg:block mt-auto pt-3 border-t border-slate-100 px-2 space-y-1.5">
            <div class="flex items-center gap-1.5 text-[11px] font-semibold text-emerald-700">
              <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              <span>{{ plcNodes.length }} PLCs Online</span>
            </div>
            <p class="text-[10px] text-[#64748B] leading-snug">
              On-Premise Edge · Zero Cloud Latency
            </p>
          </div>
        </aside>

        <!-- Right Interactive Content Area -->
        <div class="p-2 sm:p-2.5 lg:p-4 bg-[#F1F5F9] flex-1 min-h-0 overflow-y-auto no-scrollbar flex flex-col justify-between gap-2 lg:gap-3">
          <!-- Sub-header Strip -->
          <div class="flex items-center justify-between gap-2">
            <p class="text-[10px] lg:text-[11px] font-semibold uppercase tracking-[0.07em] text-[#2678C5] truncate">
              {{ PANEL_TITLES[activePanel] }}
            </p>
            <div class="flex items-center gap-1.5 shrink-0">
              <button
                v-if="userPinned"
                type="button"
                class="px-2 py-0.5 rounded-full bg-white border border-slate-200 text-[9px] lg:text-[10px] font-semibold text-[#475569] hover:border-[#2678C5] hover:text-[#2678C5] transition-colors"
                @click="resumeAutoCycle"
              >
                Auto ↻
              </button>
              <span class="inline-flex items-center gap-1 rounded-full bg-white border border-slate-200 px-2 py-0.5 text-[9px] lg:text-[11px] font-medium text-[#334155]">
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                <span>Live</span>
              </span>
            </div>
          </div>

          <!-- 1. DASHBOARDS: 3-Axis Current, Spindle Vibration, Hydraulic Oil Temp & Green Tank Tiles -->
          <div v-if="activePanel === 'dashboards'" class="space-y-2 lg:space-y-3">
            <div class="grid grid-cols-2 gap-2 lg:gap-3">
              <!-- 3-Axis Current Monitoring -->
              <div class="rounded-lg lg:rounded-xl bg-white border border-slate-200 p-2 lg:p-2.5 shadow-2xs">
                <div class="flex items-center justify-between text-[10px] lg:text-[11px] font-semibold text-[#0F172A] mb-1">
                  <span class="truncate">3-Axis Current</span>
                  <span class="text-[#2678C5] tabular-nums shrink-0">{{ currentXVal }}A</span>
                </div>
                <svg viewBox="0 0 260 82" class="w-full h-[54px] lg:h-[80px] block">
                  <line x1="6" y1="20" x2="254" y2="20" stroke="#EF4444" stroke-width="1" stroke-dasharray="4 3" />
                  <line x1="6" y1="32" x2="254" y2="32" stroke="#F59E0B" stroke-width="1" stroke-dasharray="4 3" />
                  <line x1="6" y1="56" x2="254" y2="56" stroke="#E2E8F0" stroke-width="0.8" />
                  <path :d="axisXPath" fill="none" stroke="#2563EB" stroke-width="2" stroke-linecap="round" />
                  <path :d="axisYPath" fill="none" stroke="#0EA5E9" stroke-width="1.8" stroke-linecap="round" />
                  <path :d="axisZPath" fill="none" stroke="#10B981" stroke-width="1.8" stroke-linecap="round" />
                </svg>
                <div class="mt-0.5 lg:mt-1 flex items-center justify-between text-[9px] lg:text-[10px] font-medium text-[#64748B] tabular-nums">
                  <span><strong class="text-[#2563EB]">X</strong> {{ currentXVal }}</span>
                  <span><strong class="text-[#0EA5E9]">Y</strong> {{ currentYVal }}</span>
                  <span><strong class="text-[#10B981]">Z</strong> {{ currentZVal }}</span>
                </div>
              </div>

              <!-- Spindle Drive Vibration -->
              <div class="rounded-lg lg:rounded-xl bg-white border border-slate-200 p-2 lg:p-2.5 shadow-2xs">
                <div class="flex items-center justify-between text-[10px] lg:text-[11px] font-semibold text-[#0F172A] mb-1">
                  <span class="truncate">Spindle Vib.</span>
                  <span class="text-amber-600 tabular-nums shrink-0">{{ spindleRms }}</span>
                </div>
                <svg viewBox="0 0 260 82" class="w-full h-[54px] lg:h-[80px] block">
                  <line x1="6" y1="18" x2="254" y2="18" stroke="#EF4444" stroke-width="1.1" stroke-dasharray="4 3" />
                  <text x="206" y="14" font-size="8" fill="#DC2626" font-weight="600">CRIT 4.5</text>
                  <line x1="6" y1="32" x2="254" y2="32" stroke="#F59E0B" stroke-width="1.1" stroke-dasharray="4 3" />
                  <text x="200" y="29" font-size="8" fill="#D97706" font-weight="600">WARN 3.2</text>
                  <path :d="spindleVibPath" fill="none" stroke="#4F46E5" stroke-width="2" stroke-linecap="round" />
                </svg>
                <div class="mt-0.5 lg:mt-1 flex items-center justify-between text-[9px] lg:text-[10px] font-medium text-[#64748B]">
                  <span class="truncate">Band: <strong class="text-emerald-600">Nominal</strong></span>
                  <span class="hidden sm:inline tabular-nums">12k RPM</span>
                </div>
              </div>
            </div>

            <!-- Hydraulic Oil Temp + Live Green Tank KPI Tiles -->
            <div class="grid grid-cols-1 lg:grid-cols-12 gap-2 lg:gap-3">
              <div class="hidden lg:block lg:col-span-7 rounded-xl bg-white border border-slate-200 p-2.5 shadow-2xs">
                <div class="flex items-center justify-between text-[11px] font-semibold text-[#0F172A] mb-1">
                  <span>Hydraulic Oil Temp</span>
                  <span class="text-[#2678C5] tabular-nums">{{ oilTempC }} °C</span>
                </div>
                <svg viewBox="0 0 340 76" class="w-full h-[72px] block">
                  <defs>
                    <linearGradient id="tipsOilGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stop-color="#2678C5" stop-opacity="0.28" />
                      <stop offset="100%" stop-color="#2678C5" stop-opacity="0.02" />
                    </linearGradient>
                  </defs>
                  <line x1="6" y1="22" x2="334" y2="22" stroke="#F59E0B" stroke-width="1" stroke-dasharray="4 3" />
                  <path :d="hydraulicTempArea" fill="url(#tipsOilGrad)" />
                  <path :d="hydraulicTempLine" fill="none" stroke="#2678C5" stroke-width="2.1" stroke-linecap="round" />
                </svg>
              </div>

              <div class="lg:col-span-5 grid grid-cols-2 gap-2 lg:gap-2.5">
                <div class="rounded-lg lg:rounded-xl bg-[#16A34A] text-white p-2 lg:p-3 flex flex-col justify-between shadow-sm">
                  <span class="text-[9px] lg:text-[10px] font-semibold uppercase tracking-wider text-emerald-100 leading-tight truncate">
                    Lubrication Tank
                  </span>
                  <div class="mt-1 lg:mt-2 font-display text-lg lg:text-[26px] font-bold leading-none tabular-nums">
                    {{ lubeTankPct }}%
                  </div>
                  <div class="mt-1 lg:mt-2 h-1 lg:h-1.5 rounded-full bg-white/25 overflow-hidden">
                    <div class="h-full bg-white rounded-full transition-all duration-300" :style="{ width: `${lubeTankPct}%` }" />
                  </div>
                </div>

                <div class="rounded-lg lg:rounded-xl bg-[#15803D] text-white p-2 lg:p-3 flex flex-col justify-between shadow-sm">
                  <span class="text-[9px] lg:text-[10px] font-semibold uppercase tracking-wider text-emerald-100 leading-tight truncate">
                    Hydraulic Tank
                  </span>
                  <div class="mt-1 lg:mt-2 font-display text-lg lg:text-[26px] font-bold leading-none tabular-nums">
                    {{ hydTankPct }}%
                  </div>
                  <div class="mt-1 lg:mt-2 h-1 lg:h-1.5 rounded-full bg-white/25 overflow-hidden">
                    <div class="h-full bg-white rounded-full transition-all duration-300" :style="{ width: `${hydTankPct}%` }" />
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 2. SCADA SCREENS: Authentic ISA-101 / Siemens WinCC / Ignition High-Performance Plant HMI -->
          <div v-else-if="activePanel === 'scada-screens'" class="space-y-2">
            <!-- Clickable Plant HMI Sub-Screen Selector -->
            <div class="flex items-center justify-between gap-1.5 overflow-x-auto no-scrollbar">
              <div class="inline-flex items-center gap-1 rounded-md bg-slate-200/90 border border-slate-300 p-0.5 shrink-0">
                <button
                  v-for="sub in HMI_SUB_SCREENS"
                  :key="sub.id"
                  type="button"
                  class="px-2 py-0.5 lg:px-2.5 lg:py-1 rounded text-[9px] lg:text-[11px] font-semibold transition-all whitespace-nowrap"
                  :class="
                    activeHmiScreen === sub.id
                      ? 'bg-[#334155] text-white shadow-2xs'
                      : 'text-[#334155] hover:bg-slate-300/60'
                  "
                  @click="selectHmiScreen(sub.id)"
                >
                  {{ sub.label }}
                </button>
              </div>
              <span class="hidden sm:inline-flex items-center gap-1.5 text-[10px] font-mono font-semibold text-[#334155] bg-[#E5E7EB] border border-slate-300 px-2 py-0.5 rounded tabular-nums shrink-0">
                <span class="w-1.5 h-1.5 rounded-full bg-[#16A34A]" />
                ISA-101 · 12 ms PLC
              </span>
            </div>

            <!-- HMI 01: Paint Booth & 3-Zone Curing Oven P&ID (ISA-101 High-Performance Steel Faceplate) -->
            <div
              v-if="activeHmiScreen === 'booth-oven'"
              class="rounded-lg bg-[#E5E7EB] border border-slate-300 p-2 text-[#1E293B] shadow-inner space-y-1.5"
            >
              <svg viewBox="0 0 600 206" class="w-full h-auto block" role="img" aria-label="ISA-101 Paint Booth and 3-Zone Curing Oven Plant HMI">
                <defs>
                  <linearGradient id="isaSteelVessel" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#F1F5F9" />
                    <stop offset="50%" stop-color="#E2E8F0" />
                    <stop offset="100%" stop-color="#CBD5E1" />
                  </linearGradient>
                  <linearGradient id="isaOvenChamber" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#E2E8F0" />
                    <stop offset="100%" stop-color="#CBD5E1" />
                  </linearGradient>
                  <marker id="isaFlowArrow" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="6" markerHeight="6" orient="auto">
                    <path d="M 0 1 L 7 4 L 0 7 Z" fill="#334155" />
                  </marker>
                </defs>

                <!-- Recessed ISA-101 Steel Faceplate Background -->
                <rect x="0" y="0" width="600" height="206" rx="4" fill="#E5E7EB" />
                <rect x="4" y="4" width="592" height="198" rx="3" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1" />

                <!-- P&ID Standardized Duct & Process Piping (Double-Wall Industrial Pipe + Directional Arrows) -->
                <!-- Supply Air Duct: AHU-01 -> V-101 -> Paint Booth A1 -->
                <path d="M 108 76 L 166 76 L 166 42 L 264 42 L 264 56" fill="none" stroke="#334155" stroke-width="9" stroke-linejoin="miter" />
                <path d="M 108 76 L 166 76 L 166 42 L 264 42 L 264 56" fill="none" stroke="#CBD5E1" stroke-width="6" stroke-linejoin="miter" />
                <path
                  d="M 108 76 L 166 76 L 166 42 L 264 42 L 264 56"
                  fill="none"
                  :stroke="supplyValveOpen ? '#2678C5' : '#94A3B8'"
                  stroke-width="2"
                  stroke-dasharray="6 6"
                  :stroke-dashoffset="supplyValveOpen ? pipeDashOffset : 0"
                />
                <!-- Directional Flow Arrowheads on Duct -->
                <polygon points="184,38 192,42 184,46" fill="#334155" />
                <polygon points="236,38 244,42 236,46" fill="#334155" />

                <!-- Transfer Conveyor / Heated Tunnel Duct: Booth A1 -> Curing Oven -->
                <path d="M 352 118 L 392 118" fill="none" stroke="#334155" stroke-width="9" />
                <path d="M 352 118 L 392 118" fill="none" stroke="#CBD5E1" stroke-width="6" />
                <path
                  d="M 352 118 L 392 118"
                  fill="none"
                  stroke="#D97706"
                  stroke-width="2"
                  stroke-dasharray="5 5"
                  :stroke-dashoffset="pipeDashOffset"
                />
                <polygon points="369,114 377,118 369,122" fill="#334155" />

                <!-- Exhaust Duct Stack from Oven with Damper D-204 -->
                <path d="M 550 56 L 550 22 L 586 22" fill="none" stroke="#334155" stroke-width="8" stroke-linejoin="miter" />
                <path d="M 550 56 L 550 22 L 586 22" fill="none" stroke="#CBD5E1" stroke-width="5" stroke-linejoin="miter" />
                <polygon points="572,18 580,22 572,26" fill="#334155" />
                <!-- Exhaust Damper Louver Symbol (D-204) -->
                <rect x="541" y="31" width="18" height="12" fill="#F8FAFC" stroke="#334155" stroke-width="1.4" />
                <line
                  x1="544"
                  y1="37"
                  x2="556"
                  :y2="exhaustDamperAuto ? 34 : 40"
                  stroke="#334155"
                  stroke-width="1.6"
                />
                <circle cx="566" cy="37" r="3" :fill="exhaustDamperAuto ? '#16A34A' : '#D97706'" stroke="#334155" stroke-width="0.8" />
                <text x="538" y="28" text-anchor="end" fill="#334155" font-size="7.5" font-family="monospace" font-weight="700">D-204</text>

                <!-- 1. ISA AHU-01 Centrifugal Blower Assembly -->
                <rect x="14" y="40" width="98" height="124" rx="2" fill="url(#isaSteelVessel)" stroke="#334155" stroke-width="1.5" />
                <rect x="14" y="40" width="98" height="16" fill="#CBD5E1" stroke="#334155" stroke-width="1.2" />
                <text x="20" y="51" fill="#0F172A" font-size="8.5" font-family="monospace" font-weight="700">AHU-01</text>
                <!-- Status Lamp (RUN Green) -->
                <circle cx="101" cy="48" r="3.5" fill="#16A34A" stroke="#1E293B" stroke-width="0.8" />

                <!-- Intake Filter Bank P&ID Symbol (Zig-Zag Pleated Element) -->
                <rect x="22" y="64" width="16" height="44" fill="#F8FAFC" stroke="#334155" stroke-width="1.2" />
                <polyline points="24,68 36,74 24,80 36,86 24,92 36,98 24,104" fill="none" stroke="#475569" stroke-width="1.1" />

                <!-- ISA Centrifugal Blower Volute Scroll & Rotating Impeller -->
                <path d="M 76 66 L 106 66 L 106 80 L 94 80" fill="#CBD5E1" stroke="#334155" stroke-width="1.4" />
                <circle cx="76" cy="86" r="20" fill="#E2E8F0" stroke="#334155" stroke-width="1.5" />
                <circle cx="76" cy="86" r="14" fill="#F8FAFC" stroke="#64748B" stroke-width="1" />
                <g :transform="`translate(76, 86) rotate(${ahuFanAngle.toFixed(1)})`">
                  <line x1="-11" y1="0" x2="11" y2="0" stroke="#334155" stroke-width="2" />
                  <line x1="0" y1="-11" x2="0" y2="11" stroke="#334155" stroke-width="2" />
                  <circle cx="0" cy="0" r="3" fill="#16A34A" stroke="#334155" stroke-width="1" />
                </g>

                <!-- Dark Tabular Readout Box for AHU-01 -->
                <rect x="20" y="116" width="86" height="40" rx="2" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="25" y="128" fill="#94A3B8" font-size="7.5" font-family="monospace">PV:</text>
                <text x="101" y="128" text-anchor="end" fill="#F8FAFC" font-size="8.5" font-family="monospace" font-weight="700">{{ boothTempC }} °C</text>
                <text x="25" y="140" fill="#94A3B8" font-size="7.5" font-family="monospace">SP:</text>
                <text x="101" y="140" text-anchor="end" fill="#CBD5E1" font-size="8" font-family="monospace">24.5 °C</text>
                <line x1="24" y1="145" x2="102" y2="145" stroke="#334155" stroke-width="0.8" />
                <text x="25" y="153" fill="#22C55E" font-size="7.2" font-family="monospace" font-weight="700">RUN · 1480 RPM</text>

                <!-- ISA Motorized Control Valve Symbol (V-101) with Diaphragm Actuator -->
                <g class="cursor-pointer" @click="toggleSupplyValve">
                  <line x1="138" y1="76" x2="138" y2="62" stroke="#334155" stroke-width="1.5" />
                  <path d="M 130 62 A 8 7 0 0 1 146 62 Z" fill="#CBD5E1" stroke="#334155" stroke-width="1.3" />
                  <polygon points="127,69 138,76 127,83" :fill="supplyValveOpen ? '#16A34A' : '#D97706'" stroke="#334155" stroke-width="1.2" />
                  <polygon points="149,69 138,76 149,83" :fill="supplyValveOpen ? '#16A34A' : '#D97706'" stroke="#334155" stroke-width="1.2" />
                  <text x="138" y="94" text-anchor="middle" fill="#1E293B" font-size="7.5" font-family="monospace" font-weight="700">V-101</text>
                  <text x="138" y="103" text-anchor="middle" :fill="supplyValveOpen ? '#15803D' : '#B45309'" font-size="6.8" font-family="monospace" font-weight="700">
                    {{ supplyValveOpen ? 'OPEN' : '60%' }}
                  </text>
                </g>

                <!-- 2. ISA Paint Booth A1 Chamber -->
                <rect x="176" y="56" width="176" height="122" rx="2" fill="url(#isaSteelVessel)" stroke="#334155" stroke-width="1.5" />
                <rect x="176" y="56" width="176" height="16" fill="#CBD5E1" stroke="#334155" stroke-width="1.2" />
                <text x="183" y="67" fill="#0F172A" font-size="8.5" font-family="monospace" font-weight="700">PB-A1 · PAINT BOOTH</text>
                <circle cx="342" cy="64" r="3.5" fill="#16A34A" stroke="#1E293B" stroke-width="0.8" />

                <!-- Upper Filter Plenum Strip -->
                <rect x="182" y="75" width="164" height="6" fill="#CBD5E1" stroke="#64748B" stroke-width="0.9" />
                <!-- Laminar Downdraft Arrows -->
                <g stroke="#475569" stroke-width="1.2" marker-end="url(#isaFlowArrow)">
                  <line x1="210" y1="84" x2="210" y2="104" stroke-dasharray="3 2" :stroke-dashoffset="pipeDashOffset" />
                  <line x1="264" y1="84" x2="264" y2="104" stroke-dasharray="3 2" :stroke-dashoffset="pipeDashOffset" />
                  <line x1="318" y1="84" x2="318" y2="104" stroke-dasharray="3 2" :stroke-dashoffset="pipeDashOffset" />
                </g>

                <!-- Automotive Body-in-White Silhouette (Muted ISA Gray) -->
                <path d="M 218 128 L 230 112 L 288 112 L 306 122 L 312 128 Z" fill="#94A3B8" stroke="#334155" stroke-width="1.3" />
                <line x1="184" y1="130" x2="344" y2="130" stroke="#475569" stroke-width="2" stroke-dasharray="6 3" />

                <!-- 3 Crisp Dark Tabular Digital PV/SP Instrument Boxes -->
                <rect x="182" y="138" width="52" height="33" rx="2" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="208" y="147" text-anchor="middle" fill="#94A3B8" font-size="6.6" font-family="monospace">AIR VEL</text>
                <text x="208" y="157" text-anchor="middle" fill="#F8FAFC" font-size="8" font-family="monospace" font-weight="700">{{ boothAirflowMs }}m/s</text>
                <text x="208" y="167" text-anchor="middle" fill="#64748B" font-size="6.4" font-family="monospace">SP: 0.40</text>

                <rect x="238" y="138" width="52" height="33" rx="2" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="264" y="147" text-anchor="middle" fill="#94A3B8" font-size="6.6" font-family="monospace">REL HUM</text>
                <text x="264" y="157" text-anchor="middle" fill="#F8FAFC" font-size="8" font-family="monospace" font-weight="700">{{ boothHumPct }}.0%</text>
                <text x="264" y="167" text-anchor="middle" fill="#64748B" font-size="6.4" font-family="monospace">SP: 60.0</text>

                <rect x="294" y="138" width="52" height="33" rx="2" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="320" y="147" text-anchor="middle" fill="#94A3B8" font-size="6.6" font-family="monospace">DIFF PR</text>
                <text x="320" y="157" text-anchor="middle" fill="#F8FAFC" font-size="8" font-family="monospace" font-weight="700">{{ boothDiffPa }}</text>
                <text x="320" y="167" text-anchor="middle" fill="#64748B" font-size="6.4" font-family="monospace">SP: +12.0</text>

                <!-- 3. ISA 3-Zone Curing Oven Chamber (OV-01) -->
                <rect x="392" y="56" width="194" height="122" rx="2" fill="url(#isaOvenChamber)" stroke="#334155" stroke-width="1.5" />
                <rect x="392" y="56" width="194" height="16" fill="#CBD5E1" stroke="#334155" stroke-width="1.2" />
                <text x="399" y="67" fill="#0F172A" font-size="8.5" font-family="monospace" font-weight="700">OV-01 · 3-ZONE CURING OVEN</text>
                <circle cx="576" cy="64" r="3.5" fill="#D97706" stroke="#1E293B" stroke-width="0.8" />

                <!-- Zone 1 -->
                <rect x="399" y="78" width="56" height="92" rx="2" fill="#F8FAFC" stroke="#475569" stroke-width="1.2" />
                <text x="427" y="90" text-anchor="middle" fill="#334155" font-size="7.5" font-family="monospace" font-weight="700">Z1 HEAT</text>
                <!-- Heater Coil Symbol -->
                <polyline points="409,98 415,104 421,98 427,104 433,98 439,104 445,98" fill="none" stroke="#64748B" stroke-width="1.3" />
                <rect x="403" y="112" width="48" height="36" rx="1.5" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="427" y="123" text-anchor="middle" fill="#94A3B8" font-size="6.2" font-family="monospace">PV (°C)</text>
                <text x="427" y="134" text-anchor="middle" fill="#F8FAFC" font-size="8.8" font-family="monospace" font-weight="700">{{ ovenZ1Temp }}</text>
                <text x="427" y="144" text-anchor="middle" fill="#94A3B8" font-size="6.4" font-family="monospace">SP: 180.0</text>
                <circle cx="412" cy="159" r="3" fill="#16A34A" stroke="#334155" stroke-width="0.7" />
                <text x="420" y="162" fill="#15803D" font-size="7" font-family="monospace" font-weight="700">RUN</text>

                <!-- Zone 2 (Amber Warning Highlight per ISA-101 Exception Styling) -->
                <rect x="461" y="78" width="56" height="92" rx="2" fill="#FEF3C7" stroke="#D97706" stroke-width="1.4" />
                <text x="489" y="90" text-anchor="middle" fill="#92400E" font-size="7.5" font-family="monospace" font-weight="700">Z2 PEAK</text>
                <polyline points="471,98 477,104 483,98 489,104 495,98 501,104 507,98" fill="none" stroke="#B45309" stroke-width="1.3" />
                <rect x="465" y="112" width="48" height="36" rx="1.5" fill="#0F172A" stroke="#D97706" stroke-width="1" />
                <text x="489" y="123" text-anchor="middle" fill="#FCD34D" font-size="6.2" font-family="monospace">PV (°C)</text>
                <text x="489" y="134" text-anchor="middle" fill="#FBBF24" font-size="8.8" font-family="monospace" font-weight="700">{{ ovenZ2Temp }}</text>
                <text x="489" y="144" text-anchor="middle" fill="#94A3B8" font-size="6.4" font-family="monospace">SP: 185.0</text>
                <circle cx="473" cy="159" r="3" fill="#D97706" stroke="#334155" stroke-width="0.7" />
                <text x="480" y="162" fill="#B45309" font-size="7" font-family="monospace" font-weight="700">WARN</text>

                <!-- Zone 3 -->
                <rect x="523" y="78" width="56" height="92" rx="2" fill="#F8FAFC" stroke="#475569" stroke-width="1.2" />
                <text x="551" y="90" text-anchor="middle" fill="#334155" font-size="7.5" font-family="monospace" font-weight="700">Z3 SOAK</text>
                <polyline points="533,98 539,104 545,98 551,104 557,98 563,104 569,98" fill="none" stroke="#64748B" stroke-width="1.3" />
                <rect x="527" y="112" width="48" height="36" rx="1.5" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="551" y="123" text-anchor="middle" fill="#94A3B8" font-size="6.2" font-family="monospace">PV (°C)</text>
                <text x="551" y="134" text-anchor="middle" fill="#F8FAFC" font-size="8.8" font-family="monospace" font-weight="700">{{ ovenZ3Temp }}</text>
                <text x="551" y="144" text-anchor="middle" fill="#94A3B8" font-size="6.4" font-family="monospace">SP: 180.0</text>
                <circle cx="536" cy="159" r="3" fill="#16A34A" stroke="#334155" stroke-width="0.7" />
                <text x="544" y="162" fill="#15803D" font-size="7" font-family="monospace" font-weight="700">RUN</text>

                <!-- ISA Legend Bar along Bottom Edge -->
                <text x="16" y="193" fill="#475569" font-size="7.2" font-family="monospace">PLC-S7-1500 · AREA 02 COATING LINE</text>
                <circle cx="430" cy="190" r="3" fill="#16A34A" />
                <text x="437" y="193" fill="#334155" font-size="7" font-family="monospace">RUN</text>
                <circle cx="470" cy="190" r="3" fill="#D97706" />
                <text x="477" y="193" fill="#334155" font-size="7" font-family="monospace">WARN</text>
                <circle cx="516" cy="190" r="3" fill="#DC2626" />
                <text x="523" y="193" fill="#334155" font-size="7" font-family="monospace">ALARM</text>
                <circle cx="566" cy="190" r="3" fill="#94A3B8" />
                <text x="573" y="193" fill="#334155" font-size="7" font-family="monospace">OFF</text>
              </svg>

              <!-- Interactive ISA Control Buttons -->
              <div class="flex flex-wrap items-center justify-between gap-1.5 pt-0.5 text-[10px]">
                <div class="flex flex-wrap items-center gap-1.5">
                  <button
                    type="button"
                    class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded border font-mono font-semibold transition-colors"
                    :class="
                      supplyValveOpen
                        ? 'bg-white border-slate-300 text-[#0F172A] hover:border-[#334155]'
                        : 'bg-amber-50 border-amber-400 text-amber-900'
                    "
                    @click="toggleSupplyValve"
                  >
                    <span class="w-2 h-2 rounded-full" :class="supplyValveOpen ? 'bg-[#16A34A]' : 'bg-[#D97706]'" />
                    <span>V-101: {{ supplyValveOpen ? 'OPEN' : 'THROTTLE 60%' }}</span>
                  </button>
                  <button
                    type="button"
                    class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded border font-mono font-semibold transition-colors"
                    :class="
                      exhaustDamperAuto
                        ? 'bg-white border-slate-300 text-[#0F172A] hover:border-[#334155]'
                        : 'bg-amber-50 border-amber-400 text-amber-900'
                    "
                    @click="toggleExhaustDamper"
                  >
                    <span class="w-2 h-2 rounded-full" :class="exhaustDamperAuto ? 'bg-[#16A34A]' : 'bg-[#D97706]'" />
                    <span>D-204: {{ exhaustDamperAuto ? 'AUTO' : 'MAN 75%' }}</span>
                  </button>
                </div>
                <span class="hidden sm:inline text-[#64748B] font-mono text-[9.5px]">Click field valves to actuate</span>
              </div>
            </div>

            <!-- HMI 02: Utility & Tank Farm P&ID (ISA-101 Level Vessels & Centrifugal Pumps) -->
            <div
              v-else-if="activeHmiScreen === 'utility-tanks'"
              class="rounded-lg bg-[#E5E7EB] border border-slate-300 p-2 text-[#1E293B] shadow-inner space-y-1.5"
            >
              <svg viewBox="0 0 600 206" class="w-full h-auto block" role="img" aria-label="ISA-101 Utility Tank Farm and Pump Bank Plant HMI">
                <rect x="0" y="0" width="600" height="206" rx="4" fill="#E5E7EB" />
                <rect x="4" y="4" width="592" height="198" rx="3" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1" />

                <!-- P&ID Suction & Discharge Header Piping -->
                <path d="M 65 148 L 65 178 L 368 178 L 368 68 L 410 68" fill="none" stroke="#334155" stroke-width="8" stroke-linejoin="miter" />
                <path d="M 65 148 L 65 178 L 368 178 L 368 68 L 410 68" fill="none" stroke="#CBD5E1" stroke-width="5" stroke-linejoin="miter" />
                <path d="M 165 148 L 165 178 M 265 148 L 265 178 M 368 136 L 410 136" fill="none" stroke="#334155" stroke-width="8" />
                <path d="M 165 148 L 165 178 M 265 148 L 265 178 M 368 136 L 410 136" fill="none" stroke="#CBD5E1" stroke-width="5" />
                <path
                  d="M 65 156 L 65 178 L 368 178 L 368 68 L 410 68"
                  fill="none"
                  stroke="#2678C5"
                  stroke-width="2"
                  stroke-dasharray="6 5"
                  :stroke-dashoffset="pipeDashOffset"
                />
                <!-- Discharge Manifold to Flow/Pressure Instruments -->
                <path d="M 454 54 L 486 54 L 486 136 L 454 136 M 486 95 L 510 95" fill="none" stroke="#334155" stroke-width="8" stroke-linejoin="miter" />
                <path d="M 454 54 L 486 54 L 486 136 L 454 136 M 486 95 L 510 95" fill="none" stroke="#CBD5E1" stroke-width="5" stroke-linejoin="miter" />
                <polygon points="326,174 334,178 326,182" fill="#334155" />
                <polygon points="494,91 502,95 494,99" fill="#334155" />

                <!-- Standardized Cylindrical Level-Gauge Tank Vessels (TK-101 / TK-102 / TK-103) -->
                <g v-for="tk in [
                  { id: 'TK-101', name: 'LUBE OIL', pct: lubeTankPct, sp: '85%', x: 26 },
                  { id: 'TK-102', name: 'HYDRAULIC', pct: hydTankPct, sp: '88%', x: 126 },
                  { id: 'TK-103', name: 'CHILLED H2O', pct: chilledTankPct, sp: '75%', x: 226 },
                ]" :key="tk.id">
                  <text :x="tk.x + 39" y="20" text-anchor="middle" fill="#0F172A" font-size="8" font-family="monospace" font-weight="700">
                    {{ tk.id }} · {{ tk.name }}
                  </text>
                  <!-- Dished Vessel Shell -->
                  <path
                    :d="`M ${tk.x} 36 Q ${tk.x + 39} 24 ${tk.x + 78} 36 L ${tk.x + 78} 138 Q ${tk.x + 39} 150 ${tk.x} 138 Z`"
                    fill="#E2E8F0"
                    stroke="#334155"
                    stroke-width="1.5"
                  />
                  <!-- Muted ISA-101 Fluid Fill Level -->
                  <rect
                    :x="tk.x + 4"
                    :y="136 - tk.pct * 0.96"
                    width="54"
                    :height="tk.pct * 0.96"
                    fill="#64748B"
                    fill-opacity="0.58"
                  />
                  <line
                    :x1="tk.x + 4"
                    :y1="136 - tk.pct * 0.96"
                    :x2="tk.x + 58"
                    :y2="136 - tk.pct * 0.96"
                    stroke="#1E293B"
                    stroke-width="1.5"
                  />
                  <!-- Calibrated Sight-Glass Graduation Ticks -->
                  <line :x1="tk.x + 62" y1="40" :x2="tk.x + 62" y2="136" stroke="#475569" stroke-width="1" />
                  <line :x1="tk.x + 62" y1="40" :x2="tk.x + 72" y2="40" stroke="#475569" stroke-width="1" />
                  <line :x1="tk.x + 62" y1="64" :x2="tk.x + 70" y2="64" stroke="#475569" stroke-width="1" />
                  <line :x1="tk.x + 62" y1="88" :x2="tk.x + 72" y2="88" stroke="#475569" stroke-width="1" />
                  <line :x1="tk.x + 62" y1="112" :x2="tk.x + 70" y2="112" stroke="#475569" stroke-width="1" />
                  <line :x1="tk.x + 62" y1="136" :x2="tk.x + 72" y2="136" stroke="#475569" stroke-width="1" />
                  <!-- Dark Tabular Level Readout -->
                  <rect :x="tk.x + 7" y="72" width="48" height="28" rx="1.5" fill="#0F172A" stroke="#334155" stroke-width="1" />
                  <text :x="tk.x + 31" y="84" text-anchor="middle" fill="#F8FAFC" font-size="9.5" font-family="monospace" font-weight="700">
                    {{ tk.pct }}%
                  </text>
                  <text :x="tk.x + 31" y="95" text-anchor="middle" fill="#94A3B8" font-size="6.4" font-family="monospace">
                    SP: {{ tk.sp }}
                  </text>
                  <!-- Tank Status Lamp -->
                  <circle :cx="tk.x + 69" cy="126" r="3" fill="#16A34A" stroke="#1E293B" stroke-width="0.7" />
                </g>

                <!-- ISA Centrifugal Pump Bank (P-01 Duty / P-02 Standby) -->
                <g class="cursor-pointer" @click="swapDutyPump">
                  <!-- Pump P-01 -->
                  <polygon points="418,86 432,68 446,86" fill="#CBD5E1" stroke="#334155" stroke-width="1.3" />
                  <rect x="432" y="48" width="24" height="12" fill="#CBD5E1" stroke="#334155" stroke-width="1.4" />
                  <circle cx="432" cy="68" r="19" :fill="activeDutyPump === 'P-01' ? '#DCFCE7' : '#E2E8F0'" stroke="#334155" stroke-width="1.6" />
                  <polygon points="424,60 443,68 424,76" :fill="activeDutyPump === 'P-01' ? '#16A34A' : '#94A3B8'" stroke="#334155" stroke-width="1" />
                  <text x="432" y="34" text-anchor="middle" fill="#0F172A" font-size="8" font-family="monospace" font-weight="700">
                    P-01 · {{ activeDutyPump === 'P-01' ? 'RUN' : 'STBY' }}
                  </text>

                  <!-- Pump P-02 -->
                  <polygon points="418,154 432,136 446,154" fill="#CBD5E1" stroke="#334155" stroke-width="1.3" />
                  <rect x="432" y="116" width="24" height="12" fill="#CBD5E1" stroke="#334155" stroke-width="1.4" />
                  <circle cx="432" cy="136" r="19" :fill="activeDutyPump === 'P-02' ? '#DCFCE7' : '#E2E8F0'" stroke="#334155" stroke-width="1.6" />
                  <polygon points="424,128 443,136 424,144" :fill="activeDutyPump === 'P-02' ? '#16A34A' : '#94A3B8'" stroke="#334155" stroke-width="1" />
                  <text x="432" y="172" text-anchor="middle" fill="#0F172A" font-size="8" font-family="monospace" font-weight="700">
                    P-02 · {{ activeDutyPump === 'P-02' ? 'RUN' : 'STBY' }}
                  </text>
                </g>

                <!-- ISA Field Instrument Bubbles & Dark Tabular Readouts -->
                <rect x="506" y="24" width="84" height="62" rx="2" fill="#E2E8F0" stroke="#334155" stroke-width="1.4" />
                <text x="548" y="36" text-anchor="middle" fill="#0F172A" font-size="7.5" font-family="monospace" font-weight="700">FT-201 FLOW</text>
                <rect x="512" y="42" width="72" height="38" rx="1.5" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="548" y="57" text-anchor="middle" fill="#F8FAFC" font-size="11" font-family="monospace" font-weight="700">{{ utilityFlowLpm }}</text>
                <text x="548" y="68" text-anchor="middle" fill="#94A3B8" font-size="6.8" font-family="monospace">L/min · SP 150</text>

                <rect x="506" y="106" width="84" height="66" rx="2" fill="#E2E8F0" stroke="#334155" stroke-width="1.4" />
                <text x="548" y="118" text-anchor="middle" fill="#0F172A" font-size="7.5" font-family="monospace" font-weight="700">PT-204 HDR</text>
                <rect x="512" y="124" width="72" height="42" rx="1.5" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="548" y="141" text-anchor="middle" fill="#F8FAFC" font-size="11" font-family="monospace" font-weight="700">{{ headerPressureBar }}</text>
                <text x="548" y="153" text-anchor="middle" fill="#94A3B8" font-size="6.8" font-family="monospace">bar · SP 4.50</text>
                <circle cx="518" cy="115" r="2.8" fill="#16A34A" />
              </svg>

              <div class="flex flex-wrap items-center justify-between gap-2 pt-0.5 text-[10px]">
                <button
                  type="button"
                  class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded border border-slate-300 bg-white text-[#0F172A] hover:border-[#334155] font-mono font-semibold transition-colors"
                  @click="swapDutyPump"
                >
                  <span class="w-2 h-2 rounded-full bg-[#16A34A]" />
                  <span>Swap Duty Pump ({{ activeDutyPump }})</span>
                </button>
                <span class="text-[#475569] font-mono tabular-nums">HDR: {{ headerPressureBar }} bar · {{ utilityFlowLpm }} L/m</span>
              </div>
            </div>

            <!-- HMI 03: Conveyor & Overhead Line HMI (ISA-101 Faceplate) -->
            <div
              v-else
              class="rounded-lg bg-[#E5E7EB] border border-slate-300 p-2 text-[#1E293B] shadow-inner space-y-1.5"
            >
              <svg viewBox="0 0 600 206" class="w-full h-auto block" role="img" aria-label="ISA-101 Overhead Conveyor and Line Plant HMI">
                <rect x="0" y="0" width="600" height="206" rx="4" fill="#E5E7EB" />
                <rect x="4" y="4" width="592" height="198" rx="3" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1" />

                <!-- Standardized Monorail Double-Line Track -->
                <rect x="70" y="58" width="460" height="100" rx="50" fill="none" stroke="#334155" stroke-width="12" />
                <rect x="70" y="58" width="460" height="100" rx="50" fill="none" stroke="#CBD5E1" stroke-width="8" />
                <rect
                  x="70"
                  y="58"
                  width="460"
                  height="100"
                  rx="50"
                  fill="none"
                  stroke="#2678C5"
                  stroke-width="2"
                  stroke-dasharray="9 7"
                  :stroke-dashoffset="pipeDashOffset"
                />

                <!-- Center ISA VFD Drive Motor Control Block -->
                <rect x="184" y="76" width="232" height="64" rx="2" fill="#E2E8F0" stroke="#334155" stroke-width="1.5" />
                <rect x="184" y="76" width="232" height="15" fill="#CBD5E1" stroke="#334155" stroke-width="1.1" />
                <text x="191" y="86" fill="#0F172A" font-size="8" font-family="monospace" font-weight="700">M-01 · MAIN VFD DRIVE</text>
                <circle cx="406" cy="83.5" r="3" fill="#16A34A" stroke="#1E293B" stroke-width="0.7" />

                <rect x="192" y="96" width="104" height="38" rx="1.5" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="244" y="106" text-anchor="middle" fill="#94A3B8" font-size="6.6" font-family="monospace">VFD FREQ (PV)</text>
                <text x="244" y="119" text-anchor="middle" fill="#F8FAFC" font-size="10.5" font-family="monospace" font-weight="700">{{ vfdFreqHz }} Hz</text>
                <text x="244" y="129" text-anchor="middle" fill="#94A3B8" font-size="6.4" font-family="monospace">SP: 50.0 Hz</text>

                <rect x="304" y="96" width="104" height="38" rx="1.5" fill="#0F172A" stroke="#334155" stroke-width="1" />
                <text x="356" y="106" text-anchor="middle" fill="#94A3B8" font-size="6.6" font-family="monospace">LINE SPEED (PV)</text>
                <text x="356" y="119" text-anchor="middle" fill="#F8FAFC" font-size="10.5" font-family="monospace" font-weight="700">{{ conveyorSpeedMs }} m/s</text>
                <text x="356" y="129" text-anchor="middle" fill="#94A3B8" font-size="6.4" font-family="monospace">SP: 1.25 m/s</text>

                <!-- 4 ISA Station Interlock Status Faceplates -->
                <g font-family="monospace" font-size="8" font-weight="700">
                  <rect x="92" y="14" width="128" height="22" rx="2" fill="#F8FAFC" stroke="#334155" stroke-width="1.2" />
                  <circle cx="104" cy="25" r="3.5" fill="#16A34A" />
                  <text x="114" y="28" fill="#0F172A">ST-01 LOAD · RDY</text>

                  <rect x="380" y="14" width="134" height="22" rx="2" fill="#F8FAFC" stroke="#334155" stroke-width="1.2" />
                  <circle cx="392" cy="25" r="3.5" fill="#16A34A" />
                  <text x="402" y="28" fill="#0F172A">ST-02 SPRAY · RUN</text>

                  <rect x="380" y="172" width="134" height="22" rx="2" fill="#FEF3C7" stroke="#D97706" stroke-width="1.2" />
                  <circle cx="392" cy="183" r="3.5" fill="#D97706" />
                  <text x="402" y="186" fill="#92400E">ST-03 CURE · WARN</text>

                  <rect x="92" y="172" width="128" height="22" rx="2" fill="#F8FAFC" stroke="#334155" stroke-width="1.2" />
                  <circle cx="104" cy="183" r="3.5" fill="#16A34A" />
                  <text x="114" y="186" fill="#0F172A">ST-04 UNLD · RDY</text>
                </g>

                <!-- Live Gliding Carrier IDs -->
                <g v-for="c in conveyorCarriers" :key="c.id" :transform="`translate(${c.x.toFixed(1)}, ${c.y.toFixed(1)})`">
                  <rect x="-23" y="-10" width="46" height="20" rx="2" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                  <text x="0" y="3" text-anchor="middle" fill="#F8FAFC" font-size="8" font-family="monospace" font-weight="700">{{ c.id }}</text>
                </g>
              </svg>

              <div class="flex flex-wrap items-center justify-between gap-2 pt-0.5 text-[10px] text-[#334155]">
                <span class="inline-flex items-center gap-1.5 font-mono font-semibold text-[#15803D]">
                  <span class="w-2 h-2 rounded-full bg-[#16A34A]" />
                  E-Stop &amp; Curtain Interlock: OK
                </span>
                <span class="font-mono text-[#475569] tabular-nums">4 Active Carriers · Pitch 3.2 m</span>
              </div>
            </div>
          </div>

          <!-- 3. EMS: Energy Management Dashboard (Real-Time kW Load Graph, Power Factor 0.98, Shift kWh) -->
          <div v-else-if="activePanel === 'ems'" class="space-y-3">
            <div class="grid grid-cols-3 gap-2.5">
              <div class="rounded-xl bg-white border border-slate-200 p-2.5 shadow-2xs">
                <p class="text-[10px] font-semibold uppercase text-[#64748B]">Live Plant Load</p>
                <p class="mt-1 font-display text-lg sm:text-xl font-bold text-[#2678C5] tabular-nums">
                  {{ emsPowerKw }} <span class="text-xs font-medium text-[#64748B]">kW</span>
                </p>
              </div>
              <div class="rounded-xl bg-white border border-slate-200 p-2.5 shadow-2xs">
                <p class="text-[10px] font-semibold uppercase text-[#64748B]">Power Factor</p>
                <p class="mt-1 font-display text-lg sm:text-xl font-bold text-emerald-600 tabular-nums">
                  0.98 <span class="text-[10px] font-semibold uppercase text-emerald-700">PF</span>
                </p>
              </div>
              <div class="rounded-xl bg-white border border-slate-200 p-2.5 shadow-2xs">
                <p class="text-[10px] font-semibold uppercase text-[#64748B]">Shift Energy</p>
                <p class="mt-1 font-display text-lg sm:text-xl font-bold text-[#0F172A] tabular-nums">
                  {{ emsShiftKwh }} <span class="text-xs font-medium text-[#64748B]">kWh</span>
                </p>
              </div>
            </div>

            <div class="rounded-xl bg-white border border-slate-200 p-3 shadow-2xs">
              <div class="flex items-center justify-between text-[11px] font-semibold text-[#0F172A] mb-1">
                <span>Real-Time kW Load Curve (15-Min Demand Window)</span>
                <span class="text-emerald-700">Peak Limit: 180 kW</span>
              </div>
              <svg viewBox="0 0 440 88" class="w-full h-[84px] block">
                <defs>
                  <linearGradient id="emsLoadGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#0D9488" stop-opacity="0.3" />
                    <stop offset="100%" stop-color="#0D9488" stop-opacity="0.02" />
                  </linearGradient>
                </defs>
                <line x1="6" y1="18" x2="434" y2="18" stroke="#EF4444" stroke-width="1" stroke-dasharray="4 3" />
                <text x="368" y="14" font-size="8" fill="#DC2626" font-weight="600">MAX 180 kW</text>
                <path :d="emsLoadArea" fill="url(#emsLoadGrad)" />
                <path :d="emsLoadLine" fill="none" stroke="#0D9488" stroke-width="2.2" stroke-linecap="round" />
              </svg>
              <div class="mt-1.5 grid grid-cols-3 gap-2 text-[10px] text-[#475569] tabular-nums">
                <div class="rounded-md bg-slate-50 border border-slate-100 px-2 py-1 flex justify-between">
                  <span>Booth A1</span><strong>54 kW</strong>
                </div>
                <div class="rounded-md bg-slate-50 border border-slate-100 px-2 py-1 flex justify-between">
                  <span>Oven Z2</span><strong>62 kW</strong>
                </div>
                <div class="rounded-md bg-slate-50 border border-slate-100 px-2 py-1 flex justify-between">
                  <span>Utilities</span><strong>26 kW</strong>
                </div>
              </div>
            </div>
          </div>

          <!-- 4. PPMS: Production & Process Management (Shift Target vs Actual, Cycle Takt 40.0s, OEE Breakdown) -->
          <div v-else-if="activePanel === 'ppms'" class="space-y-3">
            <div class="rounded-xl bg-white border border-slate-200 p-3 shadow-2xs">
              <div class="flex items-center justify-between text-xs font-semibold text-[#0F172A]">
                <span>Shift A · Target vs. Actual Output</span>
                <span class="text-[#2678C5] tabular-nums">{{ ppmsActual }} / {{ ppmsTarget }} Units ({{ ppmsProgressPct }}%)</span>
              </div>
              <div class="mt-2 h-3 rounded-full bg-slate-100 border border-slate-200 overflow-hidden">
                <div
                  class="h-full rounded-full bg-gradient-to-r from-[#2678C5] to-[#0EA5E9] transition-all duration-300"
                  :style="{ width: `${ppmsProgressPct}%` }"
                />
              </div>
              <div class="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#475569] tabular-nums">
                <span>Cycle Takt: <strong class="text-[#0F172A]">40.0s</strong></span>
                <span>Avg Cycle: <strong class="text-emerald-700">39.4s</strong></span>
                <span>First-Pass Yield: <strong class="text-[#2678C5]">99.1%</strong></span>
              </div>
            </div>

            <!-- OEE Breakdown -->
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <div class="rounded-xl bg-[#0B1F3A] text-white p-2.5 flex flex-col justify-between">
                <span class="text-[10px] font-semibold uppercase tracking-wider text-sky-300">Overall OEE</span>
                <span class="mt-1 font-display text-2xl font-bold tabular-nums">{{ oeeTotal }}%</span>
                <span class="text-[10px] text-emerald-300 font-medium">Target &gt; 85%</span>
              </div>
              <div class="rounded-xl bg-white border border-slate-200 p-2.5">
                <span class="text-[10px] font-semibold uppercase text-[#64748B]">Availability</span>
                <p class="mt-1 font-display text-lg font-bold text-[#0F172A] tabular-nums">{{ oeeAvail }}%</p>
                <div class="mt-1.5 h-1.5 rounded-full bg-slate-100 overflow-hidden">
                  <div class="h-full bg-[#2678C5] rounded-full" :style="{ width: `${oeeAvail}%` }" />
                </div>
              </div>
              <div class="rounded-xl bg-white border border-slate-200 p-2.5">
                <span class="text-[10px] font-semibold uppercase text-[#64748B]">Performance</span>
                <p class="mt-1 font-display text-lg font-bold text-[#0F172A] tabular-nums">{{ oeePerf }}%</p>
                <div class="mt-1.5 h-1.5 rounded-full bg-slate-100 overflow-hidden">
                  <div class="h-full bg-indigo-500 rounded-full" :style="{ width: `${oeePerf}%` }" />
                </div>
              </div>
              <div class="rounded-xl bg-white border border-slate-200 p-2.5">
                <span class="text-[10px] font-semibold uppercase text-[#64748B]">Quality</span>
                <p class="mt-1 font-display text-lg font-bold text-emerald-700 tabular-nums">{{ oeeQual }}%</p>
                <div class="mt-1.5 h-1.5 rounded-full bg-slate-100 overflow-hidden">
                  <div class="h-full bg-emerald-500 rounded-full" :style="{ width: `${oeeQual}%` }" />
                </div>
              </div>
            </div>
          </div>

          <!-- 5. ALERTING / ALARMS: Active Alarm List with Clickable Acknowledge + Live Rule Flow -->
          <div v-else-if="activePanel === 'alerting'" class="space-y-3">
            <!-- Clickable Active Alarms List -->
            <div class="rounded-xl bg-white border border-slate-200 p-3 shadow-2xs space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-[11px] font-semibold text-[#0F172A]">Active Plant Alarms</span>
                <button
                  v-if="unackedAlarmCount < alarms.length"
                  type="button"
                  class="text-[10px] font-semibold text-[#2678C5] hover:underline"
                  @click="resetAlarms"
                >
                  Restore Demo Alarms
                </button>
              </div>

              <div
                v-for="alm in alarms"
                :key="alm.id"
                class="rounded-lg border p-2.5 flex flex-wrap items-center justify-between gap-2 transition-colors"
                :class="
                  alm.acked
                    ? 'bg-slate-50 border-slate-200 opacity-75'
                    : alm.severity === 'crit'
                      ? 'bg-rose-50/70 border-rose-200'
                      : 'bg-amber-50/70 border-amber-200'
                "
              >
                <div class="min-w-0">
                  <div class="flex items-center gap-1.5">
                    <span
                      class="w-2 h-2 rounded-full shrink-0"
                      :class="
                        alm.acked
                          ? 'bg-emerald-500'
                          : alm.severity === 'crit'
                            ? 'bg-rose-500 animate-pulse'
                            : 'bg-amber-500 animate-pulse'
                      "
                    />
                    <span class="text-xs font-bold text-[#0F172A]">{{ alm.title }}</span>
                    <span class="text-[10px] font-mono text-[#64748B]">{{ alm.time }}</span>
                  </div>
                  <p class="text-[11px] text-[#475569] mt-0.5">
                    {{ alm.source }} · <strong class="tabular-nums">{{ alm.value }}</strong>
                  </p>
                </div>

                <button
                  type="button"
                  class="px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-colors shrink-0"
                  :class="
                    alm.acked
                      ? 'bg-emerald-50 border-emerald-200 text-emerald-700 hover:bg-emerald-100'
                      : 'bg-[#0B1F3A] border-[#0B1F3A] text-white hover:bg-[#2678C5]'
                  "
                  @click="toggleAlarmAck(alm.id)"
                >
                  {{ alm.acked ? '✓ Acknowledged' : 'Acknowledge' }}
                </button>
              </div>
            </div>

            <!-- Automated Alerting Rule Flow -->
            <div class="rounded-xl bg-white border border-slate-200 p-2.5 shadow-2xs">
              <p class="text-[10px] font-semibold uppercase tracking-wider text-[#64748B] mb-2">
                Automated Escalation Pipeline
              </p>
              <div class="relative grid grid-cols-2 sm:grid-cols-4 gap-2 items-center">
                <div class="hidden sm:block absolute left-8 right-8 top-1/2 -translate-y-1/2 h-[2px] bg-slate-200 z-0 overflow-hidden">
                  <span class="absolute top-1/2 -translate-y-1/2 w-5 h-1.5 rounded-full bg-[#2678C5]" :style="{ left: `${pulsePos1}%` }" />
                  <span class="absolute top-1/2 -translate-y-1/2 w-5 h-1.5 rounded-full bg-[#38BDF8]" :style="{ left: `${pulsePos2}%` }" />
                  <span class="absolute top-1/2 -translate-y-1/2 w-5 h-1.5 rounded-full bg-emerald-500" :style="{ left: `${pulsePos3}%` }" />
                </div>
                <div
                  v-for="(step, idx) in ['Alert Rule', 'Alert Instances', 'Notify Policy', 'Contact Point']"
                  :key="step"
                  class="relative z-10 rounded-lg border px-2 py-1.5 text-center transition-all"
                  :class="
                    activeAlertStage === idx
                      ? 'bg-[#EBF4FC] border-[#2678C5] text-[#0B1F3A]'
                      : 'bg-white border-slate-200 text-[#475569]'
                  "
                >
                  <span class="text-[10px] font-bold block">{{ step }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 6. PLC CONFIGS / + ADD PLC: Live PLC Connection & Protocol Panel + Telemetry Feed -->
          <div v-else-if="activePanel === 'plc-configs'" class="space-y-3">
            <div class="rounded-xl bg-white border border-slate-200 p-3 shadow-2xs">
              <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
                <span class="text-[11px] font-semibold text-[#0F172A]">
                  Connected Shop-Floor PLCs ({{ plcNodes.length }})
                </span>
                <button
                  type="button"
                  class="px-2.5 py-1 rounded-lg bg-[#2678C5] hover:bg-[#1D62A3] text-white text-[11px] font-semibold transition-colors"
                  @click="addDemoPlc"
                >
                  {{ plcNodes.length < 5 ? '+ Simulate Add PLC' : 'Reset to 3 PLCs' }}
                </button>
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <div
                  v-for="plc in plcNodes"
                  :key="plc.id"
                  class="rounded-lg bg-[#F8FAFC] border border-slate-200 p-2 flex flex-col justify-between gap-1"
                >
                  <div class="flex items-center justify-between gap-1">
                    <span class="text-[11px] font-bold text-[#0F172A] truncate">{{ plc.name }}</span>
                    <span class="w-2 h-2 rounded-full bg-emerald-500 shrink-0" />
                  </div>
                  <div class="flex items-center justify-between text-[10px]">
                    <span class="px-1.5 py-0.5 rounded bg-[#EBF4FC] text-[#1D5FA0] font-semibold">
                      {{ plc.proto }}
                    </span>
                    <span class="font-mono text-[#475569] tabular-nums">{{ plc.rate }}</span>
                  </div>
                  <p class="text-[10px] font-mono text-[#64748B]">
                    {{ plc.ip }} · {{ plc.tags }} tags
                  </p>
                </div>
              </div>
            </div>

            <!-- Live Scrolling Timestamped Telemetry Table -->
            <div class="rounded-xl bg-white border border-slate-200 overflow-hidden shadow-2xs">
              <div class="px-3 py-1.5 bg-slate-50 border-b border-slate-200 grid grid-cols-12 text-[10px] font-semibold uppercase tracking-wider text-[#64748B]">
                <span class="col-span-2">Time</span>
                <span class="col-span-4">PLC Tag</span>
                <span class="col-span-3">Controller</span>
                <span class="col-span-3 text-right">Live Value</span>
              </div>
              <div class="divide-y divide-slate-100">
                <div
                  v-for="(row, rIdx) in telemetryRows"
                  :key="`${row.tag}-${rIdx}`"
                  class="px-3 py-1.5 grid grid-cols-12 items-center text-[11px] tabular-nums"
                >
                  <span class="col-span-2 font-mono text-[10px] text-[#64748B]">{{ row.ts }}</span>
                  <span class="col-span-4 font-semibold text-[#0F172A] truncate pr-1">{{ row.tag }}</span>
                  <span class="col-span-3 text-[10px] text-[#475569] truncate">{{ row.plc }}</span>
                  <span
                    class="col-span-3 text-right font-semibold"
                    :class="row.status === 'WARN' ? 'text-amber-600' : 'text-emerald-700'"
                  >
                    {{ row.value }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- 7. SCADA DESIGNER: Mini Live Screen-Builder Canvas with Draggable PLC Tag Widgets -->
          <div v-else class="space-y-2.5">
            <div class="flex flex-wrap items-center justify-between gap-2 text-[11px]">
              <span class="text-[#475569]">
                Drag any live PLC tag widget to arrange custom HMI screens.
              </span>
              <button
                type="button"
                class="px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-[11px] font-semibold text-[#0F172A] hover:border-[#2678C5] hover:text-[#2678C5] transition-colors"
                @click="resetDesignerLayout"
              >
                Reset Canvas
              </button>
            </div>

            <div
              ref="designerCanvasRef"
              class="relative w-full h-[225px] rounded-xl bg-white border-2 border-dashed border-[#94A3B8]/60 overflow-hidden touch-none"
              style="
                background-image:
                  linear-gradient(to right, rgba(38, 120, 197, 0.08) 1px, transparent 1px),
                  linear-gradient(to bottom, rgba(38, 120, 197, 0.08) 1px, transparent 1px);
                background-size: 20px 20px;
              "
              @pointermove="moveWidgetDrag"
              @pointerup="endWidgetDrag"
              @pointercancel="endWidgetDrag"
            >
              <div
                v-for="w in designerWidgets"
                :key="w.id"
                class="absolute -translate-x-1/2 -translate-y-1/2 w-[142px] sm:w-[156px] rounded-xl bg-white border-2 p-2 shadow-md cursor-grab active:cursor-grabbing transition-shadow"
                :style="{
                  left: `${w.x}%`,
                  top: `${w.y}%`,
                  borderColor: draggingWidgetId === w.id ? w.accent : '#CBD5E1',
                  zIndex: draggingWidgetId === w.id ? 20 : 10,
                }"
                @pointerdown="startWidgetDrag(w.id, $event)"
              >
                <div class="flex items-center justify-between text-[9px] font-bold uppercase tracking-wider">
                  <span class="truncate" :style="{ color: w.accent }">{{ w.plc }}</span>
                  <span class="text-slate-400">⋮⋮</span>
                </div>
                <p class="mt-0.5 text-[11px] font-semibold text-[#0F172A] truncate">{{ w.label }}</p>
                <div class="mt-1 flex items-baseline justify-between">
                  <span class="font-display text-sm font-bold tabular-nums" :style="{ color: w.accent }">
                    {{ designerLiveValue(w.id) }} {{ w.unit }}
                  </span>
                  <span class="text-[9px] font-mono text-[#64748B]">{{ w.tag.split('.')[1] }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Bottom Quick Status Bar (Desktop Only to Keep Mobile Console Compact) -->
          <div class="hidden lg:flex pt-1 flex-wrap items-center justify-between gap-2 text-[11px] text-[#64748B]">
            <span class="font-medium">
              Click any sidebar tab or header button above to inspect live modules.
            </span>
            <span class="font-semibold text-[#2678C5]">
              Taikisha Engineering India · i-TIPS
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
