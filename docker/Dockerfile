# syntax=docker/dockerfile:1
FROM python:3.12-slim AS build
WORKDIR /src
COPY pyproject.toml README.md LICENSE NOTICE.md ./
COPY wilga_wyoming ./wilga_wyoming
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/venv/bin/pip install --no-cache-dir .

FROM python:3.12-slim
ARG VERSION=dev
LABEL org.opencontainers.image.title="wilga-wyoming" \
      org.opencontainers.image.description="Wyoming protocol TTS server for the Wilga Polish/English voice model" \
      org.opencontainers.image.source="https://github.com/LukaszC86/wilga-wyoming" \
      org.opencontainers.image.licenses="MIT AND CC-BY-NC-4.0" \
      org.opencontainers.image.version="${VERSION}"

RUN useradd --uid 1000 --create-home --home-dir /home/wilga wilga \
    && mkdir -p /data && chown wilga:wilga /data
COPY --from=build /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/data \
    HF_HUB_DISABLE_TELEMETRY=1 \
    WILGA_URI=tcp://0.0.0.0:10200

USER wilga
VOLUME /data
EXPOSE 10200
HEALTHCHECK --interval=30s --timeout=15s --start-period=120s --retries=3 \
    CMD ["python", "-m", "wilga_wyoming.healthcheck"]
ENTRYPOINT ["wilga-wyoming"]
