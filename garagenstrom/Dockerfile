FROM ghcr.io/home-assistant/base:latest

ARG BUILD_ARCH
ARG BUILD_VERSION
LABEL io.hass.version="${BUILD_VERSION}" io.hass.type="app" io.hass.arch="${BUILD_ARCH}"

ENV GS_VERSION="${BUILD_VERSION}" \
    S6_KEEP_ENV=1

RUN apk add --no-cache python3

COPY server.py /app/server.py
COPY www /app/www
COPY CHANGELOG.md /app/CHANGELOG.md

CMD [ "python3", "-u", "/app/server.py" ]
