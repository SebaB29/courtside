# 🤝 Guía para Contribuir a CourtSide

¡Gracias por tu interés en contribuir a **CourtSide**! Esta guía explica cómo preparar el entorno, proponer cambios y mantener la calidad del código en el proyecto.

---

## 🛠️ Preparar el Entorno de Desarrollo

Podés trabajar con **Docker** o con un entorno virtual de Python en local:

### Con Docker Compose

```bash
docker compose up --build
```

### En Local (Python + servidor estático)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

En otra terminal, levantá el frontend:

```bash
python -m http.server 5500 --directory frontend --bind 127.0.0.1
```

---

## 🧭 Convenciones del Proyecto

* **Idioma:** el código, la interfaz de usuario y la documentación se mantienen en **español**.
* **Separación de responsabilidades:**
  * `backend/database.py`: conexión y sesiones SQLite con SQLAlchemy.
  * `backend/models.py`: modelos ORM (`Partido`, `Jugador`, `Evento`).
  * `backend/rules.py`: reglas de juego (faltas, bonus, descalificación, tiempos muertos) y recálculo del tablero.
  * `backend/main.py`: endpoints REST de FastAPI y validación con Pydantic.
  * `frontend/`: interfaz estática (`index.html`, `style.css`, `app.js`).
* **Documentación en código:** agregá docstrings claros y comentarios breves que expliquen decisiones o reglas no obvias.
* **Archivos excluidos:** no incluyas `.venv/`, `__pycache__/`, `basket.db` ni archivos temporales o de editor.

---

## 🔄 Flujo para Proponer Cambios

1. Creá una rama descriptiva a partir de la rama principal (por ejemplo `fix/reloj-tiempo-muerto` o `docs/contributing`).
2. Realizá cambios acotados y probá los flujos afectados en la aplicación (`http://127.0.0.1:5500` y `http://127.0.0.1:8000/docs`).
3. Actualizá los `README.md` correspondientes (`README.md`, `backend/README.md` o `frontend/README.md`) si cambiaste endpoints, comandos o comportamiento visible.
4. Abrí un **Pull Request** completando la plantilla en `.github/pull_request_template.md`.
