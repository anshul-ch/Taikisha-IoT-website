# Stage 1: Build Vue 3 + Vite static assets (including local Draco decoders & self-hosted fonts)
FROM node:20-alpine AS builder

WORKDIR /build/frontend

ARG VITE_API_BASE_URL=""
ARG VITE_BASE_PATH="/"
ARG VITE_ROUTER_MODE="history"

ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
ENV VITE_BASE_PATH=${VITE_BASE_PATH}
ENV VITE_ROUTER_MODE=${VITE_ROUTER_MODE}

COPY frontend/package*.json ./
COPY frontend/scripts ./scripts
RUN npm ci

COPY frontend/ ./
RUN npm run type-check && npm run build

# Stage 2: Lightweight Caddy 2 server with baked SPA bundle & automatic HTTPS
FROM caddy:2-alpine AS runtime

COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY --from=builder /build/frontend/dist /srv

EXPOSE 80 443

CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
