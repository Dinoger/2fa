FROM python:3.12-slim
WORKDIR /app
COPY messenger/max/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/max/app/ .
COPY common/ ./common/
EXPOSE 8020
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8020"]
