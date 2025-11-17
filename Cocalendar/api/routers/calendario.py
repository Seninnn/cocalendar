# api/routers/calendario.py
# type: ignore
"""
Router de la API para funcionalidades del calendario
Endpoints especializados para la vista de calendario y sincronización
"""
from ninja import Router  # type: ignore
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.db.models import Q, Count
from django.utils import timezone
from typing import List, Optional
from datetime import datetime, date, timedelta

from ..schemas.evento import EventoCalendarOut
from ..schemas.usuario import DiaBloqueadoOut
from apps.evento.models import Evento
from apps.usuario.models import DiaBloqueado
from apps.encuesta.models import Encuesta
from apps.grupo.models import Grupo

User = get_user_model()
router = Router()

# =================================================================
# ENDPOINTS PRINCIPALES DEL CALENDARIO
# =================================================================

@router.get("/eventos/", response=List[EventoCalendarOut])
def calendar_eventos_feed(request, 
                         start: Optional[str] = None,
                         end: Optional[str] = None,
                         grupo_id: Optional[int] = None):
    """
    Feed principal de eventos para el calendario
    Compatible con FullCalendar.js
    Parámetros: ?start=2024-01-01T00:00:00&end=2024-01-31T23:59:59&grupo_id=1
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    # Obtener grupos del usuario
    grupos_ids = request.user.grupos_pertenece.values_list('id', flat=True)
    eventos = Evento.objects.filter(
        id_grupo__in=grupos_ids,
        tipo=Evento.TIPO_DEFINIDO,
        fecha_inicio__isnull=False
    ).select_related('id_grupo', 'id_creador')
    
    # Filtrar por grupo específico si se especifica
    if grupo_id:
        eventos = eventos.filter(id_grupo_id=grupo_id)
    
    # Filtrar por rango de fechas si se proporciona
    if start:
        try:
            start_date = datetime.fromisoformat(start.replace('Z', '+00:00'))
            eventos = eventos.filter(fecha_inicio__gte=start_date)
        except (ValueError, TypeError):
            pass
    
    if end:
        try:
            end_date = datetime.fromisoformat(end.replace('Z', '+00:00'))
            eventos = eventos.filter(fecha_inicio__lte=end_date)
        except (ValueError, TypeError):
            pass
    
    # Formatear eventos para FullCalendar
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

@router.get("/eventos/mes/", response=List[EventoCalendarOut])
def eventos_por_mes(request, year: int, month: int):
    """
    Obtener eventos de un mes específico
    Ejemplo: /api/calendario/eventos/mes/?year=2024&month=3
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    # Validar parámetros
    if not (1 <= month <= 12):
        return {"error": "Mes inválido (1-12)"}, 400
    
    if year < 2020 or year > 2030:
        return {"error": "Año fuera de rango permitido"}, 400
    
    # Calcular inicio y fin del mes
    primer_dia = date(year, month, 1)
    if month == 12:
        ultimo_dia = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        ultimo_dia = date(year, month + 1, 1) - timedelta(days=1)
    
    # Obtener eventos del mes
    grupos_ids = request.user.grupos_pertenece.values_list('id', flat=True)
    eventos = Evento.objects.filter(
        id_grupo__in=grupos_ids,
        tipo=Evento.TIPO_DEFINIDO,
        fecha_inicio__date__range=(primer_dia, ultimo_dia)
    ).select_related('id_grupo')
    
    return [
        {
            "id": evento.pk,
            "title": evento.titulo,
            "start": evento.fecha_inicio.isoformat(),
            "end": evento.fecha_fin.isoformat() if evento.fecha_fin else evento.fecha_inicio.isoformat(),
            "color": evento.id_grupo.color,
            "tipo": evento.tipo,
            "grupo_nombre": evento.id_grupo.nombre
        }
        for evento in eventos
    ]

# =================================================================
# ENDPOINTS DE DÍAS BLOQUEADOS
# =================================================================

