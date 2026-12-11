<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, type CSSProperties } from 'vue';
import { prefersReducedMotionNow } from '@/composables/useWebGLSupport';

type PanelId =
  | 'dashboards'
  | 'scada-screens'
  | 'ems'
  | 'pms'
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
  { id: 'pms', label: 'PMS' },
  { id: 'alerting', label: 'Alerting' },
  { id: 'plc-configs', label: 'PLC Configs' },
];

const AUTO_CYCLE_PANELS: PanelId[] = [
  'dashboards',
  'scada-screens',
  'ems',
  'pms',
  'alerting',
  'plc-configs',
];

const PANEL_TITLES: Record<PanelId, string> = {
  dashboards: 'Live Telemetry & Condition Dashboards',
  'scada-screens': 'Live Plant-Floor SCADA Schematic',
  ems: 'EMS · Energy Management & Power Quality',
  pms: 'PMS · Production, Takt & OEE Monitor',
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
  { id: 'booth-oven', label: 'Paint Booth & Oven' },
  { id: 'utility-tanks', label: 'Utility & Tank Farm' },
  { id: 'conveyor-line', label: 'Conveyor & Line' },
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
let activeDragPointerId: number | null = null;
let dragCaptureEl: HTMLElement | null = null;
let dragOffsetPctX = 0;
let dragOffsetPctY = 0;

function startWidgetDrag(widgetId: string, e: PointerEvent): void {
  if (e.pointerType !== 'touch' && e.button !== 0) return;
  e.stopPropagation();
  userPinned.value = true;
  draggingWidgetId.value = widgetId;
  activeDragPointerId = e.pointerId;
  dragCaptureEl = e.currentTarget as HTMLElement | null;
  dragCaptureEl?.setPointerCapture?.(e.pointerId);

  const canvas = designerCanvasRef.value;
  const widget = designerWidgets.find((w) => w.id === widgetId);
  if (canvas && widget) {
    const rect = canvas.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      const pointerPctX = ((e.clientX - rect.left) / rect.width) * 100;
      const pointerPctY = ((e.clientY - rect.top) / rect.height) * 100;
      dragOffsetPctX = widget.x - pointerPctX;
      dragOffsetPctY = widget.y - pointerPctY;
    }
  }
}

function moveWidgetDrag(e: PointerEvent): void {
  if (!draggingWidgetId.value || !designerCanvasRef.value) return;
  if (activeDragPointerId !== null && e.pointerId !== activeDragPointerId) return;
  const rect = designerCanvasRef.value.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;
  const widget = designerWidgets.find((w) => w.id === draggingWidgetId.value);
  if (!widget) return;
  const rawX = ((e.clientX - rect.left) / rect.width) * 100 + dragOffsetPctX;
  const rawY = ((e.clientY - rect.top) / rect.height) * 100 + dragOffsetPctY;
  widget.x = Math.max(14, Math.min(86, Math.round(rawX / 2) * 2));
  widget.y = Math.max(18, Math.min(82, Math.round(rawY / 2) * 2));
}

