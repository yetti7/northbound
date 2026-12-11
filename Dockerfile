# Renderer dependencies are pinned by source hashes in manifest.json.
FROM python:3.13-slim AS reader-rumble-build
ARG TARGETARCH
COPY deploy/reader_rumble /build/reader_rumble
RUN python /build/reader_rumble/build_runtime.py --arch "$TARGETARCH" /opt/northbound/reader-rumble

FROM python:3.13-slim

ARG NORTHBOUND_VERSION=v1.1.6
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NORTHBOUND_VERSION=${NORTHBOUND_VERSION}

WORKDIR /app

RUN groupadd --system --gid 10001 northbound \
    && useradd --system --uid 10001 --gid northbound northbound

COPY --from=reader-rumble-build /opt/northbound/reader-rumble /opt/northbound/reader-rumble

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

RUN mkdir -p /data/media \
    && chmod +x /app/deploy/start.sh \
    && chown -R northbound:northbound /app /data

USER northbound

EXPOSE 8000

CMD ["./deploy/start.sh"]
