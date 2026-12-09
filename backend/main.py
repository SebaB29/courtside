"""Aplicación FastAPI y endpoints REST para la gestión de partidos de básquet."""

from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Evento, Jugador, Partido
from rules import (
    TIPOS_FALTA,
    evaluar_estado_jugador,
    obtener_resumen_tablero,
    validar_cinco_en_cancha,
    validar_tiempo_muerto,
)

# Crea las tablas en SQLite si todavía no existen al iniciar la aplicación.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Basket Scorer API")

# Permite que el frontend servido desde otro puerto local (ej. 5500) consuma la API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

VALORES_PUNTOS = {
    "PUNTOS_1": 1,
    "PUNTOS_2": 2,
    "PUNTOS_3": 3,
}

TIPOS_EVENTO_VALIDOS = (
    set(VALORES_PUNTOS.keys())
    | {
        "TIRO_ERRADO_1",
        "TIRO_ERRADO_2",
        "TIRO_ERRADO_3",
        "REBOTE_OF",
        "REBOTE_DEF",
        "ASISTENCIA",
        "ROBO",
        "TAPA",
        "PERDIDA",
        "TIEMPO_MUERTO",
    }
    | TIPOS_FALTA
)


# --- Schemas ---


class JugadorInput(BaseModel):
    """Datos mínimos para registrar un jugador en la carga inicial."""

    numero: str
    nombre: str


class CrearPartidoInput(BaseModel):
    """Payload para crear un partido y cargar ambos planteles."""

    nombre_local: str
    nombre_visitante: str
    jugadores_local: List[JugadorInput]
    jugadores_visitante: List[JugadorInput]


class QuintetosInput(BaseModel):
    """Identificadores de los cinco titulares iniciales por equipo."""

    titulares_local_ids: List[int]
    titulares_visitante_ids: List[int]


class SustitucionInput(BaseModel):
    """Datos para realizar un cambio entre un jugador en cancha y un suplente."""

    equipo: str  # "LOCAL" o "VISITANTE"
    sale_jugador_id: int
    entra_jugador_id: int
    reloj: str = "10:00"


class EventoInput(BaseModel):
    """Datos para registrar una jugada, falta, tiempo muerto o estadística."""

    equipo: str  # "LOCAL" o "VISITANTE"
    tipo: str
    jugador_id: Optional[int] = None
    reloj: str = "10:00"


def _revertir_evento_si_aplica(db: Session, evento: Evento):
    """Revierte efectos en cancha/banco al eliminar o deshacer una sustitución."""
    if evento.tipo == "SUSTITUCION" and evento.jugador_id and evento.jugador_entrante_id:
        sale = db.query(Jugador).filter_by(id=evento.jugador_id).first()
        entra = db.query(Jugador).filter_by(
            id=evento.jugador_entrante_id).first()
        if sale and entra and not sale.descalificado:
            sale.en_cancha = True
            entra.en_cancha = False


# --- Endpoints ---


@app.post("/api/partidos")
def crear_partido(data: CrearPartidoInput, db: Session = Depends(get_db)):
    """Crea un partido en estado de configuración con los planteles cargados."""
    if not data.jugadores_local or not data.jugadores_visitante:
        raise HTTPException(
            status_code=400, detail="Ambos equipos deben tener jugadores."
        )

    partido = Partido(
        nombre_local=data.nombre_local.strip(),
        nombre_visitante=data.nombre_visitante.strip(),
        cuarto_actual=1,
        estado="configuracion",
    )
    db.add(partido)
    db.flush()

    for j in data.jugadores_local:
        db.add(
            Jugador(
                partido_id=partido.id,
                equipo="LOCAL",
                numero=j.numero.strip(),
                nombre=j.nombre.strip(),
                en_cancha=False,
                descalificado=False,
            )
        )

    for j in data.jugadores_visitante:
        db.add(
            Jugador(
                partido_id=partido.id,
                equipo="VISITANTE",
                numero=j.numero.strip(),
                nombre=j.nombre.strip(),
                en_cancha=False,
                descalificado=False,
            )
        )

    db.commit()
    db.refresh(partido)
    return obtener_resumen_tablero(db, partido)


