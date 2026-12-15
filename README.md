# Taikisha India — IoT Department Official Website

Official flagship web platform for **Taikisha Engineering India Pvt. Ltd. — IoT Department**, engineered for executive demonstrations across mobile phones, tablets, laptops, 1080p TVs, and 55"–75" LED event displays.

- **Repository:** `https://github.com/anshul-ch/Taikisha-IoT-website.git`
- **Frontend:** Vue 3 · Vite · TypeScript · Tailwind CSS v3.4 · Three.js (local Draco WASM) · GSAP ScrollTrigger + Lenis · 100% self-hosted fonts (`@fontsource/plus-jakarta-sans` & `@fontsource/inter`)
- **Backend:** FastAPI · Pydantic v2 · Async SMTP (`aiosmtplib`) · Structured JSON logging · IP sliding-window rate limiter · Proxy-aware security middleware

---

## Repository Structure

```text
IOT-website/
├── .env.example                 # Documented environment template (zero secrets)
├── docker-compose.yml           # 2-service production stack: web (Caddy + SPA) & backend
├── .github/workflows/
│   ├── ci.yml                   # Frontend type-check/build + backend ruff/pytest
│   └── deploy-pages.yml         # Optional GitHub Pages preview (/Taikisha-IoT-website/)
├── deploy/
│   ├── Caddyfile                # Auto HTTPS, strict CSP & security headers, /api proxy
│   ├── frontend.Dockerfile      # 2-stage Node 20 -> Caddy 2 with baked SPA
│   └── backend.Dockerfile       # Multi-stage Python 3.11-slim, non-root appuser
├── backend/                     # FastAPI API, async SMTP service, structured logs, pytest
└── frontend/                    # Vue 3 SPA, Three.js scenes, local Draco & font assets
```

---

## Stage 1 — Local Development (Windows / macOS / Linux, No Docker Required)

### 1. Configure Environment
```bash
cp .env.example .env
```
`EMAIL_DRY_RUN=true` is enabled by default so contact form submissions validate, generate a `reference_id` (e.g. `TKS-2026-8F4A`), and log structured JSON events without requiring SMTP credentials.

### 2. Start Backend (Internal Loopback `127.0.0.1:8001` behind Caddy `https://localhost:8000`)
```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001 --proxy-headers --forwarded-allow-ips="127.0.0.1"
```

Run backend checks:
```bash
cd backend
ruff check app tests
pytest -v
```

### 3. Start Frontend (Internal Loopback `127.0.0.1:5181` behind Caddy `https://localhost:5180`)
```bash
cd frontend
npm install          # Automatically runs scripts/copy-draco.mjs -> public/draco/
npm run dev
```

