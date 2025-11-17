# api/routers/encuesta.py
# type: ignore
"""
Router de la API para gestión de encuestas
Endpoints para CRUD de encuestas, opciones y votaciones
"""
from ninja import Router  # type: ignore
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.db.models import Q, Count
from django.utils import timezone
from typing import List, Optional

from ..schemas.encuesta import (
    EncuestaOut, EncuestaCreate, OpcionCreate,
    VotoCreate, VotoOut, EncuestaResultadosOut
)
from apps.encuesta.models import Encuesta, OpcionEncuesta, Voto
from apps.grupo.models import Grupo

User = get_user_model()
router = Router()

# =================================================================
# ENDPOINTS CRUD DE ENCUESTAS
# =================================================================

@router.get("/", response=List[EncuestaOut])
def list_encuestas(request,
                  grupo_id: Optional[int] = None,
                  tipo: Optional[str] = None,
                  activas: Optional[bool] = None,
                  limit: int = 50):
    """
    Listar encuestas del usuario con filtros
    Parámetros: ?grupo_id=1&tipo=EVENTO&activas=true&limit=20
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    # Filtrar encuestas de grupos del usuario
    grupos_ids = request.user.grupos_pertenece.values_list('id', flat=True)
    encuestas = Encuesta.objects.filter(
        Q(grupo_id__in=grupos_ids) | Q(creador=request.user)
    ).distinct()
    
    # Aplicar filtros opcionales
    if grupo_id:
        encuestas = encuestas.filter(grupo_id=grupo_id)
    
    if tipo:
        encuestas = encuestas.filter(tipo=tipo)
    
    if activas is not None:
        if activas:
            # Encuestas activas: no vencidas y no cerradas
            encuestas = encuestas.filter(
                Q(fecha_limite_votacion__gt=timezone.now()) | Q(fecha_limite_votacion__isnull=True),
                votacion_cerrada=False
            )
        else:
            # Encuestas inactivas: vencidas o cerradas
            encuestas = encuestas.filter(
                Q(fecha_limite_votacion__lte=timezone.now()) | Q(votacion_cerrada=True)
            )
    
    # Prefetch relacionados para optimizar consultas
    encuestas = encuestas.select_related('creador', 'grupo').prefetch_related(
        'opcionencuesta_set'
    )
    
    return encuestas.order_by('-fecha_creacion')[:limit]

@router.get("/{encuesta_id}/", response=EncuestaOut)
def get_encuesta(request, encuesta_id: int):
    """
    Obtener encuesta específica con detalles completos
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    encuesta = get_object_or_404(Encuesta, id_encuesta=encuesta_id)
    
    # Verificar acceso - debe ser miembro del grupo
    if not encuesta.grupo.miembros.filter(id=request.user.id).exists():
        return {"error": "Acceso denegado"}, 403
    
    # Obtener voto del usuario actual si existe
    voto_actual = Voto.objects.filter(usuario=request.user, encuesta=encuesta).first()
    
    # Anotar opciones con conteo de votos
    opciones = encuesta.opcionencuesta_set.annotate(
        conteo_votos=Count('votos')
    ).values(
        'id_opcion', 'texto_opcion', 'fecha_inicio', 'fecha_fin', 'conteo_votos'
    )
    
    # Marcar la opción votada por el usuario
    opciones_data = []
    for opcion in opciones:
        opcion_data = dict(opcion)
        opcion_data['usuario_voto'] = (
            voto_actual and voto_actual.opcion.id_opcion == opcion['id_opcion']
        )
        opciones_data.append(opcion_data)
    
    encuesta_data = {
        "id_encuesta": encuesta.id_encuesta,
        "pregunta": encuesta.pregunta,
        "tipo": encuesta.tipo,
        "fecha_creacion": encuesta.fecha_creacion,
        "fecha_limite_votacion": encuesta.fecha_limite_votacion,
        "votacion_cerrada": encuesta.votacion_cerrada,
        "creador": encuesta.creador,
        "grupo": encuesta.grupo,
        "opciones": opciones_data
    }
    
    return encuesta_data

