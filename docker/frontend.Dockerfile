# Frontend container: nginx serves the pages and passes /api to the backend container.
FROM nginx:1.28-alpine

COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY src/web /usr/share/nginx/html

EXPOSE 80
