FROM ghcr.io/astral-sh/uv:0.13.1@sha256:4a1f3666816dafadd20ceb71eac9a7d56d7ef30279f7d64048519ab901ada336 AS uv
FROM python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e AS builder

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --locked --no-dev --no-editable
COPY frontend /frontend-source
RUN /app/.venv/bin/python -m otkrytka.core.frontend_assets /frontend-source /frontend-built

FROM python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e AS runtime
# Dependencies come from the builder. Do not ship a second installer and its vendored libraries.
RUN rm -rf /usr/local/lib/python3.13/ensurepip \
        /usr/local/lib/python3.13/site-packages/pip \
        /usr/local/lib/python3.13/site-packages/pip-*.dist-info \
        /usr/local/bin/pip /usr/local/bin/pip3 /usr/local/bin/pip3.13 \
    && apk upgrade --no-cache \
    && apk add --no-cache font-dejavu \
    && mkdir -p /usr/share/fonts/truetype/dejavu \
    && for font in DejaVuSans.ttf DejaVuSans-Bold.ttf; do \
        src="$(find /usr/share/fonts -name "$font" -type f -print -quit)"; \
        test -n "$src" || exit 1; \
        dst="/usr/share/fonts/truetype/dejavu/$font"; \
        test "$src" = "$dst" || ln -s "$src" "$dst" || exit 1; \
    done \
    && addgroup -g 10001 -S appuser \
    && adduser -S -D -H -u 10001 -G appuser -s /sbin/nologin appuser \
    && mkdir -p /data/uploads \
    && chown -R appuser:appuser /data
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /frontend-built ./frontend
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
# Verify preview assets and upload formats as the production user.
RUN /app/.venv/bin/python -c "import sqlite3; from PIL import features, ImageFont; assert all(features.check(k) for k in ('jpg', 'zlib', 'webp')); ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)"
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["/app/.venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).close()"]
CMD ["/app/.venv/bin/uvicorn", "otkrytka.main:app", "--host", "0.0.0.0", "--port", "8000"]
