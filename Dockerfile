# syntax=docker/dockerfile:1
FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv

FROM base AS builder
RUN python -m venv /opt/venv
COPY requirements.txt .
RUN /opt/venv/bin/pip install -r requirements.txt

FROM builder AS test
COPY requirements-dev.txt .
RUN /opt/venv/bin/pip install -r requirements-dev.txt
COPY pyproject.toml ./
COPY app ./app
COPY tests ./tests
COPY webapp ./webapp
RUN /opt/venv/bin/ruff check . && /opt/venv/bin/pytest -q

FROM base AS runtime
RUN useradd --system --uid 10001 --no-create-home appuser
COPY --from=builder /opt/venv /opt/venv
COPY app ./app
COPY webapp ./webapp
ENV PATH="/opt/venv/bin:$PATH"
USER 10001
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 CMD ["python", "-m", "app.bot.health"]
CMD ["python", "-m", "app.bot.main"]
