# api/routers/evento.py
# type: ignore
"""
Router de la API para gestión de eventos
Endpoints para CRUD de eventos y obtener eventos del calendario
"""
from ninja import Router  # type: ignore
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import reverse
from typing import List, Optional
from datetime import datetime

from ..schemas.evento import (
    EventoOut, EventoCreate, EventoUpdate, EventoCalendarOut
)
from apps.evento.models import Evento
from apps.grupo.models import Grupo, UsuarioGrupo
from apps.usuario.models import DiaBloqueado

User = get_user_model()
router = Router()

# =================================================================
# ENDPOINTS CRUD DE EVENTOS
# =================================================================

@router.get("/", response=List[EventoOut])
def list_eventos(request, 
                grupo_id: Optional[int] = None,
                tipo: Optional[str] = None,
                search: Optional[str] = None,
                limit: int = 50):
    """
    Listar eventos del usuario con filtros opcionales
    Parámetros: ?grupo_id=1&tipo=DEFINIDO&search=reunion&limit=20
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    # Filtrar eventos de grupos donde el usuario es miembro
    grupos_ids = request.user.grupos_pertenece.values_list('id', flat=True)
    eventos = Evento.objects.filter(
        Q(id_grupo__in=grupos_ids) | Q(id_creador=request.user)
    ).distinct()
    
    # Aplicar filtros opcionales
    if grupo_id:
        eventos = eventos.filter(id_grupo_id=grupo_id)
    
    if tipo:
        eventos = eventos.filter(tipo=tipo)
    
    if search:
        eventos = eventos.filter(
            Q(titulo__icontains=search) | Q(descripcion__icontains=search)
        )
    
    return eventos.order_by('-fecha_inicio')[:limit]

@router.get("/{evento_id}/", response=EventoOut)
def get_evento(request, evento_id: int):
    """
    Obtener evento específico por ID
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    evento = get_object_or_404(Evento, pk=evento_id)
    
    # Verificar acceso - debe ser miembro del grupo o creador
    es_creador = request.user == evento.id_creador
    es_miembro = evento.id_grupo.miembros.filter(id=request.user.id).exists()
    
    if not es_creador and not es_miembro:
        return {"error": "Acceso denegado"}, 403
    
    return evento

@router.post("/", response=EventoOut)
def create_evento(request, data: EventoCreate):
    """
    Crear nuevo evento
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=data.id_grupo)
    
    # Verificar que el usuario sea miembro del grupo
    if not grupo.miembros.filter(id=request.user.id).exists():
        return {"error": "No eres miembro de este grupo"}, 403
    
    # Crear evento
    evento = Evento.objects.create(
        titulo=data.titulo,
        descripcion=data.descripcion,
        fecha_inicio=data.fecha_inicio,
        fecha_fin=data.fecha_fin,
        lugar=data.lugar,
        tipo=data.tipo,
        id_grupo=grupo,
        id_creador=request.user
    )
    
    return evento

@router.put("/{evento_id}/", response=EventoOut)
def update_evento(request, evento_id: int, data: EventoUpdate):
    """
    Actualizar evento existente
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    evento = get_object_or_404(Evento, pk=evento_id)
    
    # Solo el creador o admin del grupo pueden editar
    es_creador = request.user == evento.id_creador
    es_admin_grupo = request.user == evento.id_grupo.id_admin
    
    if not es_creador and not es_admin_grupo:
        return {"error": "Acceso denegado"}, 403
    
    # Actualizar campos proporcionados
    update_data = data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(evento, field, value)
    
    evento.save()
    return evento

