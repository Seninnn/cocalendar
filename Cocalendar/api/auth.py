# api/auth.py
"""
Sistema de autenticación para la API de CoCalendar
Implementa autenticación basada en sesión de Django y Bearer Token
"""
from ninja.security import HttpBearer
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from typing import Optional

User = get_user_model()

class AuthBearer(HttpBearer):
    """
    Autenticación personalizada que acepta tanto sesiones de Django como tokens Bearer
    """
    def authenticate(self, request, token: str) -> Optional[User]:
        # Si hay una sesión activa de Django, usar esa autenticación
        if hasattr(request, 'user') and request.user.is_authenticated:
            return request.user
        
        # Aquí podrías implementar autenticación por token si fuera necesario
        # Por ahora, usamos la autenticación de sesión de Django
        return None

# Instancia global del autenticador
auth_bearer = AuthBearer()

def get_current_user(request):
    """
    Helper function para obtener el usuario actual de la request
    """
    if hasattr(request, 'user') and request.user.is_authenticated:
        return request.user
    return None