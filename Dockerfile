FROM python:3.12-slim
WORKDIR /srv/atlas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m atlas
COPY app app
COPY static static
USER atlas
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
