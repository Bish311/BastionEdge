FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.14 /uv /bin/uv
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev
ENV PATH="/srv/.venv/bin:$PATH"
EXPOSE 8000
CMD alembic upgrade head && uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000
