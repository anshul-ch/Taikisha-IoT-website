"""Authoritative server-side catalog for Taikisha India IoT platforms, R&D, architecture, and office info."""

from __future__ import annotations

from typing import Any

CATALOG_DATA: dict[str, Any] = {
    "version": "2026.1",
    "company": {
        "legalName": "Taikisha Engineering India Pvt. Ltd.",
        "department": "IoT Department",
        "contactEmail": "contact@taikishaindia.com",
        "location": "Gurugram HQ (NCR), India",
        "offices": [
            {
                "id": "gurugram",
                "label": "Gurugram HQ",
                "region": "National Capital Region (NCR)",
                "role": "Corporate Headquarters & Core IoT Engineering Center, National Capital Region (NCR), India",
            }
        ],
    },
    "hero": {
        "eyebrow": "TAIKISHA INDIA · IOT DEPARTMENT",
        "headlinePrimary": "Where Industrial Engineering",
        "headlineAccent": "Meets Intelligence.",
        "subheadline": "In-house IoT platforms & applied R&D by Taikisha India.",
    },
    "interestAreas": [
        "i-TIPS",
        "i-Vision",
        "i-Assist",
        "XR",
        "i-Motion",
        "General Inquiry",
    ],
    "products": [
        {
            "id": "i-tips",
            "index": "01",
            "category": "Products",
            "name": "i-TIPS",
            "shortTitle": "Integrated Plant Suite",
            "tagline": "Industrial SCADA & OEE Intelligence",
            "fullTitle": "i-TIPS — Integrated Plant Suite",
            "interestArea": "i-TIPS",
            "accent": "#2678C5",
            "accentSoft": "#EBF4FC",
            "icon": "activity",
            "routePath": "/products/i-tips",
            "eyebrow": "01 · INDUSTRIAL SCADA",
            "stageSentence": "Unified plant-floor SCADA for real-time production visibility, OEE analytics, and equipment health.",
            "chips": ["OPC-UA", "OEE", "Real-Time"],
            "summary": "Unified industrial SCADA uniting real-time production and runtime tracking, shift OEE analytics, and proactive equipment health monitoring across the plant floor.",
            "highlights": [
                "Unified SCADA view with live production and runtime tracking across multi-vendor PLCs",
                "Deterministic OEE analytics comparing availability, performance, and quality by shift",
                "Proactive equipment health monitoring to detect thermal, load, and cycle drift early",
            ],
            "highlightItems": [
                {
                    "icon": "activity",
                    "text": "Unified SCADA view with live production and runtime tracking across multi-vendor PLCs",
                },
                {
                    "icon": "gauge",
                    "text": "Deterministic OEE analytics comparing availability, performance, and quality by shift",
                },
                {
                    "icon": "shield-check",
                    "text": "Proactive equipment health monitoring to detect thermal, load, and cycle drift early",
                },
            ],
            "exploreLabel": "Explore i-TIPS Architecture",
            "phase2Overview": "i-TIPS unifies multi-vendor PLCs, energy meters, conveyors, and process controllers into an operator-clear SCADA suite deployed entirely inside the plant network.",
            "architecturePoints": [
                {
                    "title": "Protocol-Native Edge Collectors",
                    "detail": "High-frequency ingestion across OPC-UA, Modbus TCP, MQTT, and vendor-specific PLC gateways.",
                },
                {
                    "title": "Live OEE & Runtime Engine",
                    "detail": "Deterministic shift calculation, micro-stop classification, and bottleneck attribution per station.",
                },
                {
                    "title": "Equipment Health Monitoring",
                    "detail": "Baseline drift monitoring for motors, curing ovens, air-handling units, and robotic paint booths.",
                },
            ],
            "deploymentProfile": [
                {"label": "Hosting Model", "value": "100% On-Premise / Plant LAN"},
                {
                    "label": "Integration Mode",
                    "value": "Standalone or Native Bridge to i-Assist & XR",
                },
                {
                    "label": "Target Environments",
                    "value": "Automotive Paint Shops, General Manufacturing, HVAC Plants",
                },
            ],
        },
        {
            "id": "i-vision",
            "index": "02",
            "category": "Products",
            "name": "i-Vision",
            "shortTitle": "Industrial Vision",
            "tagline": "No-Code Visual AI & AI Studio",
            "fullTitle": "i-Vision — Industrial Vision",
            "interestArea": "i-Vision",
            "accent": "#4F46E5",
            "accentSoft": "#EEF2FF",
            "icon": "scan-eye",
            "routePath": "/products/i-vision",
            "eyebrow": "02 · VISUAL AI STUDIO",
            "stageSentence": "No-code visual AI studio to build, train, and monitor multi-camera inspection workflows.",
            "chips": ["Drag & Drop", "Multi-Cam", "Alerts"],
            "summary": "No-code industrial computer vision combining a drag-and-drop workflow builder, live multi-camera monitoring, automated alerts, and an in-house AI Studio for dataset annotation, model training, and evaluation.",
            "highlights": [
                "Drag-and-drop vision workflow builder linking cameras, inference nodes, and PLC outputs",
                "Live multi-camera monitoring with instant automated quality and safety-zone alerts",
                "Built-in AI Studio for on-premise dataset annotation, model training, and evaluation",
            ],
            "highlightItems": [
                {
                    "icon": "workflow",
                    "text": "Drag-and-drop vision workflow builder linking cameras, inference nodes, and PLC outputs",
                },
                {
                    "icon": "bell-ring",
                    "text": "Live multi-camera monitoring with instant automated quality and safety-zone alerts",
                },
                {
                    "icon": "sparkles",
                    "text": "Built-in AI Studio for on-premise dataset annotation, model training, and evaluation",
                },
            ],
            "exploreLabel": "Explore i-Vision Studio",
            "phase2Overview": "i-Vision replaces fragile hand-coded inspection scripts with a governed, no-code industrial computer-vision suite engineered to run on local factory GPU servers.",
            "architecturePoints": [
                {
                    "title": "Drag-and-Drop Workflow Canvas",
                    "detail": "Compose camera ingestion, ROI cropping, multi-model inference, and PLC relay actions without writing code.",
                },
                {
                    "title": "In-House AI Studio",
                    "detail": "End-to-end dataset annotation, versioned model training, and precision/recall evaluation on local GPUs.",
                },
                {
                    "title": "Live Multi-Camera Alerts",
                    "detail": "Low-latency on-premise execution synchronized with line triggers, conveyors, and safety interlocks.",
                },
            ],
            "deploymentProfile": [
                {
                    "label": "Camera Support",
                    "value": "Standard IP (RTSP), GigE Vision, Industrial USB3",
                },
                {
                    "label": "Training Pipeline",
                    "value": "On-Premise AI Studio (Zero Cloud Image Upload)",
                },
                {
                    "label": "Primary Use Cases",
                    "value": "Surface Defects, Part Presence, PPE & Zone Safety",
                },
            ],
        },
        {
            "id": "i-assist",
            "index": "03",
            "category": "Products",
            "name": "i-Assist",
            "shortTitle": "Industrial Assist",
            "tagline": "100% On-Premise Multilingual AI",
            "fullTitle": "i-Assist — Industrial Assist",
            "interestArea": "i-Assist",
            "accent": "#0D9488",
            "accentSoft": "#F0FDFA",
            "icon": "mic",
            "routePath": "/products/i-assist",
            "eyebrow": "03 · ON-PREMISE AI",
            "stageSentence": "100% air-gapped multilingual voice and chat AI—standalone or integrated with your plant systems.",
            "chips": ["English", "Hindi", "Japanese"],
            "summary": "Local, air-gapped voice and chat industrial assistant supporting English, Hindi, and Japanese—deployable standalone for SOP knowledge or natively integrated with i-TIPS and i-Vision.",
            "highlights": [
                "100% on-premise air-gapped inference keeping SOPs and plant telemetry strictly internal",
                "Multilingual voice and chat assistant fluent in English, Hindi (हिन्दी), and Japanese (日本語)",
                "Deployable standalone on day one or natively connected to live i-TIPS & i-Vision context",
            ],
            "highlightItems": [
                {
                    "icon": "lock",
                    "text": "100% on-premise air-gapped inference keeping SOPs and plant telemetry strictly internal",
                },
                {
                    "icon": "languages",
                    "text": "Multilingual voice and chat assistant fluent in English, Hindi (हिन्दी), and Japanese (日本語)",
                },
                {
                    "icon": "link",
                    "text": "Deployable standalone on day one or natively connected to live i-TIPS & i-Vision context",
                },
            ],
            "exploreLabel": "Explore i-Assist Core",
            "phase2Overview": "i-Assist helps operators, maintenance engineers, and plant managers resolve faults faster in their preferred language while keeping all industrial data inside the factory network.",
            "architecturePoints": [
                {
                    "title": "Air-Gapped On-Premise Core",
                    "detail": "Local LLM, speech-to-text, and retrieval pipelines deployed inside your factory DMZ with RBAC.",
                },
                {
                    "title": "Multilingual Voice & Chat",
                    "detail": "Seamless technical troubleshooting across English, Hindi, and Japanese shop-floor teams.",
                },
                {
                    "title": "Standalone or Native Integration",
                    "detail": "Queries manuals standalone or pulls live alarm history from i-TIPS and defect events from i-Vision.",
                },
            ],
            "deploymentProfile": [
                {"label": "Data Residency", "value": "100% On-Premise · Air-Gap Ready"},
                {"label": "Languages", "value": "English · हिन्दी (Hindi) · 日本語 (Japanese)"},
                {
                    "label": "Interface Modes",
                    "value": "Web Console, Shop-Floor Tablet, Hands-Free Voice",
                },
            ],
        },
    ],
    "research": [
        {
            "id": "xr",
            "index": "01",
            "category": "Our Research",
            "name": "XR",
            "shortTitle": "Extended Reality",
            "tagline": "Spatial Digital Twins & Operator Training",
            "fullTitle": "XR — Extended Reality",
            "interestArea": "XR",
            "accent": "#0284C7",
            "accentSoft": "#E0F2FE",
            "icon": "box-3d",
            "routePath": "/research/xr",
            "eyebrow": "OUR RESEARCH · 01 / 02",
            "summary": "Spatial engineering research bringing interactive 3D plant walkthroughs, guided equipment maintenance, and safe operator training to industrial floors.",
            "highlights": [
                "Full-scale interactive 3D plant walkthroughs for design sign-off and remote inspection",
                "Step-by-step guided maintenance overlays highlighting serviceable assemblies and LOTO points",
                "Safe virtual operator training inside automated paint booths before physical startup",
            ],
            "highlightItems": [
                {
                    "icon": "box-3d",
                    "text": "Full-scale interactive 3D plant walkthroughs for design sign-off and remote inspection",
                },
                {
                    "icon": "wrench",
                    "text": "Step-by-step guided maintenance overlays highlighting serviceable assemblies and LOTO points",
                },
                {
                    "icon": "hard-hat",
                    "text": "Safe virtual operator training inside automated paint booths before physical startup",
                },
            ],
            "exploreLabel": "Explore XR Research",
            "phase2Overview": "Our Extended Reality research lab bridges CAD plant layouts, real-time WebGL visualization, and headset-ready spatial workflows to shorten commissioning cycles and elevate operator safety.",
            "architecturePoints": [
                {
                    "title": "CAD-to-WebGL Optimization",
                    "detail": "Draco-compressed industrial glTF pipelines running smoothly from tablets to 75\" exhibition LEDs.",
                },
                {
                    "title": "Guided Maintenance Hotspots",
                    "detail": "Interactive inspection anchors tied directly to maintenance checklists and lockout-tagout procedures.",
                },
                {
                    "title": "Zero-Risk Operator Training",
                    "detail": "Interactive walkthrough rehearsal for high-voltage paint shops and automated gantries prior to startup.",
                },
            ],
            "deploymentProfile": [
                {"label": "Runtime Target", "value": "Browser WebGL, Standalone VR Headsets, Exhibition Displays"},
                {"label": "CAD Pipeline", "value": "glTF 2.0 + Draco Geometry Compression"},
                {"label": "Integration", "value": "Optional Live i-TIPS Telemetry Overlay"},
            ],
        },
        {
            "id": "i-motion",
            "index": "02",
            "category": "Our Research",
            "name": "i-Motion",
            "shortTitle": "Autonomous Motion & Robotics",
            "tagline": "Active Prototype · Vision-Guided Conveyor Robotics & Edge Control",
            "fullTitle": "i-Motion — Autonomous Motion & Robotics",
            "interestArea": "i-Motion",
            "accent": "#0284C7",
            "accentSoft": "#E0F2FE",
            "icon": "bot",
            "routePath": "/research/i-motion",
            "eyebrow": "OUR RESEARCH · 02 / 02",
            "stageSentence": "Vision-guided robotic arms for moving factory conveyors, backed by deterministic Raspberry Pi motion control.",
            "chips": ["Conveyor Robotics", "i-Vision Pose Sync", "Inverted Pendulum"],
            "summary": "Applied robotics and real-time edge control research spanning vision-guided robotic arms on moving production conveyors and a self-balancing inverted pendulum rig on Raspberry Pi.",
            "highlights": [
                "Vision-guided robotic arm performing synchronized closed-loop pick-and-place on moving conveyors",
                "Real-time i-Vision 6-DoF pose estimation fused with conveyor encoder tracking",
                "Self-balancing inverted pendulum on Raspberry Pi validating Python PID & state-space control loops",
            ],
            "highlightItems": [
                {
                    "icon": "conveyor",
                    "text": "Vision-guided robotic arm performing synchronized closed-loop pick-and-place on moving conveyors",
                },
                {
                    "icon": "cpu",
                    "text": "Real-time i-Vision 6-DoF pose estimation fused with conveyor encoder tracking",
                },
                {
                    "icon": "scale",
                    "text": "Self-balancing inverted pendulum on Raspberry Pi validating Python PID & state-space control loops",
                },
            ],
            "exploreLabel": "Explore i-Motion Roadmap",
            "phase2Overview": "i-Motion delivers Taikisha India's in-house applied robotics R&D, pairing vision-guided robotic manipulation on moving factory conveyors with a deterministic Raspberry Pi self-balancing inverted pendulum control rig.",
            "architecturePoints": [
                {
                    "title": "01 · Vision-Guided Conveyor Robotics",
                    "detail": "Fusing i-Vision camera pose estimation with conveyor line encoders for ±0.4 mm synchronized robotic grasping.",
                },
                {
                    "title": "02 · Self-Balancing Inverted Pendulum",
                    "detail": "High-frequency Python PID & LQR stabilization running locally on Raspberry Pi with IMU and encoder feedback.",
                },
                {
                    "title": "Deterministic Safety Interlocks",
                    "detail": "Hardware watchdogs, torque limits, and bounded trajectory verification prior to live line commissioning.",
                },
            ],
            "deploymentProfile": [
                {"label": "Primary Prototype", "value": "Vision-Guided Robotic Arm & Moving Conveyor"},
                {"label": "Control Validation", "value": "Self-Balancing Inverted Pendulum (Raspberry Pi + Python)"},
                {"label": "Core Stack", "value": "i-Vision Pose Link · Python Control Loops · PLC Sync"},
            ],
        },
    ],
    "architecture": {
        "busName": "Air-Gapped On-Premise Integration Bus",
        "protocols": ["OPC-UA", "Modbus TCP", "RTSP / GigE", "Local REST / gRPC"],
        "modules": [
            {
                "id": "i-tips",
                "index": "01",
                "name": "i-TIPS",
                "subtitle": "Industrial SCADA & OEE",
                "icon": "activity",
                "accent": "#2678C5",
                "accentSoft": "#EBF4FC",
                "accentText": "#1D5FA0",
                "hardwareIds": ["plc"],
                "standaloneNote": "Operates independently as a self-contained SCADA pillar for live OEE analytics, shift runtime, and equipment health.",
                "integratedNote": "Streams live PLC telemetry & alarms across the concentric On-Premise Bus to i-Assist and XR.",
            },
            {
                "id": "i-vision",
                "index": "02",
                "name": "i-Vision",
                "subtitle": "No-Code Visual AI",
                "icon": "scan-eye",
                "accent": "#4F46E5",
                "accentSoft": "#EEF2FF",
                "accentText": "#4338CA",
                "hardwareIds": ["camera"],
                "standaloneNote": "Runs local multi-camera inspection, automated alerts, and AI Studio training independently on an edge GPU server.",
                "integratedNote": "Publishes real-time QA events to i-Assist and streams live pose guidance to i-Motion over the local bus.",
            },
            {
                "id": "i-assist",
                "index": "03",
                "name": "i-Assist",
                "subtitle": "On-Premise Multilingual AI",
                "icon": "mic",
                "accent": "#0D9488",
                "accentSoft": "#F0FDFA",
                "accentText": "#0F766E",
                "hardwareIds": ["plc", "camera"],
                "standaloneNote": "Runs air-gapped on plant SOPs & manuals via voice and chat in English, Hindi, and Japanese with zero cross-module dependency.",
                "integratedNote": "Correlates live i-TIPS alarms and i-Vision QA alerts over the bus for instant shop-floor root-cause guidance.",
            },
            {
                "id": "xr",
                "index": "04",
                "name": "XR",
                "subtitle": "Spatial Digital Twin",
                "icon": "box-3d",
                "accent": "#0284C7",
                "accentSoft": "#E0F2FE",
                "accentText": "#0369A1",
                "hardwareIds": ["robotics", "plc"],
                "standaloneNote": "Delivers standalone 1:1 CAD plant walkthroughs, LOTO checklists, and operator training on local workstations.",
                "integratedNote": "Overlays live i-TIPS station states and active fault telemetry onto 3D plant twins over the local bus.",
            },
            {
                "id": "i-motion",
                "index": "05",
                "name": "i-Motion",
                "subtitle": "Autonomous Robotics",
                "icon": "bot",
                "accent": "#0284C7",
                "accentSoft": "#E0F2FE",
                "accentText": "#0369A1",
                "hardwareIds": ["robotics", "camera"],
                "standaloneNote": "Validates deterministic Python PID & state-space motion control independently on Raspberry Pi embedded rigs.",
                "integratedNote": "Fuses i-Vision pose streams and conveyor encoders across the bus for closed-loop robotic pick-and-place.",
            },
        ],
        "hardware": [
            {
                "id": "plc",
                "index": "HW 01",
                "icon": "server",
                "label": "PLCs & Paint Shops",
                "protocols": "OPC-UA · Modbus TCP",
            },
            {
                "id": "camera",
                "index": "HW 02",
                "icon": "camera",
                "label": "Cameras & Edge GPUs",
                "protocols": "RTSP / GigE · Inference",
            },
            {
                "id": "robotics",
                "index": "HW 03",
                "icon": "bot",
                "label": "Robotics & CAD Twins",
                "protocols": "Local REST / gRPC · glTF",
            },
        ],
    },
}


def get_authoritative_catalog() -> dict[str, Any]:
    """Return authoritative read-only catalog payload served by GET /api/content."""
    return CATALOG_DATA
