# api/routers/usuario.py
"""
Router de la API para gestión de usuarios
Endpoints para autenticación, CRUD de usuarios y gestión de días bloqueados
"""
from ninja import Router  # type: ignore
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.db.models import Q
from typing import List, Optional

from ..schemas.usuario import (
    UsuarioOut, UsuarioCreate, UsuarioUpdate, 
    LoginRequest, LoginResponse,
    DiaBloqueadoOut, DiaBloqueadoCreate
)
from apps.usuario.models import DiaBloqueado
from ..auth import auth_bearer

User = get_user_model()
router = Router()

# =================================================================
# ENDPOINTS DE AUTENTICACIÓN
# =================================================================

@router.post("/login/", response=LoginResponse, tags=["Auth"])
def login_user(request, data: LoginRequest):
    """
    Autenticar usuario con username/password
    """
    user = authenticate(request, username=data.username, password=data.password)
    if user is not None and user.is_active:
        login(request, user)
        return {
            "success": True,
            "message": "Login exitoso",
            "user": user
        }
    return {
        "success": False,
        "message": "Credenciales inválidas",
        "user": None
    }

@router.post("/logout/", tags=["Auth"])
def logout_user(request):
    """
    Cerrar sesión del usuario actual
    """
    logout(request)
    return {"success": True, "message": "Logout exitoso"}

@router.get("/me/", response=UsuarioOut, tags=["Auth"])
def current_user(request):
    """
    Obtener datos del usuario autenticado actual
    """
    if not request.user.is_authenticated:
        return {"error": "Usuario no autenticado"}, 401
    return request.user

# =================================================================
# ENDPOINTS CRUD DE USUARIOS
# =================================================================

@router.get("/", response=List[UsuarioOut])
def list_usuarios(request, search: Optional[str] = None, limit: int = 50):
    """
    Listar usuarios con filtro de búsqueda opcional
    Parámetros de consulta: ?search=nombre&limit=10
    """
    queryset = User.objects.filter(is_active=True)
    
    if search:
        queryset = queryset.filter(
            Q(nombre__icontains=search) | 
            Q(apellido__icontains=search) | 
            Q(username__icontains=search)
        )
    
    return queryset[:limit]

@router.get("/{user_id}/", response=UsuarioOut)
def get_usuario(request, user_id: int):
    """
    Obtener usuario por ID (parámetro de ruta)
    """
    user = get_object_or_404(User, id=user_id, is_active=True)
    return user

@router.post("/", response=UsuarioOut)
def create_usuario(request, data: UsuarioCreate):
    """
    Crear nuevo usuario
    """
    # Verificar si el username ya existe
    if User.objects.filter(username=data.username).exists():
        return {"error": "El username ya existe"}, 400
    
    # Verificar si el email ya existe
    if User.objects.filter(email=data.email).exists():
        return {"error": "El email ya está registrado"}, 400
    
    user = User.objects.create_user(
        username=data.username,
        password=data.password,
        nombre=data.nombre,
        apellido=data.apellido,
        email=data.email,
        fecha_nacimiento=data.fecha_nacimiento,
        telefono=data.telefono
    )
    return user

@router.put("/{user_id}/", response=UsuarioOut)
def update_usuario(request, user_id: int, data: UsuarioUpdate):
    """
    Actualizar datos de usuario (requiere autenticación)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    # Solo el propio usuario o superuser puede editar
    if request.user.id != user_id and not request.user.is_superuser:
        return {"error": "Acceso denegado"}, 403
    
    user = get_object_or_404(User, id=user_id)
    
    # Actualizar campos si se proporcionan
    update_data = data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    user.save()
    return user

@router.delete("/{user_id}/")
def delete_usuario(request, user_id: int):
    """
    Eliminar usuario (soft delete - marca como inactivo)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    if request.user.id != user_id and not request.user.is_superuser:
        return {"error": "Acceso denegado"}, 403
    
    user = get_object_or_404(User, id=user_id)
    user.is_active = False
    user.save()
    
    return {"success": True, "message": "Usuario eliminado correctamente"}

# =================================================================
# ENDPOINTS DE DÍAS BLOQUEADOS
# =================================================================

@router.get("/{user_id}/dias-bloqueados/", response=List[DiaBloqueadoOut])
def list_dias_bloqueados(request, user_id: int):
    """
    Listar días bloqueados de un usuario
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    user = get_object_or_404(User, id=user_id)
    dias_bloqueados = DiaBloqueado.objects.filter(usuario=user).order_by('fecha')
    return dias_bloqueados

@router.post("/{user_id}/dias-bloqueados/", response=DiaBloqueadoOut)
def create_dia_bloqueado(request, user_id: int, data: DiaBloqueadoCreate):
    """
    Crear nuevo día bloqueado para usuario
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    if request.user.id != user_id and not request.user.is_superuser:
        return {"error": "Acceso denegado"}, 403
    
    user = get_object_or_404(User, id=user_id)
    
    # Verificar si ya existe un bloqueo para esa fecha
    if DiaBloqueado.objects.filter(usuario=user, fecha=data.fecha).exists():
        return {"error": "Ya existe un bloqueo para esa fecha"}, 400
    
    dia_bloqueado = DiaBloqueado.objects.create(
        usuario=user,
        fecha=data.fecha,
        motivo=data.motivo
    )
    
    return dia_bloqueado

@router.delete("/{user_id}/dias-bloqueados/{dia_id}/")
def delete_dia_bloqueado(request, user_id: int, dia_id: int):
    """
    Eliminar día bloqueado específico
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    if request.user.id != user_id and not request.user.is_superuser:
        return {"error": "Acceso denegado"}, 403
    
    dia_bloqueado = get_object_or_404(DiaBloqueado, id=dia_id, usuario_id=user_id)
    dia_bloqueado.delete()
    
    return {"success": True, "message": "Día bloqueado eliminado correctamente"}