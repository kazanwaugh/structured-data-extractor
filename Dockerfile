FROM ghcr.io/astral-sh/uv:0.13.13 AS uv
FROM python:3.12-slim

COPY --from=uv /uv /uvx /bin/
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --python /usr/local/bin/python

RUN useradd --create-home --uid 10001 appuser && mkdir /app/dlq && chown appuser /app/dlq
COPY src ./src
COPY samples ./samples
USER appuser
EXPOSE 8501
CMD ["/app/.venv/bin/python", "-m", "streamlit", "run", "src/app.py", "--server.address=0.0.0.0", "--server.headless=true"]
