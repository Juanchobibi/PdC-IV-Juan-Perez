FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY api /app/api
COPY web /app/web
COPY notifications /app/notifications
RUN useradd --create-home biblioteca
USER biblioteca
EXPOSE 5000 8000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "web.app:app"]
