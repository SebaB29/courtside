from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Partido(Base):
    __tablename__ = "partidos"

    id = Column(Integer, primary_key=True, index=True)
    nombre_local = Column(String, nullable=False)
    nombre_visitante = Column(String, nullable=False)
    # 1, 2, 3, 4 (5+ = Tiempo Extra)
    cuarto_actual = Column(Integer, default=1)
    # configuracion, en_curso, finalizado
    estado = Column(String, default="configuracion")
    fecha = Column(DateTime, default=datetime.now)

    jugadores = relationship(
        "Jugador", back_populates="partido", cascade="all, delete-orphan")
    eventos = relationship(
        "Evento", back_populates="partido", cascade="all, delete-orphan")


class Jugador(Base):
    __tablename__ = "jugadores"

    id = Column(Integer, primary_key=True, index=True)
    partido_id = Column(Integer, ForeignKey("partidos.id"))
    equipo = Column(String, nullable=False)  # "LOCAL" o "VISITANTE"
    numero = Column(String, nullable=False)
    nombre = Column(String, nullable=False)
    en_cancha = Column(Boolean, default=False)
    descalificado = Column(Boolean, default=False)

    partido = relationship("Partido", back_populates="jugadores")
    eventos = relationship(
        "Evento",
        foreign_keys="[Evento.jugador_id]",
        back_populates="jugador",
    )


class Evento(Base):
    __tablename__ = "eventos"

    id = Column(Integer, primary_key=True, index=True)
    partido_id = Column(Integer, ForeignKey("partidos.id"))
    jugador_id = Column(Integer, ForeignKey("jugadores.id"), nullable=True)
    jugador_entrante_id = Column(
        Integer, ForeignKey("jugadores.id"), nullable=True)
    equipo = Column(String, nullable=False)  # "LOCAL" o "VISITANTE"
    cuarto = Column(Integer, nullable=False)
    reloj = Column(String, default="10:00")

    tipo = Column(String, nullable=False)
    valor = Column(Integer, default=0)
    timestamp = Column(DateTime, default=datetime.now)

    partido = relationship("Partido", back_populates="eventos")
    jugador = relationship("Jugador", foreign_keys=[
                           jugador_id], back_populates="eventos")
    jugador_entrante = relationship(
        "Jugador", foreign_keys=[jugador_entrante_id])
