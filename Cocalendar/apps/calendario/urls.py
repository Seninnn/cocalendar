from django.urls import path
from .views import VerCalendarioView,EventoFeedView

app_name = 'calendario'

urlpatterns = [
    path('', VerCalendarioView.as_view(), name='ver_calendario'),
    path('api/eventos/', EventoFeedView.as_view(), name='eventos_feed'),
]