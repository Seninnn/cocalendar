
from django.urls import path
from .views import NotificacionListView, MarcarLeidaView, TestJsonView

app_name = 'notificacion'

urlpatterns = [
    # Ruta principal para ver la lista
    path('', NotificacionListView.as_view(), name='lista'), 
    
    # Ruta para marcar notificaciones como leídas (API/POST)
    path('marcar_leida/', MarcarLeidaView.as_view(), name='marcar_leida'), 
    path('marcar_leida/<int:pk>/', MarcarLeidaView.as_view(), name='marcar_leida_individual'),
    
    # Endpoint simple para probar JSON
    path('test_json/', TestJsonView.as_view(), name='test_json'),
]