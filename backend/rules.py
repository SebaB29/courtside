from sqlalchemy.orm import Session
from models import Partido, Jugador, Evento

TIPOS_FALTA = {"FALTA_P", "FALTA_T", "FALTA_U", "FALTA_D"}


def validar_cinco_en_cancha(db: Session, partido_id: int) -> dict:
    """Verifica que ambos equipos tengan exactamente 5 jugadores en cancha."""
    local_cancha = db.query(Jugador).filter_by(
        partido_id=partido_id, equipo="LOCAL", en_cancha=True).count()
    visita_cancha = db.query(Jugador).filter_by(
        partido_id=partido_id, equipo="VISITANTE", en_cancha=True).count()

    return {
        "valido": local_cancha == 5 and visita_cancha == 5,
        "local": local_cancha,
        "visitante": visita_cancha
    }


def evaluar_estado_jugador(db: Session, jugador: Jugador):
    """Calcula faltas totales y determina si queda descalificado (5 faltas o 2 T/U)."""
    eventos_falta = db.query(Evento).filter(
        Evento.jugador_id == jugador.id,
        Evento.tipo.in_(TIPOS_FALTA)
    ).all()

    total_faltas = len(eventos_falta)
    tecnicas = sum(1 for e in eventos_falta if e.tipo == "FALTA_T")
    antideportivas = sum(1 for e in eventos_falta if e.tipo == "FALTA_U")
    descalificante = any(e.tipo == "FALTA_D" for e in eventos_falta)

    if total_faltas >= 5 or tecnicas >= 2 or antideportivas >= 2 or descalificante:
        jugador.descalificado = True
        jugador.en_cancha = False  # Sale automáticamente de cancha
        db.commit()
        return True, "Jugador descalificado. Debe ingresar un sustituto."

    # Si se deshizo una falta y bajó de 5, rehabilitamos al jugador
    if jugador.descalificado:
        jugador.descalificado = False
        db.commit()

    return False, None


def validar_tiempo_muerto(db: Session, partido: Partido, equipo: str) -> tuple[bool, str]:
    """Regla FIBA: 2 tiempos muertos en 1ra mitad (Q1-Q2), 3 en 2da mitad (Q3-Q4), 1 por tiempo extra."""
    cuarto = partido.cuarto_actual

    if cuarto in (1, 2):
        usados = db.query(Evento).filter(
            Evento.partido_id == partido.id,
            Evento.equipo == equipo,
            Evento.tipo == "TIEMPO_MUERTO",
            Evento.cuarto.in_([1, 2])
        ).count()
        if usados >= 2:
            return False, "Sin tiempos muertos disponibles en la primera mitad (máx. 2)."

    elif cuarto in (3, 4):
        usados = db.query(Evento).filter(
            Evento.partido_id == partido.id,
            Evento.equipo == equipo,
            Evento.tipo == "TIEMPO_MUERTO",
            Evento.cuarto.in_([3, 4])
        ).count()
        if usados >= 3:
            return False, "Sin tiempos muertos disponibles en la segunda mitad (máx. 3)."

    else:  # Tiempo extra (cuarto >= 5)
        usados = db.query(Evento).filter(
            Evento.partido_id == partido.id,
            Evento.equipo == equipo,
            Evento.tipo == "TIEMPO_MUERTO",
            Evento.cuarto == cuarto
        ).count()
        if usados >= 1:
            return False, "Solo se permite 1 tiempo muerto por tiempo extra."

    return True, "OK"


