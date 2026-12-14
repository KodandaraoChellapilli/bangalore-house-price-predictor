FROM node:20-alpine AS build
WORKDIR /app
COPY client/package*.json ./
RUN npm ci
COPY client ./
RUN npm run build

FROM nginx:1.27-alpine
RUN addgroup -S estateiq && adduser -S estateiq -G estateiq
COPY --from=build /app/dist /usr/share/nginx/html
COPY client/nginx.conf /etc/nginx/conf.d/default.conf
RUN chown -R estateiq:estateiq /usr/share/nginx/html
USER estateiq
EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD wget -q -O - http://127.0.0.1/ || exit 1
