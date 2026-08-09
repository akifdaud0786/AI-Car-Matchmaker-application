FROM python:3.11-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
COPY data/ /data/

ENV DB_PATH=/app/car_matchmaker.db
ENV SEED_JSON_PATH=/data/cars.json
ENV CORS_ORIGINS=http://localhost:5173,http://localhost:3000

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
