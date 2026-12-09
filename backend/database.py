"""Configuración de conexión y sesión de base de datos SQLite con SQLAlchemy."""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Base de datos local en SQLite dentro de la carpeta backend/
DATABASE_URL = "sqlite:///./basket.db"

# check_same_thread=False es necesario en SQLite cuando FastAPI atiende
# peticiones en distintos hilos de ejecución.
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

# Fábrica de sesiones: cada petición HTTP trabajará con su propia sesión
# sin autocommit ni autoflush implícito para controlar las transacciones.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Clase base declarativa de la que heredan todos los modelos ORM.
Base = declarative_base()


def get_db():
    """Provee una sesión de base de datos por petición y asegura su cierre."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
