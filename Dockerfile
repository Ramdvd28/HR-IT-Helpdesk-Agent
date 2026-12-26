FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /desk
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && apt-get clean && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check
COPY app app
COPY scripts/voice_model.py scripts/voice_model.py
COPY policies policies
COPY db db
COPY tests tests
COPY web web
RUN useradd -m desk && chown desk /desk
USER desk
CMD ["python","-m","uvicorn","app.api:app","--host","0.0.0.0","--port","8000"]
