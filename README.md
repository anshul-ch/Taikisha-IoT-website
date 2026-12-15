# Taikisha India — IoT Department Official Website

Official flagship web platform for **Taikisha Engineering India Pvt. Ltd. — IoT Department**, engineered for executive demonstrations across mobile phones, tablets, laptops, 1080p TVs, and 4K LED event displays.

- **Repository:** `https://github.com/anshul-ch/Taikisha-IoT-website.git`
- **Frontend:** Vue 3 · Vite · TypeScript · Tailwind CSS v3.4 · Three.js (local Draco WASM) · GSAP ScrollTrigger + Lenis · Self-hosted fonts (`@fontsource`)
- **Backend:** FastAPI · Pydantic v2 · Async SMTP (`aiosmtplib`) · Structured NDJSON logging · IP sliding-window rate limiter · Proxy-aware security middleware
- **Edge & Security:** Caddy 2 (TLS termination, HSTS, strict CSP, `X-Frame-Options: DENY`, `/api/*` reverse proxy) · Docker Compose

---

## Repository Structure

```text
IOT-website/
├── .env.example                        # Environment variable template (never commit .env)
├── docker-compose.yml                  # Single unified compose file (LOCAL active; CLOUD commented)
├── .github/workflows/
│   ├── ci.yml                          # Frontend type-check/build + backend ruff/pytest
│   └── deploy-pages.yml                # GitHub Pages static preview (/Taikisha-IoT-website/)
├── deploy/
│   ├── Caddyfile                       # Single unified Caddyfile (LOCAL active; CLOUD commented)
│   ├── frontend.Dockerfile             # 2-stage Node 20 -> Caddy 2 with baked SPA
│   ├── backend.Dockerfile              # Multi-stage Python 3.11-slim, non-root appuser
│   ├── scripts/
│   │   └── generate_local_ca.py        # Generates & trusts 10-year Local Root CA + 825-day TLS cert (.certs/)
│   └── logs/                           # Caddy edge logs (gitignored, created automatically)
│       └── caddy-access.log            # HTTPS edge access & proxy logs (10 MB x 5, 7-day retention)
├── backend/                            # FastAPI API, async SMTP service, structured logs, pytest
│   └── logs/                           # Backend logs (gitignored, created automatically)
│       ├── backend-app.log             # All INFO+ requests, lifecycle & email audit events (NDJSON)
│       └── backend-errors.log          # Only WARNING / ERROR / CRITICAL events & tracebacks (NDJSON)
└── frontend/                           # Vue 3 SPA, Three.js scenes, local Draco & font assets
```

---

## 1. Local Setup with Docker & HTTPS (Recommended — Active by Default)

Runs the exact same 2-container architecture as cloud production (`taikisha-iot-web` Caddy + baked SPA, `taikisha-iot-backend` FastAPI on private `backend:8000`) with zero host port conflicts.

### Step 1 — Create `.env`
```bash
cp .env.example .env
```
`EMAIL_DRY_RUN=true` is enabled by default so contact form submissions validate, return a `reference_id` (e.g. `TKS-2026-8F4A`), and emit structured audit logs without requiring SMTP credentials.

### Step 2 — Generate & Trust the Local Root CA + 825-Day Certificate (Once)
```bash
python deploy/scripts/generate_local_ca.py --trust
```
This single command creates a 10-year Local Root CA (`taikisha-local-ca.crt`) and an 825-day server certificate (`localhost.crt`) inside `.certs/` (gitignored), and registers the Root CA into your OS trust store (`certutil -user -addstore Root` on Windows, login keychain on macOS) so Chrome and Edge recognize local HTTPS automatically. Restart your browser once after running it.

*(For Firefox, which uses its own certificate store: `about:preferences#privacy` → **View Certificates…** → **Authorities** → **Import…** → select `.certs/taikisha-local-ca.crt`.)*

### Step 3 — Build & Launch Docker Containers
Make sure **Docker Desktop** is running, then run:
```bash
docker compose up -d --build
```

### Step 4 — Open Local HTTPS URLs
| URL | Purpose |
| --- | --- |
| `https://localhost:5180` | Frontend SPA + `/api/*` proxy (primary local URL) |
| `https://localhost` | Cloud-identical port `443` URL |
| `https://localhost:5180/api/health` | Backend health check through Caddy |

### Common Docker Commands
```bash
docker compose ps                  # Check container health
docker compose logs -f             # Stream live container stdout logs
docker compose up -d --build       # Rebuild after code or Caddyfile changes
docker compose down                # Stop and remove containers
```

---

## 2. Local Code Checks & Development (Without Docker)

### Backend (FastAPI)
```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
ruff check app tests
pytest -v
```

