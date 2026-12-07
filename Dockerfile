# Этап 1: сборка пакета (multi-stage build)
FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml README.md ./
COPY src ./src
RUN python3 -m pip install --no-cache-dir --prefix=/install .

# Этап 2: минимальный образ выполнения от непривилегированного пользователя
FROM python:3.12-slim AS runtime
ENV API_PORT=8080 PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=builder /install /usr/local
COPY data ./data
RUN useradd -m -u 1000 advisor && chown -R advisor:advisor /app
USER advisor
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health')"
CMD ["sh", "-c", "python3 -m config_advisor.cli --serve --port ${API_PORT}"]
