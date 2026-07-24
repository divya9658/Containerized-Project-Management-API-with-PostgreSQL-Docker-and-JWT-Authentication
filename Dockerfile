FROM python:3.11-slim

WORKDIR /app

# System deps needed to build psycopg2 from source wheels on some platforms.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# Copy only dependency manifests first so Docker caches this layer and
# doesn't re-download packages every time application code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Now copy the application source.
COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
