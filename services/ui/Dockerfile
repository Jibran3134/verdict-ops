FROM node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 AS build
WORKDIR /ui
COPY ui/package*.json ./
RUN npm ci --no-audit --no-fund
COPY ui/ ./
RUN npm run build
FROM nginxinc/nginx-unprivileged:stable-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03
USER root
# Patch fixable critical findings while retaining the verified upstream base.
RUN apk del nginx-module-geoip nginx-module-image-filter nginx-module-njs nginx-module-xslt \
    && apk add --no-cache --upgrade nginx=1.30.8-r2 brotli-libs=1.2.1-r0
USER 101:101
COPY --from=build /ui/dist /usr/share/nginx/html
COPY services/ui/default.conf.template /etc/nginx/templates/default.conf.template
ENV GATEWAY_URL=http://gateway:8000
EXPOSE 8080
