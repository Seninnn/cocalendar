# api/schemas/evento.py
"""
Schemas Pydantic para la API de Eventos
Define estructura de entrada y salida de datos para operaciones de eventos
"""
from pydantic import BaseModel  # type: ignore
from typing import Optional, List
from datetime import datetime
from .usuario import UsuarioOut
from .grupo import GrupoOut

class EventoOut(BaseModel):
    """Schema de salida para datos de evento"""
    pk: int
    titulo: str
    descripcion: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    lugar: Optional[str] = None
    tipo: str  # DEFINIDO, PROPUESTO, etc.
    id_creador: UsuarioOut
    id_grupo: GrupoOut
    fecha_creacion: datetime
    
    class Config:
        from_attributes = True

class EventoCreate(BaseModel):
    """Schema para crear nuevo evento"""
    titulo: str
    descripcion: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    lugar: Optional[str] = None
    tipo: str = "DEFINIDO"
    id_grupo: int

class EventoUpdate(BaseModel):
    """Schema para actualizar evento"""
    titulo: Optional[str] = None
    descripcion: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    lugar: Optional[str] = None
    tipo: Optional[str] = None

class EventoCalendarOut(BaseModel):
    """Schema simplificado para vista de calendario"""
    id: int
    title: str
    start: str  # ISO format datetime
    end: Optional[str] = None  # ISO format datetime
    color: str
    tipo: str
    grupo_nombre: str
    
    class Config:
        from_attributes = True