function endWidgetDrag(e?: PointerEvent): void {
  if (e && activeDragPointerId !== null && e.pointerId !== activeDragPointerId) return;
  if (dragCaptureEl && activeDragPointerId !== null) {
    try {
      if (dragCaptureEl.hasPointerCapture?.(activeDragPointerId)) {
        dragCaptureEl.releasePointerCapture(activeDragPointerId);
      }
    } catch {
      // Ignore if pointer capture already released
    }
  }
  draggingWidgetId.value = null;
  activeDragPointerId = null;
  dragCaptureEl = null;
  dragOffsetPctX = 0;
  dragOffsetPctY = 0;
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
  // Enlarged 660x330 stadium perimeter:
  // top straight (147..513, y=82), right arc (cx=513, cy=165, r=83),
  // bottom straight (513..147, y=248), left arc (cx=147, cy=165, r=83)
  const straight = 366;
  const radius = 83;
  const arc = Math.PI * radius;
  const total = 2 * straight + 2 * arc;

  return ids.map((id, idx) => {
    const u = ((elapsed.value * 0.085 + idx * 0.25) % 1) * total;
    let x = 147;
    let y = 82;
    let zone = 'SPRAY';
    if (u < straight) {
      x = 147 + u;
      y = 82;
      zone = x < 330 ? 'LOAD' : 'SPRAY';
    } else if (u < straight + arc) {
      const a = -Math.PI / 2 + ((u - straight) / arc) * Math.PI;
      x = 513 + Math.cos(a) * radius;
      y = 165 + Math.sin(a) * radius;
      zone = 'CURE';
    } else if (u < 2 * straight + arc) {
      x = 513 - (u - straight - arc);
      y = 248;
      zone = x > 330 ? 'CURE' : 'UNLOAD';
    } else {
      const a = Math.PI / 2 + ((u - 2 * straight - arc) / arc) * Math.PI;
      x = 147 + Math.cos(a) * radius;
      y = 165 + Math.sin(a) * radius;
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

// PMS live production, hourly output (06:00-14:00) & OEE
const pmsTarget = 480;
const pmsActual = computed(() => 436 + Math.floor((elapsed.value * 0.35) % 18));
const pmsProgressPct = computed(() => Math.min(100, Math.round((pmsActual.value / pmsTarget) * 100)));
const pmsHourlyBars = computed(() => {
  const liveDelta = Math.floor((elapsed.value * 0.35) % 10);
  const rows = [
    { hour: '06h', actual: 58, target: 60 },
    { hour: '07h', actual: 61, target: 60 },
    { hour: '08h', actual: 62, target: 60 },
    { hour: '09h', actual: 56, target: 60 },
    { hour: '10h', actual: 63, target: 60 },
    { hour: '11h', actual: 60, target: 60 },
    { hour: '12h', actual: 59, target: 60 },
    { hour: '13h', actual: Math.min(64, 48 + liveDelta), target: 60, active: true },
  ];
  return rows.map((r) => ({
    ...r,
    heightPct: Math.min(100, Math.round((r.actual / 66) * 100)),
  }));
});
const totalPlcTags = computed(() => plcNodes.value.reduce((sum, p) => sum + p.tags, 0));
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
  if (e.pointerType === 'touch' || draggingWidgetId.value) return;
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
    class="relative w-full h-[clamp(250px,42svh,420px)] lg:h-auto lg:min-h-[430px] lg:max-h-[68svh] rounded-[20px] lg:rounded-[24px] bg-[#E8EFF8] border border-slate-200 shadow-[0_24px_58px_-28px_rgba(15,23,42,0.16)] overflow-hidden flex flex-col items-center justify-center p-1.5 sm:p-2.5 lg:p-5 select-none"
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
      class="relative z-10 w-full max-w-[920px] h-full max-h-full flex flex-col rounded-xl lg:rounded-2xl bg-[#F8FAFC] border border-slate-300/90 shadow-[0_20px_48px_-18px_rgba(11,31,58,0.34)] lg:shadow-[0_32px_68px_-20px_rgba(11,31,58,0.42)] overflow-hidden text-[#0F172A] transition-shadow duration-300"
      :style="bezelTransformStyle"
    >
      <!-- Top Navy Header Bar: Every Action Button Wired to a Live Interactive Panel -->
      <div class="shrink-0 px-2.5 sm:px-4 py-1.5 lg:py-2 bg-[#0B1F3A] text-white flex items-center justify-between gap-2 border-b border-slate-800">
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
      <div class="flex flex-col lg:grid lg:grid-cols-[136px_1fr] flex-1 min-h-0 lg:min-h-[360px]">
        <!-- Left Industrial Sidebar (Compact Horizontal Scrollable Tabs on Mobile) -->
        <aside class="shrink-0 bg-white border-b lg:border-b-0 lg:border-r border-slate-200 px-1.5 py-1 lg:p-2 flex lg:flex-col gap-1 overflow-x-auto no-scrollbar">
          <button
            v-for="item in SIDEBAR_ITEMS"
            :key="item.id"
            type="button"
            class="shrink-0 lg:w-full px-2 lg:px-2.5 py-1 lg:py-2 rounded-md lg:rounded-lg text-left text-[10px] lg:text-xs font-semibold flex items-center justify-between gap-1.5 lg:gap-2 transition-colors"
            :class="
              activePanel === item.id || (item.id === 'scada-screens' && activePanel === 'designer')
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
        <div
          class="bg-[#F1F5F9] flex-1 min-h-0 overflow-y-auto no-scrollbar flex flex-col gap-2"
          :class="
            activePanel === 'scada-screens' || activePanel === 'designer'
              ? 'p-2 sm:p-2.5 lg:p-3'
              : 'p-2 sm:p-2.5 lg:p-3.5 lg:gap-2.5'
          "
        >
          <!-- Sub-header Strip (Hidden in HMI Run/Edit Mode for Clutter-Free Enlarged Plant Canvas) -->
          <div
            v-if="activePanel !== 'scada-screens' && activePanel !== 'designer'"
            class="flex items-center justify-between gap-2"
          >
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

          <!-- 1. DASHBOARDS: 3-Axis Current, Spindle Vibration, Hydraulic Oil Temp, Green Tank Tiles & Plant Strip -->
          <div v-if="activePanel === 'dashboards'" class="flex-1 min-h-0 flex flex-col justify-between gap-2 lg:gap-2.5">
            <div class="grid grid-cols-2 gap-2 lg:gap-2.5">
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

            <!-- Live Taikisha Paint Shop Booth / Oven / Conveyor Strip -->
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[10px] tabular-nums">
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between gap-1">
                <span class="text-[#64748B] font-medium">Booth A1</span>
                <strong class="text-[#0F172A]">{{ boothTempC }} °C</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between gap-1">
                <span class="text-[#64748B] font-medium">Oven Z2</span>
                <strong class="text-amber-600">{{ ovenTempC }} °C</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between gap-1">
                <span class="text-[#64748B] font-medium">Conveyor</span>
                <strong class="text-[#2678C5]">{{ conveyorSpeed }} m/m</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between gap-1">
                <span class="text-[#64748B] font-medium">Booth RH</span>
                <strong class="text-emerald-700">65.0 %</strong>
              </div>
            </div>
          </div>

          <!-- 2. SCADA SCREENS (Run Mode): Enlarged ISA-101 High-Performance Plant HMI -->
          <div v-else-if="activePanel === 'scada-screens'" class="flex-1 flex flex-col gap-2">
            <!-- Clean HMI Toolbar: Run Mode | Edit Mode Toggle + Screen Tabs -->
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div
                class="inline-flex items-center gap-0.5 rounded-lg bg-slate-200/95 border border-slate-300 p-0.5 shrink-0"
                role="tablist"
                aria-label="HMI display mode"
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected="true"
                  class="px-2.5 py-1 rounded-md text-[11px] font-bold bg-[#0B1F3A] text-white shadow-2xs transition-colors"
                  @click="selectPanel('scada-screens')"
                >
                  Run Mode
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected="false"
                  class="px-2.5 py-1 rounded-md text-[11px] font-semibold text-[#334155] hover:text-[#0F172A] transition-colors"
                  @click="selectPanel('designer')"
                >
                  Edit Mode
                </button>
              </div>

              <div class="inline-flex items-center gap-1 rounded-lg bg-white border border-slate-200 p-0.5 overflow-x-auto no-scrollbar">
                <button
                  v-for="sub in HMI_SUB_SCREENS"
                  :key="sub.id"
                  type="button"
                  class="px-2.5 py-1 rounded-md text-[11px] font-semibold transition-all whitespace-nowrap"
                  :class="
                    activeHmiScreen === sub.id
                      ? 'bg-[#2678C5] text-white shadow-2xs'
                      : 'text-[#475569] hover:bg-slate-100'
                  "
                  @click="selectHmiScreen(sub.id)"
                >
                  {{ sub.label }}
                </button>
              </div>
            </div>

            <!-- HMI 01: Paint Booth & 3-Zone Curing Oven P&ID (Enlarged 660x330 ISA-101 Canvas) -->
            <div
              v-if="activeHmiScreen === 'booth-oven'"
              class="flex-1 rounded-lg bg-[#E5E7EB] border border-slate-300 p-1.5 text-[#1E293B] shadow-inner flex items-center"
            >
              <svg
                viewBox="0 0 660 330"
                class="w-full h-auto block"
                role="img"
                aria-label="ISA-101 Paint Booth and 3-Zone Curing Oven Plant HMI"
              >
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
                <rect x="0" y="0" width="660" height="330" rx="5" fill="#E5E7EB" />
                <rect x="4" y="4" width="652" height="322" rx="4" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1.5" />

                <!-- Supply Air Duct: AHU-01 -> V-101 -> Paint Booth A1 -->
                <path d="M 150 104 L 198 104 L 198 34 L 314 34 L 314 62" fill="none" stroke="#334155" stroke-width="11" stroke-linejoin="miter" />
                <path d="M 150 104 L 198 104 L 198 34 L 314 34 L 314 62" fill="none" stroke="#CBD5E1" stroke-width="7" stroke-linejoin="miter" />
                <path
                  d="M 150 104 L 198 104 L 198 34 L 314 34 L 314 62"
                  fill="none"
                  :stroke="supplyValveOpen ? '#2678C5' : '#94A3B8'"
                  stroke-width="2"
                  stroke-dasharray="7 6"
                  :stroke-dashoffset="supplyValveOpen ? pipeDashOffset : 0"
                />
                <polygon points="248,29 258,34 248,39" fill="#334155" />

                <!-- Transfer Conveyor / Heated Duct: Booth A1 -> Curing Oven -->
                <path d="M 412 174 L 444 174" fill="none" stroke="#334155" stroke-width="11" />
                <path d="M 412 174 L 444 174" fill="none" stroke="#CBD5E1" stroke-width="7" />
                <path
                  d="M 412 174 L 444 174"
                  fill="none"
                  stroke="#D97706"
                  stroke-width="2"
                  stroke-dasharray="6 5"
                  :stroke-dashoffset="pipeDashOffset"
                />
                <polygon points="424,169 434,174 424,179" fill="#334155" />

                <!-- Exhaust Duct Stack from Oven with Interactive Damper D-204 -->
                <path d="M 594 62 L 594 22 L 646 22" fill="none" stroke="#334155" stroke-width="10" stroke-linejoin="miter" />
                <path d="M 594 62 L 594 22 L 646 22" fill="none" stroke="#CBD5E1" stroke-width="6" stroke-linejoin="miter" />
                <polygon points="630,17 640,22 630,27" fill="#334155" />
                <g class="cursor-pointer" @click="toggleExhaustDamper">
                  <title>Click to toggle D-204 Exhaust Damper</title>
                  <rect x="581" y="32" width="26" height="18" rx="2" fill="#F8FAFC" stroke="#334155" stroke-width="1.8" />
                  <line
                    x1="585"
                    y1="41"
                    x2="603"
                    :y2="exhaustDamperAuto ? 36 : 46"
                    stroke="#334155"
                    stroke-width="2"
                  />
                  <circle cx="618" cy="41" r="5" :fill="exhaustDamperAuto ? '#16A34A' : '#D97706'" stroke="#1E293B" stroke-width="1.2" />
                  <text x="574" y="45" text-anchor="end" fill="#1E293B" font-size="13" font-family="monospace" font-weight="700">
                    D-204
                  </text>
                </g>

                <!-- 1. ISA AHU-01 Centrifugal Blower Assembly -->
                <rect x="14" y="34" width="138" height="266" rx="3" fill="url(#isaSteelVessel)" stroke="#334155" stroke-width="2" />
                <rect x="14" y="34" width="138" height="28" fill="#CBD5E1" stroke="#334155" stroke-width="1.6" />
                <text x="24" y="53" fill="#0F172A" font-size="14" font-family="monospace" font-weight="700">AHU-01</text>
                <circle cx="137" cy="48" r="5" fill="#16A34A" stroke="#1E293B" stroke-width="1.2" />

                <!-- Intake Filter Bank P&ID Symbol -->
                <rect x="24" y="76" width="22" height="82" fill="#F8FAFC" stroke="#334155" stroke-width="1.6" />
                <polyline points="27,82 43,92 27,102 43,112 27,122 43,132 27,142 43,152" fill="none" stroke="#475569" stroke-width="1.6" />

                <!-- ISA Centrifugal Blower Volute Scroll & Rotating Impeller -->
                <path d="M 102 88 L 146 88 L 146 112 L 128 112" fill="#CBD5E1" stroke="#334155" stroke-width="1.8" />
                <circle cx="102" cy="118" r="31" fill="#E2E8F0" stroke="#334155" stroke-width="2" />
                <circle cx="102" cy="118" r="22" fill="#F8FAFC" stroke="#64748B" stroke-width="1.4" />
                <g :transform="`translate(102, 118) rotate(${ahuFanAngle.toFixed(1)})`">
                  <line x1="-17" y1="0" x2="17" y2="0" stroke="#334155" stroke-width="2.6" />
                  <line x1="0" y1="-17" x2="0" y2="17" stroke="#334155" stroke-width="2.6" />
                  <circle cx="0" cy="0" r="5" fill="#16A34A" stroke="#334155" stroke-width="1.4" />
                </g>

                <!-- High-Contrast Dark Tabular Readout Box for AHU-01 (13px-16px Legible Readouts) -->
                <rect x="22" y="176" width="122" height="114" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.5" />
                <text x="30" y="202" fill="#94A3B8" font-size="13" font-family="monospace" font-weight="600">PV</text>
                <text x="136" y="203" text-anchor="end" fill="#F8FAFC" font-size="16" font-family="monospace" font-weight="700">{{ boothTempC }}°C</text>
                <text x="30" y="232" fill="#94A3B8" font-size="13" font-family="monospace" font-weight="600">SP</text>
                <text x="136" y="232" text-anchor="end" fill="#CBD5E1" font-size="14" font-family="monospace" font-weight="600">24.5°C</text>
                <line x1="30" y1="248" x2="136" y2="248" stroke="#334155" stroke-width="1.2" />
                <text x="83" y="274" text-anchor="middle" fill="#22C55E" font-size="13" font-family="monospace" font-weight="700">RUN · 1480</text>

                <!-- Interactive ISA Motorized Control Valve Symbol (V-101) -->
                <g class="cursor-pointer" @click="toggleSupplyValve">
                  <title>Click to toggle V-101 Supply Valve</title>
                  <line x1="176" y1="104" x2="176" y2="82" stroke="#334155" stroke-width="2" />
                  <path d="M 164 82 A 12 10 0 0 1 188 82 Z" fill="#CBD5E1" stroke="#334155" stroke-width="1.8" />
                  <polygon points="161,94 176,104 161,114" :fill="supplyValveOpen ? '#16A34A' : '#D97706'" stroke="#334155" stroke-width="1.6" />
                  <polygon points="191,94 176,104 191,114" :fill="supplyValveOpen ? '#16A34A' : '#D97706'" stroke="#334155" stroke-width="1.6" />
                  <text x="176" y="132" text-anchor="middle" fill="#0F172A" font-size="13" font-family="monospace" font-weight="700">V-101</text>
                  <text x="176" y="149" text-anchor="middle" :fill="supplyValveOpen ? '#15803D' : '#B45309'" font-size="13" font-family="monospace" font-weight="700">
                    {{ supplyValveOpen ? 'OPEN' : '60%' }}
                  </text>
                </g>

                <!-- 2. ISA Paint Booth A1 Chamber -->
                <rect x="212" y="62" width="200" height="238" rx="3" fill="url(#isaSteelVessel)" stroke="#334155" stroke-width="2" />
                <rect x="212" y="62" width="200" height="28" fill="#CBD5E1" stroke="#334155" stroke-width="1.6" />
                <text x="222" y="81" fill="#0F172A" font-size="14" font-family="monospace" font-weight="700">PB-A1 · BOOTH</text>
                <circle cx="397" cy="76" r="5" fill="#16A34A" stroke="#1E293B" stroke-width="1.2" />

                <!-- Upper Filter Plenum & Laminar Downdraft Arrows -->
                <rect x="220" y="95" width="184" height="8" fill="#CBD5E1" stroke="#64748B" stroke-width="1.2" />
                <g stroke="#475569" stroke-width="1.8" marker-end="url(#isaFlowArrow)">
                  <line x1="254" y1="107" x2="254" y2="132" stroke-dasharray="4 3" :stroke-dashoffset="pipeDashOffset" />
                  <line x1="312" y1="107" x2="312" y2="132" stroke-dasharray="4 3" :stroke-dashoffset="pipeDashOffset" />
                  <line x1="370" y1="107" x2="370" y2="132" stroke-dasharray="4 3" :stroke-dashoffset="pipeDashOffset" />
                </g>

                <!-- Body-in-White Silhouette -->
                <path d="M 254 164 L 270 144 L 340 144 L 362 156 L 370 164 Z" fill="#94A3B8" stroke="#334155" stroke-width="1.8" />
                <line x1="222" y1="168" x2="402" y2="168" stroke="#475569" stroke-width="2.2" stroke-dasharray="7 4" />

                <!-- 3 Enlarged Crisp Dark Tabular Digital PV/SP Instrument Boxes (13px-16px Legible) -->
                <rect x="220" y="178" width="89" height="56" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                <text x="264" y="194" text-anchor="middle" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="600">AIR VEL</text>
                <text x="264" y="213" text-anchor="middle" fill="#F8FAFC" font-size="15" font-family="monospace" font-weight="700">{{ boothAirflowMs }}m/s</text>
                <text x="264" y="229" text-anchor="middle" fill="#CBD5E1" font-size="12" font-family="monospace">SP 0.40</text>

                <rect x="315" y="178" width="89" height="56" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                <text x="359" y="194" text-anchor="middle" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="600">REL HUM</text>
                <text x="359" y="213" text-anchor="middle" fill="#F8FAFC" font-size="15" font-family="monospace" font-weight="700">{{ boothHumPct }}.0%</text>
                <text x="359" y="229" text-anchor="middle" fill="#CBD5E1" font-size="12" font-family="monospace">SP 60.0</text>

                <rect x="220" y="240" width="184" height="50" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                <text x="230" y="261" fill="#94A3B8" font-size="13" font-family="monospace" font-weight="600">DIFF PR</text>
                <text x="230" y="280" fill="#CBD5E1" font-size="13" font-family="monospace">SP: +12.0</text>
                <text x="394" y="272" text-anchor="end" fill="#F8FAFC" font-size="17" font-family="monospace" font-weight="700">{{ boothDiffPa }}</text>

                <!-- 3. ISA 3-Zone Curing Oven Chamber (OV-01) -->
                <rect x="444" y="62" width="202" height="238" rx="3" fill="url(#isaOvenChamber)" stroke="#334155" stroke-width="2" />
                <rect x="444" y="62" width="202" height="28" fill="#CBD5E1" stroke="#334155" stroke-width="1.6" />
                <text x="454" y="81" fill="#0F172A" font-size="14" font-family="monospace" font-weight="700">OV-01 · 3-ZONE OVEN</text>
                <circle cx="632" cy="76" r="5" fill="#D97706" stroke="#1E293B" stroke-width="1.2" />

                <!-- Zone 1 Horizontal Strip -->
                <rect x="452" y="98" width="186" height="60" rx="3" fill="#F8FAFC" stroke="#475569" stroke-width="1.6" />
                <text x="462" y="118" fill="#0F172A" font-size="13" font-family="monospace" font-weight="700">Z1 HEAT</text>
                <circle cx="466" cy="140" r="4.5" fill="#16A34A" stroke="#334155" stroke-width="1" />
                <text x="476" y="145" fill="#15803D" font-size="13" font-family="monospace" font-weight="700">RUN</text>
                <rect x="526" y="104" width="106" height="48" rx="2.5" fill="#0F172A" stroke="#334155" stroke-width="1.3" />
                <text x="579" y="125" text-anchor="middle" fill="#F8FAFC" font-size="16" font-family="monospace" font-weight="700">{{ ovenZ1Temp }}°C</text>
                <text x="579" y="144" text-anchor="middle" fill="#CBD5E1" font-size="13" font-family="monospace">SP 180.0</text>

                <!-- Zone 2 Horizontal Strip (ISA-101 Amber Warning Exception) -->
                <rect x="452" y="164" width="186" height="60" rx="3" fill="#FEF3C7" stroke="#D97706" stroke-width="1.8" />
                <text x="462" y="184" fill="#92400E" font-size="13" font-family="monospace" font-weight="700">Z2 PEAK</text>
                <circle cx="466" cy="206" r="4.5" fill="#D97706" stroke="#334155" stroke-width="1" />
                <text x="476" y="211" fill="#B45309" font-size="13" font-family="monospace" font-weight="700">WARN</text>
                <rect x="526" y="170" width="106" height="48" rx="2.5" fill="#0F172A" stroke="#D97706" stroke-width="1.4" />
                <text x="579" y="191" text-anchor="middle" fill="#FBBF24" font-size="16" font-family="monospace" font-weight="700">{{ ovenZ2Temp }}°C</text>
                <text x="579" y="210" text-anchor="middle" fill="#CBD5E1" font-size="13" font-family="monospace">SP 185.0</text>

                <!-- Zone 3 Horizontal Strip -->
                <rect x="452" y="230" width="186" height="60" rx="3" fill="#F8FAFC" stroke="#475569" stroke-width="1.6" />
                <text x="462" y="250" fill="#0F172A" font-size="13" font-family="monospace" font-weight="700">Z3 SOAK</text>
                <circle cx="466" cy="272" r="4.5" fill="#16A34A" stroke="#334155" stroke-width="1" />
                <text x="476" y="277" fill="#15803D" font-size="13" font-family="monospace" font-weight="700">RUN</text>
                <rect x="526" y="236" width="106" height="48" rx="2.5" fill="#0F172A" stroke="#334155" stroke-width="1.3" />
                <text x="579" y="257" text-anchor="middle" fill="#F8FAFC" font-size="16" font-family="monospace" font-weight="700">{{ ovenZ3Temp }}°C</text>
                <text x="579" y="276" text-anchor="middle" fill="#CBD5E1" font-size="13" font-family="monospace">SP 180.0</text>

                <!-- Crisp Bottom ISA Status Legend -->
                <text x="16" y="319" fill="#475569" font-size="12" font-family="monospace" font-weight="600">PLC-S7-1500 · AREA 02 COATING LINE</text>
                <circle cx="458" cy="315" r="4.5" fill="#16A34A" />
                <text x="468" y="319" fill="#334155" font-size="12" font-family="monospace" font-weight="700">RUN</text>
                <circle cx="516" cy="315" r="4.5" fill="#D97706" />
                <text x="526" y="319" fill="#334155" font-size="12" font-family="monospace" font-weight="700">WARN</text>
                <circle cx="584" cy="315" r="4.5" fill="#DC2626" />
                <text x="594" y="319" fill="#334155" font-size="12" font-family="monospace" font-weight="700">ALARM</text>
              </svg>
            </div>

            <!-- HMI 02: Utility & Tank Farm P&ID (Enlarged 660x330 ISA-101 Canvas) -->
            <div
              v-else-if="activeHmiScreen === 'utility-tanks'"
              class="flex-1 rounded-lg bg-[#E5E7EB] border border-slate-300 p-1.5 text-[#1E293B] shadow-inner flex items-center"
            >
              <svg
                viewBox="0 0 660 330"
                class="w-full h-auto block"
                role="img"
                aria-label="ISA-101 Utility Tank Farm and Pump Bank Plant HMI"
              >
                <rect x="0" y="0" width="660" height="330" rx="5" fill="#E5E7EB" />
                <rect x="4" y="4" width="652" height="322" rx="4" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1.5" />

                <!-- P&ID Suction & Discharge Header Piping -->
                <path d="M 68 250 L 68 292 L 382 292 L 382 108 L 412 108" fill="none" stroke="#334155" stroke-width="11" stroke-linejoin="miter" />
                <path d="M 68 250 L 68 292 L 382 292 L 382 108 L 412 108" fill="none" stroke="#CBD5E1" stroke-width="7" stroke-linejoin="miter" />
                <path d="M 182 250 L 182 292 M 296 250 L 296 292 M 382 224 L 412 224" fill="none" stroke="#334155" stroke-width="11" />
                <path d="M 182 250 L 182 292 M 296 250 L 296 292 M 382 224 L 412 224" fill="none" stroke="#CBD5E1" stroke-width="7" />
                <path
                  d="M 68 260 L 68 292 L 382 292 L 382 108 L 412 108"
                  fill="none"
                  stroke="#2678C5"
                  stroke-width="2"
                  stroke-dasharray="7 6"
                  :stroke-dashoffset="pipeDashOffset"
                />

                <!-- Discharge Manifold to Flow/Pressure Instruments -->
                <path d="M 468 88 L 494 88 L 494 224 L 468 224 M 494 156 L 516 156" fill="none" stroke="#334155" stroke-width="11" stroke-linejoin="miter" />
                <path d="M 468 88 L 494 88 L 494 224 L 468 224 M 494 156 L 516 156" fill="none" stroke="#CBD5E1" stroke-width="7" stroke-linejoin="miter" />
                <polygon points="338,287 348,292 338,297" fill="#334155" />
                <polygon points="502,151 512,156 502,161" fill="#334155" />

                <!-- 3 Enlarged Cylindrical Level-Gauge Tank Vessels (TK-101 / TK-102 / TK-103) -->
                <g
                  v-for="tk in [
                    { id: 'TK-101', name: 'LUBE OIL', pct: lubeTankPct, sp: '85%', x: 20 },
                    { id: 'TK-102', name: 'HYDRAULIC', pct: hydTankPct, sp: '88%', x: 134 },
                    { id: 'TK-103', name: 'CHILL H2O', pct: chilledTankPct, sp: '75%', x: 248 },
                  ]"
                  :key="tk.id"
                >
                  <text :x="tk.x + 48" y="25" text-anchor="middle" fill="#0F172A" font-size="14" font-family="monospace" font-weight="700">
                    {{ tk.id }}
                  </text>
                  <text :x="tk.x + 48" y="41" text-anchor="middle" fill="#475569" font-size="12" font-family="monospace" font-weight="600">
                    {{ tk.name }}
                  </text>
                  <!-- Dished Vessel Shell -->
                  <path
                    :d="`M ${tk.x} 64 Q ${tk.x + 48} 48 ${tk.x + 96} 64 L ${tk.x + 96} 236 Q ${tk.x + 48} 252 ${tk.x} 236 Z`"
                    fill="#E2E8F0"
                    stroke="#334155"
                    stroke-width="2"
                  />
                  <!-- Muted ISA-101 Fluid Fill Level -->
                  <rect
                    :x="tk.x + 5"
                    :y="232 - tk.pct * 1.56"
                    width="68"
                    :height="tk.pct * 1.56"
                    fill="#64748B"
                    fill-opacity="0.56"
                  />
                  <line
                    :x1="tk.x + 5"
                    :y1="232 - tk.pct * 1.56"
                    :x2="tk.x + 73"
                    :y2="232 - tk.pct * 1.56"
                    stroke="#1E293B"
                    stroke-width="2"
                  />
                  <!-- Calibrated Sight-Glass Graduation Ticks -->
                  <line :x1="tk.x + 78" y1="74" :x2="tk.x + 78" y2="232" stroke="#475569" stroke-width="1.5" />
                  <line :x1="tk.x + 78" y1="74" :x2="tk.x + 90" y2="74" stroke="#475569" stroke-width="1.5" />
                  <line :x1="tk.x + 78" y1="113" :x2="tk.x + 87" y2="113" stroke="#475569" stroke-width="1.5" />
                  <line :x1="tk.x + 78" y1="153" :x2="tk.x + 90" y2="153" stroke="#475569" stroke-width="1.5" />
                  <line :x1="tk.x + 78" y1="192" :x2="tk.x + 87" y2="192" stroke="#475569" stroke-width="1.5" />
                  <line :x1="tk.x + 78" y1="232" :x2="tk.x + 90" y2="232" stroke="#475569" stroke-width="1.5" />

                  <!-- Enlarged Dark Tabular Level Readout (13px-17px Legible) -->
                  <rect :x="tk.x + 8" y="124" width="66" height="52" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                  <text :x="tk.x + 41" y="148" text-anchor="middle" fill="#F8FAFC" font-size="17" font-family="monospace" font-weight="700">
                    {{ tk.pct }}%
                  </text>
                  <text :x="tk.x + 41" y="167" text-anchor="middle" fill="#CBD5E1" font-size="13" font-family="monospace">
                    SP {{ tk.sp }}
                  </text>
                  <circle :cx="tk.x + 86" cy="218" r="4.5" fill="#16A34A" stroke="#1E293B" stroke-width="1" />
                </g>

                <!-- Interactive ISA Centrifugal Pump Bank (Click to Swap Duty/Standby) -->
                <g class="cursor-pointer" @click="swapDutyPump">
                  <title>Click to swap Duty / Standby Pump</title>
                  <!-- Pump P-01 -->
                  <polygon points="418,136 438,108 458,136" fill="#CBD5E1" stroke="#334155" stroke-width="1.8" />
                  <rect x="438" y="80" width="32" height="16" fill="#CBD5E1" stroke="#334155" stroke-width="1.8" />
                  <circle cx="438" cy="108" r="28" :fill="activeDutyPump === 'P-01' ? '#DCFCE7' : '#E2E8F0'" stroke="#334155" stroke-width="2" />
                  <polygon points="426,95 454,108 426,121" :fill="activeDutyPump === 'P-01' ? '#16A34A' : '#94A3B8'" stroke="#334155" stroke-width="1.4" />
                  <text x="438" y="60" text-anchor="middle" fill="#0F172A" font-size="13" font-family="monospace" font-weight="700">
                    P-01 · {{ activeDutyPump === 'P-01' ? 'RUN' : 'STBY' }}
                  </text>

                  <!-- Pump P-02 -->
                  <polygon points="418,252 438,224 458,252" fill="#CBD5E1" stroke="#334155" stroke-width="1.8" />
                  <rect x="438" y="196" width="32" height="16" fill="#CBD5E1" stroke="#334155" stroke-width="1.8" />
                  <circle cx="438" cy="224" r="28" :fill="activeDutyPump === 'P-02' ? '#DCFCE7' : '#E2E8F0'" stroke="#334155" stroke-width="2" />
                  <polygon points="426,211 454,224 426,237" :fill="activeDutyPump === 'P-02' ? '#16A34A' : '#94A3B8'" stroke="#334155" stroke-width="1.4" />
                  <text x="438" y="274" text-anchor="middle" fill="#0F172A" font-size="13" font-family="monospace" font-weight="700">
                    P-02 · {{ activeDutyPump === 'P-02' ? 'RUN' : 'STBY' }}
                  </text>
                </g>

                <!-- Enlarged ISA Field Instrument Faceplates -->
                <rect x="516" y="34" width="130" height="114" rx="3" fill="#E2E8F0" stroke="#334155" stroke-width="2" />
                <text x="581" y="56" text-anchor="middle" fill="#0F172A" font-size="13" font-family="monospace" font-weight="700">FT-201 FLOW</text>
                <rect x="524" y="66" width="114" height="72" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                <text x="581" y="99" text-anchor="middle" fill="#F8FAFC" font-size="20" font-family="monospace" font-weight="700">{{ utilityFlowLpm }}</text>
                <text x="581" y="124" text-anchor="middle" fill="#CBD5E1" font-size="13" font-family="monospace">L/m · SP 150</text>

                <rect x="516" y="176" width="130" height="116" rx="3" fill="#E2E8F0" stroke="#334155" stroke-width="2" />
                <circle cx="531" cy="193" r="4.5" fill="#16A34A" />
                <text x="588" y="198" text-anchor="middle" fill="#0F172A" font-size="13" font-family="monospace" font-weight="700">PT-204 HDR</text>
                <rect x="524" y="208" width="114" height="74" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                <text x="581" y="241" text-anchor="middle" fill="#F8FAFC" font-size="20" font-family="monospace" font-weight="700">{{ headerPressureBar }}</text>
                <text x="581" y="266" text-anchor="middle" fill="#CBD5E1" font-size="13" font-family="monospace">bar · SP 4.50</text>
              </svg>
            </div>

            <!-- HMI 03: Conveyor & Overhead Line HMI (Enlarged 660x330 ISA-101 Canvas) -->
            <div
              v-else
              class="flex-1 rounded-lg bg-[#E5E7EB] border border-slate-300 p-1.5 text-[#1E293B] shadow-inner flex items-center"
            >
              <svg
                viewBox="0 0 660 330"
                class="w-full h-auto block"
                role="img"
                aria-label="ISA-101 Overhead Conveyor and Line Plant HMI"
              >
                <rect x="0" y="0" width="660" height="330" rx="5" fill="#E5E7EB" />
                <rect x="4" y="4" width="652" height="322" rx="4" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1.5" />

                <!-- Enlarged Monorail Double-Line Stadium Track -->
                <rect x="64" y="82" width="532" height="166" rx="83" fill="none" stroke="#334155" stroke-width="14" />
                <rect x="64" y="82" width="532" height="166" rx="83" fill="none" stroke="#CBD5E1" stroke-width="9" />
                <rect
                  x="64"
                  y="82"
                  width="532"
                  height="166"
                  rx="83"
                  fill="none"
                  stroke="#2678C5"
                  stroke-width="2"
                  stroke-dasharray="10 8"
                  :stroke-dashoffset="pipeDashOffset"
                />

                <!-- Center ISA VFD Drive Motor Control Block -->
                <rect x="182" y="110" width="296" height="110" rx="3" fill="#E2E8F0" stroke="#334155" stroke-width="2" />
                <rect x="182" y="110" width="296" height="28" fill="#CBD5E1" stroke="#334155" stroke-width="1.6" />
                <text x="194" y="129" fill="#0F172A" font-size="14" font-family="monospace" font-weight="700">M-01 · MAIN VFD DRIVE</text>
                <circle cx="463" cy="124" r="5" fill="#16A34A" stroke="#1E293B" stroke-width="1.2" />

                <rect x="192" y="146" width="134" height="66" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                <text x="259" y="164" text-anchor="middle" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="600">VFD FREQ</text>
                <text x="259" y="186" text-anchor="middle" fill="#F8FAFC" font-size="17" font-family="monospace" font-weight="700">{{ vfdFreqHz }} Hz</text>
                <text x="259" y="204" text-anchor="middle" fill="#CBD5E1" font-size="13" font-family="monospace">SP: 50.0 Hz</text>

                <rect x="334" y="146" width="134" height="66" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.4" />
                <text x="401" y="164" text-anchor="middle" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="600">LINE SPEED</text>
                <text x="401" y="186" text-anchor="middle" fill="#F8FAFC" font-size="17" font-family="monospace" font-weight="700">{{ conveyorSpeedMs }} m/s</text>
                <text x="401" y="204" text-anchor="middle" fill="#CBD5E1" font-size="13" font-family="monospace">SP: 1.25 m/s</text>

                <!-- 4 Enlarged ISA Station Interlock Status Faceplates -->
                <g font-family="monospace" font-size="13" font-weight="700">
                  <rect x="74" y="16" width="206" height="34" rx="3" fill="#F8FAFC" stroke="#334155" stroke-width="1.8" />
                  <circle cx="94" cy="33" r="5" fill="#16A34A" />
                  <text x="108" y="38" fill="#0F172A">ST-01 LOAD · RDY</text>

                  <rect x="380" y="16" width="210" height="34" rx="3" fill="#F8FAFC" stroke="#334155" stroke-width="1.8" />
                  <circle cx="400" cy="33" r="5" fill="#16A34A" />
                  <text x="414" y="38" fill="#0F172A">ST-02 SPRAY · RUN</text>

                  <rect x="380" y="280" width="210" height="34" rx="3" fill="#FEF3C7" stroke="#D97706" stroke-width="1.8" />
                  <circle cx="400" cy="297" r="5" fill="#D97706" />
                  <text x="414" y="302" fill="#92400E">ST-03 CURE · WARN</text>

                  <rect x="74" y="280" width="206" height="34" rx="3" fill="#F8FAFC" stroke="#334155" stroke-width="1.8" />
                  <circle cx="94" cy="297" r="5" fill="#16A34A" />
                  <text x="108" y="302" fill="#0F172A">ST-04 UNLD · RDY</text>
                </g>

                <!-- Enlarged Gliding Carrier Badges -->
                <g v-for="c in conveyorCarriers" :key="c.id" :transform="`translate(${c.x.toFixed(1)}, ${c.y.toFixed(1)})`">
                  <rect x="-32" y="-14" width="64" height="28" rx="3" fill="#0F172A" stroke="#334155" stroke-width="1.8" />
                  <text x="0" y="5" text-anchor="middle" fill="#F8FAFC" font-size="13" font-family="monospace" font-weight="700">{{ c.id }}</text>
                </g>
              </svg>
            </div>
          </div>

          <!-- 3. EMS: Energy Management Dashboard (Full-Height Balanced Executive View) -->
          <div v-else-if="activePanel === 'ems'" class="flex-1 min-h-0 flex flex-col justify-between gap-2.5">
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

            <div class="flex-1 min-h-0 rounded-xl bg-white border border-slate-200 p-3 shadow-2xs flex flex-col justify-between">
              <div class="flex items-center justify-between text-[11px] font-semibold text-[#0F172A] mb-1">
                <span>Real-Time kW Load Curve (15-Min Demand Window)</span>
                <span class="text-emerald-700">Peak Limit: 180 kW</span>
              </div>
              <svg viewBox="0 0 440 88" class="w-full flex-1 min-h-[76px] max-h-[120px] block">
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
              <div class="mt-2 grid grid-cols-3 gap-2 text-[10px] text-[#475569] tabular-nums">
                <div class="rounded-md bg-slate-50 border border-slate-100 px-2 py-1 flex justify-between">
                  <span>Booth A1</span><strong class="text-[#0F172A]">54 kW</strong>
                </div>
                <div class="rounded-md bg-slate-50 border border-slate-100 px-2 py-1 flex justify-between">
                  <span>Oven Z2</span><strong class="text-[#0F172A]">62 kW</strong>
                </div>
                <div class="rounded-md bg-slate-50 border border-slate-100 px-2 py-1 flex justify-between">
                  <span>Utilities</span><strong class="text-[#0F172A]">26 kW</strong>
                </div>
              </div>
            </div>

            <!-- Specific Energy & Peak Demand Summary Strip -->
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[10px] tabular-nums">
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Spec. Energy</span>
                <strong class="text-[#0F766E]">14.8 kWh/u</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Comp. Air</span>
                <strong class="text-[#0F172A]">18.2 kW</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Headroom</span>
                <strong class="text-emerald-700">21.0%</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">CO₂ Saved</span>
                <strong class="text-[#2678C5]">142 kg</strong>
              </div>
            </div>
          </div>

          <!-- 4. PMS: Production Management System (Full-Height Hourly Chart + Line Status + Shift Bar + 4 OEE KPIs) -->
          <div v-else-if="activePanel === 'pms'" class="flex-1 min-h-0 flex flex-col justify-between gap-2.5">
            <!-- Upper Executive Plant Row: (a) Hourly Output vs Target (06:00-14:00) + (b) Line & Shift Status Summary -->
            <div class="grid grid-cols-1 lg:grid-cols-12 gap-2.5">
              <!-- (a) Hourly Production Output vs Target Bar Chart -->
              <div class="lg:col-span-7 rounded-xl bg-white border border-slate-200 p-2.5 shadow-2xs flex flex-col justify-between">
                <div class="flex items-center justify-between gap-2 mb-1.5">
                  <span class="text-[11px] font-semibold text-[#0F172A]">
                    Hourly Output vs. Target (06:00–14:00)
                  </span>
                  <span class="text-[10px] font-semibold text-[#2678C5] tabular-nums">Target 60 u/hr</span>
                </div>

                <div class="relative h-[86px] flex items-end justify-between gap-1.5 pt-2 pb-0.5 px-1">
                  <!-- Target 60 u/hr Dashed Guideline (~91% of 66 max) -->
                  <div
                    class="pointer-events-none absolute inset-x-0 border-t border-dashed border-amber-500/80 z-10"
                    style="bottom: 90%"
                    aria-hidden="true"
                  />
                  <div
                    v-for="bar in pmsHourlyBars"
                    :key="bar.hour"
                    class="flex-1 h-full flex flex-col items-center justify-end gap-0.5"
                  >
                    <span class="text-[9px] font-bold tabular-nums text-[#334155]">{{ bar.actual }}</span>
                    <div class="w-full flex-1 flex items-end">
                      <div
                        class="w-full rounded-t-md transition-all duration-300"
                        :class="
                          bar.active
                            ? 'bg-gradient-to-t from-[#2678C5] to-[#38BDF8] ring-1 ring-[#38BDF8]/60'
                            : bar.actual >= bar.target
                              ? 'bg-[#2678C5]'
                              : 'bg-amber-500/85'
                        "
                        :style="{ height: `${bar.heightPct}%` }"
                      />
                    </div>
                    <span class="text-[9px] font-mono text-[#64748B]">{{ bar.hour }}</span>
                  </div>
                </div>
              </div>

              <!-- (b) Line & Shift Status Summary Card -->
              <div class="lg:col-span-5 rounded-xl bg-white border border-slate-200 p-2.5 shadow-2xs flex flex-col justify-between gap-1.5">
                <div class="flex items-center justify-between">
                  <span class="text-[11px] font-semibold text-[#0F172A]">Line &amp; Shift Status</span>
                  <span class="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[9px] font-bold uppercase text-emerald-700">
                    <span class="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                    Running
                  </span>
                </div>
                <div class="grid grid-cols-2 gap-1.5 text-[10px]">
                  <div class="rounded-lg bg-[#F8FAFC] border border-slate-200/80 px-2 py-1.5">
                    <span class="block text-[9px] uppercase font-semibold text-[#64748B]">Active Line</span>
                    <strong class="block text-[11px] font-bold text-[#0F172A] truncate">Paint Line 01</strong>
                  </div>
                  <div class="rounded-lg bg-[#F8FAFC] border border-slate-200/80 px-2 py-1.5">
                    <span class="block text-[9px] uppercase font-semibold text-[#64748B]">Batch / Model</span>
                    <strong class="block text-[11px] font-bold text-[#2678C5] truncate">SUV-B2 Pearl</strong>
                  </div>
                  <div class="rounded-lg bg-[#F8FAFC] border border-slate-200/80 px-2 py-1.5">
                    <span class="block text-[9px] uppercase font-semibold text-[#64748B]">Downtime</span>
                    <strong class="block text-[11px] font-bold text-amber-700 tabular-nums">4m Planned</strong>
                  </div>
                  <div class="rounded-lg bg-[#F8FAFC] border border-slate-200/80 px-2 py-1.5">
                    <span class="block text-[9px] uppercase font-semibold text-[#64748B]">Scrap Rate</span>
                    <strong class="block text-[11px] font-bold text-emerald-700 tabular-nums">0.9%</strong>
                  </div>
                </div>
              </div>
            </div>

            <!-- Shift A Target vs. Actual Progress Bar -->
            <div class="rounded-xl bg-white border border-slate-200 p-2.5 sm:p-3 shadow-2xs">
              <div class="flex items-center justify-between text-xs font-semibold text-[#0F172A]">
                <span>Shift A · Target vs. Actual Output</span>
                <span class="text-[#2678C5] tabular-nums">{{ pmsActual }} / {{ pmsTarget }} Units ({{ pmsProgressPct }}%)</span>
              </div>
              <div class="mt-2 h-2.5 rounded-full bg-slate-100 border border-slate-200 overflow-hidden">
                <div
                  class="h-full rounded-full bg-gradient-to-r from-[#2678C5] to-[#0EA5E9] transition-all duration-300"
                  :style="{ width: `${pmsProgressPct}%` }"
                />
              </div>
              <div class="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#475569] tabular-nums">
                <span>Cycle Takt: <strong class="text-[#0F172A]">40.0s</strong></span>
                <span>Avg Cycle: <strong class="text-emerald-700">39.4s</strong></span>
                <span>First-Pass Yield: <strong class="text-[#2678C5]">99.1%</strong></span>
              </div>
            </div>

            <!-- 4 OEE KPI Breakdown Cards -->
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

          <!-- 5. ALERTING / ALARMS: Active Alarm List + SLA Summary + Automated Rule Flow -->
          <div v-else-if="activePanel === 'alerting'" class="flex-1 min-h-0 flex flex-col justify-between gap-2.5">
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

            <!-- Compact Alert SLA & Rule Summary Row -->
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[10px] tabular-nums">
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Active Rules</span>
                <strong class="text-[#0F172A]">28</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Avg MTTR</span>
                <strong class="text-[#2678C5]">6.2 min</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Unacked</span>
                <strong :class="unackedAlarmCount > 0 ? 'text-amber-600' : 'text-emerald-700'">{{ unackedAlarmCount }}</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Retention</span>
                <strong class="text-emerald-700">365d Local</strong>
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

          <!-- 6. PLC CONFIGS / + ADD PLC: Live PLC Connection, Bus Health & Telemetry Feed -->
          <div v-else-if="activePanel === 'plc-configs'" class="flex-1 min-h-0 flex flex-col justify-between gap-2.5">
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

            <!-- Bus Health & Gateway Summary Strip -->
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[10px] tabular-nums">
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Active Tags</span>
                <strong class="text-[#0F172A]">{{ totalPlcTags }}</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Avg Scan</span>
                <strong class="text-[#2678C5]">15 ms</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Packet Loss</span>
                <strong class="text-emerald-700">0.00%</strong>
              </div>
              <div class="rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 flex items-center justify-between">
                <span class="text-[#64748B]">Gateway</span>
                <strong class="text-[#0F172A]">Plant LAN</strong>
              </div>
            </div>

            <!-- Live Scrolling Timestamped Telemetry Table -->
            <div class="flex-1 min-h-0 rounded-xl bg-white border border-slate-200 overflow-hidden shadow-2xs flex flex-col">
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

          <!-- 7. SCADA DESIGNER (Edit Mode): Enlarged Draggable HMI Canvas -->
          <div v-else class="flex-1 flex flex-col gap-2">
            <!-- Clean HMI Toolbar: Run Mode | Edit Mode Toggle + Reset Layout -->
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div
                class="inline-flex items-center gap-0.5 rounded-lg bg-slate-200/95 border border-slate-300 p-0.5 shrink-0"
                role="tablist"
                aria-label="HMI display mode"
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected="false"
                  class="px-2.5 py-1 rounded-md text-[11px] font-semibold text-[#334155] hover:text-[#0F172A] transition-colors"
                  @click="selectPanel('scada-screens')"
                >
                  Run Mode
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected="true"
                  class="px-2.5 py-1 rounded-md text-[11px] font-bold bg-[#0B1F3A] text-white shadow-2xs transition-colors"
                  @click="selectPanel('designer')"
                >
                  Edit Mode
                </button>
              </div>

              <button
                type="button"
                class="px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-[11px] font-semibold text-[#0F172A] hover:border-[#2678C5] hover:text-[#2678C5] transition-colors"
                @click="resetDesignerLayout"
              >
                Reset Layout
              </button>
            </div>

            <div
              ref="designerCanvasRef"
              class="relative w-full flex-1 min-h-[210px] lg:min-h-[300px] rounded-xl bg-white border-2 border-dashed border-[#94A3B8]/60 overflow-hidden touch-pan-y"
              style="
                background-image:
                  linear-gradient(to right, rgba(38, 120, 197, 0.08) 1px, transparent 1px),
                  linear-gradient(to bottom, rgba(38, 120, 197, 0.08) 1px, transparent 1px);
                background-size: 20px 20px;
              "
            >
              <div
                v-for="w in designerWidgets"
                :key="w.id"
                class="absolute -translate-x-1/2 -translate-y-1/2 w-[144px] sm:w-[174px] rounded-xl bg-white border-2 p-2 sm:p-2.5 shadow-md cursor-grab active:cursor-grabbing transition-shadow touch-none select-none"
                :style="{
                  left: `${w.x}%`,
                  top: `${w.y}%`,
                  borderColor: draggingWidgetId === w.id ? w.accent : '#CBD5E1',
                  zIndex: draggingWidgetId === w.id ? 20 : 10,
                }"
                @pointerdown="startWidgetDrag(w.id, $event)"
                @pointermove="moveWidgetDrag"
                @pointerup="endWidgetDrag"
                @pointercancel="endWidgetDrag"
              >
                <div class="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider">
                  <span class="truncate" :style="{ color: w.accent }">{{ w.plc }}</span>
                  <span class="text-slate-400">⋮⋮</span>
                </div>
                <p class="mt-0.5 text-xs font-semibold text-[#0F172A] truncate">{{ w.label }}</p>
                <div class="mt-1.5 flex items-baseline justify-between">
                  <span class="font-display text-base font-bold tabular-nums" :style="{ color: w.accent }">
                    {{ designerLiveValue(w.id) }} {{ w.unit }}
                  </span>
                  <span class="text-[10px] font-mono text-[#64748B]">{{ w.tag.split('.')[1] }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
