FROM node:22-alpine AS build
WORKDIR /ui
COPY package*.json .
RUN npm ci --no-audit
COPY . .
RUN npm run build
FROM nginxinc/nginx-unprivileged:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /ui/dist /usr/share/nginx/html