@router.post("/", response=EncuestaOut)
def create_encuesta(request, data: EncuestaCreate):
    """
    Crear nueva encuesta
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    grupo = get_object_or_404(Grupo, id=data.grupo_id)
    
    # Verificar que sea miembro del grupo
    if not grupo.miembros.filter(id=request.user.id).exists():
        return {"error": "No eres miembro de este grupo"}, 403
    
    # Crear encuesta
    encuesta = Encuesta.objects.create(
        pregunta=data.pregunta,
        tipo=data.tipo,
        fecha_limite_votacion=data.fecha_limite_votacion,
        grupo=grupo,
        creador=request.user
    )
    
    # Crear opciones si se proporcionan
    if data.opciones_texto:
        for texto_opcion in data.opciones_texto:
            OpcionEncuesta.objects.create(
                encuesta=encuesta,
                texto_opcion=texto_opcion
            )
    
    return encuesta

@router.delete("/{encuesta_id}/")
def delete_encuesta(request, encuesta_id: int):
    """
    Eliminar encuesta (solo creador o admin del grupo)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    encuesta = get_object_or_404(Encuesta, id_encuesta=encuesta_id)
    
    # Solo el creador o admin del grupo pueden eliminar
    es_creador = request.user == encuesta.creador
    es_admin_grupo = request.user == encuesta.grupo.id_admin
    
    if not es_creador and not es_admin_grupo:
        return {"error": "Acceso denegado"}, 403
    
    encuesta.delete()
    return {"success": True, "message": "Encuesta eliminada correctamente"}

# =================================================================
# ENDPOINTS DE OPCIONES
# =================================================================

@router.post("/{encuesta_id}/opciones/", response=dict)
def create_opcion(request, encuesta_id: int, data: OpcionCreate):
    """
    Agregar nueva opción a encuesta
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    encuesta = get_object_or_404(Encuesta, id_encuesta=encuesta_id)
    
    # Solo el creador puede agregar opciones
    if request.user != encuesta.creador:
        return {"error": "Solo el creador puede agregar opciones"}, 403
    
    # Verificar que la votación no esté cerrada
    if encuesta.votacion_cerrada:
        return {"error": "La votación ya está cerrada"}, 400
    
    opcion = OpcionEncuesta.objects.create(
        encuesta=encuesta,
        texto_opcion=data.texto_opcion,
        fecha_inicio=data.fecha_inicio,
        fecha_fin=data.fecha_fin
    )
    
    return {
        "id_opcion": opcion.id_opcion,
        "texto_opcion": opcion.texto_opcion,
        "fecha_inicio": opcion.fecha_inicio,
        "fecha_fin": opcion.fecha_fin,
        "message": "Opción creada correctamente"
    }

@router.delete("/{encuesta_id}/opciones/{opcion_id}/")
def delete_opcion(request, encuesta_id: int, opcion_id: int):
    """
    Eliminar opción de encuesta
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    encuesta = get_object_or_404(Encuesta, id_encuesta=encuesta_id)
    opcion = get_object_or_404(OpcionEncuesta, id_opcion=opcion_id, encuesta=encuesta)
    
    # Solo el creador puede eliminar opciones
    if request.user != encuesta.creador:
        return {"error": "Solo el creador puede eliminar opciones"}, 403
    
    # Verificar que la votación no esté cerrada
    if encuesta.votacion_cerrada:
        return {"error": "La votación ya está cerrada"}, 400
    
    opcion.delete()
    return {"success": True, "message": "Opción eliminada correctamente"}

# =================================================================
# ENDPOINTS DE VOTACIÓN
# =================================================================

