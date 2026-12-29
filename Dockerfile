# Dockerfile: Emolé's public website as one image (Step 5, decision E-176).
#
#   docker build -t emole .
#   docker run --rm -p 8000:8000 --env-file .env -e EMOLE_MODE=public emole
#
# Render builds it from this file (render.yaml), and CI builds and starts it on every push.
# You do not need Docker on your own computer to run Emolé.
#
# Three stages, so the final image holds only what the site needs while it runs:
#   packages   the Python libraries, in their own folder
#   build      the database from the committed snapshot, the browser code (fingerprints
#              checked) and the small copies of the site's files; then thrown away
#   the last   the libraries and the finished files, run by a user with no special rights
# No key is ever in the image: Render gives the keys to the running server only.
ARG BASE=python:3.11-slim

FROM ${BASE} AS packages
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /venv
COPY requirements-server.txt .
RUN /venv/bin/pip install -r requirements-server.txt

FROM packages AS build
WORKDIR /app
COPY requirements-build.txt .
RUN /venv/bin/pip install -r requirements-build.txt
COPY pyproject.toml ./
COPY src src
COPY data data
COPY scripts scripts
COPY web web
ENV PYTHONPATH=/app/src
RUN /venv/bin/python scripts/build_data.py --from-snapshot \
 && /venv/bin/python scripts/download_browser_voice.py \
 && /venv/bin/python scripts/pack_static.py

FROM ${BASE}
# Output appears in Render's log at once; compiled files are not written while running.
ENV PATH=/venv/bin:$PATH PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    EMOLE_MODE=public EMOLE_WEB_HOST=0.0.0.0
WORKDIR /app
RUN useradd --system --uid 10001 --no-create-home emole
COPY --from=packages /venv /venv
COPY --from=build /app/src src
COPY --from=build /app/web web
COPY --from=build /app/data/emole.duckdb /app/data/sources.yaml data/
COPY --from=build /app/data/processed/build_info.json data/processed/
COPY --from=build /app/data/reference data/reference
# The figures on the landing page are read from the evidence itself (E-122).
COPY tests/security/injection_cases.jsonl tests/security/
COPY docs/evidence/step3/eval/gemini_gemini-3.5-flash-lite__20261212_073106 docs/evidence/step3/eval/gemini_gemini-3.5-flash-lite__20261212_073106
# Compile once now: the free server's processor is a tenth of a core, and this halves the wait.
RUN python -m compileall -q /venv/lib src web || true
USER emole
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s \
  CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8000')+'/healthz',timeout=4)"
CMD ["python", "-m", "web.app"]
