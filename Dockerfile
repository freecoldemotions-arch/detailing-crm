FROM python:3.11-slim

WORKDIR /app

# Сначала requirements — Docker кэширует слои, не будет переустанавливать при правке кода
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