### 4. Generate Local Root CA (Once) & Start Caddy HTTPS Reverse Proxy
```bash
python deploy/scripts/generate_local_ca.py
caddy run --config deploy/Caddyfile.local
```
`generate_local_ca.py` creates a 10-year Local Root CA and an 825-day server certificate in `.certs/` (gitignored). Caddy enforces the exact same security headers (`HSTS`, `CSP`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`) as cloud production (`deploy/Caddyfile`), and exposes:
- **`https://localhost:5180/cert-setup`** (and **`https://localhost:5180/cert`**) → Download `taikisha-local-ca.crt` to import into Chrome/Edge/Firefox Trusted Root Authorities (without it, HSTS blocks HTTPS; once imported, HTTPS works cleanly)
- **`https://localhost:5180`** (and **`https://localhost`**) → Frontend SPA + `/api/*` proxy
- **`https://localhost:8000`** → Direct HTTPS Backend API

Verify frontend build:
```bash
cd frontend
npm run type-check
npm run build
```

---

## Stage 2 — GitHub Hosting, CI & Static Pages Preview

1. Initialize and connect your local repository to `https://github.com/anshul-ch/Taikisha-IoT-website.git`:
   ```bash
   git init
   git branch -M main
   git remote add origin https://github.com/anshul-ch/Taikisha-IoT-website.git
   git add .
   git commit -m "Initial scaffold for Taikisha India IoT website"
   git push -u origin main
   ```
2. **CI (`ci.yml`):** Automatically runs `npm ci`, `npm run type-check`, `npm run build`, `ruff check`, and `pytest -v` on every push and pull request.
3. **GitHub Pages Preview (`deploy-pages.yml`):**
   - In GitHub Repository **Settings → Pages**, set **Source** to **GitHub Actions**.
   - Run **Actions → Deploy GitHub Pages Preview → Run workflow** (or push to `main`).
   - Builds automatically with `VITE_BASE_PATH=/Taikisha-IoT-website/` and `VITE_ROUTER_MODE=hash`.
   - When no live backend URL is configured (`VITE_API_BASE_URL` unset), the Connect form detects static hosting gracefully and offers a pre-filled `mailto:` executive fallback.
   - To connect GitHub Pages to a cloud-hosted backend, set repository variable `VITE_API_BASE_URL` (e.g., `https://api.iot.taikishaindia.com`) and include `https://anshul-ch.github.io` in backend `CORS_ORIGINS`.

---

## Stage 3 — Cloud Production Deployment

### Option A: 2-Service Docker Compose with Automatic Let's Encrypt HTTPS
1. Point your DNS `A`/`AAAA` record (e.g. `iot.taikishaindia.com`) to your server's public IP with ports `80` and `443` open.
2. Create `.env` from `.env.example` and configure:
   ```dotenv
   APP_ENV=production
   SITE_DOMAIN=iot.taikishaindia.com
   CORS_ORIGINS=https://iot.taikishaindia.com
   TRUSTED_HOSTS=iot.taikishaindia.com,localhost,127.0.0.1,backend
   EMAIL_DRY_RUN=false
   SMTP_HOST=smtp.office365.com
   SMTP_PORT=587
   SMTP_USE_TLS=true
   SMTP_USERNAME=noreply@taikishaindia.com
   SMTP_PASSWORD=<app-password-or-secret>
   SMTP_FROM_EMAIL=noreply@taikishaindia.com
   INQUIRY_RECIPIENT_EMAIL=iot-team@taikishaindia.com
   ```
3. Launch the stack:
   ```bash
   docker compose up -d --build
   ```
Caddy automatically provisions and renews TLS certificates, enforces strict CSP/HSTS headers, serves the baked SPA from `/srv`, and reverse-proxies `/api/*` to the non-root FastAPI container.

### Option B: Cloud PaaS (Azure App Service / Render / Railway)
- **Backend:** Deploy `deploy/backend.Dockerfile`; Uvicorn automatically binds to `0.0.0.0:$PORT` with `--proxy-headers`.
- **Frontend:** Build `frontend/` with `VITE_API_BASE_URL=https://<your-backend-host>`, `VITE_BASE_PATH=/`, and `VITE_ROUTER_MODE=history`.

---

## SMTP Configuration Guide

| Provider | `SMTP_HOST` | `SMTP_PORT` | `SMTP_USE_TLS` | Notes |
| --- | --- | --- | --- | --- |
| Microsoft 365 | `smtp.office365.com` | `587` | `true` | Uses STARTTLS; enable Authenticated SMTP on mailbox |
| Google Workspace | `smtp.gmail.com` | `587` (or `465`) | `true` | Use an App Password (`587` = STARTTLS, `465` = implicit TLS) |
| Custom Relay | `mail.company.com` | `587` / `465` | `true` | 10-second async timeout with structured `email_sent` / `email_failed` logs |

---

## Drop-In Brand Logos & 3D `.glb` Model

### Official Taikisha Logo PNGs
Official transparent PNG logo assets live inside `frontend/public/assets/logos/`:
- `frontend/public/assets/logos/taikisha-blue-black.png` — Light Mode header
- `frontend/public/assets/logos/taikisha-blue-white.png` — Dark Mode header & `#060B16` footer

`BrandLogo.vue` automatically loads from `${import.meta.env.BASE_URL}assets/logos/` and switches cleanly between Light and Dark themes.

### Custom XR Plant Interior `.glb`
Drop a Draco-compressed or standard glTF binary model at:
- `frontend/public/models/plant-interior.glb`

`XrInterior3D.vue` automatically checks for `plant-interior.glb` and decodes it via the local `public/draco/` WASM decoders (zero external CDN requests). If the file is not present, it renders the built-in procedural Three.js interior factory hall with zero console errors.
