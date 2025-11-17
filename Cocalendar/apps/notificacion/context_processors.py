from .models import Notificacion
from django.db.models import Count

def notificaciones_no_leidas_count(request):

    if request.user.is_authenticated:
        count = Notificacion.objects.filter(
            id_usuario=request.user,
            leida=False
        ).count()
    else:
        count = 0
        
    return {
        'notificaciones_no_leidas_count': count
    }


