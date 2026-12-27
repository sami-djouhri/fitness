# Stage 1: Frontend build
# Stufe erzeugt nur JS/CSS ohne Architektur: auf app-offload (x86) nativ statt unter QEMU bauen.
FROM --platform=$BUILDPLATFORM node:24-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci || npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Backend + Frontend
# Hauseigenes Basisbild (docker/basis-image, ZIELBILD 46 B3): python:3.13-slim mit der
# Upgrade-Schicht, jede Nacht frisch gebaut. Ein Bau mit --pull holt den Stand der Nacht.
FROM 127.0.0.1:5000/homelab/python:3.13 AS backend

WORKDIR /app

COPY pyproject.toml .

RUN python -c "import tomllib; print(*tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies'], sep=chr(10))" > /tmp/abhaengigkeiten.txt \
 && pip install --no-cache-dir -r /tmp/abhaengigkeiten.txt \
 && rm /tmp/abhaengigkeiten.txt

COPY app/ app/
COPY migrations/ migrations/
COPY alembic.ini .
COPY scripts/ scripts/
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

RUN pip install --no-cache-dir . && \
    mkdir -p /app/data && \
    chmod 0755 /usr/local/bin/docker-entrypoint.sh

COPY --from=frontend /app/frontend/dist app/static/

RUN adduser --disabled-password --gecos "" --uid 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

ENV DATABASE_URL=sqlite:////app/data/app.db

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
