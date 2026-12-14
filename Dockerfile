FROM ghcr.io/astral-sh/uv:0.13.15@sha256:9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027 AS uv
FROM python:3.13.18-alpine3.24@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e AS python
RUN apk upgrade --no-cache
FROM python AS build
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
COPY --from=uv /uv /bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-build --no-install-project
COPY README.md LICENSE ./
COPY src/ src/
RUN uv sync --locked --no-dev --no-build --no-editable

FROM python
LABEL org.opencontainers.image.source="https://github.com/ahmershahdev/cronwitness"
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN /usr/local/bin/python3 -m pip uninstall --yes pip \
    && rm -rf /usr/local/lib/python3.13/ensurepip \
    && addgroup -S -g 10001 cronwitness \
    && adduser -S -D -H -u 10001 -G cronwitness -s /bin/false cronwitness
COPY --from=build /app/.venv .venv
COPY alembic.ini ./
COPY migrations/ migrations/
USER 10001:10001
CMD ["kopf", "run", "--standalone", "-m", "cronwitness.operator.handlers"]