@router.delete("/{evento_id}/")
def delete_evento(request, evento_id: int):
    """
    Eliminar evento
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    evento = get_object_or_404(Evento, pk=evento_id)
    
    # Solo el creador o admin del grupo pueden eliminar
    es_creador = request.user == evento.id_creador
    es_admin_grupo = request.user == evento.id_grupo.id_admin
    
    if not es_creador and not es_admin_grupo:
        return {"error": "Acceso denegado"}, 403
    
    evento.delete()
    return {"success": True, "message": "Evento eliminado correctamente"}

# =================================================================
# ENDPOINTS PARA CALENDARIO
# =================================================================

@router.get("/calendario/feed/", response=List[EventoCalendarOut])
def eventos_calendar_feed(request, 
                         start: Optional[str] = None,
                         end: Optional[str] = None):
    """
    Feed de eventos para calendario (formato FullCalendar)
    Parámetros: ?start=2024-01-01&end=2024-01-31
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    # Obtener grupos del usuario
    grupos_ids = request.user.grupos_pertenece.values_list('id', flat=True)
    eventos = Evento.objects.filter(
        id_grupo__in=grupos_ids,
        tipo=Evento.TIPO_DEFINIDO,
        fecha_inicio__isnull=False
    )
    
    # Filtrar por rango de fechas si se proporciona
    if start:
        try:
            start_date = datetime.fromisoformat(start.replace('Z', '+00:00'))
            eventos = eventos.filter(fecha_inicio__gte=start_date)
        except ValueError:
            pass
    
    if end:
        try:
            end_date = datetime.fromisoformat(end.replace('Z', '+00:00'))
            eventos = eventos.filter(fecha_inicio__lte=end_date)
        except ValueError:
            pass
    
    calendar_eventos = []
    for evento in eventos:
        calendar_eventos.append({
            "id": evento.pk,
            "title": evento.titulo,
            "start": evento.fecha_inicio.isoformat() if evento.fecha_inicio else "",
            "end": evento.fecha_fin.isoformat() if evento.fecha_fin else evento.fecha_inicio.isoformat(),
            "color": getattr(evento.id_grupo, 'color', '#3788d8'),
            "tipo": evento.tipo,
            "grupo_nombre": evento.id_grupo.nombre
        })
    
    return calendar_eventos

@router.get("/{evento_id}/conflictos/")
def check_conflictos_fecha(request, evento_id: int):
    """
    Verificar conflictos de fecha para un evento específico
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    evento = get_object_or_404(Evento, pk=evento_id)
    
    if not evento.fecha_inicio:
        return {"conflictos": [], "tiene_conflictos": False}
    
    fecha_evento = evento.fecha_inicio.date()
    grupo = evento.id_grupo
    
    # Obtener miembros del grupo
    miembros_ids = grupo.miembros.values_list('id', flat=True)
    
    # Buscar días bloqueados para esa fecha
    bloqueos = DiaBloqueado.objects.filter(
        usuario__in=miembros_ids,
        fecha=fecha_evento
    ).select_related('usuario')
    
    conflictos_data = []
    for bloqueo in bloqueos:
        conflictos_data.append({
            "usuario_id": bloqueo.usuario.id,
            "usuario_nombre": f"{bloqueo.usuario.nombre} {bloqueo.usuario.apellido}",
            "motivo": bloqueo.motivo,
            "fecha": bloqueo.fecha.isoformat()
        })
    
    return {
        "conflictos": conflictos_data,
        "tiene_conflictos": len(conflictos_data) > 0,
        "total_conflictos": len(conflictos_data)
    }

# =================================================================
# ENDPOINTS DE ESTADÍSTICAS
# =================================================================

@router.get("/estadisticas/")
def eventos_estadisticas(request):
    """
    Obtener estadísticas de eventos del usuario
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupos_ids = request.user.grupos_pertenece.values_list('id', flat=True)
    
    stats = {
        "total_eventos": Evento.objects.filter(
            Q(id_grupo__in=grupos_ids) | Q(id_creador=request.user)
        ).count(),
        "eventos_definidos": Evento.objects.filter(
            Q(id_grupo__in=grupos_ids) | Q(id_creador=request.user),
            tipo=Evento.TIPO_DEFINIDO
        ).count(),
        "eventos_propuestos": Evento.objects.filter(
            Q(id_grupo__in=grupos_ids) | Q(id_creador=request.user),
            tipo=Evento.TIPO_PROPUESTO
        ).count(),
        "eventos_creados_por_mi": Evento.objects.filter(
            id_creador=request.user
        ).count()
    }
    
    return stats