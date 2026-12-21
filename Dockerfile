FROM python:3.11-slim

#work inside the /app directory
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server ./server
COPY worker ./worker

CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000"]