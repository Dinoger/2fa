FROM python:3.12-slim
WORKDIR /app
COPY messenger/compass/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/compass/app/ .
COPY common/ ./common/
EXPOSE 8013
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8013"]
