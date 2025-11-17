from django.urls import path
from .views import EventoCreateView, EventoListView, EventoUpdateView, EventoDeleteView, EventoAPIListView, EventoDetailView, DebugVotacionesView
app_name = 'evento'
urlpatterns = [

    path('', EventoListView.as_view(), name='evento_listado'), 
    
    path('form/', EventoCreateView.as_view(), name='evento_form'),
    
    # Debug para votaciones
    path('debug/votaciones/', DebugVotacionesView.as_view(), name='debug_votaciones'),

    path('<int:pk>/editar/', EventoUpdateView.as_view(), name='evento_editar'),
    

    path('<int:pk>/eliminar/', EventoDeleteView.as_view(), name='evento_eliminar'),
    path('api/', EventoAPIListView.as_view(), name='eventos_api'),
    path('<int:pk>/', EventoDetailView.as_view(), name='detalle'), ]