@router.post("/{encuesta_id}/votar/", response=VotoOut)
def votar_encuesta(request, encuesta_id: int, data: VotoCreate):
    """
    Registrar o cambiar voto en encuesta
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    encuesta = get_object_or_404(Encuesta, id_encuesta=encuesta_id)
    opcion = get_object_or_404(OpcionEncuesta, id_opcion=data.opcion_id, encuesta=encuesta)
    
    # Verificar acceso al grupo
    if not encuesta.grupo.miembros.filter(id=request.user.id).exists():
        return {"error": "Acceso denegado"}, 403
    
    # Verificar que la votación esté activa
    if encuesta.votacion_cerrada:
        return {"error": "La votación está cerrada"}, 400
    
    if encuesta.fecha_limite_votacion and encuesta.fecha_limite_votacion <= timezone.now():
        return {"error": "La votación ha expirado"}, 400
    
    # Buscar voto existente del usuario
    voto_existente = Voto.objects.filter(usuario=request.user, encuesta=encuesta).first()
    
    if voto_existente:
        # Cambiar voto
        voto_existente.opcion = opcion
        voto_existente.save()
        voto = voto_existente
    else:
        # Crear nuevo voto
        voto = Voto.objects.create(
            usuario=request.user,
            encuesta=encuesta,
            opcion=opcion
        )
    
    return voto

@router.delete("/{encuesta_id}/votar/")
def retirar_voto(request, encuesta_id: int):
    """
    Retirar voto de encuesta
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    encuesta = get_object_or_404(Encuesta, id_encuesta=encuesta_id)
    
    # Verificar que la votación esté activa
    if encuesta.votacion_cerrada:
        return {"error": "La votación está cerrada"}, 400
    
    voto = Voto.objects.filter(usuario=request.user, encuesta=encuesta).first()
    if not voto:
        return {"error": "No tienes un voto registrado en esta encuesta"}, 400
    
    voto.delete()
    return {"success": True, "message": "Voto retirado correctamente"}

# =================================================================
# ENDPOINTS DE RESULTADOS
# =================================================================

@router.get("/{encuesta_id}/resultados/", response=EncuestaResultadosOut)
def get_resultados(request, encuesta_id: int):
    """
    Obtener resultados de encuesta
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    encuesta = get_object_or_404(Encuesta, id_encuesta=encuesta_id)
    
    # Verificar acceso
    if not encuesta.grupo.miembros.filter(id=request.user.id).exists():
        return {"error": "Acceso denegado"}, 403
    
    # Obtener opciones con conteo de votos
    opciones = encuesta.opcionencuesta_set.annotate(
        conteo_votos=Count('votos')
    ).order_by('-conteo_votos')
    
    # Determinar opción ganadora
    ganadora = opciones.first() if opciones.exists() and opciones.first().conteo_votos > 0 else None
    
    # Total de votos
    total_votos = Voto.objects.filter(encuesta=encuesta).count()
    
    return {
        "id_encuesta": encuesta.id_encuesta,
        "pregunta": encuesta.pregunta,
        "total_votos": total_votos,
        "opciones": opciones,
        "ganadora": ganadora,
        "votacion_cerrada": encuesta.votacion_cerrada
    }

@router.post("/{encuesta_id}/cerrar/")
def cerrar_votacion(request, encuesta_id: int):
    """
    Cerrar votación manualmente (solo creador o admin)
    """
    if not request.user.is_authenticated:
        return {"error": "Autenticación requerida"}, 401
    
    encuesta = get_object_or_404(Encuesta, id_encuesta=encuesta_id)
    
    # Solo el creador o admin del grupo pueden cerrar
    es_creador = request.user == encuesta.creador
    es_admin_grupo = request.user == encuesta.grupo.id_admin
    
    if not es_creador and not es_admin_grupo:
        return {"error": "Acceso denegado"}, 403
    
    if encuesta.votacion_cerrada:
        return {"error": "La votación ya está cerrada"}, 400
    
    encuesta.votacion_cerrada = True
    encuesta.save()
    
    return {"success": True, "message": "Votación cerrada correctamente"}