# Renderer dependencies are pinned by source hashes in manifest.json.
FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS reader-rumble-build
ARG TARGETARCH
COPY deploy/reader_rumble /build/reader_rumble
RUN python /build/reader_rumble/build_runtime.py --arch "$TARGETARCH" /opt/northbound/reader-rumble

FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f

ARG NORTHBOUND_VERSION=development
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NORTHBOUND_VERSION=${NORTHBOUND_VERSION}

WORKDIR /app

RUN groupadd --system --gid 10001 northbound \
    && useradd --system --uid 10001 --gid northbound northbound

COPY --from=reader-rumble-build /opt/northbound/reader-rumble /opt/northbound/reader-rumble

COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements.lock

COPY . .

RUN python manage.py collectstatic --noinput

RUN mkdir -p /data/media \
    && chmod +x /app/deploy/start.sh \
    && chown -R northbound:northbound /app /data

USER northbound

EXPOSE 8000

CMD ["./deploy/start.sh"]
