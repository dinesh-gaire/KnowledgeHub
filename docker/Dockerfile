FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never

# Dependencies first, so code changes don't reinstall them
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev

COPY backend backend
COPY frontend frontend

# Don't run as root
RUN useradd --create-home appuser && mkdir data && chown appuser data
USER appuser

EXPOSE 8000
CMD [".venv/bin/uvicorn", "app.main:app", "--app-dir", "backend", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*"]