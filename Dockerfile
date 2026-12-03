# --- build the React UI ---
FROM node:22-alpine AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- API + CLI + built UI ---
FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
COPY requirements-cli.txt requirements-cli.txt
RUN pip install --no-cache-dir -r backend/requirements.txt -r requirements-cli.txt
COPY backend/ backend/
COPY recon/ recon/
COPY scanner.py .
COPY --from=ui /ui/dist frontend/dist
EXPOSE 8000
WORKDIR /app/backend
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
