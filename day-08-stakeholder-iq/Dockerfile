FROM python:3.11-slim

LABEL maintainer="Sadhik Ahamed <epictechtales@gmail.com>"
LABEL description="StakeholderIQ — BA/BSA Requirements Traceability & KPI Reporting Tool"
LABEL version="1.0.0"

WORKDIR /app

# Install dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY stakeholder_iq/ ./stakeholder_iq/
COPY sample_data/ ./sample_data/

# Create output directory
RUN mkdir -p /app/output

VOLUME ["/app/output"]

ENTRYPOINT ["python", "-m", "stakeholder_iq"]
CMD ["analyze", "--requirements", "sample_data/requirements.csv", \
     "--tests", "sample_data/test_cases.csv", \
     "--stories", "sample_data/user_stories.csv", \
     "--output", "/app/output", \
     "--formats", "excel,html,csv,json"]
