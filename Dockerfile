# syntax=docker/dockerfile:1

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy project source
COPY . .

# Collect static files for production serving
RUN python manage.py collectstatic --noinput

EXPOSE 8000

# Apply database migrations and start the application server
CMD ["sh", "-c", "python manage.py migrate && gunicorn Savorly.wsgi:application --bind 0.0.0.0:8000"]
