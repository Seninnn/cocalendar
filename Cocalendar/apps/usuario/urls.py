
from django.urls import path
from .views import AjustesUsuarioView, HomeView, RegistroUsuarioView
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Rutas Principales
    path('', HomeView.as_view(), name='home'),
    #    Rutas de Autenticación
    path('login/', auth_views.LoginView.as_view(template_name='usuario/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    
    # 📝 Ruta de Registro
    path('registro/', RegistroUsuarioView.as_view(), name='registro'), 
    
    # ⚙️ Ajustes de Usuario y Días Bloqueados
    path('ajustes/', AjustesUsuarioView.as_view(), name='ajustes'),
]