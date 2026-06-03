FROM python:3.12-slim
WORKDIR /app
COPY messenger/r7command/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/r7command/app/ .
COPY common/ ./common/
EXPOSE 8023
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8023"]
