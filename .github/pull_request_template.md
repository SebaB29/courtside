## 📝 Descripción

¿Qué cambia o resuelve este Pull Request? Explicá brevemente el contexto y la motivación del cambio.

- **Issue / Tarea relacionada:** (ej. `Closes #12` o `N/A`)

---

## 🔧 Tipo de Cambio

Marcá con una `x` la opción que corresponda:

- [ ] 🐛 **Bug fix:** corrección de un error sin romper compatibilidad.
- [ ] ✨ **Nueva funcionalidad:** agrega una mejora o feature nueva (backend / frontend).
- [ ] 🎨 **UI / UX:** ajustes visuales, estilos CSS o mejoras de usabilidad en el tablero.
- [ ] ♻️ **Refactor:** reestructuración de código sin cambiar el comportamiento externo.
- [ ] 📚 **Documentación:** actualización de `README.md`, docstrings o templates del repositorio.
- [ ] 🐳 **Infraestructura / Docker:** cambios en `Dockerfile`, `docker-compose.yml` o dependencias.

---

## 🧩 Áreas Afectadas

- [ ] Backend (`backend/main.py`, `rules.py`, `models.py`, `database.py`)
- [ ] Frontend (`frontend/index.html`, `style.css`, `app.js`)
- [ ] Docker / Configuración (`Dockerfile`, `docker-compose.yml`, `requirements.txt`)
- [ ] Documentación (`README.md`, `.github/`)

---

## 🧪 Cómo Probar los Cambios

Describí los pasos para verificar que todo funciona correctamente:

1. Levantar la aplicación (`docker compose up --build` o servidores locales).
2. Navegar a `http://127.0.0.1:5500` y ejecutar el flujo afectado (ej. armado de partido, registro de faltas/puntos, sustituciones, tiempo muerto, deshacer).
3. Verificar que el marcador, las reglas FIBA y el registro de eventos respondan como se espera.

---

## ✅ Checklist antes de hacer Merge

- [ ] El código está comentado/documentado de forma clara siguiendo el estilo del proyecto.
- [ ] Probé los cambios localmente (o con Docker) sin errores en consola ni en la API.
- [ ] No se subieron archivos temporales ni bases de datos locales (`basket.db`, `.venv/`, `__pycache__/`).
- [ ] Si se modificaron endpoints o el flujo de usuario, actualicé el `README.md` correspondiente.