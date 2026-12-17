FROM python:3.10-slim

WORKDIR /app

RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir flask requests numpy gunicorn

COPY . .

EXPOSE 10000

CMD ["gunicorn", "--chdir", "backend", "app:app", "--bind", "0.0.0.0:10000", "--workers", "1", "--timeout", "120"]