def obtener_resumen_tablero(db: Session, partido: Partido) -> dict:
    """Construye todo el estado en vivo del partido para el frontend."""
    eventos = (
        db.query(Evento)
        .filter_by(partido_id=partido.id)
        .order_by(Evento.id.desc())
        .all()
    )
    jugadores = db.query(Jugador).filter_by(partido_id=partido.id).all()

    puntos = {"LOCAL": 0, "VISITANTE": 0}
    # En tiempo extra (cuarto >= 5), las faltas de equipo se arrastran del 4to cuarto
    cuartos_faltas = [4, partido.cuarto_actual] if partido.cuarto_actual >= 4 else [
        partido.cuarto_actual]
    faltas_equipo_cuarto = {"LOCAL": 0, "VISITANTE": 0}

    stats_jugadores = {
        j.id: {
            "id": j.id,
            "equipo": j.equipo,
            "numero": j.numero,
            "nombre": j.nombre,
            "en_cancha": j.en_cancha,
            "descalificado": j.descalificado,
            "puntos": 0,
            "faltas": 0,
            "rebotes": 0,
            "asistencias": 0,
            "robos": 0,
            "tapas": 0,
            "perdidas": 0
        } for j in jugadores
    }

    for ev in eventos:
        if ev.tipo in ("PUNTOS_1", "PUNTOS_2", "PUNTOS_3"):
            puntos[ev.equipo] += ev.valor
            if ev.jugador_id in stats_jugadores:
                stats_jugadores[ev.jugador_id]["puntos"] += ev.valor

        elif ev.tipo in TIPOS_FALTA:
            if ev.cuarto in cuartos_faltas:
                faltas_equipo_cuarto[ev.equipo] += 1
            if ev.jugador_id in stats_jugadores:
                stats_jugadores[ev.jugador_id]["faltas"] += 1

        elif ev.jugador_id in stats_jugadores:
            st = stats_jugadores[ev.jugador_id]
            if ev.tipo in ("REBOTE_OF", "REBOTE_DEF"):
                st["rebotes"] += 1
            elif ev.tipo == "ASISTENCIA":
                st["asistencias"] += 1
            elif ev.tipo == "ROBO":
                st["robos"] += 1
            elif ev.tipo == "TAPA":
                st["tapas"] += 1
            elif ev.tipo == "PERDIDA":
                st["perdidas"] += 1

    return {
        "partido_id": partido.id,
        "local": partido.nombre_local,
        "visitante": partido.nombre_visitante,
        "cuarto": partido.cuarto_actual,
        "estado": partido.estado,
        "marcador": puntos,
        "faltas_equipo": {
            "LOCAL": {"cantidad": faltas_equipo_cuarto["LOCAL"], "bonus": faltas_equipo_cuarto["LOCAL"] >= 5},
            "VISITANTE": {"cantidad": faltas_equipo_cuarto["VISITANTE"], "bonus": faltas_equipo_cuarto["VISITANTE"] >= 5},
        },
        "jugadores": list(stats_jugadores.values()),
        "tiempos_muertos": {
            "LOCAL": tiempos_muertos_restantes(db, partido, "LOCAL"),
            "VISITANTE": tiempos_muertos_restantes(db, partido, "VISITANTE"),
        },
        "eventos": [
            {
                "id": ev.id,
                "equipo": ev.equipo,
                "jugador_id": ev.jugador_id,
                "jugador": (
                    f"#{stats_jugadores[ev.jugador_id]['numero']} {stats_jugadores[ev.jugador_id]['nombre']}"
                    if ev.jugador_id in stats_jugadores
                    else "Equipo"
                ),
                "cuarto": ev.cuarto,
                "reloj": ev.reloj,
                "tipo": ev.tipo,
                "valor": ev.valor,
            }
            for ev in eventos[:20]
        ],
    }


def tiempos_muertos_restantes(db: Session, partido: Partido, equipo: str) -> int:
    cuarto = partido.cuarto_actual
    if cuarto in (1, 2):
        limite = 2
        usados = db.query(Evento).filter(
            Evento.partido_id == partido.id,
            Evento.equipo == equipo,
            Evento.tipo == "TIEMPO_MUERTO",
            Evento.cuarto.in_([1, 2])
        ).count()
    elif cuarto in (3, 4):
        limite = 3
        usados = db.query(Evento).filter(
            Evento.partido_id == partido.id,
            Evento.equipo == equipo,
            Evento.tipo == "TIEMPO_MUERTO",
            Evento.cuarto.in_([3, 4])
        ).count()
    else:
        limite = 1
        usados = db.query(Evento).filter(
            Evento.partido_id == partido.id,
            Evento.equipo == equipo,
            Evento.tipo == "TIEMPO_MUERTO",
            Evento.cuarto == cuarto
        ).count()

    return max(0, limite - usados)
