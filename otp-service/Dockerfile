FROM python:3.12-slim

WORKDIR /app

COPY otp-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY otp-service/app/ .
COPY common/ ./common/

EXPOSE 8002

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]