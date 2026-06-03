FROM python:3.12-slim
WORKDIR /app
COPY messenger/trueconf/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/trueconf/app/ .
COPY common/ ./common/
EXPOSE 8025
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8025"]
