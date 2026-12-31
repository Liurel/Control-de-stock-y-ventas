FROM python:3.13.18-alpine

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Correcciones de seguridad publicadas después de la imagen base.
RUN apk upgrade --no-cache

WORKDIR /app

# Las dependencias van antes que el código para aprovechar la caché.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN adduser -D app
USER app

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--reload"]
