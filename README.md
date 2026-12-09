# 🏀 CourtSide

**CourtSide** es una aplicación web de mesa de control, marcador y estadísticas en vivo para partidos de básquetbol, construida con **FastAPI**, **SQLite** y un frontend estático en **HTML, CSS y JavaScript**. Permite cargar planteles, elegir quintetos iniciales, registrar jugadas y faltas en tiempo real, controlar relojes de cuarto y tiempos muertos, y revisar un historial de eventos con recálculo automático del estado.

![Captura de pantalla de CourtSide](docs/screenshot.png)

---

## ✨ Funcionalidades Principales

* **Armado de partido y planteles:** carga de nombres de equipos y jugadores con número y nombre por separado (incluye botón de ejemplo para pruebas rápidas).
* **Quintetos iniciales:** selección de 5 titulares por equipo antes de saltar a la cancha.
* **Cancha interactiva y bancos:** visualización gráfica de 5 camisetas por lado con puntos y faltas, junto a los bancos laterales para cambios rápidos.
* **HUD simétrico y registro de eventos:** marcador, faltas de cuarto, indicador de bonus, tiempos muertos disponibles, reloj del cuarto y registro de eventos con colores diferenciados por equipo y columnas fijas.
* **Reglas de juego y correcciones:** control de faltas personales, técnicas, antideportivas y descalificantes, descalificación automática, tiempos muertos con cuenta regresiva de 60 segundos que pausa el reloj del partido, botón *Deshacer* y eliminación puntual de eventos con recálculo del marcador y faltas.

---

## 🗂️ Estructura del Repositorio

```text
courtside/
├── backend/
│   ├── database.py
│   ├── models.py
│   ├── rules.py
│   ├── main.py
│   └── README.md
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── README.md
├── docs/
│   └── screenshot.png
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## 🚀 Ejecución Rápida

### Opción 1: Con Docker y Docker Compose (Recomendado)

Levanta el backend en el puerto `8000` y el frontend en el puerto `5500` con un solo comando:

```bash
docker compose up --build
```

* **Interfaz web:** `http://127.0.0.1:5500`
* **Documentación interactiva de la API:** `http://127.0.0.1:8000/docs`

### Opción 2: Ejecución Local (Python + servidor estático)

1. Crear y activar el entorno virtual e instalar dependencias desde la raíz:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. Iniciar el backend con FastAPI / Uvicorn:

```bash
uvicorn main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

3. En otra terminal, servir el frontend:

```bash
python -m http.server 5500 --directory frontend --bind 127.0.0.1
```

---

## 📌 Estado del Proyecto

La funcionalidad principal para operar un partido en vivo está completa. Posibles mejoras futuras quedan abiertas para próximas etapas (por ejemplo, exportación de planilla/estadísticas o configuración de URL de API por entorno).