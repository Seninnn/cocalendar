# api/routers/grupo.py
# type: ignore
"""
Router de la API para gestión de grupos
Endpoints para CRUD de grupos, gestión de miembros e invitaciones
"""
from ninja import Router  # type: ignore
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.db.models import Q, Count
from typing import List, Optional

from ..schemas.grupo import (
    GrupoOut, GrupoCreate, GrupoUpdate, GrupoDetailOut,
    InvitationCreate, InvitationOut
)
from apps.grupo.models import Grupo, UsuarioGrupo, GrupoInvitation

User = get_user_model()
router = Router()

# =================================================================
# ENDPOINTS CRUD DE GRUPOS
# =================================================================

@router.get("/", response=List[GrupoOut])
def list_grupos(request, search: Optional[str] = None, limit: int = 50):
    """
    Listar grupos del usuario autenticado con búsqueda opcional
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    # Obtener grupos donde el usuario es admin o miembro
    user_grupos = request.user.grupos_pertenece.all()
    
    if search:
        user_grupos = user_grupos.filter(nombre__icontains=search)
    
    # Anotar con conteo de miembros
    grupos = user_grupos.annotate(
        miembros_count=Count('miembros')
    )[:limit]
    
    return grupos

@router.get("/{grupo_id}/", response=GrupoDetailOut)
def get_grupo_detail(request, grupo_id: int):
    """
    Obtener detalles completos de un grupo específico
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    
    # Verificar que el usuario sea miembro o admin
    es_admin = request.user == grupo.id_admin
    es_miembro = grupo.miembros.filter(id=request.user.id).exists()
    
    if not es_admin and not es_miembro:
        return {"error": "Acceso denegado: No eres miembro de este grupo"}, 403
    
    return grupo

@router.post("/", response=GrupoOut)
def create_grupo(request, data: GrupoCreate):
    """
    Crear nuevo grupo (el usuario autenticado será el admin)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = Grupo.objects.create(
        nombre=data.nombre,
        descripcion=data.descripcion,
        color=data.color,
        id_admin=request.user
    )
    
    # Crear relación UsuarioGrupo para el admin
    UsuarioGrupo.objects.create(
        id_usuario=request.user,
        id_grupo=grupo,
        es_admin=True
    )
    
    return grupo

@router.put("/{grupo_id}/", response=GrupoOut)
def update_grupo(request, grupo_id: int, data: GrupoUpdate):
    """
    Actualizar datos de grupo (solo admin)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    
    # Solo el admin puede editar
    if request.user != grupo.id_admin:
        return {"error": "Acceso denegado: Solo el admin puede editar el grupo"}, 403
    
    # Actualizar campos proporcionados
    update_data = data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(grupo, field, value)
    
    grupo.save()
    return grupo

@router.delete("/{grupo_id}/")
def delete_grupo(request, grupo_id: int):
    """
    Eliminar grupo (solo admin)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    
    if request.user != grupo.id_admin:
        return {"error": "Acceso denegado: Solo el admin puede eliminar el grupo"}, 403
    
    grupo.delete()
    return {"success": True, "message": "Grupo eliminado correctamente"}

# =================================================================
# ENDPOINTS DE GESTIÓN DE MIEMBROS
# =================================================================

@router.post("/{grupo_id}/miembros/{user_id}/")
def add_miembro(request, grupo_id: int, user_id: int):
    """
    Agregar miembro a grupo (solo admin)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    usuario = get_object_or_404(User, id=user_id)
    
    if request.user != grupo.id_admin:
        return {"error": "Acceso denegado: Solo el admin puede agregar miembros"}, 403
    
    # Verificar si ya es miembro
    if UsuarioGrupo.objects.filter(id_usuario=usuario, id_grupo=grupo).exists():
        return {"error": "El usuario ya es miembro del grupo"}, 400
    
    UsuarioGrupo.objects.create(
        id_usuario=usuario,
        id_grupo=grupo,
        es_admin=False
    )
    
    return {"success": True, "message": f"Usuario {usuario.username} agregado al grupo"}

