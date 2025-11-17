# api/schemas/grupo.py
"""
Schemas Pydantic para la API de Grupos
Define estructura de entrada y salida de datos para operaciones de grupos
"""
from pydantic import BaseModel  # type: ignore
from typing import Optional, List
from datetime import datetime
from .usuario import UsuarioOut

class GrupoOut(BaseModel):
    """Schema de salida para datos de grupo"""
    id: int
    nombre: str
    descripcion: Optional[str] = None
    color: str
    fecha_creacion: datetime
    id_admin: UsuarioOut
    miembros_count: Optional[int] = 0
    
    class Config:
        from_attributes = True

class GrupoCreate(BaseModel):
    """Schema para crear nuevo grupo"""
    nombre: str
    descripcion: Optional[str] = None
    color: Optional[str] = "#3788d8"

class GrupoUpdate(BaseModel):
    """Schema para actualizar datos de grupo"""
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    color: Optional[str] = None

class GrupoDetailOut(BaseModel):
    """Schema detallado de grupo con miembros"""
    id: int
    nombre: str
    descripcion: Optional[str] = None
    color: str
    fecha_creacion: datetime
    id_admin: UsuarioOut
    miembros: List[UsuarioOut]
    
    class Config:
        from_attributes = True

class InvitationCreate(BaseModel):
    """Schema para crear invitación a grupo"""
    email: str
    nombre_invitado: Optional[str] = None

class InvitationOut(BaseModel):
    """Schema de salida para invitaciones"""
    id: int
    grupo_id: int
    grupo_nombre: str
    email_invitado: str
    nombre_invitado: Optional[str] = None
    fecha_invitacion: datetime
    aceptada: bool
    
    class Config:
        from_attributes = True