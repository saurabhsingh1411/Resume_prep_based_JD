# Alternative deployment (Hugging Face Spaces / any Docker host).
# HF Spaces runs on port 7860 by default; change EXPOSE/CMD for other hosts.
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
