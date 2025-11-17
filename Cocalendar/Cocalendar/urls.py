
from django.contrib import admin
from django.urls import path, include

from api.main import api

urlpatterns = [
    path('admin/', admin.site.urls),
    
    path('api/', api.urls),
    
    path('', include('apps.usuario.urls')),

    path('calendario/', include('apps.calendario.urls', namespace='calendario')),
    path('encuesta/', include('apps.encuesta.urls')),
    path('evento/', include('apps.evento.urls')),
    path('grupo/', include('apps.grupo.urls')),
    path('notificacion/', include('apps.notificacion.urls')),
]