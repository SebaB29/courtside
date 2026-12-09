"""Modelos ORM de SQLAlchemy para partidos, jugadores y eventos de básquet."""

from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from database import Base


class Partido(Base):
    """Representa un partido completo, su cuarto actual y su estado general."""

    __tablename__ = "partidos"

    id = Column(Integer, primary_key=True, index=True)
    nombre_local = Column(String, nullable=False)
    nombre_visitante = Column(String, nullable=False)
    # 1 a 4 corresponden a cuartos regulares; 5+ representa tiempos extra.
    cuarto_actual = Column(Integer, default=1)
    # Valores esperados: configuracion, en_curso, finalizado.
    estado = Column(String, default="configuracion")
    fecha = Column(DateTime, default=datetime.now)

    jugadores = relationship(
        "Jugador", back_populates="partido", cascade="all, delete-orphan"
    )
    eventos = relationship(
        "Evento", back_populates="partido", cascade="all, delete-orphan"
    )


class Jugador(Base):
    """Representa a un jugador dentro de un partido y su estado en cancha/faltas."""

    __tablename__ = "jugadores"

    id = Column(Integer, primary_key=True, index=True)
    partido_id = Column(Integer, ForeignKey("partidos.id"))
    equipo = Column(String, nullable=False)  # "LOCAL" o "VISITANTE"
    numero = Column(String, nullable=False)
    nombre = Column(String, nullable=False)
    en_cancha = Column(Boolean, default=False)
    descalificado = Column(Boolean, default=False)

    partido = relationship("Partido", back_populates="jugadores")
    # Se especifica foreign_keys porque Evento referencia a Jugador tanto en
    # jugador_id (jugador principal o saliente) como en jugador_entrante_id.
    eventos = relationship(
        "Evento",
        foreign_keys="[Evento.jugador_id]",
        back_populates="jugador",
    )


class Evento(Base):
    """Registra una acción del partido (puntos, faltas, stats, cambios o minutos)."""

    __tablename__ = "eventos"

    id = Column(Integer, primary_key=True, index=True)
    partido_id = Column(Integer, ForeignKey("partidos.id"))
    # En SUSTITUCION guarda al jugador que sale; en el resto, al jugador de la acción.
    jugador_id = Column(Integer, ForeignKey("jugadores.id"), nullable=True)
    # Solo se completa cuando tipo == "SUSTITUCION" para identificar al suplente que entra.
    jugador_entrante_id = Column(
        Integer, ForeignKey("jugadores.id"), nullable=True)
    equipo = Column(String, nullable=False)  # "LOCAL" o "VISITANTE"
    cuarto = Column(Integer, nullable=False)
    reloj = Column(String, default="10:00")

    tipo = Column(String, nullable=False)
    valor = Column(Integer, default=0)
    timestamp = Column(DateTime, default=datetime.now)

    partido = relationship("Partido", back_populates="eventos")
    jugador = relationship(
        "Jugador", foreign_keys=[jugador_id], back_populates="eventos"
    )
    jugador_entrante = relationship(
        "Jugador", foreign_keys=[jugador_entrante_id])
