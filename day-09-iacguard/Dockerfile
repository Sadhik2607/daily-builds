FROM python:3.12-slim

LABEL org.opencontainers.image.title="IaCGuard" \
      org.opencontainers.image.description="Terraform security misconfiguration scanner" \
      org.opencontainers.image.source="https://github.com/Sadhik2607/daily-builds"

WORKDIR /app

COPY requirements.txt pyproject.toml ./
COPY src ./src

RUN pip install --no-cache-dir -e . \
    && useradd --create-home --shell /bin/bash scanner
USER scanner

WORKDIR /scan
ENTRYPOINT ["iacguard"]
CMD ["--help"]
