FROM node:20-alpine AS build

WORKDIR /srv/app

COPY frontend/package*.json ./
RUN npm install --legacy-peer-deps

COPY frontend/ ./

RUN npm run build

FROM nginx:1.25-alpine

COPY --from=build /srv/app/dist /usr/share/nginx/html
COPY infra/docker/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
