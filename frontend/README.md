# 🖥️ Frontend — CourtSide UI

Interfaz web estática en **HTML5**, **CSS3** y **JavaScript (Vanilla)** diseñada para operar un partido de básquetbol desde una mesa de control o pantalla de escritorio.

---

## 🎨 Estructura y Archivos

| Archivo | Función |
| --- | --- |
| `index.html` | Define las tres vistas principales: armado de partido, selección de quintetos iniciales y tablero en vivo. |
| `style.css` | Estiliza la temática de parquet, el HUD superior en espejo, las camisetas en cancha, los bancos y el registro por columnas. |
| `app.js` | Gestiona el estado de la vista, llamadas a la API (`http://127.0.0.1:8000/api`), relojes de cuarto y tiempo muerto, selección de jugadores y renderizado. |

---

## 🕹️ Flujo de Uso en la Interfaz

1. **Armar Partido:** ingresá los nombres de ambos equipos y agregá jugadores con número y nombre (o usá **Cargar Ejemplo** para probar rápidamente).
2. **Quintetos Iniciales:** seleccioná 5 jugadores por equipo y pulsá **Saltar a la Cancha**.
3. **Control en Vivo:**
   * Tocá una camiseta en cancha para registrar puntos, tiros errados, faltas o estadísticas.
   * Seleccioná un suplente en el banco y un jugador en cancha del mismo equipo para habilitar **⇄ Confirmar Cambio**.
   * Usá **⏱ Minuto** para registrar un tiempo muerto: inicia la cuenta regresiva de 60 segundos y pausa el reloj del partido si está corriendo.
   * Revisá el **Registro de eventos del partido**, donde cada fila distingue local y visitante por color y organiza el botón **Quitar**, el cuarto/reloj y el detalle de la jugada en columnas.

---

## ▶️ Servir el Frontend Localmente

Desde la raíz del proyecto:

```bash
python -m http.server 5500 --directory frontend --bind 127.0.0.1
```

Luego abrí `http://127.0.0.1:5500` en el navegador (asegurándote de que el backend esté activo en el puerto `8000`).