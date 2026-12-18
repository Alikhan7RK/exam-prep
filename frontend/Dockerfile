# Production image for the Angular app: static files served by nginx as a non-root user.
#   docker build --build-arg API_URL=https://api.example.com/api -t exam-prep-frontend ./frontend
#   docker run -p 4200:8080 exam-prep-frontend

# 1. Build the Angular app. API_URL is baked into the JavaScript (see scripts/build.mjs).
FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
ARG API_URL=http://localhost:8000/api
RUN API_URL="$API_URL" npm run build

# 2. Serve the files with nginx (unprivileged image: runs as the nginx user on port 8080).
FROM nginxinc/nginx-unprivileged:1.29-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY nginx-security-headers.conf /etc/nginx/security-headers.conf
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1
