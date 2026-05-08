# ──────────────────────────────────────────────
# Stage 1: build Vite + React
# ──────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# ──────────────────────────────────────────────
# Stage 2: nginx static
# ──────────────────────────────────────────────
FROM nginx:alpine AS production

# Убираем дефолтный конфиг
RUN rm /etc/nginx/conf.d/default.conf

# Наш конфиг
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Собранный фронт
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
