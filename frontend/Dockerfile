FROM nginx:alpine
COPY static /usr/share/nginx/html/static
COPY templates/index.html /usr/share/nginx/html/index.html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