### Frontend (Vue 3 + TypeScript)
```bash
cd frontend
npm install          # Automatically copies Draco decoders into public/draco/
npm run type-check   # vue-tsc --noEmit
npm run build        # Production Vite bundle -> frontend/dist/
```

---

## 3. Cloud Production Deployment (Automatic Let's Encrypt HTTPS)

In cloud production, **users never download or install any certificate**. Caddy automatically obtains and renews a publicly trusted Let's Encrypt TLS certificate, redirects all `http://` traffic on port `80` to `https://` on port `443`, and enforces HSTS + strict CSP.

### Step-by-Step Cloud Switch Checklist
1. **DNS & Firewall:** Point your domain's `A`/`AAAA` record (e.g. `iot.taikishaindia.com`) to your server's public IP and open TCP `80`, TCP `443`, and UDP `443`.
2. **Switch `deploy/Caddyfile` to Cloud Mode:**
   - Comment out the `1. LOCAL DOCKER MODE (ACTIVE)` block.
   - Uncomment the `2. CLOUD / PRODUCTION MODE` block.
3. **Switch `docker-compose.yml` to Cloud Mode:**
   - Under `backend.environment`: comment out the `LOCAL (ACTIVE)` lines and uncomment `CLOUD / PRODUCTION`.
   - Under `web.environment`: uncomment `SITE_DOMAIN: ${SITE_DOMAIN:-iot.taikishaindia.com}` and comment out `SITE_DOMAIN: localhost`.
   - Under `web.ports`: comment out the `LOCAL` ports (`8080:80`, `5180:443`) and uncomment the `CLOUD / PRODUCTION` ports (`80:80`, `443:443`, `443:443/udp`).
   - Under `web.volumes`: comment out the local `.certs` bind mount (`./.certs:/etc/caddy/certs:ro`).
4. **Configure Production `.env`:**
   ```dotenv
   APP_ENV=production
   SITE_DOMAIN=iot.taikishaindia.com
   ACME_EMAIL=contact@taikishaindia.com
   ALLOWED_ORIGINS=https://iot.taikishaindia.com
   TRUSTED_HOSTS=iot.taikishaindia.com,backend,localhost,127.0.0.1
   EMAIL_DRY_RUN=false
   SMTP_HOST=smtp.office365.com
   SMTP_PORT=587
   SMTP_USE_TLS=true
   SMTP_USER=noreply@taikishaindia.com
   SMTP_PASSWORD=<app-password-or-secret>
   SMTP_FROM=noreply@taikishaindia.com
   CONTACT_RECIPIENT=iot-team@taikishaindia.com
   ```
   > **`TRUSTED_HOSTS`:** Security allowlist enforced by FastAPI's `TrustedHostMiddleware` to block HTTP Host Header Injection. Keep `backend`, `localhost`, and `127.0.0.1` alongside your public domain so Caddy proxying and Docker healthchecks succeed.
5. **Prepare Log Directories (Linux Cloud Hosts) & Deploy:**
   ```bash
   mkdir -p backend/logs deploy/logs && chmod -R 775 backend/logs deploy/logs
   docker compose up -d --build
   ```

---

## 4. Logging & Debugging

Each service stores its logs inside its own parent folder (`backend/logs/` and `deploy/logs/`, both gitignored) with descriptive file names, automatic rotation, and zero duplicate noise (duplicate `uvicorn.access` lines are silenced and healthy `200` `/api/health` probes log at `DEBUG` only).

### Log Files, Locations & What They Do
| File Path | Component | What It Records | Format & Rotation |
| --- | --- | --- | --- |
| `backend/logs/backend-app.log` | FastAPI Backend | All `INFO+` events: API request audit (`http_request`), startup/shutdown lifecycle, inquiry submissions, and email delivery status | Standard NDJSON · 10 MB × 5 files |
| `backend/logs/backend-errors.log` | FastAPI Backend | **Only `WARNING`, `ERROR`, and `CRITICAL`** events (4xx/5xx responses, validation failures, rate limits, SMTP errors, unhandled exceptions with redacted tracebacks) | Standard NDJSON · 10 MB × 5 files |
| `deploy/logs/caddy-access.log` | Caddy Edge Proxy | Every incoming HTTPS edge request, TLS handshake metadata, status code, upstream latency, and `/api/*` proxy routing | Structured JSON · 10 MB × 5 files (7-day retention) |
| Docker container stdout | Both Containers | Capped container console output via Docker `json-file` driver (`max-size: 10m`, `max-file: 3`) | Dev readable / Prod NDJSON |

