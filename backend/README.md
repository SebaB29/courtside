# ⚙️ Backend — CourtSide API

Servicio REST desarrollado con **FastAPI**, **SQLAlchemy** y **SQLite** encargado de persistir partidos, jugadores y eventos, aplicar reglas de juego y devolver el estado consolidado del tablero.

---

## 🧩 Módulos del Backend

| Archivo | Responsabilidad |
| --- | --- |
| `database.py` | Configura la conexión a SQLite (`basket.db`), el motor, la sesión (`SessionLocal`) y la dependencia `get_db`. |
| `models.py` | Define las tablas y relaciones ORM: `Partido`, `Jugador` y `Evento`. |
| `rules.py` | Implementa validaciones de quintetos, reglas de faltas/descalificación, tiempos muertos, bonus y reconstrucción del tablero. |
| `main.py` | Expone los endpoints de la API REST, valida payloads con Pydantic y coordina reversión/eliminación de eventos. |

---

## 🏀 Reglas y Cálculo Implementados

* **Faltas y descalificación:** contabiliza faltas personales (`FALTA_P`), técnicas (`FALTA_T`), antideportivas (`FALTA_U`) y descalificantes (`FALTA_D`). Descalifica automáticamente al alcanzar 5 faltas totales, 2 técnicas, 2 antideportivas o 1 descalificante.
* **Bonus de equipo:** activa el indicador de bonus cuando un equipo acumula 5 o más faltas en el cuarto en curso (considerando Q4 y tiempos extra).
* **Tiempos muertos:** calcula cupos disponibles según etapa (`2` en Q1–Q2, `3` en Q3–Q4 y `1` por tiempo extra).
* **Recálculo consistente:** al usar *Deshacer* o eliminar un evento puntual, revierte cambios de cancha en sustituciones y reevalúa el estado de faltas y descalificación del jugador afectado.

---

## 🔌 Endpoints Principales

| Método | Ruta | Descripción |
| --- | --- | --- |
| `POST` | `/api/partidos` | Crea un partido en estado `configuracion` con los planteles local y visitante. |
| `POST` | `/api/partidos/{partido_id}/quintetos` | Fija los 5 titulares de cada equipo y pasa el partido a `en_curso`. |
| `POST` | `/api/partidos/{partido_id}/sustituir` | Intercambia un jugador en cancha con un suplente y registra `SUSTITUCION`. |
| `POST` | `/api/partidos/{partido_id}/eventos` | Registra puntos, tiros errados, faltas, estadísticas o tiempos muertos. |
| `POST` | `/api/partidos/{partido_id}/deshacer` | Elimina el último evento registrado y actualiza el estado. |
| `DELETE` | `/api/partidos/{partido_id}/eventos/{evento_id}` | Elimina un evento específico por ID y recalcula el tablero. |
| `POST` | `/api/partidos/{partido_id}/avanzar-cuarto` | Avanza al siguiente cuarto/tiempo extra o finaliza el partido. |
| `GET` | `/api/partidos/{partido_id}/tablero` | Consulta el estado completo del tablero y la validación de quintetos. |

---

## 🛠️ Ejecución Local del Backend

Desde la raíz del repositorio (con el entorno virtual activado y `requirements.txt` instalado):

```bash
uvicorn main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```