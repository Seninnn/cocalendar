from django.views.generic import TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.urls import reverse
import json
import logging
from datetime import datetime
from apps.evento.models import Evento 


logger = logging.getLogger(__name__) 

# VISTA PRINCIPAL DEL CALENDARIO

class VerCalendarioView(LoginRequiredMixin, TemplateView):
    template_name = 'calendario/calendario.html' 
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Usa la URL definida en calendario/urls.py para el feed de eventos.
        context['event_feed_url'] = reverse('calendario:eventos_feed') 
        return context


# VISTA DEL FEED DE EVENTOS

class EventoFeedView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        user = request.user
        
        # Obtener los IDs de los grupos a los que pertenece el usuario.
        try:
            grupos_ids = user.grupos_pertenece.values_list('id', flat=True) 
        except AttributeError:
            logger.error("Fallo al acceder a la relación de grupos. Verificando tabla intermedia UsuarioGrupo.")
            from apps.grupo.models import UsuarioGrupo
            grupos_ids = UsuarioGrupo.objects.filter(
                id_usuario=user
            ).values_list('id_grupo', flat=True)

        # Filtrar Eventos: Solo eventos de esos grupos, que sean 'Definidos' y con fecha de inicio.
        eventos = Evento.objects.filter(
            id_grupo__in=grupos_ids,
            tipo=Evento.TIPO_DEFINIDO, 
            fecha_inicio__isnull=False
        ).select_related('id_grupo').order_by('fecha_inicio')
        
        #  Serialización de Eventos 
        cal_events = []
        for evento in eventos:
            try:
                grupo = evento.id_grupo
                
                # Definir Color: Acceso seguro al color del grupo
                color_evento = '#3F51B5' 
                if grupo and hasattr(grupo, 'color') and grupo.color:
                    color_evento = grupo.color

                # Formato de Fechas (ISO 8601)
                start_iso = evento.fecha_inicio.isoformat() if evento.fecha_inicio else None
                end_iso = None
                
                if evento.fecha_fin:
                    end_iso = evento.fecha_fin.isoformat()
                elif evento.fecha_inicio:
                    end_iso = start_iso 

                if not start_iso:
                    continue

                # Serialización
                cal_events.append({
                    'id': evento.pk,
                    'title': evento.titulo, 
                    'start': start_iso, 
                    'end': end_iso, 
                    'color': color_evento,
                    'groupId': grupo.pk if grupo else None,
                    'url': f'/evento/{evento.pk}/'
                })
            except Exception as e:
                #   Usar logger en lugar de print
                logger.error(f"Error serializando evento ID {evento.pk} (Título: {getattr(evento, 'titulo', 'N/A')}). Causa: {e}")
                continue 

        return JsonResponse(cal_events, safe=False)