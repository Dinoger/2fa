FROM python:3.12-slim
WORKDIR /app
COPY messenger/squadus/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/squadus/app/ .
COPY common/ ./common/
EXPOSE 8024
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8024"]
