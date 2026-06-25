from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, SmallInteger
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Retroalimentacion(Base):
    __tablename__ = "tbl_t_retroalimentacion_llm"

    id_retroalimentacion = Column(Integer, primary_key=True, autoincrement=True)
    partida_estudiante_id = Column(Integer, nullable=False)
    preguntas_falladas = Column(Text, nullable=True)
    prompt_enviado = Column(Text, nullable=True)
    respuesta_llm = Column(Text, nullable=True)
    modelo_usado = Column(String(255), nullable=True)
    fecha_creacion = Column(DateTime, default=datetime.utcnow, nullable=False)
    usuario_creacion = Column(String(255), nullable=True)
    fecha_modificacion = Column(DateTime, default=datetime.utcnow, nullable=False)
    usuario_modificacion = Column(String(255), nullable=True)
    estado = Column(SmallInteger, default=1, nullable=False)