@app.post("/api/partidos/{partido_id}/quintetos")
def fijar_quintetos(
    partido_id: int, data: QuintetosInput, db: Session = Depends(get_db)
):
    """Asigna los 5 titulares iniciales de cada equipo e inicia el partido."""
    partido = db.query(Partido).filter_by(id=partido_id).first()
    if not partido:
        raise HTTPException(status_code=404, detail="Partido no encontrado.")

    if len(data.titulares_local_ids) != 5 or len(data.titulares_visitante_ids) != 5:
        raise HTTPException(
            status_code=400, detail="Cada equipo debe tener exactamente 5 titulares."
        )

    jugadores = db.query(Jugador).filter_by(partido_id=partido_id).all()
    ids_validos = {j.id for j in jugadores}
    if not (
        set(data.titulares_local_ids).issubset(ids_validos)
        and set(data.titulares_visitante_ids).issubset(ids_validos)
    ):
        raise HTTPException(
            status_code=400, detail="Algún jugador no pertenece a este partido."
        )

    for j in jugadores:
        if j.descalificado:
            j.en_cancha = False
        elif j.equipo == "LOCAL":
            j.en_cancha = j.id in data.titulares_local_ids
        elif j.equipo == "VISITANTE":
            j.en_cancha = j.id in data.titulares_visitante_ids

    partido.estado = "en_curso"
    db.commit()
    return obtener_resumen_tablero(db, partido)


@app.post("/api/partidos/{partido_id}/sustituir")
def sustituir_jugador(
    partido_id: int, data: SustitucionInput, db: Session = Depends(get_db)
):
    """Realiza un cambio entre jugadores del mismo equipo y registra el evento."""
    partido = db.query(Partido).filter_by(id=partido_id).first()
    if not partido:
        raise HTTPException(status_code=404, detail="Partido no encontrado.")

    equipo = data.equipo.upper()
    if equipo not in ("LOCAL", "VISITANTE"):
        raise HTTPException(status_code=400, detail="Equipo inválido.")

    sale = (
        db.query(Jugador)
        .filter_by(id=data.sale_jugador_id, partido_id=partido_id, equipo=equipo)
        .first()
    )
    entra = (
        db.query(Jugador)
        .filter_by(id=data.entra_jugador_id, partido_id=partido_id, equipo=equipo)
        .first()
    )

    if not sale or not entra:
        raise HTTPException(
            status_code=404, detail="Jugador no encontrado en el equipo."
        )

    if entra.descalificado:
        raise HTTPException(
            status_code=400, detail="El jugador entrante está descalificado."
        )

    if not entra.en_cancha:
        if sale.en_cancha:
            sale.en_cancha = False
        entra.en_cancha = True

        db.add(
            Evento(
                partido_id=partido.id,
                jugador_id=sale.id,
                jugador_entrante_id=entra.id,
                equipo=equipo,
                cuarto=partido.cuarto_actual,
                reloj=data.reloj,
                tipo="SUSTITUCION",
                valor=0,
            )
        )

    db.commit()
    return obtener_resumen_tablero(db, partido)


@app.post("/api/partidos/{partido_id}/eventos")
def registrar_evento(
    partido_id: int, data: EventoInput, db: Session = Depends(get_db)
):
    """Registra una jugada, falta, estadística o tiempo muerto en el partido."""
    partido = db.query(Partido).filter_by(id=partido_id).first()
    if not partido:
        raise HTTPException(status_code=404, detail="Partido no encontrado.")
    if partido.estado == "finalizado":
        raise HTTPException(status_code=400, detail="El partido ya finalizó.")

    equipo = data.equipo.upper()
    if equipo not in ("LOCAL", "VISITANTE"):
        raise HTTPException(status_code=400, detail="Equipo inválido.")

    tipo = data.tipo.upper()
    if tipo not in TIPOS_EVENTO_VALIDOS:
        raise HTTPException(
            status_code=400, detail=f"Tipo de evento no soportado: {tipo}"
        )

    if tipo == "TIEMPO_MUERTO":
        ok, msg = validar_tiempo_muerto(db, partido, equipo)
        if not ok:
            raise HTTPException(status_code=400, detail=msg)
        jugador = None
    else:
        if data.jugador_id is None:
            raise HTTPException(
                status_code=400, detail="Este evento requiere un jugador_id."
            )
        jugador = (
            db.query(Jugador)
            .filter_by(id=data.jugador_id, partido_id=partido_id, equipo=equipo)
            .first()
        )
        if not jugador:
            raise HTTPException(
                status_code=404, detail="Jugador no encontrado en ese equipo."
            )
        if jugador.descalificado:
            raise HTTPException(
                status_code=400, detail="El jugador está descalificado."
            )
        if not jugador.en_cancha:
            raise HTTPException(
                status_code=400,
                detail="Solo pueden registrar acciones los jugadores en cancha.",
            )

    evento = Evento(
        partido_id=partido.id,
        jugador_id=jugador.id if jugador else None,
        equipo=equipo,
        cuarto=partido.cuarto_actual,
        reloj=data.reloj,
        tipo=tipo,
        valor=VALORES_PUNTOS.get(tipo, 0),
    )
    db.add(evento)
    db.commit()

    alerta_descalificacion = None
    if jugador and tipo in TIPOS_FALTA:
        descalificado, msg = evaluar_estado_jugador(db, jugador)
        if descalificado:
            alerta_descalificacion = msg

    resumen = obtener_resumen_tablero(db, partido)
    resumen["alerta"] = alerta_descalificacion
    return resumen


