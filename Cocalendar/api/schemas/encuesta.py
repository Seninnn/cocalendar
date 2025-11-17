# api/schemas/encuesta.py
"""
Schemas Pydantic para la API de Encuestas
Define estructura de entrada y salida de datos para operaciones de encuestas y votaciones
"""
from pydantic import BaseModel  # type: ignore
from typing import Optional, List
from datetime import datetime
from .usuario import UsuarioOut
from .grupo import GrupoOut

class OpcionEncuestaOut(BaseModel):
    """Schema para opciones de encuesta"""
    id_opcion: int
    texto_opcion: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    conteo_votos: Optional[int] = 0
    usuario_voto: Optional[bool] = False
    
    class Config:
        from_attributes = True

class EncuestaOut(BaseModel):
    """Schema de salida para datos de encuesta"""
    id_encuesta: int
    pregunta: Optional[str] = None
    tipo: str  # EVENTO, GENERAL
    fecha_creacion: datetime
    fecha_limite_votacion: Optional[datetime] = None
    votacion_cerrada: bool
    creador: UsuarioOut
    grupo: GrupoOut
    opciones: Optional[List[OpcionEncuestaOut]] = []
    
    class Config:
        from_attributes = True

class EncuestaCreate(BaseModel):
    """Schema para crear nueva encuesta"""
    pregunta: str
    tipo: str = "GENERAL"
    fecha_limite_votacion: Optional[datetime] = None
    grupo_id: int
    opciones_texto: Optional[List[str]] = []

class OpcionCreate(BaseModel):
    """Schema para crear opción de encuesta"""
    texto_opcion: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None

class VotoCreate(BaseModel):
    """Schema para registrar voto"""
    opcion_id: int

class VotoOut(BaseModel):
    """Schema de salida para voto"""
    id: int
    encuesta_id: int
    opcion_id: int
    usuario: UsuarioOut
    fecha_voto: datetime
    
    class Config:
        from_attributes = True

class EncuestaResultadosOut(BaseModel):
    """Schema para resultados de encuesta"""
    id_encuesta: int
    pregunta: str
    total_votos: int
    opciones: List[OpcionEncuestaOut]
    ganadora: Optional[OpcionEncuestaOut] = None
    votacion_cerrada: bool
    
    class Config:
        from_attributes = True