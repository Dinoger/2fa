FROM python:3.12-slim
WORKDIR /app
COPY messenger/yandex/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/yandex/app/ .
COPY common/ ./common/
EXPOSE 8027
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8027"]