@app.post("/api/partidos/{partido_id}/deshacer")
def deshacer_ultimo_evento(partido_id: int, db: Session = Depends(get_db)):
    """Elimina el último evento registrado y reevalúa estados afectados."""
    partido = db.query(Partido).filter_by(id=partido_id).first()
    if not partido:
        raise HTTPException(status_code=404, detail="Partido no encontrado.")

    ultimo = (
        db.query(Evento)
        .filter_by(partido_id=partido_id)
        .order_by(Evento.id.desc())
        .first()
    )
    if not ultimo:
        raise HTTPException(
            status_code=400, detail="No hay eventos para deshacer."
        )

    _revertir_evento_si_aplica(db, ultimo)
    jugador_id = ultimo.jugador_id
    es_falta = ultimo.tipo in TIPOS_FALTA

    db.delete(ultimo)
    db.commit()

    if jugador_id and es_falta:
        jugador = db.query(Jugador).filter_by(id=jugador_id).first()
        if jugador:
            evaluar_estado_jugador(db, jugador)

    return obtener_resumen_tablero(db, partido)


@app.delete("/api/partidos/{partido_id}/eventos/{evento_id}")
def eliminar_evento_puntual(
    partido_id: int, evento_id: int, db: Session = Depends(get_db)
):
    """Elimina un evento específico por su ID sin alterar el resto del historial."""
    partido = db.query(Partido).filter_by(id=partido_id).first()
    if not partido:
        raise HTTPException(status_code=404, detail="Partido no encontrado.")

    evento = (
        db.query(Evento).filter_by(id=evento_id, partido_id=partido_id).first()
    )
    if not evento:
        raise HTTPException(
            status_code=404, detail="Evento no encontrado en este partido."
        )

    _revertir_evento_si_aplica(db, evento)
    jugador_id = evento.jugador_id
    es_falta = evento.tipo in TIPOS_FALTA

    db.delete(evento)
    db.commit()

    if jugador_id and es_falta:
        jugador = db.query(Jugador).filter_by(id=jugador_id).first()
        if jugador:
            evaluar_estado_jugador(db, jugador)

    return obtener_resumen_tablero(db, partido)


@app.post("/api/partidos/{partido_id}/avanzar-cuarto")
def avanzar_cuarto(
    partido_id: int, finalizar: bool = False, db: Session = Depends(get_db)
):
    """Avanza al siguiente cuarto/tiempo extra o marca el partido como finalizado."""
    partido = db.query(Partido).filter_by(id=partido_id).first()
    if not partido:
        raise HTTPException(status_code=404, detail="Partido no encontrado.")

    if finalizar:
        partido.estado = "finalizado"
    else:
        partido.cuarto_actual += 1
        partido.estado = "en_curso"

    db.commit()
    return obtener_resumen_tablero(db, partido)


@app.get("/api/partidos/{partido_id}/tablero")
def ver_tablero(partido_id: int, db: Session = Depends(get_db)):
    """Devuelve el estado actual del tablero y la validación de quintetos."""
    partido = db.query(Partido).filter_by(id=partido_id).first()
    if not partido:
        raise HTTPException(status_code=404, detail="Partido no encontrado.")

    return {
        "quintetos_validos": validar_cinco_en_cancha(db, partido_id),
        **obtener_resumen_tablero(db, partido),
    }
