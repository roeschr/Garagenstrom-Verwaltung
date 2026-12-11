FROM ghcr.io/home-assistant/base:latest

ARG BUILD_ARCH
ARG BUILD_VERSION
LABEL io.hass.version="${BUILD_VERSION}" io.hass.type="app" io.hass.arch="${BUILD_ARCH}"

RUN apk add --no-cache python3

COPY server.py /app/server.py
COPY www /app/www

CMD [ "python3", "-u", "/app/server.py" ]
