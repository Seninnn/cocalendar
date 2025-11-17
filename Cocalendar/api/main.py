# api/main.py
"""
API Principal de CoCalendar
Configuración central de Django Ninja API con autenticación y documentación automática
"""
from ninja import NinjaAPI  # type: ignore
from ninja.security import django_auth  # type: ignore
from django.contrib.auth import authenticate
from django.http import HttpRequest
from typing import List, Optional

# Configuración principal de la API
api = NinjaAPI(
    title="CoCalendar API",
    version="1.0.0",
    description="API RESTful completa para la gestión colaborativa de calendarios, eventos, encuestas y grupos",
    docs_url="/docs/",  # Documentación Swagger automática
    openapi_url="/openapi.json",
)

# Endpoint de estado de la API
@api.get("/status/", tags=["Sistema"])
def api_status(request):
    """
    Endpoint para verificar el estado de la API
    """
    return {
        "status": "online",
        "version": "1.0.0",
        "message": "CoCalendar API está funcionando correctamente",
        "authenticated": request.user.is_authenticated if hasattr(request, 'user') else False
    }

# Importar y configurar routers después de definir api
from .routers.usuario import router as usuario_router
from .routers.grupo import router as grupo_router
from .routers.evento import router as evento_router
from .routers.encuesta import router as encuesta_router
from .routers.calendario import router as calendario_router

# Configurar routers con prefijos
api.add_router("/usuarios/", usuario_router, tags=["Usuarios"])
api.add_router("/grupos/", grupo_router, tags=["Grupos"])
api.add_router("/eventos/", evento_router, tags=["Eventos"])
api.add_router("/encuestas/", encuesta_router, tags=["Encuestas"])
api.add_router("/calendario/", calendario_router, tags=["Calendario"])