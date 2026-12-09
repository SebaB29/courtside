FROM python:3.12-slim

WORKDIR /app

# Instala dependencias del backend
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Copia código del backend y archivos estáticos del frontend
COPY backend ./backend
COPY frontend ./frontend

EXPOSE 8000 5500

# Levanta FastAPI (backend) y el servidor estático del frontend en un solo comando
CMD ["sh", "-c", "uvicorn main:app --app-dir backend --host 0.0.0.0 --port 8000 & python -m http.server 5500 --directory frontend --bind 0.0.0.0 & wait -n"]