FROM python:3.13-slim-bookworm AS build
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.13-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd -u 10001 -M -s /usr/sbin/nologin nexus && mkdir -p /data/videos /run/database /run/signing && chown nexus:nexus /data/videos /run/database /run/signing
COPY --from=build /install /usr/local
WORKDIR /app
COPY . .
USER nexus
EXPOSE 8000
CMD ["sh","-ec","alembic upgrade head && python bootstrap.py && exec uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log --ws websockets-sansio --log-level warning"]