### Standard Backend NDJSON Schema
Every line in `backend/logs/backend-app.log` and `backend/logs/backend-errors.log` follows a consistent, PII/secret-redacted JSON schema compatible with ELK, Loki, Datadog, and CloudWatch:
```json
{
  "timestamp": "2026-12-15T11:14:50.933Z",
  "level": "WARNING",
  "service": "taikisha-iot-backend",
  "env": "development",
  "logger": "taikisha.iot.api",
  "request_id": "e2df4aef-f900-4b9a-96bf-4fd5ce408919",
  "method": "GET",
  "path": "/api/nonexistent",
  "status_code": 404,
  "duration_ms": 0.23,
  "client_ip": "172.18.0.1",
  "message": "HTTP request completed",
  "event_type": "http_request"
}
```
- **End-to-end request correlation:** Every API response returns an `X-Request-ID` header matching `request_id` in the logs.
- **Secret & PII redaction:** Passwords, tokens, raw email bodies, and full sender email addresses are automatically stripped/redacted (only `email_domain` is logged).

### Quick Debug Commands
```powershell
# View only warnings & errors (fastest way to spot backend issues)
Get-Content backend\logs\backend-errors.log -Tail 30

# Trace a specific X-Request-ID across backend logs
Select-String -Path backend\logs\backend-app.log -Pattern "<request_id>"

# Tail Caddy HTTPS edge access logs
Get-Content deploy\logs\caddy-access.log -Tail 20
```

---

## 5. GitHub Pages Preview & CI

- **CI (`.github/workflows/ci.yml`):** Automatically runs `npm ci`, `npm run type-check`, `npm run build`, `ruff check`, and `pytest -v` on every push and pull request.
- **GitHub Pages (`.github/workflows/deploy-pages.yml`):**
  1. In GitHub **Settings → Pages**, set **Source** to **GitHub Actions**.
  2. Builds automatically with `VITE_BASE_PATH=/Taikisha-IoT-website/` and `VITE_ROUTER_MODE=hash`.
  3. Without a backend URL (`VITE_API_BASE_URL` unset), the Contact form gracefully falls back to a pre-filled `mailto:` link.
  4. To connect GitHub Pages to a cloud-hosted backend, set repository variable `VITE_API_BASE_URL=https://<your-backend-host>` and uncomment the `GITHUB PAGES API ONLY` `CORS_ORIGINS` line in `docker-compose.yml`.

---

## 6. Cloud PaaS Split Deployment (Azure App Service / Render / Railway)

If deploying frontend and backend separately instead of using Docker Compose:
- **Backend:** Deploy `deploy/backend.Dockerfile`; Uvicorn binds to `0.0.0.0:$PORT` with `--proxy-headers`.
- **Frontend:** Build `frontend/` with `VITE_API_BASE_URL=https://<your-backend-host>`, `VITE_BASE_PATH=/`, and `VITE_ROUTER_MODE=history`.

---

## 7. SMTP Email Configuration Guide

| Provider | `SMTP_HOST` | `SMTP_PORT` | `SMTP_USE_TLS` | Notes |
| --- | --- | --- | --- | --- |
| Microsoft 365 | `smtp.office365.com` | `587` | `true` | Uses STARTTLS; enable Authenticated SMTP on mailbox |
| Google Workspace | `smtp.gmail.com` | `587` (or `465`) | `true` | Use a 16-char App Password (`587` = STARTTLS, `465` = implicit TLS) |
| Custom Relay | `mail.company.com` | `587` / `465` | `true` | 10-second async timeout with structured `email_sent` / `email_failed` logs |

---

## 8. Brand Assets & 3D `.glb` Model Drop-In Guide

- **Official Taikisha Logos (`frontend/public/assets/logos/`):**
  - `taikisha-blue-black.png` — Light surfaces / header
  - `taikisha-blue-white.png` — Dark surfaces / hero / footer
- **Custom XR Plant Interior Model:** Drop a Draco-compressed or standard `.glb` at `frontend/public/models/plant-interior.glb`. `XrInterior3D.vue` decodes it via local `public/draco/` WASM decoders (zero CDN calls) and falls back cleanly to the procedural 3D factory hall if absent.

---

## 9. Troubleshooting Quick Reference

- **Windows port `80` already in use:** Windows System (`HTTP.sys`, PID 4) reserves port `80` by default. `docker-compose.yml` maps `8080:80` locally while exposing HTTPS on `443` and `5180`.
- **Regenerating local certificates (e.g. after switching Wi-Fi / LAN IP):**
  ```bash
  python deploy/scripts/generate_local_ca.py --force --trust
  docker compose restart web
  ```
- **Certificate trust error on `https://localhost:5180`:** Run `python deploy/scripts/generate_local_ca.py --trust` and restart Chrome/Edge.
