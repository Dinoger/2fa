FROM python:3.12-slim
WORKDIR /app
COPY messenger/sberjazz/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/sberjazz/app/ .
COPY common/ ./common/
EXPOSE 8022
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8022"]
