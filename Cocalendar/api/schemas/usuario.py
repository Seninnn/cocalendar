# api/schemas/usuario.py
"""
Schemas Pydantic para la API de Usuario
Define estructura de entrada y salida de datos para operaciones de usuario
"""
from pydantic import BaseModel  # type: ignore
from typing import Optional, List
from datetime import datetime, date

class UsuarioOut(BaseModel):
    """Schema de salida para datos de usuario (sin información sensible)"""
    id: int
    username: str
    nombre: str
    apellido: str
    email: str
    fecha_nacimiento: Optional[date] = None
    telefono: Optional[str] = None
    fecha_registro: datetime
    is_active: bool
    
    class Config:
        from_attributes = True

class UsuarioCreate(BaseModel):
    """Schema para crear nuevo usuario"""
    username: str
    password: str
    nombre: str
    apellido: str
    email: str
    fecha_nacimiento: Optional[date] = None
    telefono: Optional[str] = None

class UsuarioUpdate(BaseModel):
    """Schema para actualizar datos de usuario"""
    nombre: Optional[str] = None
    apellido: Optional[str] = None
    email: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    telefono: Optional[str] = None

class LoginRequest(BaseModel):
    """Schema para solicitud de login"""
    username: str
    password: str

class LoginResponse(BaseModel):
    """Schema de respuesta para login exitoso"""
    success: bool
    message: str
    user: Optional[UsuarioOut] = None

class DiaBloqueadoOut(BaseModel):
    """Schema para días bloqueados del usuario"""
    id: int
    fecha: date
    motivo: Optional[str] = None
    fecha_creacion: datetime
    
    class Config:
        from_attributes = True

class DiaBloqueadoCreate(BaseModel):
    """Schema para crear nuevo día bloqueado"""
    fecha: date
    motivo: Optional[str] = None