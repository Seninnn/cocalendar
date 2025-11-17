from django.views.generic import ListView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.core.exceptions import ObjectDoesNotExist
import logging
from .models import Notificacion

#   Configurar logging apropiado
logger = logging.getLogger(__name__)

# Endpoint simple para probar JSON
class TestJsonView(View):
    def post(self, request, *args, **kwargs):
        logger.debug("🧪 Test JSON endpoint called")
        return JsonResponse({'status': 'test_ok', 'message': 'JSON response working'})

# Listado de Notificaciones
class NotificacionListView(LoginRequiredMixin, ListView):
    model = Notificacion
    template_name = 'notificacion/notificacion_listado.html'
    context_object_name = 'notificaciones'
    
    def get_queryset(self):
        #    PUNTO 2: Filtrar solo notificaciones NO LEÍDAS para que las leídas "desaparezcan"
        return self.request.user.notificaciones.filter(leida=False).order_by('-fecha_hora')  # type: ignore


class MarcarLeidaView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        notificacion_id = request.POST.get('id')
        logger.debug(f"🔍 MarcarLeidaView POST - ID: {notificacion_id}, User: {request.user}")
        
        if not notificacion_id:
            logger.warning(f"  No se proporcionó ID de notificación")
            return JsonResponse({'status': 'error', 'message': 'ID de notificación no proporcionado.'}, status=400)
            
        if notificacion_id == 'all':
            # Marcar todas las notificaciones no leídas del usuario
            logger.debug(f"🔍 Marcando todas las notificaciones para usuario: {request.user}")
            count = Notificacion.objects.filter(id_usuario=request.user, leida=False).update(leida=True)
            logger.debug(f"✅ Se marcaron {count} notificaciones como leídas")
            
            response_data = {'status': 'ok', 'count': count}
            logger.debug(f"🔍 Enviando respuesta JSON: {response_data}")
            return JsonResponse(response_data)
        
        try:
            # Intentar encontrar la notificación
            logger.debug(f"Marcando notificación ID: {notificacion_id} para usuario: {request.user.pk}")
            notificacion = Notificacion.objects.get(pk=notificacion_id, id_usuario=request.user)
            
            # Si se encuentra, marcar y guardar
            if not notificacion.leida:
                notificacion.leida = True
                notificacion.save()
            
            return JsonResponse({'status': 'ok'})
            
        except ObjectDoesNotExist:
            #  ERROR EXPLICITO: No se encontró la notificación para este usuario/ID
            return JsonResponse({
                'status': 'error', 
                'message': f'Notificación {notificacion_id} no encontrada o no pertenece al usuario.'
            }, status=404) 
            
        except Exception as e:
            #  ERROR GENÉRICO: Cualquier otro error de base de datos o interno
            return JsonResponse({'status': 'error', 'message': f'Error interno al guardar: {str(e)}'}, status=500)