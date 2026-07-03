from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Retroalimentacion(Base):
    __tablename__ = "tbl_t_retroalimentacion_llm"
    __table_args__ = {"schema": "comun"}

    id_retroalimentacion = Column(Integer, primary_key=True, autoincrement=True)
    partida_estudiante_id = Column(Integer, nullable=False)
    preguntas_falladas = Column(JSONB, nullable=True)
    prompt_enviado = Column(Text, nullable=True)
    respuesta_llm = Column(Text, nullable=True)
    modelo_usado = Column(String(100), nullable=True)
    fecha_creacion = Column(DateTime(timezone=True), default=datetime.utcnow)
    usuario_creacion = Column(Integer, nullable=True)
    fecha_modificacion = Column(DateTime(timezone=True), default=datetime.utcnow)
    usuario_modificacion = Column(Integer, nullable=True)
    estado = Column(Boolean, default=True)
