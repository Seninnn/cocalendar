from django.urls import path
from .views import (
    EncuestaListView, 
    EncuestaCreateView, 
    EncuestaDetailView, 
    VotarEncuestaView,
    EncuestaResultadosView,
    EncuestaDeleteView)

app_name = 'encuesta'

urlpatterns = [
    # Listado de Encuestas
    path('listado/', EncuestaListView.as_view(), name='encuesta_listado'),
    
    # Creación de Encuesta
    path('<int:grupo_pk>/crear/', EncuestaCreateView.as_view(), name='encuesta_crear'),

    # Creación de Encuesta (SIN grupo_pk - usado para el botón del Listado General) 
    path('crear/', EncuestaCreateView.as_view(), name='encuesta_crear_listado'),
    
    # Detalle de Encuesta (PK basado en id_encuesta)
    path('<int:pk>/', EncuestaDetailView.as_view(), name='encuesta_detalle'),

    # Usando 'votar_encuesta' como nombre
    path('<int:pk>/votar/', VotarEncuestaView.as_view(), name='votar_encuesta'),

    # Resultados
    path('<int:pk>/resultados/', EncuestaResultadosView.as_view(), name='encuesta_resultados'),

    # Eliminación
    path('<int:pk>/eliminar/', EncuestaDeleteView.as_view(), name='encuesta_eliminar'),
    
    
]