# syntax=docker/dockerfile:1
# RAG Ops Console: build bằng Node rồi phục vụ file tĩnh qua nginx, cùng origin với API (xem nginx.conf).
FROM node:24-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.30-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
