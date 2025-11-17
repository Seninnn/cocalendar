from django.urls import path
from .views import (
    GrupoCreateView, 
    GrupoListView, 
    GrupoUpdateView, 
    GrupoDeleteView, 
    GrupoDetailView, 
    GrupoManageMembersView, 
    GrupoLeaveView, 
    AcceptInvitationView,
    RejectInvitationView
)

app_name = 'grupo'

urlpatterns = [
    # LISTADO DE GRUPOS (URL base: /grupo/)
    path('', GrupoListView.as_view(), name='lista'),
    
    # CREAR GRUPO (URL: /grupo/crear/)
    path('crear/', GrupoCreateView.as_view(), name='crear'),
    
    # DETALLE DE GRUPO (URL: /grupo/1/)
    path('<int:pk>/', GrupoDetailView.as_view(), name='detalle'),
    
    # ACTUALIZAR GRUPO (URL: /grupo/1/editar/)
    path('<int:pk>/editar/', GrupoUpdateView.as_view(), name='editar'),
    
    # ELIMINAR GRUPO (URL: /grupo/1/eliminar/)
    path('<int:pk>/eliminar/', GrupoDeleteView.as_view(), name='eliminar'),
    
    # GESTIÓN DE MIEMBROS (URL: /grupo/1/miembros/)
    path('<int:pk>/miembros/', GrupoManageMembersView.as_view(), name='gestionar_miembros'),
    
    # RUTA AÑADIDA: ABANDONAR GRUPO
    path('<int:pk>/abandonar/', GrupoLeaveView.as_view(), name='abandonar'),
    
    # URLs de Invitación
    path('invitacion/aceptar/<int:inv_pk>/', AcceptInvitationView.as_view(), name='aceptar_invitacion'),
    path('invitacion/rechazar/<int:inv_pk>/',RejectInvitationView.as_view(), name='rechazar_invitacion'),
]
