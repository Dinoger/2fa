FROM python:3.12-slim

WORKDIR /app

COPY web-app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY web-app/app/ .
COPY common/ ./common/

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]