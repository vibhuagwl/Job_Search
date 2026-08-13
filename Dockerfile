# Dockerfile for Live Job Search
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    JOB_SEARCH_CLOUD=1 \
    HOST=0.0.0.0 \
    PORT=8765

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8765

CMD ["python3", "scripts/live_job_server.py", "--host", "0.0.0.0", "--no-open"]
