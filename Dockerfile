FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /bin/uv
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY . .
RUN .venv/bin/python scripts/build_index.py && useradd app && chown -R app data
USER app
EXPOSE 8000
# The host's proxy sets X-Forwarded-For and X-Forwarded-Proto. Run this image behind one, not on a bare port.
CMD [".venv/bin/python", "-c", "import os, uvicorn; uvicorn.run('app.main:app', host='0.0.0.0', port=int(os.environ.get('PORT', 8000)), forwarded_allow_ips='*')"]
