FROM python:3.12-slim
WORKDIR /app
COPY messenger/vkteams/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/vkteams/app/ .
COPY common/ ./common/
EXPOSE 8011
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8011"]
