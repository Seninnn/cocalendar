from django.contrib import admin
from .models import Usuario

@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    search_fields = ('nombre', 'email') 
    
    list_filter = ('notificaciones_activas', 'fecha_registro') 
    
    list_display = ('id', 'nombre', 'email', 'fecha_registro', 'notificaciones_activas')
    
    ordering = ('-fecha_registro',)