@router.delete("/{grupo_id}/miembros/{user_id}/")
def remove_miembro(request, grupo_id: int, user_id: int):
    """
    Remover miembro de grupo (admin o el mismo usuario)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    usuario = get_object_or_404(User, id=user_id)
    
    # Admin puede remover a cualquiera, usuario puede removerse a sí mismo
    es_admin = request.user == grupo.id_admin
    es_mismo_usuario = request.user.id == user_id
    
    if not es_admin and not es_mismo_usuario:
        return {"error": "Acceso denegado"}, 403
    
    # No permitir que el admin se remueva a sí mismo
    if es_admin and es_mismo_usuario:
        return {"error": "El admin no puede removerse del grupo. Transfiere el liderazgo primero."}, 400
    
    usuario_grupo = get_object_or_404(UsuarioGrupo, id_usuario=usuario, id_grupo=grupo)
    usuario_grupo.delete()
    
    return {"success": True, "message": f"Usuario {usuario.username} removido del grupo"}

@router.get("/{grupo_id}/miembros/", response=List[dict])
def list_miembros(request, grupo_id: int):
    """
    Listar miembros de un grupo
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    
    # Verificar acceso
    es_admin = request.user == grupo.id_admin
    es_miembro = grupo.miembros.filter(id=request.user.id).exists()
    
    if not es_admin and not es_miembro:
        return {"error": "Acceso denegado"}, 403
    
    miembros_data = []
    for miembro in grupo.miembros.all():
        usuario_grupo = UsuarioGrupo.objects.get(id_usuario=miembro, id_grupo=grupo)
        miembros_data.append({
            "id": miembro.id,
            "username": miembro.username,
            "nombre": miembro.nombre,
            "apellido": miembro.apellido,
            "email": miembro.email,
            "es_admin": usuario_grupo.es_admin,
            "fecha_ingreso": usuario_grupo.fecha_ingreso
        })
    
    return miembros_data

# =================================================================
# ENDPOINTS DE INVITACIONES
# =================================================================

@router.post("/{grupo_id}/invitaciones/", response=InvitationOut)
def create_invitation(request, grupo_id: int, data: InvitationCreate):
    """
    Crear invitación a grupo (solo admin)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    
    if request.user != grupo.id_admin:
        return {"error": "Acceso denegado: Solo el admin puede enviar invitaciones"}, 403
    
    # Verificar si ya existe una invitación pendiente
    if GrupoInvitation.objects.filter(
        grupo=grupo, 
        email_invitado=data.email, 
        aceptada=False
    ).exists():
        return {"error": "Ya existe una invitación pendiente para este email"}, 400
    
    invitation = GrupoInvitation.objects.create(
        grupo=grupo,
        email_invitado=data.email,
        nombre_invitado=data.nombre_invitado,
        invitado_por=request.user
    )
    
    return {
        "id": invitation.id,
        "grupo_id": grupo.id,
        "grupo_nombre": grupo.nombre,
        "email_invitado": invitation.email_invitado,
        "nombre_invitado": invitation.nombre_invitado,
        "fecha_invitacion": invitation.fecha_invitacion,
        "aceptada": invitation.aceptada
    }

@router.get("/{grupo_id}/invitaciones/", response=List[InvitationOut])
def list_invitations(request, grupo_id: int):
    """
    Listar invitaciones de un grupo
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    
    if request.user != grupo.id_admin:
        return {"error": "Acceso denegado: Solo el admin puede ver invitaciones"}, 403
    
    invitations = GrupoInvitation.objects.filter(grupo=grupo).order_by('-fecha_invitacion')
    
    return [
        {
            "id": inv.id,
            "grupo_id": grupo.id,
            "grupo_nombre": grupo.nombre,
            "email_invitado": inv.email_invitado,
            "nombre_invitado": inv.nombre_invitado,
            "fecha_invitacion": inv.fecha_invitacion,
            "aceptada": inv.aceptada
        }
        for inv in invitations
    ]