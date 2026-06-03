FROM python:3.12-slim
WORKDIR /app
COPY messenger/pachka/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY messenger/pachka/app/ .
COPY common/ ./common/
EXPOSE 8028
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8028"]
