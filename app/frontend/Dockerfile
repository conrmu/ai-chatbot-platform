FROM alpine:3.24 AS static-assets

WORKDIR /site

COPY index.html .

FROM alpine:3.24 AS runtime

RUN apk add --no-cache nginx \
    && mkdir -p \
        /var/lib/nginx/tmp/client_body \
        /var/lib/nginx/tmp/proxy \
        /var/lib/nginx/tmp/fastcgi \
        /var/lib/nginx/tmp/uwsgi \
        /var/lib/nginx/tmp/scgi \
    && chown -R nginx:nginx /var/lib/nginx /var/log/nginx

COPY --from=static-assets --chown=nginx:nginx /site/index.html /usr/share/nginx/html/index.html
COPY --chown=nginx:nginx nginx.conf /etc/nginx/http.d/default.conf

USER nginx
EXPOSE 8080
CMD ["nginx", "-g", "daemon off; pid /tmp/nginx.pid;"]