@router.get("/dias-bloqueados/", response=List[DiaBloqueadoOut])
def mis_dias_bloqueados(request, 
                       start: Optional[str] = None,
                       end: Optional[str] = None):
    """
    Obtener días bloqueados del usuario actual
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    dias_bloqueados = DiaBloqueado.objects.filter(usuario=request.user)
    
    # Filtrar por rango de fechas si se proporciona
    if start:
        try:
            start_date = datetime.fromisoformat(start).date()
            dias_bloqueados = dias_bloqueados.filter(fecha__gte=start_date)
        except (ValueError, TypeError):
            pass
    
    if end:
        try:
            end_date = datetime.fromisoformat(end).date()
            dias_bloqueados = dias_bloqueados.filter(fecha__lte=end_date)
        except (ValueError, TypeError):
            pass
    
    return dias_bloqueados.order_by('fecha')

@router.get("/disponibilidad/grupo/{grupo_id}/")
def disponibilidad_grupo(request, grupo_id: int, fecha: str):
    """
    Verificar disponibilidad de miembros de grupo para una fecha específica
    Parámetros: ?fecha=2024-03-15
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=grupo_id)
    
    # Verificar que el usuario sea miembro del grupo
    if not grupo.miembros.filter(id=request.user.id).exists():
        return {"error": "No eres miembro de este grupo"}, 403
    
    try:
        fecha_obj = datetime.fromisoformat(fecha).date()
    except (ValueError, TypeError):
        return {"error": "Formato de fecha inválido. Use YYYY-MM-DD"}, 400
    
    # Obtener miembros del grupo
    miembros = grupo.miembros.all()
    
    # Verificar disponibilidad de cada miembro
    disponibilidad = []
    for miembro in miembros:
        tiene_bloqueo = DiaBloqueado.objects.filter(
            usuario=miembro, 
            fecha=fecha_obj
        ).exists()
        
        disponibilidad.append({
            "usuario_id": miembro.id,
            "usuario_nombre": f"{miembro.nombre} {miembro.apellido}",
            "disponible": not tiene_bloqueo,
            "motivo_no_disponible": (
                DiaBloqueado.objects.filter(
                    usuario=miembro, fecha=fecha_obj
                ).first().motivo if tiene_bloqueo else None
            )
        })
    
    # Estadísticas
    total_miembros = len(disponibilidad)
    disponibles = sum(1 for m in disponibilidad if m['disponible'])
    no_disponibles = total_miembros - disponibles
    
    return {
        "fecha": fecha_obj.isoformat(),
        "grupo_id": grupo_id,
        "grupo_nombre": grupo.nombre,
        "total_miembros": total_miembros,
        "disponibles": disponibles,
        "no_disponibles": no_disponibles,
        "porcentaje_disponibilidad": round((disponibles / total_miembros) * 100, 2) if total_miembros > 0 else 0,
        "detalle_miembros": disponibilidad
    }

# =================================================================
# ENDPOINTS DE ENCUESTAS PENDIENTES
# =================================================================

@router.get("/encuestas-pendientes/")
def encuestas_pendientes_usuario(request):
    """
    Obtener encuestas pendientes de voto para el usuario
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    # Encuestas activas de grupos del usuario
    grupos_ids = request.user.grupos_pertenece.values_list('id', flat=True)
    encuestas_activas = Encuesta.objects.filter(
        grupo_id__in=grupos_ids,
        votacion_cerrada=False
    ).filter(
        Q(fecha_limite_votacion__gt=timezone.now()) | Q(fecha_limite_votacion__isnull=True)
    )
    
    # Filtrar encuestas donde el usuario NO ha votado
    from apps.encuesta.models import Voto
    encuestas_sin_voto = []
    
    for encuesta in encuestas_activas:
        tiene_voto = Voto.objects.filter(
            usuario=request.user, 
            encuesta=encuesta
        ).exists()
        
        if not tiene_voto:
            encuestas_sin_voto.append({
                "id_encuesta": encuesta.id_encuesta,
                "pregunta": encuesta.pregunta,
                "tipo": encuesta.tipo,
                "grupo_nombre": encuesta.grupo.nombre,
                "fecha_limite": encuesta.fecha_limite_votacion,
                "dias_restantes": (
                    (encuesta.fecha_limite_votacion.date() - timezone.now().date()).days
                    if encuesta.fecha_limite_votacion else None
                ),
                "total_opciones": encuesta.opcionencuesta_set.count()
            })
    
    return {
        "total_pendientes": len(encuestas_sin_voto),
        "encuestas": encuestas_sin_voto
    }

# =================================================================
# ENDPOINTS DE ESTADÍSTICAS DEL CALENDARIO
# =================================================================

@router.get("/estadisticas/")
def estadisticas_calendario(request, 
                           año: Optional[int] = None):
    """
    Obtener estadísticas del calendario para el año especificado
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    año_actual = año or timezone.now().year
    grupos_ids = request.user.grupos_pertenece.values_list('id', flat=True)
    
    # Eventos del año
    eventos_año = Evento.objects.filter(
        id_grupo__in=grupos_ids,
        fecha_inicio__year=año_actual
    )
    
    # Días bloqueados del año
    dias_bloqueados_año = DiaBloqueado.objects.filter(
        usuario=request.user,
        fecha__year=año_actual
    ).count()
    
    # Encuestas del año
    encuestas_año = Encuesta.objects.filter(
        grupo_id__in=grupos_ids,
        fecha_creacion__year=año_actual
    ).count()
    
    return {
        "año": año_actual,
        "total_eventos": eventos_año.count(),
        "eventos_definidos": eventos_año.filter(tipo=Evento.TIPO_DEFINIDO).count(),
        "eventos_propuestos": eventos_año.filter(tipo=Evento.TIPO_PROPUESTO).count(),
        "dias_bloqueados": dias_bloqueados_año,
        "encuestas_participadas": encuestas_año,
        "grupos_activos": request.user.grupos_pertenece.count()
    }