FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/library
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --no-create-home library
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./
USER library
EXPOSE 8000
CMD ["uvicorn", "app.library_api:app", "--host", "0.0.0.0", "--port", "8000"]
