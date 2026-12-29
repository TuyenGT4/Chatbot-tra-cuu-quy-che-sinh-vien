# syntax=docker/dockerfile:1
# Chat widget: build bằng Node rồi phục vụ file tĩnh qua nginx. Trình duyệt gọi thẳng API, không qua nginx này.
FROM node:24-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Địa chỉ API nhìn từ trình duyệt của sinh viên, ghi cứng vào bản build; đổi địa chỉ thì phải build lại.
ARG VITE_API_BASE_URL=http://127.0.0.1:8000
ARG VITE_ALLOWED_API_ORIGINS=
RUN VITE_API_BASE_URL="$VITE_API_BASE_URL" VITE_ALLOWED_API_ORIGINS="$VITE_ALLOWED_API_ORIGINS" npm run build

FROM nginx:1.30-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
