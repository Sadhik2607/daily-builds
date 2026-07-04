FROM python:3.12-slim

LABEL org.opencontainers.image.title="k8s-sentry" \
      org.opencontainers.image.description="Kubernetes cluster health, drift & cost auditor" \
      org.opencontainers.image.source="https://github.com/Sadhik2607/daily-builds"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY k8s_sentry/ ./k8s_sentry/
COPY sample_data/ ./sample_data/

ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["python", "-m", "k8s_sentry.cli"]
CMD ["--demo", "scan", "--format", "terminal"]
